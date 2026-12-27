# DevLaunch — Evaluation Engine Architecture (`EVALUATION_ENGINE.md`)

[Guide](../README.md) · [Glossary](GLOSSARY.md) · [Review and open decisions](ARCHITECTURE_REVIEW_REPORT.md)

---

## 1. What exactly gets graded?

The terminal is useful for feedback. The learner controls it, so its exit code cannot establish a pass. **Submit** captures an immutable copy of saved files. A trusted worker chooses official tests from the attempt's pinned version and starts a separate, network-disabled grading container. Later edits and workspace shutdown cannot change that copy.

```mermaid
stateDiagram-v2
    [*] --> queued : validated snapshot and committed row
    queued --> running : worker start acknowledged
    queued --> infra_error : dispatch or queue deadline
    running --> passed : all required cases pass
    running --> failed : test or learner code failure
    running --> timed_out : runtime limit
    running --> infra_error : infrastructure retries exhausted
```

Each terminal state belongs to **one submission**. Fixing the code creates another submission in the same attempt. A trustworthy start signal is a [proposed API addition](API_CONTRACT.md). Without it a final callback may be the first observable transition out of queued.

## 2. From Submit to a result

```mermaid
sequenceDiagram
    participant I as IDE
    participant D as Django
    participant A as Agent
    participant Q as Redis
    participant E as Evaluation worker
    I->>D: POST submissions with idempotency key
    D->>A: Capture running workspace
    A-->>D: Immutable key, checksum and size
    D->>D: Recheck attempt and commit queued row
    D->>Q: Publish versioned job
    D-->>I: 202 with submission ID
    Q->>E: Deliver task
    E->>E: Fetch artifacts, verify, run, sanitize and clean up
    E->>D: Signed result for this submission
    D->>D: Validate, finalize and commit
    D-->>I: Send submission_complete
```

The learner can leave after 202. Django owns the result and can return it on the next GET even if the notification is lost. The worker has no PostgreSQL or model credentials. It can reach only permitted infrastructure, including storage and the callback.

