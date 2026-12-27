# DevLaunch — Deployment Architecture (`DEPLOYMENT_ARCHITECTURE.md`)

[Guide](../README.md) · [Glossary](GLOSSARY.md) · [Review and open decisions](ARCHITECTURE_REVIEW_REPORT.md)

---

## 1. Deployment in Plain English ("3 Simple Server Roles")

You do **not** need Kubernetes, service meshes, or dozens of microservices for launch.
- **On your laptop (`local`)**: The planned full stack (`docker compose up`) starts PostgreSQL, Redis, MinIO (local S3), Caddy, Django, Celery, Workspace Engine, and Evaluation Engine all together.
- **In the cloud (`staging` & `production`)**: We separate servers into **3 clear roles** so untrusted learner code never sits on the same machine as your database or AI keys:
  1. **Control Plane VM (1 machine)**: Runs Caddy (HTTPS proxy), the built React website, Django API/WebSockets, and Redis. Talks to **Managed PostgreSQL** and **S3 Object Storage**.
  2. **Workspace VMs (1–2 machines)**: Runs **gVisor (`runsc`)** coding containers with an initial estimate of 30–50 active labs per VM.
  3. **Evaluation VM (1 machine)**: Isolated machine running grading containers (`pytest`, `vitest`, `playwright`) without external container networking or DB credentials. The host needs scoped network access.

---

```mermaid
flowchart TB
    DNS["Wildcard DNS"] -.-> Edge
    Client["Browser"] -->|HTTPS or WSS| Edge
    subgraph VM["Public edge on control VM"]
        Edge["Caddy and static SPA"] --> Django["Uvicorn and Django"]
        Django <--> R["Redis"]
        R <--> Jobs["Control worker and Beat"]
    end
    Django --> PG[(Managed PostgreSQL)]
    Jobs --> PG
    Jobs --> Mail["Mail service"]
    Django --> Mentor["AI service"]
    Edge -->|private preview| W["Workspace VM pool"]
    Django -->|private agent API| W
    R -->|restricted queues| E["Evaluation VM"]
    E -->|signed callback| Django
    W <--> S3[(Object storage)]
    E --> S3
```

DNS points browsers at the edge. Caddy terminates TLS and forwards requests. Django and the control worker access PostgreSQL. Only trusted agents and workers handle storage credentials or scoped URLs. Private machines have no public lab ports.

## 2. Comparing Our 3 Environments

| Environment | Used For | Container Sandbox | Server Layout |
|---|---|---|---|
| **Local Dev** | Daily coding on macOS / Linux | Hardened Docker (`DockerRuntimeAdapter`) | Single `docker-compose.yml` (includes MinIO for S3 + Mailpit for emails). |
| **Staging** | Final QA, gVisor testing, and load testing before release | **gVisor (`runsc`)** (`GVisorRuntimeAdapter`) | Mirrors production (smaller VMs + Managed DB/S3) so we catch Linux/gVisor quirks early. |
| **Production** | Open Free Beta (20–100 concurrent active workspaces) | **gVisor (`runsc`)** on dedicated VMs | 1 Control VM + Managed Postgres + S3 + 1–2 Workspace VMs + 1 Evaluation VM. |

---

## 3. Infrastructure Sizing, Networking & Secrets

### 3.1 Recommended MVP Sizing (20–100 Concurrent Active Labs)
- **Control Plane VM** (~4 vCPU / 8–16 GB RAM): Hosts Caddy (auto wildcard TLS via DNS-01), React static bundle, Uvicorn ASGI workers, Control Celery worker + Beat, and Redis 7 (with AOF persistence).
- **Workspace Node VMs** (1–2 VMs, ~16 vCPU / 64 GB RAM SSD each): Runs Linux LTS + Docker + **gVisor (`runsc`)** + `workspace-engine` Host Agent, with all React/Django lab base images pre-pulled on deploy. At 50 workspaces, the 768 MB limits add up to 38,400 MB before host overhead. Fifty simultaneous one-core bursts exceed 16 vCPUs. Measure CPU contention, memory, disk I/O and shell latency. Neither the earlier 250–400 MB average nor the 50–65 density estimate is verified.
- **Evaluation Node VM** (1 VM, ~8 vCPU / 16 GB RAM): Runs `evaluation-engine` Celery worker (`6` fast unit-test slots + `2–3` heavier Chromium Playwright slots).
- **Managed PostgreSQL 16** (~2–4 vCPU / 4–8 GB RAM): Daily automatic snapshots + Point-in-Time Recovery (PITR).
- **Object Storage (S3 / Cloudflare R2 / DigitalOcean Spaces)**:
  - `devlaunch-artifacts` bucket: `starter/`, `public_tests/`, `hidden_tests/`, `solution/` (private; Control Plane creates 5-minute presigned URLs).
  - `devlaunch-snapshots` bucket: Use separate prefixes and lifecycle cleanup for **14-day** recovery and **90-day** submission objects. Enforce expiry in Django even if physical deletion lags.

### 3.2 Firewall & Private Network Rules
- **Public Internet**: Only ports `80` and `443` on the Control Plane VM (Caddy) are open to users (SSH locked to admin IP/VPN).
- **Private VPC Network**:
  - Control Plane ↔ Workspace VMs (Host Agent & preview forwarding) communicate **only** over private VPC IPs.
  - Control Plane ↔ Evaluation VM (Redis TLS with strict ACLs limited to `evaluations` / `evaluations_playwright` queues + `POST /internal/evaluations/*/result` callback) communicate **only** over private VPC IPs.
  - PostgreSQL accepts connections **only** from the Control Plane VM—never from Workspace or Evaluation VMs.
- **Container Egress Firewall**: Workspace containers cannot reach `0.0.0.0/0` or cloud metadata (`169.254.169.254`); Evaluation containers use `--network=none`.

