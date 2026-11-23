// Labels for the 3D view and the 2D map, one rule for both (display only).
// "Compact" mode: every flying drone carries a small round badge with its number in its role colour, fixed above it
// (it never moves on its own, so it cannot twitch), and a drone gets a full name tag only when it needs a look:
// selected or hovered, failed, radio off, out of radio contact for more than a few seconds (with the time), or doing
// something the line does not (outer search, confirming a site, carrying data home). A drone flying home out of
// contact is routine and keeps its badge, drawn hollow like every out-of-contact badge; so do drones that lose contact
// together (more than AWAY_FEW: a cut route shows as a row of hollow badges, not a pile of tags). "Full" is the console as it was:
// a fixed name tag on every flying drone. "None" labels nothing.
// Tags and site labels are placed as on air-traffic displays: the most important first, each on a free spot around its
// anchor with a thin leader line when it is not right above it. A tag leaves its spot only after the spot has been
// taken for SLOT_HOLD_S and slides to the new one; it hides only after HOLD_S with no free spot and comes back only
// after HOLD_S with one, so labels neither jump nor blink (07 D177). Labels of things that do not move (sites, the
// GCS) are placed against each other only, so they stay put while drones fly past; drone tags give way to them.

/** Places the labels of things that do not move first, then the drones' tags around them (two memories). */
export function placeAll(statics, movers, fixedRects, memS, memM, dt, W, H) {
  const a = placeLabels(statics, [], memS, dt, W, H);
  const rects = a.map(({ item, x, y }) => ({ x0: x, y0: y, x1: x + item.w, y1: y + item.h }));
  return a.concat(placeLabels(movers, rects.concat(fixedRects), memM, dt, W, H));
}

export const AWAY_GRACE_S = 5;         // sim seconds out of contact before a drone is called out (take-offs blink)
const AWAY_FEW = 2;                    // more drones out of contact at once (a cut route): hollow badges only, no tags
const HOLD_S = 1.0;                    // wall seconds with no free spot before a label hides, and with one before it returns
const SLOT_HOLD_S = 0.6;               // wall seconds a label's spot must stay taken before the label moves
const SLIDE = 6;                       // 1/s: how fast a moved label slides to its new spot
const ATTN_ROLES = { EXC: 'outer search', CNF: 'confirming', MUL: 'carrying data' };
const GROUPS = [['RLY', 'link', 'Relay chain'], ['SCT', 'search', 'Search line']];
const flying = (d) => d.status === 'ok' && d.agl > 0 && d.state !== 'PAD_READY' && d.state !== 'CHARGING';

/** Keeps, per drone, the sim time it lost its route to the GCS (`away`: Map name -> t). */
export function trackAway(st, away) {
  const seen = new Set();
  for (const d of st.drones || []) {
    if (flying(d) && d.connected === false) { seen.add(d.name); if (!away.has(d.name)) away.set(d.name, st.t); }
  }
  for (const n of [...away.keys()]) if (!seen.has(n)) away.delete(n);
  away.crowd = (st.drones || []).filter((d) => d.role !== 'RTN' && away.has(d.name) && st.t - away.get(d.name) >= AWAY_GRACE_S).length;
}

const awayFor = (d, st, away) => { const a = away?.get(d.name); return a != null && st.t - a >= AWAY_GRACE_S ? st.t - a : null; };

/** Why a drone gets its own label in "important" mode, or null. */
export function attention(d, st, { sel, hover, away }) {
  if (d.name === sel) return 'selected';
  if (d.name === hover) return 'hover';
  if (d.status !== 'ok') return 'fault';
  if (!flying(d)) return null;
  if (d.radio === false) return 'radio';
  if (awayFor(d, st, away) != null && d.role !== 'RTN' && (away?.crowd ?? 0) <= AWAY_FEW) return 'away';   // flying home out of range is routine: its badge goes hollow
  if (ATTN_ROLES[d.role]) return 'role';
  return null;
}