1. Flush editor saves. Check ownership, workspace/attempt match, throttle (6/min), idempotency and existing work. Serialize capture against stop or reset. See [consistent snapshots](WORKSPACE_ARCHITECTURE.md).
2. Create a separate 90-day object with a unique key. Compare the received checksum to the committed digest. Work in a disposable writable copy, preserving the original. Recheck eligibility under a short lock before inserting. Clean up an unused upload after a lost race.
3. Publish only after the database commit. The task needs submission, task and version IDs, approved runner and image, expected checks, digests and scoped artifact references. Use five-minute download links. A publication failure can leave a queued row. Reconcile unconfirmed dispatches using the same job identity. See [Celery and Django transactions](https://docs.celeryq.dev/en/stable/django/first-steps-with-django.html).
4. React obtains a submission-scoped ticket and connects to `/ws/submissions/{submission_id}/`. Fetch current state on connect and reconnect. A very fast result can arrive before the socket opens.
5. The worker checks artifact identity before execution. An expired link is an infrastructure failure. Redispatch with fresh authorized links within the retry budget. Never keep retrying a stale URL.
6. Destroy the runtime and discard working files even on failure. Send the validated summary over private TLS to `POST /internal/evaluations/{submission_id}/result` with `X-Eval-Signature`. Authenticate the exact payload and job identity using `EVAL_CALLBACK_HMAC_SECRET` outside the container. Reject stale or conflicting callbacks. Retry delivery safely if acknowledgment is lost.

## 3. Hidden tests and the limit of read-only mounts

```mermaid
flowchart TB
    Input["Verified learner snapshot"] --> Clean["Disposable work tree"]
    Suites["Pinned official suites"] --> Mount["Read-only test mount"]
    subgraph Box["Approved ADR-05 grading sandbox"]
        Clean --> Run["Runner executes learner code"]
        Mount --> Run
        Run --> Output["Untrusted output and exit status"]
    end
    Output --> Filter["Worker validates and limits output"]
    Filter --> Report["Public feedback and hidden counts"]
```

Read-only mounts prevent edits through that mount. Code running with permission to read the files can still inspect them. The runner and learner may share a process. A worker signature proves who sent a scorecard, without proving that the underlying test report is honest. **Confidentiality and score integrity remain open under ADR-05.** See [proposal P1](ARCHITECTURE_REVIEW_REPORT.md) and [Docker mount permissions](https://docs.docker.com/engine/storage/bind-mounts/).

- Remove submitted test directories and conflicting configuration such as `pytest.ini`, `vitest.config.*` and `playwright.config.*` in the disposable tree. Use fixed launcher paths, trusted settings, controlled imports, bundled plugins and preinstalled dependencies outside writable paths. Review automatic configuration and test discovery per runner.
- Keep hidden bundles out of the IDE, workspace hosts, mentor prompts and learner serializers. Reference solutions belong only in authorized validation and review.
- Treat stdout, stderr, reports and test names as untrusted. Return approved public case details and hidden counts plus author-written criterion hints. Suppress raw hidden-run output, including mixed streams whose provenance is unclear. Cap sanitized public excerpts at 16 KB each. Sanitization cannot prove confidentiality inside the sandbox.

## 4. Supported Test Runners & Timeouts

| Runner | Used For | Redis Queue | What Runs & Time Limit |
|---|---|---|---|
| `vitest` | Standard React labs | `evaluations` | `npx vitest run --reporter=json` (**45s** hard kill) |
| `jest` | Older React repos needing Jest | `evaluations` | `npx jest --json --ci` (**45s** hard kill) |
| `pytest` | Standard Django labs | `evaluations` | `pytest --json-report` using isolated temp SQLite DB (**45s** hard kill) |
| `playwright_vitest` | React labs needing real browser checks | `evaluations_playwright` | Boots local Vite on `127.0.0.1:5173` inside `--network=none` box + runs headless Chromium Playwright (**90s** hard kill) |
| `playwright_pytest` | Django labs needing real browser checks | `evaluations_playwright` | Migrates temp SQLite, boots Django on `127.0.0.1:8000`, runs Playwright (**90s** hard kill) |

*Note on Playwright:* Headless Chromium uses more RAM (`1536 MB` container limit) than unit tests (`768 MB`), so Playwright jobs run on their own `evaluations_playwright` queue capped at 2–4 concurrent browser tests per Eval VM.

---

## 5. Pass/Fail Logic, Errors & Crash Recovery

- **Pass only with complete evidence.** Require a successful exit, a nonempty expected set from the validated version, and exactly one passing result for each required public and hidden case, including required browser stages. Reject missing, duplicate, skipped or failed required cases. Zero failures with nothing collected is insufficient. Malformed or untrustworthy evidence cannot award XP.
- **Helpful Failure Labels (`failure_category`)**:
  - `test_failure` (code ran, assertions failed)
  - `syntax_error` (TypeScript/Python syntax or import error broke test startup)
  - `runtime_error` (app crashed on boot during Playwright)
  - `timeout` (infinite loop hit 45s/90s hard kill)
  - `oom` (confirmed memory-limit event, exit 137 alone is inconclusive)
  - `infra_error` (temporary S3/container error—automatically retried twice by Celery before showing retry message).
- **Watchdog.** The existing plan scans every two minutes for queued or running jobs older than three minutes. Three 90-second runs already take 270 seconds before queue time or cleanup. Do not assume both retries fit. Agree on the deadline policy in the [review](ARCHITECTURE_REVIEW_REPORT.md). The watchdog and result handler must lock and recheck the same job. Terminal results cannot be overwritten.

The PRD's 15-second unit and 45-second browser targets describe normal performance. The 45/90-second limits stop runaway execution. Measure queue, startup, execution and callback time separately. Runner commands above are illustrative. Use the pinned local binaries with package downloads disabled.

## 6. Award XP once

```mermaid
flowchart TD
    Start["Authenticate callback and lock attempt and submission"] --> Final{"Already final?"}
    Final -->|Yes| End["Return duplicate status"]
    Final -->|No| Save["Validate and record result"]
    Save --> Pass{"Eligible pass?"}
    Pass -->|No| Retry["Preserve progress and hints"]
    Pass -->|Yes| Complete["Complete attempt and try ledger insert"]
    Complete --> Won{"New user and lab award?"}
    Won -->|Yes| Credit["Add XP and evaluate streak and badges"]
    Won -->|No| Zero["Zero extra completion XP"]
    Retry --> Commit["Commit then notify"]
    Credit --> Commit
    Zero --> Commit
```

Django finalizes the result and reward in one PostgreSQL transaction. Lock rows in a consistent order. `gamification.services.award_lab_completion_xp()` uses `lab_completion:<user_id>:<lab_id>` and `uq_one_xp_per_user_lab`. Use conflict-safe insertion and increment the locked profile **only** for a newly inserted award. Roll back all related writes on failure.

**Alex's retry.** S1 renders the correct page but fails the query-count criterion. A1 stays in progress with two hints used and zero XP. S2 passes every case. If the configured reward is 100, a previous total of 300 becomes 400. A replay of S2 cannot change the total. Passing again in practice creates a new scorecard with zero extra XP. A later failed practice run cannot undo completion.

A stop after capture leaves the grading copy intact. Reset during grading needs an explicit policy so a late callback cannot revive abandoned work. The proposed conflict response is recorded in the [API contract](API_CONTRACT.md).