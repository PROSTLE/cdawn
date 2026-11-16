"""Review of B02, second session (07 D79): how much dead time does the new approach tolerate?

The agents now approach a point at `safety.stop_speed`, computed with `vehicle.response_delay_s`.
Near the target that is a proportional approach with gain 1 / (tau + delay), so it depends on the
dead time being right. Here the agents keep the scenario's value (0.55 s) and only the twin's
airframe is given a longer one, as a loaded simulator or a real radio link would. Lone landing,
today's agent, `uavsim_forest_500`; the tool's own `twin_lone_landing`.

Run from the repository root:  python eval_results/b02_review2_20261116/approach_margin.py
"""
import dataclasses
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))

import twin_calibration as cal                                  # noqa: E402
from cdawn.autonomy.agent import AgentConfig                    # noqa: E402
from cdawn.autonomy.safety import SafetyConfig                  # noqa: E402
from cdawn.config import load_scenario                          # noqa: E402

PLANNED = load_scenario("uavsim_forest_500").num("vehicle.response_delay_s")


def pin(cls):
    orig = cls.from_scenario.__func__

    def from_scenario(c, sc):
        return dataclasses.replace(orig(c, sc), response_delay=PLANNED)
    cls.from_scenario = classmethod(from_scenario)


pin(AgentConfig)
pin(SafetyConfig)

print(f"agents plan with a dead time of {PLANNED} s; the twin's airframe has the one in the first column")
print("airframe dead time s | landing s | hand-off after s | hover mean m | within 1 m | stall before hand-off s")
for delay in (0.55, 0.7, 0.8, 0.9, 1.0, 1.2, 1.5):
    r = cal.twin_lone_landing({"vehicle": {"response_delay_s": delay}})
    f = lambda x, w, d: f"{x:{w}.{d}f}" if isinstance(x, (int, float)) else f"{'none':>{w}}"   # noqa: E731
    print(f"{delay:20.2f} | {f(r.get('landing_s'), 9, 1)} | {f(r.get('handoff_s'), 16, 1)} | "
          f"{f(r.get('mean_m'), 12, 2)} | {f(r.get('within_1m'), 10, 2)} | {f(r.get('descent_s'), 6, 1)}   landed={r.get('landed')}")
