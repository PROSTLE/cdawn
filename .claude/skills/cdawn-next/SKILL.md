---
name: cdawn-next
description: Pick up the next piece of work on the C-DAWN swarm entry: read the live status, find the current work package, do its next step, verify, record, commit. Use when the user says continue, next, keep going, what now, or starts a session without a specific request.
---

# Do the next step of the plan

1. Read `docs/STATUS.md` and the package it names under "Now" in `docs/05_PLAN.md`. Read only the
   docs that package cites.
2. Check reality first: `git log -5 --oneline`, `git status`, and that the files the step names
   exist. If STATUS is stale, fix STATUS before anything else.
3. If the step needs a machine you are not on (for example `ubuntu` for the organisers'
   simulator), say so in one line and take the next step that runs here.
4. State in two lines what you will do and which gate proves it. Then do it: the smallest change
   that moves the gate.
5. Run the gate. Long batches go in the background; keep working on the next independent step.
6. Record in the same commit: `docs/STATUS.md`, a row in `docs/06` §D with the evidence path, a
   row in `docs/07` (a `D#` if a decision was made), `docs/03` if a fact was learned, and the step's
   status mark in `docs/05_PLAN.md`.
7. Commit: one line, type prefix, no mention of AI (CLAUDE.md §6).
8. If the gate failed twice, stop and use `cdawn-ideate`. If the gate passed and it closes a
   package, use `cdawn-review` before marking the package done.

Never mark a step done without evidence on disk. Never report a number that is not in a log.
