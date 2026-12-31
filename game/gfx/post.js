// The last step of every picture. The world is drawn with its real brightness (half float) and with its depth. A few small passes then add what gives a picture depth:
//   soft   half size ("Max" on computers: full size): ambient shadow in corners and under things (red), light shafts (green), nearness (blue), fine shadows of the sun where things touch (alpha; at medium quality with half the steps)
//   lens   half size ("Max" on computers: full size), only while something is out of focus: the picture as a lens would blur it
//   join   puts these on the picture and joins it with the pictures before. Every frame is drawn shifted by a part of a point, so after some frames each point is the average of many
//          places inside it: grass, leaves and edges become smooth and do not sparkle in motion
//   glow   quarter size: the bright places. The graphics chip makes smaller and smaller copies of them
//   wide   quarter size: the copies put together again are a wide, soft glow
//   last   sharpens, adds the glow, develops the film (grade.js) and adds a little grain
// At low quality nothing of this happens: the materials draw straight to the screen and do the grading themselves.
import * as THREE from '../lib/three.js';
import { ENV, GFX, LITE, TEST, GLSL_GRADE, SCREEN_V, envUniforms, screenPass, tileScale } from './core.js';

const CALM = matchMedia('(prefers-reduced-motion: reduce)');

/* ================= which part of the light is soft light ================= */
// Ambient shadow may only take away light that comes from all around, never sunlight. Only the materials know the difference, so solid ones leave it in the
// alpha channel, which nobody needs there: 1 = all light comes straight from the sun or a lamp, 0 = only light from all around. Not when they draw to the screen.
// Own shaders of other files may do the same: gl_FragColor.a = 1 means "no ambient shadow here".
if (!THREE.ShaderChunk.opaque_fragment.includes('soft_')) THREE.ShaderChunk.opaque_fragment += `
#if defined( OPAQUE ) && ! defined( TONE_MAPPING ) && ( defined( STANDARD ) || defined( LAMBERT ) || defined( PHONG ) )
  { vec3 soft_ = reflectedLight.indirectDiffuse + reflectedLight.indirectSpecular;
    gl_FragColor.a = 1. - clamp( dot( soft_, vec3( .3, .5, .2 ) ) / max( dot( outgoingLight, vec3( .3, .5, .2 ) ), 1e-4 ), 0., 1. ); }
#endif
`;

