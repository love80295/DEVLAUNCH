# DevLaunch — Product Requirements Document (PRD)

[Guide](../README.md) · [Glossary](GLOSSARY.md) · [Review and open decisions](ARCHITECTURE_REVIEW_REPORT.md)

---

## 1. The Big Picture (In Plain English)

**DevLaunch** is an online coding practice platform where beginner and junior developers learn **React** and **Django** by fixing bugs and building real features—not toy algorithms.

When a learner opens a task ("lab"), a full VS Code-like coding environment opens right inside their browser:
- **No setup required**: Learners do not need a GitHub account, Codespaces, Python, or Node installed on their own laptop.
- **Real multi-file projects**: Each lab opens a genuine folder of files extracted from real-world repositories.
- **Edit, Run, Preview, and Test in one place**: Learners edit code in **Monaco Editor** (the engine inside VS Code), run commands in a real **terminal (`xterm.js`)**, see their running app in a **live preview**, get up to **5 progressive hints** from an **AI Mentor**, and click **Submit** to get automatically graded.

---

## 2. Why Existing Tools Aren't Enough (The Problem)

1. **Setup Pain Stops Beginners Early**: Installing Node, Python virtual environments, package versions, and databases often takes hours before a beginner writes a single line of React or Django.
2. **Algorithm Sites Don't Teach Real Software Engineering**: Solving single-function puzzles (`reverseString()`) does not teach how React state, API calls, Django models, routing, or debugging across multiple files work.
3. **Normal AI Chatbots Spoil the Learning**: Pasting an error into ChatGPT gives the complete answer immediately, so learners copy-paste without understanding *why* the bug happened.

---

## 3. Who Uses DevLaunch?

### A. Learner (Main User)
- **Who they are**: Someone who already knows basic programming (loops, functions, basic HTML/JS or Python) and wants practical, job-ready **React** and **Django** skills.
- **What they need**: Clear tasks, zero setup friction, realistic projects starting from **Beginner** → **Intermediate** → **Advanced**, useful test feedback when they fail, and gentle AI hints when stuck.

### B. Reviewer / Admin (Platform Owner & Content Team)
- **Who they are**: You (and any trusted curriculum reviewer).
- **What they need**: An automated safety check proving every new lab's starter code *actually fails* and its reference solution *passes 100%*, plus a simple review screen to publish labs safely and stop abusive workspaces if needed.

### Permissions at a Glance

| Role | What they CAN do | What they CANNOT do |
|---|---|---|
| **Guest** (not logged in) | Sign up, verify email, log in, reset password, view landing page & track overview. | Cannot open workspaces, run code, submit, or message the AI Mentor. |
| **Learner** (`learner`) | Browse labs, open **1 active workspace at a time**, edit code, use terminal & live preview, submit solutions, ask AI Mentor (**max 5 hints per attempt**), earn XP & badges. | **Never** sees hidden grading tests, reference solutions, other users' code, or admin screens. |
| **Reviewer** (`reviewer`) | Everything a Learner can do, plus inspect `draft` / `in_review` labs, check CI test reports, and approve/reject labs. | Cannot manage billing secrets or peek into other users' private workspaces. |
| **Admin** (`admin`) | Everything above, plus publish/archive labs, monitor server load, stop abusive containers, and manage accounts. | All admin actions are recorded in an audit log. |

---

## 4. What Is Included in Launch (MVP) vs. Future Versions

### Included in MVP (Launch Target)
1. **Simple Email + Password Accounts**: Sign up, mandatory email verification (to stop bots), password reset, and user profile. *(No GitHub login required.)*
2. **40 Real-World Labs**:
   - **20 React Labs** and **20 Django Labs** (gradually moving from Beginner to Intermediate to Advanced).
   - Drafted with Antigravity from public repositories (~5 practical tasks per repository) and reviewed before publishing.
   - Each lab includes: starter project, instructions, acceptance criteria, public tests, hidden tests, hint guidelines, reference solution (hidden from learners), runtime setup, and expected output.
3. **Browser Coding Workspace**:
   - Multi-file **Monaco Editor** (auto-saves edits while you type).
   - Real **xterm.js** terminal connected to the container.
   - **Live Preview** window showing the running React or Django app safely.
   - **Smart Resource Rules**: Max **1 running workspace per user** (switching labs saves and stops your old one automatically), **20-minute idle sleep**, **14-day backup retention** so you can resume later, and a **Reset Attempt** button to start fresh.
4. **Automated Grading Engine**:
   - Runs **Vitest / Jest** (React), **Pytest** (Django), and **Playwright** (for labs that need real browser UI checks) in a completely separate, internet-free grading container.
   - You can fail and fix code multiple times inside the **same attempt**.
