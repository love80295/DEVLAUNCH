# DevLaunch — Project Structure

[Guide](../README.md) · [Glossary](GLOSSARY.md) · [Review and open decisions](ARCHITECTURE_REVIEW_REPORT.md)

---

## 1. Current scope and planned components

The repository currently contains `docs/`, `backend/`, `.gitignore` and `README.md`. Section 3.2 shows the [working backend](../../backend/README.md). Other components in the diagram and trees are future work. A directory boundary organizes code. Separate machines, credentials and network rules enforce isolation.

```mermaid
flowchart LR
    UI["frontend"] -->|HTTP and sockets| D["backend"]
    D -->|private calls| W["workspace-engine"]
    D -->|queued jobs| E["evaluation-engine"]
    L["lab-content"] -->|validated version| D
    I["infrastructure"] -.-> D
    I -.-> W
    I -.-> E
```

Solid arrows show requests or content delivery. Dotted arrows show what infrastructure configures. A browser build must contain only frontend assets. Keep private lab bundles out of its build context.

Everything lives inside **one monorepo (`DevLaunch/`)** so updating an API contract or Pydantic schema across frontend, backend, and workers stays cleanly synchronized—while keeping strict walls between folders:

- **`frontend/`** — Everything the learner sees in their browser (React UI, Monaco editor, `xterm.js` terminal, preview iframe).
- **`backend/`** — The Django brain (Control Plane). Holds the database, login, XP, AI mentor, and permissions.
- **`workspace-engine/`** — Runs **only** on Workspace VMs to manage Docker/gVisor coding containers, files, and terminals.
- **`evaluation-engine/`** — Runs **only** on the isolated Evaluation VM to grade submissions safely.
- **`lab-content/`** — All **40 Git-tracked labs** (20 React, 20 Django) plus the automated validator script.
- **`infrastructure/`** — Docker Compose (for local laptop dev), Caddy configs, cloud provisioning scripts, and monitoring.

---

## 2. Planned repository tree

```text
DevLaunch/
├── docs/
│   ├── README.md                     # Reading order and quick glossary
│   ├── DEVELOPMENT_PROGRESS.md        # Implementation status and checks
│   ├── assets/diagrams/              # Documentation visuals
│   └── architecture/                 # Design documents, glossary and review
├── frontend/                         # React + TypeScript + Vite SPA
├── backend/                          # Django Modular Monolith Control Plane
├── workspace-engine/                 # RuntimeAdapter + Host Agent + Base Images
├── evaluation-engine/                # Isolated Celery Grading Workers + Runners
├── lab-content/                      # 40 Git-versioned Labs + CI Validator CLI
├── infrastructure/                   # Docker Compose, Caddy, Terraform/Ansible, Monitoring
├── .github/workflows/                # Automated CI tests, lab checks & image builds
├── .gitignore                        # Local environments, secrets and build output
├── Makefile                          # Helpful one-line commands (`make up`, `make test`)
└── README.md
```

---

## 3. Detailed Breakdown of Every Folder

### 3.1 `frontend/` — Browser IDE & Platform UI
```text
frontend/
├── public/
├── src/
│   ├── app/                          # Router, QueryClient, AuthContext, App shell
│   ├── api/                          # Typed HTTP wrappers + CSRF token helper
│   │   ├── client.ts, auth.ts, labs.ts, workspaces.ts, submissions.ts, mentor.ts, progress.ts
│   ├── components/
│   │   ├── ui/                       # shadcn/ui buttons, modals, badges, tabs
│   │   ├── layout/                   # Navbar, track shells, auth route guards
│   │   ├── labs/                     # Lab cards, difficulty tags, acceptance checklist
│   │   └── gamification/             # XP progress bar, streak flame, badge cards
│   ├── features/
│   │   ├── auth/                     # Login, Register, Verify Email, Reset Password
│   │   ├── dashboard/                # Learner home, active lab resume card, XP stats
│   │   ├── workspace/                # Code-split IDE (lazy loaded only inside labs)
│   │   │   ├── WorkspacePage.tsx     # Main 3-pane layout
│   │   │   ├── FileTree.tsx          # Create/rename/delete/open files
│   │   │   ├── CodeEditorPane.tsx    # Monaco Editor + tab bar + 1.5s autosave
│   │   │   ├── TerminalPane.tsx      # xterm.js + WebSocket reconnect manager
│   │   │   ├── PreviewPane.tsx       # Isolated *.preview iframe + refresh controls
│   │   │   ├── MentorPanel.tsx       # 5-hint counter, chat, file/error selector
│   │   │   ├── SubmissionPanel.tsx   # Submit button, live WS status, test breakdown
│   │   │   └── workspaceStore.ts     # Zustand store for tabs, dirty flags & split sizes
│   │   └── admin/                    # Internal Lab Reviewer approval queue
│   └── types/                        # TypeScript interfaces matching API_CONTRACT.md
├── tests/                            # Vitest component tests + Playwright E2E tests
├── package.json, tsconfig.json, vite.config.ts
```

### 3.2 `backend/` — Django project

The outer directory is the working directory. The inner package holds project-wide settings and entry points. The two project migrations create [UserProfile](../../backend/users/migrations/0001_initial.py) and [Track](../../backend/labs/migrations/0001_initial.py). Django and Simple JWT supply the other migrations.

