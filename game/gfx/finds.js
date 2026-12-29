// The things of the quests: herbs, cairns, lime kiln, beacon, nest, shells, chest in the cove, race flag and rings.
// Built with the tools of props.js: one picture with all skins, soft edges, shade in the corners. Where they stand is in terrain.js, what they do in quests.js.
import * as THREE from '../lib/three.js';
import { ENV, GFX, GROUND, addTile, envUniforms, every } from './core.js';
import { H, QPOS, lerp, noise2, shorePoint, sstep } from './terrain.js';
import { solid } from './solid.js';
import { makeCove } from './cove.js';
import { BARK, Batch, CLAY, CLOTH, CORE, CUT, DRY, FINE, IRON, LIME, R, SANDS, SHADE, STRAW, V3, WOOD, bottle, bush, jit, lashing, limb, masonry, pick, piece, rope, shade, skinned, sow, tone, touch } from './props.js';

const { sin, cos, abs, min, max, floor, round, PI, sqrt, exp } = Math, TAU = PI * 2, clamp = (x, a = 0, b = 1) => x < a ? a : x > b ? b : x;
export const cloud = (x, y) => .5 + .5 * noise2(x, y), mix = (p, q, k) => p.map((c, i) => lerp(c, q[i], clamp(k)));
export const M = { solid: skinned(), thin: skinned('thin'), glass: skinned('glass') };
export const PLAIN = { skin: 'plain', tint: '#ffffff', rough: .8, su: 1, sv: 1, vary: 0 };

// the ground around a thing in its own directions: height over the point where the thing stands
export const lie = ([X, Z], turn = 0, dy = 0) => { const c = cos(turn), s = sin(turn), h = H(X, Z) + dy; return (x, z) => H(X + x * c + z * s, Z - x * s + z * c) - h; };
// The outer group is switched by quests.js, this inner one by the distance to the camera (addTile wants a shape in the world, so it gets one for a moment)
// height of the ground as it is drawn. Its cells are coarse, so whatever leans on a slope follows the picture and not H. A small table, because looking takes time
function drawn(X, Z, x0, x1, z0, z1, s = .2) {
  const ray = new THREE.Raycaster(), from = V3(0, 0, 0), down = V3(0, -1, 0), nx = Math.ceil((x1 - x0) / s), nz = Math.ceil((z1 - z0) / s), T = [];
  for (let j = 0; j <= nz; j++) for (let i = 0; i <= nx; i++) { ray.set(from.set(X + x0 + i * s, 99, Z + z0 + j * s), down); const h = ray.intersectObjects(GROUND, false)[0]; T.push(h ? h.point.y : H(from.x, from.z)); }
  return (x, z) => { const a = min(nx - .001, max(0, (x - x0) / s)), c = min(nz - .001, max(0, (z - z0) / s)), i = Math.floor(a), j = Math.floor(c), k = j * (nx + 1) + i; return lerp(lerp(T[k], T[k + 1], a - i), lerp(T[k + nx + 1], T[k + nx + 2], a - i), c - j); };
}
export function tile(root, [x, z], r, far) { const g = new THREE.Group(); g.geometry = { boundingSphere: { center: { x, z }, radius: r } }; addTile(root, g, far); delete g.geometry; return g; }
// a flat stone with an uneven outline
const slab = (b, x, y, z, r, h, o = {}) => b.at(x, y, z, R() * 6, jit(o.tilt ?? .04), jit(o.tilt ?? .04)).lathe([[r * .84, 0, .6], [r, h * .25, .85], [r * .98, h * .74], [r * .88, h], [0, h * 1.03]], o.k || 7, { wob: .15 }).back();
// a mound that lies on the ground. Its rim dives below the ground, so it needs no edge. f(x, z, k) gives a tone, k: 0 middle, 1 rim
function mound(b, land, X, Z, rx, rz, h, f, o = {}) {
  const wild = R() * 9; b.sheet(o.k || 16, o.n || 5, (u, v) => { const a = u * TAU, q = 1 + .22 * sin(a * 2 + wild) + .1 * sin(a * 5 + wild * 2), x = X + cos(a) * rx * v * q, z = Z + sin(a) * rz * v * q;
    return [x, land(x, z) + h * (1 - v * v) * (.8 + .4 * cloud(x * 3 + wild, z * 3)) + .015 - .06 * v ** 4, z, 1, f(x, z, v)]; }, { tu: 2, tv: 1, off: 0 });
}
// a boulder: a ball from which planes have been split off, in the layers of the rock around it
export function boulder(b, x, y, z, sx, sy, sz, o = {}) {
  const n = o.n || 7, turn = R() * 6, c = cos(turn), s = sin(turn), off = R() * 40, cuts = Array.from({ length: o.cuts || 11 }, (_, i, L = o.cuts || 11) => { const h = 1 - 2 * (i + .5) / L + jit(.14), r = sqrt(max(0, 1 - h * h)), a = i * 2.4 + jit(.5); return [cos(a) * r, h, sin(a) * r, .56 + R() * .28]; });
  const tones = (o.tones || ['#9d7b58', '#7f6248', '#b89c7a']).map(tone);
  for (const [U, V] of [[[0, 0, -1], [0, 1, 0]], [[0, 0, 1], [0, 1, 0]], [[1, 0, 0], [0, 1, 0]], [[-1, 0, 0], [0, 1, 0]], [[1, 0, 0], [0, 0, -1]]]) { const N = [U[1] * V[2] - U[2] * V[1], U[2] * V[0] - U[0] * V[2], U[0] * V[1] - U[1] * V[0]];
    b.sheet(n, n, (u, v) => { const p = Math.tan((u - .5) * PI / 2), q = Math.tan((v - .5) * PI / 2); let P = N.map((e, i) => e + U[i] * p + V[i] * q); const L = Math.hypot(...P); P = P.map(e => e / L); for (const [a, h, d, k] of cuts) { const m = P[0] * a + P[1] * h + P[2] * d - k; if (m > 0) P = [P[0] - a * m, P[1] - h * m, P[2] - d * m]; }
      const w = P[1] * sy, layer = cloud(w * 2.3 + off, (P[0] + P[2]) * .5 + off), g = 1 + .10 * (cloud(P[0] * 5 + off, P[1] * 5 + P[2] * 4) - .5); return [x + (P[0] * c + P[2] * s) * sx * g, y + w * g, z + (P[2] * c - P[0] * s) * sz * g, 1, mix(mix(tones[0], tones[1], sstep(.4, .62, layer)), tones[2], sstep(.35, .7, P[1]) * .7)]; }, { tu: sx * 1.1, tv: sy * 1.1 }); }
}
// A line cut into a face that looks to +z. The slopes of the cut are painted on with the light they would have: exact at every distance and only a few triangles
function carve(b, line, w, z, o = {}) {
  const n = line.length, rows = [], closed = o.closed;
  for (let i = 0; i < n; i++) {
    const p = line[i], a = line[closed ? (i + n - 1) % n : max(0, i - 1)], c = line[closed ? (i + 1) % n : min(n - 1, i + 1)], dx = c[0] - a[0], dy = c[1] - a[1], L = Math.hypot(dx, dy) || 1, sx = -dy / L, sy = dx / L, k = w / 2 * (!closed && (i === 0 || i === n - 1) ? .45 : 1);
    rows.push([[1.15, -1.05, 1.1], [.7, -.9, .58], [0, 0, .40], [-.7, .9, .58], [-1.15, 1.05, 1.1]].map(([e, t, l]) => b.v(p[0] + sx * k * e, p[1] + sy * k * e, z, sx * t * (abs(e) > .9 ? -.35 : 1), sy * t * (abs(e) > .9 ? -.35 : 1), .75, p[0] * 2 + e * .02, p[1] * 2, l * (o.l || 1))));
  }
  for (let i = 0; i < (closed ? n : n - 1); i++) { const p = rows[i], q = rows[(i + 1) % n]; for (let k = 0; k < 4; k++) b.q(p[k], p[k + 1], q[k + 1], q[k]); }
}
const bend = (a, m, c, n = 7) => Array.from({ length: n }, (_, i) => { const t = i / (n - 1), u = 1 - t; return [u * u * a[0] + 2 * u * t * m[0] + t * t * c[0], u * u * a[1] + 2 * u * t * m[1] + t * t * c[1]]; });
// the signs of the masons on a field of 256 x 256: anchor, fish, star. [points, closed]
const SIGNS = [
  [[Array.from({ length: 10 }, (_, i) => [118 + cos(i / 10 * TAU) * 17, 52 + sin(i / 10 * TAU) * 17]), 1], [[[118, 72], [118, 140], [118, 206]]], [[[80, 100], [118, 98], [156, 100]]], [[...bend([56, 146], [62, 204], [118, 208]), ...bend([118, 208], [174, 204], [180, 146]).slice(1)]], [[[42, 164], [56, 144], [76, 158]]], [[[160, 158], [180, 144], [194, 164]]]],
  [[[...bend([38, 128], [98, 58], [164, 130], 9), [206, 162]]], [[...bend([38, 128], [98, 198], [164, 126], 9), [206, 94]]], [[[206, 94], [192, 128], [206, 162]]], [Array.from({ length: 6 }, (_, i) => [78 + cos(i / 6 * TAU) * 6, 118 + sin(i / 6 * TAU) * 6]), 1], [[[104, 100], [112, 128], [104, 156]]]],
  [[Array.from({ length: 10 }, (_, k) => { const a = -PI / 2 + k * PI / 5, r = k % 2 ? 33 : 84; return [118 + cos(a) * r, 128 + sin(a) * r]; }), 1]]
];
function sign(b, i, X, Y, size, z, w) { const at = ([x, y]) => [X + (x - 128) / 256 * size, Y + (128 - y) / 256 * size]; for (const [line, closed] of SIGNS[i]) carve(b, line.map(at), w, z, { closed }); return at; }

