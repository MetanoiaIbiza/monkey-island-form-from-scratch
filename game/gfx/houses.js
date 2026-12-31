// The houses of the village and what stands around them: church, two farm houses, mill, fishermen's huts, jetty, straw shades. Everything is made by code with the tools of props.js.
// One batch is one draw call. The walls are drawn twice into the same batch: once with real holes, worn edges and small unevenness, once as plain boxes with painted doors and windows (part SHADE):
// these throw the shadow and are all that is left of a house on a far hill.
// Space of a place: x to the right, z towards its front, y 0 on the ground at its middle.
import * as THREE from '../lib/three.js';
import { H, SPOTS, HUTS, JETTY, noise2, lerp, sstep } from './terrain.js';
import { solid, deck } from './solid.js';
import { chimney } from './fire.js';
import { Batch, shade, piece, glows, tone, pick, jit, crook, trunk, rope, lashing, coil, basket, fish, crate, barrel, lampion, bunch, plantPot, footed, footing, table, chair, stool, masonry, reseed, chance, CORE, FINE, SHADE,
  WOOD, GREY, DARK, REED, STRAW, ROPE, CLAY, GLAZE, IRON, RUST, CLOTH, LIME, CUT, DRY } from './props.js';

const { PI, sin, cos, abs, min, max, sqrt, hypot, ceil, atan2, round } = Math, TAU = PI * 2;

/* ================= places ================= */
// a place with its own directions. Walls and floors are given in its space
function place(world, x, z, turn, y = H(x, z)) {
  const root = new THREE.Group(), c = cos(turn), s = sin(turn), out = (a, b) => [x + a * c + b * s, z - a * s + b * c]; root.position.set(x, y, z); root.rotation.y = turn; world.add(root);
  return { root, y, out, lamps: [], halos: [], land: (a, b) => H(...out(a, b)) - y,
    wall(a, b, hw, hd, h, t = 0) { const [X, Z] = out(a, b); return solid({ x: X, z: Z, hw, hd, turn: turn + t, y: y + h }); },
    post(a, b, r, h) { const [X, Z] = out(a, b); solid({ x: X, z: Z, r, y: y + h }); },
    floor(a, b, hw, hd, h, sound = 'stone', t = 0) { const [X, Z] = out(a, b); deck({ x: X, z: Z, hw, hd, turn: turn + t, y: y + h, sound }); },
    // a wall solid from one point to the next. On a slope it climbs with the land, piece by piece, or one could walk through its upper end. row: the whole wall, for the cat who walks along it (friend.js)
    fence(a, b, t, h) { const L = hypot(b[0] - a[0], b[1] - a[1]), n = max(1, ceil(L / 2)), at = k => [lerp(a[0], b[0], k / n), lerp(a[1], b[1], k / n)], [x, z] = out(...at(n / 2)), row = { x, z, hw: L / 2, y: -99 }; for (let k = 0; k < n; k++) { const p = at(k), q = at(k + 1), o = this.wall((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, L / n / 2, t / 2, h + max(this.land(...p), this.land(...q)), atan2(-(b[1] - a[1]), b[0] - a[0])); o.row = row; row.y = max(row.y, o.y); } } };
}
// an oil lamp: tin, a flame, its light on what is near (baked by shade) and a halo that village.js switches on in the dark
function lamp(b, P, x, y, z, s = 1, power = 1) { lampion(b, null, x, y, z, s); P.lamps.push([x, y + .15 * s, z, power]); P.halos.push([x, y + .15 * s, z, 1.1 * s]); }
// puts all corners of a place into light and shadow and makes its meshes. thin: leaves, cloth and nets, only drawn when near
function finish(P, mats, b, t, o = {}) {
  for (const k of [b, t]) if (k) for (let i = 10; i < k.n * 12; i += 12) if (k.c[i] > 244) k.c[i] = 244;      // fx.js would take a full glow for a lamp that always burns
  shade(t ? [b, t] : [b], { cell: o.cell || .2, ground: P.land, lamps: P.lamps, low: .2, soft: t ? [t] : [], lift: .3 });
  const m = piece(b, mats.solid, P.root, { near: o.near || 30, far: o.far || 48 }), far = [];
  if (t && t.n) { const l = piece(t, mats.thin, P.root, { shadow: false }); l.userData.till = o.till || 52; far.push(l); }
  const feet = footing(b, P.root); if (feet) { feet.userData.till = 32; far.push(feet); }
  for (const [x, y, z, s] of P.halos) { glows(P.root, x, y - .1, z, s, '#ff9a3c'); far.push(P.root.children[P.root.children.length - 1]); }
  return { root: P.root, mesh: m, far };
}

/* ================= whitewash ================= */
const CHALK = { skin: 'lime', tint: '#f7f0e1', rough: .94, su: .3, sv: .3, vary: 0, wear: .2 }, FRESH = tone('#f8f1e3'), EARTH = tone('#b39c80'), RUNS = tone('#b5ada1');
const blend = (a, b, k) => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k];
// colour and wear of a spot on a wall: earth splashed up at the foot, grey runs below the edges. up: height above the ground, down: way to the next edge above
function chalk(b, x, y, z, up, down) {
  const n = noise2(x * .8 + z * .63 + 3, y * .7 - z * .4), m = noise2((x + z) * 2.9, y * .4 + 7), earth = sstep(.8, -.05, up + n * .35) * .7, run = sstep(1.9, .05, down) * sstep(-.15, .5, m) * .42, w = .2 + .2 * earth + .1 * n;
  b.t = blend(blend(b.lime || FRESH, RUNS, run), EARTH, earth); b.w2 = max(0, w) * 255 << 24; return .955 + .06 * n;
}
const plain = () => 1;
// all numbers of a list in order, and more between them so that no gap is wider than step
const lines = (list, step) => { const a = [...new Set(list.map(v => round(v * 1e3) / 1e3))].sort((p, q) => p - q), out = []; for (let i = 0; i < a.length - 1; i++) { const n = ceil((a[i + 1] - a[i]) / step - .05) || 1; for (let k = 0; k < n; k++) out.push(lerp(a[i], a[i + 1], k / n)); }
  out.push(a[a.length - 1]); return out; };
// a hole: { x: its middle, y: its foot, w, h, arch: height of the curve on top, round: also below, deep: way to the door }
const curve = (q, x) => (q.arch || 0) * (1 - sqrt(max(0, 1 - ((x - q.x) / (q.w / 2)) ** 2))), over = (q, x) => q.y + q.h - curve(q, x), under = (q, x) => q.y + (q.round ? curve(q, x) : 0);
const cuts = q => q.arch ? Array.from({ length: 9 }, (_, i) => q.x - q.w / 2 * cos(i / 8 * PI)) : [q.x - q.w / 2, q.x + q.w / 2];
// A wall with holes. put(x, y, out) -> its places: x to the right as seen from outside, y up, out towards the viewer. top(x): where it ends, if not in a straight line
function wall(b, put, xs, ys, { holes = [], step = .95, top = null, edge = 9, wash = chalk } = {}) {
  const X = lines([...xs, ...holes.flatMap(cuts)], step), Y = lines([...ys, ...holes.flatMap(q => [q.y, q.y + q.h])], step), id = new Map(), e = .04, S = b.pen.su;
  const at = (x, y) => { const k = round(x * 400) * 100003 + round(y * 400); let i = id.get(k); if (i !== undefined) return i; const p = put(x, y, 0), a = put(x + e, y, 0), c = put(x - e, y, 0), d = put(x, y + e, 0), f = put(x, y - e, 0),
      ux = a[0] - c[0], uy = a[1] - c[1], uz = a[2] - c[2], vx = d[0] - f[0], vy = d[1] - f[1], vz = d[2] - f[2], l = wash(b, p[0], p[1], p[2], y, edge - y);
    i = b.v(p[0], p[1], p[2], uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx, x * S, y * S, l); id.set(k, i); return i; };
  for (let i = 0; i < X.length - 1; i++) for (let j = 0; j < Y.length - 1; j++) { const x0 = X[i], x1 = X[i + 1], xm = (x0 + x1) / 2, ym = (Y[j] + Y[j + 1]) / 2; if (holes.some(q => abs(xm - q.x) < q.w / 2 && ym > q.y && ym < q.y + q.h)) continue;
    if (!top) { b.q(at(x0, Y[j]), at(x1, Y[j]), at(x1, Y[j + 1]), at(x0, Y[j + 1])); continue; }
    const p = top(x0), q = top(x1), l0 = min(Y[j], p), l1 = min(Y[j], q), h0 = min(Y[j + 1], p), h1 = min(Y[j + 1], q); if (h0 - l0 > .002 || h1 - l1 > .002) b.q(at(x0, l0), at(x1, l1), at(x1, h1), at(x0, h0)); }
  for (const q of holes) { const x0 = q.x - q.w / 2 - 1e-3, x1 = q.x + q.w / 2 + 1e-3, across = X.filter(x => x > x0 && x < x1), D = q.deep ?? .3, spring = q.y + q.h - (q.arch || 0), path = [];
    if (q.arch) for (let i = 0; i < across.length - 1; i++) { const a = across[i], c = across[i + 1], Y1 = q.y + q.h; b.q(at(a, over(q, a)), at(c, over(q, c)), at(c, Y1), at(a, Y1)); if (q.round) b.q(at(a, q.y), at(c, q.y), at(c, under(q, c)), at(a, under(q, a))); }
    // the thickness of the wall: once around the hole
    const L = across[0], Q = across[across.length - 1]; if (!q.round) for (const y of Y) if (y > q.y - 1e-3 && y < spring - .02) path.push([L, y]); for (const x of across) path.push([x, over(q, x)]);
    if (q.round) for (const x of across.slice(1, -1).reverse()) path.push([x, under(q, x)]); else for (const y of [...Y].reverse()) if (y > q.y - 1e-3 && y < spring - .02) path.push([Q, y]);
    const n = path.length, seg = path.map((p, i) => { const o = path[(i + 1) % n], dx = o[0] - p[0], dy = o[1] - p[1], l = hypot(dx, dy) || 1; return [dy / l, -dx / l]; }), rings = [[0, 0, .8], [.035, .02, 0], [D, .02, 0]];
    for (let i = 0; i < n; i++) { const j = (i + 1) % n, N = seg[i], side = k => { const M = seg[k === i ? (i + n - 1) % n : j]; return M[0] * N[0] + M[1] * N[1] > .7 ? [(N[0] + M[0]) / 2, (N[1] + M[1]) / 2] : N; }, na = side(i), nc = side(j);
      const row = (p, m) => rings.map(([d, s, f]) => { const x = p[0] + m[0] * s, y = p[1] + m[1] * s, o = put(x, y, -d), r = put(p[0] + e, p[1], 0), l = put(p[0] - e, p[1], 0), k = hypot(r[0] - l[0], r[2] - l[2]) || 1, rx = (r[0] - l[0]) / k, rz = (r[2] - l[2]) / k;
        const li = wash(b, o[0], o[1], o[2], y + .15, edge - y); return b.v(o[0], o[1], o[2], rx * m[0] - rz * f, m[1], rz * m[0] + rx * f, (p[0] + p[1]) * S + d * S, y * S + d * S, li); });
      const A = row(path[i], na), C = row(path[j], nc); for (let k = 0; k < 2; k++) b.q(A[k], A[k + 1], C[k + 1], C[k]); } }
  return X;
}
// carries a line [y, out, lightness] along a wall: edges of roofs, benches, steps
function loft(b, put, X, line, wash = chalk) {
  const S = b.pen.su; let way = 0; const rows = line.map(([y, o, l = 1], j) => { const p = line[max(0, j - 1)], q = line[min(line.length - 1, j + 1)], L = hypot(q[0] - p[0], q[1] - p[1]) || 1, ty = (q[0] - p[0]) / L, to = (q[1] - p[1]) / L; if (j) way += hypot(y - p[0], o - p[1]);
    return X.map(x => { const a = put(x, y, o), c = put(x + .04, y, o), d = put(x - .04, y, o), k = hypot(c[0] - d[0], c[2] - d[2]) || 1, rx = (c[0] - d[0]) / k, rz = (c[2] - d[2]) / k, li = wash(b, a[0], a[1], a[2], y, 9); return b.v(a[0], a[1], a[2], -rz * ty, -to, rx * ty, x * S, way * S, li * l); }); });
  for (let j = 0; j < rows.length - 1; j++) for (let i = 0; i < X.length - 1; i++) b.q(rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]);
}
// The way around a block with round corners, starting at the left end of its front. at(s, out) -> [x, z, direction x, direction z]; front(x), right(z), back(x), left(z) -> s
function around(w, d, r) {
  const a = w / 2 - r, c = d / 2 - r, q = PI / 2 * r, L = [2 * a, q, 2 * c, q, 2 * a, q, 2 * c, q], S = [0]; for (const l of L) S.push(S[S.length - 1] + l);
  const flat = (t, half, far, o) => t * min(half - r, far + o);
  return { all: S, len: S[8], arcs: n => S.slice(0, 8).flatMap((s, i) => i & 1 ? Array.from({ length: n }, (_, k) => s + L[i] * k / n) : [s]).concat(S[8]), front: x => a + x, right: z => S[2] + c - z, back: x => S[4] + a - x, left: z => S[6] + c + z,
    at(s, o) { s = (s % S[8] + S[8]) % S[8]; let i = 7; while (s < S[i]) i--; const t = (s - S[i]) / L[i];
      if (i & 1) { const k = [[1, 1, PI / 2], [1, -1, 0], [-1, -1, -PI / 2], [-1, 1, PI]][i >> 1], g = k[2] - t * PI / 2, u = r + o, m = min(0, u), v = max(0, u); return [k[0] * (a + m) + cos(g) * v, k[1] * (c + m) + sin(g) * v, cos(g), sin(g)]; }
      const u = 2 * t - 1; return i === 0 ? [flat(u, w / 2, w / 2, o), d / 2 + o, 0, 1] : i === 2 ? [w / 2 + o, -flat(u, d / 2, d / 2, o), 1, 0] : i === 4 ? [-flat(u, w / 2, w / 2, o), -d / 2 - o, 0, -1] : [-w / 2 - o, flat(u, d / 2, d / 2, o), -1, 0]; } };
}
// goes to the foot of a hole: x to the right, z out of the wall
function stand(b, put, q, f) { const p = put(q.x, q.y, 0), a = put(q.x - .2, q.y, 0), c = put(q.x + .2, q.y, 0); b.at(p[0], p[1], p[2], atan2(-(c[2] - a[2]), c[0] - a[0])); f(q); b.back(); }
// A white cube with a flat roof behind a low edge. holes: { on: side, x: way to the right from its middle, fill(q): what is in it }. beams: ends of the roof beams on these sides
function cube(b, x, z, w, d, h, { holes = [], foot = -1.3, r = .16, rim = .32, lean = .013, beams = '', roof = '#cdb08a', bare = 0 } = {}) {
  const far = b.part === SHADE, A = around(w, d, far ? .1 : r), put = (s, y, o) => { const q = A.at(s, o - max(0, y) * lean), k = far ? 0 : .032 * noise2((x + q[0]) * .5 + (z + q[1]) * .31, y * .55 + q[1] * .3 - q[0] * .17) + .008 * noise2(q[0] * 2.3 + q[1] * 1.9, y * 2.1 + z); return [x + q[0] + q[2] * k, y, z + q[1] + q[3] * k]; };
  const H_ = holes.map(q => ({ ...q, x: A[q.on || 'front']((q.on === 'right' || q.on === 'back' ? 1 : 1) * (q.on === 'right' ? -q.x : q.on === 'back' ? -q.x : q.x)) })); b.use(CHALK);
  const X = far ? A.all : wall(b, put, A.arcs(3), [foot, 0, .32, h - .1], { holes: H_, edge: h });
  if (far) loft(b, put, X, [[foot, 0], [h, 0]]);
  if (far) { loft(b, put, X, [[h, 0], [h, -.24]]); loft(b, put, X, [[h, -.24], [h - rim, -.26, .8]]); } else loft(b, put, X, [[h - .1, 0], [h - .03, -.025], [h, -.09], [h + .005, -.2], [h - .04, -.27], [h - rim, -.3, .85]]);
  b.use({ skin: 'lime', tint: roof, rough: .96, su: .3, sv: .3, vary: 0, wear: .1 }); const n = far ? 1 : ceil(w / 1.6), m = far ? 1 : ceil(d / 1.6), W = w / 2 - .2, D = d / 2 - .2, y = h - rim;
  b.sheet(n, m, (u, v) => [x + (u * 2 - 1) * W, y + (far ? 0 : .04 * noise2(u * 5 + x, v * 5) + .05 * cos((u - .5) * 3)), z + (1 - v * 2) * D], { tu: w * .3, tv: d * .3 });
  for (const q of H_) if (q.fill) stand(b, put, q, q.fill);
  if (!far) for (const side of beams.split(' ').filter(Boolean)) { const len = side === 'front' || side === 'back' ? w : d, k = Math.floor((len - .5) / .62); b.use(DARK, { skin: 'bark', tint: '#8d7355', su: 1.2, sv: .8 });
    for (let i = 0; i < k; i++) { const s = A[side](((i + .5) / k - .5) * (len - .5) + jit(.05)), p = put(s, h - rim - .16, -.05), o = put(s, h - rim - .16 + jit(.02), .2 + chance() * .1); b.tube([p, o], .062 + chance() * .02, { k: 6, cap: 1.5 }); } }
  return { put, A };
}

