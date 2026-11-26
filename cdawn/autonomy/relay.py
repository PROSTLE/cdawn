"""Elastic relay spine and feasibility analysis (model M6) — our design.

Reachability tether (model M4): a detection made at distance d beyond the connected network can
still reach the GCS within the deadline if the drone can fly back into range in time:

    band = v_max * (T_report - t_confirm - t_margin)          (>= 0)
    a searcher may work up to R_COMM + band from the nearest backbone node.

Backbone: greedy Steiner approximation. Anchors (work-region centres) sorted by distance from the
GCS; each anchor not yet within `reach` of the backbone is joined to its nearest backbone node by
relay slots spaced `spacing` apart. Every distance here comes from live parameters and config.
"""

from __future__ import annotations

import math
from dataclasses import dataclass


def tether_band_m(v_max: float, t_report: float, t_confirm: float, t_margin: float) -> float:
    return max(0.0, v_max * (t_report - t_confirm - t_margin))


@dataclass
class Slot:
    key: str
    x: float
    y: float
    parent: int            # index in the backbone list (0 = GCS)


def plan_backbone(gcs_xy: tuple[float, float], anchors: list[tuple[float, float]],
                  spacing: float, reach: float) -> list[Slot]:
    nodes: list[tuple[float, float]] = [gcs_xy]
    slots: list[Slot] = []
    order = sorted(anchors, key=lambda a: math.dist(a, gcs_xy))
    for a in order:
        k_best = min(range(len(nodes)), key=lambda k: math.dist(nodes[k], a))
        b = nodes[k_best]
        d = math.dist(a, b)
        if d <= reach:
            continue
        n = math.ceil((d - reach) / spacing)
        ux, uy = (a[0] - b[0]) / d, (a[1] - b[1]) / d
        parent = k_best
        for i in range(1, n + 1):
            p = (b[0] + ux * spacing * i, b[1] + uy * spacing * i)
            nodes.append(p)
            slots.append(Slot(key="", x=p[0], y=p[1], parent=parent))
            parent = len(nodes) - 1
    for i, s in enumerate(slots):
        s.key = f"R{round(s.x / max(spacing, 1)):+d}{round(s.y / max(spacing, 1)):+d}_{i}"
    return slots


def feasibility(extent, gcs_xy, r_comm: float, band: float, spacing: float, fleet: int,
                t_max_s: float, mission_s: float, transit_speed: float, swap_s: float) -> dict:
    """Plain-numbers answer to "can this fleet keep the whole area within the report deadline?"."""
    x0, x1, y0, y1 = extent
    corners = [(x0, y0), (x0, y1), (x1, y0), (x1, y1)]
    far = max(math.dist(c, gcs_xy) for c in corners)
    reach = r_comm + band
    chain = max(0, math.ceil((far - reach) / spacing))
    cycle = t_max_s + swap_s
    transit = far / max(transit_speed, 0.1)
    duty = max(0.05, (t_max_s - 2 * transit) / cycle)       # fraction of time a drone is on task
    sustained_on_task = fleet * duty
    feasible_full = sustained_on_task >= chain + 1
    return {"farthest_point_m": round(far, 1), "reach_m": round(reach, 1),
            "relays_for_farthest_point": chain, "fleet": fleet,
            "duty_fraction": round(duty, 3), "sustained_on_task": round(sustained_on_task, 1),
            "full_area_reachable_simultaneously": bool(feasible_full),
            "rotation_required": bool(mission_s > t_max_s),
            "note": ("OK: the fleet can hold a spine to the farthest point and still search"
                     if feasible_full else
                     "INFEASIBLE to hold the whole area within the deadline at once: the swarm "
                     "searches a moving frontier and reports the rest by store-and-forward")}


