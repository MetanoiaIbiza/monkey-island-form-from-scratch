// The crossing to Es Vedrà. The player sits at the stern with a hand on the tiller, the dog keeps watch in the bow, Tomeu minds the sail.
// The wind comes from the west, gusts lie on the water as dark patches, reefs wait below the rock, dolphins come along, the sun goes down while the island grows.
// Order in this file: course - reefs, foot of the island and gate - wake, gusts, dolphins, birds - people in the boat - display - the trip.
import * as THREE from '../lib/three.js';
import { GFX, GLSL_LAND, LITE, envUniforms, mirrored } from './core.js';
import { seeded, fbm, lerp, sstep } from './terrain.js';
import { GLSL_WAVES, SURF_V, SURF_F } from './sea.js';
import { fill, line as course } from '../marks.js';

const { sin, cos, abs, min, max, floor, sqrt, hypot, sign, atan2, acos, exp, PI } = Math, TAU = PI * 2, clamp = (x, a = 0, b = 1) => x < a ? a : x > b ? b : x, wrap = a => atan2(sin(a), cos(a));
const V3 = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), RIGHT = V3(1, 0, 0), UP = V3(0, 1, 0), AHEAD = V3(0, 0, 1);

/* ================= course ================= */
const START = [15, -9.5], CAVE = [-10.6, -431], WIND = [.985, .17], HOME = [98, 16];      // HOME: between bar and church
// reefs: x, z, size. Gusts: x, z of the middle, 17 x 10.5 metres
const ROCKS = [[-7, -82, 3.0], [36, -92, 2.4], [58, -72, 2.0], [-4, -131, 3.9], [-35, -122, 2.6], [40, -152, 3.3], [-16, -179, 3.5], [-50, -174, 2.3], [21, -206, 2.9], [50, -216, 4.0], [-31, -238, 3.2], [3, -264, 4.2], [36, -277, 2.7], [-54, -286, 3.1], [-15, -317, 2.9], [17, -331, 3.6], [-42, -349, 3.5], [44, -353, 4.4], [2, -374, 2.4]];
// boats at anchor in the bay (AT_ANCHOR in boats.js of the village) are in the way like rocks
const SOLID = [...ROCKS, [-16, -21, 2.2], [31, -25, 2.2], [63, -17, 2.2], [-39, -17, 2.2], [52.6, -8.6, 2.2]];
const GUSTS = [[16, -108], [-17, -149], [8, -178], [34, -243], [-20, -271], [12, -300], [-20, -345]], GX = 17, GZ = 10.5;

/* ================= rock ================= */
// Limestone in beds: every layer is a slab with its own flat sides and sharp corners, between the layers lie ledges. All slabs of one group go into one mesh
class Stone {
  constructor() { this.p = []; this.a = []; this.i = []; this.edge = []; this.ledges = []; }
  // rows of points (each [x, y, z, light]) that close to a ring; its own corners, so the edges between the rings stay sharp
  ring(rows) { const n = rows[0].length, o = this.p.length / 3; for (const r of rows) for (const q of r) { this.p.push(q[0], q[1], q[2]); this.a.push(q[3], q[4] || 0); }
    for (let j = 0; j < rows.length - 1; j++) for (let k = 0; k < n; k++) { const a = o + j * n + k, b = o + j * n + (k + 1) % n; this.i.push(a, a + n, b, b, a + n, b + n); } }
  // a rock of several beds from the sea floor to `top`. rx, rz: half its size, slim: how much is left at the top. The corners of the beds stand above each other, the ledges between them are wide here and gone there
  stack(x, z, rx, rz, top, seed, { beds = 4, lean = .16, slim = .45, n = LITE ? 26 : 38, foam = true, base = -1.9 } = {}) {
    const R = seeded(seed), m = 6 + floor(R() * 3), a0 = R() * TAU, sides = Array.from({ length: m }, (_, i) => [a0 + (i + (R() - .5) * .7) * TAU / m, .78 + R() * .28]), A = Array.from({ length: n }, (_, i) => i / n * TAU);
    let r = A.map(a => { let d = 1.3; for (const [b, l] of sides) { const c = cos(a - b); if (c > .25) d = min(d, l / c); } return d * 1.1 * (1 + (fbm(cos(a) * 1.7 + seed, sin(a) * 1.7, 3) - .45) * .22); });
    const w = Array.from({ length: beds }, () => .4 + R() * 1.2), sum = w.reduce((a, b) => a + b), wave = (i, b, f) => fbm(cos(A[i]) * f + b * 3.1 + seed, sin(A[i]) * f + b, 2) * 1.35, at = (i, k, y, l) => { const c = cos(A[i]) * k * rx, s = sin(A[i]) * k * rz; return [x + c, y + (y > -.5 ? lean * c * min(1, (y + .5) / 1.2) : 0), z + s, l, 0]; };
    if (foam) this.edge.push({ ring: true, p: r.map((k, i) => [x + cos(A[i]) * k * rx * .97, z + sin(A[i]) * k * rz * .97]) });
    let y0 = A.map(() => base), h = .1; for (let b = 0; b < beds; b++) { h += w[b] / sum * (top - .1); const last = b === beds - 1, thick = w[b] / sum * top, y1 = A.map((_, i) => max(y0[i] + .12, h + (wave(i, b, 1.3) - .6) * thick * .7)), shrink = (1.1 - slim) / 1.1 / beds, tip = r.map((k, i) => k * (.975 - .02 * wave(i, b + 9, 2)));
      this.ring([A.map((_, i) => at(i, r[i], y0[i], b ? .45 : .9)), A.map((_, i) => at(i, r[i] * (.99 + .05 * (wave(i, b + 5, 2.6) - .5)), lerp(y0[i], y1[i], .5), .85)), A.map((_, i) => at(i, tip[i], y1[i], 1))]);
      const next = last ? r.map(() => .03) : r.map((k, i) => k * (1 - shrink * clamp(3.4 * wave(i, b + 2, 1.1) - 1.05, .08, 2.6))); const y2 = A.map((_, i) => last ? h + top * .10 : y1[i] + .04 * thick);
      this.ring([A.map((_, i) => at(i, tip[i], y1[i], 1)), A.map((_, i) => at(i, lerp(tip[i], next[i], .5), lerp(y1[i], y2[i], .6) + (wave(i, b + 7, 2) - .55) * .12 * thick, .95)), A.map((_, i) => at(i, next[i], y2[i], last ? 1 : .6))]);
      for (let j = 0; j < 4; j++) { const i = floor(R() * n), q = at(i, lerp(tip[i], next[i], .3 + .4 * R()), y1[i], 1); if (last || tip[i] - next[i] > .12) this.ledges.push([q[0], q[1], q[2], last ? 1 : .7]); }
      r = next; y0 = y2; }
  }
  bush(x, y, z, s, seed) { const R = seeded(seed), n = 7, rows = []; for (const [r, h, l] of [[.55, -.12, .35], [1, .22, .6], [.86, .56, .85], [.42, .82, 1], [.04, .92, 1]]) rows.push(Array.from({ length: n }, (_, i) => { const a = (i + r) / n * TAU, w = r * (.75 + .5 * R()); return [x + cos(a) * w * s, y + (h + (R() - .5) * .14) * s * .85, z + sin(a) * w * s, l, 2]; })); this.ring(rows); }
  mesh(mat, name) { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(this.p, 3)); g.setAttribute('rock', new THREE.Float32BufferAttribute(this.a, 2)); g.setIndex(this.i); g.computeVertexNormals(); g.computeBoundingSphere(); const m = new THREE.Mesh(g, mat); m.name = name; return m; }
  // white water along everything that stands in the sea: lines for the surf shader of sea.js
  foam(size) { const P = [], O = [], I = []; for (const { p: E, ring, k: wide = 1 } of this.edge) { const n = E.length, pick = i => ring ? E[(i + n) % n] : E[clamp(i, 0, n - 1)]; let l = 0; for (let i = 0; i < (ring ? n + 1 : n); i++) { const a = pick(i - 1), q = pick(i), b = pick(i + 1); let nx = b[1] - a[1], nz = a[0] - b[0]; const d = hypot(nx, nz) || 1; nx /= d; nz /= d; if (i) { l += hypot(q[0] - a[0], q[1] - a[1]); const v = P.length / 3; I.push(v - 2, v - 1, v, v, v - 1, v + 1); } P.push(q[0], l, q[1], q[0], l, q[1]); O.push(nx, nz, 0, size * wide, nx, nz, 1, size * wide); } }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('out4', new THREE.Float32BufferAttribute(O, 4)); g.setIndex(I); return g; }
}
// how far the island of vedra.js reaches out: its front is drawn once from the sea into a small picture of depths. at(x, y) = z of the rock there
const FACE = { x0: -115, x1: 85, y0: -3, y1: 77, w: 400, h: 160 };
async function front(renderer, isle) {
  const { x0, x1, y0, y1, w, h } = FACE, rt = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }), cam = new THREE.OrthographicCamera(x0, x1, y1, y0, 0, 400), scene = new THREE.Scene(), old = renderer.getRenderTarget(), hue = renderer.getClearColor(new THREE.Color()), alpha = renderer.getClearAlpha(), auto = renderer.shadowMap.autoUpdate, raw = new Uint16Array(w * h * 4), out = [0, 1, 2].map(() => new Float32Array(w * h));
  const m = new THREE.Mesh(isle.geometry, new THREE.ShaderMaterial({ side: THREE.DoubleSide, vertexShader: 'varying vec3 vZ; void main() { vZ = vec3( position.z, uv ); gl_Position = projectionMatrix * viewMatrix * vec4( position, 1. ); }', fragmentShader: 'varying vec3 vZ; void main() { gl_FragColor = vec4( vZ.x + 440., vZ.yz, 1. ); }' })); m.frustumCulled = false; scene.add(m); cam.position.set(0, 0, -300); cam.updateMatrixWorld();
  renderer.shadowMap.autoUpdate = false; renderer.setRenderTarget(rt); renderer.setClearColor(0, 0); renderer.clear(); renderer.render(scene, cam); renderer.setRenderTarget(old); renderer.setClearColor(hue, alpha); renderer.shadowMap.autoUpdate = auto;
  // read without waiting for the graphics chip, so the start of the game is not held up. The library leaves its buffer bound meanwhile, that would disturb others
  const job = renderer.readRenderTargetPixelsAsync(rt, 0, 0, w, h, raw), gl = renderer.getContext(); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null); await job; rt.dispose(); m.material.dispose();
  { let hit = 0; for (let i = 3; i < raw.length; i += 4) if (raw[i]) hit++; if (hit < w * h * .1) throw new Error('nothing could be read'); }      // a chip that refuses to hand over such numbers gives zeros: better the far rock than a flat wall
  for (let i = 0; i < w * h; i++) for (let k = 0; k < 3; k++) out[k][i] = raw[i * 4 + 3] ? THREE.DataUtils.fromHalfFloat(raw[i * 4 + k]) - (k ? 0 : 440) : k ? 0 : -500;
  return (x, y, k = 0) => { const u = clamp((x - x0) / (x1 - x0) * w - .5, 0, w - 1.001), v = clamp((y - y0) / (y1 - y0) * h - .5, 0, h - 1.001), i = floor(u), j = floor(v), a = u - i, b = v - j, o = out[k], p = j * w + i; return lerp(lerp(o[p], o[p + 1], a), lerp(o[p + w], o[p + w + 1], a), b); };
}
// the island once more round the cave, this time with real ledges: rows of corners follow the beds of the stone. Colours and light are those of vedra.js
const SKIN = { x0: -66, x1: 48, y1: 46, bed: 3.9, lean: .30 };
function skinGeometry(deep) {
  const { x0, x1, y1, bed, lean } = SKIN, dx = LITE ? 1.25 : .8, nx = Math.ceil((x1 - x0) / dx), P = [], U = [], O = [], I = [], beds = [], step = [[.03, 1], [.36, .8], [.7, .35], [.97, -.55]]; for (let k = Math.floor((-3 + lean * x0) / bed); k < (y1 + lean * x1) / bed; k++) for (const [f, r] of step) beds.push([k, f, r]);
  const w = nx + 1, X = [], Y = [], at = p => max(deep(X[p], Y[p]), -454), rim = new Uint8Array(beds.length * w); beds.forEach(([k, f]) => { for (let i = 0; i < w; i++) { const x = lerp(x0, x1, i / nx); X.push(x); Y.push(clamp((k + f + .5 * (fbm(x * .045 + k * 7, k, 2) - .45)) * bed - lean * x, -3, y1 + 1)); } });
  // corners slide to the rim of the cave and of other steps, so that these edges are sharp and not a saw
  const snap = (p, q) => { if (rim[p] || rim[q]) return; const za = at(p), zb = at(q); if (abs(za - zb) < 3.2) return; const xa = X[p], ya = Y[p], xb = X[q], yb = Y[q], l = hypot(xb - xa, yb - ya); if (l < .2) return; let a = 0, b = 1; for (let i = 0; i < 7; i++) { const m = (a + b) / 2, z = max(deep(lerp(xa, xb, m), lerp(ya, yb, m)), -454); if (abs(z - za) < abs(z - zb)) a = m; else b = m; } const g = .27 / l, c = max(0, a - g), d = min(1, a + g); X[p] = lerp(xa, xb, c); Y[p] = lerp(ya, yb, c); X[q] = lerp(xa, xb, d); Y[q] = lerp(ya, yb, d); rim[p] = rim[q] = 1; };
  for (let j = 0; j < beds.length; j++) for (let i = 0; i < nx; i++) snap(j * w + i, j * w + i + 1); for (let j = 0; j < beds.length - 1; j++) for (let i = 0; i < w; i++) snap(j * w + i, j * w + i + w);
  beds.forEach(([k, , r], j) => { for (let i = 0; i < w; i++) { const p = j * w + i, x = X[p], y = Y[p], z = deep(x, y), e = .7, still_ = rim[p] ? 0 : 1, gx = still_ * clamp((deep(x + e, y) - deep(x - e, y)) / (2 * e), -3, 3), gy = still_ * clamp((deep(x, y + e) - deep(x, y - e)) / (2 * e), -2, 2), l = hypot(gx, gy, 1);
    const fade = sstep(0, 6, min(x - x0, x1 - x)) * sstep(y1, y1 - 6, y), how = clamp(fbm(x * .11 + k * 5.3, k * 1.7, 3) * 2.6 - .75), rough = (fbm(x * .5 + 9, y * .5, 3) - .45) * 1.1, out = lerp(-.5, .55 + r * how * .75 + rough, fade); P.push(x - gx / l * out, y - gy / l * out, z + out / l); U.push(deep(x, y, 1), deep(x, y, 2)); O.push(lerp(1, .55 + .45 * clamp(r + .7), how * fade)); } });
  for (let j = 0; j < beds.length - 1; j++) for (let i = 0; i < nx; i++) { const a = j * (nx + 1) + i, b = a + 1, c = a + nx + 1, d = c + 1, hi = max(P[a * 3 + 1], P[b * 3 + 1], P[c * 3 + 1], P[d * 3 + 1]), lo = min(P[a * 3 + 1], P[b * 3 + 1], P[c * 3 + 1], P[d * 3 + 1]); if (hi - lo < .01 || lo > y1) continue; (i + j) % 2 ? I.push(a, b, c, b, d, c) : I.push(a, b, d, a, d, c); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); g.setAttribute('shade', new THREE.Float32BufferAttribute(O, 1)); g.setIndex(I); g.computeVertexNormals(); return g;
}
// inside the cave: no sun, turquoise light from the water with a moving net of light on the walls, and little haze in front of it. Outside: streaks below the ledges
// (from afar the whole hole shines, a dark one would look like a stain on the rock)
const CAVE_LIGHT = `float in_ = smoothstep( -427., -434., vWpos.z ) * smoothstep( 11., 7.5, abs( vWpos.x + 10.6 ) ) * smoothstep( 19., 11., y ), far_ = smoothstep( 90., 330., distance( cameraPosition, vWpos ) ); if ( in_ > 0. ) {
    vec2 q_ = vWpos.xy * .15 + vec2( 0., vWpos.z * -.12 ), w_ = vWpos.zy * .15; float e_ = smoothstep( .35, .65, abs( vGeo.x ) / ( abs( vGeo.x ) + length( vGeo.yz ) + 1e-3 ) ), n1_ = mix( texture2D( uNoise, q_ + vec2( E_TIME * .021, 0. ) ).r, texture2D( uNoise, w_ + vec2( E_TIME * .021, 0. ) ).r, e_ ), n2_ = mix( texture2D( uNoise, q_ * 1.6 - vec2( 0., E_TIME * .027 ) ).g, texture2D( uNoise, w_ * 1.6 - vec2( 0., E_TIME * .027 ) ).g, e_ ), net_ = pow( max( 1. - 1.15 * abs( n1_ + n2_ - 1. ), 0. ), 5. ) * ( .35 + n1_ );
    col = mix( col, col * mix( .10, .24, far_ ) + vec3( .003, .005, .010 ), in_ ) + in_ * uGlow * vec3( .010, .25, .27 ) * exp( - max( y, 0. ) * mix( .20, .085, far_ ) ) * ( .46 + 1.5 * net_ ) * ( .34 + 2.0 * dot( rock, vec3( .333 ) ) ); }
  gl_FragColor = vec4( mix( envAir( col, vWpos ), col, in_ * mix( .62, .3, far_ ) ), 1. );
  #undef USE_FOG
  `;
