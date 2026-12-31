// Paciència, the donkey of the orchard. The model is made by sources/models/donkey and comes as numbers without pictures: hair, marks and eyes are drawn by the shader here.
// Her walk has no clip. Where a hoof stands follows from the way she has gone (s), so a hoof on the ground never slides, however fast or slow she goes, stops and starts.
//   const d = donkey({ ground, noise })       ground(x, z): height of the floor. The model fills itself in as soon as its file is there
//   d.path = s => [x, z, heading]             her way: s metres from its beginning
//   d.want = .7                               how fast she would like to go, 0: stop
//   d.graze, d.look, d.harness, d.chewing     what she does meanwhile
import * as THREE from '../lib/three.js';
import { ENV, LITE } from './core.js';

const { sin, cos, abs, exp, floor, min, max, PI, atan2, hypot, acos } = Math, CALM = matchMedia('(prefers-reduced-motion: reduce)').matches;
const clamp = (x, a, b) => max(a, min(b, x)), sst = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }, near = (now, want, speed, dt) => now + (want - now) * (1 - exp(-speed * dt));
const hash = (i, s) => { const x = sin(i * 127.1 + s * 311.7) * 43758.5453; return x - floor(x); }, pulse = (t, every, len, seed) => { const k = floor(t / every), x = (t - k * every - hash(k, seed) * (every - len)) / len; return x > 0 && x < 1 ? sin(x * PI) : 0; };
const file = fetch('assets/gx_donkey.json').then(r => r.ok ? r.json() : null).catch(() => null);      // on its way from the first moment

