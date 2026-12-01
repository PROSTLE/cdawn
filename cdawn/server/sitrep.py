"""Situation report: deterministic, every number taken from logged state (docs/01 M11, decision D5).

An optional LLM rephraser (e.g. the team's MetaMuse key) can be enabled later with
CDAWN_LLM_ENDPOINT and CDAWN_LLM_KEY. It may only reword the deterministic text; it is never a
source of numbers, and it is OFF unless both variables are set. No network call happens otherwise.
"""

from __future__ import annotations

import os


def _fmt_t(t: float) -> str:
    return f"T+{int(t // 60):02d}:{int(t % 60):02d}"


def render(t: float, status: dict, metrics: dict, live: dict, feas: dict, found: list[dict],
           recent: list[dict], n_sites: int, held: dict | None = None) -> dict:
    lines = []
    lines.append(f"SITREP {_fmt_t(t)}")
    lines.append("1. SITUATION")
    lines.append(f"   Sites reported to GCS: {len(found)} of {n_sites} expected (published total).")
    exp = status.get("expected_spawned")
    if exp is not None:
        lines.append(f"   Expected to exist by now (published timing rule): {exp:.1f}.")
    if feas.get("mode") == "conveyor" and held is not None:     # 07 D219: the line's slots, as the Network tab counts them
        lines.append(f"   Airborne {held.get('airborne', 0)}; link slots held {held.get('link', 0)}/{feas.get('link_slots', '–')}; "
                     f"search slots held {held.get('search', 0)}/{feas.get('search_slots', '–')}.")
    else:
        lines.append(f"   Airborne {status.get('airborne', 0)}; relays on station {status.get('relays_flying', 0)}"
                     f"/{status.get('relays_needed', 0)}; tethered searchers {status.get('searchers', 0)}; "
                     f"store-and-forward searchers {status.get('untethered_searchers', 0)}.")
    lines.append("2. COMMUNICATIONS")
    conn = metrics.get("connectivity")
    lines.append(f"   R_COMM {live['r_comm_m']:.0f} m (ceiling {live['r_comm_ceiling_m']:.0f}), operator BER {live['ber']:.1e}.")
    if conn is not None:
        lines.append(f"   Connectivity {conn * 100:.1f}% of airborne time; downtime {metrics.get('downtime_s', 0)} drone-s "
                     f"(summed over the drones) over {metrics.get('outages', 0)} outages.")
    p50 = metrics.get("detect_to_gcs_p50_s")
    if p50 is not None:
        lines.append(f"   Detection-to-GCS (with image) p50 {p50} s, p95 {metrics.get('detect_to_gcs_p95_s')} s; "
                     f"{metrics.get('in_deadline', 0)} within the deadline.")
    lines.append("3. FEASIBILITY")
    lines.append(f"   {feas.get('line') or feas.get('note', '')}")
    if feas.get("mode") == "conveyor" and feas.get("fleet_needed") is not None:
        lines.append(f"   Line: {feas.get('link_slots')} link + {feas.get('search_slots')} search slots airborne; "
                     f"fleet needed {feas.get('fleet_needed')}, rotation every {feas.get('period_s')} s.")
    elif feas.get("relays_for_farthest_point") is not None:
        lines.append(f"   Relays for farthest point: {feas.get('relays_for_farthest_point')}; "
                     f"sustained drones on task: {feas.get('sustained_on_task')}.")
    lines.append("4. RECENT EVENTS")
    for e in recent[-6:]:
        lines.append(f"   {_fmt_t(e.get('t', 0))} {e.get('text', e.get('ev'))}")
    lines.append("5. RECOMMENDATIONS")
    recs = []
    if status.get("lost"):
        recs.append(f"Lost aircraft: {', '.join(status['lost'])}. Tasks re-planned; dispatch recovery team.")
    if conn is not None and conn < 0.6:
        recs.append("Connectivity below 60%: consider raising fleet size or shrinking the active frontier.")
    if not feas.get("full_area_reachable_simultaneously", True):
        recs.append("Part of the area is not held connected at this R_COMM and fleet: "
                    "sites there are reported by store-and-forward.")
    if not recs:
        recs.append("Continue survey operations.")
    lines += [f"   - {r}" for r in recs]
    lines.append(f"   Evidence: {len(recent)} logged events; numbers computed from the run log.")
    return {"text": "\n".join(lines), "llm": llm_enabled()}


def llm_enabled() -> bool:
    return bool(os.environ.get("CDAWN_LLM_ENDPOINT") and os.environ.get("CDAWN_LLM_KEY"))