// a pillar that leans against a wall: d deep at its foot, thin on top. Its inner half is in the wall
function buttress(b, x, z, w, d, h) { const A = around(2 * d, w, b.part === SHADE ? .05 : .13), f = y => y < h ? lerp(1, .36, max(0, y) / h) : .36 * (1 - (y - h) / .5), put = (s, y, o) => { const q = A.at(s, o); return [x + q[0] * max(.02, f(y)), y, z + q[1]]; };
  b.use(CHALK); loft(b, put, b.part === SHADE ? A.all : A.arcs(3), b.part === SHADE ? [[-1.2, 0], [h, 0], [h + .45, 0]] : [[-1.2, 0], [0, 0], [.35, 0], [h * .5, 0], [h - .06, 0], [h + .03, -.02], [h + .12, -.03], [h + .46, -.05]]); }

/* ================= doors and windows ================= */
const NIGHT = { skin: 'plain', tint: '#6a5439', rough: .3, su: 1, sv: 1, vary: 0, glow: .5 }, HOLLOW = { skin: 'plain', tint: '#3a2f26', rough: .95, vary: 0 };
const flat = (b, x0, y0, x1, y1, z, l = 1) => b.q(b.v(x0, y0, z, 0, 0, 1, x0, y0, l), b.v(x1, y0, z, 0, 0, 1, x1, y0, l), b.v(x1, y1, z, 0, 0, 1, x1, y1, l), b.v(x0, y1, z, 0, 0, 1, x0, y1, l));
// one leaf of a door, hinged at x (s 1: it reaches to the right), turned open by a. The planks run upwards
function leaf(b, x, z, w, h, s, a, tint, o = {}) { const P = { ...WOOD, tint, wear: o.wear ?? .34, rough: .75, vary: .05, sv: .5 }; b.at(x, 0, z, s > 0 ? -a : a);
  b.use(P).board([s * w / 2, .03, 0], [s * w / 2, h - (o.arch || 0), 0], w - .012, .045, { up: [0, 0, 1], many: 4, n: 2, e: .008, j: .003, open: !a }); const part = b.part; b.part = FINE; b.also({ wear: .28 });
  for (const y of [.28, h * .5, h - .3 - (o.arch || 0)]) b.board([s * .04, y, .034], [s * (w - .04), y, .034], .035, .11, { up: [0, 0, 1], e: .008, j: .002, n: 1, open: true });
  b.use(IRON); for (const y of [.28, h - .3 - (o.arch || 0)]) b.board([s * .01, y, .062], [s * w * .6, y, .062], .012, .04, { up: [0, 0, 1], e: .003, j: 0 }); if (o.ring !== false) b.tube(Array.from({ length: 9 }, (_, i) => [s * (w - .09) + sin(i / 8 * TAU) * .04, h * .47 + cos(i / 8 * TAU) * .04, .075]), .008, { k: 4 });
  b.part = part; b.back(); }
function lintel(b, w, y, z = -.02) { b.use(DARK, { skin: 'bark', tint: '#7d6348', su: 1, sv: .7 }).tube(crook([-w / 2 - .24, y, z], [w / 2 + .24, y + jit(.02), z], 3, .012), .085, { k: 7, cap: 1.4 }); }
// tint: paint. two: number of leaves. open: how far each stands open. A dark room lies behind open doors
function door(b, tint, { two = 1, open = [0, 0], beam = true, room = 0, deep = .24, lit = 0 } = {}) { return q => { const { w, h, arch = 0 } = q;
  if (b.part === SHADE) { b.use(WOOD, { tint: open[0] || open[1] ? '#2c241d' : tint, l: .8, vary: 0 }); flat(b, -w / 2, 0, w / 2, h - arch * .5, .015); return; }
  b.use(DARK, { l: .8 }); for (const s of [-1, 1]) b.board([s * (w / 2 - .04), 0, -deep + .01], [s * (w / 2 - .04), h - arch, -deep + .01], .09, .08, { up: [0, 0, 1] }); if (!arch) b.board([-w / 2, h - .05, -deep + .01], [w / 2, h - .05, -deep + .01], .08, .09);
  if (room) { b.use(HOLLOW, { skin: 'lime', tint: '#8c7a62', su: .4, sv: .4 }); const W = w / 2 + .35, T = h + .25, D = -deep - .06 - room, F = -deep - .04, face = (a, u, v) => b.sheet(2, 2, (s, t) => [a[0] + u[0] * s + v[0] * t, a[1] + u[1] * s + v[1] * t, a[2] + u[2] * s + v[2] * t]);
    face([-W, 0, D], [2 * W, 0, 0], [0, T, 0]); face([-W, 0, F], [0, 0, D - F], [0, T, 0]); face([W, 0, D], [0, 0, F - D], [0, T, 0]); face([-W, .01, F], [2 * W, 0, 0], [0, 0, D - F]); face([-W, T, D], [2 * W, 0, 0], [0, 0, F - D]); }
  if (arch) { b.use(WOOD, { tint, wear: .3, rough: .75, vary: .04, l: .92 }); const c = Array.from({ length: 9 }, (_, i) => -w / 2 * cos(i / 8 * PI)), y0 = h - arch; for (let i = 0; i < 8; i++) { const a = c[i], d = c[i + 1], Y = x => over({ x: 0, y: 0, ...q, x: 0, y: 0 }, x); b.q(b.v(a, y0, -deep, 0, 0, 1, a, 0), b.v(d, y0, -deep, 0, 0, 1, d, 0), b.v(d, Y(d), -deep, 0, 0, 1, d, .5), b.v(a, Y(a), -deep, 0, 0, 1, a, .5)); }
    b.use(DARK).board([-w / 2, y0, -deep + .02], [w / 2, y0, -deep + .02], .06, .1); }
  const W = (w - .12) / two; leaf(b, -w / 2 + .06, -deep, W, h - .05, 1, open[0], tint, { arch: arch ? arch - .02 : 0, ring: two === 1 }); if (two > 1) leaf(b, w / 2 - .06, -deep, W, h - .05, -1, open[1], tint, { arch: arch ? arch - .02 : 0 });
  b.use(CUT, { tint: '#cdb793', l: .95 }).box(0, -.1, -deep / 2 + .06, w + .16, .115, deep + .24, { e: .02 }); if (beam) lintel(b, w, h + .07); }; }
// shut: angle of the shutters (0 closed, PI flat on the wall). bars: iron grille
function win(b, tint, { shut = 2.6, bars = false, sill = true, beam = false, lit = 1, round: disc = false } = {}) { return q => { const { w, h, arch = 0 } = q, z = -.19;
  if (b.part === SHADE) { b.use(NIGHT, { tint: '#4d3f30', glow: .5 * lit }); flat(b, -w / 2, disc ? .1 : 0, w / 2, disc ? h - .1 : h, .015); if (tint && shut) { b.use(WOOD, { tint, l: .85, vary: 0 }); flat(b, -w, 0, -w / 2, h, .03); flat(b, w / 2, 0, w, h, .03); } return; }
  b.use(NIGHT, { glow: .5 * lit }); flat(b, -w / 2, 0, w / 2, h, z - .03); b.use(DARK, { tint: '#7f6548', vary: .06 });
  if (disc) { for (const a of [0, PI / 2]) b.board([-cos(a) * w / 2, h / 2 - sin(a) * h / 2, z], [cos(a) * w / 2, h / 2 + sin(a) * h / 2, z], .05, .05, { up: [0, 0, 1] }); return; }
  for (const s of [-1, 1]) b.board([s * (w / 2 - .03), 0, z], [s * (w / 2 - .03), h, z], .07, .06, { up: [0, 0, 1], e: .008 }); for (const y of [.03, h - .03 - arch * .4]) b.board([-w / 2, y, z], [w / 2, y, z], .06, .07, { up: [0, 1, 0], e: .008 });
  b.board([0, 0, z], [0, h, z], .045, .045, { up: [0, 0, 1], e: .006 }); b.board([-w / 2, h * .55, z], [w / 2, h * .55, z], .04, .04, { up: [0, 1, 0], e: .006 });
  if (bars) { b.use(IRON); for (let i = 1; i < 5; i++) b.stick([(i / 5 - .5) * w, .01, -.05], [(i / 5 - .5) * w, h - .01, -.05], .011, 4); for (const y of [.3, .7]) b.stick([-w / 2, h * y, -.05], [w / 2, h * y, -.05], .011, 4); }
  if (sill) b.use(CUT, { tint: '#d6c19c' }).box(0, -.09, -.04, w + .2, .09, .34, { e: .022 }); if (beam) lintel(b, w, h + .06);
  if (tint && shut) for (const s of [-1, 1]) { b.at(s * (w / 2 + .01), 0, .03, s * (shut - PI / 2) * 1); b.at(0, 0, 0, s > 0 ? -PI / 2 : PI / 2); leaf(b, 0, 0, w / 2 - .01, h, s > 0 ? -1 : 1, 0, tint, { ring: false }); b.back(); b.back(); } }; }

