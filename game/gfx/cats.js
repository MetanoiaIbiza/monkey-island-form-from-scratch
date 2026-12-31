// The three cats of the bay: Safra (ginger), Boira (grey) and Pirata (pied). One small model for all of them, the coats are painted in the shader.
// Close by: skin with eyes and whiskers, fur in thin shells, shadow = 3 draw calls. From 8 m the skin alone, from 60 m nothing.
import * as THREE from '../lib/three.js';
import { ENV, GFX, every, pickQ } from './core.js';
import { solid } from './solid.js';
import { Batch, crate, piece, shade, skinned, sow } from './props.js';

const CALM = matchMedia('(prefers-reduced-motion: reduce)').matches;
const { sin, cos, abs, exp, floor, min, max, PI, atan2, hypot } = Math;
const clamp = (x, a, b) => max(a, min(b, x)), sst = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const near = (now, want, speed, dt) => now + (want - now) * (1 - exp(-speed * dt)), rnd = (a, b) => a + Math.random() * (b - a);
const hash = (i, s) => { const x = sin(i * 127.1 + s * 311.7) * 43758.5453; return x - floor(x); };

// base, stripes or patches, white parts, skin of the nose, iris | kind of pattern: 0 tabby, 1 grey as fog, 2 white with black patches
const COATS = {
  ginger: { base: '#b9733a', dark: '#74380f', white: '#e9dcc6', nose: '#b8766c', iris: '#a08f3f', kind: 0 },
  grey: { base: '#7d7b79', dark: '#403f42', white: '#cfccc6', nose: '#6e4b4d', iris: '#b9822c', kind: 1 },
  pied: { base: '#e6ddcd', dark: '#1b1816', white: '#efe7d9', nose: '#bd7d73', iris: '#82904c', kind: 2 }
};
const SIZE = 1.08;      // of the model
// where a hand strokes, from the forehead to the back (metres in the model)
const RIDGE = [[.348, .080], [.350, .045], [.326, .012], [.264, -.016], [.222, -.046], [.186, -.084], [.150, -.124]];      // height, forward

/* ================= shape ================= */
// aCoat: stripes, white, pink, length of the hair | aKind: x what it is (0 cat, 1 eye, 2 whisker, 3 shade on the seat), y z place in it, w along the tail 0..1
const bytes = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
function shape(j) {
  const q = new Uint16Array(bytes(j.p).buffer), nn = new Int8Array(bytes(j.nn).buffer), cc = bytes(j.c), tt = bytes(j.t), a = new Uint16Array(bytes(j.a).buffer), b = new Uint16Array(bytes(j.b).buffer), P = [], N = [], C = [], K = [];
  for (let i = 0; i < j.n; i++) { for (let k = 0; k < 3; k++) { P.push(q[i * 3 + k] * j.q + j.o[k]); N.push(nn[i * 3 + k] / 127); } for (let k = 0; k < 4; k++) C.push(cc[i * 4 + k] / 255); K.push(0, 0, 0, tt[i] / 255); }
  const point = (p, n, k) => { P.push(...p); N.push(...n); C.push(0, 0, 0, 0); K.push(...k); return P.length / 3 - 1; }, eyes = [], hairs = [], shade = [];
  for (const s of [-1, 1]) {      // the front of a ball: it looks forward and a little to the side
    const o = [s * .0207, .3035, .1128], R = .0109, A = new THREE.Vector3(s * .26, .05, 1).normalize(), U = new THREE.Vector3(s, 0, -.26 * 1).addScaledVector(A, 0).normalize(), W = new THREE.Vector3().crossVectors(A, U).normalize(); if (W.y < 0) W.negate(); U.crossVectors(W, A).normalize(); if (U.x * s < 0) U.negate();
    const rings = [0, .5, .98, 1.4], n = 12, at = (th, f) => { const x = sin(th) * cos(f), y = sin(th) * sin(f), d = [0, 1, 2].map(k => A.getComponent(k) * cos(th) + U.getComponent(k) * x + W.getComponent(k) * y); return point(d.map((v, k) => o[k] + v * R), d, [1, x * s, y, 0]); };
    const mid = at(0, 0); let last = null; for (const th of rings.slice(1)) { const r = Array.from({ length: n }, (_, i) => at(th, i / n * PI * 2)); for (let i = 0; i < n; i++) { const u = (i + 1) % n, T = last ? [[last[i], r[i], r[u]], [last[i], r[u], last[u]]] : [[mid, r[i], r[u]]]; for (const [x, y, z] of T) eyes.push(...(s > 0 ? [x, y, z] : [x, z, y])); } last = r; }
    // whiskers: thin ribbons, made as wide as half a pixel in the shader. The direction stands where others have the normal
    for (let i = 0; i < 5; i++) { const L = .058 - abs(i - 1.6) * .006, up = (.30 - i * .17), y0 = .2875 - i * .0021, n0 = 4; let prev = null;
      for (let k = 0; k <= n0; k++) { const u = k / n0, p = [s * (.0135 + L * u * (1 - .06 * u)), y0 + L * (up * u - .34 * u * u), .1265 - i * .0012 - L * (.10 * u + .34 * u * u)], d = [s, up - .68 * u, -.10 - .68 * u], v = [-1, 1].map(e => point(p, d, [2, e, u, 0])); if (prev) hairs.push(prev[0], v[0], v[1], prev[0], v[1], prev[1]); prev = v; } }
  }
  { const v = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([x, z]) => point([x * .23, .004, z * .25 - .01], [0, 1, 0], [3, x, z, 0])); shade.push(v[0], v[2], v[1], v[0], v[3], v[2]); }
  // order in the index: shade, far body, face | shade, near body, face. So each distance is one piece
  const face = [...eyes, ...hairs], ix = [...shade, ...b, ...face, ...shade, ...a, ...face], half = shade.length + b.length + face.length, g = new THREE.BufferGeometry(), at = (n, l, k, T = Float32Array) => { const x = new THREE.BufferAttribute(T === Float32Array ? new T(l) : T.from(l, v => v * (T === Int8Array ? 127 : 255)), k, T !== Float32Array); g.setAttribute(n, x); return x; };
  at('position', P, 3); at('normal', N, 3); at('aCoat', C, 4, Uint8Array); at('aKind', K, 4); g.setIndex(new THREE.BufferAttribute(new Uint16Array(ix), 1)); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, .19, -.01), .34);
  const f = new THREE.InstancedBufferGeometry(); for (const n in g.attributes) f.setAttribute(n, g.attributes[n]); f.setIndex(new THREE.BufferAttribute(b, 1)); f.boundingSphere = g.boundingSphere; f.instanceCount = 6;
  return { body: g, fur: f, FAR: [0, half], NEAR: [half, ix.length - half], CAST: [shade.length, b.length] };
}