const HEAD = `
#define HEAD_AT vec3( 0., 1.285, .705 )
vec3 headOf( vec3 p ) { vec3 q = p - HEAD_AT; return vec3( q.x, dot( q.yz, vec2( .7239, .6899 ) ), dot( q.yz, vec2( -.6899, .7239 ) ) ) / 1.13; }
`;
const COAT_V = `
attribute vec4 aCoat;
attribute vec4 aKind;
attribute vec4 aFlow;
uniform float uBreath;
varying vec4 vCoat;
varying vec4 vKind;
varying vec3 vRest;
varying vec3 vRn;
varying vec3 vFlow;
`;
// what a corner is: 0 coat, 1 bare skin, horn and leather, 2 eye, 3 mane and tail, 4 rope, 5 inside of the ear
const COAT_F = `
varying vec4 vCoat;
varying vec4 vKind;
varying vec3 vRest;
varying vec3 vRn;
varying vec3 vFlow;
uniform vec4 uLook;       // where she looks (x, y) | how far the lids are closed (left, right)
${HEAD}
// hair: noise that is smeared along the direction the hair lies in. x: light and dark hairs, y: which way a hair leans
vec2 hairOf( vec3 p, vec3 n, vec3 f, float size ) {
  vec3 w = abs( n ); vec2 uv, d; if ( w.x > max( w.y, w.z ) ) { uv = p.zy; d = f.zy; } else if ( w.z > w.y ) { uv = p.xy; d = f.xy; } else { uv = p.xz; d = f.xz; }
  float lod = max( log2( length( fwidth( p ) ) * size * 256. ) - .35, 0. ); uv *= size; d = d / max( length( d ), .2 ) / 256.; vec2 side = vec2( - d.y, d.x ) * 1.1;
  float a = 0., b = 0.;
  for ( int i = 0; i < HAIRS; i ++ ) { vec2 q = uv + d * ( float( i ) - HAIRS_MID ) * 1.45; a += textureLod( uNoise, q, lod ).a; b += textureLod( uNoise, q + side, lod ).a; }
  return vec2( a, b - a ) / float( HAIRS );
}
vec3 donkeyEye( vec2 e, float left, out float open ) {
  float shut = left > 0. ? uLook.z : uLook.w, corner = pow( max( 1. - e.x * e.x / .66, 0. ), .62 ), top = mix( .33, -.40, shut ) * corner + e.x * .05, low = -.42 * corner;
  open = smoothstep( -.04, .04, top - e.y ) * smoothstep( -.04, .04, e.y - low ); vec2 q = e - uLook.xy; float r = length( q ), a = atan( q.y, q.x );
  float ray = .5 + .5 * sin( a * 27. + sin( a * 8. ) * 2. ); vec3 c = mix( vec3( .150, .070, .030 ), vec3( .050, .022, .012 ), smoothstep( .22, .56, r ) ) * ( .75 + .5 * ray * smoothstep( .2, .5, r ) );
  c = mix( c, vec3( .020, .014, .013 ), smoothstep( .54, .66, r ) ); c = mix( c, vec3( .006, .007, .012 ), smoothstep( 1.12, .88, length( q / vec2( .34, .20 ) ) ) );
  c *= 1. - .6 * smoothstep( .34, .0, top - e.y ); c += vec3( .10, .13, .18 ) * smoothstep( .1, .5, e.y - q.y * .3 ) * open;
  c += vec3( 1.7, 1.65, 1.5 ) * smoothstep( .11, .05, length( ( e - uLook.xy * .5 - vec2( .16, .15 ) ) * vec2( 1., 1.3 ) ) ) * open;
  return mix( vec3( .022, .014, .012 ), c, open );
}
`;
const LIGHT = `#include <lights_physical_pars_fragment>
void RE_Direct_Coat( const in IncidentLight L, const in vec3 P, const in vec3 N, const in vec3 V, const in vec3 Nc, const in PhysicalMaterial M, inout ReflectedLight R ) {
  RE_Direct_Physical( L, P, N, V, Nc, M, R ); if ( hairy < .5 ) return;
  float nl = dot( N, L.direction ), edge = 1. - saturate( dot( N, V ) ), back = saturate( - dot( V, L.direction ) );
  R.directDiffuse += L.color * M.diffuseColor * RECIPROCAL_PI * max( ( nl + .4 ) / 1.4 - saturate( nl ), 0. ) * .75;
  R.directSpecular += L.color * ( M.diffuseColor * .65 + .10 ) * edge * edge * edge * ( .05 + .34 * back * back ) * smoothstep( -.55, .25, nl );
  R.directDiffuse += L.color * vec3( .60, .19, .10 ) * RECIPROCAL_PI * saturate( - nl ) * .55 * step( 4.5, vKind.x );
}
#undef RE_Direct
#define RE_Direct RE_Direct_Coat
`;
const change = (m, key, uniforms, edits, defines) => { Object.assign(m.defines ??= {}, defines); m.onBeforeCompile = s => { Object.assign(s.uniforms, uniforms); for (const [part, from, to] of edits) { if (!s[part].includes(from)) console.warn('donkey: not found in the shader', from.slice(0, 50)); s[part] = s[part].replace(from, to); } }; m.customProgramCacheKey = () => key; return m; };
const coat = u => change(new THREE.MeshStandardMaterial({ roughness: .93, metalness: 0, envMapIntensity: .75, side: THREE.DoubleSide }), 'donkey', u, [
  ['vertexShader', '#include <common>', '#include <common>' + COAT_V],
  ['vertexShader', '#include <skinning_vertex>', `
    vCoat = aCoat; vKind = aKind * vec4( 255., 1., 1., 1. ); vRest = position; vRn = normal; vFlow = aFlow.xyz;
    transformed += objectNormal * uBreath * smoothstep( .45, .0, length( ( position - vec3( 0., .82, -.10 ) ) * vec3( .3, 1., .62 ) ) );
    #include <skinning_vertex>
    if ( vKind.x > 2.5 && vKind.x < 3.5 ) { float a_ = E_WINDT * 2.4 + position.z * 9. + position.y * 7., k_ = vKind.z * vKind.z * ( .003 + .012 * E_WIND + .016 * E_GUST ); transformed += vec3( sin( a_ ), 0., cos( a_ * .8 ) * .5 ) * k_; }`],
  ['fragmentShader', '#include <common>', '#include <common>' + COAT_F], ['fragmentShader', '#include <lights_physical_pars_fragment>', 'float hairy = 1.;\n' + LIGHT],
  ['fragmentShader', '#include <color_fragment>', `
    vec3 p_ = vRest, c_ = vCoat.rgb * vCoat.rgb; float kind = floor( vKind.x + .5 ), seen = 0., gloss = 0.; vec2 hair = vec2( .5, 0. );
    if ( kind < .5 || kind > 4.5 ) {
      vec3 f_ = normalize( vFlow + vec3( 1e-4 ) ); float len = vCoat.a; vec3 h_ = headOf( p_ ); float head_ = smoothstep( .98, 1.05, p_.y ) * step( .55, p_.z ) * step( -.10, h_.z );
      hair = hairOf( p_, vRn, f_, mix( 4.6, 2.9, len ) ); float tuft = hairOf( p_ + vec3( .31 ), vRn, f_, .62 ).x, m = ( hair.x - .5 ) * 2.2 + ( tuft - .5 ) * 2.6;
      // darker over the back, and when the low sun paints everything the colour of straw her grey stays cool: otherwise she melts into ground and wall
      c_ *= mix( vec3( 1. ), vec3( .62, .62, .66 ), smoothstep( .72, 1.04, p_.y ) * smoothstep( .74, .34, p_.z ) ) * mix( vec3( 1. ), vec3( .70, .76, .92 ), smoothstep( .55, .2, E_SUNDIR.y ) * ( 1. - E_NIGHT ) );
      // the cross on her back, dark rings round the lower legs, and what is sharp in a face
      float ax = abs( p_.x ), back_ = smoothstep( .022, .012, ax + m * .010 ) * smoothstep( .95, .99, p_.y ) * step( p_.z, .42 ), cross_ = smoothstep( .030, .017, abs( p_.z - .262 - .10 * smoothstep( 1.02, .80, p_.y ) + m * .012 ) ) * smoothstep( .80, .90, p_.y + m * .03 ) * ( 1. - head_ );
      float leg = smoothstep( .60, .50, p_.y ) * step( .05, ax ), rings = smoothstep( .45, .85, .5 + .5 * cos( ( p_.y - .30 + m * .006 + p_.z * .12 ) * 150. ) ) * leg * smoothstep( .36, .42, p_.y ) * smoothstep( .60, .52, p_.y ) * smoothstep( .070, .11, ax );
      c_ = mix( c_, vec3( .017, .012, .010 ), max( back_, cross_ ) * .86 ); c_ = mix( c_, vec3( .068, .054, .045 ), rings * .55 );
      float bare = 0.; vec2 no = vec2( abs( h_.x ) - .0420, h_.y + .0075 ); no.x += no.y * .45; float nq = sqrt( no.x * no.x * 1.5 + no.y * no.y * .40 + ( h_.z - .378 ) * ( h_.z - .378 ) * .55 ) + m * .0006, lip = h_.y - ( h_.z < .30 ? mix( -.052, -.061, ( h_.z - .26 ) * 25. ) : h_.z < .34 ? mix( -.061, -.0655, ( h_.z - .30 ) * 25. ) : -.066 );
      c_ = mix( c_, vec3( .25, .19, .16 ), head_ * smoothstep( .0195, .0130, nq ) * .75 ); bare = head_ * smoothstep( .0118, .0088, nq ); c_ = mix( c_, vec3( .012, .008, .007 ), bare );
      float mouth = head_ * smoothstep( .0052, .0022, abs( lip ) ) * smoothstep( .268, .285, h_.z ); c_ = mix( c_, vec3( .030, .018, .014 ), mouth * .9 ); bare = max( bare, mouth );
      vec3 eo = vec3( abs( h_.x ), h_.yz ) - vec3( .0745, .0240, .0880 ); float eye_ = length( eo ), rim = head_ * smoothstep( .0285, .0245, eye_ ); c_ = mix( c_, vec3( .020, .013, .010 ), rim ); bare = max( bare, rim ); gloss = rim * .5;
      c_ = mix( c_, c_ * .52, head_ * smoothstep( .012, .003, abs( eo.y - .018 + eo.z * .1 ) ) * smoothstep( .034, .020, abs( eo.z ) ) * .5 );      // fold of the upper lid
      // whiskers are only hinted: dark roots on the pale muzzle
      c_ *= 1. - .22 * head_ * smoothstep( .30, .36, h_.z ) * smoothstep( .74, .80, textureLod( uNoise, p_.zy * 1.9 + p_.x, 0. ).a );
      float grain_ = ( hair.x - .5 ) * mix( 2.4, 3.2, len ) + ( tuft - .5 ) * 1.5 * len; c_ *= clamp( 1. + grain_ * ( 1. - bare ) * ( 1. - .4 * dot( c_, vec3( .33 ) ) ), .42, 1.7 ); hairy = 1. - bare; hair.y *= 1. - bare;
      c_ = mix( c_, c_ * vec3( 1.06, 1., .90 ), .5 );
    } else if ( kind < 1.5 ) {
      gloss = vKind.y; hairy = 0.; float r_ = texture2D( uNoise, vRest.xy * vec2( 2., 9. ) + vRest.z * 3. ).b; c_ *= .78 + .44 * r_;
    } else if ( kind < 2.5 ) { hairy = 0.; c_ = donkeyEye( vKind.yz * 2. - 1., p_.x, seen ); gloss = mix( .4, .95, seen ); }
    else if ( kind < 3.5 ) {
      // the hairs of the mane and the tail are cut out of broad bands: closed at the root, single and pointed towards the tips, gathered in loose locks. From afar a hair is thinner than a pixel, then the band stays closed
      float n_ = floor( vCoat.a * 255. + .5 ), way_ = vKind.y * n_, t_ = vKind.z, lock_ = sin( way_ * .83 + n_ + 1.7 * sin( way_ * .31 ) ), x_ = way_ * 2.7 + lock_ * 1.6 * t_ * t_, far_ = smoothstep( .3, .8, fwidth( x_ ) ), id = floor( x_ ), r1 = fract( sin( id * 12.99 + n_ * 3.7 ) * 43758.5 ), r2 = fract( r1 * 17.3 ), strand_ = texture2D( uNoise, vec2( way_ * .16 + n_ * .37, t_ * .16 + n_ * .21 ) ).b;      // strand_: a few hairs that stick together, still to be seen from some steps away
      float tip = mix( .84 + .10 * lock_ - .34 * r1 * r1 + .10 * r2, 1.02 + .10 * lock_ - .5 * strand_, far_ ), up_ = t_ / tip, w_ = mix( .56, .06, smoothstep( .30, 1., up_ ) );
      if ( up_ > 1. || abs( fract( x_ + ( r2 - .5 ) * .5 * t_ ) - .5 ) > max( w_, .6 * far_ ) ) discard;
      c_ *= mix( .45 + 1.1 * r1, 1., far_ ) * ( .46 + .70 * t_ ) * ( .86 + .14 * lock_ ) * ( .30 + 1.05 * strand_ ); c_ += vec3( .040, .029, .021 ) * smoothstep( .35, .95, t_ ) * mix( r2 * r2 * 1.6, .5, far_ );
    } else { hairy = .6; float l_ = vCoat.a * 255., tw = fract( vKind.y * 2. + vKind.z * l_ * .42 ), s_ = abs( tw - .5 ) * 2.; c_ *= mix( 1.12, .42, smoothstep( .55, 1., s_ ) ) * ( .74 + .5 * texture2D( uNoise, vec2( vKind.y * .6, vKind.z * l_ * .05 ) ).a ); }
    diffuseColor.rgb = c_;`],
  ['fragmentShader', '#include <roughnessmap_fragment>', 'float roughnessFactor = mix( roughness, .10, gloss );'],
  ['fragmentShader', '#include <normal_fragment_maps>', `#include <normal_fragment_maps>
    if ( kind < .5 || kind > 4.5 ) { vec3 sideV = normalize( cross( normal, vec3( .02, 1., .03 ) ) ); normal = normalize( normal + sideV * clamp( hair.y * 3.2, -.42, .42 ) ); }`]
], { ENV_SOAK: '.5', HAIRS: LITE ? 4 : 7, HAIRS_MID: LITE ? '1.5' : '3.' });