/* ================= around the houses ================= */
// a wall of loose field stones along points [x, z] of a place
function dryWall(b, P, pts, h = .8, t = .44) {
  for (let i = 0; i < pts.length - 1; i++) { const a = pts[i], c = pts[i + 1], dx = c[0] - a[0], dz = c[1] - a[1], L = hypot(dx, dz), ux = dx / L, uz = dz / L, n = ceil(L / .6), g = Array.from({ length: n + 1 }, (_, k) => P.land(a[0] + dx * k / n, a[1] + dz * k / n)), F = 2 * h + t + .5;
    const put = (x, y, d) => { const k = min(n - 1e-6, max(0, x / L * n)), j = k | 0, G = lerp(g[j], g[j + 1], k - j), q = y - .25, T = t / 2 * (1 - .16 * min(1, max(0, q < h ? q : F - .5 - q) / h)), s = q < h ? 1 : q > h + t ? -1 : 0, w = .05 * noise2(x * .6 + a[0], 3) , top = h + .05 * noise2(x * 1.1, a[1]);
      const o = s ? s * (T + d) : lerp(T, -T, (q - h) / t), v = s > 0 ? min(q, top) : s < 0 ? min(h + t - q + h, top) : top + d; return [a[0] + ux * x - uz * (o + w), G + v, a[1] + uz * x + ux * (o + w)]; };
    const far = b.part === SHADE; b.use(LIME, { tint: far ? '#c9b18b' : '#6f5f4b', vary: 0 }); const rows = far ? [.1, h + .25, h + t + .25, F - .1] : [.0, h * .5 + .25, h + .25, h + t + .25, h * 1.5 + t + .25, F]; const m = far ? max(1, round(L / 4)) : ceil(L / 1.2);
    b.sheet(m, rows.length - 1, (u, v) => { const y = rows[round(v * (rows.length - 1))]; return put(u * L, y, far ? 0 : -.035); }, { tu: L * .7, tv: F * .7 });
    if (!far) masonry(b, put, 0, L, .0, F, { hh: [.2, .32], ww: [.28, .62], d: .05, gap: .01, j: .03, tints: DRY, edge: .78, soft: .05 });
    if (!far) P.fence(a, c, t + .05, h); }
}
// a low white wall along points, its top is round
function lowWall(b, P, a, c, h = .62, t = .42) {
  const dx = c[0] - a[0], dz = c[1] - a[1], L = hypot(dx, dz), far = b.part === SHADE, A = around(L, t, far ? .05 : .13), ry = atan2(-dz, dx), C = cos(ry), S = sin(ry), mx = (a[0] + c[0]) / 2, mz = (a[1] + c[1]) / 2;
  const put = (s, y, o) => { const q = A.at(s, o), x = mx + q[0] * C + q[1] * S, z = mz - q[0] * S + q[1] * C; return [x, y + min(0, P.land(x, z)) * (y > 0 ? .6 : 1), z]; }; b.use(CHALK);
  const X = far ? A.all : lines(A.arcs(2), 1.1); if (far) loft(b, put, X, [[-.6, 0], [h, 0], [h, -t / 2]]); else loft(b, put, X, [[-.6, 0], [.0, 0], [.25, 0], [h - .12, 0], [h - .04, -.03], [h, -.1], [h + .012, -t / 2]]); if (!far) P.fence(a, c, t, h);
}
// clay jar with a neck and two handles
function jar(b, x, y, z, h, o = {}) { const r = h * .3; if (!o.rx && !o.rz) footed(b, x, y, z, r * .6); b.at(x, y, z, chance() * 6, o.rx || 0, o.rz || 0).use(CLAY, { tint: o.tint || pick(['#b9713f', '#c4834f', '#a8623a']) }).lathe([[r * .5, 0], [r * .82, h * .25], [r, h * .5], [r * .8, h * .74], [r * .42, h * .86], [r * .4, h * .94], [r * .52, h]], 10, { round: true, wob: .01 }); b.lathe([[r * .44, h], [r * .34, h * .9], [0, h * .86, .3]], 10, { l: .5 });
  for (const s of [-1, 1]) b.tube([[s * r * .4, h * .93, 0], [s * r * .95, h * .9, 0], [s * r * .88, h * .66, 0]], h * .028, { k: 5 }); b.back(); }
function oven(b, P, x, z, r, ry) { b.at(x, P.land(x, z), z, ry); const far = b.part === SHADE; b.use(CHALK, { wear: .3 }).lathe(far ? [[r, -.3], [r * .98, r * .55], [r * .6, r * 1.15], [0, r * 1.36]] : [[r, -.4, .9], [r, .1, .86], [r * 1.0, r * .5], [r * .92, r * .8], [r * .72, r * 1.08], [r * .4, r * 1.28], [0, r * 1.36]], far ? 7 : 16, { round: true, wob: far ? 0 : .012 });
  if (!far) { const q = [{ x: 0, y: .5, w: .52, h: .5, arch: .24, deep: .5 }], put = (u, y, o) => [u, y, r * .98 + .14 + o]; b.use(CHALK); wall(b, put, [-.5, .5], [-.3, 0, 1.22], { holes: q, step: .5 }); b.sheet(4, 1, (u, v) => { const s = u * 2 - 1; return [s * .5, 1.22 + .0 * s, r * .98 + .14 - v * .6]; }); for (const s of [-1, 1]) b.sheet(1, 2, (u, v) => [s * .5, -.3 + v * 1.52, r * .98 + .14 - (s > 0 ? u : 1 - u) * .6]);
    b.use(HOLLOW, { tint: '#1d1712' }); flat(b, -.3, .48, .3, 1.02, r * .98 - .3); b.use(CUT, { tint: '#b9a07a' }).box(0, .42, r * .98 + .18, .8, .08, .3); b.use(CLAY, { tint: '#8a5a40' }).lathe([[.12, r * 1.2], [.11, r * 1.36 + .2], [.14, r * 1.36 + .22], [.08, r * 1.36 + .22], [.08, r * 1.3, .3]], 8); }
  b.back(); if (!far) P.post(x, z, r + .05, r * 1.36); }
// two poles and a net or washing between them. The upper edge is tied, the rest moves in the wind
function hang(t, a, c, h, sag, pen, o = {}) { const { nu = 5, nv = 4, tu = 2, tv = 1, sway = .35, wave = .04, long } = o, dx = c[0] - a[0], dz = c[2] - a[2], L = hypot(dx, dz); t.use(pen, { phase: chance() }); const id = [], l = t.lot(), f = chance() * 6;
  for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) { const u = i / nu, v = j / nv, s = sag * 4 * u * (1 - u), w = wave * (sin(u * 9 + f) + .6 * sin(u * 21 + f * 2)) * (.25 + v); t.sway = sway * v * v; id.push(t.v(a[0] + dx * u - dz / L * w, lerp(a[1], c[1], u) - s - v * (long ? long(u) : h), a[2] + dz * u + dx / L * w, -dz / L + dx / L * cos(u * 9 + f) * wave * -4, .12, dx / L + dz / L * cos(u * 9 + f) * wave * -4, u * tu, v * tv, l * (1 - .1 * sin(u * 9 + f) - .07 * sin(u * 21 + f * 2)))); }
  for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { const k = j * (nu + 1) + i; t.q(k + id[0] + nu + 1, k + id[0] + nu + 2, k + id[0] + 1, k + id[0]); } }
// a tall dark cypress: a solid heart and many upright sprays around it
function cypress(b, t, P, x, z, h) { const y = P.land(x, z), r = h * .105, body = v => r * sin(min(1, v * 1.02 + .04) ** .62 * PI) ** .72 * (1 - .12 * v); trunkOf(b, x, y - .3, z, y + h * .16, r * .22); P.post(x, z, .32, 3);
  const cone = (k, n, s, l) => b.use({ skin: 'straw', tint: '#4b5f31', rough: .95, vary: .06, l, su: 1, sv: .8 }).at(x, y, z).lathe(Array.from({ length: n + 1 }, (_, i) => { const v = i / n; return [max(.001, body(v) * s), h * (.07 + .93 * v)]; }), k, { round: true, wob: .05, wrap: 6 }).back();
  cone(11, 12, .93, .62); b.part = SHADE; cone(6, 5, 1.05, 1.15); b.part = CORE; const n = round(h * 78);
  // many narrow sprays that all point up and lie close to the tree: from near by they are twigs, from far away one dense dark flame
  for (let i = 0; i < n; i++) { const v = ((i + .5) / n) ** .85, a = i * 2.39996 + jit(.5), q = body(v) * (.86 + chance() * .16), Y = y + h * (.05 + .945 * v), k = a + jit(1.1), ca = cos(k), sa = sin(k), s = (.13 + .11 * chance()) * (1.15 - .4 * v), L = (.34 + .34 * chance()) * (1.12 - .3 * v), out = .10 + jit(.10), flip = i & 1 ? 1 : -1;
    t.use({ skin: 'sprig', tint: pick(['#424f31', '#48573a', '#3c4a2c', '#4f5d3c', '#565c3a']), rough: .95, sway: .05 + .22 * v * v, phase: chance() * .2, vary: .1, su: 1, sv: 1 }); t.card([x + cos(a) * q + sa * s / 2 * flip, Y - L * .35, z + sin(a) * q - ca * s / 2 * flip], [-sa * s * flip, jit(.05), ca * s * flip], [cos(a) * out * L + jit(.05), L, sin(a) * out * L + jit(.05)], [cos(a), .35, sin(a)], { lo: .5, hi: 1.1 }); } }
function trunkOf(b, x, y0, z, y1, r) { b.use(DARK, { skin: 'bark', tint: '#7b6750', su: 1, sv: .6 }).tube(crook([x, y0, z], [x, y1, z], 3, r * .2), t => r * (1.4 - .5 * t), { k: 7 }); }
// A thick cushion of brushwood, straw and dried seaweed that hangs over the walls by e. k: thickness
function thatch(b, x, z, w, d, y, k, e, tint, l = 1) { const A = around(w, d, .32), m = min(w, d) / 2 - .02, seed = chance() * 50, put = (s, Y, o) => { const q = A.at(s, o), n = noise2(q[0] * 1.6 + seed, q[1] * 1.6), f = noise2(q[0] * 5 + seed, q[1] * 5), c = min(1, .4 + k * .6); return [x + q[0] + q[2] * (.06 * n + .035 * f) * c, y + (Y + .035 * n + .02 * f) * c, z + q[1] + q[3] * (.06 * n + .035 * f) * c]; };
  b.use(STRAW, { tint, su: .9, sv: 1.1, l }); loft(b, put, lines(A.arcs(2), .42), [[.02, -.3, .4], [0, e - .18, .5], [.03, e - .04, .74], [.12, e, .95], [.22, e - .07, 1.05], [.29, e - .24, 1], [.34, max(-m, -.45), .95], [.37, max(-m, -1.15), 1], [.39, -m, 1]].map(([Y, o, L]) => [Y * k, o, L]), plain); }
