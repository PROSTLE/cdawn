"""Operator console server (model M11; S25 centralised control panel).

    python -m cdawn.server            # http://127.0.0.1:8765

The twin runs in its own thread at a selectable speed. Browsers connect over one WebSocket:
  -> "init"   static world (terrain, trees, pads, extent, fleet, params, feasibility)
  -> "state"  ~10 Hz: drones, links, relay slots, detections, candidates, new log lines
  -> "slow"   ~1 Hz: metrics, belief heatmap, measured canopy, situation report
  <- commands {"cmd": ...}: pause/resume/speed/reset, fail_uav, radio, battery_fault, restore,
     gcs_outage, set_param (ber/r_comm/r_safe/t_max_battery_min/loss),
     emergency, add_uav, wind, judge_view
Ground truth (sites before detection) is sent only while judge view is ON, and is labelled.

The console opens on the organisers' world (`$CDAWN_SCENARIO`, default `uavsim_forest_1000`; 05 W7.1). A scenario's
`console.policy_mode` sets the search mode the console flies (the scenario's own `policy.mode` stays the batch default)
and, for the conveyor, a blank fleet is the analyser's `fleet_needed` plus `console.spares` (07 D144), as the batches.
"""

from __future__ import annotations

import asyncio
import base64
import json
import math
import os
import threading
import time
from pathlib import Path

import secrets

import numpy as np
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from ..config import load_params, load_scenario, parse_manifest
from ..config.loader import PROJECT_ROOT, SCENARIOS_DIR
from ..eval.metrics import LiveMetrics
from ..twin.roles import role_of
from ..twin.sim import Simulation, make_manifest
from ..twin.world import build_world
from . import compliance, sitrep

WEB = PROJECT_ROOT / "web"
TERRAIN_MESH_MAX = 320          # rendering only: longest side of the terrain mesh sent to the browser
SCENARIO_ENV = "CDAWN_SCENARIO"
DEFAULT_SCENARIO = "uavsim_forest_1000"   # the organisers' world is the scored one (CLAUDE.md §3.1, 05 W7.1)


def feasibility_line(f: dict, r_comm_m: float) -> str:
    """The feasibility line in neutral words (11 §4.5): what the fleet holds connected at this `R_COMM`, from the
    analyser's own numbers; no verdict words."""
    n, r = f.get("fleet"), f"R_COMM {r_comm_m:.0f} m"
    if f.get("mode") == "conveyor":
        need = f.get("fleet_needed")
        if need is None:
            return f"fleet {n} at {r}: no conveyor line fits ({f.get('reason') or 'no reason given'})"
        cov = float(f.get("covered_fraction", 0.0))
        held = ("whole area held connected" if f.get("full_area_reachable_simultaneously") else
                f"{cov:.0%} of the area held connected, the rest searched by store-and-forward")
        built, hop = f.get("built_for_r_comm_m"), f.get("max_hop_m")
        if built is not None and float(built) > r_comm_m + 1e-6:     # 07 D209, D210: no line at the live R_COMM
            if hop is not None and float(hop) > r_comm_m + 1e-6:
                held = (f"line built for R_COMM {float(built):.0f} m, its {float(hop):.1f} m hops longer than the "
                        f"range: finds reported by store-and-forward")
            else:
                held += f" (line built for R_COMM {float(built):.0f} m, hops {float(hop):.1f} m)"
        short = f"; the line needs {need}" if n is not None and n < need else ""
        return f"fleet {n} at {r}: {held}{short}"
    if f.get("full_area_reachable_simultaneously"):
        return f"fleet {n} at {r}: whole area held connected"
    return (f"fleet {n} at {r}: the area is not held connected at once; a moving frontier is searched "
            f"and the rest reported by store-and-forward")


def console_run(cfg: dict, progress=None) -> dict:
    """Simulation arguments for a console run: the scenario's `console.policy_mode` and, for the conveyor with no
    fleet given, the analyser's fleet plus the scenario's spares (07 D144), capped at the pads. Raises ValueError
    with a sentence for the panel when the conveyor cannot be built with the fleet asked for. `progress(step)` is
    told each step as it starts (`world`, `design`, `fleet`) for the panel's loading card."""
    progress = progress or (lambda step: None)
    progress("world")
    sc = load_scenario(cfg["scenario"])
    seed = cfg.get("seed")
    if seed is None:
        seed = sc.opt("seed", None) or secrets.randbelow(2 ** 31)
    mode = cfg.get("policy_mode") or sc.opt("console.policy_mode", None)   # a run may name its mode
    fleet = cfg.get("fleet")
    if mode == "conveyor":
        from ..autonomy import formation as fm
        ep = load_params()
        p = {k: v for k, v in (cfg.get("params") or {}).items() if v not in (None, "")}
        r_comm = min(float(p.get("R_COMM", ep.r_comm_m)), sc.num("comms.r_comm_ceiling_m"))
        r_safe = float(p.get("R_SAFE", ep.r_safe_m))
        t_max = float(p["T_MAX_BATTERY"]) * 60.0 if "T_MAX_BATTERY" in p else ep.t_max_battery_s
        w = build_world(sc, int(seed))
        man = parse_manifest(make_manifest(sc, w, len(w.pads)), "<console>")
        wider = fm.spacing_fallback(sc)
        ceil, step = sc.num("comms.r_comm_ceiling_m"), sc.opt("policy.start_range_fallback_step_m", None)

        def start(m, n=None):
            # 07 D200, D209: the line a run starts with (the fallback spacing, then the next range's line), refused
            # unless it flies (design and step timing, what `Schedule` needs), with the widest spacing's reason
            i2, c2 = fm.design_start(fm.inputs_from_scenario(sc, m, r_comm, r_safe, t_max, n), ceil, step)
            ok = c2.feasible and fm.step_timing(c2, i2).ok
            return ok, c2, ("" if ok else fm.refusal(i2, wider))

        def flies(n: int) -> bool:
            # the line the twin and the uavsim runner build for a fleet of n (`schedule_from_scenario` on a manifest of
            # n vehicles, so with their n pads), with a step timing `Schedule.build` accepts. B11 round 4: at T_MAX 8 the
            # line designed on every pad needed 8 drones, and on the 9 pads of the fleet it gave no line at all
            return start(parse_manifest(make_manifest(sc, w, n), "<console>"))[0]

        progress("design")
        if fleet is None:
            ok, ch, why = start(man)
            if not ok:
                from ..autonomy.conveyor import no_line_flag
                raise ValueError(no_line_flag(r_comm, why))       # the twin and the runner log the same (07 D238)
            fleet = min(ch.fleet_needed + int(sc.num("console.spares")), len(w.pads))
            progress("fleet")
            if not flies(fleet):    # one check, not a search over fleets: that took 509 s at T_MAX 8 (B11 round 4)
                raise ValueError(f"no conveyor line fits at R_COMM {r_comm:.0f} m on the {fleet} pads the fleet stands on")
        else:
            ok, ch, why = start(man, int(fleet))
            progress("fleet")
            if ok and not flies(int(fleet)):
                raise ValueError(f"fleet {fleet} cannot fly the conveyor line at R_COMM {r_comm:.0f} m on its own pads")
            if not ok:
                ok_n, need, why_n = start(man)
                raise ValueError(f"fleet {fleet} cannot fly the conveyor line at R_COMM {r_comm:.0f} m"
                                 + (f": it needs {need.fleet_needed}" if ok_n else f" ({why})"))
    return {"seed": int(seed), "fleet": fleet,
            "overrides": {"policy": {"mode": mode}} if mode else None}


