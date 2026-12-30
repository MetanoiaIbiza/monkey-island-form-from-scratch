// Es Vedra, Es Vedranell and the stacks beside them: the rock in the sea that everything in this game turns round.
// Form and colours were made beforehand, sources/scenery/vedra: ridges after the real mountain, gullies cut by water, tilted beds, joints, every bush on its ledges. The game loads four files:
//   gx_vedra.json  the mesh | _skin: colours | _form: which way the stone faces (x left, z right) | _light: how open every place lies, and what the sun reaches at four heights of its way
// Nothing is worked out while the game runs, so light and shadow of the sun are real ones at any hour and still cost one draw call and four pictures. Phones get everything smaller (_m).
import * as THREE from '../lib/three.js';
import { ENV, LIGHT, LITE, SCREEN_V, envUniforms, every, mirrored, screenPass } from './core.js';

const HALF = LITE ? '_m' : '', NAME = 'assets/gx_vedra';
let files = null;
const picture = name => new Promise((ok, no) => { const t = new THREE.TextureLoader().load(`${NAME}_${name}${HALF}.webp`, () => ok(t), undefined, () => no(new Error('picture ' + name))); t.colorSpace = THREE.NoColorSpace; t.flipY = false; t.minFilter = THREE.LinearFilter; t.generateMipmaps = false; });
// before buildVedra(). Without its files the game goes on, with a plain grey mountain
export async function loadVedra() {
  try {
    const mesh = fetch(`${NAME}${HALF}.json`).then(r => r.ok ? r.json() : Promise.reject(new Error('HTTP ' + r.status))), [m, skin, form, light] = await Promise.all([mesh, ...['skin', 'form', 'light'].map(picture)]);
    files = { m, skin, form, light };
  } catch (e) { files = null; console.warn('asset vedra', e); }
}
function geometry() {
  const g = new THREE.BufferGeometry();
  if (!files) {      // [x, height, z] of the crest and the foot, only good enough not to leave the sea empty
    const P = [], I = []; [[-122, 0], [-86, 52], [-60, 97], [-28, 135], [-5, 165], [18, 140], [40, 109], [62, 63], [84, 29], [108, 0]].forEach(([x, h], i) => { P.push(x, h, -511, x, h * .3, -462, x, -3, -434); if (i) { const v = i * 3; for (const k of [0, 1]) I.push(v - 3 + k, v - 2 + k, v + k, v + k, v - 2 + k, v + 1 + k); } });
    g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(new Float32Array(P.length / 3 * 2), 2)); g.setIndex(I); return g;
  }
  const { v, f, at, unit, b } = files.m, raw = atob(b), u = new Uint8Array(raw.length); for (let i = 0; i < u.length; i++) u[i] = raw.charCodeAt(i);
  const q = new Int16Array(u.buffer, 0, v * 3), p = new Float32Array(v * 3); for (let i = 0; i < p.length; i++) p[i] = q[i] * unit + at[i % 3];
  g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('uv', new THREE.BufferAttribute(new Uint16Array(u.buffer, v * 6, v * 2), 2, true)); g.setIndex(new THREE.BufferAttribute(new Uint16Array(u.buffer, v * 10, f * 3), 1)); return g;
}
// The pictures come as grey ones side by side, that keeps them sharp in a small file. Here they are laid on top of each other once: form = direction (rgb) and openness (a), light = the four suns
const PACK = `uniform sampler2D uA, uB; uniform int uStep; varying vec2 vUv;
void main() {
  if ( uStep == 0 ) { vec2 n = vec2( texture2D( uA, vec2( vUv.x * .5, vUv.y ) ).r, texture2D( uA, vec2( vUv.x * .5 + .5, vUv.y ) ).r ) * 2. - 1.; gl_FragColor = vec4( vec3( n.x, sqrt( max( 1. - dot( n, n ), .0004 ) ), n.y ) * .5 + .5, texture2D( uB, clamp( vUv, .001, .999 ) * vec2( .5, .33333 ) ).r ); return; }
  vec2 q = clamp( vUv, .001, .999 ) * vec2( .5, .33333 ); gl_FragColor = vec4( texture2D( uB, q + vec2( .5, 0. ) ).r, texture2D( uB, q + vec2( 0., .33333 ) ).r, texture2D( uB, q + vec2( .5, .33333 ) ).r, texture2D( uB, q + vec2( 0., .66667 ) ).r );
}`;
function pictures(renderer) {
  const flat = c => { const t = new THREE.DataTexture(new Uint8Array(c), 1, 1); t.needsUpdate = true; return t; }; if (!files) return [flat([165, 160, 150, 255]), flat([128, 190, 230, 200]), flat([255, 255, 255, 255])];
  const { skin, form, light } = files, size = skin.image.width, u = { uA: { value: form }, uB: { value: light }, uStep: { value: 0 } }, pass = screenPass(new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms: u, vertexShader: SCREEN_V, fragmentShader: PACK }));
  const out = [size, size / 2].map((s, i) => { const t = new THREE.WebGLRenderTarget(s, s, { depthBuffer: false, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: true, anisotropy: LITE ? 2 : 4 }); u.uStep.value = i; pass.draw(renderer, t); return t.texture; });
  form.dispose(); light.dispose(); pass.material.dispose(); skin.minFilter = THREE.LinearMipmapLinearFilter; skin.generateMipmaps = true; skin.anisotropy = LITE ? 2 : 4; skin.needsUpdate = true; files = null; return [skin, ...out];
}
const VERTEX = `#include <common>
#include <fog_pars_vertex>
uniform float uBack; varying vec2 vUv;
void main() {
  vUv = uv; vec3 p = position; p.z -= uBack * 24. * smoothstep( -61., -56., p.x ) * smoothstep( 43., 38., p.x ) * smoothstep( 41., 36., p.y ) * step( p.z, -424. );      // makes room for the finer rock of the crossing
  vec4 mvPosition = modelViewMatrix * vec4( p, 1. ); gl_Position = projectionMatrix * mvPosition;
  #include <fog_vertex>
}`;
// crossing.js takes this shader for the finer rock round the cave and puts its own lines before the marks [open], [stone] and [end]
const FRAGMENT = `#include <common>
#include <fog_pars_fragment>
uniform sampler2D uSkin, uForm, uShade; uniform sampler2DArray uRelief, uPaint; uniform vec3 uSun, uSunAt, uSky, uGround; uniform vec4 uHours; varying vec2 vUv;
void main() {
  // the painted pictures are smeared to diagonal stripes on the scree at the right foot: there, for a boat close by, only their soft version counts; stones come from the pictures of the cliffs below, bushes and gullies from the noise
  float scree_ = smoothstep( 45., 53., vWpos.x ) * smoothstep( 19., 12., vWpos.y ) * smoothstep( 210., 130., distance( cameraPosition, vWpos ) ); vec4 f = texture2D( uForm, vUv, 5.5 * scree_ ), c = texture2D( uSkin, vUv, 6. * scree_ ), s = texture2D( uShade, vUv ); vec3 n = f.xyz * 2. - 1., rock = c.rgb * c.rgb * vec3( 1.01, .995, .885 ); float y = vWpos.y, open_ = f.a, sun_ = dot( s, uHours ), eye = distance( cameraPosition, vWpos );
  if ( scree_ > 0. ) {
    vec2 g_ = vWpos.xz + vec2( 0., -.6 * y ); float a_ = texture2D( uNoise, g_ * .021 ).r * .6 + texture2D( uNoise, g_ * .083 + .3 ).g * .4, b_ = texture2D( uNoise, g_ * .15 + .6 ).r * .55 + texture2D( uNoise, g_ * .47 ).g * .45;
    rock *= mix( 1., ( .62 + .9 * a_ ) * mix( 1., .34, smoothstep( .54, .62, b_ * .6 + a_ * .4 ) ), scree_ ); n.xz += ( vec2( a_, b_ ) - .5 ) * 1.3 * scree_;
  }
  /*[open]*/
  // from the boat of the crossing one comes close: cracks and grain of the coast cliffs on top of the big shapes
  float near_ = max( smoothstep( 170., 45., eye ), scree_ );
  if ( near_ > 0. ) {
    // ya, yb: height plus the way into the slope, so that nothing is stretched on scree and ledges
    n = normalize( n ); float side = smoothstep( .42, .58, abs( n.x ) / ( abs( n.x ) + abs( n.z ) + 1e-3 ) ), ya = y + .3 * vWpos.x - .8 * vWpos.z, yb = y - .8 * vWpos.x * sign( n.x ), fine = smoothstep( 90., 25., eye ); vec3 a = vec3( vec2( vWpos.x, ya ) / 13., 6. ), b = vec3( vec2( vWpos.z, yb ) / 13., 6. ), a2 = vec3( vec2( vWpos.x, ya ) / 3.4, 4. ), b2 = vec3( vec2( vWpos.z, yb ) / 3.4, 4. );
    vec4 rl = mix( texture( uRelief, a ), texture( uRelief, b ), side ), pt = mix( texture( uPaint, a ), texture( uPaint, b ), side ), rd = mix( texture( uRelief, a2 ), texture( uRelief, b2 ), side ); vec2 sl = ( ( rl.xy - .5 ) * 1.5 + ( rd.xy - .5 ) * 1.4 * fine ) * near_;
    n = normalize( n - mix( vec3( 1., 0., 0. ), vec3( 0., 0., 1. ), side ) * sl.x - vec3( 0., sl.y, 0. ) ); rock *= mix( 1., ( .45 + 1.9 * dot( pt.rgb * pt.rgb, vec3( .333 ) ) ) * mix( 1., .62 + .76 * rd.z, fine ), .7 * near_ ); open_ *= mix( 1., .55 + .45 * rl.a, near_ );
  }
  /*[stone]*/
  float wash = texture2D( uNoise, vec2( vWpos.x * .021, E_TIME * .013 ) ).r, swell = .5 + .5 * sin( mod( E_TIME * .55, 6.2831853 ) + vWpos.x * .09 + wash * 5. );
  // the sea keeps the foot dark and wet, rain the whole rock
  float wet_ = smoothstep( 2.6 + 5. * E_WAVES, .8 + 2. * E_WAVES, y + wash * 2.2 ); rock *= mix( vec3( 1. ), vec3( .50, .47, .45 ), wet_ ); rock *= 1. - .36 * E_WET;
  // night: the moon stands behind it, so only edges and shoulders shine
  float day = max( dot( n, uSunAt ), 0. ) * sun_, moon = max( dot( n, vec3( .74, .66, .12 ) ), 0. ) * open_ * open_ * .5, lit = mix( day, moon, E_NIGHT );
  vec3 light = uSun * lit * envCloud( vWpos ) + mix( uGround, uSky, .5 + .5 * n.y ) * open_ + uSun * vec3( .070, .062, .050 ) * open_ * ( 1. - E_NIGHT );      // the last part: what sea and stone throw back
  light += E_FLASH * vec3( .75, .82, 1. ) * 1.6 * max( dot( n, normalize( vec3( E_BOLT.x, 260., E_BOLT.z ) - vWpos ) ) * .8 + .2, 0. ) * open_;
  vec3 col = rock * light;
  float top = ( .5 + 1.5 * E_WAVES + 3. * E_STORM * swell ) * ( .35 + swell ) * ( .5 + 1.1 * wash ), foam = smoothstep( top, top * .55, y ) * smoothstep( .28, .5, texture2D( uNoise, vWpos.xz * .035 + vec2( E_TIME * .006, y * .06 - E_TIME * .011 ) ).g + .25 ) * smoothstep( 90., 200., eye );
  col = mix( col, vec3( .74, .76, .78 ) * ( uSun * .30 + uSky * .8 + E_FLASH ), foam );
  gl_FragColor = vec4( col, 1. );
  /*[end]*/
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;
// the four suns whose shadows are painted: [height, direction] in degrees as in looks.js. The last one stands for the whole evening:
// the real sun then sinks behind the rock, but its light still comes round from the left, so that the evening is not a black shape
const SUNS = [[47, 301], [35, 283], [26, 266], [14, 262]].map(([a, b]) => new THREE.Vector3().setFromSphericalCoords(1, THREE.MathUtils.degToRad(90 - a), THREE.MathUtils.degToRad(b))), HIGH = [47, 35, 26, 8];
export function buildVedra(renderer, world, tex) {
  const g = geometry(), [skin, form, shade] = pictures(renderer), col = () => ({ value: new THREE.Color() }), u = { uSkin: { value: skin }, uForm: { value: form }, uShade: { value: shade }, uSun: col(), uSunAt: { value: SUNS[3].clone() }, uHours: { value: new THREE.Vector4(0, 0, 0, 1) }, uSky: col(), uGround: col(), uRelief: { value: tex.relief }, uPaint: { value: tex.paint }, uBack: { value: 0 } };
  every(() => {
    const e = world.environmentIntensity, S = LIGHT.sun, A = LIGHT.hemi, sky = u.uSky.value; u.uSun.value.copy(S.color).multiplyScalar(S.intensity / Math.PI); u.uGround.value.copy(A.groundColor).multiplyScalar(A.intensity / Math.PI); sky.copy(A.color).multiplyScalar(A.intensity / Math.PI);
    sky.r += e * (ENV.top[0] * .5 + ENV.mid[0] * .2); sky.g += e * (ENV.top[1] * .5 + ENV.mid[1] * .2); sky.b += e * (ENV.top[2] * .5 + ENV.mid[2] * .2);
    // a real sky lights stone less blue than the painted one of the game looks
    const grey = c => { const l = c.r * .3 + c.g * .5 + c.b * .2, k = .5 * (1 - ENV.night); c.r += (l * 1.02 - c.r) * k; c.g += (l - c.g) * k; c.b += (l * .97 - c.b) * k; }; grey(sky); grey(u.uGround.value);
    // between which two of the painted suns does the sun stand
    const up = Math.asin(Math.min(1, Math.max(-1, ENV.sunDir[1]))) * 57.29578; let i = 0; while (i < 2 && up < HIGH[i + 1]) i++; const k = Math.min(1, Math.max(0, (HIGH[i] - up) / (HIGH[i] - HIGH[i + 1]))), h = u.uHours.value.set(0, 0, 0, 0); h.setComponent(i, 1 - k); h.setComponent(i + 1, k); u.uSun.value.multiplyScalar(1 + .15 * h.w * (1 - ENV.night)); sky.multiplyScalar(1 - .18 * h.w); u.uSunAt.value.copy(SUNS[i]).lerp(SUNS[i + 1], k).normalize();
  });
  const m = mirrored(new THREE.Mesh(g, new THREE.ShaderMaterial({ name: 'vedra', uniforms: envUniforms(u), vertexShader: VERTEX, fragmentShader: FRAGMENT, fog: true }))); m.name = 'vedra'; world.add(m); return m;
}
