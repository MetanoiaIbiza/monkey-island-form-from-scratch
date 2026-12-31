// How the pines and savins of the island are built: trunk, limbs, twigs, and where a bough of needles hangs on them. Pure numbers without three.js, so that the game (crowns.js) and the script that takes
// the small pictures for the distance (sources/scenery/crowns) grow the very same trees. Every tree is one unit high.
const { sin, cos, min, max, hypot, PI, sqrt, exp, floor, abs } = Math, TAU = PI * 2;
export const CELLS = { pineA: 0, pineB: 1, pad: 2, pineD: 3, savin: 4, mastic: 5, rosemary: 6, bark: 7 };      // places in the picture gx_crowns, from the top left
const dice = s => () => (s = (s * 16807) % 2147483647) / 2147483647;
const add = (a, b, k = 1) => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], unit = a => { const l = hypot(...a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; }, cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], mix = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
const along = (P, t) => { const u = min(max(t, 0), .9999) * (P.length - 1), i = floor(u); return mix(P[i], P[i + 1], u - i); }, wayAt = (P, t) => { const i = min(floor(min(max(t, 0), .9999) * (P.length - 1)), P.length - 2); return unit(add(P[i + 1], P[i], -1)); };

// a trunk as eight pieces along a soft curve, short ones near the ground, where one stands before it
const round8 = (P, r0, r1) => {
  const n = P.length - 1, Q = [], r = []; for (let j = 0; j < 9; j++) { const y = P[0][1] + (P[n][1] - P[0][1]) * (j / 8) ** 1.35; let i = 0; while (i < n - 1 && P[i + 1][1] < y) i++; const t = (y - P[i][1]) / (P[i + 1][1] - P[i][1]), a = P[max(i - 1, 0)], b = P[i], c = P[i + 1], d = P[min(i + 2, n)], h = k => .5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t * t * t);
    Q.push([h(0), y, h(2)]); r.push(r0 + (r1 - r0) * ((i + t) / n) ** .8); } return { P: Q, r };
};
// a tree while it grows. wood: { P: points, r: half thickness at each, k: corners, fine: only near by }, cards: { c: foot, a: way it grows, w, h, cell, pad, id, n, open, order }
class Tree {
  constructor(seed) { this.R = dice(seed); this.wood = []; this.cards = []; this.balls = []; this.id = 0; }
  limb(P, r0, r1, k, fine = 0) { if (k > 4) { const Q = P.map(p => [...p]); for (let i = 1; i < P.length - 1; i++) for (const a of [0, 2]) P[i][a] = Q[i][a] * .5 + (Q[i - 1][a] + Q[i + 1][a]) * .25; }      // a thick trunk has no corners
    if (k === 8) { this.wood.push({ ...round8(P, r0, r1), k, fine, id: this.id }); return P; }
    this.wood.push({ P, r: P.map((_, i) => r0 + (r1 - r0) * (i / (P.length - 1)) ** .8), k, fine, id: this.id }); return P; }
  // a crooked way from p: n steps, bends towards 'up' by lift and wanders by wild
  way(p, d, l, n, lift, wild) { const R = this.R, P = [p]; d = unit(d); for (let i = 0; i < n; i++) { d = unit([d[0] + (R() - .5) * wild, d[1] + lift / n * 2 + (R() - .5) * wild * .7, d[2] + (R() - .5) * wild]); P.push(add(P[i], d, l / n)); } return P; }
  // boughs of needles along a branch: one goes on where it ends, the others stand out to both sides, all of them lift their tips to the light
  spray(P, from, n, l, o = {}) {
    const R = this.R, id = this.id, flat = o.flat ?? .8, lift = o.lift ?? .32, wide = o.wide ?? .5;
    for (let i = 0; i < n; i++) {
      const last = i === n - 1, t = last ? .93 : from + (.93 - from) * (i + .35 * R()) / Math.max(n - 1, 1), a = wayAt(P, t), q = along(P, t), s = (i + id) % 2 ? 1 : -1, side = unit(cross(a, [0, 1, .02])), up = cross(side, a), e = (.5 + .55 * R()) * (last ? .25 : 1.1); let w = add(add(add([0, 0, 0], a), side, s * e * (last ? .5 : 1)), up, (R() - .45) * .55 * (1.4 - flat)); w = unit([w[0], w[1] * flat + lift * (.6 + .8 * R()), w[2]]);
      const h = l * (last ? 1.05 : .82 + .36 * R()), cell = o.cell ?? [CELLS.pineA, CELLS.pineD, CELLS.pineB][(i + id * 2) % 3]; this.cards.push({ c: add(q, w, -h * .16), a: w, w: h * wide, h, cell, pad: 0, id, order: last ? 0 : (i + .5) / n, turn: R() < .5 ? 1 : 0 }); this.balls.push([...add(q, w, h * .42), h * .34]);
    }
    if (o.pad !== 0 && (o.pad || id % 2 === 0)) { const q = P[P.length - 1], a = wayAt(P, 1), r = l * (o.pad ?? .5); this.cards.push({ c: add(add(q, a, l * .25), [0, 1, 0], l * .06), a: unit([a[0] * .5, 1, a[2] * .5]), w: r, h: r * (.62 + .3 * flat), cell: CELLS.pad, pad: 1, id, order: .02, turn: R() * TAU }); }
    this.id++;
  }
  // a limb with side branches, boughs on all of them. o: len, rise, lift, wild, r, subs, sub (length), size of the boughs
  bough(p, turn, o) {
    const R = this.R, d = [cos(turn) * cos(o.rise), sin(o.rise), sin(turn) * cos(o.rise)], P = this.way(p, d, o.len, 3, o.lift, o.wild ?? .3); this.limb(P, o.r, o.r * .18, 4); const opts = { flat: o.flat, lift: o.up, cell: o.cell, pad: o.pad, wide: o.wide }; this.spray(P, .62, o.n ?? 4, o.size, opts);
    for (let i = 0; i < o.subs; i++) { const t = (o.bare ?? .32) + (.88 - (o.bare ?? .32)) * (i + .2 + .5 * R()) / o.subs, q = along(P, t), a = wayAt(P, t), s = i % 2 ? 1 : -1, side = unit(cross(a, [0, 1, 0])), w = unit(add(add(a, side, s * (.7 + .5 * R())), [0, 1, 0], (o.subLift ?? .2) + .3 * (R() - .5))), l = o.len * (o.sub ?? .5) * (1.2 - .55 * t) * (.8 + .4 * R()), Q = this.way(q, w, l, 2, o.lift, .3); this.limb([Q[0], Q[2]], o.r * .42, o.r * .1, 3, 1); this.spray(Q, .3, o.m ?? 3, o.size * (.8 + .3 * R()), opts); }
  }
  // how much sky every bough sees, and from where: rays from its middle through the balls of all clumps
  shade(thick) {
    const D = []; for (let i = 0; i < 22; i++) { const y = 1 - (i + .5) / 22 * 1.45, r = sqrt(max(0, 1 - y * y)), a = i * 2.39996; D.push([cos(a) * r, y, sin(a) * r, .35 + .65 * max(0, y * .6 + .4)]); }
    let m = [0, 0, 0]; for (const b of this.balls) m = add(m, b, 1 / this.balls.length); this.mid = m;
    for (const c of this.cards) { const p = c.pad ? add(c.c, c.a, 0) : add(c.c, c.a, c.h * .62); let sum = 0, all = 0, n = [0, 0, 0];
      for (const d of D) { let o = 0; for (const b of this.balls) { const v = add(b, p, -1), t = dot(v, d); if (t < -b[3]) continue; const q = dot(v, v) - t * t, r2 = b[3] * b[3] * 1.1; if (q >= r2) continue; const h = sqrt(r2 - q), l = t + h - max(t - h, 0); if (l > 0) o += l; } const k = exp(-o * thick); sum += k * d[3]; all += d[3]; n = add(n, d, k); }
      c.open = sum / all; const out = unit([p[0] - m[0], (p[1] - m[1]) * 1.15 + .05, p[2] - m[2]]); c.n = unit(add(unit(n), out, .9)); }
    const most = max(...this.cards.map(c => c.open)); for (const c of this.cards) c.open = .2 + .8 * (c.open / most) ** .75; this.cards.sort((a, b) => a.order - b.order); return this;
  }
}

