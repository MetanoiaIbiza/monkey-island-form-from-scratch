// The common ground of the whole picture: light, air, wind and weather live here once, and every material reads them.
// One Float32Array (ENV.a) is shared by reference by all shaders, so changing the weather never recompiles anything.
import * as THREE from '../lib/three.js';
import { AREA } from './terrain.js';
import { GLSL_AIR } from './air.js';
import { GLSL_CONTACT, GLSL_TOUCH, GLSL_WET } from './surface.js';
import { GLSL_FILM } from './grade.js';

const query = new URLSearchParams(location.search);
export const MOBILE = matchMedia('(pointer:coarse)').matches || innerWidth < 700;
export const LITE = MOBILE && query.get('full') !== '1';      // phones: light models, fewer plants, cheaper shadow filter
// A phone that runs out of memory at "Max" closes the page, and would do so again at every start. So a mark is set while a phone runs at Max or High and taken away when the page is left in good order.
// Found at the start, it means that the last time ended badly: the game goes back and says so once (SET.fell in main.js: from where). From Max to what was set before it (SET.was), from High to Medium. So nobody is caught in a circle of crashes
export const RISKY = { max: 1, high: 1 }, stepDown = s => { const { was, heavy, ...rest } = s; return { ...rest, q: s.q === 'max' ? was === 'low' || was === 'med' ? was : 'high' : 'med', fell: s.q }; };
export const maxMark = on => { try { if (on) localStorage.setItem('esvedra-max', '1'); else localStorage.removeItem('esvedra-max'); } catch (e) { } };
if (LITE) try {
  const k = 'esvedra-settings', s = JSON.parse(localStorage.getItem(k)), bad = localStorage.getItem('esvedra-max'); maxMark(false);
  if (s && RISKY[s.q]) { const now = bad ? stepDown(s) : s; if (bad) localStorage.setItem(k, JSON.stringify(now)); if (RISKY[now.q]) maxMark(true); }
} catch (e) { }
// the full-size pictures are there. In the Android app they are not (android/build.py turns this into false): "Max" shows the smaller ones there
export const FULL = true;
// a phone whose player has chosen "Max" and that has the memory for it (browsers that do not tell how much they have count as too small): full-size pictures and the good shadow filter. Read once, at the start
export const RICH = !LITE || FULL && (query.get('q') || (() => { try { return (JSON.parse(localStorage.getItem('esvedra-settings')) || {}).q; } catch (e) { return ''; } })()) === 'max' && (navigator.deviceMemory || 0) >= 6;
export const TEST = { get: k => query.get(k), has: k => query.has(k) };   // switches for test pictures only, e.g. ?wx=rain&q=high

/* ================= things the files share ================= */
// filled by the file named in the comment. Always read them from here when you need them, never import them from another graphics file
export const LIGHT = {};                       // sky.js: sun (DirectionalLight with shadow), hemi, fill
export const GROUND = [];                      // land.js: tiles of the ground; also used to find the place somebody tapped on
export const LAND = { value: null };           // land.js: picture of the island from above, see GLSL_LAND. Use it as uniform uLand
export const SEA = { heightAt: () => 0 };      // sea.js: heightAt(x, z) = height of the waves right now, for the boat, splashes and swimming things
let owner = ''; const mine = (l, n) => { for (let i = l.length - 1; i >= 0; i--) if (l[i].own === n) l.splice(i, 1); };
export const setOwner = n => { owner = n; };   // main.js says which file is building right now
export function dropPart(n) { mine(jobs, n); mine(GFX.list, n); mine(TILES, n); }   // only for the picture studio: forget everything a file has registered

