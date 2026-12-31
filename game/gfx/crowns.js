// The crowns of the island: Aleppo pines, stone pines, savins and the bushes, near by as branches with boughs of needles on them, in the distance as small pictures of the same trees.
// crownplan.js grows them, sources/scenery/crowns draws the needles (gx_crowns) and the pictures for the distance (gx_pines, gx_bushes). All kinds that stand in one crowd are one draw call: the shader reads the shape of its kind out of a table.
// flora.js brings the tools (light, wind, shadow, crowds), flora.js and wood.js say where the trees stand.
import * as THREE from '../lib/three.js';
import { LITE, GFX, ENV, GLSL_SEE, every } from './core.js';
import { TREES, CELLS, LONE, V } from './crownplan.js';
import { fbm, sstep, seeded, distPath, nearKey, nearBuild, onWay, cleared } from './terrain.js';
import { SOLIDS } from './solid.js';
import { outlook, blooms } from './woodplan.js';

const at = (list, level) => list[Math.min(level, list.length - 1)];
const load = (name, colour) => { const t = new THREE.TextureLoader().load(`assets/${name}.webp`); t.anisotropy = LITE ? 2 : 4; if (colour) t.colorSpace = THREE.SRGBColorSpace; return t; };

/* ================= the table with all trees ================= */
// Four numbers per point. A bough: foot, half width | way it grows, length | which way it looks, how much sky it sees | cell, pad, branch, turn. A ring of wood (three to a ring, two rings to a piece): middle, radius | side, place on the bark | way, branch
const CARDS = 160, RINGS = [[8, 8], [5, 8], [4, 30], [3, 28]], PIECES = RINGS.reduce((s, r) => s + r[1], 0), STRIDE = CARDS * 4 + PIECES * 6, WIDE = 128;
const FIRST = []; RINGS.reduce((s, r, i) => { FIRST[i] = s; return s + r[1]; }, 0);
function table() {
  const D = new Float32Array(Math.ceil(TREES.length * STRIDE / WIDE) * WIDE * 4), put = (i, ...v) => D.set(v, i * 4), len = a => Math.hypot(...a), sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], unit = a => { const l = len(a) || 1; return a.map(v => v / l); }, cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  TREES.forEach(([, grow], k) => {
    const T = grow(), base = k * STRIDE, used = RINGS.map(() => 0);
    T.cards.slice(0, CARDS).forEach((c, i) => { const o = base + i * 4; put(o, ...c.c, c.w); put(o + 1, ...c.a, c.h); put(o + 2, ...c.n, c.open); put(o + 3, c.cell, c.pad, c.id, c.turn); });
    for (const w of T.wood) { const g = RINGS.findIndex(r => r[0] === w.k); let v = .1, dir = 1;
      const ring = w.P.map((p, i) => { const d = unit(sub(w.P[Math.min(i + 1, w.P.length - 1)], w.P[Math.max(i - 1, 0)])); return [p, w.r[i] * (w.flare && i === 0 ? 1.35 : 1), unit(cross(d, [.13, .1, .98])), d]; });
      for (let i = 0; i < ring.length - 1 && used[g] < RINGS[g][1]; i++) { const o = base + CARDS * 4 + (FIRST[g] + used[g]++) * 6, l = Math.min(len(sub(ring[i + 1][0], ring[i][0])) * (w.k === 8 ? .32 / (ring[i][1] + ring[i + 1][1]) : 5.4), .98); if (v + dir * l > 1 || v + dir * l < 0) dir = v > .5 ? -1 : 1; const v1 = Math.min(Math.max(v + dir * l, 0), 1);      // the bark goes up and down in its cell, it never leaves it
        ring.slice(i, i + 2).forEach(([p, r, x, d], e) => { put(o + e * 3, ...p, r); put(o + e * 3 + 1, ...x, e ? v1 : v); put(o + e * 3 + 2, ...d, w.id); }); v = v1; } }
  });
  const t = new THREE.DataTexture(D, WIDE, D.length / 4 / WIDE, THREE.RGBAFormat, THREE.FloatType); t.needsUpdate = true; return t;
}

