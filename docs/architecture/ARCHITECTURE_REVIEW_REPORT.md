# DevLaunch architecture review

[Guide](../README.md) · [Glossary](GLOSSARY.md) · [Approved decisions](ARCHITECTURAL_DECISIONS.md) · [Roadmap](DEVELOPMENT_ROADMAP.md)

**24 December 2026 · Phase 0 · Documentation only**

## Readiness assessment

**Ready for a decision on Phase 1.** The local foundation can proceed after explicit approval. It can use synthetic data without opening a public execution environment. ADR-13 supersedes the API login portion of ADR-07.

**Public beta remains blocked by two design questions.** ADR-05 does not establish hidden-test confidentiality or trustworthy scoring when submitted code shares the runner. ADR-04 and ADR-07 need a demonstrated boundary between learner-controlled subdomains and platform sessions. Decide P1 before relying on real hidden cases and P2 before exposing previews to untrusted users.

The findings below concern written designs. No running service, production vulnerability, benchmark or incident was observed.

## Confirmed inconsistencies and omissions

| ID | Evidence in the original documents and consequence | Documentation action |
|---|---|---|
| F1 · Critical | ADR-05 and the tests equated read-only mounts with unreadable hidden files. Evaluation placed both test and learner code in the same sandbox. A trusted callback can carry an untrustworthy result. | [Evaluation](EVALUATION_ENGINE.md) separates mount integrity, confidentiality, report integrity and authentication. P1 is pending. |
| F2 · High | The security model promised no hidden tests on grading hosts. System and deployment called the whole VM offline despite Redis, S3 and callback traffic. Enforcing that literally would prevent grading. | [Deployment](DEPLOYMENT_ARCHITECTURE.md) specifies restricted host traffic and an offline grading container. Only authorized validation and grading receive hidden material. |
| F3 · High | The API asked React to read an HttpOnly CSRF cookie. The preview discussion assumed a separate origin resolved all same-site threats. Anonymous CSRF enforcement and socket origins were unspecified. | [API](API_CONTRACT.md) uses the existing masked bootstrap response, refreshes after login and requires explicit CSRF and resource checks. [Security](SECURITY_THREAT_MODEL.md) covers sibling cookies and revocation. See P2. |
| F4 · High | The admin API grouped reviewers with admins for termination and publishing. It highlighted CI alone despite FR-10 requiring human approval. | Separated review and administration. Require both checks for the same version and audit mutations. |
| F5 · High | The grading rule could accept skipped or missing cases. Exit 137 was treated as proof of memory exhaustion. | Require a nonempty expected inventory, all mandatory stages and a reliable runtime reason. Unverifiable results cannot award XP. |
| F6 · High | Two retries plus the initial 90-second browser run can exceed the 180-second watchdog. The worker lacked a start event. A queued URL might expire before a retry. | Documented terminal-state protection, stale dispatch handling and a proposed signed start route. Decide the retry deadline before Phase 5. |
| F7 · High | A unique nullable hint sequence does not enforce the range or require success rows to carry a number. The AI sequence diagram suggested holding a lock across an external call. | [Mentor](AI_MENTOR_ARCHITECTURE.md) and [database](DATABASE_DESIGN.md) specify short transactions, conditional presence, range, recheck and atomic progression. |
| F8 · High | The workspace index constrains rows only. A lost agent reply can leave a live runtime. Open-tab heartbeats also conflicted with the idle policy. | [Workspace](WORKSPACE_ARCHITECTURE.md) requires identity reconciliation and distinguishes actual activity from passive connectivity. |
| F9 · High | A separate path check can become stale. Compressed-size checks alone cannot bound extraction. Excluding SQLite journals while writing risks an inconsistent restore. | Added operation-time containment, expansion limits, coordinated capture, safe extraction and a failed-switch recovery path. |
| F10 · High | The API described the newest version but lacked an explicit pinned brief on resume. Duplicate owner/version columns could disagree. Badge responses lacked causal attribution. | Mapped sources and derived fields. Proposed a pinned response, attempt read, version review detail and badge trigger link. See the two contract documents. |
| F11 · Medium | The roadmap created baseline tables before the custom user and required 40 labs before any workspace or production-like runner. This risks migration issues and repeated content rework. | Moved minimal identity planning to the initial schema. The revised foundation uses Django User and UserProfile. Prioritized one end-to-end lab, then a React pilot and batches. Retained the launch target and approval gates. |
| F12 · Medium | Deployment gave conflicting density estimates and implied complete recovery after losing a running host. A 50-workspace test cannot establish capacity for 100. | Added a resource calculation, explicit recovery limits and staged measurements. P3 is optional if stronger durability is required. |