/* ================= the shared values ================= */
// name: [place in the array, how many numbers]
const TABLE = {
  time: [0, 1], windT: [1, 1], level: [2, 1], waves: [3, 1],                 // seconds | wind phase (grows faster in strong wind) | quality 0 low 1 med 2 high 3 max | sea state 0..1
  sunDir: [4, 3], sunVis: [7, 1],                                           // direction TO the sun | 0..1 how much of the sun gets through the clouds
  sunCol: [8, 3], flash: [11, 1],                                           // glow of the sun in air and sky (linear) | lightning 0..1
  hor: [12, 3], fogD: [15, 1],                                              // sky at the horizon | haze per metre, everywhere
  low: [16, 3], fogF: [19, 1],                                              // sky a little above it | how fast mist thins out with height (1/m)
  mid: [20, 3], mist: [23, 1],                                              // sky at 15 degrees | mist lying on sea and beach, per metre
  top: [24, 3], night: [27, 1],                                             // zenith | 0 evening .. 1 night
  windX: [28, 1], windZ: [29, 1], wind: [30, 1], gust: [31, 1],              // direction the wind blows to | strength 0..1 | current gust 0..1
  wet: [32, 1], puddle: [33, 1], rain: [34, 1], storm: [35, 1],              // all 0..1
  cloudX: [36, 1], cloudZ: [37, 1], cloudS: [38, 1], cover: [39, 1],         // drift of the clouds | strength of their shadows | how much sky they cover 0..1
  you: [40, 3], youR: [43, 1], dog: [44, 3], dogR: [47, 1],                  // feet of person and dog, for grass, water and dust
  moonDir: [48, 3], moon: [51, 1],
  cloudLit: [52, 3], cloudSoft: [55, 1], cloudDark: [56, 3], rainbow: [59, 1],
  exposure: [60, 1], sat: [61, 1], contrast: [62, 1], vig: [63, 1],          // grading of the final picture
  shTint: [64, 3], disc: [67, 1], hiTint: [68, 3], dust: [71, 1],            // tint of shadows | size of the sun disc | tint of highlights | sand and pollen in the air 0..1
  bolt: [72, 3], focus: [75, 1],                                            // where the lightning struck | distance of sharpness in metres
  blur: [76, 1], bow: [77, 3],                                              // how strongly everything else gets soft 0..1 (0 = all sharp) | the light the rainbow stands opposite of
  gild: [80, 1], still: [81, 1],                                            // how golden the air turns towards the sun: sunVis while the sun is low, 0 when it is high | 1: this person wants little motion, what hangs stays still
  seeLow: [82, 1], seeWide: [83, 1], see: [84, 4],                          // the clear view, see seeThrough() below: what lies lower than this stays | height to width | place in the picture (points), 1 / height, distance (0: off)
  turn: [88, 1]                                                             // 0..1, another one in each picture as long as post.js joins the pictures, else 0: point patterns move by it and melt into real glass
};
const N = 23;
export const ENV = { a: new Float32Array(N * 4), occ: new Float32Array(48) };
for (const [n, [o, s]] of Object.entries(TABLE)) Object.defineProperty(ENV, n, s === 1
  ? { enumerable: true, get: () => ENV.a[o], set: v => { ENV.a[o] = v; } }
  : { enumerable: true, value: ENV.a.subarray(o, o + s) });               // colours and directions: ENV.hor[0], ENV.hor.set([r, g, b])
ENV.sunDir.set(new THREE.Vector3().setFromSphericalCoords(1, THREE.MathUtils.degToRad(90 - 7), THREE.MathUtils.degToRad(226)).toArray());
ENV.moonDir.set(new THREE.Vector3(.5, .33, -.8).normalize().toArray());
export const SUN = new THREE.Vector3().fromArray(ENV.sunDir);
{ const q = matchMedia('(prefers-reduced-motion: reduce)'), f = () => { ENV.still = q.matches ? 1 : 0; }; f(); q.addEventListener('change', f); }

const macro = Object.entries(TABLE).map(([n, [o, s]]) => `#define E_${n.toUpperCase()} uEnv[${o >> 2}]${s === 4 ? '' : '.' + 'xyzw'.slice(o & 3, (o & 3) + s)}`).join('\n');

/* ================= shared shader functions (in every built-in material and in <common>) ================= */
const DECL = `
#ifndef ENV_DECL
#define ENV_DECL
uniform vec4 uEnv[${N}];
${macro}
#endif
`;
export const GLSL_ENV = DECL + `
uniform vec4 uOcc[12];        // two groups (person, dog): first the ball around all, then five balls that take light away
uniform sampler2D uNoise;     // tiles; r: soft clouds, g: billows, b: fine grain, a: white noise
#ifndef ENV_SOAK
  #define ENV_SOAK 1.          /* how much rain a material takes up: 0 dry .. 1 */
#endif
${GLSL_AIR}`;
// exposure, film curve and colour grade. Used by the last pass, or directly by the materials when there is no last pass
export const GLSL_GRADE = DECL + `
#ifndef ENV_GRADE
#define ENV_GRADE
${GLSL_FILM}
#endif
`;

