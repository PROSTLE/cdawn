# B14-6: takeover version 3 (08 I45, 07 D234) — gate passed in the twin (2026-11-26)

Twin only (macOS arm64, `uavsim_forest_1000`, varied seeds, fleet 24 unless stated). **Nothing here has flown in
`uavsim`.** Branch `b14-takeover3` (from `b14-takeover2` with `b14-pivot-line` merged: 07 D232's runner-stall fixes, and
07 D228 already in). The takeover is behind `policy.takeover`, **off by default**. Every table is recomputed from the raw
`events.jsonl` / `judge.jsonl` by `gate_table.py` (standard library; `../b14_takeover2_20261125/gate_table.py` with
named columns and the closest pair on both sides). Raw logs stay on the development Mac (`runs/` is gitignored): every
flight replays from its seed and commit. The scripts run from the repository root with the flight worktrees beside it
(`../cdawn_to3_fly_59239f8`, `../cdawn_to3_fly_32a07ba` and `../cdawn_to3_ref5439`, detached at those commits).

| file | what it is |
|---|---|
| `run_v3.sh` | one batch (given seeds, ranges, profiles, overrides) through `../b14_takeover2_20261125/fly.py`, 8 at a time |
| `run_rest.sh`, `run_rest.log` | switch-on gate (fail1, fail3), switch-off R_COMM 50 relay_loss, identity, generality on v3 and on `5439ba7` |
| `run_off.sh`, `run_off.log` | the rest of the switch-off gate cells on `59239f8` |
| `run_carry.sh`, `run_carry.log`, `same_flights.py`, `carry_32a07ba/`, `carry_32a07ba.md` | `32a07ba` (the surplus from its roles and `policy.takeover_outer_spares`) against `59239f8` (a bare 3), switch on |
| `v3_59239f8/`, `v3_59239f8_relay_loss.log` | switch on, `59239f8`: fail1, fail3, relay_loss; R_COMM 50 and 100; seeds 1–20 (120 flights) |
| `off_59239f8/` | the same 120 flights with the switch off |
| `gate_on_off_59239f8.md` | **the gate table**: on against off, same commit and seeds (07 D228 and D232 drop out) |
| `gate_vs_5439ba7.md` | the second table: v3 against `5439ba7` (the code under the `uavsim` flights; reference records of B14-5) |
| `identity_59239f8/`, `identity_59239f8.md` | 20 undisturbed flights (baseline, R_COMM 50 and 100, seeds 1–10) switch on against off: **20 of 20 event-identical** |
| `gen_59239f8/`, `gen_ref_5439ba7/`, `gen_vs_5439ba7.md` | generality: R_COMM 75 (fleet 24) and fleet 20 at R_COMM 100; fail1 and relay_loss; seeds 1–5; v3 and `5439ba7` |
| `outer_spares.py`, `outer_spares.txt` | which spares the outer search gives a piece to on `5439ba7` (why the brief's literal rule allows no takeover) |
| `free_spares.py`, `free_spares.txt` | estimate: spares not on an outer piece when a hole is first left unbridged (why no takeover at R_COMM 75 or fleet 20) |

## The rule (07 D234)

The brief's rule, "a takeover may use only a spare that the outer search never assigns a piece to during the whole
mission", allows no takeover anywhere: the outer search (07 D223, D226) has no fixed assignment, and in the reference
flights on `5439ba7` it gives a piece to every spare, uav_18–23 at R_COMM 50 (58 of 80 flights all six) and uav_14–23
at R_COMM 100 (39 of 90 all ten, the rest nine or fewer) (`outer_spares.txt`). Built instead: **with an outer search, a
takeover takes a spare only while the free spares number at least the takeover's own drone + 07 D213's bridge reserve
+ `policy.takeover_outer_spares` (1)**, so one free spare stays for the bridge reserve and one for the outer search.
Among them it takes the highest sysid, the spare `residual.Planner._order` tries last. "Free" is v2's test: on its pad,
ready, heard, no battery fault, no outer order, no bridge. No R_COMM, R_SAFE, battery or fleet value is in the rule:
it counts drones. In `59239f8` the sum was written as a bare 3; `32a07ba` writes it from the two role constants
(`gcs.TAKEOVER_OWN_SPARES`, `gcs.BRIDGE_RESERVE_SPARES`) and the policy key, and flies identically (below).

## Gate table: switch on against switch off, `59239f8`, seeds 1–20 (twin)

| R_COMM | profile | sites found off → on (worse / better) | inside 10 s off → on (worse / better) | reconnect after a lost link drone, off → on (median) | takeovers | hard-constraint events off / on |
|---|---|---|---|---|---|---|
| 50 | fail1 | 8.25 → 8.25 (0 / 0) | 5.05 → 5.05 (0 / 0) | 440 → 440 s | 0 | 0 / 0 |
| 50 | fail3 | 7.20 → 7.20 (0 / 0) | 4.40 → 4.40 (0 / 0) | 724 → 724 s | 0 | 0 / 0 |
| 50 | relay_loss | 8.65 → 8.65 (0 / 0) | 3.55 → 3.55 (0 / 0) | 894 → 894 s | 0 | 0 / 0 |
| 100 | fail1 | 9.50 → 9.55 (0 / 1) | 6.35 → 6.75 (0 / 4) | 530 → 107 s | 9 | 0 / 0 |
| 100 | fail3 | 9.35 → 9.25 (2 / 0) | 5.85 → 6.30 (0 / 5) | 653 → 359 s | 15 | 0 / 0 |
| 100 | relay_loss | 9.45 → 9.50 (0 / 1) | 5.10 → 6.40 (0 / 12) | 832 → 96 s | 15 | 0 / 0 |

- **R_COMM 50:** all 60 flights identical in sites, reports and reconnect; no takeover ordered.
- **R_COMM 100:** reconnect down in every cell, reports inside 10 s up in every cell, sites 0.10 lower in `fail3`
  (gate: no lower than off − 0.2). The two lost sites (seeds 4 and 9): the takeover took uav_22 (683 s, 969 s); with
  the switch off uav_22 flies the outer search's second-round piece (07 D226) at 1128–1148 s; with it on that piece
  waits for uav_23 (1234 s), and one site reported in the off flight is not reported.
- **Separation:** no takeover drone came closer than **25.00 m** to another airborne drone in take-off, on its entry or
  home (39 takeovers; every one listed in `gate_on_off_59239f8.md`). Closest pair in any flight 22.71 m on both sides (the
  line's gate at R_COMM 100); longest sortie 1174.6 s. These are twin numbers: separation is proven only in `uavsim`.

## Second table: v3 against `5439ba7`, seeds 1–20 (twin; `gate_vs_5439ba7.md`)

Identical to the table above except R_COMM 50 relay_loss: 8.70 → 8.65 sites and 3.60 → 3.55 inside 10 s, both from
seed 4 (9/3 → 8/2). The switch-off flight on `59239f8` loses the same site (8/2), so that loss comes from the merged
code (07 D228, D232), not from the takeover. Reference sides at R_COMM 100 equal the switch-off sides to two decimals
(route to the mast within 0.001).

## Generality (twin, seeds 1–5; `gen_vs_5439ba7.md`)

| case | profile | sites found `5439ba7` → v3 | inside 10 s | takeovers | hard-constraint events |
|---|---|---|---|---|---|
| R_COMM 75, fleet 24 | fail1 | 8.20 → 8.20 | 7.00 → 7.00 | 0 | 0 / 0 |
| R_COMM 75, fleet 24 | relay_loss | 8.40 → 8.40 | 5.40 → 5.40 | 0 | 0 / 0 |
| R_COMM 100, fleet 20 | fail1 | 9.00 → 9.00 | 6.60 → 7.00 | 0 | 0 / 0 |
| R_COMM 100, fleet 20 | relay_loss | 9.00 → 9.00 | 5.40 → 5.80 | 0 | 0 / 0 |

No lost sites and no takeover. At R_COMM 75 the line holds 21–22 drones and leaves 2–3 spares; with fleet 20 at
R_COMM 100 there are 5–6 spares, and all but 0–2 are on outer pieces when the hole opens (`free_spares.txt`, an estimate
from events that leaves out the pad, battery and roster checks). The rule sees no surplus, and leaves the spares to the
outer search. The rise in reports inside 10 s with fleet 20 cannot come from a takeover (none flew); the two commits
differ by the merged 07 D228 and D232.

## Identity and carry-over

- 20 undisturbed flights, switch on against off: 20 of 20 event-identical (`identity_59239f8.md`).
- `32a07ba` against `59239f8`, switch on: **9 of 9 event-identical** (`carry_32a07ba.md`): R_COMM 100 relay_loss seeds
  4–8 and fail3 seed 5 (7 takeovers), R_COMM 50 relay_loss seeds 1–3 (none). The gate's numbers hold for `32a07ba`.
