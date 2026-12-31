// Ses Païsses: what two thousand years have left of a farm and its little sanctuary. A hall with a mosaic, open to the sea between columns, behind it a courtyard with a cistern,
// a room with an oil press, two rooms of which only the upright stones stand, and a tomb cut into the rock uphill.
// The whole house looks at Es Vedrà: everything here is measured from its middle, z towards the land, and then turned by TURN.
import * as THREE from '../lib/three.js';
import { LITE } from './core.js';
import { GROVES, INLAND, KEYSPOTS, H, lerp, noise2, seeded, sstep } from './terrain.js';
import { deck, solid } from './solid.js';
import { BARK, Batch, CLAY, CORE, CUT, DARK, FINE, GREY, IRON, LIME, R, SHADE, STRAW, bunch, bush, footed, footing, jit, limb, pick, piece, rope, shade, skinned, sow, tone, touch } from './props.js';
import { M, PLAIN, boulder, cloud, crude, mix, tile } from './finds.js';
import { NET, layNet, layStones } from './mosaic.js';

const { sin, cos, abs, min, max, floor, ceil, round, hypot, atan2, sqrt, PI } = Math, TAU = PI * 2, clamp = (x, a = 0, b = 1) => x < a ? a : x > b ? b : x;
const [CX, CZ] = INLAND.ruins, TURN = .055, C = cos(TURN), S = sin(TURN);
// from the plan of the house to the world
export const plan = (x, z) => [CX + x * C + z * S, CZ - x * S + z * C];
const NEST = [-11.72, 8.62], NESTUP = .94;      // the corner on which the gull has built
const ROUND = [0, -4.6, 2.25];      // the mosaic: middle and radius
// what the quest needs to know: where things lie and how they are turned
export const AT = { turn: TURN, mosaic: plan(ROUND[0], ROUND[1]), coin: plan(1.55, -6.55), tess: [plan(...NEST), plan(14.4, 5.4), plan(10.35, 1.7)], up: [NESTUP, .01, .32], tomb: plan(-1.5, 14.3), cistern: plan(3.4, 4.6), press: plan(9.5, 4.3), columns: plan(0, -9.5), olive: plan(-4.5, 1.6), load: plan(10.9, -7.3) };

// the wild olive in the wall and a fig that drinks from the cistern: they grow with the other trees, see flora.js
for (const [x, z, kind, size] of [[-5.9, 1.38, 0, 3.3], [5.05, 7.5, 1, 2.6]]) GROVES.push([...plan(x, z), kind, size]);
// nothing may take root in the tomb or before its door
for (const [x, z] of [[-1.5, 14], [-1.5, 17], [-3.6, 16.6], [.6, 16.6]]) KEYSPOTS.push(plan(x, z));

/* ================= the plan ================= */
const PALE = ['#e0cda6', '#d6c198', '#e6d6b4', '#cbb58c', '#dbc6a0', '#d1be9a', '#e3d1ac'], WARM = ['#d4b682', '#c9a974', '#dac090', '#c0a070'], RUBBLE = ['#c4b089', '#b5a07a', '#d0bd96', '#a8946f', '#bba67c', '#9d8f78'];
const LICHEN = tone('#8d897c'), RUSTY = tone('#c49a55'), SOIL = tone('#8a7354');
// walls of large blocks: from, to, height along the way (0..1), thickness
const BLOCKS = [
  [-3.9, -8.4, -3.9, -.3, t => lerp(.5, 1.32, sstep(.05, .75, t)) - .5 * sstep(.16, .06, abs(t - .42)), .58],      // hall
  [3.9, -7.6, 3.9, -.3, t => lerp(.42, .95, sstep(.2, .9, t)), .58],
  [-3.6, -.5, -1.0, -.5, () => 1.3, .58], [1.0, -.5, 3.6, -.5, t => lerp(1.3, .86, t), .58],
  [-5.9, 4.95, -5.9, 8.2, t => lerp(.5, .9, t), .54], [5.9, -.2, 5.9, 2.9, t => lerp(1.32, .84, t), .54], [5.9, 5.0, 5.9, 8.2, () => .9, .54],      // courtyard
  [-5.6, 8.5, -2.6, 8.5, t => lerp(.9, .5, t), .54], [-.4, 8.5, 5.6, 8.5, t => .5 + .42 * sstep(.35, .7, t), .54]
];
// walls of upright stones with small ones between them, the way the people of Carthage built: from, to, height
const UPRIGHTS = [[-11.7, -.3, -11.7, 3.5, .95], [-11.7, 5.5, -11.7, 8.6, 1.1], [-11.4, -.5, -6.2, -.5, .62], [-11.4, 8.5, -6.2, 8.5, .8], [-5.9, -.2, -5.9, .75, .8], [-5.9, 2.0, -5.9, 3.0, .7], [6.2, 8.5, 11.6, 8.5, .75], [11.9, .4, 11.9, 8.3, 1.05], [8.5, -.5, 11.6, -.5, .7]];

/* ================= stones ================= */
// a hewn block that has stood in the rain for a very long time: soft edges, a few corners gone, lichen on top. Its foot is at y
function block(b, x, y, z, w, h, d, o = {}) {
  const X = w / 2, Y = h / 2, Z = d / 2, e = min(X, Y, Z) * (o.soft ?? .26), base = tone(o.tint || pick(PALE)), wild = R() * 40, n = o.n || (LITE ? 3 : 4), T = n === 2 ? [0, .5, 1] : n === 3 ? [0, .14, .86, 1] : [0, .13, .5, .87, 1];
  const cuts = Array.from({ length: o.cuts ?? 3 }, () => { const s = [R() < .5 ? -1 : 1, R() < .72 ? 1 : -1, R() < .5 ? -1 : 1], n = s.map(k => k * (.35 + R() * .8)), L = hypot(...n), m = n.map(k => k / L); return [...m, m[0] * s[0] * X + m[1] * s[1] * Y + m[2] * s[2] * Z - (.04 + R() * R() * .2) * min(1.4, w)]; });
  b.use(o.pen || LIME, { tint: '#ffffff', vary: .1, keep: .55 }); const su = b.pen.su, sv = b.pen.sv; b.at(x, y + Y, z, o.ry || 0, o.rx || 0, o.rz || 0);
  const sides = [[[1, 0, 0], [0, 1, 0]], [[-1, 0, 0], [0, 1, 0]], [[0, 0, -1], [0, 1, 0]], [[0, 0, 1], [0, 1, 0]]]; if (!o.under) sides.push([[1, 0, 0], [0, 0, -1]]); if (o.foot) sides.push([[1, 0, 0], [0, 0, 1]]);
  for (const [U, V] of sides) {
    const N = [U[1] * V[2] - U[2] * V[1], U[2] * V[0] - U[0] * V[2], U[0] * V[1] - U[1] * V[0]], end = abs(N[0]) > .5 && !o.ends, m = end ? 2 : n, K = end ? [0, .5, 1] : T, half = [X, Y, Z], hu = abs(U[0]) * X + abs(U[1]) * Y + abs(U[2]) * Z, hv = abs(V[0]) * X + abs(V[1]) * Y + abs(V[2]) * Z;
    b.sheet(m, n, (u, v) => { const a = K[round(u * m)] * 2 - 1, c = T[round(v * n)] * 2 - 1; let p = [0, 1, 2].map(i => N[i] * half[i] + U[i] * a * hu + V[i] * c * hv); const q = p.map((k, i) => clamp(k, -half[i] + e, half[i] - e)), D = p.map((k, i) => k - q[i]), L = hypot(...D) || 1; p = q.map((k, i) => k + D[i] / L * e);
      for (const [i, j, k, g] of cuts) { const s = p[0] * i + p[1] * j + p[2] * k - g; if (s > 0) p = [p[0] - i * s, p[1] - j * s, p[2] - k * s]; }
      const g = noise2(p[0] * 2.3 + wild, p[1] * 2.7 + p[2] * 2.1), k = 1 + .035 * g; const l1 = sstep(.56, .72, cloud(p[0] * 2.1 + wild * 2, p[2] * 2.3 + p[1] * 2)), l2 = sstep(.7, .8, cloud(p[0] * 3.3 + wild, p[2] * 3.1 - p[1] * 2.6)), top = N[1] > .5 ? 1 : .45;
      const t = mix(mix(base, LICHEN, .6 * l1 * top), RUSTY, .55 * l2 * top), low = o.low && p[1] < -Y * .3 ? .3 : 0; return [p[0] * k, p[1], p[2] * k, .93 + .1 * g, low ? mix(t, SOIL, low) : t, (a * hu + wild) * su, (c * hv + wild) * sv]; }, {});
  }
  b.back();
}

