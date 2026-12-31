// The weather: which look is on, how one turns into the next, and everything that falls, blows and drifts through the air.
// JavaScript moves no drop and no leaf. Each of them works out its place in the vertex shader from its own random numbers, the time and the way that
// rain and wind have travelled so far (uFall, uBlow). These ways are added up frame by frame, so the wind may turn or rise without anything jumping.
import * as THREE from '../lib/three.js';
import { H, seeded, sstep } from './terrain.js';
import { ENV, GFX, GLSL_LAND, LAND, LIGHT, TEST, envUniforms, every, pickQ } from './core.js';
import { KEYS, PACKED, WEATHERS, bowAt, lookAt, read, sunAt } from './looks.js';
export { WEATHERS };
// what follows what when the weather changes by itself: [name, seconds]. A shower that grows into a storm comes within the first minutes of a game, the quiet part of the day after it
const DAY = [['clear', 45], ['windy', 35], ['rain', 50], ['storm', 95], ['after', 90], ['clear', 90], ['mist', 90], ['clear', 70], ['windy', 60], ['rain', 80], ['after', 80]];
const CALM = matchMedia('(prefers-reduced-motion: reduce)');
const WRAP = 768;                                          // metres after which uFall and uBlow start again. An eighth of it is a multiple of every box below, so nobody sees the restart (speeds come in eighths)
const BAR = { x: 84, z: 14, turn: .22, w: 7.6, d: 5.6, ridge: 3.3, eave: 3.4, top: 5.5 };   // roof of the beach bar: half width and depth, half length of the ridge, height of edge and ridge above the floor

/* ================= shader functions all parts share ================= */
const U = {
  uLand: LAND, uFall: { value: new THREE.Vector3() }, uVel: { value: new THREE.Vector3(0, -14, 0) }, uBlow: { value: new THREE.Vector2() },
  uLines: { value: 844 }, uSheets: { value: new THREE.Vector2() }, uStrike: { value: new THREE.Vector4(-120, -420, 300, 1) }, uSpark: { value: new THREE.Vector4() }, uSun: { value: new THREE.Color() }, uSky: { value: new THREE.Color() }, uSail: { value: 0 }, uBar: { value: 1.4 }
};
const GLSL_PLACE = `
${GLSL_LAND}
uniform vec3 uFall, uVel;      // way of the rain so far in metres | speed of the drops now, m/s
uniform vec2 uBlow;            // way of the wind so far in metres
uniform float uLines, uBar, uSail;    // height of the picture in lines (pixels of the screen design, so thin things look alike on every phone) | height of the floor of the beach bar | ground under the sail of the smugglers
uniform vec3 uSun, uSky;       // light of the sun and of the sky on a white surface
// point on the ground, far metres in front of the camera
vec2 ahead( float far ) { vec2 f = -vec2( viewMatrix[0].z, viewMatrix[2].z ); return cameraPosition.xz + f * far / max( length( f ), .25 ); }
// the world repeats every box metres: of all copies of a place, take the one around mid. So things stay where they are while the camera moves
vec2 around( vec2 at, vec2 mid, float box ) { return mod( at - mid + box * .5, box ) - box * .5 + mid; }
// size of one pixel in metres, far metres away
float pixel( float far ) { return far * 2. / ( projectionMatrix[1].y * uLines ); }
// height of the roof of the beach bar above a place: four slopes that meet in a ridge. Deep below the ground where there is no roof
float roofAt( vec2 at ) {
  vec2 q = at - vec2( ${BAR.x}., ${BAR.z}. ); q = abs( vec2( q.x * ${Math.cos(BAR.turn).toFixed(5)} - q.y * ${Math.sin(BAR.turn).toFixed(5)}, q.x * ${Math.sin(BAR.turn).toFixed(5)} + q.y * ${Math.cos(BAR.turn).toFixed(5)} ) );
  float s = max( q.y / ${BAR.d.toFixed(1)}, ( q.x - ${BAR.ridge.toFixed(1)} ) / ${(BAR.w - BAR.ridge).toFixed(1)} ); return s < 1. ? uBar + ${BAR.top.toFixed(1)} - ${(BAR.top - BAR.eave).toFixed(1)} * max( s, 0. ) : -50.;
}
// the old sail over the camp in the smugglers' cove (corners: SAIL in cove.js), it rises from the front to the wall behind
float underSail( vec3 p ) { float y = max( p.y, uSail + 2.4 ); vec2 q = abs( p.xz + uVel.xz * ( y - p.y ) / uVel.y - vec2( 126.95, -1.75 ) ); return step( q.x, 3.3 ) * step( q.y, 2.45 ) * step( p.y, uSail + 2.2 + .22 * ( p.z + 4.2 ) ); }
// 1 where a roof keeps the rain away. Slanting rain is followed back to the height of the edge
float underRoof( vec3 p ) { float y = max( p.y, uBar + ${BAR.eave.toFixed(1)} ); return max( step( y, roofAt( p.xz + uVel.xz * ( y - p.y ) / uVel.y ) ), underSail( p ) ); }
// light that drops and spray throw to the eye when it looks in direction d: silver with a hint of the sky, golden only towards the sun
vec3 waterLight( vec3 d ) { vec3 c = E_HOR * .5 + E_MID * 1.1 + E_TOP * .5; float s = max( dot( d, E_SUNDIR ), 0. ); return mix( vec3( dot( c, vec3( .3, .55, .15 ) ) ) * vec3( .97, 1., 1.06 ), c, .3 ) + E_SUNCOL * E_SUNVIS * ( .08 + 1.3 * s * s * s * s ) + E_FLASH * vec3( .3, .34, .45 ); }
const vec4 NOWHERE = vec4( 2., 2., 2., 1. );   // outside of the picture: costs no pixel
`;
const END = `#include <tonemapping_fragment>
  #include <colorspace_fragment>`;
const shader = (vertexShader, fragmentShader, more) => new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: envUniforms(U), vertexShader, fragmentShader, ...more });
// one small shape, drawn n times. Every copy gets four random numbers (seed) and what kinds(i) says (kind)
function copies(position, index, n, rnd, kinds, size = 1) {
  const g = new THREE.InstancedBufferGeometry(), a = new Float32Array(n * 4), b = new Float32Array(n * size);
  for (let i = 0; i < n; i++) { for (let k = 0; k < 4; k++) a[i * 4 + k] = rnd(); if (kinds) b.set(kinds(i), i * size); }
  g.setAttribute('position', new THREE.Float32BufferAttribute(position, 3)); g.setIndex(index); g.setAttribute('seed', new THREE.InstancedBufferAttribute(a, 4)); if (kinds) g.setAttribute('kind', new THREE.InstancedBufferAttribute(b, size));
  g.instanceCount = n; return g;
}
const part = (name, geometry, material, order) => { const m = new THREE.Mesh(geometry, material); m.name = name; m.renderOrder = order; m.frustumCulled = false; m.visible = false; return m; };
const QUAD = [-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0], QUAD_I = [0, 1, 2, 0, 2, 3];

