## Secrets have no fallback

**Area:** infra
**What:** `DJANGO_SECRET_KEY` and `DB_PASSWORD` must be set in `.env`. Django and Compose no longer substitute an insecure key or a hardcoded password.
**Why:** A project should not run on a secret that lives in the source.
**Layers:** `backend/app/settings.py`, `docker-compose.yml`, `docker-compose.override.yml`, `.env.example`, `AGENTS.md`, `DECISIONS.md`, `documentation/stack-review.md`
**Verified:** `docker compose --env-file /dev/null config` fails on `DB_PASSWORD`. With `.env`, health at `http://127.0.0.1:3006/api/v1/health/` returns 200 and `tests.test_session` passes.
**Follow-ups:** none

## Stack review is written down

**Area:** docs
**What:** `documentation/stack-review.md` holds the 3 Dec 2026 stack scores, pins, support clocks, and open items. The mean is 7.2.
**Why:** The review lived only in the canvas.
**Layers:** `documentation/stack-review.md`
**Verified:** not run
**Follow-ups:** none

## Prod Compose requires the secret and the database password

**Area:** infra | test
**What:** Dev Compose still uses database password `blank` and the insecure Django key. Prod Compose does not start until `DJANGO_SECRET_KEY`, `DB_NAME`, `DB_USER`, and `DB_PASSWORD` are set. Health's `version` must match both `backend/VERSION` and `frontend/package.json`.
**Why:** The shared Compose file was handing production a blank database password. The two version strings could drift and the health test would still pass.
**Layers:** `docker-compose.yml`, `docker-compose.override.yml`, `docker-compose.prod.yml`, `.env.example`, `backend/app/settings.py`, `backend/tests/test_session.py`, `AGENTS.md`, `DECISIONS.md`
**Verified:** `docker compose config` shows the dev password `blank`. Prod config fails without `DB_NAME`. With the four prod values set, the password is the supplied one. Postgres became healthy after recreate. `python -m unittest tests.test_session` in the backend container.
**Follow-ups:** B-007

## Public API is /api/v1 and the secure pins moved

**Area:** api | frontend | infra
**What:** Routes are `/api/v1/health/`, `/api/v1/session/`, and `/api/v1/profiles/`. Health returns `version` `0.2.0` from `backend/VERSION`. nginx is 1.30.8, Django is 6.1.4, and Vite is 8.4.1.
**Why:** nginx 1.28 and Django 6.1.3 were behind security releases. The template needed one version and a versioned prefix before copies spread.
**Layers:** `frontend/Dockerfile`, `docker-compose.override.yml`, `docker-compose.prod.yml`, `backend/requirements.txt`, `backend/VERSION`, `backend/app/urls.py`, `backend/api/views/health.py`, `frontend/package.json`, `frontend/src/api/session.ts`, `frontend/src/api/profiles.ts`, `AGENTS.md`, `DECISIONS.md`
**Verified:** dev stack recreated. nginx 1.30.8, Django 6.1.4, Vite 8.4.1. `python -m unittest tests.test_session` in the backend container. `vitest run` in the frontend container. Curl: `GET /api/v1/health/` 200 with version `0.2.0`, `GET /api/health/` 404, login 200, signed-in profiles 200.
**Follow-ups:** B-002, B-003, B-004, B-005, B-006

## Template has no local env file

**Area:** infra | docs
**What:** The blank-page `.env` is gone, including its generated Django secret. `.env.example` stays as the file to copy.
**Why:** That secret was being copied into new projects with the template directory.
**Layers:** `.env`, `AGENTS.md`, `DECISIONS.md`
**Verified:** the file is absent
**Follow-ups:** none

## Plain Compose starts the dev stack

**Area:** infra | docs
**What:** `docker compose up -d` starts the dev stack (nginx, Vite, Django runserver). Production starts only with `docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d`.
**Why:** A plain `docker compose up -d` was starting the production file, and the dev stack lived in a file Compose does not load on its own.
**Layers:** `docker-compose.yml`, `docker-compose.override.yml`, `docker-compose.prod.yml`, `AGENTS.md`, `DECISIONS.md`
**Verified:** `docker compose config` and `docker compose -f docker-compose.yml -f docker-compose.prod.yml config`
**Follow-ups:** none
