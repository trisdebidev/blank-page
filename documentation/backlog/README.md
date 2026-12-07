# Blank page — Agent backlog

Running memory for humans and agents. Rules in `.cursor/rules/agent-backlog.mdc`.

| Location | Purpose |
|----------|---------|
| `YYYY-MM-DD/CHANGELOG.md` | What changed that day — one `##` entry per task, newest first within the day |
| `BACKLOG.md` | Cross-session follow-ups (`B-NNN`) |
| `DECISIONS.md` | Architecture decisions (`D-NNN`) |

## Day index

Newest first. Append new work to today's folder; create `documentation/backlog/YYYY-MM-DD/CHANGELOG.md` when the date rolls over.

| Date | Entries |
|------|---------|
| [2026-12-07](2026-12-07/CHANGELOG.md) | Failed sign-in takes the same time for unknown emails; Sign-in attempts are limited per email and per client |
| [2026-12-03](2026-12-03/CHANGELOG.md) | Secrets have no fallback; Stack review is written down; Prod Compose requires the secret and the database password; Public API is /api/v1 and the secure pins moved; Template has no local env file; Plain Compose starts the dev stack |
| [2026-12-01](2026-12-01/CHANGELOG.md) | Profile login replaces the database-password probe; Dev dependencies reload without an image rebuild; Endpoints live under api/views; Hello world shows the database login; Nginx config sits at the repo root; Tests stay off the psql module; The manager only calls request functions; The manager does not run migrations; Schema setup runs once per process; The connection script reads in one pass; Update and delete route the object they are given; The manager has one update and one delete; A missing profile returns at the end; Blueprint statements are one list; Shared SQL helpers sit on the psql module; Session ledgers |

## Entry template

```markdown
## Short title

**Area:** database | api | frontend | infra | docs
**What:** User-visible or contract-level description. Not the diff.
**Why:** The problem or request that motivated it.
**Layers:** sql init_schema.sql, model ..., request ..., view ..., urls.py, AGENTS.md
**Verified:** commands run, or `not run`
**Follow-ups:** BACKLOG item ids, or `none`
```

Do not repeat the date in the heading — the folder name is the date.
