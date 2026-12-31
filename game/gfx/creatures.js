// The two animals of the story: the goat at the watchtower and the Keeper, the giant lizard in the cave.
// Both are skinned models that are moved bone by bone from here, there are no recorded clips. Without the model files simple figures take their place.
import * as THREE from '../lib/three.js';
import { ENV, GROUND } from './core.js';

const CALM = matchMedia('(prefers-reduced-motion: reduce)').matches;
const { sin, cos, abs, exp, floor, min, max, PI, atan2, hypot } = Math;
const clamp = (x, a, b) => max(a, min(b, x)), sst = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const hash = (i, s) => { const x = sin(i * 127.1 + s * 311.7) * 43758.5453; return x - floor(x); };              // 0..1, always the same for the same numbers
const near = (now, want, speed, dt) => now + (want - now) * (1 - exp(-speed * dt));                              // soft approach, the same at every frame rate
const pulse = (t, every, len, seed) => { const k = floor(t / every), x = (t - k * every - hash(k, seed) * (every - len)) / len; return x > 0 && x < 1 ? sin(x * PI) : 0; };   // one short movement at a random moment of every period

// bones and skinned meshes of a packed model, or null when the file is missing or empty
function rigOf(glb) {
  const r = { scene: glb?.scene, b: {}, skins: [] }; r.scene?.traverse(o => { if (o.isBone) r.b[o.name] = o; if (o.isSkinnedMesh) r.skins.push(o); }); if (!r.skins.length) return null;
  for (const m of r.skins) { m.skeleton = r.skins[0].skeleton; m.raycast = () => {}; m.castShadow = m.receiveShadow = true; m.onBeforeRender = () => { r.seen = 0; }; }
  r.seen = 99; return r;
}
// taps are tested against a simple box, not against thousands of moving triangles
const hitBox = (w, h, l, x, y, z) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, l), new THREE.MeshBasicMaterial({ visible: false })); m.position.set(x, y, z); return m; };
const change = (m, key, uniforms, edits, defines) => { Object.assign(m.defines ??= {}, defines); m.onBeforeCompile = s => { Object.assign(s.uniforms, uniforms); for (const [part, from, to] of edits) { if (!s[part].includes(from)) console.warn('creatures: not found in the shader', from.slice(0, 50)); s[part] = s[part].replace(from, to); } }; m.customProgramCacheKey = () => key; return m; };

/* ================= goat ================= */
// second texture coordinate of the goat: x says what a point is. 0 skin and coat | .5 lock of hair, y = 0 root .. 1 tip | .6 twig | .95 ear | 3..5 left eye, -5..-3 right eye (x forward, y up, 1 = 112 degrees from the middle)
const COAT_V = `
attribute vec2 uv1;
varying vec2 vKind;
`;
const COAT_SWAY = `#include <skinning_vertex>
  vKind = uv1 * 16. - 8.;
  if ( vKind.x > .4 && vKind.x < .7 ) {     // tips of the hair move in the wind
    float a = E_WINDT * 2.6 + position.x * .0056 + position.z * .0088 + position.y * .0072, k = vKind.y * vKind.y * ( .010 + .030 * E_WIND + .030 * E_GUST );
    transformed += vec3( sin( a ), sin( a * 1.7 + 1. ) * .35, cos( a * .8 ) ) * k;
  }`;
const COAT_F = `
varying vec2 vKind;
uniform vec4 uLook;      // where the pupils look (x, y) | how far each lid is closed (left, right)
uniform float uLevel;    // tilt of the head: the bar shaped pupils of goats always stay level
vec3 goatEye( vec2 e, float left, out float open ) {
  float corner = pow( max( 1. - e.x * e.x / .72, 0. ), .6 ), shut = left > 0. ? uLook.z : uLook.w;
  float top = mix( left > 0. ? .36 : .62, -.44, shut ) * corner, low = -.50 * corner;
  open = smoothstep( -.035, .035, top - e.y ) * smoothstep( -.035, .035, e.y - low );
  vec2 q = e - uLook.xy; q = vec2( q.x * cos( uLevel ) + q.y * sin( uLevel ), q.y * cos( uLevel ) - q.x * sin( uLevel ) );
  float r = length( q ), a = atan( q.y, q.x );
  float ray = .5 + .5 * sin( a * 23. + sin( a * 7. ) * 2. );
  vec3 iris = mix( vec3( .95, .50, .07 ), vec3( .62, .22, .022 ), smoothstep( .25, .66, r ) ) * ( .80 + .30 * ray * smoothstep( .2, .5, r ) );
  iris = mix( iris, vec3( .045, .018, .01 ), smoothstep( .58, .70, r ) );
  vec2 b = abs( q ) - vec2( .30, .055 ); float bar = length( max( b, 0. ) ) - .085;
  vec3 c = mix( iris, vec3( .004, .003, .003 ), smoothstep( .03, -.03, bar ) );
  c *= 1. - .55 * smoothstep( .30, .0, top - e.y );                       // the upper lid shades the eye
  c += vec3( 1.5, 1.4, 1.25 ) * smoothstep( .105, .055, length( e - uLook.xy * .5 - vec2( .17, .20 ) ) ) * open;    // spot of light that makes it alive
  float edge = min( abs( e.y - top ), abs( e.y - low ) );
  vec3 lid = mix( vec3( .030, .014, .009 ), vec3( .13, .055, .026 ), smoothstep( .02, .16, edge ) );
  return mix( lid, c, open );
}
`;
const COAT_LIGHT = `#include <lights_physical_pars_fragment>
void RE_Direct_Coat( const in IncidentLight L, const in vec3 P, const in vec3 N, const in vec3 V, const in vec3 Nc, const in PhysicalMaterial M, inout ReflectedLight R ) {
  RE_Direct_Physical( L, P, N, V, Nc, M, R );
  float nl = dot( N, L.direction ), edge = 1. - saturate( dot( N, V ) ), back = saturate( - dot( V, L.direction ) );
  float hair = step( abs( vKind.x ), 2. ) * step( M.roughness, .97 ) ;
  // hair: light creeps around the edge, and the low sun behind the animal draws a bright line
  R.directDiffuse += L.color * M.diffuseColor * RECIPROCAL_PI * max( ( nl + .4 ) / 1.4 - saturate( nl ), 0. ) * .75 * hair;
  R.directSpecular += L.color * ( M.diffuseColor * .65 + .10 ) * edge * edge * edge * ( .05 + .34 * back * back ) * smoothstep( -.55, .25, nl ) * hair;
  // ears: the sun shines through the skin
  float ear = step( .8, vKind.x ) * step( vKind.x, 1.2 );
  R.directDiffuse += L.color * vec3( .62, .17, .085 ) * RECIPROCAL_PI * saturate( - nl ) * 1.15 * ear;
}
#undef RE_Direct
#define RE_Direct RE_Direct_Coat
`;