/* ================= shaders ================= */
const NEAR_V = (LEAF, LEAF_V) => /* glsl */`#include <common>
${LEAF} ${LEAF_V} varying vec2 vFade;
attribute vec4 place;   // where it stands (x, y, z), turn
attribute vec4 look;    // size, kind + how far the wind has bent it, tint, chance
uniform highp sampler2D uTree; uniform vec2 uSwap; uniform float uGrow, uBush; uniform vec3 uGreen[ ${TREES.length} ], uBloom[ ${TREES.length} ];   // uSwap: here it changes to the picture | uGrow: fewer boughs have to be larger | uBush: 1 where every branch stands on the ground below it | uGreen, uBloom: tint of leaves and flowers
vec4 row( int i ) { return texelFetch( uTree, ivec2( i & ${WIDE - 1}, i >> ${Math.log2(WIDE)} ), 0 ); }
float co, si, mirror, bend; vec3 wind;
vec3 turned( vec3 p ) { p.x *= mirror; return vec3( p.x * co - p.z * si, p.y, p.x * si + p.z * co ); }
vec3 stand( vec3 p ) {   // years of wind: bent, and short on the weather side. And the wind of this moment
  const vec3 w = vec3( .5, 0., .866 ); p.xz *= .9 + .22 * fract( look.w * 5.3 ); p += w * ( bend * pow( max( p.y, 0. ), 1.6 ) - min( dot( p, w ), 0. ) * bend * .75 ); p.y *= 1. - .3 * bend; p.xz += wind.xy * p.y * p.y * .07; return place.xyz + p * look.x;
}
void main() {
  int kind = int( look.y ), base = kind * ${STRIDE}; float size = look.x; bend = min( fract( look.y ) * 1.12, .9 ); co = cos( place.w ); si = sin( place.w ); mirror = fract( look.w * 3.71 ) > .5 ? 1. : -1.; wind = windAt( place.xz, look.w );
  vec3 p, side, up, f, n; vec3 light = uGreen[ kind ]; float sun = 0.;
  if ( position.z >= 0. ) {   // a bough
    int i = base + int( position.z + .5 ) * 4; vec4 A = row( i ), B = row( i + 1 ), C = row( i + 2 ), D = row( i + 3 ); float own = fract( look.w * 13.7 + D.z * .618 ), chance = fract( own * 7.3 + position.z * .37 ), have = step( .07 * ( 1. - uBush ), fract( look.w * 5.9 + D.z * .618 ) ) * step( .001, A.w );      // here and there a branch has lost its needles
    vec3 way = B.xyz; way.y += sin( uWind.z + own * 6.28 ) * E_WIND * .05 * wind.z; way += vec3( sin( uWind.w + chance * 6.28 ), 0., cos( uWind.w + chance * 9. ) ) * ( .012 + .05 * E_WIND * wind.z );      // the branch nods, the twigs tremble
    vec3 c = stand( turned( A.xyz ) ), tip = stand( turned( A.xyz + way * B.w ) ); if ( uBush > .5 ) { c.y += texture2D( uGround, mapUv( c.xz ) ).x - place.y; tip.y += texture2D( uGround, mapUv( tip.xz ) ).x - place.y; } vec3 mid = D.y > .5 ? c : mix( c, tip, .5 ); float w = A.w * size * uGrow * ( .88 + .26 * chance ) * have, h = B.w * size * uGrow * ( .9 + .24 * chance ) * have, free = clearView( mid, h * .5 );
    if ( uBush > .5 ) free = smoothstep( .35, .8, free ) * smoothstep( .25, .7, clearView( place.xyz + vec3( 0., size * .4, 0. ), size * .35 ) );      // a bush in the way goes as a whole: its last boughs, half as large, would lie about like loose tufts
    w *= free; h *= free; f = toLight( mid );
    if ( D.y > .5 ) { up = normalize( vec3( 1e-4, 1., 0. ) - f * f.y ); side = cross( up, f ); vec3 s0 = side; float a = D.w + sin( uWind.w + chance * 6. ) * E_WIND * wind.z * .06; side = s0 * cos( a ) - up * sin( a ); up = up * cos( a ) + s0 * sin( a ); p = c + side * position.x * w + up * position.y * h; }
    else { up = normalize( tip - c ); side = normalize( cross( up, f ) + vec3( 1e-5 ) ); f = cross( side, up ); p = c + side * position.x * w + up * ( position.y * .5 + .5 ) * h; if ( D.w > .5 ) side = -side; }
    vUv = vec2( ( mod( D.x, 4. ) + .5 + position.x * ( D.y < .5 && D.w > .5 ? -.488 : .488 ) ) * .25, 1. - ( floor( D.x * .25 ) + .5 - position.y * .488 ) * .5 );
    #ifndef SHADOW
      n = normalize( turned( C.xyz ) + ( p - mid ) / max( h, .01 ) * .55 ); sun = sunAt( mix( mid, p, .65 ) + uSunD * size * mix( .07, .16, uBush ) + n * .12 );
      vec3 tint = light * mix( vec3( .86, .94, 1.04 ), vec3( 1.16, 1.05, .84 ), look.z ) * ( .86 + .28 * chance ); float blooms = smoothstep( .35, .6, fract( look.w * 7.3 ) );
      shade( p, side, up, f, n, sun, ( .15 + .85 * C.w ) * mix( .86 + .14 * position.y, .74 + .4 * position.y, uBush ), tint, mix( vec3( .95, .9, .86 ), mix( tint * vec3( .3, .34, .2 ), uBloom[ kind ], blooms ), uBush ) );
    #endif
  } else {   // wood
    int s = int( -position.z - .5 ), i = base + ${CARDS * 4} + s * 6 + int( position.y + .5 ) * 3; vec4 A = row( i ), B = row( i + 1 ), C = row( i + 2 ); float a = position.x * 6.28318; vec3 y = cross( C.xyz, B.xyz ), r = B.xyz * cos( a ) + y * sin( a );
    p = stand( turned( A.xyz + r * A.w ) ); n = turned( r ); up = turned( C.xyz ); side = normalize( cross( up, n ) + vec3( 1e-5 ) ); f = n;
    float x = position.x, fold = s < ${FIRST[2]} ? .4 : s < ${FIRST[3]} ? .5 : ${(1 / 3).toFixed(5)}, u = s < ${RINGS[0][1]} ? x - .5 : ( ( x < fold ? 1. - x / fold : ( x - fold ) / ( 1. - fold ) ) - .5 ) * min( 1., A.w * 36. );      // the bark goes half round and back again: it turns at a corner, otherwise one side of five would have no width in the picture
    vUv = vec2( .875 + u * .244, .25 + ( B.w - .5 ) * .488 );
    #ifndef SHADOW
      sun = sunAt( p + uSunD * .25 + n * .15 ); float high = kind > ${V.savin} ? 0. : smoothstep( .12, .75, A.y ); vec3 bark = mix( vec3( 1.12, 1.1, 1.08 ), vec3( 1.32, 1.19, 1.08 ), high * ( .4 + .6 * look.z ) ) * mix( .85, 1.15, fract( look.w * 9.1 ) );      // grey plates below, rusty red above
      shade( p, side, up, f, n, sun, mix( .5, .72, smoothstep( 0., .3, A.y ) ), vec3( 1. ), bark );
    #endif
  }
  gl_Position = projectionMatrix * viewMatrix * vec4( p, 1. ); vFade = vec2( 0., 1. - smoothstep( uSwap.x, uSwap.y, distance( place.xz, uEye.xz ) ) );
}`;
// In the distance: one picture, turned to the eye. Four views of every tree, seen from behind they are mirrored: so there is one for every 45 degrees, and between two of them the picture changes point by point. Where post.js does not join the pictures (low quality, rain) the points would be seen: there it changes at once
const BOX = { tree: [.57, -.03], bush: [.85, -.1] }, FAR_V = (LEAF, LEAF_V) => /* glsl */`#include <common>
${LEAF} ${LEAF_V} varying vec2 vFade;
attribute vec4 place, look; uniform vec2 uSwap, uBox; uniform float uBush; uniform vec3 uGreen[ ${TREES.length} ], uBloom[ ${TREES.length} ];      // uBox: half width and foot of the picture
void main() {
  int kind = int( look.y ); float bend = min( fract( look.y ) * 1.12, .9 ), mirror = fract( look.w * 3.71 ) > .5 ? 1. : -1., near = 1. - smoothstep( uSwap.x, uSwap.y, distance( place.xz, uEye.xz ) );
  vec2 e = normalize( uEye.xz - place.xz + vec2( 1e-4, 0. ) ); float a = atan( e.y, e.x ) - place.w; if ( mirror < 0. ) a = 3.14159265 - a; a *= 1.27323954; float k = floor( a ), melt = E_LEVEL < .5 ? .004 : .15 * ( 1. - min( 1., E_RAIN * 1.5 ) ) + .004, b = smoothstep( .5 - melt, .5 + melt, a - k ); k = mod( k + position.z, 8. ); float back = k > 3.5 ? -1. : 1., view = mod( k, 4. );
  vFade = position.z < .5 ? vec2( near, mix( 1.01, near, b ) ) : vec2( mix( 1.01, near, b ), 1.01 );
  vec3 f = vec3( e.x, 0., e.y ), side = vec3( e.y, 0., -e.x ), wind = windAt( place.xz, look.w ), p = side * position.x * uBox.x + vec3( 0., uBox.y + position.y * uBox.x * 2., 0. ); const vec3 w = vec3( .5, 0., .866 );
  p.xz *= .9 + .22 * fract( look.w * 5.3 ); p += w * ( bend * pow( max( p.y, 0. ), 1.6 ) - min( dot( p, w ), 0. ) * bend * .75 ); p.y *= 1. - .3 * bend; p.xz += wind.xy * p.y * p.y * .07; p = place.xyz + p * look.x; if ( uBush > .5 ) p.y += texture2D( uGround, mapUv( p.xz ) ).x - place.y;
  float turn = back * mirror; int slot = kind - ( uBush > .5 ? ${LONE} : 0 ); vUv = vec2( ( view + 4. * float( slot & 1 ) + .5 + position.x * turn * .492 ) * .125, 1. - ( float( slot >> 1 ) + 1. - .008 - position.y * .984 ) * ( uBush > .5 ? .25 : ${1 / Math.ceil(LONE / 2)} ) );
  gl_Position = vFade.y - vFade.x < .002 ? vec4( 2., 2., 2., 1. ) : projectionMatrix * viewMatrix * vec4( p, 1. );
  vec3 mid = place.xyz + vec3( 0., look.x * .62, 0. ); float sun = sunAt( mid + uSunD * look.x * .5 );
  vec3 tint = uGreen[ kind ] * mix( vec3( .86, .94, 1.04 ), vec3( 1.16, 1.05, .84 ), look.z ); float blooms = smoothstep( .35, .6, fract( look.w * 7.3 ) );
  shade( p, side * turn, vec3( 0., 1., 0. ), f, vec3( 0. ), sun, 1., tint, mix( vec3( 1.2, 1.08, .98 ), mix( tint * vec3( .3, .34, .2 ), uBloom[ kind ], blooms ), uBush ) );
}`;
// The light of a leaf: from the front, through it (yellower, strongest when one looks into the sun), from the sky and from the ground
const CROWN_F = /* glsl */`#include <common>
#include <packing>
uniform sampler2D uLeaf; varying vec2 vUv, vFade;
#ifndef SHADOW
uniform sampler2D uRelief; uniform float uSoft, uShine, uFlat, uBush, uVeil, uTick; varying vec3 vSun, vSky, vLow, vTint, vBloom, vL, vH, vUp, vAir;${GLSL_SEE}
#endif
void main() {
  vec4 s = texture2D( uLeaf, vUv, -1. ); float a = s.a;
  #ifdef SHADOW
    if ( a < .4 ) discard; gl_FragColor = packDepthToRGBA( gl_FragCoord.z );
  #else
    // fine needles are thinner than a point: here by chance, and by another chance in every frame, so the average of the last pictures (post.js) shows them as a veil and not as lumps
    float q = fract( 52.9829189 * fract( dot( floor( gl_FragCoord.xy ) + uTick * 5.588238, vec2( .06711056, .00583715 ) ) ) ); if ( a < mix( mix( .45, .08 + .74 * q, uVeil ), .04, uSoft ) || q < vFade.x || q >= vFade.y || hides( 1. ) || tooNear() ) discard;
    vec3 m = texture2D( uRelief, vUv, -.5 ).rgb, n = normalize( vec3( m.xy * 2. - 1., .45 ) + vH * 1.1 ); float flower = smoothstep( .8, .95, m.b ), leaf = smoothstep( .1, .22, m.b ) * ( 1. - flower ), t = clamp( m.b * 2. - .5, 0., 1. ), thin = mix( t, .8, uFlat ), open = mix( 1., .18 + .88 * t, uFlat * leaf );
    vec3 c = s.rgb * mix( mix( vBloom, vec3( 1.1 ), uBush ), vTint, leaf ); c = mix( c, dot( s.rgb, vec3( 1. ) ) * vBloom, flower ); float face = dot( n, vL ), eye = max( - vL.z, 0. ); eye *= eye;
    vec3 through = c * ( .4 + c * vec3( 2.2, 2.1, .5 ) ) * leaf * ( .3 + .7 * thin ) * ( max( - face, 0. ) * .6 + .2 + 1.15 * eye * eye );
    vec3 col = vSun * open * ( c * max( ( face + .22 * leaf ) / ( 1. + .22 * leaf ), 0. ) * .92 + through ) + c * mix( vLow, vSky, clamp( dot( n, vUp ) * .5 + .5, 0., 1. ) ) * open * 1.75;
    vec3 h = normalize( vL + vec3( 0., 0., 1.02 ) ); float w = max( dot( n, h ), 0. ); w *= w; w *= w; w *= w; w *= w; col += ( vSun * w * .035 + vSky * .015 ) * uShine * leaf * open;
    if ( E_NIGHT > 0. ) col = mix( col, dot( col, vec3( .3, .55, .15 ) ) * vec3( .78, 1., 1.3 ), .65 * E_NIGHT );
    gl_FragColor = vec4( col + vAir, mix( 1., mix( clamp( ( a - .45 ) / max( fwidth( a ), .001 ) + .5, 0., 1. ), clamp( ( a - .04 ) * 1.12 + ( q - .5 ) * .25, 0., 1. ), uVeil ), uSoft ) );
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
  #endif
}`;

