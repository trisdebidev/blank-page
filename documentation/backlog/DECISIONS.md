# Blank page — Decision log

Lightweight architecture decision records. Append only. To reverse a decision, add a new entry that says `Supersedes D-NNN` and mark the old one `Status: superseded by D-MMM`. Never rewrite history.

Template:

```
## D-NNN — Decision in one sentence
**Date:** YYYY-MM-DD  **Status:** accepted | superseded by D-MMM
**Context:** What forced the choice.
**Decision:** What was chosen.
**Alternatives rejected:** and why.
**Consequences:** What this constrains for future work.
```

## D-025 — Every failed sign-in runs the password hasher

**Date:** 2026-12-07  **Status:** accepted
**Context:** `authenticate` returned at once when the email had no profile or the stored hash was empty, and ran PBKDF2 only for a real hash. The 401 body was the same, but the response time showed which emails are registered.
**Decision:** `psqlAuthReq.authenticate` always makes one `check_password` call on the submitted password. When there is no profile or the hash is empty, it checks against a dummy hash. `_dummy_hash()` builds that hash once per process with the default hasher, from a random value. The status code and the response text stay the same.
**Alternatives rejected:** Calling `check_password` with an empty hash and relying on Django's built-in fake runtime. That path hashes a random string, not the submitted password, and it never runs for a missing profile. Hardcoding a hash literal, which would drift from the default iteration count when Django upgrades.
**Consequences:** Do not add an early return before the hasher in sign-in, such as a fast path for missing profiles or empty hashes. A second way to sign in must go through `authenticate`.

## D-024 — Sign-in attempts are reserved in Postgres before the password check

**Date:** 2026-12-07  **Status:** accepted
**Context:** `POST /api/v1/session/` checked every password it was sent. Anyone could guess without limit, and overlapping guesses kept both Gunicorn workers inside the hasher.
**Decision:** `signin_attempts` holds one hashed bucket per email (`LOWER(email)`) and per client address (`X-Real-IP`, else `REMOTE_ADDR`). Each sign-in reserves one attempt in each bucket with one atomic upsert before `authenticate` runs. Past `SIGNIN_ATTEMPT_LIMIT` in one `SIGNIN_WINDOW_SECONDS` fixed window, the view returns the wrong-password 401 without hashing. A success releases only its own reservation. Refused attempts do not extend the window.
**Alternatives rejected:** Counting in process memory or in Django's local-memory cache, because the two workers do not share it. A file cache, because it cannot reserve atomically. Counting only after a failed hash, because overlapping requests would all pass the check before any failure is written. Clearing the client bucket on success, because one valid account would then reset the limit for password spraying. Trusting `X-Forwarded-For`, because the caller controls it.
**Consequences:** Anyone can lock an email for one window by sending wrong passwords. That is the cost of the per-email limit. Behind a TLS proxy, nginx must restore the client address, or all visitors share one client bucket. A new sign-in path must call `_reserve_attempt` before it checks a password.

## D-023 — Secrets come only from .env

**Date:** 2026-12-03  **Status:** accepted
**Context:** Django still started with an insecure key when `DJANGO_SECRET_KEY` was unset, and dev Compose hardcoded the database password.
**Decision:** `DJANGO_SECRET_KEY` and `DB_PASSWORD` have no default in settings or Compose. Both are required from `.env` for dev and prod. `.env` stays uncommitted (D-020).
**Alternatives rejected:** Keeping the insecure key for dev. Hardcoding the dev password in the override file.
**Consequences:** Do not add a default for either value. A checkout does not run until `.env` exists. Supersedes the dev secret and hardcoded password in D-022.

## D-022 — Prod Compose has no default secret or database password

**Date:** 2026-12-03  **Status:** superseded by D-023
**Context:** The base Compose file defaulted the database name, user, and password to `blank`. A production start inherited that password. The example env file also carried the insecure Django key.
**Decision:** Dev Compose sets the database name, user, and password to `blank` and leaves the secret unset. Prod Compose requires `DJANGO_SECRET_KEY`, `DB_NAME`, `DB_USER`, and `DB_PASSWORD`. With debug off, Django refuses the insecure key and a missing or `blank` database password.
**Alternatives rejected:** Requiring a generated secret for the dev stack. Pinning image digests. Leaving the blank password in the base file because the dev stack needs it.
**Consequences:** Do not put `:-blank` back on `DB_PASSWORD` or a secret in the base Compose file. `.env.example` stays empty for those values. Dev still starts with `docker compose up -d` and no env file.

## D-021 — Public routes live under /api/v1 and health reports the template version

