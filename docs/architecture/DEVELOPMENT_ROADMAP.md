# Development roadmap

[Guide](../README.md) · [Test gates](TESTING_STRATEGY.md) · [Deployment](DEPLOYMENT_ARCHITECTURE.md) · [Open decisions](ARCHITECTURE_REVIEW_REPORT.md)

**Phase 1 has started.** [Module 1, Steps 1–4](../DEVELOPMENT_PROGRESS.md) cover Django initialization, environment settings, local PostgreSQL integration, the core app, Django User, a one-to-one profile and verified initial migrations. Further implementation requires explicit approval. Before each new phase, present working evidence, failures, remaining risks and the proposed next scope. Stop for explicit approval. Phase 8 also requires a separate release decision before public access.

## Dependency order

```mermaid
flowchart TD
    P0["0 Review and approve scope"] --> P1["1 Local foundation"]
    P1 --> P2["2 Accounts and catalogue"]
    P2 --> P3["3 One reviewed Django lab"]
    P3 --> P4["4 Workspace and preview"]
    P4 --> P5["5 Submission and Pytest grading"]
    P5 --> P6["6 Mentor"]
    P6 --> P7["7 Rewards and dashboard"]
    P7 --> Proof{"One complete lab passes end to end?"}
    Proof -->|No| Fix["Repair affected phase and retest"]
    Fix --> Proof
    Proof -->|Yes| Scale["7B React pilot, remaining runners and content batches"]
    Scale --> P8["8 Staging, recovery and release decision"]
```

Read downward for the solo build order. Rewards technically depend on evaluation. Doing the mentor first keeps one active milestone. Phase 5 proves the core editing and grading loop. Phase 7 proves the full learner experience before multiplying content. Phase 7B is a second milestone within Phase 7, preserving the 40-lab launch target.

Use the [project structure](PROJECT_STRUCTURE.md) for paths, [schema](DATABASE_DESIGN.md) for relationships and [API](API_CONTRACT.md) for exact payloads. Keep one small change in progress. Prefer one runner, one provider and one representative lab until each interface works.

## Phase 0 — Agree on boundaries

**Goal and prerequisite.** Review the product and current decisions before any development.

1. Trace Alex's [Django journey](PRD.md) across each contract to find missing handoffs.
2. Use Markdown, Mermaid and the review report to separate approved choices from proposals.

**Deliverable and tests.** Linked guide, design documents, diagrams, glossary and review. Check relative links, diagram grammar and consistency across documents.

**Definition of Done.** The owner reviews the findings and explicitly authorizes the start of Phase 1. The first approved step covers the backend only.

## Phase 1 — Local foundation

**Goal and prerequisite.** Once the remaining steps are approved, serve a local page and a health response from the same origin.