// a roof of reed mats on juniper beams, as a porch in front of a house: x0..x1 along the wall, z0 at the wall, z1 in front, posts at xs
function porch(b, P, x0, x1, z0, z1, h, xs) {
  if (b.part === SHADE) { b.use(STRAW, { tint: '#b7935a' }).box((x0 + x1) / 2, h + .2, (z0 + z1) / 2 + .1, x1 - x0 + .5, .14, z1 - z0 + .4, { e: .03 }); b.use(DARK); for (const x of xs) b.stick([x, -.2, z1 - .1], [x, h, z1 - .1], .1, 4); return; }
  for (const x of xs) { const g = P.land(x, z1 - .1); trunk(b, x, g - .25, z1 - .1, h - .05, .095, { stumps: 2 }); P.post(x, z1 - .1, .16, h); }
  b.use(DARK, { skin: 'bark', tint: '#8d7355', su: 1.2, sv: .7 }).tube(crook([x0 - .2, h, z1 - .1], [x1 + .2, h + .03, z1 - .1], 5, .02), .085, { k: 7, cap: 1.4 }); const n = round((x1 - x0) / .62);
  for (let i = 0; i <= n; i++) { const x = lerp(x0, x1, i / n) + jit(.05); b.use(DARK, { skin: 'bark', tint: '#907658', su: 1.2, sv: .7 }).tube(crook([x, h + .16, z0], [x + jit(.05), h + .1, z1 + .22 + jit(.08)], 2, .015), .05, { k: 5, cap: 1.4 }); }
  thatch(b, (x0 + x1) / 2, (z0 + z1) / 2 + .1, x1 - x0 + .2, z1 - z0 + .1, h + .17, .48, .2, '#c4a066');
  b.use(STRAW, { tint: '#8f7146', l: .55 }).sheet(4, 2, (u, v) => [lerp(x0 - .1, x1 + .1, u), h + .155 - .05 * v, lerp(z0, z1 + .2, v)], { tu: (x1 - x0), tv: 3 });
  b.use(STRAW, { tint: '#bf9a5c', su: 1.6, sv: 1 }); for (let i = 0; i < 14; i++) { const x = lerp(x0, x1, chance()), z = lerp(z0 + .3, z1, chance()); b.stick([x - .5, h + .37 + jit(.02), z + jit(.2)], [x + .5, h + .37 + jit(.02), z + jit(.2)], .018, 4); }
}
const flags = (b, x0, x1, z0, z1, s, land) => { for (let z = z0; z < z1 - .1; z += s) for (let x = x0; x < x1 - .1; x += s * 1.12) { const w = min(s * 1.12, x1 - x), d = min(s, z1 - z), y = (land ? land(x + w / 2, z + d / 2) : 0) - .1; b.use(LIME, { tint: pick(['#cdb994', '#c4ad86', '#d6c4a2', '#bda682']), vary: .1, su: .5, sv: .5 }).board([x + .015, y + .06, z + d / 2], [x + w - .02, y + .06 + jit(.008), z + d / 2], d - .035, .11, { up: [0, 1, 0], e: .025, j: .012, open: true }); } };

/* ================= the church ================= */
export function church(world, mats) {
  reseed(211); const P = place(world, ...SPOTS.church), b = new Batch(16000), t = new Batch(5000), W = 7.2, D = 12.5, h = 5.6, F = .08;
  const line = x => { const a = abs(x); if (a <= 1.36) return h + 1.35; if (a > 3.1) return h + .1; let t0 = 0, t1 = 1; for (let i = 0; i < 18; i++) { const m = (t0 + t1) / 2, X = (1 - m) ** 2 * 3.1 + 2 * m * (1 - m) * 2.9 + m * m * 1.35; if (X > a) t0 = m; else t1 = m; } return (1 - t0) ** 2 * (h + .1) + 2 * t0 * (1 - t0) * (h + 1) + t0 * t0 * (h + 1.35); }, bow = x => h + 3.35 + 2 * ((x / 1.05 + 1) / 2) * (1 - (x / 1.05 + 1) / 2) * 1.05;
  const shell = () => { const far = b.part === SHADE;
    // nave, side chapels, buttresses
    const wn = (on, x) => ({ on, x, y: 3, w: .62, h: 1.25, arch: .31, fill: win(b, null, { sill: true }) }); cube(b, 0, -.35 - (D - .35) / 2, W, D - .35, h, { holes: [wn('right', -2.4), wn('right', 2.2), wn('left', -2.4), wn('left', 2.2)], lean: .012 });
    cube(b, 5.1, -7.75, 3, 4.6, 3.1, { holes: [{ on: 'right', x: 0, y: 1.3, w: .5, h: .7, fill: win(b, null, { bars: true }) }] }); cube(b, -4.8, -9.6, 2.4, 3.6, 3.3);
    for (const [s, z] of [[1, -2.6], [1, -11.35], [-1, -12.2]]) buttress(b, s * 3.55, z, .85, 1.05, 3.9);
    // the front with its bell gable
    const put = o => (x, y, d) => [x, y, o + d + (far ? 0 : .025 * noise2(x * .6, y * .5 + 4) * min(1, (3.6 - abs(x)) * 3))], back = (x, y, d) => [-x, y, -.56 - d], dr = { x: 0, y: 0, w: 1.9, h: 2.9, arch: .95, deep: .34, fill: door(b, '#6f4a30', { two: 2, beam: false, deep: .26 }) }, rose = { x: 0, y: 4.16, w: .92, h: .92, arch: .46, round: true, deep: .3, fill: win(b, null, { round: true, sill: false }) }, bell = { x: 0, y: h + 1.72, w: 1.05, h: 1.55, arch: .525, deep: .32 };
    b.use(CHALK); if (far) { for (const s of [1, -1]) { const p = s > 0 ? put(F) : back; wall(b, p, [-3.6, -3.1, -2.2, -1.36, 1.36, 2.2, 3.1, 3.6], [s > 0 ? -1.3 : h - .4, h + .1, h + 1.35], { top: line, step: 99 }); wall(b, p, [-1.05, -.53, 0, .53, 1.05], [h + 1.35, h + 1.8, h + 3.2, h + 4], { top: bow, step: 99, holes: [{ ...bell, x: 0, arch: 0, h: 1.4 }] }); } stand(b, put(F), dr, dr.fill); stand(b, put(F), rose, rose.fill); }
    else { wall(b, put(F), [-3.6, -3.1, -1.36, 1.36, 3.1, 3.6], [-1.3, 0, .35, h + .1, h + 1.35], { top: line, holes: [dr, rose], edge: h + 1.4, step: .8 }); wall(b, put(F), [-1.05, 1.05], [h + 1.35, h + 3.35, h + 3.9], { top: bow, holes: [bell], edge: h + 3.9, step: .5 }); wall(b, back, [-3.6, -3.1, -1.36, 1.36, 3.1, 3.6], [h - .4, h + .1, h + 1.35], { top: line, step: .8 }); wall(b, back, [-1.05, 1.05], [h + 1.35, h + 3.35, h + 3.9], { top: bow, holes: [bell], step: .5 });
      stand(b, put(F), dr, dr.fill); stand(b, put(F), rose, rose.fill); }
    // its rim: a soft edge that follows the outline
    const O = [[-3.6, -1.3], [-3.6, .4], [-3.6, 2.8], [-3.6, h + .1], [-3.1, h + .1]]; for (let i = 1; i <= (far ? 3 : 7); i++) { const x = -3.1 + 1.75 * i / (far ? 3 : 7); O.push([x, line(x)]); } O.push([-1.05, h + 1.35], [-1.05, h + 2.4], [-1.05, h + 3.35]); for (let i = 1; i < (far ? 2 : 4); i++) { const x = -1.05 + 1.05 * i / (far ? 2 : 4); O.push([x, bow(x)]); } O.push([0, bow(0)]); for (let i = O.length - 2; i >= 0; i--) O.push([-O[i][0], O[i][1]]);
    b.use(CHALK); const Z = far ? [[F, 0], [-.56, 0]] : [[F - .0, -.01], [F - .01, .035], [F - .06, .06], [-.5, .06], [-.56, .0]], n = O.length, N = O.map((p, i) => { const a = O[max(0, i - 1)], c = O[min(n - 1, i + 1)], l = hypot(c[0] - a[0], c[1] - a[1]) || 1; return [-(c[1] - a[1]) / l, (c[0] - a[0]) / l]; });
    for (let i = 0; i < n - 1; i++) { const row = k => Z.map(([z, o], j) => { const f = far ? 0 : [.9, .5, 0, 0, -.8][j], y = O[k][1] + N[k][1] * o, l = chalk(b, O[k][0], y, z, y, 9); return b.v(O[k][0] + N[k][0] * o, y, z, N[k][0], N[k][1], f, (O[k][0] + O[k][1]) * .3, z * .3, l * (.98)); }), A = row(i), C = row(i + 1); for (let j = 0; j < Z.length - 1; j++) b.q(A[j], C[j], C[j + 1], A[j + 1]); }
    // the arcade at the side
    const w = 2.7, d = 7, cx = -4.95, cz = -3.6, k = around(w, d, far ? .08 : .15), up = 3, T = .46, arc = (on, x, W_, H_) => ({ x: k[on](x), y: 0, w: W_, h: H_, arch: W_ / 2, deep: T }), A = [arc('left', -2.25, 1.75, 2.35), arc('left', 0, 1.75, 2.35), arc('left', 2.25, 1.75, 2.35), arc('front', -.05, 1.4, 2.2), { ...arc('back', .05, 1.4, 2.2) }]; A[3].x += k.len; const pt = (s, y, o) => { const q = k.at(s, o); return [cx + q[0], y, cz + q[1]]; }, s0 = k.all[4], s1 = k.len + k.all[1];
    b.use(CHALK); const xs = [s0, k.all[5], k.all[5] + (k.all[6] - k.all[5]) / 2, k.all[6], k.all[7], (k.all[7] + k.len) / 2, k.len, s1]; if (far) wall(b, pt, xs, [-1, up], { holes: A.map(q => ({ ...q, arch: 0, h: q.h - .2, deep: .3 })), step: 99 }); else wall(b, pt, xs, [-1, 0, .3, up], { holes: A, edge: up, step: .9 });
    if (!far) { const inn = (s, y, o) => pt(-s, y, -T - o); wall(b, inn, xs.map(s => -s), [0, up], { holes: A.map(q => ({ ...q, x: -q.x, deep: 0 })), step: 1.2 }); } const X = far ? xs : lines(xs, .95); loft(b, pt, X, far ? [[up, 0], [up + .16, 0], [up + .16, -.4]] : [[up, 0], [up + .1, .0], [up + .17, -.03], [up + .2, -.1], [up + .2, -.3]]);
    b.use({ skin: 'lime', tint: '#cdb08a', rough: .96, su: .3, sv: .3, vary: 0, wear: .1 }).sheet(far ? 1 : 2, far ? 1 : 5, (u, v) => [cx + (u - .5) * (w - .3) + .1, up + .17, cz + (.5 - v) * (d - .3)], { tu: 1, tv: 2 });
    if (!far) { b.use(LIME, { tint: '#8d7a5e' }).sheet(2, 5, (u, v) => [cx + (u - .5) * w, up - .02, cz + (v - .5) * d], { tu: 1, tv: 3 }); for (let i = 0; i < 11; i++) { const z = cz + (i / 10 - .5) * (d - 1.3); b.use(DARK, { skin: 'bark', tint: '#8d7355', su: 1.2, sv: .7 }).tube([[-6.5 + jit(.05), up - .08, z], [-3.5, up - .06, z + jit(.04)]], .065, { k: 6, cap: 1.4 }); } }
  }; shell(); b.part = SHADE; shell(); b.part = CORE;
  // bell, its beam, the cross on top
  b.use(DARK, { tint: '#5d4836' }).board([-.62, h + 2.62, -.24], [.62, h + 2.62, -.24], .12, .14); b.use({ skin: 'metal', tint: '#a5803f', rough: .42, metal: .75, su: 1, sv: 1 }).at(0, h + 2.02, -.24).lathe([[.33, 0], [.31, .05], [.23, .2], [.19, .38], [.12, .48], [0, .52]], 12, { round: true }); b.lathe([[.29, .01], [.2, .2], [0, .4, .3]], 10, { l: .4 }); b.use(IRON).stick([0, .3, 0], [0, -.08, 0], .02, 5).ball(0, -.1, 0, .05, 6); b.back(); for (const x of [-.1, .1]) b.use(IRON).stick([x, h + 2.5, -.24], [x, h + 2.7, -.24], .016, 4);
  rope(b, crook([.0, h + 1.95, -.24], [.34, h + 1.0, -.62], 3, .01), .012); b.use(IRON); for (const pt of [CORE, SHADE]) { b.part = pt; b.use(IRON, { tint: '#4a4038' }).board([0, bow(0), -.24], [0, bow(0) + .95, -.24], .06, .06, { j: 0 }).board([-.28, bow(0) + .64, -.24], [.28, bow(0) + .64, -.24], .06, .06, { j: 0 }); } b.part = CORE;
  // steps, bench, flags of the forecourt, low walls, cross of stone
  b.use(CUT, { tint: '#d2bf9b' }).box(0, -.2, .55, 2.6, .3, .95, { e: .03 }).box(0, -.25, 1.0, 3.3, .2, 1.0, { e: .03 }); flags(b, -4.2, 4.2, 1.35, 6.3, 1.32, P.land); P.floor(0, .7, 1.4, .6, .1); flags(b, -6.05, -3.65, -6.9, -.3, 1.15, P.land);
  b.use(CHALK).box(-3.86, 0, -3.6, .5, .44, 5.2, { e: .06, n: 5 }); P.wall(-3.86, -3.6, .25, 2.6, .44); const walls = [[[-6.8, 6.4], [-1.6, 7.1]], [[1.6, 7.1], [6.8, 6.4]], [[6.8, 6.4], [7.4, .4]], [[-6.8, 6.4], [-7.4, .4]]]; for (const [a, c] of walls) lowWall(b, P, a, c); b.part = SHADE; for (const [a, c] of walls) lowWall(b, P, a, c); b.part = CORE;
  for (const p of [CORE, SHADE]) { b.part = p; b.use(CUT, { tint: '#cbb894' }).box(4.6, -.2, 4.2, 1.3, .42, 1.3, { e: .04 }).box(4.6, .2, 4.2, .85, .3, .85, { e: .04 }).board([4.6, .48, 4.2], [4.6, 2.9, 4.2], .22, .2, { up: [0, 0, 1], e: .04, n: 3 }).board([4.05, 2.35, 4.2], [5.15, 2.35, 4.2], .2, .19, { up: [0, 1, 0], e: .04, n: 2 }); } b.part = CORE; P.wall(4.6, 4.2, .62, .62, 2.6);
  for (const s of [-1, 1]) { plantPot(b, t, s * 1.72, .1, .95, .26, { leaf: ['#5f7a45', '#6e8a50', '#4f6a3c'], n: 20, big: 1.9, bloom: ['#d8553f', '#e4705a', '#c9402f'], blooms: 10 }); P.post(s * 1.72, .95, .3, .8); } plantPot(b, t, -3, 0, 5.9, .32, { leaf: ['#a3ad8c', '#8f9b78'], spikes: ['#9a7fc9', '#8468b8', '#b39ada'], big: 2.0 }); P.post(-3, 5.9, .34, .8);
  lamp(b, P, -4.95, 2.25, -2.4, 1.05, 1.1); b.use(IRON).stick([-4.95, 2.7, -2.4], [-4.95, 3, -2.4], .008, 4); lamp(b, P, 1.35, 2.42, .34, .9, .9); b.use(IRON).tube([[1.35, 3.0, .06], [1.35, 3.08, .24], [1.35, 2.9, .34]], .013, { k: 4 });
  for (const [x, z, k] of [[-9.4, -2, 8.5], [-9.7, -5.4, 7.2], [-9.2, -8.8, 9], [8.6, 4.2, 7.6]]) cypress(b, t, P, x, z, k);
  // walls of the game
  P.wall(0, -6.2, 3.65, 6.3, 6.5); P.wall(0, -.25, 1.1, .35, 9); P.wall(5.1, -7.75, 1.5, 2.3, 3.1); P.wall(-4.8, -9.6, 1.2, 1.8, 3.3); for (const [s, z] of [[1, -2.6], [1, -11.35], [-1, -12.2]]) P.wall(s * 3.9, z, .62, .42, 3.9); for (const z of [-.33, -2.46, -4.73, -6.87]) P.wall(-6.07, z, .27, z < -.4 && z > -6.8 ? .26 : .26, 3.2); for (const [z, y] of [[-.33, 1], [-6.87, 1]]) { P.wall(-5.93, z, .3, .24, 3.2); P.wall(-3.95, z, .3, .24, 3.2); }
  return finish(P, mats, b, t, { cell: .24, far: 62, till: 75 });
}

