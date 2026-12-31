// The things of the quests: herbs, cairns, lime kiln, beacon, nest, shells, chest in the cove, race flag and rings.
// Built with the tools of props.js: one picture with all skins, soft edges, shade in the corners. Where they stand is in terrain.js, what they do in quests.js.
import * as THREE from '../lib/three.js';
import { ENV, GFX, GROUND, addTile, envUniforms, every } from './core.js';
import { H, QPOS, lerp, noise2, shorePoint, sstep } from './terrain.js';
import { solid } from './solid.js';
import { makeCove } from './cove.js';
import { BARK, Batch, CLAY, CLOTH, CORE, CUT, DRY, FINE, IRON, LIME, R, SANDS, SHADE, STRAW, V3, WOOD, bottle, bunch, bush, jit, lashing, limb, masonry, pick, piece, rope, shade, skinned, sow, tone, touch } from './props.js';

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
// Small things lie on the ground as it is drawn and lean with it. turn: how quests.js turns the thing, face: how it shall lie in the world, sink: how deep in the sand
const _y = V3(0, 1, 0), _q = new THREE.Quaternion(), _ray = new THREE.Raycaster(), under = (x, z) => { _ray.set(V3(x, 99, z), V3(0, -1, 0)); return _ray.intersectObjects(GROUND, false)[0]; };
function lay(o, [x, z], turn, face, sink = 0) {
  const h = under(x, z), g = o.children[0]; g.position.y = (h ? h.point.y - H(x, z) : 0) - sink; g.quaternion.setFromAxisAngle(_y, -turn);
  if (h) g.quaternion.multiply(_q.setFromUnitVectors(_y, V3().copy(h.face.normal).transformDirection(h.object.matrixWorld))); g.quaternion.multiply(_q.setFromAxisAngle(_y, face)); return o;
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
  const WARM = ['#f2cb8c', '#e4b878', '#fbdca4', '#d8a868', '#edc484', '#dfb27a', '#f8d49a'];      // it mostly lies in the shade of the hill: there the blue of the sky needs a warm stone
  b.use(LIME, { tint: '#a78f69', l: .62, vary: 0 }); for (const s of [-1, 1]) b.sheet(16, 1, (u, v) => { const x = s > 0 ? lerp(MO - .12, END, u) : lerp(-END, .12 - MO, u); return put(x, v ? rim(x) - .1 : -.25, -.04); });
  b.sheet(8, 1, (u, v) => { const x = lerp(-MO, MO, u); return put(x, v ? rim(x) - .1 : arch(x, .7), -.04); });
  masonry(b, put, -END, END, -.16, 2.5, { hh: [.15, .30], ww: [.24, .66], d: .062, gap: .002, j: .017, edge: .84, soft: .06, tints: WARM, pen: { ...LIME, vary: .14 }, holes,
    stain: (x, y) => (.9 + .16 * sstep(0, .8, y) + (cloud(x * .8 + 7, y * .8) - .5) * .3) * (1 - .55 * exp(-((x / .6) ** 2)) * sstep(1.2, 1.7, y)) });
  // the gate: wedge stones and its two posts, then the passage through the thick wall
  const pol = (r, a) => [cos(a) * r, MH + sin(a) * r]; for (let i = 0; i < 9; i++) { const p = i / 9 * PI + .012, q = (i + 1) / 9 * PI - .012; b.use(LIME, { tint: pick(WARM), vary: .16 }).face(put, [pol(MW, p), pol(MO + jit(.03), p), pol(MO + jit(.03), q), pol(MW, q)], .12, { l: .66 + R() * .12 }); }
  for (const s of [-1, 1]) for (let i = 0, y = -.16; i < 3; i++, y += .32) { const [p, q] = s > 0 ? [MW, MO] : [-MO, -MW]; b.use(LIME, { tint: pick(WARM), vary: .16 }).face(put, [[p, y + .008], [q, y + .008], [q, y + .312], [p, y + .312]], .11, { l: .8 }); }
  const prof = u => { const k = u * 16; return k <= 4 ? [MW, lerp(-.16, MH, k / 4)] : k >= 12 ? [-MW, lerp(MH, -.16, (k - 12) / 4)] : pol(MW, (k - 4) / 8 * PI); };
  b.use(LIME, PLAIN, { skin: 'stone', rough: 1 }).sheet(16, 3, (u, v) => { const [x, y] = prof(u); return [...put(x, y, .07 - .75 * v), 1 - .3 * v, mix(LOAM, SOOT, sstep(-.15, .55, v + .5 * cloud(u * 9, v * 5) - .3))]; }, { tu: 4, tv: 1 });
  // inside: burnt black below, glazed white by the lime above
  const inner = (a, y) => [sin(a) * IN, y, cos(a) * IN, .9, mix(SOOT, mix(LOAM, CREAM, .5 * cloud(a * 9, y * 5)), sstep(.5, 2.2, y + cloud(a * 7 + 5, y * 3) * .9 - .3))];
  b.sheet(30, 5, (u, v) => { const a = lerp(GATE, TAU - GATE, u); return inner(a, lerp(-.1, rim((a > PI ? a - TAU : a) * RB) - .06, v)); }, { flip: true, tu: 7, tv: 1.6 });
  b.sheet(4, 2, (u, v) => { const a = lerp(-GATE, GATE, u), x = a * RB; return inner(a, lerp(arch(x, MW), rim(x) - .06, v)); }, { flip: true, tu: 1, tv: 1 });
  b.sheet(48, 2, (u, v) => { const a = (u - .5) * TAU, x = a * RB, y = rim(x) - .07 + .05 * (v === .5), r = v ? v < 1 ? (IN + RB) / 2 : RB - .07 * y + .02 : IN; return [sin(a) * r, y, cos(a) * r, .85, LOAM]; }, { flip: true, tu: 9, tv: .6 });
  mound(b, () => 0, 0, 0, IN + .1, IN + .1, .3, (x, z, k) => mix(SOOT, tone('#7d756a'), sstep(.55, .85, cloud(x * 2.3, z * 2.3 + 4)) * (1 - k * .6)), { k: 20, n: 6 });
  // loose stones: along the broken rim, and what has rolled down
  for (let i = 0; i < 44; i++) { const a = (i + jit(.4)) / 44 * TAU - PI, x = a * RB, s = .08 + .12 * R(), r = lerp(IN + .12, RB - .2, R()); b.use(LIME, { tint: pick(WARM), vary: .2 }).rock(sin(a) * r, rim(x) + s * .12, cos(a) * r, s * 1.5, s * .62, s * 1.15, { dent: .34 }); }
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
  sector(17, .72, 1.05, DRY, .9, 0); sector(7, .3, .71, ['#5b4d40', '#6d5c4b', '#4a3e34'], .6, .3);
  b.use(PLAIN, { skin: 'stone', rough: 1 }); mound(b, () => TOP, 0, 0, .66, .66, .07, (x, z, k) => mix(ASH, SOOT, sstep(.2, .9, k * .8 + .7 * cloud(x * 5, z * 5) - .25)), { k: 18, n: 6 });
  // the ring: natural stones, black where the fire has licked them for centuries. One has fallen over the edge
  for (let i = 0; i < 11; i++) { const a = (i + jit(.14)) / 11 * TAU, s = .20 + R() * .04, r = .85 + jit(.02), h = .095 + .05 * R(), from = b.n; b.use(LIME, { tint: pick(['#d6bd98', '#c4a882', '#e0c9a6', '#b59b7a']), vary: .16 }).rock(cos(a) * r, TOP + h * .6, sin(a) * r, .15 + R() * .03, h, s * 1.14, { ry: -a + jit(.2), n: 3, dent: .42 });
    for (let k = from; k < b.n; k++) { const x = b.p[k * 3], y = b.p[k * 3 + 1] - TOP, z = b.p[k * 3 + 2], q = Math.hypot(x, z), soot = clamp(sstep(.92, .72, q + .10 * cloud(x * 9, z * 9 + y * 6)) + .4 * sstep(.10, .26, y) * sstep(.92, .74, q)); for (let e = 0; e < 3; e++) b.c[k * 12 + e] *= 1 - .66 * soot; } }
  b.use(LIME, { tint: '#b39a7c' }).rock(1.34, land(1.34, .5) + .05, .5, .21, .11, .16, { n: 3, dent: .4 });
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
  // the beds from below: where each begins, its colour, how far it stands out (hard ones do, soft ones have crumbled away). rows: three heights in each bed, so their edges stay sharp
  const C = ['#dcb77c', '#d39a48', '#c97b3a', '#b8602d', '#a34d27', '#a5814f'].map(tone), BEDS = [[-.6, 3, 0], [.12, 4, -.05], [.34, 3, -.01], [.62, 2, -.05], [.80, 1, .05], [.90, 2, -.04], [1.08, 0, .06], [1.20, 1, -.02], [1.44, 5, .05], [1.9]], rows = [];
  for (let i = 0; i < BEDS.length - 1; i++) { const [h, c, o] = BEDS[i], H1 = BEDS[i + 1][0], over = (BEDS[i + 1][2] ?? 0) > o; for (const [y, q, l] of [[h + .012, o - .012, o > (BEDS[i - 1] || [0, 0, 0])[2] ? .86 : .98], [lerp(h, H1, .5), o, 1], [H1 - .012, o - .004, over ? .74 : 1.1]]) rows.push([max(y, -.12), C[c], q, l]); }
  // a shoulder of the wall, steeper than the slope behind it, above it the ground closes again
  const wall = (y, z) => { let x = .8; while (x > -3 && land(x, z) < y) x -= .05; return x; }, N = rows.length;
  b.use(PLAIN, { skin: 'stone', rough: .96, su: .9, sv: .9 }).sheet(40, N + 5, (u, v) => { const t = abs(2 * u - 1), z = lerp(-1.75, 1.75, u), e = 1 - t ** 3.2, i = round(v * (N + 5)), k = max(0, i - N + 1) / 6, [h, c, o, l] = rows[min(i, N - 1)], top = 1.32 + .4 * cloud(z * .9 + 4, 1.7) - .35 * t, wave = .10 * sin(z * 1.4 + 1) + .05 * sin(z * 3.7) + .03 * (cloud(z * 6, h * 9) - .5), y = min(h - wave, top);
    const pit = exp(-(((z + .1) / .46) ** 2) - ((y - .5) / .30) ** 2), n = cloud(z * 2.4 + 9, y * 2.2) - .5, face = lerp(wall(.3, z), wall(y, z), .55) + .24 * e - .5 * (1 - e) + o * (1 - .8 * pit) + .22 * n * e - .26 * pit + .05 * (cloud(z * 9, h * 14) - .5) + .035 * (cloud(z * 21, h * 6) - .5);
    const x1 = wall(top + .06, z) - .16, X1 = lerp(face, x1, k ** .8), Y1 = k ? lerp(top, land(x1, z) - .08, k ** 1.4) + .06 * sin(k * PI) * e + .05 * cloud(z * 5, k * 4) : y; return [X1, Y1, z, (y < top ? l : 1) * (.9 + .2 * cloud(z * 5, h * 7)) * (1 - .25 * pit), mix(mix(c, C[4], .8 * pit), tone('#9a7443'), min(1, k * 1.6))]; }, { flip: true, tu: 3, tv: 2.4 });
  // clods and crumbs: a few big ones, many along the foot of the wall. In front of the hollow a heap of loose earth
  const CLOD = ['#c5722e', '#b05a28', '#d39546', '#a04c22', '#dba650'], clod = (x, z, s) => b.use(PLAIN, { skin: 'stone', tint: pick(CLOD), rough: .95, vary: .2, su: 1.2, sv: 1.2 }).rock(x, land(x, z) + s * .3, z, s * 1.3, s * .8, s, { n: s > .1 ? 2 : 1 });
  for (let i = 0; i < 22; i++) clod(.5 + R() ** 1.5 * 1.3, jit(1.4), .03 + R() ** 3 * .14); for (let i = 0; i < 34; i++) { const z = lerp(-1.62, 1.62, (i + R()) / 34), t = abs(z / 1.75), x = lerp(wall(.3, z), wall(0, z), .55) + .24 - .74 * t ** 3.2; clod(x + jit(.07), z, .035 + .05 * R()); }
  b.use(PLAIN, { skin: 'stone', rough: 1, su: 1.7, sv: 2.6 }); mound(b, land, .74, -.12, .42, .52, .17, (x, z, k) => mix(C[3], C[2], clamp(cloud(x * 7, z * 7) * 1.1 - .2 + k * .3)), { k: 20, n: 7 });
  for (let i = 0; i < 26; i++) { const a = R() * TAU, k = .25 + .8 * sqrt(R()), x = .74 + cos(a) * .42 * k, z = -.12 + sin(a) * .52 * k; b.use(PLAIN, { skin: 'stone', tint: pick(CLOD), rough: .95, vary: .2, su: 1.2, sv: 1.2 }).rock(x, land(x, z) + .14 * max(0, 1 - k * k), z, .03 + .04 * R(), .025 + .025 * R(), .03 + .03 * R(), { n: 1 }); }
  // what the last painter left: a bowl with pigment and a small scraper
  const y = land(1.2, .62) + .01; b.at(1.2, y, .62).use(CLAY, { tint: '#b06a44' }).lathe([[.08, 0], [.125, .05], [.145, .1], [.135, .105], [.115, .06]], 12); b.use(PLAIN, { tint: '#a8482a', rough: 1 }).lathe([[.118, .068], [.06, .1], [0, .115]], 10).back();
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
// a gull feather: pale, grey towards the edge, with a black tip that has a white spot. Its barbs run out and forward from the quill, a few have come apart, at its foot there is down
function featherShape() {
  sow(311); const t = new Batch(900), WHITE = tone('#d8d5cd'), GREY1 = tone('#87919b'), INK = tone('#2b2a30'), L = .62, cut = [[.34, 1], [.52, -1], [.70, 1]]; t.at(0, .05, .02, 0, .52, .62);      // its quill sticks in the ground, so it can be seen above the grass
  const spine = v => { const s = v * L; return [.05 * sin(v * 2.3) - .02, .012 + .1 * v ** 1.6 * (1 - .35 * v), .16 - s]; };
  // every row of corners is one barb, no two are quite equally light
  for (const s of [-1, 1]) { const barb = Array.from({ length: 53 }, () => .86 + .2 * R()); t.use(PLAIN, { rough: .7 }).sheet(4, 52, (u, v) => { const p = spine(.13 + v * .87); let w = (s > 0 ? .080 : .048) * min(1, (v + .05) * 5) ** .7 * sqrt(max(0, 1 - v ** 6)); for (const [c, q] of cut) if (q === s) w *= 1 - .55 * exp(-(((v - c) / .012) ** 2)) * u;
    const tip = sstep(.70, .76, v + u * .06) * (1 - .97 * exp(-(((v - .885) / .032) ** 4) - ((u - .5) / .38) ** 4)), c = mix(mix(WHITE, GREY1, sstep(.15, .95, u) * (s > 0 ? .9 : .45)), INK, tip), X = w * u; return [p[0] + s * X, p[1] + .022 * sin(u * PI * .75) - .012 * u, p[2] + X * .85, (1.08 - .16 * u) * barb[round(v * 52)], c]; }, { flip: s < 0, off: 0 }); }
  for (let i = 0; i < 9; i++) { const v = .10 + i * .012, l = .05 + R() * .03; spray(t.use({ skin: 'thread', tint: '#e6e2d8', rough: 1, sway: .12, phase: R(), vary: .1, su: 1, sv: 1 }), spine(v), [i % 2 ? 1 : -1, .4 + jit(.5), .3 + jit(.5)], l, l, [0, 1, 0], { lo: 1.1, hi: 1.2 }); }
  t.use(PLAIN, { tint: '#d5c8aa', rough: .4 }).tube(Array.from({ length: 12 }, (_, i) => { const p = spine(i / 11 * .97); return [p[0], p[1] + .004, p[2]]; }), q => .0072 * (1 - q * .85), { k: 5 }); const foot = V3(...spine(0)).applyMatrix4(t.m); shade([t], { cell: .03, low: .62, soft: [t] }); return [t, foot];
}
// A cowrie: high polished back with dark spots, pale sides, and below the long slit between two rows of teeth. The skin is painted once around (lower half of `shell` in props.js).
// It leans on its side in the sand, so the back and the slit can be seen together
const COWRIE = [[.02, .30, 0, '#2a1208', .4], [.05, .10, 5, '#8a4f28', .7], [.11, .01, 10, '#eab583'], [.36, -.015, 20, '#f6d9b6'], [.66, .02, 33, '#fdeace'], [.90, .14, 46, '#fde6c4'], [1, .33, 59, '#f2c388'], [.97, .54, 73, '#d08a45'], [.84, .74, 87, '#b9682a'], [.60, .90, 101, '#ab5a20'], [.31, .98, 115, '#a8571f'], [0, 1, 127.5, '#b06024']];
function cowrie(b, L, nv, side = COWRIE) {      // L: half its length. x: along the slit, y: up
  const n = side.length - 1, W = L * .65, HH = L; b.use(PLAIN, { skin: 'shell', rough: .1 }).sheet(n * 2, nv, (u, v) => {
    const i = Math.round(u * n * 2), k = i > n ? n * 2 - i : i, sg = i > n ? -1 : 1, s = -cos(v * PI), e = max(0, 1 - s * s), wide = W * e ** .42 * (1 - .15 * s), high = HH * e ** .46 * (1 - .1 * s), [z, y, px, hex, l = 1] = side[k], tip = sstep(.86, 1, abs(s)) * sstep(40, 80, px);
    return [L * s, HH * .3 * (1 - e ** .5) + y * high, sg * z * wide + L * (.05 * s + .09 * s * s) * (1 - sstep(.2, .8, z)) * e ** .4 * (y < .5 ? 1 : 0), l, mix(tone(hex), tone('#6b3216'), tip * .6), (i > n ? 255 - px : px + .5) / 256, (1 + 125 * (s + 1) / 2) / 256]; }, { off: 0, flip: true });
}
function cowrieShape() { sow(321); const b = new Batch(700); b.at(0, .012, 0, 0, -.92, .07); cowrie(b, .083, 22); b.back(); shade([b], { cell: .02, low: .6 }); return [b]; }
// A murex (Bolinus brandaris): a round last whorl under a low spire with steps, a long straight beak, firm spines on every rib, the mouth violet inside.
// Built like the animal does it: a line from seam to beak runs round and round and grows. The axis lies along x, the tip of the spire at the back
function murexShape() {
  sow(331); const b = new Batch(2600), G = 1.6, NT = 5, RIBS = 7, X0 = -.185, A0 = 1.15, OPEN = 1 / RIBS, SAND = tone('#f8cd8e'), PALE = tone('#fff2da'), EARTH = tone('#b0602a'), P = { ...PLAIN, skin: 'shell', rough: .34 };
  // the line: along the axis, radius, how much of it stays the same all around, place in the skin
  const LINE = [[.085, .044, 0, 2], [.096, .064, 0, 38], [.108, .083, 0, 70], [.128, .087, 0, 96], [.152, .080, .1, 128], [.176, .062, .3, 156], [.196, .042, .6, 178], [.214, .027, .85, 196], [.240, .0195, 1, 212], [.290, .0155, 1, 226], [.345, .0125, 1, 240], [.402, .007, 1, 254]], last = LINE.length - 1;
  const size = t => G ** (t - NT), rib = t => { const q = ((t - NT) * RIBS % 1 + 1) % 1, d = min(q, 1 - q); return exp(-((d / .2) ** 2)); }, gap = k => lerp(OPEN, .06, sstep(6, 9, k));
  const at = (t, k, wide = 1) => { const [x, r, c] = LINE[k], a = A0 + (NT - t) * TAU, q = r * lerp(size(t), 1, c) * (1 + (.1 * rib(t) - .03) * (1 - c)) * wide; return [X0 + x * lerp(size(t), 1, min(1, c * 1.2)), sin(a) * q, cos(a) * q]; };
  const skin = (t, k) => { const q = (((t - NT) * RIBS % 2) + 2) % 2; return [LINE[k][3] / 256, (130 + 123 * abs(q - 1)) / 256]; }, colour = (t, k) => mix(mix(SAND, EARTH, k === 0 ? .6 : .35 * cloud(t * 9, k * 1.7)), PALE, max(rib(t) * .6, sstep(8, 11, k)));
  b.at(0, .055, 0, -.72, -.2, -.25).use(P).sheet((RIBS - 1) * 3, last, (u, v) => { const k = round(v * last), t = NT - u * (1 - gap(k)); return [...at(t, k), k ? 1 : .5, colour(t, k), ...skin(t, k)]; }, { off: 0, flip: true });
  // the turns above it: only from the seam to a little below the shoulder, the rest is inside the next turn
  b.sheet(RIBS * 9, 3, (u, v) => { const k = round(v * 3), t = NT - 1 - u * 3; return [...(k < 3 ? at(t, k) : at(t + 1, 0)), k % 3 ? 1 : .5, colour(t, k), ...skin(t, k)]; }, { off: 0, flip: true });
  b.use(P, { tint: '#eebf84' }).ball(X0 + .006, 0, 0, .008, 6);
  // the mouth: a hollow from the lip to the turn before, below it narrows to the open channel of the beak
  const DEEP = tone('#3d1450'), ROSE = tone('#d58aa6'), LIP = tone('#ffe3cc'), hollow = (v, k) => { const p = at(NT, k), q = at(NT - 1 + gap(k), k), d = 1 - .5 * sin(v * PI); return [lerp(p[0], q[0], v), lerp(p[1], q[1], v) * d, lerp(p[2], q[2], v) * d]; };
  b.use(PLAIN, { rough: .16 }).sheet(5, last, (u, v) => { const k = round(v * last), e = abs(2 * u - 1); return [...hollow(u, k), .4 + .6 * e * e, mix(mix(DEEP, ROSE, sstep(.1, .75, e)), LIP, max(sstep(.75, 1, e), .5 * sstep(7, 9, k)))]; });
  b.use(PLAIN, { tint: '#fff0dc', rough: .2 }).tube(Array.from({ length: 9 }, (_, i) => at(NT, i, 1.01)), s => .003 + .0042 * sin(min(1, s * 1.15) * PI), { k: 5 });
  // spines: rooted wide in the ribs, straight and firm, pale at the tip. p: root, d: direction, l: length, w: thickness
  const spine = (p, d, l, w) => { const D = V3(...d), N = V3(1, 0, 0).cross(D).normalize(), B = D.clone().cross(N), T = pick([SAND, PALE]); b.use(PLAIN, { rough: .3 }).sheet(5, 3, (u, v) => { const j = round(v * 3), m = [0, .2, .55, 1][j], r = w * [1.5, .8, .42, .05][j], c = cos(u * TAU) * r, s = sin(u * TAU) * r;
    return [p[0] + d[0] * l * m - l * .12 * m * m + N.x * c + B.x * s, p[1] + d[1] * l * m + N.y * c + B.y * s, p[2] + d[2] * l * m + N.z * c + B.z * s, 1, mix(mix(T, SAND, .5), PALE, m)]; }); };
  const row = (t, k, l, w, back) => { const a = A0 + (NT - t) * TAU, c = cos(back), g = size(t); spine(at(t, k, .95), [-sin(back), sin(a) * c, cos(a) * c], l * g + jit(.004), w * g); };      // back: how far they lean towards the spire
  for (let i = 0; i < RIBS; i++) { const t = NT - (i + .02) / RIBS; row(t, 2, .066, .0112, .42); if (i < RIBS - 1) row(t, 4, .044, .0092, .05); row(t - 1, 2, .044, .0085, .5); if (i % 2) row(t - 2, 2, .026, .008, .5); }
  for (const [i, x, l] of [[1, .222, .026], [2.6, .226, .024], [4.6, .22, .026], [1.7, .262, .017], [3.6, .266, .016], [5.7, .258, .017]]) { const a = A0 + i / RIBS * TAU, c = [sin(a), cos(a)]; spine([X0 + x, c[0] * .014, c[1] * .014], [-.29, c[0] * .957, c[1] * .957], l + .005, .0045); }
  b.back(); shade([b], { cell: .028, low: .45 }); return [b];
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
// one twig or leaf on a card. p: its foot, d: where it grows to, l: length, w: width, n: where it looks to (its front is always the side that is seen from outside)
function spray(t, p, d, l, w, n, o) {
  const L = Math.hypot(...d) || 1, [x, y, z] = d.map(e => e / L), q = o.roll ?? R() * TAU, h = Math.hypot(x, z), ax = h > .05 ? -z / h : 1, az = h > .05 ? x / h : 0, bx = y * az, by = z * ax - x * az, bz = -y * ax, c = cos(q) * w, s = sin(q) * w; let u = [ax * c + bx * s, by * s, az * c + bz * s];
  if ((u[1] * z - u[2] * y) * n[0] + (u[2] * x - u[0] * z) * n[1] + (u[0] * y - u[1] * x) * n[2] < 0) u = u.map(e => -e); t.card(p.map((e, i) => e - u[i] / 2), u, [x * l, y * l, z * l], n, o);
}
const HERBS = {
  // a low cushion of thyme in bloom between stones
  herb_thyme(b, t, land) {
    for (let i = 0; i < 9; i++) { const a = i * 2.4, r = .1 + R() * .22; b.use(BARK, { tint: '#8a6d50' }).tube([[0, land(0, 0) - .04, 0], [cos(a) * r * .5, .07 + R() * .03, sin(a) * r * .5], [cos(a) * r, .13, sin(a) * r]], q => .012 - .007 * q, { k: 4 }); }
    b.use({ skin: 'straw', tint: '#ffffff', rough: 1 }); mound(b, land, 0, 0, .40, .37, .19, (x, z, k) => mix(tone('#5f6a40'), tone('#46502f'), k), { k: 16, n: 5 });
    // e: 0 on top .. 1 at the rim, lift: how high over the cushion its foot sits
    const put = (n, l, lift, out, tints, o) => { for (let i = 0; i < n; i++) { const e = sqrt((i + .5) / n), a = i * 2.4 + jit(.5), r = .39 * e, c = cos(a), d = sin(a), x = c * r, z = d * r, q = l * (.75 + .5 * R()); t.use({ tint: pick(tints), ...LEAF, sway: .05, phase: R(), vary: .2, ...o });
      spray(t, [x, land(x, z) + .19 * (1 - e * e) + lift, z], [c * e * out + jit(.35), 1, d * e * out + jit(.35)], q, q * (o.wide || 1), [c * .55 * e, .85, d * .55 * e], { lo: o.lo ?? .55, hi: 1.12, uv: o.uv, kite: o.kite }); } };
    put(130, .15, -.05, 1.1, ['#97a67e', '#83946c', '#a8b492', '#74865c'], { skin: 'twig' });
    // over it the blossom: small round heads at the tips of the twigs, each of two cards that cross, some still in bud and darker
    for (let i = 0; i < 210; i++) { const e = sqrt((i + .5) / 210), a = i * 2.4 + jit(.6), c = cos(a), d = sin(a), r = .40 * e, x = c * r, z = d * r, h = .19 * (1 - e * e) + .075 + .05 * R(), q = .040 + .022 * R(), m = pick(['#d79fdc', '#c287cf', '#e3b9e6', '#b27cc4', '#cf95d6', '#9f6fb0']);
      for (const n of [[c * e, .9, d * e], [c * .9 + jit(.5), .35, d * .9 + jit(.5)]]) bunch(t, 'ball', [x + c * e * .04, land(x, z) + h, z + d * e * .04], n, q, m, .86 + .22 * (1 - e), .05); }
    for (const [x, z, q] of [[.42, .14, .1], [-.36, -.24, .12], [.1, .44, .07]]) b.use(LIME, { tint: pick(DRY) }).rock(x, land(x, z) + q * .3, z, q * 1.3, q * .8, q);
    return [1.0, .5, 1.0];
  },
  // fennel, as tall as a man: bare stems with flat yellow umbels, far below them leaves like green smoke
  herb_fennel(b, t, land) {
    for (let i = 0; i < 8; i++) { const a = i * 2.4 + jit(.3), lean = .10 + .20 * R(), h = i ? 1.02 + R() * .5 : 1.66, x0 = cos(a) * .08, z0 = sin(a) * .08, P = q => [x0 + cos(a) * lean * h * q ** 1.4, land(x0, z0) - .03 + h * q, z0 + sin(a) * lean * h * q ** 1.4];
      b.use(PLAIN, { tint: pick(['#a3b562', '#90a556', '#b3bf70']), rough: .6 }).tube([0, .25, .5, .75, 1].map(P), q => .013 - .008 * q, { k: 5 });
      // each leaf is a cloud of threads on cards that cross. Low down they are long and arch to the outside, further up they get smaller
      for (let k = i % 2; k < 7; k++) { const q = (.02 + k * .105) * (i ? 1 : .9), p = P(q), e = k * 2.4 + i * 1.3, l = (k < 2 ? .46 : .42 - .038 * k) * (.88 + .24 * R()), c = cos(e), d = sin(e), up = k < 2 ? 1.1 + .5 * R() : .55 + .12 * k, w = l * (k < 2 ? .62 : .82), sw = { skin: 'thread', tint: pick(['#9cbc6a', '#88a85a', '#aec97e', '#7c9a52']), ...LEAF, sway: .12 + q * .4, phase: i * .13 + k * .05 };
        b.use(PLAIN, { tint: '#a2b465' }).stick(p, [p[0] + c * l * .5, p[1] + l * .5 * up, p[2] + d * l * .5], .0035, 3, .0015); for (const roll of k < 5 ? [0, 1.35] : [.4]) { t.use(sw); spray(t, p, [c, up, d], l, w, [c * .35, .9, d * .35], { lo: .62, hi: 1.12, roll: roll + jit(.25) }); } }
      const T = P(1), umbel = (x, y, z, r, n) => { for (let m = 0; m < n; m++) { const e = m * 2.4, o = r * sqrt((m + .5) / n), c = cos(e) * o, d = sin(e) * o, Y = y + .085 - o * o / r * .34; b.use(PLAIN, { tint: '#b9c258' }).stick([x, y, z], [x + c, Y, z + d], .0018, 3); b.use({ skin: 'straw', tint: pick(['#f6cf2c', '#eebd1c', '#ffe05c', '#e2ae16']), rough: .9, su: 3, sv: 3, vary: .16 }).at(x + c, Y, z + d, R() * 6, jit(.3), jit(.3)).lathe([[r * .07, -.004], [r * .17, .008], [r * .12, .018], [0, .021]], 5, { wob: .2, round: true }).back(); } };
      umbel(...T, .125 + R() * .03, 17); if (i % 2 === 0) { const p = P(.8), e = a + 2, q = [p[0] + cos(e) * .13, p[1] + .17, p[2] + sin(e) * .13]; b.use(PLAIN, { tint: '#a9ba5f' }).stick(p, q, .0045, 4); umbel(...q, .085, 11); } }
    return [.9, 1.8, .9];
  },
  // an old sabina, the juniper of the coast: a twisted trunk, the crown in clouds that the wind has pushed to one side, a dead branch bleached by the salt, brown berries
  herb_sabina(b, t, land) {
    const wood = { light: tone('#e2c9ab'), dark: tone('#7a5a44') }, dead = { light: tone('#f3ece0'), dark: tone('#a89c8b') }; b.use(BARK, { tint: '#ffffff', rough: .9 });
    limb(b, [[0, land(0, 0) - .15, 0], [.12, .24, -.04], [-.04, .52, .10], [.10, .86, .22], [.02, 1.22, .26]], .10, .025, { k: 7, n: 12, flare: .5, ...wood });
    // boughs, each begins in the middle of the trunk
    for (const [a, l, x, y, z] of [[.2, .46, .09, .32, -.01], [3.0, .44, .03, .39, .03], [1.6, .5, -.03, .48, .08]]) limb(b, [[x, y, z], [cos(a) * l * .5, y + .16, .1 + sin(a) * l * .5], [cos(a) * l, y + .40, .12 + sin(a) * l]], .05, .012, { k: 6, n: 7, ...wood });
    limb(b, [[.04, .30, -.02], [.10, .50, -.26], [-.02, .74, -.44], [.06, 1.02, -.56]], .034, .005, { k: 5, n: 9, ...dead }); limb(b, [[.07, .58, -.34], [.2, .74, -.46], [.24, .92, -.52]], .015, .003, { k: 4, n: 5, ...dead });
    const CLOUDS = [[.04, 1.32, .30, .42, .24], [.36, 1.04, .22, .34, .22], [-.32, 1.02, .26, .36, .23], [.02, .98, .60, .37, .23], [.34, .76, .50, .29, .19], [-.28, .74, .56, .30, .19], [-.46, .74, .04, .25, .17], [.46, .70, -.02, .24, .16], [.02, 1.50, .16, .25, .19], [.0, .86, -.14, .24, .16]];
    for (const [x, y, z, r, h] of CLOUDS) { b.use({ skin: 'straw', tint: pick(['#4a5a35', '#42502e']), rough: 1, l: .7 }).at(x, y, z, R() * 6).lathe([[0, -h * .5], [r * .5, -h * .42], [r * .72, h * .05], [r * .5, h * .5], [0, h * .66]], 8, { wob: .14, round: true }).back();
      const n = round(250 * r); for (let i = 0; i < n; i++) { const up = 1 - (i + .5) / n * 1.66, o = sqrt(max(0, 1 - up * up)), a = i * 2.4 + jit(.5), c = cos(a) * o, d = sin(a) * o, l = .17 + R() * .11, g = .5 + .14 * R();
        t.use({ skin: 'twig', tint: pick(['#7f9860', '#6b8652', '#92a86c', '#5a7448', '#758e58']), ...LEAF, sway: .03 + .05 * y, phase: R(), vary: .22 }); spray(t, [x + c * r * g, y + up * h * g, z + d * r * g], [c + jit(.45), up * .8 + .42 + jit(.3), d + jit(.45)], l, l * .95, [c * .8, .42 + up * .5, d * .8], { lo: .55, hi: 1.14 });
        if (i % 9 === 0 && up > -.3) for (let k = 0; k < 3; k++) b.use(PLAIN, { tint: pick(['#a4532c', '#8b4326', '#b8683a', '#9a4a30']), rough: .5, vary: .1 }).ball(x + c * r * .98 + jit(.05), y + up * h * .98 + .05 + jit(.04), z + d * r * .98 + jit(.05), .013 + R() * .005, 5); } }
    return [1.4, 1.9, 1.4];
  },
  // chamomile: white stars over feathery green
  herb_chamomile(b, t, land) {
    for (let i = 0; i < 140; i++) { const e = sqrt((i + .5) / 140), a = i * 2.4 + jit(.15), r = .44 * e, c = cos(a), d = sin(a), x = c * r, z = d * r, l = .20 + R() * .10; t.use({ skin: 'thread', tint: pick(['#a8c56a', '#8fb058', '#bcd282', '#7fa04e']), ...LEAF, sway: .1, phase: R() }); spray(t, [x, land(x, z) - .01, z], [c * e * .75 + jit(.3), 1 - .35 * e, d * e * .75 + jit(.3)], l, l * .9, [c * .4, .9, d * .4], { lo: .42, hi: 1.12 }); }
    for (let i = 0; i < 38; i++) { const e = sqrt((i + .5) / 38), a = i * 2.4 + 1 + jit(.3), r = .45 * e, x0 = cos(a) * r * .8, z0 = sin(a) * r * .8, x = cos(a) * r * 1.08, z = sin(a) * r * 1.08, h = land(x0, z0) + .36 - .14 * e * e + jit(.035); b.use(PLAIN, { tint: '#8fa957' }).tube([[x0, land(x0, z0), z0], [(x0 + x) / 2 + jit(.01), h * .6, (z0 + z) / 2], [x, h, z]], .0032, { k: 3 }); daisy(b, t, x, h, z, .034 + R() * .01, .1 + .5 * e, PI / 2 - a); }
    return [1.1, .5, 1.1];
  }
};
function makeHerb(k) {
  sow(361 + k.length * 7); const land = lie(QPOS[k], k.length), b = new Batch(5200), t = new Batch(6400), box = HERBS[k](b, t, land); shade([b, t], { cell: .08, ground: land, soft: [t], lift: .5, low: .34 });
  const o = small([[b, M.solid, { far: 60 }], [t, M.thin]], QPOS[k], 85, box), h = under(...QPOS[k]); if (h) o.children[0].position.y = h.point.y - H(...QPOS[k]); return o;
}

export function buildFinds() {
  const nth = {}, next = k => (nth[k] = (nth[k] ?? -1) + 1), shore = x => shorePoint(x);
  return {
    herb: makeHerb, kiln: makeKiln, beacon: makeBeacon, nest: makeNest, ochre: makeOchre, mark: makeMark, chest: makeChest, flag: makeFlag, light: makeLight, ring: makeRing, necklace: makeNecklace,
    cairn: () => makeCairn(next('cairn')), cove: makeCove,
    wood() { const [b, t] = once('wood', woodShape), i = next('wood') % 3; return lay(small([[b, M.solid], [t, M.thin]], QPOS.wood[i], 75, [1.2, .45, .6]), QPOS.wood[i], i * 1.3, i * 1.3, .03); },
    // quests.js turns each feather by 2 and lifts it by 4 cm. The quill sticks in the ground where its foot is
    feather() { const [t, foot] = once('feather', featherShape), i = next('feather') % 3, p = QPOS.feathers[i], o = small([[t, M.thin]], p, 60, [.4, .55, .6]), c = cos(i * 2), s = sin(i * 2), h = under(p[0] + foot.x * c + foot.z * s, p[1] - foot.x * s + foot.z * c); if (h) o.children[0].position.y = h.point.y - H(...p) - .06 - foot.y; return o; },
    cowrie() { const [b] = once('cowrie', cowrieShape), i = next('cowrie') % 8, at = shore(QPOS.cowrieX[i]); return lay(small([[b, M.solid]], at, 45, [.4, .25, .4]), at, i, [.5, -.2, .9, -.7, .3, 1.1, -.5, .2][i], .01); },      // each has its own turn, but the slit looks to the land, where people come from
    murex() { const [b] = once('murex', murexShape), at = shore(QPOS.murexX); return lay(small([[b, M.solid]], at, 55, [.6, .35, .5]), at, 1, 1, .03); }
  };
}

// a simple box that is only drawn into the shadow (part SHADE), in place of something with many corners. Its foot stands at x, y, z
export const crude = (b, x, y, z, w, h, d, ry = 0, rx = 0, rz = 0) => { const part = b.part; b.part = SHADE; b.at(x, y, z, ry, rx, rz).use(LIME); for (const [U, N] of [[[1, 0], [0, 1]], [[-1, 0], [0, -1]], [[0, -1], [1, 0]], [[0, 1], [-1, 0]]]) b.sheet(1, 1, (u, v) => [(N[0] + U[0] * (u * 2 - 1)) * w / 2, v * h, (N[1] + U[1] * (u * 2 - 1)) * d / 2]); b.sheet(1, 1, (u, v) => [(u - .5) * w, h, (.5 - v) * d]); b.back(); b.part = part; };
