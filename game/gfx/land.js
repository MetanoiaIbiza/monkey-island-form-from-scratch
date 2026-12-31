// The land: ground, cliffs, loose rocks, dry-stone walls, and a map of all heights for the other files.
import * as THREE from '../lib/three.js';
import { solid } from './solid.js';
import { buildVedra } from './vedra.js';
import { buildFaraway } from './faraway.js';
import { AREA, COAST, CLIFF, PATH, POOLS, TIDE, QPOS, TRACKS, WAYS, FIELDS, H, tab, fbm, noise2, sstep, lerp, seeded, distPath, onTrack, onWay, onOldLand, cleared, slopeAt, nearKey, nearBuild, scatter, inlet } from './terrain.js';
import { SCANS, dropScan } from './scans.js';
import { CROWNS } from './farshade.js';
import { GROUND, LAND, LIGHT, LITE, RICH, ENV, GFX, GLSL_LAND, SCREEN_V, addTile, envUniforms, every, mirrored, noiseTex, screenPass } from './core.js';
import { GLSL_WOODS } from './woodplan.js';

/* ================= ground textures, put together by the graphics chip when the game starts ================= */
// Layers: dry sand, trodden sand, dry soil with small stones, stony path, limestone, dry seaweed, a cliff seen from the front, stones and gravel between bare rock, the humps of the ground.
// Most of them are scans of real ground (scans.js); seaweed and humps are painted here, and so is every scan that did not arrive. SIZES: metres one picture covers, the true size of the scan.
// relief: slope east, slope south, height, how much light of the low sun (or moon) arrives, with the small shadows (cliff: how open the place is). paint: colour (square root of linear light)
const CLIFFS = 6, STONY = 7, HUMPS = 8, LAYERS = 9, TILE = 2.4, CRAG = 24, ROCK = 5.3, HUMP = 13, SIZES = [2.04, 2.07, 4, 2, TILE, TILE, CRAG, 3, HUMP], SIZE = l => SIZES[l];
const RANGE = l => SCANS.has(l) ? [[-.0115, .0095], [-.014, .0091], [-.01, .0145], [-.011, .0146], [-.0214, .021], 0, [-1.3, 1.3], [-.0417, .0615]][l] : l === HUMPS ? [-.10, .15] : l === CLIFFS ? [-1.3, 1.3] : l === 4 || l === STONY ? [-.045, .045] : [-.014, .030];      // lowest and highest point of a layer in metres
// noise from whole numbers: every chip gets exactly the same picture
const NOISE_F = `
uint pcg( uint v ) { uint s = v * 747796405u + 2891336453u, w = ( ( s >> ( ( s >> 28u ) + 4u ) ) ^ s ) * 277803737u; return ( w >> 22u ) ^ w; }
uint cellHash( ivec2 c, int per, int seed ) { c = ivec2( ( c.x % per + per ) % per, ( c.y % per + per ) % per ); return pcg( uint( c.x ) + 1013u * pcg( uint( c.y ) + 131u * uint( seed ) ) ); }
float r1( uint h ) { return float( h >> 8u ) / 16777216.; }
vec2 fade( vec2 f ) { return f * f * f * ( f * ( f * 6. - 15. ) + 10. ); }
float corner( ivec2 c, int per, int seed, vec2 o ) { float a = r1( cellHash( c, per, seed ) ) * 6.2831853; return dot( vec2( cos( a ), sin( a ) ), o ); }
// soft noise, about -1 .. 1; per = cells per picture, so everything tiles
float gn( vec2 uv, int per, int seed ) {
  vec2 p = uv * float( per ), q = floor( p ), f = p - q, k = fade( f ); ivec2 i = ivec2( q );
  return 1.5 * mix( mix( corner( i, per, seed, f ), corner( i + ivec2( 1, 0 ), per, seed, f - vec2( 1., 0. ) ), k.x ), mix( corner( i + ivec2( 0, 1 ), per, seed, f - vec2( 0., 1. ) ), corner( i + ivec2( 1 ), per, seed, f - 1. ), k.x ), k.y );
}
// several octaves; each one turned by a matrix of whole numbers, so the grid never shows and the picture still tiles
float fb( vec2 uv, int per, int oct, int seed ) { float a = 0., w = .5; for ( int k = 0; k < 8; k ++ ) { if ( k >= oct ) break; a += w * gn( uv, per, seed + k * 17 ); uv = mat2( 2., 1., -1., 2. ) * uv; w *= .46; } return a; }
// broken blocks, each one tilted and set a little higher or lower: x height, y distance to the edge, two random numbers of the block
vec4 blocks( vec2 uv, int per, int seed, float loose, float tilt ) {
  vec2 p = uv * float( per ), q = floor( p ), f = p - q, od = vec2( 0. ); float d1 = 9., d2 = 9.; uint id = 0u;
  for ( int y = -1; y <= 1; y ++ ) for ( int x = -1; x <= 1; x ++ ) { uint h = cellHash( ivec2( q ) + ivec2( x, y ), per, seed ); vec2 o = vec2( float( x ), float( y ) ) + .5 + loose * ( vec2( r1( h ), r1( pcg( h ) ) ) - .5 ) - f; float d = dot( o, o ); if ( d < d1 ) { d2 = d1; d1 = d; id = h; od = o; } else if ( d < d2 ) d2 = d; }
  float a = r1( pcg( id + 3u ) ), b = r1( pcg( id + 7u ) ), t = r1( pcg( id + 11u ) ) * 6.2831853; return vec4( ( a - .5 ) + dot( od, vec2( cos( t ), sin( t ) ) ) * tilt * ( .3 + .7 * b ), sqrt( d2 ) - sqrt( d1 ), a, b );
}
// folded like paper: flat sides, sharp edges and gullies, -1 .. 1. per: even number of folds after which it repeats
float folds( float x, int per, int seed ) {
  float i = floor( x ), f = x - i; int n = ( int( i ) % per + per ) % per, m = ( n + 1 ) % per; float a = .35 + .65 * r1( pcg( uint( n + seed * 977 ) ) ), b = .35 + .65 * r1( pcg( uint( m + seed * 977 ) ) ), c = .28 + .44 * r1( pcg( uint( n * 3 + seed * 131 ) ) );
  f = f < c ? f / c * .5 : .5 + ( f - c ) / ( 1. - c ) * .5; return ( n & 1 ) == 0 ? mix( a, -b, f ) : mix( -a, b, f );
}
`;
const PAINT_F = NOISE_F + `
uniform int uLayer, uStep, uScan; uniform sampler2D uHeight, uScanC, uScanR; uniform vec3 uLight; uniform vec2 uScanH, uRange; uniform float uTile, uPx;      // uScan: 1 this layer is a scan
varying vec2 vUv;
float grain( vec2 uv, int seed ) { return r1( cellHash( ivec2( floor( uv / uPx ) ), int( 1. / uPx + .5 ), seed ) ); }
// cells: distance to the middle, distance to the edge, two random numbers of the cell
vec4 cells( vec2 uv, int per, int seed, float loose ) {
  vec2 p = uv * float( per ), q = floor( p ), f = p - q; float d1 = 9., d2 = 9.; uint id = 0u;
  for ( int y = -1; y <= 1; y ++ ) for ( int x = -1; x <= 1; x ++ ) { uint h = cellHash( ivec2( q ) + ivec2( x, y ), per, seed ); vec2 o = vec2( float( x ), float( y ) ) + .5 + loose * ( vec2( r1( h ), r1( pcg( h ) ) ) - .5 ) - f; float d = dot( o, o ); if ( d < d1 ) { d2 = d1; d1 = d; id = h; } else if ( d < d2 ) d2 = d; }
  return vec4( sqrt( d1 ), sqrt( d2 ) - sqrt( d1 ), r1( pcg( id + 7u ) ), r1( pcg( id + 99u ) ) );
}
// single stones, shells: ellipsoids that lie loosely. x height 0..1, y and z random numbers
vec3 lumps( vec2 uv, int per, int seed, float dens, float r0, float r1_, float flat_ ) {
  vec2 p = uv * float( per ), q = floor( p ), f = p - q; vec3 best = vec3( 0. );
  for ( int y = -1; y <= 1; y ++ ) for ( int x = -1; x <= 1; x ++ ) { uint h = cellHash( ivec2( q ) + ivec2( x, y ), per, seed ); if ( r1( h ) > dens ) continue; uint h2 = pcg( h ), h3 = pcg( h2 ), h4 = pcg( h3 );
    vec2 o = f - vec2( float( x ), float( y ) ) - vec2( r1( h2 ), r1( h3 ) ); float a = r1( h4 ) * 6.2831853, c = cos( a ), s = sin( a ), r = mix( r0, r1_, r1( pcg( h4 ) ) ); o = vec2( c * o.x + s * o.y, ( -s * o.x + c * o.y ) * ( 1. + flat_ * r1( h3 ) ) ) / r;
    float an = atan( o.y, o.x ), k = 1. - dot( o, o ) * ( 1. + .22 * sin( an * 3. + a * 5. ) + .14 * sin( an * 5. + a * 9. ) ); if ( k > 0. ) { float z = sqrt( k ) * ( .6 + .4 * r1( h2 ) ) * r / r1_; if ( z > best.x ) best = vec3( z, r1( pcg( h2 ) ), r1( pcg( h3 ) ) ); } }
  return best;
}
// straw, needles, ribbons of seaweed: slightly bent lines. x height 0..1 across, y random number, z place along the line
vec3 straws( vec2 uv, int per, int seed, float dens, float len, float wid, vec2 lean, float loose, float bend ) {
  vec2 p = uv * float( per ), q = floor( p ), f = p - q; vec3 best = vec3( 0. );
  for ( int y = -1; y <= 1; y ++ ) for ( int x = -1; x <= 1; x ++ ) { uint h = cellHash( ivec2( q ) + ivec2( x, y ), per, seed ); if ( r1( h ) > dens ) continue; uint h2 = pcg( h ), h3 = pcg( h2 );
    vec2 o = f - vec2( float( x ), float( y ) ) - vec2( r1( h2 ), r1( h3 ) ); float a = r1( pcg( h3 ) ) * 6.2831853; vec2 dir = normalize( mix( lean, vec2( cos( a ), sin( a ) ), loose ) + 1e-4 ); float l = len * ( .45 + .55 * r1( pcg( h2 + 5u ) ) ), al = dot( o, dir ), ac = dot( o, vec2( -dir.y, dir.x ) ) + ( r1( pcg( h3 + 9u ) ) - .5 ) * bend * al * al / len;
    float d = length( vec2( max( abs( al ) - l, 0. ), ac ) ) / wid; if ( d < 1. ) { float z = ( 1. - d * d ) * ( .55 + .45 * r1( pcg( h + 3u ) ) ); if ( z > best.x ) best = vec3( z, r1( pcg( h + 21u ) ), al / l ); } }
  return best;
}
// soft dents with a raised rim, old steps in the sand
float dents( vec2 uv, int per, int seed, float dens, float size, float slim ) {
  vec2 p = uv * float( per ), q = floor( p ), f = p - q; float s = 0.;
  for ( int y = -1; y <= 1; y ++ ) for ( int x = -1; x <= 1; x ++ ) { uint h = cellHash( ivec2( q ) + ivec2( x, y ), per, seed ); if ( r1( h ) > dens ) continue; uint h2 = pcg( h ), h3 = pcg( h2 ); vec2 o = f - vec2( float( x ), float( y ) ) - vec2( r1( h2 ), r1( h3 ) );
    float a = r1( pcg( h3 ) ) * 6.2831853, c = cos( a ), sn = sin( a ); o = vec2( c * o.x + sn * o.y, ( -sn * o.x + c * o.y ) * slim ) / ( size * ( .6 + .4 * r1( pcg( h2 + 3u ) ) ) ); float d2 = dot( o, o ), k = max( 0., 1. - d2 * .42 ); s += ( .5 + .5 * r1( pcg( h + 5u ) ) ) * ( .75 * k * k * smoothstep( .35, 1.25, d2 ) - max( 0., 1. - d2 ) * smoothstep( 0., .55, 1. - d2 ) ); }
  return s;
}
float ripple( vec2 uv, vec2 k, float w ) { float t = fract( dot( k, uv ) + w ); return t < .68 ? smoothstep( 0., 1., t / .68 ) : 1. - smoothstep( 0., 1., ( t - .68 ) / .32 ); }   // rises gently with the wind, falls steeply

// h height in metres, c colour (linear), m 1 soil .. 0 things that keep their own colour
void layer( int l, vec2 uv, out float h, out vec3 c, out float m ) {
  float g = grain( uv, 3 ), g2 = grain( uv, 4 ); m = 1.;
  if ( l == 0 ) {            // sand with ripples of the wind
    float w = 1.5 * fb( uv, 3, 3, 11 ), a = ripple( uv, vec2( 10., 18. ), w ), b = ripple( uv, vec2( 8., 19. ), w * 1.2 + 2.4 * fb( uv, 4, 2, 23 ) + .3 ), n = fb( uv, 4, 2, 5 ) * 1.6, rp = mix( a, b, smoothstep( -.12, .12, n ) );
    float amp = mix( .22, 1., smoothstep( -.42, .2, 1.7 * fb( uv, 2, 3, 31 ) ) ); vec3 sh = lumps( uv, 9, 71, .16, .035, .075, 1.2 ), st = lumps( uv, 21, 77, .13, .05, .12, .6 );
    h = .0068 * amp * rp + .009 * fb( uv, 3, 3, 41 ) + .0011 * gn( uv, 96, 51 ) + .0007 * g;
    c = mix( vec3( .60, .425, .235 ), vec3( .80, .615, .385 ), .28 + .5 * rp * amp + .22 * g ); c = mix( c, vec3( .36, .235, .15 ), step( .985, g2 ) * .26 ); c = mix( c, vec3( .95, .86, .72 ), step( .982, g ) * .34 );
    if ( st.x > 0. ) { h += .007 * st.x; c = mix( vec3( .42, .33, .26 ), vec3( .78, .66, .52 ), st.y ) * ( .75 + .25 * st.x ); m = .15; }
    if ( sh.x > 0. ) { h += .011 * sh.x; c = mix( vec3( .90, .80, .69 ), vec3( .80, .52, .40 ), sh.y * sh.y ) * ( .8 + .2 * sin( sh.x * 26. ) * sh.z ); m = 0.; }
  } else if ( l == 1 ) {     // trodden sand: soft old steps, crumbs, bits of shells and straw
    float n = fb( uv, 5, 5, 42 ), d = dents( uv, 7, 64, .62, .74, 1.9 ), d2 = dents( uv, 15, 65, .5, .62, 1.2 );
    vec3 st = lumps( uv, 26, 78, .20, .05, .14, .7 ), sh = lumps( uv, 13, 72, .12, .04, .085, 1.1 ), fi = straws( uv, 9, 81, .26, .34, .020, vec2( .8, .6 ), .8, .5 );
    h = .013 * d + .005 * d2 + .012 * n + .0016 * gn( uv, 80, 52 ) + .0008 * g;
    c = mix( vec3( .56, .39, .215 ), vec3( .77, .585, .365 ), clamp( .5 + .28 * d + .16 * d2 + .5 * n + .24 * ( g - .5 ), 0., 1. ) ); c = mix( c, vec3( .34, .22, .14 ), step( .98, g2 ) * .26 ); c = mix( c, vec3( .95, .86, .72 ), step( .985, g ) * .30 );
    if ( fi.x > 0. ) { h += .003 * fi.x; c = mix( vec3( .42, .29, .13 ), vec3( .78, .60, .32 ), fi.y ); m = .1; }
    if ( st.x > 0. ) { h += .008 * st.x; c = mix( vec3( .38, .30, .24 ), vec3( .80, .68, .54 ), st.y ) * ( .72 + .28 * st.x ); m = .1; }
    if ( sh.x > 0. ) { h += .009 * sh.x; c = mix( vec3( .92, .84, .74 ), vec3( .72, .50, .42 ), sh.y ); m = 0.; }
  } else if ( l == 2 ) {     // dry soil under the meadow: crumbs, a few cracks, a mat of old straw
    vec2 q = uv + .03 * vec2( fb( uv, 6, 2, 91 ), fb( uv, 6, 2, 92 ) ); vec4 v = cells( q, 9, 94, 1. ); float n = fb( uv, 5, 6, 96 ), crack = smoothstep( .05, .0, v.y ) * smoothstep( .05, .4, 1.6 * fb( uv, 3, 2, 95 ) );
    vec3 a = straws( uv, 23, 101, .95, .75, .036, vec2( .5, .866 ), .7, .5 ), b = straws( uv, 31, 102, .95, .8, .046, vec2( .6, .8 ), .8, .5 ), e = straws( uv, 27, 103, .9, .8, .040, vec2( .4, .9 ), .85, .5 ), st = lumps( uv, 19, 104, .16, .06, .19, .5 );
    h = .020 * n + .004 * gn( uv, 44, 97 ) - .007 * crack + .0012 * g; c = mix( vec3( .33, .205, .11 ), vec3( .56, .385, .22 ), clamp( .5 + n + .2 * ( g - .5 ), 0., 1. ) ) * ( 1. - .4 * crack );
    float cov = smoothstep( -.45, .3, 1.6 * fb( uv, 3, 3, 99 ) ); vec3 s = a.x > b.x ? a : b; if ( e.x > s.x ) s = e;
    if ( s.x > 1.04 - cov ) { h += .0035 * s.x; c = mix( c, mix( vec3( .42, .30, .14 ), vec3( .74, .57, .30 ), s.y ), .45 + .4 * s.x ); m = .5; }
    if ( st.x > 0. ) { h += .015 * st.x; c = mix( vec3( .44, .37, .30 ), vec3( .72, .63, .51 ), st.y ) * ( .7 + .3 * st.x ); m = .1; }
  } else if ( l == 3 ) {     // path: red earth trodden hard, stones worn flat
    float n = fb( uv, 6, 6, 111 ), n2 = 1.7 * fb( uv, 3, 2, 112 ); vec2 q = uv + .012 * vec2( fb( uv, 13, 2, 113 ), fb( uv, 13, 2, 114 ) ); h = .014 * n + .0022 * gn( uv, 60, 115 ) + .0010 * g; c = mix( vec3( .33, .150, .075 ), vec3( .58, .335, .19 ), clamp( .5 + .9 * n + .22 * ( g - .5 ), 0., 1. ) );
    for ( int k = 0; k < 3; k ++ ) { int per = k == 0 ? 14 : k == 1 ? 29 : 58; vec4 v = cells( q, per, 116 + k, .9 ); float on = step( v.z, k == 0 ? .15 : k == 1 ? .24 : .40 ) * step( -.35 + .25 * float( k ), n2 + .9 * v.w ), dome = smoothstep( .08, .46, v.y ) * on;
      if ( dome > .02 ) { h += ( k == 0 ? .016 : k == 1 ? .010 : .005 ) * dome * ( .5 + .5 * v.w ); vec3 s = mix( mix( vec3( .44, .365, .29 ), vec3( .76, .655, .51 ), v.w ), vec3( .60, .34, .20 ), step( .74, fract( v.z * 37. ) ) ); float e = smoothstep( .02, .34, dome ); c = mix( c, s * ( .84 + .16 * g + .25 * n ), e ); m = mix( m, .15, e ); } }
  } else if ( l == 4 ) {     // limestone: broken blocks, a few open joints, water-worn holes, stains and lichen
    float n = fb( uv, 3, 6, 136 ), fine = fb( uv, 21, 4, 147 ), open_ = smoothstep( -.25, .45, 1.6 * fb( uv, 3, 2, 131 ) ); vec2 q = uv + .10 * vec2( fb( uv, 3, 5, 132 ), fb( uv, 3, 5, 133 ) ); vec4 b = blocks( q, 4, 134, .95, 1.2 ), e = blocks( q + .01 * n, 11, 135, 1., 1.3 );
    float joint = smoothstep( .010 + .060 * open_, .0, b.y ) * smoothstep( .25, .75, open_ ), hair = smoothstep( .055, .0, e.y ) * step( .72, e.w ) * ( 1. - open_ * .5 ), edge = smoothstep( .16, .02, b.y ) * smoothstep( .1, .6, open_ ), rill = pow( max( 1. - abs( 1.7 * fb( uv, 5, 4, 150 ) ), 0. ), 7. ) * smoothstep( -.1, .35, 1.6 * fb( uv, 3, 2, 151 ) ), pit = max( 0., -dents( uv + .020 * vec2( fb( uv, 16, 2, 142 ), fb( uv, 16, 2, 143 ) ), 19, 140, .42 * smoothstep( -.1, .5, 1.5 * fb( uv, 3, 2, 141 ) ), .34, 1.1 ) );
    h = .036 * b.x * smoothstep( .0, .20, b.y ) + .014 * e.x * smoothstep( .0, .20, e.y ) + .034 * n + .011 * fine - .030 * joint - .005 * hair - .009 * edge * open_ - .012 * pit - .015 * rill + .0010 * g;
    c = mix( vec3( .38, .295, .205 ), vec3( .66, .55, .40 ), clamp( .5 + .55 * n + .8 * fine + .30 * ( b.w - .5 ) + .16 * ( e.z - .5 ), 0., 1. ) );
    c = mix( c, vec3( .52, .30, .155 ), clamp( smoothstep( .02, .45, 1.5 * fb( uv, 4, 4, 142 ) ) * .55 + .35 * edge * open_, 0., 1. ) );                                // iron
    float li = smoothstep( .10, .20, fb( uv, 8, 5, 143 ) + .15 * fine ), lb = smoothstep( .06, .22, fb( uv, 6, 6, 145 ) ); c = mix( c, vec3( .185, .165, .14 ), lb * .55 ); c = mix( c, mix( vec3( .58, .34, .085 ), vec3( .62, .60, .50 ), step( .0, gn( uv, 5, 149 ) ) ), li * .5 * step( -.05, gn( uv, 3, 148 ) ) );
    c *= ( 1. - .5 * joint ) * ( 1. - .2 * hair ) * ( 1. - .16 * pit ) * ( 1. - .28 * rill ) * ( .92 + .16 * g ); m = .05;
  } else if ( l == 5 ) {     // dry seaweed at the highest line of the waves: flat brown ribbons in loose heaps
    vec3 a = straws( uv, 15, 151, 1., .95, .055, vec2( .92, -.38 ), .5, .5 ), b = straws( uv, 19, 152, 1., .95, .06, vec2( .85, -.5 ), .6, .5 ), e = straws( uv, 26, 153, 1., .95, .07, vec2( 1., -.2 ), .7, .6 ), o = straws( uv, 31, 155, 1., .95, .08, vec2( .7, -.7 ), .8, .6 ); float n = fb( uv, 4, 5, 154 ); vec3 s = a.x > b.x ? a : b; if ( e.x * .9 > s.x ) s = e; if ( o.x * .8 > s.x ) s = o;
    h = -.013 + .016 * n + .028 * s.x + .0012 * g; c = mix( vec3( .115, .088, .066 ), mix( vec3( .150, .112, .080 ), vec3( .43, .365, .285 ), s.y * s.y ), smoothstep( 0., .5, s.x ) ) * ( .8 + .4 * g ); m = .0;
  } else if ( l == 6 ) {     // cliff: thick beds of limestone with ledges, folded into buttresses and gullies, broken by upright cracks, stained by water, with lichen and small plants
    vec2 q = uv + .010 * vec2( fb( uv, 9, 5, 201 ), fb( uv, 9, 5, 202 ) ); float fine = fb( uv, 23, 6, 204 ), n = fb( uv, 4, 5, 203 ), bw = q.y * 7. + 1.25 * fb( uv, 2, 3, 205 ), bi = floor( bw ), f = bw - bi, id = mod( bi, 7. ), rb = r1( pcg( uint( id + 80. ) ) ), here = clamp( .7 + 1.5 * gn( vec2( uv.x, id * .13 + .05 ), 6, 206 ), .05, 1.4 );
    float cut = .52 + .24 * rb, set = smoothstep( cut, 1., f ), ledge = smoothstep( cut, cut + .14, f ) * min( here, 1. ), under = smoothstep( .13, .0, f ) * here, b2 = q.y * 33. + 1.1 * fb( uv, 3, 4, 207 ), f2 = fract( b2 ), wild = clamp( .55 + 1.5 * fb( uv, 3, 2, 210 ), .08, 1.2 ), side = 1. - .6 * ledge, sx = q.x + .05 * fb( uv, 3, 2, 209 ) + ( rb - .5 ) * .09;
    h = .95 * ( .4 + .8 * rb ) * here * ( f - set ) - .20 * under + .14 * ( f2 - smoothstep( .6, 1., f2 ) ) * clamp( .45 + 1.6 * fb( uv, 5, 2, 208 ), 0., 1. );
    h += .62 * wild * folds( sx * 6., 6, 21 ) + .30 * side * wild * folds( sx * 14. + rb * 3., 14, 22 ) + .11 * side * folds( sx * 38. + rb * 7., 38, 23 );
    vec2 qw = q + .022 * vec2( fb( uv, 5, 3, 219 ), fb( uv, 5, 3, 220 ) ); vec4 b = blocks( qw * vec2( 3., 1. ), 3, 211, 1., 1.4 ), e = blocks( qw * vec2( 2., 1. ), 11, 212, 1., 1.4 ); float crisp = smoothstep( -.05, .35, 1.6 * fb( uv, 5, 2, 213 ) ), j1 = smoothstep( .050, .0, b.y ) * ( .15 + .85 * crisp ), j2 = smoothstep( .065, .0, e.y ) * crisp * step( .4, e.w );
    h += ( .36 * b.x + .17 * e.x ) * side - .18 * j1 - .05 * j2 + .30 * n + .18 * fine + .003 * g;
    c = mix( vec3( .33, .275, .215 ), vec3( .69, .60, .47 ), clamp( .50 + .55 * n + .9 * fine + .22 * ( b.w - .5 ) + .20 * ( e.z - .5 ), 0., 1. ) ); c = mix( c, vec3( .58, .35, .18 ), smoothstep( .45, .85, rb + .7 * n ) * .55 ); c = mix( c, vec3( .42, .375, .36 ), smoothstep( .45, .15, rb + .5 * n ) * .5 );
    float st = gn( uv * vec2( 5., 1. ), 6, 214 ) * .6 + .5 * gn( uv * vec2( 9., 1. ), 9, 215 ); c = mix( c, vec3( .50, .24, .105 ), smoothstep( .16, .55, st ) * ( 1. - ledge ) * .55 ); c = mix( c, vec3( .19, .175, .165 ), smoothstep( .12, .5, -st + .4 * n ) * ( 1. - ledge ) * .55 );        // rust and dark streaks run down
    c = mix( c, vec3( .62, .60, .53 ), smoothstep( .14, .24, fb( uv, 13, 6, 216 ) ) * .4 ); c *= ( 1. - .55 * j1 ) * ( 1. - .35 * j2 ) * ( 1. - .5 * under ) * ( .93 + .14 * g );
    float gr = smoothstep( .10, .30, ( ledge - .35 ) * .55 + 1.1 * fb( uv, 7, 5, 217 ) + .12 * j1 ), tuft = blocks( q, 41, 218, 1., 1. ).w; c = mix( c, mix( vec3( .070, .085, .028 ), vec3( .27, .27, .10 ), clamp( tuft + fine, 0., 1. ) ), gr * .9 ); h += gr * ( .10 + .16 * tuft ); m = 0.;
  } else {                    // humps and hollows of the ground, 13 metres
    float n = fb( uv, 6, 5, 171 ), r = 1. - abs( 1.6 * fb( uv, 4, 3, 173 ) ); h = .17 * n + .05 * r * r; c = vec3( .5 + .5 * fb( uv, 3, 5, 175 ), .5 + .5 * fb( uv, 4, 5, 176 ), .5 + .5 * fb( uv, 5, 5, 177 ) );
  }
}
// the scan: height between its lowest and highest point, soft between the points
float scanHigh( vec2 uv ) {
  int n = textureSize( uScanR, 0 ).x / 4; vec2 p = uv * float( n ) - .5, q = floor( p ), f = p - q; ivec2 i = ivec2( q ) + n, d = ivec2( 1, 0 ), o = ivec2( 0, n * 2 );
  #define AT_( I ) texelFetch( uScanR, ( I ) % n + o, 0 ).g
  return mix( uScanH.x, uScanH.y, mix( mix( AT_( i ), AT_( i + d ), f.x ), mix( AT_( i + d.yx ), AT_( i + 1 ), f.x ), f.y ) );
}
vec2 scanSlope( vec2 uv ) { int n = textureSize( uScanR, 0 ).x / 2; ivec2 i = ivec2( fract( uv ) * float( n ) ); return ( vec2( texelFetch( uScanR, i, 0 ).g, texelFetch( uScanR, i + ivec2( n, 0 ), 0 ).g ) - .5 ) / .4; }
// what is added to a scan: faint ripples of the wind on the sand; to the cliff the large shape, beds with ledges, buttresses and gullies (the scan is a flat wall)
float added( int l, vec2 uv, out float ledge ) {
  ledge = 0.; if ( l == 0 ) { float w = 1.5 * fb( uv, 3, 3, 11 ), a = ripple( uv, vec2( 8., 15. ), w ), b = ripple( uv, vec2( 7., 16. ), w * 1.2 + 2.4 * fb( uv, 4, 2, 23 ) + .3 ); return .0034 * smoothstep( -.10, .45, 1.7 * fb( uv, 2, 3, 31 ) ) * mix( a, b, smoothstep( -.12, .12, fb( uv, 4, 2, 5 ) * 1.6 ) ); }
  if ( l != ${CLIFFS} ) return 0.;
  vec2 q = uv + .010 * vec2( fb( uv, 9, 5, 201 ), fb( uv, 9, 5, 202 ) ); float bw = q.y * 7. + 1.25 * fb( uv, 2, 3, 205 ), bi = floor( bw ), f = bw - bi, id = mod( bi, 7. ), rb = r1( pcg( uint( id + 80. ) ) ), here = clamp( .7 + 1.5 * gn( vec2( uv.x, id * .13 + .05 ), 6, 206 ), .05, 1.4 ), cut = .52 + .24 * rb, set = smoothstep( cut, 1., f ); ledge = smoothstep( cut, cut + .14, f ) * min( here, 1. );
  float wild = clamp( .55 + 1.5 * fb( uv, 3, 2, 210 ), .08, 1.2 ) * smoothstep( .0, .09, f ) * smoothstep( 1., .91, f ), sx = q.x + .05 * fb( uv, 3, 2, 209 ) + ( rb - .5 ) * .09;      // each bed has its own gullies: they end at the joint, a jump there would look like a zip
  return .80 * ( .4 + .8 * rb ) * here * ( f - set ) - .12 * max( smoothstep( .13, .0, f ), smoothstep( .89, 1., f ) ) + .55 * wild * folds( sx * 6., 6, 21 ) + .24 * ( 1. - .6 * ledge ) * wild * folds( sx * 14. + rb * 3., 14, 22 ) + .22 * fb( uv, 4, 5, 203 );
}
void main() {
  float h, m = 1., ledge = 0.; vec3 c; bool scan = uScan == 1, wall = uLayer == ${CLIFFS}, humps = uLayer == ${HUMPS};
  // step 0: height | slopes of the scan | the part of the height whose slope still has to be worked out
  if ( uStep == 0 ) { if ( scan ) { float more = added( uLayer, vUv, ledge ); gl_FragColor = vec4( scanHigh( vUv ) + more, scanSlope( vUv ), more ); } else { layer( uLayer, vUv, h, c, m ); gl_FragColor = vec4( h, 0., 0., h ); } return; }
  vec4 mid = texture2D( uHeight, vUv ); h = mid.r; float dm = uTile * uPx; vec2 sl = mid.yz + vec2( texture2D( uHeight, vUv + vec2( uPx, 0. ) ).a - texture2D( uHeight, vUv - vec2( uPx, 0. ) ).a, texture2D( uHeight, vUv + vec2( 0., uPx ) ).a - texture2D( uHeight, vUv - vec2( 0., uPx ) ).a ) / ( 2. * dm );
  float hollow = 0., near_ = wall ? 5. : 3.;          // how deep this point lies between its neighbours
  for ( int k = 0; k < 8; k ++ ) { float a = float( k ) * .7854; vec2 o = vec2( cos( a ), sin( a ) ); hollow += max( 0., ( texture2D( uHeight, vUv + o * uPx * near_ ).r - h ) / ( near_ * dm ) ) + max( 0., ( texture2D( uHeight, vUv + o * uPx * near_ * 3. ).r - h ) / ( near_ * 3. * dm ) ); }
  float open_ = 1. / ( 1. + hollow * ( wall ? .11 : .16 ) );
  if ( uStep == 2 ) {
    if ( scan ) { c = texture2D( uScanC, vUv ).rgb; c *= c; if ( wall ) { added( uLayer, vUv, ledge ); c *= .82 + .30 * ledge; } } else layer( uLayer, vUv, h, c, m );
    gl_FragColor = vec4( humps ? c : sqrt( clamp( c * mix( 1., open_, scan ? .5 : .75 ), 0., 1. ) ), m ); return;
  }
  float side_ = max( length( uLight.xz ), .04 ), up = uLight.y / side_, sh = 1.; vec2 dir = uLight.xz / side_;   // walk towards the light: does anything stand in the way?
  for ( int k = 1; k <= 30; k ++ ) { float d = dm * 1.5 * pow( 1.14, float( k ) ); sh = min( sh, 1. - smoothstep( 0., .035 + .10 * d, ( texture2D( uHeight, vUv + dir * d / uTile ).r - h - d * up ) / d * .55 ) ); }
  float lit = max( 0., dot( normalize( vec3( -sl.x, 1., -sl.y ) ), uLight ) ) * sh / max( uLight.y, .06 );
  gl_FragColor = vec4( .5 + sl * ( wall ? .25 : .4 ), ( h - uRange.x ) / ( uRange.y - uRange.x ), wall ? open_ : lit * .4 );      // light: 1 (stored as .4) is what flat ground gets
}`;
function paintGround(renderer) {
  const N = RICH && !LITE ? 1024 : 512, set = () => { const t = new THREE.WebGLArrayRenderTarget(N, N, LAYERS, { depthBuffer: false }); Object.assign(t.texture, { minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: true, anisotropy: LITE ? 4 : 8, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping }); return t; };      // the target makes its own texture and forgets filters given as options
  const relief = set(), paint = set(), raw = new THREE.WebGLRenderTarget(N, N, { type: THREE.HalfFloatType, format: THREE.RGBAFormat, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, depthBuffer: false });
  const mat = new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms: { uLayer: { value: 0 }, uStep: { value: 0 }, uScan: { value: 0 }, uScanC: { value: null }, uScanR: { value: null }, uScanH: { value: new THREE.Vector2() }, uRange: { value: new THREE.Vector2() }, uHeight: { value: raw.texture }, uLight: { value: new THREE.Vector3() }, uTile: { value: TILE }, uPx: { value: 1 / N } }, vertexShader: SCREEN_V, fragmentShader: PAINT_F }), U = mat.uniforms;
  // one layer: first the heights, then relief with light and shadow, then the colours
  const layer = (l, light) => { const scan = SCANS.get(l); U.uScan.value = scan ? 1 : 0; U.uScanC.value = scan ? scan.colour : null; U.uScanR.value = scan ? scan.relief : null; if (scan) U.uScanH.value.set(scan.low, scan.high); U.uRange.value.set(...RANGE(l)); U.uLayer.value = l === STONY && !scan ? 4 : l; U.uTile.value = SIZE(l); U.uLight.value.fromArray(light); const pass = (step, target, at_) => { U.uStep.value = step; U.uHeight.value = step ? raw.texture : null; stamp(renderer, mat, target, at_); }; pass(0, raw, 0); if (l === CLIFFS && !scan) for (const [step, target] of [[1, relief], [2, paint]]) { pass(step, fresh, 0); stamp(renderer, soften, target, l); } else { pass(1, relief, l); pass(2, paint, l); } };
  // one point of the cliff picture is several centimetres of rock: thin cracks looked like strings of beads from near by. Softened once with its neighbours (1 4 1), they are lines again
  const soften = new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms: { uFrom: { value: null } }, vertexShader: SCREEN_V, fragmentShader: `
    uniform sampler2D uFrom; varying vec2 vUv;
    void main() { ivec2 n = textureSize( uFrom, 0 ), c = ivec2( vUv * vec2( n ) ); vec4 sum = vec4( 0. ); for ( int y = -1; y <= 1; y ++ ) for ( int x = -1; x <= 1; x ++ ) sum += texelFetch( uFrom, ( c + ivec2( x, y ) + n ) % n, 0 ) * ( x == 0 ? 4. : 1. ) * ( y == 0 ? 4. : 1. ); gl_FragColor = sum / 36.; }` });
  // The light moves during the day. A layer that is already painted gets its new light in two steps: worked out from its own relief (`fresh`, one small pass), then melted in over some frames (only the alpha channel), so nobody sees it happen
  const fresh = new THREE.WebGLRenderTarget(N, N, { depthBuffer: false, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
  soften.uniforms.uFrom.value = fresh.texture;
  const march = screenPass(new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms: { uRelief: { value: relief.texture }, uWhat: { value: new THREE.Vector4() }, uLight: U.uLight, uPx: U.uPx }, vertexShader: SCREEN_V, fragmentShader: `
    precision highp sampler2DArray; uniform sampler2DArray uRelief; uniform vec4 uWhat; uniform vec3 uLight; uniform float uPx; varying vec2 vUv;      // uWhat: layer, size in metres, lowest and highest point
    float high( vec2 uv ) { return mix( uWhat.z, uWhat.w, textureLod( uRelief, vec3( uv, uWhat.x ), 0. ).z ); }
    void main() {
      vec4 r = textureLod( uRelief, vec3( vUv, uWhat.x ), 0. ); vec2 sl = ( r.xy - .5 ) / .4; float h = mix( uWhat.z, uWhat.w, r.z ), dm = uWhat.y * uPx, side_ = max( length( uLight.xz ), .04 ), up = uLight.y / side_, sh = 1.; vec2 dir = uLight.xz / side_;
      for ( int k = 1; k <= 30; k ++ ) { float d = dm * 1.5 * pow( 1.14, float( k ) ); sh = min( sh, 1. - smoothstep( 0., .035 + .10 * d, ( high( vUv + dir * d / uWhat.y ) - h - d * up ) / d * .55 ) ); }
      gl_FragColor = vec4( max( 0., dot( normalize( vec3( -sl.x, 1., -sl.y ) ), uLight ) ) * sh / max( uLight.y, .06 ) * .4 );
    }` }));
  const relight = (l, light) => { U.uLight.value.fromArray(light); march.material.uniforms.uWhat.value.set(l, SIZE(l), ...RANGE(l)); march.draw(renderer, fresh); }, melt = meltPass(fresh.texture);
  return { relief: relief.texture, paint: paint.texture, all(light) { for (let l = 0; l < LAYERS; l++) { layer(l, light); dropScan(l); } raw.dispose(); mat.dispose(); soften.dispose(); }, relight, melt(l, k) { melt(renderer, relief, l, k); } };
}
// lays the alpha (or red) of a fresh picture over the old one, k = 0 .. 1. All other channels stay as they are
function meltPass(fresh, all) {
  const m = new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, transparent: true, blending: THREE.CustomBlending, blendSrc: all ? THREE.ConstantAlphaFactor : THREE.ZeroFactor, blendDst: all ? THREE.OneMinusConstantAlphaFactor : THREE.OneFactor, blendSrcAlpha: THREE.ConstantAlphaFactor, blendDstAlpha: THREE.OneMinusConstantAlphaFactor, uniforms: { uFresh: { value: fresh } }, vertexShader: SCREEN_V, fragmentShader: 'uniform sampler2D uFresh; varying vec2 vUv; void main() { gl_FragColor = texture2D( uFresh, vUv ); }' });
  return (renderer, target, layer, k) => { m.blendAlpha = k; stamp(renderer, m, target, layer); };
}
// fills one layer of a picture with a material
const sheet = new THREE.Mesh(new THREE.BufferGeometry()), eye0 = new THREE.Camera(); sheet.frustumCulled = false; sheet.geometry.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3)); sheet.geometry.setAttribute('uv', new THREE.Float32BufferAttribute([0, 0, 2, 0, 0, 2], 2));
function stamp(renderer, material, target, layer = 0) {
  const old = renderer.getRenderTarget(), au = renderer.shadowMap.autoUpdate, nu = renderer.shadowMap.needsUpdate, ac = renderer.autoClear; renderer.shadowMap.autoUpdate = renderer.shadowMap.needsUpdate = renderer.autoClear = false;
  sheet.material = material; renderer.setRenderTarget(target, layer); renderer.render(sheet, eye0); renderer.setRenderTarget(old); renderer.shadowMap.autoUpdate = au; renderer.shadowMap.needsUpdate = nu; renderer.autoClear = ac;
}

