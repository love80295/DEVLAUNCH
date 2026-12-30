# DevLaunch — Database Architecture (`DATABASE_DESIGN.md`)

[Guide](../README.md) · [Glossary](GLOSSARY.md) · [Review and open decisions](ARCHITECTURE_REVIEW_REPORT.md)

---

## 1. The Database in Plain English (5 Simple Story Groups)

Instead of trying to memorize 16 tables at once, group them into **5 simple questions**:

1. **Group 1 — Who is the learner?** (`User`, `UserProfile`, `AuthToken`)
   - Stores login details, whether they verified their email, their display name, and cached XP/streak totals.
2. **Group 2 — What labs can they solve?** (`Track`, `Lab`, `LabVersion`)
   - Tracks (`react`, `django`), the list of 40 labs, and **frozen versions** of each lab (`LabVersion`) so editing a lab typo later doesn't break someone currently halfway through solving it.
3. **Group 3 — What are they working on right now?** (`LabAttempt`, `Workspace`)
   - When you open a lab, you start a **`LabAttempt`** (which tracks your 0–5 AI hints) and get a **`Workspace`** container. A partial index reserves one active workspace row per learner. The agent must also enforce this on the host.
4. **Group 4 — How did grading go?** (`Submission`, `EvaluationResult`)
   - Every time you click **Submit**, it creates a **`Submission`** inside your current `LabAttempt`. You can fail and retry as many times as you want inside one attempt. **`EvaluationResult`** stores what passed/failed without leaking hidden tests.
5. **Group 5 — AI Help & Rewards** (`AIConversation`, `AIInteraction`, `XPTransaction`, `Achievement`, `UserAchievement`)
   - Tracks your 5 progressive hints per attempt and ensures **XP is paid only once** the first time you pass a lab.

## Relationships in two views

```mermaid
erDiagram
    User ||--o| UserProfile : has
    User ||--o{ AuthToken : receives
    Track |o--o{ UserProfile : preferred_by
    Track ||--o{ Lab : contains
    User |o--o{ Lab : creates
    User |o--o{ Lab : reviews
    Lab ||--o{ LabVersion : versions
    Lab |o--o| LabVersion : active_pointer
    User ||--o{ LabAttempt : starts
    Lab ||--o{ LabAttempt : groups
    LabVersion ||--o{ LabAttempt : pins
    LabAttempt ||--o| Workspace : uses
    User ||--o{ Workspace : owns
    User |o--o{ AuditLog : acts
```

A circle means zero is allowed, a bar means one and a fork means many. Read `Lab ||--o{ LabVersion` as one lab with zero or many versions. Only one can be active for new starts. An older attempt still points at its own version.

```mermaid
erDiagram
    LabAttempt ||--o{ Submission : captures
    User ||--o{ Submission : sends
    LabVersion ||--o{ Submission : grades
    Submission ||--o| EvaluationResult : yields
    LabAttempt ||--o| AIConversation : opens
    User ||--o{ AIConversation : owns
    LabVersion ||--o{ AIConversation : guides
    AIConversation ||--o{ AIInteraction : records
    LabAttempt ||--o{ AIInteraction : budgets
    User ||--o{ XPTransaction : earns
    Lab |o--o{ XPTransaction : rewards
    LabAttempt |o--o{ XPTransaction : explains
    Submission |o--o{ XPTransaction : triggers
    User ||--o{ UserAchievement : unlocks
    Achievement ||--o{ UserAchievement : defines
```

One attempt can have many submissions and one chat. A queued submission has no scorecard yet. Some ledger entries may be adjustments, so the lab links are optional in the general diagram and mandatory for a lab completion.

### Quick Jargon Translator (Terms Used Below)
- **`UUID` (Primary Key)**: A random-looking unique ID (like `019412a0-...`) instead of predictable numbers `1, 2, 3`, which still requires an ownership check.
- **`TIMESTAMPTZ`**: A date+time stored safely in UTC timezone.
- **`JSONB`**: Structured JSON stored inside a column (great for flexible lists like acceptance criteria or test results).
- **`Partial Unique Index`**: A smart database rule that enforces uniqueness *only when a condition is true* (for example: *"Allow many stopped workspaces for a user in history, but strictly ONLY ONE `running` workspace at a time!"*).

---

## 2. Table-by-Table Breakdown (Every Table Explained Simply)

