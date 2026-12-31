// The shape of the island as pure maths: noise, coast line, heights, path. No drawing in here.
// The game (walking, camera) and every graphics file use the same functions, so nothing can float or sink.
/* ================= noise ================= */
const perm = new Uint8Array(512);
{ const p = [...Array(256).keys()]; let s = 1337; for (let i = 255; i > 0; i--) { s = (s * 16807) % 2147483647; const j = s % (i + 1); [p[i], p[j]] = [p[j], p[i]]; } for (let i = 0; i < 512; i++) perm[i] = p[i & 255]; }
const G2 = [[1, 1], [-1, 1], [1, -1], [-1, -1], [1, 0], [-1, 0], [0, 1], [0, -1]];
export function noise2(x, y) {
  const F = .3660254, Gk = .2113249;
  const s = (x + y) * F, i = Math.floor(x + s), j = Math.floor(y + s), tt = (i + j) * Gk;
  const x0 = x - (i - tt), y0 = y - (j - tt), i1 = x0 > y0 ? 1 : 0, j1 = 1 - i1;
  const x1 = x0 - i1 + Gk, y1 = y0 - j1 + Gk, x2 = x0 - 1 + 2 * Gk, y2 = y0 - 1 + 2 * Gk;
  const ii = i & 255, jj = j & 255; let n = 0;
  let t0 = .5 - x0 * x0 - y0 * y0; if (t0 > 0) { const g = G2[perm[ii + perm[jj]] & 7]; t0 *= t0; n += t0 * t0 * (g[0] * x0 + g[1] * y0); }
  let t1 = .5 - x1 * x1 - y1 * y1; if (t1 > 0) { const g = G2[perm[ii + i1 + perm[jj + j1]] & 7]; t1 *= t1; n += t1 * t1 * (g[0] * x1 + g[1] * y1); }
  let t2 = .5 - x2 * x2 - y2 * y2; if (t2 > 0) { const g = G2[perm[ii + 1 + perm[jj + 1]] & 7]; t2 *= t2; n += t2 * t2 * (g[0] * x2 + g[1] * y2); }
  return 70 * n;
}
export const fbm = (x, y, o = 4) => { let a = 0, f = 1, w = .5; for (let i = 0; i < o; i++) { a += w * noise2(x * f, y * f); f *= 2; w *= .5; } return a; };
export const sstep = (a, b, x) => { const k = Math.min(1, Math.max(0, (x - a) / (b - a))); return k * k * (3 - 2 * k); };
export const lerp = (a, b, k) => a + (b - a) * k;
export const tab = (T, x) => { if (x <= T[0][0]) return T[0][1]; for (let i = 1; i < T.length; i++) if (x <= T[i][0]) { const k = sstep(T[i - 1][0], T[i][0], x); return lerp(T[i - 1][1], T[i][1], k); } return T[T.length - 1][1]; };
let seed = 9; export const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;

/* ================= terrain ================= */
export const COAST = [[-360, -8], [-300, -9], [-262, -7], [-232, -13], [-195, -22], [-150, -27], [-112, -19], [-76, -7], [-45, -2.5], [0, -1.2], [45, -2.5], [75, -5], [105, -7], [132, -15], [180, -22]];
export const ELEV = [[-360, 22], [-305, 15], [-290, 2.2], [-246, 2.2], [-214, 18], [-190, 33], [-128, 34], [-100, 25], [-76, 11], [-55, 1.4], [55, 1.4], [98, 1.6], [126, 10], [180, 24]];
export const CLIFF = [[-360, 1], [-302, 1], [-290, .15], [-246, .15], [-216, 1], [-100, 1], [-72, .3], [-55, 0], [98, 0], [122, .8], [180, 1]];
// east of the bar the land climbs to the church hill behind the huts, and stays low at the cove
const ELEV2 = [[112.6, 1.6], [117.6, 11.5], [128, 13], [180, 24]], CLIFF2 = [[112.6, 0], [117.4, 1], [180, 1]];
// the village round the bay: rock pools of the quarry [x0, x1, z0, z1, top of the stone rim (levelVillage() sets it); their water is the sea at y 0], side tracks, houses [x, z, turn], fishermen's huts [x, z, number]
export const POOLS = [[-254, -247.6, 5.9, 10.2, .80], [-274.6, -268.6, 4.6, 9.0, .84], [-278.8, -274.2, -7.4, -4.2, .62]];
export const TRACKS = [[[93, 24], [103, 25.5], [112, 28.5], [119, 29], [123, 30]], [[-24, 12], [-27, 24], [-26, 33], [-27, 40]], [[50, 9], [51, 24], [50, 36], [51, 44]], [[-128, 16], [-122, 21]],
  [[51, 40], [42, 47], [37, 58], [31, 68]], [[-236.5, 1], [-236, 12], [-235.6, 24], [-235, 36], [-246, 50], [-258, 64], [-263, 70]]];      // the last two: up to the ruins, up to the orchard