// for the other stone of the island (terraces of the quarry, field walls): a material with its own paint that takes the light of the ground. make(paint, attributes, copies, uniforms, values), see landMaterial
export const STONEWORK = { make: null };

/* ================= the island from above as two pictures ================= */
const AW = AREA.x1 - AREA.x0, AD = AREA.z1 - AREA.z0, num = v => (+v).toFixed(4), PICK = [LITE ? 512 : 1024, LITE ? 336 : 672];
export const places = { value: null };      // see bakePlaces
const AT = `( %p - vec2( ${num(AREA.x0)}, ${num(AREA.z0)} ) ) / vec2( ${num(AW)}, ${num(AD)} )`, at = p => AT.replace('%p', p);
function picture(renderer, w, h, type, draw) { const rt = new THREE.WebGLRenderTarget(w, h, { type, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false }); draw(rt); return rt; }
// LAND, see GLSL_LAND in core.js: height, growth, sand, hollows
function bakeHeights(renderer, geo) {
  const m = new THREE.Mesh(geo, new THREE.ShaderMaterial({ side: THREE.DoubleSide, depthTest: false, vertexShader: `attribute vec3 mask; varying vec4 vM; void main() { vM = vec4( position.y, mask ); vec2 p = ${at('position.xz')}; gl_Position = vec4( p * 2. - 1., 0., 1. ); }`, fragmentShader: 'varying vec4 vM; void main() { gl_FragColor = vM; }' }));
  m.frustumCulled = false; const s = new THREE.Scene(); s.add(m); const old = renderer.getRenderTarget();
  LAND.value = picture(renderer, ...PICK, THREE.HalfFloatType, rt => { renderer.setRenderTarget(rt); renderer.render(s, new THREE.Camera()); renderer.setRenderTarget(old); }).texture;
}
// places: distance to the path (0 .. .8 = 0 .. 8 m, 1 = ploughed field), bare rock, open sky above, distance to the side tracks and footways (1 = 4 m)
// sunMap: how much of the sun (or moon) gets past the hills (r), and past far trees and houses (g). Its own small picture, because it changes during the day: worked out in strips, one per frame, then melted in
const LINES = list => list.flatMap(P => P.slice(1).map((p, i) => new THREE.Vector4(...P[i], ...p))), TROD = [...LINES(TRACKS), ...LINES(WAYS)], RUTS = LINES(TRACKS).length, STRIPS = LITE ? 8 : 6;
const uTrod = { value: TROD };
export const sunMap = { value: null };
function bakePlaces(renderer) {
  const target = () => new THREE.WebGLRenderTarget(...PICK, { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false }), rt = target(), sun = target(), fresh = target(); places.value = rt.texture; sunMap.value = sun.texture; fresh.scissorTest = true;
  const make = (uniforms, main) => screenPass(new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms: { uLand: LAND, ...uniforms }, vertexShader: SCREEN_V, fragmentShader: `
    uniform sampler2D uLand, uNoise, uCrowns; uniform vec3 uLight; uniform vec2 uPath[ ${PATH.length} ]; uniform vec4 uTrod[ ${TROD.length} ], uAcre[ ${FIELDS.length} ]; varying vec2 vUv;
    float high( vec2 p ) { return texture2D( uLand, ${at('p')} ).x; }
    float along( vec2 q, vec2 v ) { return length( q - v * clamp( dot( q, v ) / dot( v, v ), 0., 1. ) ); }
    void main() { vec2 p = vec2( ${num(AREA.x0)}, ${num(AREA.z0)} ) + vUv * vec2( ${num(AW)}, ${num(AD)} ); vec4 land = texture2D( uLand, vUv ); float h = land.x; ${main} }` }));
  const still = make({ uNoise: { value: noiseTex }, uPath: { value: PATH.map(p => new THREE.Vector2(p[0], p[1])) }, uTrod, uAcre: { value: FIELDS.map(f => new THREE.Vector4(...f)) } }, `
      float way = 1e3, trod = 1e3, open_ = 0.; for ( int i = 1; i < ${PATH.length}; i ++ ) way = min( way, along( p - uPath[ i - 1 ], uPath[ i ] - uPath[ i - 1 ] ) ); for ( int i = 0; i < ${TROD.length}; i ++ ) trod = min( trod, along( p - uTrod[ i ].xy, uTrod[ i ].zw - uTrod[ i ].xy ) );
      vec2 e = vec2( 1.3, 0. ), g = vec2( high( p + e ) - high( p - e ), high( p + e.yx ) - high( p - e.yx ) ) / 2.6; float steep = length( g );
      float n = texture2D( uNoise, p * .013 ).r, n2 = texture2D( uNoise, p * .037 + .3 ).r, crag = smoothstep( .58, .74, n * .6 + n2 * .4 + min( steep, .6 ) * .22 ) * ( 1. - land.z ) * smoothstep( 1.5, 4., min( way, trod + .6 ) ) * smoothstep( .6, 2., h );
      for ( int k = 0; k < 10; k ++ ) { float a = float( k ) * .62832 + .2; vec2 d = vec2( cos( a ), sin( a ) ); float s = max( max( ( high( p + d * 2. ) - h ) * .5, ( high( p + d * 5. ) - h ) * .2 ), max( ( high( p + d * 11. ) - h ) / 11., ( high( p + d * 26. ) - h ) / 26. ) ); s = max( s, 0. ); open_ += 1. / ( 1. + s * s * 1.6 ); }
      float acre = -9.; for ( int i = 0; i < ${FIELDS.length}; i ++ ) { vec2 d = abs( p - uAcre[ i ].xy ) - uAcre[ i ].zw; acre = max( acre, -max( d.x, d.y ) ); } acre = smoothstep( .3, 1.1, acre + ( n2 - .5 ) * 1.4 );
      gl_FragColor = vec4( mix( min( way * .1, .8 ), 1., acre ), max( smoothstep( .5, 1.15, steep + ( n2 - .5 ) * .5 ), crag ), open_ * .1, trod * .25 );`);
  const past = make({ uLight: { value: new THREE.Vector3(0, 1, 0) }, uCrowns: CROWNS }, `
      float side_ = max( length( uLight.xz ), .04 ), up = uLight.y / side_, d = 2., sun = 1.; vec2 dir = uLight.xz / side_;
      for ( int k = 0; k < 46; k ++ ) { sun = min( sun, smoothstep( -.03, .05, ( h + .15 + d * up - high( p + dir * d ) ) / d ) ); d *= 1.1; }
      // crowns and roofs (farshade.js): is the way to the light between their underside and their top?
      float leaf = 0., far = 14. / max( up, .1 ); for ( int k = 0; k < 46; k ++ ) { d = far * ( float( k ) + .5 ) / 46.; float y = h + .1 + d * up; vec2 q = p + dir * d; vec4 c = texture2D( uCrowns, ${at('q')} ); leaf = max( leaf, step( .01, c.x ) * smoothstep( -.3, .5, c.x - y ) * smoothstep( -.3, .5, y + c.y ) ); }
      gl_FragColor = vec4( sun, 1. - .9 * leaf, 0., 1. );`), melt = meltPass(fresh.texture, true);
  still.draw(renderer, rt); still.material.dispose();
  const strip = (light, k, n) => { const y = Math.floor(PICK[1] * k / n); past.material.uniforms.uLight.value.copy(light); fresh.scissor.set(0, y, PICK[0], Math.ceil(PICK[1] * (k + 1) / n) - y); past.draw(renderer, fresh); };
  return { strip, melt(k) { melt(renderer, sun, 0, k); }, all(light) { strip(light, 0, 1); melt(renderer, sun, 0, 1); } };
}

