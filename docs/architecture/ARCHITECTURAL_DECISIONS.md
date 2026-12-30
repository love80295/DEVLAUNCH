# DevLaunch — Architectural Decisions (ADRs)

[Guide](../README.md) · [Glossary](GLOSSARY.md) · [Review and open decisions](ARCHITECTURE_REVIEW_REPORT.md)

---

## 1. How to use these decisions

ADR-13 replaces the API login portion of ADR-07. Other decisions retain their original scope. The explanations below distinguish expected benefits from guarantees. See the [review](ARCHITECTURE_REVIEW_REPORT.md) before depending on hidden-test confidentiality (ADR-05) or sibling-domain isolation (ADR-04/07). Future migration ideas and load thresholds are hypotheses. Record any approved replacement in a new ADR linked to the old one.

Every decision below balances **three goals**:
1. **Simple enough for a solo developer** to build, debug, and maintain quickly (so no Kubernetes or 10 microservices on day one).
2. **Safe enough for strangers' code** (never running untrusted code near your database or with bare Docker defaults in production).
3. **Cleanly upgradable later** (hiding infrastructure behind clean interfaces like `RuntimeAdapter` and `LLMProvider` so future upgrades have a defined integration point).

---

## Summary Index

| ADR ID | Decision Area | Chosen Approach (MVP) | Status |
|---|---|---|---|
| ADR-01 | Backend & Real-Time Layer | Django Modular Monolith + DRF + Django Channels (ASGI) | Approved |
| ADR-02 | Untrusted Code Runtime Isolation | `RuntimeAdapter`: Hardened Docker (dev) + gVisor `runsc` (prod) | Approved |
| ADR-03 | Workspace File Persistence | Container-authoritative `/workspace` + 14-day S3 snapshots | Approved |
| ADR-04 | Live Preview Routing & Security | Wildcard subdomain proxy (`*.preview.<domain>`) + `forward_auth` | Approved |
| ADR-05 | Evaluation Engine Isolation | Isolated Celery worker pool + read-only official test mounts | Approved |
| ADR-06 | Dependency & Image Strategy | Pre-baked, versioned Docker images (no runtime `npm/pip` installs) | Approved |
| ADR-07 | Authentication & Session Security | `HttpOnly` cookie auth + CSRF + short-lived WebSocket/Preview tokens | API login superseded by ADR-13 |
| ADR-08 | Lab Content Pipeline & Versioning | Git-versioned lab bundles + CI validation + immutable `LabVersion`s | Approved |
| ADR-09 | Frontend State & Test Runners | React + TanStack Query + Zustand (IDE UI) + Vitest default | Approved |
| ADR-10 | Primary Database & Caching | PostgreSQL 16 + Redis 7 (queues, WS layer, rate limits, locks) | Approved |
| ADR-11 | AI Mentor Provider Strategy | Provider-independent `LLMProvider` + Pydantic + atomic DB cap | Approved |
| ADR-12 | MVP Compute & Orchestration | 3-Tier Multi-VM setup (Control, Workspace, Eval) without Kubernetes | Approved |
| ADR-13 | Account identity and API authentication | Normalized email as Django username and future Simple JWT | Approved |

---

## ADR-01: Backend Architecture & Real-Time Layer

- **Simple Takeaway:** Build one well-organized Django project (`Modular Monolith`) that handles both REST APIs and WebSockets, instead of splitting everything into multiple backend services.
- **Chosen Approach**: Django Modular Monolith using DRF for REST and **Django Channels (Uvicorn ASGI + Redis)** for WebSockets (`xterm.js` + live submission updates).
- **Layout clarification (27 December 2026)** — The [approved structure](PROJECT_STRUCTURE.md) keeps one project. Future apps sit beside `manage.py`. The new names are `users` (formerly `accounts`), `labs` (formerly `curriculum`) and `progress` (formerly `gamification`). `attempts` owns lab attempts separately from `workspaces`. `core`, `submissions` and `mentor` retain their roles.
- **Why Chosen**: Maximum speed for a solo developer—one Python codebase, shared database transactions, built-in Django Admin for lab reviews, and clean `services.py` boundaries between modules.
- **Alternatives Considered**: (1) *Microservices* (too much boilerplate and distributed debugging for MVP); (2) *FastAPI everywhere* (loses Django Admin & mature ORM/migrations); (3) *Separate Go WebSocket server* (unneeded second language at 20–100 users).
- **Trade-offs**: Python ASGI WebSockets use more memory per socket than Go, and engineers must respect module boundaries.
- **Future Migration Path**: When concurrent terminal streams pass ~1,000–2,000, extract only the stateless terminal WebSocket relay into a lightweight Go edge gateway while keeping auth and business rules in Django.