**Date:** 2026-12-03  **Status:** accepted
**Context:** The three routes had no version segment, and the only version string was `0.1.0` in the frontend package file. A path change needs one place a caller can read.
**Decision:** `backend/app/urls.py` mounts the API at `api/v1/`. `GET /api/v1/health/` adds `version`, read from `backend/VERSION`. That file and `frontend/package.json` carry the same string. The current string is `0.2.0`.
**Alternatives rejected:** Leaving `/api/` unversioned until a second client exists. A version header with the old paths. Putting the version only in the frontend package, which the backend image does not copy.
**Consequences:** New endpoints stay under `/api/v1/`. A breaking path change bumps `backend/VERSION` and the frontend package version together. Do not bring back `/api/health/`, `/api/session/`, or `/api/profiles/`.

## D-020 — The template does not keep a local env file

**Date:** 2026-12-03  **Status:** accepted
**Context:** A generated `DJANGO_SECRET_KEY` in the template `.env` was copied into new projects.
**Decision:** The blank-page tree has no `.env`. `.env.example` is the starting file. A new project generates its own key. Dev Compose does not need the file.
**Alternatives rejected:** Leaving the key in `.env` because the file is gitignored. A copy of the directory still carries it.
**Consequences:** Do not put a generated secret back in this template. Prod still refuses to start on the insecure default.

## D-019 — Plain Compose starts the dev stack

**Date:** 2026-12-03  **Status:** accepted
**Context:** `docker compose up -d` started the production file. The dev stack lived in `docker-compose.dev.yml`, so a plain down left that file's containers on the shared network.
**Decision:** `docker-compose.yml` is the shared base. `docker-compose.override.yml` is the dev stack and Compose loads it automatically. Production is `docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d`.
**Alternatives rejected:** Keeping `docker-compose.dev.yml` and renaming the production file. Compose only auto-loads `docker-compose.override.yml`.
**Consequences:** `docker compose up -d` and `docker compose down` are the dev stack, including nginx. Do not put the dev nginx service in the base file. A prod command must pass both `-f` files so the override is left out.

## D-017 — Dev dependency changes restart the process

**Date:** 2026-12-01  **Status:** accepted
**Context:** Source was already mounted and reloading, but a new npm or pip package still required an image rebuild.
**Decision:** The dev frontend polls the mount, points Vite's websocket at the published `PORT`, and runs `npm ci` when `package-lock.json` changes. The dev backend keeps Django's reloader for Python files and runs `pip install --user` when `requirements.txt` changes. Both then restart the dev process. Prod images still install dependencies at build time.
**Alternatives rejected:** Rebuilding the dev images for every dependency change. Replacing Django's reloader with another process manager.
**Consequences:** Add a package by editing the manifest and the lockfile or requirements file, with the dev stack already up. Do not rely on the dev container's writable layer for installed packages; Python user installs live in the `backend_py_deps` volume.

## D-016 — Each endpoint is a file under api/views

**Date:** 2026-12-01  **Status:** accepted
**Context:** Request handlers lived beside `urls.py` and `apps.py`, so routing and endpoint behaviour shared one folder.
**Decision:** `backend/api/urls.py` only maps paths. Each endpoint is one file in `backend/api/views/`. A view calls the manager and then `close()` it.
**Alternatives rejected:** Leaving `hello.py`, `profiles.py`, and `health.py` in `backend/api/`. One views module for every endpoint.
**Consequences:** A new endpoint adds `backend/api/views/<name>.py` and one path in `urls.py`. Do not put request handlers back in the app package root.

## D-018 — A profile hash and a signed cookie are the login

**Date:** 2026-12-01  **Status:** accepted
**Context:** The hello page compared the form to the database password and left the profile list open. A template that is ready to extend needs a real sign-in without a second auth system or a Django user table.
**Decision:** Profiles store a Django password hash. `POST /api/session/` checks that hash and stores the profile UUID in a signed cookie. `GET /api/profiles/` requires that cookie. With debug on, a missing `hello@localhost` profile is created with password `hello`. The browser never sends the database password. TLS stays in front of this stack.
**Supersedes:** D-015
**Alternatives rejected:** Leaving the profile list open. Adding Django's user model and a second login. Terminating TLS inside this repo.
**Consequences:** Debug off does not seed `hello@localhost`. An empty hash cannot sign in. Do not put the sample password in a production build. Do not add TLS or HSTS to the nginx configs here.

## D-015 — Hello world checks the configured database login

**Date:** 2026-12-01  **Status:** superseded by D-018
**Context:** The blank page needs a visible username and password so a developer can try the database from the UI.
**Decision:** `POST /api/hello/` accepts that pair, compares it to `DB_USER` and `DB_PASSWORD`, and on a match opens the existing manager connection. The page shows the credentials in the form. The response names the database and role, and does not include the password.
**Alternatives rejected:** Opening Postgres with whatever username and password the browser sends. Returning the configured password to the page.
**Consequences:** A wrong pair is rejected before a connection attempt. Do not log or return the submitted password.