/* ================= the lime kiln ================= */
// A round tower of dry stones with a gate for the fire, open above. One side has fallen in. Black charcoal inside, white lime in front
function makeKiln() {
  sow(211); const turn = PI - .5, root = new THREE.Group(), g = tile(root, QPOS.kiln, 4, 170), b = new Batch(16000), t = new Batch(700), land = lie(QPOS.kiln, turn, -.1);
  const RB = 2.34, IN = 1.66, END = PI * RB, MW = .56, MO = .85, MH = .8, GATE = MW / RB, SOOT = tone('#1d1713'), LOAM = tone('#8d775a'), WHITE = tone('#f3ecde'), CREAM = tone('#d9cab0');
  const put = (x, y, d) => { const a = x / RB, r = RB - .07 * y + .045 * sin(a * 4 + y * 1.3) + d; return [sin(a) * r, y, cos(a) * r]; };
  const rim = x => { const a = x / RB; return 2.16 + .3 * cloud(x * .7 + 3, 4.2) - 1.2 * exp(-(((a + 1.75) / .34) ** 2)) - .45 * exp(-(((a - 2.2) / .5) ** 2)); }, arch = (x, r) => MH + sqrt(max(0, r * r - x * x));
  const holes = (y0, y1) => { const m = (y0 + y1) / 2, L = [], up = y0 + (y1 - y0) * .55, w = y0 < MH ? MO : up < MH + MO ? sqrt(MO * MO - max(0, up - MH) ** 2) - .03 : 0; let from = null;
    for (let x = -END; x < END + .01; x += .15) { const low = rim(x) < m; if (low && from === null) from = x; if (!low && from !== null) { L.push([from, x]); from = null; } } if (from !== null) L.push([from, END]); if (w > .1) L.push([-w, w]); return L; };
  // what is seen between the stones
  b.use(LIME, { tint: '#5a4835', l: .5, vary: 0 }); for (const s of [-1, 1]) b.sheet(16, 1, (u, v) => { const x = s > 0 ? lerp(MO - .12, END, u) : lerp(-END, .12 - MO, u); return put(x, v ? rim(x) - .1 : -.25, -.04); });
  b.sheet(8, 1, (u, v) => { const x = lerp(-MO, MO, u); return put(x, v ? rim(x) - .1 : arch(x, .7), -.04); });
  masonry(b, put, -END, END, -.16, 2.5, { hh: [.14, .28], ww: [.2, .58], d: .09, gap: .007, j: .034, edge: .75, tints: DRY, pen: { ...LIME, vary: .2 }, holes,
    stain: (x, y) => (.76 + .24 * sstep(0, .8, y) + (cloud(x * .8 + 7, y * .8) - .5) * .4) * (1 - .55 * exp(-((x / .6) ** 2)) * sstep(1.2, 1.7, y)) });
  // the gate: wedge stones and its two posts, then the passage through the thick wall
  const pol = (r, a) => [cos(a) * r, MH + sin(a) * r]; for (let i = 0; i < 9; i++) { const p = i / 9 * PI + .012, q = (i + 1) / 9 * PI - .012; b.use(LIME, { tint: pick(DRY), vary: .16 }).face(put, [pol(MW, p), pol(MO + jit(.03), p), pol(MO + jit(.03), q), pol(MW, q)], .12, { l: .66 + R() * .12 }); }
  for (const s of [-1, 1]) for (let i = 0, y = -.16; i < 3; i++, y += .32) { const [p, q] = s > 0 ? [MW, MO] : [-MO, -MW]; b.use(LIME, { tint: pick(DRY), vary: .16 }).face(put, [[p, y + .008], [q, y + .008], [q, y + .312], [p, y + .312]], .11, { l: .8 }); }
  const prof = u => { const k = u * 16; return k <= 4 ? [MW, lerp(-.16, MH, k / 4)] : k >= 12 ? [-MW, lerp(MH, -.16, (k - 12) / 4)] : pol(MW, (k - 4) / 8 * PI); };
  b.use(LIME, PLAIN, { skin: 'stone', rough: 1 }).sheet(16, 3, (u, v) => { const [x, y] = prof(u); return [...put(x, y, .07 - .75 * v), 1 - .3 * v, mix(LOAM, SOOT, sstep(-.15, .55, v + .5 * cloud(u * 9, v * 5) - .3))]; }, { tu: 4, tv: 1 });
  // inside: burnt black below, glazed white by the lime above
  const inner = (a, y) => [sin(a) * IN, y, cos(a) * IN, .9, mix(SOOT, mix(LOAM, WHITE, cloud(a * 5, y * 2)), sstep(.35, 1.7, y + cloud(a * 4 + 5, y * 3) * .8 - .3))];
  b.sheet(30, 5, (u, v) => { const a = lerp(GATE, TAU - GATE, u); return inner(a, lerp(-.1, rim((a > PI ? a - TAU : a) * RB) - .06, v)); }, { flip: true, tu: 7, tv: 1.6 });
  b.sheet(4, 2, (u, v) => { const a = lerp(-GATE, GATE, u), x = a * RB; return inner(a, lerp(arch(x, MW), rim(x) - .06, v)); }, { flip: true, tu: 1, tv: 1 });
  b.sheet(48, 2, (u, v) => { const a = (u - .5) * TAU, x = a * RB, y = rim(x) - .07 + .05 * (v === .5), r = v ? v < 1 ? (IN + RB) / 2 : RB - .07 * y + .02 : IN; return [sin(a) * r, y, cos(a) * r, .85, LOAM]; }, { flip: true, tu: 9, tv: .6 });
  mound(b, () => 0, 0, 0, IN + .1, IN + .1, .3, (x, z, k) => mix(SOOT, tone('#7d756a'), sstep(.55, .85, cloud(x * 2.3, z * 2.3 + 4)) * (1 - k * .6)), { k: 20, n: 6 });
  // loose stones: along the broken rim, and what has rolled down
  for (let i = 0; i < 44; i++) { const a = (i + jit(.4)) / 44 * TAU - PI, x = a * RB, s = .08 + .12 * R(), r = lerp(IN + .12, RB - .2, R()); b.use(LIME, { tint: pick(DRY), vary: .2 }).rock(sin(a) * r, rim(x) + s * .25, cos(a) * r, s * 1.35, s * .8, s); }
  for (let i = 0; i < 18; i++) { const a = -1.85 + jit(.5), r = 2.5 + R() ** 1.4 * 1.5, s = .08 + .16 * R(), x = sin(a) * r, z = cos(a) * r; b.use(LIME, { tint: pick(DRY), vary: .2 }).rock(x, land(x, z) + s * .3, z, s * 1.4, s * .8, s); }
  // charcoal raked out of the gate, burnt lime, firewood, a shovel
  b.use(PLAIN, { rough: 1, skin: 'stone', su: .6, sv: .6 }); mound(b, land, 0, 2.5, .56, .78, .055, (x, z, k) => mix(mix(SOOT, tone('#443a31'), cloud(x * 5, z * 5)), tone('#7d654a'), sstep(.35, .95, k + .3 * cloud(x * 7, z * 7) - .15)), { k: 24, n: 7 });
  b.use(PLAIN, { rough: 1, skin: 'stone', su: .5, sv: .5 }); mound(b, land, -1.72, 2.5, .62, .5, .4, (x, z, k) => mix(WHITE, CREAM, .75 * cloud(x * 6, z * 6) + .35 * k), { k: 18, n: 6 });
  for (let i = 0; i < 11; i++) { const a = R() * TAU, r = .25 + R() * .6, x = -1.72 + cos(a) * r, z = 2.5 + sin(a) * r * .8, s = .035 + R() * .07; b.use(LIME, { tint: pick(['#f4eee2', '#e9dfcb', '#fbf7ee']), rough: .95 }).rock(x, land(x, z) + .36 * max(0, 1 - (r / .62) ** 2) + s * .3, z, s * 1.2, s, s, { n: 1 }); }
  for (let r = 0, y = .07; r < 3; r++, y += .12) for (let i = 0; i < 6 - r; i++) { const a = -1.0 - (i + r * .5) * .058, q = .055 + R() * .018, m = [sin(a) * 2.62, cos(a) * 2.62], e = .32 + R() * .07; b.use(BARK, { tint: pick(['#a48a6c', '#8f7355', '#b59d7e']) }).tube([[m[0] - sin(a) * e, y + land(...m), m[1] - cos(a) * e + .1], [m[0] + sin(a) * e, y + land(...m) + jit(.015), m[1] + cos(a) * e + .1]], q, { k: 6, cap: 1.75 }); }
  b.use(WOOD, { tint: '#a88a63' }).tube([[-1.16, .02 + land(-1.16, 2.9), 2.92], [-1.05, .72, 2.62], [-1.0, 1.3, 2.34]], .02, { k: 6, wrap: 1, cap: 1.3 }); b.use(IRON).board([-1.18, .22 + land(-1.2, 2.9), 2.99], [-1.15, -.05 + land(-1.2, 2.9), 2.89], .2, .014, { up: [.2, .3, 1], to: 1.1, e: .004 });
  b.part = FINE; for (let i = 0; i < 52; i++) { const z = 1.2 + R() * 2.1, x = jit(.32 + .16 * max(0, z - 1.9)), s = .018 + R() * .045; b.use({ skin: 'plain', tint: pick(['#1c1917', '#262019', '#141211', '#39312a']), rough: .5, su: 3, sv: 3 }).rock(x, land(x, z) + .03 + s * .4, z, s * 1.5, s, s, { n: 1 }); } b.part = CORE;
  for (const [a, r, y] of [[.7, 2.0, 0], [1.6, 2.05, 0], [-2.3, 2.0, 0], [2.9, 2.0, 0], [.95, 2.62, 1], [-1.9, 2.75, 1], [-.38, 2.7, 1], [2.1, 2.7, 1]]) bush(t, sin(a) * r, y ? land(sin(a) * r, cos(a) * r) : rim(a * RB), cos(a) * r, .15, .3, 8, { tints: ['#d6c67c', '#bfae62', '#aab46a'], skin: 'sprig', size: .8, long: 1.7, sway: .3 });
  b.part = SHADE; b.use(LIME).lathe([[RB, -.3], [RB - .1, 2.0], [0, 2.0]], 14); b.part = CORE;
  shade([b, t], { cell: .15, ground: land, soft: [t], lift: .5, low: .2 }); piece(b, M.solid, g, { near: 26, far: 75 }); piece(t, M.thin, g, { shadow: false }).raycast = () => {};
  solid({ x: QPOS.kiln[0], z: QPOS.kiln[1], r: 2.42, y: H(...QPOS.kiln) + 2.2 }); return root;
}