/* ================= shader ================= */
const TAIL = `
float catTail( vec3 p, float t ) { return t * step( .5 * step( .02, p.z ) + .4 * step( p.x, .056 ) * step( .05, p.z ), t ) * ( 1. - smoothstep( .036, .044, p.y ) * smoothstep( -.02, .02, p.z ) ); }      // the leg beside it is not the tail
`;
const POSE = TAIL + `
attribute vec4 aCoat, aKind;
varying vec4 vCoat, vKind;
varying vec3 vRest, vRn;
uniform vec4 uHead;      // yaw, pitch, roll | ears: 0 up .. 1 flat
uniform vec4 uBody;      // breath | tip of the tail | twitch of the left and the right ear
uniform vec4 uFur;       // how the hair stands: 1 dry .. .4 wet | number of shells | rain it has taken up | metres to the camera
void catPose( inout vec3 p, inout vec3 n ) {
  if ( aKind.x > 2.5 ) return;
  float tail = catTail( position, aKind.w ), own = 1. - step( .004, tail ), h = own * smoothstep( .222, .272, p.y + ( p.z - .05 ) * .22 );
  if ( tail > .62 ) {
    float t = clamp( ( tail - .62 ) / .38, 0., 1. ), a = uBody.y * t, c = cos( a ), s = sin( a ); vec2 q = p.xz - vec2( .110, .035 );
    p.xz = vec2( .110, .035 ) + vec2( q.x * c + q.y * s, q.y * c - q.x * s ); n.xz = vec2( n.x * c + n.z * s, n.z * c - n.x * s ); p.y += t * t * max( uBody.y, 0. ) * .030;
  }
  p.xz += n.xz * uBody.x * .0024 * smoothstep( .03, .10, p.y ) * ( 1. - h ) * own;
  if ( h <= 0. ) return;
  float ear = own * smoothstep( .322, .350, p.y ) * smoothstep( .012, .028, abs( p.x ) );
  if ( ear > 0. && aKind.x < .5 ) {
    float a = ear * ( uHead.w * 1.10 + ( p.x > 0. ? uBody.z : uBody.w ) ), c = cos( a ), s = sin( a ); vec2 q = p.yz - vec2( .322, .055 );
    p.yz = vec2( .322, .055 ) + vec2( q.x * c + q.y * s, q.y * c - q.x * s ); p.x += sign( p.x ) * q.x * s * .55; n.yz = vec2( n.y * c + n.z * s, n.z * c - n.y * s );
  }
  vec3 o = vec3( 0., .247, .056 ), a = vec3( uHead.z, uHead.y, uHead.x ) * h, c = cos( a ), s = sin( a ); p -= o;
  p.xy = vec2( p.x * c.x - p.y * s.x, p.y * c.x + p.x * s.x ); n.xy = vec2( n.x * c.x - n.y * s.x, n.y * c.x + n.x * s.x );
  p.yz = vec2( p.y * c.y + p.z * s.y, p.z * c.y - p.y * s.y ); n.yz = vec2( n.y * c.y + n.z * s.y, n.z * c.y - n.y * s.y );
  p.xz = vec2( p.x * c.z + p.z * s.z, p.z * c.z - p.x * s.z ); n.xz = vec2( n.x * c.z + n.z * s.z, n.z * c.z - n.x * s.z ); p += o;
}
`;
const FACE = TAIL + `
varying vec4 vCoat, vKind;
varying vec3 vRest, vRn;
uniform vec4 uHead, uFur, uEye;      // uEye: where the pupils look (x, y) | how far the lids are closed | how wide the pupils are
uniform vec3 uBase, uDark, uWhite, uNose, uIris;
uniform vec2 uGlow;                  // light that comes back from the eyes at night | pattern
float catBlob( vec3 p, vec3 o, vec3 r, float n ) { vec3 q = ( p - o ) / r; return smoothstep( 1.12, .90, length( q ) + ( n - .5 ) * .55 ); }
// colour of the coat at a place of the resting cat. grain: single hairs
vec3 catCoat( vec3 p, vec4 k, float tail, vec4 grain ) {
  float wob = ( grain.r - .5 ) * 1.6 + ( grain.b - .5 ) * .9, side = smoothstep( .020, .045, abs( p.x ) ), head = smoothstep( .245, .275, p.y ), dark, white = k.y;
  vec3 c = uBase;
  if ( uGlow.y < 1.5 ) {
    float along = p.y * .826 + p.z * .565, body = sin( along * 178. + wob * 1.5 + abs( p.x ) * 14. ), brow = sin( p.x * 330. + wob ) * smoothstep( .305, .322, p.y ) * smoothstep( .055, .085, p.z ), cheek = sin( ( p.y - abs( p.x ) * .55 ) * 420. + wob ) * side * smoothstep( .09, .05, p.z );
    float band = tail > .004 ? sin( tail * 46. + wob ) : mix( body, max( brow, cheek ), head );
    dark = smoothstep( -.10, .62, band ) * mix( .85, .62, head ); dark = max( dark, k.x * .55 );
    dark = max( dark, smoothstep( .022, .008, abs( p.x ) ) * step( p.z, -.01 ) * ( 1. - head ) * .9 );      // the line along the back
    if ( uGlow.y > .5 ) dark = dark * .34 + smoothstep( .10, -.10, p.z ) * .22 + ( grain.a - .5 ) * .18;      // grey as fog: only a hint of stripes, darker on the back
    else c *= .90 + .24 * smoothstep( -.05, .10, p.z );
  } else {
    float n = grain.r * .6 + grain.b * .4;
    dark = catBlob( p, vec3( .034, .322, .074 ), vec3( .030, .044, .052 ), n );      // the patch over one eye gave him his name
    dark = max( dark, catBlob( p, vec3( -.040, .352, .050 ), vec3( .024, .030, .030 ), n ) ); dark = max( dark, catBlob( p, vec3( .010, .170, -.110 ), vec3( .078, .100, .070 ), n ) );
    dark = max( dark, catBlob( p, vec3( -.085, .065, -.030 ), vec3( .042, .048, .056 ), n ) ); if ( tail > .004 ) dark = max( dark, smoothstep( .97, .93, tail + ( n - .5 ) * .06 ) ); white = 0.;
  }
  c = mix( c, uDark, clamp( dark, 0., 1. ) ); c = mix( c, uWhite, smoothstep( .30, .70, white + ( grain.b - .5 ) * .35 ) );
  c *= mix( .84, .93, dot( c, vec3( .4 ) ) ) + .26 * grain.a * ( 1. - .5 * dot( c, vec3( .33 ) ) );                 // single hairs, softer in white fur
  return mix( c, mix( uNose, vec3( .36, .25, .21 ), .55 * smoothstep( .318, .330, p.y ) ) * mix( .9 + .2 * grain.b, .50 + .45 * grain.a, smoothstep( .318, .330, p.y ) ), smoothstep( .35, .75, k.z ) );
}
vec4 catGrain( vec3 p, vec3 n ) { vec3 w = abs( n ); vec2 uv = w.x > max( w.y, w.z ) ? p.zy : w.z > w.y ? p.xy : p.xz; return texture2D( uNoise, uv * vec2( 3.5, 1.3 ) + .13 ); }
vec3 catEye( vec2 e, float left, vec3 coat, out float open, out float pupil ) {
  float x = e.x * left, corner = pow( max( 1. - x * x / .93, 0. ), .55 ), lean = x * .15;      // x: outwards. The outer corner sits higher
  float top = mix( .66, -.20, uEye.z ) * corner + lean, low = mix( -.70, -.30, uEye.z ) * corner + lean;
  open = smoothstep( -.05, .05, top - e.y ) * smoothstep( -.05, .05, e.y - low );
  vec2 q = e - uEye.xy; float r = length( q ), a = atan( q.y, q.x ), wide = uEye.w;
  float ray = .5 + .5 * sin( a * 31. + sin( a * 9. ) * 2. );
  vec3 c = mix( uIris * vec3( 1.25, 1.15, .75 ), uIris * vec3( .62, .80, .62 ), smoothstep( .25, .80, r ) ) * ( .82 + .30 * ray * smoothstep( .2, .6, r ) );
  c = mix( c, c * .22, smoothstep( .80, .95, r ) );
  pupil = 1. - smoothstep( .86, 1.10, length( q / vec2( mix( .13, .60, wide ), mix( .72, .68, wide ) ) ) );      // a slit in the light, round in the dark
  c = mix( c, vec3( .004, .004, .003 ), pupil );
  c *= 1. - .55 * smoothstep( .34, .0, top - e.y );                                                                // the upper lid shades the eye
  c += vec3( 1.3, 1.3, 1.25 ) * smoothstep( .15, .07, length( e - vec2( .24, .30 ) ) ) * open;                       // spot of light that makes it alive
  float edge = min( abs( e.y - top ), abs( e.y - low ) );
  return mix( mix( vec3( .020, .013, .010 ), coat * .72, smoothstep( .05, .24, edge ) ), c, open );
}
`;
// the light of the goat (creatures.js): it creeps around the edge, the low sun behind the animal draws a bright line, ears let it through
const LIGHT_F = `#include <lights_physical_pars_fragment>
void RE_Direct_Cat( const in IncidentLight L, const in vec3 P, const in vec3 N, const in vec3 V, const in vec3 Nc, const in PhysicalMaterial M, inout ReflectedLight R ) {
  RE_Direct_Physical( L, P, N, V, Nc, M, R ); if ( vKind.x > .5 ) return;
  float nl = dot( N, L.direction ), edge = 1. - saturate( dot( N, V ) ), back = saturate( - dot( V, L.direction ) );
  R.directDiffuse += L.color * M.diffuseColor * RECIPROCAL_PI * max( ( nl + .4 ) / 1.4 - saturate( nl ), 0. ) * .75;
  R.directSpecular += L.color * ( M.diffuseColor * .65 + .10 ) * edge * edge * edge * ( .05 + .34 * back * back ) * smoothstep( -.55, .25, nl );
  R.directDiffuse += L.color * vec3( .62, .17, .085 ) * RECIPROCAL_PI * saturate( - nl ) * 1.15 * smoothstep( .325, .345, vRest.y ) * smoothstep( .012, .028, abs( vRest.x ) );
}
#undef RE_Direct
#define RE_Direct RE_Direct_Cat
`;
function coat(u, fur) {
  const m = new THREE.MeshStandardMaterial({ roughness: .95, metalness: 0, envMapIntensity: .75, transparent: true, depthWrite: !fur, shadowSide: THREE.DoubleSide });      // both sides cast shadow: it begins right at the paws
  m.defines = { ...m.defines, ENV_SOAK: 'uFur.z', ENV_NOOCC: '', ...(fur ? { CAT_FUR: '' } : {}) };
  const edits = [
    ['vertexShader', '#include <common>', '#include <common>' + POSE],
    ['vertexShader', '#include <beginnormal_vertex>', `vec3 objectNormal = normal, catP = position; vCoat = aCoat; vKind = aKind; vRest = position; vRn = normal;
      float hair = 0.;
      #ifdef CAT_FUR
        hair = ( float( gl_InstanceID ) + 1. ) / uFur.y; float len = aCoat.w * .0135 * uFur.x; vec3 comb = position.y > .25 ? vec3( 0., -.15, -.75 ) : vec3( 0., -.70, -.25 );
        comb += vec3( E_WINDX, 0., E_WINDZ ) * sin( E_WINDT * 4. + position.y * 31. + position.x * 23. ) * ( .25 * E_WIND + .3 * E_GUST );
        catP += normal * len * hair * .82 + ( comb * ( 1.9 - .9 * uFur.x ) - normal * .25 ) * len * hair * hair * .85;
      #endif
      catPose( catP, objectNormal ); vKind.z = aKind.x > .5 ? aKind.z : hair;`],
    ['vertexShader', '#include <begin_vertex>', 'vec3 transformed = catP;'],
    ['vertexShader', '#include <project_vertex>', `#include <project_vertex>
      if ( aKind.x > 2.5 ) { mvPosition.xyz *= 1. - .014 / max( length( mvPosition.xyz ), .3 ); gl_Position = projectionMatrix * mvPosition; }      // the shade on the seat: a little nearer, so that uneven boards do not cut it
      if ( aKind.x > 1.5 && aKind.x < 2.5 ) {      // a whisker is never thinner than a pixel, it only gets fainter
        vec3 dir_ = normalize( ( modelViewMatrix * vec4( objectNormal, 0. ) ).xyz + vec3( 1e-5 ) ), out_ = cross( dir_, normalize( mvPosition.xyz ) );
        mvPosition.xyz += out_ / max( length( out_ ), 1e-4 ) * aKind.y * max( .00030, - mvPosition.z * .00062 / projectionMatrix[ 1 ][ 1 ] ) * ( 1. - .5 * aKind.z ); gl_Position = projectionMatrix * mvPosition;
      }`],
    ['fragmentShader', '#include <common>', '#include <common>' + FACE], ['fragmentShader', '#include <lights_physical_pars_fragment>', LIGHT_F],
    ['fragmentShader', '#include <color_fragment>', `
      vec4 grain = catGrain( vRest, vRn ); vec3 coat = catCoat( vRest, vCoat, catTail( vRest, vKind.w ), grain ); float seen = 0., pupil = 0.;
      #ifdef CAT_FUR
        float h = vKind.z, thick = grain.a * .72 + grain.b * .38; diffuseColor.a = smoothstep( h - .10, h + .16, thick * 1.02 + .04 ) * smoothstep( .02, .10, vCoat.w );
        if ( diffuseColor.a < .03 ) discard; diffuseColor.rgb = coat * mix( .62, 1.16, h );
      #else
        diffuseColor.rgb = coat * mix( 1., .60, vCoat.w * smoothstep( 9., 6., uFur.w ) );
        if ( vKind.x > 2.5 ) { vec2 q = vKind.yz * vec2( .23, .25 ) + vec2( 0., .01 ); float d = length( ( q - vec2( .004, -.005 ) ) / vec2( .105, .150 ) ); diffuseColor = vec4( 0., 0., 0., .66 * smoothstep( 1.55, .55, d ) ); if ( diffuseColor.a < .01 ) discard; }
        else if ( vKind.x > 1.5 ) { diffuseColor = vec4( .82, .80, .76, .85 * ( 1. - .75 * vKind.z ) * smoothstep( 4.2, 1.4, uFur.w ) ); if ( diffuseColor.a < .02 ) discard; }
        else if ( vKind.x > .5 ) diffuseColor.rgb = catEye( vKind.yz, vRest.x > 0. ? 1. : -1., catCoat( vRest, vec4( 0. ), 0., vec4( .5 ) ), seen, pupil );
      #endif
      float lum = dot( diffuseColor.rgb, vec3( .30, .60, .10 ) ); if ( vKind.x < .5 && vCoat.z < .4 && uGlow.y < .5 ) diffuseColor.rgb = mix( diffuseColor.rgb, lum * vec3( 1.42, 1., .56 ), .30 );      // ginger stays ginger in the violet evening light`],
    ['fragmentShader', '#include <roughnessmap_fragment>', 'float roughnessFactor = mix( roughness, .10, seen ); if ( vKind.x > 1.5 ) roughnessFactor = .6;'],
    ['fragmentShader', '#include <opaque_fragment>', `
      if ( vKind.x > 2.5 ) outgoingLight = vec3( 0. );
      else if ( vKind.x > .5 && vKind.x < 1.5 ) { float face_ = saturate( dot( normal, normalize( vViewPosition ) ) ); outgoingLight += ( uIris * .5 + vec3( .16, .42, .20 ) ) * uGlow.x * seen * ( .25 + pupil ) * face_ * face_ * face_; }
      #include <opaque_fragment>`]
  ];
  m.onBeforeCompile = s => { Object.assign(s.uniforms, u); for (const [part, from, to] of edits) { if (!s[part].includes(from)) console.warn('cats: not found in the shader', from.slice(0, 50)); s[part] = s[part].replace(from, to); } };
  m.customProgramCacheKey = () => fur ? 'cat-fur' : 'cat-skin'; return m;
}