/* ================= rain: thin streaks in three boxes, one inside the other, in front of the camera ================= */
function makeRain() {
  const rnd = seeded(501), N = 5800, box = [2, 1, 2, 0, 1, 2, 1, 2, 0, 1], g = copies(QUAD, QUAD_I, N, rnd, i => [i % 25 === 24 ? 3 : box[i % 10], rnd()], 2);
  const m = part('rain', g, shader(`#include <common>
    attribute vec4 seed; attribute vec2 kind;       // kind: which box (3 = drips from the roof of the beach bar), random number
    varying vec2 vQ; varying vec4 vC;
    ${GLSL_PLACE}
    void main() {
      vQ = vec2( position.x, position.y );
      if ( kind.x > 2.5 && distance( cameraPosition.xz, vec2( ${BAR.x}., ${BAR.z}. ) ) < 45. ) {
        // beads run along the edge of the reed and fall, for a while also after the rain
        float beat = .5 + .3 * kind.y, u = seed.x * 4., s = fract( E_TIME * beat + seed.w * 64. ) / beat - .1, along = fract( u ) * 2. - 1.; vec2 h = vec2( ${(BAR.w + .05).toFixed(2)}, ${(BAR.d + .05).toFixed(2)} ), l = u < 1. ? vec2( along * h.x, h.y ) : u < 2. ? vec2( along * h.x, -h.y ) : u < 3. ? vec2( h.x, along * h.y ) : vec2( -h.x, along * h.y );
        vec3 p = vec3( ${BAR.x}. + l.x * ${Math.cos(BAR.turn).toFixed(5)} + l.y * ${Math.sin(BAR.turn).toFixed(5)}, uBar + ${(BAR.eave - .12).toFixed(2)} - 4.9 * max( s, 0. ) * s, ${BAR.z}. - l.x * ${Math.sin(BAR.turn).toFixed(5)} + l.y * ${Math.cos(BAR.turn).toFixed(5)} ), to = p - cameraPosition; float far = length( to ), wet = max( smoothstep( seed.w, seed.w + .2, E_RAIN * 1.2 ), step( seed.w, E_WET * .35 ) );
        if ( wet < .01 || p.y < landAt( p.xz ).x ) { gl_Position = NOWHERE; return; }
        p.y += position.y * ( .035 + max( s, 0. ) * .2 ); p += normalize( vec3( -to.z, 0., to.x ) ) * position.x * max( .0035, pixel( far ) * .7 );
        vC = vec4( waterLight( to / far ) * 1.4, wet * .75 * smoothstep( .6, 1.6, far ) * ( 1. - smoothstep( 30., 45., far ) ) ); gl_Position = projectionMatrix * viewMatrix * vec4( p, 1. ); return;
      }
      vec4 box = kind.x < .5 ? vec4( 8., 8., 8., 3.8 ) : kind.x < 1.5 ? vec4( 12., 12., 12., 7.4 ) : vec4( 48., 24., 48., 25. );      // size, distance of its middle from the camera
      float quick = ( 8. + floor( kind.y * 4. ) ) / 8.; vec2 go = ahead( box.w );
      vec3 mid = vec3( go.x, cameraPosition.y + box.y * .2, go.y ), q = mod( seed.xyz * box.xyz + uFall * quick - mid, box.xyz ) - box.xyz * .5, p = q + mid;
      vec3 to = p - cameraPosition, ax = normalize( uVel + ( seed.zxy - .5 ) * vec3( 1.6, 0., 1.6 ) ); float far = length( to ), px = pixel( far ), low = smoothstep( 400., 900., uLines ), len = ( .44 + .16 * E_STORM ) * ( .6 + .8 * kind.y ) * mix( 1.5, 1., low );      // low: 0 on a phone held sideways, there the streaks get longer and softer
      // sheets of denser and thinner rain sweep over the land
      float sheet = texture2D( uNoise, ( p.xz - uBlow ) / 96. ).r;
      float a = smoothstep( seed.w, seed.w + .08, E_RAIN * 1.08 ) * smoothstep( .7, 2.2, far ) * ( 1. - smoothstep( .4, .5, max( abs( q.x ), abs( q.z ) ) / box.x ) ) * mix( .45, 1.15, smoothstep( .3, .7, sheet ) );
      if ( a < .01 || p.y < 0. || underRoof( p + ax * len * .5 ) > .5 ) { gl_Position = NOWHERE; return; }      // the lower end counts, or drops would poke through the reed
      // thin near ones and a fine veil far away; some drops catch more light than others
      float wide = max( .0019, px * mix( .72, .56, smoothstep( 3., 20., far ) ) ) * ( .8 + .4 * kind.y ), catch_ = .35 + 1.1 * fract( kind.y * 7.3 ) * fract( kind.y * 7.3 );
      p += ax * ( position.y - .5 ) * len + normalize( cross( ax, to ) ) * position.x * wide;
      vC = vec4( waterLight( to / far ) * ( 1.25 - .2 * E_STORM ), a * catch_ * mix( .5, .34, smoothstep( 4., 36., far ) ) * ( 1. - .24 * E_STORM ) * mix( .75, 1., low ) * envThrough( p ) );      // many drops in a storm: each of them softer, so the pair stays easy to see
      gl_Position = projectionMatrix * viewMatrix * vec4( p, 1. );
    }`, `#include <common>
    varying vec2 vQ; varying vec4 vC;
    void main() { gl_FragColor = vec4( vC.rgb, vC.a * ( 1. - vQ.x * vQ.x ) * smoothstep( 0., .5, vQ.y ) * ( 1. - smoothstep( .92, 1., vQ.y ) ) );
    ${END}
    }`), 950);
  GFX.on(() => { m.userData.all = pickQ(2400, 4600, N) * (CALM.matches ? .6 : 1); }); return m;
}

