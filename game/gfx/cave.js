// The hidden cave inside Es Vedra: layered rock, water, the carved niche with four stones, the golden passage behind it, and all their light.
// Room for the player: x -7.5 .. 13.5, z -3.2 .. 5.2, floor at y .5 (see walkable() in main.js). The niche with the stones is at x 3, z -5.5, the Keeper lies in front of it at y .2.
//
// Light: everything that never moves (glow of the sea at the mouth, beam of daylight, lamp at the niche, open passage) was calculated once for every corner of the rock, with all
// reflections between the walls, and lies in a picture (LIGHT_PICTURE). The shader only adds these four together, so a phone gets soft light and deep corners for free.
// Only the lantern in the hand is calculated live. The picture fits exactly this shape: whoever changes the shape has to calculate the light again (bake/bake.sh), otherwise a warning appears.
import * as THREE from '../lib/three.js';
import { fbm, noise2, seeded, sstep, lerp } from './terrain.js';
import { LITE, ENV, GFX, TEST, envUniforms } from './core.js';

const TAU = Math.PI * 2, clamp = (x, a, b) => Math.min(b, Math.max(a, x));

/* ================= the shape of the room ================= */
// walls seen from above (x, z): from the left side of the niche over the mouth (far left) and the back to the right side of the niche
const PLAN = [[.3, -6.15], [-2.2, -6.25], [-5.2, -6.7], [-8.8, -6], [-12.2, -3.4], [-15.6, -.9], [-19, 1], [-20.6, 3.4], [-20.8, 6], [-20.4, 9], [-18.6, 11.4], [-14, 13], [-8, 13.9], [-1, 14.3], [6, 13.7], [12, 13.3], [16.2, 10.4], [17.8, 5.6], [17, .6], [14.4, -3.6], [10.6, -6.1], [7.9, -6.35], [5.7, -6.15]];
const NICHE = { x: 3, z: -5.55, r: 2.3, y: 4.4 };                                        // opening: straight up to y, then half a circle with radius r
const BEAM = { top: new THREE.Vector3(-.9, 10.6, -1), foot: new THREE.Vector3(3, .5, -2.35), r: .85 };   // daylight through a crack in the ceiling. It falls where the player has to go
const LAMP = new THREE.Vector3(.02, 1.62, -3.5);                                        // flame of the lantern when it stands at the niche
export const LIGHTS = { lamp: LAMP.toArray(), top: BEAM.top.toArray(), foot: BEAM.foot.toArray(), r: BEAM.r, quad: [.8, 5.2, 2.2, 6.6, -12.4] };   // for the light calculator; quad: glowing end of the passage, x0 x1 y0 y1 z
const PATH = [[-5.4, 4.3], [-2.4, 2.9], [1.2, .6], [3, -2.6]];                           // worn way from the boat to the niche: smooth, no pools
const CALM = matchMedia('(prefers-reduced-motion: reduce)');
const LIGHT_PICTURE = 'gx_cave_light_e.webp';                                           // in assets/. New name after every new calculation, so nobody sees an old one
const SIGNS = ['moon', 'star', 'sun', 'wave'], stoneAt = i => [1.65 + i * .9, 3.2, -5.45], DOOR = [3, 3.4, NICHE.z];   // places of the stones and the slab (the game looks at them)
const GEMS = [[-2.75, .5, -4.3, 1], [8.45, .55, -3.95, .85], [-8.95, .1, -1.2, 1.1], [13.4, .6, -3.5, 1], [6.02, .82, -3.5, .42], [-12.4, .7, 2.5, 1.1], [14.2, .55, 4.9, 1], [-6.75, .5, -3.95, .75]];   // small crystals: x, y, z, size
const POOLS = [[1.5, 2.3, 1.5, .8], [4.6, .3, 1.5, .75], [-1.4, -1.7, 1.7, .8], [6.6, 3.1, 1.2, .9], [-3.6, .7, 1, .6], [9.6, .9, 1.6, .9], [.6, 4.6, 1.3, .55]];   // x, z, half length, half width
const WET = .466;                                                                       // height of the water in the pools

const pathGap = (x, z) => { let m = 99; for (let i = 1; i < PATH.length; i++) { const [ax, az] = PATH[i - 1], vx = PATH[i][0] - ax, vz = PATH[i][1] - az, k = clamp(((x - ax) * vx + (z - az) * vz) / (vx * vx + vz * vz), 0, 1); m = Math.min(m, Math.hypot(x - ax - vx * k, z - az - vz * k)); } return m; };
// where the ledge ends and the water begins. On the left it steps back and leaves room for the boat
const edgeAt = x => lerp(1.25 + .25 * noise2(x * .6, 4), 6.05 + .45 * noise2(x * .33, 9) + .12 * noise2(x * 1.3, 2), sstep(-7.35, -6.15, x));
function floorAt(x, z) {
  if (x > -.16 && x < 6.16 && z < -3.21) return .2;                                     // forecourt of the niche
  let y = .5 + .018 * fbm(x * .5, z * .5, 3);
  for (const [px, pz, a, b] of POOLS) { const d = Math.hypot((x - px) / a, (z - pz) / b) + .5 * noise2(x * .8 + px, z * .8); if (d < 1) y -= .1 * sstep(1, .55, d); }
  y += (.35 + .5 * noise2(x * .7, z * .7)) * sstep(-3.6, -6.4, z) + .5 * sstep(14, 16.5, x) * (1 + noise2(x, z * .6));     // rises towards the walls
  return y;
}
function ceilingAt(x, z) {
  let y = 9 - 1.5 * sstep(-1.5, -6.2, z) - 2.6 * sstep(8.5, 17, x) - 3.6 * sstep(-10, -19, x) - 1.9 * sstep(8.5, 13.5, z) + 1.6 * fbm(x * .12 + 4, z * .12, 3);
  const b = noise2(x * .21 + 9, z * .25 + 2); if (b > .1) y += (b - .1) * 1.9;            // hollows the sea once licked out
  const q = y / .46, f = Math.floor(q); y = lerp(y, (f + sstep(.3, .7, q - f)) * .46, .7);   // layers here too
  return y + .16 * noise2(x * .9, z * .9) + 4.4 * Math.exp(-(Math.hypot((x - BEAM.top.x) / 1.35, (z - BEAM.top.z) / .55) ** 4));   // chimney of the crack
}

/* ================= building with triangles ================= */
// a heap of rock that becomes one mesh. mat, four numbers per corner: light or dark layer | dripstone (long flutes) | worked by hand | wet
class Rock {
  constructor(name) { this.name = name; this.p = []; this.n = []; this.m = []; this.i = []; }
  add(P, I, mat, flip = false, all = I) {                                               // all: the whole net a piece is cut from, so the light runs smoothly over the cut
    const N = new Float32Array(P.length), at = new Map(), slot = k => { let q = at.get(k); if (q === undefined) { q = this.p.length / 3 + at.size; at.set(k, q); } return q; }, out = [];
    for (let t = 0; t < all.length; t += 3) {
      const a = all[t] * 3, b = all[t + (flip ? 2 : 1)] * 3, c = all[t + (flip ? 1 : 2)] * 3, ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2];
      const nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx; for (const k of [a, b, c]) { N[k] += nx; N[k + 1] += ny; N[k + 2] += nz; }
    }
    for (let t = 0; t < I.length; t += 3) {
      const a = I[t] * 3, b = I[t + (flip ? 2 : 1)] * 3, c = I[t + (flip ? 1 : 2)] * 3, d = (p, q) => (P[p] - P[q]) ** 2 + (P[p + 1] - P[q + 1]) ** 2 + (P[p + 2] - P[q + 2]) ** 2;
      if (d(a, b) > 1e-8 && d(b, c) > 1e-8 && d(c, a) > 1e-8) out.push(slot(a), slot(b), slot(c));          // triangles without area are left out
    }
    for (const k of at.keys()) { const l = Math.hypot(N[k], N[k + 1], N[k + 2]) || 1; this.p.push(P[k], P[k + 1], P[k + 2]); this.n.push(N[k] / l, N[k + 1] / l, N[k + 2] / l); this.m.push(...(typeof mat === 'function' ? mat(k / 3, P[k], P[k + 1], P[k + 2]) : mat)); }
    for (const k of out) this.i.push(k);
  }
}
// index of a net with w points per row and h rows; round: the last column is joined to the first
function net(w, h, round = false, keep = null) { const I = []; for (let j = 0; j < h - 1; j++) for (let i = 0; i < (round ? w : w - 1); i++) { const a = j * w + i, b = j * w + (i + 1) % w, c = a + w, d = b + w; if (!keep || keep(a, b, c, d)) I.push(a, b, d, a, d, c); } return I; }

/* ---------- walls: a ring of columns, its rows follow the layers of the limestone ---------- */
const ROWS = (() => { const r = seeded(31), out = []; let y = -2.7, i = 0; while (y < 10.4) { const t = y < -.8 ? .95 : .36 + r() * r() * 1.05; for (const f of t > .6 ? [0, .14, .5, .86] : [0, .24, .76]) out.push({ y: y + f * t, i, f, tint: r() }); y += t; i++; } for (const o of out) o.tint = out.find(q => q.i === o.i).tint; return out; })();
function columns() {
  const c = new THREE.CatmullRomCurve3(PLAN.map(([x, z]) => new THREE.Vector3(x, 0, z)), false, 'catmullrom', .5), P = c.getSpacedPoints(1500), out = []; let left = 0;
  const mouth = (x, z) => x < -17 && z > 2.5 && z < 9.6 ? .15 + 3.9 * Math.pow(Math.max(0, 1 - ((z - 6.05) / 3.55) ** 2), .6) + .3 * noise2(z * .9, 3) : -9;
  for (let k = 0; k < 1500; k++) {
    const a = P[k], b = P[k + 1], l = Math.hypot(b.x - a.x, b.z - a.z); left -= l; if (left > 0) continue;
    left += a.z < -2.4 && a.x > -8.5 && a.x < 12 ? .28 : a.x < -8 && a.z < 10 ? .42 : a.z > 9 ? .95 : .62;
    out.push({ x: a.x, z: a.z, nx: (b.z - a.z) / l, nz: -(b.x - a.x) / l, top: mouth(a.x, a.z), lip: .5, calm: sstep(3.1, 6, Math.abs(a.x - NICHE.x)) * (a.z < 0 ? 1 : 0) + (a.z < 0 ? 0 : 1) });
  }
  const R = NICHE.r + .32, arch = x => NICHE.y + Math.sqrt(Math.max(0, R * R - (x - NICHE.x) ** 2)), wall = (x, top) => out.push({ x, z: -6.15, nx: 0, nz: 1, top, lip: .09, calm: 0 });
  wall(NICHE.x + R + .04, -9); for (let k = 0; k <= 14; k++) { const x = NICHE.x + R * Math.cos(Math.PI * k / 14); wall(x, arch(x)); } wall(NICHE.x - R - .04, -9);
  return out;
}
function buildWalls(add) {
  const C = columns(), w = C.length, h = ROWS.length, P = new Float32Array(w * h * 3);
  C.forEach((c, i) => {
    const along = c.x * .83 + c.z * 1.07, dip = .3 * fbm(c.x * .07 + 3, c.z * .07, 2) + .02 * c.x; let under = 0; for (const r of ROWS) if (r.y + dip < c.top) under++;
    ROWS.forEach((r, j) => {
      const gap = sstep(-.45, .35, noise2(along * .16 + r.i * 3.3, r.i * 1.9)), block = Math.floor(along * .42 + r.i * .37 + .3 * noise2(along * .2, r.i)); let y = r.y + dip, out = 0; if (y < c.top) { y = c.top + .02 * (under - j); out = c.lip * (under - j); }
      let d = y > 3 ? ((y - 3) / 6) ** 2 * 2.5 : 0; d -= .42 * Math.exp(-(((y - .3) / .6) ** 2));                             // leans over; the sea has eaten into the foot
      d += c.calm * (1.25 * fbm(along * .1 + 7, y * .11, 3) + .34 * (1 - 2.4 * Math.abs(noise2(along * .3 + 2, y * .06 + 5))));   // bulges and buttresses
      d += (.4 + .6 * c.calm) * (.36 * noise2(along * .17 + r.i * 7.3, r.i * 3.1) + .15 * noise2(along * .6 + r.i * 1.7, r.i * 9.2));   // every layer stands out differently
      d += .1 * (1 - (2 * r.f - 1) ** 4) - (r.f === 0 ? .02 + .10 * gap + .2 * Math.max(0, noise2(along * .35 + r.i * 5, 2.2)) : 0) + .09 * noise2(along * 1.1, y * 1.4 + 3);        // rounded edges with gaps between
      d += (.06 + .16 * c.calm) * gap * noise2(block * 1.7, r.i * 5.3);                       // where the gaps are open the layer is broken into blocks
      if (c.top > -5 && c.lip < .2) d = Math.min(d, .5);
      d -= out; const k = (j * w + i) * 3; P[k] = c.x + c.nx * d; P[k + 1] = y; P[k + 2] = c.z + c.nz * d;
    });
  });
  // one mesh per side of the room, so what is behind the camera is not drawn
  const side = i => { const c = C[i % w]; return c.z > 9.5 && c.x > -17 ? 2 : c.x < -7.5 ? 1 : c.x > 13 ? 3 : 0; };
  const all = net(w, h, true); for (let s = 0; s < 4; s++) add[s](P, net(w, h, true, a => side(a) === s), k => { const r = ROWS[(k / w) | 0]; return [.2 + .7 * r.tint, 0, 0, sstep(2.6, .3, P[k * 3 + 1]) * .8 + .15]; }, true, all);
}

