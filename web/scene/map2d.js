// The 2D map (B06, 07 D177): a flat, north-up tactical view of the same state the 3D view draws: the field, the fence,
// the GCS and its pads, the line's slots, the radio links, every aircraft as an arrow in its role colour, and the sites
// the swarm reported. Nothing here is computed from anything the 3D view does not already receive. Positions are the
// 3D glyphs' smoothed ones, so both views move the same way. Canvas 2D: cheap enough to draw every frame.

const ROUTE_OK = '#e6edf3', WEAK = '#ffc53d', BAD = '#ff5a52', SITE_OK = '#3fcf8e', SITE_GREY = '#a7b3c2', JUDGE = '#8b5cf6';
const NICE = [5, 10, 20, 25, 50, 100, 200, 250, 500, 1000];

export function createMap(host, ctx) {
  // ctx: { S, fleet, roleColor(role) -> '#rrggbb', uavName, onSelect(name), onPlace(x, y), siteColor(f) }
  const cv = document.createElement('canvas'); cv.className = 'map2d'; cv.hidden = true; host.appendChild(cv);
  const g = cv.getContext('2d');
  const V = { k: 1, ox: 0, oy: 0, fitted: false, user: false, W: 0, H: 0, dpr: 1 };
  let hover = null, drag = null, active = false;

  const X = (x) => V.ox + V.k * x, Y = (y) => V.oy - V.k * y;
  const toWorld = (px, py) => [(px - V.ox) / V.k, (V.oy - py) / V.k];

  function bounds() {
    const I = ctx.S.init, [x0, x1, y0, y1] = I.extent, xs = [x0, x1, I.gcs[0]], ys = [y0, y1, I.gcs[1]];
    for (const p of I.pads) { xs.push(p[0]); ys.push(p[1]); }
    return [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  }
  function fit() {
    if (!ctx.S.init || !V.W) return;
    const [x0, x1, y0, y1] = bounds(), m = 36;
    V.k = Math.min((V.W - 2 * m) / (x1 - x0), (V.H - 2 * m) / (y1 - y0));
    V.ox = V.W / 2 - V.k * (x0 + x1) / 2; V.oy = V.H / 2 + V.k * (y0 + y1) / 2; V.fitted = true; V.user = false;
  }
  function resize() {
    const r = host.getBoundingClientRect(); V.dpr = Math.min(window.devicePixelRatio || 1, 2);
    if (r.width === V.W && r.height === V.H) return;
    V.W = r.width; V.H = r.height; cv.width = Math.round(V.W * V.dpr); cv.height = Math.round(V.H * V.dpr);
    if (!V.user) fit();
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
  function labelBox(text, x, y, prio, color, align, list) { list.push({ text, x, y, prio, color, align }); }

  function draw() {
    if (!active) return;
    resize();
    const S = ctx.S, I = S.init, st = S.st; if (!I) return;
    if (!V.fitted) fit();
    g.setTransform(V.dpr, 0, 0, V.dpr, 0, 0);
    g.fillStyle = '#0c0f13'; g.fillRect(0, 0, V.W, V.H);
    const [x0, x1, y0, y1] = I.extent;
    // field and grid
    g.fillStyle = '#141a20'; g.fillRect(X(x0), Y(y1), V.k * (x1 - x0), V.k * (y1 - y0));
    const step = V.k * 50 > 28 ? 50 : 100;
    g.strokeStyle = 'rgba(255,255,255,.045)'; g.lineWidth = 1; g.beginPath();
    for (let x = Math.ceil(x0 / step) * step; x <= x1; x += step) { g.moveTo(X(x), Y(y0)); g.lineTo(X(x), Y(y1)); }
    for (let y = Math.ceil(y0 / step) * step; y <= y1; y += step) { g.moveTo(X(x0), Y(y)); g.lineTo(X(x1), Y(y)); }
    g.stroke();
    g.strokeStyle = 'rgba(255,255,255,.35)'; g.strokeRect(X(x0), Y(y1), V.k * (x1 - x0), V.k * (y1 - y0));
    // geofence
    const [f0, f1, f2, f3] = I.fence;
    g.strokeStyle = 'rgba(255,90,82,.7)'; dash(true); g.strokeRect(X(f0), Y(f3), V.k * (f1 - f0), V.k * (f3 - f2)); dash(false);
    // GCS, its radio reach, its pads
    const [gx, gy] = I.gcs, rc = st?.params?.r_comm_m;
    if (rc) { g.strokeStyle = 'rgba(230,237,243,.18)'; dash(true); circle(X(gx), Y(gy), rc * V.k); g.stroke(); dash(false); }
    g.fillStyle = 'rgba(167,179,194,.28)';
    for (const p of I.pads) { circle(X(p[0]), Y(p[1]), Math.max(1.5, I.pad_radius * V.k)); g.fill(); }
    g.fillStyle = '#e6edf3'; g.fillRect(X(gx) - 5, Y(gy) - 5, 10, 10); g.strokeStyle = '#0c0f13'; g.lineWidth = 2; g.strokeRect(X(gx) - 5, Y(gy) - 5, 10, 10);
    const labels = [];
    labelBox('GCS', X(gx), Y(gy) + 10, 1, '#e6edf3', null, labels);
    if (!st) { finish(labels); return; }
    // the line's slots
    g.strokeStyle = 'rgba(25,227,194,.45)'; g.lineWidth = 1;
    for (const s of st.slots || []) { circle(X(s[0]), Y(s[1]), 4); g.stroke(); }
    // interference zones and emergencies
    for (const z of st.interference || []) { g.fillStyle = 'rgba(183,148,255,.12)'; g.strokeStyle = 'rgba(183,148,255,.5)'; circle(X(z.x), Y(z.y), z.r * V.k); g.fill(); g.stroke(); }
    const beat = 0.5 + 0.5 * Math.sin(performance.now() / 300);
    for (const e of st.emergencies || []) { g.strokeStyle = `rgba(255,90,82,${0.5 + 0.4 * beat})`; g.lineWidth = 2; circle(X(e.x), Y(e.y), 8 + 4 * beat); g.stroke(); g.lineWidth = 1; }
    // radio links: the route bright, spare links faint; weak amber, failing red
    const D = drones(), at = new Map(D.map((o) => [o.d.name, o]));
    const posOf = (n) => (n === 'GCS' ? [gx, gy] : at.has(n) ? [at.get(n).x, at.get(n).y] : null);
    for (const pass of [false, true]) {
      for (const [a, b, pdr, route] of st.links || []) {
        if (!!route !== pass) continue;
        const pa = posOf(a), pb = posOf(b); if (!pa || !pb) continue;
        const c = pdr > 0.95 ? ROUTE_OK : pdr > 0.8 ? WEAK : BAD;
        g.strokeStyle = c; g.globalAlpha = route ? 0.85 : 0.18; g.lineWidth = route ? 1.6 : 1;
        g.beginPath(); g.moveTo(X(pa[0]), Y(pa[1])); g.lineTo(X(pb[0]), Y(pb[1])); g.stroke();
      }
    }
    g.globalAlpha = 1;
    // sites the swarm reported (never the truth, except in judge view, drawn apart)
    for (const f of st.found || []) {
      const sx = X(f.xy[0]), sy = Y(f.xy[1]), c = ctx.siteColor(f);
      g.fillStyle = c; g.beginPath(); g.moveTo(sx, sy - 6); g.lineTo(sx + 6, sy); g.lineTo(sx, sy + 6); g.lineTo(sx - 6, sy); g.closePath(); g.fill();
      g.strokeStyle = '#0c0f13'; g.stroke();
      const what = f.marker_id != null && f.marker_id >= 0 ? `M${f.marker_id} ${(f.type ?? '').replace('_', ' ')}` : `${f.type_class ?? 'site'} (id ?)`;
      labelBox(what, sx, sy + 9, 2, c, null, labels);
    }
    for (const s of st.truth || []) {
      const sx = X(s.xy[0]), sy = Y(s.xy[1]);
      g.strokeStyle = JUDGE; g.globalAlpha = s.spawned ? 0.9 : 0.35; g.lineWidth = 1.5;
      g.beginPath(); g.moveTo(sx, sy + 6); g.lineTo(sx + 6, sy - 5); g.lineTo(sx - 6, sy - 5); g.closePath(); g.stroke(); g.globalAlpha = 1; g.lineWidth = 1;
    }
    // the selected aircraft's radio range and separation circle
    const sel = S.sel && at.get(S.sel);
    if (sel && st.params) {
      g.strokeStyle = 'rgba(230,237,243,.55)'; dash(true); circle(X(sel.x), Y(sel.y), st.params.r_comm_m * V.k); g.stroke(); dash(false);
      g.strokeStyle = 'rgba(255,197,61,.6)'; circle(X(sel.x), Y(sel.y), st.params.r_safe_m * V.k); g.stroke();
      labelBox(`R_COMM ${Math.round(st.params.r_comm_m)} m`, X(sel.x), Y(sel.y) - st.params.r_comm_m * V.k - 14, 1, 'rgba(230,237,243,.8)', null, labels);
    }
    // aircraft
    for (const o of D) {
      const { d } = o, px = X(o.x), py = Y(o.y), isSel = S.sel === d.name, off = d.status !== 'ok';
      if (o.parked && !isSel && !off) continue;                              // on its pad: the pad shows it
      const col = ctx.roleColor(d.role);
      if (isSel) { g.strokeStyle = '#ffffff'; g.lineWidth = 2; circle(px, py, 11); g.stroke(); g.lineWidth = 1; }
      if (off) {
        g.strokeStyle = BAD; g.lineWidth = 2.2; g.beginPath(); g.moveTo(px - 5, py - 5); g.lineTo(px + 5, py + 5); g.moveTo(px + 5, py - 5); g.lineTo(px - 5, py + 5); g.stroke(); g.lineWidth = 1;
      } else if (d.yaw != null && !o.parked) {
        g.save(); g.translate(px, py); g.rotate(-d.yaw);
        g.beginPath(); g.moveTo(8, 0); g.lineTo(-5, 5); g.lineTo(-2.5, 0); g.lineTo(-5, -5); g.closePath();
        g.fillStyle = d.radio === false ? 'transparent' : col; g.fill(); g.strokeStyle = d.radio === false ? col : '#0c0f13'; g.lineWidth = 1.2; g.stroke(); g.restore();
      } else {
        circle(px, py, 4.5); g.fillStyle = d.radio === false ? 'transparent' : col; g.fill(); g.strokeStyle = d.radio === false ? col : '#0c0f13'; g.stroke();
      }
      const prio = isSel || hover === d.name ? 0 : off ? 1 : d.role === 'RLY' ? 3 : 4;
      labelBox(ctx.uavName(d.name), px + 9, py - 9, prio, off ? '#ff8a84' : '#e6edf3', 'left', labels);
    }
    finish(labels);
  }

  // labels: most important first; a label that would overlap one already drawn is left out (selected, hovered and
  // faults always win), so the view never piles names on top of each other
  function finish(labels) {
    g.font = '600 11px Inter, "SF Pro Text", system-ui, sans-serif'; g.textBaseline = 'middle';
    const placed = [];
    labels.sort((a, b) => a.prio - b.prio);
    for (const L of labels) {
      const w = g.measureText(L.text).width + 10, h = 16, x0 = L.x - (L.align === 'left' ? 0 : w / 2), y0 = L.y - h / 2;
      const r = { x0, y0, x1: x0 + w, y1: y0 + h };
      if (L.prio > 1 && placed.some((p) => r.x0 < p.x1 + 2 && r.x1 > p.x0 - 2 && r.y0 < p.y1 + 1 && r.y1 > p.y0 - 1)) continue;
      placed.push(r);
      g.fillStyle = 'rgba(12,15,19,.78)'; g.beginPath(); g.roundRect(r.x0, r.y0, w, h, 4); g.fill();
      g.fillStyle = L.color; g.fillText(L.text, r.x0 + 5, L.y + 0.5);
    }
    // scale bar, north arrow
    const target = 110 / V.k, len = NICE.find((n) => n >= target * 0.6) ?? NICE[NICE.length - 1], px = len * V.k;
    g.strokeStyle = '#e6edf3'; g.lineWidth = 1.5; g.beginPath(); g.moveTo(16, V.H - 18); g.lineTo(16 + px, V.H - 18);
    g.moveTo(16, V.H - 22); g.lineTo(16, V.H - 14); g.moveTo(16 + px, V.H - 22); g.lineTo(16 + px, V.H - 14); g.stroke();
    g.fillStyle = '#b1b8c3'; g.fillText(`${len} m`, 22 + px, V.H - 18);
    g.fillStyle = '#e6edf3'; g.textAlign = 'center'; g.beginPath(); g.moveTo(V.W - 26, 22); g.lineTo(V.W - 31, 34); g.lineTo(V.W - 21, 34); g.closePath(); g.fill();
    g.fillText('N', V.W - 26, 44); g.textAlign = 'start'; g.lineWidth = 1;
  }

  // ------------------------------------------------------------------ interaction: drag to pan, wheel to zoom,
  // double-click to fit, click to select (or to place an emergency / interference zone in those modes)
  function nearest(px, py, within = 14) {
    let best = null, bd = within;
    for (const o of drones()) { if (o.parked && ctx.S.sel !== o.d.name) continue; const d = Math.hypot(X(o.x) - px, Y(o.y) - py); if (d < bd) { bd = d; best = o.d.name; } }
    return best;
  }
  const local = (e) => { const r = cv.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
  cv.addEventListener('pointerdown', (e) => { const [x, y] = local(e); drag = { x, y, ox: V.ox, oy: V.oy, moved: false }; cv.setPointerCapture(e.pointerId); });
  cv.addEventListener('pointermove', (e) => {
    const [x, y] = local(e);
    if (drag) { if (Math.hypot(x - drag.x, y - drag.y) > 4) drag.moved = true; if (drag.moved) { V.ox = drag.ox + x - drag.x; V.oy = drag.oy + y - drag.y; V.user = true; } return; }
    hover = nearest(x, y); cv.style.cursor = ctx.S.mode !== 'select' ? 'crosshair' : hover ? 'pointer' : 'grab';
  });
  cv.addEventListener('pointerup', (e) => {
    const [x, y] = local(e), d = drag; drag = null; if (!d || d.moved) return;
    if (ctx.S.mode === 'select') ctx.onSelect(nearest(x, y));
    else { const [wx, wy] = toWorld(x, y); ctx.onPlace(wx, wy); }
  });
  cv.addEventListener('wheel', (e) => {
    e.preventDefault(); const [x, y] = local(e), [wx, wy] = toWorld(x, y), f = e.deltaY > 0 ? 1 / 1.15 : 1.15;
    V.k = Math.min(Math.max(V.k * f, 0.2), 40); V.ox = x - wx * V.k; V.oy = y + wy * V.k; V.user = true;
  }, { passive: false });
  cv.addEventListener('dblclick', () => fit());

  return {
    canvas: cv,
    get active() { return active; },
    setActive(on) { active = on; cv.hidden = !on; if (on) { V.W = 0; resize(); } },
    reset() { V.fitted = false; V.user = false; },
    draw,
  };
}