// soft shade under the hooves and the belly. It lies on the four measured heights of the ground and is drawn 5 cm nearer to the camera, so that small bumps do not cut it
function hoofShade(soil, dark) {
  const m = change(new THREE.MeshBasicMaterial({ color: '#170d12', transparent: true, depthWrite: false }), 'goat-shade', { uSoil: soil, uDark: dark }, [
    ['vertexShader', '#include <common>', '#include <common>\nuniform vec4 uSoil;\nvarying vec2 vAt;'],
    ['vertexShader', '#include <begin_vertex>', `#include <begin_vertex>
      vAt = position.xz; vec2 k = clamp( vec2( .112 - vAt.x, .28 - vAt.y ) / vec2( .224, .62 ), vec2( -1. ), vec2( 2. ) );
      transformed.y = mix( mix( uSoil.x, uSoil.y, k.x ), mix( uSoil.z, uSoil.w, k.x ), k.y ) + .01;`],
    ['vertexShader', '#include <project_vertex>', '#include <project_vertex>\n mvPosition.xyz *= 1. - .05 / max( length( mvPosition.xyz ), .3 ); gl_Position = projectionMatrix * mvPosition;'],
    ['fragmentShader', '#include <common>', '#include <common>\nuniform float uDark;\nvarying vec2 vAt;'],
    ['fragmentShader', '#include <color_fragment>', `
      vec2 h = vec2( abs( vAt.x ) - .112, vAt.y > -.03 ? vAt.y - .29 : vAt.y + .35 ), b = vec2( vAt.x, vAt.y - clamp( vAt.y, -.34, .30 ) );
      float hoof = exp( - dot( h, h ) * 170. ), belly = smoothstep( .52, .0, length( b * vec2( 1.15, 1. ) ) );
      diffuseColor.a = uDark * ( 1. - ( 1. - .80 * hoof ) * ( 1. - .50 * belly * belly ) );`]
  ]);
  const o = new THREE.Mesh(new THREE.PlaneGeometry(1.4, 1.9, 5, 7).rotateX(-PI / 2), m); o.raycast = () => {}; o.frustumCulled = false; o.renderOrder = 1; return o;
}