## D-014 — Vite entry stays in frontend; nginx configs stay at the repo root

**Date:** 2026-12-01  **Status:** accepted
**Context:** `index.html` was questioned as a `public/` file, and the prod nginx config lived inside the frontend image so the Dockerfile could copy it.
**Decision:** `frontend/index.html` stays beside `vite.config.ts`. Vite rewrites that file. `frontend/public/` holds static files copied unchanged. `nginx.conf` (prod) and `nginx.dev.conf` (dev) live at the repository root. Prod Compose mounts `nginx.conf` into the frontend container. The image does not copy it.
**Alternatives rejected:** Moving `index.html` into `public/`, which would skip Vite's module rewrite. Keeping the prod nginx config under `frontend/` so the image build could copy it.
**Consequences:** Do not move `index.html` into `public/`. Do not put nginx server configs under `frontend/`. A frontend container started without the Compose mount serves nginx's default site.

## D-013 — Tests sit on app actions

**Date:** 2026-12-01  **Status:** accepted
**Context:** Unit tests were written against `statements()` and `database.py`.
**Decision:** Tests cover backend scripts, endpoints, and function calls an app action can plug into. Do not add or run tests for `backend/modules/psql/` or `backend/sql/`.
**Alternatives rejected:** Keeping a unit suite inside the psql module.
**Consequences:** A change that only touches the psql module or a SQL script is not verified by a test run.

## D-012 — The manager only calls request functions

**Date:** 2026-12-01  **Status:** accepted
**Supersedes:** D-011
**Context:** The manager executed the init scripts the first time it opened.
**Decision:** `psqlManager` opens a connection and calls request functions. It does not execute `init_schema.sql`, `init_triggers.sql`, or `migrations/`. `statements()` splits on semicolons that sit outside quotes, dollar quotes, quoted identifiers, and comments.
**Alternatives rejected:** Applying SQL files from `Manager.__init__`.
**Consequences:** Do not add `ensure` or `apply_schema` back onto the manager.

## D-011 — The manager never runs migrations

**Date:** 2026-12-01  **Status:** superseded by D-012
**Supersedes:** D-009
**Context:** The manager applied `migrations/*.sql` and recorded filenames in `schema_migration`. Those files are a coding record, not a startup step.
**Decision:** The first manager in a process applies `init_schema.sql` and `init_triggers.sql` once. It does not read `migrations/`. An agent writes the migration and applies it to the working database while coding. `statements()` still keeps quotes and dollar-quoted bodies intact.
**Alternatives rejected:** A migration log table and an advisory lock inside the manager.
**Consequences:** Do not call migration files from `apply_schema`, `ensure`, or startup. A new database still comes from the two init scripts.

## D-010 — A missing row is None

**Date:** 2026-12-01  **Status:** accepted
**Context:** `selectOne` returned `[]` when a query matched nothing, and `delete` returned `True` even when no row was removed. `Manager.getProfile` raised when no key was passed, while the request returned `None`.
**Decision:** `selectOne` returns `None` when there is no row. `delete` returns `None` when `rowcount` is not positive. `getProfile` on the manager returns the same `None` as the request, including when no key was passed.
**Alternatives rejected:** Treating an empty list as the miss. Raising from the manager for a lookup the request already answers with `None`.
**Consequences:** Check `is None` for a missing profile or a delete that matched nothing. Do not check for an empty list.

## D-009 — Schema setup runs once, then migrations

**Date:** 2026-12-01  **Status:** superseded by D-011
**Context:** Every new manager parsed and executed the blueprint. `statements()` also split a function body on every semicolon, so a trigger script would not survive it. Migration files were not applied.
**Decision:** The first manager in a process takes an advisory lock, applies `init_schema.sql` and `init_triggers.sql`, then applies each new `migrations/*.sql` file and records its name in `schema_migration`. Later managers in that process return immediately. `statements()` keeps quotes and dollar-quoted bodies intact.
**Alternatives rejected:** Running `CREATE` on every request. Leaving migration files for a person to apply by hand.
**Consequences:** A change that `CREATE IF NOT EXISTS` cannot express still needs a migration file. Do not split SQL on semicolons with a plain string split.

## D-008 — Update and delete identify the object themselves

