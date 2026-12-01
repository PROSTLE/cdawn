// The 2D map (B06, 07 D177): a flat, north-up view of the same state the 3D view draws, fitted to its panel (no
// zoom or pan: the 500 m area fits at about a pixel per metre). The ground is the world itself: the organisers' grass
// texture (init.organiser_look, else a plain grass colour) and every tree in init.trees as a crown seen from above,
// drawn once into a cached layer. Over it: ground no camera has seen yet is dimmed, from the footprints of every
// airborne camera near the search layer (init.camera and init.search_agl_m, the drones' own altitude and heading; every
// airborne camera decodes, relays included, 07 D212). Ground seen by a drone with no route to the GCS (an excursion
// over the area the line never reaches, B12) is only half lit until that drone is back in radio contact: the GCS
// does not know it yet. Then the fence, the GCS and its pads, the line's slots, the radio links, short trails, every aircraft in
// its role colour and the sites the swarm reported. Nothing here is computed from anything the 3D view does not
// already receive. Positions are the 3D glyphs' smoothed ones, so both views move the same way.

import { attention, droneText, dronePrio, badgeText, downGroupText, groupDown, resting, siteText, siteLate, siteParts, siteKey, SITE_ICON, PIN_BODY, PIN_MARK, labelOrder } from './labels.js';
import { flyingRoutes } from './links.js';
const ICON = Object.fromEntries(Object.entries(SITE_ICON).map(([k, d]) => [k, new Path2D(d)]));
const PIN = new Path2D(PIN_BODY), MARK = Object.fromEntries(Object.entries(PIN_MARK).map(([k, d]) => [k, new Path2D(d)]));
const PIN_S = 0.75;                       // the pin at 18 x 22.5 px, its tip on the site

const ROUTE_OK = '#e6edf3', WEAK = '#ffc53d', BAD = '#ff5a52', JUDGE = '#8b5cf6', INK = '#0c0f13', OK = '#3fcf8e';
const NICE = [5, 10, 20, 25, 50, 100, 200, 250, 500, 1000];
const TRAIL_S = 25;                      // seconds of trail behind each airborne drone
const COV_RES = 2;                       // metres per pixel of the camera-coverage layer
const CROWN = ['#22391c', '#2b4622', '#1d3218', '#335128', '#274020'];    // crown greens, picked by species

