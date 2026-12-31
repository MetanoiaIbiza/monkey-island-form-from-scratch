// Everything between the hills behind the beach and the sky: three rows of wooded ridges, Sa Talaiassa, a white church and some farms, the capes of the coast, the Bledes islets in the west, Formentera in the south-east, a few sails.
// The shapes come from farland.js. One material for all of it, two meshes: the land (seen when one looks inland) and the coast with the islets (stands in the mirror of the sea as well). Smoke is a third, tiny one.
// Trees are pictures of the game's own pines and bushes (gx_far_trees: colour above, which way the leaves look below, see sources/scenery/far_trees) on cards that turn to the eye, so a wood keeps its ragged outline against the sky.
import * as THREE from '../lib/three.js';
import { ENV, GFX, LIGHT, LITE, envUniforms, every, mirrored } from './core.js';
import { AREA, H, fbm, lerp, seeded, sstep } from './terrain.js';
import { HEART, REACH, farHeight, outside, shoreAt, woods } from './farland.js';

const TAU = Math.PI * 2, num = v => Number(v).toFixed(5);
// what a corner belongs to (first number of `what`): ground, wall of a house, roof, window, sail, hull; from TREE on the picture of a tree
const GROUND = 0, WALL = 1, ROOF = 2, WINDOW = 3, SAIL = 4, HULL = 5, TREE = 8;
class Mesh {
  constructor() { this.p = []; this.n = []; this.c = []; this.w = []; this.i = []; }
  get size() { return this.p.length / 3; }
  add(x, y, z, nx, ny, nz, what, card = [0, 0, 0, 0]) { this.p.push(x, y, z); this.n.push(nx, ny, nz); this.w.push(...what); this.c.push(...card); return this.size - 1; }
  quad(a, b, c, d) { this.i.push(a, b, c, b, d, c); }
  // a flat piece with its own corners, seen from both sides
  face(P, what) { const [a, b, c] = P, u = b.map((v, i) => v - a[i]), w = c.map((v, i) => v - a[i]), n = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]], l = Math.hypot(...n) || 1, k = P.map(q => this.add(...q, n[0] / l, n[1] / l, n[2] / l, what)); this.i.push(k[0], k[1], k[2]); if (k[3] !== undefined) this.i.push(k[0], k[2], k[3]); }
  tree(x, y, z, wide, high, picture, tint, chance, n = [0, 1, 0]) { const w = [TREE + picture, tint, chance, 0], k = [[-1, 0], [1, 0], [-1, 1], [1, 1]].map(([a, b]) => this.add(x, y, z, ...n, w, [a, b, wide, high])); this.quad(k[0], k[1], k[2], k[3]); }
  geometry() { const g = new THREE.BufferGeometry(); for (const [k, a, s] of [['position', this.p, 3], ['normal', this.n, 3], ['card', this.c, 4], ['what', this.w, 4]]) g.setAttribute(k, new THREE.Float32BufferAttribute(a, s)); g.setIndex(this.i); g.computeBoundingBox(); g.computeBoundingSphere(); g.boundingSphere.radius += 20; return g; }
}

/* ================= land ================= */
// Rings round the middle of the game's land. The first ones follow its edge, so both fit together without a gap; further out they become circles, close together only where Sa Talaiassa stands
const RINGS = LITE ? [-9, 0, 10, 24, 44, 70, 104, 148, 200, 262, 336, 424, 530, 660, 820, 960, 1090, 1230, 1420, 1700, 2200, REACH] : [-9, 0, 8, 19, 33, 50, 70, 94, 122, 154, 190, 232, 280, 334, 396, 466, 546, 636, 740, 850, 950, 1040, 1130, 1220, 1320, 1450, 1690, 2050, 2550, REACH], RAYS = LITE ? 300 : 400;
function edgeOf(a) {      // how far it is from the middle to the edge of AREA in this direction
  const c = Math.cos(a), s = Math.sin(a), tx = c > 0 ? (AREA.x1 - HEART[0]) / c : c < 0 ? (AREA.x0 - HEART[0]) / c : 1e9, tz = s > 0 ? (AREA.z1 - HEART[1]) / s : s < 0 ? (AREA.z0 - HEART[1]) / s : 1e9; return Math.min(tx, tz);
}
function landRings() {
  // the rays stand closer together in the direction of the corners, where they meet the edge at a flat angle
  const m = RINGS.length, P = new Float32Array(RAYS * m * 3), N = new Float32Array(RAYS * m * 3), W = new Float32Array(RAYS * m * 4), id = (i, j) => (i + RAYS) % RAYS * m + j;
  for (let i = 0; i < RAYS; i++) { const a = i / RAYS * TAU, c = Math.cos(a), s = Math.sin(a), e = edgeOf(a); for (let j = 0; j < m; j++) { const r = lerp(e, 235, sstep(80, 700, RINGS[j])) + RINGS[j], x = HEART[0] + c * r, z = HEART[1] + s * r, k = id(i, j) * 3; P[k] = x; P[k + 2] = z; P[k + 1] = j === 0 ? H(x, z) - 1.6 : j === 1 ? H(x, z) - .12 : farHeight(x, z); } }
  for (let i = 0; i < RAYS; i++) for (let j = 0; j < m; j++) { const a = id(i, Math.max(j - 1, j > 1 ? 1 : 0)) * 3, b = id(i, Math.min(j + 1, m - 1)) * 3, c = id(i - 1, j) * 3, d = id(i + 1, j) * 3, k = id(i, j), u = [P[b] - P[a], P[b + 1] - P[a + 1], P[b + 2] - P[a + 2]], v = [P[d] - P[c], P[d + 1] - P[c + 1], P[d + 2] - P[c + 2]], n = [v[1] * u[2] - v[2] * u[1], v[2] * u[0] - v[0] * u[2], v[0] * u[1] - v[1] * u[0]], l = Math.hypot(...n) * (n[1] < 0 ? -1 : 1);
    N.set(n.map(q => q / l), k * 3); const x = P[k * 3], z = P[k * 3 + 2], y = P[k * 3 + 1], out = Math.max(outside(x, z), 0);
    W.set([GROUND, woods(x, z, out) * sstep(1, 9, y), sstep(120, 0, out), farms(x, z) * sstep(.80, .93, n[1] / l)], k * 4); }
  return { P, N, W, m, id };
}
// open country round the farms: terraces with almonds and corn, there no wood grows
const FARMS = [[250, 420, 95], [-150, 760, 120], [420, 610, 110], [-420, 690, 110], [560, 330, 80], [760, 560, 110], [-640, 560, 90]];
const farms = (x, z) => { let m = 0; for (const [a, b, r] of FARMS) m = Math.max(m, sstep(1.25, .45, Math.hypot(x - a, z - b) / r + .35 * fbm(x * .012, z * .012, 2))); return m; };

