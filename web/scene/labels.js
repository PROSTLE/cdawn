// Labels for the 3D view and the 2D map, one rule for both (display only).
// "Compact" mode: every flying drone carries a small round badge with its number in its role colour, fixed above it,
// hollow while it is out of radio contact. A drone that is down (switched off, failed) carries a red-crossed number
// chip ("✕ 3") instead, and down drones whose chips would overlap on screen share one chip ("✕ 0 · 3 · 17", or
// "✕ 9 down" past three): a pile of "UAV-n · off" tags at one spot read as "off ff off". A drone gets a full name tag
// only when it is selected or hovered, or has its radio off; the tag then says what it is doing (outer search,
// confirming, carrying data, returning, time out of contact, off). "Full" is the console as it was: a fixed name tag on every flying drone. "None"
// labels nothing.
// Every label sits right above what it names and never moves on its own (labels that dodged each other read as
// glitchy); where two overlap, the more important is drawn on top (labelOrder).

export const AWAY_GRACE_S = 5;         // sim seconds out of contact before a tag counts the time (take-offs blink)
const ATTN_ROLES = { EXC: 'outer search', CNF: 'confirming', MUL: 'carrying data' };
// Agent states of a drone at rest on the ground (cdawn/autonomy/agent.py: every state outside AIRBORNE_STATES): on its pad,
// or down on an open-ground spot (07 D142). `agl` cannot tell: a uavsim drone on the ground reads about 0.2 m.
export const PAD_STATES = ['PAD_READY', 'CHARGING'];
export const GROUND_STATES = [...PAD_STATES, 'LANDED_OUT'];
/** On the ground and not failed: no badge and no tag unless selected or hovered (a switched-off drone keeps "off"). */
export const resting = (d) => d.status === 'ok' && GROUND_STATES.includes(d.state);
const flying = (d) => d.status === 'ok' && d.agl > 0 && !GROUND_STATES.includes(d.state);

/** Keeps, per drone, the sim time it lost its route to the GCS (`away`: Map name -> t). */
export function trackAway(st, away) {
  const seen = new Set();
  for (const d of st.drones || []) {
    if (flying(d) && d.connected === false) { seen.add(d.name); if (!away.has(d.name)) away.set(d.name, st.t); }
  }
  for (const n of [...away.keys()]) if (!seen.has(n)) away.delete(n);
}

const awayFor = (d, st, away) => { const a = away?.get(d.name); return a != null && st.t - a >= AWAY_GRACE_S ? st.t - a : null; };

/** Why a drone gets a name tag in "compact" mode instead of its badge, or null. */
export function attention(d, st, { sel, hover, away }) {
  if (d.name === sel) return 'selected';
  if (d.name === hover) return 'hover';
  if (d.status !== 'ok') return 'down';                // the crossed chip, not a tag
  if (!flying(d)) return null;
  if (d.radio === false) return 'radio';
  return null;
}

/** The text of a drone's label. */
// Names differ by simulator: the twin's `uav_15`, uavsim's `ardupilot_iris_gimbal_15`. The display uses the trailing
// number for both; the full name stays in tooltips so it can be matched to the organisers' logs.
const droneNum = (name) => /(\d+)$/.exec(name ?? '')?.[1];
export const badgeText = (name) => droneNum(name) ?? name;
export const shortName = (name) => { const n = droneNum(name); return n != null ? `UAV-${n}` : (name ?? ''); };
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
export function dronePrio(why) { return why === 'selected' || why === 'hover' ? 0 : 2; }

// ------------------------------------------------------------------ down drones
/** The chip of one down drone, and of a group of them (numbers sorted). */
export const DOWN_PRIO = 7;               // under every live drone's badge (6), so the live ones stay readable
export const downText = (name) => `✕ ${badgeText(name)}`;
export const downGroupText = (nums) => {
  const n = nums.slice().sort((a, b) => (+a) - (+b) || String(a).localeCompare(String(b)));
  return n.length <= 3 ? `✕ ${n.join(' · ')}` : `✕ ${n.length} down`;
};
/**
 * Down drones' chips grouped by where they fall on screen: items [{x, y, num, ...}] in px. Two chips (or groups) whose
 * centres are closer than rx across and ry down would overlap (chips are wider than tall), so they merge, until no two
 * do. Returns [{x, y, items}] (centre = mean of the members). At most a few dozen drones: the plain loop is cheap.
 */
