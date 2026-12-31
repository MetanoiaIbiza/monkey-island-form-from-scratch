// The spring in the pine wood above the farm: a small whitewashed vault in a bank of rock, a round basin, and a brook that runs down the slope from pool to pool. What one does there is in places/spring.js.
// Space of the place: x to the right as one looks at the house, z out of the house towards the viewer, y 0 on the ground in front of it.
// `run` says how far the water has come (metres of its way, see WAY), `fill` how full the basin is. Film and loaded game set only these two numbers.
import * as THREE from '../lib/three.js';
import { ENV, GROUND, LITE, envUniforms } from './core.js';
import { H, SPRING, BROOK, lerp, noise2, onWay, sstep } from './terrain.js';
import { solid, deck } from './solid.js';
import { M, PLAIN, boulder, cloud, crude, mix, tile } from './finds.js';
import { LIMEWORK } from './houses.js';
import { BARK, Batch, CLAY, CORE, CUT, FINE, LIME, R, SHADE, SKINNED, V3, WOOD, geometry, jit, limb, masonry, pick, piece, shade, skinned, sow, tone } from './props.js';

const { sin, cos, abs, min, max, floor, round, sign, PI, sqrt, hypot, atan2, asin, exp } = Math, TAU = PI * 2, clamp = (x, a = 0, b = 1) => x < a ? a : x > b ? b : x;
const { around, wall, chalk, CHALK } = LIMEWORK;

/* ================= measures ================= */
const W2 = 1.42, EAVE = 1.5, APEX = 2.4, RAD = (W2 * W2 + (APEX - EAVE) ** 2) / (2 * (APEX - EAVE)), YC = APEX - RAD, DEPTH = 2.7, roof = x => YC + sqrt(max(0, RAD * RAD - x * x));
const BENCH = [-2.95, 1.6, 1.18], CZ = 1.02, IN = .76, OUT = 1, RIM = .47, LEVEL = .385, NOTCH = .4;                    // the basin: its middle, radius inside and outside, height of rim and water, the place where it runs over (angle)
const LIPZ = .245, LIPY = .69, FALLZ = .47;                                                 // where the water leaves the stone, where it meets the basin
const WAY = { trough: 0, lip: 1, basin: 1.6, spout: 3, brook: 3.4 };                          // metres of the way
const LEAF = '#5d7a3c', DEEP = '#46622f', FRESH = '#7d9a4c', PALE = '#93a860';
const WHITE = tone('#f6efe0'), ALGA = tone('#4b5238'), DAMP = tone('#5c5546'), MOSS = tone('#5f7336'), MOSS2 = tone('#7a8a42'), WET = tone('#4a443a'), SILT = tone('#5b5443'), STONE = tone('#a49a86'), LICHEN = tone('#8f8d78'), PEBBLE = tone('#a59877'), EARTH = tone('#555a35'), RUST = tone('#7d6440');

/* ================= leaves ================= */
// One picture with everything green: 4 x 2 fields (fern, maidenhair, ivy, hanging ivy | mint, moss, rush, arum and hart's tongue). Upper half: relief and light, lower half: outline. It wears the shader of all other leaves
// The smaller copies for the distance are made here: in each of them just as much of every field stays covered as in the picture itself, so leaves neither melt away nor grow into discs
function leafSkin() {
  const W = 1024, N = 512, base = new Uint8Array(W * N * 4); for (let i = 0; i < base.length; i += 4) base[i] = base[i + 1] = base[i + 2] = 128;
  const t = new THREE.DataTexture(base, W, N); t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.anisotropy = 4; t.generateMipmaps = false; for (let w = W, h = N; w >= 1; w >>= 1, h = max(1, h >> 1)) t.mipmaps.push({ data: w === W ? base : new Uint8Array(w * h * 4), width: w, height: h }); t.needsUpdate = true;
  const shrink = () => { const cover = [], scale = new Float32Array(32).fill(1), count = new Uint32Array(256); t.mipmaps.forEach((m, l) => { const { data: d, width: w, height: h } = m, q = 128 >> l; if (l) { const o = t.mipmaps[l - 1], O = o.data; for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) for (let c = 0; c < 4; c++) { const a = (min(o.height - 1, y * 2) * o.width + x * 2) * 4 + c, b = (min(o.height - 1, y * 2 + 1) * o.width + x * 2) * 4 + c; d[(y * w + x) * 4 + c] = (O[a] + O[a + 4] + O[b] + O[b + 4] + 2) >> 2; } }
      if (q < 2) return; for (let f = 0; f < 32; f++) { count.fill(0); const x0 = f % 8 * q, y0 = (f >> 3) * q; for (let y = 0; y < q; y++) for (let x = 0; x < q; x++) count[d[((y0 + y) * w + x0 + x) * 4 + 3]]++; if (!l) { let n = 0; for (let i = 128; i < 256; i++) n += count[i]; cover[f] = n / q / q; } else { let n = 0, i = 255; while (i > 60 && (n += count[i]) < cover[f] * q * q) i--; scale[f] = 128 / i; } if (l) m.scale = scale.slice(); } });
    for (const m of t.mipmaps) { const k = m.scale || (m.width < W ? scale : null), F = m.width / 8; if (k) for (let y = 0; y < m.height; y++) for (let x = 0; x < m.width; x++) { const i = (y * m.width + x) * 4 + 3; m.data[i] = min(255, m.data[i] * k[min(3, floor(y / F)) * 8 + min(7, floor(x / F))]); } } t.needsUpdate = true; };
  const img = new Image(); img.onload = () => { const c = document.createElement('canvas'); c.width = W; c.height = N * 2; const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(img, 0, 0); let p; try { p = g.getImageData(0, 0, W, N * 2).data; } catch (e) { return; }
    for (let i = 0, o = W * N * 4; i < o; i += 4) { base[i] = p[i]; base[i + 1] = p[i + 1]; base[i + 2] = p[i + 2]; base[i + 3] = p[o + i]; } shrink(); };
  img.src = 'assets/gx_spring_leaves.webp'; return t;
}
// These leaves are seen from both sides alike, and their picture is larger than the others
function leafy(own) {
  const m = skinned('thin', {}, own), first = m.onBeforeCompile; m.onBeforeCompile = (s, r) => { first(s, r); s.fragmentShader = s.fragmentShader.replace('#include <normal_fragment_begin>', '#include <normal_fragment_begin>\n  normal = normalize( vNormal ); nonPerturbedNormal = normal;').replace('uniform vec3 uLamp;', 'uniform vec3 uLamp; uniform sampler2D uLeaf;').replace('texture( uSkin, vec3( vSkin.xy, ly_ ) )', 'texture2D( uLeaf, vSkin.xy )').replace('1. + .22 * max(', '1. + 0. * max('); }; m.customProgramCacheKey = () => 'props-spring'; return m;
}
const cell = (i, x0 = 0, x1 = 1, y0 = 0, y1 = 1) => { const u = (i % 4) / 4, v = (i >> 2) / 2, e = .0016; return [u + x0 / 4 + e, v + y0 / 2 + e, u + x1 / 4 - e, v + y1 / 2 - e]; };
const FERN = [cell(0, 0, .5), cell(0, .5, 1)], MAIDEN = cell(1), IVY = cell(2), HANG = [cell(3, 0, .5), cell(3, .5, 1)], MINT = [cell(4, 0, .5), cell(4, .5, 1)], SHOOTS = cell(5, 0, 1, 0, .34), CUSHION = cell(5, 0, 1, .46, 1), RUSH = cell(6), ARUM = cell(7, 0, .5), TONGUE = cell(7, .5, 1);
const GREEN = { skin: 'sprig', rough: .97, vary: .14, su: 1, sv: 1 };

// a leaf that arches: pts run along its middle, side: [x, z] across it. The light on it comes from above
function strip(t, pts, side, w, uv, o = {}) {
  const n = pts.length - 1, l = t.lot() * (o.l || 1), sw = t.sway, id = [];
  pts.forEach((p, i) => { const k = i / n, a = pts[max(0, i - 1)], c = pts[min(n, i + 1)], dx = c[0] - a[0], dy = c[1] - a[1], dz = c[2] - a[2]; let nx = side[1] * dy, ny = side[0] * dz - side[1] * dx, nz = -side[0] * dy; if (o.out) [nx, ny, nz] = o.out; else if (ny < 0) { nx = -nx; ny = -ny; nz = -nz; } const L = hypot(nx, ny, nz) || 1;
    t.sway = sw * k * k; const q = w * (o.wide ? o.wide(k) : 1) / 2, li = l * lerp(o.lo ?? .62, o.hi ?? 1.08, k), v = lerp(uv[1], uv[3], k), lift = o.out ? 0 : .35;
    for (const s of [-1, 1]) id.push(t.v(p[0] + side[0] * q * s, p[1] + (o.fold || 0) * q, p[2] + side[1] * q * s, nx / L + side[0] * s * .25, ny / L + lift, nz / L + side[1] * s * .25, s < 0 ? uv[0] : uv[2], v, li)); });
  t.sway = sw; for (let i = 0; i < n; i++) t.q(id[i * 2], id[i * 2 + 1], id[i * 2 + 3], id[i * 2 + 2]);
}
// an arch from the ground up and over. a: direction, r: how far out, h: how high, d: how far its tip hangs down again
const arch = (x, y, z, a, r, h, d, n = 4) => Array.from({ length: n + 1 }, (_, i) => { const k = i / n; return [x + sin(a) * r * k ** 1.15, y + h * sin(min(1, k * 1.25) * PI / 2) - d * max(0, k - .55) ** 2 * 5, z + cos(a) * r * k ** 1.15]; });
function fern(t, x, y, z, s, o = {}) {
  const n = o.n || 9, from = o.from ?? 0, wide = o.wide ?? TAU;
  for (let i = 0; i < n; i++) { const a = from + (i + .5 + jit(.3)) / n * wide - wide / 2, young = i % 4 === 3, q = s * (.78 + .4 * R()), r = q * (young ? .45 : .82), h = q * (young ? .82 : .52 + .2 * R());
    t.use(GREEN, { tint: pick(young ? [FRESH, PALE] : [LEAF, DEEP, FRESH]), sway: .09, phase: R() }); strip(t, arch(x, y, z, a, r, h, q * (young ? .1 : .34)), [cos(a), -sin(a)], q * .36, pick(FERN), { lo: .5, hi: 1.12, l: o.l }); }
}
// two or three upright cards through one stem. For mint and rush
function tuft(t, x, y, z, w, h, uvs, tints, o = {}) {
  const n = o.n || 2, q = R() * PI; for (let i = 0; i < n; i++) { const a = q + i * PI / n, c = cos(a), s = sin(a), lx = jit(.12) * h, lz = jit(.12) * h; t.use(GREEN, { tint: pick(tints), sway: o.sway ?? .1, phase: R() });
    t.card([x - c * w / 2, y, z + s * w / 2], [c * w, 0, -s * w], [lx, h, lz], [s * .35, .9, c * .35], { uv: pick(uvs), lo: .52, hi: 1.1 }); }
}
// a cushion of moss that lies over a stone
const DIM = ['#4f6230', '#5d7036', '#46572b'];      // moss on wet ground
function cushion(t, x, y, z, rx, rz, h, tints = ['#66793a', '#7b8c45', '#566a33'], o = {}) {
  t.use(GREEN, { tint: pick(tints), rough: .9, vary: .12 }); const a0 = R() * TAU, c = cos(a0), s = sin(a0), [u0, v0, u1, v1] = CUSHION, l = t.lot(), at = [], K = 9, put = (r, a) => { const p = cos(a) * r * rx, q = sin(a) * r * rz, X = x + p * c + q * s, Z = z - p * s + q * c, Y = o.land ? o.land(X, Z) : y; return t.v(X, Y + h * (1 - r * r) - (o.sink ?? .02) * r, Z, (cos(a) * c + sin(a) * s) * r * h / rx * 2, 1, (sin(a) * c - cos(a) * s) * r * h / rz * 2, lerp(u0, u1, .5 + .5 * cos(a) * r), lerp(v0, v1, .5 + .5 * sin(a) * r), l * (1.1 - .3 * r + (r > .9 ? o.rim || 0 : 0))); };
  const mid = put(0, 0); for (const r of [.6, 1]) for (let i = 0; i < K; i++) at.push(put(r, i / K * TAU)); for (let i = 0; i < K; i++) { const j = (i + 1) % K; t.f(mid, at[j], at[i]); t.q(at[i], at[j], at[K + j], at[K + i]); }
}
// a patch of ivy on a surface: p its middle, n where the surface looks to
function ivy(t, p, n, s, l = 1) {
  const L = hypot(...n), [x, y, z] = n.map(e => e / L), up = abs(y) > .8, ux = up ? 1 : z / (hypot(x, z) || 1), uz = up ? 0 : -x / (hypot(x, z) || 1), vx = y * uz, vy = z * ux - x * uz, vz = -y * ux, q = jit(up ? 3 : .8), c = cos(q) * s, d = sin(q) * s, u = [ux * c + vx * d, vy * d, uz * c + vz * d], v = [vx * c - ux * d, vy * c, vz * c - uz * d];
  t.use(GREEN, { tint: pick([DEEP, '#3f5a2c', LEAF]), sway: .012, phase: R(), l }).card(p.map((e, i) => e - (u[i] + v[i]) / 2 + n[i] / L * .03), u, v, [x + jit(.2), y + .3, z + jit(.2)], { uv: IVY });
}
// ivy that hangs down from an edge. n: away from the wall
function hang(t, x, y, z, len, w, n) {
  const a = [-n[1], n[0]], bow = .08 + R() * .1, g = jit(.12), pts = Array.from({ length: 5 }, (_, i) => { const k = i / 4; return [x + n[0] * (bow * sin(k * PI) + .03) + a[0] * g * k, y - len * k + .05 * (1 - k), z + n[1] * (bow * sin(k * PI) + .03) + a[1] * g * k]; });
  t.use(GREEN, { tint: pick([DEEP, LEAF, '#4d6b35']), sway: .1, phase: R() }); strip(t, pts, a, w, pick(HANG), { out: [n[0], .35, n[1]], lo: .8, hi: 1.05 });
}
// broad leaves around one root
function broad(t, x, y, z, s, uv, n = 6, tints = [LEAF, DEEP, FRESH]) { const w = uv === ARUM ? .52 : .2; for (let i = 0; i < n; i++) { const a = i * 2.4 + jit(.4), q = s * (.7 + .5 * R()); t.use(GREEN, { tint: pick(tints), rough: .8, sway: .06, phase: R() }); strip(t, arch(x, y, z, a, q * .7, q * .62, q * .3), [cos(a), -sin(a)], q * w, uv, { lo: .55, hi: 1.05 }); } }