/* ================= the beacon ================= */
// A low round platform with a ring of blackened stones. wood: the stack, shown once it is built. The fire itself is in fire.js
function makeBeacon() {
  sow(223); const root = new THREE.Group(), g = tile(root, QPOS.beacon, 2, 190), wood = new THREE.Group(), b = new Batch(6000), w = new Batch(4000), t = new Batch(300), land = lie(QPOS.beacon, 0, -.05), RB = 1.1, TOP = .3, SOOT = tone('#171210'), ASH = tone('#a39b8e');
  const put = (x, y, d) => { const a = x / RB, r = RB - .1 * y + d; return [sin(a) * r, y, cos(a) * r]; }, flat = (x, y, d) => [x, TOP + d, -y];
  b.use(LIME, { tint: '#54432f', l: .5, vary: 0 }).lathe([[RB - .05, -.3], [RB - .08, TOP - .02], [0, TOP - .02]], 24);
  masonry(b, put, -PI * RB, PI * RB, -.18, TOP, { hh: [.15, .22], ww: [.24, .5], d: .07, gap: .008, j: .012, tints: DRY, pen: { ...LIME, vary: .18 }, stain: (x, y) => .8 + .2 * sstep(-.1, .2, y) + (cloud(x * 2, 3) - .5) * .3 });
  const sector = (n, r0, r1, tints, l, a0) => { for (let i = 0; i < n; i++) { const p = a0 + i / n * TAU + .02, q = a0 + (i + 1) / n * TAU - .02, P = (r, a) => [cos(a) * r, sin(a) * r]; b.use(LIME, { tint: pick(tints), vary: .16 }).face(flat, [P(r0, p), P(r1 + jit(.03), p), P(r1 + jit(.03), q), P(r0, q)], .035, { l, flat: true, edge: .45 }); } };
  sector(12, .72, 1.12, DRY, .9, 0); sector(7, .3, .71, ['#5b4d40', '#6d5c4b', '#4a3e34'], .6, .3);
  b.use(PLAIN, { skin: 'stone', rough: 1 }); mound(b, () => TOP, 0, 0, .66, .66, .07, (x, z, k) => mix(ASH, SOOT, sstep(.2, .9, k * .8 + .7 * cloud(x * 5, z * 5) - .25)), { k: 18, n: 6 });
  // the ring: natural stones, black where the fire has licked them for centuries. One has fallen over the edge
  for (let i = 0; i < 11; i++) { const a = (i + jit(.14)) / 11 * TAU, s = .19 + R() * .04, r = .85 + jit(.025), h = .12 + .09 * R(), from = b.n; b.use(LIME, { tint: pick(['#b9a288', '#a68f76', '#c4b096', '#93806c']), vary: .16 }).rock(cos(a) * r, TOP + h * .72, sin(a) * r, .135 + R() * .03, h, s * 1.12, { ry: -a, n: 3, dent: .34 });
    for (let k = from; k < b.n; k++) { const x = b.p[k * 3], y = b.p[k * 3 + 1] - TOP, z = b.p[k * 3 + 2], q = Math.hypot(x, z), soot = clamp(sstep(.92, .72, q + .10 * cloud(x * 9, z * 9 + y * 6)) + .75 * sstep(.10, .26, y) * sstep(1.0, .8, q)); for (let e = 0; e < 3; e++) b.c[k * 12 + e] *= 1 - .74 * soot; } }
  b.use(LIME, { tint: '#6d5c49' }).rock(1.34, land(1.34, .5) + .09, .5, .2, .13, .15);
  for (let i = 0; i < 9; i++) { const a = R() * TAU, r = 1.2 + R() * .5, s = .04 + R() * .06, x = cos(a) * r, z = sin(a) * r; b.use(LIME, { tint: pick(DRY) }).rock(x, land(x, z) + s * .3, z, s * 1.4, s * .8, s, { n: 1 }); }
  for (let i = 0; i < 7; i++) { const a = i * 2.4, r = .1 + R() * .2, l = .2 + R() * .2; b.use(BARK, { tint: '#2a221d', rough: .7 }).tube([[cos(a) * r, TOP + .07, sin(a) * r], [cos(a) * (r + l), TOP + .1 + jit(.02), sin(a + .3) * (r + l)]], q => .034 - .012 * q, { k: 5, cap: .8 }); }
  b.part = FINE; for (let i = 0; i < 30; i++) { const a = R() * TAU, r = sqrt(R()) * .66, s = .018 + R() * .03; b.use({ skin: 'plain', tint: pick(['#1c1917', '#2a231d', '#141211']), rough: .5, su: 3, sv: 3 }).rock(cos(a) * r, TOP + .055, sin(a) * r, s * 1.4, s, s, { n: 1 }); } b.part = CORE;
  b.part = SHADE; b.lathe([[RB, -.3], [RB, TOP + .1], [0, TOP + .1]], 12); b.part = CORE;
  // branches of juniper, crossed below and leaning together above
  const PALE = tone('#e6d6bd'), DUSK = tone('#7c6852'), arm = (p, r0, r1, o = {}) => { w.use(BARK, { tint: '#ffffff', rough: .85, vary: .14 }); limb(w, p, r0, r1, { k: 6, n: 7, light: PALE, dark: DUSK, ...o }); };
  for (let i = 0; i < 6; i++) { const y = TOP + .12 + (i >> 1) * .11, a = (i >> 1) * 1.1, s = i & 1 ? .16 : -.16, c = cos(a), d = sin(a), q = p => [p[0] * c + p[1] * d, p[2], p[1] * c - p[0] * d]; arm([q([-.52, s, y]), q([jit(.1), s + jit(.05), y + jit(.02)]), q([.52, s * .9, y])], .06, .042); }
  for (let i = 0; i < 11; i++) { const a = i / 11 * TAU + jit(.12), r = .5 + R() * .12, k = .05 + R() * .05, y = 1.02 + R() * .26; arm([[cos(a) * r, TOP + .05, sin(a) * r], [cos(a + .12) * r * .52, .74, sin(a + .12) * r * .52], [cos(a + 2.7) * k, y, sin(a + 2.7) * k]], .05 + R() * .014, .02); }
  for (let i = 0; i < 26; i++) { const a = i * 2.4, r = .2 + R() * .32, y = .5 + R() * .5, s = .3 + R() * .16; t.use({ skin: 'sprig', tint: pick(['#b39a5e', '#9c8a50', '#c0a868', '#8a8048']), rough: .9, vary: .16, sway: .05, phase: R() }).card([cos(a) * r - sin(a) * s * .3, y - .1, sin(a) * r + cos(a) * s * .3], [sin(a) * s * .6, jit(.05), -cos(a) * s * .6], [cos(a) * s * .5, s * .9, sin(a) * s * .5], [cos(a) * .7, .7, sin(a) * .7], { lo: .5, hi: 1.05 }); }
  wood.name = 'wood'; shade([b, w, t], { cell: .09, ground: land, soft: [w, t], lift: .42, low: .26 }); piece(b, M.solid, g, { near: 30, far: 90 }); piece(w, M.solid, wood); piece(t, M.thin, wood).raycast = () => {}; g.add(wood);
  solid({ x: QPOS.beacon[0], z: QPOS.beacon[1], r: 1.1, y: H(...QPOS.beacon) + .5 }); return { root, wood };
}

/* ================= cairns ================= */
// flat stones laid with care, on top a slate with a scratched compass rose
const cairnShapes = [];
function cairnShape(i) {
  if (cairnShapes[i]) return cairnShapes[i]; sow(231 + i * 4); const b = cairnShapes[i] = new Batch(4200); let y = -.32;
  b.use(LIME, { tint: '#5a4936', l: .5, vary: 0 }).lathe([[.62, -.4], [.56, .2], [.4, .7], [.27, 1.2], [0, 1.3]], 10);
  for (let k = 0; y < 1.05; k++) { const q = clamp((y + .3) / 1.4), rr = lerp(.8, .4, q ** .85), h = lerp(.19, .1, q) * (.85 + .3 * R()), n = max(3, round(TAU * rr / lerp(.66, .5, q))), w = TAU * rr / n * .62;
    for (let j = 0; j < n; j++) { const a = (j + (k % 2) * .5 + jit(.14)) / n * TAU, r = rr - w * .72 + jit(.025); b.use(LIME, { tint: pick(DRY), vary: .2, l: .84 + .16 * q }); slab(b, cos(a) * r, y + jit(.012), sin(a) * r, w * (.95 + .2 * R()), h * (.9 + .2 * R())); }
    if (k < 6) for (let j = 0; j < 4; j++) { const a = R() * TAU, s = .035 + R() * .035; b.use(LIME, { tint: pick(DRY) }).rock(cos(a) * (rr + .02), y + .01, sin(a) * (rr + .02), s * 1.5, s * .7, s, { n: 1 }); } y += h * .97; }
  for (const [r, h] of [[.42, .1], [.37, .09], [.33, .085]]) { b.use(LIME, { tint: pick(DRY), vary: .2 }); slab(b, jit(.03), y, jit(.03), r, h, { k: 9, tilt: .02 }); y += h; }
  y = max(y, 1.38); b.use({ skin: 'stone', tint: '#6e6c60', rough: .66, su: 1.4, sv: 1.4, vary: 0 }).lathe([[.255, y - .012], [.278, y + .004], [.276, y + .03], [.262, y + .04], [0, y + .04]], 18, { wob: .025 });
  // the rose: every ray has a light and a dark half
  const Y = y + .0435, v = (r, a, l) => b.v(sin(a) * r, Y, -cos(a) * r, 0, 1, 0, sin(a) * r, cos(a) * r, l); b.use(PLAIN, { tint: '#dfe5df', rough: .8 }); const arc = (r, w) => { const e = []; for (let k = 0; k <= 32; k++) e.push([v(r, k / 32 * TAU, .85), v(r + w, k / 32 * TAU, .85)]); for (let k = 0; k < 32; k++) b.q(e[k][0], e[k + 1][0], e[k + 1][1], e[k][1]); }; arc(.212, .007); arc(.232, .003);
  for (const [n, off, r, s] of [[4, .5, .13, .04], [4, 0, .2, .05]]) for (let k = 0; k < n; k++) { const a = (k + off) / n * TAU, c = v(0, a, .9), p = v(r, a, .95), q = v(s, a + PI / 4, .9), c1 = v(0, a, .42), p1 = v(r, a, .42), q1 = v(s, a - PI / 4, .42); b.f(c, q, p); b.f(c1, p1, q1); }
  { const a = .0; for (const [x0, y0, x1, y1] of [[-.012, .216, -.012, .244], [-.012, .244, .012, .216], [.012, .216, .012, .244]]) { const L = Math.hypot(x1 - x0, y1 - y0), sx = (y1 - y0) / L * .0028, sy = -(x1 - x0) / L * .0028, P = (x, z) => b.v(x, Y + .0006, -z, 0, 1, 0, x, z, 1.15); b.q(P(x0 - sx, y0 - sy + a), P(x0 + sx, y0 + sy + a), P(x1 + sx, y1 + sy), P(x1 - sx, y1 - sy)); } }
  b.part = SHADE; b.use(LIME).lathe([[.8, -.3], [.62, .5], [.36, 1.4], [0, 1.4]], 9); b.part = CORE; shade([b], { cell: .075, low: .24 }); return b;
}
function makeCairn(i) {
  const root = new THREE.Group(), p = QPOS.cairns[i % 5], g = tile(root, p, 1.2, 150); piece(cairnShape(i % 2), M.solid, g, { far: 60 });
  solid({ x: p[0], z: p[1], r: .66, y: H(...p) + 1.4 }); return root;
}