/* ================= ground ================= */
// Six materials (the layers above). For every pixel the two strongest are read and laid over each other by height, so stones and ripples stand out of the sand.
const GROUND_PARS = `
uniform sampler2DArray uRelief, uPaint; uniform sampler2D uPlaces, uSunMap; uniform float uSkyLight; varying vec3 vWN;
${GLSL_LAND}
${GLSL_WOODS}
vec3 gN = vec3( 0., 1., 0. ); float gSun = 0., gSeen = 0.;      // normal in the world | light of the sun on this point with all small shadows | 1 sun .. 0 shadow
vec2 cellRnd( vec2 p ) { vec3 q = fract( vec3( p.xyx ) * vec3( .1031, .1030, .0973 ) ); q += dot( q, q.yzx + 33.33 ); return fract( ( q.xx + q.yz ) * q.zy ); }
// one layer at the place q (metres), rx and ry: how far q moves from one point of the picture to the next
const float SIZES[ ${LAYERS} ] = float[ ${LAYERS} ]( ${SIZES.map(v => v.toFixed(2)).join(', ')} );
#if LAND_Q > 1
  #define NEARBY 52.
#else
  #define NEARBY 34.
#endif
float gPatch;      // a slow wave over the land, the same for both layers
void takeLayer( float l, vec2 q, vec2 rx, vec2 ry, out vec4 r, out vec4 p ) {
  float k = 1. / SIZES[ int( l + .5 ) ]; q *= k; rx *= k; ry *= k;
  #if LAND_Q > 1
    // high quality: every few metres the picture starts at another place, so the eye finds no pattern. Both are read only where one passes into the other
    float n = gPatch + l * .37, i = floor( n ), f = smoothstep( .41, .59, n - i ); vec2 a = sin( vec2( 3., 7. ) * i ) * .5, b = sin( vec2( 3., 7. ) * ( i + 1. ) ) * .5;
    if ( f <= 0. || f >= 1. ) { vec2 o = f <= 0. ? a : b; r = textureGrad( uRelief, vec3( q + o, l ), rx, ry ); p = textureGrad( uPaint, vec3( q + o, l ), rx, ry ); }
    else { vec4 r2 = textureGrad( uRelief, vec3( q + b, l ), rx, ry ); r = textureGrad( uRelief, vec3( q + a, l ), rx, ry ); f = smoothstep( .3, .7, f + ( r2.z - r.z ) * .8 ); r = mix( r, r2, f ); p = mix( textureGrad( uPaint, vec3( q + a, l ), rx, ry ), textureGrad( uPaint, vec3( q + b, l ), rx, ry ), f ); }
  #else
    r = textureGrad( uRelief, vec3( q, l ), rx, ry ); p = textureGrad( uPaint, vec3( q, l ), rx, ry );
  #endif
}
// the way the drawn triangle looks
vec3 faceOf( vec3 dx, vec3 dy ) { vec3 f = cross( dx, dy ); return f * ( dot( f, cameraPosition - vWpos ) < 0. ? -1. : 1. ) / max( length( f ), 1e-9 ); }
// rock from near by: the scan of the cliff once more, at its true size, so its cracks and edges are sharp. It is laid on from the side the rock really looks to (n), so nothing is ever stretched; where two sides are equal both are read and the higher one wins
// gives back the slopes in the world and the height, tint: the colour, 1 = its mean
void rockSide( int a, vec3 p, vec3 dx, vec3 dy, out vec4 r, out vec3 c ) {
  const float k = ${num(1 / ROCK)}; vec2 q = ( a == 0 ? p.zy : a == 1 ? p.xz + 1.3 : p.xy + .7 ) * k, qx = ( a == 0 ? dx.zy : a == 1 ? dx.xz : dx.xy ) * k, qy = ( a == 0 ? dy.zy : a == 1 ? dy.xz : dy.xy ) * k;
  vec4 t = textureGrad( uRelief, vec3( q, ${CLIFFS}. ), qx, qy ); vec2 s = ( t.xy - .5 ) * 2.3; r = vec4( a == 0 ? vec3( 0., s.y, s.x ) : a == 1 ? vec3( s.x, 0., s.y ) : vec3( s, 0. ), t.z ); c = textureGrad( uPaint, vec3( q, ${CLIFFS}. ), qx, qy ).rgb;
}
vec4 rockNear( vec3 p, vec3 n, vec3 dx, vec3 dy, out vec3 tint ) {
  vec3 a = abs( n ); int i = a.x > a.y && a.x > a.z ? 0 : a.y > a.z ? 1 : 2, l = a.x <= a.y && a.x <= a.z ? 0 : a.y <= a.z ? 1 : 2; if ( i == l ) l = ( i + 1 ) % 3; int j = 3 - i - l;
  vec4 r; rockSide( i, p, dx, dy, r, tint ); float f = ( i == 0 ? a.x : i == 1 ? a.y : a.z ) - ( j == 0 ? a.x : j == 1 ? a.y : a.z );
  if ( f < .16 ) { vec4 r2; vec3 c2; rockSide( j, p, dx, dy, r2, c2 ); float k = clamp( .5 + f * 3.2 + ( r.w - r2.w ) * 1.6 * ( 1. - f / .16 ), 0., 1. ); r = mix( r2, r, k ); tint = mix( c2, tint, k ); }
  tint = ( tint * tint + .22 ) / vec3( .675, .621, .544 ); r.xyz *= .82; return r;      // .22: the black cracks of the scan are softened, otherwise they lie over the rock like scratches
}
// rings of rain drops: slope of the water
vec2 rainRings( vec2 xz ) {
  vec2 s = vec2( 0. );
  for ( int k = 0; k < 2; k ++ ) { float sz = k == 0 ? 3.1 : 2.3; vec2 p = xz * sz + float( k ) * 17.3, c = floor( p ); vec2 r = cellRnd( mod( c, 211. ) ); float t = E_TIME * ( .8 + .35 * r.x ) + r.y * 7., n = mod( floor( t ), 89. ), age = fract( t ); vec2 o = fract( p ) - .5 - ( cellRnd( mod( c, 211. ) + n * 3.7 ) - .5 ) * .45;
    float d = length( o ), w = ( d - age * .34 ) * 34.; s += o / ( d + .02 ) * sin( w ) * exp( -w * w * .09 ) * ( 1. - age ) * smoothstep( .5, .4, d ); }
  return s * E_RAIN;
}
// dry seaweed lies in torn strips along the line of the waves, not in round spots: 0 where the sand shows between them
float weed_( vec2 xz, float line, vec3 px, vec3 py ) { return abs( line ) > 1. ? 0. : smoothstep( .47, .60, textureGrad( uNoise, xz * .31, px.xz * .31, py.xz * .31 ).r * .55 + textureGrad( uNoise, xz * .83 + .3, px.xz * .83, py.xz * .83 ).b * .45 + .10 * ( 1. - abs( line ) ) - .03 ); }
// how wet the sand is from the last waves: x thin film that mirrors the sky, y dark damp sand. Same waves as shoreReach, solved for the time since the water ran back
vec2 shoreWet( vec2 xz, float y, float rough_ ) {
  float top = ( .06 + .2 * E_WAVES ) * mix( 3.4, 1.9, E_WAVES ), q = clamp( y / top, 0., 1. ), k = sqrt( q ) * ( .79 + .21 * pow( q + 1e-4, .78 ) ), a = asin( clamp( 2. * k - 1., -1., 1. ) );
  float turn = mod( mod( E_TIME * .62, 6.2831853 ) + texture2D( uNoise, xz * .013 ).r * 11. - 3.1415927 + a, 6.2831853 ), film = turn > 3.1415927 + 2. * a ? 1. : exp( -turn * .21 );
  return vec2( film * smoothstep( top * 1.12, top * .84, y + rough_ * .6 ), smoothstep( top * 1.08 + .15, top * 1.02 + .03, y + rough_ ) );
}
`;
const GROUND_PAINT = `
  vec2 xz = vWpos.xz, lu = ${at('xz')}; float far_ = distance( cameraPosition, vWpos ), y = vWpos.y;
  vec4 land = texture2D( uLand, lu ), place = texture2D( uPlaces, lu ), hr = texture( uRelief, vec3( xz / ${num(HUMP)}, ${HUMPS}. ) ); vec3 hp = texture( uPaint, vec3( xz / ${num(HUMP)}, ${HUMPS}. ) ).rgb * 2. - 1.;
  vec3 N0 = normalize( vWN ), px = dFdx( vWpos ), py = dFdy( vWpos ), F = faceOf( px, py ); vec2 uv = xz + hp.xy * .4;
  vec3 Ns = normalize( N0 * .25 + F );      // the cells of the ground are large: beside an edge the soft normal N0 is far from the way the ground really lies. Whatever is laid on from above or from the side asks this one
  // who lies here? noise breaks up every border
  float way = place.x * 10. - 1.15 + hp.y * 1.3 + hp.z * .7, bare = place.y + hp.x * .42 + hp.z * .22, steep = mix( N0.y, F.y, .5 ), slope_ = smoothstep( .87, .74, steep ) * smoothstep( .44, .60, steep );
  // slopes, also those cut for the level places and the tracks: beds of rock come out of the earth one above the other, with soil and stones between them
  if ( slope_ > .01 ) { float b = textureGrad( uNoise, vec2( vWpos.y * .115 + hp.x * .045 + hp.y * .02, xz.x * .009 + xz.y * .012 ), vec2( 0. ), vec2( 0. ) ).r; bare += slope_ * ( 1.05 * smoothstep( .44, .60, b + hp.z * .10 ) - .48 ); }
  float rk = max( smoothstep( .28, .78, bare ), smoothstep( .64, .44, steep + hp.z * .13 + hp.y * .07 ) ), r6 = rk * smoothstep( .72, .54, steep + hp.x * .10 + hp.z * .08 ), r4 = rk - r6, sand = smoothstep( .32, .62, land.z + hp.x * .45 ), walk = smoothstep( .45, -.45, way ), r3 = walk * mix( 1., smoothstep( .02, .34, hp.x + hp.z * .5 ), sand ) * ( 1. - rk ), rest = 1. - rk - r3, r2 = rest * ( 1. - sand ), rs = rest * sand;
  // between soil and bare rock: stones, gravel, the first humps of rock. The same scan makes the stony places of the dry meadows
  float r7 = smoothstep( .08, .34, bare + hp.y * .22 ) * ( 1. - .85 * smoothstep( .56, .90, bare - hp.z * .25 ) ) * ( 1. - sand ); { float a = r2 * r7, b = r4 * r7; r2 -= a; r4 -= b; r7 = a + b; }
  float calm_ = smoothstep( .12, .5, y ), rip = smoothstep( -.12, .10, hp.z + hp.y * .5 + .1 ) * calm_ * ( 1. - walk ), line = ( y - .43 - hp.y * .13 - hp.z * .05 ) / .045, shingle = rs * .60 * smoothstep( .0, .55, hp.x + hp.z * .7 + hp.y * .3 ) * smoothstep( .10, .24, y ) * smoothstep( .85, .45, y ), r0 = ( rs - shingle ) * rip, r1 = rs - shingle - r0, r5 = max( r0, r1 ) * weed_( xz, line, px, py ) * .98 * smoothstep( 1., .0, abs( line ) ) * smoothstep( -.30, .10, hp.x + hp.z * .5 ) * smoothstep( .9999, .9992, N0.y ); r3 += shingle;      // shingle: pebbles where the waves run out. Seaweed: single threads that lie on the sand
  // side tracks: pale trodden earth, two ruts from the carts, stones and grass where nobody treads. Footways over the beach have no ruts
  float trod = 0., rutd = 0.; vec2 rut_ = vec2( 0. );
  if ( place.a < .72 ) {
    float dm = 9., cart = 0.; vec2 o = vec2( 0., 3. ); for ( int i = 0; i < ${TROD.length}; i ++ ) { vec4 a = uTrod[ i ]; vec2 v = a.zw - a.xy, q = xz - a.xy; q -= v * clamp( dot( q, v ) / dot( v, v ), 0., 1. ); float d = dot( q, q ); if ( d < dm ) { dm = d; o = q; cart = i < ${RUTS} ? 1. : 0.; } }
    vec4 nt = texture2D( uNoise, xz * .23 ); float d = sqrt( dm ), e = d + hp.y * .42 + hp.z * .26 + ( .5 - hr.z ) * .34 + ( nt.g - .5 ) * 1.1 + ( nt.b - .5 ) * .40, w = d - .56 - hp.x * .07, r = exp( -w * w * 46. ) * cart * smoothstep( .1, .4, .6 + hp.z * .6 );
    trod = mix( smoothstep( 1.05, .20, e ) * .8, smoothstep( 1.50, .72, e ), cart ) * ( 1. - rk * .8 ); trod *= 1. - .62 * cart * smoothstep( .50, .16, d ) * smoothstep( .38, .58, nt.r + .25 * hp.z );      /* between the ruts grass and earth come back in places */ rutd = r * trod; rut_ = o / max( d, .05 ) * ( 2.9 * w * rutd );
    float gravel = trod * cart * smoothstep( .15, .5, hp.x + hp.z * .4 + .9 * smoothstep( .75, 1.2, d ) - .4 * r ); r0 *= 1. - trod; r2 *= 1. - trod; r3 *= 1. - trod; r5 *= 1. - trod; r7 *= 1. - trod; r1 = max( r1 * ( 1. - trod ), trod * ( 1. - gravel * .9 ) ); r3 += gravel * .9;
  }
  float acre = smoothstep( .86, .98, place.x ), plough = sin( ( xz.y + hp.x * .3 ) * 8.6 ); if ( acre > 0. ) rut_.y += cos( ( xz.y + hp.x * .3 ) * 8.6 ) * .30 * acre * smoothstep( 60., 22., far_ );      // furrows
  float wa = r0, wb = 0., wc = 0., la = 0., lb = 1.;
  #define TAKE( W, I ) if ( W > wa ) { wc = wb; wb = wa; lb = la; wa = W; la = I; } else if ( W > wb ) { wc = wb; wb = W; lb = I; } else wc = max( wc, W );
  TAKE( r1, 1. ) TAKE( r2, 2. ) TAKE( r3, 3. ) TAKE( r4, 4. ) TAKE( r5, 5. ) TAKE( r6, 6. ) TAKE( r7, 7. )
  wa -= wc; wb -= wc;                                                      // the third one never shows, so nothing jumps where the order changes
  // cliffs are painted from the side, everything else from above
  float calmer = ( .8 + .7 * smoothstep( 15., 90., far_ ) );      // near: a little crisper than usual, far away the fine patterns melt sooner, so they do not glitter
  bool east = abs( Ns.x ) + hp.x * .2 > abs( Ns.z ); vec2 us = ( east ? vWpos.zy : vWpos.xy ) / ${num(CRAG)}, sx = ( east ? px.zy : px.xy ) / ${num(CRAG)}, sy = ( east ? py.zy : py.xy ) / ${num(CRAG)}, ux = px.xz * calmer, uy = py.xz * calmer;
  
  #if LAND_Q > 1
    gPatch = texture2D( uNoise, xz * .017 + .13 ).r * 9.;
  #endif
  bool as = la == 6.; vec4 rl, pt; if ( as ) { rl = textureGrad( uRelief, vec3( us, 6. ), sx, sy ); pt = textureGrad( uPaint, vec3( us, 6. ), sx, sy ); } else takeLayer( la, uv, ux, uy, rl, pt ); float crag = as ? 1. : 0.;
  #if LAND_Q > 0
    float share = wb / max( wa + wb, 1e-3 ); if ( share > .1 ) {      // below that the second layer never comes through, so it is not read
    bool bs = lb == 6.; vec4 rb, pb; if ( bs ) { rb = textureGrad( uRelief, vec3( us, 6. ), sx, sy ); pb = textureGrad( uPaint, vec3( us, 6. ), sx, sy ); } else takeLayer( lb, uv, ux, uy, rb, pb ); float mild = mix( .15, .6, max( smoothstep( 15., 70., far_ ), .9 * sand * smoothstep( 2., 11., far_ ) ) ), over = smoothstep( -mild, mild, ( rb.z - rl.z ) * 1.5 + ( share - .5 ) * 3. ); rl = mix( rl, rb, over ); pt = mix( pt, pb, over ); crag = mix( crag, bs ? 1. : 0., over ); }
  #endif
  vec3 col = pt.rgb * pt.rgb; vec2 sl = ( rl.xy - .5 ) * mix( 2.5, 4., crag ), hs = ( hr.xy - .5 ) * 2.5; float soft_ = mix( .25, 1., max( calm_, 1. - rs ) ), hump = ( .30 + .7 * max( r2, max( rk, smoothstep( 20., 75., far_ ) * .7 ) ) ) * soft_ * ( 1. - crag ); sl *= soft_; bool wall_ = crag + hp.z * .3 > .5; float dry_ = sand * ( 1. - crag ); sl *= 1. - .10 * dry_; hump += .30 * dry_ * calm_ * ( 1. - hump );
  vec3 fine_ = vec3( 0. ); if ( wall_ && far_ < NEARBY ) { float k = smoothstep( NEARBY, 7., far_ ); vec3 tint; vec4 r = rockNear( vWpos, normalize( Ns + hp.xzy * .14 ), px, py, tint ); fine_ = r.xyz * k; col *= mix( vec3( 1. ), tint, k ); rl.a = mix( rl.a, clamp( rl.a + ( r.w - .5 ) * .7, 0., 1. ), k ); }      // from near by: the stone itself, as on the second skin of the cliffs
  #if LAND_Q > 0
    // bare rock stands a hand higher than the soil around it
    { float e = .16 * smoothstep( .18, .62, bare ); vec3 a1 = cross( py, N0 ), a2 = cross( N0, px ); float det = dot( px, a1 ); vec3 bent = normalize( abs( det ) * N0 - sign( det ) * ( dFdx( e ) * a1 + dFdy( e ) * a2 ) ); N0 = normalize( mix( N0, bent, .85 * smoothstep( 40., 15., far_ ) ) ); }
  #endif
  gN = wall_ ? normalize( N0 - ( east ? vec3( 0., sl.y, sl.x ) : vec3( sl, 0. ) ) * 1.15 - fine_ ) : normalize( N0 - vec3( sl.x + hs.x * hump + rut_.x, 0., sl.y + hs.y * hump + rut_.y ) * N0.y );
  // light of the low sun: painted for flat ground, bent for slopes
  { vec3 S = inverseTransformDirection( directionalLights[ 0 ].direction, viewMatrix ); float f = max( S.y, .05 ), c = max( dot( N0, S ), 0. ), q = mix( 1., rl.a * 2.5, soft_ * ( 1. - .20 * dry_ ) ) * mix( 1., hr.a * 2.5, hump ) * ( 1. - clamp( dot( rut_, S.xz ) / max( f, .14 ), -.8, .72 ) ), past_; vec2 pm_ = texture2D( uSunMap, lu ).rg;
    #if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
      vec2 e_ = min( vDirectionalShadowCoord[ 0 ].xy, 1. - vDirectionalShadowCoord[ 0 ].xy ); pm_.y = mix( pm_.y, 1., smoothstep( 0., .08, min( e_.x, e_.y ) ) );      // where the shadow picture of the sun reaches, it knows the trees better
    #endif
    past_ = pm_.x * ( wall_ ? 1. : pm_.y );
    gSun = ( c < f ? c * q : f * q + ( c - f ) * clamp( 1. - dot( sl + hs * hump, S.xz ) / ( c + .3 ), .25, 1.7 ) ) * past_; if ( wall_ ) { gSun = max( dot( gN, S ), 0. ) * min( rl.a * 1.35, 1. ) * mix( .4, 1., past_ ) * smoothstep( .04, .28, min( dot( N0, S ), dot( F, S ) ) ); } }      // a wall the sun only brushes stays in shade: there the shadow map would draw stripes
  place.z = mix( crag * .38, 1., place.z );                                  // light from the ground opposite reaches into narrow places
  // large variation of colour. Cliffs: broad beds, some pale, some rusty
  if ( wall_ ) { float t = texture2D( uNoise, vec2( y * .055 + hp.x * .05 + xz.x * .004, .37 + xz.y * .003 ) ).r, t2 = texture2D( uNoise, vec2( y * .17 + hp.y * .04, xz.x * .006 ) ).r; col *= .62 + .85 * t; col = mix( col, col * vec3( 1.12, .92, .74 ), smoothstep( .50, .66, t2 ) * .35 ); col *= vec3( .92 ) + .16 * hp.y; }
  col *= mix( vec3( 1. ), mix( vec3( 1.03, .99, .94 ), vec3( .98, 1., 1.03 ), .5 + .5 * hp.z ) * ( 1. + .22 * hp.x ), .8 );
  col *= mix( vec3( 1. ), vec3( 1.055, .985, .865 ), dry_ );      // crushed shells and limestone: the sand of this coast is pale, but warm
  col = mix( col, col * vec3( 1.10, .86, .69 ), r2 * smoothstep( .0, .5, hp.y + hp.z * .4 ) * .6 );                       // red earth shines through the dry soil
  if ( trod > .0 ) { col = mix( col, mix( vec3( .34, .275, .205 ), vec3( .56, .485, .385 ), clamp( rl.z * .8 + hp.x * .30 + .15, 0., 1. ) ), trod * mix( .62, .34, sand ) ) * ( 1. - .30 * rutd ) * ( 1. - .10 * trod * sand ); }
  if ( acre > 0. ) { col = mix( col, mix( vec3( .215, .125, .075 ), vec3( .40, .260, .165 ), clamp( rl.z * .75 + hp.y * .22 + .16 * plough + .10, 0., 1. ) ), .82 * acre ); col = mix( col, vec3( .50, .42, .27 ), acre * .42 * smoothstep( .35, .95, plough ) * smoothstep( .0, .4, hp.z + hp.x * .5 + .1 ) ); }      // red earth, a little stubble on the ridges
  { float g = land.y * ( 1. - r3 ) * ( 1. - rk ) * ( 1. - trod ) * ( 1. - .85 * acre ), veg = g * smoothstep( 14., 46., far_ ); col = mix( col, col * vec3( .88, .92, .72 ), g * .5 ); col = mix( col, mix( vec3( .125, .135, .062 ), vec3( .34, .295, .155 ), clamp( .5 + hp.x * .7 + hp.z * .5, 0., 1. ) ) * ( .55 + .9 * rl.z ), veg * .7 );
    // the low scrub of these hills, mastic, rosemary and heath, too small and too many to be drawn: from some way off it lies over the slopes as dark green spots
    float s_ = smoothstep( 45., 130., far_ ) * ( 1. - sand ) * ( 1. - trod ) * ( 1. - acre ) * ( 1. - walk ); if ( s_ > .01 ) { vec4 n_ = texture2D( uNoise, xz * .037 + hp.xy * .06 ); col = mix( col, mix( vec3( .066, .080, .038 ), vec3( .150, .150, .078 ), n_.b ) * ( .7 + .6 * rl.z ), s_ * smoothstep( .40, .62, n_.g * .6 + n_.r * .4 + hp.z * .14 - .05 * rk ) * mix( .85, .5, rk ) ); } }   // far away the plants are no longer drawn: the ground takes on their colour
  { float w = woods( xz, hp.y * 4. + hp.z * 3. ) * ( 1. - .85 * rk ) * ( 1. - .55 * trod ) * ( 1. - r3 ) * ( 1. - sand );      // under the pines (woodplan.js): the needles of many years, rusty, in fine threads that lie across each other, with dark earth between them
    if ( w > .01 ) { vec2 v = xz + hp.zx * .22; float a = texture2D( uNoise, mat2( .8, .6, -.6, .8 ) * v * vec2( 4.3, 1.5 ) ).b, b = texture2D( uNoise, mat2( .94, -.34, .34, .94 ) * v * vec2( 1.7, 5.1 ) + .4 ).b, k = clamp( .5 + ( mix( a + b, 2. * max( a, b ) - .12, .4 ) - 1.04 ) * 1.5 * smoothstep( 26., 7., far_ ) + hp.z * .6 + ( rl.z - .5 ) * .7, 0., 1. );
      col = mix( col, mix( vec3( .145, .092, .058 ), vec3( .36, .235, .145 ), k ), .88 * w * smoothstep( .1, .5, w + hp.x * .4 + .1 ) ); place.z *= 1. - .3 * w; } }
  float water = 0., film = 0., damp = E_WET, up = ( rl.z - .4 ) * .05, deep_ = 0.;
  if ( land.z > .05 && y < 1.2 ) { vec2 w = shoreWet( xz, y, hp.x * .05 + up * .8 ); film = w.x * smoothstep( .3, .7, land.z ); damp = max( damp, w.y * smoothstep( .2, .6, land.z ) ); }
  if ( E_PUDDLE > .01 && y > .3 && far_ < 34. ) { float level_ = land.w * 1.15 + ( .45 - hr.z ) * .9 - 1.42 + .72 * E_PUDDLE - rs * .12 + rutd * .55, dep = level_ * .16 - up * ( 1. - .75 * rs ) - 9. * max( .975 - N0.y, 0. ); water = smoothstep( -.003, .015, dep ) * smoothstep( 34., 17., far_ ); deep_ = smoothstep( .0, .05, dep ) * smoothstep( 34., 17., far_ ); float rim = smoothstep( -.030, .0, dep ) * smoothstep( .012, .0, dep ); damp = max( damp, smoothstep( -.045, .0, dep ) * E_PUDDLE ); col *= 1. - ( .38 - .2 * rs ) * rim; }
  col *= mix( vec3( 1. ), vec3( .50, .455, .43 ) + .12 * col, damp ); col = mix( col, col * mix( vec3( .74, .72, .70 ) - .12 * min( film * 2., 1. ), vec3( .60, .58, .56 ), deep_ ), max( water, min( film * 1.6, .9 ) ) );
  diffuseColor.rgb = col;
`;
const GROUND_LIGHT = `
  { vec3 V = normalize( cameraPosition - vWpos ); float open_ = place.z * mix( .72, 1., smoothstep( .0, .45, rl.z ) ), touch = envContact( vWpos, N0 );
    vec3 air = E_TOP * ( .26 + .54 * gN.y ) + E_MID * .18 + E_LOW * ( .046 - .034 * gN.y ) + E_HOR * ( .024 - .021 * gN.y ) + E_SUNCOL * E_SUNVIS * max( .035 - .011 * gN.y + .05 * dot( gN.xz, E_SUNDIR.xz ), 0. );
    air = mix( air, dot( air, vec3( .30, .45, .25 ) ) * vec3( 1.08, 1., .92 ), .78 );      // shade is cool, but the ground keeps its own colour
     reflectedLight.indirectDiffuse += air * uSkyLight * diffuseColor.rgb; reflectedLight.indirectDiffuse *= open_ * touch; reflectedLight.directDiffuse *= .3 + .7 * touch;
    float gloss = max( max( water, sqrt( film ) * ( .78 + .22 * smoothstep( .62, .40, rl.z ) ) ), damp * ( .46 + .40 * E_RAIN ) );
    if ( gloss > .01 ) {
      float flat_ = max( water, smoothstep( 0., .45, film ) ); vec2 ring = flat_ > .01 && E_RAIN > .01 && far_ < 30. ? rainRings( xz ) * .22 : vec2( 0. ); vec4 air_ = texture2D( uNoise, xz * .21 + E_WINDT * vec2( .013, .009 ) ); vec3 n = normalize( mix( mix( gN, normalize( vWN ), .25 + .65 * smoothstep( 3., 16., far_ ) ), vec3( ring.x + ( air_.r - .5 ) * .09, 1., ring.y + ( air_.g - .5 ) * .09 ), flat_ ) ), R = reflect( -V, n ); R.y = abs( R.y ) + mix( .22, .01, flat_ ); R = normalize( R );
      float nv = 1. - max( dot( V, n ), 0. ), nv4 = nv * nv * nv * nv, fr = mix( .035 + .8 * nv4, mix( .06 + .94 * nv * nv * nv * ( .35 + .65 * nv ), .075 + .9 * nv * nv * nv * ( .6 + .4 * nv ), water ), flat_ ), s = dot( R, E_SUNDIR ), m = dot( R, E_MOONDIR );
      vec3 sky = envSky( R ); sky = mix( sky, ( dot( sky, vec3( .3, .5, .2 ) ) * .6 + dot( E_HOR, vec3( .3, .5, .2 ) ) * .7 ) * vec3( .97, 1., 1.02 ) * ( 1. - .5 * E_STORM ), .85 * flat_ * ( 1. - water ) );      // blue sky over brown sand would come out as lilac, see sea.js
      if ( film > .02 && water < .5 ) sky *= mix( .72, 1.2, smoothstep( .40, .60, texture2D( uNoise, ( xz * .035 + R.xz / ( R.y + .25 ) ) * .31 + E_WINDT * .0011 ).r ) );      // bright clouds and blue gaps in the wet sand
      if ( water > .01 ) { float c_ = texture2D( uNoise, ( xz * .035 + R.xz / ( R.y + .25 ) ) * .31 + E_WINDT * .0011 ).r; sky = mix( sky, mix( E_CLOUDDARK, E_CLOUDLIT * .6, smoothstep( .4, .75, c_ ) ), smoothstep( .40, .62, c_ + .22 * E_COVER ) * .42 ); }      // clouds in the puddles, never as bright as in the sky: a white puddle looks like snow
      sky += E_SUNCOL * E_SUNVIS * E_DISC * mix( .35, 5., flat_ ) * exp( ( s - 1. ) * mix( 40., 700., flat_ ) ) * gSeen + vec3( .75, .85, 1. ) * E_MOON * mix( .2, 1., flat_ ) * ( 2.2 * exp( ( m - 1. ) * 900. ) + .25 * exp( ( m - 1. ) * 40. ) ) * gSeen;
      float shine = min( fr * gloss * ( .4 + .6 * touch ) * mix( .7, 1., flat_ ), 1. ); reflectedLight.directDiffuse *= 1. - shine; reflectedLight.indirectDiffuse *= 1. - shine; reflectedLight.indirectDiffuse += sky * shine;
    } }
`;
// the sun on the ground is taken from the painted small shadows, every other light as usual
const GROUND_SUN = `
void RE_Direct_Ground( const in IncidentLight L, const in vec3 p, const in vec3 n, const in vec3 v, const in vec3 cn, const in LambertMaterial material, inout ReflectedLight r ) {
  float e = saturate( dot( n, L.direction ) );
  if ( dot( L.direction, directionalLights[ 0 ].direction ) > .9999 ) { e = gSun; gSeen = dot( L.color, vec3( 1. ) ) / max( dot( directionalLights[ 0 ].color, vec3( 1. ) ), 1e-3 ); }
  r.directDiffuse += e * L.color * BRDF_Lambert( material.diffuseColor );
}
#undef RE_Direct
#define RE_Direct RE_Direct_Ground
`;
// ground, cliffs and stones share the light, only the paint is different. more: attributes and varyings for the paint, move: what the graphics chip does with the shape
function landMaterial(world, tex, paint, more = '', copy = '', move = '', pars = '', own = {}) {
  const m = new THREE.MeshLambertMaterial(), light = { value: 1 }; m.defines = { LAND_Q: 1 }; every(() => { light.value = world.environmentIntensity; });
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, { uLand: LAND, uPlaces: places, uSunMap: sunMap, ...own, uRelief: { value: tex.relief }, uPaint: { value: tex.paint }, uSkyLight: light }); const vary = more.replace(/attribute [^;]*;/g, '');
    sh.vertexShader = more + 'varying vec3 vWN; uniform highp sampler2DArray uRelief;\n' + sh.vertexShader.replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\n vWN = normal;' + copy).replace('#include <begin_vertex>', '#include <begin_vertex>' + move);
    sh.fragmentShader = sh.fragmentShader.replace('#include <lights_lambert_pars_fragment>', '#include <lights_lambert_pars_fragment>\n' + vary + pars + GROUND_PARS + GROUND_SUN).replace('#include <map_fragment>', paint)
      .replace('#include <normal_fragment_begin>', 'vec3 normal = normalize( ( viewMatrix * vec4( gN, 0. ) ).xyz ), nonPerturbedNormal = normal;').replace('#include <aomap_fragment>', GROUND_LIGHT);
  };
  m.customProgramCacheKey = () => pars + GROUND_PARS + paint + GROUND_LIGHT + copy + move; if (!more) GFX.on(l => { const q = LITE && !GFX.max ? Math.min(l, 1) : l; if (m.defines.LAND_Q !== q) { m.defines.LAND_Q = q; m.needsUpdate = true; } });
  return m;
}
// lines of the grid: [place, size of the cells there]. Small where people walk, large far inland and out at sea
const GX = [[-350, 5], [-308, 2.6], [-240, 2.6], [-200, 3], [-160, 2.4], [-95, 2.3], [-60, 2.2], [100, 2.2], [130, 3.2], [170, 5]], GZ = [[-110, 5], [-46, 3], [-32, 2], [42, 2.2], [72, 2.3], [94, 2.3], [128, 6], [230, 9]];
function gridLine(T) { const out = [T[0][0]], end = T[T.length - 1][0]; let p = out[0]; while (p < end) { let i = 1; while (i < T.length - 1 && p >= T[i][0]) i++; const k = (p - T[i - 1][0]) / (T[i][0] - T[i - 1][0]); p += lerp(T[i - 1][1], T[i][1], k) * (LITE ? 1 : .7); out.push(p); } const s = (end - out[0]) / (p - out[0]); return out.map(v => out[0] + (v - out[0]) * s); }
// height of the ground that is drawn. Its cells are too coarse for the straight edges of the rock pools: it stays hidden below their stone rims and drops only where there is water
// At the beach the heights jump from sand to sea bed. Drawn like that the jump would follow the straight lines of the grid, so the sand runs down into the sea in a gentle slope with small bays
function shore(x, z) {
  const c = tab(COAST, x), e = z - c + .35, k = sstep(.55, .25, tab(CLIFF, x)) * (x > 98 ? sstep(-1.5, 1, inlet(x, z)) : 1); if (k <= 0 || Math.abs(e) > 2.6) return H(x, z);
  const t = Math.min(1, Math.max(0, (e + fbm(x * .16, z * .16, 2) * 1.5 + 2.2) / 4.4)), a = H(x, c + 2.3), b = H(x, c - 2.6), f = 1 - (1 - t) * (1 - t), edge = sstep(2.6, 1.9, Math.abs(e)) * k; return lerp(H(x, z), b + (a - b) * f, edge);
}
function under(x, z) {
  if (x < -290 || x > -240 || z > 16) return shore(x, z); for (const [x0, x1, z0, z1, y] of POOLS) { const o = Math.max(x0 - x, x - x1, z0 - z, z - z1); if (o < .1) return -2.1; if (o < 2.45) return Math.min(y - .16, onOldLand(() => H(x, z))); } return shore(x, z);
}
// Two places need smaller cells than the rest: the smugglers' cove, whose walls are steep and stand close together, and the hollow of the brook in the wood. The cells in these windows (x from, to, z from, to) are cut into CUT x CUT. On the rim of a window the points lie on the edges of the large cells, so there is no gap
const FINER = [[103, 141, -27, 11], [-50, -37, 69, 90]], CUT = LITE ? 3 : 2;
// Height of the ground as it is drawn: the cells are coarse, so it lies some centimetres above or below H. Small paws need the exact height. Costs next to nothing
let seen = null;
export function seenY(x, z) {
  if (!seen) return H(x, z); const { X, Z, nx, y, wins, hole } = seen, cell = (A, v) => { let a = 0, b = A.length - 1; while (b - a > 1) { const m = (a + b) >> 1; if (A[m] <= v) a = m; else b = m; } return a; }, i = cell(X, x), j = cell(Z, z); if (i >= hole[0] && i < hole[1] && j >= hole[2] && j < hole[3]) return H(x, z);
  let f = (x - X[i]) / (X[i + 1] - X[i]), g = (z - Z[j]) / (Z[j + 1] - Z[j]), a = j * nx + i, w = nx; if (f < 0 || g < 0 || f > 1 || g > 1) return H(x, z);
  for (const { wi, wj, wn, wm, ww, n0 } of wins) if (i >= wi && j >= wj && i < wi + wn && j < wj + wm) { const u = Math.min(CUT - 1, Math.floor(f * CUT)), v = Math.min(CUT - 1, Math.floor(g * CUT)); a = n0 + ((j - wj) * CUT + v) * ww + (i - wi) * CUT + u; w = ww; f = f * CUT - u; g = g * CUT - v; break; }
  const p = y[a], q = y[a + 1], r = y[a + w], s = y[a + w + 1]; if (Math.abs(p - s) < Math.abs(q - r)) return g > f ? p + g * (r - p) + f * (s - r) : p + f * (q - p) + g * (s - q); return f + g < 1 ? p + f * (q - p) + g * (r - p) : s + (1 - f) * (r - s) + (1 - g) * (q - s);
}
function buildGround(world, mat) {
  const X = gridLine(GX), Z = gridLine(GZ), nx = X.length, nz = Z.length, first = (A, v) => A.findIndex(a => a > v) - 1; let n0 = nx * nz; const wins = FINER.map(c => { const wi = first(X, c[0]), wn = first(X, c[1]) + 1 - wi, wj = first(Z, c[2]), wm = first(Z, c[3]) + 1 - wj, w = { wi, wn, wj, wm, ww: wn * CUT + 1, wh: wm * CUT + 1, n0 }; n0 += w.ww * w.wh; return w; }), size = n0 * 3;
  const P = new Float32Array(size), N = new Float32Array(size), M = new Float32Array(size), y = (i, j) => P[(j * nx + i) * 3 + 1];
  for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) { const k = (j * nx + i) * 3; P[k] = X[i]; P[k + 1] = under(X[i], Z[j]); P[k + 2] = Z[j]; }
  for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) {
    const k = (j * nx + i) * 3, a = Math.max(0, i - 1), b = Math.min(nx - 1, i + 1), c = Math.max(0, j - 1), d = Math.min(nz - 1, j + 1), gx = (y(b, j) - y(a, j)) / (X[b] - X[a]), gz = (y(i, d) - y(i, c)) / (Z[d] - Z[c]), ny = 1 / Math.hypot(gx, 1, gz);
    N[k] = -gx * ny; N[k + 1] = ny; N[k + 2] = -gz * ny; look(k, ny);
  }
  // what the pictures from above need to know: growth, sand, hollows
  function look(k, ny) {
    const x = P[k], z = P[k + 2], h = P[k + 1], n = fbm(x * .05, z * .05, 3), n2 = fbm(x * .3, z * .3, 2), C = tab(CLIFF, x), e = z - tab(COAST, x), pd = distPath(x, z), steep = 1 - sstep(.62, .86, ny), sand = Math.max(h < .55 && C < .5 ? 1 : (1 - C) * (1 - sstep(14, 34, e)), x > 98 ? 1 - sstep(0, 1.3, inlet(x, z) + n2 * .8) : 0);
    M[k] = h < .6 ? 0 : (1 - sand) * (1 - steep) * sstep(1.3, 2.6, pd) * (.35 + .65 * sstep(-.25, .3, n + n2 * .3)); M[k + 1] = sand; M[k + 2] = h < .5 ? 0 : sstep(.93, .985, ny) * Math.max(sstep(.02, .3, fbm(x * .13 + 9, z * .13 - 4, 2)), .7 * sstep(2.2, .6, Math.min(pd, onTrack(x, z))));
  }
  for (const { wi, wn, wj, wm, ww, wh, n0 } of wins) for (let j = 0; j < wh; j++) for (let i = 0; i < ww; i++) {
    const k = (n0 + j * ww + i) * 3, u = Math.min(wn - 1, i / CUT | 0), v = Math.min(wm - 1, j / CUT | 0), f = i / CUT - u, g = j / CUT - v, a = ((wj + v) * nx + wi + u) * 3, b = a + nx * 3, mid = (T, o) => lerp(lerp(T[a + o], T[a + 3 + o], f), lerp(T[b + o], T[b + 3 + o], f), g);
    for (let o = 0; o < 3; o++) { P[k + o] = mid(P, o); N[k + o] = mid(N, o); M[k + o] = mid(M, o); } if (!i || !j || i === ww - 1 || j === wh - 1) continue;
    const x = P[k], z = P[k + 2], e = .45, gx = (under(x + e, z) - under(x - e, z)) / (2 * e), gz = (under(x, z + e) - under(x, z - e)) / (2 * e), ny = 1 / Math.hypot(gx, 1, gz); P[k + 1] = under(x, z); N[k] = -gx * ny; N[k + 1] = ny; N[k + 2] = -gz * ny; look(k, ny);
  }
  const I = [], split = (a, b, c, d, out) => Math.abs(P[a * 3 + 1] - P[d * 3 + 1]) < Math.abs(P[b * 3 + 1] - P[c * 3 + 1]) ? out.push(a, c, d, a, d, b) : out.push(a, c, b, b, c, d);
  const quad = (i, j, out) => { for (const { wi, wn, wj, wm, ww, n0 } of wins) { const u = i - wi, v = j - wj; if (u < 0 || v < 0 || u >= wn || v >= wm) continue; for (let q = 0; q < CUT * CUT; q++) { const a = n0 + (v * CUT + (q / CUT | 0)) * ww + u * CUT + q % CUT; split(a, a + 1, a + ww, a + ww + 1, out); } return; } const a = j * nx + i; split(a, a + 1, a + nx, a + nx + 1, out); };
  for (let j = 0; j < nz - 1; j++) for (let i = 0; i < nx - 1; i++) quad(i, j, I);
  const whole = new THREE.BufferGeometry(); whole.setAttribute('position', new THREE.BufferAttribute(P, 3)); whole.setAttribute('mask', new THREE.BufferAttribute(M, 3)); whole.setIndex(I);
  // a hole for the rock pool: these cells are left out, a ring of triangles leads from their border down under the stones of the pool
  const at = (A, v) => { let k = 0; while (A[k] < v) k++; return k; }, h0 = at(X, TIDE.x - 3.4) - 1, h1 = at(X, TIDE.x + 3.4), v0 = at(Z, TIDE.z - 3.4) - 1, v1 = at(Z, TIDE.z + 3.4), hole = (i, j) => i >= h0 && i < h1 && j >= v0 && j < v1;
  const ring = (index, p, nn, idx) => {
    const edge = []; for (let j = v0; j < v1; j++) edge.push([h1, j]); for (let i = h1; i > h0; i--) edge.push([i, v1]); for (let j = v1; j > v0; j--) edge.push([h0, j]); for (let i = h0; i < h1; i++) edge.push([i, v0]);
    const put = (a, r, y, tilt) => { const c = Math.cos(a), s = Math.sin(a), l = Math.hypot(1, tilt); p.push(TIDE.x + c * r, y, TIDE.z + s * r); nn.push(-c * tilt / l, 1 / l, -s * tilt / l); return p.length / 3 - 1; };
    const pair = a => { const e = TIDE.edge(a); return [put(a, e + .62, H(TIDE.x, TIDE.z + 4) - .012, .25), put(a, e + .27, .19, .7)]; }, dir = ([i, j]) => Math.atan2(Z[j] - TIDE.z, X[i] - TIDE.x); let last = pair(dir(edge[0]));
    edge.forEach((q, k) => { const w = edge[(k + 1) % edge.length], a = dir(q); let b = dir(w); while (b < a) b += Math.PI * 2; const n = Math.max(1, Math.round((b - a) / .16)), A = index(q[1] * nx + q[0]), B = index(w[1] * nx + w[0]), half = Math.ceil(n / 2);
      for (let m = 0; m < n; m++) { if (m === half) idx.push(A, last[0], B); const next = pair(a + (b - a) * (m + 1) / n); idx.push(m < half ? A : B, last[0], next[0], last[0], last[1], next[0], last[1], next[1], next[0]); last = next; }
      if (n === half) idx.push(A, last[0], B); });
  };
  seen = { X, Z, nx, y: Float32Array.from({ length: size / 3 }, (_, k) => P[k * 3 + 1]), wins, hole: [h0, h1, v0, v1] };
  // tiles, so that only what the camera and the shadow really see is drawn. The deep sea floor is left out
  const cut = (A, at_) => at_.map(v => { let k = 0; while (k < A.length - 1 && A[k] < v) k++; return k; }), cx = cut(X, [-350, -262, -180, -96, -12, 72, 170]), cz = cut(Z, [-110, 14, 64, 230]);
  for (let tz = 0; tz < cz.length - 1; tz++) for (let tx = 0; tx < cx.length - 1; tx++) {
    const list = [], used = new Map(), p = [], nn = [], idx = [];
    for (let j = cz[tz]; j < cz[tz + 1]; j++) for (let i = cx[tx]; i < cx[tx + 1]; i++) if (!hole(i, j) && Math.max(y(i, j), y(i + 1, j), y(i, j + 1), y(i + 1, j + 1)) > -2.6) quad(i, j, list);
    if (!list.length) continue; const index = a => { let k = used.get(a); if (k === undefined) { k = p.length / 3; used.set(a, k); p.push(P[a * 3], P[a * 3 + 1], P[a * 3 + 2]); nn.push(N[a * 3], N[a * 3 + 1], N[a * 3 + 2]); } return k; };
    for (const a of list) idx.push(index(a)); if (h0 >= cx[tx] && h0 < cx[tx + 1] && v0 >= cz[tz] && v0 < cz[tz + 1]) ring(index, p, nn, idx);
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nn, 3)); g.setIndex(idx); g.computeBoundingBox(); g.computeBoundingSphere();
    const t = mirrored(new THREE.Mesh(g, mat)); t.castShadow = t.receiveShadow = true; world.add(t); GROUND.push(t);
  }
  return whole;
}

