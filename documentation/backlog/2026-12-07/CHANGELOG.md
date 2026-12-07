## Failed sign-in takes the same time for unknown emails

**Area:** api
**What:** `POST /api/v1/session/` now runs the password hasher on the submitted password for an unknown email or an empty stored hash, checking it against a dummy hash. Before, those sign-ins returned in about 1 ms and a wrong password on a real profile took about 300 ms, which showed which emails are registered. The 401 status and body are unchanged.
**Why:** Account enumeration through response timing.
**Layers:** request `psqlAuthReq.py` (`_dummy_hash`, `_password_matches`, `authenticate`), `AGENTS.md`, `DECISIONS.md` D-025
**Verified:** With PR #14's `tests.test_signin_enumeration` applied, it fails 2 of 3 tests before the fix and passes 3 of 3 after it. `tests.test_session` passes. An uninstrumented timing probe against local Postgres 16 shows about 315 ms medians for registered, unknown, empty-hash, unusable, and malformed-hash emails.
**Follow-ups:** B-006 (no login throttle) still applies.

## Sign-in attempts are limited per email and per client

**Area:** api | database
**What:** `POST /api/v1/session/` allows 3 attempts per email and 3 per client address in a 15-minute window. Past the limit it returns the same 401 and `Email or password is wrong`, does not call the password hasher, and does not open a session. The counters live in the new `signin_attempts` table, so both Gunicorn workers see them. Each attempt is reserved before the hash runs, so overlapping requests cannot all reach the hasher.
**Why:** Sign-in had no limit (B-006). A correct guess opened a session that lists every profile, and bursts of guesses held both workers in the hasher.
**Layers:** sql `init_schema.sql`, `migrations/20261207_signin_attempts.sql`, model `signinAttempts.py`, request `psqlSigninReq.py`, `psqlManager.py`, view `session.py`, `app/settings.py`, `AGENTS.md`, `DECISIONS.md` D-024
**Verified:** Local Postgres 16 with the blueprint and both migrations. The second migration was applied twice. `python -m unittest tests.test_signin_rate_limit tests.test_session` passed with the PR #15 tests checked out. Gunicorn ran two workers behind nginx. Spoofed `X-Real-IP` and `X-Forwarded-For`, email case variants, and 20-request bursts were all refused after 3 attempts.
**Follow-ups:** B-008, B-009, B-010
