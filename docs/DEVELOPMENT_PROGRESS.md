# DevLaunch development progress

## Module 3, Step 1 — Track Model

**1 January 2027 · Implemented and migrated.** All six Track tests passed. The full suite had three existing authentication failures before and after this step. See the [Track lesson](../PERSONAL_DOCUMENTATION.md#step-1--track-model) and [Django Admin walkthrough](../PERSONAL_DOCUMENTATION.md#track-admin-walkthrough).

**Deferred authentication features.** Email verification, forgot password (requesting a reset) and reset password (using the reset link) are deferred. Registration, login, token refresh, logout and profile routes remain in place. Registration stores an unverified profile. The current local code allows access while that flag is false. The original Module 2 verification requirements and test results below are historical.

### Scope and decisions

- Created [labs](../backend/labs/apps.py) beside `manage.py`, registered `labs.apps.LabsConfig` in [settings](../backend/backend/settings.py#L61) and kept the two Python package markers. Removed the unused generated view placeholder.
- Followed [database design §2.4](architecture/DATABASE_DESIGN.md#24-curriculum_track-track) and the [planned catalogue](architecture/API_CONTRACT.md#4-tracks--labs-catalogue-apiv1tracks-apiv1labs). The [Track model](../backend/labs/models.py) uses a UUID key, name, unique slug, description, icon name, display order, publication flag and two timestamps. It returns the name from `__str__()`. The approved visibility field is `is_published`, default false. No separate `is_active` flag was added. PostgreSQL stores `icon_name` as required `varchar` without an arbitrary length limit.
- [TrackAdmin](../backend/labs/admin.py) lists name, slug, display order and publication status. The [tests](../backend/labs/tests.py) cover the model and real Admin form submissions. Updated the personal guide, [backend guide](../backend/README.md), [project structure](architecture/PROJECT_STRUCTURE.md) and this log.
- No changes to authentication code or tests, dependencies, project URLs or the frontend. No Lab, LabVersion, relationships, Track serializers, APIs or seed data. No commit or push.

### Track migration

1. The sandbox could not see the running server or connect over loopback. Approved retries confirmed the private PostgreSQL instance, 31 applied migrations, 13 application-owned tables, no existing `curriculum_track` and no leftover test database.
2. Reviewed [labs.0001_initial](../backend/labs/migrations/0001_initial.py), the targeted and full plans, and SQL. The sole operation was `CreateModel(Track)` with no dependencies. The SQL created `curriculum_track` and Django's slug pattern index. No existing table changes, data operations or destructive SQL. The migration passed in an isolated database before development application.
3. The normal application role lacks schema CREATE. A one-time Django shell session used the private owner socket with process-only connection overrides. Inside one transaction it verified the target database, data directory, port, schema, existing ownership, permissions, migration file checksum and single forward operation. It ran `call_command('migrate', 'labs', '0001', interactive=False)`, then `ALTER TABLE public.curriculum_track OWNER TO devlaunch_user`. Only the new table changed ownership. No schema grant was needed.
4. Verified 32 migrations, 14 application-owned tables and zero development tracks. The nine columns are non-null. The UUID primary key and unique slug constraints are validated. Django created the four standard model permissions. Account, profile and token counts were unchanged. Schema CREATE and CREATEDB remained false.

### Step 1 checks and results

Commands ran from the outer `backend/` with `.venv/bin/python`. Each database test and the two independent exercises used the [guarded disposable PostgreSQL setup](#step-4-command-log). The test database name was free before each run and absent afterward.

| Command or check | Result |
|---|---|
| `python manage.py test core users --verbosity 1` before implementation | 82 passed, 3 failed out of 85 in 2.772 seconds. |
| `python manage.py startapp labs`, `check` and `check --database default` | App created. Both system checks returned zero issues and zero silenced. |
| `python manage.py makemigrations labs --noinput`, `migrate labs 0001 --plan`, `migrate --plan` and `sqlmigrate labs 0001` | One initial migration with only the expected Track creation. |
| `python manage.py test labs --verbosity 2` | **6 of 6 passed in 0.059 seconds.** UUID, readable name, defaults, timestamps, rename, invalid and duplicate slugs, Admin creation and listing, and staff permission denial. |
| `python manage.py shell`, `showmigrations labs`, `migrate --check`, `migrate --plan` and `makemigrations --check --dry-run` | Reviewed migration applied. `[X] 0001_initial`, no pending operations or model changes. Rechecked the schema and permissions using the application connection. |
| Separate loopback HTTP exercise via `python manage.py shell` | Followed the Admin login redirect, signed in with a disposable account and submitted both forms with CSRF. React Engineering (`react`) and Django Backend (`django`) each returned 302, then 200 on the list. Verified saved values and both Admin addition records. A duplicate slug returned 200 with a form error and the count stayed at two. Only Django Backend appeared in the published query. |
| `python manage.py test core users labs --verbosity 1` | **88 passed, 3 failed out of 91 in 2.826 seconds.** Same failures as the baseline. |
| Separate Django API client check with CSRF enabled | A new unverified account registered with 201. Login, refresh and profile GET returned 200. Logout returned 204. No credentials were printed. |
| Cleanup | The temporary HTTP server stopped. Read-only `psql` confirmed no test database, no development tracks and 32 applied migrations. No manual browser session or Postman run. |
| Documentation and Git | Verified all 14 sections in each of 11 lessons, checked 299 local links across the four edited guides and parsed 51 Python and JSON examples. The model and Admin examples match their source files. New Python files passed syntax and whitespace checks. `git diff --check` passed. |

### Existing authentication test failures

The checkout already contained commit `f029043`, which removed the email verification checks from login and the shared account check. These three [existing tests](../backend/users/tests.py) still expected 403. Both runs observed 200 at the same assertions.

| Test | First failing request |
|---|---|
| `test_registration_requires_verification_before_login` | Login after signup |
| `test_unverified_account_cannot_refresh_or_log_out` | Token refresh |
| `test_verification_removed_after_login` | Profile GET |

The earlier 85 of 85 result predates that change. Reconciling these tests with the deferred workflow is separate from Track management. Await owner approval before any further implementation.

---

## Module 2, Step 5 — User Profile API

**31 December 2026 · Implemented and verified for local backend testing.** The [Step 5 lesson](../PERSONAL_DOCUMENTATION.md#step-5--user-profile-api) includes the implementation, request flow, [Postman walkthrough](../PERSONAL_DOCUMENTATION.md#step-5-postman), error examples and interview questions.

### Behavior and scope

- [ProfileSerializer](../backend/users/serializers.py#L219) uses Django User and the unchanged `UserProfileSerializer` for the nested profile. Only `first_name` and `last_name` are writable. DRF validates the optional names using Django's 150-character limits. It ignores read-only and unlisted input, including identifiers, email, passwords, role, plan, verification, staff flags, groups and permissions.
- The serializer saves only the submitted names through `update_fields`. This prevents older account values from overwriting intervening changes. Read-only input alone causes no database write.
- [ProfileView](../backend/users/views.py#L116) uses `RetrieveUpdateAPIView`, the existing default `JWTAuthentication` and `IsAuthenticated`. The existing account check runs in `get_object()` before it returns `self.request.user`. A missing profile or conflicting addresses return 401. Lost verification returns 403. No profile is created automatically.
- [User routes](../backend/users/urls.py) add `GET` and `PATCH /api/auth/profile/`. GET returns account fields and a nested profile. PATCH requires the CSRF cookie and matching header and returns the updated representation. Authenticated HEAD and OPTIONS remain available. PUT, POST and DELETE return 405. The existing four account routes are unchanged.
- Reported the difference from the [planned versioned profile](architecture/API_CONTRACT.md#3-user-profile-endpoints-apiv1profile) before implementation. Added the [local contract](architecture/API_CONTRACT.md#local-authentication-in-module-2) for the fields available today. Display name, bio, avatar, track, experience and progress fields remain planned.
- Added [16 profile tests](../backend/users/tests.py#L798) and updated the personal guide and this log. The two README edits already present at the start of this step were left untouched.

### Step 5 verification

Commands ran from the outer `backend/` directory using the existing virtual environment. The sandbox blocked the private PostgreSQL socket initially. The approved retry confirmed the correct running instance. All database tests and the HTTP exercise followed the [guarded disposable database procedure](#step-4-command-log).

| Command or check | Observed result |
|---|---|
| `.venv/bin/python manage.py check` and `.venv/bin/python manage.py check --database default` | Both passed with zero issues and zero silenced. |
| `.venv/bin/python manage.py migrate --check`, `pg_ctl` and read-only `psql` checks | No pending operations. Development still has 31 applied migrations. The temporary database name was free before and after testing. |
| `.venv/bin/python manage.py shell -c` | Confirmed the route, JWT authentication, permission class and serializer field settings. |
| `.venv/bin/python manage.py test users.tests.ProfileAPITests --verbosity 2` | The initial 15 tests passed. Final **16 of 16 passed in 1.022 seconds**, including the added check that protected-only input saves with zero queries. |
| Profile coverage | Exact nested response, single and two-name updates, validation, protected input, intervening account changes, owner isolation, invalid, expired, missing and wrong-type bearer, changed account state, CSRF, HEAD, OPTIONS and rejected methods. |
| `.venv/bin/python manage.py test core users --verbosity 2` | **85 of 85 passed in 3.456 seconds**. All 69 previous tests passed, including registration, login, refresh and logout. |
| `.venv/bin/python manage.py shell` with a loopback server and HTTP client | GET, HEAD and OPTIONS 200. Missing and invalid bearer 401. Missing CSRF 403. Invalid name 400. Protected-only and mixed PATCH 200 with protected data unchanged. Follow-up GET confirmed the name. PUT 405. Lost verification 403 and missing profile 401. |
| Token integration | Refresh 200, profile with renewed access 200, logout 204, profile with still-valid access 200, revoked refresh 401. The temporary server stopped. Manual Postman and browser Admin checks were not run. |
| Documentation and Git | Checked the 14 required headings in all ten lessons, resolved 263 local links and parsed 48 Python and JSON examples. Compared Step 5 snippets with the source and verified existing serializers were unchanged. `git diff --check` passed. |

### Next step

Await explicit owner approval. No model, project migration, dependency, JWT configuration, email verification, password reset, frontend, commit or push changes in this step.

---

## Module 2, Step 4 — Token refresh and logout API

**31 December 2026 · Implemented and verified for local backend testing.** See the [Step 4 lesson](../PERSONAL_DOCUMENTATION.md#step-4--token-refresh-and-logout-api) for the code, account and database checks, [Postman steps](../PERSONAL_DOCUMENTATION.md#step-4-postman) and interview notes.

### Behavior and decisions

- Reviewed the installed Simple JWT 5.5.1 source and [configuration](../backend/backend/settings.py#L49). Enabled `rest_framework_simplejwt.token_blacklist`. The owner chose to retain the defaults `ROTATE_REFRESH_TOKENS=False` and `BLACKLIST_AFTER_ROTATION=False`. No changes to lifetimes, signing, `JWTAuthentication`, the JSON login response, the login CSRF exchange or Admin sessions.
- [URLs](../backend/users/urls.py) preserve registration and login. [Views](../backend/users/views.py#L81) extend Simple JWT's two generic token views. [Serializers](../backend/users/serializers.py#L182) check the current account and enforce logout ownership before delegating to Simple JWT. Both POSTs use the cookie and CSRF header from login.
- `POST /api/auth/token/refresh/` accepts `{"refresh":"<refresh-token>"}` without requiring bearer access. A valid refresh token for a currently active and verified account returns 200 with a fresh 15-minute access token and `Cache-Control: no-store`. The refresh token keeps its original seven-day expiry.
- `POST /api/auth/logout/` requires the owner's valid bearer access and the same JSON shape. The bare library view skips authentication and returns 200, so the local view sets `JWTAuthentication` and `IsAuthenticated` and returns an empty 204 on success. A different owner gets 403. Reuse and repeated logout with valid access get 401. Other logins are independent. Issued access tokens keep their own expiry.
- The [API contract](architecture/API_CONTRACT.md#local-authentication-in-module-2) originally planned `/api/v1/auth/logout` and had no refresh path. Reported this difference before implementation. Documented the requested local routes separately from the planned versioned API. Updated the [root overview](../README.md), [backend setup](../backend/README.md), learning guide and this log. Added [18 tests](../backend/users/tests.py#L611).
- No custom models, migration files, package changes, extra auth endpoints, frontend, Redis, commit or push.

### Step 4 blacklist migrations

1. The sandbox denied the private socket check. Direct read-only `pg_ctl` and `psql` checks confirmed the expected private cluster, 19 existing migrations, 11 application-owned tables and no blacklist tables. Reviewed all twelve package migrations, including the Python conversion of the temporary token ID field. The plan contained only `token_blacklist` operations.
2. Automatic approval review initially declined the migration and temporary grant pending explicit confirmation. The owner then approved the twelve migrations and temporary schema CREATE in chat. A one-time Psycopg script checked the target, original privileges, schema and migration history. It used the private owner socket to grant `CREATE ON SCHEMA public` to the application role, ran the targeted migration under that role and revoked the grant in `finally`.
3. All twelve migrations succeeded, `0001` through `0008` and `0010` through `0013`. Verified 31 migration records, 13 application-owned tables, no pending operations and six validated constraints on the new tables. `token_blacklist_outstandingtoken` stores the full refresh token, a unique `jti` and a nullable account link. `token_blacklist_blacklistedtoken` has a unique link to that row. Treat the tables and their Admin views as sensitive.
4. Verified schema CREATE and CREATEDB were both false afterward. The existing development account and profile counts stayed unchanged. Both new tables were empty in development. No reset, development test account or persistent privilege elevation.

### Step 4 checks and results

Commands used the existing virtual environment in the outer `backend/` directory. The focused suite, full suite and separate HTTP exercise each used the [guarded disposable database procedure](#step-4-command-log). The guard checks the test database name before each run. Process-only overrides enabled the private socket for trusted test code.

| Command or check | Observed result |
|---|---|
| `.venv/bin/python manage.py shell -c` | Confirmed both lifetimes and both rotation flags, four account route mappings and reverse ORM names. |
| `.venv/bin/python manage.py check` and `.venv/bin/python manage.py check --database default` | Both passed with zero issues and zero silenced. |
| `.venv/bin/python -m pip --disable-pip-version-check --no-cache-dir check` | No broken requirements. |
| `.venv/bin/python manage.py showmigrations token_blacklist`, `migrate token_blacklist --plan` and `sqlmigrate token_blacklist 0001` | Verified package history, targeted plan and initial SQL before applying. |
| `.venv/bin/python manage.py migrate token_blacklist --noinput` | All twelve operations in the approved plan succeeded. |
| `.venv/bin/python manage.py showmigrations token_blacklist`, `migrate --plan` and `migrate --check` | All twelve marked applied, no pending migrations. Read-only PostgreSQL queries confirmed columns, constraints, ownership and privileges. |
| `.venv/bin/python manage.py test users.tests.RefreshAndLogoutAPITests --verbosity 2` | First 17 passed. Final **18 of 18 passed** after adding the pre-installation token case. Covered renewal, expired access, reuse without rotation, expiry, missing or invalid credentials, wrong token type, logout, replay, access after logout, ownership, independent logins, account changes, CSRF and method restrictions. |
| `.venv/bin/python manage.py test core users --verbosity 2` | First 68 passed. Final **69 of 69 passed in 2.436 seconds**, including all 51 previous tests. |
| `.venv/bin/python manage.py shell` with a temporary loopback WSGI server and cookie-aware HTTP client | OPTIONS 200, register 201, unverified login 403, verified login 200, refresh 200, anonymous logout 401, logout with renewed access 204, replay and repeated logout 401. One matching pair of token rows. No secrets printed. |
| Cleanup | Django removed the temporary databases and the test server stopped. Manual Postman and browser Admin checks were not performed. Rotation-enabled behavior was outside this step. |
| Documentation and Git | Verified all 14 headings in each of nine lessons, checked local links, parsed the Python and JSON examples and compared the new implementation snippets with the source. Reviewed the changed files and ran `git diff --check`. |

### Open decisions

Production browser storage and transport, shared throttling, signing-key separation, API versioning, reset invalidation, outstanding access policy, socket and preview revocation, and expired-token cleanup scheduling remain open. The installed Django and DRF versions are outside Simple JWT 5.5.1's [published support list](https://django-rest-framework-simplejwt.readthedocs.io/en/stable/getting_started.html#requirements). Await explicit approval for the next step.

---

## Module 2, Step 3 — Login API and Simple JWT

**30 December 2026 · Implemented and verified for backend testing.** Public `POST /api/auth/login/` accepts email and password with CSRF protection. See the [personal lesson](../PERSONAL_DOCUMENTATION.md#step-3--login-api-and-simple-jwt) for the source, flow, test account setup and Postman examples.

### Changes and contract decisions

- [requirements.txt](../backend/requirements.txt) adds Simple JWT 5.5.1 and its required PyJWT 2.15.1 package. [Settings](../backend/backend/settings.py#L114) enable JWTAuthentication for DRF. Admin remains session-based. Registration and health retain their existing authentication settings. No approved lifetimes were found, so the backend test uses the proposed 15-minute access and seven-day refresh tokens.
- [LoginSerializer](../backend/users/serializers.py#L130) maps the normalized address to Django's username. The Simple JWT parent calls Django authentication and checks activity. Before issuing credentials it requires matching address fields, a profile and verified email. Incorrect credentials, inactive accounts, missing profiles and inconsistent identities return the same 401. A correct password for an unverified profile returns 403. Both existing serializers are preserved.
- [LoginView and LoginThrottle](../backend/users/views.py#L38) use TokenObtainPairView, anonymous CSRF protection and the existing OPTIONS exchange. Successful login rotates the CSRF secret and returns a fresh masked header with no-store caching. The DRF throttle adapts the contract's ten POST attempts per 15 minutes per IP to DRF's seconds-based window. Registration keeps its separate limit.
- [User routes](../backend/users/urls.py) add only login under the existing project prefix. The [planned login](architecture/API_CONTRACT.md#post-apiv1authlogin) uses `/api/v1/auth/login`. This step follows the proposed `/api/auth/login/` and returns the contract's user summary alongside access and refresh values for backend testing. Field errors and DRF detail messages follow the current local convention. Production browser storage and the full error envelope remain open. No token cookie was introduced.
- Added [13 tests](../backend/users/tests.py#L446) and updated the personal guide and this log. No models, migrations, new apps, frontend, refresh, verification, logout, password reset or profile endpoint changes. No commit or push.

### Commands and actual verification

Commands ran from the outer `backend/` directory using the existing virtual environment. Both test database runs followed the [Step 4 guard](#step-4-command-log) with process-only connection overrides.

| Command or check | Observed result |
|---|---|
| `.venv/bin/python -m pip --disable-pip-version-check --no-cache-dir install --retries 1 djangorestframework-simplejwt` | The sandbox blocked the initial package lookup. The approved retry installed only Simple JWT and PyJWT. |
| `.venv/bin/python -m pip --no-cache-dir freeze`, `pip check` and `pip install --no-index -r requirements.txt` through the same interpreter | All 13 pins satisfied, no broken requirements. |
| Read-only `manage.py shell -c` probes | Confirmed the public email maps to username and both inputs are write-only. Two active local accounts had mismatched identity fields, including one without a profile. No existing accounts were changed. |
| `.venv/bin/python manage.py check` and `.venv/bin/python manage.py check --database default` | Both passed with zero issues and zero silenced. |
| `.venv/bin/python manage.py test core users --verbosity 2` | **51 of 51 passed in 1.135 seconds.** 13 new login tests, 11 registration API tests, 13 registration serializer tests, 11 earlier user tests and three health tests. |
| New test coverage | Verified issued token types and lifetimes, safe response fields, access authentication and refresh rejection as bearer, invalid credentials and fields, Unicode and case normalization, inactive and inconsistent accounts, profile presence, verification before issuance, registration followed by login, CSRF and throttling. |
| Isolated `.venv/bin/python manage.py shell` HTTP check | Loopback OPTIONS returned 200. Registration returned 201, unverified login 403 and verified login 200 after changing only the disposable profile. Validated both tokens without printing values. The rotated header worked. Wrong password and unknown address gave identical 401 errors. Malformed email and missing credentials returned 400. |
| Read-only `psql` checks | Both disposable databases were removed. The temporary HTTP server stopped. Postman and manual Admin browser verification were not run. |

### Pending work

[ADR-13](architecture/ARCHITECTURAL_DECISIONS.md#adr-13-email-login-and-simple-jwt) leaves lifecycle details to the authentication module. The local JSON response is for initial backend testing. Before rollout, decide browser delivery and storage, secure cookie handling, token rotation, logout and reset invalidation, shared rate limiting, independent signing keys and API versioning. The installed Django and DRF versions are outside the versions listed in the [Simple JWT 5.5.1 documentation](https://django-rest-framework-simplejwt.readthedocs.io/en/stable/getting_started.html#requirements). The local regression run passed. Await separate approval for further implementation.

---

## Module 2, Step 2 — Registration API

**30 December 2026 · Implemented and verified.** Anonymous clients can register at `POST /api/auth/register/`. The [personal lesson](../PERSONAL_DOCUMENTATION.md#step-2--registration-api) includes the complete view, URL code, request flow, Postman procedure, validation errors and Admin checks.

### Implementation and contract review

- [RegisterView](../backend/users/views.py) inherits DRF's `CreateAPIView`. Empty authentication classes ignore stale credentials. `AllowAny` admits anonymous callers. The existing RegisterSerializer validates and saves the User and UserProfile in one transaction. DRF returns 201 with first name, last name and normalized email or 400 with field errors. Both passwords stay out of the response. No override of `create()`, additional wrapper or serializer changes.
- The [project routes](../backend/backend/urls.py) mount [users URLs](../backend/users/urls.py) at `api/auth/`. The app maps `register/` to `RegisterView.as_view()`. The health and Admin paths are unchanged.
- For the contract's anonymous CSRF protection, OPTIONS on the same route returns standard DRF metadata plus a masked `X-CSRFToken` header and matching cookie. Django checks POST and returns 403 on failure. The [DRF settings](../backend/backend/settings.py) configure five registration POST attempts per minute per direct client IP. DRF returns 429 with Retry-After on excess requests. The current cache is local to each process.
- **Differences reported before implementation.** The [planned contract](architecture/API_CONTRACT.md#post-apiv1authregister) uses `/api/v1/auth/register`, a separate CSRF route, a future display name, a nested user and a verification-mail message. It also describes a common error envelope and proposed duplicate 409. This step uses the requested URL, reviewed five-field serializer and direct DRF 201/400 responses. No verification email is sent. The architecture contract was left unchanged.
- Added 11 API tests in [users/tests.py](../backend/users/tests.py#L297), preserved the previous tests and updated this log and the learning guide.

### Step 2 commands and actual results

Ran from the outer `backend/` directory using the existing virtual environment. The private server was running when checked directly. Both database runs used the [Step 4 guard and temporary connection overrides](#step-4-command-log). Django applied existing migrations only to the isolated test databases.

| Command or verification | Observed result |
|---|---|
| `.venv/bin/python manage.py check` and `.venv/bin/python manage.py check --database default` | Both passed with zero issues and zero silenced. |
| `.venv/bin/python manage.py shell -c` | Anonymous OPTIONS returned 200 with the cookie and header. An empty JSON POST using both returned 400 with required-field messages for email, password and confirmation. |
| `.venv/bin/python manage.py test core users --verbosity 2` | **38 of 38 passed** in 0.530 seconds. 11 new registration API tests, 13 serializer tests, 11 earlier user tests and 3 health tests. |
| New API coverage | CSRF checks enabled. Verified public registration, ignored invalid credentials, safe response, hashing, linked profile defaults, privilege protection, malformed and duplicate email including mixed case, mismatch, weakness, missing fields, rejected methods, missing CSRF header and per-IP throttling. |
| `.venv/bin/python manage.py shell` with a separate disposable database | A temporary loopback WSGI server and Python HTTP client returned OPTIONS 200, missing-header POST 403, valid POST 201, duplicate POST 400 and short-password POST 400. Confirmed password verification and linked defaults. Admin searches through Django's test client returned 200 and one matching record each for Users and User profiles. |
| `pg_ctl`, read-only `psql`, `git status --short`, `git diff --check` and documentation checks | Temporary database absent after both runs. The temporary HTTP server was closed. No test accounts were added to the development database. |

Postman and browser-based Admin checks were not performed manually. The verified HTTP and Admin client checks are recorded above.

### Pending work

Review route versioning, public fields, response format and account disclosure before rollout. The current duplicate message reveals existing accounts. Production still needs a shared rate limiter, trusted proxy and cookie settings, and agreement on the planned CSRF route. No login, JWT configuration, email verification, logout, password reset, model change, migration file, dependency, app, frontend, commit or push was added. Await owner approval before the next step.

---

## Module 2, Step 1 — Registration serializer and learning standards

**30 December 2026 · Complete.** The owner confirmed completion of Module 1. This step covers signup validation and persistence only. The existing health API remains unchanged.

### Permanent requirements and files

- Updated [AGENTS.md](../AGENTS.md) and [coding standards](CODING_STANDARDS.md) with permanent readability, approval, DRF, serializer, model, admin, comment, verification and lesson requirements. Future sessions must read the standards, personal guide, log and applicable architecture before implementation.
- Created [PERSONAL_DOCUMENTATION.md](../PERSONAL_DOCUMENTATION.md) at the repository root. It covers all five Module 1 steps and [Module 2 Step 1](../PERSONAL_DOCUMENTATION.md#step-1--registration-serializer) with fourteen sections each. Historical evidence is labeled separately from this run.
- Added [RegisterSerializer](../backend/users/serializers.py#L40) and [13 serializer tests](../backend/users/tests.py). Preserved UserProfileSerializer and recorded the results in this log.

### Implementation decisions

- Followed the [approved identity policy](architecture/API_CONTRACT.md#identity-decisions-before-registration). Trim, normalize with Django NFKC and lowercase the complete email. Validate email syntax and Django username rules before checking both account columns case-insensitively. Preserve dots and plus tags. Use the normalized value in both fields.
- Kept Django's optional first and last names. Both password inputs are required and write-only. Preserve intentional spaces, check confirmation, and run all configured password validators against an unsaved User. Registration rejects updates. Only approved fields reach the built-in manager.
- `create_user()` hashes the password. `transaction.atomic()` joins the user and default profile inserts. After rollback, only a PostgreSQL unique violation on `auth_user_username_key` becomes a duplicate email error. Other integrity errors propagate.

### Commands and verification

From the outer `backend/` directory, using the existing virtual environment. The test command used the [Step 4 guard and process-only overrides](#step-4-command-log). The application role and development schema are unchanged.

| Command or check | Observed result |
|---|---|
| `.venv/bin/python --version`, `.venv/bin/python -m pip --disable-pip-version-check --no-cache-dir check` | Python 3.13.1 and no broken requirements. |
| `pg_ctl -D "$PWD/.postgresql" status`, read-only `psql` and `manage.py shell -c` probes | Sandbox status initially reported no server. Direct verification confirmed it was already running. DRF registered, both server entry points callable, PostgreSQL returned 1, 19 migration rows and 11 public tables. Confirmed the unique username constraint name. |
| `.venv/bin/python manage.py migrate --check` | Successful with no pending migrations. |
| `.venv/bin/python manage.py check` and `.venv/bin/python manage.py check --database default` | Both passed, zero issues and zero silenced. |
| `.venv/bin/python manage.py test core users --verbosity 2` | All 27 tests passed in 0.346 seconds. The 13 new tests cover valid creation and public output, Unicode normalization, optional names, 150/151 boundaries, invalid and duplicate addresses including mixed case and manual accounts, password matching, strength, similarity, hashing, profile defaults, privileged input, rollback, a duplicate after validation and misuse for updates. All 11 previous user tests and 3 health tests passed. |
| Separate `.venv/bin/python manage.py shell` probe with the same test guard and Django test database setup | Two independent PostgreSQL connections waited for both serializers to validate before saving mixed-case versions of one address concurrently. Observed one success, one email error and one linked account and profile. Django removed both disposable databases after their respective runs. Read-only checks confirmed the temporary database was absent. |

The guide's `manage.py shell -c` exercise returned errors for the two missing passwords and the username-incompatible email. It did not save an account. Checked whitespace, the Python examples, 93 local links and all 14 headings in each of six lessons. Compared UserProfileSerializer with Git and confirmed it is unchanged. No HTTP registration or Postman test was possible because the endpoint has not been implemented.

### Pending approval

The [planned signup example](architecture/API_CONTRACT.md#post-apiv1authregister) uses a future profile display name. This step uses the five requested serializer fields, including password confirmation. Decide the public name fields, duplicate-account disclosure and error mapping before exposing registration. The next step is the registration view using `CreateAPIView` and routing, pending explicit approval. Verification delivery, rate limiting, browser protection, login and JWT remain future work. No model, migration, URL, view, dependency, frontend, commit or push changes were made in this step.

---

## Module 1, Step 5 — PostgreSQL health check

**30 December 2026 · Implemented and verified.** Public `GET /api/health/` checks whether Django can execute a query on PostgreSQL. The owner also confirmed that Django Admin, User and UserProfile work after Step 4.

### Scope and files

- Updated [core/views.py](../backend/core/views.py) with a DRF function-based view. It skips authentication and allows anonymous access so an existing session cannot trigger a user lookup before the check. A cursor runs `SELECT 1` without touching application tables. A Django `DatabaseError` produces a fixed 503 response. Neither response includes connection settings or exception text.
- Created [core/urls.py](../backend/core/urls.py) for `health/` and included it under `api/` in [backend/urls.py](../backend/backend/urls.py). The admin route is unchanged.
- Updated [core/tests.py](../backend/core/tests.py) with three API tests and recorded the work in this progress log.
- **Contract difference reported before implementation.** The [planned liveness check](architecture/API_CONTRACT.md#12-cross-service-contracts-and-gaps) uses `GET /api/v1/health` without a trailing slash, returns `{"status":"ok"}` and keeps dependency details private. Step 5 requests a separate public readiness response that includes database state. Only `/api/health/` was added. The contract and versioned route remain untouched.

### Verification

| Check | Observed result |
|---|---|
| Django system checks | Both ordinary and database-specific checks passed with zero issues and zero silenced. |
| Local Django API client | The private PostgreSQL instance was already stopped. An anonymous GET returned 503 with `{"status":"unhealthy","database":"disconnected"}`. After starting that instance, the same request using the application login returned 200 with `{"status":"healthy","database":"connected"}`. |
| Automated tests | All 14 passed, including 3 core and 11 users tests. Anonymous GET ran exactly one `SELECT 1` on PostgreSQL. A mocked cursor failure returned the exact 503 JSON without the private error. POST, PUT, PATCH and DELETE each returned 405 with zero queries. The temporary database was absent before and after testing. |
| Local HTTP | Anonymous curl requests returned 200 with the expected JSON for GET and 405 for POST. DRF also advertises OPTIONS. Stopped the temporary Django server and left PostgreSQL running. Postman itself was not run. |

### Step 5 command log

Inspected instructions, architecture, source, Git state and whitespace with `pwd`, `ls`, `cat`, `wc`, `rg`, `sed`, `head`, `grep`, `command -v psql`, `git show`, `git ls-files`, `git status`, `git diff` and `git diff --check`. Applied file patches. The following commands ran from the outer `backend/` directory. Repeated checks are grouped.

```bash
.venv/bin/python manage.py check
pg_ctl -D "$PWD/.postgresql" status
psql -X -w -h "$PWD/.postgresql" -p 5433 -d postgres -Atc "SELECT count(*) FROM pg_database WHERE datname='test_devlaunch'"
.venv/bin/python manage.py shell -c "from rest_framework.test import APIClient; response = APIClient().get('/api/health/', HTTP_HOST='127.0.0.1'); print(response.status_code, response.json())"
pg_ctl -D "$PWD/.postgresql" -l "$PWD/.postgresql/server.log" -w start
.venv/bin/python manage.py check --database default
.venv/bin/python manage.py shell -c "from rest_framework.test import APIClient; response = APIClient().get('/api/health/', HTTP_HOST='127.0.0.1'); print(response.status_code, response.json())"
```

The first socket probes found no running server. After startup, the guarded test run used the [Step 4 test setup](#step-4-command-log) because the application role cannot create databases. Django used existing migrations only in its disposable test database.

```bash
test "$(psql -X -w -h "$PWD/.postgresql" -p 5433 -d postgres -Atc "SELECT count(*) FROM pg_database WHERE datname='test_devlaunch'")" = 0 && \
DB_HOST="$PWD/.postgresql" DB_PORT=5433 DB_NAME=devlaunch DB_USER="$(id -un)" \
    .venv/bin/python manage.py test core users --verbosity 2
psql -X -w -h "$PWD/.postgresql" -p 5433 -d postgres -Atc "SELECT count(*) FROM pg_database WHERE datname='test_devlaunch'"
.venv/bin/python manage.py runserver 127.0.0.1:8000 --noreload
# From another terminal
for method in GET POST; do
    curl --noproxy '*' -siS --max-time 5 -X "$method" -H 'Accept: application/json' http://127.0.0.1:8000/api/health/
    printf '\n'
done
```

### Pending work

For a manual Postman check, start Django as above, select **No Auth**, leave the body empty and send GET to `http://127.0.0.1:8000/api/health/`. Compare the status and JSON with the table. Switch to POST to verify 405. Use the mocked test for outages and leave PostgreSQL running.

Await approval before further work, including any decision to reconcile the two health routes in the contract. No model, migration file, authentication feature, dependency, frontend, commit or push was added.

---

## Module 1, Step 4 — Initial PostgreSQL migrations

**29 December 2026 · Complete.** All 19 migrations applied. PostgreSQL has [11 tables](architecture/DATABASE_DESIGN.md#initial-postgresql-schema), no pending migrations and no development accounts or profiles. All 11 tests passed on the final run. The owner will create the real superuser manually.

### Authentication decision

- Use Django User and its standard manager and authentication backend. Future account paths must trim whitespace, apply Django's NFKC username normalization, lowercase the whole email and validate it as both an email and a username. Save the same value in both fields. Require at most 150 characters. Enter the same normalized email twice for [manual superuser creation](../backend/README.md#create-your-own-administrator).
- PostgreSQL enforces unique usernames. The email field permits duplicates and manual tools do not enforce equality or lowercase. The [approved contract](architecture/API_CONTRACT.md#identity-decisions-before-registration) covers concurrent registration, address changes, recovery and verification. Product login will use `authenticate()` and the standard password handling methods. Simple JWT is approved for the future DRF module. No API, token package or custom backend was added.

### Migration and verification evidence

| Check | Observed result |
|---|---|
| Before generation | Django checks passed. PostgreSQL 16.15 returned 1 in `devlaunch`. Zero non-system tables, no migration history table, 18 pending Django migrations and no old custom User migrations. Both project migration packages contained only their Python initializer. |
| Review | [users.0001_initial](../backend/users/migrations/0001_initial.py) creates only UserProfile and depends on the configured user, which resolves to `auth.User`. Reviewed generated SQL and both built-in Python operations. Django removes a legacy content type name column created earlier in this same empty schema. No pre-existing data was affected. |
| Apply | 12 auth, 3 admin, 2 contenttypes, 1 sessions and 1 users migration succeeded. Core has no models. The private cluster administrator granted schema CREATE to the app role only around migration execution. The app owns the 11 tables. Schema CREATE was revoked and both schema CREATE and CREATEDB were confirmed false. |
| PostgreSQL inspection | Confirmed all 11 tables and columns, 19 history rows, unique username, profile UUID primary key, unique required integer user link, deferred foreign key to `auth_user.id`, role and plan checks. All five profile constraints were validated. Django supplies profile defaults. |
| Consistency | Both Django checks returned zero issues. No pending migration operations or model changes. Built-in validation accepted a plus address and a 150-character address. A 151-character address and `a!b@example.com` passed email validation but failed username validation. |
| First test run | Seven of eight passed. The serializer test expected three fields. The current serializer already includes the UUID, account ID and timestamps. Updated the exact expectation for all seven read-only fields, preserving the serializer. |
| Final test run | [All 11 passed](../backend/users/tests.py). Added ORM tests for retrieving both sides of the relationship and saved defaults, Argon2id password verification and duplicate normalized usernames. Existing tests confirmed rejection of duplicate profiles and invalid role and plan values, plus cascading deletion through Django. The username test checks a duplicate insert. A parallel registration API test awaits the future endpoint. |
| Cleanup | Each run used a fresh `test_devlaunch` on the private PostgreSQL instance. Django removed its temporary database after each run. Verified zero development users, zero profiles, no remaining test database and 19 applied migrations. The cluster configuration, application environment and dependencies are unchanged. |

### Step 4 command log

Commands ran from the outer `backend/` directory using `.venv/bin/python`. Repeated checks are grouped. Read-only inspections used `cat`, `head`, `tail`, `sed`, `rg`, `find`, `command -v psql`, `git status` and `git diff --check`. Python scripts and file patches updated documentation and tests.

```bash
.venv/bin/python manage.py check
.venv/bin/python manage.py check --database default
.venv/bin/python manage.py showmigrations
.venv/bin/python manage.py makemigrations
cat users/migrations/0001_initial.py
.venv/bin/python manage.py migrate --plan
.venv/bin/python manage.py sqlmigrate users 0001
.venv/bin/python manage.py sqlmigrate contenttypes 0002
```

After review, a one-time `.venv/bin/python -` script used Psycopg through the private peer socket. It checked the data directory, database name, empty schema and original privileges. It ran `GRANT CREATE ON SCHEMA public TO devlaunch_user`, invoked `.venv/bin/python manage.py migrate` under the normal application login, then ran `REVOKE CREATE ON SCHEMA public FROM devlaunch_user` in a `finally` block. No permanent extra role privileges were requested.

```bash
.venv/bin/python manage.py showmigrations
.venv/bin/python manage.py migrate --plan
.venv/bin/python manage.py migrate --check
.venv/bin/python manage.py makemigrations --check --dry-run
```

Read-only `psql -X -w` and `manage.py shell -c` probes verified cluster identity, privileges, Django model and field metadata, username compatibility, migration history, `information_schema.columns`, `pg_constraint`, ownership and row counts.

The application login cannot create test databases. These local test runs used the private cluster owner's peer socket, with overrides limited to the test process. Use only with trusted code on this checkout. The guard skips execution if the test name already exists or the query fails.

```bash
test "$(psql -X -w -h "$PWD/.postgresql" -p 5433 -d postgres -Atc "SELECT count(*) FROM pg_database WHERE datname='test_devlaunch'")" = 0 && \
DB_HOST="$PWD/.postgresql" DB_PORT=5433 DB_NAME=devlaunch DB_USER="$(id -un)" \
    .venv/bin/python manage.py test --verbosity 2
```

### Remaining work

Manual superuser creation is reserved for the owner. Authentication APIs, username normalization across actual request paths, JWT delivery and revocation, and health checks remain future work. No changes to the frontend, additional apps, commits or pushes.

---

## Module 1, Step 3 revision — Django User and UserProfile

**29 December 2026 · Refactor complete.** This entry supersedes the custom user implementation below. No initial migrations have been generated or applied.

### Current implementation

- Preserved `core`. Removed the custom user setting from [settings](../backend/backend/settings.py). Django's built-in User, manager and admin handle accounts. The existing Argon2id hasher and password validators remain configured.
- Replaced the custom account model with [UserProfile](../backend/users/models.py). The unique integer `user_id` links to `auth_user.id`. Each profile has its own UUID. Profile role, plan and email verification have safe defaults. Two database checks restrict role and plan values once migrated. See the [relationship and example queries](architecture/DATABASE_DESIGN.md#22-users_userprofile-userprofile).
- Removed `backend/users/managers.py` after reviewing imports. Replaced custom forms and User admin with [profile admin](../backend/users/admin.py). Creating a superuser through Django creates only the account. Add a profile in Admin if needed.
- Added a [read-only profile serializer](../backend/users/serializers.py) and an empty [URL list](../backend/users/urls.py). No account routes, registration serializer, token implementation or new dependencies. Replaced obsolete custom-user tests with [profile tests](../backend/users/tests.py).
- Recorded project rules in [AGENTS.md](../AGENTS.md) and [coding standards](CODING_STANDARDS.md). Updated the guides, architecture, account references, API examples, roadmap and test plan. Planned profile fields such as display name and XP remain future work.

### Actual verification

| Check | Result |
|---|---|
| Read-only PostgreSQL inspection before and after | Connected to `devlaunch`. Zero non-system tables and no `django_migrations` table both times. No grants or database configuration changed. |
| `python manage.py check` and `python manage.py check --database default` | Zero issues and zero silenced. |
| Django shell | Confirmed both apps, built-in `auth.User`, admin log relation, integer account key, UUID profile key, unique required relationship, cascade configuration and two declared checks. An unsaved Django User passed an Argon2id password round trip. |
| `python manage.py test users.tests.UserProfileTests --verbosity 2` | Five tests passed. Django skipped database setup. Covered standard User admin, profile admin, defaults, relationship access, choice validation, serialized output and ignored privileged input. |
| `UserProfileDatabaseTests` | Three tests written and deliberately deferred. Duplicate profiles, cascading deletion and database choice checks need the migrated test schema. |

### Pending decisions

Review the [email login options and Simple JWT implications](architecture/API_CONTRACT.md#identity-decisions-before-registration). Django's built-in email column permits duplicates. The registration serializer depends on a database uniqueness rule, username mapping and the future display name field. The previous browser session design still needs reconciliation with JWT. The application role lacks public schema CREATE. Keep migrations and database tests on hold pending approval and appropriate permissions.

---

## Module 1, Step 3 — Core app and custom user (superseded)

Historical record only. The custom model, manager, tests, table mapping and extension prerequisites below no longer apply.

**29 December 2026 · Implementation complete.** Django resolves `users.User`. The database is still empty. Generating and applying migrations require explicit approval.

### What changed

- Created only [core](../backend/core/apps.py) and [users](../backend/users/apps.py) beside `manage.py`. Both have the generated package markers, app configuration, admin, models, tests, views and empty migration package. Core has no business logic. Neither app defines a view.
- Registered both apps and selected `AUTH_USER_MODEL = 'users.User'` in [settings](../backend/backend/settings.py). Future relations should reference `settings.AUTH_USER_MODEL`. Runtime code can use `get_user_model()`. Choosing the account model now lets the first foreign keys target the correct table.
- Implemented [User](../backend/users/models.py) using `AbstractUser`, which already includes Django's permissions and staff behavior. The lower-level `AbstractBaseUser` supplies password and login primitives and would need additional permission and admin setup. Removed username and personal-name fields. The two Django name helpers fall back to email. The display name belongs to the future profile.
- Followed [database design §2.1](architecture/DATABASE_DESIGN.md) and the [authentication contract](architecture/API_CONTRACT.md). The app label is `users` and the proposed table name is `accounts_user`. A small `EmailField` subclass selects PostgreSQL [citext](https://www.postgresql.org/docs/16/citext.html) so exact email lookup and the unique index share the same comparison rules. Django 5.2 reserves its old `CIEmailField` for historical migrations.
- Added `UserManager` in the former `backend/users/managers.py`. Both creation methods required email and password, normalized the domain, called `set_password()`, validated model fields locally and saved using the manager's database.
- Configured [Django's Argon2id hasher](https://docs.djangoproject.com/en/5.2/topics/auth/passwords/#using-argon2-with-django) first. [Requirements](../backend/requirements.txt) add only argon2-cffi, its bindings, cffi and pycparser. All existing pins remain unchanged. Django's creation form applies password strength validators. Direct manager calls require a nonempty password and hash it, but do not enforce password strength. Future registration code must apply the configured validators.
- Adapted [Django UserAdmin](../backend/users/admin.py) to add accounts with email and password confirmation. The edit form protects the encoded password and retains Django's password-change workflow, groups and individual permissions. Search and ordering use email. Filters include role, tier, verification, active status, staff, superuser and groups.

### Account fields

| Field | Purpose |
|---|---|
| `id` | Automatically generated UUID primary key. |
| `email` | Required unique login identifier. `REQUIRED_FIELDS = []` means no extra prompts beyond email and password for superuser creation. |
| `password` | One field sized for the documented 255 characters. Stores the algorithm, parameters, random salt and hash. Django verifies input with `check_password()`. |
| `role` | DevLaunch role, one of `learner` (default), `reviewer` or `admin`. |
| `plan_tier` | `free_beta` by default, with `free` and `pro` also allowed. |
| `is_email_verified` | Starts false. The future account flow must verify the address before product login. |
| `is_active` | Enabled by default. The default authentication backend rejects disabled accounts. |
| `is_staff` | Allows an active user to enter Django Admin. Defaults to false. |
| `is_superuser` | Grants all Django permissions to an active user. Defaults to false. |
| `groups`, `user_permissions` | Group memberships and permissions granted directly to the user, respectively. Both use related tables. |
| `last_login` | Most recent successful Django login, initially empty. |
| `created_at`, `updated_at` | Creation time and most recent ordinary model save. `created_at` replaces `date_joined` to avoid two creation timestamps. |

### Verification

| Check | Actual result |
|---|---|
| Foundation before edits and final database check | Read-only query returned `1`, database `devlaunch`, PostgreSQL version number `160015`, zero non-system tables and no `django_migrations` table both times. |
| Configuration | Baseline and final Django checks passed with zero issues and zero silenced. The final database-specific check also passed. All 11 dependency pins were satisfied and pip found no broken requirements. |
| Registry | Both apps loaded. The selected model, Django Admin registration, admin log user relation, table name, email type and declared constraints were inspected without opening a connection. |
| [UserUnitTests](../backend/users/tests.py) | **7 passed.** Django skipped database setup. The tests covered app and model selection, user and superuser defaults, real password hashing and verification with mocked saves, invalid input, privilege flags and admin form fields. |
| `UserDatabaseTests` | **4 written, 0 run.** Case-insensitive authentication and uniqueness, disabled users, database constraints, permission grants and admin creation with persisted timestamps remain unverified. |

### Step 3 command log

Repeated checks and retries are grouped. All Python commands below used the existing virtual environment from the outer `backend/` directory.

| Commands and tools | Purpose |
|---|---|
| `pwd`, `ls -la`, `ls -la backend`, `find . -name AGENTS.md`, `git status --short` with and without `--untracked-files=all` | Check location, local instructions and pre-existing work. |
| `cat`, `rg --files`, `rg -n`, `rg -in`, `head`, `tail`, `grep`, `wc -l`, `sed -n`, `cd` and `cd -` | Read the request, project, architecture and installed Django source. Reviewed the official Django and PostgreSQL references. Applied source and documentation changes with file patches. |
| `.venv/bin/python manage.py check`, then `check --database default` after implementation | Validate Django configuration and PostgreSQL-specific model checks. The ordinary check also ran before editing. |
| `.venv/bin/python manage.py shell -c` | Ran the read-only probe below before and after changes. A separate shell inspected `apps`, `get_user_model()`, `LogEntry`, admin registration, model metadata and the unopened connection. |
| `.venv/bin/python manage.py startapp core` and `.venv/bin/python manage.py startapp users` | Generate the two app packages. Only `__init__.py` exists in each migrations directory. |
| `.venv/bin/python -m pip list --disable-pip-version-check` and `.venv/bin/python -m pip --no-cache-dir freeze` | Inspect initial packages and read the resolved versions for pinning. |
| `.venv/bin/python -m pip --disable-pip-version-check --no-cache-dir install --retries 1 'Django[argon2]==5.2.20'` | Install the requested password hasher and dependencies. The sandbox blocked PyPI and local PostgreSQL access initially. Approved retries succeeded. |
| `.venv/bin/python -m pip --no-cache-dir check` and `.venv/bin/python -m pip --disable-pip-version-check --no-cache-dir install --no-index -r requirements.txt` | Verify compatibility and exact pins offline. |
| `.venv/bin/python manage.py test users.tests.UserUnitTests --verbosity 2` | Run only the database-free class. |
| `find backend/core backend/users -name __pycache__ -prune -o -type f -print`, `git diff --stat`, `git diff --check`, `git status --short --untracked-files=all`, `.venv/bin/python -` | Review files, whitespace, migration directories, relative links and Git visibility of private data. |

The database probe used Django's connection inside a transaction with `SET TRANSACTION READ ONLY`. It selected `1`, `current_database()`, the server version, the non-system table count from `pg_tables`, presence of `django_migrations` through `to_regclass`, installation status from `pg_available_extensions` and public schema CREATE via `has_schema_privilege`.

### Pending approval

Confirm the proposed `accounts_user` mapping before generating migrations. PostgreSQL offers `citext` but it is not enabled in this database. Arrange an authorized migration role and enable the extension before the first user table is created. The application role still lacks public schema CREATE. Arrange an isolated test database with appropriate privileges before running database tests after migration. No migrations, database grants, APIs, profiles, tokens, frontend work, commits or pushes were performed. The future registration flow must create the profile and account together.

---

## Module 1, Step 2 — Environment configuration and PostgreSQL

**27 December 2026 · Complete.** Django connected to the new local `devlaunch` database. The private server is running on `127.0.0.1:5433`. Use the [backend guide](../backend/README.md) to start or stop it. This step stops before app creation and migrations.

### Configuration and scope

- Reused the existing Python 3.13.1 environment and Homebrew PostgreSQL 16.15 binaries on macOS arm64. No system software or startup service was installed. The existing Homebrew cluster was stopped and configured to trust local connections. It remains stopped and unchanged.
- With explicit approval, initialized a separate cluster in `backend/.postgresql/` (mode 0700). Only the dedicated login can use TCP and only for `devlaunch`, with SCRAM password authentication. Administration uses the private Unix socket with peer authentication.
- Created `backend/.env` in exclusive creation mode with owner-only permissions (0600) and independent random values for the Django signing key and database password. Updated `.env.example` with empty secret fields. The original ignore rules covered the file. Added the entire local cluster to `.gitignore`.
- [Settings](../backend/backend/settings.py) load the file with python-dotenv 1.2.5. Shell values take precedence. Required settings, booleans, explicit hosts and the port are validated. PostgreSQL is the only engine. [Pinned dependencies](../backend/requirements.txt) include psycopg 3.3.11 and psycopg-binary 3.3.11, which bundles the binary implementation and client libraries. No existing package version changed.
- Updated the repository and backend READMEs, documentation guide, roadmap scope and project tree. The [backend guide](../backend/README.md#local-configuration) explains all eight variables and contains setup instructions for new checkouts.

### Verification results

| Check | Actual result |
|---|---|
| Dependencies | pip found no broken requirements. All seven runtime pins matched the environment. |
| Settings | 33 isolated cases passed, including missing and blank settings, accepted and invalid booleans, host list parsing, wildcard rejection and port bounds. Shell overrides and loading from the repository root passed. |
| Django | Both `check` and `check --database default` returned zero issues and zero silenced. |
| Live connection | `SELECT 1` returned `1`. `current_database()` returned `devlaunch`. Engine `django.db.backends.postgresql`, vendor `postgresql`, server version number `160015`. |
| Permissions | Expected login confirmed. CONNECT and public schema USAGE allowed. Database CREATE, TEMP and public schema CREATE denied. No superuser, database creation, role creation, replication or row-security bypass attributes. |
| Authentication | An intentionally incorrect password was rejected. The application login could not connect to the maintenance database. |
| Schema | Zero user tables. No migrations generated or applied. No Django apps added. |
| Secrets and Git | Private data, environment file, local variants and key files ignored. Template visible. Neither generated secret was found in Git-visible files. The documented setup refused to overwrite an existing file. |

The initial connection failed while PostgreSQL was stopped. This demonstrated that a passing configuration check alone does not establish connectivity. The sandbox also blocked package downloads, socket access, process inspection and shared memory. Retrying the necessary commands with approval resolved those restrictions. No remaining Step 2 blocker.

### Step 2 command log

Commands are grouped by purpose, including retries. Python commands used the existing virtual environment. Private values were never printed.

| Commands | Purpose |
|---|---|
| `pwd`, `ls -la backend`, `find . -name AGENTS.md`, `git status --short --branch --untracked-files=all`, `cat`, `head`, `sed -n`, `rg -in` | Review the baseline, settings, architecture, previous progress and final edits. |
| `uname -sm`, `sw_vers`, `type -a`, `ls -d`, `ls -l`, `locale -a` and `grep` | Locate tools, data directories, libraries, available locale and file modes. |
| `python --version`, `python -m pip --no-cache-dir list --disable-pip-version-check`, `python -c` | Check Python and packages, existing environment variable names only, client library discovery and Psycopg binary support. |
| `psql --version`, `postgres --version`, `pg_config --version`, `initdb --version`, `cat .../PG_VERSION`, `postgres -D ... -C port` and `-C listen_addresses`, `awk` | Confirm the installed server series and cluster settings. The corrected macOS awk command summarized authentication methods without passwords. |
| `pgrep -x postgres` piped to `wc -l`, `pg_ctl -D ... status`, `pg_isready`, `lsof -nP -iTCP:5433 -sTCP:LISTEN` | Check processes, the original cluster and availability of the isolated port. |
| `git ls-files`, `git check-ignore -v`, `git status --ignored --short`, `git diff --check` | Confirm exclusions, inspect Git visibility and check whitespace. |

From the outer `backend/` directory, the following installed the two requested dependencies, recorded versions and checked them offline.

```bash
.venv/bin/python -m pip install --disable-pip-version-check --no-cache-dir --retries 1 python-dotenv "psycopg[binary]>=3.1.8,<4"
.venv/bin/python -m pip --no-cache-dir check
.venv/bin/python -m pip --no-cache-dir freeze > requirements.txt
cat requirements.txt
.venv/bin/python -m pip --no-cache-dir --disable-pip-version-check install --no-index -r requirements.txt
```

The following commands created and started the private instance after approval. A Python configuration step between initialization and startup set the port, socket path, password method and access rules exactly as in the [setup guide](../backend/README.md#set-up-postgresql-once).

```bash
initdb -D .postgresql --encoding=UTF8 --locale=en_US.UTF-8 --auth-local=peer --auth-host=scram-sha-256
pg_ctl -D "$PWD/.postgresql" -l "$PWD/.postgresql/server.log" -w start
pg_isready -h 127.0.0.1 -p 5433 -U devlaunch_user -d devlaunch
psql -X -w -h "$PWD/.postgresql" -p 5433 -d postgres -Atc "SELECT current_setting('port'), NOT EXISTS(SELECT FROM pg_roles WHERE rolname='devlaunch_user'), NOT EXISTS (SELECT FROM pg_database WHERE datname='devlaunch')"
```

Short `.venv/bin/python -` scripts handled sensitive operations and assertions.

1. Generated the private file with `secrets.token_urlsafe`, then changed only the port to the approved 5433. File patches updated the shared template, settings, ignore rules and guides.
2. Confirmed the target data directory, valid authentication rules and absence of name collisions. Psycopg generated a SCRAM verifier on the client. The administrator issued `CREATE ROLE`, `CREATE DATABASE`, `REVOKE` and `GRANT` for the new resources only. The README gives equivalent interactive instructions using the hidden psql password prompt.
3. Ran isolated settings checks in subprocesses and verified the documented environment generator in a temporary directory. Checked permissions, Markdown links and Git-visible content without exposing private values.
4. Ran the checks below. Additional read-only queries inspected the server version, connected role, privileges and table count. Two negative connection tests checked password and database restrictions. The original cluster's final status was still stopped.

```bash
.venv/bin/python manage.py check
.venv/bin/python manage.py check --database default
.venv/bin/python manage.py shell -c "from django.db import connection; c = connection.cursor(); c.execute('SELECT 1, current_database()'); print(connection.vendor, c.fetchone()); c.close()"
```

### Next approval

Create the `users` app and define the custom user model and `AUTH_USER_MODEL` only after explicit approval. Keep migrations on hold. The current application login intentionally cannot create tables. Decide how to grant migration privileges separately before applying the initial schema.

---

## Module 1, Step 1 — Django project initialization

**27 December 2026 · Complete.** This historical entry records the initial [Phase 1](architecture/DEVELOPMENT_ROADMAP.md) bootstrap. Step 2 supersedes the temporary settings and SQLite configuration below.

### Completed work

- Inspected the clean `main` branch and existing documentation. There was no backend, root README or ignore file to overwrite.
- Created the [approved project layout](architecture/PROJECT_STRUCTURE.md) and an isolated local environment. Registered DRF so future API views can use it. No product apps or endpoints exist yet.
- Pinned all four installed runtime packages in [requirements.txt](../backend/requirements.txt). Added [setup and request flow](../backend/README.md), a placeholder environment template and Git exclusions. Replaced Django's generated signing key with a private environment override and a temporary local fallback.
- Updated the [guide](README.md), [ADR-01](architecture/ARCHITECTURAL_DECISIONS.md), [system diagram](architecture/SYSTEM_ARCHITECTURE.md), roadmap, project structure, [model ownership](architecture/DATABASE_DESIGN.md) and [reward service reference](architecture/EVALUATION_ENGINE.md). The eight planned apps will live directly beside `manage.py`. The modular monolith and planned PostgreSQL architecture remain unchanged.

### Environment and dependencies

The roadmap specifies Python 3.12+ and supported Django 5.x. The local machine supplied Python 3.13.1 on macOS arm64. For fresh installs use a current Python 3.13 patch per the [Django compatibility table](https://docs.djangoproject.com/en/5.2/faq/install/) and [DRF requirements](https://www.django-rest-framework.org/#requirements). No global packages changed.

| Installed package | Purpose |
|---|---|
| Django 5.2.20 | [Long-term support series](https://www.djangoproject.com/download/) for project settings, routing, checks and development server |
| djangorestframework 3.18.3 | Toolkit for future REST views, validation and JSON responses |
| asgiref 3.14.0 | Django dependency for ASGI utilities and sync/async adapters |
| sqlparse 0.6.1 | Django dependency for parsing and formatting SQL |

The virtual environment also includes pip 24.3.1, the installer bundled with this Python. It is separate from the runtime requirements.

### Verification

| Check | Observed result |
|---|---|
| Dependency consistency | All pins satisfied in the environment. pip found no broken requirements. |
| Django checks | No issues, zero silenced. DRF was in the app registry and both WSGI and ASGI applications loaded. |
| Signing key | Debug startup succeeded without a key. With debug disabled, a missing key stopped startup and a temporary supplied key passed. |
| Live HTTP | Two runs of `GET /` on `127.0.0.1:8000` returned HTTP 200 and Django's installation page, including a repeat after the key check. Each server exited with code 0 after Ctrl+C. |
| Database | The server reported 18 pending built-in migrations for admin, auth, content types and sessions. No migrations were generated or applied. In-memory SQLite left no database file. |
| Git | The environment, local secrets, caches, database and collected static files are ignored. The example file remains visible. No commit or push. |

The sandbox initially denied cache access, PyPI downloads and loopback sockets. Disabling caches and using approved network access resolved these errors. Django also printed its standard development-only server warning. Verification covered startup and the default page. Database behavior, authentication and product features remain untested.

### Pending work and open issues

- **Suggested next step, pending approval** — Configure the local PostgreSQL connection and verify connectivity without applying migrations. The roadmap leaves the detailed step order open.
- Define the custom user in `backend/users/` and set `AUTH_USER_MODEL` before initial migrations. The existing schema uses older table prefixes. Confirm the intended database identifiers when mapping the models. No table was renamed.
- Implement the remaining apps individually as approved. The full Phase 1 health endpoint, infrastructure, UI and CI checks are still pending. The [architecture review](architecture/ARCHITECTURE_REVIEW_REPORT.md) tracks later release concerns. There is no outstanding blocker for this step.

### Command log

Repeated inspections and retries are grouped below. These are records of initialization. Use the [backend instructions](../backend/README.md) to run an existing checkout.

#### Inspect the workspace

| Commands and tools | Reason |
|---|---|
| `pwd`, `ls -la`, `ls -la docs`, `find . -name AGENTS.md`, `git status --short --branch`, `git ls-files` | Confirm repository location, local instructions, tracked files and initial changes. |
| `cat`, `wc -l`, `head`, `sed -n`, `tail`, `rg -in` | Read the request and relevant architecture sections. Locate stale paths, app names, migration restrictions and configuration requirements. |
| `uname -sm`, `type -a python3 python3.14 python3.13 python3.12 python3.11 pip3 uv`, `python3 --version`, `python3 -m pip --version` | Identify the platform, available executables and default versions. Some alternate Python versions were absent from the shell path. |
| `uv python list --only-installed`, then `uv --no-cache python list --only-installed` | Inventory local interpreters. The second command avoided a blocked cache. |

#### Create the project once

```bash
mkdir backend
cd backend
python3 -m venv .venv
.venv/bin/python -m pip --version
.venv/bin/python -m pip install --disable-pip-version-check --retries 1 "Django>=5.2,<5.3" djangorestframework
.venv/bin/python -m pip install --disable-pip-version-check --no-cache-dir "Django>=5.2,<5.3" djangorestframework
source .venv/bin/activate
python -m pip check
python -m pip freeze > requirements.txt
cat requirements.txt
django-admin startproject backend .
```

The first install failed at network resolution. The second succeeded with network access. Activation selects the environment's tools. `freeze` records the versions pip resolved. The final dot tells Django to put `manage.py` in the current directory and create just one inner project package.

`sed '/^SECRET_KEY/d' backend/settings.py` displayed the generated settings without the key. `cat manage.py backend/{__init__,urls,asgi,wsgi}.py` inspected the other generated files. A short `.venv/bin/python -` script removed the single generated key line without printing it. File patches added the settings, template, ignore rules and Markdown changes. Subsequent `cat` and `sed` inspections checked the edited files.

#### Verify the backend

These commands ran from the outer `backend/` using the virtual environment. Some invocations used the explicit `.venv/bin/python` path.

```bash
python -m pip --disable-pip-version-check --no-cache-dir install --no-index -r requirements.txt
python -m pip --no-cache-dir check
python manage.py check
python manage.py shell -c "from django.apps import apps; from backend.asgi import application as asgi; from backend.wsgi import application as wsgi; assert apps.is_installed('rest_framework') and callable(asgi) and callable(wsgi); print('DRF registered, ASGI and WSGI loaded')"
DJANGO_DEBUG=0 DJANGO_SECRET_KEY='' .venv/bin/python manage.py check
```

The offline install checked the pins against already installed packages. The shell assertion tested registration and both entry points. The last command initially passed because Django's default system check did not detect the missing key. After adding an explicit guard, a `python -` script ran `manage.py check` in three subprocesses and asserted the outcomes in the verification table. The script generated a temporary test key in memory.

```bash
python manage.py runserver 127.0.0.1:8000 --noreload
# From a second shell
curl --noproxy '*' -fsS --max-time 5 -w '\nHTTP %{http_code}\n' http://127.0.0.1:8000/ | grep -E '<title>|<h1>|^HTTP'
```

The server used a single process so Ctrl+C stopped it cleanly. The HTTP check bypassed proxies, set a five-second limit and selected the returned title, heading and status. The first sandboxed server and client attempts failed before the successful runs.

#### Review changes

- `git diff --stat`, `git diff --check`, `git diff -- <paths>` and `git status --short --branch --untracked-files=all` reviewed edits, whitespace and new files.
- `git check-ignore -v` checked representative private and generated paths. `rg -n` looked for obsolete layout references. `find backend -name .venv -prune -o -name __pycache__ -prune -o -print` inspected the source tree.
- A final `python3 -` check validated relative Markdown links, the file layout, Git exclusions, and the absence of generated secret literals, database files and migration directories outside the virtual environment.