/* ================= cliffs ================= */
// The ground is a map of heights, so its steep walls are smooth. In front of them stands a second skin that follows the line where the land is steepest. The graphics chip pushes ledges and buttresses out of it (cliff layer of the pictures), its borders dip into the ground.
const WALL_PAINT = `
  vec2 xz = vWpos.xz, lu = ${at('xz')}; float far_ = distance( cameraPosition, vWpos ), y = vWpos.y, near_ = smoothstep( 34., 7., far_ ); vec4 land = texture2D( uLand, lu ), place = texture2D( uPlaces, lu );
  vec4 rl = texture( uRelief, vec3( vWall.xy / ${num(CRAG)}, ${CLIFFS}. ) ), pt = texture( uPaint, vec3( vWall.xy / ${num(CRAG)}, ${CLIFFS}. ) );
  vec3 N0 = normalize( vWN ), T = normalize( vec3( vAlong.x, 0., vAlong.z ) ), B = normalize( cross( T, N0 ) ), px = dFdx( vWpos ), py = dFdy( vWpos ), col = pt.rgb * pt.rgb; B *= sign( B.y + 1e-4 ); vec2 sl = ( rl.xy - .5 ) * 4.; vec3 slope = T * sl.x + B * sl.y;
  // vAlong.y: how far this painting is drawn out here, where the front turns a corner or bends over to the top. There the same scan is laid on straight from the side or from above
  float drawn = clamp( max( vAlong.y, smoothstep( .4, .75, N0.y ) ), 0., 1. ); if ( drawn > .02 ) { const float k = ${num(ROCK / CRAG)}; vec3 c2; vec4 r2 = rockNear( vWpos * k, normalize( faceOf( px, py ) + N0 ), px * k, py * k, c2 ); drawn = smoothstep( .0, 1., drawn + ( r2.w - rl.z ) * drawn * ( 1. - drawn ) * 2. ); col = mix( col, max( c2 * vec3( .675, .621, .544 ) - .22, .015 ), drawn ); slope = mix( slope, r2.xyz * 1.7, drawn ); rl = mix( rl, vec4( .5, .5, r2.w, clamp( .62 + ( r2.w - .5 ) * .7, 0., 1. ) ), drawn ); }
  col *= vec3( 1.12, 1.07, .99 ); gN = normalize( N0 - slope );
  if ( near_ > 0. ) { vec3 tint; vec4 r = rockNear( vWpos, normalize( faceOf( px, py ) + N0 * .2 + gN * .4 ), px, py, tint ); col *= mix( vec3( 1. ), tint, near_ ); gN = normalize( gN - r.xyz * near_ ); rl.a = mix( rl.a, clamp( rl.a + ( r.w - .5 ) * .7, 0., 1. ), near_ ); }
  // broad beds of paler and redder stone, higher than one picture, so nothing repeats
  float t1 = texture2D( uNoise, vec2( y * .021 + vWall.x * .0016, .37 + vWall.x * .0009 ) ).r, t2 = texture2D( uNoise, vWall.xy * vec2( .009, .031 ) ).r; col *= .74 + .55 * t1; col = mix( col, col * vec3( 1.12, .92, .74 ), smoothstep( .48, .66, t2 ) * .35 );
  place.z = mix( .9, 1.2, place.z ) * mix( .38, 1.1, rl.a ); vec3 S = inverseTransformDirection( directionalLights[ 0 ].direction, viewMatrix ); gSun = max( dot( gN, S ), 0. ) * smoothstep( .25, .8, rl.a ) * mix( smoothstep( -.05, .3, dot( N0, S ) ), 1., .25 );
  // the sea keeps the foot dark and green, above it a pale line of salt
  float tide = y + ( rl.z - .5 ) * 1.2, sea = smoothstep( 2., .2, land.x ), water = 0., film = 0., damp = max( E_WET * .85, sea * smoothstep( 1.15 + 1.5 * E_WAVES, .45 + .6 * E_WAVES, tide ) ); col = mix( col, col * vec3( .72, .80, .52 ), sea * smoothstep( .8, .1, tide ) );
  col = mix( col, vec3( .66, .63, .57 ), sea * smoothstep( .5, .0, abs( tide - 1.9 - 1.4 * E_WAVES ) ) * .35 ); col *= mix( vec3( 1. ), vec3( .46, .43, .42 ), damp );
  // white water runs up the foot, tears into lace and trickles back. It softens the hard line where wall and sea meet. Only where the waves get to: the ground in front of the wall must not lie higher than they run
  damp *= 1. - .4 * sea * ( 1. - E_WET ); float high = .26 + .88 * E_WAVES; if ( sea > .01 && y < high && land.x < 1.6 ) {      // drawn from the side, straight, so it is never stretched
    vec2 on = abs( N0.y ) > .75 ? xz : vec2( abs( N0.x ) > abs( N0.z ) ? xz.y : xz.x, y );
    float lo = max( log2( far_ * .2 ), 0. ), up = .5 + .5 * sin( textureLod( uNoise, xz * .013, 0. ).r * 11. + mod( E_TIME * .62, 6.2831853 ) ), broad = textureLod( uNoise, on * vec2( .21, .17 ), lo - 1. ).g, fine = textureLod( uNoise, on * vec2( .93, .58 ) + broad * .15, lo ).b;
    float run_ = ( .06 + .2 * E_WAVES ) * mix( 3.4, 1.9, E_WAVES ), wet_ = smoothstep( run_, run_ * .35, landAt( xz + normalize( N0.xz + 1e-4 ) * 1.4 ).x );      // the same height as the waves on the beach
    float cov = clamp( ( .30 + .52 * up ) * ( 1. - y / high ), 0., 1. ), lace = .5 + ( fine - .5 ) * 1.2 + ( broad - .5 ) * 1.4, white = sea * wet_ * mix( .34, .52, up ) * smoothstep( 1. - cov - .20, 1. - cov + .34, lace );
    col = mix( col, vec3( .78, .79, .76 ), white ); gN = normalize( mix( gN, N0, white * .5 ) ); gSun = mix( gSun, max( dot( gN, S ), 0. ), white ); place.z = mix( place.z, .95, white ); damp *= 1. - .6 * white; }
  diffuseColor.rgb = col;
`;
function buildCliffs(world, mat) {
  const step = LITE ? 1.5 : .9, rows = LITE ? 17 : 30, grad = (x, z) => { const e = 1.6, a = H(x + e, z) - H(x - e, z), b = H(x, z + e) - H(x, z - e), l = Math.hypot(a, b) + 1e-6; return [a / l, b / l]; };
  // the last one starts beside the huts, follows the walls of the inlet all around and goes on along the coast. foot: over how many metres it swells out of the ground, more where people walk along it
  for (let [x, z, far, foot = 1.8] of [[-349, -8, 130], [-232, -12, 200], [116, 13, 150, 7.5]]) {
    const cols = []; let d = null, s = 0, weak = 0;
    while (s < far && weak < 4) {
      let g = grad(x, z); if (d) { g = [lerp(d[0], g[0], .45), lerp(d[1], g[1], .45)]; const l = Math.hypot(...g); g = [g[0] / l, g[1] / l]; } d = g;
      const h = []; for (let k = 0; k <= 52; k++) h.push(H(x + d[0] * (k * .5 - 10), z + d[1] * (k * .5 - 10)));
      let w = 0, c = 0, top = 0, at_ = 20; for (let k = 0; k < 52; k++) { const m = (h[k + 1] - h[k]) * 2; if (m > .8 && Math.abs(k - 20) < 15) { w += m * m; c += m * m * (k + .5); } if (m > top && Math.abs(k - 20) < 15) { top = m; at_ = k; } }
      weak = top < 1.15 ? weak + 1 : 0; c = w ? c / w : 20; let a = Math.round(c), b = a; if ((h[a + 1] - h[a]) * 2 < .6) a = b = at_; while (a > 0 && (h[a] - h[a - 1]) * 2 > .55 && h[a] > -1.6) a--; while (b < 52 && (h[b + 1] - h[b]) * 2 > .55) b++; a = Math.max(0, a - 1); b = Math.min(52, b + 1);
      const len = [0]; for (let k = a + 1; k <= b; k++) len.push(len[len.length - 1] + Math.hypot(.5, h[k] - h[k - 1])); const L = len[len.length - 1], col = [];
      for (let j = 0; j <= rows; j++) { const p = L * j / rows; let k = 1; while (k < len.length - 1 && len[k] < p) k++; const f = (p - len[k - 1]) / (len[k] - len[k - 1] || 1), r = (a + k - 1 + f) * .5 - 10, dy = h[a + k] - h[a + k - 1], n = Math.hypot(.5, dy); col.push([x + d[0] * r, lerp(h[a + k - 1], h[a + k], f), z + d[1] * r, -d[0] * dy / n, .5 / n, -d[1] * dy / n, Math.min(p, L - p), p < L / 2, p]); }
      const go = (c - 20) * .5 * .5, m = Math.min(len.length - 1, Math.max(0, Math.round(c) - a)); cols.push({ col, s, d, up: h[a + m] - len[m], w: sstep(1.0, 1.7, top) * sstep(4, 7, distPath(x, z)) * sstep(2.4, 5, Math.hypot(x - QPOS.ochre[0], z - QPOS.ochre[1])) }); const nx = x + d[0] * go + d[1] * step, nz = z + d[1] * go - d[0] * step; s += Math.hypot(nx - x, nz - z); x = nx; z = nz; if (x < AREA.x0 + 1 || x > AREA.x1 - 1) break;
    }
    const P = [], N = [], W = [], A = [], I = [], S = cols[cols.length - 1].s;
    // The lowest row of points does not go back into the hill, it runs down into the ground: otherwise the first metre is a thin roof over the sand, and where the net of the ground lies lower one looks at its edge
    const DOWN = 1.4, low = c => c.col[1][6];
    // how much larger the stone is than its place in the painting: 0 up to about a third, 1 from the double on
    const drawn = (i, j) => { const at = (i, j) => { const c = cols[Math.min(cols.length - 1, Math.max(0, i))], v = c.col[Math.min(rows, Math.max(0, j))]; return [v[0] - c.d[0] * c.w, v[1], v[2] - c.d[1] * c.w, c.s, c.up + v[8]]; }, a = at(i - 1, j), b = at(i + 1, j), c = at(i, j - 1), d = at(i, j + 1), u = b.map((q, k) => q - a[k]), v = d.map((q, k) => q - c[k]);
      return sstep(.75, .5, Math.abs(u[3] * v[4] - u[4] * v[3]) / (Math.hypot(u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]) + 1e-6)); };
    cols.forEach((c, i) => c.col.forEach((v, j) => { P.push(v[0], v[1] - (j ? 0 : DOWN), v[2]); N.push(v[3], v[4], v[5]); W.push(c.s, c.up + v[8] - (j ? 0 : DOWN), c.w * sstep(0, v[7] ? foot : 1.8, j ? v[6] : low(c)) * sstep(0, 5, Math.min(c.s, S - c.s) + (c.s < 5 && i < 4 && x < 0 && cols[0].s === 0 && v[0] < -340 ? 9 : 0))); A.push(c.d[1], drawn(i, j), -c.d[0]); if (i && j) { const e = i * (rows + 1) + j, f = e - 1, g = e - rows - 1, k = g - 1; I.push(k, g, f, f, g, e); } }));
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('wall', new THREE.Float32BufferAttribute(W, 3)); g.setAttribute('along', new THREE.Float32BufferAttribute(A, 3)); g.setIndex(I); addTile(world, new THREE.Mesh(g, mat), 500);
  }
}