/* ================= stone: ochre and the signs of the masons ================= */
// a seam of red earth in the wall of the quarry, with the hollow where the painters have dug
function makeOchre() {
  sow(241); const [X, Z] = QPOS.ochre, root = new THREE.Group(), g = tile(root, QPOS.ochre, 2.4, 120), b = new Batch(3600), base = H(X + 1.5, Z), seen = drawn(X, Z, -3.2, 2.8, -2.4, 2.4), land = (x, z) => seen(x, z) - base;
  const C = ['#eebd6a', '#e39a3c', '#d9702a', '#c84c22', '#a83c22', '#b07a4a'].map(tone), LAYERS = [[-.6, 4], [.05, 3], [.34, 2], [.55, 3], [.86, 4], [1.02, 1], [1.2, 0], [1.42, 2], [1.62, 5], [2.6, 5]];
  const layer = h => { let i = 0; while (i < LAYERS.length - 2 && h > LAYERS[i + 1][0]) i++; const k = sstep(.55, 1, (h - LAYERS[i][0]) / (LAYERS[i + 1][0] - LAYERS[i][0])); return mix(C[LAYERS[i][1]], C[LAYERS[i + 1][1]], k); };
  // a shoulder of the wall, steeper than the slope behind it, above it the ground closes again. Hard layers stand out, soft ones have crumbled away
  const wall = (y, z) => { let x = .8; while (x > -3 && land(x, z) < y) x -= .05; return x; };
  b.use(PLAIN, { skin: 'stone', rough: .96, su: .9, sv: .9 }).sheet(40, 30, (u, v) => { const t = abs(2 * u - 1), z = lerp(-1.75, 1.75, u), e = 1 - t ** 3.2, f = min(1, v / .74), k = max(0, (v - .74) / .26), top = 1.25 + .5 * cloud(z * .9 + 4, 1.7) - .35 * t, y = lerp(-.1, top, f), h = y + .13 * sin(z * 1.4 + 1) + (cloud(z * 1.3, y * 2 + 5) - .5) * .2;
    const step = .5 + .5 * sin(h * 13 + sin(z * 2) * .6), pit = exp(-(((z + .1) / .50) ** 2) - ((y - .72) / .33) ** 2), n = cloud(z * 2.4 + 9, y * 2.2) - .5, face = lerp(wall(.3, z), wall(y, z), .55) + .24 * e - .5 * (1 - e) + .15 * step ** 3 + .24 * n * e - .30 * pit + .07 * cloud(z * 8, y * 8);
    const x1 = wall(top + .3, z) - .35, X1 = lerp(face, x1, k ** .8), Y1 = k ? lerp(top, land(x1, z) - .2, k ** 1.4) + .14 * sin(k * PI) * e + .05 * cloud(z * 5, k * 4) : y; return [X1, Y1, z, (.70 + .34 * step) * (1 - .3 * pit), mix(mix(layer(h + k * .4), C[3], .85 * pit), tone('#a5835a'), min(1, k * 1.6))]; }, { flip: true, tu: 3, tv: 2.4 });
  for (let i = 0; i < 26; i++) { const z = jit(1.4), x = .5 + R() ** 1.5 * 1.3, s = .03 + R() ** 3 * .17; b.use(PLAIN, { skin: 'stone', tint: pick(['#c85a22', '#b5431b', '#dc8a3a', '#a23a1c', '#e3b468']), rough: .95, vary: .2, su: 1.2, sv: 1.2 }).rock(x, land(x, z) + s * .35, z, s * 1.3, s * .85, s, { n: s > .12 ? 3 : 1 }); }
  b.use(PLAIN, { skin: 'stone', rough: 1, su: .5, sv: .5 }); mound(b, land, .74, -.12, .42, .52, .17, (x, z, k) => mix(C[3], C[2], cloud(x * 5, z * 5) * .8 + k * .4), { k: 18, n: 6 });
  // what the last painter left: a bowl with pigment and a small scraper
  const y = land(1.2, .62) + .01; b.at(1.2, y, .62).use(CLAY, { tint: '#b06a44' }).lathe([[.08, 0], [.125, .05], [.145, .1], [.135, .105], [.115, .06]], 12); b.use(PLAIN, { tint: '#c2401a', rough: 1 }).lathe([[.118, .068], [.06, .1], [0, .115]], 10).back();
  b.use(WOOD, { tint: '#a37b50' }).tube([[1.36, land(1.36, .3) + .03, .3], [1.12, land(1.12, .24) + .05, .24]], .014, { k: 5, cap: 1.3 }); b.use(IRON).board([1.12, land(1.12, .24) + .05, .24], [.98, land(.98, .2) + .03, .205], .07, .008, { to: 1.3, e: .002 });
  shade([b], { cell: .12, ground: land, low: .3 }); piece(b, M.solid, g); return root;
}
// a block of cut stone that was never fetched, with the sign of the mason and a number scratched beside it
function makeMark(i) {
  sow(251 + i * 3); const turn = i * .7 - .3, p = QPOS.marks[i], root = new THREE.Group(), g = tile(root, p, 1.4, 110), b = new Batch(2600), land = lie(p, turn, -.05), F = .5;
  b.use(CUT, { tint: SANDS[i], su: 1.25, sv: 1.25 }).board([0, .47, -.5], [0, .47, F], 1.4, 1.06, { e: .045, n: 3, j: .012, end: 1 });
  // corners that broke off, splinters on the ground, a smaller block behind
  for (const [x, y, z, s] of [[.69, .98, F - .02, .1], [-.7, .02, F, .12], [-.69, .97, -.2, .07], [.7, .3, F - .03, .05]]) b.use(LIME, { tint: SANDS[(i + 3) % 6], l: .92 }).rock(x, y, z, s, s * .8, s * .7, { n: 2 });
  for (let k = 0; k < 12; k++) { const a = R() * TAU, x = cos(a) * (.8 + R() * .55), z = sin(a) * (.62 + R() * .5), s = .03 + R() * .07; b.use(CUT, { tint: pick(SANDS) }).rock(x, land(x, z) + s * .3, z, s * 1.4, s * .7, s, { n: 1 }); }
  { const x = -.72, z = -.86, h = land(x, z); b.at(x, h - .04, z, .5, .06, .1).use(CUT, { tint: SANDS[(i + 2) % 6], su: .9, sv: .9 }).box(0, 0, 0, .74, .5, .5, { e: .035, n: 2, j: .012 }).back(); }
  const z = F + .004, INK = SANDS[i]; b.use(PLAIN, { skin: 'stone', tint: INK, rough: .95 }); sign(b, i, -.03, .54, .8, z, .05);
  b.use(PLAIN, { skin: 'stone', tint: INK, rough: .95 }); [[-.055, .055], [-.09, 0, .09], [0]][i].forEach(x => carve(b, [[.47 + x + jit(.006), .27], [.47 + x + jit(.006), .2], [.47 + x + jit(.006), .115]], .026, z));
  b.part = SHADE; b.use(CUT).box(0, -.06, 0, 1.4, 1.06, 1); b.part = CORE; shade([b], { cell: .09, ground: land, low: .32 }); piece(b, M.solid, g, { far: 60 });
  solid({ x: p[0], z: p[1], hw: .7, hd: .5, turn, y: H(...p) + 1 }); return root;
}

