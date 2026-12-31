// Bagheera, the black cat who goes with the player and the dog. The model comes from sources/models/bagheera, every movement is worked out here: a pose is a list of numbers, two poses blend,
// and the legs are bent so that each paw reaches its own place on the ground (inverse kinematics). A paw that stands keeps its place in the world until it is lifted, so it cannot slide.
// Three draw calls: skin with eyes, soft things (short fur in thin shells, whiskers, shade under the paws), shadow. From 8 m on no fur and a third of the triangles, from 60 m on nothing.
import * as THREE from '../lib/three.js';
import { ENV, GFX, pickQ } from './core.js';

const CALM = matchMedia('(prefers-reduced-motion: reduce)').matches;
const { sin, cos, abs, exp, pow, floor, min, max, PI, atan2, hypot, acos, sqrt } = Math, TAU = PI * 2, RAD = PI / 180;
const clamp = (x, a, b) => max(a, min(b, x)), mix = (a, b, k) => a + (b - a) * k, sst = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const near = (now, want, speed, dt) => now + (want - now) * (1 - exp(-speed * dt)), frac = x => x - floor(x), wrap = a => atan2(sin(a), cos(a)), bump = x => x > 0 && x < 1 ? sin(x * PI) : 0;
const hash = (i, s) => frac(sin(i * 127.1 + s * 311.7) * 43758.5453);
const V3 = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), Q4 = () => new THREE.Quaternion();
const SIZE = 1.04;      // of the model
const HAIR = .0062;     // the longest hair, metres in the model

/* ================= shape ================= */
// aCoat: how open the place is to the light, bare skin, inside of an ear, length of the hair | aDir: direction of the hair
// aKind: x what it is (0 cat, 1 eye, 2 whisker, 3 shade on the ground, 4 tongue), y z place in it
const bytes = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
function shape(j) {
  const q = new Uint16Array(bytes(j.p).buffer), nn = new Int8Array(bytes(j.nn).buffer), dd = new Int8Array(bytes(j.d).buffer), cc = bytes(j.c), jj = bytes(j.j), ww = bytes(j.w), near = new Uint16Array(bytes(j.a).buffer), far = new Uint16Array(bytes(j.b).buffer);
  const P = [], N = [], D = [], C = [], K = [], J = [], W = [], bone = n => j.bones.findIndex(b => b[0] === n), HEAD = bone('head'), JAW = bone('jaw');
  for (let i = 0; i < j.n; i++) { for (let k = 0; k < 3; k++) { P.push(q[i * 3 + k] * j.q + j.o[k]); N.push(nn[i * 3 + k] / 127); D.push(dd[i * 3 + k] / 127); } for (let k = 0; k < 4; k++) { C.push(cc[i * 4 + k] / 255); J.push(jj[i * 4 + k]); W.push(ww[i * 4 + k] / 255); } K.push(0, 0, 0); }
  const point = (p, n, k, b, d = [0, 0, 0]) => { P.push(...p); N.push(...n); D.push(...d); C.push(1, 0, 0, 0); K.push(...k); J.push(b, 0, 0, 0); W.push(1, 0, 0, 0); return P.length / 3 - 1; };
  const [hx, hy, hz, HS, , fy, fz] = j.head, F = V3(0, fy, fz), UP = V3(0, fz, -fy), inHead = (x, y, z) => [hx + x * HS, hy + (UP.y * y + F.y * z) * HS, hz + (UP.z * y + F.z * z) * HS], eyes = [], hairs = [], ground = [], tongue = [];
  for (const s of [-1, 1]) {      // the front of a ball: it looks forward and a little to the side
    const o = [j.eye[0] * s, j.eye[1], j.eye[2]], R = j.eye[3] * .955, A = V3(j.eye[4] * s, j.eye[5], j.eye[6]).normalize(), U = V3(s, 0, 0).addScaledVector(A, -A.x * s).normalize(), Y = V3().crossVectors(A, U).normalize(); if (Y.y < 0) Y.negate();
    const rings = [0, .62, 1.18, 1.66], n = 12, at = (th, f) => { const x = sin(th) * cos(f), y = sin(th) * sin(f), d = [0, 1, 2].map(k => A.getComponent(k) * cos(th) + U.getComponent(k) * x + Y.getComponent(k) * y); const c = V3(s * .62, .30, -.72), v = V3(...d); c.addScaledVector(v, -c.dot(v)).normalize(); return point(d.map((v, k) => o[k] + v * R * (th > 1.5 ? 1.13 : 1)), d, [1, x * s, y], HEAD, c.toArray()); };
    const mid = at(0, 0); let last = null;
    for (const th of rings.slice(1)) { const r = Array.from({ length: n }, (_, i) => at(th, i / n * TAU)); for (let i = 0; i < n; i++) { const u = (i + 1) % n, T = last ? [[last[i], r[i], r[u]], [last[i], r[u], last[u]]] : [[mid, r[i], r[u]]]; for (const [x, y, z] of T) eyes.push(...(s > 0 ? [x, y, z] : [x, z, y])); } last = r; }      // the last ring is a dark hem that closes the gap to the lids
    // whiskers: thin ribbons, made as wide as half a pixel in the shader. The direction stands where others have the normal
    const hair = (p0, d, L, sag) => { const n0 = 3; let prev = null; for (let k = 0; k <= n0; k++) { const u = k / n0, p = inHead(p0[0] + d[0] * L * u, p0[1] + L * (d[1] * u - sag * u * u), p0[2] + L * (d[2] * u - .30 * u * u)), e = [d[0], d[1] - 2 * sag * u, d[2] - .6 * u], v = [-1, 1].map(w => point(p, e, [2, w, u], HEAD)); if (prev) hairs.push(prev[0], v[0], v[1], prev[0], v[1], prev[1]); prev = v; } };
    for (let i = 0; i < 6; i++) hair([s * (.0125 + .0012 * (i % 3)), -.0085 - .0021 * i, .0475 - .0022 * (i % 3)], [s, .26 - i * .13, -.05 - .04 * (i % 3)], .056 - abs(i - 2.2) * .0055, .22);
    for (let i = 0; i < 2; i++) hair([s * (.0150 + .004 * i), .0165, .0290 - .003 * i], [s * .75, .85 - .2 * i, .15], .026, .10);
  }
  { // tongue: a small flat drop inside the mouth, it only comes out when it is needed
    const at = [], n = 6, m = 4; for (let i = 0; i <= m; i++) for (let k = 0; k < n; k++) { const t = i / m, a = k / n * TAU, r = sqrt(max(0, 1 - (t * 2 - 1) ** 2)) * (.0046 + .0006 * t) + .0002; at.push(point(inHead(cos(a) * r, -.0166 + sin(a) * r * .24, .030 + .018 * t), [cos(a) * .4, sin(a), .1], [4, t, 0], JAW)); }
    for (let i = 0; i < m; i++) for (let k = 0; k < n; k++) { const a = at[i * n + k], b = at[i * n + (k + 1) % n], c = at[(i + 1) * n + k], d = at[(i + 1) * n + (k + 1) % n]; tongue.push(a, b, c, b, d, c); } }
  { const nx = 4, nz = 5, at = []; for (let i = 0; i <= nz; i++) for (let k = 0; k <= nx; k++) at.push(point([(k / nx - .5) * .52, 0, (i / nz - .5) * .86], [0, 1, 0], [3, 0, 0], 0)); for (let i = 0; i < nz; i++) for (let k = 0; k < nx; k++) { const a = at[i * (nx + 1) + k], b = a + 1, c = a + nx + 1; ground.push(a, c, b, b, c, c + 1); } }
  const attr = (g, n, l, k, T = Float32Array) => g.setAttribute(n, new THREE.BufferAttribute(T === Float32Array ? new T(l) : T.from(l, v => Math.round(v * (T === Int8Array ? 127 : 255))), k, T !== Float32Array));
  const face = [...eyes, ...tongue], soft = [...ground, ...hairs], body = new THREE.BufferGeometry(); attr(body, 'position', P, 3); attr(body, 'normal', N, 3); attr(body, 'aDir', D, 3, Int8Array); attr(body, 'aCoat', C, 4, Uint8Array); attr(body, 'aKind', K, 3); attr(body, 'skinWeight', W, 4);
  body.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(J, 4)); body.setIndex(new THREE.BufferAttribute(Uint16Array.from([...far, ...face, ...near]), 1));
  const fur = new THREE.InstancedBufferGeometry(); for (const n in body.attributes) fur.setAttribute(n, body.attributes[n]); fur.setIndex(new THREE.BufferAttribute(Uint16Array.from([...soft, ...far]), 1)); fur.instanceCount = 1;
  return { j, body, fur, FAR: [0, far.length + face.length], NEAR: [far.length, face.length + near.length], CAST: [0, far.length], SOFT: [0, soft.length], FUR: [0, soft.length + far.length] };
}