/* ================= splashes: thin rays of water jump up from a hit, with a soft puff at the foot. Where water stands there is a ring instead of the puff ================= */
function makeSplashes() {
  const P = [], I = []; for (let k = 0; k < 6; k++) { P.push(-1.7321, -1, k, 1.7321, -1, k, 0, 2, k); I.push(k * 3, k * 3 + 1, k * 3 + 2); }      // one triangle just around a round spot of size 1
  const N = 1100, g = copies(P, I, N, seeded(502), i => [i % 2], 1);
  const m = part('splashes', g, shader(`#include <common>
    attribute vec4 seed; attribute float kind; varying vec3 vQ; varying vec4 vC;                    // kind: 0 close to the camera, 1 further away
    ${GLSL_PLACE}
    void main() {
      float t = E_TIME * 2.3 + seed.w * 64., n = mod( floor( t ), 997. ), k = fract( t ), part = position.z, box = kind < .5 ? 10. : 24.;       // number of the hit, its age 0..1
      vec2 at = around( fract( seed.xy + n * vec2( .7548777, .5698403 ) ) * box, ahead( box * .5 + ( kind < .5 ? 1.8 : -.5 ) ), box ); vec4 land = landAt( at );
      vec3 p = vec3( at.x, max( land.x, .03 ), at.y ); bool body = fract( seed.x * 37.7 ) < .035;
      if ( body ) {      // a few jump from head and shoulders of the person and from the back of the dog
        float way = 6.2831853 * fract( seed.z * 17. + n * .618034 ), w = fract( seed.y * 29. + n * .7548777 ); bool dog = seed.y < .35, head = w < .4;
        p = ( dog ? E_DOG + vec3( 0., .6, 0. ) : E_YOU + vec3( 0., head ? 1.8 : 1.52, 0. ) ) + vec3( cos( way ), 0., sin( way ) ) * ( dog ? .13 : head ? .06 : .17 );
      }
      float roof = underRoof( p + vec3( 0., .1, 0. ) ); if ( ! body ) p.y = mix( p.y, roofAt( p.xz ) + .14, roof );
      float far = length( p - cameraPosition ), a = step( fract( seed.w * 7.3 + seed.x ), E_RAIN ) * ( 1. - smoothstep( 16., 23., far ) ) * smoothstep( 1., 2.5, far ), big = ( .6 + .7 * seed.z ) * mix( .6, 1., smoothstep( 3., 9., far ) ), px = pixel( far );
      if ( body ) { a *= 1. - roof; big *= .5; land.w = 0.; } else if ( land.x < 0. ) a *= 1. - smoothstep( .15, .35, E_WAVES );      // on moving water sea.js draws rings instead
      if ( a < .01 ) { gl_Position = NOWHERE; return; }
      vec3 cam = normalize( cameraPosition - p ), light = waterLight( -cam ) * 1.25; float pool = step( .05, land.w * 1.15 - 1.42 + .72 * E_PUDDLE ) * ( 1. - roof ), form = 0.;      // same sum as in land.js: there water stands
      if ( part < .5 && pool > .5 ) {      // ring: lies on the water of a puddle
        float r = big * ( .02 + .085 * sqrt( k ) ); p.xz += position.xy * r; p += cam * .05; a *= ( 1. - k ) * ( 1. - k ) * .24; form = 1.;
      } else if ( part < .5 ) {            // puff: a short white blink
        float r = max( big * ( .022 + .05 * sqrt( k ) ), px * .9 ); vec3 side = normalize( vec3( cam.z, 0., -cam.x ) ); p += side * position.x * r + vec3( 0., 1., 0. ) * ( position.y * .34 + .2 ) * r + cam * .05; a *= max( 1. - k * 2.4, 0. ) * .5;
      } else {                             // rays: up and out, gravity brings them back
        float s = k * .4, way = ( part + seed.z * 5. ) * 1.2566, up = big * ( 1.05 + .6 * fract( part * .37 + seed.y * 5. ) ), wide = ( .25 + .3 * fract( part * .61 + seed.x * 3. ) ) * big;
        vec3 v = vec3( cos( way ) * wide, up - 9.8 * s, sin( way ) * wide ); p += vec3( v.x * s, up * s - 4.9 * s * s, v.z * s ) + cam * .04; float speed = length( v ); vec3 ax = v / speed, side = normalize( cross( ax, cam ) );
        p += side * position.x * max( .0045 * big, px * .62 ) + ax * position.y * max( .01 + .016 * speed, px * 1.5 ); a *= step( s, up / 4.9 ) * ( 1. - k * k ) * step( .25, fract( seed.y * 9.7 + part * .29 ) ) * .8; form = 2.;
      }
      vQ = vec3( position.xy, form ); vC = vec4( light, a * envThrough( p ) ); gl_Position = projectionMatrix * viewMatrix * vec4( p, 1. );
    }`, `#include <common>
    varying vec3 vQ; varying vec4 vC;
    void main() { float r = length( vQ.xy ); gl_FragColor = vec4( vC.rgb, vC.a * ( abs( vQ.z - 1. ) < .5 ? smoothstep( .55, .88, r ) * ( 1. - smoothstep( .88, 1., r ) ) : 1. - smoothstep( .15, 1., r ) ) );
    ${END}
    }`), 940);
  GFX.on(() => { m.userData.all = pickQ(320, 800, N) * (CALM.matches ? .6 : 1); }); return m;
}

/* ================= rain far away: two huge round curtains, one in front of Es Vedra and one far behind it ================= */
function makeCurtains() {
  const P = [], K = [], I = [], NA = 48, rows = [0, .04, .3, .65, 1]; let n = 0;
  for (const ring of [1, 0]) for (let j = 0; j < rows.length; j++) for (let i = 0; i <= NA; i++) { P.push(0, rows[j], 0); K.push(ring, i / NA - .5); if (j && i) { const a = n - NA - 1; I.push(a - 1, a, n, a - 1, n, n - 1); } n++; }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('kind', new THREE.Float32BufferAttribute(K, 2)); g.setIndex(I);
  return part('curtains', g, shader(`#include <common>
    attribute vec2 kind;            // 0 near or 1 far, place around the viewer -.5..5 (0 = open sea)
    uniform vec2 uSheets; varying vec4 vS; varying vec4 vC; varying float vRock;      // vRock: 1 in front of Es Vedra
    ${GLSL_PLACE}
    void main() {
      float R = mix( 330., 1150., kind.x ), turn = kind.y * 6.2831853; vec3 d = vec3( sin( turn ), 0., -cos( turn ) );
      vec3 p = vec3( cameraPosition.x, 0., cameraPosition.z ) + d * R; p.y = position.y * R * mix( .56, .34, kind.x );
      float lean = dot( vec3( -d.z, 0., d.x ), uVel ) / -uVel.y, side = kind.y * 6.2831853 * R + p.y * lean;       // the far rain leans like the near one
      vRock = ( 1. - kind.x ) * smoothstep( .90, .985, dot( d.xz, normalize( vec2( -30., -485. ) - cameraPosition.xz ) ) );
      vS = vec4( side * mix( 5. / 2073.45, 8. / 7225.66, kind.x ) + mix( uSheets.x, uSheets.y, kind.x ), side * mix( 36. / 2073.45, 72. / 7225.66, kind.x ), p.y, position.y );
      float sd = max( dot( normalize( vec3( d.x, .08, d.z ) ), E_SUNDIR ), 0. );
      vec3 air = envSky( normalize( vec3( d.x, .07, d.z ) ) ); vC = vec4( mix( air, E_MID * 1.25, mix( .35, .6, kind.x ) ) + E_SUNCOL * E_SUNVIS * sd * sd * sd * .25, kind.x );
      gl_Position = projectionMatrix * viewMatrix * vec4( p, 1. );
    }`, `#include <common>
    uniform vec3 uFall; varying vec4 vS; varying vec4 vC; varying float vRock;
    void main() {
      float broad = texture2D( uNoise, vec2( vS.x, .21 + .37 * vC.a + vS.z / 2600. ) ).r, fine = texture2D( uNoise, vec2( vS.y, ( vS.z - uFall.y ) / 384. ) ).r;
      float a = smoothstep( .5 - .2 * E_STORM, .85 - .2 * E_STORM, broad + ( fine - .5 ) * .22 ) * ( .72 + .7 * ( fine - .5 ) ) * smoothstep( 0., 1., vS.z / max( cameraPosition.y, 1. ) ) * ( 1. - smoothstep( .45, 1., vS.w ) );      // it falls into the sea: strong down to the horizon, and from there on it melts into the water in front of it
      gl_FragColor = vec4( vC.rgb, a * smoothstep( 0., .5, E_RAIN ) * mix( .62, .85, vC.a ) * ( 1. - .62 * vRock ) );
    ${END}
    }`), 7);
}

