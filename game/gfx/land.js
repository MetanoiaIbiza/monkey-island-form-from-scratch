// The land: ground, cliffs, Es Vedra and the sea stacks, loose rocks, dry-stone walls, and a map of all heights for the other files.
import * as THREE from '../lib/three.js';
import { solid } from './solid.js';
import { AREA, COAST, CLIFF, PATH, POOLS, TIDE, QPOS, TRACKS, WAYS, FIELDS, H, tab, fbm, noise2, sstep, lerp, seeded, distPath, onTrack, onWay, onOldLand, cleared, slopeAt, nearKey, nearBuild, scatter, inlet } from './terrain.js';
import { GROUND, LAND, LIGHT, LITE, ENV, GFX, GLSL_LAND, SCREEN_V, addTile, envUniforms, every, mirrored, noiseTex, screenPass } from './core.js';

/* ================= ground textures, painted by the graphics chip when the game starts ================= */
// Squares of 2.4 x 2.4 metres: rippled sand, trodden sand, dry soil with straw, path, limestone, dry seaweed. Then a cliff seen from the front (24 x 24) and the humps of the ground (13 x 13).
// relief: slope east, slope south, height, how much light of the low sun (or moon) arrives, with the small shadows (cliff: how open the place is). paint: colour (square root of linear light), a = 1 soil .. 0 stones, shells, straw
const TILE = 2.4, CRAG = 24, HUMP = 13, LAYERS = 8, SIZE = l => l === LAYERS - 1 ? HUMP : l === LAYERS - 2 ? CRAG : TILE, RANGE = l => l === LAYERS - 1 ? [-.10, .15] : l === LAYERS - 2 ? [-1.3, 1.3] : l === 4 ? [-.045, .045] : [-.014, .030];      // RANGE: lowest and highest point of a layer in metres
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
uniform int uLayer, uStep; uniform sampler2D uHeight; uniform vec3 uLight; uniform float uTile, uPx;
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
    h = -.013 + .016 * n + .028 * s.x + .0012 * g; c = mix( vec3( .20, .125, .07 ), mix( vec3( .23, .135, .07 ), vec3( .56, .40, .235 ), s.y * s.y ), smoothstep( 0., .5, s.x ) ) * ( .8 + .4 * g ); m = .0;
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
void main() {
  float h, m; vec3 c; layer( uLayer, vUv, h, c, m );
  if ( uStep == 0 ) { gl_FragColor = vec4( h, 0., 0., 1. ); return; }
  float e = texture2D( uHeight, vUv + vec2( uPx, 0. ) ).r, w = texture2D( uHeight, vUv - vec2( uPx, 0. ) ).r, s = texture2D( uHeight, vUv + vec2( 0., uPx ) ).r, n = texture2D( uHeight, vUv - vec2( 0., uPx ) ).r, dm = uTile * uPx; vec2 sl = vec2( e - w, s - n ) / ( 2. * dm );
  float hollow = 0., near_ = uLayer == ${LAYERS - 2} ? 5. : 3.;          // how deep this point lies between its neighbours
  for ( int k = 0; k < 8; k ++ ) { float a = float( k ) * .7854; vec2 o = vec2( cos( a ), sin( a ) ); hollow += max( 0., ( texture2D( uHeight, vUv + o * uPx * near_ ).r - h ) / ( near_ * dm ) ) + max( 0., ( texture2D( uHeight, vUv + o * uPx * near_ * 3. ).r - h ) / ( near_ * 3. * dm ) ); }
  float open_ = 1. / ( 1. + hollow * ( uLayer == ${LAYERS - 2} ? .11 : .16 ) );
  if ( uStep == 2 ) { gl_FragColor = vec4( uLayer == ${LAYERS - 1} ? c : sqrt( clamp( c * mix( 1., open_, .75 ), 0., 1. ) ), m ); return; }
  float side_ = max( length( uLight.xz ), .04 ), up = uLight.y / side_, sh = 1.; vec2 dir = uLight.xz / side_;   // walk towards the light: does anything stand in the way?
  for ( int k = 1; k <= 30; k ++ ) { float d = dm * 1.5 * pow( 1.14, float( k ) ); sh = min( sh, 1. - smoothstep( 0., .035 + .10 * d, ( texture2D( uHeight, vUv + dir * d / uTile ).r - h - d * up ) / d * .55 ) ); }
  float lit = max( 0., dot( normalize( vec3( -sl.x, 1., -sl.y ) ), uLight ) ) * sh / max( uLight.y, .06 ), lo = uLayer == ${LAYERS - 1} ? -.10 : uLayer == ${LAYERS - 2} ? -1.3 : uLayer == 4 ? -.045 : -.014, hi = uLayer == ${LAYERS - 1} ? .15 : uLayer == ${LAYERS - 2} ? 1.3 : uLayer == 4 ? .045 : .030;      // the same as RANGE
  gl_FragColor = vec4( .5 + sl * ( uLayer == ${LAYERS - 2} ? .25 : .4 ), ( h - lo ) / ( hi - lo ), uLayer == ${LAYERS - 2} ? open_ : lit * .4 );      // light: 1 (stored as .4) is what flat ground gets
}`;
function paintGround(renderer) {
  const N = LITE ? 512 : 1024, set = () => { const t = new THREE.WebGLArrayRenderTarget(N, N, LAYERS, { depthBuffer: false }); Object.assign(t.texture, { minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: true, anisotropy: LITE ? 4 : 8, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping }); return t; };      // the target makes its own texture and forgets filters given as options
  const relief = set(), paint = set(), raw = new THREE.WebGLRenderTarget(N, N, { type: THREE.HalfFloatType, format: THREE.RGBAFormat, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, depthBuffer: false });
  const mat = new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms: { uLayer: { value: 0 }, uStep: { value: 0 }, uHeight: { value: raw.texture }, uLight: { value: new THREE.Vector3() }, uTile: { value: TILE }, uPx: { value: 1 / N } }, vertexShader: SCREEN_V, fragmentShader: PAINT_F }), U = mat.uniforms;
  // one layer: first the heights, then relief with light and shadow, then the colours
  const layer = (l, light) => { U.uLayer.value = l; U.uTile.value = SIZE(l); U.uLight.value.fromArray(light); const pass = (step, target, at_) => { U.uStep.value = step; U.uHeight.value = step ? raw.texture : null; stamp(renderer, mat, target, at_); }; pass(0, raw, 0); if (l === LAYERS - 2) for (const [step, target] of [[1, relief], [2, paint]]) { pass(step, fresh, 0); stamp(renderer, soften, target, l); } else { pass(1, relief, l); pass(2, paint, l); } };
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
  return { relief: relief.texture, paint: paint.texture, all(light) { for (let l = 0; l < LAYERS; l++) layer(l, light); raw.dispose(); mat.dispose(); soften.dispose(); }, relight, melt(l, k) { melt(renderer, relief, l, k); } };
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
// sunMap: how much of the sun (or moon) gets past the hills. Its own small picture, because it changes during the day: worked out in strips, one per frame, then melted in
const LINES = list => list.flatMap(P => P.slice(1).map((p, i) => new THREE.Vector4(...P[i], ...p))), TROD = [...LINES(TRACKS), ...LINES(WAYS)], RUTS = LINES(TRACKS).length, sunMap = { value: null }, STRIPS = LITE ? 8 : 6;
const uTrod = { value: TROD };
function bakePlaces(renderer) {
  const target = () => new THREE.WebGLRenderTarget(...PICK, { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false }), rt = target(), sun = target(), fresh = target(); places.value = rt.texture; sunMap.value = sun.texture; fresh.scissorTest = true;
  const make = (uniforms, main) => screenPass(new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms: { uLand: LAND, ...uniforms }, vertexShader: SCREEN_V, fragmentShader: `
    uniform sampler2D uLand, uNoise; uniform vec3 uLight; uniform vec2 uPath[ ${PATH.length} ]; uniform vec4 uTrod[ ${TROD.length} ], uAcre[ ${FIELDS.length} ]; varying vec2 vUv;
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
  const past = make({ uLight: { value: new THREE.Vector3(0, 1, 0) } }, `
      float side_ = max( length( uLight.xz ), .04 ), up = uLight.y / side_, d = 2., sun = 1.; vec2 dir = uLight.xz / side_;
      for ( int k = 0; k < 46; k ++ ) { sun = min( sun, smoothstep( -.03, .05, ( h + .15 + d * up - high( p + dir * d ) ) / d ) ); d *= 1.1; }
      gl_FragColor = vec4( sun );`), melt = meltPass(fresh.texture, true);
  still.draw(renderer, rt); still.material.dispose();
  const strip = (light, k, n) => { const y = Math.floor(PICK[1] * k / n); past.material.uniforms.uLight.value.copy(light); fresh.scissor.set(0, y, PICK[0], Math.ceil(PICK[1] * (k + 1) / n) - y); past.draw(renderer, fresh); };
  return { strip, melt(k) { melt(renderer, sun, 0, k); }, all(light) { strip(light, 0, 1); melt(renderer, sun, 0, 1); } };
}