export function buildRuins({ world }) {
  sow(1712); const y0 = H(CX, CZ), root = new THREE.Group(), near = tile(root, [CX, CZ], 19, 46), all = tile(root, [CX, CZ], 19, 172), land = (x, z) => H(...plan(x, z)) - y0;
  root.position.set(CX, y0, CZ); root.rotation.y = TURN; world.add(root);
  const wall = (x, z, o) => { const [X, Z] = plan(x, z); solid({ x: X, z: Z, ...o, ...(o.hw ? { turn: TURN + (o.turn || 0) } : {}), y: y0 + land(x, z) + o.up }); }, floorAt = (x, z, hw, hd, up) => { const [X, Z] = plan(x, z); deck({ x: X, z: Z, hw, hd, turn: TURN, y: y0 + up, sound: 'stone' }); };
  const b = new Batch(60000), b2 = new Batch(14000), t = new Batch(9000);
  // what one can climb and stand on: its height is the one that is drawn here, so these need no line in tops.js
  const stand = (x, z, o) => wall(x, z, { ...o, top: true });

  /* ---------- walls of blocks ---------- */
  const course = .42; for (const [x0, z0, x1, z1, high, thick] of BLOCKS) {
    const L = hypot(x1 - x0, z1 - z0), ux = (x1 - x0) / L, uz = (z1 - z0) / L, ry = atan2(-uz, ux), rows = 4, line = []; for (let k = 0; k < rows; k++) { const row = []; let s = k % 2 ? -.02 : 0; while (s < L - .1) { let w = (k % 2 && !s ? .5 : .78) + R() * .42; if (L - s - w < .45) w = L - s; row.push([s, w]); s += w; } line.push(row); }
    const has = (k, s, w) => { const m = clamp((s + w / 2) / L), h = high(m) + .16 * noise2(s * 1.3 + x0, z0 + 3); return (k + .55) * course < h; };
    line.forEach((row, k) => row.forEach(([s, w]) => { if (!has(k, s, w)) return; const m = s + w / 2, slip = k ? .035 : .015, X = x0 + ux * m - uz * jit(slip), Z = z0 + uz * m + ux * jit(slip), y = land(X, Z) + k * course - (k ? .0 : .1), h = course + (k ? -.012 : .09);
      const lid = line[k + 1] && has(k + 1, s, w) && line[k + 1].some(([a, c]) => a < s + .1 && a + c > s + w - .1 && has(k + 1, a, c)); block(b, X, y, Z, w - .022, h, thick - (k ? .03 : 0) + jit(.03), { ry: ry + jit(k ? .025 : .008), rz: jit(k ? .012 : .005), under: lid, tint: pick(R() < .24 ? WARM : PALE), low: !k }); crude(b, X, y, Z, w, h - .02, thick - .04, ry); }));
    // the walls are of uneven height: one solid for every stretch that is level. What is shorter than half a metre goes with its longer neighbour
    const runs = []; for (let s = .05; s < L; s += .1) { let up = 0; line.forEach((row, k) => { if (row.some(([a, w]) => s >= a && s < a + w && has(k, a, w))) up = k + 1; }); const e = runs[runs.length - 1]; if (e && e.up === up) e.b = s + .05; else runs.push({ a: s - .05, b: s + .05, up }); }
    for (let i; (i = runs.findIndex(q => q.b - q.a < .5)) >= 0 && runs.length > 1;) { const [a, e] = [runs[i - 1], runs[i + 1]], to = !e || a && a.b - a.a > e.b - e.a ? a : e; to.a = min(to.a, runs[i].a); to.b = max(to.b, runs[i].b); runs.splice(i, 1); const j = runs.indexOf(to); if (runs[j + 1] && runs[j + 1].up === to.up) { to.b = runs[j + 1].b; runs.splice(j + 1, 1); } if (runs[j - 1] && runs[j - 1].up === to.up) { to.a = runs[j - 1].a; runs.splice(j - 1, 1); } }
    runs.forEach(({ a, b: e, up }, i) => { const f = i ? a : a - .02, g = i < runs.length - 1 ? e : L + .02, m = (f + g) / 2; (up ? stand : wall)(x0 + ux * m, z0 + uz * m, { hw: (g - f) / 2, hd: thick / 2, turn: ry, up: max(up * course - .01, .4) }); });
  }
  /* ---------- upright stones and what lies between them ---------- */
  for (const [x0, z0, x1, z1, high] of UPRIGHTS) {
    const L = hypot(x1 - x0, z1 - z0), ux = (x1 - x0) / L, uz = (z1 - z0) / L, ry = atan2(-uz, ux), n = max(1, round(L / 1.75)), step = L / n, up = []; for (let i = 0; i <= n; i++) { const s = clamp(i * step, .2, L - .2), h = high * (.75 + R() * .7), X = x0 + ux * s, Z = z0 + uz * s, y = land(X, Z), lean = jit(.05); block(b, X, y - .12, Z, .44 + jit(.05), h + .12, .46, { ry: ry + jit(.08), rx: lean, rz: jit(.05), tint: pick(PALE), low: true, cuts: 4 }); crude(b, X, y - .1, Z, .42, h + .08, .44, ry); up.push([s, h]); }
    for (let i = 0; i < n; i++) { const a = up[i][0] + .24, e = up[i + 1][0] - .24, h = min(up[i][1], up[i + 1][1]) * (.45 + R() * .45); let full = 0; for (let y = -.04, k = 0; y < h - .08; k++) { const q = .15 + R() * .07; for (let s = a; s < e - .05;) { const w = min(e - s, .22 + R() * .26), m = s + w / 2; if (y < h - .2 || R() < .6) for (const f of [-1, 1]) { const X = x0 + ux * m - uz * f * .115, Z = z0 + uz * m + ux * f * .115; block(b, X, land(X, Z) + y, Z, w * 1.04, q * 1.06, .25, { n: 2, ry: ry + jit(.14), rx: jit(.08), rz: jit(.09), tint: pick(RUBBLE), soft: .42, cuts: 2 }); } s += w; } if (y < h - .2) full = y + q; y += q; }
      stand(x0 + ux * (a + e) / 2, z0 + uz * (a + e) / 2, { hw: (e - a) / 2, hd: .25, turn: ry, up: max(full + .04, .4) });
      crude(b, x0 + ux * (a + e) / 2, land(x0, z0), z0 + uz * (a + e) / 2, e - a, h - .06, .36, ry); }
    for (const [s, h] of up) stand(x0 + ux * s, z0 + uz * s, { hw: .24, hd: .25, turn: ry, up: h - .02 });
  }
  // stones that have fallen from the walls, and those that somebody has already sorted out to take them home
  for (const [x, z, s, up] of [[-4.75, -5.6, 1, .3], [-5.0, -4.5, .8, .1], [4.9, -5.3, 1, .34], [5.2, -6.6, .8, .2], [-8.3, 2.0, .9, .3], [-9.4, 6.6, 1, .3], [-7.4, 7.2, .7, .2], [1.6, 10.0, .9, .3], [4.6, 9.7, .75, .1], [-6.9, -1.9, .85, .3], [12.9, 3.2, .8, .2], [-13.2, 1.4, .9, .3], [-13.0, 7.4, .7, .2], [7.6, 6.9, .7, .2], [5.1, 7.92, .95, .3]]) {
    const y = land(x, z), w = .74 * s, h = .4 * s, d = .5 * s, ry = R() * 6, rx = jit(.35), rz = jit(.2); block(b, x, y - .12, z, w, h, d, { ry, rx, rz, tint: pick(PALE), foot: true, ends: true, low: true, cuts: 4 }); crude(b, x, y - .12, z, w, h, d, ry); (s < .85 ? wall : stand)(x, z, { r: w * .5, up: s < .85 ? .42 : .36 }); }

  // the corner stone with the gull's nest on it
  { const [x, z] = NEST, y = land(x, z); block(b, x, y - .12, z, .64, NESTUP + .12, .62, { ry: .1, tint: '#dccdae', ends: true, low: true, cuts: 2, soft: .2 }); crude(b, x, y - .1, z, .6, NESTUP + .06, .6, .1); wall(x, z, { hw: .34, hd: .34, up: NESTUP + .1 }); b.part = FINE; b.at(x, y + NESTUP - .015, z).use(STRAW, { tint: '#6b5334', l: .8 }).lathe([[.25, -.02], [.27, .04], [.22, .07], [.15, .05], [.07, .03], [0, .028]], 14, { wob: .06, round: true });
    for (let i = 0; i < 62; i++) { const a = R() * TAU, r = .17 + R() * .12, l = .07 + R() * .09, h = .03 + .05 * sin((r - .13) / .17 * PI) + R() * .02, q = s => { const e = a + s * l / r; return [cos(e) * (r + s * jit(.04)), h + s * jit(.02), sin(e) * (r + s * jit(.04))]; }; b.use(BARK, { tint: pick(['#a88f6e', '#8b7150', '#c4ab86', '#6f5940', '#d8c48e']), rough: .9, vary: .2 }).tube([q(-1), q(0), q(1)], k => (.004 + (i % 3) * .001) * (1 - .5 * k), { k: 3 }); } b.back(); b.part = CORE; }

  const soil = (x0, z0, x1, z1, y) => b.use({ ...PLAIN, skin: 'stone', rough: 1, su: .9, sv: .9 }).sheet(ceil((x1 - x0) / .7), ceil((z1 - z0) / .7), (u, v) => { const x = lerp(x0, x1, u), z = lerp(z0, z1, v), e = min(x - x0, x1 - x, z - z0, z1 - z); return [x, y - .09 * sstep(.35, 0, e) + .015 * noise2(x * 2, z * 2), z, 1, mix(tone('#a68d69'), tone('#c4ab80'), cloud(x * .9, z * .9))]; }, { tu: x1 - x0, tv: z1 - z0, flip: true });
  /* ---------- the hall: red pavement with white stones, in it the round of the mosaic ---------- */
  const small = LITE ? 512 : 1024, cvN = document.createElement('canvas'), cv = document.createElement('canvas'), g = cv.getContext('2d'); cvN.width = cvN.height = NET; cv.width = cv.height = small; { const i = cvN.getContext('2d'); i.putImageData(layNet(i.createImageData(NET, NET)), 0, 0); }
  const picture = (c, wrap) => { const x = new THREE.CanvasTexture(c); x.colorSpace = THREE.SRGBColorSpace; x.anisotropy = 8; if (wrap) x.wrapS = x.wrapT = THREE.RepeatWrapping; return x; }, GAPS = [[-.34, .5, .17], [.52, -.22, .2], [-.1, -.6, .13], [.2, .74, .1], [-.7, -.1, .09]];
  const bare = (x, y) => { let m = 0; for (const [a, c, r] of GAPS) m = max(m, sstep(r * 1.15, r * .8, hypot(x - a, y - c) + .035 * noise2(x * 14, y * 14))); return m; };
  const lay = whole => { const i = g.createImageData(small, small), d = i.data; for (let k = 0; k < d.length; k += 4) { d[k] = 176; d[k + 1] = 128; d[k + 2] = 102; d[k + 3] = 255; } layStones(i, small / 2, small / 2, small / 2 - 1.5, whole ? {} : { bare }); g.putImageData(i, 0, 0); mosaicT.needsUpdate = true; };
  const mosaicT = picture(cv), floorM = skinned('', { map: picture(cvN, true) }), roundM = skinned('', { map: mosaicT }), pave = new Batch(1800), disc = new Batch(700), sand = new Batch(1500);
  soil(-3.8, -8.7, 3.8, -.6, .034);
  // the floor has sunk a little in places, along the walls and at the open side the earth has come back over it
  const sag = (x, z) => .012 * noise2(x * .7, z * .7), worn = (x, z) => { const e = min(3.62 - abs(x), -.78 - z, z + 8.75); return sstep(.0, .5, e + .42 * noise2(x * .9 + 5, z * .9)) * sstep(.42, .62, cloud(x * .55 + 3.3, z * .5 + 1.2) + .32 * sstep(3.6, 2.2, hypot(x, z - ROUND[1]))); };
  const into = (q, f) => { q.pic = q.pic || new Float32Array(q.size * 2); const n = q.n; f(); return n; }, floorPen = { skin: 'plain', tint: '#ffffff', rough: .82, su: 1, sv: 1, vary: 0 };
  { const nu = 72, nv = 9, first = into(pave, () => pave.use(floorPen).sheet(nu, nv, (u, v) => { const a = u * TAU, c = cos(a), s = sin(a), far = min(3.66 / max(abs(c), 1e-6), (s > 0 ? 3.86 : 4.15) / max(abs(s), 1e-6)), r = lerp(ROUND[2] - .03, far, v), x = c * r, z = ROUND[1] + s * r, k = worn(x, z); return [x, .052 + sag(x, z) - .075 * (1 - k), z, .9 + .12 * cloud(x * 1.7, z * 1.7), mix(tone('#c4b39c'), tone('#f6efe6'), .2 + .8 * cloud(x * .8 + 7, z * .8))]; })); for (let i = first; i < pave.n; i++) { pave.pic[i * 2] = pave.p[i * 3] / .56; pave.pic[i * 2 + 1] = pave.p[i * 3 + 2] / .56; } }
  { const first = into(disc, () => disc.use(floorPen).sheet(56, 8, (u, v) => { const a = u * TAU, r = v * ROUND[2], x = cos(a) * r, z = ROUND[1] + sin(a) * r; return [x, .056 + sag(x, z), z, .96 + .08 * cloud(x * 1.3, z * 1.3)]; })); for (let i = first; i < disc.n; i++) { disc.pic[i * 2] = .5 + (disc.p[i * 3] - ROUND[0]) / ROUND[2] / 2; disc.pic[i * 2 + 1] = .5 + (disc.p[i * 3 + 2] - ROUND[1]) / ROUND[2] / 2; } }
  // the picture stands upright for somebody who looks out to the sea
  for (let i = 0; i < disc.n; i++) disc.pic[i * 2 + 1] = 1 - disc.pic[i * 2 + 1];
  // the sand on it. Its picture carries in the transparency how long the sand stays: the less there is of it, the higher the threshold
  const NS = 256, RS = 2.42, cvS = document.createElement('canvas'), gS = cvS.getContext('2d'), imS = gS.createImageData(NS, NS), stays = new Float32Array(NS * NS); cvS.width = cvS.height = NS; { const d = imS.data, q = seeded(5); for (let y = 0; y < NS; y++) for (let x = 0; x < NS; x++) { const u = (x + .5) / NS * 2 - 1, v = (y + .5) / NS * 2 - 1, r = hypot(u, v), k = y * NS + x, n = .5 + .5 * (.62 * noise2(u * 2.1 + 4, v * 2.1) + .3 * noise2(u * 6, v * 6 + 3) + .16 * noise2(u * 19, v * 19)), g0 = q(), grain = .9 + .14 * g0 + .06 * noise2(u * 5 + v * 9, v * 26 - u * 7);
    stays[k] = clamp(.44 + .30 * (u * .55 + v * .83) + .5 * (n - .5) + .16 * sstep(.75, 1.05, r) + .07 * (g0 - .5)) * sstep(1.0, .8, r + .06 * noise2(u * 7, v * 7 + 9)); d[k * 4] = 222 * grain; d[k * 4 + 1] = 196 * grain; d[k * 4 + 2] = 152 * grain; } }
  const sandT = picture(cvS), sandM = skinned('', { map: sandT, transparent: true, depthWrite: false }), stay = (x, z) => stays[clamp(floor((z / RS + 1) * NS / 2), 0, NS - 1) * NS + clamp(floor((x / RS + 1) * NS / 2), 0, NS - 1)]; let swept = -1;
  // k: how much of it has run off, 0 to 1
  const sweep = k => { if (abs(k - swept) < .012 && k > 0 && k < 1 || k === swept) return; swept = k; const w = lerp(.42, .80, k), d = imS.data; for (let i = 0; i < stays.length; i++) d[i * 4 + 3] = 255 * sstep(w, w + .17, stays[i]); gS.putImageData(imS, 0, 0); sandT.needsUpdate = true; };
  { const first = into(sand, () => sand.use({ ...floorPen, rough: 1, su: 2.4, sv: 2.4, vary: .1 }).sheet(30, 30, (u, v) => { const x = (u * 2 - 1) * RS, z = (v * 2 - 1) * RS; return [x, .064 + sag(x, z + ROUND[1]) + .05 * sstep(.42, .8, stay(x, z)), z + ROUND[1], 1.04]; }, { flip: true, tu: 5, tv: 5 })); for (let i = first; i < sand.n; i++) { sand.pic[i * 2] = .5 + sand.p[i * 3] / RS / 2; sand.pic[i * 2 + 1] = .5 - (sand.p[i * 3 + 2] - ROUND[1]) / RS / 2; } }
  floorAt(0, -4.65, 3.6, 3.9, .05);
  // sand that has blown into the corners of the hall: thin, flat, with the ripples of the wind and an edge that frays out between the little stones
  for (const [x, z, rx, rz, h, wind] of [[-3.1, -1.5, 1.15, 1.0, .13, .5], [3.0, -1.6, 1.25, .9, .11, 2.4], [3.3, -6.9, .6, 1.4, .08, 1.5], [-3.35, -4.6, .6, 1.3, .07, 1.7]]) { const wild = R() * 9, cw = cos(wind), sw = sin(wind); b.use({ ...PLAIN, skin: 'stone', rough: 1, vary: .06, keep: .7 }).sheet(LITE ? 30 : 44, LITE ? 8 : 12, (u, v) => { const a = u * TAU, q = 1 + .16 * sin(a * 2 + wild) + .1 * sin(a * 3 + wild * 2) + .3 * (noise2(cos(a) * 3.1 + wild, sin(a) * 3.1) + .5 * noise2(cos(a) * 9 + wild, sin(a) * 9)) * v, X = x + cos(a) * rx * v * q, Z = z + sin(a) * rz * v * q, along_ = X * cw + Z * sw + .16 * noise2(X * 2 + wild, Z * 2), crest = abs(((along_ * 6.5) % 1 + 1) % 1 - .35), n = cloud(X * 5, Z * 5);
      return [X, .035 + h * (1 - v) ** .85 * (.6 + .5 * cloud(X * 1.7 + wild, Z * 1.7)) + (.011 * (1 - min(1, crest * 2.6)) + .008 * n) * sstep(1, .75, v) * sstep(0, .12, v) - .035 * v ** 6, Z, .9 + .14 * (1 - min(1, crest * 2.6)), mix(mix(tone('#c9b088'), tone('#b89c70'), n), tone('#9c875f'), .7 * sstep(.6, 1, v)), X * .9, Z * .9]; }); 
    b.part = FINE; for (let i = 0; i < 26; i++) { const a = R() * TAU, q = .5 + .6 * R(), r = .012 + .022 * R() * R(); b.use({ ...LIME, tint: pick(PALE), vary: .2 }).rock(x + cos(a) * rx * q, .035 + h * max(0, 1 - q) * .5, z + sin(a) * rz * q, r * 1.3, r, r, { n: 1 }); } b.part = CORE; }

  /* ---------- paving: in front of the hall, in the courtyard, a threshold worn hollow ---------- */
  const flag = (x0, z0, x1, z1, y, d = .03) => { const e = .014 + R() * .02, t = pick(R() < .3 ? WARM : PALE), w = jit(.018); b.use(LIME, { tint: t, vary: .14, su: .6, sv: .6, keep: .55 }).face((p, q, o) => [p, y + o + w * (p - (x0 + x1) / 2), -q], [[x0 + e + jit(.02), -z1 + e + jit(.02)], [x1 - e + jit(.02), -z1 + e + jit(.02)], [x1 - e + jit(.02), -z0 - e + jit(.02)], [x0 + e + jit(.02), -z0 - e + jit(.02)]], d, { edge: .62, soft: .05 }); };
  const paving = (x0, z0, x1, z1, y, keep) => { for (let z = z0; z < z1 - .2;) { let d = .55 + R() * .4; if (z1 - z - d < .4) d = z1 - z; for (let x = x0 - R() * .4; x < x1 - .15;) { let w = .6 + R() * .7; if (x1 - x - w < .4) w = x1 - x; const X = x + w / 2, Z = z + d / 2; if (keep(X, Z) > R() * .5 + .2) flag(max(x, x0), z, x + w, z + d, y + jit(.014)); x += w; } z += d; } };
  soil(-6.9, -10.3, 6.9, -8.3, .035); paving(-6.2, -10.25, 6.2, -8.62, .075, (x, z) => .95 - .5 * sstep(3.4, 6.4, abs(x)) - .3 * sstep(-9, -8.4, z)); floorAt(0, -10.0, 6.5, 1.5, .1);
  soil(-5.75, -.35, 5.75, 8.35, .02); paving(-5.5, .1, 5.5, 8.1, .05, (x, z) => abs(x - 3.4) < 2.0 && abs(z - 6) < 1.0 ? 0 : 1.0 - .62 * sstep(1.4, 4.6, abs(x) + .3 * noise2(x, z)) - .4 * sstep(5.4, 8, z)); floorAt(0, 4, 5.6, 4.2, .06);
  block(b, 0, -.06, -.5, 2.05, .17, .72, { tint: '#e6dac0', ends: true, soft: .4, cuts: 1 }); b.use(LIME, { tint: '#7d6f59' }).lathe([[.0, -.02]], 3); for (const s of [-1, 1]) { b.at(s * .84, .112, -.36).use({ ...PLAIN, tint: '#5d5041' }).lathe([[.055, .006], [.03, -.0], [0, -.0]], 8).back(); }
  // the long step under the columns
  for (let x = -6.4; x < 6.3;) { let w = 1.1 + R() * .5; if (6.4 - x - w < .6) w = 6.4 - x; block(b, x + w / 2, -.12, -10.6, w - .015, .27 + jit(.008), .86, { tint: pick(PALE), ends: true, soft: .16, cuts: 2, low: true }); x += w; }

  /* ---------- columns ---------- */
  // one drum: sixteen flutes, most of them soft from the wind. o: broken = the upper end is broken off slantwise
  const FL = 16, drum = (q, r0, r1, h, o = {}) => { const n = FL * 3, wild = R() * 30, dir = R() * TAU, tilt = o.broken || 0, base = tone(o.tint || pick(['#e6d8ba', '#dccdae', '#e9ddc4'])), rad = (a, y) => { const f = .5 + .5 * cos(a * FL), deep = .035 * sstep(.25, .65, cloud(a * 1.1 + wild, y * 1.6 + wild)), bite = .10 * sstep(.62, .8, cloud(cos(a) * 1.9 + wild, sin(a) * 1.9 + y * 2.2)) * sstep(.16, .0, min(y, h - y)); return lerp(r0, r1, y / h) * (1 - deep * f - bite); }, topY = a => h - tilt * (.5 + .5 * cos(a - dir)) - (tilt ? .1 * cloud(a * 2 + wild, 3) : 0);
    q.use(LIME, { tint: '#ffffff', vary: .06, su: 1.3, sv: 1.1, keep: .68 }).sheet(n, 5, (u, v) => { const a = -u * TAU, k = [0, .05, .35, .7, .95, 1][round(v * 5)], y = k * topY(a), e = v === 0 || v === 1 ? .012 : 0, r = rad(a, y) - e, l = sstep(.55, .7, cloud(cos(a) * 1.3 + wild, y * 1.4 + sin(a) + wild)); return [cos(a) * r, y, sin(a) * r, 1 - .05 * (.5 + .5 * cos(a * FL)), mix(base, LICHEN, .5 * l)]; }, { tu: r0 * TAU * .8, tv: h * .8 });
    for (const [side, y] of o.lid ? [[1, 0], [-1, 0]] : [[1, 0]]) q.sheet(FL, 2, (u, v) => { const a = side * u * TAU, k = [1, .55, 0][round(v * 2)], Y = side > 0 ? topY(a) : 0; return [cos(a) * (rad(a, side > 0 ? Y : 0) - .012) * k, side > 0 ? lerp(h - tilt * .5, Y, k) + (tilt && k ? .03 * jit(1) : 0) : y, sin(a) * (rad(a, side > 0 ? Y : 0) - .012) * k, .98, k === 0 ? mix(base, SOIL, .35) : base]; }, { tu: 1, tv: 1, flip: true }); };
  const foot = (x, z) => { block(b, x, .13, z, .98, .17, .98, { tint: '#ddcfb0', ends: true, soft: .2, cuts: 2 }); b.at(x, .3, z).use(LIME, { tint: '#e2d5b8', keep: .55 }).lathe([[.455, 0, .8], [.478, .03], [.472, .085], [.41, .115, .85], [.4, .13]], 20, { wob: .02, round: true }).back(); };
  const cast = (x, z, r, h) => { b.part = SHADE; b.at(x, .1, z).use(LIME).lathe([[r, 0], [r * .92, h], [0, h]], 9).back(); b.part = CORE; };
  // the column that has kept its head
  { const x = 1.75, z = -10.6; foot(x, z); let y = .43; for (let i = 0; i < 5; i++) { const h = .72 + jit(.03), q = i / 5; b.at(x + jit(.012), y, z + jit(.012), R() * 6, jit(.004), jit(.004)); drum(b, lerp(.37, .31, q), lerp(.37, .31, q + .2), h - .008); b.back(); y += h; } cast(x, z, .37, 3.9); head(b, x, y - .01, z); wall(x, z, { r: .5, up: 4.6 }); }
  { const x = -1.75, z = -10.6; foot(x, z); let y = .43; for (let i = 0; i < 3; i++) { const h = [.74, .7, .72][i], q = i / 5; b.at(x + jit(.012), y, z + jit(.012), R() * 6, jit(.005), jit(.005)); drum(b, lerp(.37, .31, q), lerp(.37, .31, q + .2), h - .008, { broken: i === 2 ? .42 : 0 }); b.back(); y += h; } cast(x, z, .37, 2.05); wall(x, z, { r: .5, up: 2.4 }); }
  // of the outer ones only the foot and one drum are left; the western one lies in the grass the way it fell
  { const z = -10.6; foot(5.25, z); b.at(5.25, .43, z, 1); drum(b, .37, .355, .7, { broken: .12 }); b.back(); cast(5.25, z, .38, 1); wall(5.25, z, { r: .5, up: 1.09 }); stand(5.25, z, { r: .37, up: 1.07 }); foot(-5.25, z); cast(-5.25, z, .46, .3); stand(-5.25, z, { r: .46, up: .42 });
    let px = -6.7, pz = -11.3; const dir = -2.62; for (let i = 0; i < 5; i++) { const r = lerp(.37, .31, i / 5), h = .72, gap = [.05, .02, .1, .34, .2][i], a = dir + [0, .03, -.05, .22, -.3][i]; px += cos(dir) * (gap + h / 2); pz += -sin(dir) * -1 * (gap + h / 2) * .42; const y = land(px, pz) + r - .1; b.at(px - cos(a) * h / 2, y, pz + sin(a) * h / 2, a, 0, -PI / 2); drum(b, r, r - .012, h, { lid: true }); b.back(); crude(b, px, y - r, pz, h, r * 1.8, r * 1.6, a); stand(px, pz, { hw: h / 2, hd: r * .8, turn: a, up: r * 2 - .14 }); px += cos(dir) * h / 2; pz += -sin(dir) * -1 * h / 2 * .42; }
    }

  /* ---------- courtyard: the cistern ---------- */
  { const x = 3.4, z = 6.0, hw = .95, r = .5, edge = (a, k) => { const c = cos(a), s = sin(a), e = c > 0 ? 1 : -1; return [x + e * hw * sstep(0, .12, abs(c)) + c * r * k, z + s * r * k]; };
    const ring = Array.from({ length: 41 }, (_, i) => i / 40 * TAU); b.use({ ...PLAIN, skin: 'stone', su: 1.2, sv: 1.2 }).sheet(40, 5, (u, v) => { const [X, Z] = edge(ring[round(u * 40)], .93 + .02 * noise2(u * 20, v * 6)), y = lerp(.44, -.05, v); return [X, y, Z, .8 - .6 * v, mix(tone('#a8946f'), tone('#3f4537'), sstep(.1, .6, v + .15 * noise2(u * 9, v * 3)))]; }, { tu: 6, tv: 2, flip: true });
    // black water: it shows the sky and nothing else. It stands as high as the yard, the ground has no hole here
    b.use({ ...PLAIN, tint: '#1d3431', rough: .05 }).sheet(1, 1, (u, v) => [x + (u * 2 - 1) * (hw + r), .07, z + (1 - v * 2) * r * 1.05]);
    for (let i = 0; i < 9; i++) { const X = x + .1 + R() * 1.15, Z = z + jit(.36), a = R() * 6, l = .045 + R() * .03; b.use({ ...PLAIN, rough: .8, tint: pick(['#8a7a3c', '#6d6a34', '#a5803e']) }).sheet(2, 1, (u, v) => { const p = (u - .5) * 2 * l, q = (v - .5) * l * .9 * sin(.4 + u * 2.3); return [X + cos(a) * p - sin(a) * q, .074 + .006 * abs(v - .5), Z + sin(a) * p + cos(a) * q]; }, { flip: true }); }
    // the rim of eight stones, a slab that covers one end
    const N = 12; for (let i = 0; i < N; i++) { const a = (i + .5) / N * TAU, [X, Z] = edge(a, 1.36), [X1, Z1] = edge(a - PI / N, 1.36), [X2, Z2] = edge(a + PI / N, 1.36), w = hypot(X2 - X1, Z2 - Z1); if (w > .1) block(b, X, -.05, Z, w + .03, .52 + jit(.02), .37, { ry: atan2(-(Z2 - Z1), X2 - X1), tint: pick(PALE), low: true, ends: true, soft: .34 }); }
    block(b, x - .92, .46, z + .03, .86, .17, 1.5, { ry: .07, rz: .012, tint: '#cdb88f', ends: true, soft: .22, foot: true, cuts: 1 }); crude(b, x, 0, z, 2.6, .4, 1.4); stand(x - .92, z + .03, { hw: .42, hd: .74, turn: .07, up: .62 }); for (const s of [-1, 1]) stand(x + .4, z + s * .68, { hw: 1.0, hd: .19, up: .46 }); stand(x + 1.62, z, { hw: .19, hd: .5, up: .46 }); wall(x + .4, z, { hw: 1.02, hd: .3, up: 1.7, thin: true });
    b.part = FINE; rope(b, [[x + 1.62, .5, z - .5], [x + 1.68, .24, z - .74], [x + 1.6, .07, z - .9], [x + 1.3, .065, z - 1.05], [x + 1.05, .065, z - .98], [x + .96, .065, z - 1.18]], .013, { k: 5 }); b.part = CORE; }

  /* ---------- the oil press ---------- */
  { const x = 9.5, z = 5.9, first = b.n; b.at(x, land(x, z), z, .5).use(LIME, { tint: '#d9caa9', keep: .55 }).lathe([[.86, -.1, .7], [.9, .05, .9], [.89, .3], [.86, .36], [.77, .375], [.755, .372, .8], [.735, .325, .5], [.665, .325, .55], [.645, .372, .85], [.63, .38], [.3, .372], [0, .375]], 30, { wob: .012 });
    for (let i = first; i < b.n; i++) { const X = b.p[i * 3], Z = b.p[i * 3 + 2]; if (hypot(X - x, Z - z) < .77) { b.uv[i * 2] = X * .7; b.uv[i * 2 + 1] = Z * .7; } }      // the bed is one flat stone
    // the channel runs out over a lip
    b.box(.0, .02, .98, .42, .335, .34, { e: .05, j: .01 }); b.use(LIME, { tint: '#8e7f66', keep: .5 }).sheet(4, 4, (u, v) => [(u - .5) * .13, .378 - .045 * sin(u * PI) - .02 * v, .7 + v * .47, .75 - .2 * sin(u * PI)], { flip: true }); b.back(); crude(b, x, 0, z, 1.6, .36, 1.6, .5); stand(x, z, { r: .9, up: .37 });
    // a jar let into the ground catches the oil
    { const X = x + sin(.5) * 1.42, Z = z + cos(.5) * 1.42, y = land(X, Z); b.at(X, y, Z).use(CLAY, { tint: '#b5805a' }).lathe([[.33, -.05, .7], [.34, .06], [.36, .1], [.33, .125], [.28, .11], [.27, -.1, .4], [0, -.12, .25]], 18, { round: true, wob: .02 }).back(); }
    // the stone that pulled the beam down: a groove on top, a slot at each side
    block(b, 7.55, land(7.55, 7.5) - .1, 7.4, 1.0, .82, .66, { ry: .25, tint: '#d2c29f', low: true, ends: true, soft: .2 }); b.at(7.55, land(7.55, 7.5), 7.4, .25).use({ ...PLAIN, tint: '#6a5b47' }); b.sheet(1, 3, (u, v) => [(v - .5) * .94, .726 - .05 * sin(v * PI) + .008, (u - .5) * .1, .8], {}); b.back(); crude(b, 7.55, 0, 7.4, .95, .7, .6, .25); stand(7.55, 7.4, { hw: .5, hd: .33, turn: .25, up: .72 }); }
  // the slab on which the children play: three in a row
  { const [x, z] = [10.35, 1.7], y = land(x, z); block(b, x, y - .1, z, .98, .42, .92, { ry: .3, tint: '#dfd1b2', ends: true, soft: .22, cuts: 2, low: true }); b.at(x, y + .323, z, .3).use({ ...PLAIN, tint: '#5d503c', vary: .3 }); const cut = (a, c) => { const dx = c[0] - a[0], dz = c[1] - a[1], l = hypot(dx, dz), nx = -dz / l * .0065, nz = dx / l * .0065; b.sheet(1, 1, (u, v) => [lerp(a[0], c[0], v) + nx * (u * 2 - 1), .0028, lerp(a[1], c[1], v) + nz * (u * 2 - 1)], {}); }; const q = .29; for (const [a, c] of [[[-q, -q], [q, -q]], [[q, -q], [q, q]], [[q, q], [-q, q]], [[-q, q], [-q, -q]], [[-q, -q], [q, q]], [[q, -q], [-q, q]], [[0, -q], [0, q]], [[-q, 0], [q, 0]]]) cut(a, c); b.back(); crude(b, x, 0, z, .94, .32, .88, .3); stand(x, z, { hw: .48, hd: .45, turn: .3, up: .36 }); }

  /* ---------- amphorae: the island's own, with a waist like a wasp ---------- */
  const BODY = [[.02, 0], [.075, .03], [.115, .12], [.145, .24], [.15, .34], [.128, .44], [.118, .52], [.128, .6], [.152, .7], [.15, .8], [.12, .88], [.085, .93], [.082, .955], [.1, .985], [.098, 1.0]];
  const amphora = (x, y, z, h, o = {}) => { const w = R() * 20, top = a => o.broken ? o.broken + .10 * noise2(cos(a) * 2 + w, sin(a) * 2) + .06 * noise2(a * 5, w) : 1, at = y => { let i = 0; while (i < BODY.length - 2 && BODY[i + 1][1] < y) i++; const [r0, a] = BODY[i], [r1, c] = BODY[i + 1]; return lerp(r0, r1, clamp((y - a) / (c - a))); }; b.at(x, y, z, o.ry || 0, o.rx || 0, o.rz || 0, h).use(CLAY, { tint: '#ffffff', vary: .08, rough: .9 });
    const base = tone(o.tint || pick(['#c98f66', '#c08359', '#d3a27a'])), n = 20, m = 24; b.sheet(n, m, (u, v) => { const a = -u * TAU, y = v * top(a), ribs = 1 + .022 * sin(y * 95) * (sstep(.14, .2, y) * sstep(.42, .36, y) + sstep(.6, .66, y) * sstep(.86, .8, y)), r = at(y) * ribs; return [cos(a) * r, y, sin(a) * r, 1, mix(mix(base, tone('#e2d3b6'), .6 * sstep(.5, .75, cloud(u * 7 + w, y * 5))), SOIL, .6 * sstep(.25, .0, y - (o.earth || 0)))]; }, { back: o.broken ? .012 : 0, tu: 2, tv: 2 });
    if (!o.broken) { b.lathe([[.098, 1], [.072, .99, .7], [.07, .9, .3], [0, .88, .15]], 14, { l: .7 }); } for (const s of [-1, 1]) if (!o.broken || o.broken > .84) b.tube([[s * .135, .82, 0], [s * .2, .84, 0], [s * .205, .78, 0], [s * .152, .7, 0]], .017, { k: 6 }); b.back(); };
  { const y = land(11.2, 6.9); amphora(11.35, y - .42, 7.7, 1.02, { rx: .12, rz: -.2, earth: .5 }); amphora(11.3, y - .52, 7.15, 1.02, { rx: -.1, rz: -.26, broken: .72, earth: .6 }); amphora(10.85, y - .46, 7.75, 1.0, { rx: .3, rz: .05, broken: .9, earth: .5 }); wall(11.2, 7.55, { r: .42, up: .6 }); for (const [x, z, r] of [[11.35, 7.7, .17], [11.3, 7.15, .17], [10.85, 7.75, .17]]) footed(b, x, land(x, z), z, r); }
  { const x = -7.6, z = 6.4, y = land(x, z); amphora(x, y + .1, z, 1.02, { ry: .7, rz: -PI / 2 + .06, broken: .8, earth: -1 }); wall(x + .38, z - .3, { r: .3, up: .42 }); amphora(-10.6, land(-10.6, .7) - .5, .7, 1.05, { rx: -.22, rz: .1, broken: .8, earth: .55 }); wall(-10.6, .7, { r: .24, up: .42 }); }
  // shards
  b.part = FINE; for (let i = 0; i < 46; i++) { const [cx, cz, s] = [[10.9, 6.6, 1.1], [-7.2, 6.0, .9], [-10.2, 1.2, .8], [8.2, -1.6, 1], [-1.8, 12.4, 1.2]][i % 5], x = cx + jit(s), z = cz + jit(s), y = land(x, z), r = .035 + R() * .06, k = R() * 6, bow = .3; b.at(x, y + .012, z, k, jit(.3), jit(.3)).use(CLAY, { tint: pick(['#c98f66', '#b9754c', '#d3a27a', '#a8623f']), vary: .2 }).sheet(2, 2, (u, v) => { const a = (u * 2 - 1), c = (v * 2 - 1) * (1 - .35 * abs(a)); return [a * r * 1.3, r * bow * (1 - a * a) + .004, c * r]; }, { back: .008, flip: true }).back(); } b.part = CORE;

  /* ---------- what the villagers have got ready: four good stones on a sledge ---------- */
  { const x = 10.9, z = -8.6, y = land(x, z), ry = .62; b.at(x, y, z, ry).use(DARK, { tint: '#7d6148' }); for (const s of [-.42, .42]) b.board([-1.0, .07, s], [.86, .07, s], .13, .12, { e: .02, j: .01 }).board([.84, .07, s], [1.16, .22, s], .13, .11, { e: .02 }); b.use(GREY); for (const u of [-.8, -.3, .2, .66]) b.board([u, .155, -.56], [u, .155, .56], .2, .05, { e: .01, j: .008 }); b.back();
    const c = cos(ry), s = sin(ry), on = (u, v) => [x + u * c + v * s, z - u * s + v * c]; for (const [u, v, w, h, up, r] of [[-.5, .02, .74, .4, .18, .06], [.34, -.02, .8, .42, .18, -.05], [-.14, .03, .78, .36, .6, .12]]) { const [X, Z] = on(u, v); block(b, X, y + up, Z, w, h, .56, { ry: ry + r, tint: pick(PALE), ends: true, cuts: 2, soft: .2 }); } crude(b, x, y, z, 1.7, .62, .9, ry); wall(x, z, { hw: 1.12, hd: .6, turn: ry, up: .62 }); stand(...on(-.07, 0), { hw: .81, hd: .28, turn: ry, up: .6 }); stand(...on(-.14, .03), { hw: .39, hd: .28, turn: ry + .12, up: .96 });
    const [px, pz] = on(1.12, .42), [qx, qz] = on(1.12, -.42), [mx, mz] = on(1.9, .1); rope(b, [[px, y + .2, pz], [(px + mx) / 2, y + .05, (pz + mz) / 2], [mx, y + .025, mz], [(qx + mx) / 2 + .1, y + .03, (qz + mz) / 2], [qx, y + .2, qz]], .016, { k: 5 });
    b.part = FINE; const [ix, iz] = on(-.2, .82); b.use(IRON).tube([[ix - .7, y + .03, iz + .1], [ix, y + .06, iz + .16], [ix + .55, y + .5, iz - .12]], .016, { k: 5, cap: 1.1 }); b.part = CORE; }

  /* ---------- the tomb ---------- */
  buildTomb(b2, { land, wall, stand });

  /* ---------- the wild olive in the wall: its crown grows in flora.js, here are the roots that have lifted the stones ---------- */
  { const x = -5.9, z = 1.38, y = land(x, z), light = tone('#c9bba0'), dark = tone('#6f6250'); for (const [a, l, r] of [[.2, 1.15, .13], [1.35, .95, .1], [2.5, 1.2, .12], [3.6, 1.0, .11], [4.7, 1.25, .13], [5.6, .8, .09]]) { const c = cos(a), s = sin(a); limb(b, [[x + c * .1, y + .42, z + s * .1], [x + c * .34, y + .16, z + s * .34], [x + c * l * .7, y + .05, z + s * l * .7 + .06], [x + c * l, y - .08, z + s * l]], r * 1.2, r * .5, { k: 7, n: 9, light, dark, ridge: .2 }); }
    block(b, x - .1, y + .3, z - .62, .5, .4, .5, { ry: 1.4, rx: .28, rz: .2, tint: pick(PALE), ends: true, foot: true }); block(b, x + .12, y + .26, z + .66, .56, .4, .48, { ry: 1.7, rx: -.24, rz: -.12, tint: pick(WARM), ends: true, foot: true }); }

  /* ---------- plants from the joints ---------- */
  const DRYG = ['#c9b878', '#b7a563', '#a9a860', '#d6c88c', '#9aa35c'], THYME = ['#7e8f63', '#6d7f58', '#8b9a70', '#768a5e'], tuft = (x, z, r = .14, h = .34, y = land(x, z)) => bush(t, x, y - .02, z, r, h, 7, { tints: DRYG, skin: 'sprig', size: .95, long: 1.7, sway: .26 }), thyme = (x, z, r = .2, y = land(x, z)) => { bush(t, x, y - .03, z, r, r * .95, 13, { tints: THYME, skin: 'twig', size: .62, long: .95, sway: .08 }); for (let i = 0; i < 5; i++) { const a = R() * TAU, q = R() * r * .8; bunch(t, 'ball', [x + cos(a) * q, y + r * (.72 - q / r * .3), z + sin(a) * q], [cos(a) * .5, 1, sin(a) * .5], .085, pick(['#b58ac0', '#a678b4', '#c49fcb']), .9, .1); } };
  for (const [x0, z0, x1, z1, , w] of [...BLOCKS, ...UPRIGHTS.map(u => [...u.slice(0, 4), 0, .5])]) { const L = hypot(x1 - x0, z1 - z0), ux = (x1 - x0) / L, uz = (z1 - z0) / L; for (let s = .2 + R() * .5; s < L; s += .55 + R() * .9) { const f = R() < .5 ? -1 : 1, q = w / 2 + .06 + R() * .1, x = x0 + ux * s - uz * f * q, z = z0 + uz * s + ux * f * q; if (abs(x) < 3.6 && z > -8 && z < -.6 && R() < .5) continue; R() < .3 ? thyme(x, z, .15 + R() * .12) : tuft(x, z, .09 + R() * .1, .2 + R() * .26); } }
  for (let i = 0; i < 40; i++) { const x = jit(5.4), z = i & 1 ? .4 + R() * 7.6 : -10.2 + R() * 1.7; if (abs(x) < 1.1 && R() < .8 || hypot((x - 3.4) / 2, z - 6) < .95) continue; tuft(x, z, .05 + R() * .07, .12 + R() * .14, .04); }
  for (const [x, z, r] of [[-3.15, -7.9, .26], [3.3, -.95, .22], [-6.35, -10.9, .24], [6.6, -10.7, .28], [-4.55, -7.2, .3], [4.7, -2.2, .26], [2.0, 8.05, .24], [-1.0, 15.0, .2], [-3.4, 13.6, .26], [.9, 13.3, .24]]) thyme(x, z, r);
  // the mastic bush under which the goat sleeps: a hollow, open to the west
  { const [x, z] = [14.4, 5.4], GREEN = ['#5f7a45', '#6f8a4e', '#54703f', '#7c9456']; for (const [a, d, r, h] of [[-1.35, .8, .42, .75], [-.65, .95, .5, .95], [.05, 1.0, .55, 1.05], [.75, .95, .48, .9], [1.4, .82, .4, .7]]) { const X = x + cos(a) * d, Z = z + sin(a) * d; for (let k = 0; k < 2; k++) bush(t, X + jit(.1), land(X, Z) - .05, Z + jit(.1), r * (1 - .25 * k), h * (.6 + .4 * k), 15, { tints: GREEN, skin: 'twig', size: 1.15, long: 1.0, sway: .06 }); } for (let i = 0; i < 9; i++) { const a = R() * TAU; tuft(x + cos(a) * .55, z + sin(a) * .5, .06, .13); } }
  tuft(-1.72, -10.55, .1, .24, 2.35);      // grass on top of the broken column


  /* ---------- light and shade, then the meshes ---------- */
  shade([b, t], { cell: LITE ? .26 : .22, ground: land, soft: [t], low: .2, lift: .3 }); shade([b2], { cell: .2, ground: land, low: .05 }); shade([pave, disc, sand], { cell: .3, ground: () => -.02, low: .6 });
  piece(b, M.solid, all, { near: 44, far: 60 }); piece(b2, M.solid, all, { near: 40, far: 60 }); piece(t, M.thin, near, { shadow: false }); footing(b, near);
  const flat = (q, m) => { const o = piece(q, m, all, { shadow: false }); return o; }; flat(pave, floorM); flat(disc, roundM); const drift = flat(sand, sandM); drift.renderOrder = 1;
  // the state of the floor. k: 0 as it was found, 1 swept and whole
  let shown = -1; const set = whole => { if (shown === +whole) return; shown = +whole; lay(whole); sweep(whole ? 1 : 0); }; drift.name = 'sand';      // set() is called as soon as the state of the game is known
  return { root, sweep, set, near, all, finds: buildSmall(), touch: { mosaic: spotBox(0, -4.6, 3.6, .3, 3.6), tomb: spotBox(-1.5, 15.7, 1.6, 1.7, .5), cistern: spotBox(3.4, 6, 3, .6, 1.8), press: spotBox(9.5, 5.9, 1.9, .5, 1.9), columns: spotBox(1.75, -10.6, .9, 4.6, .9), olive: spotBox(-5.9, 1.38, .9, 2, .9), load: spotBox(10.9, -8.6, 1.7, 1.1, 1.4) } };
  // an invisible block to tap on, its middle is where a person looks
  function spotBox(x, z, w, h, d) { const o = new THREE.Group(); o.position.set(x, land(x, z), z); root.add(o); touch(o, 0, h / 2, 0, w, h, d); return o; }
}