/* ================= wisps: soft veils that drift over water and beach. Mist when it is misty, torn spray in a storm, blown dust in dry wind, a little steam when the sun returns to the wet land ================= */
function makeWisps() {
  const N = 30, g = copies(QUAD, QUAD_I, N, seeded(503), i => [i % 3 ? 1 : 0], 1);
  const m = part('wisps', g, shader(`#include <common>
    attribute vec4 seed; attribute float kind; varying vec2 vQ; varying vec4 vC; varying vec3 vP; varying vec4 vN;      // kind: 0 around the pair, 1 further out
    ${GLSL_PLACE}
    void main() {
      float box = kind < .5 ? 32. : 96., quick = ( 1. + floor( seed.w * 3. ) ) / 8.; vec2 mid = ahead( kind < .5 ? 13. : 44. ), at = around( seed.xy * box + uBlow * quick, mid, box ), rim = abs( at - mid ) / box;
      float ground = landAt( at ).x, sea = 1. - smoothstep( -1., .3, ground ), misty = smoothstep( .003, .016, E_MIST ), spray = E_STORM * E_RAIN * mix( .3, 1., sea ), dusty = smoothstep( .5, .85, E_WIND ) * ( 1. - E_WET ) * smoothstep( .1, 1., ground ), steam = E_WET * E_SUNVIS * ( 1. - smoothstep( .0, .25, E_RAIN ) ) * ( 1. - sea ) * ( 1. - misty );
      vec3 p = vec3( at.x, max( ground, 0. ) + sea * .5 * E_WAVES * E_WAVES, at.y ), to = p - cameraPosition; to.y = 0.; float far = length( to ); to /= far; vec3 side = vec3( -to.z, 0., to.x );
      vec2 size = mix( vec2( 7., 1.5 + .5 * steam ), kind < .5 ? vec2( 9., 1.2 ) : vec2( 18., 3.8 ), misty ) * ( .75 + .6 * seed.z );
      float a = max( max( misty * ( kind < .5 ? .62 : .78 ), steam * .34 ), max( spray * ( .34 + .3 * E_GUST ), dusty * ( .14 + .3 * E_GUST ) ) ) * smoothstep( kind < .5 ? 4. : 9., kind < .5 ? 8. : 20., far ) * ( 1. - smoothstep( .36, .5, max( rim.x, rim.y ) ) );
      a *= .55 + .45 * sin( mod( E_TIME * .21, 6.2831853 ) + seed.w * 40. );                                    // they come and go
      { vec2 ab = E_YOU.xz - cameraPosition.xz, ac = at - cameraPosition.xz; float l = max( length( ab ), .1 ); ab /= l; a *= 1. - .86 * ( 1. - smoothstep( .5, 3., dot( ac, ab ) - l ) ) * ( 1. - smoothstep( size.x * .35, size.x * .95, abs( ac.x * ab.y - ac.y * ab.x ) ) ) * step( l, 16. ); }      // never a white wall in front of the pair
      if ( a < .01 ) { gl_Position = NOWHERE; return; }
      p += side * position.x * size.x; p.y += max( landAt( p.xz ).x, 0. ) - max( ground, 0. ) + ( position.y - .1 ) * size.y + seed.w * .5 * misty;      // it leans with the slope
      float sd = max( dot( to, normalize( E_SUNDIR ) ), 0. ); vec3 fog = envSky( normalize( vec3( to.x, .12, to.z ) ) ) * 1.16 + E_SUNCOL * E_SUNVIS * sd * sd * .2, dust = vec3( .85, .67, .44 ) * ( uSky + uSun * .5 ) + E_SUNCOL * E_SUNVIS * sd * sd * .25;
      vC = vec4( mix( mix( fog, waterLight( to ) * .85, spray ), dust, dusty * ( 1. - misty ) ), a * mix( 1., envThrough( p ), .6 ) );
      vQ = position.xy; vN = vec4( vec2( position.x * size.x * mix( 1., .5, spray ), position.y * size.y * mix( 1.6, 3.2, spray ) ) / mix( 13., 34., kind ) + seed.zw * 7., fract( E_TIME * vec2( .011, .007 ) ) + vec2( uBlow.x + uBlow.y, uBlow.y - uBlow.x ) / 128. ); vP = p; gl_Position = projectionMatrix * viewMatrix * vec4( p, 1. );
    }`, `#include <common>
    varying vec2 vQ; varying vec4 vC; varying vec3 vP; varying vec4 vN;
    ${GLSL_LAND}
    void main() {
      vec2 e = vec2( vQ.x, vQ.y * 2. - 1. ); float r = 1. - dot( e, e ); if ( r <= 0. ) discard;
      float n = texture2D( uNoise, vN.xy + vN.zw ).r * .56 + dot( texture2D( uNoise, vN.xy * 2.9 - vN.wz ).rg, vec2( .32, .14 ) );
      float ground = landAt( vP.xz ).x, soft = smoothstep( 0., .55, vP.y - max( ground, 0. ) - ( 1. - smoothstep( -1., .3, ground ) ) * .45 * E_WAVES * E_WAVES );          // melts into ground and waves instead of being cut off by them
      gl_FragColor = vec4( vC.rgb, vC.a * soft * smoothstep( .4, .72, n + r * .16 ) * smoothstep( 0., .75, r ) );
    ${END}
    }`), 12);
  GFX.on(() => { g.instanceCount = pickQ(12, 21, N); }); return m;
}