// a cane with its long hanging leaves
function reed(t, x, y, z, h) {
  const a = R() * TAU, lean = .05 + .12 * R(), at = k => [x + sin(a) * lean * h * k * k, y + h * k, z + cos(a) * lean * h * k * k], tint = pick(['#66763c', '#717f45', '#857f4a']), n = 7 + floor(R() * 3), [u0, v0, u1, v1] = TONGUE, um = (u0 + u1) / 2; t.use(GREEN, { tint, sway: 0, phase: R() });
  for (let k = 0; k < 3; k++) { const p = at(k / 3), q = at((k + 1) / 3), w = .011 * (1 - .22 * k); for (const s of [0, 1]) { t.sway = 0; t.card([p[0] - (s ? 0 : w), p[1], p[2] - (s ? w : 0)], s ? [0, 0, w * 2] : [w * 2, 0, 0], [q[0] - p[0], q[1] - p[1], q[2] - p[2]], [.3, .5, .3], { uv: [um - .004, v0 + .16, um + .004, v0 + .3], lo: .7 + .1 * k, hi: .8 + .1 * k }); } }
  for (let i = 0; i < n; i++) { const k = .28 + .7 * i / n, [X, Y, Z] = at(k), b = a + i * PI + jit(.7), q = (.42 + .22 * R()) * (1.15 - .5 * k); t.use(GREEN, { tint: pick(['#567036', '#66803e', '#4d6631', '#7b8744']), sway: .2, phase: R() }); strip(t, arch(X, Y, Z, b, q * .85, q * .42, q * .42, 6), [cos(b), -sin(b)], q * .11, TONGUE, { lo: .75, hi: 1.05 }); }
}

/* ================= stones ================= */
// what was built since the corner `from`: moss on what looks up, darker and shining below the water line
function weather(b, from, { moss = 0, wet = null, tint = MOSS } = {}) {
  for (let i = from; i < b.n; i++) { const c = i * 12, a = i * 3, x = b.p[a], y = b.p[a + 1], z = b.p[a + 2], up = b.nor[a + 1], n = cloud(x * 5 + 3, z * 5 + y * 4), k = moss * sstep(.1, .75, up * .75 + n * .7 - .25), w = wet === null ? 0 : sstep(.14, -.02, y - (typeof wet === 'function' ? wet(x, z) : wet) + (n - .5) * .08);
    if (k > 0) { const l = .55 + .5 * n; for (let m = 0; m < 3; m++) b.c[c + m] = lerp(b.c[c + m], mix(tint, MOSS2, n * .6)[m] * 255 * sqrt(l), min(1, k)); b.c[c + 5] = 240; } if (w > 0) { for (let m = 0; m < 3; m++) b.c[c + m] *= 1 - .36 * w; b.c[c + 5] = lerp(b.c[c + 5], 80, w); } }
}
const PALES = ['#a79c86', '#97907e', '#b3a78e', '#8a8474', '#9f937b'];
function stone(b, x, y, z, s, o = {}) { const from = b.n; b.use(LIME, { tint: pick(PALES), su: 1.1, sv: 1.1, vary: .1 }).rock(x, y, z, s * (.9 + .5 * R()), s * (o.flat || .62) * (.8 + .4 * R()), s * (.8 + .35 * R()), { n: o.n || 2, dent: .14 }); weather(b, from, o); }

// a channel stone: w wide, from z0 to z1, top at y, h thick, with a groove that the water has worn
function gutter(b, w, z0, z1, y, h, deep, gw, o = {}) {
  const e = .035, line = [[z0, y - h], [z0, y - e], [z0 + e, y], [lerp(z0, z1, .5), y], [z1 - .1, y - .004], [z1 - .04, y - .018], [z1, y - .055], [z1 - .004, y - h + .03], [z1 - .05, y - h], [lerp(z0, z1, .3), y - h]], X = [-1, -1, -.8, -.5, -.3, -.18, -.09, 0, .09, .18, .3, .5, .8, 1, 1].map(v => v * w / 2), n = X.length - 1;
  b.use(LIME, { tint: '#b1a58c', su: .9, sv: .9, vary: .03, rough: .7 }); b.sheet(n, line.length - 1, (u, v) => { const i = round(u * n), j = round(v * (line.length - 1)), x = X[i], g = exp(-((x / gw) ** 2)), cap = i === 0 || i === n, top = j > 0 && j < 7; let [Z, Y] = line[j]; if (top) Y -= deep * g; if (j > 4 && j < 8) Z -= .035 * g + .012 * cloud(x * 9, 3); if (cap) { Z = lerp(Z, (z0 + z1) / 2, .1); Y = lerp(Y, y - h / 2, .35); }
    Y += .008 * (cloud(x * 6, Z * 6) - .5); const k = max(g, top ? 0 : exp(-((x / gw / 1.7) ** 2))), t = mix(mix(STONE, MOSS, sstep(.5, .75, cloud(x * 5 + 7, Z * 5)) * .7), WET, k * .95); return [x, Y, Z, cap ? .6 : 1, t]; }, { flip: true, tu: w, tv: .8 });
  if (o.wet !== false) for (let i = b.n - (n + 1) * line.length; i < b.n; i++) { const k = exp(-((b.p[i * 3] / gw) ** 2)); if (!b.stack.length) b.c[i * 12 + 5] = lerp(b.c[i * 12 + 5], 70, k); }
}

/* ================= the house ================= */
function house(b, t) {
  const A = around(2 * W2, DEPTH, .1), put = (s, y, o) => { const q = A.at(s, o - max(0, y) * .012), k = .034 * noise2(q[0] * .9 + q[1] * .7, y * .8 + 3) + .008 * noise2(q[0] * 3.1 + q[1] * 2.3, y * 2.9); return [q[0] + q[2] * k, y, q[1] + q[3] * k - DEPTH / 2]; };
  // whitewash, and what a hundred years of water did to it: green below the lip and at the foot, grey runs under the roof
  const wash = (B, x, y, z, up, down) => { const l = chalk(B, x, y, z, y, roof(min(W2, abs(x))) - y), n = cloud(x * 2.6 + 9, y * 1.7 + z), f = cloud(x * 9, y * 3.2 + 4), front = z > -.36 ? 1 : 0, lip = front * sstep(.62, .3, abs(x) + (.5 - f) * .3) * sstep(1.02, .7, y), foot = sstep(.62, .02, y + (n - .5) * .7) * .85, side = front * sstep(.2, .0, abs(abs(x) - .64) - .04 * f) * sstep(1.5, .7, y) * .5;
    const k = clamp(max(lip, foot, side) * (.55 + .7 * f)); B.t = mix(mix(B.t, ALGA, k), DAMP, lip * .4); return l * (1 - .1 * k); };
  const holes = [{ x: A.front(0), y: .66, w: 1.16, h: 1.2, arch: .58, deep: .34 }, { x: A.front(1.0), y: 1.1, w: .32, h: .44, arch: .16, deep: .2 }];
  b.use(CHALK, { wear: .26 }); wall(b, put, [...A.arcs(3), ...[-1.2, -1, -.8, 0, 1.2].map(A.front)], [-.4, 0, .3, .9, 1.3, 1.6, 2, APEX], { holes, step: .5, top: s => roof(min(W2, abs(A.at(s, 0)[0]))), wash });
  // the vault: a shell of lime with a soft edge. Moss and lichen where leaves fall on it
  const E = asin(W2 / RAD) + .035, line = [[-.02, RAD - .02], [.05, RAD], [.075, RAD + .035], [.06, RAD + .08], [.0, RAD + .105], [-.3, RAD + .11], [-.8, RAD + .11], [-1.5, RAD + .1], [-DEPTH, RAD + .06]], nu = 20;
  b.use(CHALK, { wear: .2 }).sheet(nu, line.length - 1, (u, v) => { const i = round(u * nu), j = round(v * (line.length - 1)), e = i === 0 || i === nu, a = -E + clamp((i - 1) / (nu - 2)) * 2 * E, [z, r] = line[j], q = r - (e ? .1 : 0) + .02 * noise2(a * 2 + 5, z * 1.5), n = cloud(a * 3 + 2, z * 2.2), g = sstep(.45, .8, n + sstep(.1, -1.6, z) * .5 - .12) * (z < .02 ? 1 : .3); return [sin(a) * q, YC + cos(a) * q, z, 1, mix(mix(WHITE, LICHEN, .22 + .3 * cloud(a * 5, z * 5)), MOSS, g * .85)]; }, { tu: .8, tv: .8 });
  // inside: a low vault, wet and green, and at its end the living rock with the crack the water comes from
  const P = [[-.67, .42], [-.67, .8], [-.67, 1.2], ...Array.from({ length: 9 }, (_, i) => { const a = PI - (i + .5) / 9 * PI; return [cos(a) * .67, 1.27 + sin(a) * .62]; }), [.67, 1.2], [.67, .8], [.67, .42]], m = P.length - 1;
  b.use(CHALK, { wear: .5, rough: .7 }).sheet(m, 4, (u, v) => { const [x, y] = P[round(u * m)], z = -.3 - 1.7 * v, n = cloud(x * 4 + z * 3, y * 3); return [x + .03 * noise2(z * 3, y * 4), y + .02 * noise2(x * 5, z * 4), z, 1, mix(mix(WHITE, LICHEN, .5), ALGA, clamp(sstep(1.75, .7, y + (n - .5) * .9) + .15))]; }, { flip: true, tu: 1, tv: .5 });
  b.use(LIME, { tint: '#fff', rough: .42, su: 1, sv: 1 }).sheet(12, 12, (u, v) => { const x = -.7 + 1.4 * u, y = .4 + 1.55 * v, s = floor(y * 5 + noise2(x * 2, 1) * 1.2), out = .12 * cloud(s * 3.3, x * 1.6) + .1 * cloud(x * 5, y * 6), split = exp(-(((x - .06 * sin(y * 7)) / .09) ** 2)) * sstep(1.45, .95, y), n = cloud(x * 6, y * 5 + 2); return [x, y, -1.42 + out * 1.7 - .2 * split, 1 - .5 * split, mix(mix(WET, STONE, .12 + .4 * n), ALGA, sstep(.42, .7, n) * .8 * (1 - split))]; }, { tu: 1.4, tv: 1.5 });
  b.use(LIME, { tint: '#fff', rough: .4 }).sheet(4, 4, (u, v) => [-.67 + 1.34 * u, .5 + .03 * noise2(u * 5, v * 5), -.3 - 1.15 * v, 1, mix(SILT, ALGA, cloud(u * 4, v * 4))], { tu: 1.3, tv: 1.2 });
  gutter(b, 1.13, -.36, LIPZ, LIPY + .045, .16, .055, .12);
  // the small niche for those who say thank you: a candle stub, a wooden boat, two shells
  const nx = 1.0, ny = 1.1, nz = -.2, part = b.part; b.use(CHALK, { wear: .3 }).sheet(4, 4, (u, v) => { const a = u * 2 - 1; return [nx + a * .17, ny - .02 + v * .47, nz + .02 - .03 * (1 - a * a), .92, mix(WHITE, DAMP, .25 + .5 * sstep(.35, .9, v) * sstep(.9, .2, abs(a - .3)))]; }, { tu: .1, tv: .15 });      // soot over the candle
  b.part = FINE; b.use(LIME, { tint: '#c7b89b' }).box(nx, ny - .035, -.075, .36, .045, .22, { e: .012 });
  b.use(PLAIN, { tint: '#efe2bd', rough: .45, vary: .02 }).at(nx + .085, ny + .008, -.09).lathe([[.027, 0], [.022, .006], [.02, .05], [.023, .056], [.014, .052], [0, .05]], 9).back().use(PLAIN, { tint: '#2a211b' }).stick([nx + .085, ny + .056, -.09], [nx + .087, ny + .072, -.088], .0018, 4);
  for (const [dx, dz, s] of [[.05, -.05, .006], [.112, -.06, .005], [.07, -.115, .005]]) b.use(PLAIN, { tint: '#efe2bd', rough: .45 }).ball(nx + dx, ny + .009, dz, s, 5, .5);
  boat(b, nx - .062, ny + .012, -.075, 1.15, .95); for (const [dx, dz, a, s] of [[.0, -.03, .4, .02], [.128, -.035, 2.2, .016]]) b.at(nx + dx, ny + .01, dz, a, .3).use(PLAIN, { tint: pick(['#d9b8a0', '#e4d4bd']), rough: .4 }).lathe([[s, 0], [s * .92, s * .3], [s * .5, s * .62], [0, s * .74]], 9).back(); b.part = part;
  // foot of the walls: earth and stones that were washed there
  for (const s of [-1, 1]) for (let i = 0; i < 6; i++) stone(b, s * (1.08 + .08 * i + jit(.05)), .02, .12 + jit(.1) - .16 * max(0, i - 3), .07 + .07 * R(), { moss: .8, n: 2 });
  // maidenhair at the wet rock and over the arch, ferns and hart's tongue beside the lip
  for (let i = 0; i < 11; i++) { const sd = i % 2 ? 1 : -1, x = sd * (.32 + .3 * R()), y = 1.0 + .62 * R(), z = -1.05 + .3 * R(), q = .2 + .14 * R(), d = -sd * (.2 + .5 * R()); t.use(GREEN, { tint: pick([PALE, FRESH, '#86a552']), sway: .05, phase: R() }); strip(t, [[x, y, z], [x + d * q * .5, y - q * .1, z + q * .35], [x + d * q * .8, y - q * .55, z + q * .5]], [1, 0], q * .9, MAIDEN, { lo: .55, hi: 1, out: [-sd * .3, .4, 1] }); }
  for (let i = 0; i < 15; i++) { const a = PI * (.05 + .9 * R()), x = cos(a) * .6, y = 1.27 + sin(a) * .56, z = -.36 - .5 * R(), d = jit(.7), q = .17 + .13 * R(); t.use(GREEN, { tint: pick([PALE, FRESH]), sway: .06, phase: R() }); strip(t, [[x, y, z], [x + sin(d) * q * .3, y - q * .25, z + q * .3], [x + sin(d) * q * .5, y - q * .75, z + q * .4]], [cos(d), -sin(d)], q * .9, MAIDEN, { lo: .7, hi: 1.05, out: [0, .5, 1] }); }
  for (const [x, z, s] of [[-.5, -.1, .3], [.5, -.12, .26], [-.42, -.28, .34], [.44, -.3, .3]]) broad(t, x, LIPY + .02, z, s, TONGUE, 5, [LEAF, FRESH, '#6c8f42']);
}
// a toy boat, carved out of pine
function boat(b, x, y, z, ry, s) {
  const S = s * .14, half = v => .34 * sin(min(1, v * 1.12 + .12) * PI) ** .7 * (v > .96 ? .3 : 1); b.at(x, y, z, ry).use(WOOD, { tint: '#b88d5c', su: 6, sv: 4 });
  for (const f of [0, 1]) b.sheet(4, 6, (u, v) => { const a = u * 2 - 1, w = half(v) * S * (f ? .74 : 1), k = 1 - a * a, r = .3 * S * (1 + .5 * (v - .5) ** 2 * 2); return [a * w, f ? r * (1 - .6 * k) : r * (1 - k) - .0, (v - .5) * S]; }, { flip: !!f, tu: 1, tv: 1 });
  b.use(WOOD, { tint: '#9d7750' }).stick([0, S * .1, S * .06], [0, S * .95, S * .04], S * .022, 5).stick([-S * .02, S * .86, S * .3], [0, S * .5, -S * .3], S * .014, 4); b.use(PLAIN, { tint: '#e8dcc2', rough: .9 }).sheet(3, 3, (u, v) => [S * .07 * sin(u * PI) * sin(v * PI), lerp(lerp(S * .86, S * .5, u), S * .2, v * (.4 + .6 * u)), lerp(S * .28, -S * .28, u)], { back: .0015 }); b.use(PLAIN, { tint: '#8d4a35', rough: .6 }).stick([0, S * .3, -S * .5], [0, S * .3, S * .5], S * .012, 4).back();
}