def panel_scenarios(current: str) -> list[str]:
    """The worlds New run offers: every scenario whose `console.in_panel` is true (default true), and the one running."""
    out = []
    for p in sorted(SCENARIOS_DIR.glob("*.yaml")):
        if p.stem == "params":
            continue
        try:
            keep = p.stem == current or bool(load_scenario(p.stem).opt("console.in_panel", True))
        except Exception:                        # a scenario that does not load is not offered
            keep = False
        if keep:
            out.append(p.stem)
    return out


def b64(arr: np.ndarray) -> str:
    return base64.b64encode(np.ascontiguousarray(arr).tobytes()).decode()


def slots_held(drones: list[dict], airborne: int | None = None) -> dict:
    """07 D219: airborne drones and the line's slots held now, from the drones' own `slot` (the Network tab's rule:
    on station = holding a slot; flying to or from it does not count). Both consoles' drone dicts carry `slot`.
    07 D269: `airborne` is the state payload's own `up` count; a drone down on an open-ground spot is not airborne."""
    up = [d for d in drones if d.get("status") == "ok" and d.get("state") not in ("PAD_READY", "CHARGING")]
    on = [(d.get("slot") or {}) for d in up]
    return {"airborne": len(up) if airborne is None else airborne, "link": sum(1 for s in on if s.get("slot") is not None and s.get("slot_kind") == "link"),
            "search": sum(1 for s in on if s.get("slot") is not None and s.get("slot_kind") == "search")}


def hand_overs(log: list[dict]) -> list[dict]:
    """07 D219: the Network tab's "Recent hand-overs": re-tasking lines (who took whose turn, bridges, skips, re-plans),
    not the drones' own state changes ("A → B"), in both consoles."""
    return [x for x in log if x["cat"] == "tasking" and "→" not in x["text"]][-8:]


def emergency_covered_text(x: float, y: float, drone: str | None, after_s: float) -> str:
    """07 D250: the log line for an emergency's first coverage, the same in both simulators."""
    return f"Emergency at ({x:.0f}, {y:.0f}) covered: {drone or 'a drone'}'s camera over it {after_s:.1f} s after the mark"


def describe(e: dict) -> tuple[str, str] | None:
    """Human text + category for a log event; None = not shown in the log panel."""
    ev = e.get("ev")
    d = e.get("drone", "")
    if ev == "disturbance":
        k = e.get("kind")
        # 07 D219: the panel's disturbances in words (the raw fields stay in events.jsonl)
        if k == "uav_failure":
            where = f" ({e['slot_kind']} slot at {float(e['slot']):.0f} m)" if e.get("slot") is not None and e.get("slot_kind") else ""
            return f"Operator switched off {d}{where}", "disturbance"
        if k in ("radio_out", "radio_on"):
            return f"Operator turned {d}'s radio {'off' if k == 'radio_out' else 'back on'}", "disturbance"
        if k in ("gcs_outage", "gcs_restored"):
            return ("Operator: GCS outage (the ground station stops sending and receiving)" if k == "gcs_outage"
                    else "Operator: GCS restored"), "disturbance"
        if k == "emergency":
            return f"Operator marked a new emergency at ({float(e['x']):.0f}, {float(e['y']):.0f})", "disturbance"
        if k == "param":
            name, v = e.get("name"), e.get("value")
            val = (f"{float(v) * 100:.0f} %" if name == "loss" else f"{float(v):g} min" if name == "T_MAX_BATTERY"
                   else f"{float(v):g} m" if name in ("r_comm", "r_safe") else f"{float(v):g}") if v is not None else "–"
            label = {"ber": "bit error rate", "loss": "packet loss", "r_comm": "R_COMM", "r_safe": "R_SAFE"}.get(name, name)
            return f"Operator set {label} to {val}", "disturbance"
        extra = ", ".join(f"{k2} {v}" for k2, v in e.items() if k2 not in ("t", "ev", "kind"))
        return f"Operator: {str(k).replace('_', ' ')}{' (' + extra + ')' if extra else ''}", "disturbance"
    if ev == "gcs_report":
        what = f"marker {e['marker_id']}" if e.get("marker_id") is not None else f"{e.get('type_class')} cue (id unknown)"
        return f"GCS received {what} at ({e['xy'][0]:.0f}, {e['xy'][1]:.0f}) from {e['drone']}, {e['latency_s']:.1f} s after detection", "detection"
    if ev == "gcs_image_complete":
        ok = "within" if e["within_deadline"] else "OUTSIDE"
        return f"Image complete at GCS {e['latency_s']:.1f} s after capture ({ok} deadline)", "detection"
    if ev == "detection":
        what = f"marker {e['marker_id']}" if e.get("marker_id") is not None else f"{e.get('type_class')} signature"
        return f"{d} detected {what} at ({e['xy'][0]:.0f}, {e['xy'][1]:.0f})", "detection"
    if ev == "role_change":
        return f"{d}: {e.get('from') or 'idle'} → {e.get('to') or 'idle'}", "tasking"
    if ev == "drone_lost_detected":
        return f"GCS declared {d} lost ({e.get('why')}, silent {e.get('silence_s')} s); its work re-planned", "safety"
    if ev == "drone_recovered":
        return f"{d} back in contact", "comms"
    if ev == "out_of_contact":
        return f"{d} out of contact (expected: beyond relay reach)", "comms"
    if ev == "battery_fault_detected":
        return f"Battery anomaly on {d} (CUSUM {e.get('cusum')}): ordered home", "energy"
    if ev == "relay_handover_start":
        return f"Hot-swap: {d} holds relay {e.get('slot')} until relieved", "tasking"
    if ev == "relay_handover_done":
        return f"Hot-swap complete on relay {e.get('slot')}", "tasking"
    if ev == "emergency_task":
        return f"New emergency task at ({e['xy'][0]:.0f}, {e['xy'][1]:.0f}) inserted at top priority", "disturbance"
    if ev == "state":
        why = e.get("why", "")
        if why in ("energy_trigger", "lost_contact", "report_needs_route", "land_critical_energy",
                   "emergency_landing", "gcs_return", "touchdown", "takeoff_clear"):
            return f"{d}: {e['from']} → {e['to']} ({why.replace('_', ' ')})", "energy" if "energ" in why else "tasking"
        return None
    if ev in ("low_energy_priority", "emergency_landing"):
        return f"{d}: {ev.replace('_', ' ')} ({e.get('t_left_s')} s left)", "energy"
    if ev == "confirm_end":
        return f"{d} confirm at ({e['xy'][0]:.0f}, {e['xy'][1]:.0f}): {e['outcome'].replace('_', ' ')}", "detection"
    if ev == "apron_timeout":
        return f"Apron timeout for {d} ({e.get('op')})", "safety"
    # 07 D219: the conveyor line's own reactions (GCS-side events, one line each), so the log shows what the swarm did
    # after a disturbance and not only the disturbance; the same text in the twin and the uavsim console
    if ev == "turn_handover":
        return f"{e.get('to')} takes over {e.get('from')}'s turn on the line (step {e.get('step')})", "tasking"
    if ev == "bridge_ordered":
        return f"GCS sends {d} to bridge the gap left by {e.get('lost')} (link slot at {float(e.get('slot') or 0):.0f} m)", "tasking"
    if ev == "bridge_launch":
        return f"{d} takes off to bridge the gap", "tasking"
    if ev == "conveyor_skip":
        return f"{e.get('owner')} is gone: the line holds one slot nearer the GCS for step {e.get('step')}", "tasking"
    if ev == "sweep_turn":
        x, y = e["xy"]
        if e.get("turn"):
            return f"Line turns toward the emergency at ({x:.0f}, {y:.0f}): a camera over it in {e.get('over_turned_s')} s", "tasking"
        over = e.get("over_s")
        when = "a camera is already over it" if over is not None and over < 1 else f"it passes over it in {over} s"
        return f"Line keeps its sweep for the emergency at ({x:.0f}, {y:.0f}): {when}", "tasking"
    if ev == "conveyor_change_announced":
        return f"Line re-planned for R_COMM {float(e['r_comm_m']):.0f} m, R_SAFE {float(e['r_safe_m']):.0f} m", "tasking"
    if ev == "conveyor_tmax_gcs":
        return f"Line re-planned for T_MAX_BATTERY {float(e['t_max_s']) / 60:.0f} min", "energy"
    return None


