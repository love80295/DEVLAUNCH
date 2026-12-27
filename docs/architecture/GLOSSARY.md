# DevLaunch glossary

[Guide](../README.md) · [Review](ARCHITECTURE_REVIEW_REPORT.md)

## The learner's records

| Term | Meaning in DevLaunch |
|---|---|
| Track, lab, version | Django is a track. Fixing repeated database queries is one lab. Version 1 freezes the task, bundles and runtime settings. |
| Version pinning | An attempt keeps its version even if an admin publishes version 2. |
| Attempt | A period of practice with a shared hint budget. Failing a submission does not restart it. |
| Workspace | The saved identity of a coding environment. Its running container can be replaced. |
| Snapshot | A compressed copy of eligible files at a moment in time. Shell processes and unsaved browser text are outside it. |
| Submission | One frozen copy sent for grading, with a status and possibly a scorecard. |
| Evaluation engine | Worker and sandbox that run official tests on a submission away from the live IDE. |
| Public and hidden tests | Public cases help learners debug. Hidden cases check additional criteria. Read-only access alone cannot keep tests confidential. |
| XP ledger | A history of experience point awards. The profile total is a cached sum. |
| N+1 queries | One query loads the list and N extra queries fetch related data, such as one author per post. |

## Components and communication

| Term | Meaning in DevLaunch |
|---|---|
| Architecture Decision Record (ADR) | A record of a choice, alternatives, costs and status. A proposed change needs approval. |
| Modular monolith | One Django application split into modules with distinct responsibilities. A submission can call rewards in one database transaction. |
| Control plane | Trusted services that authenticate users, schedule work and record results. |
| SPA, IDE | A single-page app updates the browser without full reloads. Its integrated development environment joins editor, terminal and preview. |
| DRF, REST | Django REST framework exposes resources such as attempts through HTTP methods and JSON. |
| ASGI, Uvicorn | Python's asynchronous server interface and the server that uses it to deliver HTTP and socket events to Django applications. |
| WebSocket, WSS | An ongoing two-way connection. WSS encrypts it so a keypress and shell output can travel securely. |
| Django Channels | Routes socket events to Python handlers called consumers. A channel layer relays events across server processes. |
| PTY | A pseudo-terminal. The shell sees a terminal with a size and input stream while xterm.js draws the screen. |
| Reverse proxy, Caddy | A front server that accepts traffic and forwards it to an approved destination. `forward_auth` asks Django for permission first. |
| HMR | Hot module replacement. Vite updates the preview after a save through a separate development socket. |
| Redis | Fast in-memory service used for queues, throttles, locks, tickets and Channels messages. |
| Celery, broker, Beat | Celery workers perform background jobs. Redis is the broker carrying messages. Beat schedules recurring work such as idle checks. |
| Workspace manager | Django's workspace module chooses a host and enforces policy. Its host agent performs local runtime operations. This is a responsibility shared by two components. |
| RuntimeAdapter | Common operations for creating, inspecting and stopping a sandbox. The implementation can vary between laptop and production. |
| Container, image | An image packages tools and dependencies. A container runs a process from that image with its own filesystem view. |
| Sandbox | Constraints on what untrusted code can access, change or consume. |
| gVisor, runsc | A sandbox that handles many system calls in a user-space kernel. `runsc` is its container runtime. |
| VM, VPC | A virtual machine hosts services. A virtual private cloud provides private networking between machines. |
| Object storage, S3 | Stores files by key. PostgreSQL records which snapshot key belongs to which submission. |
| Presigned URL, TTL | A link authorizing a particular storage operation until it expires. Time to live is the validity interval. Protect the link as a secret. |
| LLMProvider, Pydantic | The adapter sends a prompt to a language model. Pydantic checks the returned fields and types. Correct structure cannot guarantee good advice. |
| Token | In a prompt, a chunk of text used for budgeting. In authentication, a credential such as a one-use socket ticket. |

## Correctness, security and operations

| Term | Meaning in DevLaunch |
|---|---|
| Primary key, FK, UUID | A primary key identifies a row. A foreign key references a related row. A UUID is a possible identifier format. Ownership still needs checking. |
| Transaction, row lock | A transaction commits related writes together or rolls them back. A row lock makes competing updates wait. |
| Partial unique index | Rejects a duplicate only for rows matching a condition, such as active workspaces. |
| Idempotency | Replaying one submission request with the same key returns the same job. A new intentional retry uses a new key. |
| Race condition | Timing changes an outcome, for example two tabs both trying to claim the fifth hint. |
| Checksum, digest | A fingerprint used to detect changed bytes against a trusted expected value. |
| HMAC, TLS, mTLS | HMAC authenticates a message using a shared key. TLS protects traffic in transit. Mutual TLS authenticates both peers with certificates. |
| Origin isolation | Browser separation by scheme, host and port. Sibling subdomains can be different origins yet belong to the same site. |
| CSRF, XSS, IDOR | Forged browser actions using cookies, injected scripts executing on a trusted page, and access to another person's resource by ID. Each needs a different defense. |
| Resource quotas, egress | Caps on CPU, memory, processes or storage. Egress means outbound network traffic. |
| CI, E2E | Continuous integration checks changes automatically. An end-to-end test drives a whole user journey. |
| Horizontal scaling | Adding another worker or host so more jobs can run at once. Shared bottlenecks still need measurement. |
| p95 | If startup p95 is eight seconds, roughly 95 of 100 measured starts took at most eight seconds. |
| PITR | Point-in-time recovery restores database state to an earlier moment. Object storage needs its own recovery plan. |
| WAL | SQLite's write-ahead log can contain committed changes that have yet to reach the main file. |

Follow these terms through [one Django lab](PRD.md) or look up their [database relationships](DATABASE_DESIGN.md).