/* ================= leaves and grains of sand that travel with the wind ================= */
// blade left and right of the middle rib; the edges stand up a little, stem and tip bend down
const LEAF = [0, 1, -.25, -.31, .3, .08, 0, .3, 0, .31, .3, .08, -.27, -.45, .11, 0, -.45, 0, .27, -.45, .11, 0, -1.25, -.17], LEAF_I = [0, 1, 2, 0, 2, 3, 1, 4, 5, 1, 5, 2, 2, 5, 6, 2, 6, 3, 4, 7, 5, 5, 7, 6], LEAVES = 140;
function makeFlakes() {
  const rnd = seeded(504), N = 460, g = copies(LEAF, LEAF_I, N, rnd, i => [i < LEAVES ? 0 : 1], 1);
  const m = part('flakes', g, shader(`#include <common>
    attribute vec4 seed; attribute float kind; varying vec4 vC;      // kind: 0 leaf, 1 grain
    ${GLSL_PLACE}
    void main() {
      bool leaf = kind < .5; float box = leaf ? 24. : 12., quick = ( leaf ? 3. + floor( seed.z * 4. ) : 6. + floor( seed.z * 3. ) ) / 8.;
      float ph = seed.w * 40., many = leaf ? ( E_WIND - .2 ) * ( 1.1 + 1.1 * E_GUST ) : ( E_WIND - .3 ) * ( 1.1 + 1.6 * E_GUST );
      vec2 at = seed.xy * box + uBlow * quick; if ( leaf ) at += vec2( sin( mod( E_TIME * .9, 6.2831853 ) + ph ), cos( mod( E_TIME * .7, 6.2831853 ) + ph * 1.7 ) ) * .5; at = around( at, ahead( box * .48 ), box );
      vec4 land = landAt( at ); float hop = abs( sin( mod( E_TIME * ( .8 + seed.z ), 6.2831853 ) + ph ) ), high = leaf ? .05 + hop * hop * ( .3 + 2.2 * seed.w * seed.w * E_WIND + 1.2 * E_GUST ) : .02 + ( .1 + .5 * seed.w * seed.w ) * ( .5 + E_GUST ) * ( .4 + .6 * hop );
      vec3 p = vec3( at.x, max( land.x, 0. ) + high, at.y ), to = p - cameraPosition; float far = length( to );
      float a = smoothstep( seed.z * .9, seed.z * .9 + .12, many ) * smoothstep( .8, 2., far ) * ( 1. - smoothstep( .42, .5, max( abs( at.x - ahead( box * .48 ).x ), abs( at.y - ahead( box * .48 ).y ) ) / box ) );
      if ( ! leaf ) a *= smoothstep( .3, .8, land.z ) * ( 1. - E_WET ) * step( .1, land.x );
      if ( a < .02 ) { gl_Position = NOWHERE; return; }
      vec3 col;
      if ( leaf ) {
        float s = ( .055 + .045 * seed.w ) * a, a1 = E_TIME * ( 2. + 4. * seed.z ) + ph, a2 = E_TIME * ( 1. + 2. * seed.w ) + ph * 2.; a1 = mod( a1, 6.2831853 ); a2 = mod( a2, 6.2831853 );
        mat3 rx = mat3( 1., 0., 0., 0., cos( a1 ), sin( a1 ), 0., -sin( a1 ), cos( a1 ) ), ry = mat3( cos( a2 ), 0., -sin( a2 ), 0., 1., 0., sin( a2 ), 0., cos( a2 ) );
        vec3 n = ry * rx * normalize( vec3( -position.x * 1.1, position.y * .3, 1. ) ); p += ry * rx * position * s; float l = dot( n, E_SUNDIR );
        vec3 dry = mix( mix( vec3( .33, .19, .07 ), vec3( .2, .2, .07 ), step( .5, seed.x ) ), vec3( .5, .26, .06 ), step( .8, seed.y ) ); col = dry * ( uSky * 1.2 + uSun * ( abs( l ) * ( l > 0. ? 1. : .75 ) + .15 ) ); a = 1.;
      } else {
        vec3 ax = normalize( vec3( E_WINDX, .12 * ( hop - .5 ), E_WINDZ ) ), side = normalize( cross( ax, to ) ); p += ax * position.y * ( .04 + .1 * E_GUST ) + side * position.x * 2.3 * max( .0025, pixel( far ) * .5 );
        col = vec3( .74, .55, .33 ) * ( uSky + uSun * .5 ); a *= .55;
      }
      vC = vec4( envAir( col, p ), a ); gl_Position = projectionMatrix * viewMatrix * vec4( p, 1. );
    }`, `#include <common>
    varying vec4 vC;
    void main() { gl_FragColor = vC;
    ${END}
    }`), 14);
  GFX.on(() => { m.userData.all = pickQ(240, 400, N); }); return m;
}

/* ================= wind you can see: sand that snakes over the beach, spray torn from the waves ================= */
function makeStreamers() {
  const P = [], I = [], S = 14; for (let i = 0; i <= S; i++) { P.push(-1, i / S, 0, 1, i / S, 0); if (i) { const a = i * 2; I.push(a - 2, a - 1, a + 1, a - 2, a + 1, a); } }
  const N = 76, g = copies(P, I, N, seeded(505)), box = '24.';
  const m = part('streamers', g, shader(`#include <common>
    attribute vec4 seed; varying vec2 vQ; varying vec4 vC; varying float vT;
    ${GLSL_PLACE}
    void main() {
      float y = position.y; vec2 mid = ahead( 11. ), at = around( seed.xy * ${box} + uBlow * ( 5. + floor( seed.w * 4. ) ) / 8., mid, ${box} ), w = vec2( E_WINDX, E_WINDZ ), over = vec2( -w.y, w.x );
      vec4 here = landAt( at ); float far = distance( at, cameraPosition.xz ), sand = smoothstep( .25, .8, here.z ) * smoothstep( .1, .5, here.x ) * ( 1. - E_WET ), sea = 1. - smoothstep( -.7, -.1, here.x );
      float a = smoothstep( .35, .85, E_WIND ) * smoothstep( 1.5, 4.5, far ) * ( 1. - smoothstep( .36, .5, max( abs( at.x - mid.x ), abs( at.y - mid.y ) ) / ${box} ) ) * mix( sand, sea * ( .14 + .46 * E_STORM ), sea ) * ( .8 + .35 * E_GUST );
      if ( a < .02 ) { gl_Position = NOWHERE; return; }
      float bend = ( sin( y * 4.5 + mod( E_TIME * 1.7, 6.2831853 ) + seed.w * 30. ) + .5 * sin( y * 11. - mod( E_TIME * 2.9, 6.2831853 ) + seed.z * 30. ) ) * .2; at += w * ( y - .5 ) * mix( 3.4 + 4. * seed.z, 1.7 + 1.5 * seed.z, sea ) + over * ( position.x * ( .22 + .5 * seed.x * seed.z ) * ( .5 + y ) + bend );
      a *= smoothstep( .3, 1.3, min( distance( at, E_YOU.xz ), distance( at, E_DOG.xz ) + .3 ) );      // the pair breaks the wind: around their feet the sand is thin, or they would seem to stand without shoes
      vec3 p = vec3( at.x, max( landAt( at ).x, sea * ( .05 + .5 * E_WAVES * E_WAVES ) ) + .05 + .1 * seed.w * y, at.y ), d = normalize( p - cameraPosition ); p -= d * .1; float s = max( dot( d, E_SUNDIR ), 0. );
      vC = vec4( envAir( mix( vec3( .92, .74, .5 ), vec3( .95 ), sea ) * ( uSky * 1.25 + uSun * ( .22 + .53 * smoothstep( .1, .5, E_SUNDIR.y ) ) ) + E_SUNCOL * E_SUNVIS * s * s * .3, p ), a * mix( .36, .7, smoothstep( 3., 9., far ) ) );
      vQ = vec2( position.x, y ); vT = seed.z * 9.; gl_Position = projectionMatrix * viewMatrix * vec4( p, 1. ); vec4 q = projectionMatrix * viewMatrix * vec4( p - d * min( .5, far * .1 ), 1. ); gl_Position.z = q.z / max( q.w, .01 ) * gl_Position.w;      // it lies on uneven ground: no teeth where the two cut each other
    }`, `#include <common>
    varying vec2 vQ; varying vec4 vC; varying float vT;
    void main() {
      float n = texture2D( uNoise, vec2( vQ.y * .34 - fract( E_TIME * .42 ), vQ.x * .1 + vT ) ).r * .55 + texture2D( uNoise, vec2( vQ.y * .17 - fract( E_TIME * .2 ), vQ.x * .26 + vT ) ).b * .45;
      gl_FragColor = vec4( vC.rgb, vC.a * ( 1. - vQ.x * vQ.x ) * smoothstep( 0., .3, vQ.y ) * ( 1. - smoothstep( .55, 1., vQ.y ) ) * smoothstep( .34, .7, n ) * .85 );
    ${END}
    }`), 8);
  GFX.on(() => { g.instanceCount = pickQ(28, 56, N); }); return m;
}

