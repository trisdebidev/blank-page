# Blank page

Notes for working in this template. This file stays high level and grows as the project does.

**Session ledgers (required):** `documentation/backlog/YYYY-MM-DD/CHANGELOG.md` (what changed that day, why, verified how), `documentation/backlog/DECISIONS.md`, `documentation/backlog/BACKLOG.md`. Index and template in `documentation/backlog/README.md`. Read the relevant entries before working in an unfamiliar area and append before ending any turn that changed code, SQL, config, or docs. Rules in `.cursor/rules/agent-backlog.mdc`.

**Browser:** Do not open a browser in this project unless the user asks for it in that turn. Check the app with the dev server, curl, or tests instead.

## Overview

Blank-page starter. React, TypeScript, Vite, and Tailwind on the frontend. Django and Gunicorn on the backend. Postgres for domain data. Nginx is the dev entrypoint. Prod serves the built frontend and proxies `/api` to the backend. TLS stays in front of this stack. Prod still listens on port 80.

## Frontend

The Vite app lives in `frontend/`. `index.html` is the app entry and stays beside `vite.config.ts`. Vite rewrites the module script in that file. `frontend/public/` is copied through unchanged (`favicon.ico`, `manifest.json`). Source lives in `frontend/src/`.

`HelloWorld` signs in through `frontend/src/api/`. The fields start empty. In Vite dev the page shows `hello@localhost` / `hello`. A production build does not include that password. After login the same page lists profiles. A 401 returns the form to signed out (D-018).

## Nginx

| File | Role |
|------|------|
| `nginx.dev.conf` | Dev entrypoint. Proxies `/api` to the backend and everything else to the Vite server. Looks up those names on each request so a recreated container is found. |
| `nginx.conf` | Prod. The frontend container serves the built app and proxies `/api`. Compose mounts this file. The image does not copy it. |

## Dev reload

`docker compose up -d` is the dev stack. Compose loads `docker-compose.override.yml` on its own. Source directories are mounted into the containers. Prod is `docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d`. Prod images still install dependencies at build time.

Copy `.env.example` to `.env`. `DJANGO_SECRET_KEY` and `DB_PASSWORD` have no fallback (D-023). Compose and Django will not start until both are set. `.env` stays out of git (D-020). Dev Compose sets the database name and user to `blank`.

Vite polls the frontend mount and hot-reloads modules. The browser websocket uses `PORT` through nginx (`HMR_CLIENT_PORT`). A `package-lock.json` change runs `npm ci` and restarts Vite (`frontend/docker-entrypoint.dev.sh`).

Django `runserver` reloads Python files. A `requirements.txt` change runs `pip install --user` and restarts the server (`backend/docker-entrypoint.dev.sh`). The dev process drops to `APP_UID` after preparing `/home/app/.local` (D-017).

## Database

One Postgres schema, `public`. Domain data does not use the Django ORM (D-002). Postgres and the backend stay on the Compose network. Only nginx (dev) or the frontend (prod) is published to the host (D-001).

### `psql`

`backend/modules/psql/` is the database layer.

| Path | Role |
|------|------|
| `psqlManager.py` | Opens a pooled connection and exposes domain operations |
| `sqlFiles.py` | Shared SQL paths and the statement splitter. `SQL_DIR`, `INIT_SQL`, `statements()`, `init_statements()` |
| `models/` | Row objects. A profile is `models/auth/profiles.py` |
| `requests/` | SQL for one domain. Profiles go through `requests/psqlAuthReq.py`. Sign-in counters go through `requests/psqlSigninReq.py` |
| `config/connection.py` | Connection pool. Host `postgres`, database from `DB_NAME`, `DB_USER`, `DB_PASSWORD` |
| `operations/database.py` | `execute`, `select`, `insert`, `delete`, and transactions |

A helper or constant that another script in this module can use lives in a file at `backend/modules/psql/`, not inside one request or model (D-004). A helper used by only one script stays in that script.

`psqlManager` opens the connection and calls request functions. It does not execute SQL files (D-012).

`statements()` splits on semicolons outside quotes, dollar quotes, identifiers, and comments (D-012).

`selectOne` returns `None` when nothing matches. `delete` returns `None` when no row was removed. `getProfile` on the manager and on the request both do that, including when no key was passed (D-010).

`Manager.transaction()` holds every request database in `_databases()`. A new request module is one more entry in that tuple.

When a function's fallback is `None`, that `return None` is the last line. Do not return it from an `else` and then branch again (D-006).