{
  const C = THREE.ShaderChunk;
  const swap = (chunk, from, to) => { if (!C[chunk].includes(from)) console.warn('gfx: three.js changed, not found in', chunk, from.slice(0, 60)); C[chunk] = C[chunk].replace(from, to); };
  C.common += GLSL_ENV;
  // every material knows its place in the world (vWpos)
  C.fog_pars_vertex = '#ifdef USE_FOG\n varying vec3 vWpos;\n#endif\n';
  C.fog_vertex = '#ifdef USE_FOG\n vWpos = mvPosition.xyz * mat3( viewMatrix ) + cameraPosition;\n#endif\n';
  C.fog_pars_fragment = '#ifdef USE_FOG\n varying vec3 vWpos;\n#endif\n' + GLSL_CONTACT;
  C.fog_fragment = '';
  // air is added in linear light, before the film curve. ENV_GLOW: light that is added (fades instead of turning into haze)
  C.tonemapping_fragment = `#ifdef USE_FOG
  #ifdef ENV_GLOW
    gl_FragColor.rgb *= envThrough( vWpos );
  #else
    gl_FragColor.rgb = envAir( gl_FragColor.rgb, vWpos );
  #endif
#endif
gl_FragColor.rgb = clamp( gl_FragColor.rgb, 0., 60. );      // no light below nothing: one such point spreads into a patch in the smaller copies of a picture
` + C.tonemapping_fragment;
  swap('lights_pars_begin', 'light.color = directionalLight.color;', `light.color = directionalLight.color;
		#ifdef USE_FOG
			light.color *= envCloud( vWpos );
		#endif`);
  // rain makes everything darker and shinier, most of all what looks up
  C.lights_physical_fragment = GLSL_WET + C.lights_physical_fragment;
  // soft contact shadows of person and dog
  C.aomap_fragment += GLSL_TOUCH;
  swap('tonemapping_pars_fragment', 'vec3 CustomToneMapping( vec3 color ) { return color; }', GLSL_GRADE + `
// low quality draws straight to the screen: here a point that is no number or bright without end turns black, see sane() in post.js
vec3 CustomToneMapping( vec3 color ) { if ( ! ( color.r + color.g + color.b < 1e5 ) ) color = vec3( 0. ); return envGrade( max( color, 0. ) ); }`);
  if (LITE) { const before = C.shadowmap_pars_fragment;   // phones: 4 smooth taps instead of 17
    C.shadowmap_pars_fragment = before.replace(/shadow = \([\s\S]*?\) \* \( 1\.0 \/ 17\.0 \);/, `vec2 st_ = shadowCoord.xy * shadowMapSize - .5; vec2 f_ = fract( st_ ); vec2 b_ = ( floor( st_ ) + .5 ) * texelSize;
    shadow = mix( mix( texture2DCompare( shadowMap, b_, shadowCoord.z ), texture2DCompare( shadowMap, b_ + vec2( texelSize.x, 0. ), shadowCoord.z ), f_.x ),
      mix( texture2DCompare( shadowMap, b_ + vec2( 0., texelSize.y ), shadowCoord.z ), texture2DCompare( shadowMap, b_ + texelSize, shadowCoord.z ), f_.x ), f_.y );`);
    if (before === C.shadowmap_pars_fragment) console.warn('gfx: shadow filter not replaced'); }
  // Max: a shadow is sharp where a thing touches the ground and soft where it is thrown from far above, like in real sunlight. shadowRadius: how much of the map one metre is (sky.js). Never narrower than one point of the map, or its steps are seen
  swap('shadowmap_pars_fragment', 'float getShadow( sampler2D shadowMap,', `float sunDisc( sampler2D shadowMap, float metre, float least, vec3 c, vec2 g ) {
    float turn = 6.2831853 * fract( 52.9829189 * fract( dot( gl_FragCoord.xy, vec2( .06711056, .00583715 ) ) ) + E_TURN ), deep = 0., n = 0.; vec2 d = vec2( cos( turn ), sin( turn ) ), o;
    for ( int i = 0; i < 7; i ++ ) { o = d * metre * .3 * sqrt( ( float( i ) + .4 ) / 7. ); float z = unpackRGBAToDepth( texture2D( shadowMap, c.xy + o ) ), r = c.z + dot( o, g ); if ( z < r ) { deep += r - z; n += 1.; } d = mat2( -.73737, .67549, -.67549, -.73737 ) * d; }
    if ( n < .5 ) return 1.; float wide = max( metre * min( deep / n * 319. * .0085, .3 ), least ), sum = 0.;      // nothing in the way: most points end here
    for ( int i = 0; i < 14; i ++ ) { o = d * wide * sqrt( ( float( i ) + .5 ) / 14. ); sum += texture2DCompare( shadowMap, c.xy + o, c.z + dot( o, g ) ); d = mat2( -.73737, .67549, -.67549, -.73737 ) * d; }
    return sum / 14.;
  }
  float getShadow( sampler2D shadowMap,`);
  swap('shadowmap_pars_fragment', 'if ( frustumTest ) {', `vec3 sx_ = dFdx( shadowCoord.xyz ), sy_ = dFdy( shadowCoord.xyz ); float sd_ = sx_.x * sy_.y - sx_.y * sy_.x;
    if ( frustumTest && E_LEVEL > 2.5 ) shadow = sunDisc( shadowMap, shadowRadius, 1.1 / shadowMapSize.x, shadowCoord.xyz, abs( sd_ ) < 1e-12 ? vec2( 0. ) : clamp( vec2( sy_.y * sx_.z - sx_.y * sy_.z, sx_.x * sy_.z - sy_.x * sx_.z ) / sd_, -3., 3. ) );
    else if ( frustumTest ) {`);
}

