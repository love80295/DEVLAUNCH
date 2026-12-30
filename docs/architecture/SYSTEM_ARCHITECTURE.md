# DevLaunch — System Architecture

[Guide](../README.md) · [Glossary](GLOSSARY.md) · [Review and open decisions](ARCHITECTURE_REVIEW_REPORT.md)

---

## 1. One action crosses three server roles

**Simple explanation.** A learner can run an entire Django application here. DevLaunch itself also uses Django. Keeping these two applications separate is essential. The platform knows who Alex is and owns the XP ledger. Alex's app can change a practice database inside its sandbox.

```mermaid
flowchart TB
    UI["React IDE"] -->|HTTPS and WSS| Edge
    Frame["Preview iframe"] -->|lab host| Edge
    subgraph CP["Control VM"]
        Edge["Caddy"] -->|API, socket, preview check| Web["Django ASGI"]
        Web <--> Broker["Redis"]
        Broker <--> Tasks["Control Celery and Beat"]
    end
    Web --> DB[(Managed PostgreSQL)]
    Tasks --> DB
    Tasks --> Mail["Email provider"]
    Web --> AI["LLM provider"]
    subgraph W["Workspace VM"]
        Agent["Host agent"] --> Live["Learner sandbox"]
    end
    subgraph E["Evaluation VM"]
        Worker["Celery worker"] --> Grade["Offline grading sandbox"]
    end
    Web <-->|private commands and terminal| Agent
    Edge -->|authorized preview| Agent
    Broker -->|evaluation jobs| Worker
    Worker -->|signed result| Web
    Agent <-->|starter and snapshots| Objects[(Private storage)]
    Worker -->|read snapshot and tests| Objects
```

The upper services authenticate, store progress and send messages. The two lower machines contain separate sandboxes. Only their trusted agents handle storage links. The grading **container** has no external network. Its **host** needs restricted connections to the queue, storage and callback.

### Follow a submit request between services

```mermaid
sequenceDiagram
    participant UI as IDE
    participant D as Django
    participant A as Host agent
    participant Q as Redis
    participant E as Evaluator
    UI->>D: Submit owned attempt
    D->>A: Capture saved files
    A-->>D: Object key, size and checksum
    D->>D: Commit queued submission
    D->>Q: Publish after commit
    D-->>UI: 202 and submission ID
    Q->>E: Deliver versioned job
    E->>D: Signed scorecard
    D-->>UI: Notify after commit
```

The browser waits for a durable submission ID. Grading can take much longer, so the browser follows the job by socket or reads it again over HTTP. A lost notification cannot undo a committed result.

## 2. Every Component Explained Clearly

### 2.1 The Browser App (`frontend/`)
- **What it is**: A fast React + TypeScript single-page app built with Vite, Tailwind CSS, and `shadcn/ui`.
- **How it handles data cleanly**:
  - **TanStack Query** manages all server data (login status, lab catalogue, submissions, XP, AI chat history).
  - **Zustand** manages fast local IDE UI state (which file tabs are open, unsaved edits while typing, split-pane widths).
```mermaid
flowchart TD
    Router["Router and auth guard"] --> List["Catalogue and dashboard"]
    Router --> IDE["Lazy-loaded workspace page"]
    List --> Cache["TanStack Query"]
    IDE --> Cache
    IDE --> State["Zustand tabs and unsaved buffers"]
    State <--> Editor["Monaco editor"]
    Cache --> HTTP["API client with CSRF"]
    IDE --> Shell["xterm.js and Channels socket"]
    IDE --> Frame["Separate preview iframe"]
```

A refetch can update the lab title while Alex is typing. Keeping unsaved text in the editor prevents a cache refresh from discarding that text. Scope tabs to a workspace and clear private state on logout.

**The three IDE tools**
  - **Monaco Editor** (code editor) + **xterm.js** (interactive terminal) are lazy-loaded only when you actually open a lab so the homepage stays super fast.
  - **Preview `<iframe>`** loads the learner's running app from a separate preview domain (`https://<token>.preview.devlaunch.dev`).

### 2.2 Caddy Edge Proxy (The Traffic Gatekeeper)
- **What it is**: A single lightweight reverse proxy sitting in front of our server that automatically handles HTTPS certificates (`TLS`) and routes traffic:
  1. Regular requests (`/api/*` and `/ws/*`) go straight to our **Django** server.
  2. Live Preview requests (`*.preview.devlaunch.dev`) pause for a split second so Caddy can ask Django (`GET /internal/preview-auth`): *"Does this browser user actually own this running container?"* If yes, Caddy forwards the page and Vite hot-reload WebSocket through the host agent to the authorized lab port.

### 2.3 Django backend (`backend/` — Modular Monolith)
The [project package](PROJECT_STRUCTURE.md) is `backend/backend/`. The eight planned apps will sit beside `backend/manage.py` and share one deployment and database transaction boundary.

```mermaid
flowchart TB
    API["DRF views and Channels consumers"] --> Auth["users"]
    API --> A["attempts"]
    API --> W["workspaces"]
    API --> M["mentor"]
    API --> S["submissions"]
    W --> A
    A --> L["labs"]
    M -->|owned file reads| W
    S -->|snapshot| W
    S -->|first pass| G["progress"]
    S --> C["core utilities and audit"]
```