/* ================= shapes: only numbers of places in the table ================= */
// first the wood one sees, then the boughs, the most important ones first, then the thin twigs: so a level of quality only has to say how far it draws
function treeGeo(cards, rings, shadow) {
  const P = [], I = [], wood = (g, n) => { const k = RINGS[g][0]; for (let s = 0; s < n; s++) { const o = P.length / 3; for (let e = 0; e < 2; e++) for (let j = 0; j <= k; j++) P.push(j / k, e, -(FIRST[g] + s) - 1); for (let j = 0; j < k; j++) I.push(o + j, o + j + k + 1, o + j + 1, o + j + 1, o + j + k + 1, o + j + k + 2); } };
  for (let g = 0; g < (shadow ? 2 : 3); g++) wood(g, rings[g]); const trunk = I.length;
  for (let i = 0; i < cards; i++) { const o = P.length / 3; P.push(-1, -1, i, 1, -1, i, -1, 1, i, 1, 1, i); I.push(o, o + 1, o + 2, o + 1, o + 3, o + 2); } if (!shadow) wood(3, rings[3]);
  const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I); return Object.assign(g, { trunk, cards });
}
const farGeo = rows => { const P = [], I = []; for (let q = 0; q < 2; q++) for (let j = 0; j <= rows; j++) { const o = P.length / 3; P.push(-1, j / rows, q, 1, j / rows, q); if (j < rows) I.push(o, o + 1, o + 2, o + 1, o + 3, o + 2); } const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I); return g; };

