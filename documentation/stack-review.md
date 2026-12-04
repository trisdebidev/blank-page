# Blank-page stack review

Equal-weight review after the 3 Dec 2026 upgrade. The mean moved from 6.1 to 7.2. nginx, Django, and Vite match their current secure releases. Health version 0.2.0 is checked against both version files. Prod Compose requires the secret and the database password.

Scores are reviewer ratings, not telemetry. Each area is scored 0–10. Before is the first review. After includes the version check and the production secret requirement. The mean is the equal-weight average of the 14 area scores, rounded to one decimal.

| | |
|---|---|
| Mean of 14 area scores | 7.2 |
| Change from the 6.1 review | +1.1 |
| nginx stable, was 1.28.3 | 1.30.8 |
| Automated maintenance, unchanged | 2 |

## The two security pins are closed

Dev nginx and the production frontend image use `nginx:1.30.8-alpine`. Django is 6.1.4, the 2 Dec security release. Vite is 8.4.1. A recreated dev stack returned nginx/1.30.8 and health version 0.2.0. `GET /api/health/` is 404. `GET /api/v1/health/` is the live check.

## What did not move

Vulnerability scanning stays at 5 until automated discovery runs it. There is still no CI, Dependabot, or Renovate. TypeScript stays on 6.0.3 while 7.0.2 is current. Image tags are still patch tags, and the nginx master process still binds port 80 as root. Dev Compose still uses the password `blank`.

## Score change by area

Areas are ordered by the size of the gain. Source: repo pins, Dockerfiles, settings, curl on the dev stack, and the 3 Dec 2026 review.

| Area | Before | After | Change | Why the score moved |
|---|---:|---:|---:|---|
| API versioning | 3 | 7 | +4 | Routes are `/api/v1/health/`, `/api/v1/session/`, and `/api/v1/profiles/`. The old paths 404. D-021 records the prefix. |
| Application versioning | 4 | 7 | +3 | `backend/VERSION` and `frontend/package.json` are both 0.2.0. The session test fails when they differ, and health returns that string. There are still no release tags. |
| Container security | 5 | 7 | +2 | `DJANGO_SECRET_KEY` and `DB_PASSWORD` come from `.env` with no fallback. Dev database name and user stay `blank`. Tags are not digests, and nginx still binds port 80 as root. |
| Runtime versions | 8 | 9 | +1 | nginx 1.30.8 is the current stable line. Node 26.14.0 and Python 3.14.10 were already supported. |
| Framework versions | 7 | 8 | +1 | Django 6.1.4 and Vite 8.4.1 match current patches. TypeScript 6.0.3 is still one major behind. |
| Dependency management | 7 | 8 | +1 | The Django and Vite pins match the current secure releases. The lockfile still freezes the frontend; `package.json` still uses caret ranges. |
| Deprecated technology | 7 | 8 | +1 | nginx 1.28 is gone. `psycopg2-binary` remains the older driver wheel. |
| Long-term support | 6 | 7 | +1 | nginx is on a supported branch again. Django 6.1 extended support still ends Dec 2027. |
| Vulnerability scanning | 4 | 5 | +1 | The Django 6.1.3 advisory is no longer in the pin. npm audit was clean. A scan still does not run in the repo. Automated discovery is the planned next step (B-007). |
| Technology stack | 9 | 9 | 0 | React 19, Vite 8, Tailwind 4, Django 6, Gunicorn, Postgres 18. |
| Performance | 9 | 9 | 0 | Runtime JavaScript is React and React DOM. Tailwind compiles away. nginx gzips hashed assets. |
| License compliance | 8 | 8 | 0 | Production npm packages are MIT. lightningcss is MPL-2.0. No license gate. |
| Security hardening | 7 | 7 | 0 | Secure cookies, CSRF, hashed passwords, and frame, content-type, and referrer headers. No content security policy and no login throttle. |
| Automated maintenance | 2 | 2 | 0 | No workflows, Dependabot, or Renovate. |

## What is pinned now

Source: Dockerfiles, `requirements.txt`, `package-lock.json`, `backend/VERSION`, and the dev stack after recreate. Checked 3 Dec 2026.

| Layer | Pinned | Upstream on 3 Dec 2026 | Support |
|---|---|---|---|
| Node.js | 26.14.0 | 26.14.0 Active LTS | Maintenance Oct 2027, EOL 30 Apr 2029 |
| Python | 3.14.10 | Latest 3.14; 3.15.2 is current | Bugfix to Oct 2027, security to Oct 2030 |
| PostgreSQL | 18.7-alpine | 18.7 current minor; 19.0 exists | Supported until 14 Nov 2030 |
| nginx | 1.30.8-alpine | 1.30.8 current stable | Supported stable line |
| Django | 6.1.4 | 6.1.4 current 6.1 patch | Mainstream to Apr 2027, extended to Dec 2027 |
| React / React DOM | 19.3.1 | 19.3.1 | Current stable |
| Vite | 8.4.1 | 8.4.1 | Current patch |
| TypeScript | 6.0.3 | 7.0.2 | 6.x is the previous major |
| Tailwind CSS | 4.3.5 | 4.3.5 | Current stable |
| App version | 0.2.0 | `backend/VERSION` and `package.json` | Returned by `GET /api/v1/health/` |

## Support clocks

The short clock is still Django 6.1, which leaves extended support in December 2027. nginx is back on a supported stable branch. That branch is replaced each April, so 1.30 will need another bump when 1.32 becomes stable.

| Clock | Date |
|---|---|
| Node 26 end of life | Apr 2029 |
| Postgres 18 final release | Nov 2030 |
| Django 6.1 extended support ends | Dec 2027 |

## Still open

Vulnerability scanning is B-007, waiting on automated discovery. Django 6.2, due April 2027, is the next support jump. TypeScript 7, Python 3.15, image digests, a content security policy, and login throttling stay on the backlog as B-002 through B-006.