def conveyor_feasibility(sc, manifest, r_comm: float, r_safe: float, t_max_s: float, fleet: int | None = None) -> dict:
    """The conveyor line's analyser in plain numbers (07 D63; B02 step 7, 07 D121): `formation.design` and
    `formation.step_timing` for the live parameters and the fleet, the same functions the drones fly by, so
    the estimate (`tools/conveyor_estimate.py`, `tools/sweep_line_estimate.py`) and the code cannot disagree.
    Search and link slots, airborne drones, rotation period, the fleet the line needs, the share of the width
    it covers, what stopped it being wider (`apron`, `fleet`, `battery...`), and whether its step can be timed."""
    from . import formation as fm
    inp = fm.inputs_from_scenario(sc, manifest, r_comm, r_safe, t_max_s, fleet)
    ch = fm.design(inp)
    if not (ch.feasible and fm.step_timing(ch, inp).ok):         # 07 D222, B14: the band or pivot the drones fall back to
        banded = fm.fit_partial(inp)
        if banded is not inp:
            inp, ch = banded, fm.design(banded)
    if not ch.feasible:
        return {"mode": "conveyor", "feasible": False, "reason": fm.refusal(inp, fm.spacing_fallback(sc)),
                "search_slots_full": ch.n_search_full}
    return feasibility_of(ch, fm.step_timing(ch, inp), inp, fleet if fleet is not None else len(manifest.vehicles))


def feasibility_of(ch, tm, inp, fleet: int) -> dict:
    """`conveyor_feasibility`'s numbers for a line already designed (`ch`, its `tm` and `inp`): the runner logs the
    line the GCS flies without running the analyser again (brief B06 U13 (f), 07 D166)."""
    from . import formation as fm
    return {"mode": "conveyor", "feasible": bool(tm.ok), "reason": ch.reason or ("" if tm.ok else tm.reason),
            "search_slots": ch.n_search, "search_slots_full": ch.n_search_full, "link_slots": ch.n_link,
            "airborne": ch.n_slots, "period_s": round(ch.period_s, 2), "fill_period_s": round(tm.fill_period_s, 2),
            "fleet_needed": ch.fleet_needed, "fleet": fleet,
            # 07 D209, D210: the R_COMM the line was built for (above the live one when no line flew there) and its
            # longest hop, so the panel can say when hops are longer than the live range
            "built_for_r_comm_m": round(inp.r_comm_m, 1), "max_hop_m": round(ch.max_hop_m, 2),
            "covered_fraction": round(ch.covered_fraction, 4), "apron_mode": ch.apron_mode,
            "sortie_s": round(ch.sortie_s, 1), "pass_s": round(ch.pass_s, 1), "timed": bool(tm.ok),
            # for the console's situation report (cdawn/server/sitrep.py reads these two)
            "full_area_reachable_simultaneously": bool(ch.covered_fraction >= 1.0 - 1e-9),
            "split": bool(ch.split), "sweep_mps": round(fm.sweep_speed(ch, inp), 2),
            # 07 D222 (branch forest-1km): the strip of the sweep axis the line sweeps when no line flies over the whole
            # area (None: the whole area); `covered_fraction` is then a share of the area, the rest left to B12's sweep
            "sweep_band": None if inp.sweep_band is None else [round(float(x), 1) for x in inp.sweep_band],
            # brief B14: a line turning about a pivot near the GCS (None: a straight line)
            "pivot": None if not ch.pivot else {"xy": [round(float(v), 1) for v in ch.pivot_xy],
                                                "half_angle_deg": round(math.degrees(ch.pivot_theta), 1),
                                                "ray_m": round(ch.pivot_ray_m, 1)},
            "note": ((f"pivot line: {ch.n_link} link + {ch.n_search} ray slots turning +-{math.degrees(ch.pivot_theta):.0f} "
                      f"deg about ({ch.pivot_xy[0]:.0f}, {ch.pivot_xy[1]:.0f}), {ch.covered_fraction:.0%} of the area, "
                      f"fleet needed {ch.fleet_needed}: finds outside it are reported by store-and-forward")
                     if ch.pivot else (f"conveyor chain of {ch.n_slots} slots, split between arm and line with the sweep (07 D133): "
                      f"{ch.n_link} link + {ch.n_search} search slots at the sweep's ends, more in between, "
                      f"{ch.covered_fraction:.0%} of the area, sweep {fm.sweep_speed(ch, inp):.1f} m/s, "
                      f"fleet needed {ch.fleet_needed}") if ch.split else
                     f"conveyor line: {ch.n_link} link + {ch.n_search} of {ch.n_search_full} search slots, "
                     f"{ch.covered_fraction:.0%} of the width, fleet needed {ch.fleet_needed}"
                     + ("" if not ch.reason else f", limited by {ch.reason}")
                     + ("" if inp.sweep_band is None else
                        f"; it sweeps only the band {inp.sweep_band[0]:.0f}..{inp.sweep_band[1]:.0f} m "
                        f"({ch.covered_fraction:.0%} of the area): finds outside it are reported by store-and-forward"))}