/* ================= shader ================= */
const VARY = `
varying vec4 vCoat;
varying vec3 vKind, vRest, vRn, vDir;
uniform vec4 uFur;       // how the hair stands: 1 dry .. .4 wet | number of shells | rain or water it has taken up | metres to the camera
uniform vec4 uPaw[ 4 ];  // the paws on the ground, for the shade: x, z, how near the ground 0..1, size
uniform vec4 uLow;       // middle of the hips and of the chest: x, z, x, z
uniform vec4 uSoil;      // height of the ground in the middle, its slope to the side and forwards | how much shade the body gives
uniform float uTongue, uBreath;
`;
const POSE_V = VARY + `
attribute vec4 aCoat;
attribute vec3 aKind, aDir;
uniform vec4 uEye;
`;
const FACE = VARY + `
uniform vec4 uEye;       // where the pupils look (x, y) | how far the lids are closed | how wide the pupils are
uniform vec3 uIris;      // amber
uniform float uGlow;     // light that comes back from the eyes at night
uniform vec4 uBall;      // where the left eye is, its size
uniform vec4 uHead;      // middle of the head (y, z), its size, how much it looks down: for the fine lines of the face
uniform float uNight;    // 0 day .. 1 night: the coat takes a little more of the sky then, as the eye does
float gHair, gFine = .5, gOpen = 1., gNose = 0., gLine = 0.;      // 1 fur .. 0 bare | fine streaks of the hair | how much light gets there | leather of the nose
vec3 gDir;
// nose, mouth and the split of the lip are finer than the triangles: they are drawn. Returns how dark the lines are
float catFace( vec3 at, inout vec3 coat ) {
  vec2 q = ( at.yz - uHead.xy ) / uHead.z, f = vec2( uHead.w, sqrt( 1. - uHead.w * uHead.w ) ); float x = abs( at.x ) / uHead.z, y = dot( q, vec2( f.y, - f.x ) ), z = dot( q, f ), px = fwidth( at.x ) + fwidth( at.y ) + 1e-5;
  if ( z < .018 || y > .012 || x > .024 ) return 0.;
  float wide = mix( .0016, .0058, smoothstep( -.0070, .0012, y ) ), front = smoothstep( .044, .049, z );
  gNose = smoothstep( .0005, -.0005, x - wide ) * smoothstep( -.0076, -.0064, y ) * smoothstep( .0042, .0012, y ) * front;
  vec2 hole = vec2( x - .0031, y + .0030 ) / vec2( .0014, .0010 ); hole.y -= hole.x * .5;
  float nostril = smoothstep( 1.35, .5, length( hole ) ) * front, s = z + x * .55 - .029, mouth = y + .0183 - 8.2 * s * s;
  float split = smoothstep( .00045 + px, .0001, x ) * smoothstep( -.0158, -.0150, y ) * smoothstep( -.0062, -.0070, y ) * front, lips = smoothstep( .00055 + px, .0001, abs( mouth ) ) * smoothstep( .0200, .0165, x );
  coat *= 1. + .9 * exp( - dot( vec3( x - .0074, y + .0108, ( z - .0465 ) * .6 ), vec3( x - .0074, y + .0108, ( z - .0465 ) * .6 ) ) * 26000. );      // the pads the whiskers grow from
  return max( max( split * .85, lips * .95 ), max( nostril, .45 * smoothstep( .0042, .0008, abs( mouth + .0008 ) ) * smoothstep( .021, .012, x ) ) );
}
vec4 catGrain( vec3 p, vec3 n, vec3 d ) {
  vec3 w = abs( n ); vec2 uv = w.x > max( w.y, w.z ) ? p.zy : w.z > w.y ? p.xy : p.xz; float down = w.y > max( w.x, w.z ) ? 0. : abs( d.y );      // hair is long along its direction and thin across
  return mix( texture2D( uNoise, uv * vec2( 1.7, 6.5 ) + .13 ), texture2D( uNoise, uv * vec2( 6.5, 1.7 ) + .41 ), smoothstep( .45, .75, down ) );
}
vec3 catEye( vec2 e, float left, vec3 coat, out float open, out float pupil ) {
  float x = e.x * left, corner = pow( max( 1. - x * x / .80, 0. ), .52 ), lean = x * .22, shut = smoothstep( 0., .92, uEye.z );      // x: outwards. The outer corner sits higher
  float top = mix( .47, -.27, shut ) * corner + lean, low = mix( -.56, -.28, shut ) * corner + lean;                                 // the upper lid comes down in an arc, the lower one a little way up
  open = smoothstep( -.045, .045, top - e.y ) * smoothstep( -.045, .045, e.y - low ) * smoothstep( .01, .14, top - low );
  vec2 q = e - uEye.xy; float r = length( q ), a = atan( q.y, q.x ), wide = uEye.w;
  float ray = .5 + .5 * sin( a * 37. + sin( a * 11. ) * 2. ), fleck = texture2D( uNoise, q * .35 + .5 ).g;
  vec3 c = mix( uIris * vec3( 1.10, 1.28, 1.6 ), uIris * vec3( 1.02, .74, .45 ), smoothstep( .22, .80, r ) ) * ( .74 + .34 * ray * smoothstep( .15, .5, r ) + .22 * fleck );
  c = mix( c, c * vec3( .20, .12, .08 ), smoothstep( .74, .90, r ) );
  pupil = 1. - smoothstep( .86, 1.12, length( q / vec2( mix( .085, .62, wide ), mix( .60, .68, wide ) ) ) );      // a slit in the light, round in the dark
  c = mix( c, vec3( .003 ), pupil );
  c *= 1. - .60 * smoothstep( .36, .0, top - e.y );                                                                // the upper lid shades the eye
  c += vec3( 1.5, 1.5, 1.45 ) * smoothstep( .135, .065, length( e - vec2( .22, .29 ) ) ) * open;                   // spot of light that makes it alive
  float edge = min( abs( e.y - top ), abs( e.y - low ) );
  gLine = ( 1. - open ) * smoothstep( .15, .04, edge ) * mix( 1., smoothstep( .92, .70, abs( x ) ), shut );
  return mix( mix( vec3( .0004 ), coat, smoothstep( .04, .17, edge ) ), c, open );
}
`;
// black fur is dark where one looks into it, and it shines across the direction of the hair: a narrow pale band and a wide brown one, like on a black horse. The low sun behind the animal draws a bright line around it
const LIGHT_F = `#include <lights_physical_pars_fragment>
void RE_Direct_Bag( const in IncidentLight L, const in vec3 P, const in vec3 N, const in vec3 V, const in vec3 Nc, const in PhysicalMaterial M, inout ReflectedLight R ) {
  if ( gHair < .02 ) { RE_Direct_Physical( L, P, N, V, Nc, M, R ); return; }
  float nl = dot( N, L.direction ), edge = 1. - saturate( dot( N, V ) ), back = saturate( - dot( V, L.direction ) ), lit = saturate( nl * .82 + .18 );
  R.directDiffuse += L.color * M.diffuseColor * RECIPROCAL_PI * saturate( ( nl + .35 ) / 1.35 );
  vec3 H = normalize( L.direction + V ); float a = dot( normalize( gDir + N * .10 ), H ), b = dot( normalize( gDir - N * .16 ), H ), nh = saturate( dot( N, H ) ), wet = uFur.z;
  R.directSpecular += L.color * lit * gHair * gOpen * ( vec3( .0230, .0180, .0142 ) * ( .06 + 2.1 * gFine * gFine ) * ( 1. + 1.6 * wet ) * pow( max( 1. - a * a, 0. ), 20. ) * ( .10 + .90 * pow( nh, 9. ) ) + vec3( .0058, .0043, .0034 ) * ( .30 + .70 * pow( max( 1. - b * b, 0. ), 5. ) * ( .3 + .7 * nh * nh * nh ) ) );      // the narrow band lies along spine, shoulder blade and thigh, broken up by the hair
  R.directSpecular += L.color * gHair * vec3( .040, .031, .024 ) * edge * edge * edge * ( .10 + 1.5 * back * back ) * smoothstep( -.6, .3, nl ) * vCoat.x * vCoat.x * smoothstep( -.8, .1, dot( N, viewMatrix[1].xyz ) );
  R.directDiffuse += L.color * vec3( .046, .017, .010 ) * RECIPROCAL_PI * saturate( - nl ) * vCoat.z;                 // the sun shines through the ears
}
#undef RE_Direct
#define RE_Direct RE_Direct_Bag
`;
const LIGHT_END = `#include <lights_fragment_end>
  { float edge_ = 1. - saturate( dot( normal, geometryViewDir ) ), open_ = gOpen * gOpen;                       // the sky lies on the coat as a soft sheen, strongest at the outline
    vec3 sky_ = irradiance * RECIPROCAL_PI;
    #if defined( USE_ENVMAP ) && defined( STANDARD )
      sky_ += iblIrradiance * RECIPROCAL_PI;
    #endif
    reflectedLight.indirectSpecular *= mix( ( 1. - .95 * edge_ ) * open_, .35 * open_, gHair ); reflectedLight.directSpecular *= mix( 1. - .9 * edge_, 1., gHair ); reflectedLight.indirectDiffuse *= .35 + .65 * open_;
    float up_ = saturate( .4 + .6 * inverseTransformDirection( normal, viewMatrix ).y );                             // back and shoulders catch more sky than the belly: that shows the form in the shade
    reflectedLight.indirectSpecular += sky_ * open_ * gHair * ( 1. + .9 * uNight ) * ( .034 + .078 * up_ * up_ * ( .4 + 1.2 * gFine ) + .360 * edge_ * edge_ * edge_ + .05 * uFur.z * edge_ ); }`;
