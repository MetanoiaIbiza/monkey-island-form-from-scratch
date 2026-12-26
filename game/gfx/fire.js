// Open fire (flames in soft layers, embers, smoke, steam in the rain, light on everything around) and the golden sparks of a find or a success.
import * as THREE from '../lib/three.js';
import { ENV, GFX, LITE, envUniforms, every } from './core.js';
import { H } from './terrain.js';
import { LAMP } from './props.js';

const GLINT = 5, MOTE = 6;      // kinds of fx.bit
// One draw call for the whole fire. Colours are premultiplied: alpha 0 only adds light, alpha above 0 also covers, so the flames stand out against a bright sky.
// seed.w: -1 thin smoke of a chimney, 0 smoke, 1 steam of the rain, 2 bed of embers, 3 flame, 4 ember, 5 glow in the air
const V = `
attribute vec4 seed; uniform vec4 uFire; uniform float uOn; varying vec2 vUv; varying vec4 vS; varying float vAge; varying vec3 vSun;
#include <common>
#include <fog_pars_vertex>
vec3 blown;
// where an ember is at a certain age: it rises, circles in the hot air and is carried off by the wind
vec3 path( float a, vec4 s, float w, float h ) {
  float q = s.y * 6.283 + a * ( 3. + 5. * s.z ), r = w * ( .30 * ( 1. - a ) + .34 * a * s.x );
  return vec3( cos( q ) * r, h * ( .1 + a * ( 1.05 + .8 * s.x ) * ( 1. - .35 * E_WIND ) ), sin( q ) * r ) + blown * h * ( a * a * 1.5 + a * .25 );
}
void main() {
  vUv = position.xy; vS = seed; vAge = 0.; float w = uFire.x, h = uFire.y * ( 1. - .28 * E_RAIN ), t = uFire.z, calm = uFire.w;
  blown = ( vec3( E_WINDX, 0., E_WINDZ ) * ( .12 + 1.25 * E_WIND ) * ( .8 + .5 * E_GUST ) ) * mat3( modelMatrix ); vSun = ( viewMatrix * vec4( E_SUNDIR, 0. ) ).xyz;
  vec4 mvPosition;
  if ( seed.w < -.5 ) {   // out of a chimney: narrow at its mouth, then it bends with the wind, spreads and fades. Close to the eye it is not drawn
    vAge = fract( E_TIME * mix( .05, .025, E_STILL ) * ( .85 + .3 * seed.z ) + seed.x ); float a = vAge, q = seed.y * 6.283 + a * ( seed.z - .5 ) * 3.;
    vec3 at = vec3( ( seed.y - .5 ) * w * ( .3 + 1.6 * a ), h * a * ( 1. - .3 * a ) * ( 1. - .45 * E_WIND ), ( seed.z - .5 ) * w * ( .3 + 1.6 * a ) ) + blown * h * ( .10 * a + .55 * a * a );
    mvPosition = modelViewMatrix * vec4( at, 1. ); mvPosition.xy += mat2( cos( q ), sin( q ), - sin( q ), cos( q ) ) * position.xy * w * ( .62 + 3.4 * a ); vS.z = smoothstep( 2.5, 7., - mvPosition.z );
  } else if ( seed.w < 1.5 ) {
    float steam = seed.w; vAge = fract( t * mix( .075, .26, steam ) * ( .8 + .4 * seed.z ) + seed.x ); float a = vAge, up = mix( h * ( .62 + 2.7 * a * ( 1. - .5 * E_WIND ) ), h * ( .05 + .85 * a ), steam );
    vec3 at = vec3( ( seed.y - .5 ) * w * mix( .45, .95, steam ), up, ( seed.z - .5 ) * w * mix( .45, .95, steam ) ) + blown * h * mix( a * .7 + a * a * 2.6, a * .5, steam );
    float s = mix( w * ( .30 + 1.35 * a ), w * ( .14 + .56 * a ) * smoothstep( .02, .3, E_RAIN ), steam ) * uOn; mvPosition = modelViewMatrix * vec4( at, 1. );
    float q = seed.y * 6.283 + a * ( seed.z - .5 ) * 2.; mvPosition.xy += mat2( cos( q ), sin( q ), - sin( q ), cos( q ) ) * position.xy * s;
  } else if ( seed.w < 2.5 ) mvPosition = modelViewMatrix * vec4( position.x * w * .36, .0, - position.y * w * .36, 1. );
  else if ( seed.w < 3.5 ) {
    // a flame always stands upright and turns its broad side to the viewer; its top leans with the wind
    float a = seed.y * 6.283, r = w * .27 * seed.z, tall = h * ( seed.x ) * uOn, y = position.y * .5 + .5, breath = 1. + .07 * calm * sin( t * 5.3 + seed.y * 40. ) + .16 * calm * ( E_GUST - .4 );
    vec3 at = vec3( cos( a ) * r, - .06 * h, sin( a ) * r ) + blown * h * .42 * y * y; mvPosition = modelViewMatrix * vec4( at, 1. );
    vec3 up = normalize( ( modelViewMatrix * vec4( 0., 1., 0., 0. ) ).xyz ); mvPosition.xyz += vec3( position.x * w * ( .30 + .34 * seed.x ), 0., 0. ) + up * y * tall * breath;
  } else if ( seed.w < 4.5 ) {
    vAge = fract( t * ( .22 + .2 * seed.y ) + seed.x * 7.1 ); vec3 p = path( vAge, seed, w, h ), q = path( vAge + .012, seed, w, h ); mvPosition = modelViewMatrix * vec4( p, 1. ); vec2 d = ( modelViewMatrix * vec4( q - p, 0. ) ).xy; float l = length( d ); d = l > .0001 ? d / l : vec2( 0., 1. );
    float far = - mvPosition.z, s = max( .011 + .012 * seed.z, far * .0011 ) * uOn * ( 1. - vAge * .5 ); mvPosition.xy += ( d * position.y * ( 1. + 30. * min( l, .06 ) ) + vec2( d.y, - d.x ) * position.x ) * s;
  } else {
    mvPosition = modelViewMatrix * vec4( 0., h * .36, 0., 1. ); float far = length( mvPosition.xyz ); mvPosition.xy += position.xy * ( w * ( 1.7 + .9 * E_NIGHT + E_RAIN ) + far * .035 ) * uOn; mvPosition.xyz *= 1. - min( .5, 1.1 / max( far, .1 ) );
  }
  gl_Position = projectionMatrix * mvPosition;
  #include <fog_vertex>
}`;
const F = `
uniform vec4 uFire; uniform float uOn; varying vec2 vUv; varying vec4 vS; varying float vAge; varying vec3 vSun;
#include <common>
#include <fog_pars_fragment>
void main() {
  vec4 col = vec4( 0. ); float t = uFire.z, r = length( vUv );
  if ( vS.w < -.5 ) {
    // smoke of a hearth: thin and blue-grey, lit by sky and sun, whiter in the rain, thinner in the storm, near its mouth warm from below at night
    if ( r > 1. ) discard; vec2 q = vUv * .19 + vS.xy; float n = texture2D( uNoise, q + vec2( 0., - vAge * .3 ) ).r, m = texture2D( uNoise, q * 2.3 + vec2( n * .1, vAge * .25 ) ).g;
    vec3 N = normalize( vec3( vUv + ( vec2( n, m ) - .5 ) * .9, sqrt( max( .05, 1. - r * r ) ) ) ), sky = mix( E_LOW, E_MID, .4 + .3 * N.y ), c = mix( sky, vec3( dot( sky, vec3( .3, .5, .2 ) ) ) * vec3( 1.02, 1.12, 1.24 ), .55 + .35 * E_RAIN );
    c = c * ( .78 + .24 * N.y + .2 * E_RAIN ) + E_SUNCOL * max( 0., .35 + .65 * dot( N, vSun ) ) * E_SUNVIS * .26 + vec3( 1.5, .5, .12 ) * exp( - vAge * 11. ) * ( .5 - .5 * N.y ) * .6 * E_NIGHT;
    float a = max( 0., exp( - r * r * 3.2 ) - .042 ) * smoothstep( .22, .70, n * .62 + m * .42 ) * smoothstep( 0., .04, vAge ) * ( 1. - vAge * vAge ) * ( 1. - .5 * vAge ) * ( 1.05 + .12 * E_RAIN - .2 * E_NIGHT ) * ( 1. - .45 * E_STORM ) * vS.z; col = vec4( c * a, a );
  } else if ( vS.w < 1.5 ) {
    // smoke: a ball of billows, lit by the sky, by the sun and close to the fire from below. Steam is white and thin
    if ( r > 1. ) discard; vec2 q = vUv * .21 + vS.xy; float n = texture2D( uNoise, q + vec2( 0., - t * .015 ) ).r, m = texture2D( uNoise, q * 2.3 + vec2( n * .1, t * .02 ) ).g, body = 1. - r - ( n - .5 ) * 1.1 - ( m - .5 ) * .5;
    float a = smoothstep( 0., .75, body ) * smoothstep( 0., .14, vAge ) * smoothstep( 1., .35, vAge ); vec3 N = normalize( vec3( vUv + ( vec2( n, m ) - .5 ) * .9, sqrt( max( .05, 1. - r * r ) ) ) );
    float sun = max( 0., .35 + .65 * dot( N, vSun ) ) * E_SUNVIS, base = exp( - vAge * mix( 7., 3., vS.w ) ); vec3 sky = mix( E_LOW, E_MID, .5 + .3 * N.y );
    vec3 c = mix( sky, vec3( dot( sky, vec3( .3, .5, .2 ) ) ), .55 ) * mix( .50, .85, vS.w ) * ( .72 + .28 * N.y ) + E_SUNCOL * sun * .16 + vec3( 1.5, .46, .09 ) * base * ( .55 - .45 * N.y ) * ( .3 + .3 * E_NIGHT ); a *= mix( .46 + .10 * E_RAIN - .12 * E_NIGHT, .62 * smoothstep( .02, .3, E_RAIN ), vS.w ); col = vec4( c * a, a );
  } else if ( vS.w < 2.5 ) {
    float n = texture2D( uNoise, vUv * .55 + .3 ).g, m = texture2D( uNoise, vUv * .22 + vec2( t * .02, - t * .013 ) ).r, k = smoothstep( 1., .35, r ) * smoothstep( .30, .75, n * .7 + m * .6 ); col = vec4( mix( vec3( 1.6, .22, .02 ), vec3( 4.2, 1.7, .4 ), k ) * k, k * .3 );
  } else if ( vS.w < 3.5 ) {
    // a flame: noise that streams upwards eats into a drop of heat, more and more towards the top
    float y = clamp( vUv.y * .5 + .5, 0., 1. ), sp = .30 + .10 * vS.y; vec2 q = vec2( vUv.x * .15 + vS.y * 7.3, y * .21 * vS.x - t * sp * .62 ); float n = texture2D( uNoise, q ).r, m = texture2D( uNoise, vec2( q.x * 2.3 + n * .16, q.y * 1.9 - t * sp * .3 ) ).g, x = vUv.x + ( n - .5 ) * ( .22 + 1.9 * y ), wide = mix( .60, .13, pow( y, .7 ) );
    float f = ( 1. - abs( x ) / wide ) * .75 + .34 * ( 1. - y ) - ( m - .46 ) * ( .8 + 1.5 * y ) - .26 * y * y, i = smoothstep( 0., .62, f ) * smoothstep( 0., .13, y ) * smoothstep( 1., .74, y ) * smoothstep( 1., .8, abs( vUv.x ) ), hot = smoothstep( .42, 1.05, f ) * smoothstep( .95, .1, y );
    vec3 heat = mix( mix( mix( vec3( 1.9, .34, .02 ), vec3( 1.1, .085, .006 ), E_NIGHT ), vec3( 2.3, .56, .045 ), smoothstep( .08, .65, i ) ), vec3( 3.3, 1.75, .42 ), hot ); col = vec4( heat * i * .52 * mix( 1.12, .62, E_NIGHT ), i * mix( .78, .46, E_NIGHT ) );      // by day the flames have to cover the blue of the sky, or they turn pink
  } else if ( vS.w < 4.5 ) { float k = mix( 1., .7, E_NIGHT ) * smoothstep( 1., .1, r ) * smoothstep( 0., .06, vAge ) * ( 1. - vAge * vAge ) * ( .65 + .35 * sin( t * 23. * ( .4 + vS.x ) + vS.y * 60. ) ); col = vec4( mix( vec3( 5., 2.3, .6 ), vec3( 3.2, .55, .06 ), vAge ) * k, k * .3 ); }
  else { float k = max( 0., 1. - r ); k = k * k * ( .35 + .65 * k ); col = vec4( vec3( 1.5, .56, .13 ) * k * ( .12 + .24 * E_NIGHT + .12 * E_STORM + .1 * E_RAIN ) * uFire.w, 0. ); }
  if ( max( col.a, col.r ) < .003 ) discard;
  gl_FragColor = col * min( 1., uOn * 1.2 );
  #ifdef TONE_MAPPING   // low quality draws straight to the screen: the thin smoke of a chimney gets its colour first and is thinned after that, or it would shine
  float thin_ = vS.w < -.5 ? col.a : 1.; gl_FragColor.rgb /= thin_;
  #endif
  #include <fog_fragment>
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
  #ifdef TONE_MAPPING
  gl_FragColor.rgb *= thin_;
  #endif
}`;
// the light on the ground: a round cloth that lies on the terrain and brightens what is below it
const LV = `varying vec2 vQ;
void main() { vQ = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1. ); }`;
const LF = `uniform float uOn, uT; varying vec2 vQ;
void main() { float r = length( vQ ), a = atan( vQ.y, vQ.x ), k = max( 0., 1. - r ), rim = smoothstep( .10, .17, r ); k = k * k * ( .9 + .1 * sin( a * 5. + uT * 2.3 ) * sin( a * 3. - uT * 1.7 + r * 5. ) ) * rim; gl_FragColor = vec4( vec3( 2.7, 1.02, .28 ) * k * uOn, 1. ); }`;

