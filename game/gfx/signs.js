// Signs of light: the place where to go (a slim beam and a ring on the ground) and the place that was tapped.
// The colours are premultiplied with a little cover: on a bright evening sky pure light would hardly be seen. Close to the player everything fades away.
import * as THREE from '../lib/three.js';
import { envUniforms } from './core.js';

const V = `
attribute float kind; uniform float uAge, uGrow, uFar; varying vec2 vUv; varying vec2 vPx; varying float vKind, vTall, vHaze;
#include <common>
void main() {
  vUv = position.xy; vHaze = 0.; vKind = kind; vec4 mv; vPx = vec2( 1. ); vTall = 1.;
  if ( kind < .5 ) {
    // The beam always turns its broad side to the viewer. Far away it gets taller and never thinner than a few pixels; close by it starts above the heads, so it is never in front of a face
    float low = mix( 2.6, 0., smoothstep( 22., 40., uFar ) ), top = low + 5.6 + 2.2 * uGrow * uGrow; vTall = top - low; mv = modelViewMatrix * vec4( 0., mix( low, top, position.y * .5 + .5 ), 0., 1. );
    float far = length( mv.xyz ), w = max( .34 + .05 * uGrow, far * .0125 ); vHaze = smoothstep( .3, 2., ( E_FOGD + E_MIST ) * far ); w *= 1. + .5 * vHaze; mv.x += position.x * w; vPx = vec2( w, far );
  } else {
    float s = kind < 1.5 ? .95 + .35 * uGrow : .62; mv = modelViewMatrix * vec4( position.x * s, .07, - position.y * s, 1. ); vPx = vec2( s, length( mv.xyz ) );
  }
  gl_Position = projectionMatrix * mv;
}`;
const F = `
uniform float uAge, uShow, uGrow, uFar; varying vec2 vUv; varying vec2 vPx; varying float vKind, vTall, vHaze;
#include <common>
void main() {
  float a = 0., core = 0.; float dark = clamp( E_NIGHT + E_STORM * .4, 0., 1. );
  if ( vKind < .5 ) {
    // a thread of light in a soft veil. Dust drifts upwards in it
    float x = abs( vUv.x ), y = clamp( vUv.y * .5 + .5, 0., 1. ), m = y * vTall, thread = max( .030, vPx.y * .00085 ) / vPx.x, n = texture2D( uNoise, vec2( vUv.x * .07 + .3, m * .045 - uAge * .035 ) ).r, d = texture2D( uNoise, vec2( vUv.x * vPx.x * .9, m * .30 - uAge * .11 ) ).b;
    float veil = exp( - x * x * 7. ) * smoothstep( 1., .55, x ), fall = pow( 1. - y, 1.25 ) * smoothstep( 0., .05 + .1 * step( uFar, 38. ), y ); core = exp( - ( x * x ) / ( thread * thread ) ) * fall;
    a = ( veil * ( .17 + .20 * n ) + core * .72 + veil * smoothstep( .74, .92, d ) * .5 ) * mix( fall, sqrt( fall ), .6 * vHaze ) * ( 1. + .7 * vHaze );
  } else if ( vKind < 1.5 ) {
    // the ring: a thin line that breathes and a second one that runs outwards now and then
    float r = length( vUv ), t = fract( uAge * .22 ), w = max( .030, vPx.y * .0019 / vPx.x ), q = ( r - .60 - .012 * sin( uAge * 1.6 ) ) / w, p = ( r - .60 - .36 * t ) / ( w * 1.5 ), g = atan( vUv.y, vUv.x );
    core = exp( - q * q ) * ( .72 + .28 * sin( g * 3. - uAge * .9 ) ); a = core * .8 + exp( - p * p ) * ( 1. - t ) * smoothstep( 0., .1, t ) * .4 + exp( - abs( r - .6 ) * 9. ) * .16 * ( r < .6 ? 1. : .6 ); a *= smoothstep( 1., .92, r );
  } else {
    // a tap: the ring closes on the spot once, then a small mark stays until the player is there
    float r = length( vUv ), k = clamp( uGrow, 0., 1. ), e = 1. - pow( 1. - k, 3. ), at = mix( .92, .46, e ), w = max( .040, vPx.y * .0013 / vPx.x ), q = ( r - at ) / w; core = exp( - q * q ); float dot_ = smoothstep( .16, .08, r ) * e;
    a = core * .95 + dot_ * .75 + exp( - abs( r - at ) * 7. ) * .14 + smoothstep( at, 0., r ) * .08; a *= smoothstep( 1., .94, r );
  }
  a = min( 1., a * uShow ); if ( a < .004 ) discard;
  vec3 c = mix( vec3( 1.32, .90, .30 ), vec3( 1.95, 1.56, .84 ), clamp( core, 0., 1. ) * ( 1. - .6 * vHaze ) ) * mix( 1., .62, dark ) * mix( vec3( 1. ), vec3( .78, .60, .34 ), vHaze );      // through mist the beam stays golden, white would drown in it
  if ( vKind > .5 ) a = min( 1., a * mix( 1.5, 1., dark ) );
  gl_FragColor = vec4( c * a, a * mix( mix( vKind > .5 ? .85 : .62, .30, dark ), .95, vHaze ) );
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;
function sign(kinds) {
  const P = [], K = [], I = []; for (const k of kinds) { const n = K.length; P.push(-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0); K.push(k, k, k, k); I.push(n, n + 1, n + 2, n, n + 2, n + 3); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('kind', new THREE.Float32BufferAttribute(K, 1)); g.setIndex(I);
  const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ uniforms: envUniforms({ uAge: { value: 0 }, uShow: { value: 0 }, uGrow: { value: 1 }, uFar: { value: 50 } }), vertexShader: V, fragmentShader: F, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor }));
  m.frustumCulled = false; m.visible = false; m.renderOrder = 9; m.castShadow = m.receiveShadow = false; m.raycast = () => {}; return m;
}
export function buildSigns(world) {
  const goal = sign([0, 1]), tap = sign([2]), last = new THREE.Vector3(1e9, 0, 0); goal.renderOrder = 52; goal.layers.set(1); tap.layers.set(1); world.add(goal, tap); let shown = 0, born = 0, lit = false;
  const api = {
    goal, tap,
    // to: where it stands (or null), far: how many metres the player is away
    point(to, far, dt, tt) {
      const want = to ? THREE.MathUtils.smoothstep(far, 4, 10) : 0; shown += (want - shown) * Math.min(1, dt * 5); goal.visible = shown > .01; if (!goal.visible) return; if (to) goal.position.copy(to);
      const u = goal.material.uniforms; u.uAge.value = tt % 1000; u.uShow.value = shown * (.55 + .45 * THREE.MathUtils.smoothstep(far, 8, 30)); u.uFar.value = to ? far : u.uFar.value; u.uGrow.value = Math.min(4, Math.max(1, u.uFar.value / 30));      // far away it grows, so it stays visible across the bay
    },
    touch(tt) {
      if (!tap.visible) { lit = false; return; } if (!lit || last.distanceToSquared(tap.position) > .01) { lit = true; born = tt; last.copy(tap.position); }
      const u = tap.material.uniforms; u.uAge.value = tt % 1000; u.uShow.value = .9; u.uGrow.value = Math.min(1, (tt - born) * 2.4);
    }
  };
  goal.userData.signs = api; return api;
}
