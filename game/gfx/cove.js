// The smugglers' cove: what the free traders left in the inlet behind the huts. An old sail as a roof with casks, sacks and crates below it, a small fire,
// a wreck at the edge of the water and a crane up on the cliff.
// The land is in terrain.js (inlet), its walls and boulders are in land.js, the chest stays in finds.js. Everything here is built around the chest, with the tools of props.js.
import * as THREE from '../lib/three.js';
import { QPOS, H, inlet, lerp, sstep } from './terrain.js';
import { solid } from './solid.js';
import { BARK, Batch, CLOTH, CORE, DARK, DRY, FINE, GREY, HULL, IRON, LIME, R, ROPE, RUST, SHADE, STRAW, TIN, V3, WICKER, WOOD, barrel, bottle, coil, crate, glows, jit, lampion, lashing, limb, pick, piece, rope, shade, sow, tone } from './props.js';
import { M, PLAIN, cloud, lie, mix, tile } from './finds.js';

const { sin, cos, abs, min, max, PI, hypot } = Math, TAU = PI * 2;
// where the small fire burns, and the two lanterns under the front edge of the sail (share of the edge from west to east)
const FIRE = [123.9, -5.9], LAMPS = [.24, .8];
// the corners of the sail: over the ground of the camp (metres), two tied to the wall behind, two on poles
const SAIL = [[123.5, .5, 3.15], [130.4, .9, 3.45], [130.1, -4.1, 2.42], [123.5, -4.3, 2.22]];