---

## ADR-02: Untrusted Code Isolation (`RuntimeAdapter`)

- **Simple Takeaway:** Bare Docker shares the server's Linux kernel, which is risky for stranger code. Production uses **gVisor (`runsc`)** as an additional isolation layer behind `RuntimeAdapter` so we can upgrade to Firecracker microVMs later.
- **Chosen Approach**: Abstract container control behind `RuntimeAdapter`: **Hardened Docker** locally on your laptop; **gVisor (`runsc`)** + non-root UID + dropped capabilities + read-only rootfs + blocked internet in production.
- **Why Chosen**: gVisor intercepts Linux syscalls in a safe Go user-space kernel without requiring expensive bare-metal servers or nested virtualization.
- **Alternatives Considered**: (1) *Bare Docker* (too easy for Linux kernel exploits to break out); (2) *Firecracker MicroVMs* (a separate guest kernel, but requires virtualization support and custom kernel/rootfs tooling too heavy for MVP); (3) *Browser WebContainers* (poor fit for consistent server-side Django and browser grading).
- **Trade-offs**: Measure gVisor filesystem and syscall overhead for `vite` and `chromium` (explicitly tested in Phase 4 & 8).
- **Future Migration Path**: Write `FirecrackerRuntimeAdapter` implementing the same `RuntimeAdapter` methods without modifying Django or React.

---

## ADR-03: Workspace File Persistence & Source of Truth

- **Simple Takeaway:** While you are coding, your container's `/workspace` folder is the single source of truth; when you go idle or switch labs, we archive it to S3 for 14 days.
- **Chosen Approach**: Monaco writes directly to the container's `/workspace` via the Host Agent; terminal and dev servers read the exact same files. Idle stops and submissions archive `/workspace` (`.tar.zst`) to S3 (14 days for recovery and 90 for submissions).
- **Why Chosen**: Zero "split-brain" sync conflicts between PostgreSQL text rows and files created by terminal commands (`django-admin startapp`), with recovery from the last verified archive. A host failure can lose newer changes.
- **Alternatives Considered**: (1) *Saving every file edit in Postgres* (bloats DB, breaks when terminal commands generate files); (2) *Shared NFS mounts across VMs* (poor Node/Python small-file performance and cross-user risk).
- **Trade-offs**: Requires fast `.tar.zst` pack/unpack (1–3 seconds when skipping `node_modules`/`.venv`) and 1.5s debounced autosave from Monaco.
- **Future Migration Path**: Add container file-watcher push notifications (`watchfiles`) and local NVMe copy-on-write ZFS/overlayfs snapshots.

---

## ADR-04: Live Preview Routing & Origin Safety

- **Simple Takeaway:** Each learner's running app preview gets its own subdomain (`https://<token>.preview.devlaunch.dev`), giving Vite and Django root paths and a separate browser origin.
- **Chosen Approach**: Wildcard subdomain routing via **Caddy**, verifying ownership on every request using `forward_auth` → Django `GET /internal/preview-auth`.
- **Why Chosen**: Separates app and preview DOM access while preserving root URLs. Host-only cookies, CSRF and exact origin checks are essential because the hosts still share a site.
- **Alternatives Considered**: (1) *Subpath proxy `/preview/{id}/`* (XSS cookie risk + breaks Vite/Django asset paths); (2) *Random public host ports* (blocked by corporate firewalls, hard to secure with TLS).
- **Trade-offs**: Requires wildcard DNS + DNS-01 wildcard TLS in production (and `*.preview.localhost` locally).
- **Future Migration Path**: Scale preview proxying independently onto dedicated edge proxy instances (Envoy/Caddy).

---