/* ================= lightning: a jagged line with branches and a soft halo. The shape comes from one random number per strike. The light in the clouds is made in sky.js (ENV.flash, ENV.bolt) ================= */
function makeBolt() {
  const P = [], I = []; let n = 0; const strand = (id, seg) => { for (let i = 0; i <= seg; i++) { P.push(-1, i / seg, id, 1, i / seg, id); if (i) I.push(n - 2, n - 1, n + 1, n - 2, n + 1, n); n += 2; } };
  strand(0, 80); for (let b = 1; b <= 7; b++) strand(b, 18); for (let b = 8; b <= 13; b++) strand(b, 8); strand(20, 20); strand(21, 1);       // 0 main line, 1..7 branches, 8..13 twigs, 20 halo, 21 light on the water
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I);
  return part('bolt', g, shader(`#include <common>
    uniform vec4 uStrike, uSpark; varying vec4 vQ; varying float vA;       // uStrike: foot x z, height, random number | uSpark: brightness, how far it has grown down, brightness of the halo
    ${GLSL_PLACE}
    float r1( float n ) { return fract( sin( n * 12.9898 + uStrike.w ) * 43758.5453 ); }
    // zigzag with finer and finer teeth; long and short stretches take turns
    float zig( float t, float s, float f ) { float a = 0., w = 1.; t += .055 * sin( t * 14. + 6.28 * r1( s + 5. ) ) + .03 * sin( t * 31. + 6.28 * r1( s + 9. ) ); for ( int i = 0; i < 5; i ++ ) { float x = t * f, k = floor( x ); a += w * ( mix( r1( k + s ), r1( k + 1. + s ), x - k ) - .5 ); w *= .56; f *= 2.1; s += 37.; } return a; }
    vec2 trunk( float t ) { return vec2( zig( t, 3., 3. ) * .27 * ( 1. - smoothstep( .8, 1.02, t ) ) + ( 1. - t ) * ( r1( 91. ) - .5 ) * .5, 1. - t ); }
    vec2 branch( float id, float t ) {
      float from = .1 + .64 * r1( id * 5.7 ), way = r1( id * 3.1 ) < .5 ? -1. : 1., len = ( .14 + .26 * r1( id * 7.9 ) ) * ( 1.15 - from ), lean = .4 + .75 * r1( id * 9.3 );
      return trunk( from ) + vec2( way * lean, -1. ) * t * len + vec2( 1., way * lean ) * zig( t, id * 50., 3. ) * len * .5 * min( t * 4., 1. );
    }
    vec2 line( float id, float t ) {
      if ( id < .5 || id > 19.5 ) return trunk( t );
      if ( id < 7.5 ) return branch( id, t );
      float from = .25 + .4 * r1( id * 4.3 ), way = r1( id * 6.1 ) < .5 ? -1. : 1., len = .05 + .07 * r1( id * 2.9 );
      return branch( id - 7., from ) + vec2( way * .8, -1. ) * t * len + vec2( 1., way * .8 ) * zig( t, id * 50., 3. ) * len * .4 * min( t * 4., 1. );
    }
    void main() {
      vec3 foot = vec3( uStrike.x, 0., uStrike.y ), to = foot - cameraPosition; to.y = 0.; float far = length( to ); to /= far; vec3 side = vec3( -to.z, 0., to.x ); float id = position.z, t = position.y, H = uStrike.z, px = pixel( far );
      if ( id > 20.5 ) {      // light on the water between the foot and the viewer
        vec3 p = foot - to * far * mix( 0., .82, t ); float w = ( 5. + 9. * t ) * far * .0022; p += side * position.x * w * mix( 2.2, .5, t ); p.y = .3 + .55 * E_WAVES * E_WAVES; vQ = vec4( position.x, t, id, 0. ); vA = uSpark.z * .6; gl_Position = projectionMatrix * viewMatrix * vec4( p, 1. ); return;
      }
      bool halo = id > 19.5; float e = id < .5 ? .5 / 80. : halo ? .06 : id < 7.5 ? .5 / 18. : .5 / 8.; vec2 a = line( id, max( t - e, 0. ) ), b = line( id, min( t + e, 1. ) ), c = halo ? ( a + b + line( id, t ) ) / 3. : line( id, t ), n = normalize( vec2( b.y - a.y, a.x - b.x ) );
      float w = id < .5 ? 1.9 * px * ( 1.15 - .3 * t ) : id < 7.5 ? 1.25 * px * ( 1.1 - .7 * t ) : halo ? 34. * px : .9 * px * ( 1. - .6 * t );
      vec2 s = c * H + n * position.x * w; vec3 p = foot + side * s.x + vec3( 0., s.y, 0. );
      vA = ( halo ? uSpark.z * .22 : uSpark.x * ( id < .5 ? 1. : id < 7.5 ? .55 * ( 1. - .75 * t ) : .3 * ( 1. - .8 * t ) ) ) * ( .35 + .65 * envThrough( p ) ) * ( 1. - smoothstep( .82, 1., s.y / H ) );
      vQ = vec4( position.x, t, id, id < .5 || halo ? t : id < 7.5 ? .2 + .6 * t : .45 + .5 * t ); gl_Position = projectionMatrix * viewMatrix * vec4( p, 1. );
    }`, `#include <common>
    uniform vec4 uSpark; varying vec4 vQ; varying float vA;
    void main() {
      float x = abs( vQ.x ), a; vec3 c;
      if ( vQ.z < 19.5 ) { a = 1. - smoothstep( .25, 1., x ); c = vec3( 7.5, 7.8, 10. ); }
      else if ( vQ.z < 20.5 ) { a = exp( -x * x * 7. ) * ( 1. - x ); c = vec3( 1.5, 1.8, 3.6 ); }
      else { a = ( 1. - x * x ) * ( 1. - vQ.y ) * smoothstep( .35, .8, texture2D( uNoise, vec2( vQ.x * .3, sqrt( vQ.y ) * 5. + E_TIME * .2 ) ).g ); c = vec3( 1.7, 1.9, 2.8 ); }
      gl_FragColor = vec4( c * a * vA * step( vQ.w, uSpark.y ), 1. );
    ${END}
    }`, { blending: THREE.AdditiveBlending }), 9);
}