function buildShapes() {
  const inland = new Mesh(), coast = new Mesh(), { P, N, W, m, id } = landRings(), map = [new Map(), new Map()], R = seeded(475), y = k => P[k * 3 + 1];
  const take = (g, s, k) => { let v = map[s].get(k); if (v === undefined) { v = g.add(P[k * 3], P[k * 3 + 1], P[k * 3 + 2], N[k * 3], N[k * 3 + 1], N[k * 3 + 2], W.subarray(k * 4, k * 4 + 4)); map[s].set(k, v); } return v; };
  const cells = []; for (let i = 0; i < RAYS; i++) for (let j = 0; j < m - 1; j++) {
    const a = id(i, j), b = id(i + 1, j), c = id(i, j + 1), d = id(i + 1, j + 1), top = Math.max(y(a), y(b), y(c), y(d)); if (top < -1.5) continue;
    // what stands at the sea goes into the mirror: the capes left and right of the bay
    const x = (P[a * 3] + P[d * 3]) / 2, z = (P[a * 3 + 2] + P[d * 3 + 2]) / 2, s = x > AREA.x1 && z < 260 && x < 1000 || x < AREA.x0 && z < 120 ? 1 : 0, g = s ? coast : inland, [A, B, C, D] = [a, b, c, d].map(k => take(g, s, k));
    if (Math.abs(y(a) - y(d)) < Math.abs(y(b) - y(c))) g.i.push(A, D, C, A, B, D); else g.i.push(A, B, C, B, D, C); if (j > 0 && top > 4) cells.push([a, b, c, d, g, x, z]);
  }
  /* ---------- trees ---------- */
  // near the edge every tree stands alone, as thick as in the land of the game; further out one card is a whole piece of wood
  for (const [a, b, c, d, g, x, z] of cells) {
    const out = outside(x, z), far = sstep(130, 420, out), w = (W[a * 4 + 1] + W[d * 4 + 1]) / 2, f = (W[a * 4 + 3] + W[d * 4 + 3]) / 2, area = Math.abs((P[d * 3] - P[a * 3]) * (P[c * 3 + 2] - P[b * 3 + 2]) - (P[c * 3] - P[b * 3]) * (P[d * 3 + 2] - P[a * 3 + 2])) / 2, steep = 1 - (N[a * 3 + 1] + N[d * 3 + 1]) / 2;
    // on a crest the outline of the wood is seen against what lies behind it: there most trees stand
    const j = a % m, in_ = id(a / m | 0, Math.max(j - 2, 1)), out_ = id(a / m | 0, Math.min(j + 3, m - 1)), crest = sstep(.2, 6, y(a) - (y(in_) + y(out_)) / 2 - .02 * area ** .5);
    const each = lerp(34, 105, far) * lerp(1, 6, sstep(420, 1100, out)) * lerp(1.3, .5, crest) * (LITE ? 2.1 : 1.3), grove = sstep(-.12, .20, fbm(x * .013 + 9, z * .013 - 4, 2) + .30 * (w - .5)); let n = area / each * w * (.26 + 1.4 * grove) * (1 - .75 * f) * sstep(.42, .2, steep) * (out > 1700 ? 0 : 1); n = Math.min(n, 12); n = Math.floor(n) + (R() < n % 1 ? 1 : 0);
    const spot = (what) => { const u = R(), v = R(), q = [0, 1, 2].map(o => lerp(lerp(P[a * 3 + o], P[b * 3 + o], u), lerp(P[c * 3 + o], P[d * 3 + o], u), v)), nn = [N[a * 3], N[a * 3 + 1], N[a * 3 + 2]]; if (q[1] < 2.5) return; what(q, nn, R(), R()); };
    for (let k = 0; k < n; k++) spot(([px, py, pz], nn, s, t) => { if (R() < far) { const size = (13 + 9 * s) * (1 - .3 * sstep(700, 1300, out)); g.tree(px, py - 1.4, pz, size * .56, size * .92, 4, R(), t, nn); } else { const size = 5.4 + 4 * s; g.tree(px, py - .15, pz, size * .54, size * 1.08, R() * 4 | 0, R(), t, nn); } });
    if (out < 190 && !LITE || out < 90) { let q = area / lerp(46, 150, out / 190) * (.35 + .5 * w) * sstep(.5, .25, steep); q = Math.min(Math.floor(q) + (R() < q % 1 ? 1 : 0), 7); for (let k = 0; k < q; k++) spot(([px, py, pz], nn, s, t) => { const size = 1.1 + 1.9 * s * s; g.tree(px, py - .12, pz, size * 1.05, size * 1.5, t < .55 ? 6 : 7, R(), t, nn); }); }
    if (f > .3 && out < 900) { let q = area / 210 * f / (LITE ? 2 : 1); q = Math.min(Math.floor(q) + (R() < q % 1 ? 1 : 0), 4); for (let k = 0; k < q; k++) spot(([px, py, pz], nn, s, t) => { const size = 3.4 + 2 * s; g.tree(px, py - .1, pz, size * .62, size * 1.0, 5, R(), t, nn); }); }
  }
  buildHouses(inland); islets(coast); sails(coast);
  return { inland, coast };
}
/* ---------- a church and farms ---------- */
export const CHURCH = [196, 566];      // on the back of the first ridge, seen from the lookouts, the tower and the boat
function buildHouses(g) {
  const box = (x, y, z, w, h, d, turn, kind = WALL, tone = 0) => { const c = Math.cos(turn), s = Math.sin(turn), at = (a, b, e) => [x + a * w * c + e * d * s, y + b * h, z - a * w * s + e * d * c], P = [at(-1, 0, -1), at(1, 0, -1), at(1, 0, 1), at(-1, 0, 1), at(-1, 1, -1), at(1, 1, -1), at(1, 1, 1), at(-1, 1, 1)], k = [kind, tone, 0, 0]; g.face([P[1], P[0], P[4], P[5]], k); g.face([P[2], P[1], P[5], P[6]], k); g.face([P[3], P[2], P[6], P[7]], k); g.face([P[0], P[3], P[7], P[4]], k); g.face([P[7], P[6], P[5], P[4]], [ROOF, tone, 0, 0]); return at; };
  const window_ = (at, a, b, w, h, out = 1.02) => g.face([at(a + w, b, -out), at(a - w, b, -out), at(a - w, b + h, -out), at(a + w, b + h, -out)], [WINDOW, 0, 0, 0]);
  // the church: a plain white nave, two chapels, a wall for the bell above the door. It looks at the sea
  { const [x, z] = CHURCH, y = farHeight(x, z) - 1.5, t = .2, at = box(x, y, z, 5.2, 11.5, 11, t); box(x + 7 * Math.cos(t), y, z - 7 * Math.sin(t) + 2, 2.4, 6.5, 5, t); box(x - 7 * Math.cos(t), y, z + 7 * Math.sin(t) + 2, 2.4, 6.5, 5, t); const q = at(0, 1, -.93); box(q[0], q[1], q[2], 2.2, 4.4, .7, t); box(q[0], q[1] + 4.4, q[2], 1.1, 1.5, .7, t); window_(at, 0, 0, .24, .36, 1.03); window_(at, 0, .62, .1, .12, 1.03); for (const [a, b, h] of [[-13, 4, 11], [-15.5, 8, 9.5], [13.5, 7, 10.5]]) g.tree(x + a, y + .8, z + b, h * .17, h, 0, .1, .2); }
  // farms: white cubes of different height, one of them with a dark door
  const R = seeded(1712); for (const [fx, fz] of [...FARMS.map(f => [f[0] + 14, f[1] - 22]), [150, 500], [262, 545], [-60, 640], [336, 560], [700, 420], [-300, 560]]) { const y = farHeight(fx, fz) - 1.2, t = R() * .8 - .4, at = box(fx, y, fz, 4.6, 4.8 + R(), 3.6, t); box(fx + 6.6 * Math.cos(t), y, fz - 6.6 * Math.sin(t) + 1, 3, 6.4 + 1.5 * R(), 3, t, WALL, .4); if (R() > .4) box(fx - 6.2 * Math.cos(t), y, fz + 6.2 * Math.sin(t), 2.4, 3.6, 2.6, t, WALL, .8); window_(at, .1, 0, .2, .55); window_(at, -.55, .45, .12, .2); }
}
/* ---------- out at sea ---------- */
// middle x, z, half length, half width, height, turn. The Bledes: low, pale and bare. Formentera: a long flat line that ends in the high plain of La Mola
const ISLETS = [[-1540, -700, 150, 70, 36, .3], [-1790, -560, 105, 52, 21, -.2], [-1430, -880, 60, 38, 24, .6], [-2060, -760, 190, 80, 46, .1], [-1270, -770, 30, 20, 11, 0]];
function islets(g) {
  for (const [x, z, a, b, h, t] of ISLETS) { const n = 34, rows = [[1.03, -2], [1, 1.2], [.93, .42 * h], [.72, .80 * h], [.38, h], [0, h * .96]], o = g.size, c = Math.cos(t), s = Math.sin(t); rows.forEach(([r, y], j) => { for (let i = 0; i < n; i++) { const q = i / n * TAU, k = r * (.82 + .36 * fbm(Math.cos(q) * 1.5 + x, Math.sin(q) * 1.5, 3)), u = Math.cos(q) * k * a, v = Math.sin(q) * k * b, up = j < 2 ? y : y * (.75 + .5 * fbm(u * .02 + x, v * .02, 3) + .3 * Math.cos(q)); const l = Math.hypot(u / a, .75, v / b); g.add(x + u * c - v * s, up, z + u * s + v * c, (u / a * c - v / b * s) / l * (j > 3 ? .5 : 1), j > 3 ? .85 : .4, (u / a * s + v / b * c) / l * (j > 3 ? .5 : 1), [GROUND, .05 + .12 * (j > 2), 0, 0]); } });
    for (let j = 0; j < rows.length - 1; j++) for (let i = 0; i < n; i++) { const p = o + j * n + i, q = o + j * n + (i + 1) % n; g.i.push(p, p + n, q, q, p + n, q + n); } }
  // Formentera: x, z of the near shore, height
  const L = [[1560, -5150, 0], [1700, -5080, 16], [1950, -5000, 26], [2200, -4940, 20], [2450, -4860, 15], [2750, -4740, 13], [3050, -4600, 17], [3280, -4480, 34], [3420, -4400, 84], [3560, -4310, 108], [3760, -4190, 112], [3940, -4080, 104], [4060, -4000, 46], [4120, -3960, 0]], o = g.size, n = 90;
  for (let i = 0; i <= n; i++) { const f = i / n * (L.length - 1), k = Math.min(L.length - 2, f | 0), u = f - k, q = [0, 1, 2].map(c => lerp(L[k][c], L[k + 1][c], c === 2 ? sstep(0, 1, u) : u)), y = q[2] * (.9 + .24 * fbm(i * .23, 3, 3)); for (const [d, v] of [[0, -2], [30, y * .55], [150, y]]) g.add(q[0] + d * .5, v, q[1] - d, -.45, .5, .74, [GROUND, v > 5 ? .5 : .15, 0, 0]); if (i) { const p = o + i * 3; for (const c of [0, 1]) g.i.push(p - 3 + c, p + c, p - 2 + c, p + c, p + 1 + c, p - 2 + c); } }
}
// sails far out: [x, z, height, direction]. Lateen sails, one ship with three masts on its way to the salt pans
const SAILS = [[-330, -660, 15, .5], [430, -720, 15, -.7], [900, -760, 12, .9], [-1300, -560, 13, -.3], [1500, -1500, 14, .4]];
function sails(g) {
  const boat = (x, z, h, t, n) => { const c = Math.cos(t), s = Math.sin(t), w = [x, z, n], at = (a, y, b = 0) => [x + a * c - b * s, y, z + a * s + b * c], tag = k => [k, w[2], 0, 0], long = h * .52;
    g.face([at(-long, .1), at(long * .9, .1), at(long * 1.15, h * .15), at(-long * 1.05, h * .12)], tag(HULL)); g.face([at(-long, .1, 1.5), at(long * .9, .1, 1.5), at(long * 1.15, h * .15), at(-long * 1.05, h * .12)], tag(HULL));
    g.face([at(-long * .78, h * .30, .4), at(long * .62, h * .17, -.3), at(-long * .12, h * 1.02, .8)], tag(SAIL)); };
  SAILS.forEach(([x, z, h, t], i) => boat(x, z, h, t, i));
  { const x = 520, z = -1750, h = 34, t = .16, c = Math.cos(t), s = Math.sin(t), at = (a, y, b = 0) => [x + a * c - b * s, y, z + a * s + b * c], S = [SAIL, 5, 0, 0]; g.face([at(-19, .1), at(18, .1), at(22, 5.5), at(-21, 7)], [HULL, 5, 0, 0]); for (const [m, k, u] of [[-13, .74, 5.2], [-1, 1, 7], [11, .86, 6.2]]) { g.face([at(m - u, h * .24 * k, 1), at(m + u, h * .24 * k, -1), at(m + u * .86, h * .58 * k), at(m - u * .86, h * .58 * k)], S); g.face([at(m - u * .8, h * .61 * k), at(m + u * .8, h * .61 * k), at(m + u * .5, h * .95 * k), at(m - u * .5, h * .95 * k)], S); } g.face([at(15, h * .2), at(25, h * .24), at(13, h * .62)], S); }
}