export function makeGoat({ GLB, std, mesh }) {
  const rig = rigOf(GLB.goat); if (!rig) return plainGoat({ std, mesh });
  const root = Object.assign(new THREE.Group(), { name: 'goat_root' }), body = rig.scene, B = rig.b, look = { value: new THREE.Vector4() }, level = { value: 0 }, floor4 = { value: new THREE.Vector4() }, dark = { value: 0 }, shade = hoofShade(floor4, dark); root.add(body, shade, hitBox(.75, 1.5, 1.7, 0, .75, .15));
  const src = rig.skins[0].material, mat = change(new THREE.MeshStandardMaterial({ map: src.map, normalMap: src.normalMap, vertexColors: true, roughness: .95, metalness: 0, envMapIntensity: .75 }), 'goat', { uLook: look, uLevel: level }, [
    ['vertexShader', '#include <common>', '#include <common>' + COAT_V], ['vertexShader', '#include <skinning_vertex>', COAT_SWAY],
    ['fragmentShader', '#include <common>', '#include <common>' + COAT_F], ['fragmentShader', '#include <lights_physical_pars_fragment>', COAT_LIGHT],
    ['fragmentShader', '#include <color_fragment>', `
      float gloss = 1. - vColor.a, isEye = step( 2., abs( vKind.x ) ), seen = 0.; diffuseColor.rgb *= vColor.rgb;
      float lum = dot( diffuseColor.rgb, vec3( .30, .60, .10 ) ); diffuseColor.rgb = mix( diffuseColor.rgb, lum * vec3( 1.30, 1., .68 ), .38 ) * ( 1. + .38 * smoothstep( .30, .08, lum ) );      // brown fur stays brown in the violet evening light and does not turn red
      if ( isEye > .5 ) { diffuseColor.rgb = goatEye( vec2( vKind.x - 4. * sign( vKind.x ), vKind.y ), vKind.x, seen ); gloss = mix( .25, .93, seen ); }`],
    ['fragmentShader', '#include <roughnessmap_fragment>', 'float roughnessFactor = mix( roughness, .10, gloss );'],
    ['fragmentShader', '#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n if ( isEye > .5 ) normal = nonPerturbedNormal;']
  ], { ENV_SOAK: '.55' });
  if (mat.map) mat.map.anisotropy = 4;
  for (const m of rig.skins) { m.material = mat; m.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, .8, .15), 1.5); m.castShadow = m === rig.skins[0]; }

  // the ground one can see differs a little from the height the path is computed with: every foot looks for its own
  const ray = new THREE.Raycaster(), from = new THREE.Vector3(), down1 = new THREE.Vector3(0, -1, 0), FEET = [[.112, .28], [-.112, .28], [.112, -.34], [-.112, -.34]], soil = [0, 0, 0, 0], hits = []; let foot = 0, wait = 0, lift = 0, lean = 0, bank = 0;
  function feel(dt, fast) {
    if ((wait -= dt) > 0) return; wait = fast ? .05 : .4; const [x, z] = FEET[foot % 4], c = cos(root.rotation.y), s = sin(root.rotation.y);
    from.set(root.position.x + x * c + z * s, root.position.y + 3, root.position.z - x * s + z * c); ray.set(from, down1); ray.far = 6; hits.length = 0; for (const m of GROUND) if (m.visible) ray.intersectObject(m, false, hits);
    if (hits.length) { let y = -9; for (const h of hits) if (abs(h.point.y - root.position.y) < 1) y = max(y, h.point.y); if (y > -9) soil[foot % 4] = y; } foot++;
  }
  let walk = 0, eat = 0, yaw = 0, pitch = 0, tilt = 0, chew = 1, shutL = 0, ear = 0, wasTall = 0, lag = 0;
  function update(dt, tt, { walking, eating }) {
    if (++rig.seen > 40 && (walking ? walk > .99 : walk < .01) && (eating ? eat > .99 : eat < .01)) return;      // nobody looks: stand still
    dt = min(dt, .1); const t = CALM ? tt * .5 : tt;
    if (foot < 4) for (let i = 0; i < 4; i++) { wait = 0; soil[i] = root.position.y; feel(0, false); } else feel(dt, walking);
    walk = near(walk, walking ? 1 : 0, 9, dt); eat = near(eat, eating ? 1 : 0, 2.6, dt); const rest = 1 - walk, idle = rest * (1 - eat);
    // where the visitor stands, seen from the goat
    const G = ENV.cat, who = G && hypot(G[0] - root.position.x, G[2] - root.position.z) < 6 && hash(floor(t / 6.1), 9) < .4 ? G : ENV.you;      // or the black cat, who stares back
    const dx = who[0] - root.position.x, dz = who[2] - root.position.z, d = hypot(dx, dz), c = cos(root.rotation.y), s = sin(root.rotation.y), at = atan2(dx * c - dz * s, dx * s + dz * c);
    const care = sst(12, 7, d), bored = hash(floor(t / 5.3), 3) > .74 ? 1 : 0;            // somebody is near: it stares at him, most of the time
    // eating: head down, tear, head up, chew and look at the visitor
    const meal = (t / 7.8) % 1, down = eat * sst(0, .09, meal) * sst(.70, .60, meal), tug = pulse(t, 1.9, .30, 5) * down;
    const g = floor(t / 3.4 + .35), wy = (hash(g, 1) - .5) * 1.8, wp = (hash(g, 2) - .45) * .45, stare = care * (1 - bored) * (1 - down) * rest;
    const wantYaw = wy * (1 - stare) * rest * (1 - down) + clamp(at, -1.75, 1.75) * stare, wantPitch = wp * (1 - stare) + clamp(-atan2(1.62 - 1.12, max(d, .8)), -.5, 0) * stare;
    // while it stares it forgets to chew, now and then, and puts its head to one side
    const puzzled = stare * sst(.80, .84, (t / 8.6) % 1), wantChew = (1 - puzzled) * (1 - down) * rest * (eat > .5 || hash(floor(t / 6.1), 9) < .82 ? 1 : 0);
    yaw = near(yaw, wantYaw, 5.5, dt); pitch = near(pitch, wantPitch * (1 - down) * rest, 5, dt); tilt = near(tilt, puzzled * .34 + stare * .07 * sin(t * .6), 6, dt); chew = near(chew, wantChew, 9, dt);
    const ch = t * 8.6, breath = sin(t * 2.1) * rest;

    // bounding gait: rises and lands together with the hops of the path
    const p = tt * 9, up = abs(sin(p)), v = cos(p) * (sin(p) < 0 ? -1 : 1);                 // height 0..1 | rising 1 .. landing -1
    const hop = walk > .01 ? abs(sin(tt * 9)) * .16 * (walking ? 1 : 0) : 0, base = root.position.y - hop, q0 = soil[0] - base, q1 = soil[1] - base, q2 = soil[2] - base, q3 = soil[3] - base, k1 = foot < 6 ? 1 : 1 - exp(-10 * dt);
    floor4.value.set(q0 - hop, q1 - hop, q2 - hop, q3 - hop); dark.value = rest * rest; shade.visible = rest > .05;
    lift += (clamp((q0 + q1 + q2 + q3) / 4, -.4, .4) - lift) * k1; lean += (clamp((q2 + q3 - q0 - q1) / 1.24, -.4, .4) - lean) * k1; bank += (clamp((q0 + q2 - q1 - q3) / .448, -.3, .3) * .6 - bank) * k1;
    body.position.y = lift + up * .10 * walk; body.rotation.set(-v * .17 * walk + lean, 0, bank);
    const roll = sin(t * .43) * .012 * idle; B.hips.rotation.set((.06 * down) + (.10 - .20 * up) * walk, 0, roll); B.chest.rotation.set(.20 * down + (.14 * up - .06) * walk + breath * .006, sin(t * .31) * .03 * idle, 0);
    // a stamp of the foot when it is watched for too long
    const stamp = pulse(t, 12.7, .62, 21) * stare;
    for (let i = 0; i < 2; i++) { const L = i ? 'R' : 'L', q = i ? -1 : 1, o = q * .10, fold = up * up;
      const lift = i ? 0 : stamp, fa = B['foreA' + L], ha = B['hindA' + L];
      fa.rotation.set((.62 * v - .15 * fold + o) * walk - .55 * lift - .26 * down - q * .10 * down, 0, -roll + q * .05 * down);
      B['foreB' + L].rotation.x = (1.55 * fold * max(0, 1 - max(0, -v) * .8)) * walk + 1.15 * lift + (i ? .16 : .02) * down; B['foreC' + L].rotation.x = (.7 * fold - .25 * (1 - fold)) * walk + .45 * lift - .08 * down;
      ha.rotation.set((.72 * v + .20 * fold - .10 - o) * walk - .06 * down, 0, -roll); B['hindB' + L].rotation.x = (.75 * fold * (v < 0 ? 1 : .35) + .05) * walk; B['hindC' + L].rotation.x = (-.95 * fold * (v < 0 ? 1 : .45) - .05) * walk; B['hindD' + L].rotation.x = .5 * fold * walk; }

    // neck and head
    const gx = eat * down, bob = -v * .14 * walk;
    B.neck1.rotation.set(1.22 * gx - .10 * walk + pitch * .25 + breath * .012 + bob * .5 - tug * .10, yaw * .30, 0); B.neck2.rotation.set(.52 * gx + .06 * walk + pitch * .25 + bob * .5 - tug * .12, yaw * .32, tilt * .3);
    B.head.rotation.set(-.20 * gx + pitch * .5 + bob + sin(t * 10.7) * .035 * gx - tug * .20 + chew * sin(ch) * .012, yaw * .38, tilt * .7 + chew * sin(ch * .5) * .012);
    // jaw: grinds sideways, like goats do
    const a = sin(ch), open = .5 + .5 * cos(ch); B.jaw.rotation.set(chew * (.03 + .15 * open) + gx * (.10 + .10 * sin(t * 10.7)) + pulse(t, 17, 1.1, 31) * .28 * idle * (1 - chew), chew * a * .17, chew * a * .05);
    B.sprig.rotation.set(chew * sin(ch + 1) * .24 + sin(t * 1.7) * .05, chew * a * .22, chew * cos(ch + .6) * .20 + walk * v * .3);
    const tall = B.head.rotation.x + B.neck1.rotation.x + B.neck2.rotation.x; lag = near(lag, clamp((tall - wasTall) / max(dt, .004) * .10, -.5, .5), 8, dt); wasTall = tall;
    B.beard.rotation.set(-lag - tall * .55 + sin(ENV.windT * 1.9) * (.06 + .16 * ENV.wind) - v * .35 * walk, 0, chew * a * .16 + sin(ENV.windT * 1.3 + 1) * (.05 + .16 * ENV.wind));

    // ears: forward when it listens, back when it runs, flicks against the flies
    ear = near(ear, stare * .38 - walk * .60 - .2 * gx, 6, dt); const fl = pulse(t, 3.1, .26, 7), fr = pulse(t, 4.3, .26, 8), flap = v * .5 * walk;
    B.earL.rotation.set(sin(t * 38) * .10 * fl, -ear - fl * .55, .10 * stare - .10 + puzzled * .25 + fl * .35 - flap + sin(t * .9) * .05); B.earR.rotation.set(-sin(t * 36) * .10 * fr, ear + fr * .55, -.10 * stare + .10 + puzzled * .35 - fr * .35 + flap - sin(t * .8 + 2) * .05);
    const wag = max(pulse(t, 6.7, 1.3, 12), stare * pulse(t, 5.1, 1.5, 13)); B.tail1.rotation.set(-.30 * walk + sin(t * .7) * .06, sin(t * 19) * .50 * wag, 0); B.tail2.rotation.set(-.35 * walk - v * .4 * walk, sin(t * 19 - .8) * .55 * wag, 0);

    // eyes: blink together, sometimes only one of them
    const blink = pulse(t, 3.9, .17, 41), wink = stare * pulse(t, 11.3, .42, 43); shutL = max(blink, min(1, wink * 1.6)); const half = .22 * (1 - stare) * idle + .12 * bored * idle;
    look.value.set(.13 * stare + .05 * sin(floor(t / 1.7) * 2.3), -.03 - .06 * gx + pitch * .1, max(shutL, half), max(blink, half * .6 - .10 * puzzled)); level.value = clamp(tall + body.rotation.x + B.chest.rotation.x, -.7, .9);
  }
  update(.016, 0, {}); return { root, head: B.head, update };
}

