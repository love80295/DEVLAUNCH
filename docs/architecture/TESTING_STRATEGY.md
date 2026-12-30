# DevLaunch — Testing Strategy (`TESTING_STRATEGY.md`)

[Guide](../README.md) · [Glossary](GLOSSARY.md) · [Review and open decisions](ARCHITECTURE_REVIEW_REPORT.md)

---

## 1. Testing in Plain English ("Four Safety Nets")

Instead of writing vague "test everything" notes, every phase must pass automated checks across **4 realistic layers**:

1. **Layer 1 — Fast Unit & Component Tests** *(Run on every code edit)*: Tests pure logic—like *"Does the secret scrubber redact API keys?"*, *"Does Zustand clear open tabs on reset?"*, and *"Does `lab.yaml` validation reject invalid labs?"*
2. **Layer 2 — API, Security & Anti-Cheat Integration Tests**: Simulates real attacks—like User B trying to read User A's files, double-clicking Submit for double XP, firing two AI requests at once at `4/5` hints, creating symlinks to `/etc/passwd`, or deleting test files inside a workspace.
3. **Layer 3 — Real gVisor (`runsc`) Sandbox Tests**: Runs Vite hot-reload, Django SQLite, process limits, blocked internet checks, and Playwright Chromium **inside real gVisor** on Staging—because MacBook Docker Desktop behaves differently from Linux gVisor!
4. **Layer 4 — Full Browser Walkthrough & 50-User Stress Tests**: Playwright drives a real browser from Sign Up → Edit in Monaco → Terminal → AI Mentor → Submit → Earn XP, while Locust/k6 simulates **50 concurrent learners** before beta invites go out.

---

```mermaid
flowchart TD
    Unit["Unit and component checks"] --> Integration["Database, API and service integration"]
    Integration --> Linux["Linux sandbox and browser isolation"]
    Linux --> Journey["Full learner journey and capacity test"]
```

A fast test can detect a bad reward formula. A real PostgreSQL race test must prove two callbacks cannot award it twice. A staging browser test then checks that the learner sees the committed total. These are planned tests.

## 2. What Each Test Suite Actually Checks

### 2.1 Backend Unit Tests (`backend/tests/unit/`, Pytest)
- **AI 5-Hint Cap**: Confirms `failed_provider` never increments `ai_interactions_used` and `sequence_number` enforces `1..5`.
- **XP Ledger Idempotency**: Confirms completing the same lab twice via retries or reset awards XP **once** (`uq_one_xp_per_user_lab`) and UTC streak math works cleanly across midnight.
- **Secret Scrubber (`scrubber.py`)**: Confirms `.env` blocks and regex redaction for OpenAI/Anthropic/Gemini/AWS/JWT strings.
- **Lab Validator (`lab-content/validator/`)**: Confirms broken `lab.yaml` manifests are caught cleanly.

### 2.2 Backend API Integration Tests (`backend/tests/integration/`, Pytest + DRF)
- **Auth & CSRF**: Unverified users blocked from `/open`; missing `X-CSRFToken` rejected with `403`; test Simple JWT expiry and revocation and require secure cookie settings for cookie-based credentials; password reset tokens expire cleanly.
- **Cross-User Isolation (IDOR)**: User B receives `403`/`404` when requesting User A's workspace, files, submissions, or AI conversation.
- **Rate Limits & 1-Workspace Policy**: Attempt reset returns `429` after `5/hr`; opening Lab B automatically snapshots & stops running Lab A.
- **Admin Gates**: Normal learners blocked from `/api/v1/admin/*`; publishing a `LabVersion` without successful CI or review fails with `409`. Reviewers cannot publish, archive, monitor hosts or terminate workspaces.

### 2.3 Frontend Tests (`frontend/tests/`, Vitest + React Testing Library)
- Protected route redirects for unverified/unauthenticated users.
- Track & difficulty filters on the lab catalogue.
- Zustand `workspaceStore` tab switching, dirty state tracking, and reset clearing.
- `MentorPanel` (`0 of 5 remaining` disables input, `0 of 5 used` enables it; `503` error shows retry without lowering remaining counter) and `SubmissionPanel` rendering.
- Bundle check confirming Monaco & `xterm.js` stay code-split out of landing/login pages.

### 2.4 Workspace Security & Lifecycle Tests (`workspace-engine/tests/`)
- Container limits verified (`pids=128`, `memory=768m`, `cpus=1.0`, `read-only` rootfs).
- **Path-Traversal & Symlink Escape Suite**: Rejects `../../etc/passwd`, null bytes, files >1 MB, and `ln -s /etc/hosts /workspace/leak.txt`.
- **Snapshot Packer (`snapshot_ops.py`)**: Excludes `node_modules`/`.venv`/`.git`, blocks >25 MB or >2,500 files, verifies SHA-256 round-trip restore.
- **Idle & 14-Day Expiry Reapers**: Time-mocked tests confirming 20m inactivity triggers S3 snapshot + stop, and >14d triggers S3 deletion + `expired` status.

### 2.5 Terminal & WebSocket Tests
- Rejects missing, expired, reused, or cross-user `ws_token`s (`4401`/`4403`).
- Real PTY round-trip (`echo hello` returns `hello`), resize event handling, and **256 KB/s stdout flood throttling**.