/* ================= shaders ================= */
const HEAD = `
uniform vec3 uEye;
#define cameraPosition uEye    /* the air functions ask for the eye. Without this they would get the one of the full-screen pass */
#include <common>
uniform sampler2D tScene, tDepth; uniform vec2 uPx, uZ; uniform vec4 uLens; varying vec2 vUv;
// from the real projection matrix, so it is also right while the picture is shifted (setViewOffset on the title and above a text sheet)
float metres( vec2 uv ) { return uZ.y / ( ( texture2D( tDepth, uv ).x - 1. ) * 2. + uZ.x ); }
vec3 place( vec2 uv, float d ) { return vec3( ( uv * 2. - 1. + uLens.zw ) * uLens.xy, -1. ) * d; }
// how far out of focus a thing at distance d is, 0 .. 1. Some depth around the sharp distance stays sharp, so that both people of a conversation do
float unsharp( float d ) { return E_BLUR * clamp( ( abs( d - E_FOCUS ) / d - .16 ) * 1.4, 0., 1. ); }
// Some graphics drivers make a point that is no number, or is bright without end. Every read of the world's picture goes through here, so such a point turns black before blur, glow and the joining of the pictures can spread it.
// Written as "not smaller than": that is also true for what is no number, and unlike isnan() no driver may leave it out
vec3 sane( vec3 c ) { if ( ! ( c.r + c.g + c.b < 1e5 ) ) c = vec3( 0. ); return clamp( c, 0., 60. ); }
`;
// light shafts are only seen when something stands in front of the sun. How much of its surroundings is covered is measured here: only three points, so it costs nothing
const SOFT_V = `
uniform sampler2D tDepth; uniform vec4 uSun; varying vec2 vUv; varying float vCover;
void main() {
  float open = 0.; vec2 dir = vec2( 0., .085 );
  for ( int i = 0; i < 32; i ++ ) { open += step( .99997, textureLod( tDepth, clamp( uSun.xy + dir * sqrt( ( float( i ) + .5 ) / 32. ) * vec2( 1. / uSun.w, 1. ), .002, .998 ), 0. ).x ); dir = mat2( -.73737, .67549, -.67549, -.73737 ) * dir; }
  vCover = 1. - open / 32.; vUv = uv; gl_Position = vec4( position.xy, 0., 1. );
}`;
const SOFT_F = HEAD + `
uniform mat3 uTurn; uniform vec4 uSun; uniform vec3 uSunV; uniform float uPhase, uFine; uniform int uCorners, uRays, uTouch; varying float vCover;
void main() {
  vec2 uv = ( floor( gl_FragCoord.xy ) / uFine + .5 ) * uPx; float d = metres( uv ); vec3 p = place( uv, d );
  // 16 different patterns in a square of 4 x 4 points, and other ones in every frame. The next pass takes the average, so the pattern itself is not seen
  ivec2 q = ivec2( gl_FragCoord.xy ) & 3; float turn = fract( float( ( ( q.x + q.y ) & 3 ) * 4 + q.x ) * .0625 + uPhase ), jit = ( float( ( q.y - q.x ) & 3 ) + .5 ) * .25;
  float shade = 1., near = 1. - smoothstep( 35., 90., d ), touch = 1.;
  vec3 n = vec3( 0. );
  if ( near > 0. && uCorners > 0 ) {
    vec3 r = place( uv + vec2( uPx.x, 0. ), metres( uv + vec2( uPx.x, 0. ) ) ) - p, l = p - place( uv - vec2( uPx.x, 0. ), metres( uv - vec2( uPx.x, 0. ) ) );
    vec3 t = place( uv + vec2( 0., uPx.y ), metres( uv + vec2( 0., uPx.y ) ) ) - p, b = p - place( uv - vec2( 0., uPx.y ), metres( uv - vec2( 0., uPx.y ) ) );
    n = normalize( cross( abs( r.z ) < abs( l.z ) ? r : l, abs( t.z ) < abs( b.z ) ? t : b ) );
    float wide = clamp( d * .17, .5, 5. ), sum = 0.; vec2 dir = vec2( cos( turn * 6.2831853 ), sin( turn * 6.2831853 ) );
    for ( int i = 0; i < uCorners; i ++ ) {
      float R = i % 2 == 0 ? wide : wide * .28; vec2 k = R * .5 / ( uLens.xy * d );      // two sizes take turns: a wide one for walls and trees, a narrow one for cracks, stones and feet
      vec2 s = ( floor( ( uv + dir * k * ( float( i ) + jit ) / float( uCorners ) ) / uPx ) + .5 ) * uPx; vec3 v = place( s, metres( s ) ) - p; float l2 = dot( v, v );
      sum += max( dot( v, n ) * inversesqrt( l2 + 1e-6 ) - .1 - d * .002, 0. ) * max( 1. - l2 / ( R * R ), 0. );
      dir = mat2( -.73737, .67549, -.67549, -.73737 ) * dir;
    }
    shade = clamp( 1. - sum / float( uCorners ) * 5.5, .04, 1. ); shade = mix( 1., shade, near * envThrough( uEye + uTurn * p ) );
  }
  // fine shadows: a short way from the point to the sun through the depth of the picture. Whatever stands in it throws a shadow that is too small for the shadow map: blades, pebbles, soles, planks
  float up = near > 0. && uCorners > 0 ? dot( n, uSunV ) : 0.;
  if ( uTouch > 0 && d < 45. && up > .06 ) {
    float len = clamp( d * .055, .14, 1.4 ), off = .006 + d * .0025;
    for ( int i = 0; i < uTouch; i ++ ) {
      float k = ( float( i ) + jit ) / float( uTouch ); vec3 q = p + uSunV * len * k * k; vec2 s = ( q.xy / ( - q.z * uLens.xy ) - uLens.zw + 1. ) * .5; if ( s.x < 0. || s.y < 0. || s.x > 1. || s.y > 1. ) break;
      vec3 v = place( s, metres( s ) ); float deep = v.z - q.z; v -= p;
      if ( deep > off && deep < .08 + len * .35 && dot( v, n ) > off * 1.5 ) {      // it has to stand out of the surface: else flat ground would shade itself in low light
        touch = min( touch, k * k ); break; }
    }
    touch = mix( 1., touch, smoothstep( .06, .25, up ) * ( 1. - smoothstep( 25., 45., d ) ) );
  }
  float ray = 0.;
  if ( uSun.z > .001 && uRays > 0 ) {
    vec2 way = uSun.xy - uv; float len = length( way * vec2( uSun.w, 1. ) ); way *= min( 1., .8 / max( len, 1e-4 ) ) / float( uRays ); vec2 s = uv + way * ( turn + .03 );
    // what stands close to the sun counts most: so the gaps between leaves throw their beams over the whole picture
    for ( int i = 0; i < uRays; i ++ ) { ray += step( .99997, texture2D( tDepth, s ).x ) * ( float( i ) + .5 ); s += way; }
    // clouds cut the light into streaks that turn slowly around the sun
    vec2 a = normalize( ( uv - uSun.xy ) * vec2( uSun.w, 1. ) + 1e-5 ); float st = smoothstep( .3, .7, textureLod( uNoise, a * .12 + vec2( E_TIME * .002, .37 ), 0. ).r ), c = max( dot( normalize( p ), uSunV ), 0. );
    // near things: light in the air in front of them. Sky and far things: hardly brighter (the sky glows already), but darker where something throws its shadow through the air
    float away = smoothstep( 150., 1500., d ), lit = 2. * ray / float( uRays * uRays ), power = ( vCover + ( 1. - vCover ) * st * smoothstep( .3, .8, E_COVER ) * .5 ) * ( .35 * c * c + .65 * pow( c, 9. ) ) * uSun.z;
    ray = power * ( lit * ( .4 + st ) * mix( 1. - exp( -d * .04 ), .45, away ) - ( 1. - lit ) * .4 * away );
  }
  gl_FragColor = vec4( shade, ray, 1. / d, touch );
}`;
// bright places. Every read counts less the brighter it is, so a single glittering point does not flicker over the whole picture. alpha: how bright the picture is here
const GLOW_F = HEAD + `
uniform sampler2D tNow;
void main() {
  vec3 sum = vec3( 0. ); float w = 0., l = 0.;
  for ( int i = 0; i < 4; i ++ ) {
    vec3 c = texture2D( tNow, vUv + uPx * vec2( i % 2 == 0 ? -1. : 1., i < 2 ? -1. : 1. ) ).rgb * E_EXPOSURE; float k = max( 1. - max( c.r, max( c.g, c.b ) ), .015 );      // pressed together, see the pass "join"
    sum += c * smoothstep( .9, 3.5, 1. / k - 1. ); w += k; l += sqrt( dot( c, vec3( .3, .59, .11 ) ) );
  }
  gl_FragColor = vec4( sum / w, l * .25 );
}`;
const WIDE_F = `#include <common>
uniform sampler2D tGlow; uniform float uWide; varying vec2 vUv;
vec4 copy( float l ) {   // one of the smaller copies, enlarged without corners (cubic, with four reads)
  vec2 size = vec2( textureSize( tGlow, int( l ) ) ), p = vUv * size - .5, f = fract( p ); p -= f;
  vec2 a = ( 1. - f ) * ( 1. - f ) * ( 1. - f ) / 6., b = ( 4. + 3. * f * f * ( f - 2. ) ) / 6., e = f * f * f / 6., g = a + b, h0 = ( p - .5 + b / g ) / size, h1 = ( p + 1.5 + e / ( 1. - g ) ) / size;
  return mix( mix( textureLod( tGlow, h1, l ), textureLod( tGlow, vec2( h0.x, h1.y ), l ), g.x ), mix( textureLod( tGlow, vec2( h1.x, h0.y ), l ), textureLod( tGlow, h0, l ), g.x ), g.y );
}
void main() {
  // four sizes together. Which ones depends on the resolution (uWide), so the glow has the same size on every screen and does not jump when the resolution changes
  float n = floor( uWide ), f = uWide - n; vec4 a = copy( n + 1. ), b = copy( n + 2. ), c = copy( n + 3. ), d = copy( n + 4. ), e = copy( n + 5. );
  gl_FragColor = vec4( mix( a.rgb * .3 + b.rgb * .28 + c.rgb * .24 + d.rgb * .18, b.rgb * .3 + c.rgb * .28 + d.rgb * .24 + e.rgb * .18, f ), mix( c.a + d.a, d.a + e.a, f ) * .5 );
}`;
// what a lens does: every point becomes a small disc. A sharp thing in front does not smear into the soft background, and the background not over the sharp thing
const LENS_F = HEAD + `
uniform int uBlades;
void main() {
  float d = metres( vUv ), own = unsharp( d ), R = .0082, all = 1.; vec2 k = R * vec2( uPx.x / uPx.y, 1. ), dir = vec2( 0., 1. ); vec3 sum = sane( texture2D( tScene, vUv ).rgb );
  for ( int i = 0; i < uBlades; i ++ ) {
    float r = sqrt( ( float( i ) + .6 ) / float( uBlades ) ); vec2 s = vUv + dir * k * r; float e = metres( s ), u = unsharp( e ); if ( e > d ) u = min( u, own * 1.6 );
    vec3 c = sane( texture2D( tScene, s ).rgb ); sum += mix( sum / all, c, smoothstep( r - .12, r + .12, u ) ); all += 1.;
    dir = mat2( -.73737, .67549, -.67549, -.73737 ) * dir;
  }
  gl_FragColor = vec4( sum / all, 1. );
}`;
const JOIN_F = HEAD + `
uniform sampler2D tSoft, tLens, tPast; uniform mat4 uBack; uniform mat3 uTurn; uniform vec2 uHalf; uniform vec3 uRay, uStepYou, uStepDog; uniform vec4 uMix; uniform vec2 uSwing; uniform float uKeep, uFine; uniform int uCorners, uAround;
// the picture before, read at any place without getting softer each time (cubic, with five reads)
vec3 past( vec2 uv ) {
  if ( uAround < 9 ) return texture2D( tPast, uv ).rgb;
  vec2 p = uv / uPx, c = floor( p - .5 ) + .5, f = p - c, a = f * ( -.5 + f * ( 1. - .5 * f ) ), b = 1. + f * f * ( 1.5 * f - 2.5 ), e = f * f * ( .5 * f - .5 ), g = 1. - a - b - e, m = b + g;
  vec2 u = ( c - 1. ) * uPx, v = ( c + g / m ) * uPx, w = ( c + 2. ) * uPx;
  vec4 s = vec4( texture2D( tPast, v ).rgb, 1. ) * m.x * m.y + vec4( texture2D( tPast, vec2( v.x, u.y ) ).rgb, 1. ) * m.x * a.y + vec4( texture2D( tPast, vec2( u.x, v.y ) ).rgb, 1. ) * a.x * m.y
    + vec4( texture2D( tPast, vec2( w.x, v.y ) ).rgb, 1. ) * e.x * m.y + vec4( texture2D( tPast, vec2( v.x, w.y ) ).rgb, 1. ) * m.x * e.y;
  return s.rgb / s.a;
}
void main() {
  ivec2 at = ivec2( gl_FragCoord.xy ), end = textureSize( tScene, 0 ) - 1; float z = texelFetch( tDepth, at, 0 ).x, d = uZ.y / ( ( z - 1. ) * 2. + uZ.x ); vec3 mul = vec3( 1. ), add = vec3( 0. );
  float own = texelFetch( tScene, at, 0 ).a; if ( ! ( own < 1e5 ) ) own = 1.;
  if ( uCorners > 0 ) {
    // ambient shadow and shafts from the half-size picture. Reads that belong to a thing at another distance hardly count, so nothing leaks over edges
    vec2 h = floor( gl_FragCoord.xy * uFine + .25 ) * uHalf; vec4 s0 = texture2D( tSoft, h - uHalf ), s1 = texture2D( tSoft, h + uHalf * vec2( 1., -1. ) ), s2 = texture2D( tSoft, h + uHalf * vec2( -1., 1. ) ), s3 = texture2D( tSoft, h + uHalf );
    vec4 k = vec4( s0.b, s1.b, s2.b, s3.b ) * d - 1.; k = 1. / ( .0015 + k * k ); vec3 s = ( s0.rga * k.x + s1.rga * k.y + s2.rga * k.z + s3.rga * k.w ) / dot( k, vec4( 1. ) ); s.y *= uMix.y;
    mul = ( 1. - ( 1. - .85 * min( own, 1. ) ) * ( 1. - s.x ) * uMix.x * vec3( 1., .985, .95 ) ) * ( 1. - .6 * clamp( 4. - 4. * own, 0., 1. ) * own * ( 1. - s.z ) ) * ( 1. + min( s.y, 0. ) ); add = uRay * max( s.y, 0. );
  }
  bool lens = E_BLUR > .005; vec3 blur = lens ? texture2D( tLens, vUv ).rgb : vec3( 0. );
  // this point and its neighbours tell which colours are possible here. The brightness is pressed together to 0 .. 1, so that a very bright point does not win over all others
  vec3 now = vec3( 0. ), m = vec3( 0. ), v = vec3( 0. ); vec2 o = vec2( 0. );
  for ( int y = -1; y < 2; y ++ ) for ( int x = -1; x < 2; x ++ ) {
    if ( uAround < 9 && x * y != 0 ) continue; ivec2 i = clamp( at + ivec2( x, y ), ivec2( 0 ), end ); vec3 c = sane( texelFetch( tScene, i, 0 ).rgb ) * mul + add;
    if ( lens || x * y != 0 ) {
      float a = texelFetch( tDepth, i, 0 ).x; if ( a < z ) { z = a; o = vec2( x, y ); }
      if ( lens ) c = mix( c, blur, smoothstep( .05, .3, unsharp( uZ.y / ( ( a - 1. ) * 2. + uZ.x ) ) ) );      // each by its own distance: at the outline of a person one is sharp, the next one is not
    }
    c /= 1. + E_EXPOSURE * max( c.r, max( c.g, c.b ) ); m += c; v += c * c; if ( x == 0 && y == 0 ) now = c;
  }
  m /= float( uAround ); v = sqrt( max( v / float( uAround ) - m * m, 0. ) ) * 1.1;
  // where was this point in the picture before? The nearest thing around it decides, so that edges move with the thing in front. Person and dog walk by themselves
  vec2 uv = vUv + o * uPx; vec3 p = place( uv, uZ.y / ( ( z - 1. ) * 2. + uZ.x ) ), w = uEye + uTurn * p, y = w - E_YOU, n = w - E_DOG;
  bool man = y.y > .04 && y.y < 2.2 && dot( y.xz, y.xz ) < .5, dog = n.y > .04 && n.y < 1.1 && dot( n.xz, n.xz ) < .7; vec3 go = man ? uStepYou : dog ? uStepDog : vec3( 0. ); p -= go * uTurn;
  vec4 b = uBack * vec4( p, 1. ); vec2 was = vUv - uv + b.xy / max( b.w, .01 ) * .5 + .5;
  // the sea moves, glitter on it is there only for a moment, and who walks also swings arms, legs and back (uSwing): there the new picture counts more, otherwise the pattern on the shirt smears
  float keep = was.x < 0. || was.y < 0. || was.x > 1. || was.y > 1. || b.w < .01 ? 0. : uKeep, sea = 1. - smoothstep( .15, .4, abs( w.y ) );
  keep *= ( 1. - .55 * ( man ? uSwing.x : dog ? uSwing.y : 0. ) ) * ( 1. - sea * ( .35 + .45 * smoothstep( .5, .8, max( now.r, max( now.g, now.b ) ) * E_EXPOSURE ) ) );
  vec3 c = mix( now, clamp( past( was ), m - v, m + v ), keep ); gl_FragColor = vec4( sane( c ), 1. );
}`;
const LAST_F = HEAD + GLSL_GRADE + `
uniform sampler2D tNow, tWide; uniform vec4 uGrain, uMix; uniform float uEdge;
float eye( vec4 c ) { return sqrt( dot( c.rgb, vec3( .3, .59, .11 ) ) * E_EXPOSURE ); }
void main() {
  vec4 c = texture2D( tNow, vUv ), a = texture2D( tNow, vUv - uPx * .5 ), b = texture2D( tNow, vUv + uPx * vec2( .5, -.5 ) ), e = texture2D( tNow, vUv + uPx * vec2( -.5, .5 ) ), f = texture2D( tNow, vUv + uPx * .5 ), k = c - ( a + b + e + f ) * .25;
  float la = eye( a ), lb = eye( b ), le = eye( e ), lf = eye( f ), l = eye( c ), lo = min( l, min( min( la, lb ), min( le, lf ) ) ), hi = max( l, max( max( la, lb ), max( le, lf ) ) );
  k *= uMix.w * ( 1. - smoothstep( .1, .35, hi - lo ) );      // sharpen what is fine, but not the outlines, they would get steps and dark lines
  // right after a cut there are no pictures to join with yet. Then edges are smoothed here: where the four corners of the point differ, take the average along the edge
  if ( uEdge > 0. && hi - lo > max( .035, hi * .1 ) ) {
    vec2 g = vec2( le + lf - la - lb, la + le - lb - lf ); g = clamp( g / ( min( abs( g.x ), abs( g.y ) ) + max( ( la + lb + le + lf ) * .03, .008 ) ), -7., 7. ) * uPx;
    vec4 n = ( texture2D( tNow, vUv - g / 6. ) + texture2D( tNow, vUv + g / 6. ) ) * .5, m = n * .5 + ( texture2D( tNow, vUv - g * .5 ) + texture2D( tNow, vUv + g * .5 ) ) * .25; float lm = eye( m );
    c = mix( c, lm < lo || lm > hi ? n : m, uEdge ); k *= 1. - uEdge;
  }
  c.rgb = max( c.rgb + clamp( k.rgb, - min( vec3( .07 ), c.rgb * .12 ), vec3( .07 ) ), 0. );      // darker only a little: otherwise every star gets a black ring
  // a little more contrast against the wider surroundings: shapes stand out from what is behind them. Then back to the real brightness, and the glow
  vec4 w = texture2D( tWide, vUv ); float more = 1. + uGrain.w * clamp( eye( c ) - w.a, -.16, .16 ); c.rgb *= more / max( 1. - E_EXPOSURE * max( c.r, max( c.g, c.b ) ), .015 );
  c.rgb += w.rgb * ( uMix.z / E_EXPOSURE );
  vec2 v = vUv * 2. - 1.; c.rgb *= 1. - E_VIG * smoothstep( .2, 1.15, dot( v, v ) * .5 );
  vec3 o = sRGBTransferOETF( vec4( envGrade( c.rgb ), 1. ) ).rgb;
  gl_FragColor = vec4( o + ( textureLod( uNoise, gl_FragCoord.xy / 256. + uGrain.xy, 0. ).a - .5 ) * uGrain.z, 1. );
}`;