## ADR-05: Isolated Evaluation Engine

- **Simple Takeaway:** Grading uses a dedicated worker and disposable offline sandbox. Official tests are mounted read-only. Read access and in-process interference remain open risks.
- **Chosen Approach**: Dedicated `evaluation-engine` Celery worker VM with zero Postgres/LLM secrets; boots `--network=none` gVisor containers mounting user snapshots RW and official public+hidden tests RO, returning HMAC-signed scorecards.
- **Why Chosen**: Protects the official mount against edits and separates the worker from database and AI credentials. This alone cannot establish score integrity.
- **Alternatives Considered**: (1) *Running tests inside learner's workspace* (trivial to cheat or read hidden assertions); (2) *Giving Eval Worker direct DB access* (unnecessary blast radius).
- **Trade-offs**: Adds ~2–6 seconds per unit grading run (and ~8–20s for Playwright) due to clean container boot & archive extraction.
- **Future Migration Path**: Autoscale `evaluations` and `evaluations_playwright` worker pools independently based on Redis queue depth.

---

## ADR-06: Pre-Baked Versioned Docker Images

- **Simple Takeaway:** Libraries (`node_modules`, `.venv`) are baked into Docker images ahead of time to target starts under 5 seconds and containers need zero internet access.
- **Chosen Approach**: Pre-build versioned React & Django images containing all lab dependencies; block outbound internet in running containers.
- **Why Chosen**: Eliminates 60s+ `npm install`/`pip install` waits, removes npm/PyPI outages, and reduces opportunities for outbound abuse.
- **Alternatives Considered**: *Installing dependencies live when user opens lab* (slow, flaky, requires internet access inside untrusted containers).
- **Trade-offs**: Slightly larger image storage; learners work within pre-installed dependencies in MVP.
- **Future Migration Path**: Add an allowlisted internal registry cache (`Verdaccio` / `devpi`) if future labs teach package installation.

---

## ADR-07: Cookie Authentication & Single-Use WS Tokens