/* ================= Keeper ================= */
// strong lights close to the skin (the glow of the door is right above its back) are held back, so that the colours survive
const SKIN_LIGHT = `#include <lights_physical_pars_fragment>
float gThin;        // 1 = light shines through (moss)
vec3 gUp;           // up, in the space of the camera
void RE_Direct_Skin( const in IncidentLight L, const in vec3 P, const in vec3 N, const in vec3 V, const in vec3 Nc, const in PhysicalMaterial M, inout ReflectedLight R ) {
  IncidentLight S = L; S.color /= 1. + max( L.color.r, max( L.color.g, L.color.b ) ) * .16;
  RE_Direct_Physical( S, P, N, V, Nc, M, R );
  float nl = dot( N, S.direction ), edge = 1. - saturate( dot( N, V ) ); vec3 paint = M.diffuseColor * RECIPROCAL_PI;
  // light that creeps around the body, light that comes back from the floor, and a cool shimmer of the scales at a flat angle
  R.directDiffuse += S.color * paint * ( max( ( nl + .35 ) / 1.35 - saturate( nl ), 0. ) * .6 + gThin * ( .14 + .42 * saturate( - nl ) ) );
  R.indirectDiffuse += S.color * paint * vec3( 1., .78, .50 ) * ( .62 - .50 * dot( N, gUp ) ) * .50;
  R.directSpecular += S.color * mix( vec3( .10, .75, .70 ), vec3( .45, .35, .95 ), edge ) * edge * edge * saturate( nl + .25 ) * .055 * ( 1. - M.roughness );
}
#undef RE_Direct
#define RE_Direct RE_Direct_Skin
`;
// the light behind it would leave the face dark: the visitor's side always gets a warm glow, stronger from far away
const SKIN_END = `#include <lights_fragment_end>
  float face = saturate( dot( normal, normalize( normalize( vViewPosition ) + vec3( -.45, .20, 0. ) ) ) * .75 + .25 );
  reflectedLight.indirectDiffuse += material.diffuseColor * RECIPROCAL_PI * vec3( 1., .77, .52 ) * face * face * mix( 1.1, 2.0, smoothstep( 3., 9., length( vViewPosition ) ) );`;
const SKIN_BEGIN = 'gUp = normalize( ( viewMatrix * vec4( 0., 1., 0., 0. ) ).xyz );\n#include <lights_fragment_begin>';
// second texture coordinate of the head: x 0 skin, stone, claws | .5 moss, y = 0 root .. 1 tip | 3..5 left eye, -5..-3 right eye
const HEAD_V = `
attribute vec2 uv1;
varying vec2 vKind;
varying vec4 vRest;      // place on the resting animal in metres | how much this skin looks up
uniform vec4 uRest;
`;
const HEAD_SWAY = `#include <skinning_vertex>
  vKind = uv1 * 16. - 8.; vRest = vec4( position * uRest.w + uRest.xyz, objectNormal.y );
  if ( vKind.x > .4 && vKind.x < .7 ) { float a = E_TIME * 1.1 + position.x * .0072 + position.z * .0056; transformed += vec3( sin( a ), 0., cos( a * .83 ) ) * vKind.y * vKind.y * .018; }`;