function coat(u, soft) {
  const m = new THREE.MeshStandardMaterial({ roughness: .62, metalness: 0, envMapIntensity: .8, transparent: soft, depthWrite: !soft, side: soft ? THREE.FrontSide : THREE.DoubleSide, shadowSide: THREE.BackSide });      // two-sided: through the fine gap between eye and lid one looks at the dark inside of the head, not at the sky behind it. Only the far side casts shadow, or the coat gets spots of its own shadow
  m.defines = { ...m.defines, ENV_SOAK: '0.', ENV_NOOCC: '', ...(soft ? { BAG_SOFT: '' } : {}) };
  const edits = [
    ['vertexShader', '#include <common>', '#include <common>' + POSE_V],
    ['vertexShader', '#include <beginnormal_vertex>', `vec3 objectNormal = normal, catP = position, catD = aDir; vCoat = aCoat; vKind = aKind; vRest = position; vRn = normal; vDir = aDir;
      if ( aKind.x > .5 && aKind.x < 1.5 ) objectNormal = normalize( mix( normal, vec3( sign( position.x ) * .52, .16, .84 ), .78 * smoothstep( .2, .9, uEye.z ) ) );      // a closed lid lies flat in the face, it does not shine like a ball
      #ifdef BAG_SOFT
        float hair = ( float( gl_InstanceID ) + 1. ) / uFur.y, len = aCoat.w * ${HAIR.toFixed(4)};
        if ( aKind.x < .5 ) {
          vec3 comb = aDir + vec3( E_WINDX, 0., E_WINDZ ) * sin( mod( E_WINDT * 4., 6.2831853 ) + position.y * 31. + position.z * 23. ) * ( .12 * E_WIND + .2 * E_GUST );
          catP += normal * len * hair * .78 * ( .35 + .65 * uFur.x ) + comb * len * hair * hair * 1.5; vKind.z = hair;
        } else if ( gl_InstanceID > 0 ) catP = vec3( 0. );
      #endif
      if ( aKind.x < .5 ) catP += normal * uBreath * .0011 * smoothstep( .10, .17, position.y ) * smoothstep( -.12, -.04, position.z ) * smoothstep( .13, .06, position.z );
      if ( aKind.x > 3.5 ) { catP.yz += vec2( - .008 * aKind.y * aKind.y, .015 ) * uTongue; }`],
    ['vertexShader', '#include <skinnormal_vertex>', '#include <skinnormal_vertex>\n vDir = normalize( normalMatrix * ( skinMatrix * vec4( catD, 0. ) ).xyz + vec3( 1e-5 ) );'],
    ['vertexShader', '#include <begin_vertex>', 'vec3 transformed = catP;'],
    ['vertexShader', '#include <skinning_vertex>', `#include <skinning_vertex>
      if ( aKind.x > 2.5 && aKind.x < 3.5 ) { transformed.xz += ( uLow.xy + uLow.zw ) * .5; transformed.y = uSoil.x + dot( uSoil.yz, transformed.xz ) + .004; vRest = transformed; }`],
    ['vertexShader', '#include <project_vertex>', `#include <project_vertex>
      if ( aKind.x > 2.5 && aKind.x < 3.5 ) { mvPosition.xyz *= 1. - .035 / max( length( mvPosition.xyz ), .3 ); gl_Position = projectionMatrix * mvPosition; }      // the shade: a little nearer, so that uneven ground does not cut it
      if ( aKind.x > 1.5 && aKind.x < 2.5 ) {      // a whisker is never thinner than a pixel, it only gets fainter
        vec3 dir_ = normalize( ( modelViewMatrix * vec4( objectNormal, 0. ) ).xyz + vec3( 1e-5 ) ), out_ = cross( dir_, normalize( mvPosition.xyz ) );
        mvPosition.xyz += out_ / max( length( out_ ), 1e-4 ) * aKind.y * max( .00026, - mvPosition.z * .00060 / projectionMatrix[ 1 ][ 1 ] ) * ( 1. - .6 * aKind.z ); gl_Position = projectionMatrix * mvPosition;
      }`],
    ['fragmentShader', '#include <common>', '#include <common>' + FACE], ['fragmentShader', '#include <lights_physical_pars_fragment>', LIGHT_F], ['fragmentShader', '#include <lights_fragment_end>', LIGHT_END],
    ['fragmentShader', '#include <color_fragment>', `
      vec4 grain = catGrain( vRest, vRn, normalize( vDir + 1e-5 ) ); float seen = 0., pupil = 0., strand = catGrain( vRest * 5. + .37, vRn, normalize( vDir + 1e-5 ) ).b * .7 + grain.b * .15 + grain.a * .15; float lid_ = vKind.x < .5 && uEye.z > .3 ? smoothstep( .3, .9, uEye.z ) * smoothstep( 1.75, 1.3, distance( vec3( abs( vRest.x ), vRest.yz ), uBall.xyz ) / uBall.w ) : 0., bare_ = vCoat.y * ( 1. - lid_ ); gHair = 1. - bare_; gFine = strand; gOpen = mix( vCoat.x, .95, lid_ );
      if ( vKind.x < .5 ) gOpen *= .80 + .20 * smoothstep( -.29, -.19, vRest.z );      // the tail is thin and turns to the sky all round: without this it looks grey beside the body
      gDir = normalize( vDir + normalize( vNormal ) * ( strand - .5 ) * .55 );
      vec3 black = mix( vec3( .0098, .0082, .0075 ), vec3( .0186, .0134, .0104 ), strand * .8 ) * ( .55 + .45 * vCoat.x );      // warm black: in the sun one sees that it is a very dark brown
      vec3 coat = mix( black, vec3( .021, .013, .011 ), bare_ * .8 ); coat = mix( coat, vec3( .034, .022, .019 ) * ( .45 + .55 * grain.b ), vCoat.z * .8 );
      #ifdef BAG_SOFT
        if ( vKind.x < .5 ) {
          float h = vKind.z; diffuseColor.a = smoothstep( h - .12, h + .14, ( grain.a * .65 + grain.b * .45 ) * 1.02 + .02 ) * smoothstep( .02, .12, vCoat.w ) * smoothstep( 8., 6.2, uFur.w ) * .92;
          if ( diffuseColor.a < .03 ) discard; diffuseColor.rgb = coat * mix( .8, 1.25, h );
        } else if ( vKind.x < 2.5 ) { diffuseColor = vec4( .62, .60, .57, .62 * ( 1. - .7 * vKind.z ) * smoothstep( 4.2, 1.2, uFur.w ) ); gHair = 0.; if ( diffuseColor.a < .02 ) discard; }
        else {
          float s = 1., d; vec2 p = vRest.xz; for ( int i = 0; i < 4; i ++ ) { vec2 q = p - uPaw[ i ].xy; s *= 1. - .80 * uPaw[ i ].z * exp( - dot( q, q ) / ( uPaw[ i ].w * uPaw[ i ].w ) ); }
          vec2 a_ = uLow.zw - uLow.xy; float t_ = clamp( dot( p - uLow.xy, a_ ) / max( dot( a_, a_ ), 1e-4 ), 0., 1. ); vec2 q = p - uLow.xy - a_ * t_; s *= 1. - uSoil.w * exp( - dot( q, q ) * 190. );
          vec2 e_ = abs( p - ( uLow.xy + uLow.zw ) * .5 ) / vec2( .26, .43 ); diffuseColor = vec4( 0., 0., 0., ( 1. - s ) * .8 * smoothstep( 1., .8, max( e_.x, e_.y ) ) ); gHair = 0.; if ( diffuseColor.a < .01 ) discard;
        }
      #else
        if ( vKind.x < .5 && uFur.w < 5. ) gLine = catFace( vRest, coat ); diffuseColor.rgb = mix( coat, vec3( .021, .018, .018 ), gNose ); gHair *= 1. - gNose;
        if ( vKind.x > 3.5 ) { if ( uTongue < .04 ) discard; diffuseColor.rgb = vec3( .55, .17, .16 ) * ( .7 + .3 * grain.a ); gHair = 0.; }
        else if ( vKind.x > .5 ) { diffuseColor.rgb = catEye( vKind.yz, vRest.x > 0. ? 1. : -1., black * mix( 1.5 - .9 * smoothstep( .50, .95, length( vKind.yz ) ), 1.04, uEye.z ), seen, pupil ); gHair = 1. - seen; gOpen = mix( mix( .62, .90, uEye.z ), 1., seen ); }
      #endif`],
    ['fragmentShader', '#include <roughnessmap_fragment>', `float roughnessFactor = mix( mix( roughness, mix( .42, .82, gNose ), bare_ * step( vKind.x, .5 ) ), .10, seen ); if ( vKind.x > 1.5 ) roughnessFactor = .5; roughnessFactor *= 1. - .35 * uFur.z * ( 1. - seen );`],
    ['fragmentShader', '#include <opaque_fragment>', `
      #ifdef BAG_SOFT
        if ( vKind.x > 2.5 ) outgoingLight = vec3( 0. );
      #else
        outgoingLight *= 1. - .85 * gLine; if ( ! gl_FrontFacing ) outgoingLight *= .12;      // the inside: folds of a bent leg, the gap round the eyes
        if ( vKind.x > .5 && vKind.x < 1.5 ) { float face_ = saturate( dot( normal, normalize( vViewPosition ) ) ); outgoingLight += ( uIris * vec3( .5, .55, .6 ) + vec3( .16, .34, .13 ) ) * uGlow * seen * ( 1. - .93 * pupil ) * mix( 1.15, .10, smoothstep( .30, .86, length( vKind.yz - uEye.xy ) ) ) * face_ * face_ * face_; }      // brightest around the slit, soft towards the lids
      #endif
      #include <opaque_fragment>`]
  ];
  m.onBeforeCompile = s => { Object.assign(s.uniforms, u); for (const [part, from, to] of edits) { if (!s[part].includes(from)) console.warn('bagheera: not found in the shader', from.slice(0, 50)); s[part] = s[part].replace(from, to); } };
  m.customProgramCacheKey = () => soft ? 'bagheera-soft' : 'bagheera-skin'; return m;
}

/* ================= poses ================= */
// Heights in metres of the model, angles in degrees. hipY, chestY: height of both ends of the back | hipZ: hips forward | arch: back up like a bridge, below 0 hollow | chest: breast lifts (-) by itself
// neck, head: down is +, 0 as in the model | nl: how long the neck is, a cat that sits draws it in | roll: hips on their side | te tc tq: how high the tail points at its root, change per piece, bend | ta tb: the same sideways
// fz hz: front and hind paws forward, fx hx: how wide they stand | heel: hind foot flat on the ground | lay: forearms on the ground | ear: 0 up .. 1 flat | shut: eyes
const STAND = { hipY: .234, hipZ: 0, chestY: .233, arch: 5, chest: 0, neck: -1, head: 3, roll: 0, te: -16, tc: -22, tq: 4.2, ta: 0, tb: 0, fz: 0, hz: .008, fx: .92, hx: .9, heel: 0, lay: 0, ear: 0, shut: 0, out: 0, nl: 1 };
const POSES = {
  stand: STAND,
  walk: { ...STAND, hipY: .228, chestY: .224, arch: 3, neck: 9, head: 2, te: -8, tc: -19, tq: 3.7, fx: .55, hx: .5, hz: 0 },
  trot: { ...STAND, hipY: .224, chestY: .222, arch: 3, neck: 6, head: 2, te: -8, tc: -6, tq: 1.3, fx: .6, hx: .55, hz: 0, ear: .1 },
  run: { ...STAND, hipY: .206, chestY: .196, arch: 4, neck: 17, head: 2, te: 4, tc: -3, tq: .4, fx: .7, hx: .85, fz: .016, hz: 0, ear: .45 },
  sit: { ...STAND, nl: .70, hipY: .076, hipZ: .030, chestY: .206, arch: 54, chest: 2, neck: -9, head: -4, te: -14, tc: 2, tq: 0, ta: 62, tb: 24, fz: -.040, hz: .112, fx: .72, hx: 1.25, heel: 1 },
  lie: { ...STAND, nl: .82, hipY: .090, hipZ: .020, chestY: .092, arch: 14, neck: -20, head: 8, te: -62, tc: 12, tq: 0, ta: 40, tb: 27, fz: .132, hz: .078, fx: .80, hx: 1.55, heel: 1, lay: 1, shut: .25, out: .1 },
  lounge: { ...STAND, nl: .85, hipY: .066, hipZ: .010, chestY: .088, arch: 10, neck: -12, head: 10, roll: 58, te: -50, tc: 12, tq: 0, ta: 14, tb: -13, fz: .138, hz: .050, fx: .95, hx: 1, heel: .7, lay: 1, shut: .5, out: .1 },
  low: { ...STAND, hipY: .156, chestY: .138, arch: 8, neck: 22, head: -10, te: -16, tc: 3, tq: 0, fz: .014, hz: .030, fx: 1, hx: 1.05, ear: .12 },
  pet: { ...STAND, nl: .88, hipY: .250, chestY: .221, arch: 44, neck: -20, head: -4, te: 74, tc: 5, tq: -1.4, fz: -.012, hz: .016, fx: .8, hx: .75, shut: .95, ear: .12 },
  look: { ...STAND, nl: .86, hipY: .234, chestY: .243, arch: 0, neck: -26, head: 9, te: -14, tc: -20, tq: 4, fz: -.006, fx: .8 },
  drink: { ...STAND, hipY: .186, chestY: .158, arch: 12, neck: 90, head: 46, te: -18, tc: 3, tq: 0, fz: .012, hz: .034, fx: 1.05, hx: 1.05, ear: .2, shut: .3 },
  bow: { ...STAND, hipY: .240, chestY: .112, arch: -20, neck: -40, head: -12, te: 58, tc: 9, tq: -.8, fz: .150, hz: .004, fx: 1, hx: 1, lay: .72, ear: .5, shut: .7 },
  long: { ...STAND, hipY: .222, hipZ: .034, chestY: .240, arch: -14, neck: -24, head: -8, te: -4, tc: 5, tq: 0, fz: .010, hz: -.075, fx: .9, hx: .8, ear: .3, shut: .5 },
  air: { ...STAND, hipY: .220, chestY: .220, arch: 0, neck: 4, head: 2, te: -4, tc: 4, tq: 0, ear: .3 },
  climb: { ...STAND, hipY: .120, chestY: .112, arch: 8, neck: -34, head: -10, te: -44, tc: 24, tq: -3.4, fx: 1.35, hx: 1.3, ear: .3 }
};
const KEYS = Object.keys(STAND);