/* ================= picture ================= */
const VERTEX = `#include <common>
#include <fog_pars_vertex>
attribute vec4 card, what; varying vec4 vWhat, vLeaf; varying vec3 vN; varying vec2 vC;
void main() {
  vec3 p = position; vWhat = what; vN = normal; vLeaf = vec4( 0. ); vC = vec2( 0. );
  if ( what.x > ${num(TREE - .5)} ) {      // a tree: the card stands upright and turns to the eye
    vec2 to = cameraPosition.xz - p.xz; to /= max( length( to ), .1 ); float flip = what.z > .5 ? -1. : 1., size = .86 + .28 * fract( what.z * 7.3 ), k = what.x - ${num(TREE)}; p.xz += vec2( to.y, -to.x ) * card.x * card.z * size; p.y += card.y * card.w * size;
    vC = vec2( ( mod( k, 4. ) + .5 + card.x * flip * .486 ) * .25, 1. - ( floor( k * .25 + .01 ) + 1. - .014 - card.y * .97 ) * .25 ); vLeaf = vec4( to, flip, card.y );
  } else if ( what.x > ${num(SAIL - .5)} ) {      // boats: they cross very slowly, in a storm they stay at home
    float i = what.y; p.x += ( i > 4.5 ? 260. : 170. ) * sin( E_TIME * .0041 + i * 1.9 ); p.y += .5 * E_WAVES * sin( mod( E_TIME * .6, 6.2831853 ) + i ); if ( E_STORM > .35 || E_NIGHT > .8 && i < 4.5 ) p.y -= 80.;
  }
  vec4 mvPosition = modelViewMatrix * vec4( p, 1. ); gl_Position = projectionMatrix * mvPosition;
  #include <fog_vertex>
}`;
const FRAGMENT = `#include <common>
#include <fog_pars_fragment>
uniform sampler2D uTrees; uniform sampler2DArray uRelief, uPaint; uniform vec3 uSun, uSunAt, uSky, uGround; uniform float uSoft; varying vec4 vWhat, vLeaf; varying vec3 vN; varying vec2 vC;
// a scan of the ground, sharp only where it is needed
vec4 scan( sampler2DArray t, vec2 q, float layer, float px, float metres ) { return textureLod( t, vec3( q / metres, layer ), max( log2( px / metres * float( textureSize( t, 0 ).x ) ), 0. ) ); }
void main() {
  vec3 N = normalize( vN ), col, light; float eye = distance( cameraPosition, vWpos ), y = vWpos.y, alpha = 1., kind = vWhat.x, px = max( length( dFdx( vWpos ) ), length( dFdy( vWpos ) ) ), cloud = envCloud( vWpos ), day = 1. - E_NIGHT; vec3 S = uSunAt, sun = uSun * cloud * mix( 1., .7, E_NIGHT ), glow = vec3( 0. );
  if ( kind > ${num(TREE - .5)} ) {
    vec2 d = fwidth( vC ) * vec2( textureSize( uTrees, 0 ) ); float small = log2( max( max( d.x, d.y ), 1. ) ); vec4 s = texture2D( uTrees, vC ), m = texture2D( uTrees, vC - vec2( 0., .5 ) ); alpha = s.a * ( 1. + .22 * small );
    if ( alpha < mix( .45, .06, uSoft ) ) discard; alpha = mix( 1., clamp( ( alpha - .45 ) / max( fwidth( alpha ), .001 ) + .5, 0., 1. ), uSoft );
    vec2 q = m.xy * 2. - 1.; q.x *= vLeaf.z; vec3 n = normalize( vec3( vLeaf.y, 0., -vLeaf.x ) * q.x + vec3( 0., q.y, 0. ) + vec3( vLeaf.x, 0., vLeaf.y ) * sqrt( max( 1. - dot( q, q ), .04 ) ) );
    n = normalize( mix( n, vec3( vLeaf.x, .55, vLeaf.y ), .65 * smoothstep( 250., 800., eye ) ) );      // far away a crown is a soft round spot, not a ball with a dark rim
    col = pow( s.rgb, vec3( 2.2 ) ) * mix( vec3( 1.22, 1.32, 1.24 ), vec3( 1.78, 1.58, 1.10 ), vWhat.y ) * ( .84 + .32 * fract( vWhat.z * 9.1 ) );
    // a tree on the dark side of a hill gets no sun, however well it stands
    float open_ = m.z * 1.25 * mix( .62, 1., smoothstep( .0, .55, vLeaf.w ) ), hill = smoothstep( -.10, .16, dot( N, S ) ), face = dot( n, S ), through = max( - face, 0. ) * .5 + .12;
    light = sun * hill * mix( .35, 1., smoothstep( .10, .50, m.z ) ) * ( max( face, 0. ) * .92 + through * ( .3 + 2.4 * col.g ) ) + mix( uGround * .55, uSky, clamp( n.y * .5 + .5, 0., 1. ) ) * open_ * 1.1; N = n;
  } else if ( kind > .5 ) {
    bool ship = kind > ${num(SAIL - .5)}, sail = ship && kind < ${num(SAIL + .5)}; N *= dot( N, cameraPosition - vWpos ) < 0. ? -1. : 1.; float dirt = texture2D( uNoise, vWpos.xy * .11 + vWpos.z * .07 ).r;
    col = sail ? mix( vec3( .60, .50, .37 ), vec3( .40, .19, .11 ), step( .5, fract( vWhat.y * .5 + .1 ) ) * step( vWhat.y, 4.5 ) ) : ship ? vec3( .10, .075, .055 ) : kind < 1.5 ? vec3( .80, .77, .71 ) * ( .80 + .30 * dirt ) * ( 1. - .1 * vWhat.y ) : kind < 2.5 ? vec3( .52, .42, .33 ) : vec3( .05, .04, .035 );
    float through = sail ? .45 : 0.; light = sun * ( max( dot( N, S ), 0. ) + through * max( - dot( N, S ), 0. ) ) + mix( uGround, uSky, .5 + .5 * N.y ); if ( kind > 2.5 && ! ship ) glow = vec3( 1.5, .62, .16 ) * smoothstep( .3, .8, E_NIGHT ) * 1.2;      // somebody is still awake
  } else {
    vec2 xz = vWpos.xz; vec4 a = texture2D( uNoise, xz * .0031 ), b = texture2D( uNoise, xz * .0127 + .37 ), c = texture2D( uNoise, xz * .053 + .11 ); float fine = smoothstep( 5., .6, px ), near_ = smoothstep( 1.4, .15, px );
    // slopes: gullies and humps too small for the mesh
    vec2 e = vec2( .004, 0. ), g = vec2( texture2D( uNoise, xz * .0127 + .37 + e ).r - b.r, texture2D( uNoise, xz * .0127 + .37 + e.yx ).r - b.r ) * 5.; vec3 n = normalize( N - vec3( g.x, 0., g.y ) * smoothstep( 16., 3., px ) );
    float wood = smoothstep( .22, .74, vWhat.y * 1.05 + ( b.r - .5 ) * .8 + ( c.r - .5 ) * .9 * fine + ( c.g - .5 ) * .4 * fine ), rock = smoothstep( .80, .62, N.y + ( b.g - .5 ) * .22 + .12 * smoothstep( 60., 110., y ) + .28 * smoothstep( 90., 170., y ) ), field = smoothstep( .35, .65, vWhat.w + ( b.r - .5 ) * .5 ) * ( 1. - rock );
    // bare ground as in the land of the game: grey limestone, dry pale soil, a veil of low herbs
    vec3 soil = mix( vec3( .315, .262, .185 ), vec3( .43, .385, .305 ), smoothstep( .35, .7, b.r + .3 * c.g - .15 ) ), stone = mix( vec3( .34, .325, .295 ), vec3( .56, .53, .475 ), smoothstep( .25, .75, c.r * .6 + b.g * .4 ) ), herb = mix( vec3( .125, .135, .062 ), vec3( .30, .265, .14 ), clamp( c.r * 1.5 - .3 + a.r - .5, 0., 1. ) );
    if ( near_ > 0. ) { vec4 r = scan( uRelief, xz, 2., px, 5.2 ), q = scan( uPaint, xz, 2., px, 5.2 ), r4 = scan( uRelief, xz, 4., px, 5.2 ), q4 = scan( uPaint, xz, 4., px, 5.2 ); soil = mix( soil, q.rgb * q.rgb * 1.05, near_ * .8 ); stone = mix( stone, q4.rgb * q4.rgb * 1.05, near_ * .8 ); n = normalize( n - vec3( mix( r.xy, r4.xy, rock ) - .5, 0. ).xzy * 2.2 * near_ ); }
    if ( rock > .01 ) { bool side = abs( N.x ) > abs( N.z ); float u = side ? vWpos.z : vWpos.x, bed = texture2D( uNoise, vec2( u * .0021, y * .045 + u * .004 ) ).r, crack = texture2D( uNoise, vec2( u * .043, y * .011 ) ).g; stone *= .60 + .75 * bed; stone = mix( stone, stone * vec3( 1.16, .90, .70 ), smoothstep( .5, .66, a.g ) * .5 ); stone *= 1. - .45 * smoothstep( .48, .32, crack ); }
    col = mix( soil, stone, max( rock, smoothstep( .60, .74, b.g + .25 * c.r - .1 ) * .75 ) ); col = mix( col, herb, ( 1. - rock ) * mix( .62, .90, a.g ) );
    { vec4 d = texture2D( uNoise, xz * .037 + ( b.rg - .5 ) * .2 ); col = mix( col, mix( vec3( .066, .080, .038 ), vec3( .150, .150, .078 ), d.b ) * ( .6 + .8 * c.r ), smoothstep( .36, .60, d.g * .6 + d.r * .4 + ( b.g - .5 ) * .3 + .10 * vWhat.y ) * mix( .9, .5, rock ) * ( 1. - field ) ); }      // the same low scrub as in the land of the game
    // terraces: walls that follow the height, pale stubble between them, red earth where it is ploughed
    if ( field > .01 ) { float t = y * .36 + b.r * 1.2, w = fract( t ), l = smoothstep( .5, .1, fwidth( t ) ) * smoothstep( .14, .05, abs( w - .5 ) ), h = fract( sin( floor( t ) * 12.99 ) * 437.5 ); col = mix( col, mix( mix( vec3( .47, .40, .245 ), vec3( .36, .235, .150 ), step( .62, h ) ), vec3( .30, .30, .15 ), step( h, .25 ) ) * ( .85 + .3 * c.r ), field * .85 ); col = mix( col, vec3( .30, .28, .245 ) * ( .7 + .6 * c.g ), l * field * .8 ); }
    // woods seen from far: crowns with dark gaps between them. The gaps close up where the crowns get smaller than a pixel
    float crown = mix( .5, texture2D( uNoise, xz * .075 + a.rg * .4 ).g, smoothstep( 9., 1.5, px ) ), leaf = smoothstep( .30, .62, crown + .1 * ( c.r - .5 ) ); vec3 pine = mix( vec3( .026, .033, .017 ), mix( vec3( .084, .098, .046 ), vec3( .120, .122, .058 ), a.b ), leaf ); col = mix( col, pine, wood * ( 1. - rock * .85 ) * ( 1. - field ) * smoothstep( 25., 130., eye ) ); n = normalize( n + vec3( crown - .5, 0., .5 - crown ) * .5 * wood );
    float shut = mix( 1., .45 + .75 * leaf, wood * ( 1. - field ) );
    // the foot in the sea: dark and wet, a pale line of foam in front of it
    float wash = texture2D( uNoise, vec2( u_( xz ) * .021, E_TIME * .013 ) ).r, wet_ = smoothstep( 3.2, .8, y + wash * 2. ); col *= mix( vec3( 1. ), vec3( .42, .40, .39 ), wet_ ) * ( 1. - .34 * E_WET );
    light = sun * max( dot( n, S ), 0. ) * smoothstep( -.05, .12, dot( N, S ) ) * mix( 1., .5 + .5 * leaf, wood ) + mix( uGround, uSky, .5 + .5 * n.y ) * shut + sun * vec3( .070, .062, .050 ) * day; col = mix( col, vec3( .74, .76, .78 ), smoothstep( 1.5 + 2.5 * E_WAVES, .3, y + wash * 1.6 ) * step( N.y, .97 ) * .7 );
  }
  if ( E_NIGHT > 0. ) col = mix( col, dot( col, vec3( .3, .55, .15 ) ) * vec3( .78, 1., 1.3 ), .65 * E_NIGHT );
  col = col * ( light + E_FLASH * vec3( .75, .82, 1. ) * .8 ) + glow;
  // more air than in the near land, and a shade darker than the sky behind it, as mountains are: row after row paler and bluer. In the morning and in the evening haze lies in the valleys, so every ridge rises out of the one before it. Clear air alone never swallows a far coast altogether, mist and rain do
  float more = max( eye - 260., 0. ), low = exp( - max( y - 26., 0. ) * .030 ) * step( .5, 1. - step( vWpos.z, 160. ) ), fair = ( eye + 190. ) * E_FOGD * exp( -.0032 * ( max( cameraPosition.y, 0. ) + max( y, 0. ) ) ) + more * E_FOGD * mix( .50, .22, smoothstep( 500., 2600., eye ) ), t = max( envHaze( vWpos ) - ( eye + 190. ) * E_FOGD * exp( -.0032 * ( max( cameraPosition.y, 0. ) + max( y, 0. ) ) ), 0. ) + 1.35 * ( 1. - exp( - fair / 1.35 ) ) + low * smoothstep( 180., 900., eye ) * ( .10 + .36 * E_GILD * ( 1. - E_NIGHT ) ); vec3 clear = exp( - t * vec3( .80, 1., 1.22 ) ), to = normalize( vWpos - cameraPosition );
  gl_FragColor = vec4( mix( envVeil( vec3( to.x, min( to.y, .035 + .05 * E_GILD + min( 6. * E_MIST, .2 ) ), to.z ) ) * mix( vec3( 1. ), vec3( .80, .86, .93 ), smoothstep( 300., 1500., eye ) * smoothstep( .012, .06, to.y ) ), col, clear ), alpha );
  #undef USE_FOG
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`.replace('void main() {\n  vec3 N = normalize', 'float u_( vec2 q ) { return q.x + q.y * .6; }\nvoid main() {\n  vec3 N = normalize');