// things for quests.js: [thing, metres east of the chest, metres south, turn, height, fire that burns there]
export function makeCove() {
  sow(277); const O = QPOS.chest, land = lie(O), P = (X, Z, dy = 0) => [X - O[0], land(X - O[0], Z - O[1]) + dy, Z - O[1]], wall = (X, Z, o) => solid({ x: X, z: Z, ...o, y: H(X, Z) + (o.up || .8) });
  const camp = new THREE.Group(), g = tile(camp, O, 7, 100), far = new THREE.Group(), fg = tile(far, [124, -8], 12, 104);
  const b = new Batch(15000), t = new Batch(1600), gl = new Batch(900), w = new Batch(8400);

  /* ---------- the sail ---------- */
  const floor = land(126.6 - O[0], -3.4 - O[1]), [A, B, C, D] = SAIL.map(([x, z, h]) => [x - O[0], floor + h, z - O[1]]);
  // u from west to east, v from the front to the back. Its edges hang inwards between the ropes, its middle sags
  const sail = (u, v) => { const p = [0, 1, 2].map(i => lerp(lerp(D[i], C[i], u), lerp(A[i], B[i], u), v)), e = 4 * u * (1 - u), f = 4 * v * (1 - v), pull = .34 * e * (1 - 2 * v) ** 3, side = .3 * f * (1 - 2 * u) ** 3;
    return [p[0] + side, p[1] - .34 * e * f - .1 * e * (1 - f) + .035 * sin(u * 17 + v * 4) * f + .03 * sin(v * 13 - u * 5) * e, p[2] + pull]; };
  const PALE = tone('#f6dfae'), DIRT = tone('#b98f58');
  t.use(CLOTH, { tint: '#ffffff', su: 1.6, sv: 1.6, sway: .05, phase: .2, vary: .04 }).sheet(16, 11, (u, v) => { const e = min(u, 1 - u, v, 1 - v) * 5; return [...sail(u, v), .93 + .07 * sin(u * 30), mix(PALE, DIRT, .55 * (1 - min(1, e)) + .8 * max(0, cloud(u * 5 + 2, v * 4) - .55))]; }, { tu: 5, tv: 4, flip: true });
  // patches, seen from above and from below
  for (const [u, v, a, e, tint] of [[.16, .2, .2, .24, '#b08a5c'], [.58, .1, .17, .2, '#c9b48a'], [.7, .56, .22, .26, '#8f9a94'], [.34, .62, .18, .2, '#a9744f']]) for (const k of [-.014, .014])
    t.use(CLOTH, { tint, su: 1.6, sv: 1.6, sway: .05, phase: .2, vary: .05 }).sheet(4, 4, (p, q) => { const x = sail(u + (p + .06 * sin(q * 5)) * a, v + (q + .05 * sin(p * 6)) * e); return [x[0], x[1] + k, x[2]]; }, { tu: 1, tv: 1, flip: k > 0 });
  const edge = (u0, v0, u1, v1, n = 9) => Array.from({ length: n }, (_, i) => sail(lerp(u0, u1, i / (n - 1)), lerp(v0, v1, i / (n - 1))));
  b.use(ROPE, { tint: '#b79a68' }); for (const q of [edge(0, 0, 1, 0), edge(1, 0, 1, 1), edge(0, 1, 1, 1), edge(0, 0, 0, 1)]) rope(b, q, .017, { k: 5 });
  // the poles in front with their ropes to the ground, the ropes behind go to iron pegs in the rock
  for (const [q, x, z] of [[C, 131.2, -5.7], [D, 122.6, -6.05]]) { const y = land(q[0], q[2]); b.use(BARK, { tint: '#a58c69' }).tube([[q[0] + .05, y - .25, q[2] + .1], [q[0] - .02, y + 1.1, q[2] + .03], [q[0], q[1] + .22, q[2]]], k => .062 - .014 * k, { k: 7, knob: .05, cap: 1.4 });
    lashing(b, q[0], q[1] - .06, q[2], .058, 5, .011); const e = P(x, z, .04); rope(b, [q, [(q[0] + e[0]) / 2, (q[1] + e[1]) / 2 - .07, (q[2] + e[2]) / 2], e], .012, { k: 4 }); b.use(GREY).stick([e[0] + .03, e[1] - .2, e[2] + .05], [e[0] - .05, e[1] + .13, e[2] - .1], .026, 5); wall(q[0] + O[0], q[2] + O[1], { r: .09, up: 2.3 }); }
  for (const [q, x, z, h] of [[A, 122.5, .9, 3.9], [B, 131.2, 1.5, 4.5]]) { const e = [x - O[0], floor + h, z - O[1]]; rope(b, [q, [(q[0] + e[0]) / 2, (q[1] + e[1]) / 2 - .05, (q[2] + e[2]) / 2], e], .014, { k: 4 }); }

  // the camera of somebody who stands under the sail stays under it
  { const h = H(...O) + floor; solid({ x: 126.9, z: -1.75, hw: 3.3, hd: 2.4, turn: 0, from: h + 2.15, y: h + 3.6 }); }

  /* ---------- light: two lanterns on the front edge and the fire ---------- */
  const lamps = LAMPS.map(u => { const [x, y, z] = sail(u, .015), f = 1.05; b.use(IRON).tube([[x, y, z], [x, y - .16, z]], .007, { k: 4 }); lampion(b, gl, x, y - .16 - .49 * f, z, f); const at = [x, y - .16 - .335 * f, z]; glows(g, ...at, 1.15); return [...at, 1.25]; });
  const F = P(...FIRE), glow = [F[0], F[1] + .5, F[2], 1.9]; lamps.push(glow);
  // ring of stones, black sand and ash, sticks that lean together
  b.use(PLAIN, { skin: 'stone', rough: 1, su: .8, sv: .8 }).sheet(14, 3, (u, v) => { const a = u * TAU, r = .05 + v * (.62 + .07 * sin(a * 3)), x = F[0] + cos(a) * r, z = F[2] + sin(a) * r; return [x, land(x, z) + .03 - .035 * v ** 4, z, 1, mix(tone('#2a211b'), tone('#8d7456'), sstep(.45, 1, v))]; }, { tu: 3, tv: .5, flip: true });
  for (let i = 0; i < 11; i++) { const a = i / 11 * TAU + jit(.1), q = .1 + R() * .05, x = F[0] + cos(a) * .5, z = F[2] + sin(a) * .5; b.use(LIME, { tint: pick(['#8b7b68', '#75665a', '#9d8c74']), vary: .2 }).rock(x, land(x, z) + q * .35, z, q * 1.15, q * .85, q, { n: 2 }); }
  for (let i = 0; i < 7; i++) { const a = i / 7 * TAU + .3 + jit(.2), r = .3 + R() * .06; b.use(BARK, { tint: i % 2 ? '#3a2c22' : '#5a4433' }).tube([[F[0] + cos(a) * r, F[1] + .01, F[2] + sin(a) * r], [F[0] - cos(a) * .05, F[1] + .3 + R() * .1, F[2] - sin(a) * .05]], .036, { k: 6, cap: 1.2 }); }
  wall(...FIRE, { r: .42, up: .4 });
  // the log to sit on, a stick with a kettle, a tin mug
  { const p = P(122.55, -6.7), q = P(123.55, -7.75), y = max(p[1], q[1]) + .13; limb(b, [[p[0], y, p[2]], [(p[0] + q[0]) / 2 + .04, y + .015, (p[2] + q[2]) / 2 + .03], [q[0], y - .01, q[2]]], .185, .15, { k: 9, n: 8, light: tone('#c9b594'), dark: tone('#6d5a47') }); wall(123.05, -7.22, { hw: .72, hd: .15, turn: .81, up: .3 }); }
  b.part = FINE; { const [x, y, z] = P(123.1, -5.1); b.use(BARK, { tint: '#6b543f' }).tube([[x, y - .1, z], [x + .32, y + .42, z - .28], [x + .72, y + .8, z - .66]], .022, { k: 5, cap: 1.2 }); b.use(IRON).tube([[x + .7, y + .78, z - .64], [x + .7, y + .6, z - .64]], .006, { k: 4 }); b.at(x + .7, y + .36, z - .64).use(TIN, { tint: '#4d443d', rough: .6 }).lathe([[.02, 0, .7], [.1, .01], [.115, .1], [.095, .18], [.07, .2]], 9).tube([[-.07, .19, 0], [-.05, .27, 0], [.05, .27, 0], [.07, .19, 0]], .006, { k: 4 }).back(); }
  { const [x, y, z] = P(123.35, -7.05); b.at(x + .3, y, z - .1).use(TIN, { tint: '#9fa7a4' }).lathe([[.04, 0, .8], [.042, .09], [.046, .095], [.04, .09, .5], [.036, .02, .3], [0, .02, .3]], 8).back(); } b.part = CORE;

  /* ---------- under the sail ---------- */
  // four casks on a rack: one is tapped, a mug stands below the tap
  { const X = 125.05, Z = -2.35, [x, y] = P(X, Z), z = Z - O[1], r = .34, h = .9, tint = ['#8f6b47', '#9d7750', '#86623f', '#a07b55'];
    for (const d of [-.27, .27]) { b.use(DARK, { tint: '#6f543c' }).board([x - 1.28, y + .13, z + d], [x + 1.28, y + .13, z + d], .11, .12, { e: .01 }); for (const e of [-1.15, 0, 1.15]) b.box(x + e, y - .06, z + d, .12, .14, .16); for (const e of [-1.12, -.37, .39, 1.13]) b.board([x + e - .05, y + .15, z + d], [x + e + .05, y + .28, z + d], .08, .07, { e: .006 }); }
    [[-.75, 0], [0, 0], [.76, 0], [-.37, .6]].forEach(([e, up], i) => { b.at(x + e, y + .2 + r + up, z + h / 2 + jit(.04), jit(.03), -PI / 2, 0); barrel(b, 0, 0, 0, r, h, { tint: tint[i] }); b.back(); });
    const fx = x + .76, fy = y + .2 + r - .2, fz = z - h / 2; b.use(WOOD, { tint: '#c39a63' }).tube([[fx, fy, fz + .04], [fx, fy, fz - .13]], .021, { k: 6, cap: 1.2 }).tube([[fx, fy - .02, fz - .1], [fx, fy - .09, fz - .11]], .014, { k: 5 }).tube([[fx, fy, fz - .07], [fx, fy + .08, fz - .07]], .01, { k: 5 }).board([fx - .035, fy + .09, fz - .07], [fx + .035, fy + .09, fz - .07], .02, .018, { e: .003 });
    b.at(fx, land(fx, fz - .14), fz - .14).use(DARK, { tint: '#8a6846' }).lathe([[.11, 0, .8], [.125, .2], [.112, .2, .6], [.1, .03, .25], [0, .03, .25]], 9).back(); wall(X, Z, { hw: 1.25, hd: .42, turn: 0, up: 1.1 }); }
  // sacks: two stand, two lie on each other
  const sack = (X, Z, up, ry, rx, k, tint) => { const [x, y, z] = P(X, Z, up); b.at(x, y, z, ry, rx, 0, k).use(CLOTH, { tint, su: 2.2, sv: 2.2, rough: .95 }).lathe([[0, 0, .6], [.22, .015, .8], [.285, .13], [.27, .33], [.2, .48], [.085, .56], [.07, .6], [.125, .68], [.1, .7, .7], [0, .66, .5]], 11, { wob: .09 }); b.use(ROPE).tube(Array.from({ length: 9 }, (_, i) => [cos(i / 8 * TAU) * .085, .58, sin(i / 8 * TAU) * .085]), .014, { k: 4 }); b.back(); };
  sack(127.0, -2.0, 0, .4, .08, 1.04, '#b3976a'); sack(127.55, -2.35, 0, 2, -.06, .96, '#a5885d'); sack(126.75, -2.85, .2, .5, PI / 2 - .1, 1, '#bda478'); sack(127.35, -1.35, 0, 1, .1, 1, '#9f845c'); wall(127.2, -2.15, { r: .5, up: .7 });
  // crates: a stack, one that is open with bottles in straw, one with a cloth over its corner
  const CR = [{ ...WOOD, tint: '#a98a62' }, GREY, { ...WOOD, tint: '#9b7a52' }, { ...WOOD, tint: '#8c7250' }];
  crate(b, ...P(128.75, -1.85, -.02), .12, .74, .62, .68, { pen: CR[0] }); { const [x, y, z] = P(128.7, -1.9, .6); crate(b, x, y, z, -.25, .58, .42, .5, { rows: 2, pen: CR[2] }); } wall(128.75, -1.85, { hw: .38, hd: .35, turn: .12, up: 1.05 });
  crate(b, ...P(129.6, -2.7, -.02), .55, .7, .5, .58, { pen: CR[1] }); { const [x, y, z] = P(129.6, -2.7, 0); b.at(x, y, z, .55).use(STRAW).sheet(6, 6, (u, v) => [(u - .5) * .62, .43 + .08 * cloud(u * 7, v * 7), (v - .5) * .5, .9], { flip: true, tu: 1, tv: 1 });
    for (const [p, q, tint] of [[-.2, -.13, '#4f6b4a'], [-.04, -.15, '#6b5a34'], [.13, -.12, '#4f6b4a'], [-.13, .08, '#5f7f7a'], [.06, .1, '#4f6b4a'], [.22, .07, '#6b5a34']]) b.at(p, .33, q, 0, jit(.3), jit(.3)).use(PLAIN, { tint, rough: .12, vary: .05 }).lathe([[.04, 0], [.042, .15], [.034, .18], [.014, .21], [.014, .28]], 8).use(PLAIN, { tint: '#b58a5a', rough: .9 }).lathe([[.013, .28], [.013, .3], [0, .3]], 6).back(); b.back();
    b.use(CR[1]).board([x - .1, y + .03, z - .55], [x + .42, y + .36, z - .4], .6, .025, { e: .005, n: 1 }); } wall(129.6, -2.7, { r: .42, up: .6 });
  crate(b, ...P(126.3, -.9, -.02), .3, .7, .55, .6, { pen: CR[3] }); crate(b, ...P(131.35, -7.6, -.05), .9, .66, .56, .6, { pen: CR[1] }); wall(131.35, -7.6, { r: .42, up: .55 });
  // two bottles and a candle on the crates, for whoever sits here at night
  { const [x, y, z] = P(128.62, -1.95, 1.02); bottle(gl, x - .12, y, z + .05, .24, '#4f6b4a'); bottle(gl, x + .14, y, z - .08, .2, '#6b5a34'); }

  /* ---------- around the chest ---------- */
  barrel(b, ...P(130.75, -4.75, -.02), .34, .88, { tint: '#94704a' }); wall(130.75, -4.75, { r: .34, up: .88 }); barrel(b, ...P(131.45, -5.25, -.02), .33, .84, { tint: '#a27d55' }); wall(131.45, -5.25, { r: .33, up: .84 });
  // half a cask, sunk into the sand
  { const [x, y, z] = P(125.6, -10.2, -.3); b.at(x, y, z, .7, .62, 0); barrel(b, 0, 0, 0, .33, .86, { tint: '#6f5a45' }); b.back(); wall(125.7, -9.95, { r: .36, up: .5 }); }
  coil(b, ...P(125.9, -3.75, .02), .24, 4, .024); coil(b, ...P(129.1, -4.35, .02), .2, 3, .02);
  rope(b, [[129.1, -4.15], [129.7, -4.6], [130.0, -5.3], [129.5, -5.9], [128.8, -5.75]].map(([x, z]) => P(x, z, .018)), .018);
  // an anchor with one arm in the sand
  { const [x, y, z] = P(132.4, -8.6, .06); b.at(x, y, z, 1.1, .4, .55, 1.15).use(RUST, { tint: '#7d4c31' }).tube([[0, -.1, 0], [0, 1.15, 0]], .038, { k: 7, cap: 1 }); b.tube(Array.from({ length: 9 }, (_, i) => { const a = (i / 8 - .5) * 2.2; return [sin(a) * .48, .46 * (1 - cos(a)) - .08, 0]; }), q => .044 - .034 * abs(q - .5), { k: 7 }); for (const q of [-1, 1]) b.board([q * .31, .02, 0], [q * .45, .22, 0], .16, .026, { up: [0, 0, 1], to: .25, e: .004 });
    b.use(DARK).tube([[0, 1.0, -.42], [0, 1.0, .42]], .04, { k: 7, cap: 1.2 }); b.use(RUST).tube(Array.from({ length: 11 }, (_, i) => [cos(i / 10 * TAU) * .08, 1.23 + sin(i / 10 * TAU) * .08, 0]), .013, { k: 5 }); b.back(); wall(132.4, -8.6, { r: .35, up: .8 }); rope(b, [P(132.0, -7.8, .8), P(131.7, -8.2, .04), P(131.2, -8.6, .02), P(130.7, -8.4, .02), P(130.9, -9.0, .02)], .02); }
  // two traps for lobsters, oars that lean on the rock, a net that dries on the side of the sail
  const trap = (X, Z, up, ry, rx) => { const [x, y, z] = P(X, Z, up); b.at(x, y, z, ry, rx).use(WICKER, { tint: pick(['#a9804e', '#bb9259']), su: 2.6, sv: 2.6 }).lathe([[.25, 0], [.29, .1], [.27, .28], [.17, .42], [.1, .47], [.115, .52]], 10, { wob: .02 }).lathe([[.105, .52], [.08, .46], [0, .42]], 10, { l: .3 }); b.use(WICKER, { tint: '#8d6a40' }); for (const [r, h] of [[.262, .015], [.29, .14], [.116, .52]]) b.tube(Array.from({ length: 11 }, (_, i) => [cos(i / 10 * TAU) * r, h, sin(i / 10 * TAU) * r]), .013, { k: 4 }); b.back(); };
  trap(132.6, -3.9, 0, 1, 0); trap(132.05, -3.55, .28, .5, PI / 2); wall(132.4, -3.8, { r: .4, up: .5 });
  for (const [x0, z0, x1, z1, tint] of [[132.75, -2.95, 133.6, -2.2, '#c9b58c'], [132.4, -2.75, 133.35, -1.95, '#7fa3a6']]) { const p = P(x0, z0), q = [x1 - O[0], p[1] + 2.35, z1 - O[1]], m = k => p.map((e, i) => lerp(e, q[i], k)); b.use(WOOD, { tint: '#c9a372', rough: .7 }).tube([p, m(.72)], .028, { k: 6, wrap: 1, cap: 1.3 }); b.use(WOOD, { tint, wear: .5, rough: .7 }).board(m(.68), m(1), .15, .026, { up: [1, .3, .4], e: .01, to: 1.12, n: 2 }); }
  { const net = (u, v) => { const k = lerp(.16, .74, u), [x, y, z] = sail(.99, k), q = abs(sin(u * TAU)), e = u * 2 % 1; return [x + .06 + .06 * sin(u * 23) * v + .1 * sin(v * 3) * (.5 + .5 * q), y - .06 - .1 * (4 * e * (1 - e)) - v * (1.35 + .25 * sin(u * 7 + 1)), z, .82 + .3 * abs(sin(u * 17 + .6))]; };
    t.use({ skin: 'net', tint: '#c3b98f', rough: .95, vary: 0, sway: .06, phase: .3 }).sheet(16, 5, net, { tu: 5, tv: 3.2, flip: true }); for (let i = 0; i < 8; i++) { const p = net((i + .5) / 8, 0); b.use(PLAIN, { tint: pick(['#c98d55', '#d8a066', '#b87c48']) }).ball(p[0] + .03, p[1], p[2], .05, 6, .8); } }
  // what the storms leave: pebbles, bleached branches
  b.part = FINE; for (let i = 0; i < 34; i++) { const x = 122.5 + R() * 11.5, z = -11.5 + R() * 11, q = .03 + R() ** 2 * .13, p = P(x, z); if (hypot(x - 128, z + 6) < 1.4 || hypot(x - FIRE[0], z - FIRE[1]) < .8 || p[1] > .7) continue; b.use(LIME, { tint: pick(DRY), vary: .2 }).rock(p[0], p[1] + q * .25, p[2], q * 1.4, q * .8, q, { n: 1 }); } b.part = CORE;
  { const [x, y, z] = P(129.6, -10.6); limb(b, [[x - .9, y + .03, z + .2], [x - .2, y + .12, z], [x + .6, y + .08, z - .25], [x + 1.1, y + .26, z - .2]], .075, .03, { k: 7, n: 9 }); }
  // for the shadow and from far away: the plain shapes of the big things
  b.part = SHADE; b.use(WOOD); { const box = (X, Z, w, h, d, ry = 0, up = 0) => { const [x, y, z] = P(X, Z, up - .05); b.box(x, y, z, w, h, d, { ry }); }; for (const [X, h, up] of [[124.3, .68, .2], [125.05, .68, .2], [125.8, .68, .2], [124.68, .62, .82]]) box(X, -2.35, .62, h, .88, 0, up); box(128.75, -1.85, .74, 1.05, .68, .12); box(129.6, -2.7, .7, .5, .58, .55); box(131.35, -7.6, .66, .55, .6, .9); box(127.15, -2.1, .8, .62, .7); }
  for (const [X, Z, r, h] of [[130.75, -4.75, .33, .86], [131.45, -5.25, .32, .82]]) { const [x, y, z] = P(X, Z); b.at(x, y, z).lathe([[r * .9, 0], [r, h / 2], [r * .9, h], [0, h]], 7).back(); }
  for (const q of [C, D]) b.stick([q[0], land(q[0], q[2]), q[2]], q, .05, 4); { const p = P(122.55, -6.7, .13), q = P(123.55, -7.75, .13); b.stick(p, q, .16, 6); } b.part = CORE;

  /* ---------- the wreck ---------- */
  wreck(w, land, P, wall);
  /* ---------- the crane on the cliff ---------- */
  crane(w, land, P, wall);
  /* ---------- the walls ---------- */
  // The skin of the rock bulges out of the ground below it: a chain of round solids along the foot keeps people and camera out of it, and nobody falls from the top of the cliff
  const chain = []; for (let z = -14; z <= 3; z += .3) for (let x = 114; x <= 137; x += .3) if (abs(inlet(x, z) - 1) < .16 && H(x, z) > 2.2 && !chain.some(q => hypot(q[0] - x, q[1] - z) < .9)) { chain.push([x, z]); solid({ x, z, r: 1.3, y: 11 }); } solid({ x: 124, z: 2.3, r: .8, y: 12 });
  shade([b, t, gl], { cell: .13, ground: land, soft: [t, gl], lift: .5, low: .24, lamps }); shade([w], { cell: .19, ground: land, low: .27, lamps: [glow] });
  piece(b, M.solid, g, { near: 26, far: 70 }); piece(t, M.thin, g); piece(gl, M.glass, g, { shadow: false }).renderOrder = 6; piece(w, M.solid, fg);
  return [[camp, 0, 0], [far, 0, 0], [new THREE.Group(), FIRE[0] - O[0], FIRE[1] - O[1], 0, 0, { y: .05, w: .72, h: .98, reach: 100 }]];
}