1. Start with the [approved backend layout](PROJECT_STRUCTURE.md#32-backend--django-project) and local settings in `backend/backend/settings.py`. Keep secrets outside Git. Isolate test and production configuration when those environments are introduced.
2. Set up Python 3.12+, a supported Django 5.x release, ASGI, DRF and PostgreSQL. Use Django’s built-in User and define UserProfile in `backend/users/`. Future ownership and audit links reference the integer account ID.
3. Use Compose for PostgreSQL, Redis, MinIO, Mailpit, Django, Celery and Caddy. Add request IDs and redacted logs so health failures can be traced. No learner runtimes yet.
4. Use Node LTS, Vite and TypeScript for a React shell. Prepare Router, Tailwind, shadcn/ui, TanStack Query, Zustand and a same-origin API wrapper. Add GitHub Actions checks with Ruff, mypy, ESLint and tsc.

**Deliverable and tests.** Local stack, `GET /api/v1/health`, initial identity and audit tables, rendered shell and CI. Test clean database creation, Pytest health, Vitest render, service health, type checks and secret exclusion.

**Definition of Done.** A fresh local environment boots reproducibly, the user relation resolves and CI passes. Verify no internal ports are exposed publicly.

## Phase 2 — Verified accounts and catalogue

**Goal and prerequisite.** After Phase 1, let Alex sign in and inspect a published task without launching any process.

1. Follow the [email login and Simple JWT decisions](API_CONTRACT.md#identity-decisions-before-registration). Complete registration, profile fields and purpose-bound token models. Use Argon2id for passwords, Celery for email, Mailpit for local delivery and Redis to throttle abuse.
2. Implement CSRF bootstrap, register, verify, resend, login, logout, password reset and current-user routes. Define rotation and revocation for the approved authentication method.
3. Add Track, Lab and LabVersion. Connect preferred track after Track exists. Serve published content from allowlisted fields. Fixtures stand in for the future importer.
4. Build authentication, profile, track explorer and detail screens. Keep progress placeholders clearly separate until attempts exist.

**Deliverable and tests.** `/api/v1/auth/*`, profile, tracks and labs. Check login CSRF, token expiry and reuse, disabled accounts, profile ownership, guest limits and private field exclusion with DRF and React Testing Library.

**Definition of Done.** Alex can verify, sign in, edit the profile, reset a password and log out. A second user cannot see private data. Unreviewed fixtures stay hidden.

## Phase 3 — Validate one Django lab

**Goal and prerequisite.** After Phase 2, publish one internal Django/SQLite example through the same checks intended for the full catalogue.

1. Choose the posts query lab. Record source, license and attribution. Write a brief, acceptance criteria, expected output, progressive hints, starter, solution and public/hidden Pytest cases. Mock external services so grading works offline.
2. Define the Pydantic `LabManifest` and prebuild Django, DRF, SQLite and Pytest images. Pin dependencies so CI and eventual grading agree.
3. Use `devlaunch-lab validate` with an isolated disposable runner. Verify the starter fails the intended criterion and the solution passes all required cases. A broken import is insufficient evidence. Keep publishing secrets out of test execution.
4. Use `sync_labs` to verify and upload versioned bundles. Keep solutions and hidden material private. Bind CI evidence and reviewer sign-off to the exact version. Only an admin can publish.

**Deliverable and tests.** One Git bundle, validation report, immutable content version, reviewer and admin workflow. Test invalid manifests, false-positive starter failures, failed CI, missing sign-off, role denial and V1/V2 pinning.

**Definition of Done.** A clean validation is repeatable and the internal catalogue exposes only learner fields. No requirement to author the other 39 labs here.

## Phase 4 — Open, edit, run and resume

**Goal and prerequisite.** After Phase 3, make the single Django lab usable in the IDE.

1. Prove CPU, RAM, PID, disk, privilege and egress controls on hardened local Docker and an isolated Linux gVisor test host before interactive access. Test Vite file watching with a small fixture.
2. Build the host agent and runtime adapters for sandbox lifecycle, safe files, PTY and archives. Implement Django attempts and workspace reservations so two clicks cannot allocate two live environments.
3. Connect Monaco saves and xterm.js through DRF and Channels. Implement heartbeats, stop/switch/reset, idle cleanup and restoration. Test failure paths before relying on auto-stop.
4. Configure Caddy wildcard routing, preview bootstrap and owner checks. Connect the React workspace page, file tree, run controls and iframe. Decide if a public-test button adds value beyond terminal commands.

**Deliverable and tests.** Workspace APIs, terminal WSS, working Django preview and resume. Check IDOR, ticket reuse, origin isolation, file containment, quotas, simulated idle/expiry, storage failure, SQLite recovery and host reconciliation. Use a second fixture for switching.

**Definition of Done.** Alex can edit, run, stop and recover the saved file on a replacement runtime. Failed capture preserves recoverable work. Keep the prototype private while preview risks remain.

## Phase 5 — Grade one submission

**Goal and prerequisite.** After Phase 4, submit, fail, fix and pass the pinned Django version.

1. Add submission and result records, idempotent snapshot capture and dispatch after commit. This separates learner edits from grading inputs.
2. Connect the evaluation worker, Pytest, an offline sandbox and official tests. Keep credentials outside the sandbox. Validate expected cases and restrict output. Review P1 before treating any hidden material as confidential.
3. Authenticate worker updates, finalize exactly once and recover missing jobs. Implement live status, HTTP fallback and a retry panel. Settle the watchdog budget before depending on retries.

**Deliverable and tests.** Submission API, scorecard, result socket and signed callback. Test duplicate dispatch, edited test files, missing cases, timeout, confirmed OOM, worker loss, stale callback and a failed submission followed by a pass.

**Definition of Done.** One attempt records two separate submissions against V1 with the correct outcome. Use synthetic hidden fixtures until confidentiality is demonstrated. XP follows in Phase 7.

## Phase 6 — Progressive hints

**Goal and prerequisite.** After Phase 5, help Alex interpret a public failure without spending a hint on a provider outage.

1. Add conversation and interaction records with constrained success numbers. Split database work around model I/O to keep locks short.
2. Build the context selector, scrubber and Pydantic response checks. Start with a fake provider behind `LLMProvider`. Select one real provider after checking retention, latency, cost and quality.
3. Connect mentor history and messages to the IDE with selected paths, error toggle, progressive clues and a clearly labeled remaining count.

**Deliverable and tests.** Mentor panel and quota history. Test the fifth-hint race, failed calls, invalid responses, redaction, context ownership, reset during a call and unsafe output.

**Definition of Done.** Five saved successes exhaust the budget. Reload preserves history. Timeout and policy failures consume zero slots.

## Phase 7 — First pass and dashboard

**Goal and prerequisite.** After Phase 6, demonstrate the complete journey on the first lab.

1. Define UTC streak activity and reward timing. Add the XP ledger, profile updates and unique achievements. Keep badge bonuses zero for launch.
2. Connect the passing transaction to first-completion XP. Seed first-lab, track and streak milestones to test the reward rules.
3. Build progress summary, XP history, achievements and dashboard resume from durable records.

**Deliverable and tests.** One full browser walkthrough from registration through save, resume, hint, failed submission, successful retry, XP and practice. Test concurrent passes, duplicate callbacks, UTC boundaries, badges, cached totals and dashboard rendering.

**Definition of Done.** A reproducible walkthrough produces one completion award. Show this evidence before approving the content expansion milestone.

### Phase 7B — Expand only after the prototype

**Goal and prerequisite.** Once the complete Django journey passes review, verify portability before scaling authoring.

1. Add one React/Vite pilot with Vitest. Prove HMR and grader parity. Add Jest compatibility and both Playwright combinations with prebuilt Chromium and capped queues. Recheck every isolation assumption.
2. Select which UI labs need Playwright (rough planning estimate 6–10). Draft small groups, potentially using Antigravity on reviewed public repositories, roughly five tasks per suitable repository. Validate provenance, quality and reproducibility individually.
3. Reuse the validator, sync and review gates until 20 Django and 20 React labs including the pilots qualify. Stop a batch if it exposes a shared runner defect.

**Deliverable and tests.** Five runner modes, 40 distinct reviewed bundles and a CI report per version. Check official suites, offline operation, content leakage and representative browser flows for both tracks.

**Definition of Done.** All 40 starters fail for their intended reason, reference solutions pass every required case and human approvals match the exact artifacts.

## Phase 8 — Staging and release decision

**Goal and prerequisite.** After Phases 1–7 including 7B, determine whether the tested system can safely accept public learners.

1. Choose host, DNS and VM sizes. Use Caddy DNS-01, Ansible and optional Terraform to reproduce the three roles, managed PostgreSQL and private storage. Keep staging credentials separate.
2. Enable redacted Sentry reporting, Prometheus/Grafana alerts, PITR and 14/90-day cleanup. Restore backups and rehearse rollback before load testing.
3. Run the [security and testing gates](TESTING_STRATEGY.md) and Playwright journeys. Increase k6 or Locust traffic from 20 to 50 workspaces. Test 100 before claiming that capacity. Measure queue delays, startup, saves and recovery.
4. Verify the approved catalogue and resolve release blockers. Present evidence, residual risk and admission limits. After explicit release approval, deploy, smoke-test and monitor a limited cohort.

**Deliverable and tests.** Staging evidence, capacity figures, restore report, rollback procedure, verified catalogue and release recommendation.

**Definition of Done.** Security, recovery, E2E and the 50-workspace baseline pass. The owner accepts the release decision. No public traffic while hidden-test or preview isolation requirements remain unproven.