Arrows show selected Python calls inside one backend. For example, `submissions` asks `workspaces` for a snapshot and `progress` for a reward. All modules can use core utilities. No internal HTTP hop is necessary for these calls.

Each module owns its tables and exposes Python functions through `services.py`.
1. **`core`**: Shared utilities—health check (`/api/v1/health`), Redis distributed locks, S3 presigned URL helper, rate limiters, and `AuditLog`.
2. **`users`**: Django User with a one-to-one `UserProfile`. Signup, verification and password reset are planned. Future API login uses [normalized email and Simple JWT](API_CONTRACT.md#identity-decisions-before-registration). Django Admin retains session login. Earlier browser session examples need updated token transport details.
3. **`labs`**: Tracks (`react`, `django`), Labs, immutable `LabVersion` snapshots, Git sync command, and Admin/Reviewer publishing workflow.
4. **`attempts`** owns `LabAttempt`, pins the selected lab version and tracks attempts through completion or reset.
5. **`workspaces`**: Enforces the **1 active workspace per user** rule, assigns containers to the least-busy Workspace VM, proxies File Editor saves, bridges `xterm.js` terminal WebSockets via **Django Channels (ASGI)**, and runs the 20-min idle sleep & 14-day snapshot cleanup jobs.
6. **`submissions`**: Packages submission snapshots, puts grading jobs on the Redis queue, receives signed grading scorecards (`POST /internal/evaluations/{id}/result`), pushes live updates over WebSocket, and handles stuck jobs.
7. **`mentor`**: Atomically enforces the **5 AI hints per attempt** cap in PostgreSQL, blocks sensitive paths and screens for keys before sending code to the LLM, formats progressive hints (Level 1→5) with **Pydantic v2**, and lets you swap between OpenAI, Anthropic, or Google Gemini.
8. **`progress`** records completions, credits XP **once per lab** on first pass, updates streaks, unlocks badges and provides the leaderboard.

### 2.4 Workspace Host Agent (`workspace-engine/`)
- **What it is**: A small Python FastAPI service running on each dedicated Workspace VM.
- **Why it exists**: Django runs on the Control Plane VM (where secrets live), while user containers run on Workspace VMs. When Django needs to open a container, read/save a file, attach a terminal shell, or archive a backup to S3, it sends a secure private-network call to `workspace-engine`.
- **How it protects the server**: Uses a `RuntimeAdapter` wrapper—using hardened Docker on your laptop (`DockerRuntimeAdapter`) and **gVisor (`runsc`)** in production (`GVisorRuntimeAdapter`) with zero root access, CPU/RAM/PID caps, and blocked internet access.

### 2.5 Isolated Evaluation Worker (`evaluation-engine/`)
- **What it is**: A dedicated Celery worker running on an isolated Evaluation VM that listens only to `evaluations` (fast unit tests) and `evaluations_playwright` (browser UI tests).
- **Why it uses limited credentials**: A worker compromise could affect grades. Keeping database and AI credentials off this VM limits the damage. The worker downloads the user's code and official tests using short-lived 5-minute S3 URLs, runs tests inside a `--network=none` gVisor container, destroys the container, and posts back a signed JSON scorecard.

---

## 3. How Every Communication Path Works

| Connection | How They Talk | How It Stays Safe |
|---|---|---|
| Browser → API (`/api/v1/*`) | HTTPS JSON | `HttpOnly` login cookie + `X-CSRFToken` header |
| Browser → Terminal (`/ws/*`) | WebSocket (`WSS`) | 30-second one-time ticket (`ws_token`) burned in Redis on connect |
| Browser → Live Preview | `*.preview.<domain>` | Separate browser origin + Caddy checks owner via `/internal/preview-auth` |
| Django → Workspace VM | Private VPC HTTPS/WSS | Private network only + TLS plus signed requests or mutual TLS |
| Django ↔ Evaluation VM | Redis Queue + Callback | Eval VM only sees eval queues + sends HMAC-signed score back |
| Workspace / Eval VM → S3 | HTTPS | 5-minute presigned URLs for just that single file (no master S3 key!) |
| Django → AI Provider | HTTPS | Server-side API key + limited context and best-effort redaction |

---

## 4. Trade-offs and scale

- **Channels and Uvicorn** let Django handle long-lived terminal connections alongside DRF requests. Blocking file or runtime calls can stall other sockets. Delegate those operations to the agent and bound queues and timeouts.
- **Vitest** fits Vite projects. Keep Jest for source projects that need it. Playwright adds browser fidelity at a higher memory cost.
- **Beta target** is 20–100 concurrent workspaces. Start with the [deployment estimates](DEPLOYMENT_ARCHITECTURE.md), measure a mixed workload and admit only tested capacity. Add workspace nodes for active labs or evaluation workers for growing queue waits.
- **Later options** include Firecracker behind the adapter and a separate terminal relay if measured connection load requires it. Both need new operational and compatibility tests.