const HEAD_F = `
varying vec2 vKind;
varying vec4 vRest;
uniform vec4 uLook;      // where the pupils look (x, y) | how far the lids are closed (left, right)
uniform vec2 uIris;      // size of the pupil | glow
vec3 oldEye( vec2 e, float left, out float open ) {
  float corner = pow( max( 1. - e.x * e.x / .36, 0. ), .55 ), shut = left > 0. ? uLook.z : uLook.w;
  float top = mix( .235, -.06, shut ) * corner, low = mix( -.36, -.08, shut ) * corner;       // lizards close their eyes from below
  open = smoothstep( -.020, .020, top - e.y ) * smoothstep( -.020, .020, e.y - low );
  vec2 q = e - uLook.xy; float r = length( q ), a = atan( q.y, q.x );
  float ray = .5 + .5 * sin( a * 31. + sin( a * 9. ) * 2.2 + r * 14. ), fleck = .5 + .5 * sin( a * 13. + r * 60. );
  vec3 iris = mix( vec3( 1.0, .52, .075 ), vec3( .66, .20, .018 ), smoothstep( .14, .36, r ) ); iris *= .62 + .55 * ray * smoothstep( .10, .30, r ) + .20 * fleck;
  iris = mix( iris, vec3( 1., .80, .34 ), smoothstep( .035, .0, abs( r - uIris.x - .035 ) ) * .75 );        // gold ring around the pupil
  iris = mix( iris, vec3( .035, .020, .012 ), smoothstep( .34, .43, r ) );
  vec3 c = mix( iris, vec3( .004, .004, .005 ), smoothstep( uIris.x + .018, uIris.x - .018, r ) );
  c *= 1. - .65 * smoothstep( .22, .0, top - e.y );
  c += vec3( 1.7, 1.45, 1.1 ) * smoothstep( .070, .035, length( e - uLook.xy * .4 - vec2( .10, .11 ) ) ) * open + vec3( .25, .5, .55 ) * smoothstep( .10, .02, length( e - vec2( -.13, -.15 ) ) ) * open;
  float edge = min( abs( e.y - top ), abs( e.y - low ) ), fold = .5 + .5 * sin( edge * 95. );
  vec3 lid = mix( vec3( .035, .030, .014 ), vec3( .17, .17, .065 ), smoothstep( .01, .07, edge ) ) * ( .60 + .45 * fold );
  return mix( lid, c, open );
}
`;
// body: overlapping scales. uv counts scales across and rows along the body, every scale takes one colour from a small map
const BODY_V = `
attribute vec2 uv1;
varying vec4 vScale;     // scales across, rows | scales in half a ring | how clear the scales are
varying vec4 vRest;
uniform vec4 uRest;
uniform vec2 uRows;      // rows of scales in the whole map | size of one step of uv
`;
const BODY_F = `
varying vec4 vScale;
varying vec4 vRest;
uniform vec2 uRows;
float scaleTop( vec2 d ) { vec2 q = abs( d ) / vec2( .545, .635 ); float s = pow( q.x + 1e-4, 2.5 ) + pow( q.y + 1e-4, 2.2 ); return s < 1. ? .62 * sqrt( 1. - s ) - .41 * d.y : - s; }
vec3 scaleMap( vec2 p ) { float a = abs( mod( p.x / vScale.z + 1., 2. ) - 1. ); return textureLod( map, vec2( p.y / uRows.x, a ), 0. ).rgb; }
`;
const BODY_COLOR = `
  vec2 at = vScale.xy, a0 = at - vec2( .25, .4 ), R0 = vec2( 1., 1.5 ), H0 = vec2( .5, .75 );
  vec2 c1 = floor( a0 / R0 + .5 ) * R0, c2 = floor( ( a0 - H0 ) / R0 + .5 ) * R0 + H0;
  vec2 mid = ( scaleTop( a0 - c1 ) > scaleTop( a0 - c2 ) ? c1 : c2 );
  float px = max( length( dFdx( at ) ), length( dFdy( at ) ) ), blur = smoothstep( .30, .75, px ), clear = vScale.w * ( 1. - .85 * blur );
  vec3 relief = texture2D( normalMap, vec2( at.x / 8., at.y / 7.5 ) ).xyz;
  // along the belly lie broad plates in curved rows, the widest in the middle, as wall lizards have them
  float side = at.x - vScale.z * sign( at.x ), s = abs( side ), plate = step( 20., vScale.z ) * step( s, 7.2 );
  if ( plate > .5 ) {
    vec2 wob = textureLod( uNoise, vRest.xy * vec2( .30, .24 ) + .13, 2. ).rg - .5; s = clamp( s + wob.x * .7, 0., 7.19 );
    vec2 col = s < 2.9 ? vec2( 0., 2.9 ) : s < 5.3 ? vec2( 2.9, 2.4 ) : vec2( 5.3, 1.9 ); float y = ( at.y - s * s * .022 + wob.y * .5 ) / 1.6, row = floor( y );
    vec2 d = vec2( ( s - col.x ) / col.y, y - row ) * 2. - 1., q = abs( d ); q *= q * q * q; float rim = pow( q.x + q.y, .25 );
    mid = vec2( ( col.x + col.y * .5 ) * sign( side ) + vScale.z * sign( at.x ), ( row + .5 ) * 1.6 + s * s * .022 ) - vec2( .25, .4 );
    float edge = smoothstep( .66, 1., rim ); relief = vec3( .5 + vec2( d.x * sign( side ) * .30 * edge, ( d.y < 0. ? - .32 : .10 ) * edge * q.y ), 1. - ( .92 - .45 * smoothstep( .10, .40, px ) ) * smoothstep( ( d.y > 0. ? .80 : .92 ) - min( px, .4 ), 1.04, rim ) );        // far away the lines get wide and soft, thin ones would flicker
  }
  float ring = floor( vScale.z * 2. + .5 ); vec2 key = floor( vec2( mod( mid.x + .25, ring ) * 2., mid.y * 4. + .5 ) );        // number of the scale. The ring closes at the belly
  vec3 id = fract( sin( vec3( dot( key, vec2( 12.99, 78.23 ) ), dot( key, vec2( 39.35, 11.14 ) ), dot( key, vec2( 73.16, 52.24 ) ) ) ) * vec3( 437.58, 217.31, 151.77 ) );
  vec3 skin = scaleMap( mix( mid + vec2( .25, .4 ), at, blur ) ); skin *= 1. + ( id.x * .56 - .30 ) * ( 1. - blur ) * ( 1. - .45 * plate ); skin = mix( skin, skin * vec3( .72, 1.10, 1.18 ), id.y * .45 );
  float groove = mix( 1., smoothstep( .12, .74, relief.z ), clear ); skin *= mix( vec3( .20 ), vec3( .36, .30, .22 ), plate ) * ( 1. - groove ) + groove;
  float old = texture2D( uNoise, vRest.xz * .23 + vRest.y * .31 ).r, moss = smoothstep( .52, .80, smoothstep( .45, .90, vRest.w ) * .70 + old * .62 - groove * .30 );
  skin = mix( skin, vec3( .085, .125, .026 ) * ( .7 + .6 * id.z ), moss * .85 );
  diffuseColor.rgb *= skin * mix( vec3( .20, .25, .30 ), vec3( 1. ), vColor.r );
`;