/* ================= loose rocks and dry-stone walls ================= */
// Every stone is cut out of a ball by flat planes like a real block of limestone: flat sides, worn edges. They use the pictures of the ground, their foot takes on the soil around them.
const STONE_PAINT = `
  vec2 xz = vWpos.xz, lu = ${at('xz')}; float far_ = distance( cameraPosition, vWpos ), y = vWpos.y; vec4 land = texture2D( uLand, lu ), place = texture2D( uPlaces, lu );
  vec3 N0 = normalize( vWN ), an = abs( N0 ), q = ( vWpos + vTone.y * 7.3 ) / ${num(TILE)}, qx = dFdx( q ), qy = dFdy( q ); int side = N0.y > max( an.x, an.z ) ? 1 : an.x > an.z ? 0 : 2;
  vec3 bed = vWpos * .8 + vTone.y * 3.7; bed.y += dot( xz, vec2( sin( vTone.y * 40. ), cos( vTone.y * 40. ) ) ) * .16; vec3 bedx = dFdx( bed ), bedy = dFdy( bed ); vec4 rl; vec3 col;      // a boulder that has fallen lies with its beds a little askew
  if ( vTone.y > 1.5 ) {      // the boulders of the cove have broken out of its walls: the same stone, the same beds
    vec3 tint; vec4 r = rockNear( bed, N0, bedx, bedy, tint ); rl = vec4( .5, .5, r.w, 1. ); col = tint * vec3( .52, .45, .345 ) * vTone.x * ( .74 + .5 * texture2D( uNoise, vec2( y * .055 + xz.x * .004, .37 + vTone.y * .1 ) ).r ); gN = normalize( N0 - r.xyz * .9 ); place.z *= .82 + .32 * r.w;
  } else {
    vec3 c0 = vec3( side == 1 ? q.xz : side == 0 ? q.zy : q.xy, 4. ); vec2 cx = side == 1 ? qx.xz : side == 0 ? qx.zy : qx.xy, cy = side == 1 ? qy.xz : side == 0 ? qy.zy : qy.xy;
    rl = textureGrad( uRelief, c0, cx, cy ); vec3 pt = textureGrad( uPaint, c0, cx, cy ).rgb; vec2 sl = ( rl.xy - .5 ) * 2.2; col = pt * pt * vTone.x * vec3( 1.26, 1.14, .97 );      // loose stones have a warm skin, and most of them are seen in the shade under the blue sky
    gN = normalize( N0 - ( side == 1 ? vec3( sl.x, 0., sl.y ) : side == 0 ? vec3( 0., sl.y, sl.x ) : vec3( sl, 0. ) ) );
  }
  // earth and sand have blown against the foot, there is less light down there, and rain splashes the soil up
  float above = y - land.x, edge = above + ( rl.z - .5 ) * .10; vec3 soil = mix( vec3( .345, .255, .175 ), vec3( .535, .465, .362 ), smoothstep( .3, .7, land.z ) );
  col = mix( col, col * soil * 2.1, smoothstep( .22, .03, edge ) * .5 ); col = mix( col, soil, smoothstep( .07, -.02, edge ) * .85 );
  col = mix( col, mix( vec3( .20, .19, .085 ), vec3( .40, .30, .10 ), rl.z ), smoothstep( .55, .95, N0.y ) * smoothstep( .45, .62, texture2D( uNoise, xz * .23 + vTone.y ).g ) * land.y * .55 );      // moss and lichen on top, where things grow
  place.z *= .48 + .52 * smoothstep( -.05, .30, above ); vec3 S = inverseTransformDirection( directionalLights[ 0 ].direction, viewMatrix ); gSun = max( dot( gN, S ), 0. ) * texture2D( uSunMap, lu ).r * mix( .55, 1., smoothstep( .1, .5, rl.z ) ) * mix( .6, 1., smoothstep( -.02, .16, above ) );
  float water = 0., film = 0., damp = E_WET * .85; if ( land.z > .05 && y < 1.2 ) { vec2 w = shoreWet( xz, y - .10, ( rl.z - .5 ) * .06 ); film = w.x * .5; damp = max( damp, w.y ); }
  col *= mix( vec3( 1. ), vec3( .50, .46, .44 ), damp ); diffuseColor.rgb = col;
`;
// ball of triangles: 0: 20 sides, 1: 80, 2: 320
function ball(level) {
  const t = (1 + Math.sqrt(5)) / 2, V = [[-1, t, 0], [1, t, 0], [-1, -t, 0], [1, -t, 0], [0, -1, t], [0, 1, t], [0, -1, -t], [0, 1, -t], [t, 0, -1], [t, 0, 1], [-t, 0, -1], [-t, 0, 1]].map(v => { const l = Math.hypot(...v); return v.map(a => a / l); });
  let F = [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]];
  for (let k = 0; k < level; k++) { const mid = new Map(), half = (a, b) => { const key = a < b ? a + ',' + b : b + ',' + a; let i = mid.get(key); if (i === undefined) { const v = V[a].map((x, n) => x + V[b][n]), l = Math.hypot(...v); i = V.push(v.map(x => x / l)) - 1; mid.set(key, i); } return i; }; F = F.flatMap(([a, b, c]) => { const d = half(a, b), e = half(b, c), f = half(c, a); return [[a, d, f], [b, e, d], [c, f, e], [d, e, f]]; }); }
  return { V, F: F.flat() };
}
const plane = (az, up, d) => [Math.cos(az) * Math.cos(up), Math.sin(up), Math.sin(az) * Math.cos(up), d];
function cutStone(level, r) {
  const { V, F } = ball(level), P = [], N = [], cuts = [plane(r() * 6.3, 1.57 - r() * .28, .52 + r() * .22), plane(0, -1.57, .5)], n = 5 + Math.floor(r() * 3), a0 = r() * 6.3;
  for (let i = 0; i < n; i++) cuts.push(plane(a0 + (i + (r() - .5) * .7) * 6.2832 / n, (r() - .35) * .55, .66 + r() * .3)); for (let i = 0; i < 5; i++) cuts.push(plane(r() * 6.3, .35 + r() * .7, .80 + r() * .16));
  for (const v of V) { let t = 1.2, u = 9, b = null, c = null; for (const p of cuts) { const k = v[0] * p[0] + v[1] * p[1] + v[2] * p[2]; if (k < .05) continue; const d = p[3] / k; if (d < t) { u = t; c = b; t = d; b = p; } else if (d < u) { u = d; c = p; } }
    const w = c ? sstep(.10, .0, u - t) * .5 : 0, nn = [0, 1, 2].map(i => (b ? b[i] : v[i]) * (1 - w) + (c ? c[i] * w : 0) + v[i] * .22), l = Math.hypot(...nn); t *= 1 + (noise2(v[0] * 2.3 + n * 9, v[2] * 2.3 + v[1] * 3) * .05); P.push(v.map(a => a * t)); N.push(nn.map(a => a / l)); }
  return { P, N, F };
}
// stone of a wall: a crooked block, its two visible sides bulge a little. 16 triangles
function block(r) {
  const P = [], N = [], F = [], c = [0, 1, 2, 3, 4, 5, 6, 7].map(i => [(i & 1 ? .78 : -.78) * (.82 + r() * .3), (i & 2 ? .52 : -.52) * (.84 + r() * .26), (i & 4 ? .80 : -.80) * (.84 + r() * .26)]);
  for (const [n, ...q] of [[[0, 0, 1], 4, 5, 7, 6], [[0, 0, -1], 1, 0, 2, 3], [[1, 0, 0], 5, 1, 3, 7], [[-1, 0, 0], 0, 4, 6, 2], [[0, 1, 0], 6, 7, 3, 2], [[0, -1, 0], 0, 1, 5, 4]]) {
    const o = P.length; for (const i of q) { const p = c[i], l = Math.hypot(p[0], p[1] * 1.5, p[2]), v = n.map((a, k) => a + .62 * p[k] * (k === 1 ? 1.5 : 1) / l), m = Math.hypot(...v); P.push(p); N.push(v.map(a => a / m)); }
    if (n[2]) { P.push([0, 1, 2].map(k => q.reduce((s, i) => s + c[i][k], 0) / 4 + n[k] * (.10 + r() * .16) + (k < 2 ? (r() - .5) * .3 : 0))); N.push(n); for (let i = 0; i < 4; i++) F.push(o + i, o + (i + 1) % 4, o + 4); } else F.push(o, o + 1, o + 2, o, o + 2, o + 3);
  }
  return { P, N, F };
}
const COVE_STONES = [[120.6, -4.4, 1.75, 3.7, 1.5, .4], [122.3, -2.6, 1.2, 2.3, 1.1, 2.1], [116.5, -4.2, 1.4, 1.8, 1.15, .8], [112.6, -3.4, .9, 1.1, .9, 2.2], [134.1, -1.7, 1.6, 3.1, 1.4, 1.2], [135.2, -5.2, 1.6, 2.7, 1.8, .2], [135.1, -9.2, 1.8, 3.6, 1.6, 2.6], [133.8, -12.3, 1.7, 2.3, 1.7, 1.1], [132.7, .4, .95, 1.7, .85, 3], [130.8, -16.3, 1.4, 1, 1.2, .5],
  [115.3, -13.5, 2.3, 5.3, 1.9, .3], [114.9, -13.3, 1.5, 7, 1.35, 1.4], [117.6, -14.8, 1.2, 1.1, 1.1, 2], [112.9, -14.4, 1.5, 2, 1.3, .9], [129.6, -17.4, 1.8, 2.9, 1.5, 1.9], [127.7, -16.4, 1.05, .7, 1, .4], [131.3, -18, 1.2, 1.5, 1.2, 1], [136.6, -17.1, 2.5, 3.5, 2, 1.6]];
