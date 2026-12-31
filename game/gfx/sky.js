// Sky, sun, moon, clouds and the three lights of the world.
import * as THREE from '../lib/three.js';
import { ENV, GFX, LIGHT, LITE, envUniforms, every } from './core.js';
import { sstep } from './terrain.js';

// The shadow box ends somewhere on the ground: let the shadows fade out there instead of stopping at a line.
{
  const C = THREE.ShaderChunk, was = 'return mix( 1.0, shadow, shadowIntensity );';
  C.shadowmap_pars_fragment = C.shadowmap_pars_fragment.replace(was, `vec2 rim = min( shadowCoord.xy, 1.0 - shadowCoord.xy );
		return mix( 1.0, shadow, shadowIntensity * smoothstep( 0.0, 0.08, min( rim.x, rim.y ) ) );`);
  if (!C.shadowmap_pars_fragment.includes('rim.x')) console.warn('gfx: edge of the shadows not replaced');
}

const SKY_V = `#include <common>
varying vec3 vDir;
void main() {
  vDir = ( modelMatrix * vec4( position, 0. ) ).xyz;
  vec4 p = projectionMatrix * vec4( mat3( viewMatrix ) * vDir, 1. );
  gl_Position = p.xyww;       // as far away as possible: every solid thing covers it
}`;

/* The clouds come from photographs of real skies (see CREDITS.txt). Of each photo only the clouds are left: grey is the light on them, alpha how much of them there is.
   The blue behind them, their colours and the hour are painted here, so three photos are enough for every hour and weather:
   gx_sky_photo_fair   a fine day: heaps in rows, small far out, large overhead
   gx_sky_photo_many   more of them, for windy days and after the rain
   gx_sky_photo_deck   a closed ceiling (grey only)
   All go once around the horizon; rows lie closer together at the horizon: v = ( height / 90 degrees ) ^ .72. The sun of the photo stands in the middle. _m: half the size, for phones.
   In a settled weather no pixel reads more than one of them. */
