// Which links are drawn bright (07 D271). Display only: the state's own `route` flags are not changed.

/** Still in the air: the pilot's AIR phase in uavsim; off the ground in the twin. */
export const isUp = (d) => (d.phase != null ? d.phase === 'AIR' : d.agl > 1);

let of = null, cached = null;
/** For each link of `st`, whether it is on a route some flying drone uses: the routes to the GCS less the branches that
 *  only lead to drones on the ground. A drone on the ground that carries a flying drone's route keeps its bright link. */
export function flyingRoutes(st) {
  if (of === st) return cached;
  const links = st.links || [], down = new Set(st.drones.filter((d) => !isUp(d)).map((d) => d.name));
  const on = links.map((l) => !!l[3]), at = new Map();
  links.forEach(([a, b], i) => { if (on[i]) for (const n of [a, b]) { if (!at.has(n)) at.set(n, new Set()); at.get(n).add(i); } });
  const todo = [...at.keys()].filter((n) => down.has(n) && at.get(n).size === 1);
  while (todo.length) {
    const [i] = at.get(todo.pop()); if (i === undefined) continue;
    on[i] = false;
    for (const n of [links[i][0], links[i][1]]) { const e = at.get(n); e.delete(i); if (down.has(n) && e.size === 1) todo.push(n); }
  }
  of = st; cached = on;
  return on;
}