5. **AI Mentor (Max 5 Hints per Attempt)**:
   - Backend strictly limits each attempt to **5 successful AI hints**.
   - If the AI service goes down or times out, it **never** wastes one of your 5 hints.
   - Gives progressive clues (concept → file → bug → outline) without revealing the reference solution.
6. **XP & Progress Dashboard**:
   - Awards XP **only once** on your first pass of a lab (based on difficulty).
   - **No XP penalty** for retrying submissions or using AI hints.
   - Tracks daily streaks and unlocks badges/achievements.
7. **Open Free Beta Access**:
   - Open to initial beta learners for free (no payments/Stripe yet, though user tier fields are ready for future Free/Pro plans).

### Planned for Later (Future Enhancements)
- Google OAuth login ("Sign in with Google").
- Advanced Django labs that run extra PostgreSQL and Redis sidecar containers.
- Paid Pro plans / subscriptions (more concurrent workspaces or longer snapshot retention).
- Additional tracks (Next.js, FastAPI, SQL, TypeScript Deep Dive).
- Advanced IDE Language Server (full multi-file type autocomplete) and Firecracker microVM isolation.

### Explicitly Out of Scope
- Requiring a GitHub account or Git push/pull to solve labs.
- Real-time multiplayer editing (like Google Docs cursors).
- Phone/mobile coding IDE (dashboard works on mobile, but the coding workspace targets desktop/laptop screens).

---

## 5. Step-by-Step User Journeys (Easy Walkthrough)

### Journey A: Starting Your First Lab
1. Learner signs up with email & password, clicks the verification link in their email, and logs in.
2. Learner chooses **React** or **Django** and clicks a Beginner lab.
3. Behind the scenes, DevLaunch checks if they already have another lab container running. If yes, it archives and saves the old lab safely, then boots the new lab container with a target of under 5 seconds.
4. The IDE opens with 3 clear panels: **Task & AI Mentor** on the left, **Files + Code Editor + Terminal** in the middle, and **Live App Preview** on the right.

### Journey B: Getting Stuck & Using the AI Mentor
1. Monaco saves edited text to the workspace after about 1.5 seconds without typing.
2. Learner runs tests or starts the app in the terminal (`npm run dev` or `python manage.py runserver 0.0.0.0:8000`).
3. If stuck, they open the **AI Mentor**, optionally pick up to three files and paste or attach their error, and ask a question.
4. The AI gives **Hint 1 of 5** (a gentle nudge pointing toward the right concept/file, not the full code fix).

### Journey C: Submitting, Failing, Retrying & Passing
1. Learner clicks **Submit Solution**.
2. DevLaunch freezes a snapshot of their workspace and sends it to the separate Grading Server.
3. **If a test fails**: Learner sees which public test failed (plus a safe, non-spoiler clue for hidden tests). They stay in the **same attempt**, keep their remaining AI hints, fix the bug, and submit again.
4. **If all tests pass**: The lab turns **Completed**, XP is added to their profile (once per lab), and any earned badges unlock!

### Journey D: Leaving & Coming Back Days Later
1. If a learner closes their laptop, after **20 minutes of inactivity**, DevLaunch archives their `/workspace` files into cloud storage (S3) and shuts down the container to save server memory.
2. If they come back **within 14 days**, clicking **Resume Lab** restores their last successfully archived files and remaining AI hints.
3. Confirming **Reset Attempt** starts a new attempt with starter files and zero hints used. Rate limits discourage abuse.

---

## 6. Functional & Non-Functional Requirements Summary

