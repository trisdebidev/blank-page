## Sign-in attempts are limited per email and per client

**Area:** api | database
**What:** `POST /api/v1/session/` allows 3 attempts per email and 3 per client address in a 15-minute window. Past the limit it returns the same 401 and `Email or password is wrong`, does not call the password hasher, and does not open a session. The counters live in the new `signin_attempts` table, so both Gunicorn workers see them. Each attempt is reserved before the hash runs, so overlapping requests cannot all reach the hasher.
**Why:** Sign-in had no limit (B-006). A correct guess opened a session that lists every profile, and bursts of guesses held both workers in the hasher.
**Layers:** sql `init_schema.sql`, `migrations/20261207_signin_attempts.sql`, model `signinAttempts.py`, request `psqlSigninReq.py`, `psqlManager.py`, view `session.py`, `app/settings.py`, `AGENTS.md`, `DECISIONS.md` D-024
**Verified:** Local Postgres 16 with the blueprint and both migrations. The second migration was applied twice. `python -m unittest tests.test_signin_rate_limit tests.test_session` passed with the PR #15 tests checked out. Gunicorn ran two workers behind nginx. Spoofed `X-Real-IP` and `X-Forwarded-For`, email case variants, and 20-request bursts were all refused after 3 attempts.
**Follow-ups:** B-008, B-009, B-010
