// Walls, boats and posts nobody can walk through, and decks to walk on. Pure maths, no drawing.
// Whoever builds something adds it here:
//   solid({ x, z, r, y })                      round: radius r, up to the height y (world)
//   solid({ x, z, hw, hd, turn, y })           box: half width, half depth, turned like rotation.y of the object
//   solid({ ..., from })                       something in the air, like a sail: only the camera keeps out of it, people walk below
//   solid({ ..., top: true })                  its upper side is flat and drawn where y says: one can climb it and stand on it (see also tops.js)
//   solid({ ..., top: true, deck: true })      the same for the edge of a floor that decks lie on: who walks is on the decks and does not feel it
//   solid({ ..., thin: true })                 the camera looks past it, for example a wall that nobody sees around water
//   deck({ x, z, hw, hd, turn, y, sound })     something to stand on at the height y; sound 'wood' or 'stone'
//   deck({ x0, x1, z0, z1, y, hole, sound })   the same, straight; hole [x0, x1, z0, z1] is left out
export const SOLIDS = [], DECKS = [];
const turned = o => { const a = o.turn || 0; o.c = o.c === undefined ? Math.cos(a) : o.c; o.s = o.s === undefined ? Math.sin(a) : o.s; return o; };
export const solid = o => { SOLIDS.push(o.r ? o : turned(o)); return o; };
export const deck = o => { DECKS.push(o.hw ? turned(o) : o); return o; };
// the village has three hundred walls: a grid of 8 m squares knows which of them stand near a place. Things added later are filed with the next question
const CELL = 8, filed = all => {
  const grid = new Map(), none = []; let n = 0;
  return (x, z) => {
    for (; n < all.length; n++) {
      const o = all[n], cx = o.x ?? (o.x0 + o.x1) / 2, cz = o.z ?? (o.z0 + o.z1) / 2, R = 1.2 + (o.r || Math.hypot(o.hw ?? (o.x1 - o.x0) / 2, o.hd ?? (o.z1 - o.z0) / 2));
      for (let i = Math.floor((cx - R) / CELL); i <= Math.floor((cx + R) / CELL); i++) for (let j = Math.floor((cz - R) / CELL); j <= Math.floor((cz + R) / CELL); j++) { const k = i * 1000 + j; if (!grid.has(k)) grid.set(k, []); grid.get(k).push(o); }
    }
    return grid.get(Math.floor(x / CELL) * 1000 + Math.floor(z / CELL)) || none;
  };
}, wallsAt = filed(SOLIDS), decksAt = filed(DECKS);
export function onDeck(x, z) {
  for (const d of decksAt(x, z)) {
    if (d.hw) { const dx = x - d.x, dz = z - d.z; if (Math.abs(dx * d.c - dz * d.s) < d.hw && Math.abs(dx * d.s + dz * d.c) < d.hd) return d; }
    else if (x > d.x0 && x < d.x1 && z > d.z0 && z < d.z1 && !(d.hole && x > d.hole[0] && x < d.hole[1] && z > d.hole[2] && z < d.hole[3])) return d;
  }
  return null;
}
// moves p out of everything solid. r = how wide the one who walks is, feet = how high the feet are (what ends below them is no obstacle), but = a wall that does not count. True if something was in the way
export function pushOut(p, r = .32, feet = -1e9, but = null) {
  let hit = false;
  for (let pass = 0; pass < 3; pass++) for (const s of wallsAt(p.x, p.z)) {
    if (s.from !== undefined || s.y < feet + .3 || s === but || s.deck && feet < -1e8) continue; const dx = p.x - s.x, dz = p.z - s.z;
    if (s.r) { const l = Math.hypot(dx, dz), m = s.r + r; if (l < m && l > 1e-4) { p.x = s.x + dx / l * m; p.z = s.z + dz / l * m; hit = true; } continue; }
    const R = s.hw + s.hd + r; if (dx > R || dx < -R || dz > R || dz < -R) continue;
    const u = dx * s.c - dz * s.s, v = dx * s.s + dz * s.c, a = s.hw + r - Math.abs(u), b = s.hd + r - Math.abs(v); if (a <= 0 || b <= 0) continue;
    const nu = a < b ? Math.sign(u || 1) * (s.hw + r) : u, nv = a < b ? v : Math.sign(v || 1) * (s.hd + r);
    p.x = s.x + nu * s.c + nv * s.s; p.z = s.z - nu * s.s + nv * s.c; hit = true;
  }
  return hit;
}
// the highest flat top (gfx/tops.js) at this place that is not higher than y
export function topAt(x, z, y, edge = 0) {
  let best = null;
  for (const s of wallsAt(x, z)) if (s.top && s.y <= y && (!best || s.y > best.y) && within(s, x, z, edge)) best = s;
  return best;
}
export function within(s, x, z, r = 0) { const dx = x - s.x, dz = z - s.z, m = r + (s.wide || 0); return s.r ? dx * dx + dz * dz < (s.r + m) ** 2 : Math.abs(dx * s.c - dz * s.s) < s.hw + m && Math.abs(dx * s.s + dz * s.c) < s.hd + m; }
// the nearest point on the side of a wall and the direction away from it: [x, z, nx, nz, distance (below zero: inside)]
export function sideOf(s, x, z) {
  const dx = x - s.x, dz = z - s.z, m = s.wide || 0;
  if (s.r) { const l = Math.hypot(dx, dz) || 1e-6, R = s.r + m; return [s.x + dx / l * R, s.z + dz / l * R, dx / l, dz / l, l - R]; }
  const W = s.hw + m, D = s.hd + m, u = dx * s.c - dz * s.s, v = dx * s.s + dz * s.c; let a = Math.max(-W, Math.min(W, u)), b = Math.max(-D, Math.min(D, v)), nu, nv, d = Math.hypot(u - a, v - b);
  if (d > 1e-5) { nu = (u - a) / d; nv = (v - b) / d; } else if (W - Math.abs(u) < D - Math.abs(v)) { d = Math.abs(u) - W; nu = Math.sign(u || 1); nv = 0; a = nu * W; } else { d = Math.abs(v) - D; nu = 0; nv = Math.sign(v || 1); b = nv * D; }
  return [s.x + a * s.c + b * s.s, s.z - a * s.s + b * s.c, nu * s.c + nv * s.s, -nu * s.s + nv * s.c, d];
}
export { wallsAt };
// is this point of the air inside a wall? Thin things (posts, trunks) do not count: the camera may look past them
export function inSolid(x, y, z, r = .15) {
  for (const s of wallsAt(x, z)) {
    if (y > s.y + .1 || y < s.from || s.thin) continue; const dx = x - s.x, dz = z - s.z;
    if (s.r) { if (s.r > .5 && dx * dx + dz * dz < (s.r + r) ** 2) return true; continue; }
    const R = s.hw + s.hd + r; if (dx > R || dx < -R || dz > R || dz < -R) continue;
    if (Math.abs(dx * s.c - dz * s.s) < s.hw + r && Math.abs(dx * s.s + dz * s.c) < s.hd + r) return true;
  }
  return false;
}