/* ================= the head of the column ================= */
// Two volutes that grow out of a triangle, a slab on top: the way they were made in Tyre before the Greeks took a liking to it
function head(b, x, y, z) {
  b.at(x, y, z).use(LIME, { tint: '#e6d9bd', keep: .55, vary: .05 }).lathe([[.31, 0], [.345, .03], [.345, .07], [.3, .09, .8]], 20, { round: true });
  const spiral = (s, f) => Array.from({ length: 30 }, (_, i) => { const k = i / 29, a = PI * .5 - s * -1 * k * TAU * 1.55, r = .165 * (1 - .78 * k); return [s * .27 + cos(s > 0 ? PI - (a - PI) : a) * r * s * s, .27 + sin(a) * r, f]; });
  for (const s of [-1, 1]) { b.at(s * .27, .27, 0, 0, PI / 2, 0); b.use(LIME, { tint: '#ddcfb1', keep: .55 }).lathe([[0, -.225, .9], [.15, -.225, .85], [.172, -.2], [.16, -.08, .9], [.155, 0, .85], [.16, .08, .9], [.172, .2], [.15, .225, .85], [0, .225, .9]], 18, { wob: .015 }).back(); b.use(LIME, { tint: '#efe4cb', keep: .55 }); for (const f of [-.228, .228]) b.tube(spiral(s, f), q => .024 - .01 * q, { k: 5 }); }
  b.use(LIME, { tint: '#e2d5b8', keep: .55 }); for (const f of [-1, 1]) b.sheet(2, 3, (u, v) => { const w = lerp(.06, .2, v); return [(u - .5) * 2 * w * f, lerp(.08, .43, v), f * (.215 + .02 * sin(u * PI))]; });
  b.box(0, .06, 0, .5, .38, .36, { e: .03 }); b.back(); block(b, x, y + .43, z, 1.02, .15, .66, { tint: '#e4d7ba', ends: true, foot: true, soft: .22, cuts: 3 });
}

