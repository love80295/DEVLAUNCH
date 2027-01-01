# DevLaunch backend

Django and Django REST Framework (DRF) use PostgreSQL 16 for local development. The backend exposes health, registration, login, token refresh, logout and profile APIs. See the [Postman walkthrough](../PERSONAL_DOCUMENTATION.md#step-4-postman) for local testing.

**Module 3, Step 1.** Manage tracks in [Django Admin](../PERSONAL_DOCUMENTATION.md#track-admin-walkthrough). The local database has 32 applied migrations and 14 tables, including `curriculum_track`. Check `python manage.py showmigrations labs` and `python manage.py migrate --plan`. See the [Track migration record](../docs/DEVELOPMENT_PROGRESS.md#track-migration) for the reviewed change. Track APIs are still planned.

Login requires Simple JWT's blacklist tables. For an older database, review `python manage.py migrate token_blacklist --plan` and follow the [approved migration procedure](../docs/DEVELOPMENT_PROGRESS.md#step-4-blacklist-migrations) before testing. The application role normally lacks schema CREATE.

## Run this checkout

From `backend/`, run `source .venv/bin/activate` and check the private PostgreSQL instance. It uses Homebrew PostgreSQL 16 binaries with a separate, Git-ignored data directory. No login service was registered.

```bash
pg_ctl -D "$PWD/.postgresql" status
# Only if stopped
pg_ctl -D "$PWD/.postgresql" -l "$PWD/.postgresql/server.log" -w start
pg_isready -h 127.0.0.1 -p 5433 -U devlaunch_user -d devlaunch
```

Continue to [Verify the connection](#verify-the-connection). To stop only this instance after use, run `pg_ctl -D "$PWD/.postgresql" -m fast -w stop`. The original Homebrew cluster on 5432 is separate. Keep the private data directory in place. Moving this checkout requires updating the absolute socket path in its local `postgresql.conf`.

## Prepare a new checkout

Use Python 3.13 with a current patch release. The initial check used Python 3.13.1 on macOS. From the repository root, run these commands in Bash or Zsh.

```bash
cd backend
python3 -m venv .venv          # Skip if the environment already exists
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
```

The virtual environment isolates the exact versions in [requirements.txt](requirements.txt). Keep it active for the following commands. If this checkout already has a configured `.env` and database, skip to **Verify the connection**.

## Local configuration

An environment variable is a named value available to a process. Each developer can use a different database password without editing shared code. `python-dotenv` reads the variables listed in [the template](.env.example) from `backend/.env` at startup, regardless of the current working directory. Exported variables take precedence. Values are read without expanding `${...}` inside passwords. Restart Django after changing the file.

For a new checkout, run this once from `backend/`. It creates an owner-only file, generates two independent secrets and refuses to overwrite an existing file. Keep the file local.

```bash
python - <<'PY'
import os
import secrets
from dotenv import dotenv_values

values = dotenv_values(".env.example")
values["DJANGO_SECRET_KEY"] = secrets.token_urlsafe(64)
values["DB_PASSWORD"] = secrets.token_urlsafe(36)
with open(".env", "x", opener=lambda path, flags: os.open(path, flags, 0o600)) as file:
    for name, value in values.items():
        file.write(f"{name}={value}\n")
PY
```

| Variable | Purpose |
|---|---|
| `DJANGO_SECRET_KEY` | Persistent random key used by Django to sign data. Required even during local development. |
| `DJANGO_DEBUG` | Detailed errors for local use. Accepts true/false, 1/0, yes/no or on/off, ignoring case. Omission disables debug. |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated hostnames Django accepts in HTTP requests. Use local names without schemes or ports. |
| `DB_NAME` | Database to open, normally `devlaunch`. |
| `DB_USER` | Dedicated PostgreSQL login, `devlaunch_user`. |
| `DB_PASSWORD` | Private password for that login. It must match the password set in PostgreSQL. |
| `DB_HOST` | Database server address. `127.0.0.1` uses local IPv4 TCP. |
| `DB_PORT` | Server port, an integer from 1 to 65535. Match the running instance. |

Only `DJANGO_DEBUG` can be omitted. Missing or empty required values stop startup. Keep debug off outside local development. Never publish the contents of `.env`, connection strings, or debug pages.

## Set up PostgreSQL once

For a new machine, first confirm that `postgres --version` reports PostgreSQL 16. Obtain approval before installing software or using administrative privileges. The instructions below reproduce this checkout's isolated instance. Run them from the outer `backend/` only when the data directory does not exist and port 5433 is free. Never reinitialize an existing cluster.

```bash
initdb -D .postgresql --encoding=UTF8 --locale=en_US.UTF-8 --auth-local=peer --auth-host=scram-sha-256
```

Only in this newly initialized cluster, append these settings to `.postgresql/postgresql.conf`. Substitute the absolute path printed by `pwd` for `/path/to/backend`.

```ini
listen_addresses = '127.0.0.1'
port = 5433
unix_socket_directories = '/path/to/backend/.postgresql'
password_encryption = 'scram-sha-256'
```

In the new cluster's `.postgresql/pg_hba.conf`, use only these two access rules.

```text
local all all peer
host devlaunch devlaunch_user 127.0.0.1/32 scram-sha-256
```

The administrator uses the private Unix socket and the local operating system identity. Django uses IPv4 loopback and [SCRAM password authentication](https://www.postgresql.org/docs/16/auth-password.html). No other TCP database or role matches these rules. [Trust authentication](https://www.postgresql.org/docs/16/auth-trust.html) would skip the password check.

```bash
pg_ctl -D "$PWD/.postgresql" -l "$PWD/.postgresql/server.log" -w start
psql -X -w -h "$PWD/.postgresql" -p 5433 -d postgres
```

Check for name collisions before creating anything. If either name exists, stop and confirm ownership. Do not reset an existing password.

```sql
SELECT EXISTS (SELECT FROM pg_roles WHERE rolname = 'devlaunch_user') AS role_exists,
       EXISTS (SELECT FROM pg_database WHERE datname = 'devlaunch') AS database_exists;
```

Only if both are false, run the following in psql. At the hidden password prompts, use the value from the private file. Avoid putting the password in a shell command or SQL history.

```sql
\set ON_ERROR_STOP on
SET password_encryption = 'scram-sha-256';
CREATE ROLE devlaunch_user LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
\password devlaunch_user
CREATE DATABASE devlaunch;
REVOKE ALL ON DATABASE devlaunch FROM PUBLIC;
GRANT CONNECT ON DATABASE devlaunch TO devlaunch_user;
\connect devlaunch
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO devlaunch_user;
\quit
```

The administrator owns the database. For an approved fresh setup, inspect `python manage.py migrate --plan` before applying the existing migration files. The local application role needs temporary CREATE on the public schema for initial table creation. The administrator granted this only around `python manage.py migrate` and immediately revoked it. The application role owns its tables. See the [Step 4 command log](../docs/DEVELOPMENT_PROGRESS.md#step-4-command-log).

## Verify the connection

```bash
python manage.py check
python manage.py shell -c "from django.db import connection; c = connection.cursor(); c.execute('SELECT 1, current_database()'); print(connection.vendor, c.fetchone()); c.close()"
```

Expect `postgresql (1, 'devlaunch')`. Django's ordinary system check can pass even if the database is offline. Opening a cursor makes Django's PostgreSQL backend ask Psycopg to connect. Psycopg uses the PostgreSQL client library to authenticate and exchange queries and results. It converts the returned integer and text to Python values. A failed connection raises an error. There is no SQLite fallback.

With a working database, start Django locally with `python manage.py runserver 127.0.0.1:8000 --noreload`. Open <http://127.0.0.1:8000/api/health/> to check connectivity. This checkout should show no pending migrations. Stop the server with Ctrl+C and leave the environment with `deactivate`.

## Read the project

The outer `backend/` is the command directory. The inner `backend/` is a Python package. Apps sit next to `manage.py` as shown in the [project structure](../docs/architecture/PROJECT_STRUCTURE.md).

| File relative to this directory | Purpose |
|---|---|
| `manage.py` | Selects `backend.settings` and dispatches commands such as `check` and `runserver`. |
| `backend/__init__.py` | Marks the inner directory as an importable Python package. |
| `backend/settings.py` | Defines installed apps, middleware, templates, hosts and local settings. |
| `backend/urls.py` | Maps Admin, `api/auth/` and `api/` to their respective routes. |
| `backend/wsgi.py` | Exposes the synchronous application used by the current development server. |
| `backend/asgi.py` | Exposes the asynchronous application for ASGI servers. WebSocket support is future work. |
| `core/` | Shared code and the health check. |
| `labs/` | Track model, Django Admin, migration and tests. |
| `users/` | Profile model and admin, authentication APIs, serializers and tests. |

## Create your own administrator

Run `python manage.py createsuperuser` from this directory with the virtual environment active. Enter **the same normalized email at both the Username and Email address prompts**. Trim whitespace, apply Django username normalization and lowercase the entire address. Choose an email of at most 150 characters containing only Django username characters. Letters, digits and `@ . + - _` are supported. For example, `alex+lab@example.com` works and `a!b@example.com` does not. Enter the password at the hidden prompts.

Use that username to sign in at `/admin/`. The standard command creates only a Django User. Add a profile separately if needed. Django Admin does not enforce matching email and username fields. Keep them synchronized and never mark an address verified without proof of ownership.

## Run tests

For database-free tests use `python manage.py test users.tests.UserProfileTests`. The private development role cannot create databases and its TCP access is limited to `devlaunch`. Use an isolated test database with an authorized test role. The [Step 4 log](../docs/DEVELOPMENT_PROGRESS.md#step-4-command-log) records the command used on this private checkout, including the check for an existing test database. Only run trusted local code with the private cluster owner.

Review the [coding standards](../docs/CODING_STANDARDS.md) and [authentication rules](../docs/architecture/API_CONTRACT.md#identity-decisions-before-registration) before changing account APIs.

## Follow a request

1. `python manage.py runserver` loads settings, initializes Django's app registry (including `rest_framework`), runs checks and starts the WSGI server.
2. A client sends `POST /api/auth/token/refresh/` with the CSRF cookie, matching header and a refresh token in JSON.
3. Django matches `api/auth/` in `backend.urls` and `token/refresh/` in `users.urls`. The view checks CSRF. The serializer checks the signed token, its revocation status and the current account.
4. Simple JWT returns a fresh access token on success. The response has status 200 and `Cache-Control: no-store`. Renewing access leaves the original refresh expiry unchanged.

See the [development log](../docs/DEVELOPMENT_PROGRESS.md) for the dependency choices, initialization commands and test evidence.