/* ================= the basin ================= */
const ring = (r, a) => [sin(a) * r, CZ + cos(a) * r];
function basin(b, t) {
  const from = b.n, put = (x, y, d) => { const [X, Z] = ring(OUT - .035 + d, x / OUT); return [X, y, Z]; };
  masonry(b, put, -2.35, 2.35, -.12, .32, { hh: [.2, .25], ww: [.24, .42], d: .035, gap: .008, j: .012, tints: PALES }); b.use(LIME, { tint: '#6b6250', l: .6 }).at(0, 0, CZ).lathe([[OUT - .045, -.2], [OUT - .045, .34]], 28).back(); weather(b, from, { moss: .75, wet: .06 });
  // the rim: eleven stones, round and smooth from all the jugs and elbows
  const n = 11, off = .12; for (let k = 0; k < n; k++) { const a0 = off + k / n * TAU, a1 = off + (k + 1) / n * TAU - .014, dy = jit(.011), dr = jit(.012), s = b.n, line = [[IN + .03, .27], [IN + .002, .35], [IN + .006, RIM - .035], [IN + .045, RIM - .004], [(IN + OUT) / 2, RIM + .006], [OUT - .035, RIM - .006], [OUT + .015, RIM - .05], [OUT + .012, .34], [OUT - .03, .3]]; b.use(LIME, { tint: '#b3a88f', su: .9, sv: .9, vary: .13, rough: .82 });
    b.sheet(7, line.length - 1, (u, v) => { const i = round(u * 7), e = i === 0 || i === 7, a = lerp(a0, a1, clamp((i - .5) / 6 + (i === 1 ? -.06 : i === 6 ? .06 : 0))), [r0, y0] = line[round(v * (line.length - 1))], g = exp(-(((((a - NOTCH + PI) % TAU + TAU) % TAU - PI) / .1) ** 2)), top = y0 > .4 ? 1 : 0, r = (e ? lerp(r0, .88, .16) : r0) + dr, y = (e ? lerp(y0, .38, .2) : y0) + dy * top - g * .1 * top + .006 * noise2(a * 7, r0 * 9), [x, z] = ring(r, a), c = cloud(x * 4, z * 4 + 5); return [x, y, z, e ? .5 : 1, mix(mix(STONE, LICHEN, c), mix(MOSS, WET, sstep(.8, .7, r0)), clamp(sstep(.5, .72, c) * .75 + g * .9 + sstep(.36, .3, y) * .5))]; }, { flip: true, tu: .5, tv: .5 }); }
  // inside: dark, green, some silt on the floor
  b.use(LIME, { tint: '#fff', rough: .45, su: 1, sv: 1 }).sheet(28, 6, (u, v) => { const a = u * TAU, j = round(v * 6), r = [IN + .01, IN + .004, IN - .02, IN - .06, .5, .25, 0][j], y = [.37, .25, .12, .035, .02, .012, .008][j], [x, z] = ring(r, a), n = cloud(x * 5 + 1, z * 5); return [x, y + .012 * n, z, 1 - .18 * (j < 3 ? j / 3 : 1), mix(mix(ALGA, STONE, .3 + .4 * n), PEBBLE, sstep(.1, .03, y) * .8)]; }, { tu: 4, tv: 1.4 });
  b.at(sin(NOTCH) * (OUT - .13), 0, CZ + cos(NOTCH) * (OUT - .13), NOTCH); gutter(b, .3, 0, .34, .4, .1, .03, .07, { wet: false }); b.back();
  for (let i = 0; i < 9; i++) { const a = NOTCH + .5 + i * .52 + jit(.15); if (abs(a - PI) < .7) continue; const r = (IN + OUT) / 2 + .07 + jit(.05), [x, z] = ring(r, a), q = .07 + .08 * R(); cushion(t, x, RIM + .002, z, q, q * .7, .022, undefined, { sink: .035 }); }
  // around its foot
  for (let i = 0; i < 17; i++) { const a = .75 + i / 17 * (TAU - .8) * .62 * (i % 2 ? 1 : -1) + jit(.1); if (abs(a) > 2.3) continue; const [x, z] = ring(OUT + .07 + R() * .1, a), q = R(); if (q < .4) stone(b, x, .01, z, .06 + .06 * R(), { moss: 1 }); else if (q < .7) tuft(t, x, -.02, z, .22, .2 + .1 * R(), MINT, [LEAF, FRESH]); else cushion(t, x, .02, z, .14, .1, .05); }
}

