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
- [ ] B-006 [backend] Login has no throttle.
- [ ] B-007 [infra] Vulnerability scanning stays manual until automated discovery is wired up.

## Done

- [x] B-001 [sql] [infra] Migration files are a coding record. The manager does not apply them. Done 2026-12-01; see D-011, "The manager does not run migrations".