/* ================= the hidden cove ================= */
const BRASS = { skin: 'metal', tint: '#c99b4e', rough: .36, metal: .8, su: 1, sv: 1, vary: .06 };
// an iron-bound sea chest, half buried. Its lock has three dials with carved signs. lid turns around the back edge
function makeChest() {
  sow(271); const turn = PI + .25, root = new THREE.Group(), g = tile(root, QPOS.chest, 1.4, 90), lid = new THREE.Group(), b = new Batch(4200), t = new Batch(2600), land = lie(QPOS.chest, turn), W = .6, D = .42, TOP = .63, OAK = { ...WOOD, tint: '#7d5b40', rough: .8, vary: .22 };
  // body: oak boards, dark inside
  for (let i = 0; i < 3; i++) { const y = .1 + i * .21; for (const s of [-1, 1]) { b.use(OAK).board([-W, y, s * (D - .02)], [W, y, s * (D - .02)], .045, .2, { e: .008, j: .004, n: 2 }); b.use(OAK).board([s * (W - .02), y, -D + .03], [s * (W - .02), y, D - .03], .045, .2, { e: .008, j: .004 }); } }
  b.use(PLAIN, { tint: '#20150e', l: .7 }).box(0, -.02, 0, 2 * W - .08, .06, 2 * D - .08); b.use(PLAIN, { skin: 'stone', rough: 1 }); mound(b, () => .04, .06, 0, .5, .34, .1, () => tone('#cda878'), { k: 14, n: 4 });
  bottle(b, -.2, .13, .04, .26, '#4f6b4a', { r: .042 });
  b.use(IRON, { tint: '#5a4a3e' }); for (const x of [-.44, 0, .44]) { b.board([x, .0, D + .006], [x, TOP, D + .006], .075, .012, { e: .003 }); b.board([x, .0, -D - .006], [x, TOP, -D - .006], .075, .012, { e: .003 }); }
  for (const y of [.03, TOP - .03]) { for (const s of [-1, 1]) { b.board([-W - .01, y, s * (D + .008)], [W + .01, y, s * (D + .008)], .014, .055, { e: .003 }); b.board([s * (W + .008), y, -D - .01], [s * (W + .008), y, D + .01], .014, .055, { e: .003 }); } }
  for (const x of [-1, 1]) for (const z of [-1, 1]) { b.board([x * (W - .03), 0, z * (D + .012)], [x * (W - .03), TOP, z * (D + .012)], .1, .012, { e: .003 }); b.board([x * (W + .012), 0, z * (D - .03)], [x * (W + .012), TOP, z * (D - .03)], .1, .012, { e: .003, up: [1, 0, 0] }); }
  for (const s of [-1, 1]) { b.use(IRON).box(s * (W + .02), .36, 0, .03, .07, .22, { e: .008 }); rope(b, [[s * (W + .035), .4, -.09], [s * (W + .07), .3, -.07], [s * (W + .085), .25, 0], [s * (W + .07), .3, .07], [s * (W + .035), .4, .09]], .015); }
  // the lock
  b.use(BRASS, { tint: '#8f6d3c', rough: .5 }).box(0, .33, D + .016, .4, .2, .018, { e: .006 }); for (let i = 0; i < 3; i++) { const x = (i - 1) * .122; b.at(x, .43, D + .024, 0, PI / 2).use(BRASS).lathe([[.054, 0], [.054, .018], [.046, .026], [0, .026]], 16).back(); b.use(BRASS, { tint: '#5a3f1c', metal: .3, rough: .7 }); sign(b, i, x + .003, .43, .085, D + .0525, .0085); }
  b.part = FINE; b.use(IRON, { tint: '#6b5a4c', rough: .5 }); for (const x of [-.44, 0, .44]) for (const y of [.09, .22, .5]) if (x || y < .3) b.at(x, y, D + .012, 0, PI / 2).lathe([[.014, 0], [.01, .008], [0, .01]], 6).back(); b.part = CORE;
  // sand has drifted against it
  b.use(PLAIN, { skin: 'stone', rough: 1, su: .7, sv: .7 }).sheet(28, 3, (u, v) => { const a = u * TAU, c = cos(a), s = sin(a), q = 1 / max(abs(c) / W, abs(s) / D), r = lerp(q * .97, q + .42 + .1 * sin(a * 3 + 1), v), x = c * r, z = s * r, h = (.13 + .1 * sin(a + 2.4)) * (1 - v) ** 1.5; return [x, land(x, z) + h + .012 - .05 * v ** 4, z, 1, mix(tone('#cfae82'), tone('#b28e64'), v)]; }, { tu: 4, tv: .6 });
  // lid: seven boards in an arch, bands over it, half moons at its ends
  const C = [], n = 7, rad = .52, half = Math.asin(D / rad), P = (a, d = 0) => [D + sin(a) * (rad + d), cos(a) * (rad + d) - cos(half) * rad]; for (let i = 0; i <= n; i++) C.push(lerp(-half, half, i / n));
  for (let i = 0; i < n; i++) { const [z0, y0] = P(C[i]), [z1, y1] = P(C[i + 1]), a = (C[i] + C[i + 1]) / 2; t.use(OAK).board([-W, (y0 + y1) / 2 + .012, (z0 + z1) / 2], [W, (y0 + y1) / 2 + .012, (z0 + z1) / 2], .128, .03, { up: [0, cos(a), sin(a)], e: .007, j: .003, n: 2 }); }
  for (const s of [-1, 1]) { t.use(OAK, { l: .85 }).sheet(8, 1, (u, v) => { const [z, y] = P(lerp(-half, half, s > 0 ? 1 - u : u)); return [s * (W - .015), v * (y + .002), z]; }, { turn: true, tu: .3, tv: .8 }); }
  t.use(PLAIN, { tint: '#22170f', l: .6 }).sheet(1, 8, (u, v) => { const [z, y] = P(lerp(-half, half, v), -.012); return [lerp(-W + .02, W - .02, u), y, z]; });
  t.use(IRON, { tint: '#5a4a3e' }); for (const x of [-.44, 0, .44]) for (let i = 0; i < n; i++) { const [z0, y0] = P(C[i], .03), [z1, y1] = P(C[i + 1], .03), a = (C[i] + C[i + 1]) / 2; t.board([x, y0, z0], [x, y1, z1], .075, .012, { up: [0, cos(a), sin(a)], e: .003, j: 0 }); }
  for (const s of [-1, 1]) t.board([s * (W + .004), .015, .0], [s * (W + .004), .015, 2 * D], .014, .05, { e: .003 }); t.board([-W - .01, .02, 2 * D + .008], [W + .01, .02, 2 * D + .008], .014, .055, { e: .003 }); t.use(BRASS, { tint: '#8f6d3c', rough: .5 }).box(0, -.09, 2 * D + .024, .07, .14, .016, { e: .004 });
  b.part = SHADE; b.use(WOOD).box(0, 0, 0, 2 * W, TOP + .1, 2 * D); b.part = CORE;
  // the lid is part of the shade of the body, then moves to its own hinge
  shade([b], { cell: .07, ground: land, low: .3 }); shade([t], { cell: .07, ground: null, low: .4 }); piece(b, M.solid, g, { near: 14, far: 50 }); piece(t, M.solid, lid, { shadow: false }); lid.position.set(0, TOP, -D); g.add(lid);
  solid({ x: QPOS.chest[0], z: QPOS.chest[1], hw: W, hd: D, turn, y: H(...QPOS.chest) + .85 }); return { root, lid };
}
/* ================= the race ================= */
// pole of juniper with a pennant in red and gold; whitewashed stones mark the start
function makeFlag() {
  sow(281); const turn = -.4, root = new THREE.Group(), g = tile(root, QPOS.raceflag, 1.6, 150), swivel = new THREE.Group(), pennant = new THREE.Group(), b = new Batch(1800), t = new Batch(1000), land = lie(QPOS.raceflag, turn);
  b.use(BARK, { tint: '#b39c7e' }).tube([[.0, -.3, .0], [.012, .5, -.01], [-.01, 1.2, .012], [.008, 1.9, 0], [0, 2.44, 0]], q => .05 - .016 * q, { k: 8, knob: .06, cap: 1.5 }); b.tube([[-.005, 1.05, .01], [-.09, 1.17, .05]], q => .024 - .008 * q, { k: 5, cap: 1.6 });
  b.at(0, 2.44, 0).use(BRASS, { tint: '#d8a94f' }).lathe([[.02, 0], [.042, .03], [.046, .055], [.03, .085], [0, .095]], 10, { round: true }).back();
  lashing(b, 0, 1.79, 0, .047, 3, .009); lashing(b, 0, 2.29, 0, .042, 3, .009); lashing(b, 0, .62, 0, .054, 4, .011); rope(b, [[.04, .64, .03], [.07, 1.2, .02], [.045, 1.8, .012]], .008, { k: 4 });
  for (let i = 0; i < 8; i++) { const a = i / 8 * TAU + jit(.2), s = .1 + R() * .06, r = .17 + R() * .05; b.use(LIME, { tint: pick(DRY), vary: .18 }).rock(cos(a) * r, land(cos(a) * r, sin(a) * r) + s * .4, sin(a) * r, s * 1.1, s * .85, s); }
  for (const s of [-1, 1]) for (let i = 0; i < 4; i++) { const x = s * (.62 + i * .27) + jit(.03), z = jit(.04), q = .085 + R() * .03; b.use(LIME, { tint: '#f4efe2', vary: .06 }).rock(x, land(x, z) + q * .3, z, q * 1.2, q * .75, q); }
  shade([b], { cell: .07, ground: land, low: .3 }); piece(b, M.solid, g, { far: 60 });
  // The cloth: a red swallowtail, golden along the pole and with a golden angle before its tips. Sway grows towards its tip and its phase runs along it, so waves travel through it
  const RED = tone('#c8372b'), GOLD = tone('#f0b63e'), L = .98; for (const back of [0, 1]) { const from = t.n; t.use(CLOTH, { tint: '#ffffff', rough: .85, vary: 0, su: 1, sv: 1 })
      .sheet(34, 8, (u, v) => { const k = abs(2 * v - 1), x = .035 + L * u * (1 - .3 * (1 - k) * sstep(.12, 1, u)), y = lerp(1.78, 2.32, v) + (v - .5) * -.16 * u + .012 * sin(u * 9), z = .035 * sin(u * 7.5) * u; return [x, y - .07 * u * u, z - back * .004, 1 + .14 * cos(u * 7.5) * u, mix(RED, GOLD, max(sstep(.150, .149, u), sstep(.061, .060, abs(u - .67))))]; }, { flip: !!back, tu: 1.5, tv: 1 });
    for (let i = from; i < t.n; i++) { const u = clamp((t.p[i * 3] - .03) / L); t.c[i * 12 + 8] = 250 * u ** 1.25; t.c[i * 12 + 9] = ((1.5 - u * 1.15 + .1 * t.p[i * 3 + 1]) % 1) * 255; } }
  shade([t], { cell: .1, ground: null, low: .7 }); const f = piece(t, M.thin, pennant); f.frustumCulled = false; swivel.add(pennant); g.add(swivel);
  // it flies with the wind; quests.js adds a little flutter to the pennant itself
  let yaw = null; every(dt => { const want = Math.atan2(-ENV.windZ, ENV.windX) - turn; if (yaw === null) yaw = want; yaw += Math.atan2(sin(want - yaw), cos(want - yaw)) * min(1, dt * 1.5); swivel.rotation.y = yaw; });
  return { root, pennant };
}
// A ring of the race: a wreath of light. glow(how much, time): 1 the next one, less for those behind it
const ringG = new THREE.PlaneGeometry(7, 7);
function makeRing() {
  const m = new THREE.Mesh(ringG, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, fog: true, defines: { ENV_GLOW: '' }, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, uniforms: envUniforms({ uK: { value: 1 }, uT: { value: 0 } }), vertexShader: `
#include <common>
#include <fog_pars_vertex>
varying vec2 vQ; varying float vFar;
void main() { vQ = position.xy; vec4 mvPosition = modelViewMatrix * vec4( position, 1. ); vFar = length( mvPosition.xyz ); gl_Position = projectionMatrix * mvPosition;
  #include <fog_vertex>
}`, fragmentShader: `
#include <common>
#include <fog_pars_fragment>
uniform float uK, uT; varying vec2 vQ; varying float vFar;
void main() {
  float r = length( vQ ), a = atan( vQ.y, vQ.x ), w = .055 + vFar * .0011, run = uT * .06, d = r - 2.6;
  // two strands wound around each other, sparks that wander along them, a soft light inwards
  float turn = sin( a * 13. + uT * .8 ) * .075, e1 = ( d - turn ) / w, e2 = ( d + turn ) / w, line = max( exp( -e1 * e1 ), exp( -e2 * e2 ) );
  float n = texture2D( uNoise, vec2( a * .4775 + run, r * .12 ) ).r, p = pow( texture2D( uNoise, vec2( a * .9549 - run * 2., .37 ) ).b, 3. ), halo = exp( -abs( d ) * ( d > 0. ? 3.4 : 2.1 ) ) * ( .5 + n );
  float veil = smoothstep( 2.7, 1., r ) * .05 * uK; vec3 gold = mix( vec3( 1.5, .72, .16 ), vec3( 2.1, 1.5, .72 ), line * ( .4 + .6 * p ) );
  float k = uK * ( .92 + .08 * sin( uT * 3. ) ), cover = ( line * .85 + halo * .26 ) * k; vec3 c = gold * ( line * ( .8 + .9 * p ) + halo * .30 + veil ) * k;
  gl_FragColor = vec4( c * mix( 1., .62, E_NIGHT ), cover * .8 );
  #include <fog_fragment>
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}` })); m.renderOrder = 11; m.raycast = () => {}; const u = m.material.uniforms;
  m.userData.glow = (k, tt) => { u.uK.value = k; u.uT.value = tt % 1000; m.scale.setScalar(k > .9 ? 1 + sin(tt * 3) * .02 : .92); }; return m;
}
// The light that answers from the cove, three times. quests.js sets the opacity of its material
function makeLight() {
  const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, opacity: 0, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, uniforms: { uK: { value: 0 } }, vertexShader: `
varying vec2 vQ;
void main() { vQ = position.xy * 2.; vec4 mv = modelViewMatrix * vec4( 0., 0., 0., 1. ); float far = length( mv.xyz ); mv.xy += position.xy * ( 7. + far * .055 ); mv.xyz *= 1. - 6. / max( far, 12. ); gl_Position = projectionMatrix * mv; }`, fragmentShader: `
uniform float uK; varying vec2 vQ;
void main() {
  float r = length( vQ ), core = exp( -r * r * 260. ), halo = exp( -r * r * 26. ), wide = pow( max( 0., 1. - r ), 3. ), ray = exp( -abs( vQ.y ) * 60. ) * exp( -abs( vQ.x ) * 5. ) + exp( -abs( vQ.x ) * 80. ) * exp( -abs( vQ.y ) * 9. ) * .5; ray *= max( 0., 1. - r );
  float a = clamp( core + halo * .55 + ray * .5, 0., 1. ) * uK; gl_FragColor = vec4( ( vec3( 5., 4.2, 2.8 ) * core + vec3( 2.2, 1.35, .5 ) * halo + vec3( .9, .5, .16 ) * wide * .5 + vec3( 1.8, 1.2, .6 ) * ray ) * uK, a * .8 );
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}` })); m.frustumCulled = false; m.renderOrder = 14; m.raycast = () => {}; m.onBeforeRender = () => { m.material.uniforms.uK.value = m.material.opacity; m.material.uniformsNeedUpdate = true; }; every(() => { m.visible = m.material.opacity > .003; }); return m;
}

