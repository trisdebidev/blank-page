## Profile login replaces the database-password probe

**Area:** api
**What:** Sign-in checks a profile password hash and stores the profile id in a signed cookie. The profile list requires that session. Health reports the database name. The page signs in through the API client, and the sample password is only shown in Vite dev.
**Why:** The hello route compared the form to the database password, and anyone could list profiles.
**Layers:** `sql init_schema.sql`, `sql migrations/20261201_profile_password.sql`, `model profiles.py`, `request psqlAuthReq.py`, `view session.py`, `view profiles.py`, `view health.py`, `frontend/src/api`, `HelloWorld.tsx`, `docker-compose.yml`, `AGENTS.md`
**Verified:** migration applied on the dev database, and a second run skipped the existing column. `python -m unittest tests.test_session` in the backend container. `vitest run` in the frontend container. A production bundle did not contain `hello@localhost`. Curl on the dev stack: health 200, anonymous profiles 401, wrong password 401, login 200, signed-in profiles 200, `POST /api/hello/` 404.
**Follow-ups:** none

## Dev dependencies reload without an image rebuild

**Area:** infra
**What:** The dev frontend hot-reloads through nginx and reinstalls npm packages when the lockfile changes. The dev backend still reloads Python files and reinstalls from `requirements.txt` when that file changes.
**Why:** Source was already live, and a new dependency still forced an image rebuild.
**Layers:** `frontend/docker-entrypoint.dev.sh`, `frontend/vite.config.ts`, `frontend/Dockerfile.dev`, `backend/docker-entrypoint.dev.sh`, `docker-compose.dev.yml`, `nginx.dev.conf`, `AGENTS.md`, `DECISIONS.md`
**Verified:** dev stack recreates without an image build. A `requirements.txt` edit reinstalled and restarted Django. A frontend edit was seen by Vite. `POST /api/hello/` returned connected. Vite's websocket on port 3006 returned `101`.
**Follow-ups:** none

## Endpoints live under api/views

**Area:** api
**What:** Health, hello, and profiles each have their own file in `backend/api/views/`. `urls.py` only maps those paths. Agents do not open a browser in this project unless the user asks.
**Why:** Request handlers were sharing the app package with routing, and browser checks were opening a window that cannot reach the dev port.
**Layers:** `backend/api/views/health.py`, `backend/api/views/hello.py`, `backend/api/views/profiles.py`, `backend/api/urls.py`, `AGENTS.md`, `DECISIONS.md`
**Verified:** `GET /api/health/`, `GET /api/profiles/`, and `POST /api/hello/` on the dev stack after the move
**Follow-ups:** none

## Hello world shows the database login

**Area:** frontend
**What:** The page shows a hello-world form with the local database username and password filled in. Submitting checks that pair, then reports the database name and role from a live connection.
**Why:** The blank template needed a visible login and a way to confirm the app can reach Postgres.
**Layers:** `frontend/src/components/HelloWorld.tsx`, `frontend/src/App.tsx`, `backend/api/hello.py`, `backend/api/urls.py`, `backend/modules/psql/psqlManager.py`, `AGENTS.md`, `DECISIONS.md`
**Verified:** `vitest run` in the frontend container; `POST /api/hello/` on the dev stack returned connected for `blank` / `blank` and 401 for a wrong password. The IDE browser could not open `127.0.0.1:3006`.
**Follow-ups:** none

## Nginx config sits at the repo root

**Area:** frontend
**What:** Prod nginx config is `nginx.conf` at the repository root, mounted into the frontend container. `index.html` stays beside `vite.config.ts`. `frontend/public/` stays limited to static files.
**Why:** The prod server config was inside the frontend image. The Vite entry was checked against a `public/` layout that would skip the module rewrite.
**Layers:** `nginx.conf`, `frontend/Dockerfile`, `docker-compose.yml`, `AGENTS.md`, `DECISIONS.md`
**Verified:** `docker compose config` for both compose files; `nginx -t` with `nginx.conf` mounted and `backend` mapped to a local address
**Follow-ups:** none

## Tests stay off the psql module

**Area:** database
**What:** The unit tests under `backend/modules/psql/tests/` are gone. Checks for this project target backend scripts, endpoints, and function calls.
**Why:** Work inside the psql module and SQL scripts is not a test surface.
**Layers:** `backend/modules/psql/tests/`, `AGENTS.md`, `DECISIONS.md`
**Verified:** not run
**Follow-ups:** none

## The manager only calls request functions

**Area:** database
**What:** Opening a manager connects and exposes profile calls. It does not execute SQL files. `statements()` keeps semicolons that sit inside quotes, dollar quotes, identifiers, and comments.
**Why:** The manager is for app calls. The statement splitter was still breaking some SQL text apart.
**Layers:** `backend/modules/psql/psqlManager.py`, `backend/modules/psql/requests/psqlAuthReq.py`, `backend/modules/psql/sqlFiles.py`, `backend/modules/psql/tests/test_sql_files.py`, `AGENTS.md`, `DECISIONS.md`
**Verified:** `python3 -m unittest discover -s backend/modules/psql/tests`
**Follow-ups:** none