def r_safe_live_top(spacing_m: float, slider_top_m: float) -> float:
    """07 D215: the highest R_SAFE the live slider offers, the largest whole metre strictly below the spacing the
    running line was built with (`line_spacing`, 07 D239; 25 m for 20 + 5). The line keeps that
    spacing to its end, so a live rise to it or above leaves pairs below the new R_SAFE (twin: 30 and 40 m left 25.0 m;
    22-25 m held 25.0 m at R_COMM 50 and 100, 3 seeds). A higher R_SAFE is a New run, whose line is built for it."""
    return float(min(slider_top_m, math.ceil(spacing_m - 1e-9) - 1))


def line_spacing(s) -> float:
    """W9.2 F3 (07 D239): the spacing the line in force was built for, the one `r_safe_live_top` caps against. The GCS
    sets `air.sep` to the live R_SAFE + buffer on every plan tick (`gcs._conveyor_plan`), so after a live rise to 24 m
    that read 29 m and the cap 28 m, while the line in force still held pairs only at 25 m. The line in force is the
    GCS's `turns.s`: after a change it is the old line unwinding until its last drone is down, then the successor built
    for the new R_SAFE (`gcs._conveyor_turns`), whose own spacing then applies. With no turn keeper, the line the run
    started with; with no line at all (the frontier, or a start the console flagged, 07 D238), the spacing the run
    started with, as 07 D215 read it before any change."""
    k = getattr(s.gcs, "turns", None)
    if k is not None:
        return float(k.s.inp.min_sep_m)
    if getattr(s, "conveyor", None) is not None:
        return float(s.conveyor.inp.min_sep_m)
    return float(s.sep_start)


def r_safe_refusal(msg: dict, top_m: float) -> str | None:
    """07 D215: the sentence the panel shows when a live R_SAFE is above what the running line holds, else None."""
    if msg.get("name") == "r_safe" and float(msg.get("value", 0.0)) > top_m + 1e-9:
        return (f"R_SAFE {float(msg['value']):.0f} m: the running line holds pairs only up to {top_m:.0f} m; "
                "start a New run to fly a line built for it")
    return None