/* ================= the tomb in the rock ================= */
function buildTomb(b, { land, wall, stand }) {
  const x = -1.5, z = 15.9, F = .32, tones = ['#a99f8a', '#8f866f', '#c2b89f'], cutTone = tone('#cbbb99'), dark = tone('#5b5143'), W = 1.55, T = 2.2;
  for (const [X, y, Z, sx, sy, sz] of [[-8.6, .25, 18.6, 1.3, 1.0, 1.2], [5.9, -.18, 18.9, 1.4, 1.1, 1.3], [-5.9, .08, 14.5, .5, .36, .42], [2.9, .06, 14.15, .4, .28, .36], [-8.0, .1, 16.3, .7, .5, .6]]) { boulder(b, X, land(X, Z) * .8 + y, Z, sx, sy, sz, { n: LITE ? 6 : 9, cuts: 24, tones }); crude(b, X, land(X, Z) - (y < 0 ? .95 : .2), Z, sx * 1.3, sy * 1.1, sz * 1.3, .4); }
  // The rock itself: four beds of limestone one upon the other, each a step further back, the way it lies in the hills. Along its edge every bed has broken into blocks. An edge is a line of [across, inland],
  // from the cut outwards and back into the slope. Close to the door the blocks are not broken but cut: straight, with the strokes of the pick on them
  const FACE = tone('#bfb196'), PALE_ = tone('#d2c7af'), GREY_ = tone('#8f897b'), TOPS = tone('#aea795'), LICHEN = tone('#77746a'), RUST = tone('#b58f60'), EARTH = tone('#8a7354'), stonePen = { ...LIME, tint: '#ffffff', keep: .5, vary: .1, rough: .97 }, cutPen = { ...CUT, keep: .5, tint: '#ffffff', vary: .08 };
  const BEDS = [
    { y0: -.35, y1: .98, deep: 1.35, edge: [[W, 14.95], [3.3, 15.1], [4.6, 15.6], [5.3, 16.6], [5.5, 18], [5.6, 19.7]] },
    { y0: .98, y1: 2.03, deep: 1.35, edge: [[W, 15.2], [2.7, 15.55], [3.75, 16.25], [4.35, 17.3], [4.5, 19], [4.6, 21.5]] },
    { y0: 2.03, y1: 2.72, deep: 1.3, edge: [[W, 15.42], [2.3, 15.95], [3.1, 16.85], [3.4, 18.4], [3.5, 22.9]] },
    { y0: 2.72, y1: 3.2, deep: .5, edge: [[-.35, 16.35], [1.1, 16.4], [1.95, 17.15], [2.2, 19], [2.3, 23.4]] }];
  const along = (E, s) => { for (let i = 1; i < E.length; i++) { const dx = E[i][0] - E[i - 1][0], dz = E[i][1] - E[i - 1][1], L = hypot(dx, dz); if (s <= L || i === E.length - 1) return [E[i - 1][0] + dx * s / L, E[i - 1][1] + dz * s / L]; s -= L; } }, size = E => E.slice(1).reduce((n, p, i) => n + hypot(p[0] - E[i][0], p[1] - E[i][1]), 0);
  // one block of the edge, from s0 to s1: foot, face, a sharp edge that the weather has taken a little of, and its upper side as far as the next bed. sg: which side of the door
  const piece_ = (E, sg, s0, s1, y0, y1, deep, cut) => {
    const wide = s1 - s0, id = R() * 40, out = cut ? 0 : jit(.07), up = cut ? 0 : jit(.035), gap = .05 + .07 * R(), low = !cut && R() < .3, H_ = y1 - y0, lean = jit(.07), tip = jit(.06), hue = R(), d = min(.3, .05 / wide), U = cut ? [0, .5, 1] : LITE ? [0, d, .55, 1 - d, 1] : [0, d, .3, .54, .77, 1 - d, 1];
    const rows = cut ? [[-.02, 0], [.5, 0], [.985, 0], [1, .02], [1, .3], [1, 1]] : low ? [[-.12, .02], [.1, 0], [.36, .01], [.4, .05], [.64, .01], [.68, .06], [.69, .27], [.96, .30], [1, .35], [1, .62], [1, 1]] : [[-.12, .02], [.1, 0], [.36, .0], [.4, .045], [.44, .015], [.7, 0], [.95, .008], [1, .055], [1, .3], [1, .62], [1, 1]];
    b.use(cut ? cutPen : stonePen).sheet(U.length - 1, rows.length - 1, (u_, v) => {
      const i = round(u_ * (U.length - 1)), u = U[i], [k, in_] = rows[round(v * (rows.length - 1))], s = lerp(s0, s1, u), [q0, w0] = along(E, s), A = along(E, max(0, s - .35)), B = along(E, s + .35), L = hypot(B[0] - A[0], B[1] - A[1]) || 1, nx = (B[1] - A[1]) / L, nz = -(B[0] - A[0]) / L, roof = k === 1 && in_ > .05 || k === .69, e = cut || i && i < U.length - 1 ? 0 : 1, rim = !cut && (i === 1 || i === U.length - 2 || k === .95) ? 1 : 0;
      const n1 = noise2(s * 1.5 + id, k * 1.7), n2 = noise2(s * 6.3 + id, k * 7), pull = roof ? in_ * deep : in_ * 1.2 + gap * e - out - (u - .5) * lean - (k - .5) * tip - (cut ? .012 * n1 : .06 * n1 + .022 * n2 - rim * .03 * max(0, n2)), q = q0 - nx * pull, w = w0 - nz * pull, y = y0 + H_ * k + up * k + (roof ? .03 * n1 - (e && in_ < .5 ? gap * .5 : 0) + .02 * in_ : 0);
      const m = cloud(q * 1.3 + id, y * 2.2 + w), c = roof ? mix(mix(TOPS, LICHEN, sstep(.5, .72, cloud(q * 1.8, w * 1.8 + 6)) * .8), EARTH, sstep(.35, .75, in_ + .4 * m - .2) * .75) : mix(mix(mix(FACE, PALE_, hue * .7), GREY_, sstep(.42, .7, m) * .75), RUST, sstep(.6, .8, cloud(s * 1.1 + 5, y * .6 + id)) * .45);
      return [x + sg * q, y, w, (roof ? 1 : .8 + .2 * sstep(-.1, .25, k)) * (e ? .5 : 1) * (k === .4 || k === .64 && low ? .72 : 1), cut && !roof ? mix(c, cutTone, .75) : c, s * .8 + id, (roof ? y1 + in_ * deep : y) * .8]; }, { flip: sg > 0 }); };
  for (const [k, B] of BEDS.entries()) for (const sg of [1, -1]) { const E = sg < 0 && k === 3 ? B.edge.map(([q, w], i) => [i ? q + .5 : -q, w]) : sg < 0 ? B.edge.map(([q, w], i) => [i ? q + .2 * k : q, w + .06 * i]) : B.edge, L = size(E); let s = 0, n = 0; while (s < L - .3) { const cut = k < 3 && n === 0, w = min(L - s, cut ? [.75, .95, .5][k] : .8 + 1.35 * R()), e = L - s - w < .5 ? L : s + w; piece_(E, sg, s, e, B.y0, B.y1, B.deep, cut); s = e; n++; } }
  // the brow over the door, its underside, and the two sides of the recess
  { const E = [[-W, 15.42], [W, 15.42]]; for (const [s0, s1] of [[0, 1.12], [1.12, 2.24], [2.24, 3.1]]) piece_(E, 1, s0, s1, T, BEDS[2].y1, 1.3, true); }
  const flat_ = (p, q, r, s, o) => b.use(cutPen).sheet(3, 4, (u, v) => { const m = p.map((k, i) => lerp(lerp(k, q[i], u), lerp(s[i], r[i], u), v)), n = .02 * noise2(m[0] * 2 + m[2] * 2.3, m[1] * 2.1); return [m[0] + n, m[1], m[2], .82 + .18 * v, mix(cutTone, GREY_, .55 * sstep(.45, .7, cloud(m[2] * 1.6 + 3, m[1] * .9))), (m[0] + m[2]) * .8, m[1] * .8 + (o?.lie ? m[2] * .8 : 0)]; }, o);
  for (const sg of [-1, 1]) for (const [k, y0, y1] of [[0, -.35, .98], [1, .98, T]]) flat_([x + sg * W, y0, z + .14], [x + sg * W, y0, BEDS[k].edge[0][1]], [x + sg * W, y1, BEDS[k].edge[0][1]], [x + sg * W, y1, z + .14], { flip: sg > 0 });
  flat_([x - W, T, 15.42], [x + W, T, 15.42], [x + W, T, z + .14], [x - W, T, z + .14], { lie: true });
  // the top of all of it is a bare floor that runs into the slope, with earth in its hollows
  b.use(stonePen).sheet(LITE ? 8 : 12, LITE ? 8 : 12, (u, v) => { const w = lerp(16.75, 23.6, v), wide = lerp(1.2, 2.3, sstep(16.6, 18, w)), q = lerp(-wide - .45, wide - .12, u), n = noise2(q * .9, w * .8), step = floor((q * .5 + w * .32 + .5 * n) * 1.3), y = 3.2 + .05 * ((step % 2 + 2) % 2) - .02 + .03 * noise2(q * 3, w * 3); return [x + q, y, w, 1, mix(mix(TOPS, LICHEN, sstep(.5, .72, cloud(q * 1.8, w * 1.8 + 6)) * .8), EARTH, sstep(.42, .7, cloud(q * .9 + 3, w * .8)) * .9), q * .8, w * .8]; }, { flip: true });
  // where somebody wanted one more block: a row of holes for the wedges along the edge of the second bed
  b.use({ ...PLAIN, tint: '#3d352b', rough: 1 }); for (let i = 0; i < 6; i++) { const q = 1.78 + i * .17, w = 15.62 + i * .035; b.sheet(1, 1, (u, v) => [x + q + (u - .5) * .085, 2.045, w - (v - .5) * .05, .8]); }
  for (const [X, Z, w, h, d] of [[-3.6, 17.4, 3.9, 1.2, 4], [3.5, 17.4, 3.7, 1.2, 4], [-3.1, 18.6, 2.9, 2.2, 5.6], [2.9, 18.6, 2.6, 2.2, 5.6]]) crude(b, x + X, -.2, Z, w, h, d); crude(b, x, T + .1, 19.4, 6, .5, 7); crude(b, x - .2, 2.7, 20, 4, .45, 6.4);
  // the face that was cut smooth, with a frame around the low entrance. Strokes of the pick show where the light grazes it
  const dw = .43, d0 = F, d1 = 1.42, pen = { ...CUT, keep: .5, tint: '#ffffff', vary: .04 };
  const xs = [-W, -1.05, -.72, -dw - .16, -dw, 0, dw, dw + .16, .72, 1.05, W], ys = [-.25, d0 * .5, d0, .7, 1.05, d1, d1 + .17, 1.85, T], open = (i, j) => xs[i] >= -dw - .01 && xs[i + 1] <= dw + .01 && ys[j] >= d0 - .01 && ys[j + 1] <= d1 + .01;
  const at = (X, Y) => { const rough = .05 * noise2(X * 2.3, Y * 2.1), frame = abs(X) < dw + .17 && Y < d1 + .18 && Y > d0 - .01 ? -.06 : 0; return [x + X, Y, z + rough + frame]; };
  b.use(pen); for (let j = 0; j < ys.length - 1; j++) for (let i = 0; i < xs.length - 1; i++) { if (open(i, j)) continue; b.sheet(2, 2, (u, v) => { const X = lerp(xs[i + 1], xs[i], u), Y = lerp(ys[j], ys[j + 1], v), p = at(X, Y), s = sstep(.5, .72, cloud(X * 1.3 + 4, Y * .5)); return [...p, 1, mix(mix(cutTone, tone('#8f8878'), .6 * s), dark, .5 * sstep(.35, -.1, Y)), X * .8, Y * .8]; }); }
  // the sides of the entrance and the chamber behind it, seen from within
  const back = 17.95, hw = 1.25, top = 1.62, room = (p, q, r, s) => b.sheet(4, 4, (u, v) => { const m = p.map((k, i) => lerp(lerp(k, q[i], u), lerp(s[i], r[i], u), v)); return [m[0] + .03 * noise2(m[1] * 3, m[2] * 3), m[1] + .03 * noise2(m[0] * 3, m[2] * 3), m[2], 1, cutTone]; }, { tu: 2, tv: 2 }), in0 = z + .46;
  for (const s of [-1, 1]) room(...[[x + s * dw, d0, z - .05], [x + s * dw, d0, in0], [x + s * dw, d1, in0], [x + s * dw, d1, z - .05]][s > 0 ? 'slice' : 'reverse']()); room([x - dw, d1, z - .05], [x + dw, d1, z - .05], [x + dw, d1, in0], [x - dw, d1, in0]); room([x - dw, d0, in0], [x + dw, d0, in0], [x + dw, d0, z - .1], [x - dw, d0, z - .1]);
  room([x + hw, F, back], [x - hw, F, back], [x - hw, top, back], [x + hw, top, back]); room([x + hw, F, in0], [x + hw, F, back], [x + hw, top, back], [x + hw, top, in0]); room([x - hw, F, back], [x - hw, F, in0], [x - hw, top, in0], [x - hw, top, back]); room([x + hw, top, in0], [x + hw, top, back], [x - hw, top, back], [x - hw, top, in0]); room([x - hw, F, in0], [x - hw, F, back], [x + hw, F, back], [x + hw, F, in0]);
  // a stone chest with its lid pushed aside, two jars and a lamp that nobody lights any more
  b.box(x + .1, F, back - .5, 1.7, .5, .62, { e: .02 }); b.at(x + .16, F + .5, back - .56, .16).box(0, 0, 0, 1.76, .12, .66, { e: .03 }).back(); b.use(CLAY, { tint: '#c08a62' }); for (const [X, Z, h] of [[-.86, 16.75, .42], [-.62, 16.95, .3]]) b.at(x + X, F, Z).lathe([[h * .2, 0], [h * .36, h * .3], [h * .38, h * .55], [h * .2, h * .82], [h * .16, h * .9], [h * .24, h]], 10, { round: true }).back();
  // the slab that once closed it leans beside the entrance, cracked through. Low walls lead up to it
  b.use(pen); block(b, x + .98, -.08, z - .3, .9, 1.18, .15, { rx: -.17, rz: -.07, tint: '#d6c7a6', pen: CUT, ends: true, soft: .3, cuts: 2, low: true }); block(b, x + .9, -.1, z - .8, .7, .34, .15, { rx: -1.2, ry: .3, tint: '#d6c7a6', pen: CUT, ends: true, soft: .3, foot: true });
  b.use(pen); block(b, x, -.06, z - .32, 1.15, .24, .5, { tint: '#d9caa8', ends: true, soft: .3, low: true });
  for (const s of [-1, 1]) for (let i = 0; i < 3; i++) if (s < 0 || i !== 1) block(b, x + s * 1.75, land(x, 13.4) - .1, 12.6 + i * .86, .4, .42 + (i === 2 ? .24 : 0), .8, { tint: pick(PALE), low: true, ends: true });
  // one can climb over all of it, from step to step
  const step = (q, w, hw, hd, y, turn = 0) => { const X = x + q; stand(X, w, { hw, hd, turn, up: y - land(X, w) }); };
  step(-.2, 20, 2.2, 3.3, 3.2); step(0, 15.95, 1.7, .5, 2.72); for (const s of [-1, 1]) { step(s * 2.72, 19.5, .62, 3.0, 2.72); step(s * 2.1, 16.45, .5, .5, 2.72, s * -.7); step(s * 2.2, 15.72, .62, .3, 2.03, s * -.2); step(s * 3.35, 16.5, .62, .4, 2.03, s * -.8); step(s * 3.95, 18.7, .5, 1.7, 2.03); step(s * 2.5, 15.28, .92, .22, .98, s * -.1); step(s * 4.05, 15.75, .72, .3, .98, s * -.42); step(s * 4.95, 17.5, .5, 1.25, .98); }
  wall(-8.0, 16.3, { r: .7, up: .6 }); wall(x + 1.0, z - .3, { hw: .5, hd: .3, up: 1.1 }); for (const s of [-1, 1]) for (let i = 0; i < 3; i++) if (s < 0 || i !== 1) stand(x + s * 1.75, 12.6 + i * .86, { hw: .21, hd: .42, up: i === 2 ? .55 : .34 }); wall(5.9, 18.9, { r: 1.4, up: 1.4 }); wall(-8.6, 18.6, { r: 1.3, up: 1.2 });
}

