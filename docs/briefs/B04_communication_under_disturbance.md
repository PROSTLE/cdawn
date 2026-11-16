# B04 · The conveyor line under every disturbance the evaluators can inject

Status: **open, starts when B02 is accepted** · written 2026-11-16 by the reviewer · plan steps
**W4.1–W4.7** in [05](../05_PLAN.md) (their rows hold the detail and the gates; this brief adds
order, what the conveyor changes, and the decisions already taken) · machine: **any** · scores:
communication resilience 25 %, fault recovery 15 %, relay and role management 20 % `[S48]`.

**Sketch, not yet a task (07 D91).** Written on 2026-11-16, before the conveyor had flown. It assumes brief B02 ends with the conveyor line passing its gate and with a repair rule; neither exists yet (07 D88, D89). **The reviewer who accepts B02 rewrites this brief against what B02 actually delivered**, or against the fallback if the kill criterion was applied, before a worker starts it. A worker handed this file unrevised stops and says so.

Read first: `CLAUDE.md`, `docs/STATUS.md`, 00 §4 and §8, B02's Result and review, 05 W4.
Files: the same ownership as B02 (`cdawn/autonomy`, `comms`, `twin`, `eval`, scenarios,
`scenarios/eval_profiles.yaml`). Not `cdawn/backends/uavsim/` (B05), not `web/` (B06).

## Why

The evaluators switch drones off, move a bit-error slider from 0 to 1 and change `R_COMM`,
`R_SAFE` and `T_MAX_BATTERY` while it runs `[S25][S26]`. "Connected at all times" is the nominal
requirement and outages are scored through downtime and recovery time `[S60]`. Only 6 of the 11
disturbance profiles have ever been batch-tested, and bit-error rates only to 1e-4.

## Order (do them in this order; each is useful alone)

1. **Every profile once** (half a day, before changing anything). Run the conveyor on all 11
   profiles of `scenarios/eval_profiles.yaml`, 3 seeds, `R_COMM` 50 and 100, with logs. Write the
   table of what breaks into `eval_results/w4_first_<yyyymmdd>/README.md`. This tells you where
   the time below should go; re-order steps 2–6 by what it shows, hard-constraint events first.
2. **W4.4 relay and link loss, and false alarms.** A lost link-chain drone and a lost search
   drone are the same repair step (B02); measure recovery for each slot position. The W2.1 runs
   had 8–12 false `drone_lost_detected` per run because the GCS predicted routes the radio model
   did not give: in the conveyor the expected route is the chain itself, so a drone is "lost"
   only when **its neighbours** stop hearing it. A cut link (W4.7) between two neighbours that
   are both alive must not launch a spare: the chain closes spacing or reroutes one slot over.
3. **W4.1, W4.2 bit errors.** Report text first in its own small packet, the image after; packet
   size and repetition that follow the delivery ratio the link itself measures; no MAC model.
   Produce the delivery curve for bit-error rates 1e-5 … 1e-1 and say plainly above which rate
   nothing passes. The chain's own control messages (beacons, steps) must survive too: at a rate
   where beacons fail, drones must hold their slots on the clock, not scatter.
4. **W4.3 no GCS** (`gcs_outage`). Rotation continues on the clock, launches by the pad rule,
   reports queue and drain in priority order when the GCS returns. No drone idles, nothing lands
   early.
5. **W4.5 interference and endurance.** Add a **late** `endurance_drop` (the limit falls after
   900 s, when drones have flown long) so the tolerated-overtime path runs in a batch (R01).
   Zero overtime sorties except those flagged tolerated, and those are reported apart.
6. **W4.6 emergency region and the end of the allotted time.** Gates in 05 and 00 §2: marked →
   first drone over it ≤ 60 s; every drone on its pad at the end.
7. **W4.7 packet loss and link cut as inputs**, as scenario commands the panel can call (B06).

## Gate

The gates of 05 W4.1–W4.7, plus: in the final batch of this brief (5 seeds × 11 profiles + the two
new ones × `R_COMM` 50 and 100, `eval_results/w4_<yyyymmdd>/`, with logs) **zero** collisions,
separation violations, geofence exits, flat batteries and non-tolerated overtime sorties, and
recovery ≤ 15 s at `R_COMM` 100 and ≤ 30 s at 50 for every single-drone loss.

## Decisions already taken

- No contention or MAC model, no ns-3 `[S63]`. Repetition and small packets are enough; block
  coding only if a day is left over (00 §8 row 14).
- A bit-error rate the evaluators set applies to our mission data on every link (00 §5 Q5). The
  swarm must stay safe with **no** data at all: slots on the clock, the energy backstop, landing
  by the apron rule.
- Never trade a hard constraint for delivery: a drone does not leave its slot to carry a report
  home while the chain can still deliver it late.

## Report back

`## Result`: the first-pass table, per step what changed and its gate, the bit-error curve, the
recovery-time table by slot position and range, what is still open. Status **done, awaiting
review**.
