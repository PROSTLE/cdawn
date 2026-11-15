#!/usr/bin/env python3
"""Geometry-only estimate of the connected sweep line (docs/00 §4). NOT a simulation and not a result.

    python tools/sweep_line_estimate.py [scenario] [overhead_s]

For each R_COMM and search height it prints how many drones a full-width line needs, how many link
relays join its west end to the GCS, the time of one pass, and the fleet needed with and without
battery swap. Every world value is read from the scenario and params files. `overhead_s` is the
part of a sortie not spent on station (launch, form-up, return, reserve): an assumption, default 210.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cdawn.config.loader import load_scenario  # noqa: E402


def main() -> None:
    sc = load_scenario(sys.argv[1] if len(sys.argv) > 1 else "uavsim_forest_500")
    overhead = float(sys.argv[2]) if len(sys.argv) > 2 else 210.0
    params = yaml.safe_load((Path(__file__).resolve().parents[1] / "scenarios" / "params.yaml").read_text())
    t_max = float(params["T_MAX_BATTERY"]) * 60.0
    ceiling = sc.num("comms.r_comm_ceiling_m")
    xmin, xmax, ymin, ymax = sc.get("world.extent_enu")
    gx, gy = sc.get("world.gcs.pose_enu")[:2]
    hfov, w_px, h_px = sc.num("sensors.rgb.hfov_rad"), sc.num("sensors.rgb.width_px"), sc.num("sensors.rgb.height_px")
    frac, v, swap = sc.num("policy.relay_spacing_fraction"), sc.num("policy.search_speed_mps"), sc.num("vehicle.battery_swap_s")
    heights = sorted({row[0] for row in sc.get("sensors.rgb.decode_calibration")})[:-1]   # below the decode cliff
    duty = (t_max - overhead) / (t_max + swap)
    print(f"scenario {sc.get('name')} · hop spacing {frac} x R_COMM · sweep {v} m/s · swap {swap} s · "
          f"T_MAX {t_max / 60:.0f} min · overhead {overhead:.0f} s (assumed)")
    print("R_COMM  height  hop_m  line  link  airborne | pass_s  mean_wait_s  worst_s | fleet_swap  fleet_no_swap")
    for r in (float(params["R_COMM"]), (float(params["R_COMM"]) + ceiling) / 2, ceiling):
        for h in heights:
            wide = 2 * h * math.tan(hfov / 2)
            along = wide * h_px / w_px
            hop = min(frac * r, wide)                       # radio margin, and footprints must touch
            n_line = math.ceil(max((xmax - xmin) - wide, 0) / hop) + 1
            d = math.hypot(xmin + wide / 2 - gx, ymax - along / 2 - gy)
            n_link = max(math.ceil(d / (frac * r)) - 1, 0)
            air = n_line + n_link
            t_pass = ((ymax - ymin) - along) / v
            print(f"{r:6.0f} {h:7.0f} {hop:6.1f} {n_line:5d} {n_link:5d} {air:9d} | {t_pass:6.0f} {t_pass * 2 / 3:12.0f} "
                  f"{2 * t_pass:8.0f} | {math.ceil(air / duty):10d} {2 * air:14d}")


if __name__ == "__main__":
    main()
