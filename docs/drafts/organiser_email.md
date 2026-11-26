# Draft — three questions to Team PUSHPAK (send from the registered team-leader address)

Status: **draft, not sent** (05 W0.1). To: `pushpak_gc2026@aero.iitb.ac.in`. After sending, write
the date in 07 §2 and `docs/STATUS.md`; when an answer arrives, record it in 03 and 00 §5.

Why only three (07 D48, D71): everyone has the same rules, and some gaps are probably left open on
purpose (the brief promises "hidden disturbances"). We ask only what the organisers themselves
promised to give or what is a fixed rule nobody can design around. Everything else in 00 §5 is
handled by taking the stricter reading, making it a parameter, and stating the assumption in the
report. The third question was added on 2026-11-16 (D71): any answer to it is safe for us, and it
settles whether handing in both simulators needs explaining. The fourth was added on 2026-11-23 (07 D214): their rules
say how to come back (fly to the spawn pose and land, never RTL) but not where a drone must end, and B12's
search drones land on an open-ground spot when the apron is busy. **The log-format question was dropped on 2026-11-24 (07 D241):** the organisers published `uavsim/docs/LOGGING.md` (03 S33, S71) and every run now writes it. **Nothing in the plan waits for a reply.**

---

**Subject:** [PUSHPAK GC1 Stage 2] Team Hackatoons — three clarifications

Dear Team PUSHPAK,

Three short questions before the Stage 2 submission:

1. The brief has UAVs returning home for recharging. How long must a UAV stay on its pad before
   it may fly again with a full 20 minutes of endurance? We currently assume 90 seconds and expose
   it as a parameter.
2. We plan to submit runs in your `uavsim` forest scenario as our primary result, and in the same
   Docker image our own simulator with the control panel as supporting evidence (many seeds, and
   live switching-off of UAVs and parameter changes at interactive speed). Is it acceptable to
   submit both, with `uavsim` as the one to be scored?
3. Must every UAV end the mission on its own launch pad? When the pads are busy with other UAVs'
   take-offs and landings, some of ours land at a free, pre-checked spot in open ground inside the
   geofence instead (flown there and landed normally, never RTL). Is that acceptable?

Thank you,
Team Hackatoons