/* ================= smoke ================= */
// thin smoke over two farms and over the clearing of the charcoal burners. foot x, z, how high it climbs, width
const FIRES = [[266, 398, 60, 4.6], [-120, 742, 90, 7], [575, 306, 62, 5]];
function buildSmoke(shared) {
  const P = [], C = [], I = [], n = 14; FIRES.forEach(([x, z, h, w], k) => { const y = farHeight(x, z) + 5; for (let i = 0; i <= n; i++) for (const s of [-1, 1]) { P.push(x, y, z); C.push(s, i / n, h, w + k * 100); if (i && s > 0) { const o = P.length / 3; I.push(o - 4, o - 3, o - 2, o - 3, o - 1, o - 2); } } });
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('puff', new THREE.Float32BufferAttribute(C, 4)); g.setIndex(I); g.computeBoundingSphere(); g.boundingSphere.radius += 140;
  const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ name: 'smoke far away', fog: true, transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: envUniforms(shared), vertexShader: `#include <common>
#include <fog_pars_vertex>
attribute vec4 puff; varying vec3 vP;
void main() {
  float w = mod( puff.w, 100. ), id = floor( puff.w / 100. ), t = puff.y; vec3 p = position; vec2 to = normalize( cameraPosition.xz - p.xz );
  // rises, then the wind takes it along
  float lean = ( .55 + 1.6 * E_WIND ) * t * ( .35 + t ) * puff.z; p.y += puff.z * t * ( 1. - .35 * min( E_WIND, 1. ) * t ); p.xz += vec2( E_WINDX, E_WINDZ ) * lean + vec2( to.y, -to.x ) * ( puff.x * w * ( .16 + 1.5 * t ) + w * .8 * t * sin( t * 9. + id * 2. - mod( E_TIME * .35, 6.2831853 ) ) );
  vP = vec3( puff.x, t, id ); vec4 mvPosition = modelViewMatrix * vec4( p, 1. ); gl_Position = projectionMatrix * mvPosition;
  #include <fog_vertex>
}`, fragmentShader: `#include <common>
#include <fog_pars_fragment>
uniform vec3 uSun, uSky; varying vec3 vP;
void main() {
  float n = texture2D( uNoise, vec2( vP.x * .10 + vP.z * .3, vP.y * .55 - mod( E_TIME * .011, 1. ) ) ).r, a = ( 1. - vP.x * vP.x ) * smoothstep( 0., .10, vP.y ) * smoothstep( 1., .15, vP.y ) * smoothstep( .28, .72, n + .18 ) * .34 * ( 1. - .8 * E_RAIN ) * smoothstep( 1.1, .7, E_WIND ); vec3 col = vec3( .62, .64, .68 ) * ( uSky * 1.1 + uSun * .34 * ( 1. - E_NIGHT ) );
  gl_FragColor = vec4( envAir( col, vWpos ), a );
  #undef USE_FOG
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}` })); m.renderOrder = 10; m.name = 'far smoke'; return m;
}

