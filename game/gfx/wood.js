// The pine wood round the spring with everything that lies and grows in it, and the wild plants of the whole island that are more than grass and bushes: cane, oleander, asphodel, fennel, lavender, thistles, ferns, rockrose, ivy.
// The tools (shaders for leaves, crowds of plants, maps of the ground) come from flora.js, the pictures were grown in sources/scenery/flora_wild. Where the trunks stand is in woodplan.js.
import * as THREE from '../lib/three.js';
import { COAST, QPOS, H, INLAND, tab, fbm, sstep, seeded, distPath, onWay, onTrack, nearKey, cleared } from './terrain.js';
import { SOLIDS, DECKS, solid } from './solid.js';
import { LITE, GFX } from './core.js';
import { Batch, FINE, CORE, limb, piece, apart, tone } from './props.js';
import { M, tile } from './finds.js';
import { plantWood, woods, outlook, LOG, STUMPS, GLSL_WOODS } from './woodplan.js';

const { sin, cos, abs, min, max, hypot, PI, sqrt } = Math;
/* ================= the picture ================= */
// gx_flora_wild: 1024 points wide. [x, y, width, height] of each plant in points, from the top left
const CUT = { bough: [4, 168, 508, 344], cane: [512, 0, 240, 511], oleander: [14, 627, 242, 397], asphodel: [769, 260, 126, 252], fennel: [896, 258, 122, 253], lavender: [256, 573, 256, 195], thistle: [300, 768, 168, 256], fern: [512, 564, 256, 203], cistus: [774, 587, 250, 181], ivy: [512, 768, 256, 256], litter: [768, 768, 256, 256] };
const cell = k => { const [x, y, w, h] = CUT[k]; return new THREE.Vector4((x + 1.5) / 1024, 1 - (y + h - 1.5) / 1024, (w - 3) / 1024, (h - 3) / 1024); };      // corner and size for the shader, from the bottom left
let wild = null;
// what all leaf materials of this file share. Flowers keep the colour of the picture, and wood takes the tint of the flowers: so one shader paints trunks, leaves and blossoms
export function wildLeaves(set) {
  if (wild) return wild; const picture = n => { const t = new THREE.TextureLoader().load(`assets/${n}.webp`); t.anisotropy = LITE ? 2 : 4; return t; }, tex = picture(LITE ? 'gx_flora_wild_m' : 'gx_flora_wild'); tex.colorSpace = THREE.SRGBColorSpace;
  return wild = { ...set, uLeaf: { value: tex }, uRelief: { value: picture('gx_flora_wild_r') }, uFull: { value: .05 } };
}
export const wildFragment = LEAF_F => LEAF_F.replace('vec2( 2048., 1024. )', 'vec2( 1024. )').replace('mix( s.rgb * mix( vec3( 1.15 ), vTint * 1.4, leaf ), vBloom, flower )', 'mix( s.rgb, vec3( dot( s.rgb, vec3( .3, .55, .15 ) ) ), .22 * leaf ) * mix( mix( vBloom, vTint * 1.4, leaf ), vBloom * 1.25, flower )').replace('c * vec3( 2.6, 2.5, .6 )', 'c * vec3( 1.5, 1.24, .56 )');

/* ================= the pines of the wood ================= */
// A tree of height 1 like pineGeo in flora.js, but grown among others: a bare trunk with a few dead snags, and the crown high up where the light is. Young ones are the same tree, their crown pulled down to the ground by the shader
// detail: 2 near, 0 far and shadow
export function woodGeo(detail) {
  const R = seeded(23), V = { position: [], spot: [], puff: [], hull: [] }, I = [];
  const card = (c, r, spin, order, n, open, pad) => { const o = V.position.length / 3, l = hypot(...n); for (const [x, y] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) { V.position.push(x, y, 0); V.spot.push(...c, pad); V.puff.push(r, r, spin, order); V.hull.push(n[0] / l, n[1] / l, n[2] / l, open); } I.push(o, o + 1, o + 2, o + 1, o + 3, o + 2); };
  const tube = (pts, rad, sides, pad) => { const o = V.position.length / 3, w = sides + 1; pts.forEach((p, i) => { for (let s = 0; s < w; s++) { const a = s / sides * 6.283, x = cos(a), z = sin(a); V.position.push(0, 0, 1); V.spot.push(p[0] + x * rad[i], p[1], p[2] + z * rad[i], pad); V.puff.push(abs(s / sides * 2 - 1), i % 2, 0, 0); V.hull.push(x, .1, z, .5 + .3 * p[1]); } });
    for (let i = 0; i < pts.length - 1; i++) for (let s = 0; s < sides; s++) { const a = o + i * w + s; I.push(a, a + w, a + 1, a + 1, a + w, a + w + 1); } };
  const T = [[0, -.03, 0, .026], [.004, .035, .002, .0175], [-.006, .15, .006, .0152], [.007, .30, -.004, .0136], [-.007, .46, .004, .0118], [.005, .62, -.006, .0092], [-.004, .78, .003, .0062], [.002, .94, 0, .0024]], thin = detail ? T : [T[0], T[3], T[5], T[7]]; tube(thin.map(p => p.slice(0, 3)), thin.map(p => p[3]), detail ? 6 : 3, 0);
  if (detail) for (let i = 0; i < 5; i++) { const y = .2 + i * .062 + .03 * R(), a = i * 2.4 + R(), l = .035 + .05 * R(); tube([[0, y, 0], [cos(a) * l, y + l * .32, sin(a) * l]], [.0034, .0009], 3, 0); }      // snags
  const pads = [[.006, .94, 0, .125]]; for (const [n, y, r, w, turn] of [[3, .855, .1, .13, .3], [4, .735, .165, .142, 1.1], [3, .61, .175, .118, .1]]) for (let k = 0; k < n; k++) { const a = turn + k / n * 6.283 + (R() - .5) * .5, q = r * (.85 + .35 * R()); pads.push([cos(a) * q, y + (R() - .5) * .05, sin(a) * q, w * (.88 + .28 * R()), 1]); }
  pads.forEach(([x, y, z, r, arm], id) => { id++; const Q = seeded(id * 37 + 5), turn = () => (Q() - .5) * .9 + (Q() < .5 ? 10 : 0), N = detail ? 5 : 1; if (arm && detail) tube([[0, y - .13, 0], [x * .55, y - .045, z * .55], [x, y, z]], [.0062, .0042, .0016], 3, id);
    card([x, y + r * .1, z], r * .92, turn(), 0, [x * 2, 1, z * 2], .95, id);
    for (let i = 0; i < N; i++) { const a = (i + .5 * Q()) / N * 6.283 + id * 1.3, q = r * (.42 + .4 * Q()), up = (Q() - .62) * r * .55; card([x + cos(a) * q, y + up, z + sin(a) * q], r * (.6 + .24 * Q()), turn(), i ? 1 : 0, [cos(a) + x * 2.6, .55 + up * 6, sin(a) + z * 2.6], .62 + up * 4, id); } });
  const g = new THREE.InstancedBufferGeometry(); for (const [k, n] of [['position', 3], ['spot', 4], ['puff', 4], ['hull', 4]]) g.setAttribute(k, new THREE.Float32BufferAttribute(V[k], n)); g.setIndex(I); return g;
}