function buildStones(world, mat) {
  let field;      // the borders of a field are a tile of their own. All other stones lie in squares, so that picture and shadow only draw those they can see
  const R = seeded(31), heaps = new Map(), heap = (x, z) => { const k = field ?? Math.floor((x + 350) / 62) + (z > 45 ? '+' : '-'); if (!heaps.has(k)) heaps.set(k, { p: [], n: [], t: [], i: [], d: [], di: [] }); return heaps.get(k); }, normal = (x, z) => { const e = .8, gx = (H(x + e, z) - H(x - e, z)) / (2 * e), gz = (H(x, z + e) - H(x, z - e)) / (2 * e), l = Math.hypot(gx, 1, gz); return new THREE.Vector3(-gx / l, 1 / l, -gz / l); };
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), q2 = new THREE.Quaternion(), v = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0), pos = new THREE.Vector3(), sc = new THREE.Vector3();
  let skip = false; const built = (x, z) => skip = cleared(x, z) || onTrack(x, z) < 1.5 || onWay(x, z) < .8;      // the lot is drawn on the land as it was before the village: all stones stay where they were, those in the way are left out
  const set = (h, s, tone, rough = 0) => { const o = h.p.length / 3, id = R() + (rough ? 2 : 0); if (skip) return; s.P.forEach((p, i) => { v.fromArray(p).applyMatrix4(m); if (rough) { const k = 1 + rough * (noise2(v.x * .8 + v.z * .5 + id * 9, v.y * .9) + .5 * noise2(v.z * 1.3 - v.x, v.y * 1.6 + id * 5) - .4); v.x = pos.x + (v.x - pos.x) * k; v.z = pos.z + (v.z - pos.z) * k; } h.p.push(v.x, v.y, v.z); v.fromArray(s.N[i]).divide(sc).applyQuaternion(q).normalize(); h.n.push(v.x, v.y, v.z); h.t.push(tone, id); }); for (const i of s.F) h.i.push(i + o); };
  // soft shadow on the soil around the foot
  const shade = (h, x, z, r, k) => { if (skip) return; const o = h.d.length / 4, n = 9; h.d.push(x, H(x, z) + .03, z, k); for (let i = 0; i < n; i++) { const a = i / n * 6.2832, px = x + Math.cos(a) * r, pz = z + Math.sin(a) * r; h.d.push(px, H(px, pz) + .03, pz, 0); h.di.push(o, o + 1 + (i + 1) % n, o + 1 + i); } };
  const rocks = Array.from({ length: 6 }, () => cutStone(LITE ? 1 : 2, R)), small = Array.from({ length: 5 }, () => cutStone(LITE ? 0 : 1, R)), bricks = Array.from({ length: 9 }, () => block(R));
  const rock = (x, z, s, set_) => { built(x, z); const h = heap(x, z), n = normal(x, z), flat = .62 + R() * .38; q.setFromUnitVectors(up, n.lerp(up, .45).normalize()).multiply(q2.setFromEuler(new THREE.Euler((R() - .5) * .35, R() * 6.28, (R() - .5) * .35))); sc.set(s * (.85 + R() * .4), s * flat, s * (.75 + R() * .35)); pos.set(x, H(x, z) + s * flat * (.10 + R() * .16), z); m.compose(pos, q, sc); set(h, set_[Math.floor(R() * set_.length)], .82 + R() * .36); shade(h, x, z, s * 1.55, Math.min(.72, .35 + s * .4)); };
  const free = (x, z) => onOldLand(() => H(x, z)) > -.3 && distPath(x, z) > 2 && !nearKey(x, z, 4) && !onOldLand(() => nearBuild(x, z, 3));
  for (const [x, , z] of onOldLand(() => scatter(LITE ? 74 : 110, (x, z) => free(x, z) && (slopeAt(x, z) > .3 || R() < .22), R))) { const s = .28 + R() ** 2.2 * .95; rock(x, z, s, rocks); for (let k = Math.floor(R() * 4.4); k > 0; k--) { const a = R() * 6.28, d = s * (1.1 + R() * 1.5), px = x + Math.cos(a) * d, pz = z + Math.sin(a) * d; if (free(px, pz)) rock(px, pz, .07 + R() * .15, small); } }
  // walls: layers of stones, each one resting on two others, the ends fallen down
  // rows: how many layers, wide: larger stones for the low borders of the fields (fewer triangles)
  const wall = (ax, az, bx, bz, rows = 5, wide = 1) => {
    const L = Math.hypot(bx - ax, bz - az), dx = (bx - ax) / L, dz = (bz - az) / L, turn = Math.atan2(-dz, dx), broken = R() * 9;
    for (let k = 0; k < rows; k++) for (let s = (k % 2) * .17 * wide; s < L; ) {
      const len = (.30 + R() * .24) * wide, hi = (.17 + R() * .05) * (wide > 1 ? 1.25 : 1), at_ = s + len / 2, bend = Math.sin(at_ * .23 + broken) * .35, end = Math.min(at_, L - at_), x = ax + dx * at_ - dz * bend, z = az + dz * at_ + dx * bend, low = rows - .4 - (rows - 1) * sstep(2.6 / wide, 0, end) + 1.1 * noise2(at_ * .22 + broken, 3.1); s += len + .01; if (k > low) continue; built(x, z);
      const off = (R() - .5) * .07; q.setFromEuler(new THREE.Euler((R() - .5) * .10, turn + (R() - .5) * .16, (R() - .5) * .12)); sc.set(len * .66, hi * .98, (.50 - k * .045) * (.62 + R() * .14)); pos.set(x - dz * off, H(x, z) + .02 + k * .165 * (wide > 1 ? 1.25 : 1) + hi * .35, z + dx * off); m.compose(pos, q, sc); set(heap(x, z), bricks[Math.floor(R() * bricks.length)], .78 + R() * .42); if (k === 0 && R() < .8) shade(heap(x, z), x, z, .72, .5);
    }
    for (let k = 0; k < L * .5; k++) { const a = R() * L, d = (R() < .5 ? -1 : 1) * (.5 + R() * .8), x = ax + dx * a - dz * d, z = az + dz * a + dx * d; if (free(x, z)) rock(x, z, .10 + R() * .14, small); }
  };
  wall(-78, 30, -60, 44); wall(-106, 31, -86, 42); wall(-176, 14, -150, 22); wall(30, 34, 60, 30);
  // Low borders round the fields, one side open. Nobody walks through them
  FIELDS.forEach(([x, z, w, d], i) => {
    if (FIELDS[i][4]) return;
    field = 'field' + i; const c = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([a, b]) => [x + a * w + (R() - .5) * 1.2, z + b * d + (R() - .5) * 1.2]);
    for (let k = 0; k < 4; k++) { const a = c[k], b = c[(k + 1) % 4], parts = k === i % 4 ? [[0, .36], [.62, 1]] : [[0, 1]];
      for (const [u, v] of parts) { const p = a.map((q, j) => q + (b[j] - q) * u), q = a.map((o, j) => o + (b[j] - o) * v), L = Math.hypot(q[0] - p[0], q[1] - p[1]); wall(...p, ...q, 3, 1.75); const n = Math.max(1, Math.round(L / 4)); for (let m = 0; m < n; m++) { const t = (m + .5) / n, sx = p[0] + (q[0] - p[0]) * t, sz = p[1] + (q[1] - p[1]) * t; solid({ x: sx, z: sz, hw: L / n / 2 - (n === 1 ? .25 : 0), hd: .22, turn: Math.atan2(-(q[1] - p[1]), q[0] - p[0]), y: H(sx, sz) + .6 }); } } }
  });
  // the boulders of the smugglers' cove, broken out of its walls, and the towers that stand in the sea before it: [x, z, half width, height of the top above the sea, half depth, turn]
  { const r = seeded(77), big = Array.from({ length: 5 }, () => cutStone(2, r)), low = Array.from({ length: 4 }, () => cutStone(1, r)); field = 'cove'; skip = false;
    const put = (x, z, a, top, c, turn, s) => { const foot = Math.min(H(x, z), .9) - .25, b = (top - foot) / 1.13; q.setFromEuler(new THREE.Euler((r() - .5) * .16, turn, (r() - .5) * .16)); sc.set(a, b, c); pos.set(x, foot + .5 * b, z); m.compose(pos, q, sc); set(heap(x, z), s, .86 + r() * .3, a > .6 ? .16 : 0); if (H(x, z) > .1) shade(heap(x, z), x, z, Math.max(a, c) * 1.5, .7); };
    for (const [x, z, a, top, c, turn] of COVE_STONES) { put(x, z, a, top, c, turn, a < 1.3 ? low[Math.floor(r() * 4)] : big[Math.floor(r() * 5)]); if (H(x, z) > -1.4) solid({ x, z, r: Math.min(a, c) * .82, y: top }); for (let i = 0; i < 3; i++) { const w = r() * 6.28, k = .16 + r() * .22, u = x + Math.cos(w) * (a + k), v = z + Math.sin(w) * (c + k), h = H(u, v); if (h > .1 && h < 1.2) put(u, v, k * 1.2, h + k * .9, k, r() * 6, low[i]); } } }
  field = undefined;
  const dark = new THREE.ShaderMaterial({ name: 'stone shade', uniforms: envUniforms(), fog: true, transparent: true, depthWrite: false, blending: THREE.MultiplyBlending, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2,
    vertexShader: '#include <common>\n#include <fog_pars_vertex>\nattribute float dark; varying float vK; void main() { vK = dark * ( 1. - smoothstep( 26., 60., distance( cameraPosition, position ) ) ); vec4 mvPosition = viewMatrix * vec4( position, 1. ); gl_Position = projectionMatrix * mvPosition; vec3 transformed = position;\n#include <fog_vertex>\n}',
    fragmentShader: '#include <common>\n#include <fog_pars_fragment>\nvarying float vK; void main() { gl_FragColor = vec4( mix( vec3( 1. ), vec3( .42, .42, .45 ), vK * vK * ( 3. - 2. * vK ) ), 1. ); }' });
  for (const h of heaps.values()) {
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(h.p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(h.n, 3)); g.setAttribute('tone', new THREE.Float32BufferAttribute(h.t, 2)); g.setIndex(h.i); const o = new THREE.Mesh(g, mat); o.castShadow = true; addTile(world, o, LITE ? 110 : 260);
    const d = new THREE.BufferGeometry(); d.setAttribute('position', new THREE.Float32BufferAttribute(h.d.filter((_, i) => i % 4 < 3), 3)); d.setAttribute('dark', new THREE.Float32BufferAttribute(h.d.filter((_, i) => i % 4 === 3), 1)); d.setIndex(h.di); const e = new THREE.Mesh(d, dark); addTile(world, e, 60); e.receiveShadow = false;
  }
}