def static_init(s) -> dict:
    """The static world of a twin `Simulation` for the browser (both backends draw it: in `uavsim` mode it is the
    organisers' world as the twin mirrors it, with the runner's logged fleet, pads and parameters laid over)."""
    w = s.world
    step = max(1, int(math.ceil(max(w.grid.nx, w.grid.ny) / TERRAIN_MESH_MAX)))
    g = w.ground[::step, ::step].astype(np.float32)
    f = w.forest
    con = s.sc.section("console")
    types = list(s.sc.get("sites.types"))
    trees = np.stack([f.x, f.y, f.z0, f.height, f.crown_r, f.crown_depth, f.species.astype(float)], 1).astype(np.float32)
    return {
        "type": "init", "scenario": s.sc.name,
        "description": s.sc.opt("description", ""), "seed": s.seed,
        "scenarios": panel_scenarios(s.sc.name),
        "extent": list(w.extent), "gcs": list(w.gcs_pose), "pads": [list(p) for p in w.pads],
        "pad_radius": w.pad_radius_m,
        # sample (i, j) of `h` sits at (x0 + i*res, y0 + j*res): the centre of raster cell i*step
        "terrain": {"x0": w.grid.x0 + 0.5 * w.grid.res, "y0": w.grid.y0 + 0.5 * w.grid.res,
                    "res": w.grid.res * step, "nx": int(g.shape[0]), "ny": int(g.shape[1]), "h": b64(g),
                    "relief_m": float(np.ptp(w.ground))},
        "trees": {"n": len(f), "data": b64(trees), "species": f.species_names, "shapes": f.species_shapes},
        "fleet": [{"name": v.name, "sysid": v.sysid, "pad": list(v.pad)} for v in s.vehicles.values()],
        "belief_grid": {"x0": s.grid.x0, "y0": s.grid.y0, "cell": s.grid.cell, "nx": s.grid.nx, "ny": s.grid.ny},
        "duration": s.duration, "sim_dt": s.dt, "params": s.live.snapshot(), "params_source": s.params_source,
        "feasibility": feasibility_of(s), "policy_mode": s.sc.opt("policy.mode", "frontier"),
        "fence": list(s.air.fence_box()),
        # 07 D263: the organisers' geofence as boxes whose union it is (the console's fence light counts exits from it)
        "fence_boxes": [list(b) for b in s.air.shape.boxes] if s.air.shape is not None else None, "hold_ring_r": s.air.hold_ring_r, "apron_r": s.air.apron_r,
        "sector_side": s.gcs.sector_side, "timing": s.sc.section("sites.timing"),
        "n_sites": s.manifest.roi_count, "decode_fit": {"px50": s.suite.decode.px50, "lapse": s.suite.decode.lapse},
        "llm": sitrep.llm_enabled(), "world_meta": w.meta,
        "camera": {"w": s.suite.rgb.width_px, "h": s.suite.rgb.height_px, "fx": s.suite.rgb.fx},
        "search_agl_m": s.sc.num("policy.search_agl_m"),
        "types": types, "r_comm_ceiling": s.live.r_comm_ceiling_m,
        "priority": s.sc.section("scoring.priority"),
        "deadline_s": s.sc.num("comms.report_deadline_s"),
        "gcs_antenna_m": s.sc.num("comms.gcs_antenna_m"),
        "fleet_max": len(w.pads), "ber_presets": [float(v) for v in con["ber_presets"]],
        "ber_slider": [float(con["ber_slider"][0]), float(con["ber_slider"][1]), int(con["ber_slider"][2])],
        "console": {"wind_gust_mps": [float(v) for v in con["wind_gust_mps"]],
                    "battery_fault_multiplier": float(con["battery_fault_multiplier"]),
                    "r_comm_slider_m": [float(con["r_comm_slider_min_m"]), s.live.r_comm_ceiling_m],
                    "r_safe_slider_m": [float(v) for v in con["r_safe_slider_m"]],
                    "r_safe_live_max_m": r_safe_live_top(line_spacing(s), float(con["r_safe_slider_m"][1])),
                    "t_max_slider_min": [float(v) for v in con["t_max_slider_min"]],
                    "spares": int(s.sc.opt("console.spares", 0))},
    }


_LOOK: dict | None = None


def organiser_look(extent) -> dict | None:
    """08 U18: their ground, boundary posts, axes and site objects, for a world whose extent is theirs (both
    backends draw it: the twin's `uavsim_forest_1000` mirrors their world). Read once; None for any other world."""
    global _LOOK
    from .organiser_forest import load_look
    if _LOOK is None:
        _LOOK = load_look()
    if "error" in _LOOK or not _LOOK.get("posts"):
        return None
    xs = [p["xyz"][0] for p in _LOOK["posts"]]
    ys = [p["xyz"][1] for p in _LOOK["posts"]]
    if [min(xs), max(xs), min(ys), max(ys)] != [float(v) for v in extent]:
        return None
    return _LOOK


def feasibility_of(s) -> dict:
    """The feasibility line's numbers. On the conveyor, from the line the GCS already flies (`relay.feasibility_of`,
    as the runner logs it, 07 D166), recomputed only when that line or the fleet changes: running the analyser
    (`formation.design`) took 3-5 s on a loaded Mac and froze the twin every second (B06, 07 D171)."""
    line = s.gcs.turns.s if getattr(s.gcs, "turns", None) is not None else None
    key = (id(line), len(s.vehicles)) if line is not None else (tuple(sorted(s.live.snapshot().items())), len(s.vehicles))
    cache = getattr(s, "_console_feas", None)
    if cache is None or cache[0] != key:
        if line is not None:
            from ..autonomy.relay import feasibility_of as line_feasibility
            raw = line_feasibility(line.ch, line.tm, line.inp, len(s.vehicles))
        else:
            raw = s.gcs.feasibility(len(s.vehicles))
        s._console_feas = cache = (key, raw)
    f = dict(cache[1])
    f.setdefault("fleet", len(s.vehicles))
    f["line"] = feasibility_line(f, s.live.snapshot()["r_comm_m"])
    return f


def disturbance_record(e: dict, t: float) -> dict:
    """One logged `disturbance` for the event banner (11 §4.3), at mission time `t`."""
    return {"t": round(t, 1), "kind": e.get("kind"),
            **{k: v for k, v in e.items() if k not in ("t", "ev", "kind", "mission_t")}}


def ber_loss(sc, ber: float) -> dict:
    """W7.5 (11 §3): what one attempt loses at this bit-error rate, by the radio model's own formula
    (`LinkModel.per`), for a report packet and an image chunk (sizes from the scenario's `comms.packet_bytes`)."""
    from ..comms.link import LinkModel
    pb = sc.get("comms.packet_bytes")
    return {"ber": ber, "report": LinkModel.per(ber, int(pb["report"])), "report_bytes": int(pb["report"]),
            "image_chunk": LinkModel.per(ber, int(pb["image_chunk"])), "image_chunk_bytes": int(pb["image_chunk"])}


def recovery_payload(lm) -> dict:
    """What the banner's recovery timer shows, straight from `cdawn/eval/metrics.py` (W7.2 gate: equal, not
    recomputed): on the conveyor, 07 D121's `conveyor_losses()` (seconds until every slot is held again; live it is
    provisional until the line ends); otherwise the old planner's `recoveries`. `line_slots` is the same record's
    slots in force over time (`conv_n`: a live T_MAX_BATTERY drop shortens the line or calls it home), so the banner
    can say when "never short" only means the line had no slot left to hold."""
    if lm is None:
        return {"losses": None, "recoveries": [], "line_end_s": None, "period_s": None, "line_slots": []}
    conv = lm.conv or {}
    return {"losses": lm.conveyor_losses(), "recoveries": list(lm.recoveries),
            "line_end_s": conv.get("line_end_s"), "period_s": conv.get("period_s"),
            "line_slots": [[round(t, 2), int(n)] for t, n in getattr(lm, "conv_n", [])]}


def pick_backend() -> tuple[str, str]:
    """08 U14: the `uavsim` runner named by `$CDAWN_UAVSIM_RUN` / `$CDAWN_UAVSIM_PANEL` if its panel port answers,
    else the twin. Returns (backend, why)."""
    from . import uavsim_source as U
    run, port = os.environ.get(U.RUN_ENV), os.environ.get(U.PANEL_ENV)
    if not run or not port:
        return "twin", "no uavsim runner named"
    if not U.panel_answers(int(port)):
        return "twin", f"no uavsim runner answers on 127.0.0.1:{port}"
    return "uavsim", f"runner {run}, panel 127.0.0.1:{port}"