/* ================= wild plants ================= */
// One list of cards for all kinds: stems that spread from one root and turn to the eye round their own axis. Size = height in metres.
// n: cards near by, wide: how far from the middle they stand (share of the height), open: how far they lean out, soft: how the wind moves them, tint of the leaves, glow of flowers and stems
const N = 9, WILD = {
  cane: { n: 7, wide: .13, open: .07, soft: .8, tint: [.74, .78, .6], glow: .5 }, oleander: { n: 7, wide: .1, open: .24, soft: .35, tint: [.84, .96, .9], glow: .72 }, asphodel: { n: 3, wide: .1, open: .1, soft: .4, tint: [.95, 1, .95], glow: .5 }, fennel: { n: 4, wide: .1, open: .16, soft: .75, tint: [.95, .98, .8], glow: .75 },
  lavender: { n: 9, wide: .42, open: .5, soft: .4, tint: [.9, .95, 1], glow: .85 }, thistle: { n: 3, wide: .12, open: .12, soft: .2, tint: [1, 1, .92], glow: .8 }, fern: { n: 9, wide: .3, open: .55, soft: .35, tint: [.52, .5, .43], glow: .6 }, cistus: { n: 9, wide: .5, open: .55, soft: .3, tint: [.62, .68, .56], glow: .7 }
}, KIND = Object.fromEntries(Object.keys(WILD).map((k, i) => [k, i])), K = Object.keys(WILD).length;
const wildGeo = cards => { const P = [], I = []; for (let i = 0; i < cards; i++) { P.push(-1, 0, i, 1, 0, i, -1, 1, i, 1, 1, i); I.push(i * 4, i * 4 + 1, i * 4 + 2, i * 4 + 1, i * 4 + 3, i * 4 + 2); } const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I); return g; };
const WILD_V = (LEAF, LEAF_V) => /* glsl */`#include <common>
${LEAF} ${LEAF_V}
attribute vec4 place;   // where it stands (x, y, z), turn
attribute vec4 look;    // height, kind, tint, chance
uniform vec4 uCut[ ${K} ], uWay[ ${K} ]; uniform vec3 uLight[ ${K} ]; uniform float uGlow[ ${K} ]; uniform vec2 uSwap; uniform float uEnd; ${GLSL_WOODS}      // place in the picture | cards, wide, open, soft. From uSwap on it gets simpler, at uEnd it has shrunk to nothing
void main() {
  int kind = int( look.y + .5 ); vec4 way_ = uWay[ kind ], cut = uCut[ kind ]; float i = position.z, size = look.x, chance = fract( look.w * 17. + i * .618 ), other = fract( look.w * 5.3 + i * .381 ), k = smoothstep( uSwap.x, uSwap.y, distance( place.xz, uEye.xz ) ), a = i * 2.4 + place.w, out_ = sqrt( ( i + .4 ) / way_.x ), t = position.y;
  vec2 d = vec2( cos( a ), sin( a ) ), foot = place.xz + d * out_ * way_.y * size; vec3 wind = windAt( place.xz, look.w ), mid = place.xyz + vec3( 0., size * .5, 0. );
  vec2 by = foot - E_YOU.xz, dog = foot - E_DOG.xz; float nd = length( by ), ne = length( dog ); vec2 aside_ = by / max( nd, .1 ) * smoothstep( 1., .25, nd ) + dog / max( ne, .1 ) * smoothstep( .8, .2, ne ) * .7;      // who walks through them bends them away
  vec3 way = normalize( vec3( d.x * out_ * way_.z, 1., d.y * out_ * way_.z ) + vec3( wind.x, 0., wind.y ) * way_.w * .55 + vec3( aside_.x, 0., aside_.y ) * .75 );
  // right before the camera it ducks, or one fern would fill the picture
  float l = size * ( .66 + .4 * chance ) * ( i < 3. ? 1. + .12 * k : ( 1. - k ) * step( i, way_.x - .5 ) ) * clearView( mid, size * .4 ) * smoothstep( .5, 1.9, distance( mid, uEye ) - size * .3 ) * smoothstep( uEnd, uEnd * .8, distance( place.xz, uEye.xz ) ), tall = l * cut.w, wide = l * cut.z; wide *= .5 * mix( 1., 1.25, k * step( .3, way_.y ) ) * ( other > .5 ? 1. : -1. );
  vec3 f = toLight( mid ), side = normalize( cross( way, f ) + vec3( 1e-4, 0., 0. ) ); f = cross( side, way ); float h = l, w = wide / cut.w;
  vec3 at = vec3( foot.x, place.y - .02 - .03 * h, foot.y ) + way * h * t + side * position.x * w; at.xz += wind.xy * way_.w * h * t * t * .22; at.y -= .25 * dot( aside_, aside_ ) * h * t;
  vUv = cut.xy + vec2( position.x * .5 + .5, t ) * cut.zw; vec3 n = normalize( way * .6 + vec3( d.x * out_, .45, d.y * out_ ) + side * position.x * .4 * sign( wide ) );
  gl_Position = projectionMatrix * viewMatrix * vec4( at, 1. );
  #ifndef SHADOW
    float sun = sunAt( at + uSunD * size * .16 + vec3( 0., .12, 0. ) ) * mix( .42, 1., smoothstep( 0., .45, t ) ); vec3 tint = uLight[ kind ] * mix( vec3( .82, .9, .94 ), vec3( 1.2, 1.08, .8 ), look.z ) * ( .84 + .3 * other );
    float roof = woods( place.xz, 0. );      // under the pines there is less sky
    shade( at, side * sign( wide ), way, f, n, sun, mix( .4, 1.05, t ) * ( 1. - .4 * roof ), tint, vec3( uGlow[ kind ] ) );
  #endif
}`;

