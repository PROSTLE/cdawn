# Fast refill of a lost line slot (2026-11-28/29)

Twin only: every number here is the twin's (CLAUDE.md §3 rule 1); no `uavsim` flight yet.

## Step 1: the trace (why the gate loss is never bridged, why entry 16 takes ~590 s)

Runs on `main` `fdce808`, flight A's layout (seed 1734979148), fleet 24, `fly_twin_combo.py --duration 4200`:
`trace_main/` (plain `main`) and `trace_diag/` (the same code with a temporary, uncommitted print of why each spare was
refused on each `bridge_none`; behaviour identical).

| Case | 07 D121 recovery (`main`) | Spares refused on each `bridge_none` (count over the run) |
|---|---|---|
| Q3 (R_COMM 100): entry 12 off at 900 s, gate link entry 24 off at 1500 s | never, never | entry 24: not on its pad ready 691 (outer-search pieces, charging, landing), **no relay layer in reach 145**, hole over 46, busy 38; **never a route-search failure**. Entry 12 likewise (106 no reach layer, 236 not ready, 29 route search found nothing) |
| entry 16 off at 900 s (R_COMM 50) | 591.9 s (`uavsim` flight 0c: 591.8 s) | spares 21 and 22 on their pads ready every try and refused **no relay layer in reach**; 19, 20, 23, 24 charging or out on outer-search pieces |

**Why no bridge goes out.** A bridge (07 D144) flies one separation (`R_SAFE` + buffer) *above* the hole and must keep
both chain neighbours within `bridge_reach_fraction` (0.95) × R_COMM. Both lines here space their drones at
`relay_spacing_fraction` 0.95 × R_COMM (the `conveyor_schedule` event: 47.5 m at 50, 95 m at 100). A point straight
above the slot is then always farther than 0.95 × R_COMM from a neighbour on station, so `bridge.plan` returns
`None` at its first test ("no layer keeps both neighbours in reach") for every spare that is free. It is not the apron,
not the spare already used and not the route search: the geometry of the bridge layer itself, on any line spaced at
the reach fraction. The rest of the time no spare is on its pad (B12/B15 outer search has most of them out).

**Why entry 16 takes ~590 s.** Nothing fills the slot, so the hole rides outward one slot per step (07 D97) until it
leaves the far end: slot 6 of 14 is 8 steps × 73.98 s = 591.9 s, exactly the measured recovery. The gate at R_COMM 100
would need 10–11 steps × 90.85 s ≈ 900–1000 s, longer than the 716 s from 1500 s to the line's end at 2216 s: "never".
In Q3 the first loss also reads "never" only because 07 D121 is "until every slot is held again", and the second loss
keeps the line short to its end.