// A sailing boat that a storm threw into the inlet: keel, stems and ribs, half of its planks, the stump of its mast. It lies on its side, so that one sees the sea through its ribs
function wreck(w, land, P, wall) {
  const X = 120.5, Z = -12.1, turn = .92, k = 1.16, [x, , z] = P(X, Z), m = new THREE.Matrix4().compose(V3(0, 0, 0), new THREE.Quaternion().setFromEuler(new THREE.Euler(-.17, turn, .4, 'YXZ')), V3(k, k, k)), p = V3(); let y = -9;
  for (let i = 0; i <= 12; i++) for (let j = 0; j <= 6; j++) for (const s of [-1, 1]) { p.set(...HULL(i / 12, j / 6, s)).applyMatrix4(m); y = max(y, land(x + p.x, z + p.z) - p.y); }
  w.at(x, y - .3, z, turn, -.17, .4, k); const OLD = { ...GREY, tint: '#8d8070' }, BLUE = tone('#7f9fa3'), BARE = tone('#a3947f'), WEED = tone('#5d5b45');
  // planks: for each side from the keel to the rail the pieces that are left (share of the length)
  const UP = [[[.02, .97]], [[.03, .6], [.68, .97]], [[.05, .3], [.55, .96]], [[.66, .97]], [[.04, .2], [.74, .96]], [[.8, .97]], [[.03, .34], [.62, .98]]], DOWN = [[[.02, .97]], [[.03, .97]], [[.03, .97]], [[.03, .5], [.57, .97]], [[.03, .55], [.66, .97]], [[.03, .3], [.42, .97]], [[.08, .5], [.7, .98]]];
  for (const s of [-1, 1]) (s > 0 ? UP : DOWN).forEach((runs, r) => { const u0 = .05 + r * .134, u1 = u0 + .124; for (const [a, e] of runs) { const n = max(2, Math.round((e - a) * 11)), j0 = jit(.03), j1 = jit(.03), at = (q, u, inn) => HULL(lerp(a, e, q) + (q < .01 ? j0 : q > .99 ? j1 : 0) * (u - u0) / .124, u, s, inn), tint = r === 6 ? mix(BLUE, BARE, .35 + R() * .3) : mix(BARE, WEED, r < 2 ? .7 : .15 * R());
    w.use(OLD, { tint: '#ffffff', wear: .3 }); const skin = (f, flip) => w.sheet(n, 1, (q, v) => [...f(q, v), 1, tint], { flip: s > 0 ? flip : !flip, tu: .3, tv: (e - a) * 9, turn: true });
    skin((q, v) => at(q, lerp(u0, u1, v), -.02), true); skin((q, v) => at(q, lerp(u0, u1, v), .025), false); skin((q, v) => at(q, u1, lerp(-.02, .025, v)), true); skin((q, v) => at(q, u0, lerp(-.02, .025, v)), false); } });
  // ribs, some of them broken, then keel, keelson and the two stems
  for (let i = 0; i < 14; i++) { const t0 = .07 + i * .066; for (const s of [-1, 1]) { const top = s > 0 && (i === 5 || i === 9) ? .62 : 1, q = Array.from({ length: 8 }, (_, j) => HULL(t0, j / 7 * top, s, .07)); if (top === 1 && s > 0) { const e = q[7]; q.push([e[0] * 1.02, e[1] + .1 + R() * .2, e[2]]); } w.use(OLD, { tint: pick(['#7d705f', '#8b7c69', '#6f6353']), wear: .2 }).tube(q, .052, { k: 4, cap: 1.1 }); } }
  const spine = (inn, a, e, r) => w.tube(Array.from({ length: 9 }, (_, i) => { const q = HULL(lerp(a, e, i / 8), 0, 1, inn); return [0, q[1], q[2]]; }), r, { k: 5, cap: 1 });
  w.use(DARK, { tint: '#6a5a4a' }); spine(-.07, 0, 1, .085); spine(.12, .08, .92, .06);
  for (const [t0, up] of [[1, .42], [0, .2]]) { const q = Array.from({ length: 6 }, (_, j) => { const e = HULL(t0, j / 5, 1, -.05); return [0, e[1], e[2]]; }), e = q[5]; q.push([0, e[1] + up, e[2] + (t0 ? .1 : -.04)]); w.tube(q, .08, { k: 5, cap: 1.1 }); }
  // benches, the broken mast, a rope that still hangs from it
  for (const t0 of [.36, .64]) { const a = HULL(t0, .74, -1, .06), e = HULL(t0, .74, 1, .06); w.use(OLD).board(a, e, .24, .04, { e: .006, n: 2 }); }
  w.use(BARK, { tint: '#9c8a70' }).tube([[0, -.42, .5], [0, .6, .46], [.02, 1.7, .4], [.03, 2.5, .36]], q => .085 - .012 * q, { k: 7 }).tube([[.03, 2.5, .36], [.07, 2.78, .33]], q => .06 - .05 * q, { k: 5 }); rope(w, [[.03, 2.3, .38], [-.3, 1.5, 1.2], [-.4, .95, 2.0], [-.25, 1.0, 2.7]], .014, { k: 4 }); w.back();
  // planks that lie about in the sand
  for (const [a, e, c, d] of [[122.1, -7.9, 123.3, -8.5], [119.2, -8.9, 119.9, -10.0], [123.9, -11.4, 124.9, -10.9]]) w.use(OLD, { tint: '#9a8b76' }).board(P(a, e, .02), P(c, d, .05), .17, .035, { e: .006, n: 2, up: [jit(.2), 1, jit(.2)] });
  wall(X, Z, { hw: 1.05, hd: 3.3, turn, up: 1.4 });
}

