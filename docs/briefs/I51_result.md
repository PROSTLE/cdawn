# I51 result: connectivity-aware outer search — killed

2026-11-25 · branch `b14-outer-link` (cut from `b14-pivot-line` `d8d99c7`) · **twin only, nothing flown in `uavsim`** ·
decisions 07 D229, D230 · options 08 I51–I56 · evidence `eval_results/b14_outer_20261124/` (README, `gate_table.md`).

## The task and its gate

Get more outer-search reports to the GCS inside 10 s, or shorten late ones, without losing sites. Gate (twin, against
`5439ba7`; R_COMM 50 seeds 1–10, R_COMM 100 seeds 1–5; `baseline` and `fail1`):

- one range gains ≥ 0.5 reports inside 10 s per flight, or halves its median late-report wait;
- neither range loses more than 0.3 sites or any reports inside 10 s;
- 0 hard-constraint events.

## Verdict

**Missed by every variant. Kill applied:** I51 is closed, and both scenario switches (`policy.residual_rendezvous`,
`policy.residual_in_range`) stay off. With them off the code flies exactly as the baseline: two flights checked, every
metric identical (`off_ef85a33/`). No fresh-seed run was needed, since the last variant missed on the first seeds.

## What was tried (30 twin flights each, change against the baseline)

| variant | R_COMM 50: sites / inside 10 s (baseline, `fail1`) | R_COMM 100: sites / inside 10 s (baseline, `fail1`) | median late wait 50 / 100 (s) |
|---|---|---|---|
| baseline `5439ba7` | 8.60, 8.50 / 5.50, 5.00 | 9.80, 9.80 / 7.80, 6.20 | 342 / 185 |
| rendezvous, gap 120 s (`c03894d`) | 0.00, 0.00 / 0.00, **−0.30** | 0.00, 0.00 / **+0.40, +0.40** | 342 / 201 |
| **rendezvous, gap 60 s + pad-landing guard (`ef85a33`, last variant)** | 0.00, 0.00 / 0.00, **−0.30** | 0.00, 0.00 / **+0.40, +0.40** | 342 / 201 |
| in-range lane order (`c03894d`) | **−0.20, −0.30** / +0.10, +0.10 | 0.00, 0.00 / −0.40, 0.00 | 331 / 195 |
| both | 0.00, 0.00 / +0.10, −0.20 | 0.00, 0.00 / −0.60, −0.20 | 406 / 194 |
| rendezvous with 20 % battery held back (`92d915e`, 7 flights, stopped) | about −1.5 sites | — | — |

The waits in the last column are for the baseline profile. 0 hard-constraint events in every flight. The closest pair
is unchanged (25.00 m at R_COMM 50, 22.77 m at 100). Route to the mast with rendezvous: 0.827 / 0.771 → 0.822 / 0.735 at
R_COMM 50 and 0.792 / 0.740 → 0.793 / 0.740 at 100.

## What worked

- **Rendezvous at R_COMM 100:** +0.40 reports inside 10 s on both profiles, worse on no seed, no site lost. It falls
  short of the +0.5 the gate asks.
- The planning stays fair: the GCS plans each meeting from the schedule and route-checks it against every drone and
  route. Every value comes from R_COMM, R_SAFE, the speeds, the battery and the schedule; no metres are coded.

## What didn't, and why

- **Too few meetings.** A piece's spare battery fits one meeting, so gap 60 s and 120 s fly identical routes. Holding
  battery back for more meetings cost about 1.5 sites a flight.
- **Fault cost at R_COMM 50.** Rendezvous lengthen outer flights, so fewer drones are back on their pads when a lost
  drone's later line turns are handed over. Seed 9 left one line turn (entry 33) unflown. With the same drone lost on
  both sides (`fly_pinned.py`) the route to the mast still fell 0.80 → 0.62. The pad-landing guard in `ef85a33` did not
  change this.
- **Geometry at R_COMM 50.** Report reach is 42.5 m, while the outer lanes lie 0–500 m beyond the farthest point the
  line's tip reaches. Even the best lane order keeps at most 0–7 % of search time in reach (one piece 18 %).
- **In-range order.** The probe bound was 5–29 % of search time in reach at R_COMM 100 with no launch delay, but in flight
  the order lost sites at 50 and gained no on-time reports at 100. Phasing launches with the ray (I54) needs 30–340 s of
  idle time per piece and was not built.

## Found on the way (not part of the kill)

On the baseline code `residual.plan` takes 1.8–6.6 s wall per order at R_COMM 100, with GCS steps of 6–9 s. In `uavsim`
that can stall the runner (07 D178). Recorded as 08 I55 and needs its own fix before the pivot line flies in `uavsim`.
