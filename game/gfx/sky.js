// Sky, sun, moon, clouds and the three lights of the world.
import * as THREE from '../lib/three.js';
import { ENV, LIGHT, LITE, envUniforms, every } from './core.js';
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

/* The clouds are pictures that carry light (worked out once from clouds made of small cells), so any light can be put on them here:
   gx_sky_fair       strip of heaps around the horizon in four rows. red: light from the left, blue: light from the right, green: thickness
   gx_sky_tower1..4  strip of big towers in the same colours, two rows in each picture
   gx_sky_high       tile high above. red: light on small clouds, green: their thickness, blue: silk threads
   gx_sky_torn       tile.            red: light on rows of torn clouds, green: their thickness, blue: veils drawn out by the wind
   gx_sky_deck       tile.            red: light on the folds of a closed ceiling, green: how low it hangs
   The tiles run with the wind. Clouds grow and melt by moving a threshold through their thickness.
   In a settled weather no pixel reads more than five pictures. */
const SKY_F = `#include <common>
varying vec3 vDir;
uniform sampler2D uFair, uTower1, uTower2, uTower3, uTower4, uHigh, uTorn, uDeck;
uniform vec4 uLow;       // how much there is, 0..1: heaps on the horizon, second line of heaps behind them, towers, heaps hanging from the ceiling
uniform vec4 uAbove;     // small clouds high up, silk, torn rows, closed ceiling
uniform vec4 uTurn;      // drift around the horizon in turns: heaps, second line, towers | dark shreds under the ceiling 0..1

float starHash( vec2 p ) { p = fract( p * vec2( .1031, .1030 ) ); p += dot( p, p.yx + 33.33 ); return fract( ( p.x + p.y ) * p.x ); }

#ifndef SKY_BAKE
/* ---------- night ---------- */
// stars sit in the cells of a grid on the six sides of a cube, so they have the same size everywhere
vec3 stars( vec3 d ) {
  vec3 a = abs( d ), dx = dFdx( d ), dy = dFdy( d ); vec2 p = a.y > max( a.x, a.z ) ? d.xz / a.y : a.x > a.z ? d.yz / a.x + 3. : d.yx / a.z + 6.;
  vec2 q = p * 46., i = floor( q ), f = fract( q ) - .5; float r = starHash( i ), r2 = starHash( i + 71.7 ), big = smoothstep( .93, 1., r );
  float l = length( f - ( vec2( r2, starHash( i + 31.3 ) ) - .5 ) * .7 ), px = 50. * sqrt( max( dot( dx, dx ), dot( dy, dy ) ) ) / max( a.x, max( a.y, a.z ) );      // size of a pixel in the grid
  float s = step( .62, r ) * ( .10 + .30 * r2 * r2 + 1.6 * big * r2 ), blink = .78 + .22 * sin( mod( E_TIME * ( 1.2 + 2.4 * r2 ), 6.2831853 ) + r * 60. );
  return mix( vec3( 1., .86, .7 ), vec3( .78, .88, 1. ), fract( r2 * 7. ) ) * s * blink * ( 1. - smoothstep( px * .3, px * 1.5, l - .012 - .02 * big ) );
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
// one place in a strip: a = turns, e = height 0..1
vec3 heaps( float a, float e ) {
  a = fract( a ) * 4.; float row = min( floor( a ), 3. );
  return textureLod( uFair, vec2( ( 1. + ( a - row ) * 510. ) / 512., ( row + clamp( e, .005, .995 ) ) * .25 ), 0. ).rgb;
}
vec3 towers( float a, float e ) {
  a = fract( a ) * 8.; float row = min( floor( a ), 7. ), t = floor( row * .5 ); vec2 uv = vec2( ( 1. + ( a - row ) * 510. ) / 512., ( row - 2. * t + clamp( e, .003, .997 ) ) * .5 );
  if ( t < 2. ) { if ( t < 1. ) return textureLod( uTower1, uv, 0. ).rgb; return textureLod( uTower2, uv, 0. ).rgb; }
  if ( t < 3. ) return textureLod( uTower3, uv, 0. ).rgb; return textureLod( uTower4, uv, 0. ).rgb;
}
// how solid a cloud is here: g thickness, n fine noise that frays the edge, a amount 0..1, w width of the soft edge
float solid( float g, float n, float a, float w ) { float t = 1.05 - a; return smoothstep( t, t + w, g + n * min( g * 5., 1. ) ); }
// light on a piece of a strip. k.x: -1 the light comes from the left .. 1 from the right. k.y: 1 the cloud stands before the light .. -1 the light is in our back
vec3 heap( vec3 s, vec2 k, vec3 glow, float n ) {
  float l = s.r * s.r, r = s.b * s.b, side = mix( l, r, .5 + .5 * k.x ), front = max( -k.y, 0. ), behind = max( k.y, 0. ), thin = ( 1. - s.g ) * ( 1. - s.g ), bulge = n - .03;
  // seen with the sun in our back, the bulges that lie open to both sides shine in the warm evening light and the creases between them stay blue
  float lit = ( mix( side, s.r * s.b * 1.25, front * .8 ) * ( 1. - .2 * behind ) + behind * thin * .5 ) * 1.7 - .2 - .3 * front;
  float high = smoothstep( .15, .6, E_SUNDIR.y ) * step( E_NIGHT, .5 ); lit = mix( lit, max( l, r ) * 1.5 - .06, high * .75 );      // a high sun reaches the bulges on both sides
  lit = clamp( lit + bulge * .7 * smoothstep( -.15, .45, lit ), 0., 1. ); vec3 light = E_CLOUDLIT * ( 1. - front * E_SUNVIS * vec3( .28, .42, .50 ) );      // the noise adds small bulges where light falls
  return ( 1. + .22 * bulge ) * mix( E_CLOUDDARK * ( .44 + .95 * ( l + r ) * ( 1. - .35 * front ) ), light, lit * ( .72 + .28 * lit ) ) + glow * ( thin * ( .4 + 1.3 * ( l + r ) ) + side * .5 );      // thin edges shine when the sun is near them
}
vec3 clouds( vec3 c, vec3 clear, vec3 d ) {
  float h = d.y, clearly = min( abs( E_NIGHT - .5 ) * 8., 1. ); vec3 S = E_NIGHT > .5 ? E_MOONDIR : E_SUNDIR;      // between day and night the light comes from everywhere, so nobody sees it change sides
  vec2 az = normalize( d.xz + 1e-5 ), sz = normalize( S.xz ), k = vec2( az.x * sz.y - az.y * sz.x, dot( az, sz ) ) * clearly;
  vec3 glow = ( E_NIGHT > .5 ? E_CLOUDLIT * E_MOON * .8 : E_SUNCOL * E_SUNVIS ) * clearly * exp( ( dot( d, S ) - 1. ) * 7. );
  vec3 bolt = E_FLASH * vec3( .85, .95, 1.3 ) * ( .10 + 2.6 * exp( ( dot( d, normalize( E_BOLT - cameraPosition + .01 ) ) - 1. ) * 22. ) );      // lightning shines out of the clouds around it
  // place on the horizon in turns, and place on the ceiling of the sky, turned into the wind
  float A = atan( az.x, -az.y ) * .15915494, E = asin( clamp( h, -1., 1. ) ) * .15915494;
  vec2 W = vec2( E_WINDX, E_WINDZ ), q = vec2( dot( d.xz, vec2( W.y, -W.x ) ), dot( d.xz, W ) ) / ( h + .1 ), w = vec2( 0., dot( vec2( E_CLOUDX, E_CLOUDZ ), W ) );
  float haze = exp( -h * 15. ) * .6, above = smoothstep( .045, .17, h ); vec3 n = textureLod( uNoise, vec2( A, E ) * 26., 0. ).rgb - .5;      // fixed size: A jumps from half a turn to minus half a turn behind us, a smaller version would show there as a line
  // the clouds leave the sun free: they get thin around it, so it always stands in a gap
  vec2 o = vec2( ( az.x * E_SUNDIR.z - az.y * E_SUNDIR.x ) * .45, h - E_SUNDIR.y ); float gap = 1. - E_DISC * step( 0., dot( az, E_SUNDIR.xz ) ) * .97 * exp( -dot( o, o ) * 80. * max( 1. + 2.4 * n.r, .5 ) );
  // the closed ceiling comes first, because nothing has to be worked out behind it where it is solid
  vec4 roof = vec4( 0. );
  if ( uAbove.w > .01 && h > .02 ) {               // it closes first where it hangs low. Its rim is uneven, below it the sky stays open
    vec3 t = texture2D( uDeck, q * .30 + w * .00035 ).rgb;
    roof.a = smoothstep( 1. - uAbove.w * 1.5, 1.45 - uAbove.w * 1.45, t.g ) * smoothstep( .03, .15, h + ( t.g - .5 ) * .07 - uLow.w * .06 );
    roof.rgb = mix( E_CLOUDDARK * ( 1.35 - .75 * t.g ), E_CLOUDLIT, t.r * t.r * .55 * exp( -h * 2.6 ) ) + glow * t.r * .5 + bolt * ( .35 + .65 * t.r );
  }
  if ( uAbove.x + uAbove.y > .01 && h > .045 && roof.a < .99 ) {     // silk and small clouds high above, both in patches
    float noon = smoothstep( .2, .6, E_SUNDIR.y ) * ( 1. - E_NIGHT ); vec3 t = texture2D( uHigh, q * .62 + w * .00022, 2.1 - .5 * noon ).rgb; float patches = texture2D( uNoise, q * .10 + w * .00005 + .2 ).r;
    float s = smoothstep( .05, 1., t.b ) * smoothstep( .36, .66, patches ) * uAbove.y, g = smoothstep( .32, 1.0, t.g * ( 1.6 - patches + n.g * .16 ) ) * uAbove.x;
    c = mix( c, E_CLOUDLIT * .5 + glow * .9 + clear * .5, s * above * .6 );
    c = mix( c, mix( mix( E_CLOUDDARK, clear, .4 ), E_CLOUDLIT, clamp( t.r * t.r * 1.5 - .1, 0., 1. ) ) + glow * .7, g * above * ( .66 - .1 * noon ) );      // soft and thin: hard white flakes would be all one sees
  }
  if ( uLow.z > .01 && h < .39 && roof.a < .99 ) { // towers
    vec3 t = towers( A + uTurn.z + n.r * .0004, E * 16. - .015 + n.g * .006 );
    c = mix( c, mix( heap( t, k, glow, n.g * .3 ), clear, haze + .10 ) + bolt * ( 1. - .5 * t.g ), solid( t.g * gap, n.g * .14, uLow.z, .2 ) );
  }
  c = mix( c, roof.rgb, roof.a );
  if ( uAbove.z + uTurn.w > .01 && h > .045 ) {    // torn rows in the wind, or dark shreds under the ceiling
    vec3 t = texture2D( uTorn, q * .52 + w * .00050 ).rgb; float L = t.r * t.r;
    c = mix( c, E_CLOUDLIT * .6 + clear * .4, t.b * t.b * uAbove.z * above * .5 );
    c = mix( c, mix( E_CLOUDDARK * ( .8 + .5 * L ), E_CLOUDLIT, clamp( L * 1.6 - .24 + n.g * .3, 0., 1. ) * uAbove.z ) + glow * ( .8 - .6 * t.g ) + bolt * .4, solid( t.g * gap, n.g * .36, uAbove.z + uTurn.w, .42 ) * above );
  }
  if ( uLow.y > .01 && E < .022 ) {                // second line of heaps: the same strip, smaller and mirrored
    vec3 t = heaps( -A * 3. + uTurn.y + n.r * .0009, E * 48. - .06 + n.g * .018 ).bgr;
    c = mix( c, mix( heap( t, k, glow, n.g ), clear, min( haze * 1.4 + .1, 1. ) ), solid( t.g * gap, n.g * .24, uLow.y, .2 ) );
  }
  if ( uLow.x + uLow.w > .01 && E < .036 ) {       // heaps at the horizon. In a storm the same shapes hang upside down from the ceiling
    float down = step( .5, uLow.w ); vec3 t = heaps( A * 2. + uTurn.x + n.r * .0006, mix( E, .036 - E, down ) * 32. - .04 + n.g * .014 );
    c = mix( c, mix( heap( t, k, glow, n.g ), clear, mix( haze + .04, .06, down ) ) + bolt * ( 1. - .6 * t.g ), solid( t.g * gap, n.g * .24, mix( uLow.x, uLow.w * 2. - 1.03, down ), .2 ) * ( 1. - down * smoothstep( .022, .036, E ) ) );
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
  return c * ( 1. - .32 * k * min( max( bow.r, max( bow.g, bow.b ) ), 1. ) ) + k * ( bow * vec3( .36, .245, .23 ) + vec3( .05, .055, .06 ) * ( 1. - smoothstep( 35., 41., r ) ) );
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
function picture(name, tile) {
  const u = { value: null, here: false, k: 0 }, t = u.value = new THREE.TextureLoader().load(`assets/gx_sky_${name}.webp`, () => { u.here = true; }); t.colorSpace = THREE.NoColorSpace; t.wrapS = t.wrapT = tile ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping;
  if (tile) t.anisotropy = 4; else { t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; }       // the rows of a strip lie side by side: smaller versions would mix them
  return u;
}
function dome(defines, more) {
  const material = new THREE.ShaderMaterial({ defines, vertexShader: SKY_V, fragmentShader: SKY_F, uniforms: envUniforms(more), side: THREE.BackSide, depthWrite: false, fog: false });
  const m = new THREE.Mesh(new THREE.SphereGeometry(1, 24, 12), material); m.frustumCulled = false; return m;
}

// lights: sun (or moon), light of the sky, soft light from behind
export function buildSky({ renderer, world }) {
  // the moon stands between Es Vedra and the small island beside it, seen from the beach
  ENV.moonDir.set(new THREE.Vector3().setFromSphericalCoords(1, THREE.MathUtils.degToRad(90 - 17), THREE.MathUtils.degToRad(168)).toArray());
  const vec4 = () => ({ value: new THREE.Vector4() }), U = { uFair: picture('fair'), uTower1: picture('tower1'), uTower2: picture('tower2'), uTower3: picture('tower3'), uTower4: picture('tower4'), uHigh: picture('high', true), uTorn: picture('torn', true), uDeck: picture('deck', true), uLow: vec4(), uAbove: vec4(), uTurn: vec4() };
  const sky = dome({}, U); sky.renderOrder = 900; sky.userData.mirror = true; world.add(sky);  // drawn after all solid things, only where nothing covers it
  world.fog = new THREE.FogExp2(0x000000, .0001);                                              // switches the air of core.js on; its numbers are not used

  // which clouds stand in the sky follows from the weather values, so every change of weather is a slow growing and melting of clouds
  const turn = [.02, .06, 0], pictures = Object.values(U).filter(u => 'here' in u); let begun = false; every(dt => {
    for (const p of pictures) if (p.here) p.k = begun ? Math.min(1, p.k + dt / 4) : 1; begun = true; const kFair = U.uFair.k, kHigh = U.uHigh.k;
    const storm = ENV.storm, late = ENV.rainbow, night = sstep(.4, .95, ENV.night), mist = Math.min(1, ENV.mist * 60), roof = sstep(.7, .93, ENV.cover), wind = sstep(.4, .8, ENV.wind) * (1 - roof), calm = (1 - roof) * (1 - wind);
    const heaps = sstep(.1, .36, ENV.cover) * (1 - roof) * (1 - Math.min(1, mist * 1.4)), towers = Math.max(storm, late * .97, calm * (1 - mist) * (1 - night) * .8);
    U.uLow.value.set(heaps * kFair, heaps * wind * kFair, towers * Math.min(U.uTower1.k, U.uTower2.k, U.uTower3.k, U.uTower4.k), storm * kFair);
    U.uAbove.value.set(calm * (1 - .7 * mist) * (1 - .75 * late) * (1 - .6 * night) * kHigh, calm * (.45 + .45 * late - .1 * night) * kHigh, wind * .97 * U.uTorn.k, roof * U.uDeck.k);
    const v = dt * (.00002 + .00010 * ENV.wind); turn[0] = (turn[0] + v * 2.2) % 1; turn[1] = (turn[1] + v * 1.2) % 1; turn[2] = (turn[2] + v) % 1; U.uTurn.value.set(turn[0], turn[1], turn[2], storm * .5 * U.uTorn.k);
  });

  // reflections and soft light from the sky. Costly, so only when the look has really changed, and never twice within 2 seconds
  const pm = new THREE.PMREMGenerator(renderer), envScene = new THREE.Scene(); envScene.add(dome({ SKY_BAKE: '' })); let map = null, stamp = null, left = 0;
  const bake = () => { const rt = pm.fromScene(envScene, 0, .1, 10); world.environment = rt.texture; if (map) map.dispose(); map = rt; stamp = ENV.a.slice(0, 60); left = 2; };
  // between two of these pictures their brightness follows the sky, so the next one comes in without a step. Share of each colour in the light on the ground: hor, low, mid, top, the ceiling of clouds, glow of the sun
  const glow = a => { const roof = .6 * sstep(.6, 1, a[39]), sun = a[7] * (.03 + .13 * Math.max(a[5], 0)); let s = 0; for (let i = 0; i < 3; i++) s += (a[12 + i] * .05 + a[16 + i] * .08 + a[20 + i] * .3 + a[24 + i]) * (1 - roof) + a[56 + i] * 1.43 * roof + a[8 + i] * sun; return s; };
  LIGHT.level = () => stamp ? glow(ENV.a) / Math.max(glow(stamp), 1e-3) : 1;
  let before = 0; every(dt => {
    left -= dt; let d = 0; if (stamp) for (let i = 0; i < 16; i++) if (i % 4 !== 3) d += Math.abs(ENV.a[12 + i] - stamp[12 + i]);
    const cut = d - before > .6; before = d; if (!stamp || cut || (left <= 0 && d > .12)) { bake(); before = 0; }      // cut: the light has changed from one frame to the next, a new scene
  });

  const SIDE = 30;                                                                             // half size of the shadow box in the game, across the light. A high sun looks down on the ground and needs a higher box
  const sun = new THREE.DirectionalLight(0xffffff, 1), sh = sun.shadow; sun.castShadow = true; sh.mapSize.set(LITE ? 1024 : 2048, LITE ? 1024 : 2048);
  sh.camera.left = sh.camera.bottom = -SIDE; sh.camera.right = sh.camera.top = SIDE; sh.camera.near = 1; sh.camera.far = 320; sh.bias = -.0003; sh.normalBias = .05;
  const hemi = new THREE.HemisphereLight(0xffffff, 0xffffff, 1), fill = new THREE.DirectionalLight(0xffffff, 1); fill.position.set(80, 60, 120);
  world.add(sun, sun.target, hemi, fill); Object.assign(LIGHT, { sun, hemi, fill });
  let UP = 15; const L = new THREE.Vector3(), R = new THREE.Vector3(), V = new THREE.Vector3(), F = new THREE.Vector3(), Y = new THREE.Vector3(0, 1, 0);
  return {
    sky, bake,
    // places the light and its shadow box. In the game the box lies in front of the camera, on the title stage duo.js decides about its size
    aim(p, camera, onStage) {
      const d = ENV.night > .5 ? ENV.moonDir : ENV.sunDir; L.set(d[0], Math.max(d[1], 0) + .2 * (1 - sstep(.13, .5, d[1])), d[2]).normalize(); UP = 15 + 11 * sstep(.13, .6, d[1]);            // the light comes from a bit higher than the visible low sun, otherwise the ground would get none
      const c = sun.target.position.copy(p), cam = sh.camera;
      if (!onStage && camera) {
        if (cam.top !== UP || cam.right !== SIDE) { cam.left = -SIDE; cam.right = SIDE; cam.bottom = -UP; cam.top = UP; cam.updateProjectionMatrix(); }
        camera.getWorldDirection(F).setY(0).normalize(); c.addScaledVector(F, SIDE * .55); R.crossVectors(Y, L).normalize(); V.crossVectors(L, R);
        const sx = 2 * SIDE / sh.mapSize.x, sy = 2 * UP / sh.mapSize.y, x = c.dot(R), y = c.dot(V);
        c.addScaledVector(R, Math.round(x / sx) * sx - x).addScaledVector(V, Math.round(y / sy) * sy - y);      // whole shadow pixels, so shadows do not swim
      }
      sun.position.copy(c).addScaledVector(L, 150);
    }
  };
}