### 3.3 Where Secrets Live (Zero-Trust Split)
- **Control Plane VM**: Holds `DJANGO_SECRET_KEY`, `DATABASE_URL`, `REDIS_URL`, `S3_ACCESS_KEY/SECRET_KEY`, `LLM_API_KEY`, `EMAIL_PROVIDER_API_KEY`, `WORKSPACE_AGENT_HMAC_SECRET`, `PREVIEW_JWT_SIGNING_KEY`, `EVAL_CALLBACK_HMAC_SECRET`.
- **Workspace VM**: Only `WORKSPACE_AGENT_HMAC_SECRET`. *(Zero DB, LLM, or S3 master keys!)*
- **Evaluation VM**: Only `REDIS_EVAL_BROKER_URL` (queue-restricted), `CONTROL_PLANE_INTERNAL_URL`, and `EVAL_CALLBACK_HMAC_SECRET`. *(Zero DB, LLM, or S3 master keys!)*

---

## 4. Logging, Monitoring & Backups

- **Structured JSON Logs**: Every service logs JSON tagged with `request_id`, `user_id`, `workspace_id`, and `submission_id` (shipped to Grafana Loki / Vector).
- **Errors & Metrics**: **Sentry** catches React & Django crashes; **Prometheus + Grafana** (`Node Exporter`, `cAdvisor`, `django-prometheus`) watches VM RAM/CPU and queue delays.
- **Critical Alerts**: Workspace VM RAM >85% or disk >80%; evaluation `infra_error` >2%; queue wait >60s; LLM error spike or 80% daily AI budget alert.
- **Backups & Disaster Recovery**: Managed Postgres daily snapshots + PITR; Git (`lab-content/`) backs up all lab content; after host loss only a verified, unexpired recovery object can restore files. Work since the last backup can be lost, including an entire first session.

---

## 5. Scaling Strategy & Cost Drivers

### When to Add Capacity
- **Add another Workspace VM**: When peak RAM on existing Workspace VMs crosses 70%.
- **Add another Evaluation Worker**: When grading wait time (p95) crosses 10 seconds.
- **Upgrade Postgres / add PgBouncer**: When DB CPU crosses 60%.

### What Drives Monthly Cloud Cost (Without Guessing Prices)
1. **Peak Concurrent Workspaces**: Drives Workspace VM count (controlled tightly by our 1-workspace/user rule + 20-minute idle sleep).
2. **Playwright Grading Volume**: Headless Chromium tests need extra RAM/CPU on the Eval VM.
3. **AI Mentor Token Volume**: Depends on model tier & active users (strictly capped by 5 hints/attempt + ~6k input tokens and a proposed daily cap).
4. **S3 Storage & Bandwidth**: Using Cloudflare R2 or same-region S3/Spaces may reduce transfer costs. Compare storage, requests and transfer rates before choosing.

---

## 6. Known Bottlenecks & Simple Fixes

| Potential Bottleneck | How We Prevent It |
|---|---|
| Slow first container boot (>30s) pulling Docker images | Pre-pull every `LabVersion.runtime_image_tag` onto Workspace/Eval VMs during deploy. |
| Huge workspace backup archives slowing Stop/Submit | Server-enforced exclusions skip `node_modules`/`.venv`/`.git` with a 25 MB compressed limit. |
| Too many Playwright runs crashing Eval VM | Route Playwright labs to a separate `evaluations_playwright` queue with `2–3` concurrent max workers. |
| Slow file/Docker calls blocking Django WebSockets | Use async `httpx` / `aioboto3` or offload heavy work to the Host Agent. |

---

## 7. Unresolved Infrastructure Decisions

1. **Cloud & DNS Provider**: Exact cloud host (e.g., AWS, DigitalOcean, Hetzner) and DNS provider for Caddy DNS-01 wildcard SSL (e.g., Cloudflare) will be finalized prior to Phase 8.
2. **Final VM Instance Sizes**: Calibrated from Phase 8 staging load tests targeting 20–100 concurrent active workspaces.

## 8. Release and recovery checklist

- **Phases 1–3.** Keep development data and credentials separate. Start only the services already built. Pin artifact checksums and image digests, pre-pull images and retain older versions needed by active attempts. Scope storage links to a single key and operation. [S3 presigned URLs](https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html) can be reused before expiry, so protect against overwriting accepted objects.
- **Phases 4–5.** Provide an isolated Linux test host early for `runsc` and quota checks. Test Vite and SQLite, then Pytest and later Chromium. Verify the agent's private route and a worker's real broker permissions. [Docker's none network](https://docs.docker.com/engine/network/drivers/none/) permits loopback within the sandbox, supporting browser checks without external access.
- **Phases 6–7.** Use separate provider keys and a fake provider for load tests. Trace a synthetic first pass from request ID to ledger row with redacted logs. Check queue age, deduplication and provider spend.
- **Phase 8.** Configure wildcard DNS and DNS-01 credentials with minimal privileges. Validate TLS renewal, alerts and backup restores on staging. Test at 20 then 50 concurrent workspaces before attempting 100 on comparable hardware. Cap admissions at demonstrated capacity. A smaller staging host cannot certify a larger deployment.
- **Rollout.** Drain hosts before replacement, verify snapshots, deploy compatible changes and smoke-test one submission. Roll back to a known-good image if checks fail. Avoid irreversible schema changes during rollout. Reconcile queued jobs, stale sockets, host inventories and storage pointers after restore.

A single control VM is a shared failure point. An evaluation outage delays grades while editing may continue. Test both failures, including loss of Redis tickets and queue messages. Agree on maximum data loss and recovery time before inviting learners. Scaling thresholds above are investigation triggers. Pooling database connections alone will not fix slow queries.