class Controller:
    draft = False                              # the page's world with no line planned (`preview`); never stepped
    progress: dict | None = None               # the step a run being planned is on, for the panel's loading card
    end_note = 0                               # 07 D251: end-of-run log lines written so far (see `_end_notes`)
    t_down: float | None = None                # 07 D253: when the last drone in the air landed (None while one is up)
    had_up = False                             # some drone has been in the air this run

    def __init__(self):
        self.lock = threading.RLock()
        self.speed = 4.0
        self.paused = True
        self.judge_view = False
        self.sim: Simulation | None = None
        self.metrics: LiveMetrics | None = None
        self.log: list[dict] = []
        self.seq = 0
        self.cfg = {"scenario": os.environ.get(SCENARIO_ENV, DEFAULT_SCENARIO), "seed": None, "fleet": None,
                    "params": {}}
        self._ei = self._ji = 0
        self.metric_cache: dict = {}
        self.sitrep_cache: dict = {}
        self.t_metrics = -1e9
        self.preview(self.cfg)
        threading.Thread(target=self._loop, daemon=True).start()

    # ------------------------------------------------------------------ lifecycle
    def preview(self, cfg: dict) -> None:
        """The world the page opens on, with no line planned (`draft`): the forest and an aircraft on every pad for a
        drawn seed, built in about 0.15 s. Planning the line (`console_run`, then the GCS's own design) took 40 s to
        14 min on 1 km and waits until Launch or New run asks for a run with its own settings. The draft's GCS is the
        frontier one only so that nothing is designed; a draft is never stepped."""
        sc = load_scenario(cfg["scenario"])
        seed = cfg.get("seed")
        seed = int(seed if seed is not None else (sc.opt("seed", None) or secrets.randbelow(2 ** 31)))
        sim = Simulation(sc.name, seed=seed, fleet=cfg.get("fleet") or len(build_world(sc, seed).pads), log_dir=False,
                         overrides={"policy": {"mode": "frontier"}})
        self._install(sim, {**cfg, "seed": seed}, start=False, draft=True)

    def _install(self, sim: Simulation, cfg: dict, start: bool, draft: bool = False) -> None:
        with self.lock:
            if self.sim is not None:
                self.sim.finish()
            self.sim, self.cfg = sim, cfg
            sc = sim.sc
            self.metrics = LiveMetrics(sc.section("scoring"), list(sc.get("sites.types")),
                                       sc.num("comms.report_deadline_s"))
            self.log, self.seq, self._ei, self._ji = [], 0, 0, 0
            self.disturbances = []
            self.covered_by: dict[int, str | None] = {}
            self.end_note = 0                   # 07 D251: 1 once "mission time over" is logged, 2 once "run over" is
            self.t_down, self.had_up = None, False     # 07 D253: for the end-of-run report
            self.paused = not start
            self.draft = draft
            self.t_metrics = -1e9
            self.version = time.time()

    def _step(self, step: str) -> None:
        self.progress = {"step": step, "n": (self.progress or {}).get("n", 0) + 1}

    def reset(self, cfg: dict, start: bool = False) -> None:
        """Plan and build a new run; `start` flies it as soon as it is built (Launch on a draft). The planning runs
        outside `self.lock`, so the panel keeps its connection and hears each step; the run in force is replaced only
        when the new one is built. ValueError: the current run carries on untouched."""
        building = self.__dict__.setdefault("building", threading.Lock())     # one run planned at a time
        if not building.acquire(blocking=False):
            raise ValueError("another run is being planned: wait for it to finish")
        try:
            new = {**self.cfg, **cfg}
            run = console_run(new, progress=self._step)
            self._step("sim")
            params = {k: v for k, v in (new.get("params") or {}).items() if v not in (None, "")}
            sim = Simulation(new["scenario"], seed=run["seed"], fleet=run["fleet"],
                             params_override=params or None, overrides=run["overrides"],
                             log_dir=new.get("log_dir"),  # None -> runs/
                             mission_log=True)            # 07 D253: the organisers' log (S71) for the panel's download
            self._install(sim, new, start)
        finally:
            self.progress = None
            building.release()

    def _loop(self) -> None:
        last = time.perf_counter()
        acc = 0.0
        while True:
            now = time.perf_counter()
            wall = now - last
            last = now
            with self.lock:
                sim = self.sim
                if not self.paused and not self.draft and sim is not None and self._flying(sim):
                    acc += wall * self.speed
                    budget = time.perf_counter() + 0.08
                    while acc >= sim.dt and time.perf_counter() < budget:
                        sim.step()
                        self._track_down(sim)
                        acc -= sim.dt
                    acc = min(acc, sim.dt * 20)      # do not build an unbounded backlog
                    self._ingest()
                    self._end_notes(sim)
                else:
                    acc = 0.0
            time.sleep(0.01)

    @staticmethod
    def _up(sim: Simulation) -> list[str]:
        return [n for n, v in sim.vehicles.items() if v.alive and not v.on_ground]

    def _flying(self, sim: Simulation) -> bool:
        """07 D251: the twin flies to `mission.duration_s` and then on until every drone still alive is down, as the
        `uavsim` runner does (`all_home_after_line_end`): before, it stopped at the duration with the line's drones frozen
        in the air (11 of 20 in a console run, 2026-11-28). Every drone up at the duration took off before it, so it is
        down within one sortie: the live T_MAX_BATTERY past the duration caps the wait (a drone stuck in the air)."""
        if sim.t < sim.duration - 1e-9:
            return True
        return bool(self._up(sim)) and sim.t < sim.duration + sim.live.t_max_battery_s - 1e-9

    def _track_down(self, sim: Simulation) -> None:
        """07 D253: the mission time at which the last drone in the air touched down (the first step with none up after
        one was), for the end-of-run report; cleared when one takes off again."""
        if any(v.alive and not v.on_ground for v in sim.vehicles.values()):
            self.had_up, self.t_down = True, None
        elif self.had_up and self.t_down is None:
            self.t_down = round(sim.t, 1)

    def _end_notes(self, sim: Simulation) -> None:
        """Two log lines: the mission time is over (and how many drones are still flying home), and the run is over."""
        if self.end_note == 0 and sim.t >= sim.duration - 1e-9:
            n = len(self._up(sim))
            self._note(sim.t, f"Mission time over: {n} drone{'s' if n != 1 else ''} still up, flying home to land"
                       if n else "Mission time over: every drone is down")
            self.end_note = 1
        if self.end_note == 1 and not self._flying(sim):
            n = len(self._up(sim))
            self._note(sim.t, "Run over: every drone is down" if not n else
                       f"Run over: {n} drone{'s' if n != 1 else ''} still up after one sortie past the mission time")
            self.end_note = 2
            if getattr(sim, "mlog", None) is not None:   # 07 D253: close the mission log now, as the runner does
                sim.mlog.end(sim.t, "all_home_after_line_end" if not n else "drones still up one sortie past the "
                             "mission time", sites_claimed=len(sim.gcs.found))

    def _note(self, t: float, text: str) -> None:
        self.seq += 1
        self.log.append({"id": self.seq, "t": round(t, 1), "text": text, "cat": "tasking"})

    def _covered(self, e: dict) -> dict:
        """07 D250: when (s) and by which drone a drone's RGB footprint was first over this emergency, from the twin's
        judge (02 section 4, `Simulation.emergency_covered`); {} while none has been."""
        for site in self.sim.world.sites:
            if site.emergency and site.x == e["x"] and site.y == e["y"] and site.index in self.sim.emergency_covered:
                t = self.sim.emergency_covered[site.index]
                return {"covered_t": round(t, 1), "covered_by": self.covered_by.get(site.index)}
        return {}

    def _ingest(self) -> None:
        sim, lm = self.sim, self.metrics
        ev = sim.rec.events
        while self._ei < len(ev):
            e = ev[self._ei]
            self._ei += 1
            lm.event(e)
            if e.get("ev") == "disturbance":
                self.disturbances.append(disturbance_record(e, e.get("t", sim.t)))
            d = describe(e)
            if d:
                self.seq += 1
                self.log.append({"id": self.seq, "t": round(e.get("t", sim.t), 1), "text": d[0], "cat": d[1]})
        jg = sim.rec.judge
        while self._ji < len(jg):
            j = jg[self._ji]
            lm.judge(j)
            self._ji += 1
            if j.get("ev") == "emergency_covered":      # 07 D250: the map's tick has a line in the log beside it
                site = sim.world.sites[j["index"]]
                self.covered_by[j["index"]] = j.get("drone")
                self.seq += 1
                self.log.append({"id": self.seq, "t": round(j["t"], 1), "cat": "detection",
                                 "text": emergency_covered_text(site.x, site.y, j.get("drone"), j["t"] - site.appear_s)})
        if len(self.log) > 600:
            self.log = self.log[-600:]

    # ------------------------------------------------------------------ payloads
    backend = "twin"

    def feasibility(self) -> dict:
        if self.draft:
            return {"fleet": len(self.sim.vehicles), "line": "No run planned yet: press Launch, or set R_COMM and the rest under New run"}
        return feasibility_of(self.sim)

    def init_payload(self) -> dict:
        with self.lock:
            return {**static_init(self.sim), "version": self.version, "backend": "twin",
                    "feasibility": self.feasibility(), "commands": None,
                    "fuel_trees": None, "trees_note": "the twin's own forest, drawn with the organisers' tree meshes",
                    "organiser_look": organiser_look(self.sim.world.extent)}

    def state_payload(self, since: int) -> dict:
        with self.lock:
            s = self.sim
            drones = []
            for n, v in s.vehicles.items():
                a = s.agents[n]
                vel = v.vel
                drones.append({
                    "name": n, "sysid": v.sysid, "pos": [round(float(c), 2) for c in v.pos],
                    "yaw": math.atan2(vel[1], vel[0]) if math.hypot(vel[0], vel[1]) > 0.3 else None,
                    "speed": round(float(math.hypot(vel[0], vel[1])), 1), "state": a.state, "role": role_of(a, v),
                    "task": a.task.key if a.task else None, "tethered": a.task.tethered if a.task else None,
                    "batt": round(v.battery.fraction, 3), "status": v.status, "radio": v.radio_ok,
                    "connected": s.net.connected(n), "hops": s.net.hops.get(n),
                    "agl": round(float(v.pos[2] - s.world.ground_z(v.pos[0], v.pos[1])), 1),
                    "fault": v.battery.drain_multiplier > 1.0,
                    "confirm": list(a.confirm["xy"]) if a.confirm else None,
                    "waypoints": (a.task.waypoints[a.wp_idx:a.wp_idx + 12] if a.task and a.task.kind == "sweep" else None),
                    # the selected-aircraft card (07 D176): where it is on the line, and how long this sortie has flown
                    "slot": s._slot_of(n) or None,
                    "sortie_s": round(s.t - v.sortie_start, 1) if v.sortie_start is not None else None,
                })
            links = []
            seen = set()
            for (a, b), e in s.net.edges.items():
                if (b, a) in seen:
                    continue
                seen.add((a, b))
                pdr = 1.0 - s.link.per(e.ber, 256)
                on_route = s.net.parent.get(a) == b or s.net.parent.get(b) == a
                links.append([a, b, round(pdr, 3), on_route])
            gcs = s.gcs
            types = s.sc.get("sites.types")
            found = [{"xy": [round(f["xy"][0], 1), round(f["xy"][1], 1)], "marker_id": f["marker_id"],
                      "type_class": f["type_class"], "type": (types[f["marker_id"] % len(types)]
                                                               if f["marker_id"] is not None and f["marker_id"] >= 0 else None),
                      "t": round(f["t_detect"], 1), "lat": round(f["t_rx"] - f["t_detect"], 2), "drone": f["drone"]}
                     for f in gcs.found]
            imgs = {k: r.t_complete - r.t_detect for k, r in gcs.reports.items() if r.t_complete is not None}
            for fd, f in zip(found, gcs.found):
                lat = imgs.get(f["key"])
                fd["img_lat"] = round(lat, 2) if lat is not None else None
            out = {
                "type": "state", "backend": "twin", "t": round(s.t, 2), "paused": self.paused, "speed": self.speed,
                "draft": self.draft, "ended": not self.draft and not self._flying(s), "up": len(self._up(s)),
                "drones": drones, "links": links,
                "slots": [[round(x.x, 1), round(x.y, 1), x.key] for x in gcs.slots],
                "found": found,
                "candidates": [[round(c["xy"][0], 1), round(c["xy"][1], 1), c["kind"]] for c in gcs.candidates],
                "status": gcs.status, "params": {**s.live.snapshot(), "loss": s.net.loss}, "gcs_up": s.gcs_up,
                "wind": s.wind[:2].tolist(),
                "emergencies": [{**e, **self._covered(e)} for e in gcs.emergencies], "apron": gcs.apron,
                "log": [x for x in self.log if x["id"] > since][-80:],
                "judge_view": self.judge_view,
                "min_sep": None if math.isinf(s.min_sep) else round(s.min_sep, 2),
                "disturbances": self.disturbances[-8:],
                "t_down": self.t_down,
            }
            if out["ended"]:                   # 07 D253: the end-of-run report lists every disturbance of the run
                out["run_disturbances"] = list(self.disturbances)
            if self.judge_view:
                out["truth"] = [{"xy": [x.x, x.y], "id": x.marker_id, "type": x.type, "appear": x.appear_s,
                                 "spawned": x.index in s.spawned, "under": x.under_canopy, "emergency": x.emergency}
                                for x in s.world.sites]
            return out

    def slow_payload(self) -> dict:
        with self.lock:
            s = self.sim
            m = self.metrics.summary()
            lam = s.gcs.belief.lam
            mx = max(float(lam.max()), 1e-12)
            belief = np.clip(lam / mx * 255.0, 0, 255).astype(np.uint8)
            known = (~np.isnan(s.gcs.canopy.top)).astype(np.uint8)
            net = s.net.summary()
            recent = [x for x in self.log[-12:]]
            feas = self.feasibility()
            lp = s.live.snapshot()
            gx, gy, gz = s.world.gcs_pose[:3]
            pos = {n: tuple(float(c) for c in v.pos) for n, v in s.vehicles.items()}
            pos["GCS"] = (gx, gy, gz + s.sc.num("comms.gcs_antenna_m"))
            links = [[a, b, 0.0, s.net.parent.get(a) == b or s.net.parent.get(b) == a, e.d]
                     for (a, b), e in s.net.edges.items()]
            lm = self.metrics
            flying = [s.t - v.sortie_start for v in s.vehicles.values() if v.sortie_start is not None]
            keys = {r["key"] for r in lm.reports}      # 07 D269: a site's report, not a later sighting's image
            last = max((e for k, e in lm.images.items() if k in keys), key=lambda e: e["t"], default=None)
            lights = compliance.lights(
                r_comm=lp["r_comm_m"], r_safe=lp["r_safe_m"], t_max_s=lp["t_max_battery_s"], deadline_s=lm.deadline,
                hop=compliance.longest_hop(links, pos), min_sep=None if math.isinf(s.min_sep) else s.min_sep,
                sep_events=lm.sep_viol, longest_sortie_s=max([lm.longest_sortie, *flying]),
                sortie_events=lm.overtime, fence_exits=lm.geofence, outside_now=sum(1 for f in s.fence_flag.values() if f),
                last_img_s=None if last is None else last["latency_s"], in_deadline=m["in_deadline"],
                images=m["sites_found"], source="metrics.py")
            held = slots_held([{"status": v.status, "state": s.agents[n].state, "slot": s._slot_of(n) or None}
                               for n, v in s.vehicles.items()], airborne=len(self._up(s)))
            rep = sitrep.render(s.t, s.gcs.status, m, s.live.snapshot(), feas,
                                s.gcs.found, recent, s.manifest.roi_count, held)
            roles = hand_overs(self.log)
            return {"type": "slow", "t": s.t, "metrics": m, "net": net,
                    "belief": b64(belief), "belief_max": mx, "known": b64(known),
                    # what a never-searched cell holds now: expected sites out so far / number of cells
                    "belief_ref": s.gcs.belief.expected_spawned(s.t) / lam.size,
                    "sitrep": rep, "roles": roles,
                    "store_forward": s.net.queued_count(("report", "image", "coverage", "candidate", "canopy")),
                    "feasibility": feas,
                    "run_dir": str(s.run_dir) if s.run_dir else None, **recovery_payload(self.metrics),
                    "compliance": lights, "ber_loss": ber_loss(s.sc, lp["ber"])}

    # ------------------------------------------------------------------ commands
    def command(self, msg: dict) -> dict:
        c = msg.get("cmd")
        if c == "reset":                                   # planned outside the lock: the panel stays live
            try:
                self.reset({k: msg.get(k) for k in ("scenario", "seed", "fleet", "params", "policy_mode") if k in msg},
                           start=bool(msg.get("start")))
            except ValueError as e:
                return {"error": f"run not started: {e}"}
            return {"reinit": True}
        with self.lock:
            s = self.sim
            if self.draft and c not in ("pause", "speed", "judge_view"):
                return {"error": "no run yet: press Launch to plan one with the New run settings"}
            if c == "pause":
                self.paused = True
            elif c == "resume":
                self.paused = False
            elif c == "speed":
                self.speed = float(min(max(msg.get("value", 1.0), 0.1), 50.0))
            elif c == "fail_uav":
                v = s.vehicles.get(msg.get("name"))
                if v is None:
                    return {"error": f"no aircraft {msg.get('name')}"}
                if not v.alive or v.status != "ok":     # one click, one disturbance (05 W7.1 gate)
                    return {"error": f"{msg['name']} is already {v.status.replace('_', ' ')}"}
                s.fail_uav(msg["name"])
            elif c == "fail_role":
                pick = [n for n, v in s.vehicles.items() if v.alive and not v.on_ground
                        and role_of(s.agents[n], v) == msg["role"]]
                if pick:
                    s.fail_uav(pick[0])
                else:
                    return {"error": f"no airborne {msg['role']} to fail"}
            elif c == "radio":
                s.set_radio(msg["name"], bool(msg.get("on", False)))
            elif c == "battery_fault":
                s.battery_fault(msg["name"], float(msg.get("multiplier")
                                                   or s.sc.num("console.battery_fault_multiplier")))
            elif c == "restore":
                s.restore(msg["name"])
            elif c == "gcs_outage":
                s.gcs_outage(bool(msg.get("on", True)))
            elif c == "set_param":
                if (err := r_safe_refusal(msg, r_safe_live_top(line_spacing(s), float(s.sc.get("console.r_safe_slider_m")[1])))):
                    return {"error": err}
                return {"value": s.set_param(msg["name"], float(msg["value"]))}
            elif c == "emergency":
                s.emergency(float(msg["x"]), float(msg["y"]), bool(msg.get("spawn_site", True)))
            elif c == "add_uav":
                name = s.add_uav()
                return {"added": name, "reinit_fleet": True}
            elif c == "wind":
                if msg.get("gust"):                      # the panel's button: magnitude from the scenario
                    vx, vy = (float(v) for v in s.sc.get("console.wind_gust_mps"))
                    s.set_wind(vx, vy)
                else:
                    s.set_wind(float(msg.get("vx", 0)), float(msg.get("vy", 0)))
            elif c == "judge_view":
                self.judge_view = bool(msg.get("on", False))
            else:
                return {"error": f"unknown command {c}"}
            self._ingest()
        return {"ok": True}