/* ================= bones ================= */
let kit = null;
const X = V3(1, 0, 0), Y = V3(0, 1, 0), M1 = new THREE.Matrix4(), va = V3(), vb = V3(), vc = V3(), vd = V3(), qa = Q4(), q0 = Q4(), qb = Q4(), E1 = new THREE.Euler();
const turn = (q, x, y = 0, z = 0) => q.setFromEuler(E1.set(x, y, z, 'YXZ'));
function skeleton(j) {
  const at = {}, rest = j.bones.map(b => V3(b[2], b[3], b[4])), up = j.bones.map(b => b[1]), off = rest.map((p, i) => up[i] < 0 ? p.clone() : p.clone().sub(rest[up[i]])); j.bones.forEach((b, i) => { at[b[0]] = i; });
  // a limb: its length and the turn that brings it from the pose of the model to "along z, hinge along x"
  const limb = (a, b) => { const d = rest[b].clone().sub(rest[a]), L = d.length(); d.divideScalar(L); const n = V3(1, 0, 0).addScaledVector(d, -d.x).normalize(), y = V3().crossVectors(d, n); return { L, back: Q4().setFromRotationMatrix(M1.makeBasis(n, y, d)).invert() }; };
  const side = k => { const g = n => at[n + k], S = g('scap'), H = g('hum'), F = g('fore'), W = g('wrist'), P = g('paw'), T = g('thigh'), N = g('shin'), O = g('hock'), B = g('toe'); return { S, H, F, W, P, T, N, O, B, ear: g('ear'), hum: limb(H, F), fore: limb(F, W), hand: rest[W].clone().sub(rest[P]), thigh: limb(T, N), shin: limb(N, O), foot: limb(O, B) }; };
  const tail = [1, 2, 3, 4, 5, 6, 7].map(i => at['tail' + i]), tip = V3(...j.tip), piece = tail.map((b, i) => { const d = (i < 6 ? rest[tail[i + 1]] : tip).clone().sub(rest[b]), L = d.length(); return { L, el: atan2(d.y, -d.z), back: turn(Q4(), atan2(d.y, -d.z)).invert() }; });
  // half bones: they turn half as far as the bone below the joint and keep the skin round where a leg bends far
  const half = []; for (const k of ['L', 'R']) for (const [h, a, b] of [['groin', 'hips', 'thigh'], ['knee', 'thigh', 'shin'], ['heel', 'shin', 'hock'], ['pit', 'scap', 'hum'], ['elbow', 'hum', 'fore'], ['cuff', 'fore', 'wrist']]) half.push([at[h + k], at[a + (a === 'hips' ? '' : k)], at[b + k]]);
  return { at, rest, up, off, half, L: side('L'), R: side('R'), tail, piece, inverse: rest.map(p => new THREE.Matrix4().makeTranslation(-p.x, -p.y, -p.z)) };
}
// bone from a to b in the direction d with the hinge n
const aim = (out, limb, d, n) => out.setFromRotationMatrix(M1.makeBasis(n, vd.crossVectors(d, n), d)).multiply(limb.back);
// a joint between s and e, at L1 from s and L2 from e. bend 1: backwards (elbow), -1: forwards (knee). e moves closer if it is out of reach; returns how far it was
function joint(out, s, e, L1, L2, n, bend) {
  va.subVectors(e, s); const want = max(va.length(), 1e-5), D = clamp(want, abs(L1 - L2) + .002, (L1 + L2) * .9985); va.divideScalar(want); if (D !== want) e.copy(s).addScaledVector(va, D);
  const a = (L1 * L1 + D * D - L2 * L2) / (2 * D), h = sqrt(max(0, L1 * L1 - a * a)); vb.crossVectors(n, va).normalize(); out.copy(s).addScaledVector(va, a).addScaledVector(vb, h * bend); return want;
}
// the hinge: the side axis of the body, made square to the leg; spread turns the leg around itself
function hinge(out, side, d, spread) { out.copy(side).addScaledVector(d, -side.dot(d)); if (out.lengthSq() < 1e-6) out.copy(X); out.normalize(); if (spread) { vb.crossVectors(d, out); out.multiplyScalar(cos(spread)).addScaledVector(vb, sin(spread)).normalize(); } return out; }

/* ================= one cat ================= */
export const loadBagheera = (url = 'assets/gx_bagheera.json') => fetch(url).then(r => r.ok ? r.json() : Promise.reject(r.status)).then(j => { kit = Object.assign(shape(j), { bones: skeleton(j) }); }).catch(e => { console.warn('asset', url, e); });