// soft shade under the belly and under every hoof
function shadeOf(feet) {
  const m = change(new THREE.MeshBasicMaterial({ color: '#130c0f', transparent: true, depthWrite: false }), 'donkey-shade', { uFeet: feet }, [
    ['vertexShader', '#include <common>', '#include <common>\nvarying vec2 vAt;'], ['vertexShader', '#include <begin_vertex>', '#include <begin_vertex>\n vAt = position.xz;'],
    ['vertexShader', '#include <project_vertex>', '#include <project_vertex>\n mvPosition.xyz *= 1. - .03 / max( length( mvPosition.xyz ), .3 ); gl_Position = projectionMatrix * mvPosition;'],
    ['fragmentShader', '#include <common>', '#include <common>\nuniform vec4 uFeet[4];\nvarying vec2 vAt;'],
    ['fragmentShader', '#include <color_fragment>', `
      float light_ = 1.; for ( int i = 0; i < 4; i ++ ) { vec2 h = ( vAt - uFeet[ i ].xy ) * vec2( 1.1, .85 ); light_ *= 1. - .78 * exp( - dot( h, h ) * mix( 190., 60., uFeet[ i ].z ) ) * ( 1. - .7 * uFeet[ i ].z ); }
      float belly = smoothstep( .62, .0, length( vec2( vAt.x * 1.35, vAt.y - clamp( vAt.y, -.42, .34 ) ) ) ); diffuseColor.a = 1. - light_ * ( 1. - .52 * belly * belly ); if ( diffuseColor.a < .004 ) discard;`]]);
  const o = new THREE.Mesh(new THREE.PlaneGeometry(1.5, 2.3).rotateX(-PI / 2), m); o.position.y = .006; o.raycast = () => {}; o.renderOrder = .1; return o;
}