/* ================= the brook ================= */
// its way in the space of the place, a point every so often: at(s) -> [x, z, direction x, direction z]
function course(P) {
  const pts = BROOK.map(([X, Z]) => { const [a, b] = P.local(X, Z); return V3(a, 0, b); }), S = ring(OUT + .3, NOTCH); pts[0].set(S[0], 0, S[1]); const c = new THREE.CatmullRomCurve3(pts), L = c.getLength(), p = V3(), q = V3(); return { L, at: s => { const u = clamp(s / L); c.getPointAt(u, p); c.getTangentAt(u, q); return [p.x, p.z, q.x, q.z]; } };
}
// The ground is drawn in coarse cells, so the pools are laid on what one sees. A row of small dams; each pool is as high as the ground at its upper end and stands a little above it at its lower one
function brook(b, t, P, W) {
  const C = course(P), g = (s, d = 0) => { const [x, z, dx, dz] = C.at(s); return P.seen(x - dz * d, z + dx * d); }, high = (a, e) => { let h = -9; for (let s = a; s <= e; s += .2) h = max(h, g(s), g(s, .28), g(s, -.28)); return h; };
  const pools = []; let s = 0, last = .28; while (s < C.L - .7) { const fall = max(.02, (g(s) - g(min(C.L, s + 1.4))) / 1.4), len = min(C.L - s, clamp(.17 / fall, .52, 1.75) * (.85 + .3 * R())), y = min(last - .055, max(high(s, s + .3) + (fall < .14 ? .11 : .07), high(s, s + len) + .035)); pools.push({ s, e: s + len, y, w: .25 + .17 * R(), n: pools.length }); last = y; s += len; }
  const rows = [], N = pools.length; pools.forEach((p, i) => { const n = max(4, round((p.e - p.s) / .24)), next = pools[i + 1], end = !next; for (let k = 0; k <= n; k++) { const q = k / n, dip = sin(PI * clamp(q * .9 + .1)) ** .6; rows.push({ s: lerp(p.s + (i ? .1 : 0), p.e, q), y: p.y - (end ? .05 * q : 0), w: lerp(i ? .14 : .17, p.w, dip) * (end ? 1 - .45 * q : 1), d: end ? .05 * (1 - q) + .012 : .03 + .1 * dip, q, p }); } p.drop = next ? p.y - next.y : 0; });
  for (const r of rows) { const [x, z, dx, dz] = C.at(r.s); r.side = [1, 1].map((_, i) => .78 + .75 * cloud(r.s * 1.9 + i * 17, 3.3 + i * 5)); r.x = x; r.z = z; r.nx = -dz; r.nz = dx; r.land = P.seen(x, z); }
  // the banks do not follow the steps of the water. The higher it lies over the ground, the wider they run out: no dam, a mossy slope
  for (const r of rows) { let n = 0, y = 0, h = 0, L = 0, K = 0, X = 0, Z = 0; for (const o of rows) if (abs(o.s - r.s) < 1.1) { const g = 1.15 - abs(o.s - r.s); y += o.y * g; h += (o.y - o.land) * g; L += o.w * o.side[0] * g; K += o.w * o.side[1] * g; X += o.nx * g; Z += o.nz * g; n += g; } r.even = y / n; r.ax = X / hypot(X, Z); r.az = Z / hypot(X, Z); r.high = h / n; const q = sstep(.08, .24, h / n), m = lerp(.24, .46, q), f = lerp(.62, 1.2, q); r.mid = [L, K].map((w, i) => max(.16, w / n + m - r.w * r.side[i])); r.out = [L, K].map((w, i) => max(.4, w / n + f - r.w * r.side[i]) * lerp(.5, 1, sstep(0, 1.1, r.s))); r.mid = r.mid.map((m, i) => min(m, r.out[i] * .6)); }
  // the bed: a shallow channel with low banks that run out into the ground
  const nv = rows.length - 1; b.use(LIME, { tint: '#fff', su: 1, sv: 1, rough: .6 });
  b.sheet(10, nv, (u, v) => { const i = round(u * 10), r = rows[round(v * nv)], sd = i < 5 ? -1 : 1, k = abs(i - 5), a = i < 5 ? 0 : 1, w = r.w * r.side[a], d = k === 0 ? 0 : k === 1 ? w * .7 * sd : sd * (w + [0, 0, .06, r.mid[a], (r.mid[a] + r.out[a]) / 2, r.out[a]][k]), x = r.x + (k > 2 ? r.ax : r.nx) * d, z = r.z + (k > 2 ? r.az : r.nz) * d, land = P.seen(x, z), n = cloud(x * 4, z * 4), y = k === 0 ? min(max(r.y - r.d, land + .012), r.y - .012) : k === 1 ? min(max(r.y - r.d * .55, land + .012), r.y - .008) : k === 2 ? r.y + .02 + .02 * n : k < 5 ? max(land + (k === 3 ? .012 : -.02), lerp(r.even, land, k === 3 ? .3 : .68) + .03 * n - (k === 3 ? .01 : .02)) - (v === 0 && k > 2 ? .09 : 0) : land - .07;
    return [x, y, z, 1, k < 2 ? mix(PEBBLE, SILT, .3 + sstep(.25, .7, n) * .65).map(q => q * (.5 + .22 * cloud(x * 9, z * 9 + 3))) : k === 2 ? mix(mix(WET, MOSS, sstep(.3, .6, n) * .9), DAMP, .3) : mix(EARTH, MOSS, sstep(.3, .62, n)).map((q, m) => k > 4 ? RUST[m] : q * (.72 - .05 * (k - 3)))]; }, { flip: false, tu: 2.8, tv: C.L * 1.1 });
  // the water lies in it
  const X = [-1.42, -1, -.5, 0, .5, 1, 1.42], row = (r, kind, way, y, lx) => X.map((e, i) => { const edge = abs(e) > 1, w = r.w * r.side[e < 0 ? 0 : 1], d = edge ? sign(e) * (w + .13) : e * w; return W.v(r.x + r.nx * d, edge ? r.y + .032 : y, r.z + r.nz * d, kind, e, way, edge ? 0 : r.d * (1 - e * e), -r.nz * r.v, r.nx * r.v, (r.s - r.p.s) * -r.nz + r.nx * d, (r.s - r.p.s) * r.nx + r.nz * d); });
  let before = null; const joint = (a, c) => { for (let i = 0; i < 6; i++) W.q(a[i], a[i + 1], c[i + 1], c[i]); };
  rows.forEach((r, i) => { r.v = r.q > .85 || r.q < .1 ? .55 : .2; const now = row(r, 0, WAY.brook + r.s, r.y + .001); if (before && r.q > 0) joint(before, now); before = now; const o = rows[i + 1]; if (o && o.q === 0) { const w = r.w * .92, pts = [[-.4, -.02], [.1, 0], [.5, .16], [.86, .66], [1.32, 1.01]].map(([k, f]) => { const X0 = lerp(r.x, o.x, k), Z0 = lerp(r.z, o.z, k); return [-1.3, -.65, 0, .65, 1.3].map(e => W.v(X0 + r.nx * e * w, lerp(r.y, o.y, f) + .006 + (k < .2 ? .003 : 0), Z0 + r.nz * e * w, 2, e, WAY.brook + r.s + (r.y - o.y) * f + k * .1, k, r.nx, r.nz, 0, 0)); }); for (let k = 0; k < 4; k++) for (let j = 0; j < 4; j++) W.q(pts[k][j], pts[k][j + 1], pts[k + 1][j + 1], pts[k + 1][j]);
    if (r.p.drop > .12) for (let j = 0; j < 4; j++) W.drop(o.x + r.nx * jit(w), o.y + .01, o.z + r.nz * jit(w), jit(.35), .5 + R() * .6, jit(.35), .35 + .2 * R(), WAY.brook + o.s); } });
  // how high it is beside the water: on the low banks or on the ground
  const bank = (x, z) => { let m = 1e9, r = rows[0]; for (const o of rows) { const d = (o.x - x) ** 2 + (o.z - z) ** 2; if (d < m) { m = d; r = o; } } const e = (x - r.x) * r.nx + (z - r.z) * r.nz, i = e < 0 ? 0 : 1, mid = r.mid[i], out = r.out[i], g_ = P.seen(x, z), a = abs(e) - r.w * r.side[i], D = sign(e) * (abs(e) - a + mid), top = max(P.seen(r.x + r.nx * D, r.z + r.nz * D) + .012, lerp(r.even, g_, .3)); return m > 3 || a > out ? g_ : max(g_, a < .06 ? r.y + .02 : a < mid ? lerp(r.y + .03, top, (a - .06) / (mid - .06)) : lerp(top, g_ - .07, (a - mid) / (out - mid))); };
  // stones: large ones hold the dams, small ones line the pools. Moss on all of them
  const wetAt = (x, z) => { let m = 1e9, y = 0; for (let i = 0; i < rows.length; i += 2) { const d = (rows[i].x - x) ** 2 + (rows[i].z - z) ** 2; if (d < m) { m = d; y = rows[i].y; } } return y; };
  pools.forEach((p, i) => { const A = C.at(p.e), nx = -A[3], nz = A[2], o = { moss: .95, wet: wetAt }, h = p.drop, side = (sd, d, ds, r, up, q) => { const [x, z, dx, dz] = C.at(p.e + ds), X = x - dz * d * sd, Z = z + dx * d * sd; stone(b, X, p.y - r * .3 + up, Z, r, { ...o, ...q }); if (R() < .6) cushion(t, X + jit(.03), p.y + r * .22 + up, Z + jit(.03), r * .95, r * .75, r * .3, undefined, { sink: r * .5 }); };
    if (i < N - 1) { const k = clamp(h / .4, .35, 1); for (const sd of [-1, 1]) { side(sd, .30 + .12 * k, .03, .17 + .09 * k, .0, { n: 3 }); if (h < .16 || R() < .4) side(sd, .5 + .14 * k, .12 + jit(.1), .12 + .09 * R(), -.05); if (h > .16) { if (R() < .6) side(sd, .3, .2, .1 + .07 * k, -h * .6); if (R() < .3) side(sd, .6, .34, .13 + .07 * R(), -h * .8); } } stone(b, A[0] + nx * jit(.06), p.y - .1, A[1] + nz * jit(.06), .15, { ...o, flat: .4 }); if (h > .2) { const sd = (R() < .5 ? -1 : 1) * (.15 + .06 * R()), q = C.at(p.e + .1); stone(b, q[0] + nx * sd, p.y - h * .75, q[1] + nz * sd, .12 + .05 * R(), o); } }
    const part = b.part; b.part = FINE; for (let q = p.s + .15; q < p.e - .12; q += .17 + R() * .16) for (const sd of [-1, 1]) if (R() < (h > .16 ? .4 : .72)) { const [x, z, dx, dz] = C.at(q), d = p.w * (.95 + .5 * R()) + .05, r = .05 + .08 * R() * (1 + R()); stone(b, x - dz * d * sd, p.y + .0, z + dx * d * sd, r, { ...o, moss: R() }); } for (let j = 0; j < (h > .16 ? 5 : 13); j++) { const [x, z, dx, dz] = C.at(lerp(p.s + .1, p.e - .08, R())), d = jit(p.w * .95), big = j < 2; stone(b, x - dz * d, p.y - (big ? .05 : .085), z + dx * d, big ? .075 + .05 * R() : .028 + .03 * R(), { wet: p.y + (big ? 0 : .05), moss: big ? .8 : 0, flat: big ? .7 : .5 }); } b.part = part;
    // moss creeps over both banks
    b.part = part; for (const sd of [-1, 1]) for (let q = p.s + .12 * R(); q < p.e; q += .16 + .14 * R()) { const [x, z, dx, dz] = C.at(q), d = p.w * .9 + .14 + .34 * R(), X = x - dz * d * sd, Z = z + dx * d * sd, k = .12 + .13 * R(); if (hypot(X, Z - CZ) < OUT + .06) continue; cushion(t, X, 0, Z, k * 1.2, k * .9, .03 + .03 * R(), DIM, { land: bank, sink: .012 }); }
    // ferns, mint and rushes along it, in turns
    const n = LITE ? 4 : 6; for (let j = 0; j < n; j++) { const sd = (i + j) % 2 ? 1 : -1, q = lerp(p.s, p.e, (j + R()) / n), [x, z, dx, dz] = C.at(q), d = p.w + .2 + R() * .26, X = x - dz * d * sd, Z = z + dx * d * sd, y = bank(X, Z) - .02, c = R(); if (hypot(X, Z - CZ) < OUT + .12) continue;
      if (c < .27) fern(t, X + jit(.1) - dz * sd * .15, y, Z + dx * sd * .15, .36 + .3 * R(), { n: 7 }); else if (c < .62) for (let m = 0; m < 3; m++) tuft(t, X + jit(.14), y, Z + jit(.14), .22, .22 + .16 * R(), MINT, [LEAF, FRESH, '#6d8a45']); else if (c < .78) tuft(t, X, y - .02, Z, .5, .45 + .25 * R(), [RUSH], ['#5f7a40', '#748c48', '#8b9654'], { n: 3, sway: .16 }); else if (c < .88) broad(t, X, y, Z, .3 + .12 * R(), ARUM, 5); else cushion(t, X, y, Z, .24, .18, .07, DIM, { land: bank, sink: .03 }); }
    // one walks through it ankle deep, and over the dams
    const m = C.at((p.s + p.e) / 2); const [WX, WZ] = P.out(m[0], m[1]); P.decks.push(deck({ x: WX, z: WZ, hw: p.w + (p.drop > .16 ? .32 : .2), hd: (p.e - p.s) / 2 + .05, turn: P.turn + atan2(m[2], m[3]), y: P.y + p.y - .07, sound: 'stone' })); });
  // the end: mud, rushes, and nothing more
  const last_ = C.at(C.L), y9 = pools[N - 1].y; for (let i = 0; i < 11; i++) { const a = i * 2.4, r = .25 + .5 * sqrt(i / 11), x = last_[0] + sin(a) * r, z = last_[1] + cos(a) * r; tuft(t, x, P.seen(x, z) - .03, z, .55, .5 + .35 * R(), [RUSH], ['#5f7a40', '#748c48', '#8b9654'], { n: 3, sway: .18 }); }
  C.foot = []; for (const r of rows) if (r.high > .07 && r.s > 4) for (const i of [0, 1]) { const d = (i ? 1 : -1) * (r.w * r.side[i] + r.out[i] * (.55 + .5 * R())), x = r.x + r.ax * d, z = r.z + r.az * d; if (R() < .8) C.foot.push([x, z, bank(x, z), r.high]); }
  return { C, pools, rows, bank, end: y9 };
}