// camera, lamp(): how bright lamps are 0..1, ground(x, z): height of what one stands on; without it the ground is flat at the height of the root
export function makeBagheera({ camera, lamp = () => 0, ground = null }) {
  if (!kit) return null;
  const B = kit.bones, { at, rest, off } = B, V4 = (...a) => ({ value: new THREE.Vector4(...a) }), root = Object.assign(new THREE.Group(), { name: 'bagheera' }), fig = new THREE.Group(); fig.scale.setScalar(SIZE); root.add(fig);
  const u = { uFur: V4(1, 3, 0, 9), uPaw: { value: [0, 1, 2, 3].map(() => new THREE.Vector4(0, 0, 0, .03)) }, uLow: V4(0, -.11, 0, .1), uSoil: V4(), uTongue: { value: 0 }, uBreath: { value: 0 }, uEye: V4(0, 0, 0, .2), uIris: { value: new THREE.Color('#c8841c') }, uBall: V4(...kit.j.eye.slice(0, 4)), uGlow: { value: 0 }, uNight: { value: 0 }, uHead: V4(kit.j.head[1], kit.j.head[2], kit.j.head[3], kit.j.head[5]) };
  const bones = B.rest.map((_, i) => Object.assign(new THREE.Bone(), { name: 'bag_' + kit.j.bones[i][0] })), sk = new THREE.Skeleton(bones, B.inverse); bones.forEach((b, i) => { b.position.copy(off[i]); (B.up[i] < 0 ? fig : bones[B.up[i]]).add(b); });
  const mesh = (g, m) => { const o = new THREE.SkinnedMesh(g, m); o.bind(sk, new THREE.Matrix4()); o.boundingSphere = new THREE.Sphere(V3(0, .2, 0), .75); o.receiveShadow = true; fig.add(o); return o; }, skin = mesh(kit.body, coat(u, false)), soft = mesh(kit.fur, coat(u, true)); soft.raycast = () => {}; soft.renderOrder = 2;
  const range = (g, r) => g.setDrawRange(r[0], r[1]); let far = 9; skin.onBeforeRender = () => range(kit.body, far < 9 ? kit.NEAR : kit.FAR); skin.onBeforeShadow = () => range(kit.body, kit.CAST);
  soft.onBeforeRender = () => { const f = GFX.level > 0 && far < 8; kit.fur.instanceCount = f ? pickQ(1, 1, 6) : 1; range(kit.fur, f ? kit.FUR : kit.SOFT); };
  // a tap finds the cat by three balls, that costs nothing and is easier to hit
  const hitS = new THREE.Sphere(), hitV = V3(); skin.raycast = (r, list) => { for (const [b, R] of [[at.head, .10], [at.chest, .12], [at.hips, .12]]) { hitS.center.copy(P[b]).multiplyScalar(SIZE); root.localToWorld(hitS.center); hitS.radius = R; if (r.ray.intersectSphere(hitS, hitV)) { list.push({ distance: r.ray.origin.distanceTo(hitV), point: hitV.clone(), object: skin }); return; } } };

  /* ---------- state ---------- */
  const P = rest.map(p => p.clone()), Q = rest.map(() => Q4());      // place and turn of every bone in the figure
  const now = { ...STAND }, speed = {}, want = { ...STAND }; for (const k of KEYS) speed[k] = 0;
  const W = {}, D = {}, ACTS = ['sit', 'lie', 'groom', 'stretch', 'pounce', 'pet', 'jump', 'climb', 'look', 'drink']; for (const a of ACTS) W[a] = 0;
  const feet = [0, 1, 2, 3].map(i => ({ i, s: i % 2 ? -1 : 1, hind: i > 1, now: V3(), plan: V3(), from: V3(), to: V3(), was: V3(1e9, 0, 0), k: 1, T: .2, h: .02, p: 0, free: 0, spot: V3(), roll: 0, toe: 0, over: 0, print: V3(1e9, 0, 0) }));      // left front, right front, left hind, right hind
  const tail = B.tail.map((_, i) => ({ e: STAND.te + STAND.tc * i + STAND.tq * i * i, a: 0, ve: 0, va: 0 }));
  const st = { act: 'free', t: 0, clock: 0, phi: 0, first: true, walk: 0, trot: 0, run: 0, go: 0, v: 0, w: 0, yaw: 0, pitch: 0, tilt: 0, gx: 0, gy: 0, wy: 0, wp: 0, next: 1, blink: 2, shut: 0, wide: .2, hg: 0, fg: 0, dropF: 0, dropH: 0, land: 9, air: 0, py: 0, pz: 0, tilt2: 0, neckY: .231, mood: 1, moodAt: 0, shake: 0, wet: 0, vy: 0, fp: 0, fw: 0, ended: 0, old: 9, off: 0, low: 0 };
  const lastP = V3(), vel = V3(), inv = new THREE.Matrix4(), home = V3(), toLocal = v => { v.applyMatrix4(inv); return v.divideScalar(SIZE); }, toWorld = v => v.multiplyScalar(SIZE).applyMatrix4(root.matrix); let lastYaw = 0;
  const v1 = V3(), v2 = V3(), v3 = V3(), v4 = V3(), pA = V3(), pB = V3(), n1 = V3(), ax = V3(), q1 = Q4(), q2 = Q4(), base = Q4(), foreHead = V3();
  // height of the ground under a paw. What lies far below or above belongs to something else: the cat stands at the edge of a wall
  const floorAt = (x, z) => { const y0 = root.position.y; if (!cat.ground) return y0; const y = cat.ground(x, z); return y > y0 - .30 && y < y0 + .30 ? y : y0; };
  const homeOf = (f, out) => { out.set(f.s * (f.hind ? .034 * now.hx : .0285 * now.fx), 0, f.hind ? rest[B.L.B].z + now.hz : rest[B.L.P].z + now.fz); if (now.roll > 1 && f.hind) { const k = min(1, now.roll / 58); out.x = mix(out.x, f.s > 0 ? .085 : .070, k); out.z += k * (f.s > 0 ? .0 : .055); } return toWorld(out); };
  const place = (f, out) => { homeOf(f, out); out.y = floorAt(out.x, out.z); return out; };
  // out of the air: the front paws first, then the hind paws, each on the shortest way
  const down = f => { f.plan.copy(f.now); f.from.copy(f.now); f.free = 0; f.k = 0; f.T = f.hind ? .11 : .05; f.h = 0; f.was.set(1e9, 0, 0); };
  function plant() { st.off = 1; st.phi = .62; st.hg = st.fg = 0; for (const f of feet) { homeOf(f, v1); const y = (floorAt(v1.x, v1.z) - root.position.y) / 2 / SIZE; if (f.hind) st.hg += y; else st.fg += y; } for (const f of feet) { f.p = 0; place(f, f.plan); f.now.copy(f.plan); f.k = 1; f.was.set(1e9, 0, 0); f.print.set(1e9, 0, 0); } }

  /* ---------- the gait: which paw is in the air, and where it comes down ---------- */
  // share of a step in which each paw comes down: left front, right front, left hind, right hind
  const BEAT = { walk: [.25, .75, 0, .5], trot: [.5, 1, 0, .5], run: [.52, .64, 0, .10] };
  const rate = v => v < 1.2 ? .80 + 1.30 * v + .6 * max(0, v - .8) : v < 3.2 ? mix(2.60, 3.5, (v - 1.2) / 2) : 3.5 + (v - 3.2) * .17;      // steps per second
  const share = v => v < 1.2 ? mix(.68, .57, v / 1.2) : min(.50, .285 * rate(v) / v);      // how long a paw stands: no longer than the leg can follow the ground
  function step(dt, still) {
    const v = st.v, go = st.go, f = rate(v) * (1 + .9 * st.off) * (1 + 1.1 * min(.6, abs(st.fg - st.hg) / .23)), duty = share(v), stand = duty / f, sum = max(.001, st.walk + st.trot + st.run); st.phi = (st.phi + f * dt * (go > .02 ? 1 : 0)) % 1;
    if (go < .06) { st.off = 1; st.phi = duty; for (const x of feet) x.p = 0; } else st.off = near(st.off, 0, 5, dt);      // the first steps are short and quick
    let lifted = 0; for (const x of feet) if (x.k < 1) lifted++;
    let worst = null, most = 0;
    for (const x of feet) {
      const beat = (BEAT.walk[x.i] * st.walk + BEAT.trot[x.i] * st.trot + BEAT.run[x.i] * st.run) / sum, p = frac(st.phi - beat + 1), was = x.p; x.p = p;
      if (x.k >= 1) {      // it stands
        let late = false; if (go > .05 && st.run < .5) { homeOf(x, home); late = (home.x - x.plan.x) * sin(root.rotation.y) + (home.z - x.plan.z) * cos(root.rotation.y) > stand * v * .5 + .055 && feet[x.i ^ 1].k >= 1 && lifted < 3; }      // setting off: a leg that is left behind does not wait for its turn
        if (x.over > -.003 && go > .05 && (p > duty * .6 && p < duty || st.off > .15) && (st.run > .5 || feet[x.i ^ 1].k >= 1)) late = true;      // the leg is at its end
        if (x.over > .012 && go > .05) late = true;      // and never dragged along: when it speeds up or turns, the paw comes up at once
        if (late || go > .3 && p >= duty && p < duty + (1 - duty) * .6) { x.k = 0; x.from.copy(x.plan); x.T = late && st.run < .5 ? .13 : max(.07, (1 - p) / f); lifted++; x.h = (x.hind ? .020 : .026) * st.walk + (x.hind ? .040 : .046) * st.trot + (x.hind ? .055 : .062) * st.run; if (!x.hind) x.print.copy(x.plan); }
        else if (go <= .3) { place(x, home); const d = hypot(home.x - x.plan.x, home.z - x.plan.z), lim = still && abs(st.w) < .3 ? .030 : abs(st.w) > .3 ? .022 : .012; if (d > lim && d > most) { most = d; worst = x; } if (d < .15) x.plan.y = near(x.plan.y, floorAt(x.plan.x, x.plan.z), 14, dt); }
      }
      if (x.k < 1) {      // it swings to where it is needed when it comes down
        x.k = min(1, x.k + dt / x.T); const rest_ = (1 - x.k) * x.T, L = v / f, d = st.walk / sum * clamp((.75 * L - .2315) / 2, -.03, .032) * go; homeOf(x, home); const lead = rest_ + (go > .3 ? stand * .5 : abs(st.w) > .3 ? .13 : 0), a = st.w * lead, cx = home.x - root.position.x, cz = home.z - root.position.z, c = cos(a), s = sin(a), hy = root.rotation.y + a;
        home.x = root.position.x + cx * c + cz * s + vel.x * lead + sin(hy) * (x.hind ? -d : d); home.z = root.position.z + cz * c - cx * s + vel.z * lead + cos(hy) * (x.hind ? -d : d);
        if (x.hind && go > .5) { const q = feet[x.i - 2].print, g = hypot(q.x - home.x, q.z - home.z), k = st.walk / sum * sst(.085, .035, g); home.x = mix(home.x, q.x, k); home.z = mix(home.z, q.z, k); }      // walking, the hind paw comes down in the print of the front paw
        if (hypot(home.x - x.was.x, home.z - x.was.z) > .02) { x.was.copy(home); x.was.y = floorAt(home.x, home.z); } home.y = x.was.y; x.to.copy(home);
        const e = mix(x.k, sst(0, 1, x.k), .75); x.plan.lerpVectors(x.from, x.to, e); x.plan.y += x.h * bump(pow(x.k, .82)) + abs(x.to.y - x.from.y) * .35 * bump(x.k);
      }
    }
    const quick = !still || abs(st.w) > .3; if (worst && lifted < (quick ? 2 : 1)) { const o = feet[worst.i ^ 1]; if (o.k >= 1) { worst.k = 0; worst.from.copy(worst.plan); worst.T = quick ? clamp(.30 / (1 + abs(st.w) * .5), .12, .17) : .24; worst.h = min(.030, .010 + most * .22) * (worst.hind ? 1 : mix(.35, 1, sst(.09, .18, now.chestY))); worst.was.set(1e9, 0, 0); } }
  }

  /* ---------- one picture ---------- */
  const o = {};      // what moves on top of the pose
  const OVER = ['back', 'hip', 'chest', 'z', 'arch', 'side', 'twist', 'yaw', 'roll', 'pitch', 'neck', 'head', 'hyaw', 'tilt', 'jaw', 'tongue', 'x', 'tipE', 'tipA', 'kn'];
  function update(dt, time) {
    far = camera ? camera.position.distanceTo(root.getWorldPosition(v1)) : 3; cat.far = far; root.updateMatrix(); if (!(dt > 0)) dt = 1e-4; const gone = lastP.distanceTo(root.position);
    if (st.first || gone > max(.6, (abs(cat.v || 0) + 3) * dt * 3)) { inv.copy(root.matrix).invert(); lastP.copy(root.position); lastYaw = root.rotation.y; vel.set(0, 0, 0); plant(); if (st.first) { st.first = false; st.sharp = true; Object.assign(now, POSES[cat.act] || STAND); plant(); } }
    fig.visible = far < 60; if (!fig.visible) { lastP.copy(root.position); lastYaw = root.rotation.y; st.first = true; return; }      // too far to be seen. root.visible belongs to the one who leads the cat: whoever hides it here never gets it back
    dt = min(dt, .25); const n = Math.ceil(dt / (cat.far < 8 ? .021 : .034)), h = dt / n; st.whole = dt; const p1 = pB.copy(root.position), y1 = root.rotation.y, p0 = pA.copy(lastP), y0 = lastYaw, dy = wrap(y1 - y0);
    for (let i = 1; i <= n; i++) { if (n > 1) { root.position.lerpVectors(p0, p1, i / n); root.rotation.y = y0 + dy * i / n; root.updateMatrix(); } inv.copy(root.matrix).invert(); advance(h, i === n); }
    if (n > 1) { root.position.copy(p1); root.rotation.y = y1; root.updateMatrix(); } shine(time);
  }
  function advance(dt, last) {
    const p = root.position, act = W[cat.act] === undefined ? 'free' : cat.act; if (act !== st.act) { st.was = st.act; if (st.act === 'jump' || st.act === 'climb') { st.land = 0; for (const f of feet) down(f); } st.act = act; st.old = st.t; st.t = 0; } st.t += dt; st.clock += dt; st.land += dt; const t = st.t, T = st.clock, still = CALM ? .4 : 1;
    // speed: what the owner says; if the figure is moved, also the real one, for the places where the paws land
    v1.subVectors(p, lastP).divideScalar(dt); const real = hypot(v1.x, v1.z), said = abs(cat.v || 0), mill = said > .15 && real < said * .12; vel.x = near(vel.x, v1.x, 22, dt); vel.z = near(vel.z, v1.z, 22, dt); st.vy = near(st.vy, v1.y, 14, dt); st.v = near(st.v, said, 20, dt); const spin = wrap(root.rotation.y - lastYaw) / dt; st.w = near(st.w, abs(spin) > .001 ? spin : 0, 10, dt); lastP.copy(p); lastYaw = root.rotation.y;
    if (mill) { const a = root.rotation.y; vel.set(0, 0, 0); for (const f of feet) if (f.k >= 1) { f.plan.x -= sin(a) * said * dt; f.plan.z -= cos(a) * said * dt; f.print.copy(f.plan); } else { f.from.x -= sin(a) * said * dt; f.from.z -= cos(a) * said * dt; } vel.x = sin(a) * said * .001; }      // on the spot, as on a mill
    const fr = act === 'free' ? 1 : 0, v = st.v; st.go = near(st.go, fr && said > .05 ? 1 : 0, 12, dt); const w3 = sst(2.9, 3.6, v), w2 = sst(1.05, 1.4, v) * (1 - w3), w1 = 1 - w2 - w3; st.walk = near(st.walk, w1, 7, dt); st.trot = near(st.trot, w2, 7, dt); st.run = near(st.run, w3, 7, dt);
    for (const a of ACTS) W[a] = near(W[a], a === act ? 1 : 0, a === 'jump' ? 16 : 9, dt);
    for (const k of OVER) o[k] = 0; for (const f of feet) f.want = 0;
    let A = STAND, w = 1, B2 = null;
    /* what it does */
    const beat = (hz, s = 0) => sin((T * hz + s) % 1 * TAU);
    if (act === 'sit') { A = POSES.sit; o.hip += .0008 * beat(.32); }
    else if (act === 'lie') { A = POSES.lie; if (t > 7) { B2 = POSES.lounge; w = sst(7, 7.9, t); } }
    else if (act === 'groom') A = POSES.sit;
    else if (act === 'stretch') { const c = t % 4.6; A = c < 1.9 || c > 4.1 ? POSES.bow : POSES.long; }
    else if (act === 'pounce') { const leap = cat.air > 0 ? clamp(cat.air, 0, 1) : clamp((t - 1.15) / .46, 0, 1); A = leap > 0 && leap < 1 ? POSES.air : leap >= 1 && t < 2.1 ? POSES.stand : POSES.low; st.air = leap; }
    else if (act === 'pet') A = POSES.pet; else if (act === 'look') A = POSES.look; else if (act === 'drink') A = POSES.drink; else if (act === 'jump') { A = POSES.air; st.air = clamp(cat.air || 0, 0, 1); } else if (act === 'climb') A = POSES.climb;
    const g = st.go, sum = max(.001, st.walk + st.trot + st.run); st.low = near(st.low, act === 'free' && cat.low || 0, 6, dt);      // cat.low: it creeps
    for (const k of KEYS) {
      let x = A[k]; if (B2) x = mix(x, B2[k], w); if (act === 'free' && g > .01) x = mix(x, (POSES.walk[k] * st.walk + POSES.trot[k] * st.trot + POSES.run[k] * st.run) / sum, g); if (st.low > .01) x = mix(x, POSES.low[k], st.low * .75);
      // a spring that does not swing over: soft start, soft end
      const s = act === 'jump' || act === 'pounce' && st.air > 0 ? 22 : k === 'hipY' || k === 'chestY' || k === 'arch' ? 13 : 15, d = now[k] - x, m = (speed[k] + s * d) * dt, e = exp(-s * dt); speed[k] = (speed[k] - s * m) * e; now[k] = x + (d + m) * e;
    }
    // how the tail is carried: a cat among friends often walks with the tail straight up, but never when she creeps
    if (T > st.moodAt) { st.moodAt = T + 5 + 9 * hash(floor(T), 3); st.mood = hash(floor(T), 9) < .62 ? 1 : 0; } const up = (cat.tailUp === undefined ? st.mood : cat.tailUp) * g * (st.walk + .5 * st.trot) / sum * (1 - st.low);
    let te = mix(now.te, 60, up), tc = mix(now.tc, 17, up), tq = mix(now.tq, -3.5, up);
    /* gait on top */
    if (W.pet > .01) { const q = W.pet * sst(.30, .78, cat.palm || 0); te -= 46 * q; tc += 9 * q; o.tipA += 0; st.aside = -(cat.palmSide || 1) * 46 * q; } else st.aside = 0;      // the tail makes way for the hand and bends to the other side
    const f1 = st.phi, c1 = k => cos((f1 - k) * TAU), c2 = k => cos((f1 * 2 - k) * TAU), kw = g * st.walk / sum, kt = g * st.trot / sum, kr = g * st.run / sum, fast = clamp(v / 9, 0, 1);
    if (g > .01) {
      o.hip += kw * .0045 * c2(.70) + kt * .009 * c2(.95) + kr * (.014 * c2(.76) + .016 * c1(.86)); o.chest += kw * .0050 * c2(.20) + kt * .009 * c2(.98) + kr * (.013 * c2(.76) + .015 * c1(.30));
      o.arch += kw * 2.5 * c2(.1) + kr * mix(20, 34, fast) * c1(.90); o.side += kw * 6.5 * c1(.02) + kt * 3 * c1(0) + kr * 2 * c1(.05); o.yaw += kw * 5 * c1(.98) + kt * 3 * c1(.98); o.roll += kw * 3.2 * c1(.22) + kt * 1.5 * c1(.25); o.twist += kw * 4.0 * c1(.70);
      o.z += kr * .020 * c1(.62); o.neck += kr * (-6 - 9 * c1(.85)); o.head += kr * -3 * c1(.80); o.tipE += kr * 16 * c1(.05) + kt * 5 * c2(.3); o.tipA += kw * 9 * c1(.3) + kt * 5 * c1(.2);
    }
    const idle = (1 - g) * fr; if (idle > .01) { o.x += idle * .005 * beat(.11) * still; o.roll += idle * 1.6 * beat(.11, .02); o.hip -= idle * .003 * (1 + beat(.11, .3)); o.chest += idle * .0015 * beat(.3); o.tipA += idle * 10 * beat(.17); }
    // leaning into a turn, and the spine follows
    o.side += clamp(st.w * 9, -26, 26) * (.35 + .65 * g) * (fr || g); o.tilt += 0; const lean = clamp(st.w * v * .045, -.30, .30) * g;
    /* single actions on top */
    let lookK = 1; const act1 = (a, own) => { const k = W[a], f = DO[a]; if (!f || k < .004) return; const r = f(k, own ? t : st.old, T, still, dt); if (r !== undefined) lookK = min(lookK, 1 - k * (1 - r)); };
    for (const a of ACTS) if (a !== act) act1(a, false); for (const f of feet) f.want = 0; st.fw = 0; act1(act, true); st.fp = near(st.fp, st.fw, 20, dt); o.pitch -= st.fp;      // what has ended may still fade in the body, but it holds no paw
    if (st.shake > 0) { st.shake -= dt; const k = sst(0, .2, st.shake) * sst(.95, .75, st.shake) * still; o.twist += 26 * k * sin(st.shake * 46); o.roll += 9 * k * sin(st.shake * 46 + 1); o.tilt += 14 * k * sin(st.shake * 46 - 1); }
    // landing: the front legs give way first, then the hind legs
    { const a = st.land, b = a - .07, q = x => x > 0 && x < .6 ? sin(min(1, x / .13) * PI / 2) * exp(-max(0, x - .06) * 9) : 0; o.chest -= .050 * q(a); o.hip -= .046 * q(b); o.neck -= 10 * q(a); }
    { const q = clamp(-st.pitch, 0, .4) / .4 * max(W.sit, W.look, idle); o.chest += .011 * q; o.neck -= 9 * q; }      // looking up: breast and neck rise, the head itself tips back only a little
    /* paws */
    for (const f of feet) f.free = near(f.free, f.want, f.want ? 15 : 13, dt);
    step(dt, act === 'free' && t > .8 || act !== 'free' && t > 1.4);
    let hg = 0, fg = 0;
    for (const f of feet) {
      f.now.copy(f.plan); if (f.free > .003) { v1.copy(f.spot); toWorld(v1); f.now.lerp(v1, sst(0, 1, f.free)); if (act !== 'climb' && W.climb < .1) f.now.y = max(f.now.y, cat.ground ? cat.ground(f.now.x, f.now.z) : act === 'jump' ? -1e9 : p.y); if (f.free > .6) { f.plan.copy(f.now); f.plan.y = floorAt(f.now.x, f.now.z); f.k = 1; f.was.set(1e9, 0, 0); } }
      homeOf(f, v1); const y = floorAt(v1.x, v1.z) - p.y; if (f.hind) hg += y; else fg += y;      // the body follows the ground under hips and shoulders, not the single paw
    }
    const onGround = 1 - max(W.jump, W.climb, act === 'pounce' && st.air > 0 && st.air < 1 ? 1 : 0); st.hg = near(st.hg, hg / 2 / SIZE * onGround, 12, dt); st.fg = near(st.fg, fg / 2 / SIZE * onGround, 12, dt);
    /* the back */
    const D2 = RAD, hipY = now.hipY + o.hip + st.hg - st.dropH, chestY = now.chestY + o.chest + st.fg - st.dropF, arch = (now.arch + o.arch) * D2, s1 = arch * .22, s2 = arch * .28, s3 = arch * .28, s4 = arch * .22, side = o.side * D2 / 4, tw = o.twist * D2 / 4;
    let a = 0, yy = 0, zz = 0; { const add = (i, r) => { a += r; const q = off[i]; yy += q.y * cos(a) - q.z * sin(a); zz += q.y * sin(a) + q.z * cos(a); }; add(at.spine1, 0); add(at.spine2, s1); add(at.spine3, s2); add(at.chest, s3); }
    const len = hypot(yy, zz), rise = Math.asin(clamp((chestY - hipY) / len, -.95, .95)), pitch = atan2(yy, zz) - rise, roll = now.roll * D2;
    turn(base, o.pitch * D2, 0, -lean); const H = at.hips; P[H].set(o.x, hipY, off[H].z + now.hipZ + o.z + (off[at.chest].z ? 0 : 0)); if (o.pitch) { v1.copy(P[H]); v1.y -= .2; v1.applyQuaternion(base); v1.y += .2; v1.z -= o.back; P[H].copy(v1); }
    turn(Q[H], pitch, o.yaw * D2 - side * 1.5, o.roll * D2 + roll).premultiply(base);
    const child = (i, x, y, z) => { const k = B.up[i]; P[i].copy(off[i]).applyQuaternion(Q[k]).add(P[k]); turn(q1, x, y, z); Q[i].copy(Q[k]).multiply(q1); };
    child(at.spine1, s1, side, tw - roll * .30); child(at.spine2, s2, side, tw - roll * .30); child(at.spine3, s3, side, tw - roll * .25); child(at.chest, s4 + now.chest * D2, side, tw - roll * .15);
    /* neck and head: the head stays level while the body moves below it */
    const C = at.chest; ax.copy(X).applyQuaternion(Q[C]); const cy = atan2(-ax.z, ax.x), air = W.jump, clim = W.climb; gaze(dt, lookK, act, T);
    for (const i of [at.neck1]) { const k = B.up[i]; P[i].copy(off[i]).applyQuaternion(Q[k]).add(P[k]); } st.neckY = near(st.neckY, P[at.neck1].y, 5, dt); const level = clamp((P[at.neck1].y - st.neckY) / .085, -.3, .3) * g * (1 - .5 * kr);
    const hp = (now.head + o.head) * D2 + st.pitch * lookK, hy = st.yaw * lookK + o.hyaw * D2, np = (now.neck + o.neck) * D2 + level + st.pitch * lookK * .35, crook = .10, bp = o.pitch * D2 * .55;
    turn(Q[at.neck1], np + crook + bp, cy * .6 + hy * .30, 0); P[at.neck2].copy(bones[at.neck2].position.copy(off[at.neck2]).multiplyScalar(now.nl)).applyQuaternion(Q[at.neck1]).add(P[at.neck1]); turn(Q[at.neck2], np - crook + bp, cy * .3 + hy * .62, (o.tilt * D2 + st.tilt) * .4); P[at.head].copy(bones[at.head].position.copy(off[at.head]).multiplyScalar(now.nl)).applyQuaternion(Q[at.neck2]).add(P[at.neck2]); turn(Q[at.head], hp + bp * .6, cy * .1 + hy, o.tilt * D2 + st.tilt);
    child(at.jaw, (o.jaw) * D2, 0, 0);
    // ears: they listen on their own
    for (const [k, s, sd] of [['L', 1, 11], ['R', -1, 17]]) { const n = floor(T / 3.1), x = (T - n * 3.1 - hash(n, sd) * 2.6) / .30, tw_ = x > 0 && x < 1 ? sin(x * PI) : 0, e = clamp(now.ear + (o.ear || 0), 0, 1), sw = (hash(floor(T / 2.3), sd + 1) - .5) * .5; st['e' + k] = near(st['e' + k] || 0, sw, 8, dt); child(B[k].ear, -.25 * e - .22 * tw_ + clamp(-hp, 0, .5) * .8, s * (.55 * e + st['e' + k] * (1 - e) + .3 * tw_), -s * (.62 * e)); }
    legs(dt, kr); tails(dt, te, tc, tq, act);
    if (last) { pose(st.whole, st.sharp); st.sharp = false; }
  }
  /* ---------- single actions: k how much, t seconds since it began, returns how free the head is for looking around ---------- */
  const inHead = (x, y, z, out) => out.set(x, y, z).applyQuaternion(Q[at.head]).add(P[at.head]);
  const DO = {
    sit(k, t, T) { o.tipA += k * 7 * sin(T % 60 * 1.7) * (hash(floor(T / 4), 2) > .4 ? 1 : .2); },
    lie(k, t, T) { o.hip += k * .0012 * sin(T % 60 * 1.6); o.tipA += k * 6 * sin(T % 60 * 1.1); return .8; },
    // sits, licks a paw, wipes the face with it; every second round the other paw
    groom(k, t, T, still) {
      const L = 6.4, n = floor(t / L), c = t - n * L, s = n % 2 ? -1 : 1, f = feet[s > 0 ? 0 : 1], lick = sst(.2, .55, c) * sst(3.0, 2.7, c), wipe = sst(2.9, 3.2, c) * sst(6.1, 5.8, c), up = sst(.05, .4, c) * sst(6.35, 6.0, c), r = ((c - 3.1) / .92) % 1, w = wipe * (r > 0 ? r : 0), lap = sin((T * 2.6 % 1) * TAU);
      o.neck += k * (lick * 26 + wipe * 16); o.head += k * (lick * (20 + 7 * lap) + wipe * (12 + 12 * sst(.1, .8, w))); o.hyaw += k * s * (lick * 16 + wipe * -8); o.tilt += k * s * (lick * 8 - wipe * (18 + 10 * sin(w * TAU))); o.jaw += k * lick * (12 + 5 * lap); o.tongue += k * lick * sst(-.3, .8, lap); o.shut = k * max(lick * .55, wipe * .95); o.kn = 0;
      inHead(s * .008, -.030 - .012 * lap * lick, .062 + .006 * lap, v1);                                                    // in front of the mouth
      inHead(s * mix(.040, .020, w), mix(.052, -.018, w), mix(.012, .060, w), v2); v1.lerp(v2, wipe); f.want = up * k > .35 ? 1 : 0; f.spot.copy(v1); f.spot.y -= .0125; f.flex = mix(62, 78, wipe); o.x -= k * up * s * .006; return .15;
    },
    stretch(k, t, T) { const c = t % 4.6, a = sst(.2, .6, c) * sst(1.9, 1.5, c), b = sst(2.2, 2.7, c) * sst(4.2, 3.8, c); o.chest -= k * a * .006 * sin(T * 9 % TAU) * .3; o.jaw += k * 26 * sst(.7, 1.0, c) * sst(1.7, 1.35, c); o.tongue += k * .6 * sst(.8, 1.05, c) * sst(1.65, 1.4, c); const f = feet[2 + (floor(t / 4.6) % 2)]; if (b > .4 && c > 2.7 && c < 3.7) { f.want = 1; f.spot.set(f.s * .030, .028 + .004 * sin(T * 60 % TAU), rest[B.L.B].z - .115); f.flex = 40; } return .3; },
    // low on the ground, the hind part sways, then the leap. The game can lead the leap with air 0..1, otherwise it happens on the spot
    pounce(k, t, T, still) {
      const j = st.air; if (j <= 0) { const w = sst(.35, .6, t) * sst(1.15, 1.05, t) * still, q = sin(T * 5.2 % 1 * TAU); o.x += k * w * .011 * q; o.side += k * w * 7 * q; o.yaw += k * w * 5 * q; o.hip += k * w * .006 * (1 + q); o.tipA += k * 26 * sin(T * 1.9 % 1 * TAU); feet[2].plan.y += 0; o.hip -= k * .012 * sst(1.0, 1.14, t); o.arch += k * 12 * sst(1.0, 1.14, t); return .9; }
      if (j < 1) { st.ended = t; flight(k, j, cat.air > 0 ? 0 : .13); return .6; } const q = sst(.28, 0, t - st.ended); if (q > 0) { if (!(st.land < .5)) st.land = 0; flight(k * q, 1, 0, false); } return .8;
    },
    jump(k) { flight(k, st.air, 0); return .5; },
    pet(k, t, T, still) {
      const a = sin(T * .62 % 1 * TAU), b = sin(T * .31 % 1 * TAU); o.hyaw += k * 17 * b; o.tilt += k * 20 * sin(T * .62 % 1 * TAU + .6); o.head += k * -7 * a; o.neck += k * 5 * a; o.hip += k * .006 * a; o.arch += k * 5 * a; o.x += k * .007 * b; o.roll += k * 3 * b; o.tipE += k * 4 * a; o.tipA += k * 14 * sin(T * .8 % 1 * TAU); o.shut = -.42 * k * sst(.7, 1, sin(T * .155 % 1 * TAU));
      const c = T % 1.5 / 1.5, f = feet[floor(T / 1.5) % 2]; if (t > .8 && c > .2 && c < .75) { f.want = .55; f.spot.set(f.s * .022, .016 * bump((c - .2) / .55), rest[B.L.P].z + now.fz + .004); f.flex = 26; } return .25;      // the front paws tread in turn
    },
    look(k, t, T) { o.tipA += k * 34 * sin(T * 1.6 % 1 * TAU) * (.4 + .6 * hash(floor(T / 1.9), 4)); o.tipE += k * 12 * sin(T * 1.6 % 1 * TAU + 1); const f = feet[1]; if (t > .5 && t < 5) { f.want = 1; f.spot.set(-.021, .030, rest[B.L.P].z + .012); f.flex = 48; } return 1; },
    drink(k, t, T) { const l = sin(T * 3.4 % 1 * TAU), d = sst(.35, .6, t); o.jaw += k * d * (7 + 5 * l); o.tongue += k * d * sst(-.4, .7, l); o.head += k * d * 2.5 * l; o.tipA += k * 12 * sin(T * .3 % 1 * TAU); return 0; },
    // the body stands upright at the wall, which is in front of it; the paws go in turn, as fast as it really gains height
    climb(k, t, T, still, dt) {
      const s = .30; st.cl = ((st.cl || 0) + clamp(abs(st.vy) > .05 ? abs(st.vy) : cat.v || .6, .2, 4) * dt / s) % 1; o.pitch -= k * 89; o.arch += k * 9 * cos((st.cl - .1) * TAU);
      o.tipA += k * 26 * sin(st.cl * TAU); o.back += k * .0955;      // the wall stands .105 m in front of the root, the paws lie flat on it
      for (const f of feet) { const p = frac(st.cl - [.5, .06, 0, .56][f.i]), d = .62, a = p < d ? .5 - p / d : -.5 + (p - d) / (1 - d), h = p < d ? 0 : sin((p - d) / (1 - d) * PI) * .030; f.want = 1; f.flex = p < d ? -6 : 50; f.spot.set(f.s * (f.hind ? .046 : .042), .16 + (f.hind ? rest[B.L.B].z + .030 : rest[B.L.P].z + .085) + a * s * d, .0885 - h); }
      return .5;
    }
  };
  // flight: long at the take-off, drawn together in the middle, front paws first to the ground
  function flight(k, a, hop, hold = true) {
    const aim_ = abs(st.vy) > .25 || hypot(vel.x, vel.z) > .4 ? clamp(atan2(st.vy, max(.7, hypot(vel.x, vel.z))) / RAD, -58, 62) * .78 : mix(34, -38, sst(.05, .95, a)), up = st.fp; if (hold) st.fw = k * aim_ * (aim_ > 0 ? 1 - sst(.45, .85, a) : 1);      // up on a wall it comes down level, off a wall front paws first
    if (hop) { const y = hop * 4 * a * (1 - a); o.hip += k * y; o.chest += k * y; }
    const long = sst(.34, .0, a), tuck = sst(.12, .42, a) * sst(.95, .60, a), down = sst(.55, .92, a); o.arch += k * (-16 * long + 26 * tuck + 4 * down); o.neck += k * (8 * long - 14 * down); o.head += k * (10 * down - 4 * long); o.tipE += k * (-14 * long + 26 * down);
    if (hold) for (const f of feet) {
      f.want = 1; f.flex = f.hind ? 0 : 74 * (1 - down) * (1 - .5 * long);
      const hd = f.hind ? sst(.66, .97, a) : 0;      // before the front paws touch, the hind paws already reach for the ground behind them
      if (f.hind) v1.set(f.s * .032, mix(mix(.016, .085, tuck), .006, hd) - .2, rest[B.L.B].z + mix(mix(-.120, .060, sst(.10, .45, a)), .034, hd)); else v1.set(f.s * .027, mix(mix(.125, .100, tuck), .018, down) - .2, rest[B.L.P].z + mix(mix(.070, .030, tuck), .045, down));
      turn(q1, -up * RAD * (1 - .88 * hd)); v1.applyQuaternion(q1); f.spot.copy(v1); f.spot.y += .2 + (hop ? hop * 4 * a * (1 - a) : 0);
    }
  }
  function gaze(dt, k, act, T) {
    let y = 0, q = 0, seen = false; const L = cat.lookAt;
    if (L && Number.isFinite(L.x)) { v1.copy(L); if (root.parent) root.parent.worldToLocal(v1); toLocal(v1).sub(v2.copy(P[at.head])); const a = atan2(v1.x, v1.z), b = atan2(v1.y, max(.12, hypot(v1.x, v1.z))); if (abs(a) < 2.3) { y = a; q = b; seen = true; } }
    if (!seen && T > st.next) { st.next = T + 1.2 + 4 * hash(floor(T * 3), 6); st.wy = (hash(floor(T * 7), 7) - .5) * (st.go > .5 ? .5 : 1.7); st.wp = (hash(floor(T * 5), 8) - .55) * .45; } if (!seen) { y = st.wy; q = st.wp; }
    const lim = act === 'free' && st.v > 1.5 ? .55 : 1.3; st.yaw = near(st.yaw, clamp(y, -lim, lim), 8, dt); st.pitch = near(st.pitch, -clamp(q, -.75, .40), 7, dt); st.tilt = near(st.tilt, clamp(y, -.6, .6) * -.10, 4, dt); st.gx = near(st.gx, clamp(y - st.yaw, -.4, .4), 16, dt); st.gy = near(st.gy, clamp(q + st.pitch, -.3, .5), 16, dt);
  }
  /* ---------- legs ---------- */
  function legs(dt, kr) {
    const C = at.chest, H = at.hips, lay = now.lay, duty = share(st.v), fly = st.go > .3; ax.copy(X).applyQuaternion(Q[C]); const upC = v3.set(0, 1, 0).applyQuaternion(Q[C]); let needF = -.02, needH = -.02; const hill = -atan2(st.fg - st.hg, .23) * .8;      // the paws lie on the slope
    for (const f of feet) {
      const S = f.s > 0 ? B.L : B.R, F = v1.copy(f.now); toLocal(F); F.y += .0125; const swing = f.k < 1 ? f.k : -1, u_ = fly && swing < 0 ? clamp(f.p / duty, 0, 1) : 0;
      let flex = 0, toe = 0; if (!f.hind) { flex = swing >= 0 ? (fly ? mix(28, 0, sst(0, .15, swing)) + mix(74, 88, kr) * bump(swing * 1.12) - 16 * sst(.75, .95, swing) * sst(1.1, .95, swing) : 40 * bump(swing) * sst(.09, .18, now.chestY)) : fly ? -8 * (1 - sst(0, .35, u_)) + 42 * sst(.45, 1, u_) : 0; toe = swing >= 0 ? 34 * bump(swing) - 8 * sst(.8, 1, swing) : 0; } else toe = swing >= 0 ? 40 * bump(swing * .95) - 14 * sst(.75, .95, swing) : 0;
      if (f.free > .003) { flex = mix(flex, f.flex || 0, f.free); toe = mix(toe, f.hind ? 25 : (f.flex || 0) * .5, f.free); }
      f.roll = near(f.roll, flex + (f.hind ? 0 : lay * 66 * -1 * (1 - f.free)), 30, dt); f.toe = near(f.toe, toe, 40, dt);
      if (!f.hind) {
        // the shoulder blade swings with the leg and is pushed up over the back when the leg carries
        v2.copy(rest[S.H]).sub(rest[C]).applyQuaternion(Q[C]).add(P[C]); v4.subVectors(F, v2); q1.copy(Q[C]).invert(); v4.applyQuaternion(q1); const ang = atan2(v4.z, max(.02, -v4.y)), sc = clamp(-.46 * (ang + .17), -.50 - .16 * kr, .42 - .16 * kr), dist = v4.length(), rise = clamp((.186 - dist) * .26, -.005, .015) * (1 - .7 * kr) * (1 - f.free * .7) * (1 - lay * .8);
        const pS = P[S.S].copy(off[S.S]); pS.y += rise; bones[S.S].position.copy(pS); pS.applyQuaternion(Q[C]).add(P[C]); turn(q1, sc, 0, f.s * now.out * .3); Q[S.S].copy(Q[C]).multiply(q1); P[S.H].copy(off[S.H]).applyQuaternion(Q[S.S]).add(P[S.S]);
        turn(q2, f.roll * RAD + hill, 0, 0); const w = P[S.W].copy(S.hand).applyQuaternion(q2).add(F); v4.subVectors(w, P[S.H]);
        const give = clamp(v4.length() - S.hum.L - S.fore.L + .004, 0, .020) * (1 - f.free); v4.normalize(); if (give > 0) { P[S.H].addScaledVector(v4, give); pS.addScaledVector(v4, give); bones[S.S].position.copy(pS).sub(P[C]).applyQuaternion(q0.copy(Q[C]).invert()); }      // a cat has no collarbone: a leg at its end draws the shoulder blade along
        hinge(n1, ax, v4, f.s * (now.out * .5 + .06 + clamp((.160 - w.distanceTo(P[S.H])) * 2.4, 0, .22) * (1 - lay))); const wantD = joint(P[S.F], P[S.H], w, S.hum.L, S.fore.L, n1, 1); f.over = wantD - S.hum.L - S.fore.L; if (f.free < .1 && swing < 0) needF = max(needF, wantD + give - (S.hum.L + S.fore.L) * .985);
        v4.subVectors(P[S.F], P[S.H]).normalize(); aim(Q[S.H], S.hum, v4, n1); v4.subVectors(w, P[S.F]).normalize(); aim(Q[S.F], S.fore, v4, n1); if (f.free > .003) { const g = Q[S.F].angleTo(q2); if (g > 1.75) { qa.copy(Q[S.F]).slerp(q2, 1.75 / g); q2.copy(qa); } } Q[S.W].copy(q2); P[S.P].copy(off[S.P]).applyQuaternion(q2).add(w); turn(Q[S.P], (f.toe + (f.free > .5 ? f.roll : 0)) * RAD + hill, 0, 0);
      } else {
        // hind leg: thigh and hind foot stay almost parallel, like the arms of a folding lamp; sitting, the whole foot lies on the ground
        const T = P[S.T].copy(off[S.T]).applyQuaternion(Q[H]).add(P[H]); turn(q1, 0, 0, -now.roll * RAD * .35); v2.copy(X).applyQuaternion(Q[H]).applyQuaternion(q1); v4.subVectors(F, T); const D = clamp(v4.length(), .03, .277); v4.normalize(); hinge(n1, v2, v4, -f.s * (.10 + now.out + .22 * now.heel));
        const L1 = S.thigh.L + S.foot.L, L2 = S.shin.L, c = clamp((L1 * L1 + D * D - L2 * L2) / (2 * L1 * D), -1, 1), fore = acos(c);      // how far the thigh points forward of the line from the hip to the paw
        vc.crossVectors(v4, n1); let m = fore - .05; m = mix(m, max(m, 1.2), 0); const flat = acos(clamp(-v4.y, -1, 1)) * (v4.z < 0 ? 1 : -1) + PI / 2 - .02; m = mix(m, flat, now.heel * (1 - f.free)); v2.copy(v4).multiplyScalar(cos(m)).addScaledVector(vc, sin(m)).normalize();
        const k = P[S.O].copy(F).addScaledVector(v2, -S.foot.L); const wantD = joint(P[S.N], T, k, S.thigh.L, S.shin.L, n1, -1); f.over = wantD - S.thigh.L - S.shin.L; if (f.free < .1 && swing < 0) needH = max(needH, wantD - (S.thigh.L + S.shin.L) * .985);
        v4.subVectors(P[S.N], T).normalize(); aim(Q[S.T], S.thigh, v4, n1); v4.subVectors(k, P[S.N]).normalize(); aim(Q[S.N], S.shin, v4, n1); aim(Q[S.O], S.foot, v2, n1); P[S.B].copy(k).addScaledVector(v2, S.foot.L); turn(Q[S.B], f.toe * RAD + hill, f.s * .12 * now.heel, 0);
      }
    }
    st.dropF = clamp(st.dropF + needF * min(1, dt * 12), 0, .035); st.dropH = clamp(st.dropH + needH * min(1, dt * 12), 0, .035);
  }
  /* ---------- tail: every piece follows the one before it a little later, so it swings like something with weight ---------- */
  function tails(dt, te, tc, tq, act) {
    const H = at.hips; ax.copy(X).applyQuaternion(Q[H]); const yaw = atan2(-ax.z, ax.x), soil = i => mix(st.hg, st.fg, clamp((P[i].z + .13) / .23, -.6, 1)); let el = 0, az = 0;
    for (let i = 0; i < 7; i++) {
      const s = tail[i], b = B.tail[i], k = i / 6, om = 15 - 7 * k; el = te + tc * i + tq * i * i + o.tipE * k * k * 1.4; az = now.ta + now.tb * i + o.tipA * (k * k * 1.6 + .15) + st.aside * (1 - .4 * k) - clamp(st.w * 9, -40, 40) * k - o.side * .3 * (1 - k);
      if (i) { el += (tail[i - 1].e - (te + tc * (i - 1) + tq * (i - 1) * (i - 1) + o.tipE * ((i - 1) / 6) ** 2 * 1.4)) * .35; }
      let d = s.e - el, m = (s.ve + om * d) * dt, e = exp(-om * dt); s.ve = (s.ve - om * m * .8) * e; s.e = el + (d + m) * e; d = s.a - az; m = (s.va + om * d) * dt; s.va = (s.va - om * m * .8) * e; s.a = az + (d + m) * e;
      if (i === 0) P[b].copy(off[b]).applyQuaternion(Q[H]).add(P[H]); else { const pr = B.tail[i - 1]; P[b].copy(off[b]).applyQuaternion(Q[pr]).add(P[pr]); }
      // it lies on the ground, never in it
      let E = clamp(s.e, -88, 100) * RAD + (act === 'jump' || act === 'climb' ? -o.pitch * RAD * .55 : 0); const L = B.piece[i].L, r = .0125 - .006 * k, low = soil(b) + r; if (P[b].y + sin(E) * L < low) { const q = Math.asin(clamp((low - P[b].y) / L, -.98, .98)); if (cos(E) > -.2) { E = q; s.e = max(s.e, q / RAD - 25); s.ve *= .6; } }
      turn(Q[b], E, -(s.a * RAD) + yaw, 0).multiply(B.piece[i].back);
    }
  }
  // no bone turns faster than muscles can, so a leg that has to fold at once does it in some hundredths of a second
  function pose(dt, sharp) { const H = at.hips, most = (38 + (st.go > .3 ? 20 : 0) + 9 * st.v) * dt; for (const [h, a, b] of B.half) Q[h].slerpQuaternions(Q[a], Q[b], .5); bones[H].position.copy(P[H]); bones[H].quaternion.copy(Q[H]); for (let i = 2; i < bones.length; i++) { qb.copy(qa.copy(Q[B.up[i]]).invert()).multiply(Q[i]); if (sharp) bones[i].quaternion.copy(qb); else bones[i].quaternion.rotateTowards(qb, most); } }
  /* ---------- eyes, coat, shade ---------- */
  function shine(tt) {
    const close = far < 8, T = st.clock; skin.castShadow = far < 22; soft.visible = close; if (T > st.blink + 1) st.blink = T + 1.4 + 5 * hash(floor(T * 11), 1); const b = clamp((T - st.blink) / (W.pet > .5 || W.lie > .5 || W.sit > .5 ? .9 : .24), 0, 1), blink = b > 0 && b < 1 ? sst(0, .35, b) * sst(1, .6, b) : 0;
    st.wet = clamp(cat.wet || 0, 0, 1); const keen = max(W.pounce, W.look * .4), wide = clamp(.10 + .30 * (1 - ENV.sunVis) + .75 * ENV.night + .45 * keen - .62 * u.uGlow.value, 0, 1); st.wide += (wide - st.wide) * .08;
    u.uEye.value.set(clamp(st.gx, -.3, .3) * .55, clamp(st.gy, -.25, .44) * .5, max(clamp(now.shut + (o.shut || 0), 0, 1), blink), st.wide); o.shut = 0; u.uFur.value.set(1 - .55 * st.wet, pickQ(1, 1, 6), .85 * st.wet, far); u.uTongue.value = clamp(o.tongue || 0, 0, 1); u.uBreath.value = sin(T % 60 * (W.pet > .3 ? 2.7 : st.v > 3 ? 7 : 1.9)) * (1 + .8 * clamp(st.v / 6, 0, 1));
    for (const f of feet) { v1.copy(f.now); toLocal(v1); const h = v1.y - (f.k < 1 ? mix(f.from.y, f.to.y, f.k) - root.position.y : f.free > .5 ? 0 : v1.y); u.uPaw.value[f.i].set(v1.x, v1.z + .004, sst(.10, 0, h), .024 + .10 * max(0, h)); }
    const hy = P[at.hips], cy = P[at.chest], drop = max(st.dropF, 0); u.uLow.value.set(hy.x, hy.z - .02, cy.x, cy.z + .05); u.uSoil.value.set((st.hg + st.fg) / 2, 0, clamp((st.fg - st.hg) / .23, -.8, .8), clamp(.62 * sst(.30, .07, min(hy.y, cy.y) - (st.hg + st.fg) / 2) + .16, 0, .75) * (1 - max(W.climb, W.jump * .8)) * (1 - drop * 0));
    v1.set(0, 0, 1).applyQuaternion(Q[at.head]); const a = root.rotation.y, x = v1.x * cos(a) + v1.z * sin(a), z = v1.z * cos(a) - v1.x * sin(a), moon = ENV.moon * max(0, x * ENV.moonDir[0] + z * ENV.moonDir[2] + .5); u.uNight.value = ENV.night; u.uGlow.value = ENV.night * min(1, lamp() * .8 + moon * .7) * .9;
  }
  // where a hand strokes: forehead, crown, nape, withers, back, root of the tail (places on the skin of the model, each on its bone)
  const RIDGE = [['head', 0, .3290, .2215], ['head', 0, .3370, .1950], ['neck2', 0, .3050, .1500], ['chest', 0, .2770, .0950], ['spine3', 0, .2650, .0300], ['spine1', 0, .2640, -.0600], ['hips', 0, .2620, -.1450]].map(([n, x, y, z]) => [at[n], V3(x, y, z).sub(rest[at[n]])]);
  const on = (i, out) => out.copy(RIDGE[i][1]).applyQuaternion(Q[RIDGE[i][0]]).add(P[RIDGE[i][0]]), toScene = out => { root.updateWorldMatrix(true, false); return root.localToWorld(out.multiplyScalar(SIZE)); };
  const cat = {
    root, fig, skin, soft, bones, state: st, now, feet, u, act: 'free', v: 0, turnRate: 0, lookAt: null, palm: 0, palmSide: 1, air: 0, wet: 0, far: 9, ready: true, ground, update,
    head: out => { inHead(0, .028, .040, out); return toScene(out); },
    back: (out, k) => { const q = clamp(k, 0, 1) * (RIDGE.length - 1), i = min(RIDGE.length - 2, floor(q)); on(i, out); on(i + 1, v2); return toScene(out.lerp(v2, q - i)); },
    shake: () => { st.shake = .95; }, reset: () => { st.first = true; }
  };
  return cat;
}