const SKY_F = `#include <common>
varying vec3 vDir;
uniform sampler2D uFair, uMany, uDeck;
uniform vec4 uMuch;      // how much there is of each photo, 0..1: fair, many, deck | how far the sky has turned with the wind, in turns

float starHash( vec2 p ) { p = fract( p * vec2( .1031, .1030 ) ); p += dot( p, p.yx + 33.33 ); return fract( ( p.x + p.y ) * p.x ); }

#ifndef SKY_BAKE
/* ---------- night ---------- */
// stars sit in the cells of a grid on the six sides of a cube, so they have the same size everywhere
vec3 stars( vec3 d ) {
  vec3 a = abs( d ), dx = dFdx( d ), dy = dFdy( d ); vec2 p = a.y > max( a.x, a.z ) ? d.xz / a.y : a.x > a.z ? d.yz / a.x + 3. : d.yx / a.z + 6.;
  vec2 q = p * 46., i = floor( q ), f = fract( q ) - .5; float r = starHash( i ), r2 = starHash( i + 71.7 ), big = smoothstep( .93, 1., r );
  float l = length( f - ( vec2( r2, starHash( i + 31.3 ) ) - .5 ) * .7 ), px = 50. * sqrt( max( dot( dx, dx ), dot( dy, dy ) ) ) / max( a.x, max( a.y, a.z ) );      // size of a pixel in the grid
  float s = step( .56, r ) * ( .07 + .34 * r2 * r2 * r2 + 2.1 * big * r2 * r2 ), blink = .78 + .22 * sin( mod( E_TIME * ( 1.2 + 2.4 * r2 ), 6.2831853 ) + r * 60. );
  return mix( vec3( 1., .86, .7 ), vec3( .78, .88, 1. ), fract( r2 * 7. ) ) * s * blink * ( 1. - smoothstep( px * .15, px * 1.2, l - .004 - .024 * big * r2 ) );
}
vec3 milkyWay( vec3 d ) {
  float w = dot( d, vec3( .62, .30, .72 ) ), n = texture2D( uNoise, vec2( atan( d.x, d.y ) * .55, w * 1.3 ) ).r;
  return vec3( .050, .056, .085 ) * exp( -w * w * 22. ) * smoothstep( .25, .8, n );
}
vec3 moon( vec3 c, vec3 d ) {
  float a = dot( d, E_MOONDIR ) - 1.; c += E_MOON * vec3( .42, .52, .74 ) * ( .10 * exp( a * 14. ) + .22 * exp( a * 160. ) + .5 * exp( a * 2600. ) );
  if ( a < -.0005 ) return c;
  vec3 r = normalize( cross( vec3( 0., 1., 0. ), E_MOONDIR ) ); vec2 p = vec2( dot( d, r ), dot( d, cross( E_MOONDIR, r ) ) ) / .021;      // place on the disc
  float seas = smoothstep( .42, .7, texture2D( uNoise, p * .11 + .3 ).r ), ball = sqrt( max( 1. - dot( p, p ), 0. ) );
  return c + vec3( 1.85, 1.8, 1.6 ) * ( 1. - .72 * seas ) * ( .5 + .5 * ball ) * E_MOON * ( 1. - smoothstep( .86, 1., length( p ) ) );      // added to the sky: at dusk it stands there pale, its dark spots as blue as the air before it
}

/* ---------- clouds ---------- */
// one photo of clouds, laid over the sky c. k: clouds stand before a low light 1 .. 0, glow: light of the sun in thin places
vec3 heaps( vec3 c, vec3 clear, vec4 t, float much, float gap, float haze, float k, vec3 glow, vec3 bolt ) {
  float a = t.a * much * gap, l = t.r;
  // before the sun the thin edges shine and the thick middle is dark, the other way round than on the photo
  l = mix( l, .4 * l + .34 * ( 1. - t.a ) + .12, k * .8 );
  vec3 cloud = mix( E_CLOUDDARK * ( .72 + .5 * l ), E_CLOUDLIT, l * l * ( 1.6 - .6 * l ) ) + glow * ( .10 + .3 * l + .4 * ( 1. - t.a ) * smoothstep( 0., .8, t.a ) );
  return mix( c, mix( cloud, clear, haze ) + bolt * ( .3 + .7 * l ), a );
}
vec3 clouds( vec3 c, vec3 clear, vec3 d ) {
  float h = d.y, clearly = min( abs( E_NIGHT - .5 ) * 8., 1. ); vec3 S = E_NIGHT > .5 ? E_MOONDIR : E_SUNDIR;      // between day and night the light comes from everywhere, so nobody sees it change sides
  vec2 az = normalize( d.xz + 1e-5 ); float k = max( dot( az, normalize( S.xz ) ), 0. ) * clearly * ( 1. - smoothstep( .15, .6, S.y ) );
  vec3 glow = ( E_NIGHT > .5 ? E_CLOUDLIT * E_MOON * .45 : E_SUNCOL * E_SUNVIS ) * clearly * exp( ( dot( d, S ) - 1. ) * 7. );
  vec3 bolt = E_FLASH * vec3( .85, .95, 1.3 ) * ( .10 + 2.6 * exp( ( dot( d, normalize( E_BOLT - cameraPosition + .01 ) ) - 1. ) * 22. ) );      // lightning shines out of the clouds around it
  vec2 uv = vec2( atan( az.x, -az.y ) * .15915494 + uMuch.w, pow( clamp( asin( clamp( h, 0., 1. ) ) * .63661977, .0004, .9995 ), .72 ) );      // fixed size: the place jumps by a whole turn behind us, a smaller version would show there as a line
  float haze = .10 + .75 * exp( -h * 13. ), low = smoothstep( .004, .03, h );      // far clouds drown in the air
  // the clouds leave the sun free: they get thin around it, so it always stands in a gap
  vec2 o = vec2( ( az.x * E_SUNDIR.z - az.y * E_SUNDIR.x ) * .45, h - E_SUNDIR.y ); float gap = low * ( 1. - E_DISC * step( 0., dot( az, E_SUNDIR.xz ) ) * .9 * exp( -dot( o, o ) * 90. ) );
  if ( uMuch.x > .01 && uMuch.z < .99 ) c = heaps( c, clear, textureLod( uFair, uv, 0. ), uMuch.x, gap, haze, k, glow, bolt );
  if ( uMuch.y > .01 && uMuch.z < .99 ) c = heaps( c, clear, textureLod( uMany, uv + vec2( .07, 0. ), 0. ), uMuch.y, gap, haze, k, glow, bolt );
  if ( uMuch.z > .01 ) {       // the closed ceiling. Its rim far out is uneven, below it a strip of sky stays open
    float l = textureLod( uDeck, uv, 0. ).r, a = smoothstep( 1. - uMuch.z, 1.35 - uMuch.z * .8, 1. - l * .6 ) * smoothstep( .025, .14, h + ( .5 - l ) * .05 );
    vec3 roof = mix( E_CLOUDDARK * ( .75 + .7 * l ), E_CLOUDLIT, l * l * .62 ) + glow * l * .5 + bolt * ( .35 + .65 * l ); c = mix( c, mix( roof, clear, .55 * exp( -h * 9. ) ), a );
  }
  return c;
}

/* ---------- rainbow ---------- */
// colours across a bow, x: 0 violet side .. 1 red side
vec3 spectrum( float x ) { return smoothstep( vec3( .34, .12, -.10 ), vec3( .74, .52, .28 ), vec3( x ) ) * ( 1. - smoothstep( vec3( .78, .54, .28 ), vec3( 1.10, .92, .68 ), vec3( x ) ) ); }
// red outside, a weak second bow the other way round, and the air inside is a little brighter
vec3 rainbow( vec3 c, float sd, float h ) {
  float r = acos( clamp( -sd, -1., 1. ) ) * 57.29578, k = E_RAINBOW * smoothstep( -.01, .06, h ) * ( .78 + .22 * sin( h * 11. + 1. ) );      // paler in the middle, as if less rain fell there
  vec3 bow = spectrum( ( r - 39.8 ) / 2.8 ) + .2 * spectrum( ( 54.2 - r ) / 4. );
  float day = smoothstep( .15, .6, E_SUNDIR.y ); c *= 1. - .36 * day * k * ( 1. - smoothstep( 44., 66., r ) );      // by day the bright sky would drown it: the rain in which it stands takes the glare off the clouds, and its colours are stronger
  return c * ( 1. - .32 * k * min( max( bow.r, max( bow.g, bow.b ) ), 1. ) ) + k * ( bow * vec3( .36, .245, .23 ) * ( 1. + 1.5 * day ) + vec3( .05, .055, .06 ) * ( 1. - smoothstep( 35., 41., r ) ) );
}
#endif

void main() {
  vec3 d = normalize( vDir ), c = envSky( d ); float h = d.y, sd = dot( d, E_SUNDIR ), bd = dot( d, E_BOW );
  #ifdef SKY_BAKE
    // for reflections and soft light: no sun disc (it would sparkle), a closed ceiling when there is one, the ground below
    c = mix( c, E_CLOUDDARK, smoothstep( .6, 1., E_COVER ) * smoothstep( .1, .4, h ) * .7 );
    c = mix( c, ( E_HOR + E_LOW ) * vec3( .26, .2, .16 ), smoothstep( .0, .12, -h ) );
    c = mix( vec3( dot( c, vec3( .3, .5, .2 ) ) ), c, .48 );      // paler than the sky we see: white fur and pale stone in the shade stay white instead of turning pink or violet
    gl_FragColor = vec4( min( c, vec3( 4. ) ), 1. );
  #else
    // after the rain the leaving clouds stand as a dark wall opposite the sun: the bow and the sunlit land shine before it
    if ( E_RAINBOW > .01 ) c = mix( c, dot( c, vec3( .3, .5, .2 ) ) * vec3( .40, .46, .62 ), E_RAINBOW * mix( .85, .4, smoothstep( .15, .6, E_SUNDIR.y ) ) * smoothstep( -.3, .7, -dot( normalize( d.xz + 1e-5 ), E_BOW.xz ) ) * smoothstep( .0, .16, h ) );
    vec3 clear = c;
    if ( E_NIGHT > .01 && h > 0. ) c += E_NIGHT * smoothstep( .01, .3, h ) * ( stars( d ) + milkyWay( d ) );
    if ( E_MOON > .01 ) c = moon( c, d );
    // sun: bright disc, softer at the edge, in a close halo. White high up, red when it touches the sea
    vec3 disc = mix( mix( vec3( 8., 3.4, 1.2 ), vec3( 9., 6.4, 3.6 ), smoothstep( .02, .11, E_SUNDIR.y ) ), vec3( 12., 11., 9. ), smoothstep( .15, .6, E_SUNDIR.y ) );
    c += E_DISC * ( disc * ( 1. - smoothstep( .00017, .00026, 1. - sd ) ) + E_SUNCOL * ( 1.6 * exp( ( sd - 1. ) * 1500. ) + .7 * exp( ( sd - 1. ) * 420. ) ) );
    if ( h > 0. ) c = clouds( c, clear, d );
    if ( E_RAINBOW > .01 && bd < -.4 ) c = rainbow( c, bd, h );
    gl_FragColor = vec4( c, 1. );
  #endif
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
  #ifndef SKY_BAKE
    gl_FragColor.rgb += ( starHash( mod( gl_FragCoord.xy, 512. ) ) - .5 ) * .008 * step( E_LEVEL, .5 );      // a little noise against bands, where no last pass adds grain
  #endif
}`;