/* ================= what lies on the ground ================= */
// needles in loose heaps, drawn on the ground like the dark spots under the plants. They lie flat, so they fade before the eye could look along them
const LITTER_V = (LEAF, LEAF_V) => /* glsl */`#include <common>
${LEAF} ${LEAF_V}
attribute vec4 place, look; uniform vec4 uCut; uniform float uEnd;
void main() {
  float co = cos( place.w ), si = sin( place.w ), far = distance( place.xz, uEye.xz ), size = look.x * smoothstep( uEnd, uEnd * .72, far ); vec2 q = vec2( position.x * co - position.y * si, position.x * si + position.y * co ) * size, p = place.xz + q;
  vec4 g = texture2D( uGround, mapUv( p ) ); vec3 at = vec3( p.x, g.x + .035, p.y ), n = normalize( vec3( g.y, sqrt( max( 1. - dot( g.yz, g.yz ), .1 ) ), g.z ) ); at += normalize( uEye - at ) * ( .04 + far * .006 );
  gl_Position = size < .05 ? vec4( 2., 2., 2., 1. ) : projectionMatrix * viewMatrix * vec4( at, 1. ); vUv = uCut.xy + ( position.xy * .5 + .5 ) * uCut.zw;
  vec3 s = normalize( vec3( co, 0., si ) - n * dot( n, vec3( co, 0., si ) ) ), u = cross( s, n ); shade( at, s, u, n, n, sunAt( at + vec3( 0., .12, 0. ) ) * .8, .46, vec3( 1. ), vec3( .62 ) * mix( vec3( .92, .8, .7 ), vec3( 1.22, .98, .76 ), look.z ) );
}`;
const litterGeo = (n = 3) => { const p = [], I = []; for (let j = 0; j <= n; j++) for (let i = 0; i <= n; i++) { p.push(i / n * 2 - 1, j / n * 2 - 1, 0); if (i < n && j < n) { const a = j * (n + 1) + i; I.push(a, a + 1, a + n + 1, a + 1, a + n + 2, a + n + 1); } } const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setIndex(I); return g; };