// water runs down steep stone only: on scree, on ledges and on walls seen from the side the streaks would be stripes
const STREAKS = `{ float bed_ = ( y + .30 * vWpos.x ) / 3.9, hang_ = smoothstep( 0., .85, fract( bed_ ) ) * smoothstep( .62, .30, abs( normalize( vGeo ).y ) ) * smoothstep( .25, .5, abs( normalize( vGeo ).z ) ), k_ = floor( bed_ ) * .37; vec2 s_ = vec2( vWpos.x * .13 + k_, y * .010 + k_ ); float a_ = texture2D( uNoise, s_ ).r, b_ = texture2D( uNoise, s_ * vec2( 1.7, 1. ) + .5 ).g;
    rock *= 1. - .55 * hang_ * smoothstep( .54, .74, a_ ); rock = mix( rock, vec3( .60, .56, .50 ), .42 * hang_ * smoothstep( .60, .76, b_ ) * smoothstep( 5., 9., y ) ); }
  `;
const SKIN_V = `#include <common>
#include <fog_pars_vertex>
attribute float shade; varying vec2 vUv; varying float vShade; varying vec3 vGeo;
void main() { vUv = uv; vShade = shade; vGeo = normal; vec4 mvPosition = modelViewMatrix * vec4( position, 1. ); gl_Position = projectionMatrix * mvPosition;
  #include <fog_vertex>
}`;
const CRAG_V = `#include <common>
#include <fog_pars_vertex>
attribute vec2 rock; varying vec3 vN; varying vec2 vRock;
void main() { vN = normal; vRock = rock; vec4 mvPosition = modelViewMatrix * vec4( position, 1. ); gl_Position = projectionMatrix * mvPosition;
  #include <fog_vertex>
}`;
// the same stone, light and wet foot as the island in vedra.js, with the pictures of the cliffs for everything near
const CRAG_F = `#include <common>
#include <fog_pars_fragment>
uniform sampler2DArray uRelief, uPaint; uniform vec3 uSun, uSunAt, uSky, uGround; varying vec3 vN; varying vec2 vRock;
void main() {
  vec3 N = normalize( vN ), F = normalize( cross( dFdx( vWpos ), dFdy( vWpos ) ) ); F *= dot( F, N ) < 0. ? -1. : 1.; if ( vRock.y < 1.5 ) N = normalize( mix( N, F, .62 ) );      // worn blocks: flat sides, soft edges
  vec3 an = abs( N ); float eye = distance( cameraPosition, vWpos ), near_ = smoothstep( 60., 12., eye ), y = vWpos.y; bool top = an.y > .72;
  vec2 q = top ? vWpos.xz : vec2( an.x > an.z ? vWpos.z : vWpos.x, y + .16 * vWpos.x ); vec2 qx = dFdx( vWpos.xz ), qy = dFdy( vWpos.xz ); float px = max( length( dFdx( vWpos ) ), length( dFdy( vWpos ) ) );
  float big = top ? 5.2 : 11., lay = top ? 4. : 6.; vec4 rl = textureLod( uRelief, vec3( q / big, lay ), log2( px / big * float( textureSize( uRelief, 0 ).x ) + 1e-4 ) ), pt = textureLod( uPaint, vec3( q / big, lay ), log2( px / big * float( textureSize( uPaint, 0 ).x ) + 1e-4 ) ), rd = textureLod( uRelief, vec3( q / 2.7, 4. ), log2( px / 2.7 * float( textureSize( uRelief, 0 ).x ) + 1e-4 ) );
  vec3 T = top ? vec3( 1., 0., 0. ) : an.x > an.z ? vec3( 0., 0., 1. ) : vec3( 1., 0., 0. ), B = top ? vec3( 0., 0., 1. ) : vec3( 0., 1., 0. ); vec2 sl = ( rl.xy - .5 ) * ( top ? 1.7 : 2.4 ) + ( rd.xy - .5 ) * 1.5 * near_;
  vec3 n = normalize( N - T * sl.x - B * sl.y ), col = mix( vec3( .30, .28, .25 ), vec3( .54, .50, .44 ), smoothstep( .15, .75, rl.z ) ) * mix( .72, 1.12, rd.z ); col = mix( col, pt.rgb * pt.rgb * 1.1, .5 );
  float t1 = texture2D( uNoise, vec2( ( y + .2 * vWpos.x ) * .034, vWpos.z * .004 + .3 ) ).r, t2 = texture2D( uNoise, q * vec2( .021, .06 ) ).r, streak = texture2D( uNoise, vec2( q.x * .16, y * .012 ) ).g;
  col = mix( col, vec3( .47, .33, .21 ) * ( .6 + .6 * rl.z ), smoothstep( .52, .70, t1 ) * .5 ); col = mix( col, vec3( .34, .325, .30 ), smoothstep( .52, .34, t1 ) * .35 );
  if ( ! top ) { col = mix( col, vec3( .47, .29, .16 ), smoothstep( .60, .78, streak ) * .32 ); col *= 1. - .38 * smoothstep( .44, .30, streak ); } else col *= 1.08;
  float open_ = vRock.x * mix( .55, 1., rl.a ), leaf = step( 1.5, vRock.y ), grow = leaf;
  if ( leaf > .5 ) { float l = texture2D( uNoise, vWpos.xy * .9 + vWpos.z ).r; col = mix( vec3( .032, .046, .022 ), vec3( .115, .122, .052 ), smoothstep( .3, .7, l ) * vRock.x ); n = normalize( N + ( texture2D( uNoise, vWpos.xz * 1.7 + y ).rgb - .5 ) * 1.6 ); }
  else { float moss = smoothstep( .74, .95, n.y ) * smoothstep( 2.6, 5.5, y ) * smoothstep( .42, .58, t2 + .2 * rd.z ); col = mix( col, mix( vec3( .06, .075, .025 ), vec3( .20, .20, .075 ), rd.z ), moss * .85 ); }
  // the sea keeps the foot dark and green, above it a pale band of salt
  float tide = y + ( rl.z - .5 ) * .9 + ( t2 - .5 ) * .8, wet_ = smoothstep( .95 + 1.3 * E_WAVES, .35 + .5 * E_WAVES, tide ); if ( leaf < .5 ) { col = mix( col, vec3( .66, .63, .57 ), smoothstep( .6, 0., abs( tide - 1.7 - 1.3 * E_WAVES ) ) * .4 ); col = mix( col, col * vec3( .70, .80, .50 ), smoothstep( .9, .1, tide ) ); col *= mix( vec3( 1. ), vec3( .36, .34, .34 ), wet_ ); } col *= 1. - .34 * E_WET;
  float day = max( dot( n, uSunAt ), 0. ) * smoothstep( .3, .85, open_ ), moon = max( dot( n, normalize( vec3( .62, .55, .10 ) ) ), 0. ) * open_ * open_ * .55, lit = mix( day, moon, E_NIGHT );
  vec3 light = uSun * lit * envCloud( vWpos ) + mix( uGround, uSky, .5 + .5 * n.y ) * open_ + uSun * vec3( .070, .062, .050 ) * open_ * ( 1. - E_NIGHT );
  vec3 v = normalize( cameraPosition - vWpos ); float shine = wet_ * pow( max( dot( reflect( - v, n ), uSunAt ), 0. ), 18. ) * .5; light += E_FLASH * vec3( .75, .82, 1. ) * open_;
  gl_FragColor = vec4( col * light + uSun * shine * open_ + uSky * wet_ * .05 * ( 1. - leaf ), 1. );
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

/* ================= on the water ================= */
const WAVE_V = `#include <common>
#include <fog_pars_vertex>
${GLSL_LAND}
${GLSL_WAVES}`;
// the wake: a band of rows across the way the boat has gone. Every row knows when and where the stern passed, the shader spreads it and lays it on the waves
const WAKE_V = WAVE_V + `
uniform vec4 uBow; uniform float uSpeed; attribute vec4 row; attribute vec3 born; varying vec4 vW;      // row: x, z, direction across | born: time, strength, side -1 .. 1
void main() {
  bool now = born.x < 0.; vec4 r = now ? uBow : row; float age = now ? 0. : max( E_TIME - born.x, 0. ), wide = .55 + .72 * sqrt( age ) + .34 * age; vec2 p = r.xy + r.zw * born.z * wide, g; vec4 b; vec3 w = seaAt( p, 1.2, b, g );
  vW = vec4( born.z, age, now ? uSpeed : born.y, wide ); float k_ = ( abs( born.z ) - .82 ) * 5., arm = exp( - k_ * k_ ) * exp( - age * .8 ) * .10 * vW.z;
  vec4 mvPosition = viewMatrix * vec4( p.x, w.x + .03 + arm, p.y, 1. ); gl_Position = projectionMatrix * mvPosition; gl_Position.z -= .0005 * gl_Position.w;
  #include <fog_vertex>
}`;
const WAKE_F = `#include <common>
#include <fog_pars_fragment>
uniform sampler2D uFoam; uniform vec3 uFoamCol; varying vec4 vW;
void main() {
  float a = abs( vW.x ), age = vW.y, lace = texture2D( uFoam, vWpos.xz * .43 ).r * .60 + texture2D( uFoam, vWpos.xz * .17 + .4 ).r * .48, wob = texture2D( uNoise, vWpos.xz * .07 ).r - .5, m = a + wob * .34;
  float fresh = exp( - age * .85 ), mid = smoothstep( .50, .06, m ) * fresh, side = smoothstep( .17, 0., abs( m - .80 ) ), arm = side * exp( - age * .42 ), cov = ( mid * .86 + arm * .56 ) * vW.z, d = lace - 1.04 + cov, foam = smoothstep( 0., .46, d );
  float milk = ( smoothstep( .82, .10, m ) * exp( - age * .36 ) * .42 + side * exp( - age * .30 ) * .16 ) * vW.z * ( .55 + .75 * lace ), sun = .55 + .45 * envCloud( vWpos );
  gl_FragColor = vec4( uFoamCol * sun * mix( vec3( .20, .41, .46 ), vec3( .74 + .30 * foam ), foam ), max( foam * .84, milk ) * smoothstep( 1., .88, a ) );
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;
// a gust: the wind presses the water dark and rough, short ripples and flecks of foam run through it
const GUST_V = WAVE_V + `
attribute vec3 gust; uniform float uOn[ ${GUSTS.length} ]; varying vec3 vG;      // which one, 0 in the middle .. 1 at the rim, angle
void main() { vec2 p = position.xz, g; vec4 b; vec3 w = seaAt( p, 2.2, b, g ); vG = vec3( uOn[ int( gust.x + .5 ) ], gust.y, w.z ); vec4 mvPosition = viewMatrix * vec4( p.x, w.x + .05, p.y, 1. ); gl_Position = projectionMatrix * mvPosition; gl_Position.z -= .0007 * gl_Position.w;
  #include <fog_vertex>
}`;
const GUST_F = `#include <common>
#include <fog_pars_fragment>
uniform sampler2D uFoam; uniform vec3 uFoamCol; varying vec3 vG;
void main() {
  vec2 p = vWpos.xz, w = vec2( E_WINDX, E_WINDZ ), q = vec2( dot( p, w ), dot( p, vec2( - w.y, w.x ) ) ); float t = E_TIME, rag = texture2D( uNoise, p * .035 + t * .02 ).r - .5, e = smoothstep( 1., .60, vG.y + rag * .6 ) * vG.x;
  float r1 = texture2D( uNoise, vec2( q.x * .34 - t * .55, q.y * .10 ) ).r, r2 = texture2D( uNoise, vec2( q.x * .83 - t * .9, q.y * .24 + .3 ) ).g, rip = smoothstep( .50, .74, r1 * .6 + r2 * .5 );
  float line_ = texture2D( uFoam, vec2( q.x * .055 - t * .11, q.y * .21 ) ).r, fleck = smoothstep( .74, .98, line_ * .7 + r2 * .42 ) * e;
  vec3 dark = uFoamCol * vec3( .010, .036, .062 ), col = mix( mix( dark, uFoamCol * vec3( .13, .23, .31 ), rip * .55 ), uFoamCol * .95, fleck ); float far_ = distance( cameraPosition, vWpos );
  gl_FragColor = vec4( col, max( e * ( .86 - .26 * rip ), fleck * .62 ) * smoothstep( 1.5, 6., far_ ) );
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;
function gustGeometry() {
  const P = [], G = [], I = [], n = 30, rings = [0, .3, .55, .78, 1]; GUSTS.forEach(([x, z], k) => { const o = P.length / 3; rings.forEach(r => { for (let i = 0; i < n; i++) { const a = i / n * TAU, w = r * (1 + .10 * sin(a * 3 + x)) * 1.12; P.push(x + cos(a) * GX * w, 0, z + sin(a) * GZ * w); G.push(k, r, a); } });
    for (let j = 0; j < rings.length - 1; j++) for (let i = 0; i < n; i++) { const a = o + j * n + i, b = o + j * n + (i + 1) % n; I.push(a, a + n, b, b, a + n, b + n); } });
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('gust', new THREE.Float32BufferAttribute(G, 3)); g.setIndex(I); return g;
}
function dolphinGeometry() {      // z is ahead, 2.4 metres long
  const N = LITE ? 20 : 30, M = LITE ? 10 : 14, P = [], C = [], I = [];
  for (let i = 0; i <= N; i++) { const q = i / N, z = (q - .42) * -2.35, r = .245 * sin(PI * min(1, q ** .62 * .985 + .012)) ** .82 * (q < .11 ? .30 + q * 6.2 : 1) * (q > .72 ? max(.16, 1 - (q - .72) * 2.7) : 1);
    for (let j = 0; j <= M; j++) { const a = j / M * TAU, belly = sstep(.1, -.75, cos(a)), k = .085 + .035 * cos(a); P.push(sin(a) * r * .92, cos(a) * r * 1.06 + (q < .12 ? -.03 : 0), z); C.push(lerp(k * .9, .62, belly), lerp(k * 1.05, .64, belly), lerp(k * 1.35, .66, belly)); } }
  for (let i = 0; i < N; i++) for (let j = 0; j < M; j++) { const a = i * (M + 1) + j; I.push(a, a + M + 1, a + 1, a + 1, a + M + 1, a + M + 2); }
  const fin = pts => { const o = P.length / 3; for (const p of pts) { P.push(...p); C.push(.08, .09, .115); } for (let i = 1; i < pts.length - 1; i++) I.push(o, o + i, o + i + 1, o, o + i + 1, o + i); };
  fin([[0, .22, .16], [0, .30, .02], [0, .48, -.20], [0, .46, -.26], [0, .21, -.26]]); for (const s of [-1, 1]) { fin([[s * .16, -.10, .42], [s * .42, -.24, .16], [s * .40, -.25, .08], [s * .17, -.13, .22]]); fin([[0, 0, -1.22], [s * .20, 0, -1.33], [s * .36, 0, -1.56], [s * .16, 0, -1.47], [0, 0, -1.42]]); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(C, 3)); g.setIndex(I); g.computeVertexNormals(); return g;
}

// gulls circle in front of the rock. All of them are one mesh, the shader flies them: way = phase, radius, height, speed; spot = middle x, z, size, luck
function birdGeometry() {
  const R = seeded(77), P = [], W = [], O = [], I = [], n = LITE ? 15 : 24; for (let i = 0; i < n; i++) {
    const o = P.length / 3, near = i < n * .6, way = [R(), near ? 7 + R() * 12 : 10 + R() * 16, near ? 9 + R() * 24 : 6 + R() * 12, (.16 + R() * .14) * (R() < .5 ? -1 : 1)], spot = near ? [-34 + R() * 56, -398 + R() * 12, .62 + R() * .3, R()] : [-30 + R() * 60, -170 - R() * 170, .6 + R() * .3, R()];
    P.push(0, 0, .52, 0, .02, -.46, .10, 0, .10, -.10, 0, .10, .10, 0, -.16, -.10, 0, -.16); for (const s of [-1, 1]) P.push(s * .52, 0, .20, s * .54, 0, -.10, s * 1.12, 0, -.16); for (let k = 0; k < 12; k++) { W.push(...way); O.push(...spot); }
    I.push(o, o + 2, o + 3, o + 3, o + 2, o + 4, o + 3, o + 4, o + 5, o + 5, o + 4, o + 1); for (const [a, b, q] of [[3, 5, 6], [2, 4, 9]]) I.push(o + a, o + b, o + q, o + b, o + q + 1, o + q, o + q, o + q + 1, o + q + 2); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('way', new THREE.Float32BufferAttribute(W, 4)); g.setAttribute('spot', new THREE.Float32BufferAttribute(O, 4)); g.setIndex(I); return g;
}
const BIRD_V = `#include <common>
#include <fog_pars_vertex>
attribute vec4 way, spot; varying vec2 vB;
void main() {
  float a = way.x * 6.2831853 + mod( E_TIME * way.w, 6.2831853 ), q = abs( position.x ), flap = smoothstep( .15, .6, sin( mod( E_TIME * .41, 6.2831853 ) + spot.w * 20. ) ), beat = sin( mod( E_TIME * ( 8. + floor( spot.w * 3. ) ), 6.2831853 ) + spot.w * 30. ) * flap, s = way.w < 0. ? -1. : 1.;
  vec3 c = vec3( spot.x + cos( a ) * way.y, way.z + 1.6 * sin( a * 2. + spot.w * 9. ), spot.y + sin( a ) * way.y * .55 ), f = normalize( vec3( -sin( a ), 0., cos( a ) * .55 ) ) * s, r = vec3( f.z, 0., -f.x ); float bank = .42 * s; vec3 p = position; p.y += q * ( .20 + .55 * beat ) - q * q * .16;
  p.xy = vec2( p.x * cos( bank ) - p.y * sin( bank ), p.x * sin( bank ) + p.y * cos( bank ) ); vB = vec2( q, dot( p.xy, vec2( .2, 1. ) ) ); vec4 mvPosition = viewMatrix * vec4( c + ( r * p.x + vec3( 0., 1., 0. ) * p.y + f * p.z ) * spot.z, 1. ); gl_Position = projectionMatrix * mvPosition;
  #include <fog_vertex>
}`;
const BIRD_F = `#include <common>
#include <fog_pars_fragment>
uniform vec3 uFoamCol; varying vec2 vB;
void main() { gl_FragColor = vec4( uFoamCol * mix( vec3( .82 ), mix( vec3( .46, .48, .52 ), vec3( .06 ), smoothstep( .78, .92, vB.x ) ), smoothstep( .12, .3, vB.x ) ) * ( gl_FrontFacing ? 1. : .55 ), 1. );
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;
// a thin veil of spray and haze stands in front of the foot of the rock
const VEIL_V = `#include <common>
#include <fog_pars_vertex>
void main() { vec4 mvPosition = modelViewMatrix * vec4( position, 1. ); gl_Position = projectionMatrix * mvPosition;
  #include <fog_vertex>
}`;
const VEIL_F = `#include <common>
#include <fog_pars_fragment>
void main() {
  float far_ = distance( cameraPosition, vWpos ), up = clamp( vWpos.y / 13., 0., 1. ), n = texture2D( uNoise, vec2( vWpos.x * .016 + E_TIME * .005, vWpos.y * .035 - E_TIME * .004 ) ).r; vec3 air = envAir( vec3( 0. ), cameraPosition + ( vWpos - cameraPosition ) / far_ * 700. );
  gl_FragColor = vec4( air * vec3( .80, .86, 1. ), ( 1. - up ) * ( 1. - up ) * smoothstep( .22, .75, n ) * .46 * smoothstep( 16., 60., far_ ) * ( 1. - .9 * smoothstep( 13., 7., abs( vWpos.x + 10.6 ) ) ) );
  #undef USE_FOG
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

/* ================= people in the boat ================= */
// Puts a figure into a pose on top of its running clip: pelvis on the seat, feet on the floor, hands where they belong. before() takes the turns of the last frame out again
const _p = V3(), _a = V3(), _b = V3(), _c = V3(), _d = V3(), _e = V3(), _s = V3(), _q = new THREE.Quaternion(), _r = new THREE.Quaternion(), _t = new THREE.Quaternion(), _m = new THREE.Matrix4();
function puppet(actor) {
  const root = actor.root, model = actor.model || root.children[0], B = {}, was = new Map(), fix = new Map(), home = { p: model.position.clone(), q: model.quaternion.clone() }; model.traverse(b => { if (b.isBone) B[b.name.replace(/\W/g, '')] = b; });
  const all = Object.values(B).map(b => [b, b.quaternion.clone()]), touch = b => { let k = was.get(b); if (!k) was.set(b, k = { q: new THREE.Quaternion(), on: false }); if (!k.on) { k.on = true; k.q.copy(b.quaternion); } };
  const place = (b, v) => v.setFromMatrixPosition(b.matrixWorld), spin = b => { b.matrixWorld.decompose(_s, _t, _s); return _t; };
  // turn of a bone given in the world
  const turn = (b, q) => { touch(b); b.parent.matrixWorld.decompose(_s, _r, _s); b.quaternion.premultiply(_t.copy(_r).invert().multiply(q).multiply(_r)); b.updateWorldMatrix(false, true); };
  const about = (b, axis, a) => { if (!b || !a) return; root.matrixWorld.decompose(_s, _r, _s); turn(b, _q.setFromAxisAngle(_e.copy(axis).applyQuaternion(_r), a)); };
  // arm or leg: two bones, so that the end reaches the target; pole: where knee or elbow points
  const reach = (a, b, c, to, pole) => { place(a, _a); place(b, _b); place(c, _c); const l1 = _a.distanceTo(_b), l2 = _b.distanceTo(_c); _d.subVectors(to, _a); const d = clamp(_d.length(), abs(l1 - l2) + .01, (l1 + l2) * .996); _d.normalize(); _p.copy(pole).addScaledVector(_d, -pole.dot(_d)).normalize();
    const k = clamp((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1), knee = _p.multiplyScalar(l1 * sqrt(1 - k * k)).addScaledVector(_d, l1 * k), end = _d.multiplyScalar(d).add(_a); _b.sub(_a).normalize(); turn(a, _q.setFromUnitVectors(_b, _e.copy(knee).normalize())); place(b, _b); place(c, _c); _c.sub(_b).normalize(); _e.copy(end).sub(_b).normalize(); turn(b, _q.setFromUnitVectors(_c, _e)); };
  // the hand so that its knuckles lie along `along` (first finger to little finger) and the palm looks to `palm`
  const hand = (s, along, palm) => { const h = B['hand_' + s], k = s === 'r' ? 1 : -1; place(h, _a); place(B['middle_01_' + s], _b).sub(_a).normalize(); place(B['pinky_01_' + s], _c).sub(place(B['index_01_' + s], _d)).normalize(); _d.crossVectors(_b, _c).normalize().multiplyScalar(k); _c.crossVectors(_d, _b);
    _m.makeBasis(_b, _c, _d); _q.setFromRotationMatrix(_m).invert(); _d.copy(palm).addScaledVector(along, -palm.dot(along)).normalize(); _b.crossVectors(along, _d).multiplyScalar(k); _c.crossVectors(_d, _b); _m.makeBasis(_b, _c, _d); _r.setFromRotationMatrix(_m); turn(h, _q.premultiply(_r)); };
  // fingers close round something. Worked out once, then only set again
  const fist = (s, k) => { const h = B['hand_' + s], w = s === 'r' ? 1 : -1; for (const f of ['index', 'middle', 'ring', 'pinky']) for (let i = 1; i < 4; i++) { const b = B[f + '_0' + i + '_' + s]; if (!b) continue; place(B['middle_01_' + s], _b).sub(place(h, _a)).normalize(); place(B['pinky_01_' + s], _c).sub(place(B['index_01_' + s], _d)).normalize(); turn(b, _q.setFromAxisAngle(_c.multiplyScalar(-w), k * [1.15, 1.2, .7][i - 1])); }
    for (let i = 1; i < 4; i++) { const b = B['thumb_0' + i + '_' + s]; if (!b) continue; place(B['middle_01_' + s], _b).sub(place(h, _a)).normalize(); turn(b, _q.setFromAxisAngle(_b, w * k * [.5, .25, .1][i - 1])); } };
  const fingers = s => { for (const f of ['index', 'middle', 'ring', 'pinky', 'thumb']) for (let i = 1; i < 4; i++) { const b = B[f + '_0' + i + '_' + s]; if (b) fix.set(b, b.quaternion.clone()); } };
  return {
    B, root, model, place, about, reach, hand, fist, fingers, spin, turn,
    before() { for (const [b, k] of was) if (k.on) { b.quaternion.copy(k.q); k.on = false; } model.position.copy(home.p); },
    sit(x, y, z) { root.updateWorldMatrix(true, true); place(B.pelvis, _a); root.worldToLocal(_a); model.position.x += x - _a.x; model.position.y += y - _a.y; model.position.z += z - _a.z; model.updateWorldMatrix(false, true); },
    leg(s, to, pole, pitch = 0) { const f = B['foot_' + s]; root.matrixWorld.decompose(_s, _r, _s); const keep = this['f' + s] || (this['f' + s] = new THREE.Quaternion()); spin(f); keep.copy(_r).invert().multiply(_t); root.localToWorld(_c.copy(to)); const T = this.T || (this.T = V3()), P = this.P || (this.P = V3()); T.copy(_c); P.copy(pole).applyQuaternion(_r); reach(B['thigh_' + s], B['calf_' + s], f, T, P);
      root.matrixWorld.decompose(_s, _r, _s); const want = this.w || (this.w = new THREE.Quaternion()); want.copy(_r).multiply(_q.setFromAxisAngle(RIGHT, pitch)).multiply(keep); spin(f); turn(f, want.multiply(_t.invert())); },
    arm(s, to, pole) { root.matrixWorld.decompose(_s, _r, _s); const P = this.P || (this.P = V3()); P.copy(pole).applyQuaternion(_r); reach(B['upperarm_' + s], B['lowerarm_' + s], B['hand_' + s], to, P); },
    hold() { for (const [b, q] of fix) { touch(b); b.quaternion.copy(q); } },
    give() { this.before(); for (const [b, q] of all) b.quaternion.copy(q); model.position.copy(home.p); model.quaternion.copy(home.q); was.clear(); fix.clear(); }
  };
}

/* ================= display: a course from the beach to the rock, and a small boat on it ================= */
const PAGE = `<style>
#sail{position:absolute;inset:0;z-index:4;pointer-events:none;color:var(--cream);font:500 18px/1.2 Grenze,Georgia,serif;text-shadow:var(--halo);transition:opacity .4s}#sail[hidden],body.menu #sail{display:none}#sail p{margin:0}
/* the dark behind the words comes in from the upper and the lower edge of the picture */
#sail::before,#sail::after{content:'';position:absolute;left:0;right:0;top:0;height:var(--h,150px);background:linear-gradient(rgba(5,20,30,.79),rgba(5,20,30,.75) 26%,rgba(5,20,30,.55) 52%,rgba(5,20,30,.25) 76%,rgba(5,20,30,.07) 91%,rgba(5,20,30,0))}#sail::after{top:auto;bottom:0;--h:190px;transform:scaleY(-1);opacity:0;transition:opacity .4s}#sail.low::after{opacity:1}#sail>*{z-index:1}
#sail .top{--w:min(380px,calc(100vw - 470px));position:absolute;left:50%;top:max(12px,env(safe-area-inset-top));width:var(--w);margin-left:calc(var(--w)/-2);display:flex;flex-wrap:wrap;justify-content:center;align-items:baseline;column-gap:14px}
#sail .nm{font:400 clamp(24px,2.4vw,30px)/1 "Pirata One",Georgia,serif}#sail .dist{font-size:19px;font-variant-numeric:lining-nums tabular-nums}
#sail .bar{position:relative;width:100%;height:32px;margin-top:3px}#sail .bar canvas{z-index:0}#sail .bar .ink{transition:clip-path .9s linear,-webkit-clip-path .9s linear}#sail .bar i{position:absolute;color:var(--gold)}#sail .bar .boat{left:-15px;top:-2px;transition:transform .9s linear}#sail .bar .rock{right:-4px;top:-6px}
#sail .wind{position:absolute;left:max(18px,env(safe-area-inset-left));top:max(14px,env(safe-area-inset-top));display:flex;align-items:center;gap:9px;height:44px;font-size:20px;font-variant-numeric:lining-nums tabular-nums;transition:color .3s}#sail .wind i{transition:transform .3s}#sail .wind.g{color:#ffdf9f}#sail .wind.g i{transform:scale(1.25)}
#sail .skip{pointer-events:auto;position:absolute;right:max(14px,env(safe-area-inset-right));top:max(14px,env(safe-area-inset-top));display:flex;align-items:center;gap:11px;min-height:44px;padding:0;font:500 18px/1 Grenze,Georgia,serif;color:var(--cream);text-shadow:var(--halo)}#sail .skip i{position:relative;width:44px;height:44px}#sail .skip:is(:hover,:focus-visible) .hoop g{stroke-width:1.5}
#sail .sub,#sail .tip{position:absolute;left:50%;bottom:max(34px,calc(env(safe-area-inset-bottom) + 26px));transform:translateX(-50%);width:max-content;max-width:min(580px,calc(100vw - 48px));text-align:center;font-weight:400;font-size:clamp(20.5px,1.7vw,23px);line-height:1.25;opacity:0;transition:opacity .35s;text-wrap:balance}#sail .on{opacity:1}#sail .sub b{font:400 1.18em/1 "Pirata One",Georgia,serif;color:var(--gold);margin-right:.5em}
#sail .tip{--x:64px;--y:30px;font-style:italic;font-size:19px;bottom:max(134px,calc(env(safe-area-inset-bottom) + 126px));transition:opacity .7s}#sail kbd{display:inline-grid;place-items:center;width:27px;height:27px;border:1.6px solid var(--gold);border-radius:50%;font:500 17px/1 Grenze,Georgia,serif;color:#ffe3ac}
body.sailing #hud,body.sailing #labels{display:none}
@media(max-width:760px){#sail{--h:215px}#sail::after{--h:270px}#sail .top{--w:min(310px,calc(100vw - 76px));top:calc(max(12px,env(safe-area-inset-top)) + 62px)}}
@media(max-height:480px) and (orientation:landscape){#sail{--h:125px}#sail::after{--h:130px}#sail .tip,#sail .sub{bottom:max(20px,env(safe-area-inset-bottom))}#sail .tip{transition:opacity .15s}#sail .sub.on{transition-delay:.16s}#sail .tip.on{transition:opacity .5s .36s}#sail .top{--w:min(380px,calc(100vw - 440px));top:max(12px,env(safe-area-inset-top))}}
</style><div class="wind"><i data-ic="windy" data-size="28"></i><span></span></div>
<div class="top"><b class="nm" data-t="L.vedra"></b><span class="dist"></span><div class="bar"><canvas class="ln plan"></canvas><canvas class="ln ink"></canvas><i class="rock" data-ic="rock" data-size="40"></i><i class="boat" data-ic="sail" data-size="30"></i></div></div>
<button class="skip" type="button"><span data-t="T.skip"></span><i data-ic="run" data-ring="44" data-size="25"></i></button><p class="tip soft"></p><p class="sub" aria-live="polite"></p>`;

/* ================= the trip ================= */
// where everybody sits, in the frame of the boat: bow +z, the side to the wind +x
const SEATS = { player: { at: [.40, .283, -2.18], turn: 0 }, tomeu: { at: [-.20, .283, -1.17], turn: PI }, dog: { at: [0, .775, 2.30], turn: 0, tilt: -.30 } };

export function createTrip(host) {
  const { t, world, camera, SEA, ENV, MOBILE, CALM, keys, joy, props, boat, buzz } = host, calm = () => !!(CALM && CALM.matches), S = { on: false, x: 0, z: 0, th: PI, v: 0, hour: .70, prog: 0, end: 0, time: 0, hits: 0, caught: 0, said: {} };
  const flat = matchMedia('(max-height:480px) and (orientation:landscape)');      // the same rule as in PAGE: here hint and words share one place, one after the other
  let ready = null, kit = null, broken = null, after = null, people = null, keep = null;

  /* ---------- everything that is built once ---------- */
  function build() {
    const land = host.land && host.land(), isle = world.getObjectByName('vedra').material.uniforms, tex = land.tex, waves = SEA.waves, still = new THREE.Group(), moving = new THREE.Group(); still.name = 'crossing rocks'; moving.name = 'crossing'; still.visible = moving.visible = false;
    const crag = new THREE.ShaderMaterial({ name: 'crag', fog: true, uniforms: envUniforms({ uRelief: { value: tex.relief }, uPaint: { value: tex.paint }, uSun: isle.uSun, uSunAt: isle.uSunAt, uSky: isle.uSky, uGround: isle.uGround }), vertexShader: CRAG_V, fragmentShader: CRAG_F });
    const isleMesh = world.getObjectByName('vedra'), glow = { value: 1 };
    const surf = g => { const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ name: 'surf', transparent: true, depthWrite: false, side: THREE.DoubleSide, forceSinglePass: true, fog: true, uniforms: envUniforms(waves), vertexShader: SURF_V, fragmentShader: SURF_F })); m.renderOrder = 2; m.frustumCulled = false; moving.add(m); return m; };
    /* reefs on the way */
    const R = seeded(3301), reefs = new Stone(), rows = []; ROCKS.forEach(([x, z, s], i) => { rows.push([z, reefs.i.length]); const tall = s * (.62 + .55 * R()); reefs.stack(x, z, s * 1.12, s * .92, tall, i * 7 + 3, { beds: 3 + (s > 3), slim: .42 }); reefs.stack(x + (R() - .5) * s * 1.6, z + s * (.75 + R() * .4), s * .62, s * .5, tall * (.35 + .25 * R()), i * 7 + 4, { beds: 2, slim: .5 }); if (s > 2.8) reefs.stack(x - s * (.9 + .2 * R()), z + (R() - .5) * s, s * .5, s * .46, tall * .45 * R() + .3, i * 7 + 5, { beds: 2, slim: .5 }); });
    const reef = reefs.mesh(crag, 'reefs'); still.add(reef); mirrored(still); surf(reefs.foam(1.5));
    const birds = new THREE.Mesh(birdGeometry(), new THREE.ShaderMaterial({ name: 'birds', side: THREE.DoubleSide, fog: true, uniforms: envUniforms({ uFoamCol: waves.uFoamCol }), vertexShader: BIRD_V, fragmentShader: BIRD_F })); birds.frustumCulled = false; moving.add(birds);
    /* wake */
    const N = LITE ? 34 : 54, W = [-1, -.8, -.45, 0, .45, .8, 1], row = new Float32Array(N * W.length * 4), born = new Float32Array(N * W.length * 3), wg = new THREE.BufferGeometry(), I = []; for (let i = 0; i < N - 1; i++) for (let j = 0; j < W.length - 1; j++) { const a = i * W.length + j, b = a + W.length; I.push(a, b, a + 1, a + 1, b, b + 1); }
    wg.setAttribute('row', new THREE.BufferAttribute(row, 4).setUsage(THREE.DynamicDrawUsage)); wg.setAttribute('born', new THREE.BufferAttribute(born, 3).setUsage(THREE.DynamicDrawUsage)); wg.setAttribute('position', new THREE.BufferAttribute(new Float32Array(N * W.length * 3), 3)); wg.setIndex(I);
    const band = (name, geo, vs, fs, uni, order) => { const m = new THREE.Mesh(geo, new THREE.ShaderMaterial({ name, transparent: true, depthWrite: false, side: THREE.DoubleSide, forceSinglePass: true, fog: true, uniforms: envUniforms({ ...waves, ...uni }), vertexShader: vs, fragmentShader: fs })); m.frustumCulled = false; m.renderOrder = order; moving.add(m); return m; };
    const wake = { N, W, row, born, geo: wg, list: [], gap: 0, u: { uBow: { value: new THREE.Vector4() }, uSpeed: { value: 0 } } }; band('wake', wg, WAKE_V, WAKE_F, wake.u, 2.2);
    const gustsOn = { value: GUSTS.map(() => 0) }; band('gusts', gustGeometry(), GUST_V, GUST_F, { uOn: gustsOn }, 1.5);
    /* dolphins */
    const dm = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .22, metalness: 0, side: THREE.DoubleSide }), du = { value: 0 }; dm.onBeforeCompile = s => { s.uniforms.uSwim = du; s.vertexShader = 'uniform float uSwim;\n' + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n { float k_ = clamp( ( .35 - position.z ) / 1.9, 0., 1. ); transformed.y += sin( uSwim * 9. + instanceMatrix[ 3 ].x * .7 ) * .16 * k_ * k_ - .10 * k_ * k_; }'); }; dm.customProgramCacheKey = () => 'dolphin';
    const count = MOBILE ? 3 : 5, dol = new THREE.InstancedMesh(dolphinGeometry(), dm, count); dol.frustumCulled = false; dol.castShadow = true; dol.visible = false; moving.add(dol); const swim = Array.from({ length: count }, (_, i) => ({ side: i % 2 ? -1 : 1, off: 3.8 + (i >> 1) * 2.1 + R() * .6, fwd: 2.8 - i * 1.4, ph: i * .36 + R() * .1, size: .92 + R() * .22, was: false }));
    world.add(still, moving);
    const near = deep => {
    /* the cave of the island is the gate: skin with ledges, boulders at the foot, bushes, white water along the wall */
    const face = isleMesh.material, skin = new THREE.Mesh(skinGeometry(deep), new THREE.ShaderMaterial({ name: 'vedra near', fog: true, side: THREE.DoubleSide, uniforms: { ...face.uniforms, uGlow: glow }, vertexShader: SKIN_V, fragmentShader: face.fragmentShader.replace('void main() {', 'varying float vShade; varying vec3 vGeo; uniform float uGlow; void main() {').replace('abs( n.x ) / ( abs( n.x ) + abs( n.z ) + 1e-3 )', 'abs( vGeo.x ) / ( length( vGeo.yz ) + abs( vGeo.x ) + 1e-3 )').replace('sign( n.x )', 'sign( vGeo.x )').replace('/*[open]*/', `open_ *= vShade; sun_ *= smoothstep( .5, .85, vShade );
  { float in_ = max( smoothstep( -433., -439., vWpos.z ), smoothstep( -423., -427., vWpos.z ) * smoothstep( .55, .3, abs( normalize( vGeo ).z ) ) * smoothstep( 1.4, .4, abs( vWpos.x + 10. - .15 * y ) - 7.5 * sqrt( max( 1. - y * .05, 0. ) ) ) ) * smoothstep( 11., 8.5, abs( vWpos.x + 10.6 ) ) * smoothstep( 23., 20., y ); rock = mix( rock, vec3( .10, .098, .092 ), in_ ); open_ *= 1. - .85 * in_; sun_ *= 1. - in_; n = normalize( mix( n, vec3( 0., .2, 1. ), in_ ) ); }      // walls and roof of the cave: the picture knows nothing of them. At the front only round the mouth (half ellipse), the ledges beside it are in the sun`).replace('/*[stone]*/', STREAKS).replace('/*[end]*/', CAVE_LIGHT) }));
    const foot = new Stone(); let n = 0; for (const [x, s, h] of [[-22.5, 2.6, 2.4], [-26, 1.8, 1.2], [-33, 3, 3.4], [-41, 2.4, 1.6], [-49, 3.4, 4.2], [-57, 2.2, 1.4], [-66, 3.2, 3], [3.5, 2.4, 1.8], [7, 1.7, 1], [13, 3.2, 3.6], [20, 2.2, 1.5], [27, 3, 2.8], [36, 2.6, 1.6], [46, 3.4, 3.6]]) foot.stack(x, deep(x, .5) + s * .55, s * 1.15, s * .9, h, 400 + n++, { beds: 2 + (h > 2.5), slim: .55 });
    let k = 0; for (let i = 0; i < 900 && k < (LITE ? 90 : 150); i++) { const x = lerp(-62, 44, R()), y = lerp(6, 42, R()), z = deep(x, y), back = deep(x, y - 1) - deep(x, y + 1.6), s = .45 + 1.0 * R() * R(); if (z < -470 || back < 1.5 + 2.2 * R() || abs(x + 10.6) < 11 && y < 21) continue; foot.bush(x, y - .1, z + .9, s, 900 + k++); }
    { const line = []; for (let x = -112; x <= 80; x += 1.1) { const z = deep(x, .3); line.push([x, max(z, -447) + .35]); } foot.edge.push({ ring: false, p: line.reverse(), k: 1 }); }
    const wall = foot.mesh(crag, 'foot'); still.add(skin, wall); kit.shore.push(skin, wall); surf(foot.foam(2)); 
    // turquoise light that comes up through the water at the back of the cave
    const shine = new THREE.Mesh(new THREE.PlaneGeometry(15, 17).rotateX(-PI / 2), new THREE.ShaderMaterial({ name: 'cave light', defines: { ENV_GLOW: '' }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: true, uniforms: envUniforms({ ...waves, uGlow: glow }), vertexShader: WAVE_V + `
varying vec2 vQ; void main() { vec4 w4 = modelMatrix * vec4( position, 1. ), b; vec2 g; vQ = uv * 2. - 1.; vec3 w = seaAt( w4.xz, 1.2, b, g ); vec4 mvPosition = viewMatrix * vec4( w4.x, w.x + .06, w4.z, 1. ); gl_Position = projectionMatrix * mvPosition; gl_Position.z -= .0009 * gl_Position.w;
  #include <fog_vertex>
}`, fragmentShader: `#include <common>
#include <fog_pars_fragment>
uniform float uGlow; varying vec2 vQ;
void main() { float t = E_TIME, n1 = texture2D( uNoise, vWpos.xz * .11 + vec2( t * .02, 0. ) ).r, n2 = texture2D( uNoise, vWpos.xz * .23 - vec2( 0., t * .03 ) ).g, net = pow( 1. - abs( n1 + n2 - 1. ), 10. ), e = smoothstep( 1., .3, abs( vQ.x ) ) * smoothstep( -1., .5, vQ.y );
  gl_FragColor = vec4( vec3( .010, .30, .32 ) * e * ( .35 + 1.5 * net ) * uGlow, 1. );
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}` })); shine.position.set(-10.6, 0, -437.5); shine.renderOrder = 2.4; moving.add(shine);
    const halo = new THREE.Mesh(new THREE.PlaneGeometry(22, 15), new THREE.ShaderMaterial({ name: 'cave air', defines: { ENV_GLOW: '' }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: true, uniforms: envUniforms({ uGlow: glow }), vertexShader: VEIL_V, fragmentShader: `#include <common>
#include <fog_pars_fragment>
uniform float uGlow;
void main() { vec2 q = ( vWpos.xy - vec2( -10.8, .2 ) ) / vec2( 9.5, 11. ); float ray = texture2D( uNoise, vec2( ( vWpos.x + 10.8 ) / ( vWpos.y + 9. ) * .55, E_TIME * .011 ) ).r; gl_FragColor = vec4( vec3( .012, .20, .22 ) * uGlow * max( exp( - dot( q, q ) * 3.4 ) - .034, 0. ) * ( .45 + 1.1 * ray ), 1. );
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}` })); halo.position.set(-10.8, 7, -436.5); halo.renderOrder = 4; moving.add(halo);
    { const P = [], I = []; for (let i = 0; i <= 40; i++) { const x = lerp(-110, 80, i / 40), z = min(max(deep(x, 3), -436) + 5, -411); P.push(x, -.4, z, x, 13, z); if (i) { const v = i * 2; I.push(v - 2, v, v - 1, v - 1, v, v + 1); } } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I);
      const veil = new THREE.Mesh(g, new THREE.ShaderMaterial({ name: 'veil', transparent: true, depthWrite: false, side: THREE.DoubleSide, forceSinglePass: true, fog: true, uniforms: envUniforms({}), vertexShader: VEIL_V, fragmentShader: VEIL_F })); veil.renderOrder = 5; veil.frustumCulled = false; moving.add(veil); }
      moving.traverse(o => o.layers.set(1)); };
    const el = document.createElement('div'); el.id = 'sail'; el.hidden = true; el.innerHTML = PAGE; (document.getElementById('game') || document.body).appendChild(el); const $ = q => el.querySelector(q), ui = { el, bar: $('.bar'), boat: $('.boat'), ink: $('.ink'), plan: $('.plan'), sub: $('.sub'), tip: $('.tip'), dist: $('.dist'), wind: $('.wind'), n: $('.wind span'), nm: $('.nm'), skip: $('.skip') }; ui.skip.onclick = () => S.on && finish(true); fill(el);
    // the course is drawn twice, planned and sailed. On the way only its clipping and the place of the boat change
    ui.draw = () => { const w = ui.w = ui.bar.offsetWidth - 34; if (w < 20) return; const way = [[0, 24], [w * .35, 23.2], [w * .7, 24.6], [w, 23.6]]; course(ui.plan, 0, 0, w, 32, [[way, { s1: 0, plan: .9, dash: [4.5, 6], dw: 1.6 }]]); course(ui.ink, 0, 0, w, 32, [[way, { w: 2.7, tin: 14, tout: 1 }]]); ui.at(ui.p || 0); };
    ui.at = q => { ui.p = q; ui.ink.style.webkitClipPath = ui.ink.style.clipPath = `inset(0 ${(100 - q * 100).toFixed(1)}% 0 0)`; ui.boat.style.transform = `translateX(${(q * (ui.w || 0)).toFixed(1)}px)`; }; addEventListener('resize', () => { if (S.on) ui.draw(); });
    return { still, moving, wake, gustsOn, dol, du, swim, rig: props.rig(boat), ui, deep: null, near, glow, isle, reef: reef.geometry, rows, shore: [] };
  }
  try { const t0 = Date.now(); kit = build(); kit.ms = [Date.now() - t0];
    ready = front(host.renderer, world.getObjectByName('vedra')).then(deep => { const t1 = Date.now(); kit.near(deep); kit.deep = deep; if (S.on) kit.isle.uBack.value = 1; kit.ms.push(t1 - t0, Date.now() - t1); }).catch(e => console.warn('crossing: rock near by', e));      // without it the far rock has to do
  } catch (e) { broken = e; console.warn('crossing: not built', e); }

  /* ---------- lines of Tomeu ---------- */
  function line(key, force) { if (S.said[key] && !force || !force && S.time < S.busy) return; S.said[key] = 1; const s = t('T.' + key); kit.ui.sub.innerHTML = '<b>Tomeu</b>' + s; kit.ui.sub.classList.add('on'); let d = 0; try { d = host.say('tomeu', s) || 0; } catch (e) { /* without a voice */ } S.until = S.time + max(2.6, d ? d + .5 : s.length * .062); S.busy = S.until + .6; }

  /* ---------- aboard ---------- */
  function board() {
    const who = { player: host.player(), tomeu: host.tomeu(), dog: host.dog() }; keep = { boat: [boat.position.clone(), boat.rotation.clone()], sea: SEA.boat.clone(), wind: [ENV.windX, ENV.windZ], fov: camera.fov, wx: host.wx ? host.wx.choice : null, who: [], dry: [] }; people = {};
    for (const n in who) { const o = who[n], r = o.root, s = SEATS[n]; keep.who.push([o, r.parent, r.position.clone(), r.rotation.clone(), r.visible, o.home, o.sit, o.anim]); people[n] = { o, P: puppet(o), first: true }; r.traverse(c => { keep.dry.push([c, c.layers.mask]); if (!c.isLight) c.layers.set(1); }); boat.add(r); r.position.fromArray(s.at); r.rotation.set(s.tilt || 0, s.turn, 0); r.visible = true; }
    if ('home' in who.tomeu) who.tomeu.home = SEATS.tomeu.turn; who.tomeu.sit = 0; const was = who.tomeu.anim; who.tomeu.anim = (dt, sp) => { const p = people && people.tomeu; if (!p) return was(dt, sp); p.P.before(); was(dt, sp); try { poseTomeu(p); } catch (e) { fail(e); } };
    ENV.windX = WIND[0]; ENV.windZ = WIND[1]; if (host.wx) host.wx.choose(host.wx.name === 'windy' ? 'windy' : 'clear', 0); kit.isle.uBack.value = kit.deep ? 1 : 0; kit.rig.on(true); kit.still.visible = kit.moving.visible = true; document.body.classList.add('sailing'); kit.ui.el.hidden = false; kit.ui.draw();
  }
  function ashore() {      // everything back to where it was
    if (!keep) return; const k = keep; keep = null; for (const [c, m] of k.dry) c.layers.mask = m; for (const n in people || {}) people[n].P.give(); people = null;
    for (const [o, parent, p, r, v, home, sit, anim] of k.who) { parent.add(o.root); o.root.position.copy(p); o.root.rotation.copy(r); o.root.visible = v; if (home !== undefined) o.home = home; if (sit !== undefined) o.sit = sit; o.anim = anim; }
    boat.position.copy(k.boat[0]); boat.rotation.copy(k.boat[1]); SEA.boat.copy(k.sea); ENV.windX = k.wind[0]; ENV.windZ = k.wind[1]; if (host.wx && k.wx) host.wx.choose(k.wx, 0); camera.fov = k.fov; camera.updateProjectionMatrix();
    kit.isle.uBack.value = 0; kit.rig.on(false); kit.still.visible = kit.moving.visible = false; document.body.classList.remove('sailing'); kit.ui.el.hidden = true;
  }
  const clean = () => { S.on = false; try { ashore(); } catch (e) { console.warn('crossing: clean', e); } }, result = skip => ({ skip: !!skip, time: S.time, hits: S.hits, caught: S.caught });
  function finish(skip) { if (!S.on || S.end === 2) return; S.end = 2; if (host.fx && host.fx()) host.fx().still = false; const f = after; after = null; f && f(clean, result(skip)); }
  function fail(e) { if (S.bad) return; S.bad = e; console.warn('crossing', e); finish(true); }
  function words() { const u = kit.ui; S.lang = document.documentElement.lang; u.nm.textContent = t('L.vedra'); u.skip.firstChild.textContent = t('T.skip'); u.tip.innerHTML = MOBILE ? t('T.tipTouch') : t('T.tipKeys'); }
  // tour: { s: seconds, hour }: the way home after the last riddle. The boat comes back over the quiet sea, nobody steers and nobody speaks
  function start(done, tour = null) {
    if (S.on) return; Object.assign(S, { on: true, bad: null, x: START[0], z: START[1], th: PI + .10, v: 1.6, heel: 0, rud: 0, drag: 0, boost: 0, bump: 0, time: 0, hits: 0, caught: 0, end: 0, yaw: 0, pitch: 0, said: {}, busy: 0, until: 0, prog: 0, steered: 0, push: 0, shown: -1, gaze: 0, away: null, flap: 0, hour: .70, look: -1, shot: null, off: 0, ask: false, arr: 0, turnY: 0, spray: 0, cam: null, side: .2, dist0: hypot(START[0] - CAVE[0], START[1] - CAVE[1]), tour }); after = done; if (tour) Object.assign(S, { x: 10.6, z: -32, th: .2, v: 3, hour: tour.hour, prog: 1 });
    if (broken) { fail(broken); return; }
    try { board(); const u = kit.ui; words(); if (tour) { u.el.hidden = true; ENV.windX = -WIND[0]; ENV.windZ = -WIND[1]; } else shot('open'); u.tip.classList.toggle('on', !S.shot); u.sub.classList.remove('on'); u.n.textContent = '0/' + GUSTS.length; kit.gustsOn.value.fill(0); S.got = GUSTS.map(() => false); kit.wake.list.length = 0; kit.wake.gap = 0; rows(); step(.016, ENV.time || 0); } catch (e) { fail(e); }
  }
  // new game or title: the trip is called off, nobody arrives
  function stop() { after = null; if (S.on) clean(); }
  function update(dt, tt) { if (!S.on || S.bad) return; try { step(dt, tt); } catch (e) { fail(e); } }

  /* ---------- directed moments: for a few seconds the camera leaves its place behind the stern, shows something and comes back. A new touch of the tiller ends the first one at once, the others as soon as there was something to see ---------- */
  // seconds in all, on the way there, on the way back
  const SHOTS = { open: [5.3, 0, 2.5], home: [4.8, 1.3, 1.4], dolphins: [5, 1.2, 1.5] };
  function shot(name) { if (calm()) return; S.shot = name; S.look = 0; S.old = S.ask; S.fast = 1; }
  function shotGoesOn(dt) {      // how far the camera has left its place, 0..1
    if (S.look < 0) return 0; const [T, a, b] = SHOTS[S.shot]; if (!S.ask && !drag.on) S.old = false; else if (!S.old && S.look > (a && a + .8) && S.look < T - b) { S.look = T - b; S.fast = 1.9; }
    S.look += dt * S.fast; if (S.look > T) { S.look = -1; S.shot = null; return 0; } return (a ? sstep(0, a, S.look) : 1) * sstep(T, T - b, S.look);
  }

  /* ---------- the wake ---------- */
  function rows() { const { N, W, row, born, geo, list } = kit.wake; for (let i = 0; i < N; i++) { const r = list[min(i - 1, list.length - 1)] || [S.x, S.z, 0, 0, -1, 0], now = i === 0, end = i > list.length ? 0 : i > N - 6 ? (N - 1 - i) / 5 : 1; for (let j = 0; j < W.length; j++) { const o = i * W.length + j; row.set([r[0], r[1], r[2], r[3]], o * 4); born[o * 3] = now ? -1 : r[4]; born[o * 3 + 1] = r[5] * end; born[o * 3 + 2] = W[j]; } } geo.attributes.row.needsUpdate = geo.attributes.born.needsUpdate = true; }

  /* ---------- poses ---------- */
  const v0 = V3(), v1 = V3(), v2 = V3(), v3 = V3(), clewAt = V3(), tackAt = V3(), handL = V3(), handR = V3(), gripAt = V3(), palm = V3(), along = V3(), foot = V3(), bow = V3(), qb = new THREE.Quaternion(), dir = (v, x, y, z) => v.set(x, y, z).applyQuaternion(qb), KNEE = V3(.0, .8, .6), KNEE_L = V3(.45, .8, .6), KNEE_R = V3(-.45, .8, .6);
  function posePlayer(p) {
    const P = p.P, B = P.B; if (!B.pelvis || !B.hand_r) return; P.sit(0, .60, -.10); const h = S.heel, gu = S.boost > 0 ? 1 : 0;
    P.about(B.spine_01, AHEAD, -h * .55); P.about(B.spine_02, UP, -.16 - S.rud * .10); P.about(B.spine_01, RIGHT, .06 + gu * .05); P.about(B.neck_01, AHEAD, -h * .25); P.about(B.head, UP, .10 + S.gaze * .5); P.about(B.head, RIGHT, -.04);
    P.leg('l', foot.set(.12, .09, .42), KNEE_L); P.leg('r', foot.set(-.12, .09, .47), KNEE_R);
    // right hand on the tiller: palm down, fingers round the wood
    kit.rig.grip(gripAt, .08); boat.localToWorld(gripAt); dir(along, 0, 0, -1); dir(palm, -.35, -.94, 0); v0.copy(palm).normalize(); v1.crossVectors(along, v0); gripAt.addScaledVector(v1, -.078).addScaledVector(v0, -.036); P.arm('r', gripAt, v2.set(-.5, -1, -.35)); P.hand('r', along, palm);
    // left hand on the thigh
    P.place(B.thigh_l, v0); P.place(B.calf_l, v1); v0.lerp(v1, .66); dir(v2, 0, 1, 0); v0.addScaledVector(v2, .105); dir(v2, .3, 0, -.95); v0.addScaledVector(v2, .07); P.arm('l', v0, v2.set(.8, -.6, -.35)); P.hand('l', dir(along, 1, 0, .25), dir(palm, 0, -1, 0));
    if (p.first) { p.first = false; P.fist('r', 1); P.fist('l', .28); P.fingers('r'); P.fingers('l'); } else P.hold();
  }
  function poseTomeu(p) {
    const P = p.P, B = P.B; if (!B.pelvis || !B.hand_l) return; boat.updateWorldMatrix(true, false); boat.matrixWorld.decompose(v0, qb, v1); P.sit(0, .405, -.20); const h = S.heel, pull = .5 + .5 * sin(S.time * .9), gu = S.boost > 0 ? 1 : 0;
    P.about(B.spine_01, AHEAD, h * .55); P.about(B.spine_02, UP, .10); P.about(B.spine_01, RIGHT, .04 - gu * .10); P.about(B.neck_01, AHEAD, h * .25);
    P.leg('l', foot.set(.15, .09, .30), KNEE_L); P.leg('r', foot.set(-.15, .09, .34), KNEE_R);
    // the sheet runs from the loose corner of the sail through his left hand into his right one
    boat.localToWorld(v0.copy(handL)); kit.rig.clew(clewAt); v1.copy(clewAt); boat.localToWorld(v1); along.subVectors(v0, v1).normalize(); dir(palm, 1, -.2, .2); P.arm('l', hold(v0, along, palm, -1), v2.set(.7, -1, -.3)); P.hand('l', along, palm);
    boat.localToWorld(v0.copy(handR)); dir(along, .7, -.7, 0); dir(palm, -1, -.4, .2); P.arm('r', hold(v0, along, palm, 1), v2.set(-.7, -1, -.3)); P.hand('r', along, palm); if (p.first) { p.first = false; P.fist('l', 1); P.fist('r', 1); P.fingers('l'); P.fingers('r'); } else P.hold();
  }
  // where the wrist has to be so that the fist closes round the point v
  function hold(v, al, pa, k) { v1.copy(pa).addScaledVector(al, -pa.dot(al)).normalize(); v2.crossVectors(al, v1).multiplyScalar(k); return v.addScaledVector(v2, -.078).addScaledVector(v1, -.030); }

  /* ---------- one frame ---------- */
  function step(dt, tt) {
    S.time += dt; const { rig, wake, ui } = kit, fx = host.fx && host.fx(), quiet = calm(), tour = S.tour, free = S.end === 0 && !tour; let turn = 0;
    if (keys.a || keys.arrowleft) turn -= 1; if (keys.d || keys.arrowright) turn += 1; if (joy && joy.on) turn += clamp(joy.x * 1.25, -1, 1); turn += clamp(S.drag, -1, 1); S.ask = turn !== 0; S.off = shotGoesOn(dt);
    if (!free || S.time > 150 || S.shot === 'home' && S.off > .3) turn = 0; S.hand = turn !== 0; if (turn) S.steered = (S.steered || 0) + dt;
    // a second hand on the tiller: gentle help towards the island, a firm one for the last hundred metres
    const dx = CAVE[0] - S.x, dz = CAVE[1] - S.z, dist = hypot(dx, dz), near = S.end ? 1 : sstep(86, 34, dist), off = wrap(atan2(dx, S.end ? dz - 40 : dz) - S.th), stray = sstep(.95, 1.5, abs(off)); turn = turn * (1 - near * .85) - sign(off) * min(1, abs(off) * 2.2) * max(near, stray * .85, turn ? 0 : .10); if (tour) turn = .08 * sin(S.time * .8);
    if (free) { const f0 = sin(S.th), f1 = cos(S.th); let av = 0; for (const [x, z, s] of SOLID) { const ox = x - S.x, oz = z - S.z, a = ox * f0 + oz * f1, b = oz * f0 - ox * f1, m = s * 1.3 + 3.4; if (a < 1 || a > 30 || abs(b) > m) continue; const k = (1 - abs(b) / m) * sstep(30, 9, a); if (k > abs(av)) av = -(sign(b) || 1) * max(.35, k); } turn += av * (abs(turn) > .5 && S.hand ? .25 : 1.5); }
    S.rud += (clamp(turn, -1, 1) - S.rud) * min(1, dt * 4.2); S.th -= S.rud * dt * (.34 + .055 * S.v);
    // half wind is fast, close to the wind slow
    const sx = sin(S.th), cx = cos(S.th), wa = acos(clamp(sx * WIND[0] + cx * WIND[1], -1, 1)), polar = .42 + .58 * sstep(2.75, 1.5, wa), gust = S.boost > 0 ? 1 : 0; S.boost = max(0, S.boost - dt); S.bump = max(0, S.bump - dt); S.push = (S.push || 0) + (gust - (S.push || 0)) * min(1, dt * 2.5);
    const target = tour ? 3 : (S.end ? 3.2 : (6 * polar + gust * 4) * (1 - near * .35)) * (S.time < 2.5 ? .4 + S.time * .24 : 1); S.v += (target - S.v) * min(1, dt * (gust ? 1.1 : .65)); S.x = clamp(S.x + sx * S.v * dt, -120, 125); S.z += cx * S.v * dt;
    if (free) for (const [x, z, s] of SOLID) { const ox = S.x + sx * 1.6 - x, oz = S.z + cx * 1.6 - z, d = hypot(ox, oz) || 1, m = s * 1.18 + 1;
      if (d < m) { S.x += ox / d * (m - d); S.z += oz / d * (m - d); if (S.bump <= 0) { S.bump = 1.6; S.v = max(1.5, S.v * .35); S.hits++; S.boost = 0; host.sound('bump'); buzz(60); if (fx) burst(fx, S.x + sx * 2.6 - ox / d * .7, S.z + cx * 2.6 - oz / d * .7, 1); line(S.hits > 1 ? 'hit2' : 'hit', true); } S.away = [ox / d, oz / d]; } else if (d < m + 16 && ox * sx + oz * cx < 0) line('rocks'); }
    if (S.bump > 0 && S.away) { const k = S.bump / 1.6, t0 = wrap(atan2(S.away[0], S.away[1]) - S.th); S.th += sign(t0) * min(abs(t0), 1.25) * k * dt * .9; S.x += S.away[0] * k * dt * 2.2; S.z += S.away[1] * k * dt * 2.2; }
    GUSTS.forEach(([x, z], i) => { const e = hypot((S.x - x) / GX, (S.z - z) / GZ), on = kit.gustsOn.value; if (free && !S.got[i] && e < .95) { S.got[i] = true; S.caught++; S.boost = 4.2; host.sound('gust'); buzz(20); line(S.caught > 1 ? 'gust2' : 'gust'); ui.n.textContent = S.caught + '/' + GUSTS.length; } on[i] = S.got[i] ? max(0, on[i] - dt * .35) : sstep(150, 95, hypot(S.x - x, S.z - z)); });
    if (tour) { if (fx) fx.still = true; if (S.time > tour.s) finish(true); } else { S.prog = max(S.end ? S.prog : 0, clamp(1 - dist / S.dist0)); S.hour = .70 + .19 * S.prog; if (dist < 15 && S.end === 0) S.end = 1; if (S.end) S.arr += dt; if (S.z < CAVE[1] - 7 || S.arr > 10 || S.time > 200) finish(false); }

    /* the hull on the waves: height at bow, stern and both sides */
    const sea = (a, b) => SEA.heightAt(S.x + sx * a + cx * b, S.z + cx * a - sx * b), hf = sea(2.2, 0), hb = sea(-2.2, 0), hl = sea(0, .8), hr = sea(0, -.8), sp = min(1, S.v / 9), ease = quiet ? .5 : 1, swell = (sin(tt * 1.35 + S.x * .05) * .08 * sp + sin(tt * 2.1) * .03) * ease; S.heel += (.045 + .10 * polar * sp + S.push * .10 - S.rud * .05 - S.heel) * min(1, dt * 2);
    boat.position.set(S.x, -.18 + (hf + hb + hl + hr) * .25 + swell * .5, S.z); const soft = min(1, dt * 7), px = -atan2(hf - hb, 4.4) * .9 * ease - swell * .4 - sp * .03 + (S.bump > .7 && !quiet ? sin(S.bump * 30) * .05 : 0), rz = atan2(hl - hr, 1.6) * .45 * ease - S.heel + sin(tt * .9) * .012; S.rx = S.rx === undefined || S.time < .05 ? px : lerp(S.rx, px, soft); S.rz = S.rz === undefined || S.time < .05 ? rz : lerp(S.rz, rz, soft); boat.rotation.set(S.rx, S.th, S.rz); boat.updateWorldMatrix(true, false); boat.matrixWorld.decompose(v0, qb, v1); SEA.boat.set(S.x, S.z, cx, sx);
    /* sail, tiller, ropes */
    const flap = S.end ? .22 : .035 + (1 - polar) * .10 + (S.time < 1.6 ? .3 * (1 - S.time / 1.6) : 0), out = .85 + .35 * (1 - polar) - S.push * .12, side = .20 + .10 * sin(tt * .55) * (1 - gust) * .3; S.side += (side - S.side) * min(1, dt * 1.6); S.flap = (S.flap || 0) + dt * (5 + 5 * S.push); rig.set(S.side, (.42 + .20 * polar + S.push * .22) * (S.end ? .7 : 1), out, flap, S.flap, clamp(-S.rud * .26, -.26, .26));
    handL.set(-.44, 1.0 + .03 * sin(tt * .9), -1.42); handR.set(-.10, .88 - .03 * sin(tt * .9), -1.38); rig.clew(clewAt); rig.tack(tackAt); rig.rope(0, clewAt, handL, .03 + .10 * (1 - polar)); rig.rope(1, handL, handR, .05); rig.rope(2, handR, v0.set(-.42, .30, -1.18), .12); rig.rope(3, tackAt, v1.set(0, 1.42, 3.1), .01);
    /* the pair */
    S.gaze = S.gaze || 0; const pl = people.player, dg = people.dog; pl.P.before(); pl.o.anim(dt, 0, false); posePlayer(pl); dg.P.before(); dg.o.anim(dt, 0, true); if (dg.P.B.head) { dg.P.about(dg.P.B.head, UP, .16 * sin(tt * .37) + .10 * sin(tt * 1.1)); dg.P.about(dg.P.B.head, RIGHT, -.10 + .05 * sin(tt * .8)); }

    /* wake and spray */
    wake.u.uBow.value.set(S.x - sx * 2.3, S.z - cx * 2.3, cx, -sx); wake.u.uSpeed.value = min(1, S.v / 5.5); wake.gap -= dt * S.v; if (wake.gap <= 0) { wake.gap = 1.15; wake.list.unshift([S.x - sx * 2.3, S.z - cx * 2.3, cx, -sx, ENV.time, min(1, S.v / 5.5)]); if (wake.list.length > wake.N - 1) wake.list.pop(); rows(); }
    if (fx) { S.spray += dt * (S.v * .9 + S.push * 9) * (hf > hb ? 1.5 : .6) * (quiet ? .4 : 1); while (S.spray > 1) { S.spray -= 1; const q = Math.random() < .5 ? 1 : -1, bx = S.x + sx * 2.7 + cx * q * .34, bz = S.z + cx * 2.7 - sx * q * .34, y = hf + .06, w = S.v * .16; fx.bit(2, bx, y, bz, cx * q * (1 + w) + sx * w, .9 + w * 1.1, -sx * q * (1 + w) + cx * w, .010 + .006 * Math.random(), 1, .9, WET, .55); if (S.v > 4) fx.bit(0, bx + cx * q * .2, y + .05, bz - sx * q * .2, cx * q * (.9 + w) + sx * S.v * .6, .35 + w * .5, -sx * q * (.9 + w) + cx * S.v * .6, .16 + .14 * sp, .55, .22 * sp, SPRAY); if (S.push > .4 && Math.random() < .35) fx.bit(4, bx, y - .06, bz, 0, 0, 0, .34 + .2 * S.push, .5, .42, SPRAY); } }
    /* dolphins half way */
    const dk = sstep(.40, .46, S.prog) * sstep(.80, .74, S.prog), { dol, swim, du } = kit; du.value = tt % 1000; dol.visible = dk > 0; if (dk > .5 && !S.said.dolphins && S.look < 0 && abs((tt / 2.7 + swim[0].ph) % 1 - .56) < .06) { S.busy = 0; line('dolphins'); shot('dolphins'); }      // they jump just when the camera is there
    // they leap towards the bow and swim back below the water; while the camera looks at them they cross the picture, so that the bow of the leap is seen from the side; those of the far side then jump ahead of the boat, not behind the heads
    if (dk > 0) { const slim = camera.aspect < 1, show = S.shot === 'dolphins' ? S.off : 0, slant = lerp(.3, 1.02, show), far = lerp(2.7, 3.1, show); swim.forEach((d, i) => { const ph = (tt / 2.7 + d.ph) % 1, u = ph / .46, air = ph < .46, v = (ph - .46) / .54, way = (air ? u - .5 : .5 - sstep(0, 1, v)) * far, y = air ? -.62 + (6.77 + .7 * show) * u * (1 - u) : -.95 - .7 * show * sin(PI * v),
      side = slim ? 1 : d.side, so = lerp(slim ? 2.6 + i * .6 : d.off, (slim ? 2.4 : 3.2) + i * .3, show) + (1 - dk) * 9 - way * sin(slant), f = lerp(d.fwd + (slim ? 6.4 : 0) + sin(tt * .5 + d.ph * 9) * 1.3, side < 0 ? 9.6 - i * .5 : 4.4 - i * .8, show) + way * cos(slant), x = S.x + cx * side * so + sx * f, z = S.z - sx * side * so + cx * f, up = air && y > 0;
      _m.compose(_a.set(x, y, z), _q.setFromEuler(_eu.set(air ? -(1 - 2 * u) * .95 : .15, S.th - side * slant + sin(tt * .7 + d.ph) * .05, 0, 'YXZ')), _s.setScalar(d.size)); dol.setMatrixAt(i, _m); if (up !== d.was) { d.was = up; if (fx) burst(fx, x, z, .55); if (Math.random() < .5) host.sound('splash'); } }); dol.instanceMatrix.needsUpdate = true; }
    if (tour) return view(dt, sp, gust); if (S.time > .8) line('go'); if (S.prog > .30 && !S.said.half && S.time >= S.busy) { line('half'); shot('home'); } if (S.prog > .82) line('close');

    /* display */
    if (S.lang !== document.documentElement.lang) words(); if (S.time > S.until) ui.sub.classList.remove('on'); const low = flat.matches, talk = S.time < S.until; ui.tip.classList.toggle('on', low ? !talk && S.time > 1 && S.time < 13 && S.steered < 1.5 : S.off < .5 && (S.time < 9 || S.time < 13 && S.steered < 1.5)); ui.el.classList.toggle('low', talk || ui.tip.classList.contains('on')); const m = max(0, Math.round((dist - 10) / 5) * 5); if (m !== S.shown) { S.shown = m; ui.dist.textContent = m + ' m'; ui.at(S.prog); } ui.wind.classList.toggle('g', !!gust);
    view(dt, sp, gust);
  }
  function burst(fx, x, z, k) { const y = SEA.heightAt(x, z); fx.bit(3, x, y + .02, z, 0, 0, 0, .5 + .6 * k, 1.3 + .5 * k, .55, WET); for (let i = 0; i < 2 + 3 * k; i++) fx.bit(4, x + (Math.random() - .5) * .5 * k, y - .03, z + (Math.random() - .5) * .5 * k, 0, 0, 0, .26 + .3 * k, .5 + .2 * k, .5, SPRAY); for (let i = 0; i < 2 + 4 * k; i++) fx.bit(2, x, y + .05, z, (Math.random() - .5) * 1.6 * k, 1.8 + 1.6 * k * Math.random(), (Math.random() - .5) * 1.6 * k, .010 + .005 * Math.random(), 1.1, .9, WET, 1.1); fx.bit(0, x, y + .2, z, 0, .8, 0, .3 + .3 * k, .9, .3, SPRAY); }

  /* ---------- camera: behind the stern on the side of the wind, so the sail never covers the way ahead ---------- */
  // the way home: the camera stands on the wet sand where it stood when they left, and looks up to the stars at the end
  function homeward() { const k = clamp((camera.aspect - .5) / 1.2), q = S.time / S.tour.s, up = sstep(.6, 1.06, q), x = lerp(17.5, 21, k), h = .8 + .25 * q, a = lerp(.116, .236, k); camera.position.set(x, h, 1.6 - .5 * q); camera.lookAt(x - sin(a) * 40, h + lerp(5.2, 3.9, k) + up * lerp(44, 34, k), 1.6 - cos(a) * 40); camera.fov = lerp(46, 38, k); camera.updateProjectionMatrix(); }
  const eye = V3(), aim = V3(), at = (v, r, f, y) => v.set(S.x - cos(S.th) * r + sin(S.th) * f, y, S.z + sin(S.th) * r + cos(S.th) * f);      // a place seen from the boat: right, ahead, height above the sea
  function view(dt, sp, gust) {
    if (S.tour) return homeward();
    // under the wall the camera sinks, stays back and looks up: the boat gets small. At the gate it stops and lets the boat go in
    const tall = camera.aspect < 1, wide = camera.aspect > 1.9, under = sstep(.70, .85, S.prog), w = S.off, back = S.shot === 'home' ? w : 0, slack = 1 - .6 * sstep(0, 3, S.arr); let up = lerp(tall ? 3.15 : 2.85, 1.5, under), D = (tall ? 7.4 : 7.2) + sp * 1.1 + under * (tall ? 3.6 : 2.4), side = -.20 * slack, fov = (tall ? 62 : wide ? 44 : 50) + (calm() ? 0 : sp * 4 + gust * 3) + under * 3;
    if (!drag.on) { S.yaw *= exp(-dt * .9); S.pitch *= exp(-dt * .9); }
    const home = atan2(HOME[0] - S.x, HOME[1] - S.z), ya0 = S.th + PI + side + S.yaw; let turn = wrap(home + .245 + PI - ya0); if (turn > 0) turn -= TAU; D = lerp(D, tall ? 14.4 : 11.2, back); const ya = ya0 + turn * back, sx = sin(S.th), cx = cos(S.th), y = max(.9, lerp(up + S.pitch * 6, tall ? 1.7 : 1.4, back)), left = tall ? 0 : back; v0.set(S.x + sin(ya) * D, y, S.z + cos(ya) * D); v1.set(S.x + sx * lerp(6, 0, back) - cos(home) * left, lerp(lerp(tall ? 2.5 : 2.2, tall ? 6.2 : 5.2, under), tall ? 2.4 : 1.55, back), S.z + cx * lerp(6, 0, back) + sin(home) * left);
    if (S.end) v0.z = max(v0.z, CAVE[1] + 11.5);
    for (const [x, z, s] of SOLID) { const ox = v0.x - x, oz = v0.z - z, d = hypot(ox, oz) || 1, m = s * 1.35 + 1.3; if (d < m) { v0.x = x + ox / d * m; v0.z = z + oz / d * m; } }
    // from the wet sand after the boat, the rock behind it; then low beside the dolphins, the bow at the edge of the picture
    if (S.shot === 'open') { const k = clamp((camera.aspect - .5) / 1.2), a = lerp(.116, .236, k) + .05 * sstep(2.6, 0, S.look), x = lerp(17.5, 21, k), h = .85 + .1 * S.look; v0.lerp(v2.set(x, h, 1.6 - .3 * S.look), w); v1.lerp(v3.set(x - sin(a) * 40, h + lerp(5.2, 3.9, k), 1.6 - cos(a) * 40), w); fov = lerp(fov, lerp(46, 38, k), w); }
    else if (S.shot === 'dolphins') { v0.lerp(tall ? at(v2, -4.2, -8.6, 1.05) : at(v2, -6.4, -6.2, 1.05), w); v1.lerp(tall ? at(v3, -.95, 5.4, 2.4) : at(v3, 0, 5.8, 2.4), w); fov = lerp(fov, tall ? 54 : 46, w); }
    if (!S.cam) { S.cam = 1; eye.copy(v0); aim.copy(v1); } const quick = S.shot ? 6 : 3.2, a = min(1, dt * quick), b = min(1, dt * (quick + 1.2)); eye.lerp(v0, a); aim.lerp(v1, b); camera.position.copy(eye); camera.lookAt(aim); if (!calm()) camera.rotateZ((S.heel * .16 + S.rud * .012) * (S.shot === 'open' ? 1 - w : 1));
    S.fov = S.time < .05 || !S.fov ? fov : S.fov + (fov - S.fov) * min(1, dt * (S.shot ? 4 : 2)); if (abs(camera.fov - S.fov) > .02) { camera.fov = S.fov; camera.updateProjectionMatrix(); }
    // reefs that are behind are not drawn, and the wall of the island is mirrored only when it is near
    const { rows, reef, shore } = kit; let i = 0; if (camera.getWorldDirection(v0).z < -.64) while (i < rows.length - 1 && rows[i][0] > eye.z + 12) i++; if (reef.drawRange.start !== rows[i][1]) reef.setDrawRange(rows[i][1], Infinity); for (const m of shore) m.layers.mask = S.z < -250 ? 3 : 2;
  }

  /* ---------- finger and mouse ---------- */
  const drag = { on: false, id: null, x: 0, y: 0, x0: 0, steer: false };
  function down(e) { if (!S.on) return; drag.id = e.pointerId; drag.x = drag.x0 = e.clientX; drag.y = e.clientY; drag.steer = e.pointerType !== 'mouse'; drag.on = !drag.steer; }
  function move(e) { if (!S.on || e.pointerId !== drag.id) return; if (drag.steer) { const full = 62 / clamp(host.sensitivity ? host.sensitivity() || 1 : 1, .5, 2), d = e.clientX - drag.x0; if (abs(d) > full * 1.15) drag.x0 = e.clientX - sign(d) * full * 1.15; S.drag = clamp((e.clientX - drag.x0) / full, -1, 1); return; } S.yaw = clamp(S.yaw - (e.clientX - drag.x) * .005, -1.5, 1.2); S.pitch = clamp(S.pitch + (e.clientY - drag.y) * .003, -.3, .8); drag.x = e.clientX; drag.y = e.clientY; }
  function up(e) { if (e.pointerId === drag.id) { drag.on = false; drag.id = null; S.drag = 0; } }
  return { get active() { return S.on; }, get hour() { return S.hour; }, start, update, finish, stop, down, move, up, idle() {}, ready, S, boat, host, get kit() { return kit; }, get people() { return people; } };
}
const WET = [1, 1, 1], SPRAY = [.92, .95, .96], _eu = new THREE.Euler();
