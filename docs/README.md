# DevLaunch architecture guide

DevLaunch lets a learner fix a real bug in a React or Django project from a browser. The learner can edit several files, run the app, inspect a preview and ask for five progressive hints per attempt. A separate grading run checks a frozen copy. The first pass of each lab earns XP.

**Module 1, Step 4 · Initial migrations applied and verified.** Follow the [coding standards](CODING_STANDARDS.md). See [development progress](DEVELOPMENT_PROGRESS.md) for verified work and [backend setup](../backend/README.md) to run it. The architecture describes the planned product. Start with the [review report](architecture/ARCHITECTURE_REVIEW_REPORT.md) for decisions that still need approval. The launch target is 20 React and 20 Django labs. Prove the whole journey with one Django lab first.

## Follow a submission

```mermaid
flowchart TB
    UI["Browser IDE"] -->|HTTPS and WSS| API["Caddy and Django"]
    API -->|accounts, attempts, XP| DB[(PostgreSQL)]
    API -->|files and terminal| Agent["Workspace host agent"]
    Agent --> Live["Live lab sandbox"]
    Agent -->|frozen copy| Store[(Private object storage)]
    API -->|job via Redis| Worker["Evaluation worker"]
    Worker -->|fetch copy and official tests| Store
    Worker --> Box["Offline grading sandbox"]
    Worker -->|signed scorecard| API
    API -->|selected and screened context| AI["Mentor provider"]
```

Follow the arrows from the IDE. Django decides who can submit. The agent captures the files. The worker grades that copy even if the learner keeps editing. Only Django can record a pass and award XP. [System design](architecture/SYSTEM_ARCHITECTURE.md) adds preview routing, queues and trust boundaries.

## Reading order

| Step | Document | Question to answer |
|---|---|---|
| 1 | [Product requirements](architecture/PRD.md) | What should a learner experience from signup to first pass? |
| 2 | [System architecture](architecture/SYSTEM_ARCHITECTURE.md) | Which component owns each action? |
| 3 | [Architectural decisions](architecture/ARCHITECTURAL_DECISIONS.md) | Why these choices and what trade-offs did they introduce? |
| 4 | [Security model](architecture/SECURITY_THREAT_MODEL.md) | Where does trusted infrastructure meet learner code? |
| 5 | [Database design](architecture/DATABASE_DESIGN.md) | Which records survive stop, retry and reset? |
| 6 | [API contract](architecture/API_CONTRACT.md) | Which requests, responses and errors should React handle? |
| 7 | [Workspace](architecture/WORKSPACE_ARCHITECTURE.md) | How do files, terminal, preview and recovery work? |
| 8 | [Evaluation](architecture/EVALUATION_ENGINE.md) | What counts as a pass and how do retries affect XP? |
| 9 | [AI mentor](architecture/AI_MENTOR_ARCHITECTURE.md) | When does a hint count and what leaves DevLaunch? |
| 10 | [Project structure](architecture/PROJECT_STRUCTURE.md) | Where would a feature live? |
| 11 | [Testing strategy](architecture/TESTING_STRATEGY.md) | What evidence would support each claim? |
| 12 | [Deployment](architecture/DEPLOYMENT_ARCHITECTURE.md) | What changes between a laptop, staging and beta? |
| 13 | [Roadmap](architecture/DEVELOPMENT_ROADMAP.md) | What is the smallest useful milestone at each phase? |
| Reference | [Glossary](architecture/GLOSSARY.md) | What do unfamiliar terms mean here? |
| Review | [Findings and approvals](architecture/ARCHITECTURE_REVIEW_REPORT.md) | What changed, what is uncertain and what blocks release? |

## Decisions to keep in mind

- **One Django project, three server roles.** The eight planned Django apps can share transactions. Workspace and evaluation machines run untrusted code away from the database. Hardened Docker is for local development. Production requires gVisor.
- **One active workspace per learner.** Live files belong to `/workspace`. A successful stop produces a 14-day recovery copy. Each submission has its own 90-day copy.
- **Stable grading rules.** Pin a lab version, use prebuilt dependencies and grade against that version's official tests. The [hidden-test limitation](architecture/EVALUATION_ENGINE.md) is a release concern.
- **Separate browser origins.** Caddy routes HTTPS and WebSockets. Django controls sessions, short-lived tickets and preview access.
- **Durable rules in PostgreSQL.** Redis carries jobs and short-lived coordination. The database protects hint numbers and first-pass XP.

## Phases at a glance

Phase 0 covers review. Phases 1–2 establish local services, accounts and the catalogue. Phases 3–5 take one reviewed lab through editing and grading. Phases 6–7 add hints and rewards, then validate the complete experience before expanding the catalogue. Phase 8 verifies the 40 labs, staging isolation, capacity and recovery before release. Every phase needs explicit approval.

## Quick glossary

A **lab** is the task. A **version** freezes its instructions and tests. An **attempt** holds the learner's progress and hint count. A **workspace** is where they edit. A **snapshot** captures files at one instant. A **submission** records one grading request. **Idempotency** means retrying the same operation has one effect. See the [full glossary](architecture/GLOSSARY.md) for infrastructure and security terms.

Use a Markdown viewer with Mermaid support. Each diagram also has a text explanation.
