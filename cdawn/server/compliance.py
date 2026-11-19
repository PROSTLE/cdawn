"""The five compliance lights under the map (brief B06 step 4, W7.3, 11 §4.2): every hop ≤ `R_COMM`, separation ≥
`R_SAFE`, longest sortie ≤ `T_MAX_BATTERY`, inside the geofence, last report inside the deadline, each with its live
number.

The twin's lights take separation, geofence, sortie and reports from `cdawn/eval/metrics.py`'s `LiveMetrics` (the same
counters the batch reports, so a light's number equals metrics.py's for the same log); a sortie still flying counts
with its time so far. In `uavsim` the lights read the runner's log only and say "our telemetry": the judges' numbers
come from the pose log afterwards (`tools/uavsim_bag_check.py`). The hop light is the console's own: the longest link
on the route tree as the radio measured it when it joined the pair (the radio only joins nodes within `R_COMM`, so a
red hop light means the log disagrees with the radio model). Measured from positions sampled after the drones moved,
the same links read up to 0.14 m over `R_COMM` (B06 step 4: 50.14 m at 50, 100.11 m at 100), which is why the link's
own distance is used.
"""

from __future__ import annotations

import math


def light(key: str, label: str, ok: bool | None, value: str, detail: str = "", **num) -> dict:
    """One light; `num` carries the raw numbers behind `value` (for the gate's comparison with metrics.py)."""
    return {"key": key, "label": label, "ok": ok, "value": value, "detail": detail, "num": num}


def longest_hop(links: list, pos: dict) -> tuple[float | None, tuple | None, str]:
    """The longest link on the route tree, m. A link `[a, b, pdr, on_route, dist]` carries the distance the radio
    measured when it joined the pair (the twin's `Edge.d`); a link logged without it (`uavsim` before B06's second
    request to B05) is measured between the logged positions, which may be up to one step's travel later."""
    best, pair, src = None, None, ""
    for ln in links or []:
        a, b, _pdr, on_route = ln[:4]
        if not on_route:
            continue
        if len(ln) > 4 and ln[4] is not None:
            d, how = float(ln[4]), "the radio's own link distance"
        elif pos.get(a) is not None and pos.get(b) is not None:
            d, how = math.dist(pos[a], pos[b]), "measured between logged positions"
        else:
            continue
        if best is None or d > best:
            best, pair, src = d, (a, b), how
    return best, pair, src


def lights(*, r_comm: float, r_safe: float, t_max_s: float, deadline_s: float, hop: tuple, min_sep: float | None,
           sep_events: int, longest_sortie_s: float, sortie_events: int, fence_exits: int, outside_now: int,
           last_img_s: float | None, in_deadline: int, images: int, source: str) -> list[dict]:
    """The five lights. `source`: "metrics.py" (twin) or "our telemetry" (uavsim)."""
    h, pair, how = hop
    out = [
        light("hop", "Every hop ≤ R_COMM", None if h is None else h <= r_comm + 1e-6,
              "no route" if h is None else f"{h:.1f} m of {r_comm:.0f}",
              "" if pair is None else f"longest: {pair[0]}–{pair[1]} · {how}", hop_m=h),
        light("sep", "Separation ≥ R_SAFE",
              sep_events == 0 and (min_sep is None or min_sep >= r_safe - 1e-6),
              "–" if min_sep is None else f"{min_sep:.1f} m of {r_safe:.0f}",
              f"closest airborne pair so far · {sep_events} below R_SAFE · {source}",
              min_sep_m=min_sep, events=sep_events),
        light("sortie", "Longest sortie ≤ T_MAX_BATTERY", sortie_events == 0 and longest_sortie_s <= t_max_s + 1e-6,
              f"{longest_sortie_s / 60:.1f} of {t_max_s / 60:.0f} min",
              f"including sorties still flying · {sortie_events} over the limit · {source}",
              longest_s=longest_sortie_s, events=sortie_events),
        light("fence", "Inside the geofence", fence_exits == 0 and outside_now == 0,
              f"{fence_exits} exit{'s' if fence_exits != 1 else ''}",
              f"{outside_now} outside now · {source}", exits=fence_exits, outside_now=outside_now),
        light("report", f"Last report inside {deadline_s:.0f} s", None if last_img_s is None else last_img_s <= deadline_s,
              "no report yet" if last_img_s is None else f"{last_img_s:.2f} s",
              f"{in_deadline} of {images} reports with image inside {deadline_s:.0f} s · {source}",
              last_s=last_img_s, in_deadline=in_deadline, reports=images),
    ]
    return out