// ivy on the tower, the lime kiln and the dry walls of the farms, measured on the stones once: [x, y, z, which way the wall looks, half size]
const IVY = [
  [-145.9,34.39,-14.96,2.2,.43],[-145.49,35.15,-13.92,1.97,.5],[-145.49,35.75,-13.95,1.98,.57],[-145.4,37.01,-13.53,1.89,.53],[-145.26,38.84,-12.17,1.61,.45],[-145.41,38.09,-13.45,1.88,.36],[-145.32,37.93,-12.75,1.73,.62],[-145.27,38.78,-11.84,1.54,.49],[-145.45,39.61,-13.25,1.84,.53],[-145.32,39.5,-12.55,1.69,.44],[-145.27,38.99,-12.42,1.66,.39],[-145.26,39.28,-11.79,1.53,.42],
  [-145.26,37.12,-12.89,1.76,.47],[-145.87,35.07,-14.72,2.15,.36],[-145.16,35.95,-12.2,1.61,.54],[-145.36,39.62,-12.87,1.76,.39],[-145.06,36.18,-11.97,1.56,.45],[-145.66,36.49,-14.25,2.05,.53],[-145.28,37.6,-12.91,1.76,.49],[-145.77,37.96,-14.13,2.04,.46],[-145.19,38.09,-12.09,1.59,.52],[-145.56,36.1,-14.06,2.01,.6],[-145.66,34.72,-14.4,2.08,.36],[-145.13,36.19,-11.42,1.45,.36],
  [-145.31,40.16,-12.31,1.64,.53],[-145.18,37.33,-11.59,1.49,.62],[-145.62,39.33,-13.72,1.95,.61],[-145.25,35.47,-10.64,1.29,.41],[-145.25,34.59,-10.33,1.23,.53],[-145.36,36.68,-13.59,1.9,.41],[-145.34,39.31,-12.21,1.62,.45],[-145.23,36.68,-10.94,1.35,.61],[-145.71,37.61,-14.19,2.04,.35],[-145.1,35.21,-11.5,1.47,.51],[-145.49,34.51,-14.24,2.03,.55],[-145.13,34.45,-10.85,1.34,.62],
  [-148.39,34.61,-16.74,2.81,.61],[-149.01,34.43,-16.91,2.94,.6],[-147.8,36.64,-16.34,2.67,.41],[-148.56,36.5,-16.69,2.84,.46],[-147.63,34.87,-16.37,2.65,.61],[-148.36,36.11,-16.6,2.8,.44],[-147.38,34.78,-16.26,2.59,.64],[-148.49,37.06,-16.65,2.83,.4],[-147.28,36.2,-16.05,2.55,.49],[-147.91,37.36,-16.37,2.7,.4],[-147.17,35.51,-16.07,2.53,.54],[-148.01,35.76,-16.54,2.73,.49],
  [-84.48,11.81,30.27,2.42,.43],[-83.8,12.35,31.41,1.84,.57],[-84.51,13.5,30.26,2.43,.61],[-84.6,11.5,30.19,2.48,.52],[-84.56,13.19,30.24,2.46,.35],[-83.67,11.63,31.54,1.77,.34],[-84.72,12.84,30.18,2.53,.4],[-84,13.04,31.02,2.03,.48],[-84.06,12.26,30.8,2.13,.36],[-83.79,11.65,31.25,1.9,.52],[-84.16,12.7,30.7,2.19,.64],[-83.13,11.57,30.29,2.11,.43],
  [-82.99,11.48,31.71,1.67,.46],[-83.05,11.6,30.92,1.92,.62],[-84.66,12.37,30.2,2.5,.63],[-84.31,13.43,30.51,2.29,.51],[-88.23,11.94,31.13,-1.94,.49],[-88.15,12.2,31.4,-1.84,.56],[-88.22,12.93,31.72,-1.7,.47],[-88.29,12.19,31.89,-1.62,.63],[-87.93,11.96,30.73,-2.15,.44],[-88.09,12.8,31.03,-2.01,.41],[-88.17,12.99,31.35,-1.86,.6],[-88.31,11.81,31.57,-1.76,.47],
  [-88.11,12.39,30.97,-2.02,.61],[-38.64,1.85,21.41,3.14,.62],[-37.99,1.78,21.37,3.14,.46],[-39.99,1.79,21.53,3.14,.61],[-38.33,2.35,21.44,3.14,.35],[-38.64,2.36,21.49,3.14,.51],[-40.84,1.86,21.55,3.14,.63],[-38.35,1.99,21.43,3.14,.35],[-39.46,2.19,21.57,3.14,.38],[-50.53,2.12,24.55,-1.57,.41],[-50.43,1.89,23.09,-1.57,.37],[-50.5,2.33,25.1,-1.57,.46],
  [-50.5,2.45,25.65,-1.57,.57],[-50.43,1.91,24.12,-1.57,.44],[-50.52,2,25.03,-1.57,.38],[-50.52,1.89,25.49,-1.57,.44],[-50.46,1.88,23.51,-1.57,.57],[73.66,9.55,52.15,1.57,.43],[73.56,9.49,50.56,1.57,.6],[73.63,9.52,51.22,1.57,.44],[73.75,9.32,53.11,1.57,.4],[73.67,9.31,51.68,1.57,.58],[73.7,9.77,52.36,1.57,.49],[73.79,9.38,53.39,1.57,.36],
  [73.73,9.51,52.73,1.57,.38],[-7.13,8.22,61.76,0,.35],[-10.52,8.04,61.79,0,.6],[-7.92,8.11,61.79,0,.54],[-10.8,8.13,61.79,0,.47],[-8.96,8.24,61.79,0,.47],[-10.2,8.02,61.8,0,.47],[-8.68,8.17,61.83,0,.41],[-11.24,8.2,61.72,0,.57],[-6.89,8,61.74,0,.48],[-9.39,8.2,61.79,0,.59],[-11.6,7.98,61.83,0,.53],
  [-9.95,8.22,61.77,0,.57],[102.52,3.66,35.09,3.14,.64],[105.08,3.67,34.98,3.14,.55],[104.53,3.92,35.02,3.14,.64],[104.21,3.95,35.02,3.14,.54],[102.95,3.69,35.08,3.14,.44],[104.49,3.64,34.97,3.14,.49],[104.21,3.57,35.04,3.14,.59],[105.45,3.94,34.9,3.14,.36],[102.5,3.57,34.73,3.14,.56],[103.68,3.77,35.11,3.14,.48],[-18.6,7.51,48.09,1.57,.37],
  [-18.55,7.55,46.43,1.57,.38],[-18.55,7.76,47.03,1.57,.54],[-18.59,7.8,47.46,1.57,.55],[-18.56,7.85,46.33,1.57,.46],[-18.46,7.98,44.84,1.57,.56],[-18.52,8.13,45.61,1.57,.56],[-18.54,7.51,47.35,1.57,.57],[-18.42,7.51,44.6,1.57,.54],[-18.52,7.55,45.45,1.57,.45],[48.09,7.7,44.58,2.9,.43],[47.36,7.65,44.79,2.9,.46],[47.18,7.3,44.8,2.9,.47],
  [46.39,7.92,45.07,2.9,.38],[47.7,7.9,44.75,2.9,.47],[47.86,7.29,44.68,2.9,.53],[45.92,7.36,45.12,2.9,.54],[48.47,7.45,44.43,2.9,.39],[45.39,7.83,45.31,2.9,.39]];