/* ---------- ceiling and floor ---------- */
const inRoom = (() => { const c = new THREE.CatmullRomCurve3(PLAN.map(([x, z]) => new THREE.Vector3(x, 0, z)), true).getPoints(120); return (x, z) => { let k = false; for (let i = 0, j = c.length - 1; i < c.length; j = i++) if (c[i].z > z !== c[j].z > z && x < (c[j].x - c[i].x) * (z - c[i].z) / (c[j].z - c[i].z) + c[i].x) k = !k; return k; }; })();
function buildCeiling(add) {
  const xs = [], zs = []; for (let x = -21.5; x < 18.6; x += x > -6 && x < 11 ? .42 : .62) xs.push(x); for (let z = -6.8; z < 14.8; z += z < 1 ? .4 : .7) zs.push(z);
  const w = xs.length, P = []; for (const z of zs) for (const x of xs) P.push(x, ceilingAt(x, z), z);
  const near = (x, z) => inRoom(x, z) || inRoom(x + 1.2, z) || inRoom(x - 1.2, z) || inRoom(x, z + 1.2) || inRoom(x, z - 1.2);
  const ok = P.map((_, k) => k % 3 === 0 && near(P[k], P[k + 2])).filter((_, k) => k % 3 === 0), cx = i => P[i * 3];
  const I = side => net(w, zs.length, false, (a, b, c, d) => (ok[a] || ok[b] || ok[c] || ok[d]) && (cx(a) < -6.5 ? 1 : 0) === side);
  const all = net(w, zs.length); for (const s of [0, 1]) add[s](P, I(s), (k, x, y) => [.35 + .5 * noise2(x * .2, y * 2), .15, 0, .45], false, all);
}
function buildFloor(rock) {
  const xs = []; for (let x = -10.2; x < 18.5; x += x > -7.7 && x < -5.8 ? .17 : x > 10 || x < -7.7 ? .4 : .27) xs.push(x); xs.push(-.17, -.15, 6.15, 6.17); xs.sort((a, b) => a - b);
  const back = [-7, -6.4, -5.8, -5.2, -4.7, -4.2, -3.8, -3.5, -3.22, -3.2], face = [[.05, -.05], [.13, -.24], [.02, -.6], [.12, -1.1], [.5, -1.9], [1.2, -3]], M = 30, w = xs.length, P = [];
  const h = back.length + M + face.length;
  for (let j = 0; j < h; j++) for (const x of xs) {
    const e = edgeAt(x); let z, y;
    if (j < back.length) { z = back[j]; y = floorAt(x, z); if (z > -3.23 && x > -.16 && x < 6.16) { z -= .05 * Math.max(0, noise2(x * 2.1, 5)); if (z > -3.205 || j === back.length - 1) y -= .06 * Math.max(0, noise2(x * 3.3, 8)) ** 1.5; } }
    else if (j < back.length + M) { z = lerp(-3.2, e, (j - back.length + 1) / M); y = floorAt(x, z); }
    else { const [dz, dy] = face[j - back.length - M]; z = e + dz + .16 * noise2(x * .9 + dy * 3, dy * 2); y = .5 + dy; }
    if (x < -9) y -= 3.2 * sstep(-9, -10.1, x); P.push(x, y, z);
  }
  rock.add(P, net(w, h), (k, x, y, z) => { const cut = x > -.2 && x < 6.2 && z < -3.19 ? 1 : 0; return [cut ? .55 : .35 + .35 * noise2(x * .3, z * .3) + .3 * sstep(1.3, .4, pathGap(x, z)), 0, cut, cut ? .5 : .55 + .4 * sstep(.6, 1.6, pathGap(x, z))]; }, true);
}

/* ---------- dripstone: hanging, standing, columns ---------- */
// rings of radius r(k) from height y0 (k 0) to y1 (k 1), lumpy and a little bent
function drip(rock, x, z, y0, y1, r, seg, rows, { lump = .16, bend = 0, mat = [.7, 1, 0, .6], pow = 1 } = {}) {
  const P = [], o = x * 7.1 + z * 3.3, ba = o * 5, up = y1 > y0;
  for (let j = 0; j <= rows; j++) {
    const k = Math.pow(j / rows, pow), y = y0 + (y1 - y0) * k, rr = r(k, y), b = bend * k * k;
    for (let i = 0; i < seg; i++) { const a = TAU * (i + (j & 1) * .5) / seg, ca = Math.cos(a), sa = Math.sin(a), f = 1 + lump * (noise2(o + ca * 1.9, y * .22 + sa * 1.9) * 1.1 + noise2(o + ca * .9 + 5, y * 1.1 + sa * .9) * .7); P.push(x + ca * rr * f + Math.cos(ba) * b, y, z + sa * rr * f + Math.sin(ba) * b); }
  }
  rock.add(P, net(seg, rows + 1, true), mat, up);
}
const hang = (rock, x, z, len, rad, big = false) => { const y = ceilingAt(x, z) + .25; drip(rock, x, z, y, y - len - .25, k => rad * (.5 * Math.pow(1 - k, .75) + .28 * Math.pow(1 - k, 3) + .5 * Math.exp(-k * 9)) + .012, big ? 13 : len > 1 ? 9 : 6, big ? 13 : len > 1 ? 8 : 5, { bend: .05 * len, pow: 1.25 }); };
// standing ones are blunt and stacked, like candles that dripped for a very long time; every one between a pillar and a cone
const stand = (rock, x, z, y, len, rad, big = false) => { const o = x * 3.7 + z, slim = .5 + .5 * noise2(o, 1.5); drip(rock, x, z, y - .2, y + len, (k, h) => rad * ((.34 + (.24 + .30 * slim) * (1 - k)) * Math.pow(1 - Math.pow(k, 6), .55) * (1 + .22 * noise2(o, h * 5.5) + .12 * noise2(o + 7, h * 12)) + .75 * Math.exp(-k * len * 4.2)) + .012, big ? 14 : 9, big ? 12 : 7, { bend: .07 * len, lump: .24, mat: [.75, 1, 0, .7] }); };
// a whole column from floor to ceiling: flares at both ends, waist in the middle, rings like a stack of plates
const column = (rock, x, z, rad, y0, seg = 34, rows = 30, waist = .5) => { const y1 = ceilingAt(x, z) + 1.3; drip(rock, x, z, y0, y1, (k, y) => rad * (1 - .28 * sstep(0, waist, k) * sstep(1, waist, k) * 1.6 + .75 * Math.exp(-k * 11) + .95 * Math.exp(-(1 - k) * 5.5) + .1 * noise2(x, y * 1.5) + .05 * noise2(x + 9, y * 4)), seg, rows, { lump: .2, bend: .25, mat: [.72, .85, 0, .55] }); };
// a group: one long tooth, some medium, many small ones around it
function group(rock, r, x, z, spread, n, len) { for (let i = 0; i < n; i++) { const a = r() * TAU, d = Math.sqrt(i / n) * spread, k = i === 0 ? 1 : i < 4 ? .4 + r() * .35 : .1 + r() * .26, l = len * k; hang(rock, x + Math.cos(a) * d * 1.3, z + Math.sin(a) * d * .8, l, .1 + l * .13 + r() * .05, i === 0); } }
function buildDrips(back, left, front, right) {
  const r = seeded(71);
  column(back, -1.15, -4.85, .86, -.3, 40, 34); column(back, -2.15, -5.35, .42, -.2, 20, 22); column(back, 7.2, -4.95, .78, -.3, 38, 34, .42); column(back, 8.3, -4.7, .5, -.2, 22, 24, .6);     // these frame the niche
  column(left, -10.8, 1.2, .85, -1.5, 26, 24); column(left, -13.4, 10.4, .8, -1.5, 18, 16); column(right, 14.7, -1.6, .8, 0, 26, 22); column(front, 5.4, 11.6, .9, -1.5, 18, 16);
  for (const [x, z, s, n, l] of [[-1.7, -3.7, .8, 9, 2.1], [.35, -4.35, .7, 8, 1.35], [5.9, -4.4, .6, 7, 1.1], [7.8, -3.6, .9, 10, 2.4], [-4.8, -4.2, 1.2, 11, 2.7], [10.6, -3.3, 1.2, 9, 1.9]]) group(back, r, x, z, s, n, l);
  for (const [x, z, s, n, l] of [[-9.4, -1.8, 1.4, 10, 2.6], [-14.4, 3.4, 1.6, 10, 1.7], [-15.6, 8.4, 1.4, 8, 1.5], [-8.6, 8.6, 1.5, 8, 2]]) group(left, r, x, z, s, n, l);
  for (const [x, z, s, n, l] of [[2, 10.2, 1.8, 8, 1.8], [10.5, 9.6, 1.6, 8, 1.6]]) group(front, r, x, z, s, n, l);
  group(right, r, 14.4, 2.6, 1.3, 9, 1.5);
  for (const [x, z, l, w] of [[-2.9, -4.25, 1.5, .34], [-3.35, -4.6, .7, .26], [-2.35, -3.75, .45, .2], [8.75, -3.85, 1.15, .32], [9.4, -4.3, 2, .4], [9.95, -3.95, .6, .24], [-5.2, -4.6, 2.4, .5], [-5.9, -4.1, .9, .3], [11.6, -4.1, 1.3, .36], [12.6, -3.7, .6, .26]]) stand(back, x, z, floorAt(x, z), l, w, l > 1.4);
  for (const [x, z, l, w] of [[-9.2, -2.6, 1.6, .4], [-8.7, -1.9, .7, .28], [-9.9, -3.7, 2.6, .55]]) stand(left, x, z, .3, l, w, l > 1.4);
  for (const [x, z, l, w] of [[15, 1.2, 1.5, .4], [15.3, 4.4, 2.1, .5], [14.6, 5.1, .8, .3]]) stand(right, x, z, .6, l, w, l > 1.4);
}