### 2.6 Evaluation Anti-Cheat & Failure Mode Tests (`evaluation-engine/tests/`)
- Start with Pytest in Phase 5. By 7B cover all 5 runners (`vitest`, `jest`, `pytest`, `playwright_vitest`, `playwright_pytest`).
- **Anti-Tamper Suite**: Even if learner snapshot edits/deletes `tests_public/`, `tests_hidden/`, or `vitest.config.ts`, official read-only tests still catch broken solutions.
- **Hidden-test boundary** — Use synthetic private markers. Separately test workspace absence, grading process visibility, result integrity and absence from all returned output. Read-only mounts alone fail the confidentiality requirement. Record the failed boundary even if the sanitizer passes. Retest the approved resolution before public use.
- **Failure Modes**: Infinite loop triggers `timeout` kill; memory bomb triggers `oom` with confirmed runtime evidence; missing S3 snapshot recovers via retry or cleanly reports `infra_error`.

### 2.7 AI Mentor Concurrency & Leak Tests (`backend/tests/mentor/`)
- **Race Condition Test**: Fires 2 simultaneous mentor requests at `4/5` hints → at most one success. With two valid provider replies require exactly one charge, no sixth sequence and a quota error after exhaustion. Also expire the Redis lock mid-call.
- **Outage Fairness**: Mocked LLM `500`/timeout logs `failed_provider` and keeps quota unchanged.
- **Context provenance** — Place unique markers in private fixtures. Confirm they stay out of prompts, history and telemetry. Test that a path in pasted text cannot trigger an automatic file read.

### 2.8 Staging gVisor & Security Gate (Before Beta Launch)
- Verifies Vite HMR, Django SQLite WAL writes, and `--network=none` Playwright Chromium all run reliably inside **gVisor (`runsc`)**.
- Uses bounded resource stress fixtures on isolated staging to verify the PID ceiling and host responsiveness, checks `curl https://example.com` and `curl http://169.254.169.254` fail inside containers, and verifies preview `<iframe>` carries no main `sessionid` cookie.

### 2.9 Full End-to-End & 50-User Load Tests
- **Playwright E2E**: Register → Verify → Login → Open React Lab → Edit in Monaco → Terminal command → Ask AI Mentor (`4/5` left) → Submit buggy code (`failed`) → Fix & Submit (`passed`, `+XP`) → Re-submit (no double XP) → Open Django Lab (React auto-stopped).
- **Load Test (`k6` / `Locust`)**: **50 concurrent active workspaces** + **20 PTY sockets** + **10 concurrent submissions** (confirming p95 startup <8s, file save <250ms, zero host crashes).

---

## 3. Evidence required at each gate

| Phase | Minimum evidence before the next approval |
|---|---|
| 0 | Documentation audit and open decisions. No application tests yet. |
| 1 | Clean database creation with Django User, unique profile ownership, cascade deletion, role and plan checks, health, shell render, Compose and CI checks. |
| 2 | Concurrent mixed-case email registration, atomic account and profile creation, missing profiles, privileged input rejection, anonymous login CSRF, rotated token, reset expiry, logout, throttles, profile ownership and safe catalogue fields. |
| 3 | One reviewed Django bundle, reproducible intended failure and reference pass, version and publication gates. |
| 4 | File containment, PTY, preview, idle, host limits, Vite fixture, SQLite resume and failed switch recovery. |
| 5 | Pytest submission loop, expected test inventory, timeout and crash recovery, signed callback replay, documented grader visibility. |
| 6 | Fifth-hint race, provider timeout, policy rejection, cross-attempt context denial and safe rendering. |
| 7 | One complete Django journey, practice pass, UTC streak, badges, durable XP and dashboard. |
| 7B | React pilot, all five runner modes, 40 validated and reviewed versions across both tracks. |
| 8 | Linux parity, security gates including grader confidentiality, restore and rollback drills, both E2E journeys and mixed-load evidence. |

## 4. Failure drills that cross components

| Arrange and act | Expected observation |
|---|---|
| Open two different labs simultaneously, then lose an agent acknowledgment. | One active database reservation and at most one actual runtime. Confirm identity before retry. |
| Save while a shell writer is active. Force archive failure during switch. | Report conflicts or failed capture. Preserve the last verified backup and recoverable files. Never silently open fresh files. |
| Close at 19 minutes, then simulate 20 minutes of inactivity. Try a restore just before and at 14 days. | A single stop. Only a valid unexpired recovery copy restores. The separate submission copy follows the 90-day rule. |
| Publish V2 after Alex starts V1. Stop W1 after submitting. | Restored instructions, mentor context, runner and tests all remain V1. A captured job finishes independently of W1. |
| Omit a required case, skip all hidden cases or supply inconsistent totals. | Zero rewards, even with a successful process exit. |
| Lose the broker after commit, delay until a link expires, or deliver a result after watchdog finalization. | Recover or fail visibly within the agreed budget. Never create two rewards or replace a terminal state. |
| Use another origin, a wrong-scope ticket, a reused preview bootstrap or an old session after logout. | Reject access. Verify secrets never arrive at the lab, in URLs retained by logs or in provider requests. |
| Race a reset against a valid mentor response. Fail the DB transaction after the ledger insert. | No extra hint on the new attempt. A rolled-back award leaves no cached XP or premature socket event. |

Run transaction races against PostgreSQL with independent connections. Use synthetic accounts and disposable artifacts. Log the build, image digest, lab version, expected result, observed result and follow-up for each failure. Count cold and warm startup separately, measure p95 saves and queue delays, and record timeouts alongside latency. A 50-workspace run supplies no evidence of 100-workspace capacity.