/* ================= the bank ================= */
function bank(b, t, P) {
  const top = a => P.land(a, -3.5) + .1, foot = a => { const s = max(0, abs(a) - 1.35); return s <= 0 ? -1.5 : -.55 - .1 * s - .32 * noise2(a * .8 + 4, 2) - .5 * sstep(4.5, 7, abs(a)); }, n = 15, nu = LITE ? 56 : 76, X = [-6.6, 7.2], tones = [tone('#a89a80'), tone('#8d8069'), tone('#bdb096')];
  b.use(LIME, { tint: '#ffffff', su: 1, sv: 1, vary: 0, rough: .92 }).sheet(nu, n, (u, v) => { const a = lerp(X[0], X[1], u), j = round(v * n), T = top(a), f = foot(a), y0 = P.land(a, f) - .3; let y, z, cap = 0; if (j <= 11) { const k = j / 11; y = lerp(y0, T - .06 * k, k); const layer = y * 3.3 + .5 * noise2(a * .55, y * .4) + a * .07, L = floor(layer), q = layer - L, ledge = cloud(L * 7.7, a * .9 + L * 3) * .34 + .1 * (1 - q * q) - .16 * sstep(.82, 1, q) + .16 * (cloud(a * 2.4 + L * 5, y * 2.2) - .4); z = f - .34 * k + ledge * sstep(0, .25, k) * (1 - .3 * k); }
    else { cap = (j - 11) / 4; y = T + [0, .03, .05, .02, -.3][j - 11] + .03 * noise2(a * 2, j); z = lerp(f - .44, -3.7, cap ** 1.3); }
    const x = a + .1 * noise2(y * 2.2, a * 2), m = cloud(x * 2.2 + 5, y * 2.4 + z), near = sstep(4.6, 1.2, abs(a)), green = cap > 0 ? .75 + .25 * m : clamp(sstep(.42, .75, m + .2 * near) * (.45 + .5 * near) + sstep(.5, 0, y) * .5), dark = sstep(.3, .75, cloud(a * 1.7, y * .5 + 8)) * (.35 + .4 * near); return [x, y, z, 1, mix(mix(mix(tones[0], tones[2], cloud(y * 4 + a * .3, 1)), tones[1], dark), cap > .3 ? tone('#6d6a40') : MOSS, green)]; }, { tu: 9, tv: 2.6, off: 0 });
  // blocks that broke out of it
  for (const [a, z, s, q] of [[-2.15, -.15, .42, .5], [-2.9, -.35, .3, .3], [-4.1, .1, .5, .42], [-5.3, -.3, .36, .4], [2.2, -.2, .5, .62], [3.1, .1, .34, .3], [4.3, -.2, .55, .5], [5.6, -.35, .4, .4], [-1.72, .05, .2, .2], [1.75, .12, .24, .2]]) { const y = P.land(a, z), from = b.n; b.use(LIME, { tint: '#fff', vary: .06, su: 1, sv: 1 }); boulder(b, a, y + q * .3, z, s, q * .8, s * .85, { n: 5, tones: ['#a39780', '#857b67', '#b5aa92'] }); weather(b, from, { moss: .85 }); if (s > .3) P.post(a, z, s * .92, q + .1); }
  // ivy: thick beside the house and over the top of the bank, in long strands from its edge
  const face = (a, y) => foot(a) - .34 * y / max(.4, top(a)) + .2; for (let i = 0; i < (LITE ? 110 : 170); i++) { const s = R() < .55 ? 1 : -1, a = s * (1.42 + 4.6 * R() ** 1.7), T = top(a), y = T * (1 - .95 * R() ** 1.5), q = .34 + .3 * R(); if (T < .7) continue; ivy(t, [a, y, face(a, y) + .04 + .1 * R()], [jit(.3), .15, 1], q, .8 + .3 * R()); }
  for (let i = 0; i < 70; i++) { const a = lerp(-5.6, 6.2, R()), z = foot(a) - .4 - R() * 1.1; if (abs(a) < W2 + .1 && z > -DEPTH + .1) continue; ivy(t, [a, top(a) + .05, z], [0, 1, .15], .5 + .3 * R()); }
  for (let i = 0; i < 44; i++) { const a = lerp(-5.4, 6, (i + R()) / 44), T = top(a); if (abs(a) < 1.5 || T < .8) continue; hang(t, a, T + .05, face(a, T) - .02, min(T * .85, .6 + .9 * R()), .34 + .14 * R(), [jit(.2), 1]); }
  // and over the shoulder of the vault
  for (let i = 0; i < 34; i++) { const s = i % 3 ? 1 : -1, a = s * lerp(.62, .98, R()) * 1, q = RAD + .13, z = -.55 - 1.7 * R(); ivy(t, [sin(a) * q, YC + cos(a) * q, z], [sin(a), cos(a), .1], .42 + .22 * R()); if (i % 3 === 1) hang(t, s * (W2 + .06), roof(W2) + .05, -.2 - R() * .9, .5 + .6 * R(), .34, [s, .1]); }
  for (let i = 0; i < 9; i++) { const a = .5 + .5 * R(); hang(t, sin(a) * (RAD + .06), YC + cos(a) * (RAD + .1), .08, .3 + .4 * R(), .26, [0, 1]); }
  // ferns at the foot and on the ledges
  for (let i = 0; i < (LITE ? 26 : 38); i++) { const s = i % 2 ? 1 : -1, a = s * (1.62 + 4 * R() ** 1.4), low = R() < .62, T = top(a), y = low ? P.land(a, .1) - .02 : T * (.35 + .5 * R()), z = low ? foot(a) + .3 + .35 * R() : face(a, y) - .04; if (T < .6 || (a < -2 && a > -3.5 && low && z > .6)) continue; fern(t, a, y, z, low ? .55 + .35 * R() : .34 + .2 * R(), low ? { n: 10 } : { n: 7, wide: PI * 1.2 }); }
  for (let i = 0; i < 12; i++) { const s = i % 2 ? 1 : -1, a = s * (1.6 + 2.4 * R()); broad(t, a, P.land(a, .5) - .02, .35 + .3 * R(), .32 + .16 * R(), i % 3 ? ARUM : TONGUE, 6); }
  // nobody walks through rock, and nobody falls down behind the house
  P.wall(0, -DEPTH / 2, W2 + .07, DEPTH / 2 + .02, 3.3); for (const [a0, a1] of [[-6.4, -4.8], [-4.8, -3], [-3, -1.3], [1.3, 3], [3, 4.8], [4.8, 7]]) { const f = max(foot(a0 + .2), foot((a0 + a1) / 2), foot(a1 - .2)) + .1; P.wall((a0 + a1) / 2, (f - 3.5) / 2, (a1 - a0) / 2, (f + 3.5) / 2, max(top(a0), top(a1)) + 1); }
}
// what grows and lies between basin, bench and path
function floorOf(b, t, t2, P, C, beside) {
  const free = (x, z) => { if (hypot(x, z - CZ) < OUT + .1 || (abs(x) < 1.5 && z < .1)) return false; for (let s = 0; s < C.L; s += .5) { const p = C.at(s); if (hypot(p[0] - x, p[1] - z) < .55) return false; } return true; };
  for (let i = 0; i < 26; i++) { const a = R() * TAU, r = 1.3 + 3 * sqrt(R()), x = sin(a) * r, z = CZ + cos(a) * r; if (!free(x, z) || z < -.2) continue; const q = .07 + .1 * R(); if (R() < .5) stone(b, x, P.seen(x, z), z, q, { moss: 1, flat: .5 }); cushion(t, x + jit(.1), 0, z + jit(.1), q * 1.7, q * 1.3, .05, DIM, { land: P.seen, sink: .03, rim: .45 }); }
  // short green grass and clover as far as the damp reaches
  for (let i = 0; i < (LITE ? 190 : 330); i++) { let x, z; if (i % 5 < 2) { const a = R() * TAU, r = 1.15 + 3.9 * R(); x = sin(a) * r; z = CZ + cos(a) * r; } else { const s = R() * C.L, p = C.at(s), d = (.5 + 1.8 * R() ** 1.4) * (R() < .5 ? 1 : -1); x = p[0] - p[3] * d; z = p[1] + p[2] * d; } if (i % 5 < 2 && !free(x, z) || hypot(x, z - CZ) < OUT + .1 || z < 0 || hypot(x - BENCH[0], z - BENCH[1]) < .5) continue; const y = beside(x, z) - .02;
    if (i % 3) tuft(t, x, y, z, .3 + .2 * R(), .16 + .2 * R(), [RUSH], ['#6c8a42', '#7f9a4c', '#5f7c3a', '#92a058'], { sway: .16 }); else tuft(t, x, y, z, .34 + .2 * R(), .1 + .07 * R(), [SHOOTS], ['#6f8d43', '#83994e'], { sway: .03, n: 3 }); }
  for (let i = 0; i < 22; i++) { const a = R() * TAU, r = 1.3 + 4.4 * R(), x = sin(a) * r, z = CZ + cos(a) * r * .8; if (!free(x, z) || z < 0) continue; ivy(t, [x, P.seen(x, z) + .015, z], [0, 1, 0], .4 + .3 * R()); }
  for (let i = 0; i < 120; i++) { const s = R() * C.L, [x0, z0, dx, dz] = C.at(s), sd = R() < .5 ? 1 : -1, d = .75 + 1.1 * R() ** 1.5, x = x0 - dz * d * sd, z = z0 + dx * d * sd, thick = cloud(s * .55 + sd * 7, 3); if (hypot(x, z - CZ) < OUT + .3 || s > 3 && thick < .5 && R() < .8) continue; const y = beside(x, z); if (R() < .45) tuft(t2, x, y - .02, z, .3, .14 + .12 * R(), MINT, [LEAF, FRESH, PALE]); else if (R() < .5) cushion(t2, x, y, z, .24, .17, .04, DIM, { land: P.seen, sink: .03, rim: .45 }); else fern(t2, x, y - .02, z, (.3 + .26 * R()) * (s > 3 ? .7 + .45 * thick : 1), { n: 6 }); }
  // the floor of the wood: islands of fern, ivy and low grass, thinner with every step into the dry. The path stays free
  for (let i = 0; i < (LITE ? 300 : 520); i++) { const x = lerp(-5.4, 6.4, R()), z = lerp(1.6, 14.5, R()), isle = cloud(x * .55 + 3, z * .55 + 8), c = R(), q = R(), [wx, wz] = P.out(x, z); let m = 9; for (let s = 0; s < C.L; s += .5) { const o = C.at(s); m = min(m, hypot(o[0] - x, o[1] - z)); }
    if (isle < .4 || m < .6 || q < (m - 1.2) * .15 || onWay(wx, wz) < 1.1 || hypot(x, z - CZ) < OUT + .3 || hypot(x - BENCH[0], z - BENCH[1]) < .95) continue; const y = beside(x, z) - .02, k = clamp((isle - .4) * 3.5, .35, 1);
    if (c < .5) tuft(t, x, y, z, .3 + .22 * R(), .12 + .18 * R() * k, [RUSH], ['#5f7439', '#6f7f42', '#7f8a4a', '#8d8c50'], { sway: .14, n: 3 }); else if (c < .7) fern(t, x, y, z, .22 + .34 * R() * k, { n: 5 }); else if (c < .88) ivy(t, [x, y + .035, z], [jit(.12), 1, jit(.12)], .3 + .3 * R() * k); else if (c < .95) broad(t, x, y, z, .2 + .14 * R(), ARUM, 4); else cushion(t, x, y, z, .2, .15, .035, DIM, { land: P.seen, sink: .03, rim: .45 }); }
  // where the bank stands high its foot is hidden by fern and grass
  for (const [x, z, y, h] of C.foot) { const c = R(), q = clamp(h * 4); if (c < .45) fern(t2, x, y - .03, z, .3 + .3 * R() * q, { n: 5 }); else if (c < .85) tuft(t2, x, y - .03, z, .34 + .2 * R(), .16 + .16 * R(), [RUSH], ['#5f7439', '#6c8a42', '#7f8a4a'], { sway: .15 }); else broad(t2, x, y - .02, z, .2 + .12 * R(), ARUM, 4); }
  // The ground is moist for some steps to both sides: moss first, then arum, rush and young ferns, and further out grass that is already dry again. In groups, and thinner the further from the water
  { const DRYG = ['#a59a5c', '#8f9356', '#b8aa6c', '#7f8a4c'], count = LITE ? 32 : 62; for (let i = 0; i < count; i++) { const q = lerp(3.4, C.L + .8, (i + R()) / count), sd = i % 2 ? 1 : -1, [x0, z0, dx, dz] = C.at(q), far = .95 + 3.3 * R() ** 1.25, X = x0 - dz * far * sd, Z = z0 + dx * far * sd; for (let j = 0; j < 4; j++) { const r = .7 * sqrt(R()), a = R() * TAU, x = X + cos(a) * r, z = Z + sin(a) * r, d = far + jit(.3); if (onWay(...P.out(x, z)) < 1.1) continue; const y = P.seen(x, z) - .03, c = R(), k = 1 - .13 * far;
        if (j === 0 && d < 1.7) cushion(t2, x, y, z, .2 + .2 * R(), .14 + .14 * R(), .04 + .02 * R(), DIM, { land: P.seen, sink: .03, rim: .3 }); else if (d > 2.1) tuft(t2, x, y, z, .42 + .2 * R(), .26 + .2 * R(), [RUSH], DRYG, { sway: .16 }); else if (c < .34) fern(t2, x, y, z, (.26 + .24 * R()) * k, { n: 5 }); else if (c < .62) tuft(t2, x, y, z, .34 + .2 * R(), .24 + .2 * R(), [RUSH], ['#5f7439', '#6c8a42', '#8a9150'], { sway: .15 }); else if (c < .8) broad(t2, x, y, z, .2 + .12 * R(), ARUM, 4); else tuft(t2, x, y, z, .26, .18 + .1 * R(), MINT, [LEAF, FRESH, '#6d8a45']); } } }
  // giant reed, as it grows on the island wherever a drop of water stays
  for (const [s, d, n] of [[7.4, 1.5, 13], [9.6, 1.35, 9], [12.6, -1.5, 8]]) { const [x0, z0, dx, dz] = C.at(s); for (let i = 0; i < n; i++) { const a = i * 2.4, r = .1 + .5 * sqrt(i / n), x = x0 - dz * d + sin(a) * r, z = z0 + dx * d + cos(a) * r; reed(t2, x, P.seen(x, z) - .05, z, 1.5 + 1.1 * R()); } }
  // the bench: one long slab on two blocks
  const [bx, bz, ba] = BENCH; b.at(bx, P.seen(bx, bz), bz, ba); const from = b.n; for (const s of [-1, 1]) b.use(CUT, { tint: '#b5a88e' }).box(s * .5, -.12, 0, .24, .48, .34, { e: .03 }); b.use(LIME, { tint: '#b7ab93', su: .8, sv: .8 }).board([-.82, .4, 0], [.82, .41, 0], .42, .11, { up: [0, 1, 0], e: .03, n: 6, j: .012 }); b.back(); weather(b, from, { moss: .45 }); P.wall(bx, bz, .82, .22, P.seen(bx, bz) + .46, ba).top = true;
  fern(t, -3.35, 0, 1.2, .7); fern(t, -3.25, 0, 2.3, .55); tuft(t, -2.2, 0, .95, .3, .26, MINT, [LEAF, FRESH]);
}

/* ================= damp ground ================= */
// Around the water the dry earth turns dark and mossy. A skin over the drawn ground that only multiplies: light, shadows and pebbles stay as they are
function damp(P, C, parent, rows) {
  const p = [], w = [], idx = [], q = .3, at = new Map(), near = (x, z) => { let m = max(0, hypot(x, z - CZ) - 1.1) / 3.6; m = min(m, hypot(max(0, abs(x) - 4.2), max(0, abs(z) - .7)) / 1.7); for (let s = 0; s <= C.L + .6; s += .45) { const c = C.at(s); m = min(m, max(0, hypot(c[0] - x, c[1] - z) - .45) / 2.1); } return 1 - m; };
  const id = (i, j) => { const k = i * 512 + j; let n = at.get(k); if (n === undefined) { const x = i * q, z = j * q; n = p.length / 3; const wet = (x - rows[0].x) * rows[0].nz - (z - rows[0].z) * rows[0].nx > .3 && rows.some(o => hypot(o.x - x, o.z - z) < o.w * 1.3 + .22); p.push(x, P.seen(x, z) + (wet ? -.2 : .006), z);      // under the bed of the brook it dives away
      w.push(clamp(near(x, z))); at.set(k, n); } return n; };
  for (let i = -24; i < 38; i++) for (let j = -2; j < 72; j++) { if (near(i * q, j * q) <= 0 && near((i + 1) * q, (j + 1) * q) <= 0) continue; const [a, c, d, e] = [id(i, j), id(i + 1, j), id(i + 1, j + 1), id(i, j + 1)]; idx.push(a, d, c, a, e, d); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('aDamp', new THREE.Float32BufferAttribute(w, 1)); g.setIndex(idx); g.computeBoundingSphere();
  const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ name: 'springground', transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -.5, polygonOffsetUnits: -2, blending: THREE.CustomBlending, blendSrc: THREE.DstColorFactor, blendDst: THREE.ZeroFactor, fog: true, uniforms: envUniforms({}), vertexShader: `
#include <common>
#include <fog_pars_vertex>
attribute float aDamp; varying float vDamp;
void main() { vDamp = aDamp; vec4 mvPosition = modelViewMatrix * vec4( position, 1. ); gl_Position = projectionMatrix * mvPosition;
  #include <fog_vertex>
}`, fragmentShader: `
#include <common>
#include <fog_pars_fragment>
varying float vDamp;
void main() {
  vec2 q = vWpos.xz; vec4 a = texture2D( uNoise, q * .23 ), b = texture2D( uNoise, q * .91 + .3 ), c = texture2D( uNoise, q * 3.7 ); float k = smoothstep( .18, .62, vDamp + ( a.r - .5 ) * .7 + ( b.g - .5 ) * .45 ) * smoothstep( 0., .12, vDamp ), moss = smoothstep( .40, .60, b.r * .55 + a.g * .3 + c.b * .2 + vDamp * .12 );
  vec3 m = mix( vec3( .60, .56, .49 ), vec3( .47, .67, .30 ) * ( .78 + .5 * c.b ), moss ); m = mix( m, dot( m, vec3( .3, .55, .15 ) ) * vec3( .96, 1., 1.02 ), .8 * E_NIGHT );      // by moonlight moss is grey
  k *= smoothstep( 90., 30., distance( cameraPosition, vWpos ) ); gl_FragColor = vec4( mix( vec3( 1. ), m, k ), 1. );
}` })); m.renderOrder = 1; m.raycast = () => {}; parent.add(m); return m;
}