app = FastAPI(title="C-DAWN Stage 2 console")
CTRL: Controller | None = None


@app.middleware("http")
async def revalidate_static(request, call_next):
    """Browsers re-check the page and its scripts on every load (a cheap 304 when unchanged), so a console
    opened after an update never runs yesterday's cached code."""
    response = await call_next(request)
    if request.url.path == "/" or request.url.path.startswith("/static/"):
        response.headers["Cache-Control"] = "no-cache"
    return response


_CTRL_LOCK = threading.Lock()


def controller():
    global CTRL
    with _CTRL_LOCK:
        return _controller()


def _controller():
    global CTRL
    if CTRL is None:
        backend, why = pick_backend()
        print(f"console backend: {backend.upper()} ({why})", flush=True)
        if backend == "uavsim":
            from .uavsim_source import PANEL_ENV, RUN_ENV, UavsimController
            CTRL = UavsimController(os.environ[RUN_ENV], int(os.environ[PANEL_ENV]))
        else:
            CTRL = Controller()
    return CTRL


@app.get("/")
def index():
    return FileResponse(WEB / "index.html")


@app.get("/api/health")
def health():
    c = controller()
    if c.backend == "uavsim":
        return JSONResponse({"ok": True, "backend": "uavsim", "t": c.t_last, "run_dir": str(c.run_dir)})
    return JSONResponse({"ok": True, "backend": "twin", "t": c.sim.t, "scenario": c.sim.sc.name, "paused": c.paused})