/* ================= the farm houses ================= */
const smokes = (r, o) => { o.userData.till = 130; r.far.push(o); return r; };
const LEAF = ['#7d9a4e', '#6b8843', '#8fab5a', '#5f7a3c'], MAGENTA = ['#e0368f', '#c92a84', '#ee5aa8', '#b52478', '#f27fbd'];
// Climbing plants: a stem and n bunches of leaves around it, those in the middle darker. r: how far they reach, as a function of the way 0..1
function creeper(b, t, pts, r, n, tints, o = {}) {
  const C = new THREE.CatmullRomCurve3(pts.map(p => new THREE.Vector3(...p))), from = o.from ?? .12, size = o.size || .3; for (const s of [0, 3]) b.use(DARK, { skin: 'bark', tint: '#8a7055' }).tube(C.getPoints(14).map((p, i) => [p.x + cos(s + i * .6) * .035, p.y, p.z + sin(s + i * .6) * .035]), q => .03 * (1.3 - q), { k: 5 });
  for (let i = 0; i < n; i++) { const k = from + (1 - from) * (i + chance()) / n, q = C.getPoint(k), a = chance() * TAU, y = chance() * 2 - 1, h = sqrt(1 - y * y), e = chance() ** .6, d = e * r(k), nx = cos(a) * h, nz = sin(a) * h; bunch(t, 'leaf', [q.x + nx * d, q.y + y * d * (o.flat ?? .8), q.z + nz * d], [nx, y + .7, nz + .3], size * (.75 + .5 * chance()), pick(tints), .5 + .55 * e * (.75 + .25 * y), .07); } }
// Bougainvillea: woody stems, a cushion of leaves, over it the papery blossoms, and loose shoots that bow down under their weight. It leans on a wall behind it (-z)
function bougain(b, t, pts, r, n, shoots) {
  const C = new THREE.CatmullRomCurve3(pts.map(p => new THREE.Vector3(...p))); for (const s of [0, 2.1, 4.2]) b.use(DARK, { skin: 'bark', tint: '#94785a' }).tube(C.getPoints(14).map((p, i) => [p.x + cos(s + i * .55) * .055, p.y, p.z + sin(s + i * .55) * .045]), q => .032 * (1.25 - q), { k: 5 });
  for (let i = 0; i < n; i++) { const k = .13 + .87 * (i + chance()) / n, q = C.getPoint(k), a = chance() * TAU, y = chance() * 2 - 1, h = sqrt(1 - y * y), nx = cos(a) * h, nz = sin(a) * h, z = nz < -.25 ? -nz : nz, leafy = i % 5 < 2, d = r(k) * (leafy ? .42 + .4 * chance() : .74 + .36 * chance());
    bunch(t, leafy ? 'leaf' : 'bract', [q.x + nx * d, q.y + y * d * .85, q.z + z * d * .62 + .04], [nx * .9, y * .5 + .45, z * .7 + .5], leafy ? .34 : .25 + .1 * chance(), pick(leafy ? LEAF : MAGENTA), leafy ? .5 + .2 * chance() : .8 + .16 * y + .14 * chance(), .06); }
  for (let j = 0; j < shoots; j++) { const k = .32 + .66 * (j + chance()) / shoots, q = C.getPoint(k), dx = jit(.9), L = .5 + .4 * chance(), R = r(k) * .7, P = u => [q.x + dx * (R + L * u), q.y + .45 * R + L * (.5 * u - .85 * u * u), q.z + .62 * (R + L * u)]; b.use(DARK, { skin: 'bark', tint: '#7f8a55' }).tube([0, .35, .7, 1].map(P), .006, { k: 3 });
    for (let m = 1; m < 7; m++) bunch(t, m === 1 ? 'leaf' : 'bract', P(m / 6), [dx * .7 + jit(.4), .7, .7], .27 * (1.1 - .08 * m), pick(m === 1 ? LEAF : MAGENTA), .9 + .2 * chance(), .14); } }