```text
backend/
├── .venv/                 # Local only
├── .postgresql/           # Private local data, excluded from Git
├── backend/
│   ├── __init__.py
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
├── core/                  # Health check and tests
├── labs/                  # Track model, Admin, migration and tests
├── users/                 # UserProfile, authentication APIs, Admin and tests
├── manage.py
├── requirements.txt
├── .env                   # Local only, excluded from Git
├── .env.example
└── README.md
```

`core`, `users` and `labs` exist today. The table includes planned responsibilities.

| Directory | Responsibility |
|---|---|
| `backend/core/` | Shared utilities, health checks and audit logging |
| `backend/users/` | DevLaunch profiles linked to Django User and authentication APIs |
| `backend/labs/` | Track management in Django Admin. Labs, lab versions and catalogue APIs are planned. |
| `backend/attempts/` | Lab attempts, pinned versions and attempt lifecycle |
| `backend/workspaces/` | Isolated environments, terminal and preview |
| `backend/submissions/` | Submissions, evaluation dispatch and results |
| `backend/mentor/` | AI conversations and hints |
| `backend/progress/` | XP, completions, achievements and leaderboard |

Keep writes within the owning app. For example, `submissions` calls `progress.services.award_lab_completion_xp()` to record a reward. See [ADR-01](ARCHITECTURAL_DECISIONS.md) for the shared transaction boundary.

### 3.3 `workspace-engine/` — Container Host Agent & Base Images
```text
workspace-engine/
├── agent/                            # Lightweight FastAPI daemon on Workspace VMs
│   ├── app.py                        # Private VPC API (HMAC/mTLS protected)
│   ├── pty_manager.py                # Attaches /bin/bash PTY & relays WebSocket frames
│   ├── file_ops.py                   # Safe file read/write/tree (blocks '..' & symlink escape)
│   ├── snapshot_ops.py               # Archives /workspace -> .tar.zst (max 25 MB) -> S3
│   └── preview_proxy.py              # Routes verified Caddy preview traffic to container port
├── runtime/
│   ├── base.py                       # Abstract RuntimeAdapter interface & ResourceLimits
│   ├── docker_adapter.py             # Hardened Docker adapter (local dev)
│   ├── gvisor_adapter.py             # gVisor (--runtime=runsc) adapter (production)
│   └── seccomp/workspace-seccomp.json
├── images/
│   ├── react-base/Dockerfile         # Non-root user, Node LTS, Vite/React deps pre-baked
│   └── django-base/Dockerfile        # Non-root user, Python 3.12, Django/DRF/SQLite pre-baked
└── pyproject.toml
```

### 3.4 `evaluation-engine/` — Isolated Grading Workers
```text
evaluation-engine/
├── worker/
│   ├── celery_app.py                 # Listens ONLY to eval queues (NO Postgres/LLM access)
│   ├── evaluator.py                  # Boots --network=none box -> mounts snapshot + RO tests
│   ├── sanitizer.py                  # Removes hidden test paths/code; caps logs to 16 KB
│   └── schemas.py                    # Shared Pydantic EvaluationTaskPayload & EvaluationOutput
├── runners/                          # Deterministic runner scripts
│   ├── run_pytest.sh, run_vitest.sh, run_jest.sh, run_playwright.sh
├── images/                           # Pre-baked eval images (eval-react, eval-django, + Playwright)
└── pyproject.toml
```

### 3.5 `lab-content/` — Git-Tracked Curriculum (40 Labs)
```text
lab-content/
├── validator/
│   ├── schema.py                     # Pydantic LabManifest schema (`lab.yaml`)
│   ├── cli.py                        # `devlaunch-lab validate` & sync helpers
│   └── runner.py                     # Proves starter FAILS tests & solution PASSES 100%
├── react/
│   └── 01-taskflow-state-bug/        # (20 React labs total)
│       ├── lab.yaml                  # Metadata, difficulty, XP, runtime, hint guidelines
│       ├── instructions.md           # Learner task brief & expected output
│       ├── starter/                  # Code copied into learner container
│       ├── tests_public/             # Learner-visible tests
│       ├── tests_hidden/             # Server-only tests (NEVER copied to workspace)
│       └── solution/                 # Reference fix (CI & Admin only)
└── django/
    └── 01-queryset-n-plus-one/       # (20 Django labs total)
```

### 3.6 `infrastructure/` — Dev & Production Setup
```text
infrastructure/
├── docker-compose.yml                # One-command local laptop dev stack
├── caddy/
│   ├── Caddyfile.dev                 # Local *.preview.localhost & /api proxy
│   └── Caddyfile.prod                # Production wildcard TLS + forward_auth
├── terraform/                        # Optional cloud VMs, VPC firewall, DB, S3 buckets
├── ansible/                          # Installs Docker + gVisor (runsc) + Host Agent on VMs
└── monitoring/                       # Prometheus/Grafana metrics & log configs
```

## 4. Trace a change before choosing a folder

For a new Django lab, the content author supplies `lab.yaml`, instructions, expected output, starter, public and hidden tests, hint guidelines and solution. The validator checks the bundle. The `labs` app stores the version that `attempts` pins. The agent receives only starter and public assets. Evaluation receives the selected official tests. The solution stays with authorized validation and review.

For a changed result field, start with the [API contract](API_CONTRACT.md). Check the worker's output schema, Django's callback validator, the learner-safe serializer and the frontend result type together. One shared example should pass through all four. Keep the backend independent of worker credentials and avoid importing Django models in either engine.
