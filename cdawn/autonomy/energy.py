"""Return-energy model along the path a drone actually flies home (model M7, our procedure).

pos --(climb/descend to inbound layer)--> transit at v_ret to the OWN hold point --> drop to the hold
layer --> apron wait (reserve) --> cross to the OWN pad at landing speed --> descend to the pad.
Never the autopilot's RTL (home is the forest centre, S6). Shared by the onboard trigger and the GCS
planner so they can never disagree about how much battery "getting home" needs.
"""

from __future__ import annotations

import math

from ..models.energy import RotorPowerModel


def return_energy_j(power: RotorPowerModel, pos, pad, hold_xy, z_inbound: float, z_hold: float,
                    v_ret: float, descent: float, land_speed: float, reserve_s: float,
                    extra_climb_m: float = 0.0) -> float:
    """`extra_climb_m`: climb the terrain-following transit needs beyond the first climb to
    `z_inbound` (the onboard trigger measures it along the path; 0 over flat ground)."""
    extra = max(extra_climb_m, 0.0)        # climbed at the hover-and-climb rate bound used for the first climb
    e = power.weight_n * extra / power.climb_eff + power.hover * extra / max(descent, 0.1)
    climb = z_inbound - pos[2]
    if climb > 0:
        e += power.weight_n * climb / power.climb_eff + power.hover * climb / max(descent, 0.1)
    else:
        e += power.hover * (-climb) / max(descent, 0.1)
    d1 = math.dist(pos[:2], hold_xy)
    e += power.power(v_ret, 0.0) * d1 / v_ret          # budgeted power, floored at hover (07 D50)
    e += power.hover * max(z_inbound - z_hold, 0.0) / max(descent, 0.1)
    d2 = math.dist(hold_xy, pad[:2])
    e += power.power(land_speed, 0.0) * d2 / max(land_speed, 0.1)
    # descent with the slow final metres (agent: v = -min(descent, max(0.3, 0.5 dz)))
    dz = max(z_hold - pad[2], 0.0)
    t_desc = max(dz - 2 * descent, 0.0) / descent + 2.0 * math.log(max(min(dz, 2 * descent), 0.6) / 0.6) + 2.0
    e += power.hover * (t_desc + reserve_s)
    return e


def handoff_s(sc) -> float:
    """How long the autopilot's hand-off at the bottom of a landing takes (`vehicle.landing`: centring
    over the pad, then ArduCopter LAND; the uavsim runner flies it and the twin mirrors it, B02 1c).
    0 when the scenario has none. Every landing budget adds it (07 D80)."""
    lp = sc.opt("vehicle.landing", None)
    return 0.0 if not lp else float(lp["centre_s"]) + float(lp["autoland_s"])