/* ---------- Aleppo pines ---------- */
// alone on the coast: a crooked trunk that forks, long limbs, an uneven, broad crown with holes
function coastA() {
  const T = new Tree(1201), t = T.limb([[0, -.03, 0], [.008, .04, .003], [.022, .13, .012], [.026, .22, .02], [.0, .33, .03], [.012, .42, .022], [.03, .5, .012]], .0285, .0165, 8); T.wood[0].flare = 1; const top = t[6], L = T.limb([top, [.07, .6, .012], [.075, .72, -.02], [.1, .82, -.012], [.115, .9, -.01]], .017, .005, 5), M = T.limb([top, [-.03, .59, -.01], [-.1, .69, .025], [-.12, .78, .018], [-.115, .85, .01]], .015, .005, 5);
  T.spray(L, .5, 6, .2, { lift: .5 }); T.spray(M, .5, 6, .19, { lift: .5 });
  for (const [P, u, a, rise, len, subs, r] of [[t, .66, 2.6, .26, .38, 3, .0115], [t, .8, 5.6, .28, .37, 3, .011], [t, .93, 1.1, .3, .28, 2, .009], [L, .1, .2, .24, .36, 3, .0105], [M, .25, 3.7, .22, .33, 3, .01], [L, .4, 1.6, .4, .26, 2, .008], [L, .45, 4.7, .36, .28, 3, .008], [M, .5, 2.2, .42, .24, 2, .007], [L, .68, .3, .5, .19, 2, .006]]) T.bough(along(P, u), a, { len, rise, lift: .2, r, subs, size: .175, flat: .7, wild: .62 });
  return T.shade(9);
}
// one tall leader, limbs in loose storeys that spread wide and lift their ends
function coastB() {
  const T = new Tree(907), t = T.limb([[0, -.03, 0], [-.006, .05, .004], [-.02, .16, .004], [-.02, .27, -.006], [.006, .4, -.02], [-.008, .55, -.006], [.012, .7, .01], [.012, .82, .01], [.004, .92, .004]], .0275, .005, 8); T.wood[0].flare = 1; T.spray(t, .8, 6, .18, { lift: .6 });
  for (const [u, a, rise, len, subs, r] of [[.42, .6, .06, .41, 3, .0115], [.47, 3.6, .12, .38, 3, .011], [.56, 5.3, .16, .36, 3, .01], [.61, 2.1, .2, .34, 3, .01], [.69, .1, .26, .29, 3, .0085], [.74, 3.1, .3, .27, 2, .008], [.8, 4.7, .38, .23, 2, .007], [.85, 1.6, .42, .2, 2, .0065], [.9, 6.1, .5, .16, 1, .005]]) T.bough(along(t, u), a, { len, rise, lift: .2, r, subs, size: .17, flat: .55, up: .34, wild: .55 });
  return T.shade(9);
}
// old and half open: the storm has taken limbs on one side, two crowns stand apart, dead branches show
function coastC() {
  const T = new Tree(3331), t = T.limb([[0, -.03, 0], [.02, .035, .0], [.045, .11, -.014], [.055, .2, -.02], [.04, .3, -.01], [.0, .41, .012], [-.03, .54, .02]], .038, .0155, 8); T.wood[0].flare = 1; const L = T.limb([t[6], [-.06, .66, .0], [-.03, .77, -.015], [-.045, .86, -.01], [-.05, .93, -.01]], .0165, .005, 5), M = T.limb([t[4], [.12, .37, -.045], [.2, .46, -.06], [.235, .55, -.05], [.24, .62, -.045]], .017, .006, 5);
  T.spray(L, .5, 6, .19, { lift: .5 }); T.spray(M, .45, 6, .18, { lift: .5 });
  for (const [P, u, a, rise, len, subs, r] of [[M, .4, .8, .12, .24, 3, .009], [M, .5, 5.3, .16, .24, 3, .009], [M, .72, .1, .3, .18, 2, .007], [M, .75, 2.6, .4, .14, 1, .006], [t, .94, 2.9, .18, .36, 3, .011], [L, .08, 4.4, .2, .31, 3, .0095], [L, .22, 1.7, .26, .3, 3, .009], [L, .5, 3.4, .4, .22, 2, .007], [L, .6, .3, .42, .21, 2, .007]]) T.bough(along(P, u), a, { len, rise, lift: .22, r, subs, size: .17, flat: .65, wild: .62 });
  for (const [u, a, l] of [[.5, 3.6, .13], [.62, 1.4, .1], [.4, 4.6, .07]]) { T.limb(T.way(along(t, u), [cos(a), .2, sin(a)], l, 2, -.02, .55), .0042, .0006, 3, 1); T.id++; }
  return T.shade(9);
}
// a stone pine: a bare, straight trunk and an umbrella
function stone() {
  const T = new Tree(515), t = T.limb([[0, -.03, 0], [.004, .05, .0], [-.004, .18, .004], [-.008, .32, .006], [.006, .46, -.006], [.0, .6, .0]], .031, .012, 8); T.wood[0].flare = 1; const n = 10;
  T.spray([[0, .6, 0], [.01, .72, 0], [0, .8, 0]], .7, 7, .21, { flat: .3, lift: .32 });
  for (let i = 0; i < n; i++) { const a = i / n * TAU + T.R() * .3, inner = i % 3 === 0; T.bough(along(t, .8 + .19 * (i % 3) / 2), a, { len: inner ? .3 : .44 + .03 * T.R(), rise: inner ? .95 : .66, lift: inner ? -.14 : -.2, r: .0105, subs: inner ? 2 : 3, bare: .5, sub: .36, size: .165, flat: .35, up: .42, wild: .42, subLift: .12, n: 4, m: 3 }); }
  return T.shade(9);
}
/* ---------- pines of the wood ---------- */
// high and slim, the crown only where the light is
const woodland = (seed, trunk, crown) => () => { const T = new Tree(seed), R = T.R, t = T.limb(trunk, .0185, .0028, 8); T.wood[0].flare = 1; T.spray(t, .82, 5, .15, { lift: .6 });
  crown.forEach(([u, a, rise, len, subs], i) => T.bough(along(t, u), a, { len, rise, lift: .2, r: .0068 - .0004 * i, subs, size: .14, flat: .6, up: .34, n: 4 }));
  for (let i = 0; i < 5; i++) { const y = .3 + i * .07 + .03 * R(), a = i * 2.4 + R(), l = .025 + .05 * R(); T.limb(T.way(along(t, y), [cos(a), .35, sin(a)], l, 2, -.02, .55), .0024, .0005, 3, 1); T.id++; } return T.shade(11); };