/* ---------- loose rocks ---------- */
const ball = detail => { const g = new THREE.IcosahedronGeometry(1, detail).attributes.position, key = new Map(), P = [], I = []; for (let i = 0; i < g.count; i++) { const v = [g.getX(i), g.getY(i), g.getZ(i)], k = v.map(q => q.toFixed(3)).join(); if (!key.has(k)) { key.set(k, P.length / 3); P.push(...v); } I.push(key.get(k)); } return { P, I }; }, BALL = ball(2), PEBBLE = ball(0);
function boulder(rock, r, x, y, z, s, B = BALL) {
  const a = r() * TAU, sx = s * (.8 + r() * .5), sy = s * (.5 + r() * .35), sz = s * (.75 + r() * .5), o = r() * 90, P = [];
  for (let i = 0; i < B.P.length; i += 3) { let vx = B.P[i], vy = B.P[i + 1], vz = B.P[i + 2]; const k = 1 + .3 * noise2(vx * 1.1 + o, vy * 1.1 + vz) + .1 * noise2(vx * 3 + o, vz * 3 + vy * 2); vx = clamp(vx * k, -.78, .8); vy = clamp(vy * k, -.8, .72); vz = clamp(vz * k, -.8, .78); P.push(x + (vx * Math.cos(a) - vz * Math.sin(a)) * sx, y + vy * sy, z + (vx * Math.sin(a) + vz * Math.cos(a)) * sz); }
  rock.add(P, B.I, [.3 + r() * .4, 0, 0, .5]);
}
function buildBoulders(back, left, right) {
  const r = seeded(17);
  for (const [x, z, s] of [[-3.9, -4, .55], [-4.5, -3.75, .3], [-6.6, -4.2, .8], [-7.6, -3.7, .42], [6.9, -3.75, .3], [10.6, -4.4, .75], [11.2, -3.75, .34], [13.2, -4, .6], [-1.9, -3.75, .26]]) boulder(back, r, x, floorAt(x, z) + s * .12, z, s);
  // pebbles in heaps along the walls and pools, never on the way to the niche
  for (let k = 0; k < 520; k++) { const x = -6.4 + r() * 19.4, z = -4 + r() * 9.6, wall = sstep(-2.4, -3.6, z), s = .016 + r() * r() * .05 + wall * r() * .07; if (z > edgeAt(x) - .3 || pathGap(x, z) < 1 || (x > -.3 && x < 6.4 && z < -2.9) || noise2(x * .62 + 4, z * .62) < .30 - wall * .3) continue; boulder(back, r, x, floorAt(x, z) + s * .25, z, s, PEBBLE); }
  for (const [x, z, s] of [[-8.6, .2, .6], [-9.5, 1.2, .9], [-10.4, -.6, 1.1], [-12.6, 2.6, .8], [-17.6, 2.6, 1.3], [-18.2, 10, 1.2]]) boulder(left, r, x, .15, z, s);
  for (const [x, z, s] of [[14.6, -.2, .5], [15.2, 3, .6], [14.5, 6, .7], [15.8, 7, 1]]) boulder(right, r, x, .55, z, s);
}

/* ---------- the carved arch: worked blocks, a little out of line after so many years ---------- */
function block(rock, r, x, y, z, hx, hy, hz, turn = 0, round = .07) {
  const P = [], I = [], off = r() * 50, tw = (r() - .5) * .035, px = (r() - .5) * .035, pz = (r() - .5) * .06, c = Math.cos(turn + tw), s = Math.sin(turn + tw), H = [hx, hy, hz], tint = .35 + r() * .5;
  for (const [ax, sg] of [[0, 1], [0, -1], [1, 1], [1, -1], [2, 1], [2, -1]]) {
    const u = (ax + 1) % 3, v = (ax + 2) % 3, b = P.length / 3, ku = 1 - round / H[u], kv = 1 - round / H[v], U = [-1, -ku, ku, 1], V = [-1, -kv, kv, 1];
    for (const vv of V) for (const uu of U) {
      const q = [0, 0, 0]; q[ax] = sg * H[ax]; q[u] = uu * H[u]; q[v] = vv * H[v]; const m = q.map((e, k) => clamp(e, -(H[k] - round), H[k] - round)), n = q.map((e, k) => e - m[k]), l = Math.hypot(...n) || 1;
      const o = m.map((e, k) => e + n[k] / l * round * (1 - .9 * Math.max(0, noise2(e * 5 + off, k * 3 + m[(k + 1) % 3] * 5)))); P.push(x + px + o[0] * c - o[1] * s, y + o[0] * s + o[1] * c, z + pz + o[2]);
    }
    for (let j = 0; j < 3; j++) for (let i = 0; i < 3; i++) { const k = b + j * 4 + i; if (sg > 0) I.push(k, k + 1, k + 5, k, k + 5, k + 4); else I.push(k, k + 5, k + 1, k, k + 4, k + 5); }
  }
  rock.add(P, I, [tint, 0, 1, .3]);
}
function buildArch(rock) {
  const r = seeded(5), R = NICHE.r + .34, hz = .42, z = -5.62;
  for (const s of [-1, 1]) {
    block(rock, r, NICHE.x + s * (R + .06), .48, z + .06, .44, .42, .5, 0, .06); let y = .9;                                   // foot
    while (y < NICHE.y - .25) { const h = Math.min(.36 + r() * .16, (NICHE.y - y) / 2 - .001); if (NICHE.y - y - 2 * h < .3) { block(rock, r, NICHE.x + s * R, (y + NICHE.y) / 2, z, .34, (NICHE.y - y) / 2 - .008, hz); break; } block(rock, r, NICHE.x + s * R, y + h, z, .34, h - .008, hz); y += 2 * h; }
  }
  const n = 13; for (let k = 0; k < n; k++) { const a = Math.PI * (k + .5) / n, key = k === (n - 1) / 2, rr = R + (key ? .1 : 0); block(rock, r, NICHE.x + Math.cos(a) * rr, NICHE.y + Math.sin(a) * rr, z + (key ? .1 : 0), key ? .3 : Math.PI * R / n / 2 + .03, key ? .5 : .35, key ? .5 : hz, a - Math.PI / 2, .06); }
  // post for the lantern on the left, a broken one on the right
  block(rock, r, LAMP.x, .72, LAMP.z, .24, .56, .24, .02, .05); block(rock, r, LAMP.x, 1.33, LAMP.z, .31, .09, .31, 0, .04); block(rock, r, LAMP.x, .26, LAMP.z, .33, .1, .33, 0, .04);
  block(rock, r, 6.02, .5, LAMP.z, .24, .34, .24, .05, .06); block(rock, r, 6.02, .26, LAMP.z, .33, .1, .33, 0, .04);
}
// the slab that closes the arch: a net from side to side
function buildDoor(rock) { const P = [], w = 15, h = 25; for (let j = 0; j < h; j++) { const y = lerp(.1, NICHE.y + NICHE.r + .02, Math.pow(j / (h - 1), .93)), half = y < NICHE.y ? NICHE.r + .05 : Math.sqrt(Math.max(0, (NICHE.r + .05) ** 2 - (y - NICHE.y) ** 2)); for (let i = 0; i < w; i++) P.push(NICHE.x + half * (2 * i / (w - 1) - 1), y, NICHE.z); } rock.add(P, net(w, h), [.55, 0, 1, .25]); }
// round stone with a sign, rounded at the rim. The sign itself is carved by the shader
function buildStone(rock, i) { const P = [], w = 26, prof = [[0, .075], [.2, .073], [.30, .066], [.345, .05], [.372, .02], [.38, -.02], [.38, -.09]], [x, y, z] = stoneAt(i); for (const [r, d] of prof) for (let k = 0; k < w; k++) P.push(x + Math.cos(k / w * TAU) * r, y + Math.sin(k / w * TAU) * r, z + d); rock.add(P, net(w, prof.length, true), [.8, 0, 1, .4], true); }
// passage behind it, with steps that lead up into the rock
function buildPassage(rock) {
  const P = [], w = 27, Z = [-5.9, -6.2, -6.7, -7.4, -8.2, -9, -9.8, -10.7, -11.6, -12.6];
  Z.forEach((z, j) => { for (let i = 0; i < w; i++) { const t = i / (w - 1), k = 1.08 + .05 * sstep(-6, -9, z) + .045 * noise2(z * .8, i * .5) * (j > 1 ? 1 : 0); let x, y; if (t < .28 || t > .72) { const q = t < .28 ? t / .28 : (1 - t) / .28; x = NICHE.r * (t < .28 ? -1 : 1); y = lerp(0, NICHE.y, q); } else { const a = Math.PI * (1 - (t - .28) / .44); x = Math.cos(a) * NICHE.r; y = NICHE.y + Math.sin(a) * NICHE.r; } P.push(NICHE.x + x * k, y * (1 + (k - 1) * .5), z); } });
  rock.add(P, net(w, Z.length), [.6, 0, .6, .2], true);
  const S = [[.2, -5.5], [.2, -9.4]]; for (let k = 0; k < 9; k++) { S.push([.2 + k * .24, -9.4 - k * .36 - .01], [.2 + (k + 1) * .24, -9.4 - k * .36 - .02]); } const Q = []; for (const [y, z] of S) for (let i = 0; i < 7; i++) Q.push(NICHE.x + (i / 3 - 1) * 2.7, y, z); rock.add(Q, net(7, S.length), [.6, 0, 1, .3], false);
}

// all rock of the cave as plain numbers, in a fixed order. The light picture follows this order
export function caveShape() {
  const names = ['back', 'left', 'front', 'right', 'roof', 'roofLeft', 'floor', 'arch', 'door', 'passage', ...SIGNS], R = Object.fromEntries(names.map(n => [n, new Rock(n)])), to = n => (...a) => R[n].add(...a);
  buildWalls([to('back'), to('left'), to('front'), to('right')]); buildCeiling([to('roof'), to('roofLeft')]); buildFloor(R.floor); buildDrips(R.back, R.left, R.front, R.right); buildBoulders(R.back, R.left, R.right); buildArch(R.arch); buildDoor(R.door); buildPassage(R.passage); SIGNS.forEach((n, i) => buildStone(R[n], i));
  return names.map(n => R[n]);
}

/* ================= shaders ================= */
// the values all materials of the cave share. Colours are linear light
const rgb = () => ({ value: new THREE.Color(0, 0, 0) }), vec4s = (n, ...v) => ({ value: Array.from({ length: n }, () => new THREE.Vector4(...v)) });
const U = {
  uRock: { value: null }, uNet: { value: null }, uDoor: { value: null }, uSlab: { value: null }, uProbe: { value: null }, uProbeOn: { value: 0 },
  uSea: rgb(), uBeam: rgb(), uNiche: rgb(), uGold: rgb(), uAmb: rgb(),                    // brightness of the calculated lights: sea, beam, lamp at the niche, open passage, dark
  uLamp: { value: new THREE.Vector4(0, 1, 0, 8) }, uLampC: rgb(),                        // lantern in the hand: place and reach, colour
  uBody: vec4s(6, 0, -9, 0, .1),                                                         // bodies that throw shadows: from and radius, to (person, dog, Keeper)
  uDrop: vec4s(7, 0, 0, 9, 0),                                                           // falling drops: x, z, seconds since it hit the pool (below 0: height above it), brightness
  uSign: { value: new THREE.Vector4() },                                                 // how much each of the four stones glows
  uPix: { value: 800 }, uDust: { value: 0 }
};
const PROBE = new THREE.Vector3(3, 2, .6);                                              // from here the room is photographed for all reflections in water and wet rock
const glv = v => `vec3( ${v.toArray().map(n => n.toFixed(3)).join(', ')} )`;
const CAVE_GLSL = `
uniform sampler2D uRock, uNet; uniform samplerCube uProbe; uniform vec3 uSea, uBeam, uNiche, uGold, uAmb, uLampC; uniform vec4 uLamp, uBody[6], uDrop[7], uSign; uniform float uProbeOn;
#define NICHE_P ${glv(LAMP)}
#define MOUTH_P vec3( -20., 1.6, 6. )
#define GOLD_P vec3( 3., 3.9, -7. )
// the net of light that small waves throw on walls and ceiling: two moving patterns multiplied, and slowly bent so they never just slide
float seaNet( vec3 p ) {
  float t = mod( E_TIME, 1000. ); vec2 u = p.xz * .25 + p.y * vec2( .16, -.12 ), w = ( texture2D( uNoise, u * .4 + t * .004 ).rg - .5 ) * .16;
  float a = texture2D( uNet, u + w + vec2( t * .013, t * .008 ) ).r, b = texture2D( uNet, mat2( .8, -.6, .6, .8 ) * u * 1.3 - w + vec2( -t * .009, t * .014 ) ).g; return a * a * ( .25 + 2.6 * b );
}
// what a mirror at p would see in direction r: the photo of the room, corrected for the place
vec3 room( vec3 p, vec3 r, float blur ) { r += 1e-4; vec3 m = max( ( vec3( 17.4, 8.4, 13.4 ) - p ) / r, ( vec3( -20.6, -.6, -5.55 ) - p ) / r ); return textureLod( uProbe, p + r * min( min( m.x, m.y ), m.z ) - ${glv(PROBE)}, blur ).rgb * uProbeOn; }
// soft shadow of a body (a rod from a to b with radius a.w) on the way from p to a light in direction l
float body( vec3 p, vec3 l, float far, vec4 a, vec3 b, float k ) {
  vec3 ba = b - a.xyz, oa = p - a.xyz; float oad = dot( oa, l ), dba = dot( l, ba ), bb = dot( ba, ba ), ob = dot( oa, ba );
  vec2 t = vec2( dba * ob - oad * bb, ob - oad * dba ) / max( bb - dba * dba, 1e-4 ); t.x = clamp( t.x, .02, far ); t.y = clamp( t.y, 0., 1. );
  float s = clamp( k * ( length( a.xyz + ba * t.y - p - l * t.x ) - a.w ) / t.x + .5, 0., 1. ); return s * s * ( 3. - 2. * s );
}
// light that hangs in the damp air around a lamp at l, summed up along the view
float halo( vec3 rd, float len, vec3 l ) { vec3 q = cameraPosition - l; float b = dot( rd, q ), s = inversesqrt( max( dot( q, q ) - b * b, .04 ) ); return s * ( atan( ( len + b ) * s ) - atan( b * s ) ); }
vec3 damp( vec3 rd, float len ) {
  vec3 c = vec3( 0. );
  #if Q > 0
    c += uSea * halo( rd, len, MOUTH_P ) * .055; if ( uLampC.r > .01 ) c += uLampC * halo( rd, len, uLamp.xyz ) * .010; if ( uNiche.r > .01 ) c += uNiche * halo( rd, len, NICHE_P ) * .011; if ( uGold.r > .01 ) c += uGold * halo( rd, len, GOLD_P ) * .075;
  #endif
  return c;
}`;
// the four signs, carved. p: place on the stone, -1 .. 1. Below 0 is inside the groove
const SIGN_GLSL = `
float sign2( vec2 p, int k ) {
  p += 1e-5; float r = length( p );
  if ( k == 0 ) return max( r - .60, .54 - length( p - vec2( .29, .10 ) ) );
  if ( k == 1 ) { float a = abs( mod( atan( p.x, p.y ) + .6283, 1.2566 ) - .6283 ); vec2 q = r * vec2( cos( a ), sin( a ) ), n = normalize( vec2( .354, .433 ) ); return dot( q - vec2( .64, 0. ), n ); }
  if ( k == 2 ) { float a = abs( mod( atan( p.y, p.x ), .7854 ) - .3927 ); vec2 q = r * vec2( cos( a ), sin( a ) ); return min( r - .27, max( q.y - mix( .10, .025, clamp( ( q.x - .38 ) / .28, 0., 1. ) ), max( .38 - q.x, q.x - .67 ) ) ); }
  float y = .17 * sin( p.x * 7.6 ); return max( min( abs( p.y - .19 - y ), abs( p.y + .19 - y ) ) - .075, max( abs( p.x ) - .58, r - .72 ) );
}`;