// A pine that a storm has laid down, stumps with their rings, dead branches and cones: one draw call, gone beyond 60 m
function deadWood(world, trees) {
  const R = seeded(77), g = tile(world, [LOG.x, LOG.z], 12, 62), b = new Batch(6000), g2 = tile(world, INLAND.spring.slice(0, 2), 34, 70), c = new Batch(9000), BARK = { skin: 'bark', tint: '#8d7663', rough: .95, su: 1.3, sv: .5, vary: .12 }, light = tone('#a18a76'), dark = tone('#5d4a3d');
  { const s = sin(LOG.turn), k = cos(LOG.turn), at = (u, v, y) => { const x = LOG.x + u * k + v * s, z = LOG.z - u * s + v * k; return [x, H(x, z) + y, z]; }, r = LOG.r; b.use(BARK);
    limb(b, [at(-LOG.half, 0, r * .8), at(-LOG.half * .4, .05, r * .85), at(LOG.half * .3, -.04, r * .8), at(LOG.half, .02, r * .7)], r * 1.12, r * .62, { k: 10, n: 14, ridge: .07, ribs: 5, light, dark });
    for (const [u, v, l, y] of [[-.1, .1, .9, .5], [.35, -.1, 1.1, .2], [.6, .1, .8, .7], [.82, -.05, .7, .45]]) { const a = at(u * LOG.half, 0, r * 1.2), e = at(u * LOG.half + l * .7, v * 9 * l, r + y); b.use(BARK, { tint: '#9b8a78' }).tube([a, [(a[0] + e[0]) / 2, (a[1] + e[1]) / 2 + .1, (a[2] + e[2]) / 2], e], q => .045 - .034 * q, { k: 5 }); }
    // the plate of roots that stands up at its thick end, with the earth still in it
    for (let i = 0; i < 11; i++) { const a = i / 11 * 6.283 + R() * .4, l = .45 + .4 * R(), p = at(-LOG.half + .05, 0, r * .9), e = at(-LOG.half - .12 - .3 * R(), cos(a) * l, r * .9 + sin(a) * l); if (e[1] > H(e[0], e[2]) - .2) b.use(BARK, { tint: '#6f5847' }).tube([p, [(p[0] + e[0]) / 2, (p[1] + e[1]) / 2 + .05, (p[2] + e[2]) / 2], e], q => .1 - .08 * q, { k: 5 }); }
    piece(b, M.solid, g, { far: 60 }); }
  for (const [x, z, r, h] of STUMPS) { const y = H(x, z); c.use(BARK); const ring = 12, lean = (R() - .5) * .1; c.sheet(ring, 4, (u, v) => { const a = u * 6.283, q = r * (1.35 - .4 * sqrt(v)) * (1 + .07 * sin(a * 5 + x)); return [x + cos(a) * q + lean * v, y - .1 + (h + .1) * v + .03 * sin(a * 3 + z) * v, z + sin(a) * q, .55 + .4 * v]; }, { tu: 2, tv: .5 });
    c.use({ skin: 'cut', tint: '#c2a27a', rough: .9, su: .6, sv: .6, vary: .05 }).sheet(ring, 3, (u, v) => { const a = u * 6.283, q = r * .95 * (1 + .07 * sin(a * 5 + x)) * (1 - v); return [x + cos(a) * q + lean, y + h + .03 * sin(a * 3 + z) * (1 - v), z + sin(a) * q, .8 + .15 * sin(v * 19)]; }, { tu: 1, tv: .4 }); }
  // cones under the trees: a small egg of scales, some lie open. And broken branches
  c.part = FINE; const old = trees.filter(t => !t.young); for (let i = 0; i < 90; i++) { const t = old[i * 7 % old.length], a = R() * 6.283, q = .5 + 2.6 * R(), x = t.x + cos(a) * q, z = t.z + sin(a) * q; if (i % 4 === 3) { const e = R() * 6.283, l = .35 + .6 * R(), y = H(x, z) + .04; c.use(BARK, { tint: '#86756a' }).tube([[x, y, z], [x + cos(e) * l * .5, y + .05 + .05 * R(), z + sin(e) * l * .5], [x + cos(e + .3) * l, H(x + cos(e + .3) * l, z + sin(e + .3) * l) + .02, z + sin(e + .3) * l]], k => .016 - .01 * k, { k: 4 }); continue; }
    if (onWay(x, z) < .5) continue; const r = .034 + .012 * R(); c.at(x, H(x, z) + r * .8, z, R() * 6, 1.2 + R() * .6, 0).use({ skin: 'straw', tint: R() < .5 ? '#7c5a3e' : '#93765a', rough: .9, su: .2, sv: .1, vary: .15 }).lathe([[0, -r * 1.7], [r * .8, -r * 1.2, .7], [r, -r * .3], [r * .72, r * .8, .8], [0, r * 1.7]], 7).back(); }
  c.part = CORE; piece(c, M.solid, g2, { near: 30, far: 60 });
}

