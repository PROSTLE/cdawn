# Draft — questions to Team PUSHPAK (send from the registered team-leader address)

Status: **draft, not sent** (05 W0.1). To: `pushpak_gc2026@aero.iitb.ac.in`. After sending, write
the date in 07 §2 and `docs/STATUS.md`; when answers arrive, record them in 03 and 00 §5.
Numbering here → 00 §5: 1 → Q1 · 2 → Q2 · 3 → Q8 · 4 → Q3 · 5 → Q5 · 6 → Q6 · 7 → Q7 · 8 → Q9 · 9 → Q4.

---

**Subject:** [PUSHPAK GC1 Stage 2] Team C-DAWN — clarifications before submission

Dear Team PUSHPAK,

Thank you for the Stage 2 material and the 29 October session. We have nine short questions whose
answers decide how we package our submission. One line each is enough.

**Evaluation set-up**

1. We plan to submit our controller inside your Docker image (`meity_grand_challenge`), flying your
   `uavsim` forest scenario with ArduPilot SITL. Is that the configuration you will run, with a
   layout of your own? Separately: would a simulator of our own with a kinematic vehicle model
   (speed and acceleration limits, no attitude dynamics) count as capturing "the required physics"
   (session Q1)?
2. During your run, who switches a UAV off and changes parameters: you, through our control panel,
   or your own tools outside our software (for example stopping a vehicle's autopilot process)?
3. What is the allotted mission time, i.e. when does a scored run end, given that the last site
   appears at 30 minutes?

**Rules**

4. The brief mentions UAVs returning home for recharging. How long must a UAV stay on its pad
   before it may fly again with a full 20 minutes of endurance?
5. Is `R_COMM` the range of every link (UAV to UAV and UAV to GCS)? Does the bit-error-rate slider
   apply only to mission data between UAVs and the GCS, or also to the MAVLink telemetry and
   command link?
6. What position error still counts as a site being found?
7. FAQ answer 6 says "the operational area is 10 m × 10 m". Is that the landing area at the GCS?
   Is the transit between the apron and the forest inside the geofence?
8. How will a new emergency task be given to the swarm during a run: through our control panel, a
   file, or a message?

**Format**

9. Has the standardised log format been published? If so, where can we find it?

Thank you,
Team C-DAWN
