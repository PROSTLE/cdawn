---
name: cdawn-handoff
description: Close a C-DAWN work session so the next session, person or account can continue with no memory of this one. Use when the user says wrap up, hand off, stop for now, save progress, or before a long break or a context reset.
---

# Hand off

1. Finish or revert: no half-applied change. Tests must pass (`python -m pytest -q`) or the
   failing state must be described in STATUS with the reason.
2. Rewrite `docs/STATUS.md` in place (under 80 lines): date and commit; "Now" table (in progress,
   next, blocked and on what); what works and what does not, each with an evidence path; handoff
   notes for anything a newcomer would trip on (background jobs still running and where their
   output goes, machines, half-tested ideas).
3. Add the session's rows: `docs/06` §D for every check run, `docs/07` §3 for decisions and §4 for
   the change log, `docs/03` for new facts, status marks in `docs/05_PLAN.md`.
4. Results from batches that have not finished are not written as results. Say where they will
   land.
5. Commit with one line and a type prefix. Do not push unless the user asked.
6. Tell the user in three lines: what changed, what is next, what needs them.