export function finca(world, mats) {
  reseed(223); const P = place(world, ...SPOTS.finca), b = new Batch(20000), t = new Batch(5000), BLUE = '#4b7fa6', BROWN = '#7d5638';
  const shell = () => {
    cube(b, 0, 0, 7.4, 5.2, 3.3, { beams: 'front', holes: [{ x: -.2, y: 0, w: 1.25, h: 2.2, deep: .34, fill: door(b, BLUE, { two: 2, open: [.0, .0] }) }, { x: -2.5, y: 1.05, w: .8, h: 1, fill: win(b, BLUE, { shut: 2.75, beam: true }) }, { x: 2.3, y: 1.05, w: .8, h: 1, fill: win(b, BLUE, { shut: 2.75, beam: true }) }] });
    cube(b, 5.6, -.9, 4, 4.6, 5.5, { beams: 'front right', holes: [{ x: 0, y: 3.35, w: .9, h: 1.35, fill: win(b, BLUE, { shut: 2.7, beam: true }) }, { x: .2, y: .95, w: .6, h: .7, fill: win(b, null, { bars: true, beam: true }) }, { on: 'right', x: 0, y: 3.5, w: .7, h: .9, fill: win(b, BLUE, { shut: 2.7 }) }, { on: 'right', x: .6, y: 1, w: .6, h: .7, fill: win(b, null, { bars: true }) }] });
    cube(b, -5.4, -1.3, 3.6, 3.8, 2.6, { beams: 'front left', holes: [{ x: .1, y: 0, w: .95, h: 1.95, fill: door(b, BROWN) }, { on: 'left', x: 0, y: 1.3, w: .5, h: .6, fill: win(b, null, { bars: true }) }] });
    // chimney with its little roof
    const far = b.part === SHADE; cube(b, 2.4, -1.2, .72, .62, 4.35, { foot: 2.9, r: .06, rim: .02, lean: 0 }); b.use(CHALK).box(2.4, 4.33, -1.2, .9, .1, .8, { e: .03 }); if (!far) { for (const x of [-.32, .32]) for (const z of [-.26, .26]) b.box(2.4 + x, 4.42, -1.2 + z, .14, .3, .14, { e: .02 }); b.use(HOLLOW).box(2.4, 4.42, -1.2, .5, .22, .4); } b.use(CLAY, { tint: '#bd7a4f' }).box(2.4, far ? 4.5 : 4.71, -1.2, .98, .09, .9, { e: .03 });
    porch(b, P, -3.6, 3.5, 2.55, 5.35, 2.52, [-3.4, -1.15, 1.1, 3.3]); oven(b, P, -6.1, 1.9, 1.05, .25);
  }; shell(); b.part = SHADE; shell(); b.part = CORE; P.lamps.length = 0; P.halos.length = 0;
  for (let i = 0; i < 9; i++) { b.use(CHALK).box(3.2 - .36 * i, -.2, -3.02, .4, .54 + .34 * i, .86, { e: .035 }); } b.part = SHADE; b.use(CHALK).box(1.75, 0, -3.02, 3.3, 1.9, .86); b.part = CORE; P.wall(1.75, -3.05, 1.7, .5, 3.2);
  flags(b, -3.6, 3.5, 2.6, 5.4, 1.2, P.land);
  // table under the porch, pots and jars, peppers drying at the door, a bench
  table(b, 1.6, 4.1, .6, .74, .02); P.post(1.6, 4.1, .6, .74); chair(b, 2.5, 4.15, -1.7, '#4b7fa6', .02); chair(b, .74, 4.35, 1.3, '#4b7fa6', .02); chair(b, 1.7, 5.0, PI, '#b99a72', .02); for (const [x, z] of [[2.5, 4.15], [.74, 4.35], [1.7, 5]]) P.post(x, z, .24, .9);
  jar(b, 1.5, .76, 4.02, .34); b.use(GLAZE).at(1.8, .76, 4.2).lathe([[.1, 0], [.17, .05], [.2, .09], [.17, .1], [.1, .05], [0, .03]], 9).back(); for (const [x, z, h] of [[-3.15, 2.95, .72], [-2.72, 3.2, .52], [3.05, 3.0, .66]]) { jar(b, x, .02, z, h); P.post(x, z, h * .32, h); }
  for (const [x, z, r] of [[-1.3, 2.95, .2], [.88, 2.95, .2], [-3.35, 5.75, .27], [3.3, 5.75, .27]]) { plantPot(b, t, x, z > 5.4 ? min(.01, P.land(x, z)) : .01, z, r, { leaf: LEAF, n: 16, big: 1.8, bloom: r > .22 ? ['#f2e2ec', '#f4b9cf'] : ['#d8332a', '#e44a3a'], blooms: 9 }); P.post(x, z, r + .05, .6); }
  b.use({ skin: 'plain', tint: '#b22f22', rough: .5, su: 3, sv: 3, vary: .2 }); for (const x of [-1.22, .72, .95]) { for (let i = 0; i < 9; i++) for (const s of [-1, 1]) { const y = 2.02 - i * .085; b.tube([[x + s * .015, y, 2.74], [x + s * .05, y - .03, 2.77], [x + s * .06, y - .1, 2.76]], q => .017 * (1 - q * .7), { k: 4 }); } b.also({}); }
  b.use(CHALK).box(-2.35, 0, 2.86, 1.5, .42, .42, { e: .05, n: 2 }); P.wall(-2.35, 2.9, .75, .22, .42);
  creeper(b, t, [[-3.5, 0, 5.5], [-3.36, 1.4, 5.38], [-3.1, 2.5, 5.2], [-1.6, 2.86, 5.0], [.6, 2.92, 4.9]], k => .12 + .3 * sstep(.3, .7, k), 200, LEAF, { flat: .6 });
  // bougainvillea in the corner between the two cubes. Its stems stand outside of the wall (it ends at x 3.7, z 2.6)
  bougain(b, t, [[4.02, 0, 2.3], [3.9, 1.1, 2.2], [3.88, 2.3, 2.05], [3.95, 3.2, 1.88], [4.4, 3.95, 1.72], [5.2, 4.25, 1.66]], k => .14 + .46 * sin(min(1, k * 1.12) * PI) ** .7, 250, 9); bougain(b, t, [[3.98, .1, 2.42], [3.84, 1.3, 2.74], [3.0, 2.1, 2.84], [2.0, 2.5, 3.0]], k => .32 * (1.05 - .5 * k), 70, 3);
  for (let i = 0; i < 9; i++) bunch(t, 'bract', [2.5 + chance() * 1.5, .045, 2.8 + chance() * 1.1], [jit(.1), 1, jit(.1)], .16 + .12 * chance(), pick(MAGENTA), .85, 0);      // fallen blossoms
  // the well: a white ring, a frame with a wheel, rope and bucket
  const gy = P.land(6.4, 5.4); b.at(6.4, gy, 5.4).use(CHALK, { wear: .3 }).lathe([[.86, -.3, .8], [.84, .3], [.82, .78], [.76, .84], [.62, .84], [.56, .78], [.54, .2, .4]], 16, { wob: .012 }); b.use(HOLLOW).lathe([[.56, .22], [0, .22]], 10); for (const s of [-1, 1]) trunk(b, s * .74, .4, 0, 2.05, .06, { stumps: 1 }); b.use(DARK).tube(crook([-1, 2.02, 0], [1, 2.05, 0], 3, .01), .06, { k: 7, cap: 1.3 });
  b.use(WOOD).at(0, 1.72, 0, 0, 0, PI / 2).lathe([[.05, -.05], [.16, -.05], [.12, 0], [.16, .05], [.05, .05]], 12).back(); rope(b, [[.0, 1.9, .0], [0, 1.72, .16], [.02, 1.02, .16]], .013); rope(b, [[0, 1.72, -.16], [0, .5, -.16]], .013); b.use(WOOD, { tint: '#a27c54' }).at(.02, .78, .16).lathe([[.1, 0], [.13, .24], [.115, .24], [.09, .03]], 9, { wrap: 3 }).back(); b.back(); b.part = SHADE; b.use(CHALK).at(6.4, gy, 5.4).lathe([[.84, -.3], [.8, .84], [0, .84, .5]], 7).back(); b.part = CORE; P.post(6.4, 5.4, .9, 2); 
  const stones = [[[-8.6, 7.6], [-1.6, 7.9]], [[1.5, 8.0], [9, 8.2]], [[9, 8.2], [10.2, -2.5]], [[-8.6, 7.6], [-9.4, -2]]]; for (const [a, c] of stones) dryWall(b, P, [a, c]); b.part = SHADE; for (const [a, c] of stones) dryWall(b, P, [a, c]); b.part = CORE;
  // washing between the well and the low wall
  for (const [x, z] of [[8.2, 6.6], [8.7, 2.2]]) { const g = P.land(x, z); trunk(b, x, g - .3, z, g + 2.1, .05, { stumps: 1 }); P.post(x, z, .1, 2); } const g0 = P.land(8.2, 6.6) + 2.02, g1 = P.land(8.7, 2.2) + 2.02, on = (u, d = 0) => [lerp(8.2, 8.7, u), lerp(g0, g1, u) - .2 * 4 * u * (1 - u) * .5 - d, lerp(6.6, 2.2, u)]; rope(b, Array.from({ length: 9 }, (_, i) => on(i / 8)), .008, { k: 4 });
  for (const [u0, u1, h, c] of [[.06, .3, 1.15, '#f3ecdc'], [.34, .5, .7, '#7fa3bd'], [.54, .66, .62, '#d98a5e'], [.7, .94, 1.05, '#efe6d2']]) hang(t, on(u0), on(u1), h, 0, { ...CLOTH, tint: c }, { nu: 8, nv: 4, tu: (u1 - u0) * 4, tv: h, sway: .55, wave: .035 });
  lamp(b, P, -1.15, 1.72, 5.05, 1, 1.2); b.use(IRON).tube([[-1.15, 2.2, 5.24], [-1.15, 2.26, 5.12], [-1.15, 2.18, 5.05]], .012, { k: 4 }); lamp(b, P, -4.55, 1.78, .82, .9, .8); b.use(IRON).tube([[-4.55, 2.3, .56], [-4.55, 2.36, .72], [-4.55, 2.2, .82]], .012, { k: 4 });
  P.wall(0, 0, 3.7, 2.6, 3.3); P.wall(5.6, -.9, 2, 2.3, 5.5); P.wall(-5.4, -1.3, 1.8, 1.9, 2.6);
  const r = finish(P, mats, b, t, { cell: .22, far: 46 }); return smokes(r, chimney(P.root, 2.4, 4.62, -1.2, .46, 8));
}
export function small(world, mats) {
  reseed(227); const P = place(world, ...SPOTS.small), b = new Batch(12000), t = new Batch(3000), GREEN = '#5d8c66';
  const shell = () => { cube(b, 0, 0, 7.4, 5.2, 3.3, { beams: 'front left', holes: [{ x: -.2, y: 0, w: 1.25, h: 2.2, deep: .34, fill: door(b, GREEN, { two: 2, open: [0, 1.9], room: 1.6 }) }, { x: -2.5, y: 1.05, w: .8, h: 1, fill: win(b, GREEN, { shut: 2.75, beam: true }) }, { x: 2.3, y: 1.05, w: .8, h: 1, fill: win(b, GREEN, { shut: 2.75, beam: true }) }, { on: 'left', x: 0, y: 1.3, w: .55, h: .75, fill: win(b, null, { bars: true }) }] });
    cube(b, 2.4, -1.2, .72, .62, 4.2, { foot: 2.9, r: .06, rim: .02, lean: 0 }); b.use(CLAY, { tint: '#bd7a4f' }).box(2.4, 4.2, -1.2, .9, .1, .8, { e: .03 }); porch(b, P, -2.7, 2.7, 2.55, 4.75, 2.44, [-2.5, .05, 2.5]); oven(b, P, 5, .6, 1, 0); };
  shell(); b.part = SHADE; shell(); b.part = CORE; flags(b, -2.7, 2.7, 2.6, 4.8, 1.1, P.land); for (const [x, z, r] of [[1.0, 2.95, .22], [-3.2, 3, .26]]) { plantPot(b, t, x, .01, z, r, { leaf: LEAF, n: 16, big: 1.8, bloom: ['#e4604c', '#d8453a'], blooms: 9 }); P.post(x, z, r + .05, .6); } jar(b, -1.6, .02, 3.05, .66); P.post(-1.6, 3.05, .24, .66); chair(b, 1.9, 3.8, 2.6, GREEN, .02); P.post(1.9, 3.8, .24, .9); stool(b, 2.2, 3.0, .45, .02);
  const stones = [[[-6.5, 5.8], [-.4, 5.95]], [[1.3, 5.95], [6.5, 6]]]; for (const [a, c] of stones) dryWall(b, P, [a, c], .7); b.part = SHADE; for (const [a, c] of stones) dryWall(b, P, [a, c], .7); b.part = CORE;
  creeper(b, t, [[2.6, 0, 4.9], [2.5, 1.4, 4.8], [2.2, 2.5, 4.6], [.6, 2.82, 4.4]], k => .12 + .3 * sstep(.3, .7, k), 160, LEAF, { flat: .6 }); lamp(b, P, -1.1, 1.75, 2.86, .95, 1); b.use(IRON).tube([[-1.1, 2.3, 2.6], [-1.1, 2.36, 2.76], [-1.1, 2.16, 2.86]], .012, { k: 4 }); P.wall(0, 0, 3.7, 2.6, 3.3);
  return smokes(finish(P, mats, b, t, { cell: .22, far: 46 }), chimney(P.root, 2.4, 4.3, -1.2, .38, 7));
}

/* ================= the mill ================= */
export function mill(world, mats) {
  reseed(229); const P = place(world, ...SPOTS.mill), b = new Batch(9000), s = new Batch(3000), h = 6.6, R0 = 2.95, R1 = 2.35;
  const shell = () => { const far = b.part === SHADE, rad = y => lerp(R0, R1, max(0, y) / h), put = (x, y, o) => { const a = x / R0, r = rad(y) + o + (far ? 0 : .04 * noise2(x * .6, y * .5) + .01 * noise2(x * 2.4, y * 2)); return [sin(a) * r, y, cos(a) * r]; }, L = PI * R0, q = [{ x: 0, y: 0, w: 1, h: 2, deep: .4, fill: door(b, '#4b7fa6', { deep: .3 }) }, { x: 1.9, y: 4.3, w: .6, h: .75, fill: win(b, null, {}) }, { x: -2.3, y: 2.7, w: .5, h: .62, fill: win(b, null, { bars: true }) }];
    b.use(CHALK); wall(b, put, Array.from({ length: (far ? 8 : 19) }, (_, i) => -L + i / (far ? 7 : 18) * 2 * L), far ? [-1.6, h] : [-1.6, 0, .35, h], { holes: far ? [] : q, step: far ? 99 : 1.05, edge: h }); for (const k of q) stand(b, put, k, k.fill);
    // cone of straw in two layers
    const cone = (r, y0, y1, n, l, c) => b.use(STRAW, { tint: c, l, su: 1, sv: 1 }).sheet(n, far ? 1 : 5, (u, v) => { const a = u * TAU, k = far ? 1 : 1 + .03 * sin(a * 9) * (1 - v) + .02 * noise2(cos(a) * 3, sin(a) * 3), e = !far && v < .01 ? .1 : 0, m = r * (1 - v) ** .92 * k; return [sin(a) * m, lerp(y0, y1, v) - e, cos(a) * m]; }, { tu: 14, tv: 2.4 }); cone(2.78, h - .12, h + 1.95, far ? 8 : 22, 1, '#c6a164'); if (!far) { cone(2.5, h + .42, h + 2.02, 20, 1.08, '#d2ae70'); b.use(STRAW, { tint: '#8f7146', l: .5 }).sheet(18, 1, (u, v) => [sin(-u * TAU) * lerp(2.76, 2.2, v), h - .2 + v * .1, cos(u * TAU) * lerp(2.76, 2.2, v)], { tu: 12, tv: 1 }); } };
  shell(); b.part = SHADE; shell(); b.part = CORE; b.use(DARK, { tint: '#7b5f43' }).tube([[0, h - .1, 1.6], [0, h - .1, 3.15]], .15, { k: 9, cap: 1.2 }); b.use(IRON).at(0, h - .1, 2.75, 0, PI / 2).lathe([[.165, -.05], [.175, 0], [.165, .05]], 10).back(); b.use(DARK).tube(crook([0, h + 1.9, 0], [0, h + 2.5, 0], 2, .01), .04, { k: 5, cap: 1 });
  // the tail beam at the back turns the cap into the wind
  b.use(DARK, { skin: 'bark', tint: '#8d7355' }).tube([[0, h + .1, -2.2], [0, 4.2, -3.9], [0, .9, -5.0]], .07, { k: 6, cap: 1.2 }); P.post(0, -4.9, .16, 1.4); for (let k = 0; k < 4; k++) { const z = 3.12 + k * .46, Y = min(-.02, max(P.land(0, z), -.17 * k)); b.use(LIME, { tint: pick(DRY) }).box(jit(.05), Y - .5, z, 1.75 + k * .12, .56, .5, { e: .04, j: .015, n: 2 }); } jar(b, 1.05, 0, 3.0, .7); P.post(1.05, 3.0, .24, .7); b.use(CLOTH, { tint: '#d9c69e' }); for (const [x, z, r] of [[-1.0, 3.12, .24], [-1.42, 2.95, .22], [-1.2, 3.42, .22]]) { b.at(x, 0, z, chance() * 6).lathe([[r * .9, 0], [r * 1.08, r * .7], [r, r * 1.7], [r * .4, r * 2.2], [r * .5, r * 2.5], [0, r * 2.35]], 8, { round: true, wob: .05 }).back(); P.post(x, z, r, .5); }
  lamp(b, P, .78, 2.0, 3.14, .95, 1); b.use(IRON).tube([[.78, 2.5, 2.8], [.78, 2.58, 3.02], [.78, 2.4, 3.14]], .012, { k: 4 }); P.post(0, 0, 3.0, 8.5);
  // the wheel of sails: six spars, on each a three-cornered cloth that is tied to the tip of the next one
  const spar = (a, r) => [cos(a) * r, sin(a) * r, .02], N = 6, T = 4.5, make = far => { for (let i = 0; i < N; i++) { const a = i / N * TAU, c = a - .62; s.use(WOOD, { tint: '#b3936a' }).stick([0, 0, .02], spar(a, T), .055, far ? 3 : 6, .03);
      s.use(CLOTH, { tint: pick(['#efe5cd', '#f3ead6', '#e6dabd']), su: 1, sv: 1, vary: .03, sway: 0 }).sheet(far ? 1 : 5, far ? 1 : 3, (u, v) => { const r = lerp(.55, T * .97, u), w = v * (1 - u) ** .85, q = spar(a, r), m = spar(c, 1.9), k = .34 * sin(v * PI) * sin(min(1, u * 1.1 + .1) * PI); return [lerp(q[0], m[0], w), lerp(q[1], m[1], w), .05 + k, .93 + .07 * v]; }, { back: far ? .001 : .004, tu: 4, tv: 1.6 });
      if (!far) { rope(s, [spar(a, T * .985), spar(a + TAU / N, T * .985)], .012, { k: 3 }); rope(s, [spar(a, T * .97), [0, 0, 1.15]], .01, { k: 3 }); rope(s, [spar(a, T * .5).map((v, k) => k < 2 ? v : .03), spar(c, 1.9)], .012, { k: 3 }); } } if (!far) s.use(DARK).tube([[0, 0, -.2], [0, 0, 1.2]], q => .1 - .05 * q, { k: 7, cap: 1.2 }); }; make(false); s.part = SHADE; make(true); s.part = CORE;
  const out = finish(P, mats, b, null, { cell: .22, far: 60 }), hub = new THREE.Group(); hub.position.set(0, h - .1, 3.22); P.root.add(hub); shade([s], { cell: .3, ground: null, low: .5 }); piece(s, mats.solid, hub, { near: 60, far: 60 }); out.hub = hub; return out;
}