## Major proposals requiring owner approval

These are recommendations. None changes the approved architecture in this revision.

### P1 · Separate trusted assessment from submitted code

**Problem.** The existing offline runner can prevent writes through the official mount. It cannot guarantee secrecy from code executing with read access. Removing paths from error messages also leaves report manipulation and inference risks.

**Recommendation.** Prototype a trusted grading harness outside the learner execution boundary. Give it the private cases, expected outcomes and scoring logic. Exchange only bounded inputs and observations through a controlled interface. Keep the learner sandbox offline and isolate the harness from learner-controlled imports and settings. Keep public unit tests for detailed feedback. Derive the final score from trusted observations.

**Trade-off and acceptance.** HTTP behavior and browser interactions are easier to observe than internal ORM calls. Alex's N+1 lab may need trusted query instrumentation or redesigned acceptance criteria. Classify each runner and lab by what can actually be observed. Use synthetic marker cases to test file visibility, forged results and disclosure through output. Limit repeated feedback because even aggregate outcomes can reveal clues. A weaker confidentiality target would require an explicit product decision.

### P2 · Strengthen preview site isolation

**Problem.** Host-only cookies and separate origins help, yet sibling subdomains share a site and can attempt parent-domain cookie writes. The [Django CSRF reference](https://docs.djangoproject.com/en/5.2/ref/csrf/) warns about untrusted subdomains.

**Recommendation.** Evaluate a separate registrable preview domain while retaining wildcard routing and Caddy authorization. Evaluate `__Host-` credentials for the platform and preview, with Secure, root path and no Domain attribute. Keep credentials out of the upstream app. Test exact origins, cross-workspace requests, expiry, service-worker persistence and socket revocation.

**Trade-off and acceptance.** A different site can trigger third-party cookie restrictions in an iframe. Demonstrate the grant exchange, refresh, Django forms and HMR with restrictive browser settings. Consider a top-level preview fallback if embedding fails. A second domain and any cookie renaming require approval. The current examples still use the approved sibling-domain design.

### P3 · Optional recovery checkpoints

**Problem.** An acknowledged editor save reaches the live filesystem. Losing the host before the first successful stop may lose every edit.

**Recommendation.** First decide the acceptable loss window. If stop-only recovery is insufficient, consider periodic verified checkpoints of changed workspaces. Retain the previous good copy until replacement succeeds. Define when expiry applies and how cleanup interacts with live work.

**Trade-off and acceptance.** Extra compression, storage writes and write coordination compete with interactive editing. Measure restore correctness, SQLite consistency, save latency and cost before changing ADR-03. The documented baseline remains capture at stop and separate capture on submission.

## Smaller decisions and remaining concerns

| Decide by | Question and recommendation |
|---|---|
| Phase 2 | Finalize [Simple JWT delivery and revocation](API_CONTRACT.md#identity-decisions-before-registration). Should registration keep `409 EMAIL_ALREADY_EXISTS`? It discloses membership. Consider a generic response and an email to the owner. Define session lifetime, reset revocation and account-deletion retention. |
| Phase 3 | Where should immutable image digests, public/solution checksums, expected cases and approval evidence live? The pinned manifest and CI evidence are a small starting point. Decide how archival affects already pinned learners. Review source licenses and attribution per repository. |
| Phase 4 | Confirm that only recent activity renews idle time. Choose behavior after expiry, host loss and oversized saves. Prefer explicit confirmation before replacing files. Resolve simultaneous editor and shell writes, preview lifetime, node health, internal agent message schemas and disk quota support. |
| Phase 5 | Define one overall deadline plus per-run limits. Retry transient failures at most twice and only within budget. If all three full browser runs must fit, raise the overall deadline with queue and cleanup margin. Decide whether reset waits for grading or returns 409. |
| Phase 6 | Approve model and retention terms, daily cost limits, stale pending cleanup, policy error responses and duplicate-send behavior after a lost response. Five successful hints per attempt remains fixed. |
| Phase 7 | Choose whether an active UTC day requires a completion or another action. Decide if XP uses the start-time or pass-time reward. Confirm badge attribution and whether practice can request hints. |
| Phase 8 | Choose cloud, DNS, recovery objectives and admission limits. Verify broker ACLs against actual Celery traffic. Measure Chromium and file-watcher compatibility, queue depth, terminal backpressure, CPU contention and the effect of a single control VM outage. |

## Documents reviewed and improvements

| Original documents | Improvements and diagrams |
|---|---|
| [PRD](PRD.md) and [system](SYSTEM_ARCHITECTURE.md) | Sixteen-step Django walkthrough, learner retry loop, complete system, service sequence, frontend state and backend module diagrams. |
| [Database](DATABASE_DESIGN.md) and [API](API_CONTRACT.md) | Two ER views, relationship checks, authentication flow and registration/login sequence. Mapped owner checks, quota, progress and version data. |
| [Workspace](WORKSPACE_ARCHITECTURE.md) | Lab selection, provisioning, lifecycle, file saves, PTY, execution, preview and restore diagrams. Added a [retention timeline](../assets/diagrams/snapshot-timeline.svg). |
| [Evaluation](EVALUATION_ENGINE.md) and [mentor](AI_MENTOR_ARCHITECTURE.md) | Submission states, grading handoffs, hidden-test boundary, XP transaction, hint workflow and concurrent quota enforcement. Added failure and recovery examples. |
| [Security](SECURITY_THREAT_MODEL.md) and [deployment](DEPLOYMENT_ARCHITECTURE.md) | Trust zones, permitted connections, deployment diagram, credential handling, recovery and load assumptions. |
| [Project structure](PROJECT_STRUCTURE.md) and [testing](TESTING_STRATEGY.md) | Proposed folder dependencies, test layers, ownership examples, failure drills and phase evidence. |
| [Roadmap](DEVELOPMENT_ROADMAP.md) and [ADRs](ARCHITECTURAL_DECISIONS.md) | Phase dependencies and completion gates. Qualified unsupported guarantees and kept all approved choices and alternatives. |

Added the [documentation entry point](../README.md) with a system overview, reading order and quick glossary, the [full glossary](GLOSSARY.md) and this report. Replaced embedded static views with explained Mermaid blocks and one SVG. Preserved all 15 original PNGs in `architecture/images/` as supplied. They reflect the earlier design and are excluded from the current reading path.

Minor corrections include DNS-safe preview examples, separating accepted work from a ready server, consistent archive terminology, distinguishing used from remaining hints, and separating normal performance goals from hard timeouts.

## Verification and limitations

- Inspected the complete workspace before editing. It contained 13 Markdown files and 15 PNGs. No Git repository was present, so uncommitted status could not be determined. The initial file inventory and checksums served as the baseline.
- Checked all 16 Markdown documents, navigation targets, internal links and embedded image paths. Parsed JSON examples and checked sample scorecard totals. Checked SVG structure, label widths and the unchanged PNGs.
- Mermaid 11.12.2 parsed all 29 blocks. The Node-based grammar check used a text-only fallback for the missing browser sanitizer. This verifies syntax. Browser rendering, layout and editor-specific compatibility were not tested.
- Cross-checked model/API relationships, stop versus submit, sessions and security, hint transactions, deployment prerequisites and test gates. Remaining decisions are listed above.
- Only documentation and the SVG changed. No source, dependencies, migrations, infrastructure or application tests were created or run. Runtime security, provider behavior, performance and recovery require future implementation and tests.