/* ================= how one weather turns into the next ================= */
// Bad weather announces itself: the wind rises, then the clouds close, then it rains. It leaves the other way round: the rain ends, the sky opens, the wind dies down, a rainbow comes last.
// All values of a look belong to one group; a group changes during its part of the whole time. wet and puddle are not here: the ground follows the rain at its own pace
const GROUPS = ['sky', 'air', 'sea', 'fall', 'last'], GROUP_OF = { wind: 'air', dust: 'air', waves: 'sea', rain: 'fall', storm: 'fall', rainbow: 'last' };
const WHEN = {
  worse: { air: [0, .5], sea: [.1, .8], sky: [.12, .8], fall: [.55, 1], last: [0, .3] },
  better: { air: [.3, 1], sea: [.35, 1], sky: [.08, .95], fall: [0, .5], last: [.5, 1] },
  other: { air: [0, .7], sea: [.1, .9], sky: [0, 1], fall: [0, 1], last: [.1, 1] }
};
const FIELD = Object.fromEntries(KEYS.map(([key, at, size]) => [key, { key, at, size, group: GROUPS.indexOf(GROUP_OF[key] || 'sky'), out: key in ENV ? (size === 1 ? 1 : 3) : 0 }])), FIELDS = Object.values(FIELD);
const smooth = x => { x = Math.min(1, Math.max(0, x)); return x * x * (3 - 2 * x); }, hash = n => { const x = Math.sin(n * 127.1) * 43758.5453; return x - Math.floor(x); };
// gusts: a quick rise and a slow fall every few seconds, none like the other
function gustAt(t) {
  let g = 0; for (let i = 0; i < 2; i++) { const T = i ? 13.7 : 7.9, n = Math.floor(t / T), up = .9 + hash(n * 3 + i), s = t - n * T - hash(n + i * 50) * T * .3; if (s > 0) g = Math.max(g, (.4 + .6 * hash(n * 7 + i * 9)) * Math.min(1, s / up) * Math.exp(-Math.max(0, s - up) / 1.7)); }
  return g;
}
// light of a strike, s seconds old: a hard flare, a short dark moment, a softer second one that dies away
const flare = (s, rise, fall) => s <= 0 ? 0 : Math.min(1, s / rise) * Math.exp(-Math.max(0, s - rise) / fall);
const shine = s => flare(s, .035, .085) + .7 * flare(s - .2, .04, .15);