The [Django app layout](PROJECT_STRUCTURE.md) determines where models live. Django owns `auth_user`. The `users` app owns `users_userprofile` and the future token model. Other table names remain design references. `labs` owns `curriculum_*`, `attempts` owns `workspaces_lab_attempt` and `progress` owns `gamification_*`.

### Initial PostgreSQL schema

Module 1, Step 4 applied 19 migrations. These are the 11 tables and columns observed in the local public schema. Later product tables in this document remain planned.

| Table | Columns | Purpose |
|---|---|---|
| `auth_user` | id, password, last_login, is_superuser, username, first_name, last_name, email, is_staff, is_active, date_joined | Django accounts |
| `users_userprofile` | id, role, plan_tier, is_email_verified, created_at, updated_at, user_id | DevLaunch account details |
| `auth_group` | id, name | Named permission groups |
| `auth_permission` | id, name, content_type_id, codename | Permissions for each model |
| `auth_group_permissions` | id, group_id, permission_id | Group grants |
| `auth_user_groups` | id, user_id, group_id | Group membership |
| `auth_user_user_permissions` | id, user_id, permission_id | Direct user grants |
| `django_admin_log` | id, action_time, object_id, object_repr, action_flag, change_message, content_type_id, user_id | Admin changes |
| `django_content_type` | id, app_label, model | Registered model types |
| `django_migrations` | id, app, name, applied | Applied migration history |
| `django_session` | session_key, session_data, expire_date | Django sessions, including Admin |

PostgreSQL validated `UNIQUE(username)` and five profile constraints. The profile has a UUID primary key, a unique integer account link, a foreign key to `auth_user.id`, and checks named `profile_valid_role` and `profile_valid_plan`. All seven profile columns require values. Django supplies the defaults and timestamps on save. The foreign key is initially deferred, so PostgreSQL checks it at transaction commit. Django handles the cascade on ORM deletion.

### Group 1: Users & Login Security

#### 2.1 `auth_user` (`User`)