// tint of the leaves and of the flowers
const LOOKS = { pine: [[1.12, 1.18, 1.16], [1, 1, 1]], stone: [[1.02, 1.1, 1], [1, 1, 1]], young: [[1.24, 1.3, 1.1], [1, 1, 1]], savin: [[1.1, 1.05, .98], [1, 1, 1]], olive: [[2.15, 1.62, 3.3], [1, 1, 1]], broad: [[1.35, 1.2, 1], [1, 1, 1]], juniper: [[1.46, 1.16, 1.24], [.3, .3, .3]], mastic: [[1.52, 1.22, 1.2], [.3, .3, .3]], mastic2: [[1.8, 1.36, 1.2], [.3, .3, .3]], rosemary: [[1.05, 1.05, 1], [.5, .46, .8]], thyme: [[1.25, 1.14, .84], [.62, .34, .52]], broom: [[1.1, 1.2, .7], [.95, .7, .07]] };
// three crowds: the trees of the coast, the pines of the wood, the bushes. swap: where they change to the picture (low, medium, high, "Max"), use: boughs at these levels
const CROWDS = { coast: { cards: 160, rings: [8, 8, 30, 28], dark: 60, dense: .82, swap: [34, 46, 90, 140], use: [84, 104, 160], room: [260, 600, 120] }, wood: { cards: 90, rings: [7, 0, 21, 28], dark: 32, dense: .58, swap: [24, 36, 70, 110], use: [52, 64, 90], room: [220, 260, 120] }, bushes: { bush: 1, cards: 48, rings: [0, 0, 0, 0], dark: 16, swap: [22, 34, 60, 90], use: [24, 34, 48], room: [600, 2200, 220], fade: 5, end: 330, darkTo: 90 } };
export function buildCrowns({ LEAF, LEAF_V, leafMaterial, maps, mats, set }) {
  const v3 = k => ({ value: TREES.map(([n]) => new THREE.Vector3(...LOOKS[n]?.[k] || LOOKS.pine[k])) }), tick = { value: 0 }, veil = { value: 0 };
  const tree = { uTree: { value: table() }, uShine: { value: 1 }, uSoft: set.uSoft, uGreen: v3(0), uBloom: v3(1), uTick: tick, uVeil: veil }, none = { value: new THREE.Vector2(9e3, 9.1e3) };
  const needles = { ...tree, uLeaf: { value: load(LITE ? 'gx_crowns_m' : 'gx_crowns', true) }, uRelief: { value: load('gx_crowns_r') }, uFlat: { value: 0 } }, small = n => ({ ...tree, uLeaf: { value: load(LITE ? n + '_m' : n, true) }, uRelief: { value: load(n + '_r') }, uFlat: { value: 1 } }), far_ = [small('gx_pines'), small('gx_bushes')];
  let n = 0, level_ = 1; every(() => { veil.value = level_ ? 1 - Math.min(1, ENV.rain * 1.5) : 0; tick.value = veil.value > .2 ? n++ % 8 : 0; }); GFX.on(level => { level_ = level; });      // as post.js: in rain the pictures are hardly joined, then the chance would be seen
  const near = NEAR_V(LEAF, LEAF_V), far = FAR_V(LEAF, LEAF_V), make = (vertexShader, geo, uniforms, shadow) => { const m = leafMaterial({ vertexShader, fragmentShader: CROWN_F, defines: shadow ? { SHADOW: 1 } : {} }, uniforms, maps); if (!shadow) { mats.push(m); return new THREE.Mesh(geo, m); } const o = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ side: THREE.DoubleSide })); o.customDepthMaterial = m; return o; };      // the sun sees both sides of a bough
  return {
    layers(name) {
      const o = CROWDS[name], swap = { value: new THREE.Vector2() }, grow = { value: 1 }, g = [treeGeo(o.cards, o.rings), farGeo(o.bush ? 1 : 3), treeGeo(o.dark, o.rings, true)], own = { uBush: { value: o.bush || 0 }, uBox: { value: new THREE.Vector2(...BOX[o.bush ? 'bush' : 'tree']) } }, fade_ = o.fade || 8;
      const L = [[near, { ...needles, ...own, uSwap: swap, uGrow: grow }], [far, { ...far_[o.bush || 0], ...own, uSwap: swap }], [near, { ...needles, ...own, uSwap: none, uGrow: { value: Math.sqrt(o.cards / o.dark) * (o.dense || 1) } }, true]].map(([v, u, shadow], i) => ({ geo: g[i], from: 0, to: [0, o.end || 420, o.darkTo || 120][i], room: o.room[i], shadow, mesh: make(v, g[i], u, shadow) }));
      GFX.on((level, most) => { const k = most || GFX.max ? 3 : level, fade = k ? fade_ : 1, p = at(o.swap, k), n = at(o.use, k), all = n >= o.cards; L[0].to = p; L[1].from = p - fade; swap.value.set(p - fade, p - .5); grow.value = Math.sqrt(o.cards / n); g[0].setDrawRange(0, all ? Infinity : g[0].trunk + n * 6); });
      return L;
    }
  };
}
// which tree stands there: list of { x, z, b: how far it is bent, chance }. The places stay as they are, only the kind is chosen
export const dress = {
  coast: (pines, grove) => [...pines.map(p => { const c = p.chance * 11.3 % 1, k = p.b > .45 ? c < .5 ? V.coastC : V.coastA : c < .16 ? V.stone : c < .46 ? V.coastA : c < .8 ? V.coastB : V.coastC; return { ...p, b: k + Math.min(k === V.stone ? p.b * .3 : p.b, .88) / 1.12 }; }), ...grove.filter(isGrown).map(p => { const k = Math.floor(p.b + .01), [to, a, b] = PLANTED[k]; return { ...p, b: to + Math.min(p.b % 1, .8) * (k === 4 ? .34 : .8), tint: a + (b - a) * p.tint }; })],
  wood: trees => trees.map(p => ({ ...p, b: (p.young ? V.young : p.chance * 11.3 % 1 < .5 ? V.woodA : V.woodB) + Math.min(p.bend, .88) / 1.12 }))
};
// the list of the planted trees: 0 olive, 1 fig, 2 carob, 3 almond, 4 savin, 5 wild olive, 6 tamarisk (this one flora.js draws). Kind here, and from which to which tint, 0 bluish to 1 yellowish
const PLANTED = [[V.olive, 0, .35], [V.broad, .75, 1], [V.broad, 0, .35], [V.olive, .7, 1], [V.savin, 0, 1], [V.olive, .1, .5]];
export const isGrown = p => Math.floor(p.b + .01) < 6;
// The bushes: 0 juniper, 1 mastic, 2 rosemary, 3 thyme, 4 broom. Where the ground is good they do not stand like dots: smaller ones have come up round them and all of it has grown into one thicket
dress.bushes = (list, height) => {
  const out = [], KIND = [V.juniper, V.mastic, V.rosemary, V.thyme, V.broom], kind = p => p.b === 1 && p.chance * 7.7 % 1 < .42 ? V.mastic2 : KIND[p.b], round = SOLIDS.filter(o => o.from === undefined).map(o => [o.x ?? (o.x0 + o.x1) / 2, o.z ?? (o.z0 + o.z1) / 2, o.r || Math.hypot(o.hw || (o.x1 - o.x0) / 2, o.hd || (o.z1 - o.z0) / 2)]);
  for (const p of list) {
    out.push({ ...p, b: kind(p) + .08 + .4 * (p.chance * 3.3 % 1) }); if (p.size < .7) continue;
    const R = seeded(Math.floor(Math.abs(p.x * 713 + p.z * 1291)) % 99991 + 7); R(); const thick = sstep(-.06, .3, fbm(p.x * .045 - 5, p.z * .045 + 2, 3)), n = p.b > 1 ? (R() < .4 ? 1 : 0) : Math.round(.4 + 2.6 * thick * (.5 + R())); let a = R() * 6.283;
    for (let i = 0; i < n; i++) {
      a += 1.4 + 1.6 * R(); const size = p.size * (.42 + .5 * R()), d = p.size * (.5 + .35 * R()) + size * .3, x = p.x + Math.cos(a) * d, z = p.z + Math.sin(a) * d, q = R(), b = p.b > 1 ? p.b : q < .5 ? p.b : q < .74 ? 1 - p.b : q < .88 ? 2 : 3;
      if (distPath(x, z) < 2.2 + size * .8 || onWay(x, z) < 1 + size * .7 || nearKey(x, z, 3.2 + size * .6) || nearBuild(x, z, .4) || cleared(x, z) || outlook(x, z) || blooms(x, z) >= .3 || round.some(s => Math.hypot(s[0] - x, s[1] - z) < s[2] + size * .55)) continue;
      const o = { x, z, y: height(x, z), size, r: size * .9, turn: R() * 6.283, tint: Math.min(1, Math.max(0, p.tint + (R() - .5) * .5)), chance: R(), b }; if (Math.abs(o.y - p.y) > d) continue; out.push({ ...o, b: kind(o) + .08 + .4 * R() });
    }
  } return out;
};
