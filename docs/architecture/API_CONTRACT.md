# DevLaunch — REST & WebSocket API Contract (`API_CONTRACT.md`)

[Guide](../README.md) · [Glossary](GLOSSARY.md) · [Review and open decisions](ARCHITECTURE_REVIEW_REPORT.md)

---

## 1. Read the contract

**Implementation status.** The versioned routes below describe the planned API. The backend uses Django's built-in User and a separate [UserProfile](DATABASE_DESIGN.md#22-users_userprofile-userprofile). Account IDs in these examples are integers. UUIDs for other resources remain unchanged. See [local authentication](#local-authentication-in-module-2) for the working paths. Earlier session-cookie examples describe the original browser design.

Unless marked public, calls require an authenticated, active account with a verified profile. Check ownership on **every** workspace, file, attempt, interaction, submission and socket. Derive the user from authenticated credentials. A role or resource ID in a request cannot confer access. Examples abbreviate UUIDs.

- For Django session routes, keep `sessionid` and `csrftoken` host-only on the app, Secure, HttpOnly and SameSite=Lax. Use the masked `csrf_token` in the existing bootstrap response as the `X-CSRFToken` header for unsafe browser requests, including anonymous login. Refresh it after login rotates the secret. Never send it to a preview host.
- For sockets, request a scoped, single-use, 30-second ticket, then connect over WSS. Strip query strings from logs. Preview authentication is separate.
- Business API errors use this envelope. Proxy and handshake failures can have different formats.

```json
{
  "error": {
    "code": "AI_QUOTA_EXCEEDED",
    "message": "You have used all 5 AI mentor interactions for this attempt.",
    "details": { "used": 5, "limit": 5 },
    "request_id": "req_01JFV3K8P9X..."
  }
}
```

### How an authenticated save works in the original cookie example

```mermaid
flowchart TD
    Save["PUT file with session and CSRF header"] --> Check{"Valid CSRF and allowed origin?"}
    Check -->|No| Deny["403 and no write"]
    Check -->|Yes| Auth{"Active verified session?"}
    Auth -->|No| Reject["401 or 403"]
    Auth -->|Yes| Owner{"Owns running workspace?"}
    Owner -->|No| Stop["Deny access or report stopped"]
    Owner -->|Yes| Agent["Agent checks path, type and size"]
    Agent --> Result["Save and return checksum or file error"]
```

The cookie identifies the session. The CSRF header protects a browser write. Ownership checks decide whether Alex can touch W1. Passing one check never substitutes for the others.

### Common HTTP Status Codes
- `200 OK` / `201 Created` / `202 Accepted` (work accepted) / `204 No Content`
- `400` Bad Input (`VALIDATION_ERROR`) · `401` Not Logged In · `403` Forbidden / Email Unverified / AI Quota Full
- `404` Not Found · `409` Conflict (e.g., workspace not running) · `429` Too Many Requests (`Retry-After`) · `503` External Provider/Node Unavailable

---

## 2. Authentication Endpoints (`/api/v1/auth/*`)

### Identity decisions before registration

**Approved in Module 1, Step 4.** Use the built-in Django User, manager and authentication backend. The user supplies one email address. The following rules cover current registration and login as well as future account features.