app.mount("/static", StaticFiles(directory=str(WEB)), name="static")


@app.get("/download/events.jsonl")
def download_events():
    """07 D219 (11 §3 "Download logs", S27): the run's own event log, the file the evaluators' scripts and ours read:
    the twin's `runs/<run>/events.jsonl`, or in uavsim the runner's log this console tails. Never `judge.jsonl`."""
    from fastapi import HTTPException
    c = controller()
    run_dir = c.run_dir if c.backend == "uavsim" else getattr(c.sim, "run_dir", None)
    p = None if run_dir is None else Path(run_dir) / "events.jsonl"
    if p is None or not p.is_file():
        raise HTTPException(404, "this run writes no event log")
    return FileResponse(p, media_type="application/x-ndjson", filename=f"{Path(run_dir).name}_events.jsonl")


@app.get("/download/mission_log.zip")
def download_mission_log():
    """07 D253: the run's mission log in the organisers' format (03 S71, 07 D241): the `mission_log/` folder
    (`mission.jsonl`, `images/`, `README.md`) zipped as it is on disk; the `uavsim` runner writes it on every run, the
    twin console since D253."""
    import io
    import zipfile
    from fastapi import HTTPException, Response
    c = controller()
    run_dir = c.run_dir if c.backend == "uavsim" else getattr(c.sim, "run_dir", None)
    d = None if run_dir is None else Path(run_dir) / "mission_log"
    if d is None or not (d / "mission.jsonl").is_file():
        raise HTTPException(404, "this run writes no mission log")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(d.rglob("*")):
            if f.is_file():
                z.write(f, Path("mission_log") / f.relative_to(d))
    name = f"{Path(run_dir).name}_mission_log.zip"
    return Response(buf.getvalue(), media_type="application/zip",
                    headers={"Content-Disposition": f'attachment; filename="{name}"'})