/* ================= automatic speed control ================= */
// A ladder from the full picture down to a light one: first fewer points, then fewer effects, at last less to see far away.   scale: points per side, detail: 2 all, 1 about half the samples, 0 no shadow and shafts, tiles: how far plants and rocks are drawn
export const LADDER = [
  { scale: 1, detail: 2, tiles: 1 }, { scale: .88, detail: 2, tiles: 1 }, { scale: .77, detail: 2, tiles: .9 }, { scale: .77, detail: 1, tiles: .8 }, { scale: .68, detail: 0, tiles: .7 }, { scale: .58, detail: 0, tiles: .6 }
];
// Looks at real frame times in pieces of about a second and moves one step at a time. It cannot swing between two steps: a step up that turns out too heavy is taken back
// at once, and each time this happens it waits longer before it tries that step again. feed(ms) once per frame, change(step) is called when something has to change
// low: for how many seconds it has had to stay on the lower half, or has given up although fewer than 25 pictures a second come: then going down brought nothing, the points are not the load. (30 a second may just be a display that saves power)
export function speedControl(last, change) {
  const SLOW = 23, FINE = 18.4, TRY = 10, LONG = 900, TIRED = 40;            // ms per frame: above 23 (43 pictures a second) is too slow, below 18.4 there may be room. Then after 10 good seconds one step up
  const times = new Float32Array(160), sorted = new Float32Array(160), wait = new Float32Array(last + 1).fill(TRY);
  const C = { step: 0, ms: 0, base: 0, good: 0, bad: 0, trial: 0, from: -1, fromMs: 0, moves: 0, long: 0, low: 0 }; let n = 0, sum = 0, rest = 2500;
  const clear = ms => { n = 0; sum = 0; rest = ms; };
  const go = step => { C.step = step; C.good = C.bad = 0; C.moves++; clear(700); change(step); };      // the frames right after a change say nothing
  function judge(ms) {
    C.ms = ms; if (C.base && ms < C.base * .8) C.base = 0;                     // the display runs faster again (power saving is off)
    const slow = Math.max(SLOW, C.base * 1.25), fine = Math.max(FINE, C.base * 1.1);
    if (ms > slow) {
      C.good = 0; if (++C.bad < (C.trial > 0 || ms > slow * 1.7 ? 1 : 2)) return;
      if (C.trial > 0) { wait[C.step] = Math.min(LONG, wait[C.step] * 3); C.trial = 0; go(C.step + 1); return; }      // the step up was too much
      if (C.step < last) {
        const useless = C.from >= 0 && ms > C.fromMs * .93; if (C.from < 0) { C.from = C.step; C.fromMs = ms; }      // if the step before brought nothing: two at once, to know soon whether going down helps at all
        wait[C.step] = Math.min(LONG, wait[C.step] * 1.6); go(Math.min(last, C.step + (useless || ms > slow * 2 ? 2 : 1))); return;
      }
      // all the way down and it did not help: then not the picture is slow. The display runs at 30 pictures a second (power saving), or the processor sets the pace. Give the picture back
      if (C.from >= 0 && ms > C.fromMs * .93) { C.base = ms; const f = C.from; C.from = -1; wait.fill(TRY); go(f); } else C.bad = 0;
    } else {
      C.bad = 0; if (C.trial > 0) { C.trial--; if (C.trial === 0) C.good = 0; return; }
      if (ms >= fine) { C.good = Math.max(0, C.good - 1); return; }
      if (++C.good >= wait[C.step - 1] && C.step > 0) { C.from = -1; C.trial = 4; go(C.step - 1); }
    }
  }
  C.feed = ms => {
    if (!(ms > 0)) return; C.low = C.step > 2 || C.base > TIRED ? C.low + Math.min(250, ms) / 1000 : 0; if (ms <= 250) C.long = 0; else if (++C.long < 4) { clear(0); return; }              // a break: another tab, loading, a phone call. Several in a row are no break but a very slow phone
    if (rest > 0) { rest -= ms; return; }
    times[n++] = ms; sum += ms; if (sum < 950 && n < times.length) return;
    // the middle of all times: single hiccups do not count, but many do
    sorted.fill(1e9); sorted.set(times.subarray(0, n)); sorted.sort(); const a = Math.floor(n * .1), b = Math.max(a + 1, Math.ceil(n * .9)); let m = 0; for (let i = a; i < b; i++) m += sorted[i]; clear(0); judge(m / (b - a));
  };
  C.reset = () => { wait.fill(TRY); C.step = C.good = C.bad = C.trial = C.base = C.low = 0; C.from = -1; clear(2500); };
  return C;
}