1. Trim surrounding whitespace, apply Django's `User.normalize_username()` (Unicode NFKC), then lowercase the whole address. Use the same operation on registration, login, recovery, imports and any future address change. Preserve dots and plus tags. For example, ` Alex+Lab@Example.COM ` becomes `alex+lab@example.com`.
2. Require a valid email that also passes [Django username validation](https://docs.djangoproject.com/en/5.2/ref/contrib/auth/#django.contrib.auth.models.User.username). Limit the normalized value to 150 characters and reject unsupported characters. For example, `a!b@example.com` is a valid email that fails username validation. Return a validation error for incompatible addresses. Never truncate them.
3. Set both `username` and `email` to that exact value. Django's email normalization alone only lowercases the domain. Use the built-in password validators and `set_password()` (also used by the standard password workflow). Keep passwords write-only. Create User and UserProfile together in `transaction.atomic()`. Accept no role, plan, verification or Django permission flags from public input.
4. PostgreSQL enforces `UNIQUE(username)`. If simultaneous requests claim the same normalized username, handle that specific uniqueness error after rollback. Other integrity failures must remain visible. The proposed 409 response still needs account-disclosure review.
5. Call `authenticate(username=normalized_email, password=password)`. Check the account is active, the two stored fields match the normalized address, and the profile exists and is verified before issuing tokens. Use the same canonical username for recovery. Change both fields together and clear verification whenever an address changes.
6. Django Admin, `createsuperuser` and raw ORM writes do not automatically enforce this convention. Enter the same normalized email in both prompts when creating a superuser. Keep these fields synchronized on manual edits. Do not use arbitrary admin edits for product email changes. Before enabling product login, audit accounts created outside signup and restrict paths that bypass verification. The email column alone permits duplicates.

**Simple JWT** is selected for DRF in [ADR-13](ARCHITECTURAL_DECISIONS.md#adr-13-email-login-and-simple-jwt). Django Admin keeps its standard sessions. Production browser delivery and storage, reset invalidation, socket and preview integration and the final versioned refresh path remain open.

The current read-only profile serializer returns profile ID, user ID, role, plan, verification status and timestamps. The display name in the planned registration payload still requires future profile work.

> **Plain English:** Used on Login, Register, Verify Email, and Forgot Password pages.

### Local authentication in Module 2

The backend test routes use `/api/auth/` and trailing slashes. For each POST send the CSRF cookie and matching `X-CSRFToken`. Obtain them with OPTIONS on registration or login. Use the new pair from a successful login. The [Step 4 guide](../../PERSONAL_DOCUMENTATION.md#step-4--token-refresh-and-logout-api) includes exact examples and errors. The versioned examples below remain plans.

| Local POST | Credential and result |
|---|---|
| `/api/auth/register/` | Public signup with email, password, confirmation and optional names. Returns 201 and creates an unverified profile. |
| `/api/auth/login/` | Email and password for an active, verified account. Returns 200 with a user summary, a 15-minute access token and a seven-day refresh token in JSON. |
| `/api/auth/token/refresh/` | Send `{"refresh":"<refresh-token>"}` without requiring a bearer header. Recheck the account. Return 200 with `{"access":"<new-access-token>"}`. Rotation stays off. |
| `/api/auth/logout/` | Send the same JSON with the owner's bearer access token. Revoke just that refresh token and return an empty 204. The client discards both credentials. |

An invalid, expired, wrong-type or blacklisted refresh token returns 401. Repeating logout with the same token and valid access also returns 401. Another account's valid refresh token at logout returns 403. Previously issued access tokens retain their own expiry.

**Current user's profile.** The [Step 5 API](../../PERSONAL_DOCUMENTATION.md#step-5--user-profile-api) uses `/api/auth/profile/` for the fields available in the local database. Both methods use the bearer access token to select the active, verified user. No user ID is needed.

| Method | Local behavior |
|---|---|
| GET | Return 200 with `id`, `first_name`, `last_name`, `email` and the seven read-only fields of the nested `profile`. |
| PATCH | Require the CSRF cookie and matching header. Accept either or both names, up to 150 characters each. Ignore read-only and unlisted fields. Return 200 with the updated representation or 400 for invalid names. |

Missing or invalid authentication, a missing profile or conflicting account addresses produce 401. Lost verification or a failed CSRF check produces 403. HEAD and OPTIONS retain their standard authenticated behavior. The versioned profile and current-user examples below remain planned.

### Alex registers and signs in

```mermaid
sequenceDiagram
    actor A as Alex
    participant R as React
    participant D as Django
    participant M as Celery and mail
    R->>D: GET auth/csrf
    D-->>R: CSRF cookie and masked token
    A->>R: Email, password and display name
    R->>D: POST auth/register with CSRF
    D->>M: Queue verification after commit
    M-->>A: Single-use link
    A->>R: Open verification page
    R->>D: POST auth/verify-email with token and CSRF
    D-->>R: Email verified
    R->>D: POST auth/login with credentials and CSRF
    D-->>R: Simple JWT credentials after verification
    R->>D: Authenticated GET auth/me
    D-->>R: User and profile
```

Alex can register on a laptop and follow the link in another browser. Bootstrap CSRF in that browser too. Visiting the link displays a confirmation page. Its POST consumes the purpose-bound token once. Verification expires in 24 hours, password reset in one hour. A successful reset must invalidate old credentials. Logout must revoke refresh, socket and related preview access. Define how outstanding access tokens are invalidated before rollout.

Use explicit CSRF protection for unauthenticated writes. DRF session authentication alone checks authenticated requests. Its default permission failure can be 403. Test and normalize the promised 401/403 distinctions. See [DRF authentication](https://www.django-rest-framework.org/api-guide/authentication/) and [Django CSRF](https://docs.djangoproject.com/en/5.2/ref/csrf/).

### `GET /api/v1/auth/csrf`
- **Who can call:** Anyone (on SPA startup and after login)
- **What it does:** Sets the `csrftoken` cookie so state-changing POST requests work.
- **Response `200`**: `{"csrf_token": "<token>"}`

### `POST /api/v1/auth/register`
- **Who can call:** Public (Rate limit: **5/min per IP**)
- **What it does:** Creates an unverified account and queues a verification email via Celery.
- **Request**:
```json
{
  "email": "alex@example.com",
  "password": "StrongPassword!2026",
  "display_name": "Alex Rivera"
}
```
- **Response `201`**:
```json
{
  "user": { "id": 1, "email": "alex@example.com", "role": "learner", "is_email_verified": false },
  "message": "Verification email sent. Please check your inbox."
}
```
- **Errors**: `400 VALIDATION_ERROR`, `409 EMAIL_ALREADY_EXISTS`, `429 RATE_LIMITED`.

### `POST /api/v1/auth/verify-email`
- **Who can call:** Public
- **What it does:** Consumes the emailed verification token (`accounts_auth_token`) and marks `is_email_verified = true`.
- **Request**: `{"token": "<raw-email-verification-token>"}`
- **Response `200`**: `{"verified": true, "message": "Email verified. You may now sign in."}`
- **Errors**: `400 INVALID_OR_EXPIRED_TOKEN`.

### `POST /api/v1/auth/resend-verification`
- **Who can call:** Public (Rate limit: **3 per 15 min**)
- **Request**: `{"email": "alex@example.com"}`
- **Response `200`**: `{"message": "If an unverified account exists, a verification link has been sent."}` *(Never reveals whether an email exists in DB.)*

### `POST /api/v1/auth/login`
- **Who can call:** Public (Rate limit: **10 per 15 min**)
- **What it does:** Authenticates the normalized email and password and checks verification before issuing Simple JWT credentials. The example shows account data only. Token transport is pending.
- **Request**: `{"email": "alex@example.com", "password": "StrongPassword!2026"}`
- **Response `200`**:
```json
{
  "user": { "id": 1, "email": "alex@example.com", "role": "learner", "plan_tier": "free_beta", "is_email_verified": true }
}
```
- **Errors**: `401 INVALID_CREDENTIALS`, `403 EMAIL_NOT_VERIFIED`, `429 RATE_LIMITED`.

### `POST /api/v1/auth/logout`
- **Who can call:** Logged-in user + CSRF
- **Response `204`**: Revokes further refresh and clears client credentials. The revocation mechanism is pending.

### `POST /api/v1/auth/password-reset/request` & `POST /api/v1/auth/password-reset/confirm`
- **Who can call:** Public (Request rate limit: **3 per 15 min**)
- **Request (`/request`)**: `{"email": "alex@example.com"}` → **Response `200`** (always generic confirmation message).
- **Request (`/confirm`)**: `{"token": "<raw-reset-token>", "new_password": "NewStrongPassword!2026"}` → **Response `200`**: `{"message": "Password updated successfully."}` (Errors: `400 INVALID_OR_EXPIRED_TOKEN`).

### `GET /api/v1/auth/me`
- **Who can call:** Logged-in user
- **Response `200`**: Returns current `user` + quick profile summary (`display_name`, `total_xp`, `current_streak_days`).

---

## 3. User Profile Endpoints (`/api/v1/profile`)

### `GET /api/v1/profile` & `PATCH /api/v1/profile`
- **Who can call:** Logged-in user (`PATCH` requires CSRF)
- **What it does:** Reads or updates display name, bio, avatar URL, experience level, or preferred track (`react`/`django`).
- **`GET` Response `200`**:
```json
{
  "display_name": "Alex Rivera",
  "avatar_url": null,
  "bio": "Learning full-stack Python & React",
  "experience_level": "beginner",
  "preferred_track_slug": "react",
  "total_xp": 300,
  "current_streak_days": 3,
  "longest_streak_days": 5
}
```
- **`PATCH` Request**: `{"display_name": "Alex R.", "experience_level": "junior", "preferred_track_slug": "django"}` → **`200`** updated profile.

---

## 4. Tracks & Labs Catalogue (`/api/v1/tracks/*`, `/api/v1/labs/*`)

> **Plain English:** Lets learners browse the 20 React labs and 20 Django labs. Never returns hidden tests or reference solutions.

### `GET /api/v1/tracks` & `GET /api/v1/tracks/{slug}`
- **Who can call:** Public for published track overviews. Omit personal progress for guests.
- **`GET /tracks` Response `200`**:
```json
{
  "tracks": [
    { "slug": "react", "name": "React Engineering", "description": "...", "icon_name": "atom", "total_labs": 20, "completed_labs": 2 },
    { "slug": "django", "name": "Django Backend", "description": "...", "icon_name": "server", "total_labs": 20, "completed_labs": 0 }
  ]
}
```
- **`GET /tracks/{slug}` Response `200`**: Track info plus ordered summary list of published labs in that track.

### `GET /api/v1/labs`
- **Who can call:** Authenticated
- **Filters**: `?track=react&difficulty=beginner&status=not_started|in_progress|completed&q=state`
- **Response `200`**: Paginated labs with user status, difficulty, `xp_reward`, and `estimated_minutes`.

### `GET /api/v1/labs/{slug}`
- **Who can call:** Authenticated (Verified Email)
- **What it does:** Loads task instructions, acceptance criteria, expected output, and whether the learner already has an active attempt or saved snapshot.
- **Response `200`**:
```json
{
  "lab": {
    "id": "019412b1-...",
    "slug": "react-01-taskflow-state-bug",
    "title": "Fix Stale Filter State in TaskFlow",
    "track_slug": "react",
    "difficulty": "beginner",
    "xp_reward": 100,
    "estimated_minutes": 25,
    "source_repo_name": "taskflow-demo",
    "active_version": {
      "id": "019412b9-...",
      "version_number": 1,
      "instructions_md": "## Problem\nWhen users switch filters...",
      "acceptance_criteria": [{ "id": "ac-1", "title": "Filter updates list immediately", "description": "..." }],
      "expected_output_md": "Filtered tasks update synchronously...",
      "runtime_type": "react_vite",
      "test_runner": "vitest"
    }
  },
  "user_state": {
    "is_completed": false,
    "has_resumable_snapshot": true,
    "active_attempt": {
      "id": "01941300-...",
      "attempt_number": 1,
      "status": "in_progress",
      "ai_interactions_used": 1,
      "ai_interactions_limit": 5
    }
  }
}
```

---

## 5. Workspace Lifecycle & Attempt Management

> **Plain English:** Opening a lab automatically saves and stops any previous running lab, boots your container, and hands back your preview URL.

### `POST /api/v1/labs/{slug}/open`
- **Auth**: Verified Learner + CSRF (Rate limit: **10/min**)
- **What it does:**
  1. If another workspace is running for this user, snapshots it to S3 (14-day retention) and stops it cleanly.
  2. Resumes an existing `in_progress` attempt (or a recently completed attempt's retained workspace in practice mode without granting duplicate XP), or starts a fresh attempt from starter files.
- **Response `200` (already running) or `201` (started/resumed)**:
```json
{
  "attempt": { "id": "01941300-...", "attempt_number": 1, "status": "in_progress", "ai_interactions_used": 1, "ai_interactions_limit": 5 },
  "workspace": {
    "id": "01941305-...",
    "status": "running",
    "runtime_type": "react_vite",
    "app_port": 5173,
    "preview_url": "https://pv-9f2a8c1b4e.preview.devlaunch.dev",
    "resumed_from_snapshot": true,
    "idle_timeout_seconds": 1200,
    "resource_limits": { "cpu_cores": 1.0, "memory_mb": 768 }
  }
}
```
- **Errors**: `403 EMAIL_NOT_VERIFIED`, `404 LAB_NOT_FOUND`, `429 RATE_LIMITED`, `503 WORKSPACE_CAPACITY_EXCEEDED`.

### `POST /api/v1/labs/{slug}/attempts/reset`
- **Auth**: Verified Learner + CSRF (Rate limit: **max 5/hour and 15/day** to stop infinite AI hint farming)
- **What it does:** Marks an in-progress attempt `abandoned` (preserve any completed history), deletes its container/snapshot, and creates a fresh `LabAttempt` with starter files and `0/5` AI hints.
- **Request**: `{"confirm": true}` → **Response `201`**: Same shape as `/open` with incremented `attempt_number` and `resumed_from_snapshot: false`.
- **Errors**: `429 ATTEMPT_RESET_RATE_LIMITED`.

### `GET /api/v1/workspaces/{workspace_id}`
- **Auth**: Owner only → **Response `200`**: Current status, `preview_url`, `last_heartbeat_at`, `snapshot_expires_at`.

### `POST /api/v1/workspaces/{workspace_id}/heartbeat`
- **Auth**: Owner only + CSRF (Report recent learner activity at most once per 60s. An idle open tab must not keep a runtime alive.)
- **Response `200`**: `{"status": "running", "idle_seconds_remaining": 1200}`

### `POST /api/v1/workspaces/{workspace_id}/stop`
- **Auth**: Owner only + CSRF (Manual save & stop; uploads S3 snapshot with 14-day retention.)
- **Response `200`**: `{"status": "stopped", "snapshot_expires_at": "2027-01-07T14:00:00Z"}`

### `POST /api/v1/workspaces/{workspace_id}/preview-session`
- **Auth**: Owner only + CSRF
- **What it does:** Returns a short-lived bootstrap link so the Preview `<iframe>` can set an authenticated cookie for that exact preview host.
- **Response `200`**: `{"preview_bootstrap_url": "https://pv-9f2a8c1b4e.preview.devlaunch.dev/__devlaunch_auth?token=<signed_jwt>"}`

### `POST /api/v1/workspaces/{workspace_id}/ws-token`
- **Auth**: Owner only + CSRF (Rate limit: **30/min**)
- **Request**: `{"scope": "terminal", "resource_id": "<workspace_id>"}`. Use `submission` and the submission ID for grade updates.
- **Response `200`**: `{"ws_token": "<opaque_token>", "expires_in_seconds": 30}`

### `POST /api/v1/workspaces/{workspace_id}/run-app` & `POST .../run-public-tests`
- **Auth**: Owner only + CSRF
- **`/run-app`**: Convenience button to start/restart Vite or Django dev server inside the container → **`202`** `{"started": true, "app_port": 5173, "command": "..."}`.
- **`/run-public-tests`** (optional Phase 4 decision): Quick local run of `tests_public` only inside the container (never touches `tests_hidden` or awards XP) → **`200`** `{stdout, stderr, exit_code}`.

### Internal Endpoints *(Blocked From Public Internet — VPC / Proxy Only)*
- **`GET /internal/preview-auth`**: Called by Caddy `forward_auth` on `*.preview.*` requests. Verifies preview cookie ownership and returns `200` with `X-Workspace-Upstream-Host` and `X-Workspace-Upstream-Port` (or `401`/`403`).
- **`POST /internal/evaluations/{submission_id}/result`**: Called over private TLS by the evaluation worker with `X-Eval-Signature` HMAC header (`EVAL_CALLBACK_HMAC_SECRET`). Saves `EvaluationResult`, marks `LabAttempt` complete on pass, triggers idempotent XP, and broadcasts via WebSocket. (Errors: `401 INVALID_HMAC_SIGNATURE`, `404`, `409 ALREADY_FINALIZED`.)

---

## 6. Workspace File Operations (`/api/v1/workspaces/{workspace_id}/files/*`)

> **Plain English:** Powers the Monaco file tree and editor saves. Every path is checked inside `/workspace` to reject `..` tricks, symlinks pointing outside `/workspace`, binary edits, and files over 1 MB.

- **`GET .../files`**: Lists folders and files under `/workspace` (skipping `node_modules/`, `.venv/`, `.git/`).
  - **Response `200`**: `{"root": "/workspace", "entries": [{"path": "src", "type": "dir"}, {"path": "src/App.tsx", "type": "file", "size_bytes": 1840}]}`
- **`GET .../files/content?path=src/App.tsx`**: Reads one UTF-8 file → `{"path": "src/App.tsx", "content": "...", "size_bytes": 1840, "sha256": "..."}` (Errors: `400 INVALID_PATH`, `404 FILE_NOT_FOUND`, `413 FILE_TOO_LARGE`, `415 BINARY_FILE_UNSUPPORTED`).
- **`PUT .../files/content`** (+ CSRF): Saves edited text → Request `{"path": "src/App.tsx", "content": "..."}` → Response `200` `{"path": "...", "size_bytes": 1865, "sha256": "...", "saved_at": "..."}`.
- **`POST .../files/node`** (+ CSRF): Creates empty file or folder → Request `{"path": "src/utils/filter.ts", "type": "file", "content": ""}` (use `dir` for a folder) → Response `201`.
- **`PATCH .../files/rename`** (+ CSRF): Renames/moves file or folder → Request `{"old_path": "...", "new_path": "..."}` → Response `200`.
- **`DELETE .../files/node?path=src/unused.ts`** (+ CSRF): Deletes file/folder → Response `204`.

---

## 7. Real-Time WebSockets

- **`WSS /ws/workspaces/{workspace_id}/terminal/?token=<ws_token>`**:
  - **Client sends**: `{"type": "stdin", "data": "npm test\r"}` · `{"type": "resize", "cols": 120, "rows": 32}` · `{"type": "ping"}`
  - **Server sends**: `{"type": "stdout", "data": "..."}` · `{"type": "status", "state": "connected"}` · `{"type": "exit", "code": 0}` · `{"type": "error", "code": "IDLE_TIMEOUT", "message": "..."}`
- **`WSS /ws/submissions/{submission_id}/?token=<ws_token>`**:
  - **Server sends**: `{"type": "submission_update", "status": "running", "timestamp": "..."}` and `{"type": "submission_complete", "submission_id": "...", "status": "passed", "xp_awarded": 100}`.

---

## 8. Submissions & Grading (`/api/v1/attempts/{id}/submissions`, `/api/v1/submissions/{id}`)

> **Plain English:** Submit freezes your workspace into a private S3 archive, sends it to the isolated Evaluation VM, and streams back pass/fail feedback.

### `POST /api/v1/attempts/{attempt_id}/submissions`
- **Auth**: Attempt Owner + CSRF (Rate limit: **6/min**; supports optional `Idempotency-Key` header)
- Wait for all pending saves before sending. Use one new key per intentional submission and reuse it on network retries. The server checks replay first and captures only a running workspace for this attempt. No key means no reliable replay after completion.
- **Response `202 Accepted`**: `{"submission": {"id": "...", "attempt_id": "...", "submission_number": 1, "status": "queued", "queued_at": "..."}}`
- **Errors**: `409 WORKSPACE_NOT_RUNNING`, `409 SUBMISSION_ALREADY_IN_FLIGHT`, `413 WORKSPACE_SNAPSHOT_TOO_LARGE`, `429 RATE_LIMITED`.

### `GET /api/v1/attempts/{attempt_id}/submissions` & `GET /api/v1/submissions/{submission_id}`
- **Auth**: Owner only
- **`GET /submissions/{id}` Response `200`**:
```json
{
  "id": "01941399-...",
  "status": "failed",
  "submission_number": 1,
  "queued_at": "2026-12-24T14:20:00Z",
  "started_at": "2026-12-24T14:20:01Z",
  "completed_at": "2026-12-24T14:20:08Z",
  "xp_awarded": 0,
  "newly_unlocked_achievements": [],
  "evaluation": {
    "passed": false,
    "total_tests": 5,
    "passed_tests": 3,
    "failed_tests": 2,
    "skipped_tests": 0,
    "duration_ms": 4820,
    "failure_category": "test_failure",
    "public_summary": [
      { "name": "renders initial tasks", "status": "passed", "duration_ms": 42, "error_message": null },
      { "name": "updates filter immediately", "status": "failed", "duration_ms": 118, "error_message": "Expected 2 items, received 5" }
    ],
    "hidden_summary": {
      "total": 3, "passed": 2, "failed": 1,
      "criterion_hints": ["Verify edge case behavior when clearing an active search filter."]
    },
    "stdout_excerpt": "...",
    "stderr_excerpt": "..."
  }
}
```
*(Hidden output must be restricted to approved counts and criteria. See the [grader limitation](EVALUATION_ENGINE.md).)*

---

## 9. AI Mentor Endpoints (`/api/v1/attempts/{attempt_id}/mentor/*`)

> **Plain English:** Lets learners ask up to **5 questions per attempt**. If the LLM API fails (`503`), your hint count does **not** go down.

### `GET /api/v1/attempts/{attempt_id}/mentor`
- **Auth**: Attempt Owner
- **Response `200`**: Returns `interactions_used`, `interactions_limit` (`5`), `interactions_remaining`, `current_hint_level`, and learner-visible message list. Omit internal provider diagnostics and raw context.

### `POST /api/v1/attempts/{attempt_id}/mentor/messages`
- **Auth**: Attempt Owner + CSRF (Rate limit: **10/min**)
- **Request**:
```json
{
  "message": "I updated handleFilterChange, why does the test still fail?",
  "selected_file_paths": ["src/App.tsx", "src/components/FilterBar.tsx"],
  "error_log_excerpt": "AssertionError: expected 2 items, got 5",
  "submission_id": "01941399-..."
}
```
- **Response `201`**:
```json
{
  "interaction": {
    "id": "01941410-...",
    "sequence_number": 2,
    "assistant_response": "Inspect the effect in `App.tsx` that writes to `filteredTasks`.",
    "hint_level": 2,
    "focus_files": ["src/App.tsx"],
    "next_step_question": "Which update runs last after you switch filters?"
  },
  "quota": { "interactions_used": 2, "interactions_limit": 5, "interactions_remaining": 3 }
}
```
- **Errors**: `403 AI_QUOTA_EXCEEDED`, `400 MESSAGE_TOO_LONG` (>2,000 chars), `503 LLM_PROVIDER_UNAVAILABLE` *(quota unchanged)*.

---

## 10. XP & Progress Dashboard (`/api/v1/progress/*`)

All progress routes use the current user only.

- **`GET /api/v1/progress/summary`**: Total XP, current & longest streaks, React/Django track completion (`completed / 20`), recent submissions.
- **`GET /api/v1/progress/xp-history`**: Paginated ledger of `XPTransaction` items.
- **`GET /api/v1/progress/achievements`**: All badges showing which ones are unlocked (`unlocked_at`) vs. locked (`null`).

---

## 11. Admin & Lab Review Endpoints (`/api/v1/admin/*`)

Apply server permissions in both Django Admin and the API. Audit every administrative mutation. Use CSRF for all browser writes.

| Route | Who and what |
|---|---|
| `GET /api/v1/admin/labs` | Reviewers and admins see draft, in-review, published and archived rows with CI and review status. |
| `POST /api/v1/admin/labs/{slug}/versions/{version_id}/review` | Body includes `action` and `notes`. Reviewers and admins may approve or reject. Only admins may publish or archive. Check that the version belongs to this lab. Publish requires CI success **and** human approval of this version. Return 403 for role denial or 409 for a missing gate, including `VERSION_NOT_CI_VALIDATED`. |
| `GET /api/v1/admin/workspaces/metrics` | Admin only. Counts, node utilization and queue depth, excluding private code. |
| `POST /api/v1/admin/workspaces/{workspace_id}/terminate` | Admin only. Record actor, reason and outcome, revoke access and confirm runtime removal. |

## 12. Cross-service contracts and gaps

**Health** — `GET /api/v1/health` returns 200 and `{"status":"ok"}` for a live service. Keep dependency details private. The preview bootstrap below is implied by the existing preview-session response.

| Request | Minimum behavior and backing data |
|---|---|
| `GET /__devlaunch_auth?token=…` on the preview host | Caddy routes this reserved path to trusted code. Validate the short-lived grant, its owner, live session, host and running workspace. Consume it once, set the host-only preview cookie and redirect to a clean URL. Reject stale or mismatched grants. Never forward this path to the lab. |
| `GET /internal/preview-auth` | Authenticate the proxy. Resolve the original host against `Workspace.preview_token`. Return only a trusted agent route for this workspace and port. Strip client-supplied routing headers first. |
| `POST /internal/evaluations/{submission_id}/result` | Signed body identifies job, submission and pinned version, outcome, runner, duration, counts, public details and safe hidden summary. Match the active dispatch, validate counts and state, then commit the result and reward. Return 200 after commit. A duplicate terminal callback gets `409 ALREADY_FINALIZED` and cannot change XP. |

### Proposed additions for review

These fill missing interactions. Route names and payload extensions here remain proposals.

| Gap | Smallest proposed contract | Source and failure |
|---|---|---|
| V2 is published while Alex resumes V1 | Include `attempt.lab_version_id` and a learner-safe `pinned_version` in open/reset. Add `GET /api/v1/attempts/{attempt_id}` for a dashboard reload with status, workspace ID, expiry and quota. | Owner-only `LabAttempt`, `Workspace` and `LabVersion`. Never substitute current instructions. Return 404 for inaccessible attempts. |
| Reviewer needs evidence | `GET /api/v1/admin/labs/{slug}/versions/{version_id}` returns sanitized CI report, commit and sign-off to reviewer/admin. | Validate lab membership, exclude credentials and private URLs. Use Django Admin for account management. |
| Worker has no database access | Signed `POST /internal/evaluations/{submission_id}/started` with current task ID. Return 200 for first or repeated start, 409 for stale/final work. | Django sets `Submission.started_at` and `running`, then broadcasts. If omitted, avoid claiming precise live starts. |
| Archived files change during editing | Send the last read checksum as an optional write precondition. Return 409 on mismatch and keep the local buffer for comparison. | Requires agent-side coordination with terminal writes. Detecting all races remains an implementation challenge. |
| Slow or conflicting work | Specify 409 for reset during grading, expired restore needing a decision, or an overlapping mentor request. Distinguish policy rejection from provider outage. | See [open questions](ARCHITECTURE_REVIEW_REPORT.md). Existing 403 at quota and 503 on outage remain unchanged. |

### How responses map to records

- `preferred_track_slug` resolves to `UserProfile.preferred_track_id`. `completed_labs` counts distinct completed labs. The denominator follows published labs during the prototype.
- `app_port` comes from the pinned version and must match the workspace route. `preview_url` and `resumed_from_snapshot` are calculated when opening. Return actual running status. A 202 from run-app means startup was requested.
- `evaluation` is nullable while queued and on early infrastructure failure. `xp_awarded` sums completion ledger entries for **this submission**. Accurate `newly_unlocked_achievements` history needs a triggering link as described in [database design](DATABASE_DESIGN.md).
- Mentor `assistant_response` maps from validated `hint_markdown`. Focus files and the next question come from structured output. Quota remaining equals limit minus used. Validate attached submission ownership **and** attempt.
- Submission sockets require an owner ticket tied to that submission even after stop. Terminal tickets require a running workspace. Reconnect with a new ticket and fetch the HTTP resource to recover any missed result.