Add a table by adding a model, request functions, and the read or create methods that delegate to those requests. `update(object)` and `delete(object)` look at the object's class and call that request (D-008). Views call the manager, then `close()` it.

`GET /api/v1/profiles/` returns the rows in `profiles` for a signed-in caller. Without a session it is 401. Any signed-in profile may list the rows.

## API

`backend/api/urls.py` only maps paths. Each endpoint lives in its own file under `backend/api/views/` (`health.py`, `session.py`, `profiles.py`). A new endpoint adds a view file and one path. The view calls the manager, then `close()` it (D-016).

Public routes live under `/api/v1/` (D-021). Django signs the session cookie (`signed_cookies`). It does not store sessions in Postgres. `GET /api/v1/session/` returns the signed-in profile or 401, and sets the CSRF cookie. `POST /api/v1/session/` checks the profile hash and stores `profile_id`. `DELETE /api/v1/session/` clears it. The hash is Django's `make_password` / `check_password`. A missing email or an empty hash still runs `check_password` on the submitted password, against a dummy hash, so a failed sign-in takes the same time either way (D-025). `getJSON()` does not include `password_hash`.

Sign-in is limited per email and per client address (D-024). Each `POST /api/v1/session/` reserves one attempt in both buckets in `signin_attempts` before the password is checked. `SIGNIN_ATTEMPT_LIMIT` (3) attempts fit in one `SIGNIN_WINDOW_SECONDS` (15 minutes) window, counted from the bucket's first attempt. Past the limit, the view returns the same 401 and `Email or password is wrong` without calling the hasher. A success gives back only its own reservation. The email bucket uses `LOWER(email)`, the same comparison as the profile lookup. The client is `X-Real-IP`, which nginx overwrites with the connecting address, or `REMOTE_ADDR` when that header is absent. `X-Forwarded-For` is never used. If a TLS proxy sits in front of nginx, nginx must restore the real client address (`set_real_ip_from`). Otherwise every visitor shares one client bucket. The counters live in Postgres so both Gunicorn workers share them.

When `DJANGO_DEBUG` is true and `hello@localhost` is missing, the session view creates that profile with password `hello`. Debug off does not seed. A row with an empty hash cannot sign in.

`GET /api/v1/health/` pings the database and returns `{status, database, version}`. `version` is the text of `backend/VERSION`. `frontend/package.json` carries the same string, and `tests/test_session.py` fails when they differ. Prod Compose waits on that check before the frontend starts. The check uses Python because the image has no curl. The unversioned `/api/` paths are not served.

The cookie is `Secure` and `SameSite=Lax` when debug is off. Do not turn that on for the plain HTTP dev server.

### `sql`

`backend/sql/` is the schema source of truth. The init scripts describe a new database. Every later change also gets a migration (D-003).

| File | What it owns |
|------|----------------|
| `init_schema.sql` | Blueprint. `CREATE TABLE` and `CREATE INDEX` only |
| `init_triggers.sql` | Blueprint for functions and triggers. Run it after `init_schema.sql`. Empty until the first trigger |
| `migrations/YYYYMMDD_short_name.sql` | One idempotent change for a database that already exists |

A new database is built from `init_schema.sql`, then `init_triggers.sql`. Compose mounts both into Postgres's init directory, in that order. The manager does not run those files or `migrations/` (D-012).

When a table, column, index, or trigger changes:

1. Update the blueprint so a new database is created in the new shape. Tables and indexes go in `init_schema.sql`. Triggers go in `init_triggers.sql`.
2. Add a migration that makes an existing database match that blueprint. Write it so running it twice is safe, and apply that file while coding.

Do not put `INSERT`, `UPDATE`, `DELETE`, or `ALTER` in the init scripts. Data changes belong in request code. Do not rely on the init scripts to upgrade a database that already has the old objects.

The initial `profiles` table was created from the blueprint. Later changes, starting with `password_hash`, have a migration. `signin_attempts` arrived with `migrations/20261207_signin_attempts.sql`.

## Tests

Tests cover backend scripts, endpoints, and function calls that an app action can plug into. Do not add or run tests for `backend/modules/psql/` or `backend/sql/` (D-013).

## Ledgers

`documentation/backlog/` is the running memory.

| File | Id | Use |
|------|-----|-----|
| `YYYY-MM-DD/CHANGELOG.md` | — | What changed that day, why, and how it was checked |
| `DECISIONS.md` | `D-NNN` | Why it is this way. Append only. Supersede; do not rewrite |
| `BACKLOG.md` | `B-NNN` | Noticed and not done. Move finished items to Done |

The day index and the changelog template are in `documentation/backlog/README.md`.
