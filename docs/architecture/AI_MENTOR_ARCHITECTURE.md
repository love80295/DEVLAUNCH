# DevLaunch — AI Mentor Architecture (`AI_MENTOR_ARCHITECTURE.md`)

[Guide](../README.md) · [Glossary](GLOSSARY.md) · [Review and open decisions](ARCHITECTURE_REVIEW_REPORT.md)

---

## 1. How the AI Mentor Works (In Plain English)

The mentor gives Alex a progressively more specific clue. A valid answer saved in chat consumes one of five slots. A provider timeout leaves the count unchanged. A new browser tab reads the same conversation because the attempt owns the budget.

```mermaid
sequenceDiagram
    participant P as Mentor panel
    participant D as Django
    participant W as Workspace agent
    participant L as LLM provider
    P->>D: Question, selected paths and optional error
    D->>D: Check ownership, rate and quota
    D->>W: Read selected files for this attempt
    W-->>D: Bounded text
    D->>D: Screen inputs and choose next hint level
    D->>L: Send limited prompt through LLMProvider
    L-->>D: Candidate structured hint
    D->>D: Validate content and commit success or failure
    D-->>P: Hint and remaining count or error
```

The browser chooses context, Django filters it, and the provider suggests a response. Only Django commits a hint number. Never include official hidden tests or reference solutions. A model may independently infer a complete answer, so check the output too.

## 2. Two tabs ask for the fifth hint

```mermaid
flowchart TD
    Incoming["Check owner, attempt and optional submission"] --> Check{"Five used?"}
    Check -->|Yes| Deny["403 quota exceeded"]
    Check -->|No| Start["Record pending call without sequence"]
    Start --> Call["Call provider outside database transaction"]
    Call --> Valid{"Valid and allowed?"}
    Valid -->|No| Fail["Record failure with null sequence"]
    Valid -->|Yes| Lock["Lock attempt and pending row again"]
    Lock --> Current{"Still eligible and same next level?"}
    Current -->|No| Drop["Discard stale reply without charging"]
    Current -->|Yes| Commit["Commit success, sequence, counter and level"]
    Commit --> Send["Return saved hint"]
```

A short Redis lock (`lock:mentor:{attempt_id}`) reduces duplicate provider calls. It can expire. The database has the final say even when two calls return successfully.

1. Authorize the owner, check the selected workspace belongs to the attempt, validate up to three paths and bind any submission to that same attempt. Check throttles before a paid call.
2. In a short transaction lock the attempt, check `used < 5`, get or create its unique conversation and record a pending row with the requested level. Commit before file reads or model I/O.
3. On timeout or invalid provider output after at most one bounded retry, finalize as `failed_provider` and return 503. Policy refusals use `rejected_policy`. No failure gets a sequence. Reconcile stale pending requests after a crash.
4. On success lock again. Check pending status, ownership, attempt eligibility, remaining slots and expected level. Atomically set `status=succeeded`, `sequence_number=used+1`, increment used and advance the conversation. Return 201 only after commit. See [database constraints](DATABASE_DESIGN.md).
5. At four used, the first commit claims five. The second must never expose another answer. At exhaustion return `403 AI_QUOTA_EXCEEDED`. For a stale lower level or reset, discard the reply without charging and refresh state. If the response was lost after commit, reload `GET /api/v1/attempts/{attempt_id}/mentor` before retrying.

**Example.** Alex selects `posts/views.py` and asks why opening the posts page triggers extra queries. Hint 1 asks what happens when each row accesses a related object. A timeout on the next call leaves four available. A successful retry points to the queryset in the view. Alex has now used two hints, even if S1 fails.

## 3. Smart Context & Token Budgeting (Controlling Speed and Cost)

Sending an entire repository to an LLM on every message is slow and expensive. `MentorContextBuilder` caps prompts at **~6,000 input tokens** and **600 output tokens**:

| Context Slot | Max Budget | What Gets Included (Plain English) |
|---|---|---|
| **System Rules & Hint Stage** | ~650 tokens | Tells the AI: "You are a mentor at Hint Level X/5. Follow the output JSON schema. Never write full solutions." |
| **Lab Brief & Author Guide** | ~900 tokens | `instructions_md`, `acceptance_criteria`, and the author's curated clue for this hint level from `hints_json`. |
| **Previous Chat Turns** | ~1,200 tokens | Earlier `succeeded` Q&As in this attempt so the AI doesn't repeat itself. |
| **Error / Test Output** | ~900 tokens | Most recent failing public test messages or the learner's pasted terminal error. |
| **Selected Code Files** | ~2,000 tokens | Only selected files, prioritizing relevant lines from the error (max 3 files, max 120 lines each around the relevant section). |
| **Learner Question** | ~350 tokens | User message capped at 2,000 characters. |

---

## 4. The 5-Level Progressive Hint Ladder

Every successful interaction increases `AIConversation.current_hint_level` (`1` → `5`):

| Level | How Helpful the AI Is | What It Is Forbidden From Doing |
|---|---|---|
| **Level 1 — Concept Nudge** | Explains the requirement and reminds learner of the React/Django concept involved. | Cannot name lines or show fix code. |
| **Level 2 — File & Area Focus** | Points to 1–2 files/functions to inspect and asks a diagnostic question. | Cannot give step-by-step code edits. |
| **Level 3 — Root-Cause Clue** | Explains *why* the pattern fails (e.g., stale state closure or missing `select_related`) using a generic analogy. | Cannot write copy-paste patches. |
| **Level 4 — Logic Outline** | Gives short step-by-step pseudocode describing what needs to happen. | Cannot rewrite the whole file. |
| **Level 5 — Focused Unblock** | Shows a tiny targeted snippet for the core blocker while leaving integration & test verification to the learner. | Never dumps a full multi-file solution. |

### Structured Pydantic Output Contract (`MentorHintResponse`)
```python
class MentorHintResponse(BaseModel):
    hint_markdown: str = Field(max_length=2500)
    hint_level: int = Field(ge=1, le=5)
    focus_files: list[str] = Field(max_length=3)
    next_step_question: str = Field(max_length=400)
```
Pydantic checks field shape and limits. Verify the requested level, restrict focus paths to authorized files, render Markdown safely without raw HTML or automatic remote loads, and map `hint_markdown` to `assistant_response` in the [API](API_CONTRACT.md). Truncate context by tokens, including schema overhead. Character counts alone cannot enforce the budget.

---

## 5. Reducing secret disclosure and prompt injection risk

1. **Outbound Secret Scrubber (`mentor/scrubber.py`)**:
   - Blocks `.env`, `.env.*`, `*.pem`, and `*.key` files from ever being attached.
   - Masks API key formats (OpenAI, Anthropic, Gemini, AWS), JWT strings, and private key blocks with `[REDACTED_SECRET]` before sending anything to the LLM.
2. **Prompt-Injection Isolation**:
   - User code and questions are wrapped in `<learner_code>` and `<learner_question>` delimiters, instructed to be treated strictly as untrusted data.
   - Exclude all private grading material. Treat delimiters as guidance only. Give the model no tools or authority to fetch files. Screen questions, errors, prior turns and output as well as selected code. Pattern matching can miss secrets.
3. **Spoiler Guardrail**:
   - Rejects responses containing large (>25-line) full-file code dumps during Levels 1–3 before charging quota.
4. **Privacy & Safety Cap**:
   - Confirm provider retention and training terms before sending real code. Explain what will leave the platform. Store redacted questions and minimal metadata, avoid whole files in logs and decide chat retention. A daily cross-reset cap of 40 is an example pending approval. The approved attempt limit is five.

---

## 6. Unresolved Decision

1. **Initial Default Model**: The first supported model will be selected in Phase 6 via `LLMProvider` based on latency, hint quality, and zero-retention terms.