// ivy on old walls: small quilts that lie against the stone, a little arched. IVY: patches [x, y, z, which way the wall looks, half size]
const IVY_V = (LEAF, LEAF_V) => /* glsl */`#include <common>
${LEAF} ${LEAF_V}
attribute vec4 place, look; uniform vec4 uCut; uniform float uEnd;
void main() {
  float si = sin( place.w ), co = cos( place.w ), spin = ( fract( look.w * 7.3 ) - .5 ) * 3.4, size = look.x * smoothstep( uEnd, uEnd * .8, distance( place.xyz, uEye ) ), own = look.w * 6.283, turn_ = atan( position.y, position.x + 1e-4 ); vec3 n = vec3( si, 0., co ), s = vec3( co, 0., - si ), u = vec3( 0., 1., 0. ); vec2 q = position.xy; float arch = ( 1. - q.x * q.x ) * ( 1. - q.y * q.y );
  // one picture, but no two patches alike: each has its own lobes, some are long and narrow, and all of them creep upwards
  vec2 r_ = q * ( 1. + dot( q, q ) * ( .17 * sin( turn_ * 2. + own ) + .15 * sin( turn_ * 3. + own * 5. ) + .08 * sin( turn_ * 5. + own * 11. ) ) ) * vec2( mix( .68, 1.12, fract( look.w * 11.3 ) ), mix( 1.3, .84, fract( look.w * 5.9 ) ) );
  vec3 s1 = s * cos( spin ) + u * sin( spin ), u1 = u * cos( spin ) - s * sin( spin ); vec3 wind = windAt( place.xz, look.w ), at = place.xyz + ( s1 * r_.x + u1 * r_.y ) * size + n * ( .03 + ( .1 + .05 * fract( look.w * 3.7 ) + .02 * wind.z * E_WIND ) * arch );
  vUv = uCut.xy + ( vec2( look.y > .5 ? - q.x : q.x, q.y ) * .5 + .5 ) * uCut.zw; gl_Position = size < .02 ? vec4( 2., 2., 2., 1. ) : projectionMatrix * viewMatrix * vec4( at, 1. ); n = normalize( n + s * q.x * .5 + u * ( .25 + q.y * .4 ) );
  shade( at, look.y > .5 ? - s1 : s1, u1, normalize( vec3( si, 0., co ) ), n, sunAt( at + vec3( si, 0., co ) * .15 ), .4 + .35 * arch, mix( vec3( .72, .84, .8 ), vec3( 1.05, 1., .8 ), look.z ), vec3( .7 ) );
}`;

// round the patches of the list grow younger ones, small and in a crooked line upwards, so that the ivy has an edge like a map and not like a string of coins
function creep(list) {
  const R = seeded(41), all = [...list]; for (const [x, y, z, a, s] of list) { const round = x < 0 ? 1 / 3.2 : 0, top = x < -100 ? 99 : x < 0 ? 13.6 : y + .12;      // the tower and the kiln are round, the walls of the farms straight and low
    for (let i = 0, n = R() < .3 ? 1 : R() < .7 ? 2 : 3, u = 0, v = 0; i < n; i++) { const e = 1.57 + (R() - .5) * 3.6, o = s * (.62 + .3 * R()), size = s * (.58 - .12 * i) * (.8 + .4 * R()); u = max(-.7, min(.7, u + cos(e) * o)); v += sin(e) * o * .9; if (y + v < H(x, z) + .1 || y + v > top) break; const back = u * u * round / 2; all.push([x + cos(a) * u - sin(a) * back, y + v, z - sin(a) * u - cos(a) * back, a + u * round, size]); } }
  return all;
}

// everything in the world that can be tapped on: nothing may grow in front of it. Animals walk about, they do not count
function things(world) { const found = new Map(), v = new THREE.Vector3(); world.traverse(o => { const s = o.userData.spot; if (s && !s.far && !found.has(s) && !/^(happy|bagheera|cat\d)/.test(s.id)) { (s.obj || o).getWorldPosition(v); found.set(s, { x: s.pos ? s.pos.x : v.x, z: s.pos ? s.pos.z : v.z, on: v.clone() }); } }); return [...found.values()]; }

