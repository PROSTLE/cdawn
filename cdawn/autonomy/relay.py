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