/* ================= at the water ================= */
const PORT = ['#3f8f92', '#c05a42', '#4d7fa8', '#d59a45', '#5d8c66'], LIMES = ['#f8f1e3', '#efdfc2', '#f8f1e3', '#ecdabb', '#f5ecdb'].map(tone), AJAR = [0, 1.75, 1.95, 0, 1.8];
// two poles, a beam and a net over it, corks at its foot
function netRack(b, t, P, x, z, w, ry, tint = '#9fb0a0') { const y = P.land(x, z), c = cos(ry), s = sin(ry), at = (a, Y, d = 0) => [x + a * c + d * s, y + Y, z - a * s + d * c]; for (const k of [-1, 1]) { const p = at(k * w / 2, 0); trunk(b, p[0], y - .3, p[2], y + 1.62, .05, { stumps: 1 }); P.post(p[0], p[2], .1, 1.6); }
  b.use(DARK, { skin: 'bark', tint: '#8d7355' }).tube(crook(at(-w / 2 - .2, 1.62), at(w / 2 + .2, 1.66), 4, .012), .042, { k: 6, cap: 1.3 }); const f = chance() * 5;
  for (const k of [-1, 1]) hang(t, at(-w / 2 + .1, 1.64, k * .04), at(w / 2 - .1, 1.66, k * .04), 1.4, .0, { skin: 'net', tint, rough: .95, vary: .05 }, { nu: 7, nv: 4, tu: w * 2.2, tv: 2.6, sway: .22, wave: .06, long: u => 1.25 + .2 * sin(u * 7 + f + k) });
  b.part = FINE; for (let i = 0; i < 9; i++) { const p = at((i / 8 - .5) * (w - .3), .36 + .12 * sin(i * 2.3), .09); b.use({ skin: 'plain', tint: pick(['#c98d55', '#e08a3c', '#efe2c8']), rough: .7 }).ball(...p, .045, 6, .7); } b.part = CORE; }
// a lobster pot: rings of willow with net between them
function pot(b, t, x, y, z, ry, s = 1) { b.at(x, y, z, ry, 0, 0, s).use(DARK, { tint: '#a5814f' }); const R = .26; for (const k of [-.36, -.12, .12, .36]) b.tube(Array.from({ length: 9 }, (_, i) => [k, .03 + sin(i / 8 * PI) * R * 1.15, cos(i / 8 * PI) * R]), .013, { k: 4 }); for (const a of [0, .25, .5, .75, 1]) b.stick([-.38, .03 + sin(a * PI) * R * 1.15, cos(a * PI) * R], [.38, .03 + sin(a * PI) * R * 1.15, cos(a * PI) * R], .011, 4);
  b.use(WOOD, { l: .7 }).box(0, 0, 0, .78, .03, .54, { e: .006 }); b.back(); t.at(x, y, z, ry, 0, 0, s).use({ skin: 'net', tint: '#a08c62', rough: .95, vary: .05 }).sheet(1, 6, (u, v) => [(u - .5) * .76, .03 + sin(v * PI) * R * 1.13, cos(v * PI) * R * .98], { tu: 4, tv: 4 }); t.back(); }
function anchor(b, x, y, z, ry) { b.at(x, y, z, ry, -.16).use(RUST).stick([0, .06, 0], [0, 1.2, 0], .032, 6).tube([[-.42, .42, 0], [-.3, .16, 0], [0, .05, 0], [.3, .16, 0], [.42, .42, 0]], q => .04 - .02 * abs(q * 2 - 1), { k: 6 }); for (const s of [-1, 1]) b.board([s * .42, .34, 0], [s * .4, .56, 0], .03, .16, { up: [1, 0, 0], e: .01 }); b.use(DARK).stick([0, 1.02, -.42], [0, 1.02, .42], .035, 6); b.use(RUST).tube(Array.from({ length: 9 }, (_, i) => [sin(i / 8 * TAU) * .08, 1.28 + cos(i / 8 * TAU) * .08, 0]), .014, { k: 4 }); b.back(); }
// one hut: white walls, a wide door, roof of beams, brushwood and dried seaweed. P is the place of all huts of a group
function hut(b, t, P, x, z, i) { const y = P.land(x, z) + .1, h = 2.55 + i % 3 * .14, w = 3.7, d = 5.2; b.lime = LIMES[i]; t.at(x, y, z, PI); b.at(x, y, z, PI);
  const shell = () => { const far = b.part === SHADE; cube(b, 0, -d / 2, w, d, h, { foot: -1.2, rim: .06, lean: .016, holes: [{ x: 0, y: 0, w: 2.5, h: 2.12, deep: .32, fill: door(b, PORT[i], { two: 2, open: [AJAR[i], AJAR[i] * .93], room: AJAR[i] ? 2.6 : 0 }) }] });
    if (far) { b.use(STRAW, { tint: '#8d7752' }).box(0, h, -d / 2, w + .04, .34, d + .04, { e: .08 }); return; }
    for (let k = 0; k < 8; k++) { const X = (k / 7 - .5) * (w - .3); b.use(DARK, { skin: 'bark', tint: '#8d7355', su: 1.2, sv: .7 }).tube(crook([X, h + .02, .48 + jit(.12)], [X + jit(.06), h + .02, -d - .4 + jit(.1)], 3, .02), .07, { k: 6, cap: 1.5 }); }
    thatch(b, 0, -d / 2, w + .1, d + .1, h + .03, 1, .34, '#9a8154'); for (let k = 0; k < 9; k++) b.use(LIME, { tint: pick(DRY) }).rock((chance() - .5) * w, h + .36, -.2 - chance() * (d - .4), .14 + chance() * .1, .1, .13 + chance() * .06); };
  shell(); b.part = SHADE; shell(); b.part = CORE; b.lime = null;
  if (AJAR[i]) { barrel(b, -1.05, 0, -2.35, .27, .76); crate(b, 1.0, 0, -2.3, .15, .6, .34, .42); crate(b, 1.02, .34, -2.32, -.1, .54, .3, .4); coil(b, .3, 0, -2.45, .22, 4, .024); for (const s of [0, 1]) { const X = -.45 + s * .2; b.use(WOOD, { tint: '#b08a5c' }).stick([X, .02, -2.2], [X + .12, 1.95, -2.84], .022, 5).board([X + .005, .02, -2.2], [X + .035, .6, -2.4], .13, .025, { up: [0, .3, 1], e: .01 }); }
    hang(t, [-1.5, 1.95, -2.6 + .1], [-.6, 2.02, -2.86], 1.0, .12, { skin: 'net', tint: '#a89f7c', rough: .95, vary: .05 }, { nu: 4, nv: 3, tu: 2.4, tv: 2, sway: .05, wave: .1 }); }
  b.back(); t.back(); P.wall(x, z + d / 2, w / 2, d / 2 + .06, y + h);
  // what hangs at the wall and stands beside it
  b.at(x, y, z, PI); for (const s of [-1, 1]) { b.use({ skin: 'plain', tint: pick(['#e08a3c', '#d0533f', '#efe2c8', '#4d7fa8']), rough: .6 }).ball(s * 1.58, 1.62 - .1 * s, .1, .13, 8); rope(b, [[s * 1.58, 1.75 - .1 * s, .1], [s * 1.56, 2.05, .03]], .012, { k: 4 }); } coil(b, 1.6, .02, .42, .2, 3, .022); b.back(); }
// two beams that lead down into the water, with rollers across. A deck lies on them, so that nobody walks through
function slip(b, P, x, z, L) { const y0 = P.land(x, z) + .1, at = k => { const Z = z - .2 - k * L; return [Z, max(-.62 - P.y, P.land(x, Z) + .1)]; }, n = 12; for (const s of [-1, 1]) b.use(GREY, { tint: '#93836c' }).board([x + s * .52, at(0)[1], at(0)[0]], [x + s * .52, at(.5)[1], at(.5)[0]], .13, .13, { n: 2, up: [0, 1, 0], j: .01 }).board([x + s * .52, at(.5)[1], at(.5)[0]], [x + s * .52, at(1)[1], at(1)[0]], .13, .13, { n: 2, up: [0, 1, 0], j: .01 });
  for (let i = 0; i < n; i++) { const [Z, Y] = at((i + .5) / n); b.use(DARK, { skin: 'bark', tint: i % 3 ? '#8f785a' : '#7c6a52', su: 1.2, sv: .8 }).tube([[x - .8 + jit(.06), Y + .06, Z + jit(.05)], [x + .8 + jit(.06), Y + .06, Z + jit(.05)]], .062, { k: 6, cap: 1.3 }); } b.part = SHADE; b.use(GREY).board([x, at(0)[1], at(0)[0]], [x, at(.8)[1], at(.8)[0]], 1.4, .1, { up: [0, 1, 0] }); b.part = CORE;
  for (let i = 0; i < 6; i++) { const [Z, Y] = at((i + .5) / 6); if (Y + P.y > -.3) P.floor(x, Z, .8, L / 12, Y + .12, 'wood'); } }