function unpack(d) {
  const by = s => Uint8Array.from(atob(s), c => c.charCodeAt(0)), n = d.n, g = new THREE.BufferGeometry(), u16 = s => new Uint16Array(by(s).buffer), four = (s, T) => { const a = by(s), o = new Uint8Array(n * 4); for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) o[i * 4 + k] = a[i * 3 + k]; return new THREE.BufferAttribute(new T(o.buffer), 4, true); };
  const p = u16(d.p), P = new Float32Array(n * 3), nn = new Int8Array(by(d.nn).buffer), N = new Float32Array(n * 3); for (let i = 0; i < n * 3; i++) { P[i] = d.o[i % 3] + p[i] * d.q; N[i] = nn[i] / 127; }
  // she walks in a circle, so the wood behind her hangs further in and not straight across: the two ropes bend towards its ends
  for (const i of new Set(u16(d.h))) { const k = i * 3, t = (-.5 - P[k + 2]) / .52; if (t > 0) { const e = min(1, t) ** 1.4, L = P[k] > 0; P[k] += (L ? -.165 : -.194) * e; P[k + 1] += .04 * e; P[k + 2] += (L ? -.113 : .068) * e; } }
  g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(N, 3)); g.setAttribute('aCoat', new THREE.BufferAttribute(by(d.c), 4, true)); g.setAttribute('aKind', four(d.k, Uint8Array)); g.setAttribute('aFlow', four(d.d, Int8Array));
  g.setAttribute('skinIndex', new THREE.BufferAttribute(by(d.j), 4)); g.setAttribute('skinWeight', new THREE.BufferAttribute(by(d.w), 4, true)); return { g, a: u16(d.a), b: u16(d.b), h: u16(d.h) };
}