/* ================= together ================= */
export function buildFaraway(world, tex) {
  const { inland, coast } = buildShapes(), col = () => ({ value: new THREE.Color() }), trees = new THREE.TextureLoader().load(`assets/gx_far_trees${LITE ? '_m' : ''}.webp`); trees.colorSpace = THREE.NoColorSpace; trees.anisotropy = LITE ? 2 : 4;
  const light = { uSun: col(), uSunAt: { value: new THREE.Vector3(0, 1, 0) }, uSky: col(), uGround: col() }, mat = new THREE.ShaderMaterial({ name: 'far away', uniforms: envUniforms({ ...light, uTrees: { value: trees }, uRelief: { value: tex.relief }, uPaint: { value: tex.paint }, uSoft: { value: 0 } }), vertexShader: VERTEX, fragmentShader: FRAGMENT, fog: true, side: THREE.DoubleSide });
  const land = new THREE.Mesh(inland.geometry(), mat), shore = mirrored(new THREE.Mesh(coast.geometry(), mat)), smoke = buildSmoke(light); land.name = 'far land'; shore.name = 'far coast'; for (const o of [land, shore, smoke]) { o.matrixAutoUpdate = false; world.add(o); }
  every(() => {      // the same light as on Es Vedra (vedra.js), but from where the sun really stands
    const e = world.environmentIntensity, S = LIGHT.sun, A = LIGHT.hemi, sky = light.uSky.value, low = light.uGround.value; light.uSun.value.copy(S.color).multiplyScalar(S.intensity / Math.PI); low.copy(A.groundColor).multiplyScalar(A.intensity / Math.PI); sky.copy(A.color).multiplyScalar(A.intensity / Math.PI); light.uSunAt.value.copy(S.position).sub(S.target.position).normalize();
    for (const [c, i] of [['r', 0], ['g', 1], ['b', 2]]) sky[c] += e * (ENV.top[i] * .5 + ENV.mid[i] * .2); for (const c of [sky, low]) { const l = c.r * .3 + c.g * .5 + c.b * .2, k = .5 * (1 - ENV.night); c.r += (l * 1.02 - c.r) * k; c.g += (l - c.g) * k; c.b += (l * .97 - c.b) * k; }
  });
  GFX.on(level => { mat.uniforms.uSoft.value = level === 1 ? 0 : 1; mat.alphaToCoverage = level !== 1; mat.needsUpdate = true; });
  return { land, shore, smoke };
}