export function buildLand({ renderer, world }) {
  GROUND.length = 0;
  // Small shadows of stones and ripples, and the shadows of the hills, are painted for one direction of the light. When the light has moved on they are painted anew, a little in every frame: strips of the hills, then layer after layer, each one melted in slowly
  const tex = paintGround(renderer), now = new THREE.Vector3(), done = new THREE.Vector3(), light = v => { if (LIGHT.sun) v.subVectors(LIGHT.sun.position, LIGHT.sun.target.position); if (v.x * v.x + v.z * v.z < 1e-6) v.fromArray(ENV.sunDir).setY(Math.max(ENV.sunDir[1], 0) + .2); return v.normalize(); };
  const whole = buildGround(world, landMaterial(world, tex, GROUND_PAINT, '', '', '', `uniform vec4 uTrod[ ${TROD.length} ];`, { uTrod })); bakeHeights(renderer, whole); whole.dispose(); const hills = bakePlaces(renderer); light(done); tex.all(done.toArray()); hills.all(done);
  STONEWORK.make = (paint, more, copy, pars, own) => landMaterial(world, tex, paint, more, copy, '', pars, own);
  const SOFT = LITE ? 4 : 6, LIT = [0, 1, 2, 3, 4, 5, STONY, HUMPS], jobs = [...Array.from({ length: STRIPS }, (_, k) => () => hills.strip(done, k, STRIPS)), ...Array.from({ length: SOFT }, (_, k) => () => hills.melt(1 / (SOFT - k))), ...LIT.flatMap(l => [() => tex.relight(l, done.toArray()), ...Array.from({ length: SOFT }, (_, k) => () => tex.melt(l, 1 / (SOFT - k)))])]; let next = jobs.length;
  every(() => { if (next < jobs.length) jobs[next++](); else if (light(now).dot(done) < .9992 || CROWNS.news) { CROWNS.news = false; done.copy(now); next = 0; } });
  const vedra = buildVedra(renderer, world, tex); buildStones(world, landMaterial(world, tex, STONE_PAINT, 'attribute vec2 tone; varying vec2 vTone;', ' vTone = tone;'));
  buildCliffs(world, landMaterial(world, tex, WALL_PAINT, 'attribute vec3 wall, along; varying vec3 vWall, vAlong;', ' vWall = wall; vAlong = along;', `
    transformed += vec3( along.z, .12, -along.x ) * mix( -.8, 1.15 + ( textureLod( uRelief, vec3( wall.xy / ${num(CRAG)}, ${CLIFFS}. ), 3. ).z * 2.6 - 1.3 ), wall.z );`));
  buildFaraway(world, tex);
  return { vedra, tex };      // tex: pictures of stone and cliffs, also for the rocks of the crossing
}
