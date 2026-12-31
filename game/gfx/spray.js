// Spray: where the swell runs against cliffs and rocks, water flies up, hangs white in the air for a moment, is torn by the wind and falls back.
// JavaScript only decides where and when (a rock near the camera, a crest that arrives there); each burst then lives in the vertex shader from its start time.
import * as THREE from '../lib/three.js';
import { AREA, COAST, H, cliffAt, tab, seeded } from './terrain.js';
import { ENV, GFX, GLSL_LAND, LAND, SEA, envUniforms, every, pickQ } from './core.js';

const MOST = 40, PUFFS = 5, DROPS = 12, FAR = 170, CALM = matchMedia('(prefers-reduced-motion: reduce)');
export function buildSpray({ world, camera, uFoamCol }) {
  const P = [], I = [], rnd = seeded(611);
  // position: place in its little picture (xy), number of the part (z: 0..4 veils, 5.. drops)
  for (let k = 0; k < PUFFS; k++) { const n = P.length / 3; P.push(-1, -1, k, 1, -1, k, 1, 1, k, -1, 1, k); I.push(n, n + 1, n + 2, n, n + 2, n + 3); }
  for (let k = PUFFS; k < PUFFS + DROPS; k++) { const n = P.length / 3; P.push(-1.7321, -1, k, 1.7321, -1, k, 0, 2, k); I.push(n, n + 1, n + 2); }
  const g = new THREE.InstancedBufferGeometry(), at = new THREE.InstancedBufferAttribute(new Float32Array(MOST * 4), 4), how = new THREE.InstancedBufferAttribute(new Float32Array(MOST * 4).fill(-99), 4);
  g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('at4', at.setUsage(THREE.DynamicDrawUsage)); g.setAttribute('how4', how.setUsage(THREE.DynamicDrawUsage)); g.setIndex(I);
  const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ name: 'spray', transparent: true, depthWrite: false, fog: true, uniforms: envUniforms({ uLand: LAND, uFoamCol }), vertexShader: `#include <common>
    #include <fog_pars_vertex>
    ${GLSL_LAND}
    attribute vec4 at4, how4;        // foot (x, z), away from the rock (x, z) | start time, height in metres, random number, how long it lives
    varying vec4 vQ; varying vec4 vC;
    float r1( float n ) { return fract( sin( n * 12.9898 + how4.z * 78.233 ) * 43758.5453 ); }
    void main() {
      float t = E_TIME - how4.x, life = how4.w, k = t / max( life, .1 ), id = position.z;
      if ( k < 0. || k >= 1. ) { gl_Position = vec4( 2., 2., 2., 1. ); return; }
      bool veil = id < ${PUFFS - .5}; float a = r1( id + 3. ), b = r1( id + 17. ), c = r1( id + 31. ), G = how4.y * 8. / ( life * life ), up = G * life * .5 * ( veil ? .62 + .38 * a : .75 + .5 * a );
      vec2 along = vec2( -at4.w, at4.z ), wind = vec2( E_WINDX, E_WINDZ ) * ( .6 + 2.6 * E_WIND );
      vec3 p = vec3( at4.x, 0., at4.y ); p.xz += along * ( ( b - .5 ) * how4.y * ( .7 + 1.1 * k ) ) + at4.zw * ( .15 + ( .25 + .5 * c ) * how4.y * k ) + wind * t * t * ( veil ? .75 : .3 );
      p.y += up * t - .5 * G * t * t - ( veil ? .1 : .0 );
      vec3 eye = cameraPosition - p; float far = length( eye ); eye /= far; vec3 side = normalize( vec3( eye.z, 0., -eye.x ) ), high = cross( eye, side ); float px = far * .0012;
      if ( veil ) {
        float s = how4.y * ( .20 + .16 * a ) * ( .45 + 1.25 * sqrt( k ) ), tall = 1. + .7 * ( 1. - k ) * ( 1. - k ); p += side * position.x * s + high * position.y * s * tall;
        vQ = vec4( position.xy, k, 0. ); vC = vec4( vec2( b, c ) * 7. + position.xy * vec2( .11, .11 / tall ) * ( .8 + .1 * how4.y ) - vec2( 0., k * .16 ), ( .92 - .25 * a ) * smoothstep( 0., .1, k ), k );
      } else {
        vec3 v = vec3( at4.z * .8, up - G * t, at4.w * .8 ); v.xz += along * ( b - .5 ) * 2.; vec3 ax = normalize( v - eye * dot( v, eye ) + vec3( 0., .01, 0. ) ), over = cross( ax, eye ); float s = max( .012 + .02 * c, px * .7 );
        p += over * position.x * s + ax * position.y * s * ( 1.6 + .25 * length( v ) ); vQ = vec4( position.xy, k, 1. ); vC = vec4( 0., 0., .85 * ( 1. - k * k ), k );
      }
      vec4 mvPosition = viewMatrix * vec4( p, 1. ); gl_Position = projectionMatrix * mvPosition;
      #include <fog_vertex>
    }`, fragmentShader: `#include <common>
    #include <fog_pars_fragment>
    uniform vec3 uFoamCol; varying vec4 vQ; varying vec4 vC;
    void main() {
      float r = dot( vQ.xy, vQ.xy ), a; if ( r > 1. ) discard; vec3 c = uFoamCol;
      if ( vQ.w < .5 ) { vec4 n = texture2D( uNoise, vC.xy ); float d = n.g * .55 + n.b * .45, cut = .30 + .34 * vC.w; a = smoothstep( cut, cut + .26, d * ( 1.15 - .45 * r ) ) * ( 1. - r ) * vC.z * ( 1. - smoothstep( .55, 1., vC.w ) ) * 1.15; c *= .72 + .40 * vQ.y * .5 + .2 * d; }      // torn more and more, lit from above
      else a = vC.z * ( 1. - r );
      gl_FragColor = vec4( c, min( a, 1. ) );
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }` }));
  m.name = 'spray'; m.frustumCulled = false; m.renderOrder = 3; m.visible = false; m.raycast = () => {}; world.add(m);
  // places where water can fly up: the foot of the cliffs, and the rocks (from the line of foam around them, see surfGeometry)
  const spots = [];
  for (let x = AREA.x0 + 4; x < AREA.x1 - 2; x += 2.4) if (cliffAt(x) > .55) { const z = tab(COAST, x), s = (tab(COAST, x + 1.2) - tab(COAST, x - 1.2)) / 2.4, l = Math.hypot(1, s); spots.push([x, z - .3, s / l, -1 / l, 1]); }
  let n = 0, slot = 0, t0 = 0, last = -9;
  const swell = (x, z) => { const w = SEA.waves && SEA.waves.uSwell.value; if (!w) return 0; let y = 0; for (let i = 0; i < 3; i++) y += w[i * 4 + 3] * Math.sin(x * w[i * 4] + z * w[i * 4 + 1] - w[i * 4 + 2]); return y / (w[3] + w[7] + w[11] + 1e-4); };
  GFX.on(() => { n = Math.round(pickQ(10, 22, MOST) * (CALM.matches ? .5 : 1)); g.instanceCount = n; slot = 0; });
  every((dt, tt) => {
    const W = ENV.waves, wild = Math.min(1, Math.max(0, (W - .38) / .5)); if (tt < t0) how.array.fill(-99); t0 = tt;
    m.visible = tt >= last && tt - last < 4; if (wild <= 0 || !spots.length) return; const c = camera.matrixWorld.elements, i = slot, o = i * 4; if (tt - how.array[o] < how.array[o + 3]) { slot = (slot + 1) % n; return; }
    for (let k = 0; k < 10; k++) {
      const s = spots[rnd() * spots.length | 0], dx = s[0] - c[12], dz = s[1] - c[14], d = Math.hypot(dx, dz); if (d > FAR || dx * c[8] + dz * c[10] > 6 || d > 45 && rnd() < .4) continue;      // too far, behind the camera
      if (swell(s[0], s[1]) < .28) continue;
      const big = (.8 + 4.6 * wild * wild * Math.pow(rnd(), 1.6) + .9 * wild) * s[4] * (d > 45 ? 1.25 : 1); at.array.set([s[0] + (rnd() - .5) * 2, s[1] + (rnd() - .5) * .6, s[2], s[3]], o); how.array.set([tt, big, rnd() * 50, .9 + .34 * Math.sqrt(big)], o); at.needsUpdate = how.needsUpdate = m.visible = true; last = tt; slot = (slot + 1) % n; break;
    }
  });
  return { mesh: m, rock: (x, z, nx, nz, size) => { if (H(x, z) < -.3 || x < AREA.x0 || x > AREA.x1) spots.push([x, z, nx, nz, Math.min(1.3, .35 + size * .5)]); }, spots };
}