export function buildPost({ renderer }) {
  const v2 = () => ({ value: new THREE.Vector2() }), v3 = () => ({ value: new THREE.Vector3() }), v4 = () => ({ value: new THREE.Vector4() }), tex = () => ({ value: null });
  const U = { tPlain: tex(), tScene: tex(), tDepth: tex(), tSoft: tex(), tGlow: tex(), tWide: tex(), tLens: tex(), tNow: tex(), tPast: tex(), uPx: v2(), uHalf: v2(), uZ: v2(), uLens: v4(), uEye: v3(), uTurn: { value: new THREE.Matrix3() }, uSun: v4(), uSunV: v3(), uRay: v3(), uGrain: { value: new THREE.Vector4(0, 0, .02, 1) }, uMix: { value: new THREE.Vector4(1, .6, .55, .3) }, uCorners: { value: 8 }, uRays: { value: 10 }, uTouch: { value: 0 }, uAround: { value: 9 }, uWide: { value: 0 }, uPhase: { value: 0 }, uKeep: { value: 0 }, uEdge: { value: 1 }, uFine: { value: .5 }, uBlades: { value: 18 }, uBack: { value: new THREE.Matrix4() }, uStepYou: v3(), uStepDog: v3(), uSwing: v2() };
  const pass = (fragmentShader, defines = {}, vertexShader = SCREEN_V) => screenPass(new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, defines, uniforms: envUniforms(U), vertexShader, fragmentShader }));
  const soft = pass(SOFT_F, {}, SOFT_V), glow = pass(GLOW_F), wide = pass(WIDE_F), lens = pass(LENS_F), join = pass(JOIN_F), last = pass(LAST_F);
  let T = null, w = 1, h = 1, count = 0, calm = 1, shown = null; const s = new THREE.Vector2(), sun = new THREE.Vector3();
  const multi = renderer.getContext().getContextAttributes().antialias, plain = pass('uniform sampler2D tPlain; varying vec2 vUv; void main() { gl_FragColor = texture2D( tPlain, vUv ); }'); let raw = null;
  const drop = () => { if (raw) { raw.dispose(); raw = null; } if (T) { for (const t of Object.values(T)) t.dispose(); if (T.main.depthTexture) T.main.depthTexture.dispose(); } T = null; };
  // at "Max" a computer works out corner shadows, shafts and blur for every point. A phone has the points for it too (up to 2.5 per CSS pixel), but not the memory: there as at high, and two samples per point instead of four. The eight places inside a point (SHIFT) make up for it
  const full = () => GFX.max && !LITE ? 1 : 2;
  function make() {
    const most = GFX.max;
    const half = (k, o) => new THREE.WebGLRenderTarget(Math.ceil(w / k), Math.ceil(h / k), { type: THREE.HalfFloatType, depthBuffer: false, ...o });
    T = { main: new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, samples: GFX.level === 2 ? most && LITE ? 2 : 4 : 0, depthTexture: new THREE.DepthTexture(w, h, THREE.UnsignedIntType) }),
      soft: half(full()), glow: half(4, { generateMipmaps: true, minFilter: THREE.LinearMipmapNearestFilter }), wide: half(4), lens: half(full()), now: half(1), past: half(1) };
    U.tScene.value = T.main.texture; U.tDepth.value = T.main.depthTexture; U.tSoft.value = T.soft.texture; U.tGlow.value = T.glow.texture; U.tWide.value = T.wide.texture; U.tLens.value = T.lens.texture; count = 0;
    U.uPx.value.set(1 / w, 1 / h); U.uHalf.value.set(1 / T.soft.width, 1 / T.soft.height); U.uWide.value = THREE.MathUtils.clamp(Math.log2(Math.sqrt(w * h) / 574), -1, 3);
  }
  // a pass over a whole target. It is cleared first although everything is painted over: then a phone does not have to load the old content into its fast memory
  const draw = (p, t) => { renderer.setRenderTarget(t); renderer.clear(true, false, false); p.draw(renderer, t); };
  /* ---------- joining with the pictures before ---------- */
  // places inside a point, evenly spread over eight frames
  const SHIFT = [[0, -.167], [-.25, .167], [.25, -.389], [-.375, -.056], [.125, .278], [-.125, -.278], [.375, .056], [-.437, .389]];
  const view = new THREE.Matrix4(), straight = new THREE.Matrix4(), eye = new THREE.Vector3(), front = new THREE.Vector3(), ahead = new THREE.Vector3(), feet = new Float32Array(6);
  function follow(scene, camera) {
    // after a cut (another place, another scene) the pictures before are worth nothing
    camera.getWorldDirection(ahead); const far = eye.distanceTo(U.uEye.value), turned = ahead.dot(front); if (scene !== shown || far > 2 || turned < .8) count = 0;
    // falling rain is in another place in each picture and would be lost in the average. So the more it rains, the less the pictures are joined, and the edges are smoothed in the last pass
    calm = 1 - Math.min(1, ENV.rain * 1.5); U.uKeep.value = Math.min(far > .002 || turned < .999999 ? .9 : .94, count / (count + 1)) * (.2 + .8 * calm);
    U.uEdge.value = Math.max(1 - calm, Math.min(1, 1 - (count - 1) / 5)); U.uPhase.value = ENV.turn = calm < .8 ? 0 : count * .618034 % 1;
    U.uBack.value.multiplyMatrices(view, camera.matrixWorld);
    for (const [k, f, i] of STEPS) { const x = f[0] - feet[i], y = f[1] - feet[i + 1], z = f[2] - feet[i + 2]; if (x * x + y * y + z * z < 1) k.value.set(x, y, z); else k.value.set(0, 0, 0); const s = i ? 'y' : 'x', w = U.uSwing.value; w[s] = Math.max(w[s] * .9, Math.min(1, k.value.length() * 60)); feet[i] = f[0]; feet[i + 1] = f[1]; feet[i + 2] = f[2]; }
    view.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse); eye.copy(U.uEye.value); front.copy(ahead); shown = scene;
  }
  const STEPS = [[U.uStepYou, ENV.you, 0], [U.uStepDog, ENV.dog, 3]];
  function aim(camera) {
    const P = camera.projectionMatrix.elements, night = ENV.night > .5, dir = night ? ENV.moonDir : ENV.sunDir;
    U.uLens.value.set(1 / P[0], 1 / P[5], P[8], P[9]); U.uZ.value.set(1 + P[10], P[14]); U.uEye.value.setFromMatrixPosition(camera.matrixWorld); U.uTurn.value.setFromMatrix4(camera.matrixWorld);
    sun.set(dir[0], dir[1], dir[2]).transformDirection(camera.matrixWorldInverse); U.uSunV.value.copy(sun);
    const k = Math.max(-sun.z, .08), ahead = THREE.MathUtils.smoothstep(-sun.z, .05, .55), power = (night ? ENV.moon * .5 : ENV.sunVis) * ahead * (1 + Math.min(1, ENV.mist * 40));      // thicker in mist
    U.uSun.value.set(.5 + .5 * (P[0] * sun.x + P[8] * sun.z) / k, .5 + .5 * (P[5] * sun.y + P[9] * sun.z) / k, power, w / h);
    if (night) U.uRay.value.set(.10, .13, .2); else U.uRay.value.set(ENV.sunCol[0], ENV.sunCol[1], ENV.sunCol[2]).multiplyScalar(.55 + .45 * ENV.gild);      // the low sun throws the clearest beams
  }
  /* ---------- can this device draw into half-float pictures and make smaller copies of them? Otherwise the picture goes straight to the screen, as at low quality ---------- */
  const able = () => {
    if (TEST.has('nohalf') || !(renderer.extensions.has('EXT_color_buffer_float') || renderer.extensions.has('EXT_color_buffer_half_float'))) return false;
    const gl = renderer.getContext(), t = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, depthTexture: new THREE.DepthTexture(4, 4, THREE.UnsignedIntType) });
    for (let i = 0; i < 8 && gl.getError(); i++);                              // forget errors of others
    renderer.setRenderTarget(t); const whole = gl.checkFramebufferStatus(gl.FRAMEBUFFER) === gl.FRAMEBUFFER_COMPLETE; renderer.setRenderTarget(null);
    renderer.state.bindTexture(gl.TEXTURE_2D, renderer.properties.get(t.texture).__webglTexture); gl.generateMipmap(gl.TEXTURE_2D); const ok = whole && !gl.getError(); renderer.state.unbindTexture();
    t.dispose(); t.depthTexture.dispose(); return ok;
  };
  const state = { half: able(), step: 0, scale: 1, detail: 2, ms: 0, get low() { return speed.low; }, auto: TEST.get('adapt') !== '0' };
  const samples = () => { const k = [0, 1, 2][state.detail], hi = GFX.level === 2; U.uCorners.value = k ? (hi ? 18 : 8) >> (2 - k) : 0; U.uTouch.value = k > 1 ? hi ? 10 : 5 : 0; U.uRays.value = k ? (hi ? 18 : 10) >> (2 - k) : 0; U.uFine.value = 1 / full(); U.uBlades.value = GFX.max ? 40 : 18; U.uAround.value = k > 1 ? 9 : 5; };
  const take = step => {
    const s = LADDER[step]; Object.assign(state, { step, scale: s.scale, detail: s.detail }); tileScale.k = s.tiles * (GFX.max ? 1.4 : GFX.level ? 1 : .75); samples();
    if (GFX.scale !== s.scale) { GFX.scale = s.scale; renderer.setPixelRatio(GFX.dpr * s.scale); P.size(); }
  };
  const speed = speedControl(LADDER.length - 1, take);
  let before = 0;
  const P = {
    state, speed, take, U, get targets() { return T; },
    size() { renderer.getDrawingBufferSize(s); const a = Math.max(1, s.x), b = Math.max(1, s.y); if (a === w && b === h) return; w = a; h = b; drop(); },
    cut() { count = 0; },      // the picture has jumped to another place: the ones before are worth nothing
    rest() { before = 0; },      // the picture before this one is not a measure: menus are drawn less often
    render(scene, camera) {
      const now = performance.now(); if (state.auto && before) { speed.feed(now - before); state.ms = speed.ms; } before = now;
      renderer.info.render.frame++;      // three marks who casts a shadow with the number of the next picture and then leaves out their bones there: without passes in between the skin stood one picture behind its own teeth
      if (GFX.level === 0 || !state.half) { if (multi) { renderer.setRenderTarget(null); renderer.render(scene, camera); return; }
        if (!raw) { raw = new THREE.WebGLRenderTarget(w, h, { samples: 4, colorSpace: THREE.SRGBColorSpace, internalFormat: 'RGBA8' }); raw.isXRRenderTarget = true; U.tPlain.value = raw.texture; }
        renderer.setRenderTarget(raw); renderer.render(scene, camera); renderer.setRenderTarget(null); plain.draw(renderer, null); return; }
      if (!T) make();
      camera.updateMatrixWorld(); aim(camera); follow(scene, camera);
      // the whole picture shifted by a part of a point, another one in each frame
      const m = camera.projectionMatrix, e = m.elements, x = e[8], y = e[9], [i, j] = SHIFT[count % 8]; straight.copy(camera.projectionMatrixInverse); e[8] += i * 2 / w * calm; e[9] += j * 2 / h * calm; camera.projectionMatrixInverse.copy(m).invert();
      renderer.setRenderTarget(T.main); renderer.render(scene, camera); e[8] = x; e[9] = y; camera.projectionMatrixInverse.copy(straight);
      const t = T.past; T.past = T.now; T.now = t; U.tPast.value = T.past.texture; U.tNow.value = T.now.texture;
      // never more than five small passes in a frame: while something is out of focus, the corners and the glow take turns. Both change so slowly that this is not seen
      const focus = ENV.blur > .005, odd = count % 2 === 1, all = !focus || count === 0;
      if (state.detail && (all || odd)) draw(soft, T.soft); if (focus) draw(lens, T.lens); draw(join, T.now); if (all || !odd) { draw(glow, T.glow); draw(wide, T.wide); } count++;
      if (!CALM.matches) { U.uGrain.value.x = Math.random(); U.uGrain.value.y = Math.random(); } renderer.setRenderTarget(null); last.draw(renderer, null);
    }
  };
  // another quality: start again at the top of the ladder. main.js sets the new resolution right after this
  GFX.on(() => { ENV.turn = 0; speed.reset(); Object.assign(state, { step: 0, scale: 1, detail: 2 }); GFX.scale = 1; tileScale.k = GFX.max ? 1.4 : GFX.level ? 1 : .75; samples(); drop(); });
  // the graphics context was lost (phone calls, too many tabs) and is back. three.js builds its own things anew, the targets here have to follow. The old ones are gone already
  renderer.domElement.addEventListener('webglcontextrestored', () => { T = null; });
  return P;
}