/* ================= the water ================= */
// One mesh for everything that is wet (aPush, not aMove: what is called aMove is searched for lamps by fx.js). aFlow: kind (0 pool, 1 basin, 2 fall, 3 trough, 4 drop), across -1..1 (beyond: wet stone), way, depth. aPush: how it flows, and from where the ring waves come
class Water {
  constructor() { this.p = []; this.f = []; this.m = []; this.i = []; this.n = 0; }
  v(x, y, z, kind, e, way, d, a = 0, b = 0, c = 0, g = 0) { this.p.push(x, y, z); this.f.push(kind, e, way, d); this.m.push(a, b, c, g); return this.n++; }
  q(a, b, c, d) { this.i.push(a, b, c, a, c, d); }
  drop(x, y, z, vx, vy, vz, life, way) { const s = R(), id = [0, 1, 2, 3].map(k => this.v(x, y, z, 4, k, way, vy, vx, vz, life, s)); this.q(...id); }
  mesh(parent, u) { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(this.p, 3)); g.setAttribute('aFlow', new THREE.Float32BufferAttribute(this.f, 4)); g.setAttribute('aPush', new THREE.Float32BufferAttribute(this.m, 4)); g.setIndex(this.i); g.computeBoundingSphere();
    const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ name: 'spring', transparent: true, depthWrite: false, side: THREE.DoubleSide, fog: true, uniforms: envUniforms(u), vertexShader: WATER_V, fragmentShader: WATER_F })); m.renderOrder = 6; m.raycast = () => {}; parent.add(m); return m; }
}
const WATER_V = `
#include <common>
#include <fog_pars_vertex>
attribute vec4 aFlow, aPush; uniform float uRun, uFill; varying vec4 vFlow, vMove; varying vec3 vLoc;
void main() {
  vec3 p = position; vFlow = aFlow; vMove = aPush;
  if ( aFlow.x > .5 && aFlow.x < 1.5 ) p.y -= ( 1. - uFill ) * .34;
  if ( aFlow.x > 2.5 && aFlow.x < 3.5 ) p.y -= ( 1. - smoothstep( 0., .9, uRun ) ) * .13;
  vec3 off = vec3( 0. );
  if ( aFlow.x > 3.5 ) {   // a drop: thrown up, falls back
    float k = fract( E_TIME / aPush.z + aPush.w ), t = k * aPush.z; p += vec3( aPush.x * t, aFlow.w * t - 4.9 * t * t, aPush.y * t ); if ( aFlow.w <= 0. ) p.y = position.y - 4.9 * t * t;
    vec2 c = vec2( mod( aFlow.y, 3. ) > .5 ? 1. : -1., aFlow.y > 1.5 ? 1. : -1. ); vFlow.y = c.x; vFlow.w = c.y; float s = ( .0045 + .005 * fract( aPush.w * 7.3 ) ) * smoothstep( 1., .8, k ) * step( aFlow.z, uRun ); off = vec3( c * s * vec2( 1., 1.5 ), 0. );
  }
  vLoc = p; vec4 mvPosition = modelViewMatrix * vec4( p, 1. ); mvPosition.xyz += off; gl_Position = projectionMatrix * mvPosition;
  #include <fog_vertex>
}`;
const WATER_F = `
#include <common>
#include <fog_pars_fragment>
uniform float uRun, uFill; uniform vec2 uTurn; uniform vec4 uRing[3]; varying vec4 vFlow, vMove; varying vec3 vLoc;
vec2 turned( vec2 a ) { return vec2( a.x * uTurn.x + a.y * uTurn.y, -a.x * uTurn.y + a.y * uTurn.x ); }
void main() {
  float kind = vFlow.x, e = abs( vFlow.y ), t = E_TIME; vec3 sun = E_SUNCOL * E_SUNVIS, white = E_MID * .62 + sun * .34, v = normalize( cameraPosition - vWpos ), moon = vec3( .62, .74, 1. ) * E_MOON * smoothstep( .5, .9, E_NIGHT ); white += moon * .10; white = mix( vec3( dot( white, vec3( .3, .5, .2 ) ) ), white, .4 );
  if ( kind > 3.5 ) { float d = dot( vFlow.yw, vFlow.yw ); if ( d > 1. ) discard; gl_FragColor = vec4( white * ( .8 + .7 * ( 1. - d ) ), .75 * ( 1. - d ) ); }
  else {
    float come = kind > .5 && kind < 1.5 ? smoothstep( .015, .06, uFill ) : smoothstep( uRun, uRun - .28, vFlow.z ); if ( come < .004 ) discard; vec2 q = vWpos.xz, g; vec4 col; float front = kind < .5 || kind > 1.5 ? smoothstep( .9, .05, uRun - vFlow.z ) : 0.;
    if ( kind > 1.5 && kind < 2.5 ) {   // it falls: strands that run, with air in them
      float a = texture2D( uNoise, vec2( vFlow.y * .16 + .3, fract( vFlow.z * .42 - t * .83 ) ) ).g, b = texture2D( uNoise, vec2( vFlow.y * .34, fract( vFlow.z * .9 - t * 1.63 ) ) ).r, c = texture2D( uNoise, vec2( vFlow.y * .9 + .13, fract( vFlow.z * .33 - t * 1.21 ) ) ).g, s = smoothstep( .36, .7, a * .4 + b * .25 + c * .35 + vFlow.w * .12 + step( 3.39, vFlow.z ) * .08 );
      vec3 n = normalize( vec3( ( a - .5 ) * 1.6, .55, ( b - .5 ) * 1.6 ) ); vec3 r = reflect( -v, n ); r.y = abs( r.y ) + .05; vec3 sky = envSky( r ) * .62; sky = mix( vec3( dot( sky, vec3( .3, .5, .2 ) ) ), sky, .45 ); sky += sun * pow( max( dot( r, E_SUNDIR ), 0. ), 60. ) * .8 + moon * pow( max( dot( r, E_MOONDIR ), 0. ), 40. ) * .3;
      col = vec4( mix( sky, white * ( 1.12 - .3 * step( 3.39, vFlow.z ) ), .25 + .6 * s ), ( .16 + .62 * s ) * smoothstep( 1.02, .55, e + ( b - .5 ) * .5 ) ); if ( vFlow.z > 3.39 ) { float th = texture2D( uNoise, vec2( vFlow.y * .8 + vFlow.z * 1.7, vFlow.z * .19 ) ).g; col.rgb *= .64; col.a = ( .06 + .62 * s ) * smoothstep( .40, .62, th + ( a - .5 ) * .5 + ( c - .5 ) * .3 ) * smoothstep( -.42, .3, vFlow.w + ( a - .5 ) * .3 ) * smoothstep( 1.32, .95, vFlow.w + ( b - .5 ) * .3 ) * smoothstep( .95, .2, e + ( c - .5 ) * .7 ); float film = .38 * smoothstep( -.07, .01, vFlow.w ) * smoothstep( 1.07, .99, vFlow.w ) * smoothstep( 1.3, .85, e + ( a - .5 ) * .3 ), all = 1. - ( 1. - col.a ) * ( 1. - film ); col = vec4( mix( sky * .16 + vec3( .008, .009, .010 ), col.rgb, col.a / max( all, .003 ) ), all ); }      // the small falls of the brook run out without an edge, and the bed below them is as wet as below the pools
      if ( vFlow.z < 2.9 ) col.a *= smoothstep( -.03, .01, vLoc.y - ${LEVEL} + ( 1. - uFill ) * .34 );
    } else {
      vec2 dir = turned( vMove.xy ), w0; float k0 = fract( t * .45 ), k1 = fract( t * .45 + .5 ), bl = abs( k0 * 2. - 1. ); vec2 drift = vec2( .013, .009 ) * t;
      vec4 n0 = texture2D( uNoise, q * .83 - dir * ( k0 - .5 ) * 1.5 + drift ), n1 = texture2D( uNoise, q * .83 - dir * ( k1 - .5 ) * 1.5 + drift + .41 ); vec4 nn = mix( n0, n1, bl ); float speed = length( dir );
      g = ( nn.rb - vec2( .5 ) + ( nn.gr - .5 ) * .5 ) * ( .10 + .5 * speed ) * vec2( 1., -1. );
      vec2 l = kind < .5 ? vMove.zw : vLoc.xz - vec2( 0., ${FALLZ.toFixed(3)} ); float d = length( l ), foam = 0.; if ( kind < 1.5 ) { float far = kind < .5 ? 6. : 3.6, h = exp( -d * far ) * ( kind < .5 ? .8 : 1. ); vec2 o = turned( l / max( d, .01 ) ); g += o * ( sin( d * 46. - fract( t * 1.31 ) * 6.2832 ) + .6 * sin( d * 71. - fract( t * 2.17 ) * 6.2832 ) ) * h * .34; foam = smoothstep( kind < .5 ? .2 : .12, .01, d + ( nn.g - .5 ) * .16 ) * .8; }
      for ( int i = 0; i < 3; i++ ) { vec2 o = q - uRing[ i ].xy; float a = uRing[ i ].z, r = length( o ), w = exp( -pow( ( r - a * .55 ) * 14., 2. ) ) * max( 0., 1. - a * .55 ) * uRing[ i ].w; g += o / max( r, .01 ) * w * sin( ( r - a * .55 ) * 60. ) * .8; }
      if ( E_RAIN > .01 ) for ( int i = 0; i < 2; i++ ) { vec2 p = q * 4.3 + float( i ) * vec2( .37, .71 ), c = floor( p ), f = p - c - .5; float h = fract( sin( dot( mod( c, 57. ), vec2( 12.99, 78.23 ) ) + float( i ) ) * 4375.5 ), k = fract( t * 1.4 + h ), r = length( f - ( h - .5 ) * .4 ), w = smoothstep( .09, 0., abs( r - k * .42 ) ) * ( 1. - k ) * step( 1. - E_RAIN * .7, fract( h * 7.7 + floor( mod( t * 1.4 + h, 64. ) ) * .37 ) ); g += f / max( r, .01 ) * w * .5; }
      vec3 n = normalize( vec3( g.x, 1., g.y ) ), r = reflect( -v, n ); r.y = abs( r.y ) + .015; float up = max( v.y, .14 ), fr = ( kind < .5 ? .07 : .055 ) + .91 * pow( 1. - clamp( dot( n, v ), 0., 1. ), 3.7 );
      // it mirrors the sky between the crowns, and close to the house the white wall
      vec3 sky = envSky( r ) * .92 + sun * pow( max( dot( r, E_SUNDIR ), 0. ), 240. ) * 2.2 + moon * pow( max( dot( r, E_MOONDIR ), 0. ), 200. ) * .9; vec4 tr = texture2D( uNoise, r.xz / ( .5 + r.y ) * .34 + .2 ); vec3 crown = ( E_MID * .14 + sun * .05 ) * vec3( .62, .82, .38 ) * ( .9 + 1.5 * tr.b ); sky = mix( crown, sky, smoothstep( -.12, .16, r.y - ( kind < .5 ? .68 : .74 ) + ( tr.g - .5 ) * 1.5 ) );
      vec3 rl = vec3( r.x * uTurn.x - r.z * uTurn.y, r.y, r.x * uTurn.y + r.z * uTurn.x ); if ( rl.z < -.04 && vLoc.z < 3. && vLoc.z > 0. ) { float k = -vLoc.z / rl.z; vec2 hit = vLoc.xy + rl.xy * k; float in_ = smoothstep( .06, -.06, hit.y - ( 2.42 - .43 * hit.x * hit.x ) ) * step( abs( hit.x ), 1.45 ), hole = smoothstep( .06, -.06, max( abs( hit.x ) - .56, hit.y - 1.28 - sqrt( max( 0., .33 - hit.x * hit.x ) ) ) ) * step( .68, hit.y ); vec3 w = E_MID * .5 + sun * .22 + moon * .06; w = mix( mix( vec3( dot( w, vec3( .3, .5, .2 ) ) ), w, .3 ) * vec3( .95, .9, .8 ), crown * .5, hole ); sky = mix( sky, w, in_ ); }
      // clear and shallow: one sees the stones, a little green in the depth
      float murk = 1. - exp( -vFlow.w * ( kind > .5 && kind < 1.5 ? uFill : 1. ) / up * 1.7 ), body = murk * .62; vec3 sea = dot( E_MID * .42 + sun * .2, vec3( .3, .5, .2 ) ) * vec3( .30, .42, .21 );
      vec2 s = q - v.xz / up * vFlow.w * .7 + g * .3; float a = texture2D( uNoise, s * 1.1 + t * vec2( .021, .015 ) ).r, b = texture2D( uNoise, s.yx * 1.23 - t * vec2( .017, -.02 ) ).r, web = pow( smoothstep( .15, 1., 1. - abs( a - b ) * ( kind < .5 ? 4.6 : 3. ) ), 2.4 ) * E_SUNVIS * ( kind < .5 ? .13 : .15 ) * smoothstep( .01, .05, vFlow.w );
      foam = max( foam, max( front * .75 * smoothstep( .3, .6, nn.g ), speed > .4 ? smoothstep( .62, .8, nn.g ) * .22 : 0. ) ); float inside = smoothstep( 1.03, .84, e + ( nn.g - .5 ) * .12 ), al = clamp( fr + body + web + foam, 0., 1. ) * inside, wet = .27 * smoothstep( 1.42, .98, e + ( nn.g - .5 ) * .3 ); if ( kind > .5 ) wet = .16;
      vec3 c = ( sky * fr * ( 1. - foam ) + sea * body * ( 1. - fr ) + ( white * .8 ) * web + white * .95 * foam ) / max( fr + body * ( 1. - fr ) + web + foam, .003 ); float all = 1. - ( 1. - al ) * ( 1. - wet ); col = vec4( mix( vec3( .012, .011, .007 ), c, al / max( all, .003 ) ), all );
    }
    col.a *= come; gl_FragColor = col;
  }
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;
function spill(W) {
  // the trough behind the arch, the groove in the lip, the fall, the basin, the way out
  const T = [-1.3, -.9, -.5, -.3].map((z, i) => [-.66, -.3, 0, .3, .66].map(x => W.v(x, LIPY + .012, z, 3, x / .9, WAY.trough + i * .1, .16, 0, .12 * i / 3, 0, 0))); for (let i = 0; i < 3; i++) for (let j = 0; j < 4; j++) W.q(T[i][j], T[i][j + 1], T[i + 1][j + 1], T[i + 1][j]);
  const G = [-.3, -.12, .06, LIPZ - .06].map((z, i) => [-1, -.5, 0, .5, 1].map(e => W.v(e * lerp(.2, .125, i / 3), LIPY + .012 - .006 * i - .004 * e * e, z, 3, e * .98, WAY.trough + .3 + i * .15, .03, 0, .7, 0, 0))); for (let i = 0; i < 3; i++) for (let j = 0; j < 4; j++) W.q(G[i][j], G[i][j + 1], G[i + 1][j + 1], G[i + 1][j]);
  const n = 7, F = Array.from({ length: n + 1 }, (_, i) => { const k = i / n, z = lerp(LIPZ - .06, FALLZ, sqrt(k) * .55 + k * .45), y = lerp(LIPY - .004, .05, k ** 1.7); return [-1, -.5, 0, .5, 1].map(e => W.v(e * lerp(.125, .085, k), y, z + .02 * (1 - e * e) * k, 2, e, WAY.lip + k * .62, k, 1, 0, 0, 0)); }); for (let i = 0; i < n; i++) for (let j = 0; j < 4; j++) W.q(F[i][j], F[i][j + 1], F[i + 1][j + 1], F[i + 1][j]);
  const C = W.v(0, LEVEL, CZ, 1, 0, WAY.basin, .33), K = 28, D = [.4, .75, 1].map(q => Array.from({ length: K }, (_, i) => { const [x, z] = ring(IN * q + .004, i / K * TAU); return W.v(x, LEVEL, z, 1, q * .8, WAY.basin, .33 - .05 * q); })); for (let i = 0; i < K; i++) { const j = (i + 1) % K; W.i.push(C, D[0][i], D[0][j]); for (let k = 0; k < 2; k++) W.q(D[k][i], D[k + 1][i], D[k + 1][j], D[k][j]); }
  const sx = sin(NOTCH), cz = cos(NOTCH), S = [[OUT - .26, LEVEL + .002, .07], [OUT - .1, LEVEL - .004, .06], [OUT + .1, LEVEL - .012, .055], [OUT + .2, LEVEL - .024, .055], [OUT + .25, LEVEL - .09, .05], [OUT + .285, .22, .045], [OUT + .3, .1, .045]].map(([r, y, w], i) => [-1, 0, 1].map(e => W.v(sx * r + cz * w * e, y, CZ + cz * r - sx * w * e, i > 2 ? 2 : 3, e * .98, WAY.spout + i * .06, i > 2 ? (i - 2) / 4 : .02, i > 2 ? 1 : sx * .8, i > 2 ? 0 : cz * .8, 0, 0))); for (let i = 0; i < 6; i++) { if (i === 2) continue; for (let j = 0; j < 2; j++) W.q(S[i][j], S[i][j + 1], S[i + 1][j + 1], S[i + 1][j]); }
  { const a = S[2], c = S[3]; for (let j = 0; j < 2; j++) W.q(a[j], a[j + 1], c[j + 1], c[j]); }
  for (let i = 0; i < 16; i++) W.drop(jit(.07), LEVEL, FALLZ + jit(.05), jit(.5), .7 + R() * .8, jit(.5), .26 + .18 * R(), WAY.basin); for (let i = 0; i < 6; i++) W.drop(sx * (OUT + .3) + jit(.05), .1, CZ + cz * (OUT + .3) + jit(.05), jit(.3), .4 + R() * .5, jit(.3), .22 + .1 * R(), WAY.brook);
  for (let i = 0; i < 7; i++) W.drop(jit(.5), 1.3 + .3 * R(), -.5 - .5 * R(), 0, 0, 0, .8 + 1.4 * R(), .5);      // from the roof of the vault
}

/* ================= frogs and dragonflies ================= */
function frogShape() {
  const b = new Batch(900), SKIN_ = { ...PLAIN, tint: '#6f8a3a', rough: .3, vary: .05 }, back = tone('#6b8b36'), spot = tone('#3c4a22'), belly = tone('#dcd6b0'), line = tone('#a9bd62'), ell = (x, y, z, rx, ry, rz, o = {}) => b.sheet(o.k || 8, o.n || 6, (u, v) => { const a = u * TAU, p = v * PI, X = sin(p) * cos(a), Y = cos(p), Z = sin(p) * sin(a), k = o.plain ? 0 : sstep(.55, .7, cloud(X * 5 + 3, Z * 5 + Y)), stripe = o.plain ? 0 : exp(-((X / .13) ** 2)) * sstep(.2, .6, Y); return [x + X * rx, y + Y * ry + (o.tilt || 0) * Z * rz, z + Z * rz, 1, mix(mix(mix(back, spot, k * .8), line, stripe), belly, sstep(-.1, -.5, Y))]; });
  b.use(SKIN_); ell(0, .024, -.004, .021, .018, .034, { tilt: .42 }); ell(0, .038, .027, .018, .012, .02, { n: 5 }); for (const s of [-1, 1]) { b.use(PLAIN, { tint: '#c9a640', rough: .1 }).ball(s * .0125, .0495, .029, .0058, 7); b.use(PLAIN, { tint: '#15130e', rough: .05 }).ball(s * .0165, .0502, .0305, .0036, 6);
    b.use(SKIN_); ell(s * .021, .015, -.016, .009, .011, .021, { plain: 1, k: 6, n: 5 }); b.use(SKIN_).tube([[s * .024, .012, .0], [s * .03, .006, -.022], [s * .027, .003, -.03]], .0045, { k: 5 }).tube([[s * .027, .003, -.03], [s * .034, .002, -.01], [s * .038, .0015, .002]], q => .0035 - .001 * q, { k: 4 }).tube([[s * .015, .028, .018], [s * .023, .016, .024], [s * .02, .004, .03], [s * .024, .0015, .037]], q => .0042 - .0018 * q, { k: 5 }); }
  return geometry(b);
}
function flyShape() {
  const b = new Batch(300), wing = { ...PLAIN, tint: '#b4c8c6', rough: .3, vary: 0 }; b.use(PLAIN, { tint: '#1c3f8c', rough: .2, metal: .4 }).tube([[0, 0, .014], [0, .002, .006], [0, 0, -.004], [0, -.001, -.02], [0, -.002, -.044]], q => q < .3 ? .0045 : .0022, { k: 6, cap: 1 }).ball(0, .001, .017, .0042, 6);
  for (const s of [-1, 1]) for (const [z, a] of [[.005, .16], [-.004, -.2]]) for (const flip of [false, true]) b.use(wing).sheet(5, 1, (u, v) => [s * .047 * u, .003 + .005 * u * u, z + a * .047 * u + (v - .5) * .012 * sin(PI * (.1 + .86 * u)) ** .6], { flip });      // narrow at the body, round at the tip
  return geometry(b);
}

// what throws the shadow: boxes in place of thirty thousand triangles. The little stones of the brook lie flat, nobody misses theirs
function casts(b, P) {
  for (const s of [-1, 1]) { crude(b, s * .98, -.2, -DEPTH / 2 - .1, .76, EAVE + .2, DEPTH - .5); crude(b, s * .93, 1.72, -DEPTH / 2, .62, .28, DEPTH - .2); } crude(b, 0, -.2, -DEPTH / 2 - .15, 1.24, .78, DEPTH - .6); crude(b, 0, .4, -2.05, 1.3, 1.6, 1.1); crude(b, 0, 2.14, -DEPTH / 2, 1.36, .18, DEPTH - .2);
  for (let i = 0; i < 10; i++) { const a = i / 10 * TAU, [x, z] = ring((IN + OUT) / 2, a); crude(b, x, -.1, z, .56, RIM + .08, .2, a); }
  for (const [x0, x1] of [[-6.4, -W2], [W2, 7]]) for (let i = 0, n = 6; i < n; i++) { const a = lerp(x0, x1, (i + .5) / n), T = P.land(a, -3.5) + .1, f = max(0, abs(a) - 1.35), front = -.95 - .1 * f - .32 * noise2(a * .8 + 4, 2) - .5 * sstep(4.5, 7, abs(a)), y = P.land(a, front) - .3; if (T - y > .5) crude(b, a, y, (front - 3.7) / 2, (x1 - x0) / n, T - y - .12, 3.7 + front); }
  for (const [a, z, s, q] of [[-2.15, -.15, .42, .5], [-4.1, .1, .5, .42], [2.2, -.2, .5, .62], [4.3, -.2, .55, .5]]) crude(b, a, P.land(a, z) - .1, z, s * 1.3, q, s, .4);
  const [bx, bz, ba] = BENCH; crude(b, bx, P.seen(bx, bz) + .3, bz, 1.58, .14, .36, ba); for (const s of [-.5, .5]) crude(b, bx + s * cos(ba), P.seen(bx, bz) - .1, bz - s * sin(ba), .2, .45, .3, ba);
}

/* ================= all together ================= */
// the outline of the jug: [radius, height, light]. sources/scenery/jug draws its picture for the bag from it
export const JUG = [[.06, 0], [.075, .008], [.118, .1], [.128, .165], [.112, .235], [.066, .29], [.05, .318], [.052, .35], [.066, .372], [.06, .378], [.044, .35], [.04, .32, .5], [0, .3, .3]];
export function makeSpring(world) {
  sow(1712); const [X, Z, turn] = SPRING, c = cos(turn), s = sin(turn), y = H(X, Z), root = new THREE.Group(); root.position.set(X, y, Z); root.rotation.y = turn; root.name = 'spring'; world.add(root);
  const out = (a, b) => [X + a * c + b * s, Z - a * s + b * c], local = (x, z) => [(x - X) * c - (z - Z) * s, (x - X) * s + (z - Z) * c], land = (a, b) => H(...out(a, b)) - y;
  const ray = new THREE.Raycaster(), from = V3(), down = V3(0, -1, 0), known = new Map(), look = (i, j) => { const k = i * 4096 + j; let h = known.get(k); if (h === undefined) { const [x, z] = out(i * .3, j * .3); ray.set(from.set(x, 99, z), down); const q = ray.intersectObjects(GROUND, false)[0]; h = (q ? q.point.y : H(x, z)) - y; known.set(k, h); } return h; };
  const seen = (a, b) => { const p = a / .3, q = b / .3, i = floor(p), j = floor(q), u = p - i, v = q - j; return lerp(lerp(look(i, j), look(i + 1, j), u), lerp(look(i, j + 1), look(i + 1, j + 1), u), v); };      // the ground as it is drawn
  const P = { y, turn, out, local, land, seen, decks: [], wall(a, b, hw, hd, h, q = 0) { const [x, z] = out(a, b); return solid({ x, z, hw, hd, turn: turn + q, y: y + h }); }, post(a, b, r, h) { const [x, z] = out(a, b); return solid({ x, z, r, y: y + h }); } };
  const T1 = tile(root, out(1.5, 7), 10, 150), T2 = tile(root, out(1.5, 7), 10, 46), T3 = tile(root, out(0, 1), 3, 40);
  const candle = new THREE.Vector3(), own = { ...SKINNED, uLamp: { value: candle } }, solidM = skinned('', {}, own), leafM = leafy({ ...own, uLeaf: { value: leafSkin() } }), b = new Batch(30000), t = new Batch(26000), b2 = new Batch(20000), t2 = new Batch(20000), W = new Water();      // b, t: stone and leaves of the house, b2, t2: those of the brook. Who looks down to the sea has the house behind them
  house(b, t); basin(b, t); bank(b, t, P); const { C, pools, rows, bank: beside } = brook(b2, t2, P, W); floorOf(b, t, t2, P, C, beside); casts(b, P); P.post(0, CZ, OUT + .02, RIM);
  shade([b, t, b2, t2], { cell: .15, ground: seen, soft: [t, t2], lift: .42, low: .2 });
  // the candle lights its niche and a breath of the wall around it. Worked out here, the grid of shade() is too coarse for something so small
  for (const B of [b, t]) for (let i = 0; i < B.n; i++) { const a = i * 3, x = B.p[a] - 1.085, y_ = B.p[a + 1] - 1.19, z = B.p[a + 2] + .08, d = hypot(x, y_, z); if (d > .7 || z < -.2 || abs(B.p[a] - 1) > .46) continue; const f = max(0, -(x * B.nor[a] + y_ * B.nor[a + 1] + z * B.nor[a + 2]) / d); B.c[i * 12 + 7] = 255 * sqrt(min(1, (z < .075 ? .3 + .7 * f : .2) * .03 / (d * d + .03))); }
  piece(b, solidM, T1, { near: 34, far: 1e3 }); damp(P, C, T1, rows); piece(b2, solidM, T1, { near: 34, far: 1e3, shadow: false }); const green = [t, t2].map(q => piece(q, leafM, T2, { shadow: false }));
  spill(W); const u = { uRun: { value: 0 }, uFill: { value: 0 }, uTurn: { value: new THREE.Vector2(c, s) }, uRing: { value: [0, 1, 2].map(() => new THREE.Vector4(0, 0, 9, 0)) } }, water = W.mesh(T1, u); water.visible = false;

  /* ---------- the jug on the rim ---------- */
  const jug = new THREE.Group(); { const q = new Batch(1200); q.use(CLAY, { tint: '#c08a5e', vary: .03 }).lathe(JUG, 16); q.use(CLAY, { tint: '#b27e54' }).tube([[0, .345, -.05], [0, .37, -.1], [0, .33, -.145], [0, .25, -.145], [0, .195, -.115]], .013, { k: 6 }).tube([[0, .27, .075], [0, .31, .118], [0, .345, .138]], n => .019 - .008 * n, { k: 7 });
    q.use(CLAY, { tint: '#8d5a3a' }); for (const h of [.208, .222]) q.lathe([[.1235 - (h - .2) * .35, h], [.1245 - (h - .2) * .35, h + .004], [.1225 - (h - .2) * .35, h + .008]], 16); shade([q], { cell: .04, low: .3 }); piece(q, M.solid, jug, { near: 45 }); }
  const [jx, jz] = ring((IN + OUT) / 2, -.92); jug.position.set(jx, RIM + .006, jz); jug.rotation.y = .5; T3.add(jug);

  /* ---------- what blocks the vault: branch, stones, nest, and where the hand takes hold of them ---------- */
  const CLOG = [[-.45, .98, .25], [.1, .84, .02], [.28, .92, -.42]];
  const clogs = [0, 1, 2].map(k => { const g = new THREE.Group(), q = new Batch(2600), dead = ['#6d5638', '#80653f', '#5a4830', '#94774a'], leaves = (n, f) => { for (let i = 0; i < n; i++) { const [p, m, r] = f(i); q.use({ skin: 'posy', tint: pick(dead), rough: .9, vary: .2, su: 1, sv: 1 }).card([p[0] - r / 2, p[1], p[2] + r * .3], [r, 0, 0], [m[0] * r, m[1] * r, -m[2] * r], [jit(.4), 1, .5], { uv: pick([[.5, 0, 1, .5], [0, 0, .5, .5]]) }); } };
    if (k === 0) { q.use(BARK, { tint: '#8b7458' }); limb(q, [[-.72, .86, .34], [-.35, 1.02, .12], [.05, 1.0, -.1], [.42, 1.16, -.22], [.62, 1.34, -.3]], .055, .024, { k: 7, n: 12, light: tone('#a08a6c'), dark: tone('#54432f') }); for (const [p, e] of [[[-.35, 1.02, .12], [-.42, 1.36, .34]], [[.05, 1, -.1], [.2, .8, .3]], [[.25, 1.08, -.16], [.3, 1.42, .1]], [[-.1, 1.01, 0], [-.26, .82, .36]]]) { const m = p.map((v, i) => (v + e[i]) / 2 + jit(.05)); q.use(BARK, { tint: '#7d6850' }).tube([p, m, e], n => .018 - .011 * n, { k: 5 }); for (let i = 0; i < 6; i++) { const s_ = .16 + .08 * R(); q.use({ skin: 'twig', tint: pick(['#86683a', '#9a7a45', '#6f5a36']), rough: .9, vary: .2, su: 1, sv: 1 }).card([lerp(m[0], e[0], i / 5) - s_ / 2, lerp(m[1], e[1], i / 5), lerp(m[2], e[2], i / 5)], [s_, 0, jit(.08)], [jit(.1), s_ * (i % 2 ? .7 : -.6), .1], [jit(.5), .6, .7]); } } }
    if (k === 1) for (const [x, y_, z, r] of [[-.36, .8, -.02, .13], [-.12, .79, .03, .1], [.08, .8, -.04, .14], [.32, .79, .0, .12], [-.24, .93, -.1, .11], [.0, .95, -.08, .1], [.22, .94, -.12, .12], [-.44, .77, .12, .06], [.42, .76, .13, .05]]) { const n0 = q.n; q.use(LIME, { tint: pick(PALES), su: 1.4, sv: 1.4 }).rock(x, y_, z, r * 1.15, r * .8, r, { n: 3, dent: .14 }); weather(q, n0, { moss: .5 }); }
    if (k === 2) { q.use(PLAIN, { tint: '#4d3f2b', rough: .95 }).sheet(12, 4, (a, v) => { const n = a * TAU, r = (1 - v) * (1 + .12 * sin(n * 3)); return [cos(n) * r * .52, .74 + .26 * (1 - (1 - v) ** 2) + .03 * noise2(cos(n) * 4 + v * 5, sin(n) * 4), -.5 - sin(n) * r * .34]; }, { flip: false }); leaves(90, i => { const a = i * 2.4, r = sqrt(i / 90), x = cos(a) * r * .52, z = sin(a) * r * .34; return [[x, .74 + .25 * (1 - r * r) + .02 * R(), -.5 + z], [jit(.6), .25 + .5 * R(), .8], .12 + .07 * R()]; }); for (let i = 0; i < 16; i++) { const a = R() * TAU, x = cos(a) * .4, z = -.5 + sin(a) * .25; q.use(BARK, { tint: '#6a5640' }).stick([x, .82 + .12 * R(), z], [x + jit(.35), .86 + .16 * R(), z + jit(.25)], .006, 4); } }
    shade([q], { cell: .07, low: .3, ground: () => .6 }); const c = CLOG[k]; piece(q, M.thin, g, { near: 60 }).geometry.translate(-c[0], -c[1], -c[2]); g.position.set(...c); T3.add(g); return g; });

  /* ---------- frogs: [place on land, place in the water] ---------- */
  const spots = [-.45, .95, -1.75].map(a => { const p = ring(.89, a), w = ring(.42, a); return [p[0], RIM + .004, p[1], w[0], LEVEL, w[1]]; }); for (const [i, sd] of [[1, 1], [4, -1]]) { const p = pools[min(i, pools.length - 1)], [x, z, dx, dz] = C.at(lerp(p.s, p.e, .55)), d = p.w + .1; spots.push([x - dz * d * sd, p.y + .055, z + dx * d * sd, x, p.y, z]); }
  const N = spots.length, frogs = new THREE.InstancedMesh(frogShape(), M.solid, N), FR = spots.map((p, i) => ({ p, k: 0, state: 'sit', t: i * 1.7, wait: 0, a: atan2(p[3] - p[0], p[5] - p[2]) + jit(.9), s: 1.15 + .35 * R() })); frogs.frustumCulled = false; frogs.castShadow = true; frogs.receiveShadow = true; T3.add(frogs);
  const flies = new THREE.InstancedMesh(flyShape(), M.glass, 3); flies.frustumCulled = false; flies.renderOrder = 7; T3.add(flies); const m4 = new THREE.Matrix4(), e4 = new THREE.Euler(), q4 = new THREE.Quaternion(), p4 = V3(), s4 = V3();
  let on = false, clock = 0, rings = 0; const place = (mesh, i, x, y_, z, ry, rx, sx, sy, sz) => { mesh.setMatrixAt(i, m4.compose(p4.set(x, y_, z), q4.setFromEuler(e4.set(rx, ry, 0, 'YXZ')), s4.set(sx, sy, sz))); };
  // a ring on the water where something went in. Three at a time are enough
  function wave(a, b_) { const [x, z] = out(a, b_), r = u.uRing.value[rings++ % 3]; r.set(x, z, 0, 1); }
  // every frame, as long as the place is near. who: [x, z] of the one who walks; plop: called when a frog jumps in
  function update(dt, who, plop) {
    clock = (clock + dt) % 1000; for (const r of u.uRing.value) if (r.w) { r.z += dt; if (r.z > 1.9) r.w = 0; } candle.set(1, .54, .21).multiplyScalar(on ? clamp((.45 - ENV.sunVis) * 3) * (1.1 + .12 * sin(clock * 11) + .08 * sin(clock * 17.3)) : 0); if (!T3.visible) return;
    const [a, b_] = local(who[0], who[1]); frogs.visible = u.uFill.value > .9 || u.uRun.value > 20;
    if (frogs.visible) { FR.forEach((f, i) => { const p = f.p, g = hypot(a - p[0], b_ - p[2]); f.t += dt; let x = p[0], y_ = p[1], z = p[2], k = 1, long = 1, tilt = 0;
        if (f.state === 'sit') { y_ += .001 * sin(f.t * 5); k = 1 + .03 * sin(f.t * 7); if (g < 1.9 + .25 * (i % 3) && f.t > .5) { f.state = 'jump'; f.t = -.09 * (i % 3); } }
        else if (f.state === 'jump' || f.state === 'back') { const go = f.state === 'jump' ? clamp(f.t / .36) : 1 - clamp(f.t / .5), h = f.state === 'jump' ? .17 : .1; x = lerp(p[0], p[3], go); z = lerp(p[2], p[5], go); y_ = lerp(p[1], p[4] - .06, go) + 4 * h * go * (1 - go); long = 1 + .5 * sin(go * PI); tilt = (go - .45) * 1.3; if (f.t >= (f.state === 'jump' ? .36 : .5)) { if (f.state === 'jump') { f.state = 'under'; wave(p[3], p[5]); plop?.(g); f.wait = 9 + 8 * R(); } else { f.state = 'sit'; } f.t = 0; } }
        else { k = 0; if (f.t > f.wait && g > 5) { f.state = 'back'; f.t = 0; wave(p[3], p[5]); } }
        place(frogs, i, x, y_, z, f.a, tilt, f.s * (k ? 1 / sqrt(long) : 0), f.s * k, f.s * long * (k ? 1 : 0)); }); frogs.instanceMatrix.needsUpdate = true; }
    flies.visible = ENV.sunVis > .35 && ENV.rain < .1 && ENV.night < .3; if (flies.visible) { for (let i = 0; i < 3; i++) { const q = clock * (.23 + .05 * i) + i * 2.1, h = q % 1, hold = floor(q), w = sstep(.0, .22, h), P_ = n => [2.6 * noise2(n * 7.3 + i, 2) + (i ? 1.1 : .2), .75 + .35 * noise2(n * 3.1, i + 5), 2.1 + 2.2 * noise2(n * 5.7 + i * 3, 9)], A = P_(hold), B = P_(hold + 1), x = lerp(A[0], B[0], w) + .02 * sin(clock * 5 + i), y_ = lerp(A[1], B[1], w) + .02 * sin(clock * 7.7 + i), z = lerp(A[2], B[2], w); place(flies, i, x, y_, z, atan2(B[0] - A[0], B[2] - A[2]), 0, 1.35, 1.35, 1.35); } flies.instanceMatrix.needsUpdate = true; }
  }
  // k: metres of water, f: how full the basin. Without numbers: everything runs, or nothing
  function set(k, f) { u.uRun.value = k; u.uFill.value = f; water.visible = k > .001 || f > 0; }
  const total = WAY.brook + C.L + 1.2, first = pools[0], at6 = lerp(first.s, first.e, .6), dp = C.at(at6), cp = C.at(max(first.s, at6 - 1.2)), side = first.w + .62, near = first.w + .34;
  // what a finger finds: shapes that nobody sees, for the things that are part of the masonry
  const feel = (g, x, y_, z, ry = 0) => { const m = new THREE.Mesh(g, M.solid); m.position.set(x, y_, z); m.rotation.y = ry; m.visible = false; root.add(m); return m; };
  const touch = { basin: feel(new THREE.CylinderGeometry(OUT, OUT, RIM, 14), 0, RIM / 2, CZ), niche: feel(new THREE.BoxGeometry(.46, .66, .4), 1, 1.3, -.1), bench: feel(new THREE.BoxGeometry(1.64, .5, .46), BENCH[0], P.seen(BENCH[0], BENCH[1]) + .24, BENCH[1], BENCH[2]) };
  return { root, jug, clogs, touch, total, WAY, out, local, y, set, update, wave, parts: { b, t, green, water, frogs }, C, pools,
    run(yes) { on = yes; set(yes ? 99 : 0, yes ? 1 : 0); for (const d of P.decks) d.sound = yes ? 'water' : 'stone'; },
    // how near is the water? For the sound: distance to the basin and to the brook
    away(x, z) { const [a, b_] = local(x, z); let m = 1e9; for (let i = 0; i <= 12; i++) { const p = C.at(C.L * i / 12); m = min(m, hypot(a - p[0], b_ - p[1])); } return [hypot(a, b_ - .5), m]; },
    wake() { FR.forEach((f, i) => { f.state = 'under'; f.t = 0; f.wait = .4 + i * .7; }); },
    drink: { from: out(dp[0] + dp[3] * side * -1, dp[1] + dp[2] * side), to: out(dp[0], dp[1]), beside: [out(cp[0] - cp[3] * near, cp[1] + cp[2] * near), out(cp[0], cp[1])] } };      // beside: the moss towards the basin, for whoever is small and black and would not be seen among the ferns
}