/* ================= all together ================= */
// kit: tools of flora.js. Returns nothing; the trunks are walls from the first moment on, everything green comes a few frames later with the numbers of the map
export function buildWood(world, kit) {
  const { MAP, later, make, stand, foot, fill, set, LEAF, LEAF_V, PINE_V, dice } = kit, leaves = wildLeaves(set), spots = things(world), trees = plantWood().filter(t => !spots.some(s => hypot(s.x - t.x, s.z - t.z) < 2.2)), swapT = { value: new THREE.Vector2() }, swapW = { value: new THREE.Vector2() }, endW = { value: 200 }, none = { value: new THREE.Vector2(9e3, 9.1e3) };
  MAP.wood = trees;
  for (const t of trees) solid({ x: t.x, z: t.z, r: t.young ? .16 : .2 + t.size * .008, y: t.y + t.size * .4 });
  solid({ x: LOG.x, z: LOG.z, hw: LOG.half, hd: LOG.r + .02, turn: LOG.turn, y: H(LOG.x, LOG.z) + LOG.r * 1.7 }); for (const [x, z, r, h] of STUMPS) solid({ x, z, r: r * 1.15, y: H(x, z) + h }); apart(313, () => deadWood(world, trees));
  const P = [[woodGeo(2), 0, 70, 90], [woodGeo(0), 70, 420, 220], [woodGeo(0), 0, 120, 80, true]].map(([geo, from, to, room, shadow]) => ({ geo, from, to, room, shadow, mesh: make('#define WOOD\n' + PINE_V, geo, { ...leaves, uSwap: shadow ? none : swapT }, shadow, true) }));
  const kinds = { uCut: { value: Object.keys(WILD).map(cell) }, uWay: { value: Object.values(WILD).map(o => new THREE.Vector4(o.n, o.wide, o.open, o.soft)) }, uGlow: { value: Object.values(WILD).map(o => o.glow) }, uLight: { value: Object.values(WILD).map(o => new THREE.Vector3(...o.tint)) } }, wildV = WILD_V(LEAF, LEAF_V);
  const W = [[wildGeo(N), 0, 40, 170], [wildGeo(3), 40, 240, 1100], [wildGeo(N), 0, 70, 24, true]].map(([geo, from, to, room, shadow]) => ({ geo, from, to, room, shadow, only: shadow ? p => p.size > 1.3 : null, mesh: make(wildV, geo, { ...leaves, ...kinds, uSwap: shadow ? none : swapW, uEnd: shadow ? { value: 9e3 } : endW }, shadow, true) }));
  const litterEnd = { value: 26 }, L = litterGeo(), lm = make(LITTER_V(LEAF, LEAF_V), L, { ...leaves, uCut: { value: cell('litter') }, uEnd: litterEnd }, false, true); lm.renderOrder = .1; lm.material.depthWrite = false;
  const A = litterGeo(6), am = make(IVY_V(LEAF, LEAF_V), A, { ...leaves, uCut: { value: cell('ivy') }, uEnd: { value: 90 } }, false, true); am.material.side = THREE.DoubleSide; stand([{ geo: A, from: 0, to: 90, room: 230, mesh: am }])(creep(IVY).filter(([x, y, z]) => !spots.some(s => hypot(s.on.x - x, s.on.y - y, s.on.z - z) < 1.35)).map(([x, y, z, turn, size], i) => ({ x, y, z, turn, size, r: 1, b: i % 2, tint: (i * .618) % 1, chance: (i * .381 + .1) % 1 })));
  const fillT = stand([...P, foot(.09, 40, 60)]), fillW = stand([...W, foot(.5, 34, 110)]), fillL = stand([{ geo: L, from: 0, to: 30, room: 90, mesh: lm }]);
  later.push(() => {
    for (const t of trees) { t.y = MAP.height(t.x, t.z); t.b = t.bend + 2 * t.young; } fillT(trees);
    const heaps = []; for (const t of trees) for (let i = 0; i < (t.young ? 1 : 3); i++) { const a = t.turn + i * 2.3 + t.chance * 3, q = i * (.7 + .5 * t.tint), x = t.x + cos(a) * q, z = t.z + sin(a) * q; heaps.push({ x, z, y: MAP.height(x, z), size: .5 + .4 * ((t.chance * 7 + i * .37) % 1), r: 1.4, turn: a * 3, b: 0, tint: (t.tint * 5 + i * .4) % 1, chance: 0 }); } fillL(heaps);
  }, () => { fillW(MAP.plants.wild = plantWild(MAP, dice, trees, spots)); fill.bushes(MAP.plants.bushes); });
  GFX.on(level => { const p = [26, 38, 70][level], w = [16, 24, 40][level]; P[0].to = P[1].from = p; swapT.value.set(p * .65, p - 2); W[0].to = W[1].from = w; W[1].to = endW.value = [150, 200, 280][level]; swapW.value.set(w * .6, w - 1.5); litterEnd.value = [16, 20, 28][level]; });
}

// Where the wild plants stand. Each kind has its own soil: asphodel and thistles in drifts on the meadows, rockrose and lavender on the stony slopes, fennel at the waysides, ferns in the shade of the wood, cane where the ground is damp.
// The dice belong to the place, so everybody sees the same island. Nothing on ways, in houses, at things one can touch, and nothing tall where one wants to look out
const GROUPS = { cane: [[-28.4, 97.4, 2.2, 9], [-39.8, 97.2, 2, 8], [-34.6, 99.4, 1.6, 6], [-39.6, 18.4, 2.1, 8], [37.6, 21.4, 2.2, 9], [87.2, 21.4, 1.8, 7], [-226.8, 19.4, 1.8, 7]],
  oleander: [[-21.4, 24.6, 1.6, 4], [-31.6, 20.4, 1.5, 3], [-13.6, 42.4, 1.3, 3], [44.6, 24.4, 1.6, 4], [56.4, 26.6, 1.4, 3], [46.4, 39.6, 1.2, 3], [89.4, 27.2, 1.4, 3], [116.4, 26.4, 1.2, 2], [118.6, 44.6, 1.3, 3], [-240.6, 16.4, 1.4, 3], [-43.4, 84.6, 1.3, 3], [-63.4, 12.4, 1.2, 2]],
  lavender: [[-38.8, 36.4, 1.6, 7], [-16.4, 41.6, 1.4, 6], [44.4, 41.8, 1.4, 6], [57.6, 44.4, 1.6, 7], [117.4, 28.8, 1.4, 6], [-125.6, 18.6, 1.6, 6], [-82.4, 34.6, 1.5, 6], [-90.4, 28.4, 1.4, 5], [80.6, 80.4, 1.8, 8], [89.6, 88.6, 1.6, 6]],
  fennel: [[-29.6, 29.4, 1.2, 4], [53.2, 28.4, 1.2, 4], [48.6, 19.4, 1.2, 4], [-239.4, 28.6, 1.2, 4], [-59.6, 15.6, 1.4, 5], [-88.4, 21.4, 1.3, 4], [105.4, 31.4, 1.2, 4], [-52.4, 34.4, 1.2, 4]] },
  TALL = { cane: [2.7, 4.3], oleander: [1.5, 2.6], asphodel: [.7, 1.25], fennel: [1.1, 1.9], lavender: [.4, .62], thistle: [.45, .95], fern: [.42, .85], cistus: [.5, 1.15] };