/* ================= clear view ================= */
// Plants, roofs of straw, posts, nets and cloth that stand between the eye and the person (or the one who speaks) must not hide them: in a soft oval around the line of sight
// they are taken away point by point. The pattern moves with each picture (E_TURN), so that post.js melts it into glass. Only for things clearly nearer than the person, the near ones a little wider.
// Their fragment shaders ask with hides( low ), low: 0 what has to stay .. 1. Not in the shadow, and closed in the mirror of the sea
export const GLSL_SEE = `
bool hides( float low ) {
  float far_ = 1. / gl_FragCoord.w; if ( far_ > E_SEE.w * .95 ) return false;
  float r_ = length( ( gl_FragCoord.xy - E_SEE.xy ) * vec2( E_SEEWIDE, 1. ) ) * E_SEE.z * min( 1., far_ * .45 + .1 ), k_ = ( 1. - smoothstep( .6, 1., r_ ) ) * ( 1. - smoothstep( .85, .95, far_ / E_SEE.w ) ) * low;
  return k_ * 1.02 > fract( 52.9829189 * fract( dot( floor( gl_FragCoord.xy ), vec2( .06711056, .00583715 ) ) ) + E_TURN );
}
// a twig right in front of the camera is only a blot: it is gone before one gets there
bool tooNear() { float n_ = 1. / gl_FragCoord.w; return n_ < 1.5 && smoothstep( .55, 1.5, n_ ) < fract( 52.9829189 * fract( dot( floor( gl_FragCoord.xy ), vec2( .06711056, .00583715 ) ) ) + E_TURN ); }`;
export const SEE = { eye: new THREE.Vector3(), at: new THREE.Vector3() };      // both ends of the line of sight, valid while ENV.see[3] > 0
const eyeAt = new THREE.Vector3(), inPicture = new THREE.Vector2();
// at: middle of what must be seen (null: nothing), wide and high: half its size in metres, low: height in the world below which floors and steps stay. Once per frame, when the camera stands
export function seeThrough(renderer, camera, at, wide, high, low) {
  const v = ENV.see; v[3] = 0; if (!at) return; camera.updateMatrixWorld(); SEE.eye.setFromMatrixPosition(camera.matrixWorld); eyeAt.copy(SEE.at.copy(at)).applyMatrix4(camera.matrixWorldInverse); const far = -eyeAt.z; if (far < .8) return;
  const px = renderer.getDrawingBufferSize(inPicture), e = camera.projectionMatrix.elements; eyeAt.applyMatrix4(camera.projectionMatrix);
  v[0] = (eyeAt.x * .5 + .5) * px.x; v[1] = (eyeAt.y * .5 + .5) * px.y; v[2] = 2 * far / (high * e[5] * px.y); v[3] = far; ENV.seeWide = high / wide; ENV.seeLow = low;
}