/* ================= what the quest finds ================= */
// a handful of little stones in all colours of the floor. at(i): where the i-th lies, [x, y, z, colour]
function handful(b, n, at) { for (let i = 0; i < n; i++) { const [x, y, z, tint] = at(i), s = tint ? .019 : .013 + R() * .004; b.at(x, y + s * .6, z, R() * 6, jit(.5), jit(.5)).use({ ...PLAIN, tint: tint || pick(['#efe3c8', '#3a3f48', '#b4492f', '#d3963a', '#5688a0', '#e9dcc0', '#7b8a4c', '#b4492f']), rough: .55 }).box(0, -s, 0, s * 2, s * 2, s * 2, { e: s * .22 }).back(); } }
function buildSmall() {
  // stones: what one takes; left: what one leaves there instead
  const make = (p, r, stones, left) => { const o = new THREE.Group(), out = { root: o }; for (const [k, f] of [['stones', stones], ['left', left]]) { if (!f) continue; const g = tile(o, p, r, 26), b = new Batch(3200), h = new THREE.Group(); f(b); g.add(h); piece(b, M.solid, h, { shadow: false }); out[k] = h; } touch(o, 0, .12, 0, .8, .4, .8); return out; };
  const snail = (b, x, y, z, s, a) => { b.at(x, y, z, a, .5, .3, s).use({ ...PLAIN, tint: '#efe6d3', rough: .5 }).lathe([[0, .0], [.5, .06], [.62, .22], [.5, .4], [.34, .46], [.3, .6], [.16, .72], [0, .82]], 9, { round: true }).back(); };
  return {
    nest: make(AT.tess[0], .8, b => handful(b, 24, i => { const a = i * 2.4, r = .02 + .095 * sqrt(i / 24); return [cos(a) * r, .055 + .02 * (i % 3), sin(a) * r]; }), b => snail(b, .02, .055, .01, .075, 1)),
    goat: make(AT.tess[1], .8, b => handful(b, 26, i => { const a = i * 2.4, r = .03 + .16 * sqrt(i / 26); return [cos(a) * r * 1.3, .012 + (i < 8 ? .02 : 0), sin(a) * r]; })),
    board: make(AT.tess[2], .8, b => handful(b, 23, i => { if (i < 6) return [...GAME[i], i % 2 ? '#3a3f48' : '#b4492f']; const a = i * 2.4, r = .02 + .02 * sqrt(i - 6); return [.4 + cos(a) * r * .5, .008 + (i > 14 ? .02 : 0), -.05 + sin(a) * r * 2]; }), b => GAME.forEach(([x, y, z], i) => i % 2 ? b.at(x, y + .008, z, i).use({ ...PLAIN, tint: '#4a4640' }).ball(0, 0, 0, .02, 7, .55).back() : snail(b, x, y - .004, z, .034, i * 2))),
    coin: make(AT.coin, .5, b => { b.use({ skin: 'metal', tint: '#7f9a72', rough: .5, metal: .5, su: 2, sv: 2, vary: .05 }).at(0, .012, 0, .4, .16, .1).lathe([[.036, -.004, .7], [.042, 0], [.042, .006], [.037, .009, .8], [.032, .0075], [0, .0085]], 20); b.also({ tint: '#c08b45' }); b.ball(0, .009, -.008, .012, 8, .5); b.box(0, .007, .013, .012, .005, .022, { e: .002 }); for (const s of [-1, 1]) b.box(s * .016, .007, .004, .014, .004, .006, { e: .001 }); for (const s of [-1, 0, 1]) b.box(s * .006, .007, -.024, .004, .004, .013, { e: .001 }); b.back(); })
  };
}
// the game of the children: three in a row. Red has the diagonal nearly full
const GAME = [[-.29, .006, -.29], [0, .006, -.29], [0, .006, 0], [.29, .006, 0], [.29, .006, -.29], [-.29, .006, .29]];