// where people walk over the beach: trodden by feet only, no ruts. They join the path, the tracks, the jetty, the bar and the huts
// small fields near the houses [x, z, half width, half depth], and the trees people planted [x, z, kind, height]: 0 olive, 1 fig, 2 carob, 3 almond
export const FIELDS = [[-10, 55, 8, 6], [-43.5, 26, 6.5, 4.5], [68, 52, 5.5, 7], [104, 41, 7.5, 5.5]];
FIELDS.push([-259.2, 79.7, 4.6, 4.9, 1], [-257.2, 89.4, 5, 4.9, 1], [-265.6, 95.4, 7.6, 2.6, 1], [-270.4, 91.4, 2.2, 2.2, 1]);      // the red earth of the hidden orchard. The last number: no border of stones, the orchard has its own wall
export const GROVES = [[-6.5, 51.8, 3, 3.3], [-7.7, 57.6, 3, 3.7], [-14.3, 58.9, 3, 3.1], [-14.2, 50.7, 3, 3.5], [-3.7, 55, 3, 3], [-11.4, 54.5, 3, 3.6], [-42.5, 24.4, 1, 3.5], [-39.2, 27.9, 1, 3.9], [-38.7, 23.2, 1, 3], [67.8, 46.6, 0, 3.6], [70.1, 55.9, 0, 3.9], [64.9, 49.7, 0, 3.2], [65.6, 55.7, 0, 3.5], [68.3, 52.1, 0, 3.3],
  [106.6, 40.6, 0, 3.6], [99.9, 39.5, 2, 4.4], [101.4, 44.9, 0, 3.3], [109.4, 44.2, 0, 3.9], [104, 37.1, 0, 3.1], [109.7, 37.3, 2, 4], [119, 46.6, 2, 4.8], [139.5, 21.1, 0, 3.6], [142.4, 39.9, 3, 3.4], [-39.9, 44.8, 0, 3.8], [-14.1, 46.6, 1, 3.7], [-22.9, 59.1, 2, 4.6], [-42.2, 50, 3, 3.4], [-21.1, 33.9, 0, 3.5], [41.2, 43.6, 0, 3.7], [57.9, 59.3, 1, 3.6], [60.1, 41.1, 3, 3.3], [43.1, 52.5, 2, 4.4], [81.7, 93, 3, 3.5], [75.2, 79.4, 0, 3.6]];
export const WAYS = [[[-50, 6], [-38, 9.6], [-24, 12], [2, 12.6], [28, 12], [50, 9.5], [66, 9.6], [74, 6.4], [88, 5.8], [95, 11], [108.3, 10.2]], [[95, 11], [94.2, 18], [93, 24]],
  [[-27, 40], [-40, 44], [-46, 55], [-45, 67], [-41, 76], [-36, 84]], [[-36, 90], [-24, 93], [-6, 91], [8, 86]]];      // to the spring, and from there to the ruins