/* ================= noise that tiles ================= */
export const noiseTex = (() => {
  const W = 256, d = new Uint8Array(W * W * 4); let s = 4711; const R = () => (s = (s * 16807) % 2147483647) / 2147483647;
  const P = new Float32Array(4096).map(R), at = (x, y, p, o) => P[(((x % p) + p) % p * 57 + ((y % p) + p) % p * 131 + o * 977) & 4095];
  const val = (u, v, p, o) => { const x = u * p, y = v * p, i = Math.floor(x), j = Math.floor(y); let f = x - i, g = y - j; f = f * f * f * (f * (f * 6 - 15) + 10); g = g * g * g * (g * (g * 6 - 15) + 10); const a = at(i, j, p, o), b = at(i + 1, j, p, o), c = at(i, j + 1, p, o), e = at(i + 1, j + 1, p, o); return a + (b - a) * f + (c - a) * g + (a - b - c + e) * f * g; };
  const wor = (u, v, p, o) => { const x = u * p, y = v * p, i = Math.floor(x), j = Math.floor(y); let m = 9; for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) { const dx = i + a + at(i + a, j + b, p, o) - x, dy = j + b + at(i + a, j + b, p, o + 3) - y; m = Math.min(m, dx * dx + dy * dy); } return 1 - Math.min(1, Math.sqrt(m)); };
  for (let y = 0; y < W; y++) for (let x = 0; x < W; x++) {
    const u = x / W, v = y / W, i = (y * W + x) * 4; let a = 0, w = .5, p = 4; for (let k = 0; k < 5; k++) { a += w * val(u, v, p, k); w *= .5; p *= 2; }
    d[i] = Math.max(0, Math.min(255, (a / .97 - .5) * 1.55 * 255 + 127)); d[i + 1] = (wor(u, v, 6, 9) * .62 + wor(u, v, 14, 12) * .38) * 255; d[i + 2] = (val(u, v, 32, 15) * .5 + val(u, v, 64, 16) * .3 + val(u, v, 128, 17) * .2) * 255; d[i + 3] = R() * 255;
  }
  const t = new THREE.DataTexture(d, W, W, THREE.RGBAFormat); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.needsUpdate = true; return t;
})();
// for own ShaderMaterials: { ...envUniforms(), more }, with fog: true, and #include <common> in both shaders
export const envUniforms = extra => ({ ...THREE.UniformsUtils.clone(THREE.UniformsLib.fog), uEnv: { value: ENV.a }, uOcc: { value: ENV.occ }, uNoise: { value: noiseTex }, ...extra });
for (const k of ['standard', 'physical', 'lambert', 'phong', 'basic', 'matcap', 'points', 'sprite', 'dashed', 'shadow']) if (THREE.ShaderLib[k]) Object.assign(THREE.ShaderLib[k].uniforms, { uEnv: { value: ENV.a }, uOcc: { value: ENV.occ }, uNoise: { value: noiseTex } });

/* ================= quality ================= */
// one place decides, every file asks. GFX.level: 0 low, 1 med (phones), 2 high (computers). "Max" is high and more: level stays 2, so lists of three values fit everywhere, and GFX.max is true.
// Who has something better to give then asks for GFX.max, or gives pickQ a fourth value. Shaders: E_LEVEL is 3
export const GFX = { level: LITE ? 1 : 2, max: false, dpr: 1, list: [], on(f) { this.list.push({ f, own: owner }); f(this.level, this.max); }, set(l) { this.max = l > 2; this.level = Math.min(l, 2); ENV.level = l; for (const j of this.list) j.f(this.level, this.max); } };
export const pickQ = (low, med, high, max = high) => GFX.max ? max : [low, med, high][GFX.level];