const CLOUD = { transparent: true, depthWrite: false, fog: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor };
let puffs = null;
// Thin smoke from a chimney (or from the pipe of the bar): the smoke of the fire above, one draw call each. parent: a group that stands upright; w: width of the mouth, h: how high it rises
export function chimney(parent, x, y, z, w, h) {
  const g = new THREE.InstancedBufferGeometry(); puffs ??= [new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3), new THREE.InstancedBufferAttribute(new Float32Array(Array.from({ length: 18 }, (_, i) => [i / 18, i * .618 % 1, i * .414 % 1, -1]).flat()), 4)];
  g.setAttribute('position', puffs[0]); g.setAttribute('seed', puffs[1]); g.setIndex([0, 1, 2, 0, 2, 3]); g.instanceCount = 18; g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, h * .4, 0), h * 1.4);
  const o = new THREE.Mesh(g, new THREE.ShaderMaterial({ uniforms: envUniforms({ uFire: { value: new THREE.Vector4(w, h, 0, 1) }, uOn: { value: 1 } }), vertexShader: V, fragmentShader: F, defines: { ENV_GLOW: '' }, ...CLOUD }));
  o.position.set(x, y, z); o.renderOrder = 12; o.raycast = () => {}; parent.add(o); return o;
}

// fx: the bits of gfx/fx.js
export function buildFire({ world, fx, calm }) {
  const fires = [], home = { p: new THREE.Vector3(), c: new THREE.Color(), parent: null }, WARM = new THREE.Color('#ff8436');
  function fire({ parent, y = 0, w = 1.6, h = 2.6, on = false, reach = 1e9 }) {
    const g = new THREE.InstancedBufferGeometry(), seeds = [], few = LITE || GFX.level < 1; g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
    const R = i => { const s = Math.sin(i * 127.1 + 311.7) * 43758.5; return s - Math.floor(s); }, n = few ? 11 : 16;
    for (let i = 0; i < n; i++) seeds.push(i / n, R(i * 3), R(i * 5), 0); for (let i = 0; i < 9; i++) seeds.push(i / 9, R(i + 20), R(i + 31), 1); seeds.push(0, 0, 0, 2);
    // x: how tall, y: direction and noise, z: how far from the middle
    for (const s of [[.98, .1, 0], [.8, .33, .7], [.7, .62, .8], [.62, .86, .9], [.5, .18, 1.15], [.46, .52, 1.2], ...(few ? [] : [[.86, .74, .3], [.4, .95, 1.3], [.42, .4, 1.3]])]) seeds.push(...s, 3);
    seeds.push(0, 0, 0, 5); for (let i = 0; i < (few ? 22 : 34); i++) seeds.push(R(i + 100), R(i + 200), R(i + 300), 4);
    g.setAttribute('seed', new THREE.InstancedBufferAttribute(new Float32Array(seeds), 4)); g.instanceCount = seeds.length / 4;
    const m = new THREE.ShaderMaterial({ uniforms: envUniforms({ uFire: { value: new THREE.Vector4(w, h, 0, 1) }, uOn: { value: 0 } }), vertexShader: V, fragmentShader: F, defines: { ENV_GLOW: '' }, ...CLOUD });
    const o = new THREE.Mesh(g, m); o.position.y = y; o.frustumCulled = false; o.visible = false; o.renderOrder = 12; o.raycast = () => {}; parent.add(o);
    parent.updateWorldMatrix(true, false); const at = parent.getWorldPosition(new THREE.Vector3()), k = 16, r = w * 4.6, p = [], uv = [], ix = [];
    for (let j = 0; j <= k; j++) for (let i = 0; i <= k; i++) { const x = (i / k - .5) * 2 * r, z = (j / k - .5) * 2 * r; p.push(at.x + x, H(at.x + x, at.z + z) + .07, at.z + z); uv.push(x / r, z / r); if (i < k && j < k) { const q = j * (k + 1) + i; ix.push(q, q + k + 1, q + 1, q + 1, q + k + 1, q + k + 2); } }
    const lg = new THREE.BufferGeometry(); lg.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); lg.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); lg.setIndex(ix);
    const lm = new THREE.ShaderMaterial({ uniforms: { uOn: { value: 0 }, uT: { value: 0 } }, vertexShader: LV, fragmentShader: LF, transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.DstColorFactor, blendDst: THREE.OneFactor, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4 });
    const l = new THREE.Mesh(lg, lm); l.visible = false; l.renderOrder = 3; l.raycast = () => {}; world.add(l); const me = { on, k: on ? 1 : 0, o, m, l, lm, at, y, h, reach, far: 1e9 }; fires.push(me); o.userData.fire = me;
    o.onBeforeRender = (r3, s, cam) => { me.far = cam.position.distanceTo(at); }; return me;
  }
  // The one real light of the world hangs in the beach bar. While the viewer is near a fire it burns there instead: a new light would mean that all shaders have to be built again
  function lamp(f, bright, dt, tt) {
    const l = LAMP.light; if (!l) return;
    if (f && !LAMP.lent) { LAMP.lent = true; home.parent = l.parent; home.p.copy(l.position); home.c.copy(l.color); home.far = l.distance; home.decay = l.decay; world.add(l); l.distance = 17; l.decay = 1.45; }
    if (!f) { if (LAMP.lent) { LAMP.lent = false; home.parent.add(l); l.position.copy(home.p); l.color.copy(home.c); l.distance = home.far; l.decay = home.decay; l.intensity = 0; } return; }
    l.color.copy(WARM); l.intensity = bright; const s = calm() ? 0 : 1; l.position.set(f.at.x + s * (.12 * Math.sin(tt * 7.1) + .07 * Math.sin(tt * 12.7)), f.at.y + f.y + f.h * .42 + s * .1 * Math.sin(tt * 9.3), f.at.z + s * (.12 * Math.sin(tt * 8.3 + 2) + .07 * Math.sin(tt * 14.1)));
  }
  every((dt, tt) => { let best = null; for (const f of fires) {
    f.k += ((f.on ? 1 : 0) - f.k) * Math.min(1, dt * 1.1); const see = f.k > .01 && Math.hypot(ENV.you[0] - f.at.x, ENV.you[2] - f.at.z) < f.reach; f.o.visible = f.l.visible = see; if (!see) { f.far = 1e9; continue; }
    const slow = calm(), u = f.m.uniforms; u.uFire.value.z = slow ? tt * .35 : tt; const flick = slow ? .92 : .84 + .08 * Math.sin(tt * 10.7) + .06 * Math.sin(tt * 17.3 + 1) + .05 * Math.sin(tt * 4.1 + 2); u.uFire.value.w = flick; u.uOn.value = f.k; f.flick = flick;
    const dark = Math.min(1, .16 + .84 * ENV.night + .3 * ENV.storm); f.lm.uniforms.uOn.value = f.k * flick * dark * .34; f.lm.uniforms.uT.value = slow ? 0 : tt % 1000; f.dark = dark; if (f.far < 55 && (!best || f.far < best.far)) best = f;
  } lamp(best, best ? best.k * best.flick * (9 + 13 * best.dark) * (1 - THREE.MathUtils.smoothstep(best.far, 38, 55)) : 0, dt, tt); });
  const R = (a, b) => a + (b - a) * Math.random(), GOLD = [2.1, 1.5, .72], COL = [GOLD, [2.1, .7, .4], [.6, 1.8, 1.7], [1.7, 1.7, 1.5]];
  return {
    fire,
    // something was found
    sparkle(p, k = 1) { if (!fx || !fx.bit) return; for (let i = 0; i < 12 * k; i++) { const a = R(0, 6.28), r = R(.05, .35); fx.bit(MOTE, p.x + Math.cos(a) * r, p.y + R(.05, .4), p.z + Math.sin(a) * r, Math.cos(a) * R(.1, .5), R(.5, 1.5), Math.sin(a) * R(.1, .5), R(.012, .024), R(.7, 1.5), 1, GOLD); } for (let i = 0; i < 3; i++) fx.bit(GLINT, p.x + R(-.25, .25), p.y + R(.15, .6), p.z + R(-.25, .25), 0, .1, 0, R(.18, .3), R(.6, 1), 1, GOLD); },
    // a quest is done: sparks fly up around the player and drift off with the wind
    celebrate(p) { if (!fx || !fx.bit || calm()) return; const wx = ENV.windX * ENV.wind * 1.4, wz = ENV.windZ * ENV.wind * 1.4; for (let i = 0; i < 64; i++) { const a = R(0, 6.28), v = R(.4, 1.5); fx.bit(MOTE, p.x + Math.cos(a) * .4, p.y + R(.6, 1.8), p.z + Math.sin(a) * .4, Math.cos(a) * v + wx, R(1.2, 3.2), Math.sin(a) * v + wz, R(.014, .03), R(1.2, 2.4), 1, COL[i % 4]); } }
  };
}