/** The text of a drone's label. */
export const badgeText = (name) => name.replace(/^uav_/, '');
export function droneText(d, st, name, mode, away) {
  if (mode === 'full') return `${name} ${d.role}${d.connected === false ? ' ⦸' : ''}`;
  const parts = [name];
  if (d.status !== 'ok') parts.push('off');
  else if (d.radio === false) parts.push('radio off');
  else if (ATTN_ROLES[d.role]) parts.push(ATTN_ROLES[d.role]);
  else if (d.role === 'RTN') parts.push('returning');
  const a = d.status === 'ok' ? awayFor(d, st, away) : null;
  if (a != null) parts.push(`⦸ ${Math.round(a)} s`);
  return parts.join(' · ');
}

/** Label priority: 0 is placed first and never hidden (with 1). */
export function dronePrio(why) { return why === 'selected' || why === 'hover' ? 0 : why === 'fault' ? 1 : 2; }

/** One tag per group of the line: { key, role, text, anchor (drone name) }. Counts as the Network tab's. */
export function groupTags(st, feasibility) {
  const air = (st.drones || []).filter(flying), hasSlots = air.some((d) => d.slot);
  const out = [];
  for (const [role, kind, title] of GROUPS) {
    const m = air.filter((d) => d.role === role); if (!m.length) continue;
    const held = hasSlots ? air.filter((d) => d.slot?.slot != null && d.slot.slot_kind === kind).length : m.length;
    const total = feasibility?.mode === 'conveyor' ? feasibility?.[`${kind}_slots`] : null;
    const cx = m.reduce((s, d) => s + d.pos[0], 0) / m.length, cy = m.reduce((s, d) => s + d.pos[1], 0) / m.length;
    let best = m[0], bd = Infinity;
    for (const d of m) { const q = Math.hypot(d.pos[0] - cx, d.pos[1] - cy); if (q < bd) { bd = q; best = d; } }
    out.push({ key: `g:${role}`, role, text: total ? `${title} · ${held}/${total}` : `${title} · ${held}`, anchor: best.name });
  }
  return out;
}

// Site markers: one style for every type (every site counts the same); a line icon per type only to tell them apart.
// 16 x 16 SVG path data, drawn as strokes: used as inline SVG in the 3D labels and as Path2D on the 2D map.
export const SITE_ICON = {
  survivor: 'M10 4.5a2 2 0 1 1-4 0a2 2 0 1 1 4 0Z M8 6.5v4 M4.5 8h7 M8 10.5l-2.5 4 M8 10.5l2.5 4',
  tent: 'M1.5 13.5L8 2.5l6.5 11Z M8 7.5l-2.5 6 M8 7.5l2.5 6',
  crate: 'M2.5 2.5h11v11h-11Z M2.5 2.5l11 11 M13.5 2.5l-11 11',
  signal_fire: 'M8 1.8c2.6 3 4.5 5 4.5 8a4.5 4.5 0 0 1-9 0c0-1.8 1-3 2-4c0 1.6.8 2.6 1.8 2.9C7.5 6.8 7.5 4.5 8 1.8Z',
  wreckage: 'M1.5 10.5l4-2 2 2.5 3-5 4 2.5 M3 13.5h10 M6 4.5l1.5-2 M10.5 4l2-1.5',
  site: 'M8 14.5s-5-4.6-5-8.5a5 5 0 0 1 10 0c0 3.9-5 8.5-5 8.5Z M9.6 6a1.6 1.6 0 1 1-3.2 0a1.6 1.6 0 1 1 3.2 0Z',
};
export const siteKey = (f) => `${f.marker_id ?? f.type_class}:${f.xy[0]}:${f.xy[1]}`;

/**
 * A site's label in parts: icon (SITE_ICON key), name ("M1 wreckage"), state ok | late | pending | unknown, and
 * tail: "✓" when the report and its image came inside the deadline (the time is on the scorecard and in Reports),
 * the time when late, "image pending" while it is on its way.
 */
