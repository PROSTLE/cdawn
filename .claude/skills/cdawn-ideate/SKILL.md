---
name: cdawn-ideate
description: Generate and rank new ideas for the C-DAWN swarm entry in a disciplined way. Use when a gate has failed twice, a heavily weighted metric is still below target after its package, an organiser answer invalidates part of the plan, or the user asks for ideas, alternatives, or how to win.
---

# Ideate, then choose

1. **State the problem as a number.** Which metric, under which scored criterion (`docs/00` §2),
   measured where, against which target. If there is no measurement, get one first.
2. **Find the cause.** Read the trace or log of a failing run before proposing anything.
3. **Look before inventing.** `docs/08_BACKLOG.md` §3–§7 may already hold the idea with a source.
   Search the literature only for the specific cause; put new sources in 08 §6 as `R#`.
4. **Write at least three options**, including "do nothing" and the simplest thing that could
   work. For each: mechanism in two sentences, expected effect on the metric and why, cost in days,
   what it risks (a hard constraint? the organisers' rules? the frozen scope?), how it would be
   measured, and what result would kill it.
5. **Rank** by weight of the criterion × expected gain ÷ days, and reject anything that cannot be
   measured before the next checkpoint in `docs/05_PLAN.md` §2.
6. **Record every option** in `docs/08_BACKLOG.md` §7 as an `I#` with status "not promoted".
7. **Recommend one.** Promote it only by writing it into `docs/05_PLAN.md` as a step with a gate
   and a kill criterion and logging a `D#` in `docs/07`. Ask the user first if it costs more than a
   day, removes something, or needs an organiser answer.

Estimates are labelled estimates. Innovation is 5 % of the score: prefer the boring fix.
