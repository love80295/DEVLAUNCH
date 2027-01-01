# DevLaunch personal learning guide

DevLaunch is a coding practice platform for learning Django and React through hands-on labs. This guide follows the backend you can inspect today. Use it to trace a request, predict a database change and explain a test before running it.

## Table of contents

- [Technology stack](#technology-stack) · [Project folder structure](#project-folder-structure) · [How to use the evidence](#how-to-use-the-evidence)
- [Module 1 — Backend Foundation](#module-1--backend-foundation)
  1. [Django and DRF initialization](#step-1--django-and-drf-initialization)
  2. [Environment variables and PostgreSQL](#step-2--environment-variables-and-postgresql)
  3. [Core, User, UserProfile and Admin](#step-3--core-user-userprofile-and-admin)
  4. [Initial migrations and database tests](#step-4--initial-migrations-and-database-tests)
  5. [Health Check API](#step-5--health-check-api)
- [Module 2 — Authentication](#module-2--authentication)
  1. [Registration serializer](#step-1--registration-serializer)
  2. [Registration API](#step-2--registration-api)
  3. [Login API and Simple JWT](#step-3--login-api-and-simple-jwt)
  4. [Token refresh and logout API](#step-4--token-refresh-and-logout-api) · [Postman walkthrough](#step-4-postman)
  5. [User Profile API](#step-5--user-profile-api) · [Postman walkthrough](#step-5-postman)
- [Module 3 — Track and Lab Management](#module-3--track-and-lab-management)
  1. [Track Model](#step-1--track-model) · [Django Admin walkthrough](#track-admin-walkthrough) · [Test results](#track-test-results)

## Technology stack

| Tool | Job in this checkout |
|---|---|
| Python 3.13.1 and `.venv` | Run the backend with a project-specific set of packages. |
| Django 5.2.20 | Route requests, interact with the database and manage accounts and learning tracks in Admin. |
| Django REST Framework (DRF) 3.18.3 | Check permissions, validate input, nest profile data and handle retrieval and partial updates. |
| Simple JWT 5.5.1 and PyJWT 2.15.1 | Issue a signed pair at login, authenticate access, renew access and revoke refresh tokens in PostgreSQL. |
| PostgreSQL 16 and Psycopg 3.3.11 | Store records and let Django send SQL to the database. |
| python-dotenv 1.2.5 | Read local configuration from a private file. |
| argon2-cffi 25.1.0 | Support Django's preferred password hasher. |
| Django test runner, DRF API client and Python mock | Exercise models, serializers, HTTP behavior and controlled failures. |

Package versions come from [requirements.txt](backend/requirements.txt). The React frontend and production browser credential storage remain future work. Email verification, forgot password and reset password are deferred.

## Project folder structure

```text
DEVLAUNCH/
├── AGENTS.md                     Working agreements for Codex
├── PERSONAL_DOCUMENTATION.md     This learning guide
├── README.md                     Project overview
├── .gitignore                    Exclusions for local files
├── backend/
│   ├── README.md                 Local setup and database instructions
│   ├── manage.py                 Django command entry point
│   ├── requirements.txt          Pinned packages
│   ├── .env.example              Setting names for a new checkout
│   ├── backend/                  settings.py, urls.py, asgi.py and wsgi.py
│   ├── core/                     Shared functionality and health API
│   ├── labs/                     Track model, Admin, initial migration and tests
│   └── users/                    Registration, login, refresh, logout, profile API, model, admin and tests
└── docs/
    ├── CODING_STANDARDS.md       Code and lesson conventions
    ├── DEVELOPMENT_PROGRESS.md   Historical commands, decisions and results
    └── architecture/             Product requirements and planned designs
```

## How to use the evidence

In the foundation lessons, **Current** describes code inspected or checks repeated during Module 2 Step 1. **Historical** refers to the [development log](docs/DEVELOPMENT_PROGRESS.md) or an owner report. Each new lesson records its own test run. See [Module 3 Step 1](#track-test-results) for the latest regression results and [Module 2 Step 4](#step-4--token-refresh-and-logout-api) for the blacklist schema. The [API contract](docs/architecture/API_CONTRACT.md) and [database design](docs/architecture/DATABASE_DESIGN.md) also include future work.

Commands below use the outer `backend/` directory. For interactive work, start at the repository root and run `cd backend`, then `source .venv/bin/activate`. With that environment active, `python` uses the same interpreter as `.venv/bin/python`. Historical setup commands describe how the project was built. Avoid repeating initialization in this checkout.

## Module 1 — Backend Foundation

### Step 1 — Django and DRF initialization

#### 1. Objective

Create a runnable Python backend, register DRF and pin the packages needed to reproduce the environment.

#### 2. Why Is This Required?

Django provides routing, database access and account management. DRF adds tools for APIs. A shared setup keeps the commands and tests consistent.

#### 3. Prerequisite Concepts

A **project** holds site-wide settings. An **app** groups related functionality. A **virtual environment** isolates Python packages. WSGI and ASGI are interfaces a server can use to call Django.

#### 4. Files Created or Modified

- [manage.py](backend/manage.py) selects the settings module and dispatches commands.
- [settings.py](backend/backend/settings.py) registers apps, middleware and the root URL configuration. [urls.py](backend/backend/urls.py) holds project routes.
- [wsgi.py](backend/backend/wsgi.py) and [asgi.py](backend/backend/asgi.py) expose Django to servers. `backend/backend/__init__.py` marks the Python package.
- [requirements.txt](backend/requirements.txt), [.env.example](backend/.env.example) and [.gitignore](.gitignore) describe packages, configuration names and files to keep local.
- The [root README](README.md), [backend guide](backend/README.md), [documentation index](docs/README.md) and [progress log](docs/DEVELOPMENT_PROGRESS.md) describe setup and planning. The historical log also lists the architecture edits.

#### 5. Implementation Explanation

In `manage.py`, these lines establish the settings module and pass the command-line arguments to Django.

```python
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
execute_from_command_line(sys.argv)
```

`setdefault` supplies a value if the variable is missing. For `python manage.py check`, Django sees `check` in the arguments. The entry `'rest_framework'` in `INSTALLED_APPS` makes DRF available to the project.

#### 6. Internal Working

For a web request, Django loads the app registry and middleware. The root URL configuration selects a view. Django passes the response back through middleware to the server. The two folders named backend have different jobs. Run commands next to manage.py and edit project settings in the inner package.

#### 7. Database Impact

Historical setup temporarily used in-memory SQLite. PostgreSQL replaced it in Step 2. The project created no application tables during initialization.

#### 8. API Details

No DevLaunch REST endpoint existed yet. The initial Django installation page was HTML.

#### 9. Postman Testing

There was no product API to send a request to. Use the Step 5 GET request on this checkout.

#### 10. Commands Executed

| Command | Purpose |
|---|---|
| `python3 -m venv .venv` | Historical creation of the private Python environment. |
| `django-admin startproject backend .` | Historical generation of manage.py and the inner project package. |
| `python manage.py check` | Inspect Django configuration. |
| `python -m pip check` | Check installed package dependencies. |

#### 11. Testing Results

**Historical** — Step 1 recorded HTTP 200 for the installation page. **Current** — Python reported 3.13.1, pip found no broken requirements, and a Django shell check confirmed DRF is registered and both WSGI and ASGI application objects are callable. The installation page was not retested.

#### 12. Security Considerations

Keep the virtual environment, local credentials and generated data outside Git. The temporary signing-key fallback from initialization has been removed.

#### 13. Interview Revision Notes

**What does manage.py do?** It loads project settings and passes your command to Django.

**Why separate an app from the project?** The app owns a feature while project settings connect the features.

#### 14. Current Status and Next Step

Complete. Step 2 replaces temporary settings with private configuration and PostgreSQL.

### Step 2 — Environment variables and PostgreSQL

#### 1. Objective

Load settings safely and connect Django to the existing local PostgreSQL instance.

#### 2. Why Is This Required?

Each environment can supply its own secrets and database location while sharing the same application code.

#### 3. Prerequisite Concepts

An **environment variable** is a named setting supplied to a process. A **database role** determines which operations a connection may perform. A **cursor** sends SQL through an open connection.

#### 4. Files Created or Modified

- [settings.py](backend/backend/settings.py) reads and checks the settings. [requirements.txt](backend/requirements.txt) pins dotenv and Psycopg.
- [.env.example](backend/.env.example) lists setting names. `backend/.env` holds private values. [.gitignore](.gitignore) excludes it and the private cluster directory.
- The [setup guide](backend/README.md), [root overview](README.md), [docs index](docs/README.md), [project layout](docs/architecture/PROJECT_STRUCTURE.md), [roadmap](docs/architecture/DEVELOPMENT_ROADMAP.md) and progress log record the setup.

#### 5. Implementation Explanation

```python
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / '.env', override=False, interpolate=False)
SECRET_KEY = required_env('DJANGO_SECRET_KEY')
```

`BASE_DIR` locates the outer backend folder even when the working directory changes. Existing shell values win. Interpolation is off so special text in a value stays literal. `required_env()` stops startup for missing or blank required settings without displaying their contents.

`DJANGO_DEBUG` accepts known true and false values and defaults to false. `DJANGO_ALLOWED_HOSTS` requires explicit names. `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST` and `DB_PORT` supply the default connection. A port must be an integer from 1 to 65535.

#### 6. Internal Working

Django reads the settings, selects the PostgreSQL backend and asks Psycopg to connect when a query needs it. If startup fails, check the missing setting name. If startup succeeds but a query fails, check server status and the configured connection privately.

#### 7. Database Impact

This step established a private PostgreSQL cluster, database and limited application role. The first application tables arrived in Step 4.

#### 8. API Details

No REST route was added. A direct SQL probe tested connectivity.

#### 9. Postman Testing

There was no HTTP endpoint at this step. Use the Step 5 health check today.

#### 10. Commands Executed

`python manage.py check` checked configuration. The historical shell probe used `connection.cursor()` and `SELECT 1` to test the connection. `pg_ctl -D "$PWD/.postgresql" status` checks the private server. See [local startup](backend/README.md#run-this-checkout) if it is stopped.

#### 11. Testing Results

**Historical** — Step 2 recorded 33 configuration cases and a successful connection, including role restrictions. **Current** — a read-only Django query returned 1. The configuration matrix and permission changes were not repeated.

#### 12. Security Considerations

Keep signing keys and database credentials private. Disable debug in production. The application role lacks permission to create test databases. Never grant it broader rights just to run tests.

#### 13. Interview Revision Notes

**Why can a system check pass when PostgreSQL is offline?** Checking settings may require no SQL. A real query must reach the server.

**Why keep a template?** It tells a teammate which settings to supply without distributing private values.

#### 14. Current Status and Next Step

Complete. Step 3 defines accounts and DevLaunch profiles.

### Step 3 — Core, User, UserProfile and Admin

#### 1. Objective

Organize shared backend functionality and add product details to Django accounts.

#### 2. Why Is This Required?

Django already handles identity, password storage and staff permissions. DevLaunch also needs a learner role, plan and verification state. A separate profile keeps those responsibilities clear.

#### 3. Prerequisite Concepts

A **model** describes stored records. The **ORM** lets Python query them. A **primary key** identifies a row. A **foreign key** refers to another row. A **serializer** converts between objects and data suitable for an API.

#### 4. Files Created or Modified

- [CoreConfig](backend/core/apps.py) and [UsersConfig](backend/users/apps.py) identify the apps registered in [settings.py](backend/backend/settings.py). Both received package markers, migration packages and the usual admin, models, views and tests files. Core initially contained placeholders.
- [models.py](backend/users/models.py) defines the profile. [admin.py](backend/users/admin.py) registers it. [serializers.py](backend/users/serializers.py) defines its read-only representation.
- [users/tests.py](backend/users/tests.py) checks model, admin and serializer behavior. [users/urls.py](backend/users/urls.py) and [users/views.py](backend/users/views.py) started as placeholders. Module 2 Step 2 added registration.
- [requirements.txt](backend/requirements.txt) pins Argon2 support. [AGENTS.md](AGENTS.md), the [standards](docs/CODING_STANDARDS.md) and the Step 3 revision record the switch to the built-in User.

#### 5. Implementation Explanation

The first custom-user draft was superseded before the initial migration. Current code uses `django.contrib.auth.models.User`. Django stores username, email, names, an encoded password and account permissions. The profile owns its own UUID.

```python
id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
```

Passing `uuid.uuid4` lets Django generate a new ID for each profile. The one-to-one link lets each account have at most one profile. A plain foreign key would permit several profiles for one account.

| Profile field | Meaning |
|---|---|
| `role` | Starts as `learner`. Other allowed roles are `reviewer` and `admin`. |
| `plan_tier` | Starts as `free_beta`. Other plans are `free` and `pro`. |
| `is_email_verified` | Starts false until ownership is proven. |
| `created_at`, `updated_at` | Django sets the creation time once and refreshes the update time on ordinary saves. |

`UserProfileSerializer.Meta` lists all seven fields as read-only. `user` represents the account ID. The serializer can show these values but submitted values cannot edit them. `@admin.register(UserProfile)` adds the profile to Admin. `list_display` chooses columns, `search_fields` follows `user__username` and `user__email`, and `list_filter` provides role, plan and verification filters.

#### 6. Internal Working

Django discovers registered models and admin classes at startup. Opening the profile list uses the admin configuration. In Python, start with an existing profile and follow the link both ways.

```python
from users.models import UserProfile
from users.serializers import UserProfileSerializer

profile = UserProfile.objects.select_related('user').first()
if profile is not None:
    user = profile.user
    print(user.profile.role)
    print(UserProfileSerializer(profile).data['plan_tier'])
```

`select_related` loads the account with the profile. `related_name='profile'` supplies the reverse lookup. A user created directly in Admin may have no profile. In that case `user.profile` raises `UserProfile.DoesNotExist`.

#### 7. Database Impact

Step 3 defined models. Step 4 created the tables. PostgreSQL stores a required unique integer user_id pointing to auth_user.id. The profile UUID is separate. Deleting the user through Django cascades to its profile. Deleting the profile leaves the user. Role and plan choices help validation, while two database checks protect writes that skip validation.

#### 8. API Details

The existing Django Admin at `/admin/` is an HTML interface for authorized staff. No profile REST endpoint was created.

#### 9. Postman Testing

Use a browser for Admin. Sign in with an authorized staff account and inspect the profile list. Do not share session cookies. A serializer alone has no Postman URL.

#### 10. Commands Executed

Historically, `python manage.py startapp core` and `python manage.py startapp users` created app files. `python manage.py test users.tests.UserProfileTests` checks unsaved objects, admin and serializer behavior without a database.

#### 11. Testing Results

**Historical** — five database-free tests passed after the revision. Database tests waited for migrations. The owner later confirmed Admin, User and UserProfile manually. This review did not repeat the Admin browser session.

#### 12. Security Considerations

A product admin role does not grant Django staff access. Read-only profile output prevents public edits to privileged fields. Creating a user directly does not automatically create a profile.

#### 13. Interview Revision Notes

**Why use a one-to-one link?** There is at most one set of product settings per account.

**Does a read-only serializer enforce every database rule?** No. ORM writes can bypass it, so important constraints also belong in PostgreSQL.

#### 14. Current Status and Next Step

Complete. The revised User and UserProfile design is the one migrated in Step 4.

### Step 4 — Initial migrations and database tests

#### 1. Objective

Create the schema for Django accounts and profiles, then prove that PostgreSQL enforces the model rules.

#### 2. Why Is This Required?

Python model definitions describe what the application expects. A database needs matching tables and constraints before it can store records safely.

#### 3. Prerequisite Concepts

A **migration** is a versioned schema change. A **constraint** is a rule PostgreSQL checks during writes. A **transaction** groups changes so they can succeed or be undone together.

#### 4. Files Created or Modified

- [0001_initial.py](backend/users/migrations/0001_initial.py) creates UserProfile and depends on Django's user model. Django supplies the migrations for its built-in apps.
- [users/tests.py](backend/users/tests.py) exercises saved profiles, constraints and password storage.
- The [database design](docs/architecture/DATABASE_DESIGN.md#initial-postgresql-schema), [API contract](docs/architecture/API_CONTRACT.md#identity-decisions-before-registration), [decisions](docs/architecture/ARCHITECTURAL_DECISIONS.md), [setup guide](backend/README.md) and [progress record](docs/DEVELOPMENT_PROGRESS.md#step-4-command-log) explain the schema, identity policy and test procedure.

#### 5. Implementation Explanation

The migration dependency ensures that the account table exists before the profile references it.

```python
dependencies = [
    migrations.swappable_dependency(settings.AUTH_USER_MODEL),
]
```

The current setting resolves to Django's built-in User. The migration's `CreateModel` operation defines the profile columns, one-to-one link and two check constraints.

#### 6. Internal Working

Historically, Django compared the models with migration files, produced an initial migration and applied the dependency chain. It recorded successful migrations in django_migrations. During tests Django builds a separate database, applies existing migrations there, runs checks and removes that temporary database.

#### 7. Database Impact

The initial schema contains 11 tables after 19 migrations. The [schema table](docs/architecture/DATABASE_DESIGN.md#initial-postgresql-schema) lists every column. The two product-facing tables are linked as follows.

```mermaid
erDiagram
    auth_user ||--o| users_userprofile : has
    auth_user {
        int id PK
        string username UK
        string email
    }
    users_userprofile {
        uuid id PK
        int user_id FK, UK
        string role
        string plan_tier
        boolean is_email_verified
    }
```

The circle allows an account without a profile. Each profile requires exactly one account. PostgreSQL checks `profile_valid_role` and `profile_valid_plan`. The foreign key is initially deferred, so PostgreSQL can check the reference at commit. Username is unique. Email alone permits duplicates.

#### 8. API Details

This step changed storage. It added no REST route.

#### 9. Postman Testing

Postman cannot inspect the schema. Use the migration checks and ORM tests below.

#### 10. Commands Executed

| Command | Purpose |
|---|---|
| `python manage.py makemigrations` | Historical generation of the migration file. |
| `python manage.py sqlmigrate users 0001` | Inspect generated SQL. |
| `python manage.py migrate --plan` | Review planned database operations. |
| `python manage.py migrate` | Historical application of the reviewed plan. |
| `python manage.py migrate --check` | Check for pending migrations without applying them. |

**Running database tests on this checkout.** The application login cannot create a test database. For trusted local code only, the [guarded test command](docs/DEVELOPMENT_PROGRESS.md#step-4-command-log) checks that the temporary name is free before running the suite through the private peer socket. Run it from the outer backend directory with the private server running. Use `manage.py test core users labs --verbosity 2` in that command to exercise all three project apps. Stop if the check fails or finds an existing database. Never point tests at development data.

#### 11. Testing Results

**Historical** — the first run found a stale three-field serializer expectation. Updating it to the actual seven read-only fields and adding coverage led to 11 passing tests. **Current** — read-only queries confirmed 19 migration records, 11 public tables and the unique constraint auth_user_username_key. The pending-migration check succeeded. No schema changes were made to development.

#### 12. Security Considerations

The database unique username is the final safeguard for normalized signups. The product must supply the same canonical email in both account fields. Admin edits can bypass that convention. Keep test-only privileges separate from application settings.

#### 13. Interview Revision Notes

**How do makemigrations and migrate differ?** One writes migration files. The other applies those files to a database.

**Why test a database constraint with an ORM write?** It proves the database can reject invalid data even when a serializer is skipped.

#### 14. Current Status and Next Step

Complete. Step 5 checks that the running application can reach PostgreSQL.

### Step 5 — Health Check API

#### 1. Objective

Provide a public GET request that shows whether Django can execute a small PostgreSQL query.

#### 2. Why Is This Required?

Monitoring can withhold traffic when the application cannot reach its required database. A process can answer HTTP while its database is unavailable.

#### 3. Prerequisite Concepts

A **readiness check** asks whether a service can handle its work. A **liveness check** asks whether a process is responding. An HTTP status code lets a monitor interpret the result without parsing JSON.

#### 4. Files Created or Modified

- [Project URLs](backend/backend/urls.py) include [core URLs](backend/core/urls.py) under `api/`. The app adds `health/`.
- [core/views.py](backend/core/views.py) implements the query and responses. [core/tests.py](backend/core/tests.py) tests anonymous access, failure and unsupported requests. The [progress log](docs/DEVELOPMENT_PROGRESS.md#step-5-command-log) records live checks.

#### 5. Implementation Explanation

```python
@api_view(['GET'])
@authentication_classes([])
@permission_classes([AllowAny])
def health_check(request):
    """Report whether Django can run a query on PostgreSQL."""
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
    except DatabaseError:
        return Response(
            {'status': 'unhealthy', 'database': 'disconnected'},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    return Response(
        {'status': 'healthy', 'database': 'connected'},
        status=status.HTTP_200_OK,
    )
```

This special-purpose function already works. It has no resource to create or edit. DRF handles GET and metadata requests. An empty authentication list skips session lookups and `AllowAny` permits anonymous requests. The `with` block closes the cursor even on error. A database exception produces a fixed failure response.

#### 6. Internal Working

The project matches the prefix, core matches the rest of the path, and DRF checks the request method. Django opens a cursor, PostgreSQL executes the query and DRF renders the response. If the URL returns 404, check the trailing slash and both URL files. A 503 here means Django handled the request but the query failed.

#### 7. Database Impact

`SELECT 1` asks PostgreSQL for a constant. It reads no application table and changes no rows. Success alone cannot prove that all tables exist or writes are allowed.

#### 8. API Details

| Property | Behavior |
|---|---|
| Endpoint and method | `GET /api/health/` |
| View and serializer | Function `core.views.health_check`. No serializer is needed for fixed output. |
| Authentication and permission | No authentication. `AllowAny`. |
| Request | No body. Use `Accept: application/json`. |
| 200 OK | `{"status":"healthy","database":"connected"}` |
| 503 Service Unavailable | `{"status":"unhealthy","database":"disconnected"}` |
| 405 Method Not Allowed | For POST, `{"detail":"Method \"POST\" not allowed."}`. PUT, PATCH and DELETE are rejected too. |

The planned `GET /api/v1/health` with `{"status":"ok"}` remains a separate contract question. Only the unversioned path above is implemented.

#### 9. Postman Testing

1. From the activated backend environment, run `python manage.py runserver 127.0.0.1:8000 --noreload`.
2. Open a Postman HTTP request. Select **GET**, enter `http://127.0.0.1:8000/api/health/`, select **No Auth**, set **Body** to **none** and add `Accept: application/json` in **Headers**.
3. Send the request. Expect 200 and the healthy JSON above when PostgreSQL responds. Switch to POST and expect 405.
4. Use the mocked failure test for 503. Leave PostgreSQL running. Stop the development server with Ctrl+C.

#### 10. Commands Executed

The Step 5 command log records `python manage.py check --database default` for database-specific checks, the guarded Django suite for both apps, and `curl` requests to the local server to verify actual HTTP responses.

#### 11. Testing Results

**Historical** — all 14 tests passed. The Django client received 503 while PostgreSQL was already stopped and 200 after startup. Live curl returned 200 for GET and 405 for POST. Postman was not run. See the [latest regression run](#track-test-results).

#### 12. Security Considerations

The response exposes only coarse health states. Never include credentials, hosts, exception text or connection strings. The test compares the entire response so accidental extra fields are detected.

#### 13. Interview Revision Notes

**Why 503?** A required dependency is unavailable, so the application cannot reliably handle normal work.

**Why mock the outage?** The test controls one failure without interrupting other users or processes.

#### 14. Current Status and Next Step

Module 1 is complete. Module 2 starts with registration input and database writes. The versioned health contract remains unresolved.

## Module 2 — Authentication

> **Current checkout, 1 January 2027.** The owner deferred email verification, forgot password and reset password. Registration still sets `is_email_verified=False`. The local login, refresh, logout and profile checks no longer require that flag. The code samples, diagrams and results in Steps 3–5 describe the original implementation. Their verification-specific 403 responses are historical. See the [current test results](#track-test-results) before repeating those exercises.

### Step 1 — Registration serializer

#### 1. Objective

Validate signup data, then create a Django User and its DevLaunch profile together. This lesson ends at the serializer.

#### 2. Why Is This Required?

The registration view needs one place to normalize identity, check passwords and control which fields a new user may supply. A failed profile insert must leave no half-created account.

#### 3. Prerequisite Concepts

| Concept | What it means here |
|---|---|
| ModelSerializer | DRF can infer fields such as first and last name from the User model. We still choose every exposed field. |
| Deserialization | Turn incoming values into checked Python values with `is_valid()`. |
| Serialization | Turn the saved user into public data with `.data`. |
| Normalization | Apply the same spelling rules to addresses before comparisons and saves. |
| Race condition | Two signups can each see a free email before either inserts it. |
| Atomic transaction | Both inserts succeed together. A failure undoes the changes made inside the block. |

#### 4. Files Created or Modified

- [AGENTS.md](AGENTS.md) and [coding standards](docs/CODING_STANDARDS.md) make the implementation and learning requirements permanent.
- [PERSONAL_DOCUMENTATION.md](PERSONAL_DOCUMENTATION.md) collects the lessons. [DEVELOPMENT_PROGRESS.md](docs/DEVELOPMENT_PROGRESS.md) records commands, evidence and pending decisions.
- [users/serializers.py](backend/users/serializers.py#L46) adds `RegisterSerializer` beside the unchanged `UserProfileSerializer`.
- [users/tests.py](backend/users/tests.py) adds `RegisterSerializerTests`. Existing models, migrations, views and URLs are unchanged.

#### 5. Implementation Explanation

**Choose the fields.** Only five fields are listed in `Meta.fields`. First and last name inherit Django's optional 150-character fields. The required email starts as text so normalization happens before format validation. Both password fields are required.

```python
password = serializers.CharField(write_only=True, trim_whitespace=False)
confirm_password = serializers.CharField(write_only=True, trim_whitespace=False)
```

Write-only values participate in validation but disappear from output. Keeping whitespace preserves the exact secret entered. `validate_password()` rejects an all-whitespace value. A password with intentional spaces must still match its confirmation exactly.

**Check the email.** DRF calls `validate_email()` during field validation.

```python
email = User.normalize_username(value.strip()).lower()
validators.validate_email(email)
username_field = User._meta.get_field('username')
username_field.run_validators(email)
```

1. Remove outside whitespace. Django's Unicode NFKC normalization converts compatible forms such as a full-width @ sign. Lowercase the whole address. ` Alex.Lab+One@EXAMPLE.COM ` becomes `alex.lab+one@example.com`. Dots and plus tags stay.
2. Check email syntax. Then ask Django's model metadata (`_meta`) for the existing username field and run its validators. This catches a 151-character value or an address such as `a!b@example.com` that cannot serve as a Django username. No truncation occurs.
3. `Q(username__iexact=email) | Q(email__iexact=email)` means either field matches regardless of case. `exists()` asks whether a match exists without loading a full user. This also covers many accounts created manually with different username and email values.

**Check the whole submission.** `validate()` rejects attempts to edit an existing account. DRF's default update would assign a password field directly. A mismatch produces a `confirm_password` error. For matching values, the serializer builds an unsaved User with the normalized address and names. This lets Django compare the password to the actual account details.

```python
try:
    password_validation.validate_password(attrs['password'], user=user)
except DjangoValidationError as error:
    raise serializers.ValidationError({'password': error.messages}) from error
```

The four configured validators check similarity, minimum length, common passwords and all-numeric passwords. A single call runs them with the account details available. The exception handler puts their messages under the password field.

**Save both objects.** Calling `save()` on a valid new serializer invokes `create()`. It removes confirmation, then runs these statements inside the transaction.

```python
with transaction.atomic():
    user = User.objects.create_user(
        username=email,
        email=email,
        password=validated_data['password'],
        first_name=validated_data.get('first_name', ''),
        last_name=validated_data.get('last_name', ''),
    )
    UserProfile.objects.create(user=user)
```

The manager hashes the password with Django's configured hasher. Each missing name becomes an empty string. Only the account is passed to the profile constructor, so the model supplies trusted defaults. `create()` returns the User. The caller can access the linked profile through `user.profile`.

#### 6. Internal Working

```mermaid
flowchart TD
    Input["RegisterSerializer with input"] --> Check{"is_valid succeeds?"}
    Check -->|No| Errors["Return validation errors without writes"]
    Check -->|Yes| Save["save calls create"]
    Save --> Begin["Begin atomic block"]
    Begin --> Account["Insert User with hashed password"]
    Account -->|Success| Profile["Insert default UserProfile"]
    Profile -->|Success| Done["Finish both writes and return User"]
    Account -->|Error| Rollback["Roll back the block"]
    Profile -->|Error| Rollback
    Rollback --> Conflict{"Unique username conflict?"}
    Conflict -->|Yes| Duplicate["Email validation error"]
    Conflict -->|No| Other["Propagate original error"]
```

When debugging, first determine whether the failure happened during `is_valid()` or `save()`. Inspect field errors for invalid input. A duplicate can also appear during save because another request won the race. Keep inputs containing secrets out of debug output.

#### 7. Database Impact

A successful save inserts one row in `auth_user` and one in `users_userprofile`. The account is active with staff and superuser flags false. The profile starts as an unverified learner on `free_beta`. No schema change was needed.

**Why catch outside the block?** If the second insert fails, Django exits `transaction.atomic()` and rolls back the first insert before our exception handler runs. After rollback, `error.__cause__` exposes the original Psycopg error. Only a `UniqueViolation` whose `diag.constraint_name` equals `auth_user_username_key` is translated to an email error. PostgreSQL supplies this name. Other integrity errors are raised again so the real problem remains visible. Recheck the name if the schema changes.

#### 8. API Details

There is no registration endpoint, HTTP method, view, permission class, authentication policy or response status in Step 1. These are Python serializer inputs and outputs.

| Field | Input | Output |
|---|---|---|
| `first_name`, `last_name` | Optional | Saved names |
| `email` | Required | Normalized email |
| `password`, `confirm_password` | Required and write-only | Omitted |

For a successful save, the serializer representation looks like this.

```json
{"first_name":"Alex","last_name":"Rivera","email":"alex@example.com"}
```

Invalid fields appear in `serializer.errors` after failed validation. A duplicate during save raises a DRF validation exception with an `email` entry. The [planned HTTP contract](docs/architecture/API_CONTRACT.md#post-apiv1authregister) includes a future display name and a verification message. This serializer sends no mail.

#### 9. Postman Testing

Postman needs the HTTP route added in [Step 2](#step-2--registration-api). You can also watch field validation in the Django shell without saving a user. From the activated backend environment, run `python manage.py shell` and try this exercise.

```python
from users.serializers import RegisterSerializer

signup = RegisterSerializer(data={'email': 'a!b@example.com'})
print(signup.is_valid())
print(sorted(signup.errors))
print(signup.errors['email'][0])
```

**Observed in this checkout** — validation returned `False`. The keys were `['confirm_password', 'email', 'password']`. Both password fields are missing. The email error mentions a username because the address passes the email check but the exclamation mark fails Django's username rules. DRF attached that message to the submitted email field. This is a useful place to start when an address looks valid but registration fails.

#### 10. Commands Executed

From the outer backend directory, these commands used the existing virtual environment. The test invocation ran with the [guarded temporary database settings](docs/DEVELOPMENT_PROGRESS.md#step-4-command-log).

| Command | Purpose |
|---|---|
| `.venv/bin/python manage.py check` | Check Django configuration. |
| `.venv/bin/python manage.py check --database default` | Run checks for the configured database. |
| `.venv/bin/python manage.py migrate --check` | Verify existing migrations are applied. |
| `.venv/bin/python manage.py test core users --verbosity 2` | Run all core and user tests on a separate database. |
| `.venv/bin/python manage.py shell` | Inspect schema metadata and run a separate two-connection test using a disposable database. |

For a focused rerun, use `users.tests.RegisterSerializerTests` in place of `core users` in the guarded command. The full suite was the command executed here.

#### 11. Testing Results

**Step 1 verification** — both Django system checks found zero issues. All 27 tests passed in the full run.

| Coverage | Observed result |
|---|---|
| 13 registration tests | Normalization, exact public output, optional names, 150/151 boundary, invalid formats, duplicates in either column and mixed case passed. Password mismatch, weak and similar passwords, hashing, spaces, permission protection, defaults, rollback, a late conflict and update prevention passed. |
| 11 existing user tests | Profile, admin, serializer, password and database checks passed. |
| 3 existing core tests | Public GET, mocked outage and unsupported methods passed. |
| Separate concurrent check | Two connections validated mixed-case versions of one address before either saved. One succeeded and one received an email conflict. The database held one linked pair. |

The rollback test caused a profile error after a real user insert and found neither row afterward. Both temporary database runs were cleaned up. No registration HTTP or Postman test was performed.

#### 12. Security Considerations

Only listed fields enter validated input. Extra privilege fields are ignored. Even if sent, they cannot select staff status, permissions, product role, plan or verification. Write-only fields still exist in memory during validation. Never log incoming data or validated passwords. The duplicate message can disclose an existing account. Review this before production rollout.

#### 13. Interview Revision Notes

**Why use both a lookup and a unique constraint?** The lookup gives early feedback. Only the database can settle competing inserts reliably.

**Does create_user check password strength?** It hashes the password. The serializer explicitly runs strength checks first.

**Why remove confirmation?** It proves the two entries match and has no storage purpose.

**Why can a user be active but unverified?** Django account status and DevLaunch proof of email ownership are separate checks.

#### 14. Current Status and Next Step

Step 1 completed the serializer. Step 2 connects it to a public API using `CreateAPIView`. The planned display name, verification mail and final public error policy remain open.

### Step 2 — Registration API

#### 1. Objective

Accept an anonymous `POST /api/auth/register/` request. Return HTTP 201 with the new learner's names and normalized email, or explain which input needs fixing. A successful request creates both the Django User and the linked DevLaunch profile.

#### 2. Why Is This Required?

Step 1 made registration available in Python. A client such as Postman needs a URL, an HTTP method and a predictable response. DRF connects those pieces to the same serializer so every client follows the same validation and storage rules.

#### 3. Prerequisite Concepts

| Concept | Meaning in this request |
|---|---|
| Generic view | A class that provides a standard operation. `CreateAPIView` already knows how to process a POST and return 201. |
| Authentication and permission | Authentication identifies a caller. Permission decides whether they may proceed. Registration is open to visitors. |
| CSRF | Cross-site request forgery. Django checks a cookie and a matching submitted token before allowing this write. The token does not sign a visitor in. |
| OPTIONS | A request for information about the endpoint. Here it also starts the CSRF exchange. |
| Throttling | Limiting how often an IP address may submit registration attempts. |
| Serialization | The serializer builds safe response data. DRF renders that data as JSON for the client. |

#### 4. Files Created or Modified

All seven files already existed.

| File | Responsibility in this step |
|---|---|
| [users/views.py](backend/users/views.py) | Connect the serializer to public registration, protect POST and provide the CSRF header. |
| [users/urls.py](backend/users/urls.py) | Map `register/` to the view. |
| [backend/urls.py](backend/backend/urls.py) | Mount the users routes under `api/auth/`. |
| [backend/settings.py](backend/backend/settings.py) | Set the registration throttle rate and direct-client IP policy. |
| [users/tests.py](backend/users/tests.py) | Add 11 API tests alongside the existing serializer and model tests. |
| [PERSONAL_DOCUMENTATION.md](PERSONAL_DOCUMENTATION.md) and [development progress](docs/DEVELOPMENT_PROGRESS.md) | Teach the flow and record decisions, commands and results. |

The existing [RegisterSerializer](backend/users/serializers.py#L46) and [UserProfile](backend/users/models.py) are unchanged.

#### 5. Implementation Explanation

**Complete registration view in `backend/users/views.py` at Step 2**

```python
from django.middleware.csrf import get_token
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from rest_framework.generics import CreateAPIView
from rest_framework.permissions import AllowAny
from rest_framework.throttling import ScopedRateThrottle

from .serializers import RegisterSerializer


# Check CSRF on the inherited POST method even when the visitor is anonymous.
@method_decorator(csrf_protect, name='post')
class RegisterView(CreateAPIView):
    # DRF validates and saves through the serializer, then returns its public fields.
    serializer_class = RegisterSerializer

    # Anyone can sign up. Ignore stale credentials instead of trying to log in.
    authentication_classes = []
    permission_classes = [AllowAny]

    # Use the registration rate in settings only for actual signup attempts.
    throttle_scope = 'register'

    def get_throttles(self):
        if self.request.method == 'POST':
            return [ScopedRateThrottle()]
        return []

    def options(self, request, *args, **kwargs):
        # Keep DRF's metadata and let clients get a CSRF token before posting.
        # Django sends the matching cookie with this response.
        response = super().options(request, *args, **kwargs)
        response['X-CSRFToken'] = get_token(request)
        return response
```

- `serializer_class` tells DRF which serializer to build. The view inherits `post()`, `create()` and `perform_create()`. No custom save code or queryset is needed for this create-only operation.
- DRF tries authentication before permissions. `AllowAny` permits visitors. An empty `authentication_classes` list prevents stale credentials from interrupting signup before that permission check. This applies only to registration.
- Anonymous requests have no session authentication check here. `method_decorator` applies Django's `csrf_protect` to the existing POST method without rewriting it. Other methods can still return their normal responses.
- `get_throttles()` selects DRF's built-in rate limiter for POST. `throttle_scope` names the rate to read from settings. OPTIONS and unsupported methods do not consume signup attempts.
- `super().options()` builds DRF's usual metadata response. `get_token(request)` supplies a masked token for the response header and tells Django's CSRF middleware to set the companion cookie. Clients can start registration without a separate endpoint or an Admin session.

**Complete app routes in `backend/users/urls.py` at Step 2**

```python
from django.urls import path

from .views import RegisterView


urlpatterns = [
    # as_view() gives Django a callable that handles each registration request.
    path('register/', RegisterView.as_view(), name='register'),
]
```

**Complete routing code in `backend/backend/urls.py`**

```python
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    # Account routes share this prefix, starting with /api/auth/register/.
    path('api/auth/', include('users.urls')),
    # Let the core app handle its own routes under /api/.
    path('api/', include('core.urls')),
]
```

Django reads URL patterns in order. `include()` sends the path left after `api/auth/` to the users app. That app matches `register/`. When Django loads the URL configuration, `RegisterView.as_view()` returns a function Django can call. Each incoming request gets a fresh view instance. Its dispatch logic selects the method, such as `post()` or `options()`. Calling `as_view()` during URL setup creates no account.

**DRF settings in `backend/backend/settings.py` at Step 2**

```python
REST_FRAMEWORK = {
    'NUM_PROXIES': 0,
    'DEFAULT_THROTTLE_RATES': {
        'register': '5/min',
    },
}
```

This checkout runs directly on the local machine. `NUM_PROXIES = 0` makes DRF use the connecting address for IP-based throttles. A supplied forwarding header cannot change that address. The rate applies to the registration scope only. Each POST reaching the throttle counts, including validation failures and missing CSRF headers.

#### 6. Internal Working

```mermaid
sequenceDiagram
    participant C as Postman
    participant V as RegisterView
    participant S as RegisterSerializer
    participant D as PostgreSQL
    C->>V: OPTIONS /api/auth/register/
    V-->>C: 200 metadata, cookie and CSRF header
    C->>V: POST JSON with cookie and header
    V->>V: Check permission, rate and CSRF
    V->>S: is_valid with exceptions enabled
    S->>D: Check identity if email format is valid
    alt Invalid data
        S-->>V: Validation errors
        V-->>C: 400 with field messages
    else Valid data
        V->>S: perform_create calls save
        S->>D: Insert User and UserProfile together
        D-->>S: Both writes succeed
        S-->>V: Public serializer data
        V-->>C: 201 Created
    end
```

After the request checks pass, the inherited POST method calls the view's `create()`. These are the important lines from the installed DRF creation flow.

```python
serializer = self.get_serializer(data=request.data)
serializer.is_valid(raise_exception=True)
self.perform_create(serializer)
headers = self.get_success_headers(serializer.data)
return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)
```

1. DRF parses the JSON and creates a `RegisterSerializer` with the submitted data.
2. `is_valid(raise_exception=True)` runs the field checks and then the cross-field checks from Step 1. A validation exception stops the flow and DRF returns 400.
3. The default `perform_create(serializer)` calls `serializer.save()`. There is no existing instance, so DRF calls the **serializer's** `create(validated_data)`. The **view's** `create()` coordinates HTTP. These are separate methods.
4. The serializer drops the confirmation, calls `User.objects.create_user()` to hash the password and saves a default profile inside the same transaction.
5. DRF reads `serializer.data`, which omits both write-only fields, builds response headers and returns 201. A duplicate detected during the insert also becomes a 400 email error after rollback.

#### 7. Database Impact

A successful POST inserts one `auth_user` row and one `users_userprofile` row. Both account addresses contain the normalized email. The profile's unique `user_id` points to the user. Its role is `learner`, its plan is `free_beta` and verification starts false. The user has no staff or superuser privilege. If creating the profile fails, the transaction undoes the account insert. No schema change or migration was needed.

#### 8. API Details

| Property | Local implementation |
|---|---|
| URL | `http://127.0.0.1:8000/api/auth/register/` |
| Methods | OPTIONS for metadata and CSRF, POST for registration |
| View and serializer | `RegisterView(CreateAPIView)` and `RegisterSerializer` |
| Authentication and permission | No sign-in or bearer token. `AllowAny`. POST requires the CSRF cookie and matching header. |
| JSON input | Required email, password and confirmation. Optional first and last names. |
| Success | 201, with names and normalized email only. No login, JWT or verification email. |
| Validation failure | 400, with messages grouped by field. This includes duplicate addresses. |
| CSRF failure | 403, Django's CSRF failure page, which can be HTML. |
| Unsupported method | 405. For GET the body is `{"detail":"Method \"GET\" not allowed."}`. |
| Rate limit | 429 after five POST attempts from one IP in a minute. DRF returns a `detail` message and a `Retry-After` header with the wait in seconds. |

**Difference from the [planned API](docs/architecture/API_CONTRACT.md#post-apiv1authregister).** The plan uses `/api/v1/auth/register` without a trailing slash and a separate CSRF route. It describes `display_name`, a nested user response, a verification-mail message, a shared error format and a proposed 409 for duplicates. This step uses the reviewed serializer's fields, the requested unversioned route, direct DRF responses and an OPTIONS exchange. No versioned alias or verification behavior was added.

#### 9. Postman Testing

**Start the server.** Run these commands from the repository root. If PostgreSQL is stopped, follow the [existing startup instructions](backend/README.md#run-this-checkout).

```bash
cd backend
source .venv/bin/activate
python manage.py runserver 127.0.0.1:8000 --noreload
```

**Get the CSRF cookie and header.**

1. In Postman choose **No Auth** and leave the cookie jar enabled. Use `http://127.0.0.1:8000/api/auth/register/` for both requests.
2. Send **OPTIONS** with **Body → none** and `Accept: application/json`. Expect 200. Find `X-CSRFToken` in the **response headers** and copy its value privately. Postman stores the `csrftoken` cookie automatically.
3. Switch to **POST**. Keep the same host and cookie jar. Set `Content-Type: application/json`, `Accept: application/json` and `X-CSRFToken` with the value from OPTIONS. No Authorization header is needed.

**Send a valid registration.** Use **Body → raw → JSON**. Choose an unused test email. Replace both password placeholders with the same strong, disposable local value. Never store a real password or CSRF value in a shared request.

```json
{
  "first_name": "Alex",
  "last_name": "Rivera",
  "email": "Alex@Example.com",
  "password": "{{registration_password}}",
  "confirm_password": "{{registration_password}}"
}
```

Expected **201 Created** for this email if unused.

```json
{
  "first_name": "Alex",
  "last_name": "Rivera",
  "email": "alex@example.com"
}
```

**Try the errors.** Keep the CSRF header and cookie. For each password test use a fresh email so duplicate validation does not obscure the result. Restore the other valid fields between tests. Wait for `Retry-After` if you receive 429.

| Change | Expected 400 JSON |
|---|---|
| Repeat the successful request, including with changed capitalization | `{"email":["An account with this email already exists."]}` |
| Change email to `invalid-address` | `{"email":["Enter a valid email address."]}` |
| Enter a different confirmation | `{"confirm_password":["Passwords do not match."]}` |
| Put the deliberately weak test string `7z$wA` in both password fields | `{"password":["This password is too short. It must contain at least 8 characters."]}` |
| Send `{}` | `{"email":["This field is required."],"password":["This field is required."],"confirm_password":["This field is required."]}` |

If a POST returns 403, repeat OPTIONS and copy the new header. Check that the request still sends the cookie and that the hostname has not changed between `localhost` and `127.0.0.1`.

**Verify the records in Django Admin.** A successful manual POST saves real local development records. Automated test accounts disappear with the temporary test database.

1. In a browser, open [Django Admin](http://127.0.0.1:8000/admin/) and sign in with your existing authorized administrator.
2. In [Users](http://127.0.0.1:8000/admin/auth/user/), search the normalized email. Open the account and check the matching username, email and names. Staff and superuser should be unchecked. The password section shows hash information. Leave it unchanged.
3. In [User profiles](http://127.0.0.1:8000/admin/users/userprofile/), search the same address. Confirm one linked profile, **Learner**, **Free beta** and an unchecked email verification flag.

#### 10. Commands Executed

From the outer backend directory, the checks used the existing virtual environment. The test commands used the [guarded PostgreSQL setup](docs/DEVELOPMENT_PROGRESS.md#step-4-command-log) because the ordinary development role cannot create test databases.

| Command | Purpose |
|---|---|
| `.venv/bin/python manage.py check` and `.venv/bin/python manage.py check --database default` | Validate Django and database-specific configuration. |
| `.venv/bin/python manage.py test core users --verbosity 2` | Run all API, serializer, profile, admin and health tests. |
| `.venv/bin/python manage.py shell -c` | Check OPTIONS and required fields with CSRF checks enabled. |
| `.venv/bin/python manage.py shell` | Run a separate temporary loopback HTTP server and inspect Admin search results in an isolated test database. |

To repeat only the new API tests, replace `core users` with `users.tests.RegisterAPITests` in the guarded command.

#### 11. Testing Results

Both Django system checks found zero issues. The full run passed **38 of 38** tests in 0.530 seconds. All 11 new API tests used CSRF checks. They covered anonymous registration, hashing, exact safe output, profile defaults, invalid credentials, invalid and duplicate email, case variations, password mismatch and strength, missing fields, unauthorized privilege input, unsupported methods, CSRF and throttling. All 27 existing tests passed.

A separate local HTTP client received 200 on OPTIONS, 403 without the CSRF header, 201 on valid POST, then 400 on duplicate and weak-password requests. Django's test client found one matching account and one linked profile in the two Admin searches. The temporary server stopped and Django removed the test databases. Postman and a manual Admin browser session were not run.

#### 12. Security Considerations

- Anonymous access still requires the CSRF cookie and token. Ignore any stale Authorization header. Keep passwords, cookies and CSRF values out of logs and shared requests.
- The serializer limits writable fields, hashes the password through Django and omits both secrets from output. A new account remains unverified.
- The specific duplicate error reveals that an address is registered. Review public disclosure and error format before rollout.
- DRF currently uses the local in-memory cache. Counters are per process and reset on restart. Review the shared limiter, trusted proxy configuration, secure cookies and the planned CSRF bootstrap before production.

#### 13. Interview Revision Notes

**Why choose CreateAPIView?** It already handles one creation operation, validates input and returns 201 without exposing list or update endpoints.

**What does as_view() return?** A callable for Django's URL resolver that creates a fresh view instance for each request.

**Why use both AllowAny and an empty authentication list?** Permissions allow visitors. Skipping authentication prevents an invalid credential from failing earlier in the request.

**Why do I need a CSRF token if I am anonymous?** The application checks that a write carries the expected cookie and token. No account is required to obtain them.

**Does is_valid() save anything?** It checks the data and may query the database. The default `perform_create()` calls `save()` to insert the records.

**Why can two valid requests produce only one account?** PostgreSQL enforces a unique username. The serializer handles that conflict after rollback.

#### 14. Current Status and Next Step

Module 2 Step 2 is complete. Step 3 adds email login and token issuance for verified accounts. The registration response and verification status at signup remain unchanged.

### Step 3 — Login API and Simple JWT

#### 1. Objective

Send an email and password to `POST /api/auth/login/`. A verified learner with valid credentials receives an account summary and two signed JSON Web Tokens (JWTs). At Step 3 an unverified account could not log in immediately. The current local backend allows login while verification is deferred.

#### 2. Why Is This Required?

The [identity decision in ADR-13](docs/architecture/ARCHITECTURAL_DECISIONS.md#adr-13-email-login-and-simple-jwt) selects Simple JWT for API authentication. The learner supplies the password at login. Future protected requests can present a short-lived access token instead of sending that password repeatedly. Django Admin continues to use sessions.

#### 3. Prerequisite Concepts

**Authentication** establishes which account is making a request. **Authorization** decides what that account may do. For example, authenticating a learner does not give them permission to open another learner's workspace.

A JWT is a compact string with a header, payload and signature. The header identifies the signing method. The payload contains claims such as the user ID, token type and expiration time. The signature lets the server check that the signed data is intact. Anyone holding the token can read its claims. Keep private data out of the payload and treat the whole token as a secret.

| Credential | Lifetime in this step | Use |
|---|---|---|
| Access token | 15 minutes | Identify the account on future protected API requests. |
| Refresh token | 7 days | Step 3 issues it. Step 4 adds renewal and logout. |
| CSRF token | Rotated on successful login | Pair a browser write with the CSRF cookie. It does not identify the learner. |

The project documents did not specify JWT lifetimes. These are the proposed backend-test values. The ten-attempt login limit has a separate 15-minute window.

#### 4. Files Created or Modified

| Existing file | Change |
|---|---|
| [requirements.txt](backend/requirements.txt) | Pin `djangorestframework-simplejwt==5.5.1` and its dependency `PyJWT==2.15.1`. |
| [backend/settings.py](backend/backend/settings.py#L116) | Enable JWT authentication for DRF, set token lifetimes and configure the login rate. |
| [users/serializers.py](backend/users/serializers.py#L134) | Map email to username, guard issuance and add the account summary. |
| [users/views.py](backend/users/views.py#L48) | Apply the login rate limit, CSRF checks and token response handling. |
| [users/urls.py](backend/users/urls.py) | Register the new login path alongside registration. |
| [users/tests.py](backend/users/tests.py#L448) | Add 13 API tests covering the full login flow and token checks. |
| [Personal guide](PERSONAL_DOCUMENTATION.md) and [progress log](docs/DEVELOPMENT_PROGRESS.md) | Record implementation, configuration choices, verification and remaining decisions. |

The project already includes `users.urls` under `api/auth/`. Its root URL configuration needed no change.

#### 5. Implementation Explanation

**Settings.** Python's `timedelta` describes a duration. The following values are in the existing project settings.

```python
from datetime import timedelta

REST_FRAMEWORK = {
    # API views can identify an account from an Authorization: Bearer header.
    # Public views opt out. Django Admin continues to use its session cookie.
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ],
    'NUM_PROXIES': 0,
    'DEFAULT_THROTTLE_RATES': {
        'register': '5/min',
        # LoginThrottle reads the length of this window in minutes.
        'login': '10/15min',
    },
}

# Keep the backend test lifetimes and Simple JWT's default rotation settings.
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=15),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
}
```

- `DEFAULT_AUTHENTICATION_CLASSES` selects Simple JWT's [JWTAuthentication](https://django-rest-framework-simplejwt.readthedocs.io/en/stable/getting_started.html#project-configuration). It reads a bearer access token, checks it and retrieves the account. A protected view must still require appropriate permissions. The public health, registration and login views explicitly skip incoming credentials.
- `NUM_PROXIES = 0` keeps the current direct-client IP policy. Registration retains its five attempts per minute. Login uses a separate counter. DRF's [standard rate syntax](https://www.django-rest-framework.org/api-guide/throttling/#setting-the-throttling-policy) uses a single time unit. The small `LoginThrottle` below converts the configured 15 minutes to 900 seconds and leaves counting to DRF.
- `ACCESS_TOKEN_LIFETIME` and `REFRESH_TOKEN_LIFETIME` set the two expiry times. The library handles signing. This local implementation uses Simple JWT's default signing key from Django's private settings. Before production, configure an [independent signing key](https://django-rest-framework-simplejwt.readthedocs.io/en/stable/settings.html#signing-key) so it can be replaced independently.

**Login serializer.** The new imports are DRF's `AuthenticationFailed` and `PermissionDenied`, plus Simple JWT's `TokenObtainPairSerializer`. Existing imports supply the Django User, validators and DRF serializer fields.

```python
class LoginSerializer(TokenObtainPairSerializer):
    # DRF passes the validated email to Simple JWT as Django's username.
    email = serializers.CharField(source='username', write_only=True)

    # Use the same error for unknown addresses, bad passwords and inactive accounts.
    default_error_messages = {'no_active_account': 'Invalid email or password.'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Simple JWT adds a username input. The client only needs email and password.
        self.fields.pop('username')
        # The built-in password field is write-only. Preserve spaces as signup does.
        self.fields['password'].trim_whitespace = False

    def validate_email(self, value):
        # Apply the same normalization and username restrictions as registration.
        email = User.normalize_username(value.strip()).lower()
        validators.validate_email(email)
        User._meta.get_field('username').run_validators(email)
        return email

    @classmethod
    def get_token(cls, user):
        # Simple JWT calls this after Django authenticates the active account.
        # Manual accounts may have inconsistent addresses or no profile.
        if user.username != user.email or not hasattr(user, 'profile'):
            raise AuthenticationFailed(cls.default_error_messages['no_active_account'])

        # Check verification before asking Simple JWT to issue either token.
        if not user.profile.is_email_verified:
            raise PermissionDenied('Email verification is required.')
        return super().get_token(user)

    def validate(self, attrs):
        # Let Simple JWT call Django's authenticate() and build the token pair.
        data = super().validate(attrs)

        # Include only the account summary promised by the login contract.
        data['user'] = {
            'id': self.user.id,
            'email': self.user.email,
            'role': self.user.profile.role,
            'plan_tier': self.user.profile.plan_tier,
            'is_email_verified': self.user.profile.is_email_verified,
        }
        return data
```

1. The parent serializer adds a username and a write-only password field. `__init__()` removes the separate username input. Preserving spaces makes the password match what registration saved.
2. `validate_email()` trims the address, applies Django's Unicode normalization and lowercases it. The email and username validators check format, allowed characters and the 150-character username limit. `source='username'` puts the result under the key Simple JWT needs.
3. `super().validate(attrs)` calls Simple JWT's standard validation. It calls Django's `authenticate()` with username and password. The built-in backend finds the username and calls `check_password()`. Django uses the stored hash settings and salt to verify the submitted password. The original password is never retrieved. This checkout uses Argon2id for newly stored passwords.
4. Unknown email, wrong password and inactive accounts receive the same 401 response. This avoids disclosing which of those checks failed.
5. After authentication, Simple JWT calls the class method `get_token()`. The account must have matching username and email and a profile. A missing profile or address mismatch receives the generic 401. A correct password with an unverified profile receives 403. Only then does `super().get_token(user)` run. Simple JWT makes the refresh token and its access token. No custom token algorithm is involved.
6. The serializer adds the five public account fields from the [login contract](docs/architecture/API_CONTRACT.md#post-apiv1authlogin). The token view returns validated data. The code deliberately constructs the summary without copying request values.

**Login throttle and view.** These imports and classes are the login portion of `users/views.py`.

```python
from django.middleware.csrf import get_token, rotate_token
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from rest_framework.permissions import AllowAny
from rest_framework.throttling import AnonRateThrottle
from rest_framework_simplejwt.views import TokenObtainPairView

from .serializers import LoginSerializer


class LoginThrottle(AnonRateThrottle):
    # Keep login attempts separate from the registration counter for this IP.
    scope = 'login'

    def parse_rate(self, rate):
        # DRF's default parser only accepts one time unit. Convert 15min to seconds.
        attempts, window = rate.split('/')
        minutes = int(window.removesuffix('min'))
        return int(attempts), minutes * 60


class LoginView(TokenObtainPairView):
    # Visitors can log in even if they send an expired bearer token.
    authentication_classes = []
    permission_classes = [AllowAny]
    serializer_class = LoginSerializer

    def get_throttles(self):
        # Fetching a CSRF token should not use a login attempt.
        if self.request.method == 'POST':
            return [LoginThrottle()]
        return []

    def options(self, request, *args, **kwargs):
        # Use the same anonymous CSRF exchange as registration.
        response = super().options(request, *args, **kwargs)
        response['X-CSRFToken'] = get_token(request)
        return response

    @method_decorator(csrf_protect)
    def post(self, request, *args, **kwargs):
        # Simple JWT handles credentials and tokens. Only a successful login
        # reaches the next line, where we replace the previous CSRF secret.
        response = super().post(request, *args, **kwargs)
        rotate_token(request)
        response['X-CSRFToken'] = get_token(request)
        response['Cache-Control'] = 'no-store'
        return response
```

`TokenObtainPairView` is a generic DRF view for issuing JWTs. Empty authentication classes let a caller present credentials even if an old bearer header is present. `AllowAny` allows anonymous visitors to try. `OPTIONS` gets CSRF data without spending an attempt. The decorator on `post()` applies Django's CSRF check before credential validation.

The inherited POST method builds the serializer, calls `is_valid(raise_exception=True)` and returns its validated result. Unlike registration, this view has no account to create and never calls `serializer.save()`. After success we [rotate the CSRF secret](https://docs.djangoproject.com/en/5.2/ref/csrf/#how-it-works), give the client a matching header and set `Cache-Control: no-store` so caches should not retain the token response.

**Account routes at Step 3.** Each `as_view()` turns a class into a callable for Django's URL resolver.

```python
from django.urls import path

from .views import LoginView, RegisterView


urlpatterns = [
    # as_view() gives Django a callable that handles each registration request.
    path('register/', RegisterView.as_view(), name='register'),
    # The project includes these account routes under /api/auth/.
    path('login/', LoginView.as_view(), name='login'),
]
```

#### 6. Internal Working

```mermaid
flowchart TD
    Start["OPTIONS gets CSRF cookie and header"] --> Post["POST email and password"]
    Post --> Rate{"Attempt allowed?"}
    Rate -->|No| Limit["429 with Retry-After"]
    Rate -->|Yes| Check{"Valid CSRF cookie and header?"}
    Check -->|No| Block["403 CSRF failure"]
    Check -->|Yes| Fields{"Valid email and required fields?"}
    Fields -->|No| Invalid["400 field errors"]
    Fields -->|Yes| Auth["Django authenticates the normalized username"]
    Auth --> Identity{"Active account, correct password, matching fields and profile?"}
    Identity -->|No| Deny["401 generic error"]
    Identity -->|Yes| Verified{"Email verified?"}
    Verified -->|No| Pending["403 verification required"]
    Verified -->|Yes| Pair["Simple JWT issues refresh and access tokens"]
    Pair --> Result["Rotate CSRF and return 200 with tokens and user"]
```

For a protected request, DRF reads the Authorization header and verifies the access token before permissions run. The built-in authenticator checks the active User. The [profile API](#step-5--user-profile-api) also checks current verification and uses the authenticated account as the owner.

#### 7. Database Impact

Login reads `auth_user` and its one-to-one `users_userprofile` record. Step 3 needed no token tables. Since [Step 4](#step-4--token-refresh-and-logout-api), Simple JWT records each new refresh token in PostgreSQL. Login creates no new account, profile or Django session. Simple JWT's default `UPDATE_LAST_LOGIN` remains false. Django can upgrade an outdated password hash during a successful password check.

**Local troubleshooting.** A read-only audit found existing accounts with different username and email values and a missing profile. These records were left unchanged. An Admin account may still sign in to Django Admin while failing product login. Use a fresh disposable registration for the exercise below.

#### 8. API Details

| Property | Behavior |
|---|---|
| URL and method | `POST http://127.0.0.1:8000/api/auth/login/` |
| View and serializer | `LoginView(TokenObtainPairView)` and `LoginSerializer(TokenObtainPairSerializer)` |
| Authentication and permission | Public, `AllowAny`, no bearer token required. Use the CSRF cookie and matching header. |
| Request body | JSON with required `email` and `password` fields. |
| 200 | Account summary, access and refresh tokens. The response includes a fresh CSRF cookie and header. |
| 400 | Missing or malformed input. DRF lists each field error. |
| 401 | Wrong password, unknown account, inactive account, missing profile or conflicting addresses. |
| 403 | Email verification required after valid credentials, or a separate CSRF failure before authentication. |
| 405 | Unsupported method such as GET. OPTIONS supplies metadata and a CSRF token. |
| 429 | Login limit exceeded. Wait the number of seconds in `Retry-After`. |

The [planned contract](docs/architecture/API_CONTRACT.md#post-apiv1authlogin) uses `/api/v1/auth/login` and shows account data with transport pending. This backend-test route uses the existing unversioned prefix and trailing slash. It retains the user summary and adds the requested tokens in JSON. Errors follow existing DRF field and detail responses. The full planned business error envelope is not implemented.

#### 9. Postman Testing

**Start Django.** From the repository root, with the local PostgreSQL instance running, use the following commands.

```bash
cd backend
source .venv/bin/activate
python manage.py runserver 127.0.0.1:8000 --noreload
```

**Prepare each POST.** Use **No Auth** and enable Postman's cookie jar. Select **OPTIONS** on the same URL as the upcoming POST. Leave the body empty, set `Accept: application/json` and send. Expect 200. Copy the response's `X-CSRFToken` value privately. Keep the matching `csrftoken` cookie. Switch to POST, select **Body → raw → JSON** and set the following headers.

| Header | Value |
|---|---|
| `Content-Type` | `application/json` |
| `Accept` | `application/json` |
| `X-CSRFToken` | Value from the most recent OPTIONS or successful login response |

**A. Register a test account.** Use `http://127.0.0.1:8000/api/auth/register/`. Choose an unused address and a strong disposable password. Set the local variable or replace the placeholders before sending. Do not save secrets in shared collections.

```json
{
  "first_name": "Alex",
  "last_name": "Rivera",
  "email": "Alex+Login@Example.com",
  "password": "{{test_password}}",
  "confirm_password": "{{test_password}}"
}
```

Expect 201 with `{"first_name":"Alex","last_name":"Rivera","email":"alex+login@example.com"}`. Registration leaves email verification false.

**B. Try login before verification.** Use `http://127.0.0.1:8000/api/auth/login/`. Repeat the OPTIONS and POST setup on this URL.

```json
{
  "email": "Alex+Login@Example.com",
  "password": "{{test_password}}"
}
```

Today a valid fresh signup can log in with 200 and `is_email_verified: false`. Skip C and use the response as in D. The original Step 3 result was 403 with `{"detail":"Email verification is required."}`. A Django HTML 403 suggests a CSRF problem. Repeat OPTIONS and check the cookie and hostname.

**C. Historical simulation for a disposable local account.** Sign in to [Admin user profiles](http://127.0.0.1:8000/admin/users/userprofile/) as an authorized administrator. Search the new address, open its profile, check **Is email verified** and save. This is a local test setup. It does not prove mailbox ownership. Never use this shortcut to approve a real user's email.

**D. Repeat login.** For an already verified test account you can start here. Obtain a fresh CSRF header with OPTIONS and send the login JSON above with the same password. Expect **200 OK**. The ID varies. The token values below are placeholders.

```json
{
  "refresh": "<refresh-token>",
  "access": "<access-token>",
  "user": {
    "id": 1,
    "email": "alex+login@example.com",
    "role": "learner",
    "plan_tier": "free_beta",
    "is_email_verified": true
  }
}
```

**E. Try errors.** Successful login changes the CSRF cookie. Copy its new `X-CSRFToken` response header or repeat OPTIONS before the next POST. Keep the login URL, No Auth, cookie and JSON headers. Use an unused valid address for the unknown-email case.

| Case | JSON request body | Expected response |
|---|---|---|
| Wrong password | `{"email":"alex+login@example.com","password":"{{wrong_password}}"}` | 401 `{"detail":"Invalid email or password."}` |
| Unknown email | `{"email":"unused@example.com","password":"{{test_password}}"}` | 401 `{"detail":"Invalid email or password."}` |
| Invalid email | `{"email":"invalid","password":"{{test_password}}"}` | 400 `{"email":["Enter a valid email address."]}` |
| Missing email | `{"password":"{{test_password}}"}` | 400 `{"email":["This field is required."]}` |
| Missing password | `{"email":"alex+login@example.com"}` | 400 `{"password":["This field is required."]}` |
| Both missing | `{}` | 400 `{"email":["This field is required."],"password":["This field is required."]}` |

**F. Use the access token.** For the [profile API](#step-5-postman) choose **Authorization → Bearer Token** and enter only the access value. Postman sends `Authorization: Bearer <access-token>`. Keep the refresh token out of this header. Registration, login and health deliberately ignore bearer tokens.

#### 10. Commands Executed

Commands used the existing environment from the outer backend directory. The full suite and HTTP probe followed the [guarded test setup](docs/DEVELOPMENT_PROGRESS.md#step-4-command-log).

| Command | Purpose |
|---|---|
| `.venv/bin/python -m pip --disable-pip-version-check --no-cache-dir install --retries 1 djangorestframework-simplejwt` | Install Simple JWT and its required PyJWT package. |
| `.venv/bin/python -m pip --no-cache-dir freeze`, `pip check` and `pip install --no-index -r requirements.txt` via the same interpreter | Inspect installed versions and verify all pins offline. |
| `.venv/bin/python manage.py check` and `.venv/bin/python manage.py check --database default` | Check Django configuration and database-specific rules. |
| `.venv/bin/python manage.py test core users --verbosity 2` | Run the full regression suite on a disposable PostgreSQL database. |
| `.venv/bin/python manage.py shell` and `shell -c` | Inspect field mappings and account consistency, then exercise HTTP on an isolated server. |

#### 11. Testing Results

**Step 3 verification.** All 51 tests passed in 1.135 seconds. The 13 new login tests cover token type and lifetime, safe output, bearer authentication, mixed-case and Unicode email, stale headers, credential failures, missing fields, inactive and inconsistent accounts, missing and unverified profiles, CSRF rotation and throttling. The previous 38 tests passed. Both Django checks found zero issues and pip reported no broken requirements.

A separate Python client exercised real local HTTP using a temporary server and database. Registration returned 201. The first login returned 403. After a test-only profile change, login returned 200 with a valid token pair. A wrong password and unknown email each returned the same 401. Invalid email and missing credentials returned 400. No tokens were printed. Both disposable databases were removed. Postman and the manual Admin steps were not run in this check.

#### 12. Security Considerations

- Send tokens and passwords only over HTTPS outside local development. Keep secrets out of logs, URLs, documentation and shared collections. The access and refresh values in the JSON response are for backend testing.
- [ADR-13](docs/architecture/ARCHITECTURAL_DECISIONS.md#adr-13-email-login-and-simple-jwt) supersedes the original session choice for API login. Django Admin sessions and existing CSRF safeguards remain. Production browser delivery and storage are undecided. No JWT cookies or browser storage were added. Preserve secure, host-only HttpOnly cookie protections if cookies are selected.
- The ten-attempt window uses the current per-process cache. A shared production limit and trusted proxy settings still need review. The local limit alone cannot coordinate several servers.
- Step 3 issued refresh tokens without a renewal route. Step 4 supports renewal and revocation at logout with rotation off. Reset invalidation and the rollout policy for existing access tokens remain open.
- The documented Simple JWT 5.5.1 [support matrix](https://django-rest-framework-simplejwt.readthedocs.io/en/stable/getting_started.html#requirements) does not list this checkout's Django 5.2 and DRF 3.18 combination. Local checks passed. Keep compatibility under review on upgrades.

#### 13. Interview Revision Notes

**Why does a login request contain no username?** DRF maps the normalized email to Django's username field.

**Who verifies the password?** Django's authentication backend calls the account's password checker. The serializer delegates this work through Simple JWT.

**Why check verification in get_token()?** This hook runs after credential checks and before token creation. An unverified account receives no token.

**Why return identical errors for two credential failures?** An observer cannot tell from the response body whether an email exists.

**Why two token types?** A short-lived access token authenticates resource requests. A longer-lived refresh token is intended for renewal under a separate policy.

**Does a valid JWT grant every permission?** No. Each protected view still needs access checks and resource ownership rules.

**How do CSRF and JWT differ?** CSRF checks the cookie and submitted value on a browser write. JWT authentication identifies the account presenting the signed access token.

#### 14. Current Status and Next Step

Step 3 completed login for local backend testing. Step 4 adds token refresh and logout. Production browser delivery, email verification, password reset, profile APIs and frontend work remain separate.

### Step 4 — Token refresh and logout API

#### 1. Objective

Renew access at `POST /api/auth/token/refresh/` and revoke one refresh token at `POST /api/auth/logout/`. Keep the registration and login URLs, credential checks, JSON responses and CSRF exchange from Steps 2 and 3.

**What logout guarantees.** Once logout succeeds, that refresh token cannot obtain another access token. An access token already issued can still authenticate until its own expiry, subject to account and permission checks. The client should discard both tokens on logout.

#### 2. Why Is This Required?

Imagine Alex logs in at 09:00. The access token expires at 09:15. At 09:16 the client can still send the seven-day refresh token to get a new access token without asking for the password again. The new access token expires around 09:31. Renewing access leaves the original refresh expiry unchanged.

If Alex logs out at 09:20, a later renewal using that refresh token fails. A copy of the 09:16 access token could still work for about eleven minutes. Logging out again cannot shorten that window.

Django Admin uses a server-side session. Django can end it by clearing the session record and cookie. A signed JWT carries its own expiry. Deleting a client's copy leaves any other copy usable. Simple JWT's [blacklist app](https://django-rest-framework-simplejwt.readthedocs.io/en/stable/blacklist_app.html) lets the server remember which refresh credentials it has revoked.

#### 3. Prerequisite Concepts

| Term | What to look for |
|---|---|
| Access token | A short-lived credential sent as `Authorization: Bearer <access>`. DRF's `JWTAuthentication` validates it and loads the account. |
| Refresh token | A longer-lived secret sent in the JSON field `refresh`. Possession can renew access, so protect it as carefully as the password. |
| Claims | Signed values inside the JWT. `user_id` identifies the account, `token_type` identifies the purpose, `iat` is issue time, `exp` is expiry and `jti` identifies this particular token. |
| Expiry and revocation | Expiry happens when time runs out. Revocation lets the server reject a token earlier. PostgreSQL can still contain an expired row. |
| CSRF | Django compares the submitted header with the secret in the cookie and checks the request origin when present. Login changes the secret. See [Django's explanation](https://docs.djangoproject.com/en/5.2/ref/csrf/#how-it-works). |
| Serializer and view | A serializer checks input. A view coordinates authentication, permissions and the response. Simple JWT's token views already know how to turn token errors into HTTP 401 responses. |
| Inheritance | A subclass keeps its parent's behavior unless it overrides a method. `super()` calls the inherited implementation. This lets Simple JWT retain control of signing and revocation. |

#### 4. Files Created or Modified

All changes are in existing files. The migrations and token models already ship with Simple JWT.

| File | Responsibility |
|---|---|
| [backend/backend/settings.py](backend/backend/settings.py#L49) | Enable the blacklist app. Keep the existing lifetimes and rotation settings. |
| [backend/users/serializers.py](backend/users/serializers.py#L178) | Recheck the account and compare the refresh owner with the authenticated user before logout. |
| [backend/users/views.py](backend/users/views.py#L88) | Apply CSRF, prevent caching of renewed access, require authentication at logout and return 204. |
| [backend/users/urls.py](backend/users/urls.py) | Add two POST routes to the existing account prefix. |
| [backend/users/tests.py](backend/users/tests.py#L611) | Exercise both routes, current account state, ownership and database effects in 18 tests. |
| [README.md](README.md) and [backend/README.md](backend/README.md) | Point to the working flow and explain the database prerequisite for login. |
| [API contract](docs/architecture/API_CONTRACT.md#local-authentication-in-module-2) | Separate today's local behavior from the planned versioned API. |
| [Personal guide](PERSONAL_DOCUMENTATION.md) and [progress log](docs/DEVELOPMENT_PROGRESS.md) | Record the lesson, approvals, migration evidence and verification. |

#### 5. Implementation Explanation

##### Existing JWT configuration and the blacklist app

[Step 3](#step-3--login-api-and-simple-jwt) explains `LoginSerializer` and `LoginView`. The serializer still maps a normalized email to Django's username, delegates authentication to Simple JWT and checks the account and profile before issuance. The view still rotates the CSRF secret on success and returns `user`, `access` and `refresh` in JSON with `Cache-Control: no-store`. DRF's default remains `rest_framework_simplejwt.authentication.JWTAuthentication`. Django Admin still uses sessions.

These are the two settings blocks as they stood at Step 4. [Module 3](#step-1--track-model) adds the labs app. `timedelta` is imported from Python's `datetime` module. Enabling the app lets the existing login code record newly issued refresh tokens automatically.

```python
from datetime import timedelta

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    # Record issued refresh tokens so logout can revoke one before it expires.
    'rest_framework_simplejwt.token_blacklist',
    'core.apps.CoreConfig',
    'users.apps.UsersConfig',
]

# Keep the backend test lifetimes and Simple JWT's default rotation settings.
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=15),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
}
```

**Approved rotation policy for this step.** Both [Simple JWT rotation settings](https://django-rest-framework-simplejwt.readthedocs.io/en/stable/settings.html#rotate-refresh-tokens) stay at their existing `False` defaults. They are absent from the dictionary. The owner explicitly chose reuse until logout or the seven-day expiry. Installing the blacklist app allows explicit logout even with both switches off.

| `ROTATE_REFRESH_TOKENS` | `BLACKLIST_AFTER_ROTATION` | Effect of one successful renewal |
|---|---|---|
| False | False | **Current.** Return a fresh access token. Reuse the original refresh token with its original expiry. |
| True | False | Also return a replacement refresh token with a fresh lifetime. Older copies can still renew access until revoked or expired. |
| True | True | With the blacklist app installed, issue a replacement and revoke the submitted refresh token. The client must keep the replacement. A later attempt with a copied old token fails. |

`BLACKLIST_AFTER_ROTATION` only takes effect during rotation. Turning it on alone would leave the first row's behavior unchanged. With rotation and blacklisting together, a lost response could leave the client holding a revoked token. The current policy avoids replacement handling but leaves a copied refresh token usable for longer. CSRF rotation at login is independent of JWT rotation.

##### Why the serializers add checks

The standard refresh serializer checks a token and the account's active status. It has no knowledge of DevLaunch's profile, verification flag or email convention. The standard blacklist serializer can revoke a supplied token without comparing owners. These are the complete additions in `users/serializers.py` with the relevant imports.

```python
from django.contrib.auth.models import User
from rest_framework import serializers
from rest_framework.exceptions import AuthenticationFailed, PermissionDenied
from rest_framework_simplejwt.serializers import (
    TokenBlacklistSerializer,
    TokenObtainPairSerializer,
    TokenRefreshSerializer,
)


def validate_token_account(user):
    # The account or its verification may have changed since login.
    if not user.is_active or user.username != user.email or not hasattr(user, 'profile'):
        raise AuthenticationFailed('No active account found for the given token.')
    if not user.profile.is_email_verified:
        raise PermissionDenied('Email verification is required.')


class RefreshSerializer(TokenRefreshSerializer):
    # The submitted secret is input only. Simple JWT builds the response.
    refresh = serializers.CharField(write_only=True)

    def validate(self, attrs):
        # Verify the refresh token before trusting the account ID inside it.
        refresh = self.token_class(attrs['refresh'])
        try:
            user = User.objects.select_related('profile').get(pk=refresh.get('user_id'))
            validate_token_account(user)
            # Simple JWT handles access token creation and any configured rotation.
            return super().validate(attrs)
        except User.DoesNotExist as error:
            # The account can disappear before either lookup, including Simple JWT's.
            raise AuthenticationFailed(self.error_messages['no_active_account']) from error


class LogoutSerializer(TokenBlacklistSerializer):
    def validate_refresh(self, value):
        # DRF has authenticated the access token. Check the signed refresh token
        # belongs to that same account before the parent serializer revokes it.
        user = self.context['request'].user
        validate_token_account(user)
        refresh = self.token_class(value)
        if refresh.get('user_id') != str(user.pk):
            raise PermissionDenied('This refresh token belongs to another account.')
        return value
```

1. `self.token_class` is Simple JWT's `RefreshToken`. Passing an existing string asks the library to verify its signature, expiry, type and blacklist status before we trust any claims. The client cannot choose the owner by adding a separate `user_id` to the JSON.
2. `select_related('profile')` loads the account and its one-to-one profile in one query. A missing profile or mismatched addresses fail with 401. An unverified profile fails with 403. Simple JWT 5.5.1 looks up the account again during refresh. Catching `User.DoesNotExist` also handles deletion between the lookups and avoids a server error.
3. `super().validate(attrs)` lets `TokenRefreshSerializer` perform its standard checks and issue the new access token. `write_only=True` keeps the submitted secret out of normal field output. Simple JWT's view returns the result of validation, which here contains only `access`.
4. For logout, `self.context['request'].user` comes from DRF authentication. The library puts the user ID in its tokens as text, so `str(user.pk)` makes the comparison consistent. A valid refresh token belonging to somebody else stops here with 403.
5. DRF runs `validate_refresh()` before the inherited `TokenBlacklistSerializer.validate()`. Returning the original value lets the parent validate it and call `blacklist()`. Both serializers therefore check a valid token twice. The extra checks let us enforce account rules before either operation while retaining Simple JWT's normal handling. There is no custom token creation or revocation algorithm.

##### Why the views extend Simple JWT

A JWT exchange has no ordinary CRUD resource to save. Simple JWT already provides DRF generic views for both operations, including token error handling. Directly exposing them would miss the project's CSRF safeguards. Bare `TokenBlacklistView` also skips bearer authentication and returns `200 {}`. The [planned logout contract](docs/architecture/API_CONTRACT.md#post-apiv1authlogout) requires a logged-in caller, CSRF and an empty 204. These are the new classes and relevant imports in `users/views.py`.

```python
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.views import TokenBlacklistView, TokenObtainPairView, TokenRefreshView

from .serializers import LoginSerializer, LogoutSerializer, RefreshSerializer, RegisterSerializer


class RefreshView(TokenRefreshView):
    # The refresh token proves identity even when the access token has expired.
    authentication_classes = []
    permission_classes = [AllowAny]
    serializer_class = RefreshSerializer

    @method_decorator(csrf_protect)
    def post(self, request, *args, **kwargs):
        # Check the same CSRF cookie and header as login. Keep tokens out of caches.
        response = super().post(request, *args, **kwargs)
        response['Cache-Control'] = 'no-store'
        return response


class LogoutView(TokenBlacklistView):
    # Simple JWT's token views skip authentication by default. Logout requires
    # a bearer access token so the serializer can check ownership before revocation.
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = LogoutSerializer

    @method_decorator(csrf_protect)
    def post(self, request, *args, **kwargs):
        # The parent raises an error for an invalid token. Only success returns 204.
        super().post(request, *args, **kwargs)
        return Response(status=status.HTTP_204_NO_CONTENT)
```

- `AllowAny` lets a client reach refresh after the access token expires. The empty authentication list ignores a stale bearer header. The serializer still needs a valid refresh token and a currently eligible user.
- `JWTAuthentication` sets `request.user` for logout. `IsAuthenticated` rejects an anonymous request. Django's `csrf_protect` runs on the POST method, so a request without bearer authentication can fail before CSRF is checked.
- Both parent POST methods build the serializer and run `is_valid(raise_exception=True)`. Simple JWT converts a `TokenError` into a 401 with code `token_not_valid`. Only successful logout reaches the empty `Response`. The token views have no separate `serializer.save()` call.

##### Complete account routes at Step 4

[Project routing](backend/backend/urls.py) already includes `users.urls` under `api/auth/`. Each `path()` matches the remaining segment. `as_view()` supplies the callable that dispatches the request to the class.

```python
from django.urls import path

from .views import LoginView, LogoutView, RefreshView, RegisterView


urlpatterns = [
    # as_view() gives Django a callable that handles each registration request.
    path('register/', RegisterView.as_view(), name='register'),
    # The project includes these account routes under /api/auth/.
    path('login/', LoginView.as_view(), name='login'),
    # Refresh can renew expired access. Logout requires the owner's live access token.
    path('token/refresh/', RefreshView.as_view(), name='token_refresh'),
    path('logout/', LogoutView.as_view(), name='logout'),
]
```

#### 6. Internal Working

Follow one successful login. The same refresh token is used for both renewal and logout.

```mermaid
sequenceDiagram
    participant C as Client
    participant V as DevLaunch views
    participant S as Serializers and Simple JWT
    participant D as PostgreSQL
    C->>V: Login with credentials and CSRF
    V->>S: Authenticate and check verified profile
    S->>D: Record outstanding refresh token
    V-->>C: 200 with both tokens and fresh CSRF
    C->>V: POST refresh with refresh token and CSRF
    V->>S: Validate the refresh token
    S->>D: Check blacklist and current account
    S-->>V: New access token
    V-->>C: 200 with access only
    C->>V: POST logout with bearer access, refresh and CSRF
    V->>S: Check account and compare owners
    S->>D: Link a blacklist entry to the outstanding token
    V-->>C: 204 with empty body
    C->>V: Attempt another refresh with the same token
    V->>S: Validate the refresh token
    S->>D: Find its identifier on the blacklist
    V-->>C: 401 token_not_valid
```

**Refresh.** The view checks CSRF. DRF checks for a nonempty `refresh` field. Simple JWT verifies the submitted token. DevLaunch checks the current owner and profile before allowing Simple JWT to issue access. The access token has its own `jti` and expiry. No new refresh row is needed.

**Logout.** Authentication checks the bearer token and retrieves the active user. Permission and CSRF checks run before validation. The serializer checks the account and matches the validated refresh owner. The library finds or creates the outstanding record by `jti` and records revocation. A subsequent request using that refresh token fails during token validation, before a second write. Another login by the same learner has a different `jti` and stays usable.

#### 7. Database Impact

The owner approved the twelve bundled migrations and temporary schema CREATE. The private development database went from **19 migrations and 11 tables** to **31 migrations and 13 tables**. No project migration was generated. Django's User and the DevLaunch profile schema stayed unchanged.

| Bundled migrations | What they do |
|---|---|
| `0001` | Create both models and the unique link from a blacklist row to an outstanding token. |
| `0002` through `0006` | Add a temporary text ID, copy old UUID IDs into it, enforce uniqueness, drop the old UUID column and rename the text field to `jti`. The new tables had no prior tokens to convert here. |
| `0007`, `0008` and `0010` | Allow a missing user or creation time and update the two primary keys to big integers. This installed package skips number `0009`. |
| `0011` through `0013` | Reconcile migration history, use `SET_NULL` for deleted users and update model display options. |

**Two models supplied by Simple JWT**

| PostgreSQL table | Fields and purpose |
|---|---|
| `token_blacklist_outstandingtoken` | `OutstandingToken` records a refresh token. It has a bigint primary key `id`, nullable integer `user_id`, unique `jti` of up to 255 characters, full token text in `token`, nullable `created_at` and required `expires_at`. Both timestamps include time zone information. |
| `token_blacklist_blacklistedtoken` | `BlacklistedToken` records a revocation. It has a bigint primary key `id`, a required unique bigint `token_id` pointing to the outstanding row, and `blacklisted_at` set on creation. |

**User to OutstandingToken.** A learner can log in several times, so one User can have many outstanding tokens. A `ForeignKey` stores the account's integer ID. Django uses `on_delete=SET_NULL` so an account deletion leaves the token record with a null owner. The refresh endpoint rejects a missing account. There is no explicit `related_name`. Use `user.outstandingtoken_set` in the reverse direction.

**OutstandingToken to BlacklistedToken.** A token can have zero or one revocation. A `OneToOneField` makes `token_id` unique, so two rows cannot revoke the same outstanding record. Django uses `on_delete=CASCADE` to remove the matching revocation when an outstanding record is deleted. There is no custom `related_name`. Reverse access is `outstanding.blacklistedtoken` when the row exists. Both foreign keys are deferred in PostgreSQL. Django applies the deletion behavior described here.

This read-only ORM exercise counts records without displaying credentials. It produces no output if the sample account does not exist. The last query uses the one-to-one relationship to check whether the first outstanding record has a revocation.

```python
from django.contrib.auth.models import User
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken

user = User.objects.filter(username='alex+step4@example.com').first()
if user is not None:
    print(user.outstandingtoken_set.count())
    outstanding = OutstandingToken.objects.filter(user=user).first()
    if outstanding is not None:
        print(BlacklistedToken.objects.filter(token=outstanding).exists())
```

An outstanding row alone does not prove a token is usable. A token may have expired or been blacklisted. The migrations do not backfill credentials issued before installation. A still-valid older token can be used, and logout can create its missing outstanding record before blacklisting it. Never delete a live revocation to tidy the database. For maintenance, Simple JWT recommends running `python manage.py flushexpiredtokens` daily to remove expired records. No cleanup job was scheduled or run here.

#### 8. API Details

The [local API](docs/architecture/API_CONTRACT.md#local-authentication-in-module-2) uses the existing `/api/auth/` prefix and trailing slash. The planned `/api/v1/auth/logout` has the same authentication, CSRF and success status requirements. The contract did not designate a versioned refresh path. No versioned alias or new browser storage policy was introduced.

| Detail | Refresh | Logout |
|---|---|---|
| Method and URL | `POST http://127.0.0.1:8000/api/auth/token/refresh/` | `POST http://127.0.0.1:8000/api/auth/logout/` |
| View | `RefreshView(TokenRefreshView)` | `LogoutView(TokenBlacklistView)` |
| Serializer | `RefreshSerializer(TokenRefreshSerializer)` | `LogoutSerializer(TokenBlacklistSerializer)` |
| Authentication and permission | No access header required. `AllowAny` plus valid refresh and current account checks. | `JWTAuthentication`, `IsAuthenticated` and a valid refresh token owned by that account. |
| CSRF | Cookie and matching header | Cookie and matching header |
| JSON body | `{"refresh":"<refresh-token>"}` | `{"refresh":"<refresh-token>"}` |
| Success | 200 `{"access":"<new-access-token>"}` with `Cache-Control: no-store` | 204 No Content. Empty body. |

Each error below assumes earlier checks passed. Registration and login still use the [Step 2](#step-2--registration-api) and [Step 3](#step-3--login-api-and-simple-jwt) responses.

| Request or condition | Status and response |
|---|---|
| Either route with `{}` | 400 `{"refresh":["This field is required."]}` |
| Either route with `{"refresh":""}` | 400 `{"refresh":["This field may not be blank."]}` |
| Malformed refresh | 401 `{"detail":"Token is invalid","code":"token_not_valid"}` |
| Expired refresh | 401 `{"detail":"Token is expired","code":"token_not_valid"}` |
| Access token passed in the refresh field | 401 `{"detail":"Token has wrong type","code":"token_not_valid"}` |
| Refresh after logout or a repeated logout with valid access | 401 `{"detail":"Token is blacklisted","code":"token_not_valid"}` |
| Missing bearer at logout | 401 `{"detail":"Authentication credentials were not provided."}` |
| Invalid or expired logout bearer | 401 with `detail`, `code: token_not_valid` and a `messages` list from `JWTAuthentication`. |
| Refresh for a deleted or inactive account, missing profile or conflicting identity | 401 `{"detail":"No active account found for the given token."}` |
| Unverified profile | 403 `{"detail":"Email verification is required."}` |
| Logout with another account's valid refresh | 403 `{"detail":"This refresh token belongs to another account."}`. No revocation. |
| CSRF check fails | 403 from Django. The response may be an HTML page. |
| Unsupported method after permission checks | 405. For GET the response is `{"detail":"Method \"GET\" not allowed."}`. |

<a id="step-4-postman"></a>

#### 9. Postman Testing

**Local setup.** Start the [private PostgreSQL instance](backend/README.md#run-this-checkout) if needed. From the repository root run the following commands. The migration check should exit successfully before testing login.

```bash
cd backend
source .venv/bin/activate
python manage.py migrate --check
python manage.py runserver 127.0.0.1:8000 --noreload
```

Use one private Postman session with the cookie jar enabled. Keep the hostname `127.0.0.1` throughout. Choose an unused disposable test address. Replace `{{test_password}}` with the same strong test password in both fields, or use a private local variable. The remaining placeholders also represent private local values. Avoid syncing secrets or saving response examples with real tokens.

**Request settings for every step**

| Request | Authorization, headers and body |
|---|---|
| OPTIONS | **No Auth**, `Accept: application/json`, **Body → none**. Expect 200 with DRF metadata, `X-CSRFToken` in the response headers and a `csrftoken` cookie in the jar. |
| All POSTs | **Body → raw → JSON**. Add `Accept: application/json`, `Content-Type: application/json` and `X-CSRFToken: {{csrf}}`. The jar supplies `Cookie: csrftoken=<cookie-value>`. Use the masked header from the latest OPTIONS on registration or login, or the fresh header after login. |
| Logout only | Select **Authorization → Bearer Token** and paste `{{access}}`. Postman builds `Authorization: Bearer {{access}}`. Use **No Auth** on the other requests. |

**1. Register a disposable learner.** Send `OPTIONS http://127.0.0.1:8000/api/auth/register/`. Copy the response's `X-CSRFToken` to `{{csrf}}`. Send `POST http://127.0.0.1:8000/api/auth/register/`.

```json
{
  "first_name": "Alex",
  "last_name": "Rivera",
  "email": "Alex+Step4@Example.com",
  "password": "{{test_password}}",
  "confirm_password": "{{test_password}}"
}
```

Expect **201 Created** with `{"first_name":"Alex","last_name":"Rivera","email":"alex+step4@example.com"}`. Manual signup persists in the database attached to the server. No email is sent.

**2. Log in.** Send `OPTIONS http://127.0.0.1:8000/api/auth/login/` and update `{{csrf}}`. Send `POST http://127.0.0.1:8000/api/auth/login/`.

```json
{"email":"alex+step4@example.com","password":"{{test_password}}"}
```

On the current checkout, continue to step 3 with the successful response. A new signup will show `is_email_verified: false`. **Historical Step 4 exercise.** A fresh signup previously received 403 with `{"detail":"Email verification is required."}`. For this disposable local test account only, an authorized administrator can open [Admin user profiles](http://127.0.0.1:8000/admin/users/userprofile/) in a separate browser, search for the address, set **Is email verified** and save. This simulates verification for testing. A real account still needs proof of mailbox ownership. Alternatively, use an already verified local test account. Repeat login OPTIONS and POST with the right credentials.

**3. Capture the token pair and the new CSRF header.** A successful login returns **200 OK**. The account ID will vary.

```json
{
  "refresh": "<refresh-token>",
  "access": "<access-token>",
  "user": {
    "id": 1,
    "email": "alex+step4@example.com",
    "role": "learner",
    "plan_tier": "free_beta",
    "is_email_verified": true
  }
}
```

Keep the two strings separately as `{{refresh}}` and `{{access}}` without quotation marks. **Replace `{{csrf}}` with the successful login response's `X-CSRFToken`.** The cookie jar now holds the rotated cookie. The pre-login header will fail.

**4. Renew access.** Send `POST http://127.0.0.1:8000/api/auth/token/refresh/` with No Auth and the shared POST headers.

```json
{"refresh":"{{refresh}}"}
```

Expect **200 OK** with `{"access":"<new-access-token>"}`. Replace `{{access}}` with the returned value. Keep `{{refresh}}` unchanged. You can repeat this request before logout and receive another access token.

**5. Log out.** Send `POST http://127.0.0.1:8000/api/auth/logout/` with the shared POST headers and `Authorization: Bearer {{access}}`.

```json
{"refresh":"{{refresh}}"}
```

Expect **204 No Content**. The response body should be empty. A normal client should discard both credentials now. Retain the disposable test values only for the next rejection check.

**6. Attempt reuse.** Select No Auth again. Send `POST http://127.0.0.1:8000/api/auth/token/refresh/` with the same CSRF pair and `{"refresh":"{{refresh}}"}`. Expect **401 Unauthorized**.

```json
{"detail":"Token is blacklisted","code":"token_not_valid"}
```

Repeating the logout request with a still-valid bearer gives the same 401. Remove the disposable token, password and CSRF values from Postman when finished. Stop the server with Ctrl+C.

**Troubleshooting.** A 404 often means the wrong prefix or a missing slash. For an HTML 403, repeat OPTIONS on login, check the cookie jar and update the CSRF header. For a 401 at logout, check the bearer token first. If access expired, refresh before logout while the refresh token is still valid. If refresh expired or was revoked, sign in again. A 429 at registration or login means wait for `Retry-After`. If login reports a missing blacklist table, check `showmigrations token_blacklist` on the database used by that server and review the migration plan. Never reset the database.

#### 10. Commands Executed

Commands ran from the outer `backend/` directory. The following is a record of this checkout. The development migration has already run. See the [migration log](docs/DEVELOPMENT_PROGRESS.md#step-4-blacklist-migrations) for the permission checks and the [test guard](docs/DEVELOPMENT_PROGRESS.md#step-4-command-log) for the required isolated database settings.

| Command | Purpose |
|---|---|
| `.venv/bin/python manage.py shell -c` | Inspect effective lifetimes, rotation flags, URL resolution and reverse ORM names without printing credentials. |
| `.venv/bin/python manage.py check` and `.venv/bin/python manage.py check --database default` | Check Django and PostgreSQL configuration. |
| `.venv/bin/python -m pip --disable-pip-version-check --no-cache-dir check` | Check existing package dependencies. |
| `.venv/bin/python manage.py showmigrations token_blacklist` | Compare the list of applied migrations before and after. |
| `.venv/bin/python manage.py migrate token_blacklist --plan` and `.venv/bin/python manage.py sqlmigrate token_blacklist 0001` | Review the operations and first migration's SQL alongside all twelve bundled migration files. |
| `.venv/bin/python manage.py migrate token_blacklist --noinput` | Apply only the approved app migrations with a temporary schema privilege. |
| `.venv/bin/python manage.py migrate --plan` and `.venv/bin/python manage.py migrate --check` | Confirm there are no remaining operations. |
| `pg_ctl` and read-only `psql` queries | Confirm the private cluster, table ownership, columns, constraints, row counts, privileges and test database cleanup. |
| `.venv/bin/python manage.py test users.tests.RefreshAndLogoutAPITests --verbosity 2` | Run just the new cases in a temporary database. |
| `.venv/bin/python manage.py test core users --verbosity 2` | Run the full regression suite in a fresh temporary database. |
| `.venv/bin/python manage.py shell` | Run an independent HTTP client against a temporary loopback server and isolated database. |
| `git diff --check` and `git status --short --branch` | Inspect whitespace and the scope of the edits. |

#### 11. Testing Results

**Fresh Step 4 checks on 31 December 2026.** Both Django checks found zero issues. The dependency check found no broken requirements. All twelve blacklist migrations were applied. PostgreSQL showed the two extra tables, six validated constraints and no remaining schema CREATE or database creation permission for the application role.

| Evidence | Result |
|---|---|
| Final focused suite | **18 of 18 passed.** Refresh returned a distinct 15-minute access token even with expired access in the header. Two exchanges accepted the same refresh token. Missing, malformed, expired and wrong-type inputs failed. |
| Logout and authorization | Verified empty 204, database linkage, rejection on replay and repeat, still-valid access after logout, independent logins, a pre-installation token without an outstanding row, wrong owner and missing, invalid, expired or wrong-type bearer. |
| Shared protection | Both routes enforced CSRF and rejected unsupported methods. Inactive or deleted users, mismatched identities and missing or unverified profiles were blocked. |
| Final regression suite | **69 of 69 passed in 2.436 seconds.** The 18 new tests and the previous 51 all passed. The previous tests include 13 login, 11 registration API, 13 registration serializer, 11 profile and account tests and three health tests. |
| Separate loopback HTTP requests | OPTIONS 200, signup 201, unverified login 403, verified login 200 after changing the disposable profile, refresh 200, anonymous logout 401, logout with renewed access 204, replay 401 and repeated logout 401. The test database had one outstanding and one matching blacklisted row. |

The [Step 3 run](#step-3--login-api-and-simple-jwt) originally reported 51 tests. Those tests ran again here. During Step 4 the first focused and full runs passed 17 and 68 tests. The final counts include an additional check for tokens issued before installation. Django removed the temporary databases. The loopback server stopped. Postman and manual browser Admin testing were not run. Rotation-enabled behavior was outside the approved configuration.

**Reading one test.** The test setup signs in a verified test account with CSRF enforcement. `post_refresh()` sends the stored refresh value. `logout()` also supplies the bearer. This method checks both the API error and the number of rows after repeating logout.

```python
def test_blacklisted_token_cannot_refresh_or_log_out_again(self):
    self.assertEqual(self.logout().status_code, status.HTTP_204_NO_CONTENT)
    for response in (self.post_refresh(), self.logout()):
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(response.json(), {
            'detail': 'Token is blacklisted', 'code': 'token_not_valid',
        })
    self.assertEqual(BlacklistedToken.objects.count(), 1)
```

#### 12. Security Considerations

- A leaked refresh token can renew access without an existing access token. CSRF protects browser requests. It does not establish token ownership. Use HTTPS outside local testing, keep tokens out of URLs, logs, screenshots and shared collections, and discard both values at logout.
- `OutstandingToken.token` stores the complete encoded secret. Treat database reads, backups and access to the bundled token Admin pages as sensitive. A JWT signature protects integrity. Its claims can still be read.
- The server revokes one refresh credential. Other logins stay usable. Requests that already passed validation may finish, and previously issued access tokens keep their own expiry. No custom access blacklist, session-wide revocation or socket shutdown was added.
- The current API returns JSON for backend testing. Browser token transport and storage remain open. No JWT cookie or frontend storage was added. Retain CSRF and exact-origin protections in any later browser design.
- Before rollout, review shared throttling, an independent signing key, credential invalidation on password reset, preview and socket revocation, and expired-token cleanup. The [Simple JWT 5.5.1 support list](https://django-rest-framework-simplejwt.readthedocs.io/en/stable/getting_started.html#requirements) omits the installed Django 5.2 and DRF 3.18 combination. The tests establish the behavior of this checkout.

#### 13. Interview Revision Notes

**Why have two tokens?** Access is short-lived and used on ordinary protected requests. Refresh allows renewal without asking the learner to send the password repeatedly.

**Why can refresh work with expired access?** The endpoint validates the refresh credential independently and looks up the current account.

**Why require both tokens for logout?** The bearer identifies the caller. The refresh token identifies which credential to revoke. Matching owners prevents one account from logging out another.

**Why can a validly signed token fail?** It may have expired, have the wrong type, appear on the blacklist or refer to an account that no longer qualifies.

**Why store two records instead of deleting the outstanding row?** The blacklist entry is the evidence of revocation. Absence from the outstanding list alone does not invalidate a signature.

**Does logout invalidate every JWT?** No. This logout revokes the submitted refresh token only. An issued access token can remain valid for the rest of its 15-minute lifetime.

**Does blacklisting need rotation?** No. Logout explicitly revokes a token. Automatic revocation after renewal only applies when both rotation options are enabled.

**Why does repeated logout give 401?** The second request supplies a token already rejected by Simple JWT. The database still has just one revocation record.

#### 14. Current Status and Next Step

Module 2 Step 4 completed refresh and logout for local backend testing. The owner approved both rotation options staying off and the twelve bundled migrations with temporary schema CREATE. Step 5 uses bearer access for the current user's profile. Email verification, password reset, frontend work and rollout decisions remain separate. No commit or push was made in Step 4.

### Step 5 — User Profile API

#### 1. Objective

Use `GET /api/auth/profile/` to read your own account and DevLaunch profile. Use `PATCH /api/auth/profile/` to change your first name, last name or both. You never need to look up or submit your user ID.

#### 2. Why Is This Required?

Suppose Alex signs in, then changes their last name to Chen. The client needs a way to save that change and see it after reloading. An old login response still shows the information from sign-in. GET returns the account's current data without asking for the password again.

Django keeps the names on `User`. DevLaunch keeps the role, plan and verification flag on `UserProfile`. One response can show both records while keeping the editable fields limited to the two names.

#### 3. Prerequisite Concepts

| Concept | How it works here |
|---|---|
| Authentication | Simple JWT checks the bearer access token and loads the active Django account. DRF exposes that account as `request.user`. |
| Permission | `IsAuthenticated` requires an authenticated caller. DevLaunch also checks that the account still has a verified profile. |
| Ownership | The view selects `request.user` as the only object it can retrieve or edit. |
| Nested serializer | One serializer displays a related record inside another serializer's response. Here the `profile` key holds a single object. |
| Read-only field | The field can appear in a response. DRF ignores it when building the dictionary of validated input. |
| Partial update | PATCH accepts just the fields being changed. Omitted names keep their stored values. |

#### 4. Files Created or Modified

Seven existing files changed in Step 5.

| File | Responsibility |
|---|---|
| [users/serializers.py](backend/users/serializers.py#L213) | Add `ProfileSerializer` for Django User. Reuse the unchanged `UserProfileSerializer` for the nested object. |
| [users/views.py](backend/users/views.py#L116) | Add `ProfileView` with bearer authentication, account checks and CSRF protection for PATCH. |
| [users/urls.py](backend/users/urls.py) | Map `profile/` alongside the four existing account routes. |
| [users/tests.py](backend/users/tests.py#L798) | Add 16 profile tests using isolated PostgreSQL. |
| [API contract](docs/architecture/API_CONTRACT.md#local-authentication-in-module-2) | Record the local route separately from the future versioned profile and current-user designs. |
| [Personal guide](PERSONAL_DOCUMENTATION.md) and [development progress](docs/DEVELOPMENT_PROGRESS.md) | Update the contents, earlier references, walkthrough and fresh test evidence. |

#### 5. Implementation Explanation

##### Two serializers with different jobs

`ProfileSerializer` describes the outer User. The existing [UserProfileSerializer](backend/users/serializers.py#L19) describes the DevLaunch record inside it. These are the relevant imports and the complete new class from `users/serializers.py`.

```python
from django.contrib.auth.models import User
from rest_framework import serializers


class ProfileSerializer(serializers.ModelSerializer):
    # Follow user.profile to show DevLaunch details without accepting nested edits.
    profile = UserProfileSerializer(read_only=True)

    class Meta:
        model = User
        # DRF uses Django's name fields and their 150-character limits.
        # Passwords and administrative permissions are never part of this API.
        fields = ['id', 'first_name', 'last_name', 'email', 'profile']
        read_only_fields = ['id', 'email']

    def update(self, instance, validated_data):
        if 'first_name' in validated_data:
            instance.first_name = validated_data['first_name']
        if 'last_name' in validated_data:
            instance.last_name = validated_data['last_name']

        # Save only the submitted names. A full User save could overwrite a
        # password or permission change made since authentication loaded the user.
        instance.save(update_fields=validated_data.keys())
        return instance
```

- `model = User` tells DRF where to find the account fields. `fields` lists everything the outer response can expose. The password, username, groups and staff flags are absent.
- `profile = UserProfileSerializer(read_only=True)` follows `user.profile`. That field is explicitly declared, so the read-only setting goes directly on it. A one-to-one relationship gives us one nested object. No `many=True` is needed.
- `read_only_fields` protects the generated ID and email fields. Changing an email would affect both the login identity and verification, which requires a separate flow.
- DRF generates the name fields using Django's existing rules. Both are optional and accept a blank string. Ordinary surrounding whitespace is trimmed. A name longer than 150 characters fails validation. If either name fails, neither change is saved.

**Why override just the serializer's `update()`?** DRF's default model update calls `instance.save()` on the loaded User. That can write an older value over a change made after authentication. For example, an administrator could deactivate the account while a name edit is in progress. Django's [`update_fields` option](https://docs.djangoproject.com/en/5.2/ref/models/instances/#specifying-which-fields-to-save) limits the SQL write to the submitted names and preserves the other change.

For `{"last_name":"  Chen  ","email":"other@example.com","profile":{"role":"admin"}}`, the serializer produces `{"last_name":"Chen"}` in `validated_data`. Its `keys()` contains just `last_name`. If only protected fields are supplied, the dictionary is empty and Django skips the write. The API still returns the current representation with 200.

##### The current account and the view

At Step 5 the [account check](backend/users/serializers.py#L178) covered a missing profile, inconsistent identity, inactivity and lost verification. The final verification condition below has since been removed.

```python
def validate_token_account(user):
    # The account or its verification may have changed since login.
    if not user.is_active or user.username != user.email or not hasattr(user, 'profile'):
        raise AuthenticationFailed('No active account found for the given token.')
    if not user.profile.is_email_verified:
        raise PermissionDenied('Email verification is required.')
```

The view calls this check when selecting the account. All input field validation stays in the serializer. These are the relevant imports and complete view from `users/views.py`.

```python
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from rest_framework.generics import RetrieveUpdateAPIView
from rest_framework.permissions import IsAuthenticated

from .serializers import ProfileSerializer, validate_token_account


# Require the login CSRF cookie and header on the inherited PATCH method.
@method_decorator(csrf_protect, name='patch')
class ProfileView(RetrieveUpdateAPIView):
    serializer_class = ProfileSerializer
    # The project's JWTAuthentication loads request.user from the access token.
    permission_classes = [IsAuthenticated]
    # The generic view also supports PUT. Only partial edits are allowed here.
    http_method_names = ['get', 'patch', 'head', 'options']

    def get_object(self):
        # Recheck the account and verified profile in case either changed since login.
        # Always use the authenticated account, even if a client sends another ID.
        validate_token_account(self.request.user)
        return self.request.user
```

1. [`RetrieveUpdateAPIView`](https://www.django-rest-framework.org/api-guide/generic-views/#retrieveupdateapiview) provides retrieval and update methods. `http_method_names` removes full replacement through PUT while keeping HEAD and OPTIONS. There is no custom GET or PATCH handler.
2. The view inherits [the default JWT authenticator](backend/backend/settings.py#L116). `IsAuthenticated` uses the result of authentication. Simple JWT checks the signature, type and expiration, reads the signed `user_id` and loads the active User. DRF sets `request.user` before permissions run.
3. Normally `get_object()` would look up a record using a URL parameter. This endpoint has no such parameter. Returning `self.request.user` makes the caller the only possible target, even if the client adds a different ID in the query or JSON.
4. The account check runs for GET and PATCH because both use `get_object()`. A missing DevLaunch profile returns 401. The API does not create a replacement or return a partial account. An unverified profile returns 403.
5. `method_decorator` applies Django's [CSRF protection](https://docs.djangoproject.com/en/5.2/ref/csrf/) to the inherited PATCH method. The client uses the cookie and matching masked header from login. GET only needs bearer access.

##### Routing

The [project URL configuration](backend/backend/urls.py) already includes `users.urls` at `api/auth/`. The following file includes all five account routes.

```python
from django.urls import path

from .views import LoginView, LogoutView, ProfileView, RefreshView, RegisterView


urlpatterns = [
    # as_view() gives Django a callable that handles each registration request.
    path('register/', RegisterView.as_view(), name='register'),
    # The project includes these account routes under /api/auth/.
    path('login/', LoginView.as_view(), name='login'),
    # Refresh can renew expired access. Logout requires the owner's live access token.
    path('token/refresh/', RefreshView.as_view(), name='token_refresh'),
    path('logout/', LogoutView.as_view(), name='logout'),
    # GET and PATCH use the account identified by the bearer token.
    path('profile/', ProfileView.as_view(), name='profile'),
]
```

#### 6. Internal Working

```mermaid
sequenceDiagram
    participant C as Client
    participant V as ProfileView
    participant S as ProfileSerializer
    participant D as PostgreSQL
    C->>V: GET or PATCH with bearer access
    V->>D: JWTAuthentication loads the active User
    V->>V: Check IsAuthenticated and CSRF for PATCH
    V->>D: Read the current user's linked profile
    V->>V: Check account identity and verification
    alt GET
        V->>S: Serialize request.user and profile
    else PATCH
        V->>S: Validate supplied fields with partial=True
        S->>D: Save only validated name columns if supplied
        V->>S: Serialize the updated account and profile
    end
    S-->>V: Public account fields and nested profile
    V-->>C: 200 JSON
```

The diagram shows successful requests. An invalid bearer stops the request before object selection. A failed CSRF check stops PATCH before the serializer handles the body. DRF's inherited `partial_update()` sets `partial=True` and calls the update flow. `is_valid(raise_exception=True)` stops bad input with 400. After successful validation, `perform_update()` calls `serializer.save()`, which calls our `update()` because the serializer received an existing instance.

#### 7. Database Impact

No new tables, columns, relationships or migrations were needed.

- `auth_user` stores names and the unique integer account ID. A PATCH containing just `last_name` updates only that column.
- `users_userprofile` has its own UUID. Its required unique integer `user_id` points to `auth_user.id`. Every DevLaunch profile belongs to one user. A user may have zero or one profile, which makes `OneToOneField` appropriate.
- `related_name='profile'` gives the reverse lookup `user.profile`. With `on_delete=models.CASCADE`, deleting a User through Django removes its profile. Deleting a profile leaves the User. A name edit leaves the profile's `updated_at` unchanged.

This read-only shell example shows both directions for a disposable learner. If the sample account has no profile, there is nothing to print.

```python
from users.models import UserProfile

profile = UserProfile.objects.filter(user__email='alex+step5@example.com').first()
if profile is not None:
    user = profile.user
    print(user.profile.role)
    print(profile.user_id == user.pk)
```

#### 8. API Details

**Local URL** · `http://127.0.0.1:8000/api/auth/profile/`

| Method | Request | Success |
|---|---|---|
| GET | Bearer access token, no body. | 200 with the current account and nested profile. |
| PATCH | Bearer access token, CSRF cookie, `X-CSRFToken` and JSON containing the names to change. | 200 with the complete updated representation. |
| HEAD | Authenticated, no body. | 200 with headers and an empty response body. |
| OPTIONS | Authenticated, no body. | 200 with DRF metadata and `Allow: GET, PATCH, HEAD, OPTIONS`. |

All four methods use `ProfileView` and `IsAuthenticated`. GET and PATCH use `ProfileSerializer` with nested `UserProfileSerializer`. The planned [versioned profile](docs/architecture/API_CONTRACT.md#3-user-profile-endpoints-apiv1profile) includes future fields such as bio, display name, track and XP. The current route uses the existing database fields only. No separate `/api/v1/profile` or `/api/v1/auth/me` route was added.

**Example GET response** · IDs and timestamps vary. The outer `id` and the nested `user` refer to the same account. The nested `id` belongs to its DevLaunch profile.

```json
{
  "id": 7,
  "first_name": "Alex",
  "last_name": "Rivera",
  "email": "alex+step5@example.com",
  "profile": {
    "id": "5ef7451d-35fa-47c1-9be4-bf188c2e3590",
    "user": 7,
    "role": "learner",
    "plan_tier": "free_beta",
    "is_email_verified": true,
    "created_at": "2026-12-31T10:15:00Z",
    "updated_at": "2026-12-31T10:16:00Z"
  }
}
```

**Example PATCH body**

```json
{"first_name":"Sam","last_name":"Chen"}
```

The 200 response has the same shape as GET. In this example the two names become `Sam` and `Chen`. The email, IDs, role, plan, verification flag and profile timestamps stay the same.

| Condition | Status and body |
|---|---|
| Last name longer than 150 characters | 400 `{"last_name":["Ensure this field has no more than 150 characters."]}` |
| Missing bearer | 401 `{"detail":"Authentication credentials were not provided."}` |
| Invalid, expired or wrong-type bearer | 401 with `code` set to `token_not_valid`. See the example below. |
| Inactive account | 401 `{"detail":"User is inactive","code":"user_inactive"}` |
| Missing profile or mismatched username and email | 401 `{"detail":"No active account found for the given token."}` |
| Verification removed | 403 `{"detail":"Email verification is required."}` |
| Missing or incorrect CSRF on an authenticated PATCH | 403 from Django. The body can be HTML. |
| PUT from an authenticated user | 405 `{"detail":"Method \"PUT\" not allowed."}`. POST and DELETE are also disallowed. |

A malformed bearer gave this response in the separate HTTP check. For an expired access token the inner message says `Token is expired`. A refresh token in the bearer header has the wrong type.

```json
{
  "detail": "Given token not valid for any token type",
  "code": "token_not_valid",
  "messages": [
    {"token_class": "AccessToken", "token_type": "access", "message": "Token is invalid"}
  ]
}
```

<a id="step-5-postman"></a>

#### 9. Postman Testing

Use a disposable local account. Manual PATCH requests change the database used by the running server. The automated tests use a separate database.

**A. Start the backend and sign in**

1. With [local PostgreSQL running](backend/README.md#run-this-checkout), run `cd backend` from the repository root and then `.venv/bin/python manage.py runserver 127.0.0.1:8000 --noreload`.
2. Use a disposable account. If needed, follow [Step 4's registration setup](#step-4-postman) using `Alex+Step5@Example.com`. Leave the verification flag unchanged.
3. Keep Postman's cookie jar enabled. Send `OPTIONS http://127.0.0.1:8000/api/auth/login/` with **No Auth**, `Accept: application/json` and no body. Expect 200. Keep the cookie and copy the response's `X-CSRFToken` privately.
4. Send `POST http://127.0.0.1:8000/api/auth/login/` with **No Auth**, `Accept: application/json`, `Content-Type: application/json` and `X-CSRFToken` from OPTIONS. Use **Body → raw → JSON** and your private test password.

```json
{"email":"alex+step5@example.com","password":"{{test_password}}"}
```

Expect 200 with `user`, `access` and `refresh`. Keep the access value as `{{access}}`. **Use the new `X-CSRFToken` from the login response as `{{csrf}}`.** Successful login changed the cookie. Keep these values private and out of shared collections.

**B. Read the profile**

Send `GET http://127.0.0.1:8000/api/auth/profile/`. Set **Authorization → Bearer Token** to `{{access}}`, add `Accept: application/json` and choose **Body → none**. Expect the 200 shape shown above. Check that the email is yours, that `profile.user` matches `id` and that no password or Django permission fields appear.

**C. Update one name**

Send `PATCH http://127.0.0.1:8000/api/auth/profile/`. Keep the bearer token and cookie jar. These are the headers sent on the request.

```text
Authorization: Bearer {{access}}
Accept: application/json
Content-Type: application/json
X-CSRFToken: {{csrf}}
Cookie: csrftoken=<cookie managed by Postman>
```

Choose **Body → raw → JSON**.

```json
{"last_name":"Chen"}
```

Expect 200 with `last_name` set to `Chen` and the original first name. Repeat GET to confirm persistence. To update both names, send the two-field PATCH from section 8.

**D. Try the protections**

| Change to the request | Expected result |
|---|---|
| PATCH `{"email":"changed@example.com","profile":{"role":"admin"}}` with valid headers | 200 with the existing email and role. The request has no writable fields. |
| Add `?user_id=999` to GET | 200 for the authenticated account. Adding `999/` as an extra path segment gives 404. |
| Remove Authorization or paste the refresh token as bearer | 401. Restore the access token before the next check. |
| Remove `X-CSRFToken` on PATCH while keeping valid bearer access | 403 and no change. |
| Send authenticated HEAD and OPTIONS to the profile URL | HEAD returns no body. OPTIONS lists the four allowed methods. |
| Change PATCH to PUT | 405. |

**Troubleshooting.** A 401 can mean missing or expired access. Renew it using [Step 4](#step-4-postman) if the refresh token is valid. A 401 about the account can also indicate a missing profile or inconsistent addresses. The JSON 403 for an unverified profile belongs to the original Step 5 flow. For an HTML 403, use the current cookie and header, keep the host consistent and repeat OPTIONS on login if needed. Profile OPTIONS returns metadata and does not bootstrap CSRF. Stop the local server with Ctrl+C after the exercise.

#### 10. Commands Executed

The following commands ran from the outer `backend/` directory. Database tests and the HTTP exercise used the [guarded private PostgreSQL test setup](docs/DEVELOPMENT_PROGRESS.md#step-4-command-log) with test-only connection overrides.

| Command | Purpose |
|---|---|
| `pg_ctl -D "$PWD/.postgresql" status` and read-only `psql` queries | Check the private instance, migration count and availability of the temporary database name. |
| `.venv/bin/python manage.py check` and `.venv/bin/python manage.py check --database default` | Check configuration and database-specific rules. |
| `.venv/bin/python manage.py migrate --check` | Confirm no pending migrations without applying any. |
| `.venv/bin/python manage.py shell -c` | Inspect the resolved route, authentication and permission classes and serializer fields. |
| `.venv/bin/python manage.py test users.tests.ProfileAPITests --verbosity 2` | Exercise profile and serializer behavior in isolation. |
| `.venv/bin/python manage.py test core users --verbosity 2` | Rerun the profile tests and all previous checks together. |
| `.venv/bin/python manage.py shell` | Run a separate cookie-aware HTTP client and temporary server against an isolated database. |
| `git diff --check` and `git status --short --branch` | Check whitespace and review the changed files. |

#### 11. Testing Results

**Fresh checks on 31 December 2026.** Both Django checks reported zero issues. The migration check passed. The focused run first passed 15 tests. Adding an explicit zero-query test for read-only input brought the final focused run to **16 of 16 in 1.022 seconds**.

| Evidence | Actual result |
|---|---|
| Profile responses and writes | Verified exact nested output, updates to both names, a single trimmed name, preservation of omitted fields and no partial write on invalid input. |
| Ownership and security | Verified that another ID in a URL, query string or body cannot select another user. Read-only and privileged input had no effect. A simulated intervening last-name change and deactivation survived the name save. |
| Authentication and account checks | Missing, invalid, expired and refresh credentials were rejected. Missing profiles were never recreated. Inactive, mismatched and unverified accounts were blocked. PATCH required CSRF. Authenticated HEAD and OPTIONS worked. PUT, POST and DELETE returned 405. |
| Complete suite | **85 of 85 passed in 3.456 seconds.** The 69 previously recorded tests ran again alongside the 16 new tests. Registration, login, refresh, logout, account, profile and health checks passed. |
| Separate loopback HTTP exercise | Login 200 after test-only verification, profile GET 200, HEAD and OPTIONS 200, missing CSRF 403, invalid name 400, protected-only and mixed PATCH 200, follow-up GET 200 and PUT 405. Missing or malformed bearer returned 401. Removing verification returned 403 and removing the profile returned 401. |
| Token lifecycle over HTTP | Renewed access worked. Logout returned 204. The unexpired access token still retrieved the profile with 200. Reusing the revoked refresh token returned 401. |

Django removed the disposable databases and the HTTP server stopped. Manual Postman and browser Admin testing were not performed. The earlier Step 4 timings remain historical.

#### 12. Security Considerations

- Choose the owner from the authenticated request. A role or ID supplied by the client cannot grant access to somebody else's account.
- Use the existing account check before returning or updating personal data. A token can outlive a change in account status.
- Keep password changes, verification, email changes, billing and administrative permissions outside the two writable fields. Read-only input may be ignored with a 200 response. Verify the resulting state.
- Keep bearer tokens and CSRF values private. Use HTTPS outside local testing. As shown by the logout check, an issued access token can still work until its own expiry. Discard both tokens when signing out.

#### 13. Interview Revision Notes

**Why use `RetrieveUpdateAPIView`?** The client needs to read and partially edit a single existing account. The generic view already provides those operations.

**Why override `get_object()`?** The current account comes from authentication. The URL needs no lookup parameter, and a submitted ID cannot redirect the request.

**How does JWT populate `request.user`?** Simple JWT validates bearer access and loads the User referenced by the signed claim. DRF assigns the returned User to the request.

**Why nest `UserProfileSerializer`?** The client receives the related DevLaunch details in one response. Reusing the existing serializer keeps its seven output fields consistent.

**What happens to an attempted role change?** The whole nested object is read-only. It never enters the validated update, even when a valid name is submitted alongside it.

**Why use `update_fields` on a partial edit?** It limits the database write to the submitted name columns so other changes made after reading the account survive.

**Why check CSRF and authentication?** JWT identifies the account. The project's browser write policy also requires the matching CSRF cookie and submitted token.

#### 14. Current Status and Next Step

Module 2 Step 5 is complete for the local account fields. The versioned API design and additional product profile fields remain future work. [Module 3](#module-3--track-and-lab-management) starts with the Track model. No email verification workflow, password reset, frontend, model change, project migration, commit or push was included.

## Module 3 — Track and Lab Management

### Step 1 — Track Model

#### 1. Objective

A **Track** is a learning path for one subject. React Engineering and Django Backend are two tracks. A future exercise about updating a component would belong to React Engineering. Staff can now create and edit the paths in Django Admin before any exercises exist.

#### 2. Why Is This Required?

Suppose we rename **React Engineering** to **React Fundamentals**. Storing the title on one track gives us one place to edit it. Its permanent ID and its short URL label, `react`, can stay the same. We can also prepare a second track without publishing it immediately.

#### 3. Prerequisite Concepts

- A **model** describes a table. A `Track` instance represents one row. Django's ORM turns Python queries into SQL.
- A **UUID** is a generated identifier. Django uses it to find the same record after a title change.
- A **slug** is a short piece of text suitable for a URL. In the planned `/api/v1/tracks/react` address, `react` selects one track. Django's default `SlugField` accepts ASCII letters, digits, hyphens and underscores. Spaces fail validation. Enter lowercase values by convention. Django does not automatically lowercase them or derive them from the title.
- A **migration** records the schema change in a Python file. Applying it creates the table in PostgreSQL.
- A **ModelAdmin** configures the built-in staff interface. Django can already build the form from our fields and check permissions.

#### 4. Files Created or Modified

| File | Responsibility |
|---|---|
| [labs/__init__.py](backend/labs/__init__.py) and [migrations/__init__.py](backend/labs/migrations/__init__.py) | Mark the app and migration directories as Python packages. |
| [labs/apps.py](backend/labs/apps.py) and [settings.py](backend/backend/settings.py#L61) | Identify the new app and load it beside `core` and `users`. |
| [labs/models.py](backend/labs/models.py) | Define the Track fields, table name and readable label. |
| [labs/admin.py](backend/labs/admin.py) | Register Track and select the list columns. |
| [labs/migrations/0001_initial.py](backend/labs/migrations/0001_initial.py) | Create just the Track table and its indexes. |
| [labs/tests.py](backend/labs/tests.py) | Exercise model behavior, Admin submissions and staff permissions. |
| [Backend guide](backend/README.md) and [project structure](docs/architecture/PROJECT_STRUCTURE.md) | Show where to find the app and check migration status. |
| [Personal guide](PERSONAL_DOCUMENTATION.md) and [development log](docs/DEVELOPMENT_PROGRESS.md#track-migration) | Record the lesson, migration review, results and deferred features. |

#### 5. Implementation Explanation

**Register the app.** The entry `'labs.apps.LabsConfig'` in `INSTALLED_APPS` tells Django to load `LabsConfig` from `labs/apps.py`. Django discovers the model and Admin registration during startup. The existing `admin.site.urls` already handles the staff pages.

**Complete model in `backend/labs/models.py`**

```python
import uuid

from django.db import models


class Track(models.Model):
    # Django generates a new UUID for each track. Staff never type this ID.
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Learners see this title, for example "React Engineering".
    name = models.CharField(max_length=100)

    # A short label such as "react" identifies one track in catalogue URLs.
    slug = models.SlugField(max_length=50, unique=True)

    # Explain what learners will practice in this track.
    description = models.TextField()

    # Store the catalogue icon's name, such as "atom", as plain text.
    icon_name = models.CharField()

    # Lower numbers put a track earlier when the catalogue sorts by this field.
    display_order = models.SmallIntegerField(default=0)

    # New tracks start unpublished so staff can prepare them before release.
    is_published = models.BooleanField(default=False)

    # Record when the track is first saved.
    created_at = models.DateTimeField(auto_now_add=True)

    # Refresh the edit time on each ordinary save.
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        # Keep the table name specified in the database design for the labs app.
        db_table = 'curriculum_track'

    def __str__(self):
        # Show the title when Django displays a track in Admin.
        return self.name
```

The [approved Track design](docs/architecture/DATABASE_DESIGN.md#24-curriculum_track-track) names the visibility flag `is_published`. A second `is_active` flag would leave us with two answers to the same question. The [planned catalogue](docs/architecture/API_CONTRACT.md#4-tracks--labs-catalogue-apiv1tracks-apiv1labs) will select published tracks. Checking this box today only changes stored data.

| Field | What it stores and why |
|---|---|
| `id` | The UUID primary key. Passing `uuid.uuid4` lets Django call the function separately for each new instance. `editable=False` keeps the ID off the form. |
| `name` | The title learners will see, up to 100 characters. Titles can repeat. |
| `slug` | A required, unique label up to 50 characters. A title change leaves the slug alone. Editing the slug itself could break future links. |
| `description` | Required text explaining the skills a learner will practice. |
| `icon_name` | A required text key such as `atom` or `server`. The design specifies `VARCHAR` without a length. PostgreSQL supports that directly. No image is stored. |
| `display_order` | A small integer starting at 0. A query can sort by it. Two rows may share the same value. |
| `is_published` | A yes/no field starting at false. Staff can still see and edit unpublished rows. |
| `created_at` | First save time. Django sets this once with `auto_now_add`. |
| `updated_at` | Most recent ordinary save time. Django refreshes it with `auto_now`. A bulk `QuerySet.update()` skips the normal save. |

`Meta.db_table` tells Django to use the documented PostgreSQL name `curriculum_track`. The Python import stays `from labs.models import Track`. The `__str__()` method returns the current title when Django needs a label for the object.

**Complete Admin registration in `backend/labs/admin.py`**

```python
from django.contrib import admin

from .models import Track


# Use Django's standard forms and permissions to manage tracks.
@admin.register(Track)
class TrackAdmin(admin.ModelAdmin):
    # Staff can check the URL label, order and publication status at a glance.
    list_display = ['name', 'slug', 'display_order', 'is_published']
```

`@admin.register(Track)` connects the model to `TrackAdmin`. The strings in `list_display` name the four columns on the list page. The add form also includes the description and icon. Django supplies the ID and both timestamps behind the scenes.

#### 6. Internal Working

1. An authorized staff member opens **Labs → Tracks → Add track**. Django checks the session and add permission, then builds the HTML form.
2. On **Save**, the browser submits the form and CSRF token. Django checks the fields and looks for an existing slug. A validation error keeps the form open and shows which field needs attention.
3. For valid data, Django saves the track. PostgreSQL enforces uniqueness even if two staff members submit the same slug almost simultaneously.
4. Admin records the addition in `django_admin_log` and redirects to the list for a user with view permission. A fresh request reads the saved rows.

#### 7. Database Impact

The [initial migration](backend/labs/migrations/0001_initial.py) has an empty dependency list and one `CreateModel` operation. No other model needs to exist first. There are no foreign keys, reverse accessors, deletion rules, lab tables or profile changes in this step.

The reviewed SQL created `curriculum_track` with nine non-null columns. PostgreSQL enforces a primary key on `id` and a unique constraint on `slug`. Each gets an index. Django also generated a PostgreSQL index for slug pattern searches. No manual index was added. The migration shows `SlugField(unique=True)` because 50 is already Django's default. The SQL confirmed `varchar(50)`.

Django supplies the UUID, defaults and timestamps. Admin validates required text and slug syntax. PostgreSQL's `NOT NULL` rule alone permits an empty string. A direct `save()` skips `full_clean()`, which is why the tests check field validation and database uniqueness separately.

**Read-only shell exercise.** Run `python manage.py shell` from the activated backend environment.

```python
from labs.models import Track

print(Track.objects.count())
published = Track.objects.filter(is_published=True).order_by('display_order', 'name')
print(list(published.values_list('name', flat=True)))
```

The first line of output counts every row. The second lists only published titles, sorting ties by name. The fresh development table returned `0` and `[]`. With just the two example rows below, the expected results are `2` and `['Django Backend']`.

#### 8. API Details

There is no Track REST endpoint, serializer, JSON body or API authentication policy yet. Admin serves HTML through Django's existing session and permission system.

| Request | Result for authorized staff |
|---|---|
| `GET /admin/labs/track/` | `TrackAdmin.changelist_view` returns 200 with the list. Requires view or change permission. |
| `GET /admin/labs/track/add/` | `TrackAdmin.add_view` returns 200 with a blank form. Requires add permission. |
| `POST /admin/labs/track/add/` | Submit the six editable fields and CSRF token. An unchecked box is omitted. **Save** with add and view permissions returns 302 to the list. Invalid input returns 200 with the form errors. |

A signed-out visitor is redirected to Admin login. A staff member without add permission receives 403 on the add page. No DRF view or JWT is involved.

#### 9. Postman Testing

Postman has no Track API to call in Step 1. Use the HTML form for this check.

<a id="track-admin-walkthrough"></a>

##### Django Admin walkthrough

1. Start [local PostgreSQL](backend/README.md#run-this-checkout). From the repository root run `cd backend`, then `source .venv/bin/activate`.
2. Run `python manage.py showmigrations labs`. Expect `[X] 0001_initial`. Run `python manage.py runserver 127.0.0.1:8000 --noreload`.
3. Open [Django Admin](http://127.0.0.1:8000/admin/) with an authorized administrator or active staff account with Track add and view permissions. Under **Labs**, select [Tracks](http://127.0.0.1:8000/admin/labs/track/). Check which slugs already exist.
4. For each missing example, select [Add track](http://127.0.0.1:8000/admin/labs/track/add/), enter one column below and choose **Save**. Manual saves persist in the connected database. Use a disposable database for practice.

| Form field | React example | Django example |
|---|---|---|
| Name | React Engineering | Django Backend |
| Slug | `react` | `django` |
| Description | Practice building React components. | Practice building Django applications. |
| Icon name | `atom` | `server` |
| Display order | 1 | 2 |
| Is published | Unchecked | Checked |

5. Confirm both names, slugs, order values and publication icons on the list. Open a saved row to check its description and icon name. The display order column stores a value. Click its heading to sort the Admin list.
6. In a disposable database, try adding the same `django` slug again. Expect a field error and no third row. Try `react basics` to see why spaces fail. Stop the local server with Ctrl+C.

**Troubleshooting.** If **Labs** is missing, check the account's model permissions and the app entry in settings. For a missing table, verify the server's database and `showmigrations labs` before reviewing the plan. Never reset the database. A 200 after submitting can mean the form needs corrections. Look for field errors and verify the saved row.

#### 10. Commands Executed

From the outer `backend/` directory, commands used `.venv/bin/python`. Generation and application below are historical actions for this checkout. Database tests used the [guarded test procedure](docs/DEVELOPMENT_PROGRESS.md#step-4-command-log).

| Command | Purpose |
|---|---|
| `python manage.py test core users --verbosity 1` | Establish the baseline before creating the app. |
| `python manage.py startapp labs` | Create the app beside `manage.py`. The unused view placeholder was removed. |
| `python manage.py check` and `python manage.py check --database default` | Check settings, model and Admin configuration. |
| `python manage.py makemigrations labs --noinput` | Generate the single initial migration. |
| `python manage.py migrate labs 0001 --plan` and `python manage.py sqlmigrate labs 0001` | Review the targeted operations and actual PostgreSQL SQL. |
| `python manage.py test labs --verbosity 2` | Exercise the migration, model and Admin on a fresh test database before applying to development. |
| `python manage.py shell` with `call_command('migrate', 'labs', '0001', interactive=False)` | Apply the reviewed change in the [guarded development transaction](docs/DEVELOPMENT_PROGRESS.md#track-migration). |
| `python manage.py showmigrations labs`, `migrate --plan`, `migrate --check` and `makemigrations --check --dry-run` | Compare applied history, pending operations and model definitions. |
| `python manage.py shell` and read-only `psql` checks | Inspect the schema, verify Admin over local HTTP and check account behavior on separate disposable databases. |
| `python manage.py test core users labs --verbosity 1` | Compare all three apps with the baseline. |

<a id="track-test-results"></a>

#### 11. Testing Results

**Fresh checks on 1 January 2027**

| Check | Observed result |
|---|---|
| Before Track | 82 of 85 passed in 2.772 seconds. Three existing tests expected unverified accounts to receive 403. |
| Track tests | **6 of 6 passed in 0.059 seconds.** Four model tests covered the saved UUID, label, defaults, rename, timestamps, slug validation and duplicate rejection. Two Admin tests covered adding and listing both tracks and denying writes without permission. |
| Independent Admin HTTP check | Login and both saves redirected with 302. The list returned 200. The stored values and two addition log entries matched. Reusing `django` returned 200 with a field error. Two rows remained and only Django Backend was published. |
| Full backend | **88 of 91 passed in 2.826 seconds.** The same three failures remained. No new failures appeared. |
| Separate authentication check | With CSRF enabled, a disposable unverified account registered with 201. Login, refresh and profile GET returned 200. Logout returned 204. The [progress log](docs/DEVELOPMENT_PROGRESS.md#existing-authentication-test-failures) names the failing tests. |
| Development database | Both Django checks found zero issues. 32 migrations applied, 14 tables, no pending operations or model changes, zero Track rows. The test databases were removed. |

The earlier 85 of 85 result in Module 2 predates the verification deferral. The Admin exercise used a cookie-aware HTTP client and a temporary local server. A manual browser session and Postman were not run.

#### 12. Security Considerations

Django checks staff access, model permissions and CSRF on Admin writes. A product role alone grants no Admin access. The development application role owns the new table and still lacks schema creation and database creation privileges. Tests used temporary accounts. Future public queries must filter by publication status and future API input validation belongs in serializers.

#### 13. Interview Revision Notes

**Why keep a UUID, name and slug?** The UUID gives the row its identity. The name is a readable title. The slug makes a short link possible without putting spaces in the URL.

**What prevents two tracks from sharing a slug?** Admin checks for duplicates during validation. PostgreSQL enforces uniqueness even for direct or concurrent writes.

**Why does changing the name leave the slug alone?** They are independent fields. Editing a title should preserve the link unless someone deliberately changes the slug too.

**Does setting `is_published=False` hide a track from every query?** No. A future learner query needs an explicit filter. Admin must still let staff find drafts.

**What is the difference between `auto_now_add` and `auto_now`?** The first records the initial save. The second updates the timestamp on each ordinary save.

**Why can a duplicate submission return HTTP 200?** Django successfully rendered the form with an error. The database row count and redirect tell us whether the save succeeded.

**Why are there no relationships?** A track can exist on its own. A later lab can refer to it when that model is approved.

#### 14. Current Status and Next Step

Module 3 Step 1 is complete. Email verification, forgot password and reset password remain deferred. The existing verification expectations need separate review. No Lab, LabVersion, profile relationship, Track serializer, Track API or frontend was added. Wait for owner approval before starting another step.