/* ================= per frame ================= */
const jobs = [];
export const every = f => { jobs.push({ f, own: owner }); return f; };                    // f(dt, time): called once per frame before drawing
export const frameNo = { n: 0 };
export function tickAll(dt, tt) { frameNo.n++; for (const j of jobs) j.f(dt, tt); }

/* ================= layers and tiles ================= */
// layer 0 is what the sea mirrors, layer 1 is everything else. Give things the sea should mirror userData.mirror = true
export const mirrored = o => { o.userData.mirror = true; return o; };
export function sortLayers(scene) {
  for (const c of scene.children) c.traverse(o => { if (o.isLight) return; if (c.userData.mirror) { o.layers.enable(0); o.layers.enable(1); } else o.layers.set(1); });
}
const TILES = [];
// a piece of the world that is not drawn when it is further away than `far` metres
export function addTile(scene, o, far) {
  o.receiveShadow = true; if (o.isInstancedMesh) o.computeBoundingSphere(); else if (!o.geometry.boundingSphere) o.geometry.computeBoundingSphere();
  const s = o.isInstancedMesh ? o.boundingSphere : o.geometry.boundingSphere; TILES.push({ o, far, own: owner, x: s.center.x, z: s.center.z, r: s.radius }); scene.add(o); return o;
}
export const tileScale = { k: 1 };                                        // the automatic speed control can pull all tile distances in
export function cullTiles(c) { for (const k of TILES) k.o.visible = Math.hypot(k.x - c.x, k.z - c.z) - k.r < k.far * tileScale.k; }
// groups points [x, y, z] into squares so each square becomes one draw call
export function inTiles(list, size = 64) { const m = new Map(); for (const p of list) { const k = Math.floor((p[0] + 350) / size) + ',' + Math.floor((p[2] + 110) / size); if (!m.has(k)) m.set(k, []); m.get(k).push(p); } return [...m.values()]; }

/* ================= the island from above ================= */
// vec4 landAt( world xz ): x height of the ground in metres, y how much grows here 0..1 (0 on sand, rock and path), z sand 0..1, w hollows where rain collects 0..1
export const GLSL_LAND = `
uniform sampler2D uLand;
vec4 landAt( vec2 xz ) { return texture2D( uLand, clamp( ( xz - vec2( ${AREA.x0}., ${AREA.z0}. ) ) / vec2( ${AREA.x1 - AREA.x0}., ${AREA.z1 - AREA.z0}. ), .001, .999 ) ); }
// how high the sea runs up the beach at this place right now, in metres above sea level (0 .. about .5). sea.js draws water and foam up to here, land.js makes the sand below it wet
float shoreReach( vec2 xz ) {
  float n = texture2D( uNoise, xz * .013 ).r * 11., k = .5 + .5 * sin( mod( E_TIME * .62, 6.2831853 ) + n ); return ( .06 + .2 * E_WAVES ) * ( k * k * ( 1.6 - .6 * k ) + .12 * sin( mod( E_TIME * 1.7, 6.2831853 ) + n * 3. + xz.x * .6 ) );
}
`;

/* ================= geometry helpers ================= */
export function floatGeo(g) {   // packed models -> plain numbers
  const out = new THREE.BufferGeometry();
  for (const [k, a] of Object.entries(g.attributes)) { const arr = new Float32Array(a.count * a.itemSize); for (let i = 0; i < a.count; i++) for (let c = 0; c < a.itemSize; c++) arr[i * a.itemSize + c] = a.getComponent(i, c); out.setAttribute(k, new THREE.BufferAttribute(arr, a.itemSize)); }
  if (g.index) out.setIndex(Array.from(g.index.array)); return out;
}
// a full-screen triangle for passes over the whole picture: pass.draw(renderer, target or null)
export function screenPass(material) {
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute([0, 0, 2, 0, 0, 2], 2));
  const m = new THREE.Mesh(g, material), cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); m.frustumCulled = false;
  return { material, draw(r, target) { const old = r.getRenderTarget(), au = r.shadowMap.autoUpdate, ac = r.autoClear; r.shadowMap.autoUpdate = false; r.autoClear = false; r.setRenderTarget(target); r.render(m, cam); r.setRenderTarget(old); r.shadowMap.autoUpdate = au; r.autoClear = ac; } };
}
export const SCREEN_V = 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4( position.xy, 0., 1. ); }';