const ROCK_V = `#include <common>
#include <fog_pars_vertex>
attribute vec4 aMat, aLit; attribute vec3 aOcc; varying vec3 vNor, vPos, vOcc; varying vec4 vMat, vLit;
void main() {
  vNor = normalize( mat3( modelMatrix ) * normal ); vMat = aMat; vLit = aLit * aLit; vPos = position; vOcc = aOcc;
  vec4 mvPosition = modelViewMatrix * vec4( position, 1. ); gl_Position = projectionMatrix * mvPosition;
  #include <fog_vertex>
}`;
const ROCK_F = `#include <common>
#include <fog_pars_fragment>
${CAVE_GLSL}
varying vec3 vNor, vPos, vOcc; varying vec4 vMat, vLit;
#ifdef DOOR
  uniform sampler2D uDoor;
#endif
#ifdef FLOOR
  uniform sampler2D uSlab;
  float wayGap( vec2 p ) { float d = 99.; ${PATH.slice(1).map(([x, z], i) => { const [a, b] = PATH[i], v = [x - a, z - b], l = v[0] ** 2 + v[1] ** 2; return `{ vec2 q = p - vec2( ${a.toFixed(2)}, ${b.toFixed(2)} ), v = vec2( ${v[0].toFixed(2)}, ${v[1].toFixed(2)} ); d = min( d, length( q - v * clamp( dot( q, v ) * ${(1 / l).toFixed(4)}, 0., 1. ) ) ); }`; }).join(' ')} return d; }   // distance to PATH
#endif
#ifdef STONE
  uniform float uGlow; uniform int uKind; ${SIGN_GLSL}
#endif
void main() {
  vec3 V = cameraPosition - vWpos; float far = length( V ); V /= far;
  // surface: one stone texture from three sides (the floor only needs two), short for layers, long for dripstone
  vec3 n0 = normalize( vNor ), w = n0 * n0, bump, a, b, c; w *= w; w /= w.x + w.y + w.z; float h;
  #ifdef FLOOR
    a = texture2D( uRock, vWpos.xz * .27 ).xyz; b = texture2D( uRock, vWpos.zx * .93 + .3 ).xyz; c = texture2D( uRock, vWpos.xy * .4 ).xyz; h = mix( c.z, a.z * .7 + b.z * .3, w.y ); bump = mix( vec3( c.xy - .5, 0. ), vec3( a.x - .5, 0., a.y - .5 ) * .13 + vec3( b.y - .5, 0., b.x - .5 ) * .19, w.y );
  #else
    vec3 q = vWpos * vec3( .4, mix( .56, .16, vMat.y ), .4 ); a = texture2D( uRock, q.zy ).xyz; b = texture2D( uRock, q.xz * 1.1 + .37 ).xyz; c = texture2D( uRock, q.xy + .61 ).xyz;
    h = a.z * w.x + b.z * w.y + c.z * w.z; bump = vec3( 0., a.y - .5, a.x - .5 ) * w.x + vec3( b.x - .5, 0., b.y - .5 ) * w.y + vec3( c.xy - .5, 0. ) * w.z;
  #endif
  // colour: warm grey limestone, every layer a little different, rust, dark water marks, pale calcite, algae where the sea touches it
  vec4 m = texture2D( uNoise, vec2( vWpos.x + vWpos.z * 1.3, vWpos.y * .45 ) * .043 ); float run = texture2D( uNoise, vec2( ( vWpos.x - vWpos.z ) * .13, vWpos.y * .011 ) ).g, side = 1. - w.y, cut = vMat.z;
  vec3 col = mix( vec3( .235, .185, .135 ), vec3( .43, .385, .31 ), vMat.x ); col = mix( col, vec3( .33, .155, .06 ), smoothstep( .48, .82, m.r ) * .55 * side * ( 1. - cut * .7 ) );
  col = mix( col, vec3( .56, .51, .42 ), vMat.y * .55 ); col *= mix( 1., .62 + .7 * smoothstep( .35, .75, run ), .7 * side ); col *= .42 + .98 * h;
  float tide = smoothstep( .85, .12, vWpos.y + ( m.r - .5 ) * .5 ) * ( 1. - cut ); col = mix( col, vec3( .035, .05, .032 ), tide * .8 );
  #ifdef FLOOR   // the old way from the landing to the niche and the place in front of it: slabs that have sunk and worn. Towards the border more and more of them are missing
    vec3 sl = texture2D( uSlab, vWpos.xz * .25 ).xyz; vec2 mid = ( floor( ( vWpos.xz - ( sl.yz - .5 ) * 1.6 ) * 4. ) + .5 ) * .25, off = vWpos.xz - mid, no = textureLod( uNoise, mid * .37, 0. ).rg, out1 = off / max( length( off ), .06 );   // distance to the joint, middle of this slab, two chances for it
    float slab = smoothstep( .46, .54, max( smoothstep( 1.9, .8, wayGap( mid ) ), smoothstep( 5.6, 3.4, distance( mid, vec2( ${NICHE.x.toFixed(1)}, -3.2 ) ) ) ) + ( no.x - .5 ) * 1.5 ) * smoothstep( .8, .95, w.y ), joint = ( 1. - smoothstep( .06, .32, sl.x + ( h - .5 ) * .25 ) ) * slab;
    bump = bump * ( 1. - .4 * slab ) + ( vec3( out1.x, 0., out1.y ) * ( 1. - sl.x ) * .36 + vec3( sin( mid.x * 7.3 ), 0., cos( mid.y * 6.1 ) ) * .035 * smoothstep( 14., 6., far ) ) * slab;
    col = mix( col, vec3( .46, .405, .32 ) * ( .44 + .62 * h + .9 * ( no.y - .45 ) ), slab * .75 ) * ( 1. - .72 * joint );
  #endif
  float wet = clamp( vMat.w + tide * .6, 0., 1. ), ao = vOcc.x * mix( .7, 1., vOcc.y ), pud = 0.; vec3 N = normalize( n0 + bump * 1.15 * ( 1. - .55 * cut ) ), glow = vec3( 0. );
  #ifdef FLOOR   // pools and a thin film in the hollows: flat, dark, clear as a mirror, with rings where drops fall
    float worn = 1. - vMat.w, deep = ${WET.toFixed(3)} - vWpos.y + ( .5 - a.z ) * .020 + slab * ( ( .5 - no.y ) * .03 + ( joint - .3 ) * .012 ); pud = smoothstep( .0, .0045, deep ) * w.y; float film = mix( smoothstep( .60, .34, h + ( m.r - .45 ) * 1.2 ) * vMat.w * w.y * ( 1. - cut * .6 ), joint, slab * .7 ), rim = max( smoothstep( -.022, .0, deep ), film * .55 ); vec2 ring = vec2( 0. );
    #if Q > 0
      if ( pud > 0. ) for ( int i = 0; i < 7; i ++ ) if ( uDrop[ i ].z > 0. ) { vec2 d = vWpos.xz - uDrop[ i ].xy; float r = length( d ), t = uDrop[ i ].z, k = r - t * .42; ring += d / max( r, .02 ) * sin( clamp( k * 38., -9.42, 0. ) ) * exp( -t * 1.5 - r * .9 ) * .13; }
    #endif
    vec2 rip = ( texture2D( uNoise, vWpos.xz * .23 + mod( E_TIME, 100. ) * .01 ).rg - .5 ) * .014; N = normalize( mix( N, vec3( rip.x + ring.x, 1., rip.y + ring.y ), max( pud, film * .3 ) ) ); col *= mix( 1., 1.28, worn ) * ( 1. - .5 * rim ) * ( 1. - .45 * smoothstep( .0, .05, deep ) * pud ); wet = mix( wet, 1., rim );
  #endif
  #ifdef DOOR   // the carved relief
    vec3 rel = texture2D( uDoor, vec2( vPos.x / 4.8 + .5, 1. - ( vPos.y + ${DOOR[1].toFixed(2)} ) / 6.8 ) ).xyz; N = normalize( vec3( ( rel.xy - .5 ) * 3. + bump.xy * .5, 1. ) ); ao *= .35 + .8 * rel.z; col = mix( vec3( .20, .16, .12 ), vec3( .47, .42, .34 ), smoothstep( .15, .8, rel.z ) ) * ( .55 + .75 * h ) * ( .72 + .45 * run );
    for ( int i = 0; i < 4; i ++ ) { vec3 d = vec3( float( i ) * .9 - 1.35, ${(3.2 - DOOR[1]).toFixed(2)}, .30 ) - vec3( vPos.xy, 0. ); float q = dot( d, d ); glow += vec3( 1., .56, .19 ) * uSign[ i ] * max( dot( N, d ), 0. ) / ( q * 3.2 + .18 ) * 2.3; }
  #endif
  #ifdef STONE   // the sign: a groove with old gold in it
    vec2 p = vPos.xy / .38; float s0 = sign2( p, uKind ), sx = sign2( p + vec2( .02, 0. ), uKind ), sy = sign2( p + vec2( 0., .02 ), uKind ), in0 = smoothstep( .035, -.045, s0 ), r = length( p ), ringd = smoothstep( .05, .02, abs( r - .83 ) );
    N = normalize( vec3( bump.xy * .35 + vec2( sx - s0, sy - s0 ) * 28. * in0 * ( 1. - in0 ) * 2.4 + p * ( smoothstep( .8, .84, r ) - smoothstep( .82, .87, r ) ) * .7 + p * smoothstep( .80, 1., r ) * 1.6, 1. ) );
    col = mix( vec3( .55, .50, .42 ) * ( .6 + .6 * h ), vec3( .24, .115, .03 ), in0 ); col *= 1. - .55 * ringd; ao *= 1. - .35 * smoothstep( .12, .0, s0 ) * ( 1. - in0 ); wet = max( wet, in0 );
    glow = vec3( 1., .48, .12 ) * uGlow * ( in0 * 8. + .9 * exp( -max( s0, 0. ) * 6. ) + ringd * 1.6 ) + vec3( .02, .05, .055 ) * in0; 
  #endif
  #if ! defined( FLOOR ) && ! defined( DOOR ) && ! defined( STONE ) && ! defined( PASSAGE )
    if ( cut > .95 && vWpos.z < -5. && n0.z > .6 ) {   // the arch: two lines and a row of pits between them
      vec2 o = vWpos.xy - vec2( ${NICHE.x.toFixed(1)}, ${NICHE.y.toFixed(1)} ); float rho = o.y > 0. ? length( o ) : abs( o.x ), al = o.y > 0. ? atan( o.y, abs( o.x ) ) * 2.64 : o.y; vec2 e = vec2( ( fract( al / .26 ) - .5 ) * .26, rho - 2.64 );
      float line = smoothstep( .028, .010, min( abs( rho - 2.46 ), abs( rho - 2.82 ) ) ), pit = smoothstep( .060, .038, length( e ) ), worn = smoothstep( .10, .34, h ); col *= 1. - .6 * max( line, pit ) * worn; N = normalize( N - vec3( o.x > 0. ? -e.y : e.y, e.x, 0. ) * pit * worn * 14. );
    }
  #endif
  col *= 1. - .4 * wet;
  // the calculated lights. Each one also brushes over the small relief of the stone from its own side
  vec3 lm = normalize( MOUTH_P - vWpos ), ln = normalize( NICHE_P - vWpos ), lg = normalize( GOLD_P - vWpos ), dn = N - n0;
  float net = 1.; if ( vLit.x > .012 && cut < .9 ) net = mix( 1., .22 + 1.45 * seaNet( vWpos ), smoothstep( .015, .22, vLit.x ) * ( 1. - .8 * cut ) );
  vec3 light = uSea * vLit.x * net * max( 1. + 1.5 * dot( dn, lm ), 0. ) + uBeam * vLit.y * ( 1. + .6 * dn.y ) + uNiche * vLit.z * max( 1. + 1.9 * dot( dn, ln ), 0. ) + vec3( .05, .34, .36 ) * vOcc.z;
  float gold = 1.; vec3 lampL = uLamp.xyz - vWpos; float d2 = dot( lampL, lampL ), d = sqrt( d2 ), win = max( 1. - d2 / ( uLamp.w * uLamp.w ), 0. ); lampL /= d; float lamp = win * win / ( d2 * .42 + .6 );
  #if Q > 0   // soft shadows of person, dog and Keeper
    if ( lamp * uLampC.r > .002 ) lamp *= body( vWpos, lampL, d, uBody[ 0 ], uBody[ 1 ].xyz, 7. ) * body( vWpos, lampL, d, uBody[ 2 ], uBody[ 3 ].xyz, 7. );
    if ( uGold.r > .002 ) { float dg = distance( GOLD_P, vWpos ); gold = body( vWpos, lg, dg, uBody[ 0 ], uBody[ 1 ].xyz, 8. ) * body( vWpos, lg, dg, uBody[ 2 ], uBody[ 3 ].xyz, 8. ) * body( vWpos, lg, dg, uBody[ 4 ], uBody[ 5 ].xyz, 4. ); }
  #endif
  #ifdef FLOOR
    light += uGold * vLit.w * .9 * gold;
  #endif
  light += uGold * vLit.w * mix( .16, 1., gold ) * max( 1. + 1.7 * dot( dn, lg ), 0. );
  light += uLampC * lamp * max( dot( N, lampL ) * .92 + .08, 0. ) * mix( .5, 1., ao );
  #ifdef FLOOR
    light *= envContact( vWpos, n0 );
  #endif
  #ifdef PASSAGE   // darker near the door, brighter deep inside, so it has depth
    light *= mix( .15, .62, smoothstep( -6., -12.4, vWpos.z ) ) * mix( .55, 1., vOcc.y );
  #endif
  col = col * ( light + glow * .8 ) + dot( col, vec3( .33 ) ) * uAmb * ao * ( .8 + .35 * N.y );   // the faint light from everywhere keeps the colour of the sea, so shadows are never grey
  // wet shine: lantern, sea and niche lamp as sharp sparks, the rest of the room as a soft mirror
  float f = mix( .045, .07, pud ) + .93 * pow( clamp( 1. - dot( N, V ), 0., 1. ), mix( 5., 3., pud ) ), nh = max( dot( N, normalize( lampL + V ) ), 0. );
  col += uLampC * lamp * wet * ( pow( nh, mix( 26., 420., pud ) ) * mix( .22, 2.2, pud ) );
  col += ( uNiche * vLit.z * pow( max( dot( N, normalize( ln + V ) ), 0. ), 40. ) * .55 + uSea * vLit.x * pow( max( dot( N, normalize( lm + V ) ), 0. ), 22. ) * .6 + uGold * vLit.w * pow( max( dot( N, normalize( lg + V ) ), 0. ), 30. ) * .4 ) * wet;
  #if Q > 0 || defined( FLOOR )
    if ( wet > .45 ) { vec3 r2 = reflect( -V, N ); r2.y = mix( r2.y, abs( r2.y ), w.y ); col += room( vWpos, r2, mix( 4.2, .4, max( pud, wet * wet * .45 * w.y ) ) ) * f * mix( wet * wet * mix( .55, 1.5, w.y ) * ao, 1.25, pud ) * mix( 1., .5 + .5 * gold, w.y ); }
  #endif
  #ifndef STONE   // algae that glow a little where the sea touches the rock
    if ( vWpos.y < .40 && side > .1 ) col += vec3( .01, .17, .14 ) * smoothstep( .34, .10, abs( vWpos.y - .10 ) ) * smoothstep( .70, .97, textureLod( uNoise, vec2( vWpos.x - vWpos.z, vWpos.y * 1.6 ) * .31, log2( max( far * .22, 1. ) ) ).a ) * ( 1. - cut ) * side * ( .6 + .4 * sin( mod( E_TIME, 628.3 ) * .7 + vWpos.x * .9 + vWpos.z ) );
  #else
    col += glow * .55;
  #endif
  gl_FragColor = vec4( col + damp( -V, far ), 1. );
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

const PLAIN_V = `#include <common>
#include <fog_pars_vertex>
varying vec3 vPos, vNor; void main() { vPos = position; vNor = normalize( mat3( modelMatrix ) * normal ); vec4 mvPosition = modelViewMatrix * vec4( position, 1. ); gl_Position = projectionMatrix * mvPosition;
#include <fog_vertex>
}`;
const WATER_V = `#include <common>
#include <fog_pars_vertex>
attribute float aShore; varying float vShore; void main() { vShore = aShore; vec4 mvPosition = modelViewMatrix * vec4( position, 1. ); gl_Position = projectionMatrix * mvPosition;
#include <fog_vertex>
}`;
const WATER_F = `#include <common>
#include <fog_pars_fragment>
${CAVE_GLSL}
uniform sampler2D uWave; varying float vShore;
void main() {
  vec3 V = cameraPosition - vWpos; float far = length( V ); V /= far; float t = mod( E_TIME, 1000. );
  vec2 a = texture2D( uWave, vWpos.xz * .11 + vec2( t * .011, t * .017 ) ).xy - .5, b = texture2D( uWave, vWpos.xz * .29 + vec2( -t * .021, t * .013 ) ).xy - .5, sl = ( a + b * .7 ) * .42;
  vec3 N = normalize( vec3( sl.x, 1., sl.y ) );
  vec2 k = vec2( vWpos.x + 21., vWpos.z - 5.8 ) / vec2( 9., 5. ); float glow = exp( -dot( k, k ) ) + .20 * exp( -length( k * vec2( .7, 1. ) ) ), net = seaNet( vec3( vWpos.x, 0., vWpos.z ) * 1.5 + vec3( sl.x, 0., sl.y ) * 2. );   // sun that comes in under water through the mouth
  vec3 col = uSea * ( vec3( .002, .010, .012 ) + glow * vec3( .10, .52, .56 ) * ( .55 + .7 * net ) );
  float f = .02 + .98 * pow( clamp( 1. - dot( N, V ), 0., 1. ), 5. ); vec3 r = reflect( -V, N ); r.y = abs( r.y ); col = mix( col, room( vWpos, r, .6 ), min( f * 1.2, 1. ) );
  vec3 L = uLamp.xyz - vWpos; float d = length( L ); L /= d; col += uLampC * pow( max( dot( N, normalize( L + V ) ), 0. ), 260. ) * 3. / ( 1. + d * d * .2 );
  gl_FragColor = vec4( col + damp( -V, far ), mix( .45, 1., clamp( vShore * .9 + f, 0., 1. ) ) );
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;
// daylight behind the mouth: low sun over the sea, seen from the dark
const OUT_F = `#include <common>
#include <fog_pars_fragment>
${CAVE_GLSL}
varying vec3 vPos;
void main() {
  float y = vPos.y - 1.5, up = exp( -max( y, 0. ) * .28 ), m = texture2D( uNoise, vec2( vPos.z * .02, vPos.y * .07 ) ).r;
  vec3 col = mix( vec3( .20, .50, .58 ), vec3( 1.15, .86, .52 ), up * ( .7 + .5 * m ) ); if ( y < 0. ) col = mix( vec3( .85, .74, .5 ), vec3( .07, .38, .42 ), smoothstep( 0., -1.2, y ) ) * ( .8 + .5 * texture2D( uNet, vec2( vPos.z * .12, vPos.y * .5 + mod( E_TIME, 100. ) * .03 ) ).r );
  else { float z = vPos.z, isle = 1.5 * smoothstep( 6.5, 1.5, abs( z + 3.5 ) ) + 2.6 * smoothstep( 2.6, .2, abs( z + 2. ) ) + 1.1 * smoothstep( 5., 1., abs( z - 9. ) ) + ( texture2D( uNoise, vec2( z * .06, .4 ) ).r - .5 ) * 1.6; col = mix( col, vec3( .42, .55, .66 ), smoothstep( .10, -.10, y - isle * .62 ) * .75 ); }   // pale islands far away
  gl_FragColor = vec4( col * 1.15 * uSea.b, 1. );
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;
// beam of daylight: a strip that always faces the viewer
const BEAM_V = `#include <common>
#include <fog_pars_vertex>
varying vec2 vUv2; varying float vThin, vNear;
void main() {
  vec3 A = ${glv(BEAM.foot)}, B = ${glv(BEAM.top)}, ax = normalize( B - A ), c = mix( A, B, position.y ), to = cameraPosition - c, s = cross( ax, to ); float l = length( s ); vThin = l / length( to ); vNear = smoothstep( .8, 3.2, l );
  vec4 mvPosition = viewMatrix * vec4( c + s / max( l, .01 ) * position.x * ${(BEAM.r * 1.9).toFixed(2)} * mix( 1., .62, position.y ), 1. ); vUv2 = position.xy; gl_Position = projectionMatrix * mvPosition;
  #include <fog_vertex>
}`;
const BEAM_F = `#include <common>
#include <fog_pars_fragment>
uniform vec3 uBeam, uNiche; varying vec2 vUv2; varying float vThin, vNear;
void main() {
  float x = vUv2.x, y = vUv2.y, t = mod( E_TIME, 1000. ), core = exp( -x * x * 5.5 ) - .004;
  float s = texture2D( uNoise, vec2( x * .34 + t * .004, y * .05 + .3 ) ).r * texture2D( uNoise, vec2( x * .8 - t * .006, y * .07 ) ).g * 3.2, dust = texture2D( uNoise, vec2( x * .3 + t * .003, y * 1.1 + t * .008 ) ).r;
  float k = core * mix( .45, 1.25, s ) * ( .7 + .6 * dust ) * mix( .5, 1.15, y ) * smoothstep( 0., .10, y ) * smoothstep( 1., .86, y ) / max( vThin, .45 ) * vNear;
  gl_FragColor = vec4( uBeam * k * ( .15 - .06 * step( .01, uNiche.r ) ), 1. );
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;
// golden light that streams out of the open arch
const RAYS_F = `#include <common>
#include <fog_pars_fragment>
uniform vec3 uGold; varying vec3 vPos;
void main() {
  vec2 p = vPos.xy; float d = p.y < .5 ? abs( p.x ) - 2.3 : length( p - vec2( 0., .5 ) ) - 2.3, r = length( p ), t = mod( E_TIME, 1000. ); vec2 dir = p / max( r, .01 );
  float ray = texture2D( uNoise, dir * .33 + t * .003 ).r * texture2D( uNoise, dir * .8 - t * .004 ).g * 3.4, k = ( d < 0. ? .12 : .26 * exp( -d * .85 ) ) * mix( 1., ray, smoothstep( -1.6, .8, d ) ) * smoothstep( 7.6, 3.5, r ) * smoothstep( -3.9, -2.6, p.y ) * smoothstep( 1.5, 6., distance( cameraPosition, vWpos ) );
  gl_FragColor = vec4( uGold * vec3( 1., .82, .62 ) * k * .55, 1. );
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;
const END_F = `#include <common>
#include <fog_pars_fragment>
uniform vec3 uGold; varying vec3 vPos;
void main() {
  vec2 p = vPos.xy * vec2( 1., .8 ) + vec2( 0., -.3 ); float r = length( p ), t = mod( E_TIME, 1000. ); vec2 d = p / max( r, .01 );
  vec3 col = ( vec3( 1., .86, .52 ) * exp( -r * r * .42 ) * 1.35 + vec3( 1., .52, .13 ) * ( .30 + .55 * exp( -r * .7 ) ) ) * ( 1. + .35 * ( texture2D( uNoise, d * .4 + t * .005 ).r - .5 ) );
  gl_FragColor = vec4( col * uGold.r * .42, 1. );
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;
// dust in the beam and around the lantern, golden sparks when the passage is open
const MOTE_V = `#include <common>
#include <fog_pars_vertex>
attribute vec4 aSeed; attribute float aKind; uniform vec3 uBeam, uGold, uLampC, uNiche; uniform vec4 uLamp; uniform float uPix, uDust; varying vec3 vCol;
void main() {
  float t = mod( E_TIME, 3600. ), size; vec3 p; vec4 s = aSeed;
  if ( aKind < .5 ) { float y = fract( s.x - t * .006 * ( .5 + s.y ) ), a = s.w * 6.283 + t * .12 * ( s.y - .3 ), r = sqrt( s.z ) * .72 * mix( 1., .62, y ); p = mix( ${glv(BEAM.foot)}, ${glv(BEAM.top)}, y * .8 ) + vec3( cos( a ) * r, sin( t * .3 + s.w * 30. ) * .1, sin( a ) * r ); float tw = .5 + .5 * sin( t * ( .6 + s.y * 1.4 ) + s.w * 60. ); vCol = uBeam * ( .25 + 1.5 * tw * tw * tw ) * smoothstep( 0., .08, y ); size = .012 + .016 * s.y; }
  else {
    float g = step( .01, uGold.r ), life = fract( s.x + t * .055 * ( .6 + s.y ) );
    vec3 q = vec3( 3. + ( s.z - .5 ) * mix( 3.6, 6.5, life ) + sin( t * .7 + s.w * 40. ) * .25, .3 + s.w * 3.6 + life * 2.2, -8.5 + life * 9.5 ), l = uLamp.xyz + ( fract( s.xyz + vec3( t * .011, -t * .007, t * .009 ) ) - .5 ) * vec3( 5., 2.6, 5. );
    p = mix( l, q, g ); float d = distance( l, uLamp.xyz ); vCol = mix( uLampC * .7 / ( 1. + d * d * 1.6 ) * ( .4 + .6 * sin( t * 1.1 + s.w * 50. ) ), uGold * vec3( 2.6, 2., 1.2 ) * sin( 3.1416 * life ) * ( .55 + .45 * sin( t * 3. + s.w * 70. ) ), g ); vCol = max( vCol, 0. ); size = mix( .010, .026 + .05 * s.y * s.y, g );
  }
  if ( aKind > 1.5 ) { float k = clamp( uDust * ( .5 + .5 * s.x ), 0., 1. ), a = ( s.z - .5 ) * 5.6; p = vec3( 3. + a + ( s.w - .5 ) * k, .25 + k * ( .5 + s.y * 1.3 ), -5.15 + k * ( .5 + s.w * 1.5 ) ); vCol = ( vec3( .16, .12, .08 ) + uGold * .06 ) * sin( 3.1416 * sqrt( k ) ) * 1.1; size = .5 + k * 1.1; }
  vec4 mvPosition = viewMatrix * vec4( p, 1. ); gl_Position = projectionMatrix * mvPosition; gl_PointSize = clamp( size * uPix * projectionMatrix[ 1 ][ 1 ] / -mvPosition.z, 1.6, aKind > 1.5 ? 180. : 26. ); vCol *= min( 1., size * uPix * projectionMatrix[ 1 ][ 1 ] / -mvPosition.z / 1.6 );
  vec3 transformed = p;
  vWpos = p;
}`;
const MOTE_F = `#include <common>
#include <fog_pars_fragment>
varying vec3 vCol;
void main() {
  vec2 p = gl_PointCoord * 2. - 1.; float r = dot( p, p ); gl_FragColor = vec4( vCol * max( exp( -r * 3.5 ) - .03, 0. ), 1. );
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;
// drops from the ceiling and the little crown when they hit the pool
const DROP_V = `#include <common>
#include <fog_pars_vertex>
attribute vec3 aAt; uniform vec4 uDrop[7]; varying vec2 vQ; varying float vHit, vLight;
void main() {
  vec4 d = uDrop[ int( aAt.z ) ]; vec3 c = vec3( d.x, ${WET.toFixed(3)}, d.y ), to = normalize( cameraPosition - c ), s = normalize( vec3( to.z, 0., -to.x ) ); vHit = aAt.y; vLight = d.w; vQ = position.xy; vec3 p;
  if ( aAt.y < .5 ) { float fall = max( -d.z, 0. ); p = c + vec3( 0., fall + ( position.y + 1. ) * .16, 0. ) + s * position.x * .012; if ( d.z >= 0. ) p = vec3( 0., -50., 0. ); }
  else { float k = clamp( d.z / .32, 0., 1. ); p = c + s * position.x * ( .03 + .13 * k ) + vec3( 0., ( position.y + 1. ) * ( .10 * sin( 3.1416 * k ) + .004 ), 0. ); vLight *= 1. - k; if ( d.z < 0. || k >= 1. ) p = vec3( 0., -50., 0. ); }
  vLight *= smoothstep( 1.2, 3.6, distance( cameraPosition, p ) );   // not right in front of the eye
  vec4 mvPosition = viewMatrix * vec4( p, 1. ); gl_Position = projectionMatrix * mvPosition; vWpos = p;
}`;
const DROP_F = `#include <common>
#include <fog_pars_fragment>
varying vec2 vQ; varying float vHit, vLight;
void main() {
  float k = vHit < .5 ? exp( -vQ.x * vQ.x * 3. ) * smoothstep( -1., -.7, vQ.y ) * smoothstep( 1., -.6, vQ.y ) : 0.;
  if ( vHit > .5 ) { float c = floor( vQ.x * 2.4 + .5 ), top = .75 - c * c * .22 + .22 * sin( c * 5.1 + 1. ); k = smoothstep( .42, .12, length( vec2( vQ.x * 2.4 - c, ( vQ.y - top + .25 ) * 2.6 ) ) ) * .5; }
  gl_FragColor = vec4( vec3( .55, .75, .8 ) * k * vLight, 1. );
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;
const GEM_V = `#include <common>
#include <fog_pars_vertex>
attribute float aUp; varying float vUp; varying vec3 vNor; void main() { vUp = aUp; vNor = normal; vec4 mvPosition = modelViewMatrix * vec4( position, 1. ); gl_Position = projectionMatrix * mvPosition;
#include <fog_vertex>
}`;
const GEM_F = `#include <common>
#include <fog_pars_fragment>
${CAVE_GLSL}
varying float vUp; varying vec3 vNor;
void main() {
  vec3 V = normalize( cameraPosition - vWpos ), N = normalize( vNor ); float nv = max( dot( N, V ), 0. ), m = texture2D( uNoise, vWpos.xy * .7 + vWpos.z ).g;
  vec3 col = mix( vec3( .16, .07, .30 ), vec3( .03, .34, .40 ), smoothstep( 0., .75, vUp ) ) * ( .35 + .75 * m ) + vec3( .20, .62, .66 ) * pow( max( 1. - nv, 0. ), 2.5 ) * .55; col *= .8 + .2 * sin( mod( E_TIME, 628.3 ) * .5 + vWpos.x );
  vec3 L = uLamp.xyz - vWpos, G = NICHE_P - vWpos; col += uLampC * pow( max( dot( N, normalize( normalize( L ) + V ) ), 0. ), 24. ) / ( 1. + dot( L, L ) * .3 ) * 1.4 + uNiche * pow( max( dot( N, normalize( normalize( G ) + V ) ), 0. ), 20. ) / ( 1. + dot( G, G ) * .12 ) * .5 + room( vWpos, reflect( -V, N ), 2.5 ) * ( .06 + .5 * pow( max( 1. - nv, 0. ), 4. ) );
  gl_FragColor = vec4( col, 1. );
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;
const LAMP_F = `#include <common>
#include <fog_pars_fragment>
uniform float uPower; varying vec3 vPos, vNor; varying float vUp;
void main() {
  vec3 V = normalize( cameraPosition - vWpos ), N = normalize( vNor ); float nv = abs( dot( N, V ) ), glass = step( .5, vUp ); vec2 q = vec2( length( cross( V, vPos - vec3( 0., .115, 0. ) ) ), vPos.y - .115 );
  float flame = exp( -dot( q, q ) * 520. ); vec3 metal = vec3( .30, .17, .07 ) * ( .10 + .9 * pow( max( 1. - nv, 0. ), 2. ) + .5 * max( N.y, 0. ) + uPower * .55 * ( .4 + .6 * abs( N.x ) ) );
  gl_FragColor = vec4( mix( metal, vec3( 1., .50, .14 ) * uPower * ( .9 + 1.4 * nv ) + vec3( 1., .86, .56 ) * uPower * flame * 5., glass ), 1. );
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;
const HALO_V = `#include <common>
#include <fog_pars_vertex>
varying vec3 vPos; void main() { vPos = position; vec4 mvPosition = modelViewMatrix * vec4( 0., 0., 0., 1. ); mvPosition.xyz += vec3( position.xy, .12 ); gl_Position = projectionMatrix * mvPosition; vWpos = ( modelMatrix * vec4( 0., 0., 0., 1. ) ).xyz; }`;
const HALO_F = `#include <common>
#include <fog_pars_fragment>
uniform float uPower; varying vec3 vPos;
void main() {
  float r = length( vPos.xy ) / .85, k = max( 1. - r, 0. ); gl_FragColor = vec4( vec3( 1., .52, .19 ) * uPower * ( .30 * k * k * k + .55 * exp( -r * r * 70. ) ), 1. );
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

/* ================= the light picture ================= */
// writes the calculated light into the corners of all rock parts, in the order of caveShape()
function readLight(list, done) {
  const im = new Image(); im.onload = () => {
    const c = document.createElement('canvas'), g = c.getContext('2d', { willReadFrequently: true }); c.width = im.width; c.height = im.height; g.drawImage(im, 0, 0); const d = g.getImageData(0, 0, im.width, im.height).data;
    const n = list.reduce((k, m) => k + m.geometry.attributes.position.count, 0); if (d[0] + d[1] * 256 + d[2] * 65536 !== n) { console.warn('cave: the light picture does not fit the shape any more, run bake/bake.sh'); return; }
    let o = 8; for (const m of list) { const L = m.geometry.attributes.aLit, O = m.geometry.attributes.aOcc; for (let i = 0; i < L.count; i++, o += 8) { L.setXYZW(i, d[o] / 255, d[o + 1] / 255, d[o + 2] / 255, d[o + 4] / 255); O.setXY(i, d[o + 5] / 255, d[o + 6] / 255); } L.needsUpdate = O.needsUpdate = true; } done();
  };
  im.src = 'assets/' + LIGHT_PICTURE;
}
// faint light of the crystals on the rock around them
function gemLight(s, a) { for (let i = 0; i < a.count; i++) { let k = 0; for (const [x, y, z, w] of GEMS) { const dx = x - s.p[i * 3], dy = y + .15 - s.p[i * 3 + 1], dz = z - s.p[i * 3 + 2], q = dx * dx + dy * dy + dz * dz; if (q < 4) k += w * Math.max(0, dx * s.n[i * 3] + dy * s.n[i * 3 + 1] + dz * s.n[i * 3 + 2]) / (q * q * 9 + .25); } a.setZ(i, Math.min(1, k)); } }
/* ================= small shapes ================= */
const shapeOf = (P, I, extra = {}) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); for (const [k, [a, n]] of Object.entries(extra)) g.setAttribute(k, new THREE.Float32BufferAttribute(a, n)); g.setIndex(I); return g; };
function gemShape() {                                                                   // groups of six-sided crystals, flat faces
  const r = seeded(9), P = [], N = [], U_ = [], I = [];
  for (const [x, y, z, s] of GEMS) for (let k = 0; k < 7; k++) {
    const a = r() * TAU, d = k ? (.06 + r() * .16) * s : 0, l = (k ? .14 + r() * .24 : .5) * s, w = l * (.13 + r() * .06), tilt = d * 1.9 / s, tx = Math.cos(a) * tilt, tz = Math.sin(a) * tilt, bx = x + Math.cos(a) * d, bz = z + Math.sin(a) * d, ro = r() * TAU, pt = (i, h, f) => { const q = ro + i * TAU / 6; return [bx + tx * h + Math.cos(q) * w * f, y - .06 + h, bz + tz * h + Math.sin(q) * w * f]; }, tip = [bx + tx * l, y - .06 + l, bz + tz * l];
    for (let i = 0; i < 6; i++) for (const [A, B, C, u] of [[pt(i, 0, 1), pt(i, l * .72, .9), pt(i + 1, 0, 1), [0, .7, 0]], [pt(i + 1, 0, 1), pt(i, l * .72, .9), pt(i + 1, l * .72, .9), [0, .7, .7]], [pt(i, l * .72, .9), tip, pt(i + 1, l * .72, .9), [.7, 1, .7]]]) { const n = new THREE.Vector3(B[0] - A[0], B[1] - A[1], B[2] - A[2]).cross(new THREE.Vector3(C[0] - A[0], C[1] - A[1], C[2] - A[2])).normalize(), b = P.length / 3; P.push(...A, ...B, ...C); for (const q of u) { N.push(n.x, n.y, n.z); U_.push(q); } I.push(b, b + 1, b + 2); }
  }
  return shapeOf(P, I, { normal: [N, 3], aUp: [U_, 1] });
}
function lanternShape() {                                                               // turned on a lathe: foot, glass, hood. Then four bars and a ring to hold it
  const P = [], I = [], G = [], w = 10, prof = [[0, -.01, 0], [.085, -.01, 0], [.092, .012, 0], [.075, .034, 0], [.058, .036, 1], [.07, .075, 1], [.07, .15, 1], [.055, .195, 1], [.094, .196, 0], [.088, .215, 0], [.045, .255, 0], [.024, .268, 0], [.02, .29, 0], [0, .292, 0]];
  prof.forEach(([r, y, g]) => { for (let k = 0; k < w; k++) { P.push(Math.cos(k / w * TAU) * r, y, Math.sin(k / w * TAU) * r); G.push(g); } }); I.push(...net(w, prof.length, true)); for (let t = 0; t < I.length; t += 3) [I[t + 1], I[t + 2]] = [I[t + 2], I[t + 1]];
  const rod = (A, B, r) => { const b = P.length / 3; for (const Q of [A, B]) for (let k = 0; k < 3; k++) { P.push(Q[0] + Math.cos(k * TAU / 3) * r, Q[1], Q[2] + Math.sin(k * TAU / 3) * r); G.push(0); } for (let k = 0; k < 3; k++) { const q = (k + 1) % 3; I.push(b + k, b + 3 + k, b + q, b + q, b + 3 + k, b + 3 + q); } };
  for (let k = 0; k < 4; k++) { const a = k * TAU / 4 + .4, c = Math.cos(a), s = Math.sin(a); rod([c * .082, .02, s * .082], [c * .084, .205, s * .084], .0055); }
  for (let k = 0; k < 9; k++) { const a = k / 9 * TAU, b = (k + 1) / 9 * TAU; rod([Math.sin(a) * .045, .332 - Math.cos(a) * .045, 0], [Math.sin(b) * .045, .332 - Math.cos(b) * .045, 0], .005); }
  const g = shapeOf(P, I, { aUp: [G, 1] }); g.computeVertexNormals(); return g;
}

/* ================= room for the camera ================= */
const roomy = (() => {                                                                  // distance to the next wall or column, on a grid of half a metre
  const X0 = -22, Z0 = -8, W = 82, H = 48, D = new Float32Array(W * H), c = new THREE.CatmullRomCurve3(PLAN.map(([x, z]) => new THREE.Vector3(x, 0, z)), true).getPoints(120), posts = [[-10.8, 1.2, 1], [-1.15, -4.85, .9], [7.2, -4.95, .9], [-13.4, 10.4, 1], [14.7, -1.6, 1], [5.4, 11.6, 1]]; let ready = false;
  const fill = () => { for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) { const x = X0 + i / 2, z = Z0 + j / 2; let m = 99; for (let k = 1; k < c.length; k++) { const a = c[k - 1], b = c[k], vx = b.x - a.x, vz = b.z - a.z, q = clamp(((x - a.x) * vx + (z - a.z) * vz) / (vx * vx + vz * vz), 0, 1); m = Math.min(m, Math.hypot(x - a.x - vx * q, z - a.z - vz * q)); } if (!inRoom(x, z)) m = -m; for (const [px, pz, r] of posts) m = Math.min(m, Math.hypot(x - px, z - pz) - r + .5); D[j * W + i] = m; } ready = true; };
  return (x, z) => { if (!ready) fill(); const u = clamp((x - X0) * 2, 0, W - 1.01), v = clamp((z - Z0) * 2, 0, H - 1.01), i = u | 0, j = v | 0, a = u - i, b = v - j, k = j * W + i; return (D[k] * (1 - a) + D[k + 1] * a) * (1 - b) + (D[k + W] * (1 - a) + D[k + W + 1] * a) * b; };
})();
const free = (x, y, z) => y < Math.min(6.4, ceilingAt(x, z) - .8) && roomy(x, z) > 1.05;

/* ================= building the scene ================= */
export function buildCaveScene({ renderer, cave, TX }) {
  const C = { stones: {}, lights: {} }, mats = [], add = (o, ...at) => { if (at.length) o.position.set(...at); cave.add(o); return o; };
  cave.background = new THREE.Color('#02070b'); cave.fog = new THREE.FogExp2(0x000000, .0001);   // the fog only switches the air of core.js on
  const tex = f => { const t = new THREE.TextureLoader().load('assets/' + f); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.flipY = false; t.anisotropy = 4; return t; };
  U.uRock.value = tex('gx_cave_rock.webp'); U.uNet.value = tex('gx_cave_net.webp'); U.uDoor.value = tex('gx_cave_door.webp'); U.uSlab.value = tex('gx_cave_slabs.webp');
  const shader = (vertexShader, fragmentShader, defines = {}, uniforms = {}, more = {}) => { const m = new THREE.ShaderMaterial({ fog: true, defines: { Q: GFX.level, ...defines }, uniforms: { ...envUniforms({}), ...U, ...uniforms }, vertexShader, fragmentShader, ...more }); mats.push(m); return m; };
  const light = (v, f, uniforms) => shader(v, f, { ENV_GLOW: '' }, uniforms, { transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide });
  GFX.on(l => { for (const m of mats) { m.defines.Q = l; m.needsUpdate = true; } });

  /* ---------- rock ---------- */
  const rockM = shader(ROCK_V, ROCK_F), matOf = { floor: () => shader(ROCK_V, ROCK_F, { FLOOR: '' }), door: () => shader(ROCK_V, ROCK_F, { DOOR: '' }), passage: () => shader(ROCK_V, ROCK_F, { PASSAGE: '' }) }, at = { door: DOOR }, parts = {}, glows = {};
  SIGNS.forEach((n, i) => { at[n] = stoneAt(i); glows[n] = { value: 0 }; matOf[n] = () => shader(ROCK_V, ROCK_F, { STONE: '' }, { uGlow: glows[n], uKind: { value: i } }); });
  for (const s of caveShape()) {
    const g = new THREE.BufferGeometry(), n = s.p.length / 3, bytes = (a, k) => new THREE.BufferAttribute(a, k, true), o = at[s.name] || [0, 0, 0]; g.setAttribute('position', new THREE.Float32BufferAttribute(s.p.map((v, i) => v - o[i % 3]), 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(s.n, 3)); g.setIndex(s.i);
    g.setAttribute('aMat', bytes(new Uint8Array(s.m.map(v => clamp(v, 0, 1) * 255)), 4)); g.setAttribute('aLit', bytes(new Uint8Array(n * 4).fill(40), 4)); g.setAttribute('aOcc', bytes(new Uint8Array(n * 4).fill(200), 4)); gemLight(s, g.attributes.aOcc);
    parts[s.name] = add(new THREE.Mesh(g, (matOf[s.name] || (() => rockM))()), ...o);
  }
  C.parts = parts; C.ledge = parts.floor; C.recess = parts.door; for (const n of SIGNS) C.stones[n] = parts[n];

  /* ---------- water and the world outside ---------- */
  const wg = new THREE.PlaneGeometry(56, 26, 70, 34).rotateX(-Math.PI / 2).translate(-9.5, 0, 4), wp = wg.attributes.position, shore = new Float32Array(wp.count); for (let i = 0; i < wp.count; i++) { const x = wp.getX(i), z = wp.getZ(i); shore[i] = clamp((x < -9.6 ? Math.max(z - 1.2, -9.6 - x) : z - edgeAt(x)) * .7, 0, 1); } wg.setAttribute('aShore', new THREE.BufferAttribute(shore, 1));
  C.water = add(new THREE.Mesh(wg, shader(WATER_V, WATER_F, {}, { uWave: { value: TX.waterN } }, { transparent: true })));
  const out = add(new THREE.Mesh(new THREE.PlaneGeometry(44, 18).rotateY(Math.PI / 2).translate(0, 5, 0), shader(PLAIN_V, OUT_F)), -31, 0, 6);

  /* ---------- light in the air ---------- */
  const strip = new THREE.PlaneGeometry(2, 1, 1, 8).translate(0, .5, 0), beam = add(new THREE.Mesh(strip, light(BEAM_V, BEAM_F))); beam.frustumCulled = false;
  C.portal = add(new THREE.Mesh(new THREE.PlaneGeometry(7, 8), shader(PLAIN_V, END_F)), 3, 4.6, -12.5);
  C.portalGlow = add(new THREE.Mesh(new THREE.PlaneGeometry(15, 11), light(PLAIN_V, RAYS_F)), 3, 3.9, -4.85);
  const r = seeded(3), n = LITE ? 120 : 200, seed = new Float32Array(n * 4).map(() => r()), kind = new Float32Array(n).map((_, i) => i < 16 ? 2 : i % 5 < 3 ? 0 : 1), mg = new THREE.BufferGeometry(); mg.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 3), 3)); mg.setAttribute('aSeed', new THREE.BufferAttribute(seed, 4)); mg.setAttribute('aKind', new THREE.BufferAttribute(kind, 1));
  const motes = add(new THREE.Points(mg, light(MOTE_V, MOTE_F))); motes.frustumCulled = false;

  /* ---------- drops from the ceiling ---------- */
  const DROPS = [[1.9, 2.2], [4.9, .5], [-1.5, -1.5], [6.3, 3.3], [3.9, .1], [-3.4, .8], [9.9, 1.1]].map(([x, z], i) => ({ x, z, h: ceilingAt(x, z) - 1.2, every: 3.1 + i * .83, off: i * 1.37 })); for (const d of DROPS) { d.T = Math.sqrt(2 * d.h / 9.8); d.bright = .35 + .5 * sstep(4, 0, Math.hypot(d.x - 3, d.z + 1)); }
  const dp = [], da = [], di = [];
  DROPS.forEach((_, i) => { for (const hit of [0, 1]) { const b = dp.length / 3; dp.push(-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0); for (let k = 0; k < 4; k++) da.push(0, hit, i); di.push(b, b + 1, b + 2, b, b + 2, b + 3); } });
  const drops = add(new THREE.Mesh(shapeOf(dp, di, { aAt: [da, 3] }), light(DROP_V, DROP_F))); drops.frustumCulled = false;

  /* ---------- crystals and the lantern ---------- */
  const gems = add(new THREE.Mesh(gemShape(), shader(GEM_V, GEM_F)));
  const power = { value: 0 }, lantern = add(new THREE.Mesh(lanternShape(), shader(PLAIN_V.replace('varying vec3 vPos, vNor;', 'attribute float aUp; varying float vUp; varying vec3 vPos, vNor;').replace('vPos = position;', 'vPos = position; vUp = aUp;'), LAMP_F, {}, { uPower: power }))), shine = new THREE.Mesh(new THREE.PlaneGeometry(1.7, 1.7), light(HALO_V, HALO_F, { uPower: power })); shine.position.y = .115; lantern.add(shine);

  // lights for people, dog, Keeper and boat. The rock does not use them, so there are only four and none throws a shadow
  const point = (name, color, x, y, z, reach, decay) => { const l = add(new THREE.PointLight(color, 0, reach, decay), x, y, z); C.lights[name] = l; return l; };
  const hand = point('lamp', '#ffb066', 0, 0, 0, 9, 1.4), wall = point('wall', '#ffb066', LAMP.x + .6, 2.6, LAMP.z + .9, 14, 1.2), portal = point('portal', '#ffc46a', 3, 4.2, -4.9, 26, 1.1), sea = point('sea', '#93bcc8', -30, 5, 7, 70, 1); sea.intensity = 46;
  add(new THREE.HemisphereLight('#6f9db0', '#4a3a2c', 1.55));

  // people first, then rock from near to far: what is hidden is not calculated. Water is the first of the see-through things
  ['moon', 'star', 'sun', 'wave', 'arch', 'floor', 'door', 'back', 'left', 'right', 'front', 'roof', 'roofLeft', 'passage'].forEach((n, i) => { parts[n].renderOrder = 1 + i; }); C.portal.renderOrder = out.renderOrder = 20; C.water.renderOrder = -1;

  /* ---------- the photo of the room for reflections ---------- */
  const half = renderer.extensions.has('EXT_color_buffer_float') || renderer.extensions.has('EXT_color_buffer_half_float');
  const cube = new THREE.WebGLCubeRenderTarget(GFX.level ? 256 : 128, { type: half ? THREE.HalfFloatType : THREE.UnsignedByteType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }), eye = new THREE.CubeCamera(.1, 60, cube), dark = new THREE.WebGLCubeRenderTarget(1); eye.position.copy(PROBE); eye.layers.set(5); let shooting = false;
  for (const m of [...Object.values(parts), C.water, C.portal, out, gems]) m.layers.enable(5); U.uProbe.value = dark.texture;
  eye.coordinateSystem = renderer.coordinateSystem; eye.updateCoordinateSystem(); eye.updateMatrixWorld(true);
  const saved = new THREE.Color(), high = new Float32Array(6);
  // sides from .. to of the photo, without figures and lantern. All six only while loading, later one per picture, so nothing stutters
  function photo(from, to) {
    const shadows = renderer.shadowMap.needsUpdate, target = renderer.getRenderTarget(), B = U.uBody.value; shooting = true; for (let i = 0; i < 6; i++) { high[i] = B[i].y; B[i].y -= 60; } saved.copy(U.uLampC.value); U.uLampC.value.setRGB(0, 0, 0); U.uProbe.value = dark.texture; U.uProbeOn.value = 0; renderer.shadowMap.needsUpdate = false;
    for (let f = from; f <= to; f++) { cube.texture.generateMipmaps = f === 5; renderer.setRenderTarget(cube, f); renderer.render(cave, eye.children[f]); }
    renderer.setRenderTarget(target); renderer.shadowMap.needsUpdate = shadows; for (let i = 0; i < 6; i++) B[i].y = high[i]; U.uLampC.value.copy(saved); U.uProbe.value = cube.texture; U.uProbeOn.value = 1; shooting = false;
  }
  let stale = true; readLight(Object.values(parts), () => { stale = true; });

  /* ---------- every picture ---------- */
  let cam = null; cave.onBeforeRender = (_, __, c) => { if (!shooting) cam = c; };
  // the camera slides towards the person when rock would be in the way. The direction of the view stays the same
  function keepInside(p) {
    const hx = p.x, hy = p.y + 1.45, hz = p.z, c = cam.position, dx = c.x - hx, dy = c.y - hy, dz = c.z - hz, l = Math.hypot(dx, dy, dz); if (free(c.x, c.y, c.z) || l < 1.3 || l > 20) return;
    let a = Math.min(1, 1.3 / l), b = 1; for (let k = 1; k <= 10; k++) { const q = a + (1 - a) * k / 10; if (!free(hx + dx * q, hy + dy * q, hz + dz * q)) { b = q; break; } a = q; } for (let k = 0; k < 5; k++) { const q = (a + b) / 2; if (free(hx + dx * q, hy + dy * q, hz + dz * q)) a = q; else b = q; } c.set(hx + dx * a, hy + dy * a, hz + dz * a);
  }
  const warm = new THREE.Color('#ffb066'), cool = new THREE.Color('#bfe0ea');
  let hero = null, palm = null, tick = 0; const grip = new THREE.Vector3(), size = new THREE.Vector2(), put = (u, r, g, b, k) => u.value.setRGB(r * k, g * k, b * k);
  function findHand(at) { hero = cave.children.find(o => o.position === at) || null; palm = null; if (hero) hero.traverse(o => { if (o.name === 'hand_l') palm = o; }); }
  let last = 0, lit = -1, open = -1, shot = -1, side = 6; const press = [0, 0, 0, 0], knocked = {}, ease = k => k * k * (3 - 2 * k);
  C.knock = s => { knocked[s] = last + .45; };                                          // for a stone that was wrong: goes in, glows and comes back
  // st: { lantern, lit, open, seq: names of the pressed stones, at: Vector3 of the person }
  C.update = (_, tt, st) => {
    const dt = clamp(tt - last, 0, .1); last = tt; const to = (v, w, s) => v < 0 ? w : v < w ? Math.min(w, v + dt / s) : Math.max(w, v - dt / s); lit = to(lit, st.lit ? 1 : 0, .9); open = to(open, st.open ? 1 : 0, 1.9);
    const flick = CALM.matches ? .95 : .94 + .04 * Math.sin(tt * 9.1) * Math.sin(tt * 5.3) + .02 * Math.sin(tt * 17.3), have = st.lantern || st.lit, held = have && lit < .5 ? 1 - lit * 2 : 0, stood = clamp(lit * 2 - 1, 0, 1), down = ease(open), g = ease(clamp(open * 1.25 - .1, 0, 1));
    put(U.uSea, .13, .84, 1, 1.4); put(U.uBeam, .60, .88, 1.05, 1.0 - .45 * g); put(U.uNiche, 1, .55, .22, 2.3 * stood * flick * (1 - .6 * g)); put(U.uGold, 1, .64, .22, (GFX.level ? 3.4 : 2.6) * g); put(U.uAmb, .05, .17, .25, .30); put(U.uLampC, 1, .55, .22, 1.9 * held * flick);
    // lantern: in the left hand, later on the post beside the niche
    if (!hero || hero.position !== st.at || !palm || tick % 90 === 0) findHand(st.at); if (palm) palm.getWorldPosition(grip); else grip.set(st.at.x - .35, st.at.y + .8, st.at.z);
    const ox = grip.x - st.at.x, oz = grip.z - st.at.z, ol = Math.hypot(ox, oz) || 1; lantern.visible = have; power.value = (held + stood) * flick; if (held > 0) { lantern.position.set(grip.x + ox / ol * .06, grip.y - .37, grip.z + oz / ol * .06); lantern.rotation.set(Math.sin(tt * 2.1) * .05, .4, Math.sin(tt * 1.7) * .05); } else { lantern.position.set(LAMP.x, LAMP.y - .19, LAMP.z); lantern.rotation.set(0, .4, 0); lantern.scale.setScalar(1.25); } if (held > 0) lantern.scale.setScalar(1);
    U.uLamp.value.set(lantern.position.x + (held > 0 ? ox / ol * .1 : 0), lantern.position.y + .13, lantern.position.z + (held > 0 ? oz / ol * .1 : 0), 9.5);
    // shadows of person, dog and Keeper
    const B = U.uBody.value, o = ENV.occ; B[0].set(st.at.x, st.at.y + .16, st.at.z, .19); B[1].set(st.at.x, st.at.y + 1.55, st.at.z, 0); B[2].set((o[28] + o[32]) / 2, (o[29] + o[33]) / 2 + .36, (o[30] + o[34]) / 2, .13); B[3].set((o[36] + o[40]) / 2, (o[37] + o[41]) / 2 + .34, (o[38] + o[42]) / 2, 0); B[4].set(1.6, open > .5 ? .7 : -30, -7, .5); B[5].set(3.6, .7, -1.9, 0);
    // drops
    for (let i = 0; i < DROPS.length; i++) { const d = DROPS[i], k = (tt + d.off) % d.every; U.uDrop.value[i].set(d.x, d.z, k < d.T ? -(d.h - 4.9 * k * k) - .001 : k - d.T + .001, d.bright + lit * .3); }
    // stones go in and glow, then everything sinks with the slab
    for (let i = 0; i < 4; i++) { const s = SIGNS[i]; press[i] = to(press[i], st.seq.includes(s) || st.open || tt < knocked[s] ? 1 : 0, .3); const m = C.stones[s], k = ease(press[i]); m.visible = open < .98; m.position.y = 3.2 - 6.75 * down; m.position.z = -5.45 - .055 * k; glows[s].value = k * (.92 + .08 * Math.sin(tt * 2.2 + i)); }
    U.uSign.value.set(ease(press[0]), ease(press[1]), ease(press[2]), ease(press[3])); C.recess.visible = open < .98; C.recess.position.y = DOOR[1] - 6.75 * down + (open > 0 && open < 1 && !CALM.matches ? .012 * Math.sin(tt * 46) : 0); C.portal.visible = C.portalGlow.visible = parts.passage.visible = open > 0;
    // lights for the figures
    hand.position.set(U.uLamp.value.x + ox / ol * .35, U.uLamp.value.y + .45, U.uLamp.value.z + oz / ol * .35 + .3); hand.intensity = 2.4 * held * flick; wall.color.copy(stood > 0 ? warm : cool); wall.position.set(stood > 0 ? LAMP.x + .6 : 2.6, 2.6, stood > 0 ? LAMP.z + .9 : -2.2); wall.intensity = stood > 0 ? 7 * stood * flick : 2.2 * (1 - lit); portal.intensity = 16 * g;
    U.uDust.value = open <= 0 ? 0 : open < 1 ? open * .62 : Math.min(1, U.uDust.value + dt * .3); U.uPix.value = renderer.getDrawingBufferSize(size).y * .5; tick++;
    const now = lit + open * 3; if (stale) { stale = false; shot = now; side = 6; photo(0, 5); } else if (side < 6) { photo(side, side); side++; } else if (Math.abs(now - shot) > .9 || (now !== shot && (lit === 0 || lit === 1) && (open === 0 || open === 1))) { shot = now; side = 0; }
    if (cam && !TEST.cam) keepInside(st.at);
  };
  { const tiny = new THREE.WebGLRenderTarget(1, 1), before = renderer.getRenderTarget(), c = new THREE.PerspectiveCamera(); c.position.set(3, 3, 6); for (const t of GFX.level ? [tiny] : [tiny, null]) { renderer.setRenderTarget(t); renderer.compile(cave, c); } renderer.setRenderTarget(before); tiny.dispose(); }   // the shaders are made ready while the game loads, not when the cave is entered
  return C;
}