### Must-Have Functional Rules
- **FR-01 Auth**: Email/password signup, mandatory email verification, password reset and [Simple JWT for the API](API_CONTRACT.md#identity-decisions-before-registration). Browser credential handling must preserve the original security requirements.
- **FR-02 Catalogue**: Filterable React (20) & Django (20) tracks with difficulty badges (`beginner`, `intermediate`, `advanced`).
- **FR-03 Version Pinning**: Starting a lab locks your attempt to that lab's current `LabVersion` so future content updates never break your work mid-lab.
- **FR-04 One Active Workspace**: Strictly 1 running container per user; switching labs safely saves and stops the prior one.
- **FR-05 Code & Terminal**: Monaco file CRUD + autosave + `xterm.js` interactive shell + isolated Live Preview.
- **FR-06 Lifecycles**: 20-min idle auto-stop, 14-day snapshot retention, rate-limited attempt reset.
- **FR-07 Isolated Grading**: Public + hidden tests run in an isolated grading container; keeping hidden tests and solutions confidential is a requirement. The approved grader has an [open isolation gap](EVALUATION_ENGINE.md).
- **FR-08 AI Mentor**: Max 5 *successful* hints/attempt enforced in Postgres; provider errors don't waste quota.
- **FR-09 XP Integrity**: XP awarded once per lab on first pass; retries and hints never reduce XP.
- **FR-10 Content Gate**: CI must prove `starter` fails and `solution` passes + human reviewer must approve before publishing.

### Performance, Scale & Reliability Targets (MVP)
- **Concurrent Scale**: **20–100 active workspaces** running smoothly at once during beta.
- **Startup Speed**: New or resumed workspace ready in **under 5 seconds** (95% under 8 seconds).
- **Grading Speed**: Standard unit tests finish in **<= 15s**; Playwright browser tests finish in **<= 45s**.
- **Security**: Production user containers run inside **gVisor (`runsc`)** with no root permissions, no internet access, and CPU/RAM/disk caps on separate VMs away from the database.

---

## 7. Open Items to Fine-Tune During Implementation

1. **Idle Sleep Timer**: Currently set to **20 minutes** of inactivity; easy to tune (15–30 min) based on beta user feedback.
2. **"Run Public Tests" Button**: The planned terminal supports running public tests in the terminal (`pytest` / `npm test`). We will confirm in Phase 4 whether to also add a one-click **"Run Public Tests"** button next to **Submit**.
3. **Exact Playwright Lab Count**: The selection of labs needing full Playwright browser tests (roughly 6–10 of 40) will be finalized while authoring the full catalogue after the prototype.

## 8. Walkthrough of a Django lab

Suppose Alex opens `django-01-queryset-n-plus-one`. The page lists posts and their authors. It looks right, yet a list of ten posts could trigger eleven queries. The goal is to keep the query count bounded as the list grows. IDs such as A1 and S1 below are shorthand for UUIDs.

```mermaid
flowchart TD
    Pick["Choose Django and inspect requirements"] --> Open["Open pinned attempt A1"]
    Open --> Edit["Edit and preview the posts page"]
    Edit --> Hint["Optional hint"]
    Hint --> Edit
    Edit --> Submit["Submit a frozen copy"]
    Submit --> Pass{"All required checks passed?"}
    Pass -->|No| Edit
    Pass -->|Yes| Done["Complete A1 and check first-pass XP"]
    Edit --> Save["Save and stop"]
    Save -->|Resume within 14 days| Open
```

Follow the loop after a failed test. Alex submits a new copy each time. The attempt, version and used hints stay the same. Only an explicit reset starts over with fresh files and hints during this journey.

| Step | Responsible component and data | Why it matters |
|---|---|---|
| 1 | Alex selects **Start Lab** after React shows the published brief and criteria. | The learner can inspect the goal before using compute. |
| 2 | React sends `POST /api/v1/labs/django-01-queryset-n-plus-one/open` with authenticated credentials and required CSRF protection. | The slug identifies the task. |
| 3 | Django checks the active verified account, publication, throttle and existing workspace. | Only an eligible owner can reserve a slot. |
| 4 | Django creates A1 for Alex and pins version V1 with zero hints used. | Publishing V2 later cannot change A1's grading criteria. |
| 5 | The workspace manager reserves W1 and sends the agent a runtime image, limits and temporary download links. | The agent gets only the inputs needed to provision W1. |
| 6 | The agent asks the runtime adapter for a restricted container. | Learner commands have bounded resources away from platform secrets. |
| 7 | The agent loads V1 starter and public tests into `/workspace`, reports readiness and returns the runtime identity. | Shell and editor share the same files. |
| 8 | React gets W1's file tree and the UTF-8 contents of `posts/views.py` through Django. | Monaco can show the exact code the shell will run. |
| 9 | React obtains a terminal ticket. Channels checks it and connects xterm.js to W1's shell. | Only the authorized browser controls the terminal. |
| 10 | Alex enters `python manage.py runserver 0.0.0.0:8000`. Django inside W1 reads the lab SQLite database. | This second Django process serves the exercise. The platform uses PostgreSQL separately. |
| 11 | The iframe exchanges a preview grant. Caddy checks access and routes requests through the agent to port 8000. | Alex can see the page without a public container port. |
| 12 | Alex changes the queryset. Monaco sends the path and text, then waits for the save checksum. | A preview can look correct even while queries remain excessive. |
| 13 | React posts to `/api/v1/attempts/A1/submissions` with a new idempotency key. The agent freezes S1's files. | Later edits cannot change S1. |
| 14 | The evaluation worker uses S1 and V1's official Pytest suites in an offline sandbox. | The same inputs determine what gets graded. |
| 15 | Django verifies the signed result. S1 fails a query criterion. Alex fixes the related-object lookup, saves and submits S2. | A failed test supplies feedback, costs no XP and leaves A1 open. |
| 16 | S2 passes every required check. Django completes A1, inserts the first-pass ledger entry and updates the profile in one transaction. | A duplicate callback or practice pass adds no more completion XP. |

For a closer look, follow [Alex signing in](API_CONTRACT.md), [resuming W1](WORKSPACE_ARCHITECTURE.md), [asking for a clue](AI_MENTOR_ARCHITECTURE.md) and [checking S2's result](EVALUATION_ENGINE.md).
