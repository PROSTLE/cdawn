# Draft — the 1 km forest query to Team PUSHPAK (send from the registered team-leader address)

Status: **draft, not sent** (2026-11-23). To: `pushpak_gc2026@aero.iitb.ac.in`. Urgent: the
autonomy freezes Wed 2026-11-25 and Stage 2 is due 2026-12-02. Send it on its own, or bring the
spoken version below to a 30-minute query slot (e-mail of 19 Nov). The earlier three-question draft
(`organiser_email.md`) is separate and still unsent. After sending, write the date in 07 §2 and
`docs/STATUS.md`; when an answer arrives, record it in 03 (S1, S29) and 00 §5.

Why we ask: `uavsim` commit `d7e9ca8` (2026-11-23 11:47 UTC, "increased forest size to 1km*1km")
makes the forest 1000 m × 1000 m with the GCS at x = −615 m, and the 500 m world is no longer in the
repository. That contradicts QA Q6 of 29 Oct (03 S29) and the QA quick-reference table ("Mission
area 500 x 500 m"). It came with no notice. Every `uavsim` flight we have was flown on the 500 m
world, and our line analyser finds no line it can fly on the 1000 m one at `R_COMM` 50 or 100.

---

**Subject:** [PUSHPAK GC1 Stage 2] Team Hackatoons — which forest size is Stage 2 judged on?

Dear Team PUSHPAK,

Today's `uavsim` update (commit `d7e9ca8`, "increased forest size to 1km*1km") enlarges the forest
to 1000 m × 1000 m and moves the GCS to x = −615 m. In the online session of 29 October (Q6) the
area was given as "500 m x 500 m in the simulation we provided, and not 1 km x 1 km", and we have
built and tested our Stage 2 system on that 500 m forest. Could you please confirm:

1. Is the Stage 2 submission judged on the 1000 m × 1000 m forest of the current `uavsim`, or on
   the 500 m × 500 m forest (`uavsim` up to commit `0875e3e`)? And which will the finale use?
2. If it is 1000 m: are the other limits unchanged (20 minutes endurance, 10 m/s, 100 m
   communication range, 10 s to report a POI to the GCS, 24 landing pads)? The farthest corner is
   now about 1.2 km from the GCS. Following the FAQ answer on infeasible combinations, may POIs
   found beyond the relay chain's reach be reported by store-and-forward, later than 10 s, if the
   system states this before the run?
3. With the deadline nine days away, may we submit runs on the 500 m forest as our main evidence
   and show the 1000 m forest as a scalability result?

Thank you,
Team Hackatoons

---

## Spoken version (for a query slot)

- Today's `uavsim` commit makes the forest 1 km; your Q6 on 29 Oct said 500 m, "not 1 km". Which
  one is Stage 2 judged on, and the finale?
- If 1 km: same 20 min, 10 m/s, 100 m range, 10 s report, 24 pads?
- Far corner is ~1.2 km out. Is store-and-forward past 10 s acceptable there, flagged before the run?
- Can our 500 m runs be the main evidence, with 1 km as a scalability result?

Write down the answer word for word and who gave it.