export function groupDown(items, rx = 40, ry = 18) {
  const groups = items.map((it) => ({ x: it.x, y: it.y, items: [it] }));
  for (let merged = true; merged;) {
    merged = false;
    for (let i = 0; i < groups.length && !merged; i++) for (let j = i + 1; j < groups.length; j++) {
      const a = groups[i], b = groups[j];
      if (Math.abs(a.x - b.x) >= rx || Math.abs(a.y - b.y) >= ry) continue;
      const na = a.items.length, nb = b.items.length;
      a.x = (a.x * na + b.x * nb) / (na + nb); a.y = (a.y * na + b.y * nb) / (na + nb);
      a.items.push(...b.items); groups.splice(j, 1); merged = true; break;
    }
  }
  return groups;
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
 * A site's label in parts: icon (SITE_ICON key), name ("M1 wreckage"), state, check (reported with its image: a check
 * mark) and late (shown in amber: the time when the report and image came after the deadline, S24, or the image's
 * status while it is not in). States: ok (inside the deadline), late (in, after it), pending (on its way, inside it),
 * missing (still not in after it), unknown (no marker id decoded). A late site is still found: it counts for
 * mission completion and misses only the 10 s rule, so its marker stays green and only its time is amber.
 */
export function siteParts(f, deadline, t) {
  const type = f.type ?? f.type_class ?? 'site', name = type.replace(/_/g, ' ');
  const icon = SITE_ICON[type] ? type : 'site';
  if (!(f.marker_id != null && f.marker_id >= 0)) return { icon, name: `${name} (id ?)`, state: 'unknown', check: false, late: '' };
  const id = `M${f.marker_id} ${name}`;
  if (f.img_lat != null) return f.img_lat <= deadline ? { icon, name: id, state: 'ok', check: true, late: '' } : { icon, name: id, state: 'late', check: true, late: `${f.img_lat.toFixed(1)} s` };
  return siteLate(f, deadline, t) ? { icon, name: id, state: 'missing', check: false, late: 'image missing' } : { icon, name: id, state: 'pending', check: false, late: 'image pending' };
}
// The site pin (24 x 30, tip at the bottom centre, on the site): green when reported (a late one keeps green and gets
// an amber dot), white while its image is on its way, amber when the image is still missing after the deadline,
// grey when no marker id was decoded; the mark inside says which. Details on hover, the report on a click.
export const PIN_BODY = 'M12 29s-9-9.3-9-16.5a9 9 0 0 1 18 0C21 19.7 12 29 12 29Z';
export const PIN_MARK = {
  ok: 'M7.5 12.5l3 3 6-6', late: 'M7.5 12.5l3 3 6-6', pending: 'M8 12.5h.01 M12 12.5h.01 M16 12.5h.01',
  missing: 'M12 7.5v5.5 M12 16.5h.01', unknown: 'M9.6 9.6a2.5 2.5 0 1 1 3.4 2.3c-.6.3-1 .8-1 1.5v.6 M12 16.6h.01',
};
/** Plain text of a site label (change detection). */
export function siteText(f, deadline, t) { const p = siteParts(f, deadline, t); return `${p.name}${p.check ? ' ✓' : ''}${p.late ? ` · ${p.late}` : ''}`; }

/** Late: its image came after the deadline, or is still missing after it (a pending image inside it is not late). */
export const siteLate = (f, deadline, t) => f.marker_id != null && f.marker_id >= 0 && (f.img_lat != null ? f.img_lat > deadline : f.t != null && t - f.t > deadline);

// ------------------------------------------------------------------ order
/** Draw order: least important first, so the most important ends on top where labels overlap. */
export const labelOrder = (a, b) => b.prio - a.prio;
