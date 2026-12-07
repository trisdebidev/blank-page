## Failed sign-in takes the same time for unknown emails

**Area:** api
**What:** `POST /api/v1/session/` now runs the password hasher on the submitted password for an unknown email or an empty stored hash, checking it against a dummy hash. Before, those sign-ins returned in about 1 ms and a wrong password on a real profile took about 300 ms, which showed which emails are registered. The 401 status and body are unchanged.
**Why:** Account enumeration through response timing.
**Layers:** request `psqlAuthReq.py` (`_dummy_hash`, `_password_matches`, `authenticate`), `AGENTS.md`, `DECISIONS.md` D-024
**Verified:** With PR #14's `tests.test_signin_enumeration` applied, it fails 2 of 3 tests before the fix and passes 3 of 3 after it. `tests.test_session` passes. An uninstrumented timing probe against local Postgres 16 shows about 315 ms medians for registered, unknown, empty-hash, unusable, and malformed-hash emails.
**Follow-ups:** B-006 (no login throttle) still applies.