@app.get("/organiser/grass.png")
def organiser_grass():
    """08 U18: their grass texture, served from their checkout (never copied into this repository)."""
    from fastapi import HTTPException
    from .organiser_forest import grass_png
    p = grass_png()
    if p is None:
        raise HTTPException(404, "the organisers' grass texture is not on this machine")
    return FileResponse(p)


@app.get("/organiser/aruco/{marker_id}.png")
def organiser_aruco(marker_id: int):
    """07 D267: their ArUco plate texture for one id, served from their checkout (never copied into this repository).
    The console draws it only where our swarm reported that id (web/scene/organiser.js)."""
    from fastapi import HTTPException
    from .organiser_forest import aruco_png
    p = aruco_png(marker_id)
    if p is None:
        raise HTTPException(404, "the organisers' marker texture is not on this machine")
    return FileResponse(p)


@app.websocket("/ws")
async def ws(sock: WebSocket):
    await sock.accept()
    c = await asyncio.to_thread(controller)        # never on the event loop: the page and other clients stay served
    while not getattr(c, "ready", lambda: True)():     # uavsim: wait for the runner's provenance and fleet
        await sock.send_text(json.dumps({"type": "waiting", "backend": c.backend,
                                         "text": f"waiting for the runner's log in {c.run_dir}"}))
        await asyncio.sleep(1.0)
    await sock.send_text(json.dumps(await asyncio.to_thread(c.init_payload)))
    since = 0
    t_slow = 0.0
    version = c.version
    progress_n = 0

    async def reader():
        nonlocal since, version
        while True:
            try:
                msg = json.loads(await sock.receive_text())
                if not isinstance(msg, dict):
                    raise ValueError("not an object")
            except ValueError as e:                      # a bad message is answered, not the end of the panel's connection
                await sock.send_text(json.dumps({"type": "ack", "cmd": None, "error": f"bad message: {e}"}))
                continue
            res = await asyncio.to_thread(c.command, msg)
            if res.get("reinit"):
                since = 0
                version = c.version
                await sock.send_text(json.dumps(c.init_payload()))
            elif res.get("reinit_fleet"):
                await sock.send_text(json.dumps({"type": "fleet", "fleet": [
                    {"name": v.name, "sysid": v.sysid, "pad": list(v.pad)} for v in c.sim.vehicles.values()]}))
            await sock.send_text(json.dumps({"type": "ack", "cmd": msg.get("cmd"), **res}))

    task = asyncio.create_task(reader())
    try:
        while True:
            if c.version != version:          # another client reset the run, or a new runner log
                version = c.version
                since = 0
                await sock.send_text(json.dumps(await asyncio.to_thread(c.init_payload)))
            p = getattr(c, "progress", None)          # a run being planned: its step, for the loading card
            if p and p["n"] != progress_n:
                progress_n = p["n"]
                await sock.send_text(json.dumps({"type": "progress", "step": p["step"]}))
            st = await asyncio.to_thread(c.state_payload, since)
            if st["log"]:
                since = st["log"][-1]["id"]
            await sock.send_text(json.dumps(st))
            now = time.time()
            if now - t_slow > 1.0:
                t_slow = now
                await sock.send_text(json.dumps(await asyncio.to_thread(c.slow_payload)))
            if task.done():
                break
            await asyncio.sleep(0.1)
    except (WebSocketDisconnect, RuntimeError):
        pass
    finally:
        task.cancel()


def main() -> None:
    import uvicorn
    host = os.environ.get("CDAWN_HOST", "127.0.0.1")
    port = int(os.environ.get("CDAWN_PORT", "8765"))
    if host not in ("127.0.0.1", "localhost", "::1"):
        print(f"console on {host}:{port}, open to the network with no login", flush=True)
    uvicorn.run(app, host=host, port=port, log_level="warning")


if __name__ == "__main__":
    main()