// only one half of the skin of the head is in the file (marked with 8 in uv1): this adds its mirror picture
function unfold(g) {
  const n = g.attributes.position.count, k = g.attributes.uv1, twin = new Int32Array(n).fill(-1), ix = Array.from(g.index.array); let m = n;
  for (let i = 0; i < n; i++) if (k.getX(i) > .99) twin[i] = m++;
  if (m === n || g.userData.whole) return g; g.userData.whole = true;
  for (const name in g.attributes) {
    const a = g.attributes[name], s = a.itemSize, from = a.isInterleavedBufferAttribute ? a.data.array : a.array, step = a.isInterleavedBufferAttribute ? a.data.stride : s, off = a.offset || 0, to = new from.constructor(m * s), turn = name === 'position' || name === 'normal';
    for (let i = 0; i < n; i++) for (let c = 0; c < s; c++) { const v = from[i * step + off + c]; to[i * s + c] = v; if (twin[i] >= 0) to[twin[i] * s + c] = turn && !c ? -v : v; }
    g.setAttribute(name, new THREE.BufferAttribute(to, s, a.normalized));
  }
  for (let i = 0, l = ix.length; i < l; i += 3) { const [a, b, c] = [ix[i], ix[i + 1], ix[i + 2]]; if (twin[a] >= 0 && twin[b] >= 0 && twin[c] >= 0) ix.push(twin[a], twin[c], twin[b]); }
  g.setIndex(ix); return g;
}

// soft dark shade where the heavy body touches the rock: x, z .. x, z, half width, strength. Hands and breast lie on the ledge, everything else in the niche behind it
const TOUCH = [[-.30, .62, .30, .84, .56, .85], [.915, 1.02, .95, 1.34, .15, .8], [-.915, 1.02, -.95, 1.34, .15, .8], [1.02, .62, .93, 1.0, .16, .45], [-1.02, .62, -.93, 1.0, .16, .45], [-2.24, -.70, -2.16, -.05, .19, .7], [-2.16, -.05, -1.98, .55, .16, .75], [-1.98, .55, -1.76, 1.08, .135, .75], [-1.76, 1.08, -1.66, 1.56, .11, .75], [-1.66, 1.56, -1.78, 1.98, .085, .7], [-1.78, 1.98, -2.06, 2.28, .06, .65], [-2.06, 2.28, -2.36, 2.40, .045, .5],
  [0, -1.9, 0, .1, .82, .9], [1.27, -1.6, 1.36, -1.1, .2, .75], [-1.27, -1.6, -1.36, -1.1, .2, .75], [-.34, -2.5, -.92, -2.7, .42, .8], [-.92, -2.7, -1.5, -2.46, .36, .8], [-1.5, -2.46, -1.94, -1.95, .30, .8], [-1.94, -1.95, -2.18, -1.32, .26, .8], [-2.18, -1.32, -2.24, -.7, .22, .7]];
function touchShade() {
  const P = [], C = [], I = [], c = cos(.35), s = sin(.35), d = .115;        // main.js turns the Keeper by .35, the edge of the ledge runs along the x axis of the cave
  const dark = (x, z) => { let free = 1; for (const [a, b, e, f, r, k] of TOUCH) { const ex = e - a, ez = f - b, t = clamp(((x - a) * ex + (z - b) * ez) / (ex * ex + ez * ez + 1e-6), 0, 1); free *= 1 - k * sst(r * 1.75 + .05, r * .55, hypot(x - a - ex * t, z - b - ez * t)); } return 1 - free; };
  for (const [y, v0, rows] of [[.372, .525, 19], [.014, .500 - 28 * d, 28]]) {
    const n = 44, first = P.length / 3, on = []; for (let j = 0; j <= rows; j++) for (let i = 0; i <= n; i++) { const u = (i - n * .58) * d, v = v0 + j * d, x = u * c - v * s, z = u * s + v * c, k = i % n && (j || y > .3) && (j < rows || y < .3) ? dark(x, z) : 0; P.push(x, y, z); C.push(1, 1, 1, k); on.push(k); }
    for (let j = 0; j < rows; j++) for (let i = 0; i < n; i++) { const a = j * (n + 1) + i, b = a + 1, e = a + n + 1, f = e + 1; if (on[a] + on[b] + on[e] + on[f] > .03) I.push(...[a, e, b, b, e, f].map(q => q + first)); }
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(C, 4)); g.setIndex(I);
  const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color: '#1c120e', vertexColors: true, transparent: true, opacity: .82, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -8 })); m.raycast = () => {}; m.renderOrder = 1; return m;
}