export function siteParts(f, deadline, t) {
  const type = f.type ?? f.type_class ?? 'site', name = type.replace(/_/g, ' ');
  const icon = SITE_ICON[type] ? type : 'site';
  if (!(f.marker_id != null && f.marker_id >= 0)) return { icon, name: `${name} (id ?)`, state: 'unknown', tail: '' };
  const id = `M${f.marker_id} ${name}`;
  if (f.img_lat != null) return f.img_lat <= deadline ? { icon, name: id, state: 'ok', tail: '✓' } : { icon, name: id, state: 'late', tail: `${f.img_lat.toFixed(1)} s` };
  return siteLate(f, deadline, t) ? { icon, name: id, state: 'late', tail: 'image missing' } : { icon, name: id, state: 'pending', tail: 'image pending' };
}
/** Plain text of a site label (2D map width, tests). */
export function siteText(f, deadline, t) { const p = siteParts(f, deadline, t); return p.tail === '✓' ? `${p.name} ✓` : p.tail ? `${p.name} · ${p.tail}` : p.name; }
/** Late: its image came after the deadline, or is still missing after it (a pending image inside it is not late). */
export const siteLate = (f, deadline, t) => f.marker_id != null && f.marker_id >= 0 && (f.img_lat != null ? f.img_lat > deadline : f.t != null && t - f.t > deadline);

// ------------------------------------------------------------------ placement
function candidates(ax, ay, w, h) {
  return [
    [ax - w / 2, ay - h - 12],                 // right above: no leader line
    [ax + 14, ay - h - 16], [ax - w - 14, ay - h - 16],
    [ax + 16, ay - h / 2], [ax - w - 16, ay - h / 2],
    [ax - w / 2, ay + 14],
    [ax + 24, ay - h - 40], [ax - w - 24, ay - h - 40], [ax - w / 2, ay - h - 48],
  ];
}
const hit = (a, b) => a.x0 < b.x1 && b.x0 < a.x1 && a.y0 < b.y1 && b.y0 < a.y1;

/**
 * Places labels. items: [{ key, ax, ay, w, h, prio }] in screen pixels; obstacles: rects no label may cover;
 * mem: Map kept between frames; dt: wall seconds since the last call; W, H: the view.
 * Returns [{ item, x, y, leader: [x, y] | null }] for the labels shown; a label with prio <= 1 is always shown.
 */
export function placeLabels(items, obstacles, mem, dt, W, H) {
  const taken = obstacles.slice(), out = [], seen = new Set(), k = 1 - Math.exp(-dt * SLIDE);
  for (const it of items.slice().sort((a, b) => a.prio - b.prio)) {
    seen.add(it.key);
    const C = candidates(it.ax, it.ay, it.w, it.h).map(([x, y]) => ({ x0: x, y0: y, x1: x + it.w, y1: y + it.h }));
    const free = C.map((r) => r.x0 >= 2 && r.y0 >= 2 && r.x1 <= W - 2 && r.y1 <= H - 2 && !taken.some((t) => hit(t, r)));
    let m = mem.get(it.key);
    if (!m) { const i = free.indexOf(true); mem.set(it.key, (m = { slot: Math.max(i, 0), stuck: 0, none: 0, free: 0, hidden: false, ox: null, oy: null })); }
    if (free[m.slot]) m.stuck = 0;
    else { m.stuck += dt; if (m.stuck > SLOT_HOLD_S) { const i = free.indexOf(true); if (i >= 0) { m.slot = i; m.stuck = 0; } } }
    const pinned = it.prio <= 1;
    if (free.some(Boolean)) { m.none = 0; if (m.hidden) { m.free += dt; if (m.free > HOLD_S || pinned) m.hidden = false; } }
    else { m.free = 0; m.none += dt; if (!pinned && m.none > HOLD_S) m.hidden = true; }
    if (m.hidden) continue;
    const r = C[m.slot]; taken.push(r);
    const tx = r.x0 - it.ax, ty = r.y0 - it.ay;
    if (m.ox == null) { m.ox = tx; m.oy = ty; } else { m.ox += (tx - m.ox) * k; m.oy += (ty - m.oy) * k; }
    const x = it.ax + m.ox, y = it.ay + m.oy;
    const lx = Math.min(Math.max(it.ax, x), x + it.w), ly = Math.min(Math.max(it.ay, y), y + it.h);
    const above = Math.abs(m.ox + it.w / 2) < 2 && Math.abs(m.oy + it.h + 12) < 2;
    out.push({ item: it, x, y, leader: above ? null : [lx, ly] });
  }
  for (const key of [...mem.keys()]) if (!seen.has(key)) mem.delete(key);
  return out;
}