export function buildWeather({ world, camera, renderer }) {
  // every weather at the present time of day, and how much of each is in the picture (one row for each group). So the hour may move on while the weather changes
  const looks = WEATHERS.map(w => PACKED.gold[w].slice()), share = GROUPS.map(() => WEATHERS.map((_, i) => i ? 0 : 1)), old = GROUPS.map(() => WEATHERS.map((_, i) => i ? 0 : 1));
  const now = PACKED.gold.clear.slice(), at = key => now[FIELD[key].at], listeners = [], thunder = [], HOUR = { gold: .68 };
  let name = 'clear', to = looks[0], k = 1, span = 30, when = WHEN.other, auto = true, step = 0, left = DAY[0][1], wet = 0, pool = 0, scene_ = 'world';
  let hour = HOUR.gold, goal = HOUR.gold, pace = 0, rush = 1;                                // time of day 0..1, where it is going, how fast it moves right now, how hard it is pulled
  U.uBar.value = H(BAR.x, BAR.z); U.uSail.value = H(126.6, -3.4); ENV.windX = .72; ENV.windZ = .694;
  const rain = makeRain(), splashes = makeSplashes(), curtains = makeCurtains(), wisps = makeWisps(), flakes = makeFlakes(), streamers = makeStreamers(), bolt = makeBolt(); world.add(rain, splashes, curtains, wisps, flakes, streamers, bolt);

  /* ---------- the change ---------- */
  function go(n, seconds = 30) {
    const i = WEATHERS.indexOf(n); if (i < 0) return; const wild = a => read(a, 'rain') + read(a, 'storm'), other = n !== name, d = wild(looks[i]) - wild(now);
    share.forEach((s, g) => { for (let j = 0; j < s.length; j++) old[g][j] = s[j]; }); name = n; to = looks[i]; span = seconds; k = seconds > 0 ? 0 : 1;
    when = d > .05 ? WHEN.worse : d < -.05 ? WHEN.better : WHEN.other; blend(); if (k === 1) { wet = at('wet'); pool = at('puddle'); } if (other) for (const f of listeners) f(n);
  }
  function blend() {
    const goal_ = WEATHERS.indexOf(name);
    for (let g = 0; g < GROUPS.length; g++) { const w = when[GROUPS[g]], e = k >= 1 ? 1 : smooth((k - w[0]) / (w[1] - w[0])), s = share[g], o = old[g]; for (let j = 0; j < s.length; j++) s[j] = o[j] * (1 - e) + (j === goal_ ? e : 0); }
    for (const f of FIELDS) { const s = share[f.group]; for (let i = f.at; i < f.at + f.size; i++) { let v = 0; for (let j = 0; j < s.length; j++) if (s[j] > 0) v += looks[j][i] * s[j]; now[i] = v; } }
  }
  /* ---------- the hour ---------- */
  // T: 0 morning .. .68 golden hour .. .84 dusk .. 1 moonlight. seconds: how long the change takes, 0 at once. May be called again and again, the way there stays smooth
  function daylight(T, seconds = 9) {
    T = Math.min(1, Math.max(0, +T || 0)); if (seconds > 0) { if (T !== goal) { goal = T; rush = 5.8 / seconds; } return; }
    if (T === hour && T === goal) return; hour = goal = T; pace = 0; WEATHERS.forEach((w, i) => lookAt(looks[i], w, hour)); blend(); wet = k >= 1 ? at('wet') : wet; if (scene_ === 'world') apply('world');
  }
  // like a weight on a soft spring: sets off gently, never swings beyond the goal and follows a goal that moves
  function turnClock(dt) {
    if (hour === goal) return false; const e = Math.exp(-rush * dt), x = hour - goal, c = pace + rush * x; hour = goal + (x + c * dt) * e; pace = (pace - rush * c * dt) * e;
    if (Math.abs(hour - goal) < .0005 && Math.abs(pace) < .002) { hour = goal; pace = 0; } WEATHERS.forEach((w, i) => lookAt(looks[i], w, hour)); return true;
  }
  const follow = (v, goal, up, down) => v + Math.min(up, Math.max(-down, goal - v));

  /* ---------- lightning ---------- */
  const V = new THREE.Vector3(), home = new THREE.Vector3(), hit = { age: 99, power: 0, dir: new THREE.Vector3() }; let flash = 0, next = 5, turned = false;
  // hidden: stays inside the clouds, only the sky lights up
  function strike(power = .9, hidden = false) {
    if (CALM.matches) return; const c = camera.position; V.set(0, 0, -1).applyQuaternion(camera.quaternion);
    const view = Math.atan(Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) * camera.aspect) * .8, far = 430 + Math.random() * 480; let a = Math.atan2(V.x, -V.z) + (Math.random() * 2 - 1) * view;
    if (c.z - Math.cos(a) * far > -120) a = (Math.random() * 2 - 1) * 1.1;                     // over land there is no strike: then it happens behind the viewer, out at sea
    const x = c.x + Math.sin(a) * far, z = c.z - Math.cos(a) * far, high = far * .74 + 40; U.uStrike.value.set(x, z, high, Math.floor(Math.random() * 500));
    ENV.bolt[0] = x; ENV.bolt[1] = far * (hidden ? .26 : .38); ENV.bolt[2] = z;      // here the clouds light up: low enough for the picture of an upright phone
    hit.dir.set(x - c.x, high * 1.15, z - c.z).normalize(); hit.age = 0; hit.power = power; hit.hidden = hidden; next = 8 + Math.random() * 13; for (const f of thunder) f(far, power);
  }

  /* ---------- values for all shaders ---------- */
  const light = (l, key, i, f) => { l.color.fromArray(now, FIELD[key].at); l.intensity = at(i) * f; };
  // The picture of the sky that lights people and things is a little older than the sky itself and follows it by LIGHT.level. Land, plants and pools work out their light from the colours of the moment: they read the plain number outside the drawing.
  // depth: the mirror of the sea is drawn while the world is being drawn
  const first = world.onBeforeRender, last = world.onAfterRender; let depth = 0, plain = 1;
  world.onBeforeRender = (r, s, c, t) => { if (depth++ === 0) { plain = world.environmentIntensity; world.environmentIntensity = plain * (LIGHT.level ? LIGHT.level() : 1); } first.call(world, r, s, c, t); };
  world.onAfterRender = (r, s, c) => { last.call(world, r, s, c); if (--depth === 0) world.environmentIntensity = plain; };
  // writes a look into the values all shaders read. scene: 'world' or 'cave'
  function apply(scene) {
    const inside = scene === 'cave', L = inside ? PACKED.cave : now; scene_ = scene; sunAt(ENV.sunDir, inside ? HOUR.gold : hour);
    for (const f of FIELDS) { if (f.out === 1) ENV[f.key] = L[f.at]; else if (f.out) { const v = ENV[f.key]; v[0] = L[f.at]; v[1] = L[f.at + 1]; v[2] = L[f.at + 2]; } }
    renderer.toneMappingExposure = 1; ENV.flash = inside ? 0 : flash; ENV.gild = ENV.sunVis * (1 - sstep(.15, .6, ENV.sunDir[1])); if (inside) return;
    if (ENV.night > .5) ENV.bow.set(ENV.moonDir); else bowAt(ENV.bow, hour);
    ENV.wet = wet; ENV.puddle = pool;
    // between sun and moon the light goes out for a moment, so nobody sees the shadows turn round
    const dark = ENV.night - .5; light(LIGHT.sun, 'sun', 'sunI', Math.min(1, (dark > 0 ? dark * 2.6 : -dark * 7) + .02)); light(LIGHT.fill, 'fill', 'fillI', 1);
    LIGHT.hemi.color.fromArray(now, FIELD.amb.at); LIGHT.hemi.groundColor.fromArray(now, FIELD.ground.at); LIGHT.hemi.intensity = at('ambI') * (1 + flash * 1.4); world.environmentIntensity = at('envI') * (1 + flash * .7); depth = 0;
    // a strike lights the land from its own side: the soft light from behind takes over that job for a moment
    if (flash > .003) { if (!turned) { home.copy(LIGHT.fill.position); turned = true; } const c = LIGHT.fill.color, i = LIGHT.fill.intensity, f = flash * 1.5; LIGHT.fill.position.copy(home).setLength(i * 100).addScaledVector(hit.dir, f * 100); c.setRGB((c.r * i + .72 * f) / (i + f), (c.g * i + .82 * f) / (i + f), (c.b * i + 1.1 * f) / (i + f)); LIGHT.fill.intensity = i + f; }
    else if (turned) { LIGHT.fill.position.copy(home); turned = false; }
    U.uSun.value.copy(LIGHT.sun.color).multiplyScalar(LIGHT.sun.intensity / Math.PI); U.uSky.value.copy(LIGHT.hemi.color).multiplyScalar(LIGHT.hemi.intensity / Math.PI);
  }
  apply('world');

  every((dt, tt) => {
    ENV.time = tt;
    const later = turnClock(dt); if (k < 1) { k = Math.min(1, k + dt / span); blend(); } else if (later) blend();
    if (k >= 1 && auto && (left -= dt) < 0) { step = (step + 1) % DAY.length; left = DAY[step][1]; go(DAY[step][0], 30 + Math.random() * 8); }
    const w = at('wind'), r = at('rain'), st = at('storm'), calm = CALM.matches ? .4 : 1;
    // the ground gets wet within seconds and dries within minutes, puddles last longest
    const dew = read(to, 'rain') > .1 ? 0 : 1; wet = follow(wet, read(to, 'wet'), dt * (.012 * dew + .16 * r), dt * (.01 + .008 * w)); pool = follow(pool, read(to, 'puddle'), dt * (.004 * dew + .06 * r), dt * .0075);
    ENV.gust += (gustAt(tt) * Math.min(1, w * 1.15) * calm - ENV.gust) * (1 - Math.exp(-dt * 3.5)); ENV.windT += dt * (.35 + w * 1.6 + ENV.gust);
    ENV.cloudX -= ENV.windX * dt * (1.5 + 9 * w); ENV.cloudZ -= ENV.windZ * dt * (1.5 + 9 * w);
    // ways of rain and wind
    const side = w * 5 + ENV.gust * 4.5, air = (w * 8 + ENV.gust * 7) * calm, v = U.uVel.value.set(ENV.windX * side, -13 - 5 * st, ENV.windZ * side), f = U.uFall.value, b = U.uBlow.value, s = U.uSheets.value;
    f.x = (f.x + v.x * dt) % WRAP; f.y = (f.y + v.y * dt) % WRAP; f.z = (f.z + v.z * dt) % WRAP; b.x = (b.x + ENV.windX * air * dt) % WRAP; b.y = (b.y + ENV.windZ * air * dt) % WRAP; s.x = (s.x - air * dt * .0011) % 1; s.y = (s.y - air * dt * .0004) % 1;
    // lightning
    if (st > .6 && (next -= dt) < 0) strike(.55 + Math.random() * .45, Math.random() < .35); hit.age += dt; const g = hit.age < 2 ? shine(hit.age) * hit.power : 0; flash += (g * .5 - flash) * (1 - Math.exp(-dt * (g * .5 > flash ? 30 : 14)));
    U.uSpark.value.set(g, Math.min(1, hit.age / .05), g, 0);
    U.uLines.value = innerHeight * Math.max(1, Math.min(renderer.getPixelRatio(), 1.25));
    // a wide picture shows more of the world and so more drops at once: then fewer are drawn, and the rain looks equally dense on every screen
    const few = Math.min(1, Math.max(.5, .72 / Math.sqrt(camera.aspect))); rain.geometry.instanceCount = rain.userData.all * few | 0; splashes.geometry.instanceCount = splashes.userData.all * few | 0;
    splashes.visible = r > .01; rain.visible = r > .01 || (wet > .1 && Math.abs(camera.position.x - BAR.x) < 45 && Math.abs(camera.position.z - BAR.z) < 45); curtains.visible = r > .02; wisps.visible = at('mist') > .003 || st > .05 || w > .5 || wet > .05;
    flakes.visible = w > .2; flakes.geometry.instanceCount = wet > .98 ? LEAVES : flakes.userData.all; streamers.visible = w > .35; bolt.visible = !hit.hidden && g > .015;
  });
  const W = {
    apply, go, daylight, get hour() { return hour; }, get name() { return name; }, get settled() { return k >= 1; }, read: n => read(now, n),
    // for the settings: list = everything the player can choose, choice = what is chosen, onChange(f) calls f(name) whenever a new weather begins
    list: ['auto', ...WEATHERS], get choice() { return auto ? 'auto' : name; }, onChange: f => { listeners.push(f); },
    choose(c, seconds) { if (c === 'night') c = 'clear'; auto = c === 'auto'; if (auto) { step = 0; left = DAY[0][1]; go('clear', seconds); } else go(c, seconds); },
    flash: strike, onStrike: f => { thunder.push(f); }                                         // onStrike: f(metres away, power), for the sound of thunder
  };
  if (TEST.has('wx')) W.choose(TEST.get('wx'), 0); return W;
}