WAYS.push([[-263, 68.5], [-264.4, 72.4], [-268.3, 75.2]], [[-264.6, 73.5], [-264.8, 80.5], [-266.3, 84.6], [-267.8, 86.9], [-271.6, 89.2]], [[-269, 75.1], [-273, 74.4], [-276.7, 77]]);      // in the hidden orchard: to the wheel, to the table, to the shed
// the three footpaths inland, each from the coast to its place: ruins, spring, orchard. way.js goes by them when nothing leads there straight on
export const UPHILL = [[...TRACKS[2].slice(0, 3), ...TRACKS[4].slice(1)], [...TRACKS[1], ...WAYS[2].slice(1)], [...TRACKS[5], WAYS[4][1]]];
export const SPOTS = { church: [128, 33, -2.214], finca: [-28, 47, Math.PI - .12], small: [52, 50, Math.PI + .25], mill: [86, 84, -2.6] };
// the three places inland, one file each in places/ and gfx/: middle x, z, how far the level ground reaches, radius without wild plants, radius in which one is "there"
export const INLAND = { ruins: [24, 80, 17, 16, 21], spring: [-34, 88, 12, 7, 18, -1.6], orchard: [-268, 84, 19, 19, 24] };
export const inland = (x, z, i = 4) => { for (const k in INLAND) { const p = INLAND[k]; if (Math.hypot(x - p[0], z - p[1]) < p[i]) return k; } return null; };
export const HUTS = [[95.9, 5.6, 0], [99.9, 5.2, 1], [108.1, 4.6, 2], [-61.2, 3.4, 3], [-56.9, 3.0, 4]];
export const JETTY = 50;      // x of the jetty
export const TERRACES = [-297.5, -240, 13.5, 24];      // the cut steps at the back of the quarry (pools.js): x from, to, z from, to
export const PATH = [[-50, 6], [-75, 13], [-100, 20], [-118, 22], [-134, 11], [-146, -2], [-166, -1], [-198, 4], [-224, 2], [-248, 0], [-266, -2]];
export const FLAT = [];
// The smugglers' cove: an inlet cut into the eastern headland. Metres to the foot of its walls, below zero on its sand, 99 far away. From the huts a narrow strip of beach leads along the foot of the rock,
// behind the corner lies the round place with the chest, and to the north it opens to the sea
const tube_ = (x, z, ax, az, bx, bz, r) => { const vx = bx - ax, vz = bz - az, k = Math.max(0, Math.min(1, ((x - ax) * vx + (z - az) * vz) / (vx * vx + vz * vz))); return Math.hypot(x - ax - vx * k, z - az - vz * k) - r; };
const join_ = (a, b, k) => { const h = Math.max(k - Math.abs(a - b), 0) / k; return Math.min(a, b) - h * h * k * .25; };
export function inlet(x, z) {
  if (old || x < 98 || x > 145 || z < -42 || z > 10) return 99;
  return join_(join_(tube_(x, z, 105, -7.6, 121, -9.6, 3.6), tube_(x, z, 127, -5.6, 128.6, -6.2, 6.3), 1.6), tube_(x, z, 121, -18, 127, -18.5, 7.6), 1.8) + .9 * fbm(x * .33 + 4, z * .33, 3);
}
// how much of a cliff the coast is at x, for the waves: they run up the sand of the inlet like on any beach
export const cliffAt = x => tab(CLIFF, x) * (x < 98 || x > 145 ? 1 : sstep(0, 3, inlet(x, tab(COAST, x) + 1)));
export function hRaw(x, z) {
  const zc = tab(COAST, x), d = z - zc; let C = tab(CLIFF, x), E = tab(ELEV, x);
  if (!old && x > 97) { const k = sstep(22, 8, z); C = lerp(C, tab(CLIFF2, x), k); E = lerp(E, tab(ELEV2, x), k); }
  if (d < 0) return Math.max(-28, -.25 + d * (.25 + .5 * C)) + fbm(x * .05, z * .05, 2) * .6;
  const beach = .22 + d * .055 + Math.max(0, d - 28) * .17;
  const cliff = E * sstep(0, 5 + (1 - C) * 30, d) + Math.max(0, d - 70) * .12;
  let h = lerp(beach, Math.max(cliff, .22 + d * .04), C);
  h += fbm(x * .011, z * .011, 4) * 9 * sstep(18, 90, d);
  h += fbm(x * .07, z * .07, 3) * (.25 + .9 * C) * sstep(0, 4, d);
  if (!old && x < -232 && x > -302 && z > 17) h = Math.max(h, 8.2 * sstep(20.6, 24.6, z) * sstep(-232, -240, x) * sstep(-302, -298, x));      // the land behind the terraces of the quarry
  return h;
}
// plants were scattered before the village was there. While fn runs the land has its old shape, so that they all keep their places; cleared() then says which ones have to go
let old = false; export const onOldLand = fn => { const was = old; old = true; try { return fn(); } finally { old = was; } };
export function H(x, z) {
  let h = hRaw(x, z);
  for (const f of FLAT) { if (old ? f.n : f.old) continue; const dd = Math.hypot(x - f.x, z - f.z); if (dd < f.r) h = lerp(h, f.h, sstep(f.r, f.r * .55, dd)); }
  if (!old && x < -240 && x > -290 && z < 14) for (const [x0, x1, z0, z1] of POOLS) { const o = Math.max(x0 - .85 - x, x - x1 - .85, z0 - .85 - z, z - z1 - .85); if (o < .5) h = lerp(h, -2.1, sstep(.5, -.4, o)); }
  if (!old && x > -58 && x < -27 && z > 68 && z < 108) h = springLand(x, z, h);
  if (!old && x > 98) { const q = inlet(x, z); if (q < 2.3) {      // the sand of the inlet: it runs into the sea without a step, towards the walls it rises a little
    const d = z - tab(COAST, x) - .4, sand = d < 0 ? Math.max(-28, -.25 + d * .30) + .27 * Math.exp(d / 1.6) : .22 + d * .058 - .20 * Math.exp(-d / 2.1) + .10 * fbm(x * .4, z * .4, 2) * sstep(1, 4, d); h = lerp(sand, h, sstep(-.2, 2.3, q)); } }
  return h;
}
export const addFlat = (x, z, r, dh = 0) => FLAT.push({ x, z, r, h: hRaw(x, z) + dh });
// The spring in the wood (gfx/spring.js): x, z and turn of its house, and the way of the brook. Behind the house the land rises to a low bank of rock, the brook lies in a shallow hollow. Gives back the new height
export const SPRING = [-40.6, 91.6, 2.78], BROOK = [[-40.3, 89.2], [-41.1, 87.3], [-41.6, 85.1], [-42.2, 82.8], [-43.1, 80.4], [-44.1, 78.1], [-45, 75.9], [-45.5, 74], [-45.3, 72.2]];
export const brookAt = (x, z) => { let m = 1e9, k = 0; for (let i = 1; i < BROOK.length; i++) { const [ax, az] = BROOK[i - 1], vx = BROOK[i][0] - ax, vz = BROOK[i][1] - az, t = Math.max(0, Math.min(1, ((x - ax) * vx + (z - az) * vz) / (vx * vx + vz * vz))), d = Math.hypot(x - ax - vx * t, z - az - vz * t); if (d < m) { m = d; k = (i - 1 + t) / (BROOK.length - 1); } } return [m, k]; };      // distance to its middle, how far down
GROVES.push([-43.9, 87.4, 1, 4.6], [-41.2, 96.9, 2, 5.6], [-34.4, 95.6, 2, 4.8]);      // a fig over the brook, two carobs behind the house
let level = null; const COS = Math.cos(SPRING[2]), SIN = Math.sin(SPRING[2]);
function springLand(x, z, h) {
  if (level === null) { const [X, Z, , , , dy] = INLAND.spring; level = hRaw(X, Z) + dy; } const dx = x - SPRING[0], dz = z - SPRING[1], a = dx * COS - dz * SIN, b = dx * SIN + dz * COS, up = level + 2.15 + .25 * fbm(x * .3, z * .3, 2) - h;
  if (up > 0) h += up * sstep(-1.2, -3.3, b) * sstep(-13.5, -7, b) * sstep(-8.5, -3.6, a) * sstep(12, 8, a);
  const [d, k] = brookAt(x, z); return h - (.46 + .26 * sstep(.42, .62, k)) * sstep(2.7, .5, d) * sstep(0, .42, k) * sstep(1.05, .82, k);
}
const along = (P, x, z) => {
  let m = 1e9;
  for (let i = 1; i < P.length; i++) {
    const [ax, az] = P[i - 1], [bx, bz] = P[i], vx = bx - ax, vz = bz - az;
    const k = Math.max(0, Math.min(1, ((x - ax) * vx + (z - az) * vz) / (vx * vx + vz * vz)));
    m = Math.min(m, Math.hypot(x - ax - vx * k, z - az - vz * k));
  }
  return m;
};
export const distPath = (x, z) => along(PATH, x, z);
export const onTrack = (x, z) => { let m = 1e9; for (const P of TRACKS) m = Math.min(m, along(P, x, z)); return m; };      // distance to the nearest side track
export const onWay = (x, z) => { let m = 1e9; for (const P of WAYS) m = Math.min(m, along(P, x, z)); return m; };           // the same for the footways
// no tree, bush or tall grass may stand here: houses, huts, jetty, quarry, bar and side tracks
export function cleared(x, z) {
  if (x > -300 && x < -237 && z > -13 && z < 27.5 || inlet(x, z) < 2.9 || inland(x, z, 3)) return true;
  if (x > -50 && x < -36 && z > 69 && z < 96 && (brookAt(x, z)[0] < 2.1 || Math.hypot(x + 40.6, z - 91.4) < 4.9)) return true;      // the spring and its brook
  const c = (k, r) => Math.hypot(x - SPOTS[k][0], z - SPOTS[k][1]) < r; if (c('church', 14) || c('finca', 12) || c('small', 9) || c('mill', 5.5) || Math.hypot(x + 86, z - 32) < 3.1 || Math.hypot(x + 162, z + 16) < 1.5) return true;      // the last two: lime kiln, beacon
  for (const [hx, hz] of HUTS) if (Math.abs(x - hx) < 3.2 && z > hz - 12 && z < hz + 7) return true;
  return Math.abs(x - JETTY) < 2 && z < 6 || x > 70 && x < 95 && z > -2 && z < 25 || onTrack(x, z) < 1.7;
}