export function makeKeeper({ GLB, std, mesh }) {
  const rig = rigOf(GLB.keeper), headMesh = rig?.skins.find(m => m.name === 'keeper_head'), bodyMesh = rig?.skins.find(m => m.name === 'keeper_body'), chart = rig?.skins.find(m => m.name === 'keeper_chart'); if (!headMesh || !bodyMesh) return plainKeeper({ std, mesh });
  const root = Object.assign(new THREE.Group(), { name: 'keeper_root' }), B = rig.b, look4 = { value: new THREE.Vector4() }, iris = { value: new THREE.Vector2(.12, 0) }, m0 = headMesh.skeleton.boneInverses[headMesh.skeleton.bones.indexOf(B.root)].elements, rest = { value: new THREE.Vector4(m0[12], m0[13], m0[14], m0[0]) }, tail = []; root.add(rig.scene, touchShade(), hitBox(1.9, 2.6, 3.2, 0, 1.5, .2));
  unfold(headMesh.geometry); const h = headMesh.material, b = bodyMesh.material; b.normalMap.wrapS = b.normalMap.wrapT = THREE.RepeatWrapping; b.normalMap.anisotropy = 4; b.map.generateMipmaps = false; b.map.minFilter = THREE.LinearFilter; h.map.anisotropy = 4;
  headMesh.material = change(new THREE.MeshStandardMaterial({ map: h.map, normalMap: h.normalMap, vertexColors: true, roughness: .62, metalness: 0, envMapIntensity: .8, side: THREE.DoubleSide }), 'keeper-head', { uLook: look4, uIris: iris, uRest: rest }, [
    ['vertexShader', '#include <common>', '#include <common>' + HEAD_V], ['vertexShader', '#include <skinning_vertex>', HEAD_SWAY],
    ['fragmentShader', '#include <common>', '#include <common>' + HEAD_F], ['fragmentShader', '#include <lights_physical_pars_fragment>', SKIN_LIGHT], ['fragmentShader', '#include <lights_fragment_begin>', SKIN_BEGIN], ['fragmentShader', '#include <lights_fragment_end>', SKIN_END],
    ['fragmentShader', '#include <color_fragment>', `
      float gloss = 1. - vColor.a, damp = dot( diffuseColor.rgb, vec3( .3, .6, .1 ) ), isEye = step( 2., abs( vKind.x ) ) * step( abs( vKind.x ), 6. ), seen = 0.; vec3 glow = vec3( 0. ); diffuseColor.rgb *= vColor.rgb; gThin = step( .4, abs( vKind.x ) ) * step( abs( vKind.x ), .7 );
      // moss creeps into the grooves of everything that looks up. Unlike the painted skin it is not the same on both sides
      float old = texture2D( uNoise, vRest.xz * .37 + vRest.y * .29 ).r, moss = smoothstep( .50, .82, smoothstep( .30, .90, vRest.w ) * .62 + old * .66 - smoothstep( .01, .10, damp ) * .26 ) * step( abs( vKind.x ), .1 ); diffuseColor.rgb = mix( diffuseColor.rgb, vec3( .085, .125, .026 ) * ( .55 + old ), moss * .85 );
      if ( isEye > .5 ) { diffuseColor.rgb = oldEye( vec2( vKind.x - 4. * sign( vKind.x ), vKind.y ), vKind.x, seen ); glow = diffuseColor.rgb * seen; diffuseColor.rgb *= 1. - .62 * seen; gloss = mix( .35, 1., seen ); }`],
    ['fragmentShader', '#include <roughnessmap_fragment>', 'float roughnessFactor = mix( abs( vKind.x ) > .4 && abs( vKind.x ) < .7 ? .95 : roughness, .10, gloss );'],
    ['fragmentShader', '#include <lights_physical_fragment>', '#include <lights_physical_fragment>\n if ( vColor.r > vColor.g * 3. ) { material.specularColor = vec3( .01 ); material.specularF90 = .06; }        // the flat tongue would shine like a mirror against the light'],
    ['fragmentShader', '#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n if ( isEye > .5 ) normal = nonPerturbedNormal; if ( gThin > .5 ) normal = normalize( vNormal );'],
    ['fragmentShader', '#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n totalEmissiveRadiance += glow * isEye * uIris.y * ( 1. + 2.5 * smoothstep( 3., 10., length( vViewPosition ) ) );      // still two sparks from the other end of the cave']
  ], { ENV_DRY: '' });
  bodyMesh.material = change(new THREE.MeshStandardMaterial({ map: b.map, normalMap: b.normalMap, vertexColors: true, roughness: .58, metalness: 0, envMapIntensity: .8 }), 'keeper-body', { uRows: { value: new THREE.Vector2(b.userData.rows, b.map.repeat.x) }, uRest: rest }, [
    ['vertexShader', '#include <common>', '#include <common>' + BODY_V], ['vertexShader', '#include <skinning_vertex>', '#include <skinning_vertex>\n vRest = vec4( position * uRest.w + uRest.xyz, objectNormal.y ); vScale = vec4( uv.x * uRows.y * 64. - 32., uv.y * uRows.y * uRows.x, ( uv1.x * 16. - 8. ) * 4., ( uv1.y * 16. - 8. ) * .25 );'],
    ['fragmentShader', '#include <map_pars_fragment>', '#include <map_pars_fragment>' + BODY_F], ['fragmentShader', '#include <lights_physical_pars_fragment>', SKIN_LIGHT], ['fragmentShader', '#include <lights_fragment_begin>', 'gThin = 0.;\n' + SKIN_BEGIN], ['fragmentShader', '#include <lights_fragment_end>', SKIN_END],
    ['fragmentShader', '#include <map_fragment>', ''], ['fragmentShader', '#include <color_fragment>', BODY_COLOR],
    ['fragmentShader', '#include <roughnessmap_fragment>', 'float roughnessFactor = mix( mix( .85, roughness - .14 * id.z, groove ), .95, moss );'],
    ['fragmentShader', '#include <normal_fragment_maps>', `
      mat3 grid = getTangentFrame( - vViewPosition, normal, at ); vec2 tilt = ( relief.xy * 2. - 1. ) * 1.7 * clear; tilt += ( id.xy - .5 ) * .22 * clear * ( 1. - plate );
      normal = normalize( grid * vec3( tilt, 1. ) );`]
  ], { ENV_DRY: '' });
  if (chart) { chart.material = headMesh.material; chart.visible = false; }        // the chart beside its hand: main.js may show it until the visitor has it
  for (const m of rig.skins) { m.boundingSphere = new THREE.Sphere(new THREE.Vector3(-.3, 1.2, -.2), 3.9); m.castShadow = m === bodyMesh; }
  for (let i = 1; B['tail' + i]; i++) tail.push(B['tail' + i]);
  const home = {}; for (const n of ['throat', 'tongue1', 'ribL', 'ribR']) home[n] = B[n].position.clone();

  let yaw = 0, pitch = 0, eyeX = 0, eyeY = 0, near1 = 0, last = 0, jaw = 0;
  // wake: 0..1 while it comes out of the golden light: first there are only two eyes
  function update(_, tt, { look, talk = false, mouth = null, wake = 1 }) {
    if (++rig.seen > 40) return; const dt = clamp(tt - last, .001, .1); last = tt;        // own step: the caller always says .016
    const t = CALM ? tt * .6 : tt, breath = sin(t * .95), k = 1.15;
    // the eyes find the visitor first, the heavy head follows
    const dx = look.x, dy = look.y - 2.5, dz = look.z - 1.0, flat = hypot(dx, dz), wantYaw = clamp(atan2(dx, dz), -.85, .85), wantPitch = clamp(atan2(-dy, max(flat, .6)) - .20, -.35, .45);
    yaw = near(yaw, wantYaw, k, dt); pitch = near(pitch, wantPitch, k, dt); near1 = near(near1, sst(3.2, 1.6, flat), 1.2, dt); eyeX = near(eyeX, clamp(wantYaw - yaw, -.4, .4), 7, dt); eyeY = near(eyeY, clamp(wantPitch - pitch, -.3, .3), 7, dt);
    const drift = sin(t * .37) * .035 + sin(t * .23 + 1) * .03, nod = sin(t * .31) * .02, ponder = sst(.72, .80, (t / 19) % 1) * sst(1, .92, (t / 19) % 1);        // now and then it thinks with its head to one side
    B.chest.rotation.set(breath * .007 - near1 * .03, 0, 0); B.spine2.rotation.x = -breath * .004;
    B.neck1.rotation.set(pitch * .12 - near1 * .12 + breath * .008, yaw * .20, 0); B.neck2.rotation.set(pitch * .28 - near1 * .06, yaw * .34 + drift * .4, ponder * .05); B.head.rotation.set(pitch * .60 + near1 * .16 + nod, yaw * .46 + drift * .6, ponder * .13 - yaw * .06);
    // flanks and throat breathe
    B.ribL.position.x = home.ribL.x + .026 * breath; B.ribR.position.x = home.ribR.x - .026 * breath;
    const q = (t / 5.3) % 1, pump = q < .34 ? abs(sin(q * 28)) * sst(.34, .22, q) : 0; B.throat.position.y = home.throat.y - .020 * breath - .038 * pump; B.throat.position.z = home.throat.z + .016 * pump;
    // the tongue tastes the air
    const taste = CALM || talk || mouth ? 0 : pulse(t, 9.7, 1.15, 51), out = sst(0, .55, taste); B.tongue1.position.z = home.tongue1.z + .40 * out; B.tongue1.position.y = home.tongue1.y - .092 * out; B.tongue1.rotation.x = .10 * out * out; B.tongue2.rotation.x = (.20 + .28 * sin(t * 21)) * out * out * out; jaw = near(jaw, mouth ? .02 + .15 * mouth.open : talk ? .035 + .085 * abs(sin(t * 7.3) * sin(t * 3.1 + 1)) : 0, mouth ? 24 : 14, dt); B.jaw.rotation.x = -.016 + max(.064 * out + .012 * pump, jaw);      // it speaks with the recorded voice
    // the fingers of one hand drum on the stone, the tail wanders
    const drum = pulse(t, 16.1, 2.0, 61); B.handR.rotation.x = -abs(sin(t * 5.2)) * .10 * drum; B.handL.rotation.x = 0;
    for (let i = 0; i < tail.length; i++) { const w = i / (tail.length - 1); tail[i].rotation.y = (sin(t * .62 - i * .42) * .030 + sin(t * .27 - i * .2) * .022) * (.15 + w * 1.5) + (i > 8 ? pulse(t, 7.9, 1.4, 71) * sin(t * 7 - i) * .22 : 0); }
    // slow blink
    const shut = max(sst(0, .75, pulse(t, 6.7, 1.05, 81)), sst(0, .8, pulse(t, 13.9, .5, 82))), lazy = 1 - (.73 - .12 * ponder) * sst(.03, .16, wake); look4.value.set(clamp(eyeX * .28, -.09, .09), clamp(-eyeY * .30, -.06, .06) - .015, max(wake < 1 ? 0 : shut, lazy), max(wake < 1 ? 0 : shut, lazy)); iris.value.set(.150 + .015 * sin(t * .5) - .02 * near1, .50 + 2.6 * sst(.75, .3, wake));
  }
  update(.016, 0, { look: new THREE.Vector3(0, 1.9, 5) }); return { root, head: B.head, tail, chart, update };
}