Use [Django's built-in User](https://docs.djangoproject.com/en/5.2/ref/contrib/auth/) with its standard manager, admin and permissions. The former `accounts_user` design was replaced before any tables existed. No data was converted. All account references, including review, audit and achievement links, use integer user IDs. Other resource UUIDs are unchanged.

| Column | PostgreSQL type | Purpose |
|---|---|---|
| `id` | `INTEGER` | Django's automatic primary key. |
| `username` | `VARCHAR(150)` | Required, unique. Use the normalized email as the login name. |
| `email` | `VARCHAR(254)` | Django allows blanks and duplicates. The [approved signup policy](API_CONTRACT.md#identity-decisions-before-registration) requires the normalized username value in this column too. |
| `password` | `VARCHAR(128)` | Django's encoded password. New hashes use Argon2id. |
| `first_name`, `last_name` | `VARCHAR(150)` | Optional built-in names. |
| `is_active`, `is_staff`, `is_superuser` | `BOOLEAN` | Account access, admin entry and full Django permissions. |
| `date_joined`, `last_login` | `TIMESTAMPTZ` | Account creation time and most recent login. |

Django manages group and individual permissions through its own linking tables. The current model needs no PostgreSQL `citext` extension.

#### 2.2 `users_userprofile` (`UserProfile`)

This table replaces the proposed `accounts_user_profile`. It keeps DevLaunch data separate from authentication.

| Column | PostgreSQL type | Rule | Purpose |
|---|---|---|---|
| `id` | `UUID` | Primary key | Profile ID generated by Django. |
| `user_id` | `INTEGER` | Required, unique FK to `auth_user.id` | Connects a profile to its account. |
| `role` | `VARCHAR(20)` | `learner` by default, `reviewer` or `admin` | Product role. |
| `plan_tier` | `VARCHAR(20)` | `free_beta` by default, `free` or `pro` | Membership plan. |
| `is_email_verified` | `BOOLEAN` | Default false | Verification status of the current account email. |
| `created_at`, `updated_at` | `TIMESTAMPTZ` | Managed by Django | First save and most recent ordinary profile save. |

A profile must belong to one account. The unique foreign key allows at most one profile per account. Django follows `profile.user` to the account and `related_name='profile'` supplies the reverse lookup. Django's `on_delete=models.CASCADE` removes the profile when the account is deleted through the ORM. Deleting a profile leaves the account in place.

Future registration must create both rows in one transaction. Django Admin and `createsuperuser` can create an account alone. No signal creates a profile. When a profile is missing, accessing `user.profile` raises `UserProfile.DoesNotExist`. A missing profile must grant no product privileges.

Example after migrations, for an account with a profile:

```python
from django.contrib.auth.models import User
from users.models import UserProfile

user = User.objects.get(pk=1)
profile = UserProfile.objects.get(user=user)
print(user.profile.role)
print(profile.user.username)
```

**Planned profile additions.** The following fields remain future work. The product requirements for onboarding, display names and progress still apply.

| Column | Type | Rules | Purpose |
|---|---|---|---|
| `display_name` | `VARCHAR(80)` | Required | Name shown in IDE header and dashboard |
| `avatar_url` | `VARCHAR(500)` | Optional | Profile image URL |
| `bio` | `VARCHAR(300)` | Default `''` | Short learner intro |
| `experience_level` | `VARCHAR(20)` | `'beginner'`, `'junior'`, `'intermediate'` | Helps tailor dashboard onboarding |
| `preferred_track_id` | `UUID` | Optional FK -> `curriculum_track` | React or Django track preference |
| `total_xp` | `INTEGER` | `>= 0`, Default `0` | Cached total XP (updated in the exact same DB transaction as `XPTransaction`) |
| `current_streak_days`, `longest_streak_days` | `INTEGER` | `>= 0`, Default `0` | Consecutive active days |
| `last_active_date` | `DATE` | Optional | Last UTC day learner solved/worked on a lab |

#### 2.3 `accounts_auth_token` (`AuthToken`)
**What it is:** Temporary one-time verification links for **"Verify Your Email"** and **"Reset Password"**.

| Column | Type | Rules | Plain-English Purpose |
|---|---|---|---|
| `id` | `UUID` | Primary Key | Token row ID |
| `user_id` | `INTEGER` | FK -> `auth_user` | Who this link belongs to |
| `token_hash` | `CHAR(64)` | Unique, Required | SHA-256 hash of the emailed token (raw secret is never saved in DB) |
| `purpose` | `VARCHAR(30)` | `'email_verify'` or `'password_reset'` | Prevents using a verify token as a password reset! |
| `expires_at` | `TIMESTAMPTZ` | Required | 24h expiry for verify; 1h for password reset |
| `used_at` | `TIMESTAMPTZ` | Optional | Filled on successful token consumption so links only work once |
| `created_at` | `TIMESTAMPTZ` | Default `NOW()` | Creation time |

---

### Group 2: Learning Content (Tracks, Labs & Versions)

#### 2.4 `curriculum_track` (`Track`)
**What it is:** Top-level learning paths (`react` and `django`).

| Column | Type | Rules | Plain-English Purpose |
|---|---|---|---|
| `id` | `UUID` | Primary Key | Track ID |
| `slug` | `VARCHAR(50)` | Unique, Required | URL slug (`'react'`, `'django'`) |
| `name` | `VARCHAR(100)` | Required | Display title (`'React Engineering'`, `'Django Backend'`) |
| `description`, `icon_name` | `TEXT` / `VARCHAR` | Required | UI card description & icon |
| `display_order` | `SMALLINT` | Default `0` | Display order on homepage |
| `is_published` | `BOOLEAN` | Default `FALSE` | Hides unfinished tracks from learners |
| `created_at`, `updated_at` | `TIMESTAMPTZ` | Auto-managed | Timestamps |

#### 2.5 `curriculum_lab` (`Lab`)
**What it is:** Represents one coding task (e.g., *"Fix Stale Filter State in TaskFlow"*), including its difficulty, XP value, and publish approval status.

| Column | Type | Rules | Plain-English Purpose |
|---|---|---|---|
| `id` | `UUID` | Primary Key | Lab ID |
| `track_id` | `UUID` | FK -> `curriculum_track` (`PROTECT`) | Which track it belongs to (`PROTECT` prevents deleting a track that still has labs) |
| `slug` | `VARCHAR(100)` | Unique, Required | URL slug (`'react-01-taskflow-state-bug'`) |
| `title`, `summary` | `VARCHAR` | Required | Card title & short summary |
| `difficulty` | `VARCHAR(20)` | `'beginner'`, `'intermediate'`, `'advanced'` | Difficulty badge |
| `xp_reward` | `INTEGER` | `> 0` | XP earned on first pass (e.g., 100 / 200 / 350) |
| `estimated_minutes` | `SMALLINT` | `> 0` | Expected completion time |
| `display_order` | `SMALLINT` | Default `0` | Ordering inside the track |
| `source_repo_name`, `source_repo_url` | `VARCHAR` | Default `''` | Attribution for the source public repo |
| `status` | `VARCHAR(20)` | `'draft'`, `'in_review'`, `'published'`, `'archived'` | Review workflow state |
| `active_version_id` | `UUID` | Optional FK -> `curriculum_lab_version` | Which frozen `LabVersion` new learners get |
| `created_by_id`, `reviewed_by_id` | `INTEGER` | Optional FK -> `auth_user` | Who created and who human-reviewed it |
| `published_at`, `created_at`, `updated_at` | `TIMESTAMPTZ` | Auto/Nullable | Publishing & edit timestamps |

#### 2.6 `curriculum_lab_version` (`LabVersion`)
**What it is:** A frozen, immutable snapshot of a lab synced from Git (`lab-content/`).
*Real-world example:* If a learner starts Lab 1 on Monday and you fix a typo in Lab 1 on Tuesday (creating `version_number = 2`), the learner stays pinned to `version_number = 1` so their files and tests don't suddenly shift underneath them.

| Column | Type | Rules | Plain-English Purpose |
|---|---|---|---|
| `id` | `UUID` | Primary Key | Version ID |
| `lab_id` | `UUID` | FK -> `curriculum_lab` | Parent lab |
| `version_number` | `INTEGER` | Unique per `(lab_id, version_number)` | v1, v2, v3... |
| `git_commit_sha` | `VARCHAR(64)` | Required | Exact Git commit this version came from |
| `manifest_json` | `JSONB` | Required | Parsed `lab.yaml` configuration |
| `instructions_md`, `expected_output_md` | `TEXT` | Required | Task brief & expected outcome shown to learners |
| `acceptance_criteria_json` | `JSONB` | Required | Checklist items shown in UI |
| `hints_json` | `JSONB` | Required | Author hint rules for the AI Mentor (**never shown raw to learners**) |
| `runtime_type` | `VARCHAR(30)` | `'react_vite'`, `'django_sqlite'`, `'django_postgres'` | Determines container runtime setup |
| `runtime_image_tag` | `VARCHAR(200)` | Required | Prebuilt image tag. Also record its immutable digest in the pinned manifest. |
| `test_runner` | `VARCHAR(30)` | `'vitest'`, `'jest'`, `'pytest'`, `'playwright_vitest'`, `'playwright_pytest'` | Which grading script runs |
| `requires_playwright` | `BOOLEAN` | Default `FALSE` | Routes grading to the browser-test queue |
| `app_port`, `start_command` | `INTEGER` / `VARCHAR` | Required | Dev server port (`5173` / `8000`) & start command |
| `starter_bundle_key`, `public_tests_bundle_key` | `VARCHAR(300)` | Required | S3 paths copied into the learner's workspace |
| `hidden_tests_bundle_key`, `solution_bundle_key` | `VARCHAR(300)` | Required | **Server-only S3 paths** — never sent to Workspace VMs or learner APIs |
| `starter_checksum`, `hidden_tests_checksum` | `CHAR(64)` | Required | SHA-256 verification hashes |
| `ci_validated` | `BOOLEAN` | Default `FALSE` | `TRUE` only if automated CI proved starter fails & solution passes |
| `ci_validation_report_json` | `JSONB` | Default `{}` | Saved CI test run proof |
| `review_status`, `review_notes` | `VARCHAR` / `TEXT` | `'pending'`, `'approved'`, `'rejected'` | Human reviewer sign-off |
| `created_at` | `TIMESTAMPTZ` | Default `NOW()` | Sync timestamp |

---

### Group 3: Active Learning Sessions (`LabAttempt` & `Workspace`)

#### 2.7 `workspaces_lab_attempt` (`LabAttempt`)
**What it is:** One "try" at solving a lab from start until either passing or clicking **Reset Attempt**.
*Important rule:* If you submit buggy code 4 times and pass on the 5th try, all 5 submissions live inside **1 `LabAttempt`** and share the same **5 AI Mentor hints**. Clicking **Reset Attempt** marks the old attempt `abandoned` and creates a brand new `LabAttempt` with `0/5` hints.

| Column | Type | Rules | Plain-English Purpose |
|---|---|---|---|
| `id` | `UUID` | Primary Key | Attempt ID |
| `user_id` | `INTEGER` | FK -> `auth_user` | Learner |
| `lab_id` | `UUID` | FK -> `curriculum_lab` | Lab being solved |
| `lab_version_id` | `UUID` | FK -> `curriculum_lab_version` (`PROTECT`) | Frozen version pinned when attempt began |
| `attempt_number` | `INTEGER` | Unique per `(user_id, lab_id, attempt_number)` | Attempt #1, #2, #3... |
| `status` | `VARCHAR(20)` | `'in_progress'`, `'completed'`, `'abandoned'` | Current state |
| `ai_interactions_used` | `SMALLINT` | `0 <= used <= limit` (DB `CHECK`) | Hints used so far (0..5) |
| `ai_interactions_limit` | `SMALLINT` | Default `5` | Max hints allowed |
| `started_at`, `completed_at`, `abandoned_at`, `last_activity_at` | `TIMESTAMPTZ` | Auto/Nullable | Lifecycle timestamps |

**Database Safety Rule:**
- `uq_active_attempt_per_user_lab`: Only **one** `in_progress` attempt can exist at a time per `(user_id, lab_id)`.

#### 2.8 `workspaces_workspace` (`Workspace`)
**What it is:** Tracks the cloud coding container (and its S3 backup snapshot) for a `LabAttempt`.

| Column | Type | Rules | Plain-English Purpose |
|---|---|---|---|
| `id` | `UUID` | Primary Key | Workspace ID |
| `attempt_id` | `UUID` | Unique FK -> `workspaces_lab_attempt` | 1-to-1 with an attempt |
| `user_id` | `INTEGER` | FK -> `auth_user` | Owner |
| `host_node_id`, `container_id` | `VARCHAR` | Nullable | Which Workspace VM & container ID is running right now |
| `runtime_type` | `VARCHAR(30)` | Required | `react_vite`, `django_sqlite`, etc. |
| `preview_token` | `VARCHAR(64)` | Unique, Required | DNS-safe prefix up to 63 characters (`pv-9f2a` in `pv-9f2a.preview.devlaunch.dev`) |
| `internal_ip`, `internal_port` | `INET` / `INTEGER` | Nullable / Required | Private container IP & app port (`5173`/`8000`) |
| `status` | `VARCHAR(20)` | `'creating'`, `'running'`, `'stopping'`, `'stopped'`, `'error'`, `'destroyed'`, `'expired'` | Container state |
| `latest_snapshot_key`, `snapshot_checksum`, `snapshot_size_bytes` | `VARCHAR`/`CHAR`/`BIGINT` | Nullable | S3 recovery archive location & verification hash |
| `snapshot_expires_at` | `TIMESTAMPTZ` | Nullable | Automatically set to `stopped_at + 14 days` |
| `last_heartbeat_at`, `last_saved_at` | `TIMESTAMPTZ` | Nullable | Used by the 20-minute idle auto-sleep checker |
| `started_at`, `stopped_at`, `destroyed_at`, `error_message` | `TIMESTAMPTZ` / `TEXT` | Nullable / Default `''` | Lifecycle audit & error diagnostics |
| `created_at`, `updated_at` | `TIMESTAMPTZ` | Auto-managed | Timestamps |

**Database Safety Rule (1 Active Workspace per User):**
- `uq_one_active_workspace_per_user`: `UNIQUE (user_id) WHERE status IN ('creating', 'running', 'stopping')`. This rejects competing active rows. Reconcile actual containers separately before freeing a reservation.

---

### Group 4: Grading & Evaluation Results

#### 2.9 `submissions_submission` (`Submission`)
**What it is:** Created each time the learner clicks **Submit Solution**—freezes a snapshot of their code in S3 and tracks grading progress.

| Column | Type | Rules | Plain-English Purpose |
|---|---|---|---|
| `id` | `UUID` | Primary Key | Submission ID |
| `attempt_id` | `UUID` | FK -> `workspaces_lab_attempt` | Parent attempt |
| `user_id` | `INTEGER` | FK -> `auth_user` | Submitter |
| `lab_version_id` | `UUID` | FK -> `curriculum_lab_version` (`PROTECT`) | Which official tests to run |
| `submission_number` | `INTEGER` | Unique per `(attempt_id, submission_number)` | Submit #1, #2, #3 inside the attempt |
| `snapshot_key`, `snapshot_checksum`, `snapshot_size_bytes` | `VARCHAR`/`CHAR`/`BIGINT` | Required | Immutable frozen S3 code snapshot (kept 90 days) |
| `status` | `VARCHAR(20)` | `'queued'`, `'running'`, `'passed'`, `'failed'`, `'timed_out'`, `'infra_error'` | Live grading state |
| `celery_task_id`, `idempotency_key` | `VARCHAR(128)` | Nullable / Unique per attempt | Background job ID + double-click protection |
| `queued_at`, `started_at`, `completed_at` | `TIMESTAMPTZ` | Auto/Nullable | Grading timing |

#### 2.10 `submissions_evaluation_result` (`EvaluationResult`)
**What it is:** The final scorecard for a `Submission`—contains full details for public tests, but **only safe summary counts & author clues** for hidden tests.

| Column | Type | Rules | Plain-English Purpose |
|---|---|---|---|
| `id` | `UUID` | Primary Key | Result ID |
| `submission_id` | `UUID` | Unique FK -> `submissions_submission` | 1-to-1 with submission |
| `passed` | `BOOLEAN` | Required | `TRUE` only if 100% of required public + hidden tests pass |
| `total_tests`, `passed_tests`, `failed_tests`, `skipped_tests` | `INTEGER` | Default `0` | Aggregate test numbers |
| `public_summary_json` | `JSONB` | Required | Per-test list (`name`, `status`, `duration_ms`, `error_message`) |
| `hidden_summary_json` | `JSONB` | Required | Sanitized `{total, passed, failed, criterion_hints}` — NEVER contains hidden test code |
| `stdout_excerpt`, `stderr_excerpt` | `TEXT` | Max 16 KB | Truncated sanitized console output |
| `duration_ms`, `runner_version`, `exit_code` | `INTEGER`/`VARCHAR` | Required/Nullable | Diagnostics |
| `failure_category` | `VARCHAR(30)` | `'test_failure'`, `'syntax_error'`, `'runtime_error'`, `'timeout'`, `'oom'`, `'infra_error'`, `NULL` | Tells learner *why* grading failed (e.g., infinite loop vs failed assertion) |
| `created_at` | `TIMESTAMPTZ` | Default `NOW()` | Timestamp |

---

### Group 5: AI Mentor & Gamification (XP + Badges)

#### 2.11 `mentor_ai_conversation` (`AIConversation`)
**What it is:** Holds the AI Mentor chat thread for one `LabAttempt` and tracks how far the hint level has escalated (`0..5`).

| Column | Type | Rules | Plain-English Purpose |
|---|---|---|---|
| `id` | `UUID` | Primary Key | Conversation ID |
| `attempt_id` | `UUID` | Unique FK -> `workspaces_lab_attempt` | 1-to-1 with attempt |
| `user_id` | `INTEGER` | FK -> `auth_user` | Owner |
| `lab_version_id` | `UUID` | FK -> `curriculum_lab_version` | Pinned lab version |
| `current_hint_level` | `SMALLINT` | `0..5` | Escalates progressively with each successful hint |
| `created_at`, `updated_at` | `TIMESTAMPTZ` | Auto-managed | Timestamps |

#### 2.12 `mentor_ai_interaction` (`AIInteraction`)
**What it is:** One Q&A turn inside an `AIConversation`.
*Fairness rule:* Failed AI provider calls are saved with `status = 'failed_provider'` and `sequence_number = NULL`, so they **never burn one of the user's 5 hint slots**.

| Column | Type | Rules | Plain-English Purpose |
|---|---|---|---|
| `id` | `UUID` | Primary Key | Interaction ID |
| `conversation_id`, `attempt_id` | `UUID` | FKs | Parent conversation & attempt |
| `sequence_number` | `SMALLINT` | `1..5` or `NULL` | Assigned ONLY when `status = 'succeeded'` |
| `user_message` | `TEXT` | Required | Learner's question (max 2,000 chars) |
| `context_metadata_json` | `JSONB` | Default `{}` | Records which files were attached & how many secrets were scrubbed |
| `assistant_response`, `structured_output_json` | `TEXT` / `JSONB` | Default `''` / `{}` | Hint shown to learner + Pydantic JSON (`focus_files`, `next_step_question`) |
| `hint_level` | `SMALLINT` | `1..5` | Progressive level used |
| `provider`, `model_name` | `VARCHAR` | Required | e.g., `gemini` / `openai` / `anthropic` |
| `prompt_tokens`, `completion_tokens`, `latency_ms` | `INTEGER` | Default `0` | Cost and latency monitoring |
| `status` | `VARCHAR(30)` | `'pending'`, `'succeeded'`, `'failed_provider'`, `'rejected_policy'` | Whether it succeeded or failed |
| `error_code` | `VARCHAR(60)` | Nullable | Reason if failed |
| `created_at` | `TIMESTAMPTZ` | Default `NOW()` | Timestamp |

**Database Safety Rule:**
- `uq_ai_succeeded_seq`: `UNIQUE (conversation_id, sequence_number) WHERE status = 'succeeded'`. Combine with the explicit checks below. A unique index alone admits null or out-of-range numbers.

#### 2.13 `gamification_xp_transaction` (`XPTransaction`)
**What it is:** Append-only bank ledger of every XP gain (like a bank statement—rows are never overwritten).

| Column | Type | Rules | Plain-English Purpose |
|---|---|---|---|
| `id` | `UUID` | Primary Key | Ledger entry ID |
| `user_id` | `INTEGER` | FK -> `auth_user` | Earner |
| `lab_id`, `attempt_id`, `submission_id` | `UUID` | Optional FKs | Which lab & passing submission earned this XP |
| `source_type` | `VARCHAR(30)` | `'lab_completion'`, `'achievement_bonus'`, `'admin_adjustment'` | Reason for XP |
| `amount` | `INTEGER` | `<> 0` | XP amount |
| `description` | `VARCHAR(200)` | Required | Human-readable ledger entry |
| `idempotency_key` | `VARCHAR(140)` | Unique, Required | e.g. `lab_completion:<user_id>:<lab_id>` |
| `created_at` | `TIMESTAMPTZ` | Default `NOW()` | Earned timestamp |

**Database Safety Rule (No Duplicate XP):**
- `uq_one_xp_per_user_lab`: `UNIQUE (user_id, lab_id) WHERE source_type = 'lab_completion'`. Even if a user resets a completed lab and passes it again, PostgreSQL guarantees XP is awarded **only once**.

#### 2.14 `gamification_achievement` & `gamification_user_achievement`
**What they are:** Catalog of earnable badges (`First Lab Solved`, `5 React Labs`) and which user unlocked which badge. (`xp_bonus` stays `0` in MVP so XP comes purely from first-time lab completions.)

#### 2.15 `core_audit_log` (`AuditLog`)
**What it is:** Security history log recording failed logins, attempt resets, lab publishing, and admin container terminations.

---

## 3. Performance Indexes (Explained Simply)

Indexes help PostgreSQL narrow a search. Validate each against actual queries and avoid duplicating indexes already created by unique constraints.

| Table | What We Index | Why (Real-World Query) |
|---|---|---|
| `curriculum_lab` | `(track_id, status, display_order)` | Loads the React or Django lab list page instantaneously. |
| `workspaces_lab_attempt` | `(user_id, lab_id, attempt_number DESC)` | Finds the learner's latest attempt when opening a lab. |
| `workspaces_workspace` | `(status, last_heartbeat_at)` *(only `running`)* | Lets the 1-minute idle checker spot asleep containers immediately. |
| `workspaces_workspace` | `(snapshot_expires_at)` *(only `stopped`)* | Lets the nightly cleanup delete snapshots older than 14 days. |
| `workspaces_workspace` | `(host_node_id, status)` *(only active)* | Counts how busy each Workspace VM is before placing a new user. |
| `submissions_submission` | `(attempt_id, queued_at DESC)` | Loads submission history for the current lab. |
| `submissions_submission` | `(status, queued_at)` *(only `queued`/`running`)* | Detects crashed grading jobs older than 3 minutes. |
| `mentor_ai_interaction` | `(conversation_id, created_at ASC)` | Loads the AI Mentor chat thread in order. |
| `gamification_xp_transaction` | `(user_id, created_at DESC)` | Shows the learner's XP history page. |

---

## 4. How Data Ages & Cleans Up Automatically

1. **Workspace Snapshots (14-Day Rule)**: Stopping a container saves a `.tar.zst` backup in S3 and sets `snapshot_expires_at = stopped_at + 14 days`. After 14 days, a nightly job deletes the S3 file and marks the workspace `expired` (preserving progress subject to account deletion).
2. **Submission Snapshots (90-Day Rule)**: Submitted code archives stay in S3 for 90 days for debugging, then expire automatically via S3 lifecycle policy.
3. **Never Break Old Attempts When Updating Labs**: Labs and versions use Django `on_delete=PROTECT` / soft archiving (`archived`), never hard deletes, so completed learner records remain valid.
4. **Deleting a User Account**: First stops any active container and removes their S3 snapshots, then cascades personal rows (`User`, `UserProfile`, `LabAttempt`, `Workspace`, `XPTransaction`), while anonymizing `AuditLog.actor_user_id` to `NULL`.

## 5. Rules spanning multiple tables

**Example.** A1 belongs to Alex and pins V1. A submission that names A1 and another learner's ID could satisfy two independent foreign keys. The submission service must derive its owner and version from A1. Filtering by the supplied IDs alone could expose private results.

| Invariant | How to enforce or verify it |
|---|---|
| Identity and membership | Create the user and profile together during registration. Use the unique normalized username for product email identity. Check both account fields agree. Staff access and role checks are separate. A disabled account loses active access. |
| Version integrity | The active version must belong to its lab and pass CI and review. Pin the version from that same lab. Freeze content and artifact identities. Review metadata can change with an audit entry. Keep versioned artifacts available to pinned attempts. |
| Duplicate columns | Derive `Workspace.user_id`, submission and conversation owner/version, interaction attempt and reward references through the parent. Validate them in the same transaction. Consider composite foreign keys if other writers are introduced. |
| Active work | Lock the user when reserving a slot and the parent when allocating the next attempt or submission number. Preserve the existing uniqueness rules. Serialize the check for a queued/running submission and insert together. A partial unique index on active submissions per attempt would add defense in depth. |
| Submission replay | Enforce uniqueness of non-null `(attempt_id, idempotency_key)`. Return the existing job on replay before checking for a different in-flight job. A result is unique per submission. |
| AI budget | Require non-null counters, `limit = 5` and `0 ≤ used ≤ limit`. A success requires a **non-null** sequence in 1–5 matching its hint level. Every other status requires a null sequence. Keep `uq_ai_succeeded_seq` and the unique conversation per attempt. |
| AI consistency | Lock A1 again when finalizing. Count a valid success once, set conversation level and increment used together. Reconcile these values against successful rows. An ordinary row check cannot count related records. |
| Rewards | For `lab_completion` require non-null user, lab, attempt and passing submission, a positive amount and consistent ownership. Change the profile only if the unique ledger insert won. Lock profile updates across different labs too. |
| Result integrity | Check nonnegative totals, reconcile counts with expected cases, and ensure `passed` agrees with the [pass rule](EVALUATION_ENGINE.md). No scorecard is required for an infrastructure failure before execution. |

PostgreSQL allows a check expression to evaluate to null. This is why a successful sequence needs its own explicit presence check. See [PostgreSQL constraints](https://www.postgresql.org/docs/16/ddl-constraints.html).

### Supporting records and unresolved mappings

The following mappings remain proposals outside the initial account schema.

- `Achievement` needs a primary key, unique stable code, title, description, eligibility rule and `xp_bonus` (zero for launch). `UserAchievement` needs user and achievement foreign keys, `unlocked_at` and uniqueness on the pair. To return newly earned badges on later reads of one submission, consider a nullable triggering submission link. A timestamp alone is ambiguous.
- `AuditLog` needs a primary key, nullable actor FK, action, target type and ID, outcome, request ID, timestamp and minimal redacted metadata. System jobs and failed logins can lack a known actor. Use events tied to the exact version for review history.
- Server sessions are framework-managed. `AuthToken` is for emailed links only. Preview grants, socket tickets, node health and locks have short lives. Their expiry or loss must never erase XP, attempts or submissions.
- Dashboard completion counts distinct labs with a completed attempt. An active practice session cannot erase earlier completion. Decide which UTC activity advances a streak and when the reward amount is fixed if `Lab.xp_reward` changes.
- Purge both archive types on account deletion, including noncurrent object versions where relevant. Clear chats, tokens and dependent rows, anonymize audit attribution and handle optional author/reviewer links. Define retention of logs and backups separately. Retrying partial cleanup must be safe.

See the [API mapping](API_CONTRACT.md) and [review report](ARCHITECTURE_REVIEW_REPORT.md) for contract gaps that still need a decision.