**What follows.** Only a drone *in* the slot (at the search layer, on the slot's own schedule) can relay at 0.95
spacing, and only that counts for 07 D121 (drones in state `WORKING`). A drone in the slot is safe only where the lost
drone is known not to be there: a drone switched off from the panel (07 D145) flies the landing route the GCS itself
planned and holds in its checks; a drone only judged lost by silence (07 D146) may be alive with a dead radio and
still flying that slot, so it is never refilled in place.

## Step 3: paired gate, `main` `fdce808` vs fix `b4adbf8` (twin only), 2026-11-28

Full table: `gate_table.md` (`gate.py main_fdce808 fix_b4adbf8`). Its automatic verdict reads FAIL. Checked by hand:

- **Baseline event identity: PASS, 20 of 20.** `gate.py` flagged all 20 only because the start record carries the
  checkout's paths and wall clock (`wall_start_utc`, `scenario_sources`, `params_path`). With those left out, every
  event matches. `gate.py` still needs that fix.
- **Hard-constraint events: 0 everywhere** (seeded runs and Q runs, main and fix).
- **Recovery (twin, 07 D121):** 11 shorter, 9 the same, 0 longer. Of the 9 the same: 4 are excursion losses that both
  trees recover in 0 s, and 5 are line losses where no refill helped (R50 s7, R100 s7: no refill ordered; R50 s9, s10:
  a refill was ordered but landed no earlier than the hole riding out).
- **Q runs:** e16 591.9 -> 443.9 s, q3_b never -> 0.0 s (inside 10 s 6 -> 9). In q3_ab, the gate link is still
  "never" at 2400 s. Q1/Q2/Q4/Q5/Q6 are unchanged.
- **FAIL: sites found at R_COMM 50 `fail1` fell 9.70 -> 9.40** (inside 10 s rose 5.10 -> 5.40). The gate allows no
  cell to be worse, so it fails and **nothing is merged**. Next: find which seeds lose a site (likely a spare taken
  from outer search for the refill) and whether the refill should yield to a pending outer-search piece.
  Seeds that lose sites (R_COMM 50 `fail1`, twin): s1 9 -> 8, s10 10 -> 8.

## Step 4: two fixes and the gate again on `daca61f` (twin only), 2026-11-29

Why seeds 1 and 10 lost sites: both refills took the spare (uav_18, sysid 19) that flew outer-search piece 1 at 1331 s on
`main`. The later pieces then went out late with less search time and missed the sites they found on `main` (marker 3 in
seed 1; markers 9 and 4 in seed 10). 07 D213 already keeps one spare back from outer search, so a refill costs outer
search one drone for the refill's sortie (270–870 s).

- `daca61f`: a refill is ordered only if it holds its slot for at least one step (`min_cover_s` = the period). A shorter
  hold never makes the line whole sooner (07 D121 counts a period-long window as whole if every slot is held at any
  moment in it; R_COMM 100 seed 10's "0 s" came from 42 s on the slot) and only takes a spare. Seed 10: 8 -> 10 sites.
- `696554c`: in 20 more seeds (11–30), seed 26 passed at **6.0 m**. An outer-search piece launched from the pad beside
  a refill still 1.2 m up over its own pad: `bridge._Check.hits` skipped a planned route once its planned height was
  under 1 m, but the autopilot holds a lander near the ground after its planned descent. A planned route on the apron
  is now its whole column, as the schedule's own drones already were (`_Traffic`). Test
  `test_a_route_landing_near_the_ground_still_blocks_its_neighbours_pad` fails on the old check. Seed 26: 6.0 -> 25.0 m.

Gate on `daca61f`: `gate_table_daca61f.md` (R_COMM 50 `fail1` over seeds 1–30, everything else seeds 1–10):

- **0 hard-constraint events** in all 60 seeded flights and 8 Q runs; **undisturbed 20 of 20 event-identical**.
- 07 D121 recovery, R_COMM 50 seeds 1–30: 15 shorter (by 488 s on average), 15 the same, **0 longer**; mean 486 -> 242 s.
  R_COMM 100: 5 shorter, 5 the same, 0 longer. The same: no refill was possible in time, or the loss came on an
  outer-search trip (0 s on both).
- R_COMM 50 `fail1` (30 seeds): sites 9.87 -> 9.80 (seeds 1 and 24 lose one each), inside 10 s 4.73 -> 4.93, route to
  the mast 0.757 -> 0.780, detection-to-GCS median 113 -> 91 s. R_COMM 100 `fail1`: sites 9.80 -> 9.80, inside 10 s
  6.40 -> 6.60, route to the mast 0.781 -> 0.793.
- Q runs: none worse. Q3 gate link alone never -> 0.0 s (inside 10 s 6 -> 9); entry 16 591.9 -> 443.9 s; **Q3 with both
  losses still never**: the gate-link refill is ordered at 1511 s, but its first clear route launches at 2184 s and is on
  the slot after the line's end (2216 s). The apron has gaps (an outer-search piece launched at 1602 s), so the route
  beyond the take-off is what is blocked; not traced yet.
- `gate.py` reads FAIL on the letter of three items: sites at R_COMM 50 `fail1` (−0.07 a flight), losses no refill could
  shorten, and Q3 with both losses.

## Step 5: merged to `main` (2026-11-29, the user's decision)

Rebased onto `main` `61f011c` as `a1afdd2`, `c3f8e24`, `7d8cfb9`. Since `fdce808`, `main` changed only the mission log,
recorder and runner start record (07 D258), no flying code, so the gate above holds for the rebased code.

- Full pytest and `tools/verify_all.py` on `7d8cfb9`: `pytest_7d8cfb9.txt`, `verify_all_7d8cfb9.txt`.
- Q3's twin dry run re-run on `7d8cfb9` (`q_merged_7d8cfb9/`): number for number the same as on `daca61f`.
  Victims from the `applied` field: `uav_11` / `gimbal_11` (entry 12, search slot 6.09) at 900 s and `uav_9` /
  `gimbal_9` (entry 24, gate link) at 1500 s. Refills: `bridge_ordered` with `refill` true at 911 s (`uav_17`, launch 965 s)
  and 1511 s (`uav_20`, launch 2184 s, after the line's end, so the gate link still reads never).
- Records kept here: the seeded flights' JSON summaries and the Q runs' `twin_*.json`; the per-run event logs
  (`twin_logs_*`, `trace_main/`, `try3/`) stay local and replay bit for bit from seed and commit (07 D39).
