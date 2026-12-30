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

## Technology stack

| Tool | Job in this checkout |
|---|---|
| Python 3.13.1 and `.venv` | Run the backend with a project-specific set of packages. |
| Django 5.2.20 | Route requests, interact with the database and manage accounts and Admin. |
| Django REST Framework (DRF) 3.18.3 | Validate input, select permissions, serialize data and return API responses. |
| PostgreSQL 16 and Psycopg 3.3.11 | Store records and let Django send SQL to the database. |
| python-dotenv 1.2.5 | Read local configuration from a private file. |
| argon2-cffi 25.1.0 | Support Django's preferred password hasher. |
| Django test runner, DRF API client and Python mock | Exercise models, serializers, HTTP behavior and controlled failures. |

Package versions come from [requirements.txt](backend/requirements.txt). React, verification mail and JWT are future work.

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
│   └── users/                    Profile, admin, serializers, migrations and tests
└── docs/
    ├── CODING_STANDARDS.md       Code and lesson conventions
    ├── DEVELOPMENT_PROGRESS.md   Historical commands, decisions and results
    └── architecture/             Product requirements and planned designs
```

## How to use the evidence

**Current** describes code inspected here or a check run during Module 2 Step 1. **Historical** refers to the [development log](docs/DEVELOPMENT_PROGRESS.md) or an owner report. An earlier successful run is useful context. It does not prove that a later checkout works. The [API contract](docs/architecture/API_CONTRACT.md) and [database design](docs/architecture/DATABASE_DESIGN.md) also include future work.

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
- [users/tests.py](backend/users/tests.py) checks model, admin and serializer behavior. [users/urls.py](backend/users/urls.py) is empty and [users/views.py](backend/users/views.py) is still a placeholder.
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

**Running database tests on this checkout.** The application login cannot create a test database. For trusted local code only, the [guarded test command](docs/DEVELOPMENT_PROGRESS.md#step-4-command-log) checks that the temporary name is free before running the suite through the private peer socket. Run it from the outer backend directory with the private server running. Use `manage.py test core users --verbosity 2` in that command to exercise both apps. Stop if the check fails or finds an existing database. Never point tests at development data.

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

**Historical** — all 14 tests passed. The Django client received 503 while PostgreSQL was already stopped and 200 after startup. Live curl returned 200 for GET and 405 for POST. Postman was not run. See Module 2 for the latest automated regression run.

#### 12. Security Considerations

The response exposes only coarse health states. Never include credentials, hosts, exception text or connection strings. The test compares the entire response so accidental extra fields are detected.

#### 13. Interview Revision Notes

**Why 503?** A required dependency is unavailable, so the application cannot reliably handle normal work.

**Why mock the outage?** The test controls one failure without interrupting other users or processes.

#### 14. Current Status and Next Step

Module 1 is complete. Module 2 starts with registration input and database writes. The versioned health contract remains unresolved.

## Module 2 — Authentication

### Step 1 — Registration serializer

#### 1. Objective

Validate signup data, then create a Django User and its DevLaunch profile together. This lesson ends at the serializer.

#### 2. Why Is This Required?

The future registration view needs one place to normalize identity, check passwords and control which fields a new user may supply. A failed profile insert must leave no half-created account.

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
- [users/serializers.py](backend/users/serializers.py#L40) adds `RegisterSerializer` beside the unchanged `UserProfileSerializer`.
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

Postman needs an HTTP route. Registration has none yet. You can still watch field validation in the Django shell without saving a user. From the activated backend environment, run `python manage.py shell` and try this exercise.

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

**Current verification** — both Django system checks found zero issues. All 27 tests passed in the full run.

| Coverage | Observed result |
|---|---|
| 13 registration tests | Normalization, exact public output, optional names, 150/151 boundary, invalid formats, duplicates in either column and mixed case passed. Password mismatch, weak and similar passwords, hashing, spaces, permission protection, defaults, rollback, a late conflict and update prevention passed. |
| 11 existing user tests | Profile, admin, serializer, password and database checks passed. |
| 3 existing core tests | Public GET, mocked outage and unsupported methods passed. |
| Separate concurrent check | Two connections validated mixed-case versions of one address before either saved. One succeeded and one received an email conflict. The database held one linked pair. |

The rollback test caused a profile error after a real user insert and found neither row afterward. Both temporary database runs were cleaned up. No registration HTTP or Postman test was performed.

#### 12. Security Considerations

Only listed fields enter validated input. Extra privilege fields are ignored. Even if sent, they cannot select staff status, permissions, product role, plan or verification. Write-only fields still exist in memory during validation. Never log incoming data or validated passwords. The duplicate message can disclose an existing account if exposed publicly. Review that behavior before connecting a view.

#### 13. Interview Revision Notes

**Why use both a lookup and a unique constraint?** The lookup gives early feedback. Only the database can settle competing inserts reliably.

**Does create_user check password strength?** It hashes the password. The serializer explicitly runs strength checks first.

**Why remove confirmation?** It proves the two entries match and has no storage purpose.

**Why can a user be active but unverified?** Django account status and DevLaunch proof of email ownership are separate checks.

#### 14. Current Status and Next Step

Step 1 is complete. Before Step 2, reconcile the planned `display_name` payload with the current names and confirmation fields. Review duplicate disclosure and HTTP error mapping. Future registration must also address verification mail, rate limits and browser protection. The next approved implementation would use `CreateAPIView`. No registration URL, login, JWT or email delivery was added.