function plantWild(MAP, dice, trees, spots) {
  const wild = [], P = MAP.plants, cells = new Map(), key = (x, z) => ((x + 400) >> 2) * 1000 + ((z + 200) >> 2), mark = (x, z, r) => { const k = key(x, z); cells.has(k) ? cells.get(k).push([x, z, r]) : cells.set(k, [[x, z, r]]); };
  for (const [k, r] of [['pines', .7], ['grove', 1.1], ['agaves', .9], ['pears', 1.1]]) for (const p of P[k] || []) mark(p.x, p.z, r); for (const p of P.bushes) mark(p.x, p.z, p.size * .5); for (const t of trees) mark(t.x, t.z, t.young ? .8 : .5);
  const room = (x, z, d) => { for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) for (const [a, b, r] of cells.get(key(x + i * 4, z + j * 4)) || []) if (hypot(a - x, b - z) < d + r) return false; return true; };
  const built = [...SOLIDS.filter(o => o.from === undefined), ...DECKS].map(o => ({ x: o.x ?? (o.x0 + o.x1) / 2, z: o.z ?? (o.z0 + o.z1) / 2, a: o.r || o.hw || (o.x1 - o.x0) / 2, b: o.r || o.hd || (o.z1 - o.z0) / 2, c: o.c ?? 1, s: o.s ?? 0 }));
  const wall = (x, z, d) => built.some(o => { const dx = x - o.x, dz = z - o.z; if (abs(dx) > o.a + o.b + d || abs(dz) > o.a + o.b + d) return false; return abs(dx * o.c - dz * o.s) < o.a + d && abs(dx * o.s + dz * o.c) < o.b + d; });
  const cairns = QPOS.cairns.map(([a, b]) => { const dx = -30 - a, dz = -485 - b, l = hypot(dx, dz); return [a, b, dx / l, dz / l]; }), view = (x, z) => cairns.some(([a, b, dx, dz]) => { const u = (x - a) * dx + (z - b) * dz; return u > -3 && u < 45 && abs((x - a) * dz - (z - b) * dx) < 3.5 + u * .35; }) || outlook(x, z) || x > -56 && x < 98 && z - tab(COAST, x) < 12;
  const put = (kind, x, z, k) => { const [lo, hi] = TALL[kind], size = lo + (hi - lo) * k, d = min(size * .3, .5), R = dice(x * 3.1, z * 2.7); if (distPath(x, z) < 1.7 + d || onWay(x, z) < 1.1 + d || onTrack(x, z) < 1.4 + d || cleared(x, z) || nearKey(x, z, size > 1.3 ? 3.4 : 2.4) || spots.some(s => hypot(s.x - x, s.z - z) < (size > 1 ? 2.6 : 1.9)) || size > 1.3 && view(x, z) || abs(MAP.height(x + 1, z) - MAP.height(x - 1, z)) + abs(MAP.height(x, z + 1) - MAP.height(x, z - 1)) > 2.4 || !room(x, z, d) || wall(x, z, .2 + d * .6)) return false;
    wild.push({ x, y: MAP.height(x, z), z, r: size * .7, turn: R() * 6.283, size, b: KIND[kind], tint: R(), chance: R() }); mark(x, z, d * .6); return true; };
  const [SX, SZ] = INLAND.spring; for (const kind in GROUPS) for (const [x, z, r, n] of GROUPS[kind]) { const R = dice(x, z); for (let i = 0; i < n; i++) { const a = i * 2.4 + R(), q = r * sqrt((i + .3) / n); put(kind, x + cos(a) * q, z + sin(a) * q * .8, 1 - .75 * q / r + .25 * R() - .1); } }
  const mastic = []; for (let z = -24; z < 200; z += 3.7) for (let x = -334; x < 156; x += 3.7) {
    const R = dice(x + .7, z - .3), a = x + (R() - .5) * 3.6, b = z + (R() - .5) * 3.6, q = R(), s = R(), w = woods(a, b), rs = hypot(a - SX, b - SZ), drift = (kind, n, wide) => { for (let i = 0; i < n; i++) { const e = i * 2.4 + s * 6, o = wide * sqrt(i / n); put(kind, a + cos(e) * o, b + sin(e) * o, (R() + s) * .5); } };
    if (w > .2) { if (rs < 7.6) continue; const shade = fbm(a * .09 + 4, b * .09, 2); if (q < .16 + .5 * (1 - sstep(9, 26, rs)) + .5 * sstep(.05, .3, shade)) drift('fern', 2 + (s * 3 | 0), 1.3); else if (q > .84 && rs > 11 && onWay(a, b) > 2.4 && !nearKey(a, b, 3.4) && room(a, b, .9) && !cleared(a, b) && !outlook(a, b)) { const h = .7 + .9 * s; mastic.push({ x: a, y: MAP.height(a, b), z: b, r: h * .9, turn: s * 6.283, size: h, b: 1, tint: R(), chance: R() }); mark(a, b, h * .5); } else if (q > .7) drift('cistus', 1, .8); continue; }
    const g = MAP.at('land', 2, a, b), m = MAP.at('meadow', 0, a, b), sand = MAP.at('land', 3, a, b), near = min(distPath(a, b), onTrack(a, b), onWay(a, b)); if (MAP.height(a, b) < 1.5 || sand > .3 || g < .1) continue;
    const dry = fbm(a * .031 + 11, b * .031, 3), rough = fbm(a * .055 - 20, b * .055 + 4, 3);
    if (m > .22 && q < .02 + .24 * sstep(.1, .36, dry)) drift('asphodel', 1 + (s * 4 | 0), 1.9);
    else if (near < 5 && q > .87) drift(s < .45 ? 'fennel' : 'thistle', 2 + (s * 3 | 0), 1.2);
    else if (m > .18 && q > .965 - .3 * sstep(.12, .36, -dry)) drift('thistle', 1 + (s * 4 | 0), 1.7);
    else if (q > .3 && q < .33 + .42 * sstep(-.1, .32, rough)) drift(s < .74 ? 'cistus' : 'lavender', 1 + (s * 3 | 0), 1.6);
  }
  if (mastic.length) P.bushes.push(...mastic); return wild;
}
