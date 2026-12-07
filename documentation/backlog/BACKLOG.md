# Blank page — Backlog

Things noticed during work that were out of scope. Add an item the moment you notice it; do not fix it silently in an unrelated task. When resolved, move it to Done with the date and the changelog entry that closed it.

Tags: `[frontend]` `[backend]` `[sql]` `[docs]` `[infra]` `[test]`

Ids are `B-NNN`, monotonically increasing. Never reuse an id.

---

## Open

- [ ] B-002 [frontend] TypeScript stays on 6.0.3. TypeScript 7 is a new compiler, not a security fix.
- [ ] B-003 [backend] The Python image stays on 3.14. 3.15 is current; 3.14 remains in bugfix support through October 2027.
- [ ] B-004 [infra] Image tags stay readable patch tags. Digests are not pinned.
- [ ] B-005 [infra] nginx sends frame, content-type, and referrer headers. There is no Content-Security-Policy.
- [ ] B-007 [infra] Vulnerability scanning stays manual until automated discovery is wired up.
- [ ] B-008 [backend] Sign-in for an unknown email returns without running the hasher, so response time shows whether a profile exists. The rate-limit tests in PR #15 expect no hasher call for an unknown email, so a dummy hash needs a decision first.
- [ ] B-009 [infra] With a TLS proxy in front, nginx's `$remote_addr` is that proxy. Every visitor then shares one sign-in client bucket (D-024). A deployment behind a proxy needs `set_real_ip_from` and `real_ip_header` in `nginx.conf`.
- [ ] B-010 [test] `tests.test_session` sends one wrong password from `127.0.0.1` per run. A third run inside 15 minutes hits the client limit unless `signin_attempts` is emptied first.

## Done

- [x] B-006 [backend] Login has no throttle. Done 2026-12-07; see D-024 and "Sign-in attempts are limited per email and per client".
- [x] B-001 [sql] [infra] Migration files are a coding record. The manager does not apply them. Done 2026-12-01; see D-011, "The manager does not run migrations".