## The manager does not run migrations

**Area:** database
**What:** Opening a manager applies the init blueprint once per process. It does not read `migrations/` or record filenames. Those files are written and applied while coding.
**Why:** The migration folder is a readable record of database changes, not a startup step.
**Layers:** `backend/modules/psql/sqlFiles.py`, `backend/sql/init_schema.sql`, `backend/modules/psql/tests/test_sql_files.py`, `AGENTS.md`, `DECISIONS.md`, `BACKLOG.md`
**Verified:** `python3 -m unittest discover -s backend/modules/psql/tests`
**Follow-ups:** none

## Schema setup runs once per process

**Area:** database
**What:** The first manager in a process applies the blueprint and any new migration file, then later managers skip that work. A missing lookup or delete is `None`. A dollar-quoted function stays one statement. `Manager.transaction()` can hold every request database.
**Why:** Schema setup was running on every request, a missing row did not look like a miss, and a trigger body would have been split apart.
**Layers:** `backend/modules/psql/sqlFiles.py`, `backend/modules/psql/operations/database.py`, `backend/modules/psql/requests/psqlAuthReq.py`, `backend/modules/psql/psqlManager.py`, `backend/sql/init_schema.sql`, `backend/modules/psql/tests/`, `AGENTS.md`, `DECISIONS.md`, `BACKLOG.md`
**Verified:** `python3 -m unittest discover -s backend/modules/psql/tests`
**Follow-ups:** none

## The connection script reads in one pass

**Area:** database
**What:** Opening a connection sets the schema in one helper, retries a dead connection once, and returns the connection through one helper. Closing commits, rolls back on failure, then returns the connection.
**Why:** The same checkout and return steps were nested inside the error handlers.
**Layers:** `backend/modules/psql/config/connection.py`
**Verified:** not run
**Follow-ups:** none

## Update and delete route the object they are given

**Area:** database
**What:** `update(object)` and `delete(object)` check for a profile and call the profile request. The manager no longer builds those routes while it starts.
**Why:** The object passed in is what decides the request. That choice does not belong in startup.
**Layers:** `backend/modules/psql/psqlManager.py`, `AGENTS.md`, `DECISIONS.md`
**Verified:** not run
**Follow-ups:** none

## The manager has one update and one delete

**Area:** database
**What:** `psqlManager.update(object)` and `delete(object)` send a profile to the profile request. Another table registers its class on the same two maps.
**Why:** One update method and one delete method per table would repeat the same dispatch.
**Layers:** `backend/modules/psql/psqlManager.py`, `AGENTS.md`, `DECISIONS.md`
**Verified:** not run
**Follow-ups:** none

## A missing profile returns at the end

**Area:** database
**What:** `getProfile` picks the lookup, returns the profile when a row exists, and returns `None` on the last line. `createProfile` and `updateProfile` end the same way.
**Why:** An `else` that returns `None`, followed by another `if`, splits one fallback across two branches.
**Layers:** `backend/modules/psql/requests/psqlAuthReq.py`, `AGENTS.md`, `DECISIONS.md`
**Verified:** not run
**Follow-ups:** none

## Blueprint statements are one list

**Area:** database
**What:** Applying the schema blueprint is one loop. `init_statements()` returns every statement from the schema file, then the trigger file.
**Why:** A request method should not walk files and statements in nested loops.
**Layers:** `backend/modules/psql/sqlFiles.py`, `backend/modules/psql/requests/psqlAuthReq.py`, `AGENTS.md`, `DECISIONS.md`
**Verified:** `init_statements()` returned the profile `CREATE TABLE` and the email index, in that order
**Follow-ups:** none

## Shared SQL helpers sit on the psql module

**Area:** database
**What:** The init-script paths and the statement splitter live in `backend/modules/psql/sqlFiles.py`. Profile requests use them. A helper another psql script can use belongs at that folder's root.
**Why:** Those values are the schema blueprint for the whole module, not a detail of the profile request.
**Layers:** `backend/modules/psql/sqlFiles.py`, `backend/modules/psql/requests/psqlAuthReq.py`, `AGENTS.md`, `DECISIONS.md`
**Verified:** imported `sqlFiles` and split `init_schema.sql` into two statements
**Follow-ups:** none

## Session ledgers

**Area:** docs
**What:** The project now keeps a daily changelog, a decision log, and a backlog under `documentation/backlog/`, with the same session rule as the other apps.
**Why:** Git history is too coarse to carry why a change was made or what was left unfinished.
**Layers:** `documentation/backlog/README.md`, `DECISIONS.md`, `BACKLOG.md`, `.cursor/rules/agent-backlog.mdc`, `AGENTS.md`
**Verified:** not run
**Follow-ups:** B-001