/* ================= simple figures for the case that a model file is missing ================= */
const capsule = (r, len, mat, parent, x, y, z, mesh) => mesh(new THREE.CapsuleGeometry(r, len, 6, 14), mat, x, y, z, parent);
function plainGoat({ std, mesh }) {
  const root = new THREE.Group(), w = std('#ebe4d2', .95), h = std('#7a6a52', .6), dk = std('#1a120c', .3);
  const b = mesh(new THREE.SphereGeometry(.38, 18, 14), w, 0, .7, 0, root); b.scale.set(1, .85, 1.6);
  const legs = [[-.16, .4], [.16, .4], [-.16, -.4], [.16, -.4]].map(([x, z]) => capsule(.05, .42, w, root, x, .3, z, mesh));
  const head = new THREE.Group(); head.position.set(0, .95, .6); root.add(head);
  const hd = mesh(new THREE.SphereGeometry(.15, 14, 12), w, 0, 0, .05, head); hd.scale.set(.8, .85, 1.4);
  for (const s of [-1, 1]) { const hn = mesh(new THREE.TorusGeometry(.1, .025, 6, 12, Math.PI * 1.1), h, s * .07, .12, -.04, head); hn.rotation.set(0, Math.PI / 2, -.4); mesh(new THREE.SphereGeometry(.02, 8, 6), dk, s * .09, .04, .14, head); const e = mesh(new THREE.ConeGeometry(.04, .14, 6), w, s * .14, .06, -.02, head); e.rotation.z = s * 1.6; }
  const beard = mesh(new THREE.ConeGeometry(.035, .14, 6), w, 0, -.14, .17, head); beard.rotation.x = Math.PI;
  root.traverse(m => { if (m.isMesh) m.castShadow = true; });
  return { root, head, update(dt, tt, { walking, eating }) { head.rotation.x = walking ? -.1 : eating ? .6 + Math.sin(tt * 3) * .15 : Math.sin(tt * .7) * .1; } };
}

function plainKeeper({ std, mesh }) {
  const root = new THREE.Group(), sk = std('#2f8f7a', .35, 0, { envMapIntensity: .8 }), sp = std('#174f44', .5), ey = std('#f2c46d', .2), pu = std('#081620', .2);
  const b = mesh(new THREE.SphereGeometry(1, 24, 16), sk, 0, .55, 0, root); b.scale.set(.9, .45, 2.3);
  const head = new THREE.Group(); head.position.set(0, .7, 2.3); root.add(head);
  const hd = mesh(new THREE.SphereGeometry(.6, 20, 14), sk, 0, 0, .2, head); hd.scale.set(1, .6, 1.4);
  for (const s of [-1, 1]) { mesh(new THREE.SphereGeometry(.13, 12, 10), ey, s * .35, .25, .35, head); mesh(new THREE.SphereGeometry(.07, 10, 8), pu, s * .38, .27, .44, head); }
  const tail = []; let prev = root; for (let i = 0; i < 9; i++) { const g = new THREE.Group(); g.position.set(0, i ? 0 : .5, i ? -.45 : -2.1); prev.add(g); mesh(new THREE.SphereGeometry(.42 - i * .04, 12, 10), sk, 0, 0, -.2, g).scale.set(1, .6, 1.4); tail.push(g); prev = g; }
  for (const [x, z] of [[-.85, 1.2], [.85, 1.2], [-.85, -1.1], [.85, -1.1]]) { const l = capsule(.15, .5, sk, root, x, .25, z, mesh); l.rotation.z = x > 0 ? -1 : 1; }
  for (let i = 0; i < 10; i++) mesh(new THREE.SphereGeometry(.12, 8, 6), sp, (i % 2 ? .3 : -.3), .98, -1.6 + i * .38, root).scale.set(1, .3, 1);
  root.traverse(m => { if (m.isMesh) m.castShadow = true; });
  return { root, head, tail, update(dt, tt, { look }) { tail.forEach((g, i) => { g.rotation.y = Math.sin(tt * 1.3 - i * .5) * .12; }); head.rotation.y = Math.max(-.6, Math.min(.6, Math.atan2(look.x, look.z - 2.3))) * .5 + Math.sin(tt * .5) * .08; } };
}