// place of a boat that lies on a slip: middle z, height and tilt. boats.js asks for it
export const slipBoat = (i, back) => { const [x, z] = HUTS[i], Z = z - back, a = H(x, Z - 2), c = H(x, Z + 2); return { x, z: Z, y: (a + c) / 2 + .78, pitch: atan2(c - a, 4) }; };
export function huts(world, mats, list, extra) {
  reseed(231 + list[0]); const [hx, hz] = HUTS[list[0]], P = place(world, hx, hz, 0, 0), b = new Batch(20000), t = new Batch(4000);
  for (const i of list) { const x = HUTS[i][0] - hx, z = HUTS[i][1] - hz; hut(b, t, P, x, z, i); slip(b, P, x, z, i < 3 ? 11.5 : 9.5); }
  if (list[0] === 0) {       // the three huts beside the bar and the drying place of the nets
    const N = (x, z) => [104 - x - hx, 7.6 - z - hz]; { const [x, z] = N(-1.35, -1.2); netRack(b, t, P, x, z, 3, .06, '#8fa79a'); } { const [x, z] = N(1.55, -.6); netRack(b, t, P, x, z, 2.4, -.1, '#a89f7c'); }
    for (const [x, z, r] of [[104.3 - hx, 5.4 - hz, .3], [104.95 - hx, 5.55 - hz, 1.2], [104.55 - hx, 5.45 - hz, .5]]) { const y = P.land(x, z); pot(b, t, x, y + (r === .5 ? .34 : 0), z, r); } P.wall(104.6 - hx, 5.5 - hz, .7, .35, 1.5); { const x = 102.6 - hx, z = 4.9 - hz, y = P.land(x, z); crate(b, x, y, z, .3, .62, .34, .44); b.part = FINE; for (let i = 0; i < 6; i++) fish(b, x - .18 + i * .07, y + .3, z + jit(.05), 1.4 + jit(.3), .34, pick(['#8fa3b0', '#c9695a', '#a8b4b8'])); b.part = CORE; P.wall(x, z, .34, .26, y + 1.3, .3); basket(b, x + .72, P.land(x + .72, z + .2), z + .2, .24, .26, { handle: true }); anchor(b, x + 1.0, P.land(x + 1, z + 1), z + 1.1, .5); }
    { const x = 104.9 - hx, z = 8.7 - hz, y = P.land(x, z); chair(b, x, z, PI + .4, '#4d7fa8', y); P.post(x, z, .26, y + 1.9); } barrel(b, 97.98 - hx, P.land(97.98 - hx, 4.6 - hz), 4.7 - hz, .3, .82); P.post(97.98 - hx, 4.7 - hz, .32, 1.9); crate(b, 98.0 - hx, P.land(98 - hx, 3.8 - hz), 3.7 - hz, .2, .55, .3, .4); P.wall(98 - hx, 3.7 - hz, .3, .22, 1.4, .2);
  } else { const x = -59.05 - hx, z = 3.1 - hz; pot(b, t, x, P.land(x, z), z, .4); pot(b, t, x + .1, P.land(x, z) + .33, z + .05, .1, .92); P.wall(x, z, .42, .32, P.land(x, z) + .8, .4); crate(b, x - .1, P.land(x, z + 1), z + .95, -.3, .6, .32, .42); P.wall(x - .1, z + .95, .32, .24, P.land(x, z + 1) + .5); netRack(b, t, P, -64.6 - hx, 1.9 - hz, 2.6, 1.2, '#8fa79a'); anchor(b, -54.4 - hx, P.land(-54.4 - hx, 3 - hz), 3 - hz, 1); }
  for (const i of [list[1], list[0]]) { const [x, z] = HUTS[i], a = x - hx + 1.42, c = z - hz - .17, y = P.land(x - hx, z - hz) + .1; lamp(b, P, a, y + 1.58, c, .95, 1); b.use(IRON).tube([[a, y + 2.12, c + .2], [a, y + 2.18, c + .06], [a, y + 2.02, c]], .012, { k: 4 }); }
  const line = list[0] === 0 ? pennants(P, hx, hz) : null; if (extra) extra(b, t, P); const r = finish(P, mats, b, t, { cell: .2, far: 56 });
  if (line) { shade([line], { cell: .3, ground: P.land, low: .8 }); const m = piece(line, mats.thin, P.root); m.userData.till = 95; r.far.push(m); } return r;
}
// Pennants over the lane in front of the three huts: small triangles of old sail cloth on ropes that go to and fro between the corner of the bar, the roof beams of the huts and two poles in the sand.
// Every one swings by itself: same cloth, same shader as sails and washing. All of it is a batch of its own: joined to the huts it would make them count as seen from the bar
function pennants(P, hx, hz) {
  const f = new Batch(5000), end = (i, s) => { const x = HUTS[i][0] - hx, z = HUTS[i][1] - hz; return [x + s * 1.21, P.land(x, z) + 2.67 + i % 3 * .14, z - .42]; }, pole = (x, z) => { const a = x - hx, c = z - hz, g = P.land(a, c), top = g + 3.75; trunk(f, a, g - .5, c, top, .055, { stumps: 1 }); P.post(a, c, .13, 3.6); lashing(f, a, top - .2, c, .07, 4, .011); return [a, top - .16, c]; };
  const A = pole(97.9, 1.3), B = pole(103.9, .9), bar = [89.56 - hx, H(84, 14) - P.y + 3.42, 8.1 - hz], COL = ['#b8503f', '#dcb65c', '#ece2cc', '#5f9694', '#cf7f4a'];
  let k = 0; for (const [a, c, sag] of [[bar, end(0, -1), .34], [end(0, 1), A, .24], [A, end(1, 1), .3], [end(1, 1), B, .28], [B, end(2, -1), .26]]) {
    const L = hypot(c[0] - a[0], c[2] - a[2]), at = u => [lerp(a[0], c[0], u), lerp(a[1], c[1], u) - sag * 4 * u * (1 - u), lerp(a[2], c[2], u)], n = round(L / .42), X = (c[0] - a[0]) / L, Z = (c[2] - a[2]) / L; rope(f, Array.from({ length: 13 }, (_, i) => at(i / 12)), .009, { k: 3 });
    for (const e of [a, c]) if (e !== A && e !== B) lashing(f, e[0], e[1] - .05, e[2], e === bar ? .15 : .085, 3, .01);
    for (let i = 1; i < n; i++) { const w = .125 + jit(.012), l = .33 + jit(.04), q = [at(i / n - w / L), at(i / n), at(i / n + w / L)], tilt = jit(.03), old = .86 + chance() * .2; f.use(CLOTH, { tint: COL[k++ % 5], phase: chance(), vary: .16, l: old, su: 2, sv: 2 });
      // three rows, narrower and narrower down to the tip; the upper edge is sewn around the rope
      const tip = [q[1][0] - Z * tilt, q[1][1] - l, q[1][2] + X * tilt], R3 = [0, .5, .96].map(v => { f.sway = .62 * v * v; return q.map((p, h) => f.v(lerp(p[0], tip[0], v), lerp(p[1] + .012, tip[1], v), lerp(p[2], tip[2], v), -Z, .1, X, h / 2, v, 1 - .12 * v)); });
      for (let j = 0; j < 2; j++) for (let h = 0; h < 2; h++) f.q(R3[j + 1][h], R3[j + 1][h + 1], R3[j][h + 1], R3[j][h]); } }
  return f;
}
export function jetty(world, mats) {
  reseed(241); const P = place(world, JETTY, 0, 0, 0), b = new Batch(9000), y = .745, z0 = 2.2, z1 = -13.5, W = .95;
  for (let z = z0, i = 0; z > z1; z -= .205, i++) b.use(GREY, { tint: pick(['#a8967a', '#b5a284', '#9a886d', '#a18f74']), vary: .14, wear: 0 }).board([-W + jit(.05), y - .022 + jit(.005), z - .1], [W + jit(.05), y - .022 + jit(.005), z - .1], .188, .045, { up: [0, 1, 0], open: true, e: .009, j: .004 });
  for (const s of [-1, 1]) b.use(DARK, { tint: '#7d6950' }).board([s * .7, y - .13, z0], [s * .7, y - .13, z1], .1, .16, { n: 8, j: .006 }); b.use(GREY, { l: .35 }).sheet(1, 6, (u, v) => [lerp(W - .1, -W + .1, u), y - .06, lerp(z0, z1, v)]);
  for (let k = 0; k < 6; k++) { const z = 1.1 - k * 2.75; for (const s of [-1, 1]) { const g = P.land(s * .93, z), top = y + (k % 2 === (s > 0 ? 0 : 1) ? .62 : .3), tall = k === 5 && s > 0 ? .75 : top; trunk(b, s * .97, min(g, -.2) - .6, z, tall, .1, { tint: '#7f6d56', stumps: 0, cap: 1.3 }); if (tall > 1.2) lashing(b, s * .97, tall - .24, z, .125, 4, .016); P.post(s * .97, z, .13, tall); } b.use(DARK, { tint: '#77634b' }).board([-1.02, y - .26, z], [1.02, y - .26, z], .1, .12); }
  // lamp on its pole, ladder into the water, things that wait for the next trip
  const zl = z1 + .5; b.use(DARK, { skin: 'bark', tint: '#85704f' }).tube(crook([-.82, y - .4, zl], [-.84, y + 2.62, zl], 4, .012), .055, { k: 7, cap: 1.2 }); b.tube([[-.84, y + 2.5, zl], [-.6, y + 2.6, zl], [-.38, y + 2.55, zl]], .032, { k: 6, cap: 1.2 }); lamp(b, P, -.38, y + 1.98, zl, 1.15, 1.6); b.use(IRON).stick([-.38, y + 2.48, zl], [-.38, y + 2.56, zl], .008, 4); P.post(-.83, zl, .1, y + 2.6);
  for (const s of [-.22, .22]) b.use(DARK).stick([s, y + .5, z1 - .1], [s, -1.3, z1 - .16], .034, 6); for (let i = 0; i < 6; i++) b.stick([-.22, y + .2 - i * .28, z1 - .12], [.22, y + .2 - i * .28, z1 - .12], .024, 5);
  for (const [pz, py] of [[z1 + 1, 0], [z1 + 1.75, 0]]) pot(b, b, .58, y + py, pz, 1.5, .92); P.wall(.6, z1 + 1.4, .3, .8, y + .4); crate(b, .6, y, -4.2, .1, .5, .32, .62); P.wall(.6, -4.2, .28, .33, y + .32); coil(b, .56, y, -8.6, .24, 4, .024); coil(b, -.6, y, -6.2, .2, 3, .02); b.part = SHADE; b.use(GREY, { tint: '#a8967a' }).box(0, y - .1, (z0 + z1) / 2, 2 * W, .1, z0 - z1, { e: .01 }); for (let k = 0; k < 6; k++) for (const s of [-1, 1]) b.use(DARK).stick([s * .97, -.8, 1.1 - k * 2.75], [s * .97, y + .4, 1.1 - k * 2.75], .1, 4); b.stick([-.83, y, zl], [-.83, y + 2.6, zl], .05, 4); b.part = CORE;
  // two ropes hold the boat that lies beside it
  for (const [z, top, p] of [[1.1 - 4 * 2.75, .5, [2.45, 1.0, -11.3]], [1.1 - 2 * 2.75, .2, [2.5, .86, -5.9]]]) { lashing(b, W + .02, y + top - .22, z, .125, 3, .016); rope(b, [0, .3, .6, 1].map(k => [lerp(W + .06, p[0], k), lerp(y + top - .18, p[1], k) - .55 * k * (1 - k), lerp(z, p[2], k)]), .015); }
  deck({ x0: JETTY - W - .05, x1: JETTY + W + .05, z0: z1 - .05, z1: z0 + .1, y, sound: 'wood' }); return finish(P, mats, b, null, { cell: .18, far: 48 });
}
// shades of straw on the beach, with couches of wood and cord
export function shades(world, mats) {
  reseed(251); const P = place(world, -8, 12, PI), b = new Batch(6000), parasol = (x, z, r) => { const y = P.land(x, z), h = 2.35; trunk(b, x, y - .4, z, y + h, .05, { stumps: 0 }); P.post(x, z, .12, y + h); const cone = (r0, y0, y1, c, l, n) => b.use(STRAW, { tint: c, l, su: 1.2, sv: 1.2 }).sheet(n, 4, (u, v) => { const a = u * TAU, k = 1 + (v < .01 ? .05 * sin(a * 11 + r) : .02 * sin(a * 7)); return [x + sin(a) * r0 * (1 - v) * k, y + lerp(y0, y1, v ** .85) - (v < .01 ? .1 + .03 * sin(a * 13) : 0), z + cos(a) * r0 * (1 - v) * k]; }, { tu: 9, tv: 1.6 });
      cone(r, h - .42, h + .16, '#c9a566', 1, 18); cone(r * .7, h - .1, h + .24, '#d6b478', 1.06, 14); b.use(STRAW, { tint: '#8f7146', l: .55 }).sheet(14, 2, (u, v) => { const a = -u * TAU; return [x + sin(a) * r * .98 * (1 - v), y + lerp(h - .46, h + .08, v), z + cos(a) * r * .98 * (1 - v)]; }, { tu: 8, tv: 1.5 }); for (let i = 0; i < 6; i++) { const a = i / 6 * TAU; b.use(DARK).stick([x, y + h - .1, z], [x + sin(a) * r * .92, y + h - .42, z + cos(a) * r * .92], .02, 4); } b.part = SHADE; b.use(STRAW, { tint: '#c39c5a' }).at(x, y, z).lathe([[r, h - .45], [0, h + .2]], 8).back(); b.stick([x, y, z], [x, y + h, z], .06, 4); b.part = CORE; };
  const couch = (x, z, ry) => { b.at(x, P.land(x, z), z, ry).use(WOOD, { tint: '#b08e62' }); for (const s of [-1, 1]) { b.board([s * .3, .3, -.9], [s * .3, .3, .95], .06, .07); for (const q of [-.75, .8]) b.stick([s * .3, -.12, q], [s * .3, .3, q], .032); b.board([s * .3, .3, -.38], [s * .3, .74, -1.0], .05, .05); } b.use(CLOTH, { tint: '#e3cfa6' }).sheet(2, 5, (u, v) => { const z = lerp(.92, -.4, v); return [(u - .5) * .58, .345 - .02 * sin(v * PI), z]; }, { back: .02 }); b.sheet(2, 3, (u, v) => [(u - .5) * .58, .35 + v * .4, -.4 - v * .56], { back: .02 }); b.back(); P.wall(x, z, .34, .95, P.land(x, z) + .4, ry); };
  parasol(0, 0, 1.55); couch(-1.1, .5, .12); couch(1.1, .5, -.1); parasol(5.4, -1.2, 1.55); couch(6.6, -.6, -.2); return finish(P, mats, b, null, { cell: .2, far: 60 });
}
export const LIMEWORK = { place, finish, wall, loft, around, chalk, CHALK };      // the tools for whitewashed walls, for other places