/* ================= ground ================= */
// Six materials (the layers above). For every pixel the two strongest are read and laid over each other by height, so stones and ripples stand out of the sand.
const GROUND_PARS = `
uniform sampler2DArray uRelief, uPaint; uniform sampler2D uPlaces, uSunMap; uniform float uSkyLight; varying vec3 vWN;
${GLSL_LAND}
vec3 gN = vec3( 0., 1., 0. ); float gSun = 0., gSeen = 0.;      // normal in the world | light of the sun on this point with all small shadows | 1 sun .. 0 shadow
vec2 cellRnd( vec2 p ) { vec3 q = fract( vec3( p.xyx ) * vec3( .1031, .1030, .0973 ) ); q += dot( q, q.yzx + 33.33 ); return fract( ( q.xx + q.yz ) * q.zy ); }
// rings of rain drops: slope of the water
vec2 rainRings( vec2 xz ) {
  vec2 s = vec2( 0. );
  for ( int k = 0; k < 2; k ++ ) { float sz = k == 0 ? 3.1 : 2.3; vec2 p = xz * sz + float( k ) * 17.3, c = floor( p ); vec2 r = cellRnd( mod( c, 211. ) ); float t = E_TIME * ( .8 + .35 * r.x ) + r.y * 7., n = mod( floor( t ), 89. ), age = fract( t ); vec2 o = fract( p ) - .5 - ( cellRnd( mod( c, 211. ) + n * 3.7 ) - .5 ) * .45;
    float d = length( o ), w = ( d - age * .34 ) * 34.; s += o / ( d + .02 ) * sin( w ) * exp( -w * w * .09 ) * ( 1. - age ) * smoothstep( .5, .4, d ); }
  return s * E_RAIN;
}
// how wet the sand is from the last waves: x thin film that mirrors the sky, y dark damp sand. Same waves as shoreReach, solved for the time since the water ran back
vec2 shoreWet( vec2 xz, float y, float rough_ ) {
  float top = ( .06 + .2 * E_WAVES ) * mix( 3.4, 1.9, E_WAVES ), q = clamp( y / top, 0., 1. ), k = sqrt( q ) * ( .79 + .21 * pow( q + 1e-4, .78 ) ), a = asin( clamp( 2. * k - 1., -1., 1. ) );
  float turn = mod( mod( E_TIME * .62, 6.2831853 ) + texture2D( uNoise, xz * .013 ).r * 11. - 3.1415927 + a, 6.2831853 ), film = turn > 3.1415927 + 2. * a ? 1. : exp( -turn * 1.15 );
  return vec2( film * smoothstep( top * 1.1, top * .92, y ), smoothstep( top * 1.08 + .15, top * 1.02 + .03, y + rough_ ) );
}
`;
const GROUND_PAINT = `
  vec2 xz = vWpos.xz, lu = ${at('xz')}; float far_ = distance( cameraPosition, vWpos ), y = vWpos.y;
  vec4 land = texture2D( uLand, lu ), place = texture2D( uPlaces, lu ), hr = texture( uRelief, vec3( xz / ${num(HUMP)}, ${LAYERS - 1}. ) ); vec3 hp = texture( uPaint, vec3( xz / ${num(HUMP)}, ${LAYERS - 1}. ) ).rgb * 2. - 1.;
  vec3 N0 = normalize( vWN ); vec2 uv = ( xz + hp.xy * .4 ) / ${num(TILE)};
  // who lies here? noise breaks up every border
  float way = place.x * 10. - 1.15 + hp.y * 1.3 + hp.z * .7, bare = place.y + hp.x * .42 + hp.z * .22, rk = smoothstep( .28, .78, bare ), r6 = rk * smoothstep( .74, .60, N0.y + hp.x * .09 + hp.z * .05 ), r4 = rk - r6, sand = smoothstep( .32, .62, land.z + hp.x * .45 ), walk = smoothstep( .45, -.45, way ), r3 = walk * mix( 1., smoothstep( .02, .34, hp.x + hp.z * .5 ), sand ) * ( 1. - rk ), rest = 1. - rk - r3, r2 = rest * ( 1. - sand ), rs = rest * sand;
  float calm_ = smoothstep( .12, .5, y ), rip = smoothstep( -.12, .10, hp.z + hp.y * .5 + .1 ) * calm_ * ( 1. - walk ), line = ( y - .43 - hp.y * .13 - hp.z * .05 ) / .045, r0 = rs * rip, r1 = rs - r0, r5 = max( r0, r1 ) * .98 * smoothstep( 1., .0, abs( line ) ) * smoothstep( -.30, .10, hp.x + hp.z * .5 ) * smoothstep( .9999, .9992, N0.y );      // seaweed: single threads that lie on the sand
  // side tracks: pale trodden earth, two ruts from the carts, stones and grass where nobody treads. Footways over the beach have no ruts
  float trod = 0., rutd = 0.; vec2 rut_ = vec2( 0. );
  if ( place.a < .72 ) {
    float dm = 9., cart = 0.; vec2 o = vec2( 0., 3. ); for ( int i = 0; i < ${TROD.length}; i ++ ) { vec4 a = uTrod[ i ]; vec2 v = a.zw - a.xy, q = xz - a.xy; q -= v * clamp( dot( q, v ) / dot( v, v ), 0., 1. ); float d = dot( q, q ); if ( d < dm ) { dm = d; o = q; cart = i < ${RUTS} ? 1. : 0.; } }
    float d = sqrt( dm ), e = d + hp.y * .42 + hp.z * .26 + ( .5 - hr.z ) * .34, w = d - .56 - hp.x * .07, r = exp( -w * w * 46. ) * cart * smoothstep( .1, .4, .6 + hp.z * .6 );
    trod = mix( smoothstep( 1.05, .20, e ) * .8, smoothstep( 1.50, .72, e ), cart ) * ( 1. - rk * .8 ); rutd = r * trod; rut_ = o / max( d, .05 ) * ( 2.9 * w * rutd );
    float gravel = trod * cart * smoothstep( .15, .5, hp.x + hp.z * .4 + .9 * smoothstep( .75, 1.2, d ) - .4 * r ); r0 *= 1. - trod; r2 *= 1. - trod; r3 *= 1. - trod; r5 *= 1. - trod; r1 = max( r1 * ( 1. - trod ), trod * ( 1. - gravel * .9 ) ); r3 += gravel * .9;
  }
  float acre = smoothstep( .86, .98, place.x ), plough = sin( ( xz.y + hp.x * .3 ) * 8.6 ); if ( acre > 0. ) rut_.y += cos( ( xz.y + hp.x * .3 ) * 8.6 ) * .30 * acre * smoothstep( 60., 22., far_ );      // furrows
  float wa = r0, wb = 0., wc = 0., la = 0., lb = 1.;
  #define TAKE( W, I ) if ( W > wa ) { wc = wb; wb = wa; lb = la; wa = W; la = I; } else if ( W > wb ) { wc = wb; wb = W; lb = I; } else wc = max( wc, W );
  TAKE( r1, 1. ) TAKE( r2, 2. ) TAKE( r3, 3. ) TAKE( r4, 4. ) TAKE( r5, 5. ) TAKE( r6, 6. )
  wa -= wc; wb -= wc;                                                      // the third one never shows, so nothing jumps where the order changes
  // cliffs are painted from the side, everything else from above
  float calmer = ( .8 + .7 * smoothstep( 15., 90., far_ ) ) / ${num(TILE)};      // near: a little crisper than usual, far away the fine patterns melt sooner, so they do not glitter
  vec3 px = dFdx( vWpos ), py = dFdy( vWpos ); bool east = abs( N0.x ) + hp.x * .3 > abs( N0.z ); vec2 us = ( east ? vWpos.zy : vWpos.xy ) / ${num(CRAG)}, sx = ( east ? px.zy : px.xy ) / ${num(CRAG)}, sy = ( east ? py.zy : py.xy ) / ${num(CRAG)}, ux = px.xz * calmer, uy = py.xz * calmer;
  bool as = la > 5.5; vec4 rl = textureGrad( uRelief, vec3( as ? us : uv, la ), as ? sx : ux, as ? sy : uy ), pt = textureGrad( uPaint, vec3( as ? us : uv, la ), as ? sx : ux, as ? sy : uy ); float crag = as ? 1. : 0.;
  #if LAND_Q > 0
    bool bs = lb > 5.5; vec4 rb = textureGrad( uRelief, vec3( bs ? us : uv, lb ), bs ? sx : ux, bs ? sy : uy ), pb = textureGrad( uPaint, vec3( bs ? us : uv, lb ), bs ? sx : ux, bs ? sy : uy ); float mild = mix( .15, .6, smoothstep( 15., 70., far_ ) ), over = smoothstep( -mild, mild, ( rb.z - rl.z ) * 1.5 + ( wb / max( wa + wb, 1e-3 ) - .5 ) * 3. ); rl = mix( rl, rb, over ); pt = mix( pt, pb, over ); crag = mix( crag, bs ? 1. : 0., over );
  #endif
  vec3 col = pt.rgb * pt.rgb; vec2 sl = ( rl.xy - .5 ) * mix( 2.5, 4., crag ), hs = ( hr.xy - .5 ) * 2.5; float soft_ = mix( .25, 1., max( calm_, 1. - rs ) ), hump = ( .30 + .7 * max( r2, max( rk, smoothstep( 20., 75., far_ ) * .7 ) ) ) * soft_ * ( 1. - crag ); sl *= soft_; bool wall_ = crag + hp.z * .3 > .5;
  if ( wall_ && far_ < 34. ) { float k = smoothstep( 34., 8., far_ ); vec3 g = vec3( us * ${num(CRAG / 3.1)}, 4. ); vec2 gx = sx * ${num(CRAG / 3.1)}, gy = sy * ${num(CRAG / 3.1)}; vec4 gd = textureGrad( uPaint, g, gx, gy ); sl += ( textureGrad( uRelief, g, gx, gy ).xy - .5 ) * 1.7 * k; col *= mix( vec3( 1. ), gd.rgb * gd.rgb * 2.6 + .06, .75 * k ); }      // from near by: the grain of the stone, as on the second skin of the cliffs
  #if LAND_Q > 0
    // bare rock stands a hand higher than the soil around it
    { float e = .16 * smoothstep( .18, .62, bare ); vec3 a1 = cross( py, N0 ), a2 = cross( N0, px ); float det = dot( px, a1 ); vec3 bent = normalize( abs( det ) * N0 - sign( det ) * ( dFdx( e ) * a1 + dFdy( e ) * a2 ) ); N0 = normalize( mix( N0, bent, .85 * smoothstep( 40., 15., far_ ) ) ); }
  #endif
  gN = wall_ ? normalize( N0 - ( east ? vec3( 0., sl.y, sl.x ) : vec3( sl, 0. ) ) * 1.15 ) : normalize( N0 - vec3( sl.x + hs.x * hump + rut_.x, 0., sl.y + hs.y * hump + rut_.y ) * N0.y );
  // light of the low sun: painted for flat ground, bent for slopes
  { vec3 S = inverseTransformDirection( directionalLights[ 0 ].direction, viewMatrix ); float f = max( S.y, .05 ), c = max( dot( N0, S ), 0. ), q = mix( 1., rl.a * 2.5, soft_ ) * mix( 1., hr.a * 2.5, hump ) * ( 1. - clamp( dot( rut_, S.xz ) / max( f, .14 ), -.8, .72 ) ), past_ = texture2D( uSunMap, lu ).r;
    gSun = ( c < f ? c * q : f * q + ( c - f ) * clamp( 1. - dot( sl + hs * hump, S.xz ) / ( c + .3 ), .25, 1.7 ) ) * past_; if ( wall_ ) { vec3 F = cross( px, py ); F *= sign( dot( F, cameraPosition - vWpos ) ) / max( length( F ), 1e-9 ); gSun = max( dot( gN, S ), 0. ) * min( rl.a * 1.35, 1. ) * mix( .4, 1., past_ ) * smoothstep( .04, .28, min( dot( N0, S ), dot( F, S ) ) ); } }      // a wall the sun only brushes stays in shade: there the shadow map would draw stripes
  place.z = mix( crag * .38, 1., place.z );                                  // light from the ground opposite reaches into narrow places
  // large variation of colour. Cliffs: broad beds, some pale, some rusty
  if ( wall_ ) { float t = texture2D( uNoise, vec2( y * .055 + hp.x * .05 + xz.x * .004, .37 + xz.y * .003 ) ).r, t2 = texture2D( uNoise, vec2( y * .17 + hp.y * .04, xz.x * .006 ) ).r; col *= .62 + .85 * t; col = mix( col, col * vec3( 1.22, .82, .56 ), smoothstep( .50, .66, t2 ) * .8 ); col *= vec3( .92 ) + .16 * hp.y; }
  col *= mix( vec3( 1. ), mix( vec3( 1.06, .97, .86 ), vec3( .93, 1.01, 1.08 ), .5 + .5 * hp.z ) * ( 1. + .22 * hp.x ), .8 );
  col = mix( col, col * vec3( 1.12, .84, .66 ), r2 * smoothstep( .0, .5, hp.y + hp.z * .4 ) * .6 );                       // red earth shines through the dry soil
  if ( trod > .0 ) { col = mix( col, mix( vec3( .50, .385, .245 ), vec3( .80, .66, .455 ), clamp( rl.z * .8 + hp.x * .30 + .15, 0., 1. ) ), trod * mix( .62, .34, sand ) ) * ( 1. - .30 * rutd ) * ( 1. - .10 * trod * sand ); }
  if ( acre > 0. ) { col = mix( col, mix( vec3( .285, .140, .072 ), vec3( .52, .305, .165 ), clamp( rl.z * .75 + hp.y * .22 + .16 * plough + .10, 0., 1. ) ), .82 * acre ); col = mix( col, vec3( .64, .50, .27 ), acre * .42 * smoothstep( .35, .95, plough ) * smoothstep( .0, .4, hp.z + hp.x * .5 + .1 ) ); }      // red earth, a little stubble on the ridges
  { float g = land.y * ( 1. - r3 ) * ( 1. - rk ) * ( 1. - trod ) * ( 1. - .85 * acre ), veg = g * smoothstep( 14., 46., far_ ); col = mix( col, col * vec3( .86, .92, .62 ), g * .5 ); col = mix( col, mix( vec3( .15, .165, .055 ), vec3( .42, .345, .13 ), clamp( .5 + hp.x * .7 + hp.z * .5, 0., 1. ) ) * ( .55 + .9 * rl.z ), veg * .7 ); }   // far away the plants are no longer drawn: the ground takes on their colour
  float water = 0., film = 0., damp = E_WET, up = ( rl.z - .4 ) * .05, deep_ = 0.;
  if ( land.z > .05 && y < 1.2 ) { vec2 w = shoreWet( xz, y, hp.x * .05 + up * .8 ); film = w.x * smoothstep( .3, .7, land.z ); damp = max( damp, w.y * smoothstep( .2, .6, land.z ) ); }
  if ( E_PUDDLE > .01 && y > .3 && far_ < 34. ) { float level_ = land.w * 1.15 + ( .45 - hr.z ) * .9 - 1.42 + .72 * E_PUDDLE - rs * .12 + rutd * .55, dep = level_ * .16 - up * ( 1. - .75 * rs ) - 9. * max( .975 - N0.y, 0. ); water = smoothstep( -.003, .015, dep ) * smoothstep( 34., 17., far_ ); deep_ = smoothstep( .0, .05, dep ) * smoothstep( 34., 17., far_ ); float rim = smoothstep( -.030, .0, dep ) * smoothstep( .012, .0, dep ); damp = max( damp, smoothstep( -.045, .0, dep ) * E_PUDDLE ); col *= 1. - .38 * rim; }
  col *= mix( vec3( 1. ), vec3( .50, .455, .43 ) + .12 * col, damp ); col = mix( col, col * mix( vec3( .74, .72, .70 ), vec3( .47, .45, .43 ), deep_ ), max( water, film * .5 ) );
  diffuseColor.rgb = col;
`;
const GROUND_LIGHT = `
  { vec3 V = normalize( cameraPosition - vWpos ); float open_ = place.z * mix( .72, 1., smoothstep( .0, .45, rl.z ) ), touch = envContact( vWpos, N0 );
    vec3 air = E_TOP * ( .26 + .54 * gN.y ) + E_MID * .18 + E_LOW * ( .046 - .034 * gN.y ) + E_HOR * ( .024 - .021 * gN.y ) + E_SUNCOL * E_SUNVIS * max( .035 - .011 * gN.y + .05 * dot( gN.xz, E_SUNDIR.xz ), 0. );
    air = mix( air, dot( air, vec3( .30, .45, .25 ) ) * vec3( 1.10, 1., .90 ), .58 );      // shade is cool, but the ground keeps its own colour
     reflectedLight.indirectDiffuse += air * uSkyLight * diffuseColor.rgb; reflectedLight.indirectDiffuse *= open_ * touch; reflectedLight.directDiffuse *= .3 + .7 * touch;
    float gloss = max( max( water, film ), damp * ( .30 + .35 * E_RAIN ) );
    if ( gloss > .01 ) {
      float flat_ = max( water, film ); vec2 ring = flat_ > .01 && E_RAIN > .01 && far_ < 30. ? rainRings( xz ) * .22 : vec2( 0. ); vec4 air_ = texture2D( uNoise, xz * .21 + E_WINDT * vec2( .013, .009 ) ); vec3 n = normalize( mix( mix( gN, normalize( vWN ), .25 + .65 * smoothstep( 3., 16., far_ ) ), vec3( ring.x + ( air_.r - .5 ) * .09, 1., ring.y + ( air_.g - .5 ) * .09 ), flat_ ) ), R = reflect( -V, n ); R.y = abs( R.y ) + mix( .22, .01, flat_ ); R = normalize( R );
      float nv = 1. - max( dot( V, n ), 0. ), fr = mix( .035 + .8 * nv * nv * nv * nv, .075 + .90 * nv * nv * nv, flat_ ), s = dot( R, E_SUNDIR ), m = dot( R, E_MOONDIR );
      vec3 sky = envSky( R ); if ( water > .01 ) { float c_ = texture2D( uNoise, ( xz * .035 + R.xz / ( R.y + .25 ) ) * .31 + E_WINDT * .0011 ).r; sky = mix( sky, mix( E_CLOUDDARK, E_CLOUDLIT, smoothstep( .4, .75, c_ ) ), smoothstep( .40, .62, c_ + .22 * E_COVER ) * .42 ); }      // clouds in the puddles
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
  m.customProgramCacheKey = () => pars + GROUND_PARS + paint + GROUND_LIGHT + copy + move; if (!more) GFX.on(l => { const q = l > 0 ? 1 : 0; if (m.defines.LAND_Q !== q) { m.defines.LAND_Q = q; m.needsUpdate = true; } });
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
// The smugglers' cove needs smaller cells than the rest: its walls are steep and stand close together. The cells in this window (x from, to, z from, to) are cut into CUT x CUT. On the rim of the window the points lie on the edges of the large cells, so there is no gap
const COVE = [103, 141, -27, 11], CUT = LITE ? 3 : 2;
function buildGround(world, mat) {
  const X = gridLine(GX), Z = gridLine(GZ), nx = X.length, nz = Z.length, first = (A, v) => A.findIndex(a => a > v) - 1, wi = first(X, COVE[0]), wn = first(X, COVE[1]) + 1 - wi, wj = first(Z, COVE[2]), wm = first(Z, COVE[3]) + 1 - wj, ww = wn * CUT + 1, wh = wm * CUT + 1, size = (nx * nz + ww * wh) * 3;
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
  for (let j = 0; j < wh; j++) for (let i = 0; i < ww; i++) {
    const k = (nx * nz + j * ww + i) * 3, u = Math.min(wn - 1, i / CUT | 0), v = Math.min(wm - 1, j / CUT | 0), f = i / CUT - u, g = j / CUT - v, a = ((wj + v) * nx + wi + u) * 3, b = a + nx * 3, mid = (T, o) => lerp(lerp(T[a + o], T[a + 3 + o], f), lerp(T[b + o], T[b + 3 + o], f), g);
    for (let o = 0; o < 3; o++) { P[k + o] = mid(P, o); N[k + o] = mid(N, o); M[k + o] = mid(M, o); } if (!i || !j || i === ww - 1 || j === wh - 1) continue;
    const x = P[k], z = P[k + 2], e = .45, gx = (under(x + e, z) - under(x - e, z)) / (2 * e), gz = (under(x, z + e) - under(x, z - e)) / (2 * e), ny = 1 / Math.hypot(gx, 1, gz); P[k + 1] = under(x, z); N[k] = -gx * ny; N[k + 1] = ny; N[k + 2] = -gz * ny; look(k, ny);
  }
  const I = [], split = (a, b, c, d, out) => Math.abs(P[a * 3 + 1] - P[d * 3 + 1]) < Math.abs(P[b * 3 + 1] - P[c * 3 + 1]) ? out.push(a, c, d, a, d, b) : out.push(a, c, b, b, c, d);
  const quad = (i, j, out) => { const u = i - wi, v = j - wj; if (u < 0 || v < 0 || u >= wn || v >= wm) { const a = j * nx + i; split(a, a + 1, a + nx, a + nx + 1, out); } else for (let q = 0; q < CUT * CUT; q++) { const a = nx * nz + (v * CUT + (q / CUT | 0)) * ww + u * CUT + q % CUT; split(a, a + 1, a + ww, a + ww + 1, out); } };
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
  vec2 xz = vWpos.xz, lu = ${at('xz')}; float far_ = distance( cameraPosition, vWpos ), y = vWpos.y, near_ = smoothstep( 34., 8., far_ ); vec4 land = texture2D( uLand, lu ), place = texture2D( uPlaces, lu );
  vec4 rl = texture( uRelief, vec3( vWall.xy / ${num(CRAG)}, ${LAYERS - 2}. ) ), pt = texture( uPaint, vec3( vWall.xy / ${num(CRAG)}, ${LAYERS - 2}. ) ), rd = texture( uRelief, vec3( vWall.xy / 3.1, 4. ) ), pd = texture( uPaint, vec3( vWall.xy / 3.1, 4. ) );
  vec3 N0 = normalize( vWN ), T = normalize( vAlong ), B = normalize( cross( T, N0 ) ), col = pt.rgb * pt.rgb; B *= sign( B.y + 1e-4 ); vec2 sl = ( rl.xy - .5 ) * 4. + ( rd.xy - .5 ) * 1.7 * near_; col *= mix( vec3( 1. ), pd.rgb * pd.rgb * 2.6 + .06, .75 * near_ ); gN = normalize( N0 - T * sl.x - B * sl.y );
  // broad beds of paler and redder stone, higher than one picture, so nothing repeats
  float t1 = texture2D( uNoise, vec2( y * .021 + vWall.x * .0016, .37 + vWall.x * .0009 ) ).r, t2 = texture2D( uNoise, vWall.xy * vec2( .009, .031 ) ).r; col *= .74 + .55 * t1; col = mix( col, col * vec3( 1.20, .84, .60 ), smoothstep( .48, .66, t2 ) * .75 );
  place.z = mix( .55, 1., place.z ) * mix( .35, 1., rl.a * rl.a ); vec3 S = inverseTransformDirection( directionalLights[ 0 ].direction, viewMatrix ); gSun = max( dot( gN, S ), 0. ) * smoothstep( .25, .8, rl.a ) * mix( smoothstep( -.05, .3, dot( N0, S ) ), 1., .25 );
  // the sea keeps the foot dark and green, above it a pale line of salt
  float tide = y + ( rl.z - .5 ) * 1.2, sea = smoothstep( 2., .2, land.x ), water = 0., film = 0., damp = max( E_WET * .85, sea * smoothstep( 1.15 + 1.5 * E_WAVES, .45 + .6 * E_WAVES, tide ) ); col = mix( col, col * vec3( .72, .80, .52 ), sea * smoothstep( .8, .1, tide ) );
  col = mix( col, vec3( .66, .63, .57 ), sea * smoothstep( .5, .0, abs( tide - 1.9 - 1.4 * E_WAVES ) ) * .35 ); col *= mix( vec3( 1. ), vec3( .46, .43, .42 ), damp ); diffuseColor.rgb = col;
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
      for (let j = 0; j <= rows; j++) { const p = L * j / rows; let k = 1; while (k < len.length - 1 && len[k] < p) k++; const f = (p - len[k - 1]) / (len[k] - len[k - 1] || 1), r = (a + k - 1 + f) * .5 - 10, dy = h[a + k] - h[a + k - 1], n = Math.hypot(.5, dy); col.push([x + d[0] * r, lerp(h[a + k - 1], h[a + k], f), z + d[1] * r, -d[0] * dy / n, .5 / n, -d[1] * dy / n, Math.min(p, L - p), p < L / 2]); }
      const go = (c - 20) * .5 * .5; cols.push({ col, s, d, w: sstep(1.0, 1.7, top) * sstep(4, 7, distPath(x, z)) * sstep(2.4, 5, Math.hypot(x - QPOS.ochre[0], z - QPOS.ochre[1])) }); const nx = x + d[0] * go + d[1] * step, nz = z + d[1] * go - d[0] * step; s += Math.hypot(nx - x, nz - z); x = nx; z = nz; if (x < AREA.x0 + 1 || x > AREA.x1 - 1) break;
    }
    const P = [], N = [], W = [], A = [], I = [], S = cols[cols.length - 1].s;
    cols.forEach((c, i) => c.col.forEach((v, j) => { P.push(v[0], v[1], v[2]); N.push(v[3], v[4], v[5]); W.push(c.s, v[1], c.w * sstep(0, v[7] ? foot : 1.8, v[6]) * sstep(0, 5, Math.min(c.s, S - c.s) + (c.s < 5 && i < 4 && x < 0 && cols[0].s === 0 && v[0] < -340 ? 9 : 0))); A.push(c.d[1], 0, -c.d[0]); if (i && j) { const e = i * (rows + 1) + j, f = e - 1, g = e - rows - 1, k = g - 1; I.push(k, g, f, f, g, e); } }));
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('wall', new THREE.Float32BufferAttribute(W, 3)); g.setAttribute('along', new THREE.Float32BufferAttribute(A, 3)); g.setIndex(I); addTile(world, new THREE.Mesh(g, mat), 500);
  }
}

/* ================= Es Vedra, Es Vedranell and the sea stacks ================= */
// They are only ever seen from the island, so each one is a relief: the outline against the sky (line), and in front of it a wall with beds, ledges, gullies and joints.
// The wall is worked out once at the start by the graphics chip: first the shape, then normals with light and shadow, then the colours. No download, no work per frame.
// at: place, turn, line: outline [x, height], deep: size of the relief, teeth: how jagged the crest is, part: place in the common picture [x, y, w, h] of 1024
// arms: ridges that run down to the sea [x at the crest, height there, x half way, x at the foot, how far the foot comes forward, slope to the left, slope to the right]. Their left sides look to the sun, their right sides lie in shadow
const ISLANDS = [
  { at: [-30, -485], turn: .12, deep: 66, seed: 3, teeth: 7, part: [0, 0, 1024, 720], grid: LITE ? [112, 46] : [180, 74], cave: [13, 17, 8], arms: [[-3, 157, 10, 30, 62, .85, 1.5], [-47, 104, -56, -50, 44, .75, 1.3], [43, 108, 60, 76, 40, 1.1, 1.3], [-21, 128, -12, -14, 46, .9, 1.3], [-80, 34, -86, -88, 26, .8, 1.2], [26, 122, 40, 52, 40, 1, 1.5]], line: [[-112, 0], [-104, 3], [-95, 5], [-89, 13], [-82, 18], [-78, 33], [-70, 39], [-66, 53], [-60, 60], [-57, 78], [-50, 87], [-47, 103], [-41, 107], [-37, 112], [-31, 116], [-28, 128], [-21, 126], [-17, 131], [-13, 142], [-9, 144], [-6, 154], [-3, 157], [0, 150], [3, 150], [6, 139], [9, 141], [13, 144], [16, 136], [19, 135], [22, 124], [27, 120], [32, 123], [37, 120], [40, 106], [46, 100], [49, 87], [55, 80], [58, 66], [66, 60], [70, 44], [76, 37], [80, 19], [87, 13], [94, 6], [104, 3], [112, 0]] },
  { at: [91, -444], turn: -.25, deep: 24, seed: 8, teeth: 4, part: [0, 728, 1024, 192], grid: LITE ? [76, 13] : [130, 24], arms: [[-28, 39, -34, -38, 18, .8, 1.3], [-1, 39, 4, 8, 22, .8, 1.4], [28, 30, 34, 40, 16, .9, 1.4], [-58, 9, -62, -66, 10, .6, 1], [52, 10, 58, 64, 10, .8, 1.2]], line: [[-98, 0], [-84, 4], [-66, 6], [-58, 9], [-52, 15], [-46, 22], [-40, 26], [-34, 34], [-28, 39], [-22, 37], [-15, 31], [-8, 35], [-1, 39], [7, 37], [14, 33], [20, 28], [28, 30], [34, 26], [42, 23], [48, 15], [56, 8], [70, 6], [86, 4], [98, 0]] },
  { at: [-150, -455], turn: .2, deep: 10, seed: 21, teeth: 2, part: [0, 928, 336, 92], grid: [18, 9], arms: [[-2, 16, -1, 2, 8, .9, 1.4]], line: [[-16, 0], [-12, 3], [-8, 5], [-5, 12], [-2, 16], [1, 14], [4, 15], [7, 8], [10, 5], [16, 0]] },
  { at: [95, -470], turn: -.1, deep: 8, seed: 34, teeth: 1.5, part: [344, 928, 336, 92], grid: [16, 7], arms: [[-2, 10, -1, 0, 6, .9, 1.3]], line: [[-14, 0], [-9, 3], [-5, 8], [-2, 10], [1, 6], [4, 7], [7, 4], [14, 0]] },
  { at: [-125, -440], turn: .3, deep: 8, seed: 55, teeth: 1.5, part: [688, 928, 336, 92], grid: [16, 7], arms: [[0, 7, 1, 2, 6, .9, 1.3]], line: [[-14, 0], [-8, 2], [-4, 5], [0, 7], [3, 6], [7, 3], [14, 0]] }
];
const FOOT = -3, RIDGE = 512;                                                              // the relief starts below the sea, the outline is stored in 512 steps
const ROCK_F = NOISE_F + `
uniform sampler2D uLine, uShape, uFace; uniform vec4 uIsle, uPart, uCave, uArm[ 12 ]; uniform float uRow; uniform int uStep; uniform vec3 uSunAt; varying vec2 vUv;      // uIsle: x left, x right, depth, number for the noise
float n2( vec2 p, int s ) { return gn( p / 4096. + .5, 4096, s ); }
float f2( vec2 p, int s ) { return n2( p, s ) * .55 + n2( p * 2.03 + 7.7, s + 1 ) * .28 + n2( p * 4.1 + 3.1, s + 2 ) * .17; }
vec4 blk( vec2 p, int s, float tilt ) { return blocks( p / 4096. + .5, 4096, s, .9, tilt ); }
float line( float x ) { float t = clamp( ( x - uIsle.x ) / ( uIsle.y - uIsle.x ), 0., 1. ) * ${RIDGE - 1}., i = floor( t ); return mix( texelFetch( uLine, ivec2( int( i ), int( uRow ) ), 0 ).r, texelFetch( uLine, ivec2( min( int( i ) + 1, ${RIDGE - 1} ), int( uRow ) ), 0 ).r, t - i ); }
// the plain form the relief is laid on: the ridges and the gullies between them
float wall( float x, float y, float v ) {
  float w = 0.; for ( int i = 0; i < 6; i ++ ) { vec4 a = uArm[ i * 2 ], b = uArm[ i * 2 + 1 ]; if ( b.x <= 0. ) break; float t = clamp( 1. - y / a.y, .0001, 1. ), d = x - mix( mix( a.x, a.z, t ), mix( a.z, a.w, t ), t ) - uIsle.z * .045 * sin( y * 5. / uIsle.z + float( i ) * 2.1 ) * t; w = max( w, b.x * pow( t, .85 ) - ( d < 0. ? - d * b.y : d * b.z ) ); }
  return w * ( 1. - v * v * v * v );
}
// folded like paper: flat sides, sharp edges and sharp gullies, -1 .. 1
float fold( float x, int s ) { float i = floor( x ), f = x - i; int n = int( i ) + 4000; float a = .35 + .65 * r1( pcg( uint( n + s * 977 ) ) ), b = .35 + .65 * r1( pcg( uint( n + 1 + s * 977 ) ) ), c = .28 + .44 * r1( pcg( uint( n * 3 + s * 131 ) ) ); f = f < c ? f / c * .5 : .5 + ( f - c ) / ( 1. - c ) * .5; return ( n & 1 ) == 0 ? mix( a, -b, f ) : mix( -a, b, f ); }
// beds of stone lean to one side, are not equally thick, and faults have moved them. x: place in the bed 0 .. 1, y: its own number 0 .. 1, z: height across the beds, w: counter
vec4 bed( vec2 p, int s, float k ) {
  float fi = p.x / ( 41. * k ) + .35 * n2( vec2( p.y / ( 60. * k ), 9.1 ), s + 17 ), fault = r1( pcg( uint( int( floor( fi ) ) + 300 + s * 7 ) ) ) - .5;
  float d = p.y + .27 * p.x + 11. * k * fault + 5. * k * n2( p / ( 64. * k ), s + 6 ) + .8 * k * n2( p / ( 9. * k ), s + 7 ), b = d / ( 17. * k ) + .33 * n2( vec2( d / ( 33. * k ), 1.5 ), s + 8 ), i = floor( b ); return vec4( b - i, r1( pcg( uint( int( i ) + 700 + s * 31 ) ) ), d, i );
}
float cave( vec2 p, int s ) { if ( uCave.z <= 0. ) return 0.; float y = clamp( p.y / uCave.y, 0., 1. ), x = p.x - uCave.x - 3.4 * y * y + 1.5 * n2( p / 5.2, s + 30 ) + .7 * n2( p / 1.9, s + 31 ), w = uCave.z * pow( max( 1. - y, 0. ), .62 ) * ( 1. + .22 * y ); return smoothstep( w + .7, w - .7, abs( x ) ) * step( p.y, uCave.y ); }      // a tall leaning cleft
void shape( vec2 p, float R, float v, out float z, out float ledge, out float crack ) {
  int s = int( uIsle.w ); float k = mix( .30, 1., clamp( uIsle.z / 66., .1, 1. ) ), env = smoothstep( 0., .12, 1. - v );   // the crest itself stays where the outline is
  vec4 b = bed( p, s, k ); float f = b.x, rb = b.y, d = b.z, here = clamp( .8 + 1.1 * n2( vec2( p.x / ( 27. * k ), b.w * 3.7 ), s + 9 ), .05, 1.4 );
  // a steep wall, then a ledge, again and again
  float cut = .50 + .24 * rb, set = smoothstep( cut, 1., f ), step_ = 17. * k * .52 * ( .45 + .75 * rb ) * here; z = env * ( step_ * ( f - set ) - 1.5 * k * here * smoothstep( .14, .0, f ) );
  float b2 = d / ( 3.9 * k ) + .5 * n2( p / ( 21. * k ), s + 10 ), f2_ = fract( b2 ); z += env * 1.1 * k * ( f2_ - smoothstep( .6, 1., f2_ ) ) * clamp( .4 + 1.2 * n2( p / ( 17. * k ), s + 11 ), 0., 1. );
  ledge = smoothstep( cut, cut + .14, f ) * clamp( here, 0., 1. );
  // smaller buttresses and gullies. Some faces are smooth, others broken, and every bed breaks a little differently
  float fan = p.x / k * ( 1. + .25 * v ) + 9. * n2( p / ( 58. * k ), s ) + ( rb - .5 ) * 3.4, side = 1. - .6 * ledge, wild = clamp( .55 + 1.25 * n2( p / ( 40. * k ), s + 18 ), .08, 1.25 );
  z += env * k * ( 4.6 * wild * fold( fan / 23. + .3 * n2( p / ( 30. * k ), s + 1 ), s + 1 ) + 3.0 * side * wild * fold( fan / 9.3 + .3 * n2( p / ( 13. * k ), s + 3 ) + rb * 3., s + 2 ) + 1.15 * side * fold( fan / 3.3 + rb * 7. + .2 * n2( p / ( 5. * k ), s + 4 ), s + 3 ) );
  float g1 = pow( max( 1. - abs( n2( vec2( fan / 31. + 5., p.y / ( 120. * k ) ), s + 4 ) ) * 1.5, 0. ), 6. ) * smoothstep( .1, .5, wild ); z -= env * k * 6. * g1;
  // joints: blocks with flat faces
  vec4 a = blk( vec2( fan / 10.5, d / ( 15. * k ) ), s + 12, 1.5 ), c = blk( vec2( fan / 3.9 + 4., d / ( 5.2 * k ) ), s + 13, 1.6 ); float j1 = smoothstep( .09, .0, a.y ), j2 = smoothstep( .10, .0, c.y ), open_ = smoothstep( -.2, .3, n2( p / ( 12. * k ), s + 22 ) );
  z += ( .25 + .75 * env ) * k * ( 3.0 * a.x + 1.35 * c.x ) * side - k * ( .8 * j1 + .3 * j2 ) * open_; z += .45 * k * f2( p / ( 3.1 * k ), s + 14 );
  crack = clamp( ( j1 * .6 + j2 * .3 ) * open_ + g1 * .5 + .8 * smoothstep( .10, .0, f ) * min( here, 1. ), 0., 1. );
  // slopes of fallen stones above the sea cliffs, then the foot itself: hollowed out by the waves
  float heap = clamp( .5 + 1.5 * n2( vec2( p.x / ( 30. * k ), 4.4 ), s + 19 ), 0., 1. ), up = 1. - smoothstep( 7. * k, ( 16. + 24. * heap ) * k, p.y ); z += 15. * k * up * ( .35 + .65 * heap );
  float low = smoothstep( 8. * k, 0., p.y ); z += low * k * ( 5. * max( blk( p / ( 6. * k ), s + 15, 1.6 ).x + .15, 0. ) - 2.2 * smoothstep( 3., .5, p.y ) );
  float in_ = cave( p, s ); z -= in_ * 16.; crack = max( crack, in_ ); ledge *= 1. - in_;
}
vec3 place( vec2 uv ) { uv = clamp( uv, vec2( .001 ), vec2( .999 ) ); float x = mix( uIsle.x, uIsle.y, uv.x ), y = ${FOOT}. + uv.y * ( line( x ) - ${FOOT}. ); return vec3( x, y, wall( x, y, uv.y ) + texture2D( uShape, uPart.xy + uv * uPart.zw ).r ); }
vec3 rough( vec2 uv ) { float x = mix( uIsle.x, uIsle.y, uv.x ); return vec3( x, ${FOOT}. + uv.y * ( line( x ) - ${FOOT}. ), texture2D( uShape, uPart.xy + uv * uPart.zw ).b ); }      // quicker, for looking around
vec2 back( vec2 p ) { return vec2( ( p.x - uIsle.x ) / ( uIsle.y - uIsle.x ), ( p.y - ${FOOT}. ) / ( line( p.x ) - ${FOOT}. ) ); }
void main() {
  if ( uStep == 0 ) { float x = mix( uIsle.x, uIsle.y, vUv.x ), R = line( x ), y = ${FOOT}. + vUv.y * ( R - ${FOOT}. ), z, l, c; shape( vec2( x, y ), R, vUv.y, z, l, c ); gl_FragColor = vec4( z, l, z + wall( x, y, vUv.y ), c ); return; }
  vec3 p = place( vUv ); vec2 e = vec2( 1. / ( uPart.z * 1024. ), 1. / ( uPart.w * 1024. ) );
  if ( uStep == 1 ) {
    vec3 n = normalize( cross( place( vUv + vec2( e.x, 0. ) ) - place( vUv - vec2( e.x, 0. ) ), place( vUv + vec2( 0., e.y ) ) - place( vUv - vec2( 0., e.y ) ) ) ); float shut = 0., k_ = mix( .3, 1., clamp( uIsle.z / 66., .1, 1. ) );
    for ( int k = 0; k < 30; k ++ ) { float a = float( k ) * 2.39996, r = ( .8 + 1.05 * float( k ) ) * k_; vec2 q = p.xy + vec2( cos( a ), sin( a ) ) * r, t = back( q ); if ( t.y > .995 || t.x < .002 || t.x > .998 || q.y < 0. ) continue; vec3 d = rough( t ) - p; float l = length( d ); shut += max( dot( n, d ) / l - .06, 0. ) / ( 1. + l * .035 ); }
    float sun = 1., s = .7; for ( int k = 0; k < 44; k ++ ) { vec3 q = p + n * .5 + uSunAt * s; vec2 t = back( q.xy ); if ( t.y < .995 && t.x > .002 && t.x < .998 ) sun = min( sun, smoothstep( -.10, .06, ( q.z - rough( t ).z ) / s ) ); s *= 1.115; }
    gl_FragColor = vec4( n.xy * .5 + .5, clamp( 1. - shut * .155, 0., 1. ), sun ); return;
  }
  vec4 sh = texture2D( uShape, uPart.xy + vUv * uPart.zw ), fc = texture2D( uFace, uPart.xy + vUv * uPart.zw ); vec2 nn = fc.xy * 2. - 1.; int s = int( uIsle.w ); float k = mix( .30, 1., clamp( uIsle.z / 66., .1, 1. ) );
  float rb = bed( p.xy, s, k ).y, m = f2( p.xy / 38., s + 40 ), m2 = f2( p.xy / 9., s + 43 ), fine = f2( p.xy / 2.2, s + 46 );
  vec3 c = mix( vec3( .37, .315, .26 ), vec3( .63, .55, .45 ), clamp( .5 + .8 * m2 + .5 * fine, 0., 1. ) );                                    // pale limestone
  c = mix( c, vec3( .56, .345, .20 ), smoothstep( .35, .9, rb + m * .7 ) * .6 ); c = mix( c, vec3( .41, .36, .37 ), smoothstep( .55, .1, rb + m2 * .5 ) * .45 );   // warm and grey beds
  float streak = f2( vec2( p.x / 1.7, p.y / 24. ), s + 50 ); c *= 1. - .36 * smoothstep( .05, .5, streak + .2 * m ) * ( 1. - sh.g ); c = mix( c, vec3( .48, .24, .12 ), smoothstep( .16, .55, f2( vec2( p.x / 3.1, p.y / 19. ), s + 53 ) - .1 * m ) * .5 );   // dark and rusty streaks where water runs down
  c *= 1. - .42 * sh.a;
  float out_ = 0.; for ( int i = 0; i < 6; i ++ ) { float a = float( i ) * 1.0472; vec2 t = back( p.xy + vec2( cos( a ), sin( a ) ) * 2.6 * k ); out_ += p.z - ( t.y < 1. ? rough( t ).z : p.z - 1.5 * k ); } out_ /= 6. * k; c *= 1. + .55 * smoothstep( .1, 1.2, out_ ) - .30 * smoothstep( -.1, -1.2, out_ );      // edges are worn and pale, corners full of dust
  // green: on ledges, in gullies, on everything that is not too steep. Never close to the salt water
  float flat_ = smoothstep( .20, .60, nn.y ), bush = blocks( p.xy / 4096. / ( 2.3 * k + .6 ) + .5, 4096, s + 60, 1., 0. ).w, zone = smoothstep( 5. * k + 1., 17. * k + 3., p.y + 8. * k * m2 ) * ( 1. - .45 * smoothstep( .75, 1., vUv.y ) );
  float green = smoothstep( .36, .48, flat_ * .46 + sh.g * .40 + sh.a * .08 + m * .60 + ( bush - .5 ) * .30 + .10 * ( 1. - vUv.y ) ) * zone; vec3 leaf = mix( vec3( .034, .058, .020 ), vec3( .140, .185, .055 ), clamp( bush * .7 + .25 + fine * .7, 0., 1. ) );
  c = mix( c, leaf, green * .94 );
  c *= 1. - .93 * cave( p.xy, s );
  gl_FragColor = vec4( sqrt( clamp( c, 0., 1. ) ), green );
}`;
const mulberry = s => () => { s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
// the outline with teeth and steps
function ridge(I) {
  const T = I.line, x0 = T[0][0], x1 = T[T.length - 1][0], top = Math.max(...T.map(p => p[1])), out = new Float32Array(RIDGE), r = mulberry(I.seed * 77), rows = [[17, 1], [8, .55], [3.7, .28]].map(([l, a]) => { const n = Math.ceil((x1 - x0) / (l * I.teeth / 7 + 1)) + 3; return { l: (x1 - x0) / (n - 3), a, p: Array.from({ length: n }, () => [r(), r()]) }; });
  for (let i = 0; i < RIDGE; i++) {
    const x = x0 + (x1 - x0) * i / (RIDGE - 1); let k = 1; while (k < T.length - 1 && x > T[k][0]) k++; const f = (x - T[k - 1][0]) / (T[k][0] - T[k - 1][0]); let h = lerp(T[k - 1][1], T[k][1], f); const rough = sstep(.04, .4, h / top); let j = 0;
    for (const w of rows) { const t = (x - x0) / w.l, n = Math.floor(t), u = t - n, a = w.p[n], b = w.p[n + 1]; j += w.a * (lerp(a[0], b[0], u < a[1] * .6 + .2 ? u * .35 : 1 - (1 - u) * .35) - .5); }      // broken line: long slope, short step
    out[i] = Math.max(0, h + j * I.teeth * 1.5 * rough * sstep(0, 4, h));
  }
  return out;
}
const lineAt = (L, t) => { t = Math.min(1, Math.max(0, t)) * (RIDGE - 1); const i = Math.min(RIDGE - 2, Math.floor(t)); return lerp(L[i], L[i + 1], t - i); };
const wallAt = (o, x, y, v) => (1 - v ** 4) * o.arms.reduce((w, [x0, top, x1, x2, out, l, r], i) => { const t = Math.min(1, Math.max(.0001, 1 - y / top)), d = x - lerp(lerp(x0, x1, t), lerp(x1, x2, t), t) - o.deep * .045 * Math.sin(y * 5 / o.deep + i * 2.1) * t; return Math.max(w, out * t ** .85 - (d < 0 ? -d * l : d * r)); }, 0);      // same as wall() above
function islandGeometry(lines) {   // all islands in one mesh: one draw call. The wall stands on the outline, the shader adds the relief
  const P = [], U = [], D = [], I = [];
  ISLANDS.forEach((o, n) => {
    const [gx, gy] = o.grid, L = lines[n], x0 = o.line[0][0], x1 = o.line[o.line.length - 1][0], c = Math.cos(o.turn), s = Math.sin(o.turn), base = P.length / 3, rows = gy + 3;
    for (let j = 0; j < rows; j++) for (let i = 0; i <= gx; i++) {
      const u = i / gx, v = Math.min(1, j / gy), behind = Math.max(0, j - gy), x = lerp(x0, x1, u), R = lineAt(L, u), y0 = FOOT + v * (R - FOOT), w = wallAt(o, x, y0, v), z = w - behind * o.deep * .3, y = y0 - behind * R * .3;
      P.push(o.at[0] + x * c + z * s, y, o.at[1] - x * s + z * c); U.push((o.part[0] + .5 + u * (o.part[2] - 1)) / 1024, (o.part[1] + .5 + v * (o.part[3] - 1)) / 1024); D.push(s, c, behind ? 0 : 1);
    }
    for (let j = 0; j < rows - 1; j++) for (let i = 0; i < gx; i++) { const a = base + j * (gx + 1) + i, b = a + 1, d = a + gx + 1, e = d + 1; (i + j) % 2 ? I.push(a, b, d, b, e, d) : I.push(a, b, e, a, e, d); }
  });
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); g.setAttribute('turn', new THREE.Float32BufferAttribute(D, 3)); g.setIndex(I); return g;
}
const VEDRA_V = `#include <common>
#include <fog_pars_vertex>
uniform sampler2D uShape; uniform float uBack; attribute vec3 turn; varying vec2 vUv, vTurn;
void main() {
  vUv = uv; vTurn = turn.xy; vec3 p = position; p.xz += turn.xy * ( texture2D( uShape, uv ).r * turn.z ); p.z -= uBack * 24. * smoothstep( -61., -56., p.x ) * smoothstep( 43., 38., p.x ) * smoothstep( 41., 36., p.y );      // makes room for the finer rock of the crossing
  vec4 mvPosition = modelViewMatrix * vec4( p, 1. ); gl_Position = projectionMatrix * mvPosition;
  #include <fog_vertex>
}`;
const VEDRA_F = `#include <common>
#include <fog_pars_fragment>
uniform sampler2D uFace, uSkin; uniform sampler2DArray uRelief, uPaint; uniform vec3 uSun, uSunAt, uSky, uGround; uniform float uBaked; varying vec2 vUv, vTurn;
void main() {
  vec4 f = texture2D( uFace, vUv ), c = texture2D( uSkin, vUv ); vec3 l = vec3( f.xy * 2. - 1., 0. ); l.z = sqrt( max( 1. - dot( l.xy, l.xy ), .01 ) );
  vec3 n = vec3( l.x * vTurn.y + l.z * vTurn.x, l.y, l.z * vTurn.y - l.x * vTurn.x ), rock = c.rgb * c.rgb; float y = vWpos.y, open_ = f.z;
  // from the boat of the crossing one comes close: ledges, cracks and grain of the coast cliffs on top of the big shapes
  float near_ = smoothstep( 300., 90., distance( cameraPosition, vWpos ) );
  if ( near_ > 0. ) {
    float side = smoothstep( .42, .58, abs( n.x ) / ( abs( n.x ) + abs( n.z ) + 1e-3 ) ), yy = y + .27 * vWpos.x, fine = smoothstep( 90., 25., distance( cameraPosition, vWpos ) ); vec3 a = vec3( vec2( vWpos.x, yy ) / 19., 6. ), b = vec3( vec2( vWpos.z, yy ) / 19., 6. ), a2 = vec3( vec2( vWpos.x, yy ) / 3.4, 4. ), b2 = vec3( vec2( vWpos.z, yy ) / 3.4, 4. );
    vec4 rl = mix( texture( uRelief, a ), texture( uRelief, b ), side ), pt = mix( texture( uPaint, a ), texture( uPaint, b ), side ), rd = mix( texture( uRelief, a2 ), texture( uRelief, b2 ), side ); vec2 sl = ( ( rl.xy - .5 ) * 3.2 + ( rd.xy - .5 ) * 1.5 * fine ) * near_;
    n = normalize( n - mix( vec3( 1., 0., 0. ), vec3( 0., 0., 1. ), side ) * sl.x - vec3( 0., sl.y, 0. ) ); rock *= mix( vec3( 1. ), ( .30 + 2.1 * pt.rgb * pt.rgb ) * mix( 1., .62 + .76 * rd.z, fine ), .75 * near_ ); open_ *= mix( 1., .35 + .65 * rl.a, near_ );
  }
  float wash = texture2D( uNoise, vec2( vWpos.x * .021, E_TIME * .013 ) ).r, swell = .5 + .5 * sin( mod( E_TIME * .55, 6.2831853 ) + vWpos.x * .09 + wash * 5. );
  // the sea keeps the foot dark and wet, above it a pale band of salt
  float wet_ = smoothstep( 3.6 + 5. * E_WAVES, 1.2 + 2. * E_WAVES, y + wash * 2.6 ); rock *= mix( vec3( 1. ), vec3( .40, .37, .36 ), wet_ ); rock *= 1. - .34 * E_WET;
  // night: the moon stands behind it, so only edges and shoulders shine
  float day = max( dot( n, uSunAt ), 0. ) * mix( smoothstep( .15, .75, open_ ), f.w, uBaked ),      // the long shadows are painted for the low sun, under a high one only gullies stay dark
     moon = max( dot( n, normalize( vec3( .62, .55, .10 ) ) ), 0. ) * open_ * open_ * .55, lit = mix( day, moon, E_NIGHT );
  vec3 light = uSun * .92 * lit * envCloud( vWpos ) + mix( uGround, uSky, .5 + .5 * n.y ) * vec3( .86, .95, 1.22 ) * open_ * ( .35 + .65 * open_ ) + E_LOW * .10 * open_ * max( -n.y + .4, 0. );
  light += E_FLASH * vec3( .75, .82, 1. ) * 1.6 * max( dot( n, normalize( vec3( E_BOLT.x, 260., E_BOLT.z ) - vWpos ) ) * .8 + .2, 0. ) * open_;
  vec3 col = rock * light;
  float top = ( .5 + 1.5 * E_WAVES + 3. * E_STORM * swell ) * ( .35 + swell ) * ( .5 + 1.1 * wash ), foam = smoothstep( top, top * .55, y ) * smoothstep( .28, .5, texture2D( uNoise, vWpos.xz * .035 + vec2( E_TIME * .006, y * .06 - E_TIME * .011 ) ).g + .25 ) * ( 1. - near_ );
  col = mix( col, vec3( .72, .75, .78 ) * ( uSun * .30 + uSky * .8 + E_FLASH ), foam );
  gl_FragColor = vec4( col, 1. );
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;
function buildIslands(renderer, world, tex) {
  const lines = ISLANDS.map(ridge), all = new Float32Array(RIDGE * ISLANDS.length * 4); lines.forEach((L, n) => { for (let i = 0; i < RIDGE; i++) all[(n * RIDGE + i) * 4] = L[i]; });
  const line = new THREE.DataTexture(all, RIDGE, ISLANDS.length, THREE.RGBAFormat, THREE.FloatType); line.needsUpdate = true;
  const target = o => { const t = new THREE.WebGLRenderTarget(1024, 1024, { depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, ...o }); t.scissorTest = true; return t; }, mip = { minFilter: THREE.LinearMipmapLinearFilter, generateMipmaps: true, anisotropy: 4 }, shape = target({ type: THREE.HalfFloatType }), face = target(mip), skin = target(mip);
  // the painted light comes a little more from the front than the real sun, so that light and shadow sides stay readable from the beach
  const sunAt = new THREE.Vector3(-.78, .34, .52).normalize(), U = { uLine: { value: line }, uShape: { value: null }, uFace: { value: null }, uIsle: { value: new THREE.Vector4() }, uPart: { value: new THREE.Vector4() }, uCave: { value: new THREE.Vector4() }, uArm: { value: Array.from({ length: 12 }, () => new THREE.Vector4()) }, uRow: { value: 0 }, uStep: { value: 0 }, uSunAt: { value: new THREE.Vector3() } };
  const pass = screenPass(new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms: U, vertexShader: SCREEN_V, fragmentShader: ROCK_F }));
  [shape, face, skin].forEach((t, step) => { U.uStep.value = step; U.uShape.value = step ? shape.texture : null; U.uFace.value = step > 1 ? face.texture : null;
    ISLANDS.forEach((o, n) => { const [x, y, w, h] = o.part; t.viewport.set(x, y, w, h); t.scissor.set(x, y, w, h); U.uRow.value = n; U.uIsle.value.set(o.line[0][0], o.line[o.line.length - 1][0], o.deep, o.seed * 10); U.uPart.value.set(x / 1024, y / 1024, w / 1024, h / 1024); U.uCave.value.set(...(o.cave || [0, 0, 0]), 0); U.uArm.value.forEach((v, i) => { const a = o.arms[i >> 1]; a ? v.set(...(i & 1 ? [...a.slice(4), 0] : a.slice(0, 4))) : v.set(0, 0, 0, 0); }); U.uSunAt.value.copy(sunAt).applyAxisAngle(new THREE.Vector3(0, 1, 0), -o.turn); pass.draw(renderer, t); }); });
  const sun = new THREE.Color(), sky = new THREE.Color(), ground = new THREE.Color(), u = { uShape: { value: shape.texture }, uFace: { value: face.texture }, uSkin: { value: skin.texture }, uSun: { value: sun }, uSunAt: { value: sunAt.clone() }, uBaked: { value: 1 }, uSky: { value: sky }, uGround: { value: ground }, uRelief: { value: tex.relief }, uPaint: { value: tex.paint }, uBack: { value: 0 } };
  every(() => { const e = world.environmentIntensity, a = ENV.a; sun.copy(LIGHT.sun.color).multiplyScalar(LIGHT.sun.intensity / Math.PI); sky.copy(LIGHT.hemi.color).multiplyScalar(LIGHT.hemi.intensity / Math.PI); ground.copy(LIGHT.hemi.groundColor).multiplyScalar(LIGHT.hemi.intensity / Math.PI);
    sky.r += e * (ENV.top[0] * .5 + ENV.mid[0] * .2); sky.g += e * (ENV.top[1] * .5 + ENV.mid[1] * .2); sky.b += e * (ENV.top[2] * .5 + ENV.mid[2] * .2); });
  const L = new THREE.Vector3(); every(() => { if (ENV.night > .5) return; L.fromArray(ENV.sunDir); L.set(L.x, Math.max(L.y, 0) + .2, Math.sqrt(L.z * L.z * .62 + .02)).normalize(); u.uSunAt.value.lerp(L, .1).normalize(); u.uBaked.value = sstep(.80, .97, u.uSunAt.value.dot(sunAt)); });
  const g = islandGeometry(lines), m = mirrored(new THREE.Mesh(g, new THREE.ShaderMaterial({ name: 'vedra', uniforms: envUniforms(u), vertexShader: VEDRA_V, fragmentShader: VEDRA_F, fog: true }))); m.name = 'vedra'; g.computeBoundingSphere(); g.boundingSphere.radius += 20; world.add(m); return m;
}