const woodA = woodland(77, [[0, -.02, 0], [.006, .05, .002], [-.008, .2, .008], [.01, .36, -.006], [-.008, .52, .004], [.008, .68, -.008], [-.004, .82, .004], [.002, .95, 0]], [[.54, .4, .24, .22, 2], [.6, 3.7, .24, .22, 2], [.66, 2.2, .3, .22, 2], [.7, 5.3, .32, .21, 2], [.77, .9, .4, .17, 2], [.82, 3.2, .45, .16, 2], [.88, 4.9, .55, .12, 1]]);
const woodB = woodland(131, [[0, -.02, 0], [-.008, .05, .004], [.012, .18, -.004], [.022, .34, .008], [.004, .5, .014], [-.016, .64, .0], [-.004, .78, -.008], [.012, .93, 0]], [[.47, 5.9, .1, .24, 2], [.58, 2.7, .22, .22, 2], [.65, 4.4, .26, .22, 2], [.69, 1.2, .3, .2, 2], [.78, 3.3, .4, .17, 2], [.84, .1, .5, .15, 2], [.9, 4.7, .55, .11, 1]]);
// young: green to the ground, pointed, its limbs in rings
function young() {
  const T = new Tree(42), R = T.R, t = T.limb([[0, -.02, 0], [.01, .2, .004], [-.008, .45, -.006], [.006, .7, .004], [0, .93, 0]], .02, .004, 8); T.spray(t, .84, 3, .19, { lift: .9, pad: 0 });
  for (const [y, n, len, l] of [[.08, 5, .22, .21], [.22, 6, .21, .2], [.38, 5, .17, .19], [.54, 5, .125, .17], [.68, 4, .08, .15], [.8, 3, .04, .13]]) for (let i = 0; i < n; i++) { const a = (i + .5 * R()) / n * TAU + y * 9, e = .2 + y * .6, k = len * (.8 + .4 * R()), P = T.way(along(t, y), [cos(a) * cos(e), sin(e), sin(a) * cos(e)], k, 2, .3, .2); T.limb([P[0], P[2]], .006, .0025, 3, 1); T.spray(P, .35, y < .5 ? 3 : 2, l * (.9 + .25 * R()), { lift: .45, pad: i % 2 ? .42 : 0 }); }
  return T.shade(8);
}
/* ---------- savin ---------- */
// dense, dark and pointed, several flames out of one foot, green nearly to the ground
function savin() {
  const T = new Tree(268), R = T.R, F = [[0, 0, .95, .0, .0, .026], [.3, .5, .72, .10, .06, .016], [-.26, .2, .66, -.10, .02, .016], [.0, -.45, .6, .02, -.11, .018]];
  F.forEach(([ax, az, h, x, z, r], f) => { const t = [[x * .2, -.03, z * .2], [x * .7, h * .22, z * .7], [x * 1.2, h * .5, z * 1.2], [x * 1.3, h * .74, z * 1.3]], rows = f ? 4 : 6; T.limb([t[0], t[1], t[2], mix(t[2], t[3], .3)], r, .001, f ? 4 : 8);      // the wood ends deep in the green
    for (let j = 0; j < rows; j++) { const v = (j + .3) / rows, y = .06 + v * .8, wide = (f ? .13 : .2) * (1 - v * .82) * (v < .12 ? .8 : 1), n = f ? 3 : [6, 6, 5, 4, 3, 2][j]; for (let i = 0; i < n; i++) { const a = (i + .6 * R()) / n * TAU + j * 1.1 + f, p = add(along(t, y), [cos(a) * wide * (.7 + .5 * R()), (R() - .5) * .05, sin(a) * wide * (.7 + .5 * R())]), d = unit([cos(a) * (.55 - .3 * v), 1, sin(a) * (.55 - .3 * v)]), s = (.155 - .055 * v) * (f ? .85 : 1) * (.85 + .35 * R()); T.balls.push([...add(p, d, s * .5), s * .62]);
      T.cards.push({ c: add(p, d, -s * .55), a: d, w: s * .95, h: s * 2.15, cell: CELLS.savin, pad: 0, id: T.id, order: i % 2 ? .3 + .6 * R() : .1, turn: R() < .5 ? 1 : 0 }); if (i % 2 === 0) T.cards.push({ c: add(p, d, -s * .3), a: unit([d[0] * .3 + (R() - .5) * .5, 1, d[2] * .3 + (R() - .5) * .5]), w: s * .9, h: s * 1.7, cell: CELLS.savin, pad: 0, id: T.id, order: .55 + .4 * R(), turn: R() < .5 ? 1 : 0 }); T.id++; } }
    T.cards.push({ c: along(t, .8), a: [x * .3, 1, z * .3], w: f ? .055 : .075, h: f ? .2 : .26, cell: CELLS.savin, pad: 0, id: T.id++, order: 0, turn: f % 2 }); });
  return T.shade(7);
}
/* ---------- trees people have planted, and wild olives ---------- */
// a short, thick, crooked trunk that forks low, and a loose round crown of leaves in clumps. n: limbs, size: of the boughs, rise: how steep the limbs go up
const farm = (seed, o) => () => {
  const T = new Tree(seed), R = T.R, t = T.limb([[0, -.04, 0], [.026, .04, .012], [-.02, .1, .024], [.018, .16, -.014], [-.006, .22, .008]], o.r, o.r * .72, 8), leaf = { cell: CELLS.mastic, pad: 0, wide: .56, flat: .85 }; T.wood[0].flare = 1;
  for (let i = 0; i < o.n; i++) {
    const a = (i + .3 * R()) / o.n * TAU, e = o.rise * (.8 + .4 * R()), L = T.limb(T.way(along(t, .86 + .1 * R()), [cos(a) * cos(e), sin(e), sin(a) * cos(e)], .38 + .07 * R(), 2, .1, .75), o.r * .54, o.r * .2, 5); T.spray(L, .6, 5, o.size, { ...leaf, lift: .45 });
    for (const [u, d, len, rise] of [[.4, -1, .25, -.12], [.6, 1, .26, .16], [.9, .2, .2, .8]]) T.bough(along(L, u), a + d * (.9 + .4 * R()), { ...leaf, len, rise, lift: .15, r: o.r * .2, subs: 2, size: o.size * .95, up: .3, wild: .5, n: 4, m: 3 });
  } return T.shade(o.thick);
};
const olive = farm(611, { n: 3, r: .066, rise: .92, size: .22, thick: 5 }), broad = farm(1999, { n: 3, r: .062, rise: .74, size: .285, thick: 7 });
/* ---------- bushes: about as high as wide, one unit is their size ---------- */
// several mounds that have grown into each other, of every one the boughs stand out like the spokes of a fan: no bush is round. o: mounds [how far out, height, width], boughs of one mound, cell, l: length of a bough, wide, up: how steep (0 lies, 1 stands)
const shrub = (seed, o) => () => {
  const T = new Tree(seed), R = T.R, p0 = R() * TAU; let k = 0;
  o.mounds.forEach(([q, high, wide], m) => { const a0 = p0 + m * 2.4 + R() * .6, mx = cos(a0) * q, mz = sin(a0) * q, lean = unit([mx, .001, mz]), n = Math.round(o.n * sqrt(high * wide) * 1.5);
    for (let i = 0; i < n; i++) {
      const y = min(((i + .5) / n) ** (1.25 - .7 * (o.up || 0)), 1), a = i * 2.39996 + R() * .7, e = (.1 + 1.35 * y) + (R() - .5) * .3, l = o.l * (.72 + .5 * R()), w = unit([cos(a) * cos(e) * 1.1 + lean[0] * .2 * q, sin(e) + .12, sin(a) * cos(e) * 1.1 + lean[2] * .2 * q]);
      const c = [mx + w[0] * max(wide - l * .55, .04) * (.6 + .5 * R()), max(w[1] * max(high - l * .8, 0) * (.75 + .3 * R()) - .05, -.05), mz + w[2] * max(wide - l * .55, .04) * (.6 + .5 * R())];
      T.cards.push({ c, a: w, w: l * o.wide * (.85 + .3 * R()), h: l, cell: o.cell, pad: 0, id: T.id++, order: (i * 7 + m * 3) % 11 / 11, turn: R() < .5 ? 1 : 0 }); T.balls.push([...add(c, w, l * .5), l * .33]); k++;
    } });
  T.shade(o.thick || 5); for (const c of T.cards) c.n = unit(add(c.n, c.a, .8)); return T;
};
const mastic = shrub(3, { cell: CELLS.mastic, n: 11, l: .56, wide: .52, mounds: [[.12, 1.02, .6], [.5, .74, .5], [.55, .56, .46], [.52, .82, .44]] }), mastic2 = shrub(91, { cell: CELLS.mastic, n: 11, l: .5, wide: .54, mounds: [[.2, .72, .6], [.58, .52, .5], [.62, .66, .42], [.5, .4, .5]] });
const juniper = shrub(17, { cell: CELLS.savin, n: 11, l: .54, wide: .42, up: .4, mounds: [[.1, 1.15, .48], [.44, .8, .46], [.52, .58, .5], [.5, .92, .36]] }), rosemary = shrub(29, { cell: CELLS.rosemary, n: 9, l: .6, wide: .5, up: .6, mounds: [[.12, .92, .5], [.4, .74, .44], [.42, .62, .4]] });
const thyme = shrub(57, { cell: CELLS.rosemary, n: 9, l: .4, wide: .6, up: .1, mounds: [[.1, .56, .5], [.4, .42, .42], [.44, .48, .38]] }), broom = shrub(71, { cell: CELLS.rosemary, n: 9, l: .8, wide: .42, up: .9, mounds: [[.08, 1.4, .46], [.34, 1.12, .42], [.36, .94, .44]] });
// kinds: name, grower. The first ten are trees (one unit high), their pictures for the distance lie in gx_pines, those of the bushes in gx_bushes
export const TREES = [['coastA', coastA], ['coastB', coastB], ['coastC', coastC], ['stone', stone], ['woodA', woodA], ['woodB', woodB], ['young', young], ['savin', savin], ['olive', olive], ['broad', broad], ['mastic', mastic], ['mastic2', mastic2], ['juniper', juniper], ['rosemary', rosemary], ['thyme', thyme], ['broom', broom]];
export const LONE = 10;      // so many of them are trees
export const V = Object.fromEntries(TREES.map(([n], i) => [n, i]));
