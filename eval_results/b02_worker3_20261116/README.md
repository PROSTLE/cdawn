# B02 Part 2, follow-up 1 (07 D85): three attempts at a slot protocol with no two drones in one slot at any tick (2026-11-16)

Third worker session, Windows 11 x86-64, `.venv`. The task: gate item 2 asserts at **every tick**,
at 30 % beacon loss, that no two drones fly the same slot, and `Harness.clashes` is zero. None of
the attempts below meets that, so **none is committed as code**. `cdawn/autonomy/conveyor.py` and
`tests/test_conveyor_protocol.py` stay as in `80124f2` (07 D81). The files here are the attempts as
they stood when each was stopped. They are evidence, not project code: they do not import cleanly
against the committed module, and pytest does not collect them.

All runs use the protocol harness of `tests/test_conveyor_protocol.py` on the `R_COMM` 50 chain of the
analyser (16 slots, period 65.6 s), heartbeat timeout 5 s, 1 Hz beacons.

| Attempt | Files | Rule | Result (the suite's 30 cases, every-tick check on) | Why it fails |
|---|---|---|---|---|
| 1. Caterpillar on the chain coordinate | `attempt1_caterpillar_conveyor.py` (module only; its harness was rewritten in place and not kept) | Each beacon carries the sender's position on the chain. A drone moves toward its slot, never within `R_SAFE + buffer` of the last heard position of the drone ahead, and never out of radio range of the member behind it. Distances in metres along `formation.slot_point` at mid-sweep | Fill and rotation correct with no loss. **Loss at slots 1, 7 and 8 fail**; 30 % not reached | Losing the gate drone partitions the line: the slot-2 drone is 73.5 m from the mast and the spare cannot hear it. When two drones' logs disagree about membership, the "drone ahead" is not the physically next one, and two drones came within **22.42 m** (`R_SAFE + buffer` 25 m). An earlier discrete form (move into a slot only when its holder says it has left) deadlocks at the apron: once the gate drone has moved on to slot 2, the drone waiting on the apron can no longer hear it |
| 2a. Derived `flood_s` | `attempt2_derived_flood_*` without the window rule (`SlotBook.effective`) | Keep D81 (fly the chain as it stood `flood_s` ago), but derive `flood_s` from the chain: the time within which news crosses `n_slots + 2` hops at the design loss, except with probability `policy.conveyor_flood_miss` (negative binomial; `attempt2_scenario.diff` adds `policy.conveyor_design_loss` 0.3 and `policy.conveyor_flood_miss` 1e-6). Gives **48 s** at 30 % loss (18 s at 0 %, 76 s at 50 %) | **29 of 30 pass**, every-tick check included. Fails: 30 % loss, seed 24 (slot 10 flown by two drones at t = 1296 s, after a loss at slot 8) | A lost drone leaves a radio gap (its two neighbours are two hops apart) until the inner side shifts, `flood_s` after the LEAVE. News made in that window (the next ENTRY on the step clock) cannot cross it, so one side applies the step `flood_s` after it and the other only when it hears |
| 2b. Derived `flood_s` + gap windows | `attempt2_derived_flood_conveyor.py`, `attempt2_derived_flood_test_conveyor_protocol.py` | 2a, and an event made while a lost drone's gap is open takes effect `flood_s` after the gap closes (`LEAVE.t + 2 flood_s`). A drone stays in its slot until its own exit takes effect, then climbs out still beaconing | **24 of 30 pass.** Fail: two lost at once, 30 % loss seeds 20, 21, 22, 24, and 300 s with losses. All 6 are two drones in one slot at some tick | The windows assume both sides of a gap know the same LEAVEs. With two adjacent drones lost, each side knows only its own neighbour's LEAVE, so the two sides delay different events. 30 % loss and the 300 s test fail as well; their mechanism was not traced |

What would decide it, for the reviewer (not tried):
- **Close the gap before anything else moves.** On a LEAVE the inner side should not wait `flood_s` to shift: the two drones next to the gap move toward each other at once, within radio range, as attempt 1 did. That cures the partition for one loss, which was the cause in 2a. Two adjacent losses still need the drones beyond both gaps to find each other.
- **Make the step clock wait.** No ENTRY takes effect while any LEAVE younger than `2 flood_s` is known. That is safe only if every drone knows every LEAVE, which is the same premise that failed in 2b.
- **Use the analyser's geometry.** If the whole line were within radio range of a neighbour two slots away, a single gap would never partition it. At `R_COMM` 50 the hop is 0.8 `R_COMM`, so two slots are 1.6 `R_COMM` apart. A hop of 0.5 `R_COMM` would do it, but it doubles the fleet (estimate).

Reproduce attempt 2b: copy the two `attempt2_*` Python files over `cdawn/autonomy/conveyor.py` and
`tests/test_conveyor_protocol.py`, apply `attempt2_scenario.diff`, then run
`python -m pytest -q tests/test_conveyor_protocol.py` (about 2 minutes).