export const AREA = { x0: -350, x1: 170, z0: -110, z1: 230 };      // the piece of land that exists
export const slopeAt = (x, z) => { const e = 1.2; return Math.hypot(H(x + e, z) - H(x - e, z), H(x, z + e) - H(x, z - e)) / (2 * e); };
export const nearBuild = (x, z, r) => FLAT.some(f => !(old ? f.n : f.old) && Math.hypot(x - f.x, z - f.z) < f.r + r);
// where the things of the quests are, see quests.js
export const QPOS = {
  herb_thyme: [-60, 40], herb_fennel: [-212, 12], herb_sabina: [-126, 12], herb_chamomile: [40, 35], cairns: [[36, 66], [-178, 88], [-172, -13], [-220, 20], [143, 24]], kiln: [-86, 32], beacon: [-162, -16],
  wood: [[-100, 31], [-131, 30], [-166, 13]], nest: [-191, -15], feathers: [[-62, 9], [-101, 22], [-146, -16]], cowrieX: [-47, -30, -8, 20, 44, 64, 97, -246], murexX: 104, ochre: [-293.9, 3.5],
  marks: [[-292, 1], [-279, 6], [-252, 2]], chest: [128, -6], raceflag: [-40, 6], cps: [[-58, 9], [-78, 14], [-100, 20], [-118, 22], [-134, 11]], finish: [-146, -2]
};
// the first dry sand, coming from the sea
export function shorePoint(x) { for (let z = -12; z <= 14; z += .25) { const h = H(x, z); if (h > .08 && h < .9) return [x, z + .6]; } return [x, 2]; }
// places where things of the story stand or lie: keep plants and stones away from them
export const KEYSPOTS = [[-26, 5], [-42, .8], [6, 9], [74, 7], [-162, -3], [-262, 6], [20, 1.5], [10, 8], [-164, 6], [-135.8, -1], [-116, 23], [-118.6, 24], [2, -1], [2, 9.5], [8, 8], [-108, 26], [-254, 5], [-269, -3],
  ...['herb_thyme', 'herb_fennel', 'herb_sabina', 'herb_chamomile', 'kiln', 'beacon', 'nest', 'ochre', 'chest', 'raceflag', 'finish'].map(k => QPOS[k]), ...QPOS.cairns, ...QPOS.wood, ...QPOS.feathers, ...QPOS.marks, ...QPOS.cps];