// legs: fore left, fore right, hind left, hind right. z: where the hoof stands under the body, at: when in the stride it comes down (left hind, left fore, right hind, right fore)
const LEGS = [['fore', 1, .312, .25], ['fore', -1, .312, .75], ['hind', 1, -.478, 0], ['hind', -1, -.478, .5]], STRIDE = 1.02, DOWN = .64, X = .112;
export function donkey({ ground = () => 0 } = {}) {
  const root = Object.assign(new THREE.Group(), { name: 'donkey' }), body = new THREE.Group(), look = { value: new THREE.Vector4() }, breath = { value: 0 }, feet = { value: LEGS.map(l => new THREE.Vector4(l[1] * X, l[2], 0, 0)) }, shade = shadeOf(feet), B = {}, rest = {};
  const hit = new THREE.Mesh(new THREE.BoxGeometry(.75, 1.5, 2), new THREE.MeshBasicMaterial({ visible: false })); hit.position.set(0, .75, .12); root.add(body, shade, hit); root.rotation.order = 'YXZ';
  const put = LEGS.map(() => ({ k: NaN, x0: 0, z0: 0, y0: 0, x1: 0, z1: 0, y1: 0 }));      // where each hoof stands and where it goes next
  let way = () => [0, 0, 0]; const D = { root, hit, s: 0, v: 0, want: 0, get path() { return way; }, set path(f) { way = f; for (const p of put) p.k = NaN; }, graze: 0, look: null, harness: false, chewing: 0, ready: false, at: 0, step: 0, onStep: null }; let mesh = null, gear = null, lod = -1, geo = null;
  file.then(d => { if (!d) return; geo = unpack(d); const bones = d.bones.map(b => Object.assign(new THREE.Bone(), { name: b[0] })); d.bones.forEach(([n, p, x, y, z], i) => { const q = p < 0 ? [0, 0, 0] : d.bones[p].slice(2); bones[i].position.set(x - q[0], y - q[1], z - q[2]); (p < 0 ? body : bones[p]).add(bones[i]); B[n] = bones[i]; rest[n] = [x, y, z]; });
    const sk = new THREE.Skeleton(bones), mat = coat({ uLook: look, uBreath: breath }), all = new THREE.Sphere(new THREE.Vector3(0, .8, .1), 1.7), make = idx => { const g = new THREE.BufferGeometry(); for (const k in geo.g.attributes) g.setAttribute(k, geo.g.attributes[k]); g.setIndex(new THREE.BufferAttribute(idx, 1)); g.boundingSphere = all; const m = new THREE.SkinnedMesh(g, mat); m.boundingSphere = all; body.add(m); m.updateMatrixWorld(true); m.bind(sk, new THREE.Matrix4()); m.bindMode = 'attached'; m.raycast = () => {}; m.castShadow = m.receiveShadow = true; return m; };
    const wasP = root.position.clone(), wasR = root.rotation.y; root.position.set(0, 0, 0); root.rotation.y = 0; root.updateMatrixWorld(true); sk.calculateInverses(); mesh = [make(geo.a), make(geo.b)]; gear = make(geo.h); gear.castShadow = false; root.position.copy(wasP); root.rotation.y = wasR; root.updateMatrixWorld(true); mesh[1].visible = false; D.ready = true; D.parts = { mesh, gear }; });

  // a leg of two bones between b and the fetlock d: angles are measured from straight down, forward is positive
  const ang = (dy, dz) => atan2(dz, -dy), restOf = (a, b) => ang(rest[b][1] - rest[a][1], rest[b][2] - rest[a][2]), long = (a, b) => hypot(rest[b][1] - rest[a][1], rest[b][2] - rest[a][2]);
  const pose = LEGS.map(() => ({ x: 0, y: 0, z: 0, bend: 0, up: 0 }));
  function hoof(i, moving) {      // where hoof i is, seen from the donkey. All of it follows from the way gone
    const [, side, z, at] = LEGS[i], u0 = D.s / STRIDE + at, k = floor(u0), u = u0 - k, o = pose[i], h = root.rotation.y, c = cos(h), s = sin(h), P = put[i];
    const place = n => { const [x, zz, a] = D.path((n - at + DOWN / 2) * STRIDE), ca = cos(a), sa = sin(a), lx = side * X, wx = x + lx * ca + z * sa, wz = zz - lx * sa + z * ca; return [wx, wz]; };
    if (P.k !== k) { P.k = k; [P.x0, P.z0] = place(k); [P.x1, P.z1] = place(k + 1); P.y0 = ground(P.x0, P.z0); P.y1 = ground(P.x1, P.z1); if (D.v > .05 && D.onStep) D.onStep(i); }
    const w = clamp((u - DOWN) / (1 - DOWN), 0, 1), e = w * w * (3 - 2 * w), lift = u > DOWN ? sin(PI * min(1, w * 1.04)) ** 1.3 * moving : 0, wx = P.x0 + (P.x1 - P.x0) * e - root.position.x, wz = P.z0 + (P.z1 - P.z0) * e - root.position.z;
    o.x = wx * c - wz * s; o.z = wx * s + wz * c; o.up = lift; o.y = P.y0 + (P.y1 - P.y0) * e - root.position.y + lift * (i < 2 ? .105 : .085);
    o.bend = (sst(DOWN * .74, DOWN, u) * .52 * (1 - w) + (u > DOWN ? sin(PI * min(1, w * 1.25)) * (w < .8 ? 1 : 0) * .85 - .10 * sin(PI * w) : 0)) * moving; return o;
  }
  function leg(i, o, dy, roll) {
    const [kind, side] = LEGS[i], K = side > 0 ? 'L' : 'R', n = q => kind + q + K, fore = kind === 'fore', A = rest[n('A')], b = rest[n('B')], d = rest[n('D')];
    const x = o.x * cos(roll) + (o.y - dy) * sin(roll), y = -o.x * sin(roll) + (o.y - dy) * cos(roll), toe = LEGS[i][2] - d[2] + .035, cb = cos(o.bend), sb = sin(o.bend);      // the hoof turns about its toe
    const ty = y + d[1] * cb + toe * sb, tz = o.z + .035 - (-d[1] * sb + toe * cb) + 0, a = -(o.z - LEGS[i][2]) * (fore ? .58 : .66) - (o.up || 0) * (fore ? .10 : .22), ca = cos(a), sa = sin(a), by = b[1] - A[1], bz = b[2] - A[2], Y = A[1] + by * ca - bz * sa, Z = A[2] + by * sa + bz * ca;
    const l1 = long(n('B'), n('C')), l2 = long(n('C'), n('D')), dd = clamp(hypot(ty - Y, tz - Z), abs(l1 - l2) + .02, (l1 + l2) * .9995), phi = ang(ty - Y, tz - Z), q = acos(clamp((l1 * l1 + dd * dd - l2 * l2) / (2 * l1 * dd), -1, 1)), t1 = phi + (fore ? q : -q), cy = Y - cos(t1) * l1, cz = Z + sin(t1) * l1, t2 = ang(Y - cos(phi) * dd - cy, Z + sin(phi) * dd - cz);
    const g1 = restOf(n('B'), n('C')) - t1, g2 = restOf(n('C'), n('D')) - t2, out = clamp((x - side * X) / .82, -.3, .3); B[n('A')].rotation.set(a, 0, out); B[n('B')].rotation.x = g1 - a; B[n('C')].rotation.x = g2 - g1; B[n('D')].rotation.x = o.bend - g2; B[n('D')].rotation.z = -out - roll;
  }
  let yaw = 0, pitch = 0, tilt = 0, eat = 0, walk = 0, chew = 0, ear = 0, shut = 0, idleLeg = 0, eyeX = 0, bend = 0;
  D.update = (dt, tt, far) => {
    dt = min(dt, .1); const t = CALM ? tt * .5 : tt; D.v += clamp(D.want - D.v, -.9 * dt, .55 * dt); D.s += D.v * dt; const [x, z, h] = D.path(D.s); root.position.x = x; root.position.z = z; root.rotation.y = h; walk = near(walk, clamp(D.v / .35, 0, 1), 6, dt); if (D.v < .002 && D.want <= 0) D.v = 0; if (!mesh || !root.visible) return;
    const lo = far > (LITE ? 9 : 16) ? 1 : 0; if (lo !== lod) { lod = lo; mesh[0].visible = !lo; mesh[1].visible = !!lo; } gear.visible = D.harness && far < 45; shade.visible = far < 40; if (far > 60 && D.v === 0) return;
    let fy = 0; for (let i = 0; i < 4; i++) { hoof(i, walk); fy += (pose[i].y - pose[i].up * (i < 2 ? .105 : .085)) / 4; feet.value[i].set(pose[i].x, pose[i].z - .02, pose[i].up, 0); }
    const f = D.s / STRIDE * PI * 2, quiet = 1 - walk, idle = quiet * (1 - eat), dy = fy - .012 * walk + .009 * walk * cos(2 * f + .6), roll = .020 * walk * sin(f + .4) + sin(t * .31) * .006 * quiet; body.position.y = dy; body.rotation.z = roll; breath.value = sin(t * 1.55) * .0065 + sin(t * 3.4) * .002 * walk;
    // when she stands for long she rests one hind leg on the tip of its hoof
    const lazy = idle * (hash(floor(t / 17), 4) > .35 ? sst(0, .12, (t / 17) % 1) * sst(1, .9, (t / 17) % 1) : 0), which = hash(floor(t / 17), 5) > .5 ? 2 : 3; idleLeg = near(idleLeg, lazy, 3, dt);
    for (let i = 0; i < 4; i++) { const o = pose[i]; if (i === which && idleLeg > .01) { o.bend += .55 * idleLeg; o.z += .045 * idleLeg; } leg(i, o, dy, roll); }
    B.hips.rotation.set(0, .018 * walk * sin(f), 0); B.chest.rotation.set(0, -.018 * walk * sin(f), 0);
    // whom she looks at, seen from her
    let at = 0, up = 0, care = 0; if (D.look) { const dx = D.look.x - x, dz = D.look.z - z, c = cos(h), s = sin(h), d = hypot(dx, dz); at = atan2(dx * c - dz * s, dx * s + dz * c); care = sst(9, 5, d) * sst(2.7, 2.2, abs(at)); up = -atan2((D.look.y || 1.5) - 1.3, max(d, .8)); }
    const g = floor(t / 4.1), wander = (hash(g, 1) - .5) * 1.1 * idle, busy = hash(floor(t / 6.7), 3) > .8 ? .15 : 1; care *= busy * (1 - eat * .9);
    eat = near(eat, D.graze * quiet, 2.2, dt); const meal = (t / 9.3) % 1, down = eat * sst(0, .1, meal) * sst(.84, .74, meal), tug = pulse(t, 1.7, .32, 5) * down;
    yaw = near(yaw, clamp(at, -1.5, 1.5) * care * (1 - .45 * walk) + wander * (1 - care) + (D.turn || 0) * walk, 2.6, dt); pitch = near(pitch, clamp(up, -.5, .35) * care + (hash(g, 2) - .4) * .22 * idle * (1 - care), 2.6, dt); tilt = near(tilt, care * idle * sst(.72, .78, (t / 11) % 1) * .22, 4, dt);
    const nod = walk * .050 * sin(2 * f + 2.4), br = sin(t * 1.55) * .010 * quiet, low = .10 * walk + .05 * idle * sin(t * .23);
    B.neck1.rotation.set(1.10 * down + low + pitch * .25 + nod + br - tug * .07, yaw * .30, 0); B.neck2.rotation.set(.86 * down + pitch * .2 + nod * .5 - tug * .08, yaw * .34, tilt * .3);
    chew = near(chew, max(D.chewing, eat * (1 - down), pulse(t, 23, 6, 41) * idle > .2 ? .7 : 0), 5, dt); const ch = t * 6.2, a = sin(ch), open = .5 + .5 * cos(ch);
    B.head.rotation.set(-.52 * down + pitch * .5 - nod * 1.2 - tug * .12 + chew * a * .010, yaw * .40, tilt * .7); B.jaw.rotation.set(chew * (.02 + .10 * open) + down * (.05 + .06 * sin(t * 8.3)), chew * a * .09, 0);
    // ears: each for itself. To whom she listens they turn forward, on the way one of them stays behind
    ear = near(ear, care * .9 - walk * .15 - down * .35, 4, dt); const fl = pulse(t, 4.7, .3, 7), fr = pulse(t, 5.9, .3, 8), ol = (hash(floor(t / 3.3), 11) - .5) * (1 - care), or = (hash(floor(t / 3.9 + .4), 12) - .5) * (1 - care); D.el = near(D.el || 0, ol, 5, dt); D.er = near(D.er || 0, or, 5, dt);
    B.earL.rotation.set(.16 * ear - .20 * (1 - max(ear, 0)) + D.el * .5 + sin(t * 41) * .10 * fl + nod * 1.6, .35 * (1 - ear) + D.el * .9, -.10 - .16 * (1 - max(ear, 0)) - fl * .22 + D.el * .16); B.earR.rotation.set(.16 * ear - .20 * (1 - max(ear, 0)) + D.er * .5 + sin(t * 39) * .10 * fr + nod * 1.6, -.35 * (1 - ear) - D.er * .9, .10 + .16 * (1 - max(ear, 0)) + fr * .22 - D.er * .16);
    const wag = pulse(t, 5.3, 1.7, 12), sw = sin(t * 5.2); B.tail1.rotation.set(-.06 * walk, 0, sw * .26 * wag + .05 * walk * sin(f)); B.tail2.rotation.set(-.04 * walk, 0, sin(t * 5.2 - .8) * .5 * wag + .07 * walk * sin(f - .7)); B.tail3.rotation.set(0, 0, sin(t * 5.2 - 1.6) * .6 * wag + .06 * walk * sin(f - 1.4) + (ENV.wind || 0) * .06 * sin(ENV.windT * 1.7));
    const bl = pulse(t, 4.4, .24, 14); shut = near(shut, .10 + .16 * idle * (1 - care), 3, dt); eyeX = near(eyeX, clamp(at - yaw, -.5, .5) * care * .25, 6, dt); look.value.set(eyeX * (at > 0 ? -1 : 1) * .5, .02, clamp(shut + bl * 1.3, 0, 1), clamp(shut + bl * 1.3, 0, 1));
  };
  D.head = v => B.head ? B.head.getWorldPosition(v) : v.copy(root.position).setY(root.position.y + 1.3); return D;
}