**Date:** 2026-12-01  **Status:** accepted
**Supersedes:** D-007
**Context:** The manager built `_update_dispatch` and `_delete_dispatch` while it started, then looked the class up later.
**Decision:** `update(object)` and `delete(object)` check the object's class and call the matching request. A `profiles.User` calls `updateProfile` or `deleteProfile`. An unknown object returns `None`. Nothing about that routing is stored during `__init__`.
**Alternatives rejected:** Dispatch maps built when the manager starts.
**Consequences:** A new table adds a class check in `update` and in `delete`. Do not rebuild those maps in `__init__`.

## D-007 — One update and one delete on the manager

**Date:** 2026-12-01  **Status:** superseded by D-008
**Context:** Each table was going to grow its own `updateX` and `deleteX` on `psqlManager.py`.
**Decision:** The manager has `update(object)` and `delete(object)`. The object's class selects the request function from `_update_dispatch` and `_delete_dispatch`. A profile is `profiles.User` and calls `updateProfile` or `deleteProfile`. An unknown class returns `None`.
**Alternatives rejected:** One manager method per table. An `if` chain on the class name.
**Consequences:** A new table adds its request functions and one entry on each dispatch map. Do not add `updateProfile` or `deleteProfile` back onto the manager.

## D-006 — A None fallback is the last line

**Date:** 2026-12-01  **Status:** accepted
**Context:** `getProfile` returned `None` from an `else`, then checked the row in a second `if`.
**Decision:** Choose the lookup first. Return the profile when a row exists. `return None` is the last line and covers a missing key and a missing row. The same ending applies to `createProfile` and `updateProfile`.
**Alternatives rejected:** An `else: return None` in the middle of the function, followed by another `if`.
**Consequences:** Do not split one fallback across an `else` and a later branch.

## D-005 — Request code runs one statement sequence

**Date:** 2026-12-01  **Status:** accepted
**Context:** `ensure()` looped init files and, inside that, looped statements from each file.
**Decision:** `sqlFiles.init_statements()` returns the blueprint as one list, schema file then trigger file. Request code iterates that list once.
**Alternatives rejected:** Keeping the nested loops in `psqlAuthReq.py`. Executing each file as a single multi-statement string.
**Consequences:** Do not nest a file walk and a statement walk in a request module. Add another init file by appending it to `INIT_SQL`.

## D-004 — Shared psql helpers live at the module root

**Date:** 2026-12-01  **Status:** accepted
**Context:** The init-file paths and the statement splitter were private to `requests/psqlAuthReq.py`, but any request script that applies the blueprint needs them.
**Decision:** In `backend/modules/psql/`, a helper or constant used by more than one script lives in a module at that folder's root. `sqlFiles.py` holds `SQL_DIR`, `INIT_SQL`, and `statements()`. A helper used by only one script stays in that script.
**Alternatives rejected:** Leaving the splitter inside `psqlAuthReq.py` and importing it from later request modules. Copying it into each request file.
**Consequences:** Do not add a second copy of a shared path or parser under `requests/` or `models/`. This standard starts with the psql module.

## D-003 — Init scripts create objects only

**Date:** 2026-12-01  **Status:** accepted
**Context:** The first schema file also inserted sample profiles, and a migration repeated that table.
**Decision:** `init_schema.sql` and `init_triggers.sql` contain `CREATE` statements only. No `INSERT`, `UPDATE`, `DELETE`, or `ALTER`. The initial `profiles` table lives in the blueprint and has no migration. Later changes update the blueprint and add an idempotent file under `backend/sql/migrations/`.
**Alternatives rejected:** Seeding sample users from the init script. Writing a migration for the table a new database already gets from the blueprint.
**Consequences:** Row changes belong in request code. Do not upgrade an existing table by editing only the init script.

## D-002 — Domain data goes through the psql module

**Date:** 2026-12-01  **Status:** accepted
**Context:** This template needs the same database shape as the other apps, without Django models for product data.
**Decision:** Profiles and later domain tables are reached through `backend/modules/psql/`: a model, a request module, and methods on `psqlManager.py`. Django does not own a database connection for that data.
**Alternatives rejected:** Django ORM models and migrations for `profiles`.
**Consequences:** A new table needs a model, request functions, and manager methods. Views call the manager and then `close()` it.

## D-001 — Only nginx or the frontend is published

**Date:** 2026-12-01  **Status:** accepted
**Context:** The stack should match a small Compose layout where the database and API stay private.
**Decision:** Postgres and the backend have no host port. Dev publishes nginx. Prod publishes the frontend. Both bind `127.0.0.1` unless `BIND_ADDRESS` is changed. The backend reaches Postgres as host `postgres`.
**Alternatives rejected:** Publishing the API or Postgres on the host for local tools.
**Consequences:** Do not add a `ports` entry for `backend` or `postgres`. Host-side clients cannot open the database directly.