export function createMap(host, ctx) {
  // ctx: { S, fleet, dec(b64, Type), roleColor(role) -> '#rrggbb', uavName, onSelect(name), onPlace(x, y), siteColor(f) }
  const cv = document.createElement('canvas'); cv.className = 'map2d'; cv.hidden = true; host.appendChild(cv);
  const g = cv.getContext('2d');
  const V = { k: 1, ox: 0, oy: 0, W: 0, H: 0, dpr: 1 };
  let hover = null, hoverSite = null, active = false;
  // cached layers: the ground (grass + trees + apron), and the camera coverage in world pixels
  const bg = document.createElement('canvas'), bgc = bg.getContext('2d');
  let bgKey = '', grass = null, grassFor = null;
  let cov = null, covc = null, covInit = null, lastT = -1;
  // held: ground seen by a drone out of radio contact, per drone, until it is back in contact (then moved into cov)
  let held = null, heldc = null, mix = null, mixc = null, mixDirty = true;
  const trails = new Map(), prevFp = new Map(), pending = new Map();

  const X = (x) => V.ox + V.k * x, Y = (y) => V.oy - V.k * y;

  function bounds() {
    const I = ctx.S.init, [x0, x1, y0, y1] = I.extent, xs = [x0, x1, I.gcs[0]], ys = [y0, y1, I.gcs[1]];
    for (const p of I.pads) { xs.push(p[0]); ys.push(p[1]); }
    return [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  }
  function fit() {
    if (!ctx.S.init || !V.W) return;
    const [x0, x1, y0, y1] = bounds(), m = 30;
    V.k = Math.min((V.W - 2 * m) / (x1 - x0), (V.H - 2 * m) / (y1 - y0));
    V.ox = V.W / 2 - V.k * (x0 + x1) / 2; V.oy = V.H / 2 + V.k * (y0 + y1) / 2;
  }
  function resize() {
    const r = host.getBoundingClientRect(); V.dpr = Math.min(window.devicePixelRatio || 1, 2);
    if (r.width === V.W && r.height === V.H) return;
    V.W = r.width; V.H = r.height; cv.width = Math.round(V.W * V.dpr); cv.height = Math.round(V.H * V.dpr);
    fit();
  }

  // ------------------------------------------------------------------ the ground layer, built once per size and world
  function loadGrass(I) {
    if (grassFor === I) return; grassFor = I; grass = null;
    if (!I.organiser_look?.grass_png) return;
    const img = new Image(); img.onload = () => { if (grassFor === I) { grass = img; bgKey = ''; } }; img.src = '/organiser/grass.png';
  }
  function rng(seed) { let s = seed >>> 0 || 1; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); }
  function buildGround() {
    const I = ctx.S.init, key = `${V.W}x${V.H}@${V.dpr}|${V.k}|${!!grass}`;
    if (bgKey === key && bg._init === I) return;
    bgKey = key; bg._init = I;
    bg.width = cv.width; bg.height = cv.height;
    const b = bgc; b.setTransform(V.dpr, 0, 0, V.dpr, 0, 0);
    // grass everywhere: their texture at their tile size, else a plain grass colour with a little mottling
    b.fillStyle = '#4d6339'; b.fillRect(0, 0, V.W, V.H);
    const tile = I.organiser_look?.grass_tile_m;
    if (grass && tile) {
      const p = b.createPattern(grass, 'repeat'), s = (tile * V.k) / grass.width;
      p.setTransform(new DOMMatrix().translate(X(0), Y(0)).scale(s)); b.fillStyle = p; b.fillRect(0, 0, V.W, V.H);
    } else {
      const r = rng((I.seed ?? 1) ^ 0x2f6b1d), n = Math.round(V.W * V.H / 40);
      for (let i = 0; i < n; i++) { b.fillStyle = r() < 0.5 ? 'rgba(255,255,230,.035)' : 'rgba(0,0,0,.06)'; b.fillRect(r() * V.W, r() * V.H, 1 + r() * 2, 1 + r() * 2); }
    }
    // graded darker and greyer so the overlays read (as the 3D view does, 07 D174); outside the area darker still
    b.fillStyle = 'rgba(16,24,12,.3)'; b.fillRect(0, 0, V.W, V.H);
    const [x0, x1, y0, y1] = I.extent;
    b.save(); b.beginPath(); b.rect(0, 0, V.W, V.H); b.rect(X(x0), Y(y1), V.k * (x1 - x0), V.k * (y1 - y0)); b.fillStyle = 'rgba(6,9,7,.55)'; b.fill('evenodd'); b.restore();
    // the GCS apron and its pads
    if (I.apron_r) { b.fillStyle = 'rgba(206,204,190,.10)'; b.beginPath(); b.arc(X(I.gcs[0]), Y(I.gcs[1]), I.apron_r * V.k, 0, Math.PI * 2); b.fill(); }
    for (const p of I.pads) {
      b.beginPath(); b.arc(X(p[0]), Y(p[1]), Math.max(1.8, I.pad_radius * V.k), 0, Math.PI * 2);
      b.fillStyle = 'rgba(196,198,188,.30)'; b.fill(); b.strokeStyle = 'rgba(230,232,222,.35)'; b.lineWidth = 0.8; b.stroke();
    }
    // trees from above: a shadow to the south-east, then the crown, lit from the north-west
    const T = I.trees; if (!T?.n || !ctx.dec) return;
    const d = ctx.dec(T.data, Float32Array), r = rng((I.seed ?? 1) ^ 0x51ed270b);
    b.fillStyle = 'rgba(0,0,0,.38)';
    for (let i = 0; i < T.n; i++) {
      const rad = Math.max(1.4, d[i * 7 + 4] * V.k), o = rad * 0.45;
      b.beginPath(); b.arc(X(d[i * 7]) + o, Y(d[i * 7 + 1]) + o, rad, 0, Math.PI * 2); b.fill();
    }
    for (let i = 0; i < T.n; i++) {
      const x = X(d[i * 7]), y = Y(d[i * 7 + 1]), rad = Math.max(1.4, d[i * 7 + 4] * V.k), sp = d[i * 7 + 6] | 0;
      const base = CROWN[(sp + (r() < 0.3 ? 1 : 0)) % CROWN.length];
      if (rad < 2.5) { b.fillStyle = base; b.beginPath(); b.arc(x, y, rad, 0, Math.PI * 2); b.fill(); continue; }
      const gr = b.createRadialGradient(x - rad * 0.35, y - rad * 0.35, rad * 0.1, x, y, rad);
      gr.addColorStop(0, 'rgba(150,185,105,.6)'); gr.addColorStop(0.6, 'rgba(0,0,0,0)'); gr.addColorStop(1, 'rgba(0,0,0,.3)');
      b.fillStyle = base; b.beginPath(); b.arc(x, y, rad, 0, Math.PI * 2); b.fill(); b.fillStyle = gr; b.fill();
    }
  }

  // ------------------------------------------------------------------ fed every state: camera coverage and trails
  function resetFeeds() { cov = null; covInit = null; trails.clear(); prevFp.clear(); pending.clear(); lastT = -1; }
  function stamp(c, [cx, cy, yaw, l, w]) { c.save(); c.translate(cx, cy); c.rotate(-yaw); c.fillRect(-l, -w, 2 * l, 2 * w); c.restore(); }
  const layer = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return [c, c.getContext('2d')]; };
  function redrawHeld() {
    heldc.clearRect(0, 0, held.width, held.height); heldc.fillStyle = '#000';
    for (const list of pending.values()) for (const f of list) stamp(heldc, f);
  }
  function feed(st) {
    const I = ctx.S.init; if (!I || !st) return;
    if (st.t < lastT) resetFeeds();                                        // a new run or a rewind
    lastT = st.t;
    const [x0, x1, y0, y1] = I.extent;
    if (covInit !== I) {
      covInit = I; const w = Math.ceil((x1 - x0) / COV_RES), h = Math.ceil((y1 - y0) / COV_RES);
      [cov, covc] = layer(w, h); [held, heldc] = layer(w, h); [mix, mixc] = layer(w, h); mixDirty = true;
      covc.fillStyle = 'rgba(4,7,5,.4)'; covc.fillRect(0, 0, w, h);
      covc.globalCompositeOperation = 'destination-out'; covc.fillStyle = '#000';
    }
    // a camera counts near the search layer only: above it (the return and cruise layers) it reads no plate
    const cam = I.camera, zMax = I.search_agl_m != null ? I.search_agl_m + 0.5 * (st.params?.r_safe_m ?? 0) : Infinity;
    let heldChanged = false;
    for (const d of st.drones || []) {
      const up = d.agl > 0 && d.status === 'ok' && d.state !== 'PAD_READY' && d.state !== 'CHARGING';
      const away = d.connected === false;                                  // no route to the GCS (uavsim: unknown = in contact)
      // trail
      let tr = trails.get(d.name); if (!tr) trails.set(d.name, (tr = []));
      if (up) { const q = tr[tr.length - 1]; if (!q || Math.hypot(q[0] - d.pos[0], q[1] - d.pos[1]) > 1) tr.push([d.pos[0], d.pos[1], st.t]); }
      while (tr.length && (tr[0][2] < st.t - TRAIL_S || !up)) tr.shift();
      // back in contact: what it saw while away reaches the GCS now
      if (!away && d.status === 'ok' && pending.has(d.name)) {
        for (const f of pending.get(d.name)) stamp(covc, f);
        pending.delete(d.name); heldChanged = true;
      }
      // camera footprint, stamped along the way from the last one so a fast replay leaves no gaps
      if (!cam || !up || d.agl > zMax) { prevFp.delete(d.name); continue; }
      const w = cam.w * d.agl / cam.fx / 2 / COV_RES, l = cam.h * d.agl / cam.fx / 2 / COV_RES, yaw = d.yaw ?? 0;
      const cx = (d.pos[0] - x0) / COV_RES, cy = (y1 - d.pos[1]) / COV_RES, p = prevFp.get(d.name);
      const step = Math.max(0.5, Math.min(l, w) * 0.5), dist = p ? Math.hypot(cx - p[0], cy - p[1]) : 0;
      const n = p && dist < 60 / COV_RES ? Math.ceil(dist / step) : 0, fps = [];
      for (let i = 1; i <= n; i++) fps.push([p[0] + (cx - p[0]) * i / n, p[1] + (cy - p[1]) * i / n, yaw, l, w]);
      fps.push([cx, cy, yaw, l, w]); prevFp.set(d.name, [cx, cy]);
      if (away) {
        let list = pending.get(d.name); if (!list) pending.set(d.name, (list = []));
        for (const f of fps) { list.push(f); heldc.fillStyle = '#000'; stamp(heldc, f); }
      } else for (const f of fps) stamp(covc, f);
    }
    if (heldChanged) redrawHeld();
    mixDirty = true;
  }
  // the veil drawn: cov, with the held ground half cleared
  function veil() {
    if (!mixDirty) return mix;
    mixc.globalCompositeOperation = 'copy'; mixc.globalAlpha = 1; mixc.drawImage(cov, 0, 0);
    if (pending.size) { mixc.globalCompositeOperation = 'destination-out'; mixc.globalAlpha = 0.55; mixc.drawImage(held, 0, 0); }
    mixc.globalCompositeOperation = 'source-over'; mixc.globalAlpha = 1; mixDirty = false;
    return mix;
  }

  // ------------------------------------------------------------------ drawing helpers
  const circle = (x, y, r) => { g.beginPath(); g.arc(x, y, r, 0, Math.PI * 2); };
  const dash = (on) => g.setLineDash(on ? [5, 5] : []);
  function drones() {
    const out = [];
    for (const A of ctx.fleet.values()) {
      const d = A.data; if (!d) continue;
      out.push({ d, x: A.root.position.x, y: -A.root.position.z, parked: A.parked });
    }
    return out;
  }
  // a label: key, text, its anchor on screen, priority (labels.js), text colour, kind (drone, group, site, note)
  const label = (list, key, text, ax, ay, prio, color, kind = 'drone', dot = null, icon = null, late = '', lateColor = null) => list.push({ key, text, ax, ay, prio, color, kind, dot, icon, late, lateColor });

  function draw() {
    if (!active) return;
    resize();
    const S = ctx.S, I = S.init, st = S.st; if (!I) return;
    if (!V.k || !isFinite(V.k)) fit();
    loadGrass(I); buildGround();
    g.setTransform(1, 0, 0, 1, 0, 0); g.drawImage(bg, 0, 0);
    g.setTransform(V.dpr, 0, 0, V.dpr, 0, 0);
    const [x0, x1, y0, y1] = I.extent;
    // ground no camera has seen yet, dimmed; seen by a drone out of contact, half dimmed
    if (cov && covInit === I) { g.imageSmoothingEnabled = true; g.drawImage(veil(), X(x0), Y(y1), V.k * (x1 - x0), V.k * (y1 - y0)); }
    g.strokeStyle = 'rgba(236,240,228,.45)'; g.lineWidth = 1; g.strokeRect(X(x0), Y(y1), V.k * (x1 - x0), V.k * (y1 - y0));
    // geofence
    const [f0, f1, f2, f3] = I.fence;
    g.strokeStyle = 'rgba(255,90,82,.75)'; dash(true); g.strokeRect(X(f0), Y(f3), V.k * (f1 - f0), V.k * (f3 - f2)); dash(false);
    // GCS and its radio reach
    const [gx, gy] = I.gcs, rc = st?.params?.r_comm_m;
    if (rc) { g.strokeStyle = 'rgba(236,240,228,.28)'; dash(true); circle(X(gx), Y(gy), rc * V.k); g.stroke(); dash(false); }
    const labels = [];
    label(labels, 'gcs', 'GCS', X(gx), Y(gy), 3, '#e6edf3', 'site');
    if (!st) { gcsMark(gx, gy); finish(labels); return; }
    // the line's slots
    g.strokeStyle = 'rgba(25,227,194,.6)'; g.lineWidth = 1.2;
    for (const s of st.slots || []) { circle(X(s[0]), Y(s[1]), 4); g.stroke(); }
    g.lineWidth = 1;
    // emergencies
    const beat = 0.5 + 0.5 * Math.sin(performance.now() / 300);
    // open: a pulsing red ring; covered (a drone's camera footprint has been over it, 07 D250): a still green disc with a
    // tick and the time from the mark, like a reported site (an emergency carries no marker, so it is never "reported")
    for (const e of st.emergencies || []) {
      const ex = X(e.x), ey = Y(e.y);
      if (e.covered_t == null) { g.strokeStyle = `rgba(255,90,82,${0.5 + 0.4 * beat})`; g.lineWidth = 2; circle(ex, ey, 8 + 4 * beat); g.stroke(); g.lineWidth = 1; continue; }
      g.fillStyle = OK; circle(ex, ey, 9); g.fill(); g.strokeStyle = INK; g.lineWidth = 1.8; g.stroke();
      g.lineWidth = 2.4; g.lineCap = 'round'; g.lineJoin = 'round';
      g.beginPath(); g.moveTo(ex - 4, ey + 0.5); g.lineTo(ex - 1, ey + 3.5); g.lineTo(ex + 4.5, ey - 3); g.stroke();
      g.lineWidth = 1; g.lineCap = 'butt'; g.lineJoin = 'miter';
      label(labels, `e:${e.t}`, `Emergency covered +${(e.covered_t - e.t).toFixed(0)} s`, ex, ey + 4, 2, '#e6edf3', 'site', OK);
    }
    // radio links: the routes flying drones use bright, the others faint; weak amber, failing red
    const D = drones(), at = new Map(D.map((o) => [o.d.name, o]));
    const posOf = (n) => (n === 'GCS' ? [gx, gy] : at.has(n) ? [at.get(n).x, at.get(n).y] : null);
    g.lineCap = 'round';
    const bright = flyingRoutes(st);
    for (const pass of [false, true]) {
      for (const [i, [a, b, pdr]] of (st.links || []).entries()) {
        const route = bright[i]; if (route !== pass) continue;
        const pa = posOf(a), pb = posOf(b); if (!pa || !pb) continue;
        const c = pdr > 0.95 ? ROUTE_OK : pdr > 0.8 ? WEAK : BAD;
        g.strokeStyle = c; g.globalAlpha = route ? 0.8 : 0.16; g.lineWidth = route ? 1.6 : 1;
        g.beginPath(); g.moveTo(X(pa[0]), Y(pa[1])); g.lineTo(X(pb[0]), Y(pb[1])); g.stroke();
      }
    }
    // trails, fading with age: one path per age band, so a long trail at a fast replay is a handful of strokes
    const BANDS = 5;
    for (const o of D) {
      const tr = trails.get(o.d.name); if (!tr || tr.length < 2) continue;
      g.strokeStyle = ctx.roleColor(o.d.role); g.lineWidth = 1.6;
      let band = -1;
      for (let i = 1; i < tr.length; i++) {
        const bi = Math.min(BANDS - 1, Math.floor(Math.max(0, st.t - tr[i][2]) / TRAIL_S * BANDS));
        if (bi !== band) {
          if (band >= 0) g.stroke();
          band = bi; g.globalAlpha = 0.55 * (1 - (bi + 0.5) / BANDS);
          g.beginPath(); g.moveTo(X(tr[i - 1][0]), Y(tr[i - 1][1]));
        }
        g.lineTo(X(tr[i][0]), Y(tr[i][1]));
      }
      g.stroke();
    }
    g.globalAlpha = 1; g.lineWidth = 1; g.lineCap = 'butt';
    gcsMark(gx, gy);
    // sites the swarm reported (never the truth, except in judge view, drawn apart)
    for (const f of st.found || []) {
      const sx = X(f.xy[0]), sy = Y(f.xy[1]), c = ctx.siteColor(f), p = siteParts(f, I.deadline_s, st.t);
      g.save(); g.translate(sx - 12 * PIN_S, sy - 29 * PIN_S); g.scale(PIN_S, PIN_S);
      g.fillStyle = c; g.fill(PIN); g.strokeStyle = INK; g.lineWidth = 1.8; g.stroke(PIN);
      g.lineWidth = 2.8; g.lineCap = 'round'; g.lineJoin = 'round'; g.stroke(MARK[p.state]); g.restore();
      if (p.state === 'late') { g.fillStyle = '#ffc53d'; circle(sx + 7, sy - 20, 3.5); g.fill(); g.strokeStyle = INK; g.lineWidth = 1.5; g.stroke(); }
      g.lineWidth = 1; g.lineCap = 'butt';
      // name, type and time only on hover (the pin itself says found / late / pending)
      if (hoverSite === siteKey(f)) label(labels, `s:${siteKey(f)}`, `${p.name}${p.check ? ' ✓' : ''}`, sx, sy - 22 * PIN_S, 0, p.state === 'unknown' ? '#a7b3c2' : '#e6edf3', 'site', c, p.icon,
        p.late ? ` · ${p.late}` : '', p.state === 'pending' ? '#a7b3c2' : '#ffc53d');
    }
    for (const s of st.truth || []) {
      const sx = X(s.xy[0]), sy = Y(s.xy[1]);
      g.strokeStyle = JUDGE; g.globalAlpha = s.spawned ? 0.9 : 0.35; g.lineWidth = 1.5;
      g.beginPath(); g.moveTo(sx, sy + 6); g.lineTo(sx + 6, sy - 5); g.lineTo(sx - 6, sy - 5); g.closePath(); g.stroke(); g.globalAlpha = 1; g.lineWidth = 1;
    }
    // the selected aircraft's radio range and separation circle
    const sel = S.sel && at.get(S.sel);
    if (sel && st.params) {
      g.strokeStyle = 'rgba(236,240,228,.6)'; dash(true); circle(X(sel.x), Y(sel.y), st.params.r_comm_m * V.k); g.stroke(); dash(false);
      g.strokeStyle = 'rgba(255,197,61,.7)'; circle(X(sel.x), Y(sel.y), st.params.r_safe_m * V.k); g.stroke();
      label(labels, 'rcomm', `R_COMM ${Math.round(st.params.r_comm_m)} m`, X(sel.x), Y(sel.y) - st.params.r_comm_m * V.k, 1, 'rgba(230,237,243,.85)', 'note');
    }
    // down drones: a red-crossed number chip beside each red X, one shared chip where they would overlap (labels.js);
    // drawn first so live drones' badges stay on top
    if (S.labelMode === 'compact') {
      const downs = D.filter((o) => o.d.status !== 'ok' && S.sel !== o.d.name && hover !== o.d.name)
        .map((o) => ({ x: X(o.x) + 9, y: Y(o.y) - 14, num: badgeText(o.d.name) }));
      for (const q of groupDown(downs)) downChip(q.x, q.y, q.items.length > 1 ? downGroupText(q.items.map((i) => i.num)) : `✕ ${q.items[0].num}`);
    }
    // aircraft; names only for the selected and the hovered one (the swarm list names the rest)
    for (const o of D) {
      const { d } = o, px = X(o.x), py = Y(o.y), isSel = S.sel === d.name, off = d.status !== 'ok';
      if (o.parked && !isSel && !off) continue;                              // on its pad: the pad shows it
      const col = ctx.roleColor(d.role), hollow = d.radio === false;
      if (isSel) { g.strokeStyle = '#ffffff'; g.lineWidth = 2; circle(px, py, 13); g.stroke(); g.lineWidth = 1; }
      if (off) {
        g.strokeStyle = INK; g.lineWidth = 4.5; xMark(px, py); g.strokeStyle = BAD; g.lineWidth = 2.4; xMark(px, py); g.lineWidth = 1;
      } else if (d.yaw != null && !o.parked) {
        g.save(); g.translate(px, py); g.rotate(-d.yaw);
        g.beginPath(); g.moveTo(10, 0); g.lineTo(-6.5, 6.5); g.lineTo(-3, 0); g.lineTo(-6.5, -6.5); g.closePath();
        g.lineJoin = 'round'; g.lineWidth = hollow ? 1.8 : 2.4; g.strokeStyle = hollow ? col : INK; g.stroke();
        if (!hollow) { g.fillStyle = col; g.fill(); }
        g.restore(); g.lineWidth = 1;
      } else {
        circle(px, py, 5); g.lineWidth = 2; g.strokeStyle = hollow ? col : INK; g.stroke(); if (!hollow) { g.fillStyle = col; g.fill(); } g.lineWidth = 1;
      }
      const why = S.labelMode === 'compact' ? attention(d, st, { sel: S.sel, hover, away: S.away }) : null;
      if (resting(d) && !isSel && hover !== d.name) continue;          // landed out: the dot only, no badge or tag
      if (why === 'down') continue;                                     // its chip is drawn above
      if (S.labelMode === 'full' || why) label(labels, `d:${d.name}`, droneText(d, st, ctx.uavName(d.name), S.labelMode, S.away), px, py,
        why ? dronePrio(why) : d.role === 'RLY' ? 4 : 5, off ? '#ff8a84' : '#e6edf3', 'drone', col);
      else if (S.labelMode === 'compact' && !o.parked) {          // numbered badge, fixed beside the aircraft
        g.font = '700 10px Inter, system-ui, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
        const t = badgeText(d.name), bw = Math.max(16, g.measureText(t).width + 8), bx = px + 9, by = py - 14;
        const away = d.connected === false;                         // out of radio contact: hollow badge
        g.fillStyle = away ? 'rgba(12,15,19,.85)' : col; g.strokeStyle = away ? col : INK; g.lineWidth = 1.5; g.beginPath(); g.roundRect(bx - bw / 2, by - 8, bw, 16, 8); g.fill(); g.stroke();
        g.fillStyle = away ? col : INK; g.fillText(t, bx, by + 0.5); g.textAlign = 'start'; g.lineWidth = 1;
      }
    }
    finish(labels, D);
  }
  function downChip(x, y, t) {
    g.font = '700 10px Inter, system-ui, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
    const w = Math.max(18, g.measureText(t).width + 12);
    g.fillStyle = 'rgba(12,15,19,.88)'; g.strokeStyle = 'rgba(255,90,82,.8)'; g.lineWidth = 1.5;
    g.beginPath(); g.roundRect(x - w / 2, y - 8, w, 16, 8); g.fill(); g.stroke();
    g.fillStyle = '#ff8a84'; g.fillText(t, x, y + 0.5); g.textAlign = 'start'; g.lineWidth = 1;
  }
  function xMark(px, py) { g.beginPath(); g.moveTo(px - 5, py - 5); g.lineTo(px + 5, py + 5); g.moveTo(px + 5, py - 5); g.lineTo(px - 5, py + 5); g.stroke(); }
  function gcsMark(gx, gy) {
    const x = X(gx), y = Y(gy);
    g.fillStyle = INK; circle(x, y, 8); g.fill();
    g.strokeStyle = '#e6edf3'; g.lineWidth = 1.5; circle(x, y, 8); g.stroke();
    g.fillStyle = '#e6edf3'; circle(x, y, 3); g.fill(); g.lineWidth = 1;
  }

  // labels: each right above what it names, never moved; the least important drawn first, so the most important is on top
  function finish(labels, D = []) {
    g.font = '600 11px Inter, "SF Pro Text", system-ui, sans-serif'; g.textBaseline = 'middle';
    const S = ctx.S, h = 17, items = S.labelMode === 'none' ? [] : labels.slice().sort(labelOrder);
    for (const L of items) {
      const tw = g.measureText(L.text).width, lw = L.late ? g.measureText(L.late).width : 0;
      const w = tw + lw + (L.icon ? 24 : L.dot ? 20 : 10), x = L.ax - w / 2, y = L.ay - h - (L.kind === 'site' ? 10 : 12);
      g.fillStyle = 'rgba(12,15,19,.84)'; g.beginPath(); g.roundRect(x, y, w, h, L.kind === 'drone' ? h / 2 : 4); g.fill();
      if (L.kind === 'site') { g.strokeStyle = L.dot ?? L.color; g.lineWidth = 1; g.stroke(); }
      let tx = x + 5;
      if (L.icon) { g.save(); g.translate(x + 5, y + 2.5); g.scale(0.75, 0.75); g.strokeStyle = L.dot; g.lineWidth = 2; g.lineCap = 'round'; g.lineJoin = 'round'; g.stroke(ICON[L.icon]); g.restore(); tx = x + 19; }
      else if (L.dot) { g.fillStyle = L.dot; circle(x + 9, y + h / 2, 3); g.fill(); tx = x + 15; }
      g.fillStyle = L.color; g.fillText(L.text, tx, y + h / 2 + 0.5);
      if (L.late) { g.fillStyle = L.lateColor; g.fillText(L.late, tx + tw, y + h / 2 + 0.5); }
    }
    // scale bar, north arrow, and what the dimmed ground means
    const target = 110 / V.k, len = NICE.find((n) => n >= target * 0.6) ?? NICE[NICE.length - 1], px = len * V.k, by = V.H - 18;
    g.fillStyle = 'rgba(12,15,19,.72)'; g.beginPath(); g.roundRect(8, by - 14, px + 60, 26, 5); g.fill();
    g.strokeStyle = '#e6edf3'; g.lineWidth = 1.5; g.beginPath(); g.moveTo(16, by); g.lineTo(16 + px, by);
    g.moveTo(16, by - 4); g.lineTo(16, by + 4); g.moveTo(16 + px, by - 4); g.lineTo(16 + px, by + 4); g.stroke();
    g.fillStyle = '#c9d1d9'; g.fillText(`${len} m`, 22 + px, by);
    if (ctx.S.init?.camera) {
      const t = pending.size ? 'Dimmed: not seen yet · half: seen out of radio contact' : 'Dimmed: not yet seen by a camera', tw = g.measureText(t).width + 14, lx = V.W - tw - 8;
      if (lx > px + 80) { g.fillStyle = 'rgba(12,15,19,.72)'; g.beginPath(); g.roundRect(lx, by - 13, tw, 24, 5); g.fill(); g.fillStyle = '#b1b8c3'; g.fillText(t, lx + 7, by); }
    }
    g.fillStyle = 'rgba(12,15,19,.72)'; circle(V.W - 26, 32, 17); g.fill();
    g.fillStyle = '#e6edf3'; g.textAlign = 'center'; g.beginPath(); g.moveTo(V.W - 26, 18); g.lineTo(V.W - 31, 30); g.lineTo(V.W - 21, 30); g.closePath(); g.fill();
    g.fillText('N', V.W - 26, 40); g.textAlign = 'start'; g.lineWidth = 1;
  }

  // ------------------------------------------------------------------ interaction: click to select (or to place an
  // emergency in that mode); the view is fixed to the panel
  function nearest(px, py, within = 15) {
    let best = null, bd = within;
    for (const o of drones()) { if (o.parked && ctx.S.sel !== o.d.name) continue; const d = Math.hypot(X(o.x) - px, Y(o.y) - py); if (d < bd) { bd = d; best = o.d.name; } }
    return best;
  }
  // the pin under the cursor: its round head sits about 17 px above the site
  const siteAt = (x, y) => (ctx.S.st?.found || []).find((f) => Math.hypot(X(f.xy[0]) - x, Y(f.xy[1]) - 17 * PIN_S - y) < 11);
  const local = (e) => { const r = cv.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
  cv.addEventListener('pointermove', (e) => {
    const [x, y] = local(e); hover = nearest(x, y);
    const site = !hover && siteAt(x, y); hoverSite = site ? siteKey(site) : null;
    cv.style.cursor = ctx.S.mode !== 'select' ? 'crosshair' : hover || hoverSite ? 'pointer' : 'default';
  });
  cv.addEventListener('pointerleave', () => { hover = null; hoverSite = null; });
  cv.addEventListener('click', (e) => {
    const [x, y] = local(e);
    if (ctx.S.mode === 'select') {
      const n = nearest(x, y);
      const site = !n && siteAt(x, y);
      if (site && ctx.onSite) ctx.onSite(site); else ctx.onSelect(n);
    }
    else ctx.onPlace((x - V.ox) / V.k, (V.oy - y) / V.k);
  });

  return {
    canvas: cv,
    get active() { return active; },
    setActive(on) { active = on; cv.hidden = !on; if (on) { V.W = 0; resize(); } },
    reset() { V.W = 0; bgKey = ''; resetFeeds(); },
    feed,
    draw,
  };
}
