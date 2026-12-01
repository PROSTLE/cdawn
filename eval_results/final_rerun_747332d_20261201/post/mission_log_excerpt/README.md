# Team Hackatoons (project C-DAWN) mission log

Written by our software on every run, with no manual step, in the JSON Lines form of the organisers'
`uavsim/docs/LOGGING.md` (meity_grand_challenge@1c84ba1:uavsim/docs/LOGGING.md).

| file | what it is |
|---|---|
| `mission.jsonl` | one JSON object per line; `kind` is `mission`, `report`, `comms` or `command` |
| `images/<id>.png` | for each `report`: the camera frame in which the reporting drone decoded the marker, unchanged |
| `images/<id>_marked.png` | the same frame with the marker's outline drawn; `marker_px` in the record gives its corners |

Every record has `sim_time`: simulated seconds. In `uavsim` it is the runner's clock (each drone's ArduPilot
`time_boot_ms`, the lock-step simulation clock) plus the median offset of the drones' camera header stamps to that
clock (tens of milliseconds); the mission start record names the source in `clock`. Records involving a drone carry
`vehicle`, its manifest name. Positions are world ENU metres, `{"enu": [x, y, z]}`. The GCS is `GCS`.

- `mission`: `event` `start`, then `end` (the run ran its course; `note` says why it stopped) or `abort` (stopped
  early; `note` gives the reason). The end record counts the records written (`records`).
- `report`: one per site we claim, written when the GCS decides the site is found, i.e. when the first report of
  that marker reaches it over our radio model. `marker_id` (ArUco id), `image` (path in this folder), `vehicle` (the
  drone that saw it), `vehicles` (the drones the report was relayed through, in relay order; empty if it went
  straight to the GCS), `route` (vehicle, relays, `GCS`), `position` (our estimate of the site), `detect_sim_time`.
- `comms`: every message our radio model delivered between our processes (each drone's software and the GCS),
  end to end: `from`, `to`, `type` (`telemetry`, `coverage`, `report`, `image`, `plan`, `candidate`, `canopy`),
  `summary`, `route` (every node it passed, store-and-forward included), `relays`, `latency_s`, `bytes`. Position
  beacons are broadcast every control tick; they are logged as one `type: beacon` record per drone per second,
  with `heard_by`. `channel: panel` marks a message the control panel passed directly (not over the radio).
- `command`: every MAVLink `COMMAND_LONG` sent to a drone (`fields.command` by name), and once per second per
  drone the last `SET_POSITION_TARGET_LOCAL_NED` setpoint with `sent_since_last_record`.

Read it with any JSON Lines reader, for example:

    python3 -c "import json,sys; [print(r['sim_time'], r['kind'], r.get('marker_id', ''), r.get('summary', ''))
                for r in map(json.loads, open(sys.argv[1]))]" mission.jsonl