/* ================= things to pick up ================= */
// shapes that stand in several places are built once
const kept = {}, once = (k, make) => kept[k] || (kept[k] = make());
const small = (parts, at, far, box) => { const root = new THREE.Group(), g = tile(root, at, .6, far); for (const [b, mat, o] of parts) { const m = piece(b, mat, g, o); if (mat === M.thin) m.raycast = () => {}; } touch(root, 0, box[1] / 2, 0, ...box); return root; };
// a bundle of dry juniper, tied twice
function woodShape() {
  sow(301); const b = new Batch(3600), t = new Batch(300), PALE = tone('#e8d8be'), DUSK = tone('#7a6650'); b.use(PLAIN);
  for (let i = 0; i < 17; i++) { const ring = i < 1 ? 0 : i < 7 ? 1 : 2, a = (i - (ring === 2 ? 7 : 1)) / (ring === 2 ? 10 : 6) * TAU + jit(.12), q = ring * .074, y = .19 + sin(a) * q * .92, z = cos(a) * q * 1.18, l = .46 + R() * .12, r = .03 + R() * .016, o = jit(.05);
    b.use(BARK, { tint: '#ffffff', rough: .86, vary: .16 }); limb(b, [[-l + o, y + jit(.012), z + jit(.016)], [o + jit(.1), y * .97 + jit(.006), z * .94], [l + o, y + jit(.014), z + jit(.02)]], r * 1.15, r * .8, { k: 6, n: 6, light: PALE, dark: DUSK, ridge: .1 });
    for (const s of [-1, 1]) { const x = s * l + o; b.at(x, y, z, 0, 0, -s * PI / 2).use({ skin: 'plain', tint: pick(['#dcae74', '#c98f5a', '#e3bd8a']), rough: .8 }).lathe([[r * .95, -.012], [r * .8, .007], [0, .009]], 7).back(); }
    if (i % 3 === 0) { const x = jit(.3); b.use(BARK, { tint: '#b7a184' }).tube([[x, y, z], [x + .07, y + .09 + R() * .04, z + sign1(z) * .08]], u => .015 - .008 * u, { k: 5, cap: 1.5 }); } }
  for (const x of [-.27, .29]) for (let k = 0; k < 3; k++) { const p = []; for (let i = 0; i <= 14; i++) { const a = i / 14 * TAU; p.push([x + k * .024 + jit(.004), .192 + sin(a) * .197, cos(a) * .236]); } rope(b, p, .0125, { k: 5 }); }
  for (const x of [-.27, .29]) { rope(b, [[x + .02, .39, .02], [x + .06, .43, .06], [x + .11, .4, .1], [x + .09, .39, .03], [x + .03, .395, .01]], .012); rope(b, [[x + .02, .39, .0], [x - .05, .4, .1], [x - .08, .3, .2]], .011, { k: 4 }); }
  for (let i = 0; i < 18; i++) { const s = i & 1 ? 1 : -1, x = s * (.36 + R() * .16), y = .12 + R() * .2, z = jit(.2), q = .16 + R() * .1; t.use({ skin: 'sprig', tint: pick(['#b59b5c', '#9d8b4e', '#c4ab69', '#8f8a4c']), rough: .9, sway: .12, phase: R(), vary: .16 }).card([x, y, z - q * .3], [0, jit(.06), q * .6], [s * q * .9, q * (.3 + R() * .5), jit(.05)], [s * .5, .8, sign1(z) * .3], { lo: .5, hi: 1.05 }); }
  shade([b, t], { cell: .04, soft: [t], lift: .5, low: .3 }); return [b, t];
}
const sign1 = x => x < 0 ? -1 : 1;
// a gull feather: white, grey towards the edge, with a black tip. A few barbs have come apart
function featherShape() {
  sow(311); const b = new Batch(1500), t = new Batch(10), WHITE = tone('#fbf8f0'), GREY1 = tone('#aeb6bd'), INK = tone('#2c2b30'), L = .62, cut = [[.34, 1], [.52, -1], [.7, 1], [.8, -1]]; b.at(0, .05, .02, 0, .52, .62);      // its quill sticks in the ground, so it can be seen above the grass
  const spine = v => { const s = v * L; return [.05 * sin(v * 2.3) - .02, .012 + .1 * v ** 1.6 * (1 - .35 * v), .16 - s]; };
  for (const s of [-1, 1]) b.use(PLAIN, { rough: .7, su: 2, sv: 2, skin: 'cloth' }).sheet(5, 34, (u, v) => { const p = spine(.13 + v * .87), fluff = v < .14 ? .8 + .4 * R() : 1; let w = (s > 0 ? .078 : .046) * min(1, (v + .06) * 5) ** .7 * sqrt(max(0, 1 - v ** 5)) * fluff; for (const [c, q] of cut) if (q === s) w *= 1 - .62 * exp(-(((v - c - u * .05) / .014) ** 2)) * u;
    const tip = sstep(.7, .84, v + u * .1), c = mix(mix(WHITE, GREY1, sstep(.2, 1, u) * (s > 0 ? .9 : .35)), INK, tip); return [p[0] + s * w * u, p[1] + .022 * sin(u * PI * .75) - .012 * u, p[2] + w * u * .85, .93 + .07 * sin(v * 150), c]; }, { back: .0016, flip: s < 0, tu: .4, tv: 3 });
  b.use(PLAIN, { tint: '#f0e6d0', rough: .4 }).tube(Array.from({ length: 12 }, (_, i) => { const p = spine(i / 11 * .97); return [p[0], p[1] + .004, p[2]]; }), q => .0068 * (1 - q * .85), { k: 5, cap: .8 }); shade([b], { cell: .03, low: .62 }); return [b, t];
}
// a cowrie: polished back with dark spots, pale rim. It lies on its side, so the slit with its teeth can be seen
function cowrieShape() {
  sow(321); const b = new Batch(900), BACK = tone('#c07f40'), DEEP = tone('#6f3c1c'), CREAM = tone('#fff0d8'), GOLD = tone('#ecbf80'), P = { ...PLAIN, rough: .13, su: .4, sv: .4 };
  const dots = Array.from({ length: 34 }, () => [R() * TAU, sqrt(R()) * .84, .045 + R() * .055]), out = (a, k) => { const c = cos(a), s = sin(a); return [c * .083 * (1 + .1 * c) * k, s * .057 * (1 - .14 * c) * k]; };
  b.at(0, .042, 0, .3, PI - .85, .08).use(P).sheet(26, 13, (u, v) => { const a = u * TAU, t = v * 2.05, k = sin(min(t, PI / 2)) * (t > PI / 2 ? 1 - .55 * (t - PI / 2) : 1), [x, z] = out(a, k), y = .047 * cos(t) * (t > PI / 2 ? .6 : 1); let spot = 0; for (const [p, r, q] of dots) { const dx = cos(a) * v - cos(p) * r, dz = sin(a) * v - sin(p) * r; spot = max(spot, 1 - sstep(q * .55, q, Math.hypot(dx, dz))); }
    return [x, y, z, 1, mix(mix(mix(BACK, GOLD, exp(-((z - .01) ** 2) / .00012) * .85 * (1 - v)), DEEP, spot * .8), CREAM, sstep(.62, .8, v))]; });
  b.use(P, { tint: '#fff4e0' }).sheet(18, 2, (u, v) => { const [x, z] = out(-u * TAU, .735 * v); return [x, -.0128 - .005 * (1 - v * v), z]; }); b.use(P, { tint: '#8a5636', rough: .6 }); const low = x => -.0129 - .005 * (1 - min(1, abs(x) / .061) ** 2); for (let i = 0; i < 6; i++) { const x = -.045 + i * .0153, z = -.001 + i * .0007; b.board([x, low(x), z], [x + .0156, low(x + .0156), z + .0007], .0050, .0012, { e: .0003 }); }
  b.use(P, { tint: '#f1dcb8' }); for (let i = 0; i < 15; i++) for (const s of [-1, 1]) { const x = -.044 + i * .0064, y = low(x); b.stick([x, y - .0005, .001 + s * .0022], [x, y + .0013, .001 + s * .0125], .0012, 3); } b.back(); shade([b], { cell: .02, low: .6 }); return [b];
}
// a murex: whorls that get wider, rows of spines on their shoulders, a long straight beak, the mouth violet inside
function murexShape() {
  sow(331); const b = new Batch(3600), PALE = tone('#f2d9b0'), BROWN = tone('#9c683e'), ROSE = tone('#efb6ac'), P = { ...PLAIN, skin: 'stone', rough: .46, su: 2.4, sv: 2.4 }, N = 46, K = 30;
  // radius along the axis (0 tip of the spire .. 1 end of the beak); the whorls wind around it as steps
  const turn = v => 3.4 * (v / .62) ** .62, body = v => v < .62 ? .1 * (v / .62) ** .95 + .004 : v < .78 ? lerp(.104, .022, sstep(.60, .80, v)) : lerp(.022, .008, (v - .78) / .22), at = (a, v, more = 0) => {
    const w = v < .62 ? (turn(v) + a / TAU + 10) % 1 : 0, step = v < .62 ? .80 + .22 * sstep(0, .30, w) - .10 * sstep(.45, 1, w) : 1, rib = 1 + .055 * cos(a * 6 + turn(v) * 6.28) * sstep(.1, .3, v) * sstep(.78, .62, v), r = body(v) * step * rib + more; return [lerp(-.17, .285, v), sin(a) * r, cos(a) * r]; };
  b.at(-.01, .060, 0, 0, .3, -.10).use(P).sheet(K, N, (u, v) => { const a = u * TAU, p = at(a, v), w = (turn(v) + u + 10) % 1; return [...p, v < .62 ? .62 + .38 * sstep(0, .22, w) : 1, mix(mix(PALE, BROWN, .55 * sstep(.35, .75, cloud(v * 26, u * 7)) + .25 * (sin(w * 40) > .4)), PALE, sstep(.6, .8, v))]; }, { tu: 1, tv: 4, flip: true });
  // spines: six on each turn, long ones on the shoulder, short ones below, a few along the beak
  const spine = (a, v, l, w) => { const p = at(a, v, -.004), q = at(a + .1, v - .012, l * .55), e = at(a + .26, v - .05, l); if (e[1] < -.066) return; b.use(P, { tint: pick(['#f6e8cf', '#ead2ae']), rough: .4 }).tube([p, q, e], z => max(.0007, w * (1 - z) ** .8), { k: 5 }); };
  for (let i = 0; i < 6; i++) { const a = i / 6 * TAU + .3; spine(a, .50, .062 + jit(.008), .011); spine(a + .2, .585, .042 + jit(.006), .009); spine(a + .1, .35, .03, .007); spine(a + .3, .22, .015, .005); } for (const [a, v] of [[1.2, .70], [2.6, .73], [.4, .76], [3.6, .69], [1.9, .82], [5.4, .71]]) spine(a, v, .03, .006);
  // the mouth with its thick lip, on the side that looks up and to the front
  b.use(PLAIN, { rough: .14 }).at(.075, .018, .078, .1, -.5).sheet(18, 5, (u, v) => { const a = u * TAU, o = v > .75 ? (v - .75) * 4 : 0; return [cos(a) * .064 * v, sin(a) * .042 * v * (1 + .2 * cos(a)), -.03 * (1 - v * v) + .008 * o, .5 + .5 * v, mix(tone('#6d2a63'), v > .7 ? tone('#fff0e2') : ROSE, v ** 1.6)]; }).back(); b.back(); shade([b], { cell: .028, low: .45 }); return [b];
}
// twigs and dry grass, down, two speckled eggs. charm: the carved fish of Tomeu
function makeNest() {
  sow(341); const root = new THREE.Group(), g = tile(root, QPOS.nest, .8, 70), charm = new THREE.Group(), b = new Batch(4200), t = new Batch(700), c = new Batch(900), land = lie(QPOS.nest);
  b.use(STRAW, { tint: '#6b5334', l: .8 }).lathe([[.26, -.12], [.345, .02], [.345, .12], [.285, .155], [.2, .1], [.1, .06], [0, .055]], 16, { wob: .05, round: true });
  for (let i = 0; i < 92; i++) { const a = R() * TAU, k = R(), r = lerp(.22, .42, k) + jit(.02), y = .02 + .17 * sin(min(1, (1 - k) * .9 + .25) * PI * .62) + R() * .03, l = .1 + R() * .13, tilt = jit(.35), w = .0045 + R() * .006, q = s => { const e = a + s * l / r; return [cos(e) * (r + s * jit(.05)), max(land(cos(e) * r, sin(e) * r) + .01, y + s * tilt * .09 + jit(.01)), sin(e) * (r + s * jit(.05))]; };
    b.use(BARK, { tint: pick(['#a88f6e', '#8b7150', '#c4ab86', '#6f5940', '#b99b72']), rough: .9, vary: .2 }).tube([q(-1), q(0), q(1)], z => w * (1 - .5 * z), { k: 4 }); }
  for (let i = 0; i < 14; i++) { const a = R() * TAU, r = .36 + R() * .1, l = .16 + R() * .12; b.use(BARK, { tint: pick(['#a88f6e', '#7d6447']) }).tube([[cos(a) * r, .06 + R() * .06, sin(a) * r], [cos(a) * (r + l), .1 + R() * .1, sin(a) * (r + l)]], z => .007 - .005 * z, { k: 4 }); }
  for (let i = 0; i < 64; i++) { const a = R() * TAU, r = .19 + R() * .2, l = .07 + R() * .1, y = .1 + .1 * exp(-(((r - .3) / .07) ** 2)) + R() * .02, e = a + PI / 2 + jit(.6), c = cos(e) * l, d = sin(e) * l, X = cos(a) * r, Z = sin(a) * r; b.use(PLAIN, { tint: pick(['#e0c98c', '#cdb272', '#ecdba6', '#b89d5e']), rough: .85 }).tube([[X - c, y - .015, Z - d], [X + jit(.01), y + .008, Z + jit(.01)], [X + c, y + jit(.03), Z + d]], .0024, { k: 3 }); }
  for (let i = 0; i < 6; i++) { const a = R() * TAU, r = .12 + R() * .14; t.use({ skin: 'petal', tint: '#f4ead8', rough: .9, sway: .3, phase: R() }).card([cos(a) * r, .085 + r * .2, sin(a) * r], [.017, 0, jit(.012)], [jit(.014), .006 + R() * .01, .030], [0, 1, 0]); }
  // olive-brown eggs with dark blotches
  const EGG = tone('#cfc7a0'), BLOT = tone('#4d3c2a'), FAINT = tone('#a39679'); for (const [x, z, ry, rz] of [[-.085, .03, .4, 1.25], [.01, -.085, 2.2, 1.4]]) { b.at(x, .115, z, ry, 0, rz); b.use(PLAIN, { rough: .5, su: .5, sv: .5 }).sheet(26, 20, (u, v) => { const a = u * TAU, e = v * PI, r = .044 * sin(e) * (1 - .14 * cos(e)), n = R(), blunt = .10 + .16 * sstep(.35, .8, 1 - v); return [cos(a) * r, .062 * cos(e), sin(a) * r, 1, n < blunt ? BLOT : n < blunt * 2.2 ? FAINT : EGG]; }); b.back(); }
  // the fish: olive wood, polished by twenty years in a pocket
  { const OLIVE = { ...PLAIN, skin: 'plank', rough: .2, su: .5, sv: 1.4 }, LIGHT = tone('#e6b16c'), DARKW = tone('#7a4820'); c.at(.07, .17, .02, -.5, -.35, .18).use(OLIVE).sheet(16, 20, (u, v) => { const a = u * TAU, x = lerp(-.115, .085, v), k = sin(clamp(v * .93 + .05) * PI) ** .62 * (1 - .3 * v), y = .05 * k, z = .021 * k; return [x, sin(a) * y, cos(a) * z, 1, mix(LIGHT, DARKW, sstep(.5, .8, .5 + .5 * sin(sin(a) * y * 190 + x * 30 + 2 * cloud(x * 20, 1))) * .6)]; }, { flip: true, tu: 1, tv: 1 });
    for (const s of [-1, 1]) { c.use(OLIVE, { tint: '#d49a58' }).board([.07, s * .003, 0], [.14, s * .042, 0], .035, .012, { up: [0, 0, 1], to: 1.2, e: .003 }); for (const x of [-.02, .01, .04]) { const p = []; for (let i = 0; i < 6; i++) { const a = (i / 5 - .5) * 1.7; p.push([x + cos(a) * .014, sin(a) * .032, s * (.0212 - .0022 * abs(i - 2.5))]); } c.use(PLAIN, { tint: '#5f3516', rough: .6 }).tube(p, .0014, { k: 3 }); } c.use(PLAIN, { tint: '#2a1608', rough: .1 }).ball(-.072, .012, s * .0165, .0062, 6); }
    c.use(OLIVE, { tint: '#c88c4c' }).board([-.03, .045, 0], [.03, .06, 0], .02, .008, { up: [0, 0, 1], to: .5, e: .002 }); c.back(); }
  shade([b, t, c], { cell: .045, ground: land, soft: [t], lift: .6, low: .3 }); piece(b, M.solid, g); piece(t, M.thin, g, { shadow: false }).raycast = () => {}; piece(c, M.solid, charm); g.add(charm); touch(root, 0, .15, 0, .9, .4, .9); return { root, charm };
}
// cowries and wooden beads on a cord, for the neck of the player. About 18 centimetres wide, open side to the back
function makeNecklace() {
  sow(351); const root = new THREE.Group(), b = new Batch(2600), at = a => [sin(a) * .0875, .002 - .012 * cos(a) ** 3, cos(a) * .083 + .006]; b.use(PLAIN, { tint: '#6b4a30', rough: .9 }).tube(Array.from({ length: 29 }, (_, i) => at(i / 28 * TAU)), .0018, { k: 4 });
  for (let i = -4; i <= 4; i++) { const a = i * .29, p = at(a), s = 1 - abs(i) * .05; b.at(p[0], p[1] - .008, p[2] + .002, a, .2, 0, s).use(PLAIN, { rough: .14, su: .4, sv: .4 }).sheet(10, 6, (u, v) => { const e = u * TAU, t = v * PI; return [cos(e) * sin(t) * .0085, -cos(t) * .0135, sin(e) * sin(t) * .0062 * (sin(e) > 0 ? 1 : .5), 1, mix(tone('#fff3dc'), tone('#d79a5c'), (sin(e) > .35) * sin(t) * .75)]; }, { flip: true }); b.back(); if (i < 4) { const q = at(a + .145); b.use(PLAIN, { tint: i & 1 ? '#3f8f92' : '#b5552f', rough: .45 }).ball(q[0], q[1] - .001, q[2] + .001, .0042, 6); } }
  shade([b], { cell: .01, ground: null, low: .6 }); piece(b, M.solid, root); return root;
}