KEYSPOTS.push(QPOS.pot = [-258.1, 15.35]);      // the lost pot of the water wheel, in the quarry
export const nearKey = (x, z, r) => KEYSPOTS.some(k => Math.hypot(x - k[0], z - k[1]) < r);
// own row of random numbers, always the same: const R = seeded(42); R() gives 0..1. Every graphics file uses its own, so no part changes another
export const seeded = s => { let k = (s * 7919 + 1) % 2147483646 + 1; return () => (k = (k * 16807) % 2147483647) / 2147483647; };
// random points on the land; test(x, z, height) says yes or no
export function scatter(n, test, rnd) { const out = []; let tries = 0; while (out.length < n && tries < n * 40) { tries++; const x = AREA.x0 + 30 + rnd() * (AREA.x1 - AREA.x0 - 50), z = -30 + rnd() * 200; const h = H(x, z); if (test(x, z, h)) out.push([x, h, z]); } return out; }
// the rock pool with the mussels: its middle and how far away its edge is in every direction. The drawn ground has a hole there (land.js), the pool itself stands in props.js
export const TIDE = { x: -258, z: -8.35, edge: a => (1.92 + .3 * Math.sin(a * 2 + .6) + .2 * Math.sin(a * 3 + 2) + .13 * Math.sin(a * 5 + 1) + .07 * Math.sin(a * 9)) * (1 + .18 * Math.abs(Math.cos(a))) };
// flat places for buildings; has to run before the ground is built
export function flattenPlaces() { addFlat(-150, -12, 10); addFlat(-118, 22, 7); addFlat(84, 14, 13, .05); addFlat(-285, -10, 9); addFlat(-268, -2, 6); FLAT.push({ x: -258, z: -8, r: 6.5, h: .46 }); addFlat(20, 1.5, 3); addFlat(-138, -2, 4);
  FLAT.push({ x: 128, z: -5, r: 10, h: .42, old: 1 }, { x: 116, z: -8, r: 6, h: .7, old: 1 }); addFlat(-86, 32, 7, -1.5); addFlat(-220, 20, 3); addFlat(-162, -16, 3.5); addFlat(143, 24, 3); }      // cove (only on the old land, today it is the inlet), lime kiln, two lookouts, beacon
// level ground under the houses, and how high the water of the rock pools stands. Runs after flattenPlaces()
export function levelVillage() {
  for (const p of POOLS) { let sum = 0; const q = [[p[0] - 2.7, p[2]], [p[1] + 2.7, p[3]], [p[0], p[3] + 2.7], [p[1], p[2] - 2.7], [p[0] - 2.7, p[3]], [p[1] + 2.7, p[2]]]; for (const [x, z] of q) sum += hRaw(x, z); p[4] = Math.max(.55, sum / q.length + .10); }
  for (const [k, r] of [['church', 16], ['finca', 15], ['small', 11], ['mill', 14]]) { const [x, z] = SPOTS[k]; FLAT.push({ x, z, r, h: hRaw(x, z), n: 1 }); }
  for (const k in INLAND) { const [x, z, r, , , dy = 0] = INLAND[k]; FLAT.push({ x, z, r: r * 1.6, h: hRaw(x, z) + dy, n: 1 }); }
  for (const [x, z] of HUTS) FLAT.push({ x, z: z + 2.5, r: 5.6, h: Math.max(.8, hRaw(x, z + 1.5)), n: 1 });
}