**Partially superseded by [ADR-13](#adr-13-email-login-and-simple-jwt).** The original session approach below remains applicable to Django Admin. Keep browser CSRF safeguards and the separate socket and preview protections.

- **Simple Takeaway:** Login tokens live in `HttpOnly` cookies (invisible to JS), paired with CSRF protection and 30-second one-time tickets for WebSockets.
- **Chosen Approach**: Django session auth in `HttpOnly`, `Secure`, `SameSite=Lax` cookies + `X-CSRFToken` + Redis-burned 30s `ws_token`s + scoped preview cookies.
- **Why Chosen**: Limits direct session cookie reads by scripts. Active sockets and preview grants require explicit revocation.
- **Alternatives Considered**: *JWT stored in browser `localStorage`* (vulnerable to XSS exfiltration).
- **Trade-offs**: Works cleanest with same-origin `/api/v1` routing behind Caddy.
- **Future Migration Path**: Add Google OAuth2 in post-MVP issuing the exact same `HttpOnly` session cookie.

---

## ADR-08: Git-Versioned Labs & Immutable `LabVersion`s

- **Simple Takeaway:** All 40 labs live in Git, must prove "starter fails + solution passes" in CI, and pin active learners to the version they started on.
- **Chosen Approach**: `lab-content/` Git bundles validated by Pydantic + CI test runs, human-reviewed (`draft` → `in_review` → `published`), and synced to immutable `LabVersion` rows.
- **Why Chosen**: Fits the Antigravity repository-extraction workflow cleanly with Git history and prevents lab updates from breaking active learners.
- **Alternatives Considered**: *Live browser WYSIWYG DB edits* (hard to review diffs or validate starter/solution code automatically).
- **Trade-offs**: Publishing edits requires running the sync pipeline.
- **Future Migration Path**: Build an internal web authoring UI that submits Git PRs into the exact same validation pipeline.

---

## ADR-09: Frontend State Split & Default Test Runners

- **Simple Takeaway:** Keep your exact preferred React + Tailwind + Monaco + `xterm.js` stack, adding tiny `Zustand` for IDE tabs/panes and defaulting to `Vitest` for fast React tests.
- **Chosen Approach**: TanStack Query for server data + Zustand for transient IDE state; **Vitest** default for React (Jest supported when needed), **Pytest** for Django, **Playwright** only on flagged UI labs.
- **Why Chosen**: Avoids mixing high-frequency typing/tab UI state into React Query caches; Vitest boots dramatically faster than Jest with Vite.
- **Alternatives Considered**: *Redux Toolkit* (unneeded boilerplate); *Jest everywhere* (slower ESM/TS config).
- **Trade-offs**: One tiny extra dependency (`zustand`, ~1 kB).
- **Future Migration Path**: Easily supports multi-pane editors or custom IDE plugins later.

---

## ADR-10: PostgreSQL 16 + Redis 7

- **Simple Takeaway:** PostgreSQL stores the rules for one active workspace row, five successful hints and one completion award per user and lab; Redis handles fast queues, WebSockets, rate limits, and locks.
- **Chosen Approach**: PostgreSQL 16 (transactions + partial unique indexes) + Redis 7 (Celery broker, Channels layer, rate limiting, `ws_token`s, locks).
- **Why Chosen**: Transactions and constraints protect durable state even when a Redis lock expires. Hosts still need reconciliation.
- **Alternatives Considered**: *NoSQL/MongoDB* (poor fit for relational ledger and strict cross-table constraints).
- **Trade-offs**: Requires tuning connection limits under ASGI (`PgBouncer` if connections scale high).
- **Future Migration Path**: Add Postgres read replicas for analytics and split broker Redis vs. cache Redis at higher traffic.

---

## ADR-11: Provider-Independent AI Mentor

- **Simple Takeaway:** Swap cleanly between OpenAI, Claude, or Gemini, validate responses with Pydantic, scrub user secrets before sending, and never waste a hint when the AI errors out.
- **Chosen Approach**: `LLMProvider` adapter + Pydantic v2 structured `MentorHintResponse` + atomic Postgres quota (`status='succeeded'` only).
- **Why Chosen**: Avoids vendor lock-in, ensures uniform hint UI formatting, and treats learners fairly during provider outages.
- **Alternatives Considered**: *Direct client-side LLM calls* (leaks API keys and allows tampering with the 5-hint cap).
- **Trade-offs**: Full-response Pydantic validation adds slight wait vs. unvalidated streaming (kept snappy using fast models + 6k token caps).
- **Future Migration Path**: Add smart AST/symbol search for larger repos and tier models by hint difficulty.

---

## ADR-12: Simple 3-Tier VM Topology (No Kubernetes)

- **Simple Takeaway:** Run 3 clean VM roles + Managed DB/S3 using Docker Compose & Ansible—fast to deploy for a solo founder and easy to expand.
- **Chosen Approach**: 1 Control Plane VM + Managed Postgres + S3 + 1–2 Workspace VMs + 1 Evaluation VM.
- **Why Chosen**: Targets 20–100 concurrent workspaces across distinct trust zones with modest operational complexity. Capacity requires measurement.
- **Alternatives Considered**: (1) *Single all-in-one VM* (unsafe—untrusted code could starve or compromise Postgres); (2) *Kubernetes (EKS/GKE)* (overkill for solo-dev MVP).
- **Trade-offs**: Scaling adds VMs via Ansible/Terraform rather than auto-binpacking pods.
- **Future Migration Path**: Move Workspace/Eval pools to ECS, Fly Machines, or Kubernetes once concurrent workspaces exceed 300–500+.

---

## ADR-13: Email login and Simple JWT

**Approved 29 December 2026.** This replaces the API session choice in [ADR-07](#adr-07-cookie-authentication--single-use-ws-tokens). Django Admin retains sessions. Socket tickets and isolated preview grants stay separate.

Use the built-in User and standard authentication backend. Store one normalized email in both account fields. This uses the existing username uniqueness constraint and avoids a second user model, manager or authentication backend. The trade-off is the 150-character username limit and its restricted character set. Unmodified Django tools require operator discipline. Follow the [normalization, concurrency and verification rules](API_CONTRACT.md#identity-decisions-before-registration).

Use Simple JWT in the future authentication module. Define token lifetime, delivery, rotation, logout and reset invalidation before implementing it. Step 4 applies only the account and profile schema.