// k: how far the clouds of this picture have grown in, 0..1. If it arrives late (slow network), they grow instead of popping up
function picture(name) {
  const u = { value: null, here: false, k: 0 }, t = u.value = new THREE.TextureLoader().load(`assets/gx_sky_photo_${name}${LITE ? '_m' : ''}.webp`, () => { u.here = true; });
  t.colorSpace = THREE.NoColorSpace; t.wrapS = THREE.RepeatWrapping; t.wrapT = THREE.ClampToEdgeWrapping; t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; return u;
}
function dome(defines, more) {
  const material = new THREE.ShaderMaterial({ defines, vertexShader: SKY_V, fragmentShader: SKY_F, uniforms: envUniforms(more), side: THREE.BackSide, depthWrite: false, fog: false });
  const m = new THREE.Mesh(new THREE.SphereGeometry(1, 24, 12), material); m.frustumCulled = false; return m;
}

// lights: sun (or moon), light of the sky, soft light from behind
export function buildSky({ renderer, world }) {
  // the moon stands between Es Vedra and the small island beside it, seen from the beach
  ENV.moonDir.set(new THREE.Vector3().setFromSphericalCoords(1, THREE.MathUtils.degToRad(90 - 17), THREE.MathUtils.degToRad(168)).toArray());
  const U = { uFair: picture('fair'), uMany: picture('many'), uDeck: picture('deck'), uMuch: { value: new THREE.Vector4() } };
  const sky = dome({}, U); sky.renderOrder = 900; sky.userData.mirror = true; world.add(sky);  // drawn after all solid things, only where nothing covers it
  world.fog = new THREE.FogExp2(0x000000, .0001);                                              // switches the air of core.js on; its numbers are not used

  // which clouds stand in the sky follows from the weather values, so every change of weather is a slow growing and melting of clouds
  const pictures = [U.uFair, U.uMany, U.uDeck], much = U.uMuch.value; let begun = false; every(dt => {
    for (const p of pictures) if (p.here) p.k = begun ? Math.min(1, p.k + dt / 4) : 1; begun = true;
    const roof = sstep(.7, .92, ENV.cover), many = sstep(.42, .55, ENV.cover), mist = Math.min(1, ENV.mist * 60), some = sstep(.1, .34, ENV.cover) * (1 - .8 * mist);
    much.set(some * (1 - many) * U.uFair.k, many * (1 - roof) * U.uMany.k, roof * U.uDeck.k, (much.w + dt * (.00003 + .00016 * ENV.wind)) % 1);
  });

  // reflections and soft light from the sky. Costly, so only when the look has really changed, and never twice within 2 seconds
  const pm = new THREE.PMREMGenerator(renderer), envScene = new THREE.Scene(); envScene.add(dome({ SKY_BAKE: '' })); let map = null, stamp = null, left = 0;
  // three.js makes a new material for the background of every such picture and throws it away, and its shader with it, so the browser had to build that shader again each time. The first one stays, the others share its shader
  const basic = THREE.MeshBasicMaterial.prototype, away = basic.dispose; let first = null; const keep = function () { if (this.name === 'PMREM.Background' && (first = first || this) === this) return; away.call(this); };
  const bake = () => { basic.dispose = keep; const rt = pm.fromScene(envScene, 0, .1, 10); basic.dispose = away; world.environment = rt.texture; if (map) map.dispose(); map = rt; stamp = ENV.a.slice(0, 60); left = 2; };
  // between two of these pictures their brightness follows the sky, so the next one comes in without a step. Share of each colour in the light on the ground: hor, low, mid, top, the ceiling of clouds, glow of the sun
  const glow = a => { const roof = .6 * sstep(.6, 1, a[39]), sun = a[7] * (.03 + .13 * Math.max(a[5], 0)); let s = 0; for (let i = 0; i < 3; i++) s += (a[12 + i] * .05 + a[16 + i] * .08 + a[20 + i] * .3 + a[24 + i]) * (1 - roof) + a[56 + i] * 1.43 * roof + a[8 + i] * sun; return s; };
  LIGHT.level = () => stamp ? glow(ENV.a) / Math.max(glow(stamp), 1e-3) : 1;
  let before = 0; every(dt => {
    left -= dt; let d = 0; if (stamp) for (let i = 0; i < 16; i++) if (i % 4 !== 3) d += Math.abs(ENV.a[12 + i] - stamp[12 + i]);
    const cut = d - before > .6; before = d; if (!stamp || cut || (left <= 0 && d > .12)) { bake(); before = 0; }      // cut: the light has changed from one frame to the next, a new scene
  });

  let SIDE = 30;                                                                             // half size of the shadow box in the game, across the light. A high sun looks down on the ground and needs a higher box
  const sun = new THREE.DirectionalLight(0xffffff, 1), sh = sun.shadow; sun.castShadow = true; sh.mapSize.set(LITE ? 1024 : 2048, LITE ? 1024 : 2048);
  sh.camera.left = sh.camera.bottom = -SIDE; sh.camera.right = sh.camera.top = SIDE; sh.camera.near = 1; sh.camera.far = 320; sh.bias = -.0003; sh.normalBias = .05;
  const hemi = new THREE.HemisphereLight(0xffffff, 0xffffff, 1), fill = new THREE.DirectionalLight(0xffffff, 1); fill.position.set(80, 60, 120);
  world.add(sun, sun.target, hemi, fill); Object.assign(LIGHT, { sun, hemi, fill });
  GFX.on(() => { SIDE = GFX.max ? LITE ? 34 : 44 : 30; sh.bias = GFX.max ? -.00012 : -.0003; });      // Max: shadows reach further, and with four times the points they are still finer
  let UP = 15; const L = new THREE.Vector3(), R = new THREE.Vector3(), V = new THREE.Vector3(), F = new THREE.Vector3(), Y = new THREE.Vector3(0, 1, 0);
  return {
    sky, bake,
    // places the light and its shadow box. In the game the box lies in front of the camera, on the title stage duo.js decides about its size
    aim(p, camera, onStage) {
      const d = ENV.night > .5 ? ENV.moonDir : ENV.sunDir; L.set(d[0], Math.max(d[1], 0) + .2 * (1 - sstep(.13, .5, d[1])), d[2]).normalize(); UP = 15 + 11 * sstep(.13, .6, d[1]); if (GFX.max) UP = SIDE;            // the light comes from a bit higher than the visible low sun, otherwise the ground would get none
      const c = sun.target.position.copy(p), cam = sh.camera;
      if (!onStage && camera) {
        if (cam.top !== UP || cam.right !== SIDE) { cam.left = -SIDE; cam.right = SIDE; cam.bottom = -UP; cam.top = UP; cam.updateProjectionMatrix(); }
        camera.getWorldDirection(F).setY(0).normalize(); c.addScaledVector(F, SIDE * .55); R.crossVectors(Y, L).normalize(); V.crossVectors(L, R);
        const sx = 2 * SIDE / sh.mapSize.x, sy = 2 * UP / sh.mapSize.y, x = c.dot(R), y = c.dot(V);
        c.addScaledVector(R, Math.round(x / sx) * sx - x).addScaledVector(V, Math.round(y / sy) * sy - y);      // whole shadow pixels, so shadows do not swim
      }
      sun.position.copy(c).addScaledVector(L, 150); sh.radius = .5 / cam.right;
    }
  };
}