/* ================= loose rocks and dry-stone walls ================= */
// Every stone is cut out of a ball by flat planes like a real block of limestone: flat sides, worn edges. They use the pictures of the ground, their foot takes on the soil around them.
const STONE_PAINT = `
  vec2 xz = vWpos.xz, lu = ${at('xz')}; float far_ = distance( cameraPosition, vWpos ), y = vWpos.y; vec4 land = texture2D( uLand, lu ), place = texture2D( uPlaces, lu );
  vec3 N0 = normalize( vWN ), an = abs( N0 ), q = ( vWpos + vTone.y * 7.3 ) / ${num(TILE)}, qx = dFdx( q ), qy = dFdy( q ); int side = N0.y > max( an.x, an.z ) ? 1 : an.x > an.z ? 0 : 2;
  vec3 c0 = vec3( side == 1 ? q.xz : side == 0 ? q.zy : q.xy, 4. ); vec2 cx = side == 1 ? qx.xz : side == 0 ? qx.zy : qx.xy, cy = side == 1 ? qy.xz : side == 0 ? qy.zy : qy.xy;
  vec4 rl = textureGrad( uRelief, c0, cx, cy ), pt = textureGrad( uPaint, c0, cx, cy ); vec2 sl = ( rl.xy - .5 ) * 2.2; vec3 col = pt.rgb * pt.rgb * vTone.x;
  gN = normalize( N0 - ( side == 1 ? vec3( sl.x, 0., sl.y ) : side == 0 ? vec3( 0., sl.y, sl.x ) : vec3( sl, 0. ) ) );
  // earth and sand have blown against the foot, there is less light down there, and rain splashes the soil up
  float above = y - land.x, edge = above + ( rl.z - .5 ) * .10; vec3 soil = mix( vec3( .40, .255, .14 ), vec3( .66, .49, .295 ), smoothstep( .3, .7, land.z ) );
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
  let field;      // the borders of a field are a tile of their own
  const R = seeded(31), heaps = new Map(), heap = (x, z) => { const k = field ?? (x < -190 ? 0 : x < -20 ? 1 : 2); if (!heaps.has(k)) heaps.set(k, { p: [], n: [], t: [], i: [], d: [], di: [] }); return heaps.get(k); }, normal = (x, z) => { const e = .8, gx = (H(x + e, z) - H(x - e, z)) / (2 * e), gz = (H(x, z + e) - H(x, z - e)) / (2 * e), l = Math.hypot(gx, 1, gz); return new THREE.Vector3(-gx / l, 1 / l, -gz / l); };
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), q2 = new THREE.Quaternion(), v = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0), pos = new THREE.Vector3(), sc = new THREE.Vector3();
  let skip = false; const built = (x, z) => skip = cleared(x, z) || onTrack(x, z) < 1.5 || onWay(x, z) < .8;      // the lot is drawn on the land as it was before the village: all stones stay where they were, those in the way are left out
  const set = (h, s, tone) => { const o = h.p.length / 3, id = R(); if (skip) return; s.P.forEach((p, i) => { v.fromArray(p).applyMatrix4(m); h.p.push(v.x, v.y, v.z); v.fromArray(s.N[i]).divide(sc).applyQuaternion(q).normalize(); h.n.push(v.x, v.y, v.z); h.t.push(tone, id); }); for (const i of s.F) h.i.push(i + o); };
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
    field = 'field' + i; const c = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([a, b]) => [x + a * w + (R() - .5) * 1.2, z + b * d + (R() - .5) * 1.2]);
    for (let k = 0; k < 4; k++) { const a = c[k], b = c[(k + 1) % 4], parts = k === i % 4 ? [[0, .36], [.62, 1]] : [[0, 1]];
      for (const [u, v] of parts) { const p = a.map((q, j) => q + (b[j] - q) * u), q = a.map((o, j) => o + (b[j] - o) * v), L = Math.hypot(q[0] - p[0], q[1] - p[1]); wall(...p, ...q, 3, 1.75); const n = Math.max(1, Math.round(L / 4)); for (let m = 0; m < n; m++) { const t = (m + .5) / n, sx = p[0] + (q[0] - p[0]) * t, sz = p[1] + (q[1] - p[1]) * t; solid({ x: sx, z: sz, hw: L / n / 2 - (n === 1 ? .25 : 0), hd: .22, turn: Math.atan2(-(q[1] - p[1]), q[0] - p[0]), y: H(sx, sz) + .6 }); } } }
  });
  // the boulders of the smugglers' cove, broken out of its walls, and the towers that stand in the sea before it: [x, z, half width, height of the top above the sea, half depth, turn]
  { const r = seeded(77), big = Array.from({ length: 5 }, () => cutStone(2, r)), low = Array.from({ length: 4 }, () => cutStone(1, r)); field = 'cove'; skip = false;
    const put = (x, z, a, top, c, turn, s) => { const foot = Math.min(H(x, z), .9) - .25, b = (top - foot) / 1.13; q.setFromEuler(new THREE.Euler((r() - .5) * .16, turn, (r() - .5) * .16)); sc.set(a, b, c); pos.set(x, foot + .5 * b, z); m.compose(pos, q, sc); set(heap(x, z), s, .86 + r() * .3); if (H(x, z) > .1) shade(heap(x, z), x, z, Math.max(a, c) * 1.5, .7); };
    for (const [x, z, a, top, c, turn] of COVE_STONES) { put(x, z, a, top, c, turn, a < 1.3 ? low[Math.floor(r() * 4)] : big[Math.floor(r() * 5)]); if (H(x, z) > -1.4) solid({ x, z, r: Math.min(a, c) * .82, y: top }); for (let i = 0; i < 3; i++) { const w = r() * 6.28, k = .16 + r() * .22, u = x + Math.cos(w) * (a + k), v = z + Math.sin(w) * (c + k), h = H(u, v); if (h > .1 && h < 1.2) put(u, v, k * 1.2, h + k * .9, k, r() * 6, low[i]); } } }
  field = undefined;
  const dark = new THREE.ShaderMaterial({ name: 'stone shade', uniforms: envUniforms(), fog: true, transparent: true, depthWrite: false, blending: THREE.MultiplyBlending, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2,
    vertexShader: '#include <common>\n#include <fog_pars_vertex>\nattribute float dark; varying float vK; void main() { vK = dark * ( 1. - smoothstep( 26., 60., distance( cameraPosition, position ) ) ); vec4 mvPosition = viewMatrix * vec4( position, 1. ); gl_Position = projectionMatrix * mvPosition; vec3 transformed = position;\n#include <fog_vertex>\n}',
    fragmentShader: '#include <common>\n#include <fog_pars_fragment>\nvarying float vK; void main() { gl_FragColor = vec4( mix( vec3( 1. ), vec3( .42, .40, .50 ), vK * vK * ( 3. - 2. * vK ) ), 1. ); }' });
  for (const h of heaps.values()) {
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(h.p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(h.n, 3)); g.setAttribute('tone', new THREE.Float32BufferAttribute(h.t, 2)); g.setIndex(h.i); const o = new THREE.Mesh(g, mat); o.castShadow = true; addTile(world, o, LITE ? 130 : 400);
    const d = new THREE.BufferGeometry(); d.setAttribute('position', new THREE.Float32BufferAttribute(h.d.filter((_, i) => i % 4 < 3), 3)); d.setAttribute('dark', new THREE.Float32BufferAttribute(h.d.filter((_, i) => i % 4 === 3), 1)); d.setIndex(h.di); const e = new THREE.Mesh(d, dark); addTile(world, e, 60); e.receiveShadow = false;
  }
}

export function buildLand({ renderer, world }) {
  GROUND.length = 0;
  // Small shadows of stones and ripples, and the shadows of the hills, are painted for one direction of the light. When the light has moved on they are painted anew, a little in every frame: strips of the hills, then layer after layer, each one melted in slowly
  const tex = paintGround(renderer), now = new THREE.Vector3(), done = new THREE.Vector3(), light = v => { if (LIGHT.sun) v.subVectors(LIGHT.sun.position, LIGHT.sun.target.position); if (v.x * v.x + v.z * v.z < 1e-6) v.fromArray(ENV.sunDir).setY(Math.max(ENV.sunDir[1], 0) + .2); return v.normalize(); };
  const whole = buildGround(world, landMaterial(world, tex, GROUND_PAINT, '', '', '', `uniform vec4 uTrod[ ${TROD.length} ];`, { uTrod })); bakeHeights(renderer, whole); whole.dispose(); const hills = bakePlaces(renderer); light(done); tex.all(done.toArray()); hills.all(done);
  STONEWORK.make = (paint, more, copy, pars, own) => landMaterial(world, tex, paint, more, copy, '', pars, own);
  const SOFT = LITE ? 4 : 6, LIT = [0, 1, 2, 3, 4, 5, 7], jobs = [...Array.from({ length: STRIPS }, (_, k) => () => hills.strip(done, k, STRIPS)), ...Array.from({ length: SOFT }, (_, k) => () => hills.melt(1 / (SOFT - k))), ...LIT.flatMap(l => [() => tex.relight(l, done.toArray()), ...Array.from({ length: SOFT }, (_, k) => () => tex.melt(l, 1 / (SOFT - k)))])]; let next = jobs.length;
  every(() => { if (next < jobs.length) jobs[next++](); else if (light(now).dot(done) < .9992) { done.copy(now); next = 0; } });
  const vedra = buildIslands(renderer, world, tex); buildStones(world, landMaterial(world, tex, STONE_PAINT, 'attribute vec2 tone; varying vec2 vTone;', ' vTone = tone;'));
  buildCliffs(world, landMaterial(world, tex, WALL_PAINT, 'attribute vec3 wall, along; varying vec3 vWall, vAlong;', ' vWall = wall; vAlong = along;', `
    transformed += vec3( along.z, .12, -along.x ) * mix( -.8, 1.15 + ( textureLod( uRelief, vec3( wall.xy / ${num(CRAG)}, ${LAYERS - 2}. ), 3. ).z * 2.6 - 1.3 ), wall.z );`));
  return { vedra, tex };      // tex: pictures of stone and cliffs, also for the rocks of the crossing
}