/* ================= one cat ================= */
let shapes = null;
export const loadCats = (url = 'assets/gx_cats_cat.json') => fetch(url).then(r => r.ok ? r.json() : Promise.reject(r.status)).then(j => { shapes = shape(j); }).catch(e => console.warn('asset', url, e));
// seats: [{ x, y, z, yaw, dry }]: the first is the usual one, the second is taken when it rains and nobody looks. lamp(): how bright lamps are 0..1
export function makeCat(kind, seats, { camera, lamp = () => 0, seed = 0 }) {
  if (!shapes) return null;
  const c = COATS[kind], col = k => ({ value: new THREE.Color(c[k]) }), V4 = (...a) => ({ value: new THREE.Vector4(...a) }), v = new THREE.Vector3(), root = Object.assign(new THREE.Group(), { name: 'cat_' + kind });
  const u = { uHead: V4(), uBody: V4(), uFur: V4(1, 6, 0, 9), uEye: V4(0, 0, 0, .2), uGlow: { value: new THREE.Vector2(0, c.kind) }, uBase: col('base'), uDark: col('dark'), uWhite: col('white'), uNose: col('nose'), uIris: col('iris') };
  const skin = new THREE.Mesh(shapes.body, coat(u, false)), fur = new THREE.Mesh(shapes.fur, coat(u, true)), box = new THREE.Mesh(new THREE.BoxGeometry(.34, .5, .42), new THREE.MeshBasicMaterial({ visible: false })); box.position.y = .22;
  let far = 9; const range = r => shapes.body.setDrawRange(r[0], r[1]);
  skin.onBeforeRender = () => range(far < 14 ? shapes.NEAR : shapes.FAR); skin.onBeforeShadow = () => range(shapes.CAST); skin.receiveShadow = fur.receiveShadow = true; for (const m of [skin, fur]) { m.raycast = () => {}; m.scale.setScalar(SIZE); root.add(m); } root.add(box);
  const st = { at: 0, yaw: 0, pitch: 0, roll: 0, wy: 0, wp: 0, next: rnd(1, 4), blink: rnd(1, 5), shut: 0, purr: 0, flat: 0, wide: .2, wet: 0, shake: 0, wait: rnd(4, 9), tail: 0, press: 0, hold: 0, gx: 0, gy: 0 };
  const sit = i => { const s = seats[i]; st.at = i; root.position.set(s.x, s.y, s.z); root.rotation.y = s.yaw; root.updateMatrixWorld(true); }; sit(0);
  const unseen = s => { v.set(s.x, s.y + .2, s.z); if (v.distanceTo(camera.position) > 45) return true; v.project(camera); return v.z > 1 || abs(v.x) > 1.25 || abs(v.y) > 1.25; };
  // direction to a place in the world, seen from the head
  const towards = (x, y, z) => { root.worldToLocal(v.set(x, y, z)); v.y -= .30; return [atan2(v.x, v.z), atan2(v.y, max(.15, hypot(v.x, v.z)))]; };
  function update(dt, tt) {
    const p = root.position; far = camera.position.distanceTo(p); const wetNow = ENV.rain * (seats[st.at].dry ? 0 : 1); st.wet = near(st.wet, seats[st.at].dry ? 0 : ENV.wet, seats[st.at].dry ? .3 : 1.5, dt); st.purr = max(0, st.purr - dt);
    // when it rains it is suddenly somewhere dry: cats do that, but never while you look
    if (seats[1] && !st.purr && !st.hold) { const want = ENV.rain > .25 || (st.at && ENV.wet > .5) ? 1 : 0; if (want !== st.at && unseen(seats[0]) && unseen(seats[1])) sit(want); }
    root.visible = far < 60; if (!root.visible) return; dt = min(dt, .1); const t = tt + seed * 7.3, close = far < 8; fur.visible = close && GFX.level > 0; skin.castShadow = close;
    // whom it watches: the person or the dog, else whatever it finds
    const G = ENV.cat, other = G && hypot(G[0] - p.x, G[2] - p.z) < 6 && hash(floor(t / 5.7), seed + 3) < .6;      // the black cat who comes along with you is worth a second look
    const Y = ENV.you, D = other ? G : ENV.dog, dy = hypot(Y[0] - p.x, Y[2] - p.z), dd = hypot(D[0] - p.x, D[2] - p.z), dog = dd < 6.5 && hash(floor(t / 3.3), seed) < (dd < 2.2 ? .62 : .40), who = st.purr > 0 ? 0 : dog ? 2 : dy < 6.5 ? 1 : 0;
    if (who) { const [y, q] = who === 2 ? towards(D[0], D[1] + (other ? .3 : .5), D[2]) : towards(Y[0], Y[1] + (st.hold ? .95 : 1.55), Y[2]); if (abs(y) < 1.8) { st.wy = clamp(y, -1.15, 1.15); st.wp = clamp(q, -.25, .62); st.next = tt + 1.4; st.gx = clamp(y - st.wy, -.3, .3); } }
    if (tt > st.next) { st.next = tt + rnd(2, 7); st.wy = rnd(-.75, .75); st.wp = rnd(-.16, .14); st.gx = 0; }
    const happy = sst(0, .7, st.purr), wantYaw = st.wy * (1 - happy) + happy * .10 * sin(t * .9), wantPitch = (st.wp - .22 * st.flat) * (1 - happy) + happy * (.20 + .16 * st.press);
    st.yaw = near(st.yaw, wantYaw, 5, dt); st.pitch = near(st.pitch, wantPitch, 4, dt); st.roll = near(st.roll, happy * .20 * sin(t * 1.15) + (who === 1 ? .05 * sin(t * .5) : 0), 4, dt);
    // rain: ears flat, eyes half shut, now and then it shakes its head
    st.flat = near(st.flat, wetNow > .12 ? .9 : ENV.rain > .3 ? .22 : happy * .35, 3, dt); if (st.shake > 0) st.shake -= dt; else if (wetNow > .12 && (st.wait -= dt) < 0) { st.wait = rnd(5, 10); st.shake = .75; }
    const shake = st.shake > 0 && !CALM ? sin(st.shake * 52) * sst(0, .2, st.shake) * sst(.75, .55, st.shake) : 0;
    // slow blinking: in cat that means "you may stay"
    if (tt > st.blink + 1.2) st.blink = tt + (dy < 3 ? rnd(1.6, 4.5) : rnd(2.6, 8)); const b = clamp((tt - st.blink) / 1.1, 0, 1), blink = b > 0 && b < 1 ? sst(0, .35, b) * sst(1, .65, b) : 0;
    st.shut = near(st.shut, max(happy * .96, wetNow > .12 ? .52 : 0), 5, dt); st.wide = near(st.wide, clamp(.10 + .30 * (1 - ENV.sunVis) + .75 * ENV.night, 0, 1), 1.2, dt);
    // the tip of the tail thinks aloud
    const mood = hash(floor(t / 4.1), 5 + seed), flick = (mood > .45 ? sin(t * 2.3) * (.35 + .4 * mood) : 0) + (dd < 2 && who === 2 ? sin(t * 6) * .35 : 0); st.tail = near(st.tail, happy ? .15 : flick, 6, dt);
    const twitch = (k, s) => { const n = floor(t / k), x = (t - n * k - hash(n, s) * (k - .25)) / .22; return x > 0 && x < 1 ? sin(x * PI) * .5 : 0; }, breath = sin(t * (st.purr ? 2.6 : 1.9)) + (st.purr && !CALM ? sin((tt % 1) * 150.8) * .35 : 0);
    u.uHead.value.set(st.yaw + shake * .30, st.pitch, st.roll + shake * .42, st.flat); u.uBody.value.set(breath, CALM ? 0 : st.tail, twitch(5.3, 11 + seed) + abs(shake) * .5, twitch(6.1, 17 + seed) + abs(shake) * .5);
    u.uFur.value.set(1 - .55 * st.wet, shapes.fur.instanceCount, .8 * st.wet, far); u.uEye.value.set(clamp(st.gx + .12 * sin(t * .7), -.25, .25) * .5, clamp(-st.pitch * .1, -.1, .1), max(st.shut, blink), st.wide);
    v.set(sin(root.rotation.y + st.yaw), 0, cos(root.rotation.y + st.yaw)); const moon = ENV.moon * max(0, v.x * ENV.moonDir[0] + v.z * ENV.moonDir[2] + .5); u.uGlow.value.x = ENV.night * min(1, lamp() * .8 + moon * .7) * .9;
  }
  every(update);
  return { kind, root, skin, fur, state: st, seats, u, box, sit,
    // k 0..1: from the forehead to the back, as a place in the world (up: that much above the fur)
    ridge(k, out, up = 0) { const q = clamp(k, 0, 1) * (RIDGE.length - 1), i = min(RIDGE.length - 2, floor(q)), f = q - i, a = RIDGE[i], b = RIDGE[i + 1]; st.press = 1 - clamp(k, 0, 1); return root.localToWorld(out.set(0, (a[0] + (b[0] - a[0]) * f) * SIZE + up, (a[1] + (b[1] - a[1]) * f) * SIZE)); },
    stroke(sec = 6.5) { st.purr = sec; }, calm() { st.purr = min(st.purr, .6); st.hold = 0; st.press = 0; }, get far() { return far; } };
}