// Two posts and a long arm of pine over the edge of the cliff. What the boats brought went up here at night: a crate still hangs on the rope and turns in the wind
function crane(c, land, P, wall) {
  const X = 131.6, [x, y, z] = P(X, 3.5), tip = P(X, -.75), top = y + 3.1, end = [x - .05, top + .55, tip[2]], back = [x + .05, top - .5, z + 2.3], hang = tip[1] + 1.75;
  c.use(BARK, { tint: '#a08a6c' }).tube([[x - .55, y - .3, z + .1], [x - .3, y + 1.6, z + .03], [x - .06, top + .05, z]], .085, { k: 7, knob: .04, cap: 1.2 }).tube([[x + .6, y - .3, z + .1], [x + .3, y + 1.6, z + .03], [x + .06, top + .15, z]], .085, { k: 7, knob: .04, cap: 1.2 });
  c.tube([back, [x, top - .02, z], [x - .03, top + .32, (z + tip[2]) / 2], end], q => .1 - .04 * q, { k: 7, cap: 1.1 }); lashing(c, x, top - .1, z, .12, 6, .02); c.use(DARK).board([x - .5, y + .55, z + .06], [x + .5, y + .55, z + .06], .1, .08, { e: .008 });
  // a foot of beams with stones on it, and the stay that holds the arm back
  for (const s of [-1, 1]) c.use(DARK, { tint: '#6f5a45' }).board([x + s * .58, y + .02, z - .7], [x + s * .58, y + .04, z + 1.5], .16, .14, { e: .012 }); for (let i = 0; i < 7; i++) { const s = i % 2 ? 1 : -1, q = .17 + R() * .08, zz = z + .75 + i * .11; c.use(LIME, { tint: pick(DRY), vary: .2 }).rock(x + s * .55 + jit(.1), land(x + s * .55, zz) + .2, zz, q * 1.2, q * .9, q, { n: 2 }); }
  { const e = P(X + .1, 6.3, .03); rope(c, [back, [(back[0] + e[0]) / 2, (back[1] + e[1]) / 2, (back[2] + e[2]) / 2], e], .016, { k: 4 }); }
  // the drum with its handle, the block at the tip
  c.use(WOOD, { tint: '#8f6e4c' }).tube([[x - .38, y + 1.15, z + .05], [x + .38, y + 1.15, z + .05]], .11, { k: 9, cap: 1.1 }); c.use(ROPE).tube([[x - .2, y + 1.15, z + .05], [x + .2, y + 1.15, z + .05]], .135, { k: 9 }); c.use(IRON).tube([[x + .38, y + 1.15, z + .05], [x + .56, y + 1.15, z + .05], [x + .56, y + .85, z + .1], [x + .74, y + .85, z + .1]], .018, { k: 5 });
  rope(c, [[x + .02, y + 1.27, z], [x, top - .1, z - .3], [x - .03, top + .24, (z + tip[2]) / 2], [end[0], end[1] - .1, end[2] + .12]], .013, { k: 4 }); c.at(end[0], end[1] - .16, end[2]).use(DARK).box(0, -.13, 0, .09, .24, .16, { e: .015 }).back();
  // rope and crate: the swing grows from nothing at the block to its full width at the crate
  const L = end[1] - .28 - hang, swing = { sway: .4, phase: .37 }; c.use(ROPE, { phase: swing.phase }); c.tube(Array.from({ length: 11 }, (_, i) => [end[0], end[1] - .28 - L * i / 10, end[2]]), q => { c.sway = swing.sway * q * q; return .017; }, { k: 5 });
  const h = .52, a = .36, d = .31, y0 = hang - .55 - h; for (const [p, q] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) c.use(ROPE, swing).tube([[end[0], hang, end[2]], [end[0] + p * a, y0 + h + .02, end[2] + q * d], [end[0] + p * (a - .02), y0 - .015, end[2] + q * (d + .015)]], .011, { k: 4 });
  crate(c, end[0], y0, end[2], 0, a * 2 - .02, h, d * 2 - .02, { pen: { ...WOOD, tint: '#a98a62', ...swing } });
  wall(X, 3.5, { r: .75, up: 3 });
}