/* ================= herbs ================= */
const LEAF = { rough: .8, su: 1, sv: 1, vary: .16 };
// a flower of single petals around a small dome. [x, y, z], direction it looks to
function daisy(b, t, x, y, z, s, lean, turn) {
  b.at(x, y, z, turn, lean).use(PLAIN, { tint: pick(['#f5c21e', '#eeb014']), rough: .8 }).lathe([[s * .34, -.002], [s * .3, s * .16], [s * .14, s * .27], [0, s * .29]], 7, { round: true }); const n = 9, droop = -.1 - R() * .35; t.stack.push(t.m); t.m = b.m;
  for (let i = 0; i < n; i++) { const a = i / n * TAU + jit(.08), c = cos(a), d = sin(a), w = s * .42, l = s * (.92 + .16 * R()); t.use({ skin: 'petal', tint: '#fffdf6', ...LEAF, vary: .05, sway: 0 }).card([c * s * .26 + d * w / 2, s * .05, d * s * .26 - c * w / 2], [-d * w, 0, c * w], [c * l, droop * l, d * l], [c * .25, .95, d * .25], { lo: .86, hi: 1.08 }); } t.back(); b.back();
}
const HERBS = {
  // a low cushion of thyme in bloom between stones
  herb_thyme(b, t, land) {
    for (let i = 0; i < 9; i++) { const a = i * 2.4, r = .1 + R() * .22; b.use(BARK, { tint: '#8a6d50' }).tube([[0, land(0, 0) - .04, 0], [cos(a) * r * .5, .07 + R() * .03, sin(a) * r * .5], [cos(a) * r, .13, sin(a) * r]], q => .012 - .007 * q, { k: 4 }); }
    b.use({ skin: 'straw', tint: '#ffffff', rough: 1 }); mound(b, land, 0, 0, .39, .37, .17, (x, z, k) => mix(tone('#5f7040'), tone('#46542f'), k), { k: 16, n: 5 });
    const put = (n, s, up, tints, skin, long) => { for (let i = 0; i < n; i++) { const e = sqrt((i + .5) / n), a = i * 2.4 + jit(.5), r = .40 * e, x = cos(a) * r, z = sin(a) * r, y = land(x, z) + .165 * (1 - e * e) + up + R() * .015, q = s * (.75 + .5 * R()), c = cos(a + jit(.8)), d = sin(a + jit(.8)), l = .15 + .75 * e;
      t.use({ skin, tint: pick(tints), ...LEAF, sway: .06, phase: R(), vary: .2 }).card([x - d * q * .5, y - q * .2, z + c * q * .5], [d * q, jit(.02), -c * q], [c * q * l * long, q * (1 - .55 * e) * long, d * q * l * long], [c * .45 * e, .9, d * .45 * e], { lo: up > .02 ? .92 : .62, hi: 1.12 }); } };
    put(150, .085, 0, ['#93a86a', '#83985a', '#a8b981', '#728a50'], 'sprig', 1.1); put(150, .034, .05, ['#eda6e4', '#dd8fdb', '#f5c4ec', '#cf7fd4', '#f2b4e6'], 'petal', 1);
    for (const [x, z, q] of [[.42, .14, .1], [-.36, -.24, .12], [.1, .44, .07]]) b.use(LIME, { tint: pick(DRY) }).rock(x, land(x, z) + q * .3, z, q * 1.3, q * .8, q);
    return [1.0, .4, 1.0];
  },
  // fennel, taller than a child: soft feathery leaves, flat yellow umbels
  herb_fennel(b, t, land) {
    for (let i = 0; i < 7; i++) { const a = i * 2.4 + jit(.3), lean = .12 + .18 * R(), h = i ? .84 + R() * .42 : 1.42, x0 = cos(a) * .07, z0 = sin(a) * .07, P = q => [x0 + cos(a) * lean * h * q ** 1.4, land(x0, z0) - .03 + h * q, z0 + sin(a) * lean * h * q ** 1.4];
      b.use(PLAIN, { tint: pick(['#a9ba5f', '#97ab54', '#b7c26c']), rough: .6 }).tube([0, .25, .5, .75, 1].map(P), q => .013 - .008 * q, { k: 5 });
      // each leaf is a bow with hair-thin threads on both sides
      for (let k = 0; k < 7; k++) { const q = .10 + k * .10, p = P(q), e = k * 2.4 + i, s = .32 * (1.1 - q * .7), c = cos(e), d = sin(e), tip = [p[0] + c * s, p[1] + s * .62, p[2] + d * s], mid = [p[0] + c * s * .5, p[1] + s * .42, p[2] + d * s * .5]; b.use(PLAIN, { tint: '#a7b962' }).tube([p, mid, tip], u => .004 - .003 * u, { k: 3 });
        for (let m = 0; m < 4; m++) { const u = .3 + m * .2, o = [lerp(p[0], tip[0], u), lerp(p[1], tip[1], u) + s * .11 * (1 - (2 * u - 1) ** 2), lerp(p[2], tip[2], u)], w = s * (.62 - .3 * u); for (const g of [-1, 1]) t.use({ skin: 'sprig', tint: pick(['#b6cc6a', '#a3bd5c', '#c8d884', '#93ad50']), ...LEAF, sway: .15 + q * .5, phase: i * .13 + k * .05 }).card([o[0] - c * w * .22, o[1], o[2] - d * w * .22], [c * w * .44, s * .06, d * w * .44], [-d * g * w * .8 + c * w * .5, w * (.35 + jit(.2)), c * g * w * .8 + d * w * .5], [0, 1, 0], { lo: .8, hi: 1.12 }); } }
      const T = P(1), umbel = (x, y, z, r, n) => { for (let m = 0; m < n; m++) { const e = m * 2.4, o = r * sqrt((m + .5) / n), c = cos(e) * o, d = sin(e) * o, Y = y + .085 - o * o / r * .34; b.use(PLAIN, { tint: '#b9c258' }).stick([x, y, z], [x + c, Y, z + d], .0018, 3); b.use({ skin: 'straw', tint: pick(['#f6cf2c', '#eebd1c', '#ffe05c', '#e2ae16']), rough: .9, su: 3, sv: 3, vary: .16 }).at(x + c, Y, z + d, R() * 6, jit(.3), jit(.3)).lathe([[r * .07, -.004], [r * .17, .008], [r * .12, .018], [0, .021]], 6, { wob: .2, round: true }).back(); } };
      umbel(...T, .125 + R() * .03, 19); if (i % 2 === 0) { const p = P(.8), e = a + 2, q = [p[0] + cos(e) * .13, p[1] + .17, p[2] + sin(e) * .13]; b.use(PLAIN, { tint: '#a9ba5f' }).stick(p, q, .0045, 4); umbel(...q, .085, 11); } }
    return [.9, 1.6, .9];
  },
  // a young sabina, the juniper of the coast, heavy with blue berries
  herb_sabina(b, t, land) {
    b.use(BARK, { tint: '#ffffff', rough: .9 }); limb(b, [[0, land(0, 0) - .15, 0], [.06, .3, .03], [-.05, .75, .05], [.02, 1.3, 0]], .085, .02, { k: 7, n: 9 }); for (const [a, h] of [[.6, .35], [2.7, .5], [4.6, .42]]) limb(b, [[.02, h - .15, .02], [cos(a) * .22, h + .14, sin(a) * .22], [cos(a) * .42, h + .5, sin(a) * .42]], .045, .012, { k: 6, n: 6 });
    // several round cushions of twigs that grow into each other
    const PUFFS = [[0, .62, 0, .50, .42], [.27, .82, .12, .36, .36], [-.26, .88, .14, .37, .38], [.02, .92, -.28, .37, .38], [.06, 1.22, .10, .36, .40], [-.10, 1.40, -.05, .30, .36], [.05, 1.68, .02, .20, .34], [.30, .50, -.22, .30, .28], [-.28, .48, -.18, .30, .28], [.05, .46, .36, .30, .26]];
    for (const [x, y, z, r, h] of PUFFS) { b.use({ skin: 'straw', tint: pick(['#5b6e44', '#52643d']), rough: 1, l: .8 }).at(x, y, z, R() * 6).lathe([[r * .3, -h * .62], [r * .68, -h * .3], [r * .76, h * .1], [r * .52, h * .5], [0, h * .72]], 8, { wob: .12, round: true }).back();
      const n0 = round(150 * r); for (let i = 0; i < n0; i++) { const up = 1 - (i + .5) / n0 * 1.7, o = sqrt(max(0, 1 - up * up)), a = i * 2.4 + jit(.3), c = cos(a) * o, d = sin(a) * o, s = .19 + R() * .05, sx = -sin(a), sz = cos(a), X = x + c * r * .74, Y = y + up * h * .74, Z = z + d * r * .74; t.use({ skin: 'sprig', tint: pick(['#7f9a5c', '#6d8750', '#8ba769']), ...LEAF, sway: .05, phase: R(), vary: .2 }).card([X - sx * s * .5 - cos(a) * up * s * .3, Y - s * .5 * (1 - abs(up) * .6), Z - sz * s * .5 - sin(a) * up * s * .3], [sx * s, 0, sz * s], [cos(a) * up * s * .8 + c * .05, s * (1.05 - abs(up) * .6), sin(a) * up * s * .8 + d * .05], [c * .85, .3 + up * .6, d * .85], { lo: .7, hi: 1.05 }); }
      const n = round(190 * r); for (let i = 0; i < n; i++) { const up = 1 - (i + .5) / n * 1.62, o = sqrt(max(0, 1 - up * up)), a = i * 2.4 + jit(.4), c = cos(a) * o, d = sin(a) * o, s = .135 + R() * .06, q = .80 + jit(.08), X = x + c * r * q, Y = y + up * h * q, Z = z + d * r * q, sx = -sin(a), sz = cos(a);
        t.use({ skin: 'sprig', tint: pick(['#8aa566', '#789257', '#9db877', '#6a834c']), ...LEAF, sway: .08 + .1 * Y, phase: R(), vary: .2 }).card([X - sx * s * .5, Y - s * .25, Z - sz * s * .5], [sx * s, jit(.03), sz * s], [c * s * .9, s * (.55 + .5 * up), d * s * .9], [c * .8, .45 + up * .5, d * .8], { lo: .58, hi: 1.12 });
        if (i % 6 === 0 && up > -.4) for (let k = 0; k < 3; k++) { const g = .014 + R() * .005; b.use(PLAIN, { tint: pick(['#8a4a34', '#6e3a30', '#9a5a3c', '#5f5a72']), rough: .6, vary: .1 }).ball(X + c * s * .55 + jit(.035), Y + s * .3 + jit(.035), Z + d * s * .55 + jit(.035), g, 7); } } }
    return [1.4, 1.9, 1.4];
  },
  // chamomile: white stars over feathery green
  herb_chamomile(b, t, land) {
    for (let i = 0; i < 150; i++) { const e = sqrt((i + .5) / 150), a = i * 2.4 + jit(.3), r = .46 * e, x = cos(a) * r, z = sin(a) * r, s = .15 + R() * .09, c = cos(a), d = sin(a); t.use({ skin: 'sprig', tint: pick(['#9dba62', '#86a653', '#b1c877', '#76974a']), ...LEAF, sway: .12, phase: R() }).card([x - d * s * .4, land(x, z), z + c * s * .4], [d * s * .8, 0, -c * s * .8], [c * s * (.15 + .4 * e), s * (.95 - .3 * e), d * s * (.15 + .4 * e)], [c * .4, .9, d * .4], { lo: .45, hi: 1.1 }); }
    for (let i = 0; i < 38; i++) { const e = sqrt((i + .5) / 38), a = i * 2.4 + 1 + jit(.3), r = .45 * e, x0 = cos(a) * r * .8, z0 = sin(a) * r * .8, x = cos(a) * r * 1.08, z = sin(a) * r * 1.08, h = land(x0, z0) + .36 - .14 * e * e + jit(.035); b.use(PLAIN, { tint: '#8fa957' }).tube([[x0, land(x0, z0), z0], [(x0 + x) / 2 + jit(.01), h * .6, (z0 + z) / 2], [x, h, z]], .0032, { k: 3 }); daisy(b, t, x, h, z, .034 + R() * .01, .1 + .5 * e, PI / 2 - a); }
    return [1.1, .5, 1.1];
  }
};
function makeHerb(k) {
  sow(361 + k.length * 7); const land = lie(QPOS[k], k.length), b = new Batch(5200), t = new Batch(6400), box = HERBS[k](b, t, land); shade([b, t], { cell: .08, ground: land, soft: [t], lift: .5, low: .34 });
  return small([[b, M.solid, { far: 60 }], [t, M.thin]], QPOS[k], 85, box);
}

export function buildFinds() {
  const nth = {}, next = k => (nth[k] = (nth[k] ?? -1) + 1), shore = x => shorePoint(x);
  return {
    herb: makeHerb, kiln: makeKiln, beacon: makeBeacon, nest: makeNest, ochre: makeOchre, mark: makeMark, chest: makeChest, flag: makeFlag, light: makeLight, ring: makeRing, necklace: makeNecklace,
    cairn: () => makeCairn(next('cairn')), cove: makeCove,
    wood() { const [b, t] = once('wood', woodShape); return small([[b, M.solid], [t, M.thin]], QPOS.wood[next('wood') % 3], 75, [1.2, .45, .6]); },
    feather() { const [b] = once('feather', featherShape); return small([[b, M.solid]], QPOS.feathers[next('feather') % 3], 60, [.4, .55, .6]); },
    cowrie() { const [b] = once('cowrie', cowrieShape); return small([[b, M.solid]], shore(QPOS.cowrieX[next('cowrie') % 8]), 45, [.4, .25, .4]); },
    murex() { const [b] = once('murex', murexShape); return small([[b, M.solid]], shore(QPOS.murexX), 55, [.6, .35, .5]); }
  };
}