/* ================= the three of them: where they sit, and what happens when somebody strokes them ================= */
// each has a seat with a small solid around it. Whoever has a second seat goes there when it rains
const PLACES = [
  ['ginger', [{ x: 102.35, z: 3.75, up: .245, yaw: PI - .2, box: .28 }, { x: 100.6, z: 5.36, up: .122, yaw: PI + .1, dry: true, bare: true }]],      // on an old crate in front of the catch of the day | in the open door of the hut
  ['grey', [{ x: -25.67, z: 44.40, up: .42, yaw: PI - .12, dry: true }]],                                                                    // on the bench of the farm house, under the porch
  ['pied', [{ x: 79.86, z: 10.62, yaw: PI + .5, dry: true }]]                                                                                // on the boards of the beach bar, where the guests come in
];
// a fish crate turned upside down. The sand one sees lies a little lower than the ground one walks on
function seatCrate(world, s) {
  const b = new Batch(1500), g = new THREE.Group(), h = s.box; sow(97); b.at(0, h, 0, 0, PI); crate(b, 0, 0, 0, 0, .46, h, .36, { rows: 2 }); b.back(); shade([b], { cell: .08, low: .3 }); piece(b, skinned(), g, { near: 14, far: 40 });
  g.position.set(s.x, s.y - h + .002, s.z); g.rotation.y = s.yaw + .25; world.add(g); solid({ x: s.x, z: s.z, hw: .23, hd: .18, turn: s.yaw + .25, y: s.y }); return g;
}
export function buildCats({ world, camera, spot, groundY, lamp, S, t, duo, AUDIO, buzz, toast, xp, save }) {
  if (!shapes) return []; const level = () => { shapes.fur.instanceCount = pickQ(3, 6, 9); }; GFX.on(level);
  const cats = PLACES.map(([kind, seats], i) => {
    for (const s of seats) { s.y = groundY(s.x, s.z) + (s.up || 0) - .002; if (s.box) seatCrate(world, s); else if (!s.bare) solid({ x: s.x, z: s.z, r: .16, y: s.y + .3 }); }
    const c = makeCat(kind, seats, { camera, lamp, seed: i * 3 + 1 }); world.add(c.root); spot({ id: 'cat' + i, label: 'cat' + i, obj: c.root, pos: c.root.position, r: 1.5, direct: () => stroke(i) }); return c;
  });
  function stroke(i) {
    const c = cats[i]; let hush = null;
    duo().stroke(c, {
      start() {      // he kneels: from here on it counts
        c.state.hold = 1; const all = S(), seen = all.cats = all.cats || {}, n = seen[i] = (+seen[i] || 0) + 1, L = t('S.cats'); duo().whisper(n === 2 ? t('S.catDog') : L[(n - 1 + i) % L.length]);
        if (n === 1 && cats.every((_, k) => seen[k])) { xp(30); setTimeout(() => toast(t('U.catsT'), t('U.catsB')), 1600); } save();
      },
      touch() { c.stroke(); hush = AUDIO.purr(6.2); buzz([10, 50, 10, 50, 10]); },
      end() { c.calm(); if (hush) hush(); }
    });
  }
  return cats;
}
