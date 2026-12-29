// Sa Pedrera, the old quarry by the sea: terraces of cut sandstone, stairs, loose blocks, and three rock pools with clear water.
// All the stone is one mesh, all the water another one. The stone uses the light of the ground (STONEWORK in land.js), only its paint is its own.
import * as THREE from '../lib/three.js';
import { POOLS, H, seeded, lerp } from './terrain.js';
import { LIGHT, ENV, addTile, envUniforms, every } from './core.js';
import { STONEWORK } from './land.js';
import { solid, deck } from './solid.js';

const RIM = 2.7, DEEP = 2.0;      // how broad the sawn stone round the water is, how deep the water

/* ================= the stone ================= */
// v: along the face (u), height or z (v). Masons sawed courses of .46 m, broke them out in lengths of .92 m and squared the wall with a pick: slanted strokes, the other way in the next course
const CUT_PAINT = `
  vec2 xz = vWpos.xz; float far_ = distance( cameraPosition, vWpos ), y = vWpos.y, id = vCut.y; vec3 N0 = normalize( vWN ); bool top_ = N0.y > .62; vec2 T = normalize( vec2( N0.z, -N0.x ) + 1e-4 );
  vec2 p = top_ ? xz : vec2( dot( xz, T ), y ); vec4 n1 = texture2D( uNoise, p * .13 + id * vec2( 3.7, 1.9 ) ), n2 = texture2D( uNoise, p * .83 + id * vec2( 1.3, 5.1 ) ), n3 = texture2D( uNoise, p * vec2( .043, .19 ) + id * .7 );
  vec2 cell = top_ ? vec2( 1.38, .92 ) : vec2( 1.52, .61 ); float row = ( p.y + ( top_ ? 0. : ( n1.r - .5 ) * .07 ) ) / cell.y + ( top_ ? id * 5. : 0. ), r = floor( row ), fy = ( row - r ) * cell.y; vec2 h1 = cellRnd( vec2( r, floor( id * 91. ) ) ); float col_ = p.x / cell.x + h1.x, c = floor( col_ ), fx = ( col_ - c ) * cell.x; vec2 rc = cellRnd( vec2( c, r ) + floor( id * 57. ) );
  float px = max( fwidth( p.x ) + fwidth( p.y ), 1e-4 ), dy_ = min( fy, cell.y - fy ), dx_ = min( fx, cell.x - fx ), worn = smoothstep( .30, .62, n1.g * .55 + n2.r * .45 );
  float joint = max( smoothstep( .020 + px, .004, dy_ ), smoothstep( .015 + px, .003, dx_ ) * ( top_ ? 1. : .75 * step( .58, rc.y ) ) ) * min( 1., .034 / px ) * ( top_ ? .55 : .85 ) * mix( top_ ? .35 : .08, 1., worn );
  float a = ( rc.x > .5 ? .95 : -.95 ) + ( rc.y - .5 ) * .5, ph = ( p.x * cos( a ) + p.y * sin( a ) ) * 82. + n2.r * 5., pick_ = smoothstep( 1.9, .5, px * 82. ) * smoothstep( .26, .56, n1.r * .6 + rc.y * .5 ) * ( top_ ? .35 : 1. );      // about 13 strokes per metre
  vec2 sl = cos( ph ) * .36 * pick_ * vec2( cos( a ), sin( a ) ) + ( rc - .5 ) * ( top_ ? .05 : .15 ) + ( vec2( n2.g, n1.b ) - .5 ) * .30; sl.y += joint * sign( cell.y * .5 - fy ) * .55;
  vec3 col = mix( vec3( .40, .305, .205 ), vec3( .66, .555, .405 ), clamp( .10 + .50 * n1.r + .30 * n2.g + .13 * rc.x + .15 * sin( ph ) * pick_, 0., 1. ) ) * vCut.x;
  col = mix( col, col * vec3( 1.10, .86, .66 ), smoothstep( .48, .72, n3.r ) * .55 );                                                                        // rusty beds
  // close up: the grain and the pits of a scanned stone
  float close_ = smoothstep( 26., 9., far_ ); { vec2 q = p / 1.7 + id * vec2( 3.1, 7.7 ); vec4 g = texture( uPaint, vec3( q, 4. ) ), k = texture( uRelief, vec3( q, 4. ) ); col *= mix( vec3( 1. ), g.rgb * g.rgb * 2.5 + .06, .7 * close_ ); sl += ( k.xy - .5 ) * 2.2 * close_; }
  float up_ = y - vCut.z, foot_ = 0.;
  if ( top_ ) { col = mix( col, vec3( .62, .525, .395 ) * ( .86 + .28 * n2.b ), .55 * smoothstep( .35, .6, n1.g ) ); col = mix( col, vec3( .30, .29, .235 ), smoothstep( .60, .74, n2.r * .5 + n1.b * .2 + n1.r * .3 ) * .5 ); }      // blown sand, grey lichen
  else { float rain_ = texture2D( uNoise, vec2( p.x * .45, y * .045 ) + id ).r; col *= 1. - .42 * smoothstep( .52, .74, rain_ ) * ( .5 + .5 * n1.g ); foot_ = smoothstep( .85, .0, up_ ); col = mix( col, vec3( .56, .465, .345 ), smoothstep( .16, .0, up_ - ( n2.r - .4 ) * .22 ) * .8 ); }
  col *= 1. - ( top_ ? .46 : .36 ) * joint; col *= mix( 1., 1.16, vCut.w > 1. ? 1. : 0. );
  vec4 place = vec4( 1., 0., mix( .50, 1., clamp( vCut.w, 0., 1. ) ) * ( 1. - .42 * foot_ ), 1. ), rl = vec4( .5, .5, .6 + .4 * n2.g - .5 * joint, 1. );
  gN = top_ ? normalize( N0 - vec3( sl.x, 0., sl.y ) * .8 ) : normalize( N0 - vec3( T.x, 0., T.y ) * sl.x - vec3( 0., sl.y, 0. ) );
  vec3 S = inverseTransformDirection( directionalLights[ 0 ].direction, viewMatrix ); gSun = max( dot( gN, S ), 0. ) * smoothstep( -.04, .10, dot( N0, S ) ) * ( 1. - .5 * joint );
  // round the pools the stone is always a little wet
  float near_ = 9.; for ( int i = 0; i < 3; i ++ ) { vec4 b = uPools[ i ]; vec2 d = max( max( b.xz - xz, xz - b.yw ), 0. ); near_ = min( near_, length( d ) ); }
  float water = 0., film = 0., damp = max( E_WET, smoothstep( .75, .05, near_ + ( n2.r - .5 ) * .9 ) * .85 ); if ( top_ ) { water = E_PUDDLE * smoothstep( .54, .66, n1.r * .7 + n1.g * .3 + .12 * E_PUDDLE ); film = smoothstep( .22, .0, near_ + ( n2.g - .5 ) * .3 ) * .6; }
  col *= mix( vec3( 1. ), vec3( .54, .49, .45 ), damp ); diffuseColor.rgb = col;
`;
// a sawn block with worn edges: flat faces, narrow slanted edges between them. 24 corners, 40 triangles
function stone(out, R, x0, x1, y0, y1, z0, z1, o = {}) {
  const base = out.p.length / 3, tone = o.tone ?? .86 + R() * .26, id = R(), foot = o.foot ?? y0, w = o.w ?? .035, cx = (x0 + x1) / 2, cz = (z0 + z1) / 2, c = Math.cos(o.turn || 0), s = Math.sin(o.turn || 0);
  for (let k = 0; k < 8; k++) {
    const sx = k & 1 ? 1 : -1, sy = k & 2 ? 1 : -1, sz = k & 4 ? 1 : -1, j = () => w * (.5 + R() * 1.3) * (R() < .12 ? 2.6 : 1), i = [j(), j(), j()];
    for (let f = 0; f < 3; f++) {      // one corner for each of the three faces that meet here
      const q = [(sx > 0 ? x1 : x0) - (f === 0 ? 0 : sx * i[0]), (sy > 0 ? y1 : y0) - (f === 1 || sy < 0 ? 0 : sy * i[1]), (sz > 0 ? z1 : z0) - (f === 2 ? 0 : sz * i[2])], n = [f === 0 ? sx : 0, f === 1 ? sy : 0, f === 2 ? sz : 0], dx = q[0] - cx, dz = q[2] - cz;
      out.p.push(cx + dx * c + dz * s, q[1], cz - dx * s + dz * c); out.n.push(n[0] * c + n[2] * s, n[1], -n[0] * s + n[2] * c); out.c.push(tone, id, foot, sy > 0 ? 1 : o.low ?? .8);
    }
  }
  const v = (k, f) => base + k * 3 + f, quad = (a, b, d, e) => out.i.push(a, b, d, a, d, e);
  quad(v(1, 0), v(3, 0), v(7, 0), v(5, 0)); quad(v(0, 0), v(4, 0), v(6, 0), v(2, 0)); quad(v(2, 1), v(6, 1), v(7, 1), v(3, 1)); quad(v(4, 2), v(5, 2), v(7, 2), v(6, 2)); quad(v(0, 2), v(2, 2), v(3, 2), v(1, 2));
  quad(v(3, 1), v(7, 1), v(7, 0), v(3, 0)); quad(v(6, 1), v(2, 1), v(2, 0), v(6, 0)); quad(v(7, 1), v(6, 1), v(6, 2), v(7, 2)); quad(v(2, 1), v(3, 1), v(3, 2), v(2, 2));
  quad(v(5, 0), v(7, 0), v(7, 2), v(5, 2)); quad(v(3, 0), v(1, 0), v(1, 2), v(3, 2)); quad(v(6, 0), v(4, 0), v(4, 2), v(6, 2)); quad(v(0, 0), v(2, 0), v(2, 2), v(0, 2));
  out.i.push(v(7, 0), v(7, 1), v(7, 2), v(3, 1), v(3, 0), v(3, 2), v(6, 1), v(6, 0), v(6, 2), v(2, 0), v(2, 1), v(2, 2));
}
function buildStone(world) {
  const R = seeded(83), out = { p: [], n: [], c: [], i: [] }, block = (...a) => stone(out, R, ...a), g = .012, vary = v => (R() - .5) * 2 * v;
  // the back: columns of different width, each stepping back three times, cut deeper here and there. The lowest terrace can be reached over the stairs
  const cols = []; for (let x = -297.5; x < -240.5;) { let w = Math.min(lerp(2.7, 4.9, R()), -240 - x); if (-240 - x - w < 1.2) w = -240 - x; cols.push([x, x + w]); x += w; }
  const stairs = [-263.6, -261.4];
  deck({ x0: -270.2, x1: -265, z0: -7.9, z1: -6.9, y: -.12, sound: 'stone' });      // a ledge under water: without it nobody who waded in here could get out again
  for (const [a, b] of cols) {
    const j = R(), steps = a < stairs[1] + .3 && b > stairs[0] - .3, z1 = steps ? 15.3 : 15.2 + vary(1) + (j < .22 ? 1.6 : 0), z2 = 18.8 + vary(.8) + (j > .8 ? 1.2 : 0), z3 = 22.1 + vary(.6), y1 = 2.7 + Math.round(vary(1.4)) * .2, y2 = 5.4 + vary(.5), y3 = 8.7 + vary(.55);
    block(a + g, b - g, -.6, y1, z1, 20.2, { foot: H((a + b) / 2, z1 - .3) - .05 }); block(a + g, b - g, 1.2, y2, z2, 23.4, { foot: y1 }); block(a + g, b - g, 3.6, y3, z3, 27.2, { foot: y2 });
    deck({ x0: a, x1: b, z0: z1, z1: z2, y: y1, sound: 'stone' }); solid({ x: (a + b) / 2, z: (z2 + 27.2) / 2, hw: (b - a) / 2 + .02, hd: (27.2 - z2) / 2, y: y2 });
    for (const [c, d] of steps ? [[a, Math.max(a, stairs[0])], [Math.min(b, stairs[1]), b]] : [[a, b]]) if (d - c > .05) solid({ x: (c + d) / 2, z: z1 + .22, hw: (d - c) / 2 + .02, hd: .22, y: y1 });      // nobody falls off the edge
    if (j > .34 && j < .62) { const w = lerp(.9, 1.5, R()), c = a + (b - a) * lerp(.2, .55, R()), z = z2 - 1.35; block(c, c + w, y1 - .1, y1 + .45 + R() * .5, z, z2 + .1, { foot: y1 }); solid({ x: c + w / 2, z: z + .7, hw: w / 2, hd: .7, y: y1 + .8 }); }
    if (j > .7 && !steps) { const c = (a + b) / 2, w = (b - a) * .3, z = z1 - .9 - R() * .6, h = H(c, z) + .45 + R() * .5; block(c - w, c + w, -.4, h, z, z1 + .1, { foot: H(c, z - .3) - .04 }); solid({ x: c, z: (z + z1) / 2, hw: w, hd: (z1 - z) / 2, y: h }); }
  }
  // the east side with the gap where the path comes in, the west side under the cliff
  for (const [z0, z1, h, d] of [[4.2, 7.6, 3.4, 0], [7.6, 11.4, 5.2, .5], [11.4, 15.9, 6.6, 0]]) { block(-243.2 + d, -238.4, -.6, h, z0 + g, z1 - g, { foot: H(-243.6 + d, (z0 + z1) / 2) - .04 }); block(-241.4 + d, -237.4, h - .6, h + 2.3, z0 + .4, z1 - .1, { foot: h }); solid({ x: (-243.2 + d - 237.4) / 2, z: (z0 + z1) / 2, hw: (5.8 - d) / 2, hd: (z1 - z0) / 2, y: h }); }
  for (const [z0, z1, h, d] of [[-5.6, -1.6, 4.4, 0], [-1.6, 3.2, 3.0, .7], [3.2, 7.4, 5.0, .1], [7.4, 11.6, 3.8, .9], [11.6, 16, 6.0, .2]]) { block(-300.6, -295.6 + d, -.6, h, z0 + g, z1 - g, { foot: H(-295.2 + d, (z0 + z1) / 2) - .04 }); block(-301.6, -297.2 + d, h - .5, h + 2.6, z0 + .1, z1 - .1, { foot: h }); solid({ x: (-300.6 - 295.6 + d) / 2, z: (z0 + z1) / 2, hw: (5 + d) / 2, hd: (z1 - z0) / 2, y: h }); }
  // stairs cut into the terraces: ten steps from the ground up to the lowest one
  { const yTop = 2.7, n = 9, y0 = H(-262.5, 11.6), up = (yTop - y0) / (n + .001), run = .38;
    for (let i = 0; i < n; i++) { const z = 15.35 - (n - i) * run, y = y0 + up * (i + 1); block(stairs[0], stairs[1], -.5, y - .01, z, 15.6, { foot: y - up, w: .022, tone: .95 + vary(.06) }); deck({ x0: stairs[0], x1: stairs[1], z0: z, z1: z + run + .02, y, sound: 'stone' }); }
    for (const x of [stairs[0] - .28, stairs[1] + .28]) solid({ x, z: 14.2, hw: .1, hd: 1.2, y: 1.6 }); }
  // a doorway left standing, blocks nobody came back for
  for (const x of [-289.4, -284.6]) { block(x - .62, x + .62, -.5, 3.4, 9.0, 10.3, { foot: H(x, 8.8) }); solid({ x, z: 9.65, hw: .62, hd: .66, y: 4 }); } block(-290.4, -283.6, 3.4, 4.2, 8.9, 10.4, { foot: -9 });
  for (const [x, z, w, h, d, turn, up] of [[-287.2, 9.7, 2, .8, 1, 0], [-271.4, 12.9, 1.5, .9, 1, .2], [-270.1, 13.7, 1, .7, .8, .9], [-271.2, 13.1, .9, .7, .7, .5, .82], [-245.6, 2.6, 1.3, .9, .9, .4], [-292.6, 6.4, 1.4, 1, 1, .1], [-291.3, 7.6, 1, .8, .8, .7], [-265.9, 12.6, .9, .6, .7, .3], [-281, 3.0, 1.2, .8, .9, -.35], [-257.2, 13.8, 1.3, .85, .9, .6]]) { const y = H(x, z) + (up || 0) - .1; block(x - w / 2, x + w / 2, y, y + h, z - d / 2, z + d / 2, { turn, foot: y + .08, w: .05 }); if (!up) solid({ x, z, hw: w / 2, hd: d / 2, turn, y: y + h }); }
  // a broad rim of sawn stone round the water, with the walls that go down into it
  for (const [x0, x1, z0, z1, y] of POOLS) {
    const along = (a, b, f) => { const n = Math.max(1, Math.round((b - a) / 2.1)); for (let i = 0; i < n; i++) f(a + (b - a) * i / n + g, a + (b - a) * (i + 1) / n - g); }, o = f => ({ foot: f, w: .03 }), hi = () => y + vary(.03), low = -2.7;
    along(x0 - RIM, x1 + RIM, (a, b) => { block(a, b, low, hi(), z0 - RIM, z0 + R() * .05, o(H((a + b) / 2, z0 - RIM - .3) - .05)); block(a, b, low, hi(), z1 - R() * .05, z1 + RIM, o(-9)); });
    along(z0, z1, (a, b) => { block(x0 - RIM, x0 + R() * .05, low, hi(), a, b, o(-9)); block(x1 - R() * .05, x1 + RIM, low, hi(), a, b, o(-9)); });
    deck({ x0: x0 - RIM, x1: x1 + RIM, z0: z0 - RIM, z1: z1 + RIM, y: y + .02, hole: [x0 + .1, x1 - .1, z0 + .1, z1 - .1], sound: 'stone' });
  }
  const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.Float32BufferAttribute(out.p, 3)); geo.setAttribute('normal', new THREE.Float32BufferAttribute(out.n, 3)); geo.setAttribute('cut', new THREE.Float32BufferAttribute(out.c, 4)); geo.setIndex(out.i);
  const mat = STONEWORK.make(CUT_PAINT, 'attribute vec4 cut; varying vec4 vCut;', ' vCut = cut;', 'uniform vec4 uPools[ 3 ];', { uPools: { value: POOLS.map(p => new THREE.Vector4(p[0], p[1], p[2], p[3])) } });
  const mesh = new THREE.Mesh(geo, mat); mesh.name = 'terraces'; mesh.castShadow = true; mesh.userData.mirror = true; addTile(world, mesh, 330); return mesh;
}

/* ================= the water ================= */
// Only the surface is drawn. What lies below (sawn walls, floor, three steps in one corner) is worked out in the shader by following the bent line of sight through the box
const POOL_V = `#include <common>
#include <fog_pars_vertex>
attribute vec4 room; attribute vec3 deep; varying vec4 vRoom; varying vec3 vDeep;
void main() {
  vRoom = room; vDeep = deep; vec4 mvPosition = viewMatrix * vec4( position, 1. ); gl_Position = projectionMatrix * mvPosition;
  #include <fog_vertex>
}`;
const POOL_F = `#include <common>
#include <fog_pars_fragment>
uniform vec3 uSun, uSunAt, uSky, uGround; varying vec4 vRoom; varying vec3 vDeep;
vec2 rnd2( vec2 p ) { vec3 q = fract( vec3( p.xyx ) * vec3( .1031, .1030, .0973 ) ); q += dot( q, q.yzx + 33.33 ); return fract( ( q.xx + q.yz ) * q.zy ); }
vec2 rings( vec2 xz ) {
  vec2 s = vec2( 0. ); for ( int k = 0; k < 2; k ++ ) { float sz = k == 0 ? 3.1 : 2.2; vec2 p = xz * sz + float( k ) * 17.3, c = floor( p ), r = rnd2( mod( c, 211. ) ); float t = E_TIME * ( .8 + .35 * r.x ) + r.y * 7., n = mod( floor( t ), 89. ), age = fract( t ); vec2 o = fract( p ) - .5 - ( rnd2( mod( c, 211. ) + n * 3.7 ) - .5 ) * .45;
    float d = length( o ), w = ( d - age * .34 ) * 34.; s += o / ( d + .02 ) * sin( w ) * exp( -w * w * .09 ) * ( 1. - age ) * smoothstep( .5, .4, d ); } return s * E_RAIN;
}
// net of light that the ripples throw on the floor
float net( vec2 p, float t ) { vec2 w = texture2D( uNoise, p * .09 + vec2( t * .011, -t * .008 ) ).rg - .5; float a = texture2D( uNoise, p * .17 + w * .30 + vec2( t * .014, t * .009 ) ).g, b = texture2D( uNoise, p * .19 - w * .26 - vec2( t * .010, t * .016 ) + .37 ).g; float k = clamp( 1. - abs( a - b ) * 5., 0., 1. ); return k * k * k; }
float slab_( vec3 o, vec3 inv, vec3 lo, vec3 hi, inout vec3 n ) { vec3 a = ( lo - o ) * inv, b = ( hi - o ) * inv, m = min( a, b ), x = max( a, b ); float t0 = max( max( m.x, m.y ), m.z ), t1 = min( min( x.x, x.y ), x.z ); if ( t0 > t1 || t0 < 0. ) return 99.; n = t0 == m.y ? vec3( 0., 1., 0. ) : t0 == m.x ? vec3( -sign( inv.x ), 0., 0. ) : vec3( 0., 0., -sign( inv.z ) ); return t0; }
void main() {
  vec3 P = vWpos, V = normalize( P - cameraPosition ); float t = mod( E_TIME, 600. ), dist = distance( P, cameraPosition ), calm = 1. - .7 * E_NIGHT, x0 = vRoom.x, x1 = vRoom.y, z0 = vRoom.z, z1 = vRoom.w, top = vDeep.x;
  vec2 w1 = texture2D( uNoise, P.xz * .23 + vec2( t * .021, t * .013 ) ).rb - .5, w2 = texture2D( uNoise, P.zx * .61 + vec2( -t * .031, t * .022 ) + .3 ).rb - .5;
  vec2 s = ( w1 * .10 + w2 * .075 * smoothstep( 40., 10., dist ) ) * ( .55 + 1.6 * E_WIND ) * calm; if ( E_RAIN > .01 && dist < 34. ) s += rings( P.xz ) * .20;
  vec3 n = normalize( vec3( s.x, 1., s.y ) ), T = refract( V, n, .75 ); T.y = min( T.y, -.05 ); vec3 inv = 1. / ( T + vec3( T.x < 0. ? -1e-4 : 1e-4, 0., T.z < 0. ? -1e-4 : 1e-4 ) );
  // walls and floor, then the steps
  float floor_ = top - vDeep.y, tx = ( ( T.x > 0. ? x1 : x0 ) - P.x ) * inv.x, tz = ( ( T.z > 0. ? z1 : z0 ) - P.z ) * inv.z, ty = ( floor_ - P.y ) * inv.y, d = min( min( tx, tz ), ty ); vec3 m = d == ty ? vec3( 0., 1., 0. ) : d == tx ? vec3( -sign( T.x ), 0., 0. ) : vec3( 0., 0., -sign( T.z ) );
  for ( int i = 0; i < 4; i ++ ) { float k = float( i ); vec3 q; float e = slab_( P, inv, vec3( x1 - 1.7, floor_ - 1., z1 - .46 * ( k + 1. ) ), vec3( x1 + .1, top - .34 * ( k + 1. ), z1 + .1 ), q ); if ( e < d ) { d = e; m = q; } }
  vec3 h = P + T * max( d, 0. ); float under = top - h.y; vec2 f = m.y > .5 ? h.xz : vec2( h.x + h.z, h.y ); vec4 g1 = texture2D( uNoise, f * .21 + vDeep.z ), g2 = texture2D( uNoise, f * .9 + .3 ); vec2 ce = m.y > .5 ? vec2( 1.38, .92 ) : vec2( .92, .46 ), cf = fract( f / ce + vec2( floor( f.y / ce.y ) * .37, 0. ) ) * ce, cd = min( cf, ce - cf );
  vec3 stone_ = mix( vec3( .50, .39, .24 ), vec3( .86, .74, .52 ), clamp( g1.r * .7 + g2.g * .5 - .1, 0., 1. ) ) * ( 1. - .35 * smoothstep( .035, .0, min( cd.x, cd.y ) ) ); stone_ = mix( stone_, vec3( .20, .27, .13 ), smoothstep( .5, .75, g1.g * .6 + g2.r * .4 + .22 * smoothstep( .5, .0, under ) ) * .55 );      // green film on the old stone
  // the sun goes down into the water: bent, held back by the rim, gathered to a net of light
  vec3 S = uSunAt, W = normalize( vec3( S.x * .75, sqrt( max( 1. - .5625 * ( 1. - S.y * S.y ), .05 ) ), S.z * .75 ) ); vec2 q2 = h.xz + W.xz * ( under / W.y ), in_ = min( q2 - vec2( x0, z0 ), vec2( x1, z1 ) - q2 ); float lit = smoothstep( -.03, .10 + under * .05, min( in_.x, in_.y ) ), c = net( h.xz * 1.5 + W.xz * under * 1.5, t ) * smoothstep( .05, .5, under );
  float open_ = mix( .45, 1., smoothstep( 0., .9, min( min( h.x - x0, x1 - h.x ), min( h.z - z0, z1 - h.z ) ) + m.y * .25 ) ); vec3 sky2 = mix( uGround, uSky, .5 + .5 * m.y ) + uSky * .3;
  vec3 L = uSun * ( lit * max( dot( m, W ), .0 ) * ( .62 + 2.6 * c * ( 1. - .5 * E_NIGHT ) ) + .10 ) * envCloud( P ) + sky2 * open_ * .85;
  float path = max( d, 0. ) + under * .75; vec3 thru = exp( -vec3( .74, .115, .135 ) * path ), glow_ = ( uSky * .9 + uSun * .34 * max( S.y, .12 ) * 2. ) * vec3( .026, .205, .20 ) * ( 1. - exp( -path * .52 ) ) * ( 1. - .45 * E_STORM );
  vec3 col = stone_ * L * thru + glow_ * mix( 1., .35, E_NIGHT );
  // the sky on the surface, and the pale terraces behind it
  vec3 R = reflect( V, n ); R = normalize( vec3( R.x, abs( R.y ) + .005, R.z ) ); float nv = 1. - max( dot( -V, n ), 0. ), fr = .02 + .94 * nv * nv * nv * nv * nv; vec3 sky = envSky( R );
  if ( R.z > .05 ) { float k = ( 17. - P.z ) / R.z, yh = P.y + R.y * k; sky = mix( sky, vec3( .60, .44, .26 ) * ( uSun * max( -S.z, 0. ) + uSky * .9 ), smoothstep( 7.6, 6.2, yh + ( w1.x ) * 2. ) * .9 ); }
  float gl = min( dot( R, S ), 1. ); sky += uSun * E_DISC * ( 5. * exp( ( gl - 1. ) * 900. ) + .25 * exp( ( gl - 1. ) * 60. ) ) * mix( 1., .5, E_NIGHT ); sky += E_FLASH * vec3( .75, .82, 1. ) * .8;
  float rim = min( min( P.x - x0, x1 - P.x ), min( P.z - z0, z1 - P.z ) ); col = mix( col, sky, clamp( fr, 0., 1. ) ); col = mix( col, ( uSky * .8 + uSun * .3 ) * vec3( .80, .88, .86 ), smoothstep( .055, .02, rim + w2.x * .06 ) * .35 );
  gl_FragColor = vec4( col * mix( .82, 1., envContact( P, vec3( 0., 1., 0. ) ) ), 1. );
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;
function buildWater(world) {
  const P = [], B = [], D = [], I = []; POOLS.forEach(([x0, x1, z0, z1, y], k) => { for (const [x, z] of [[x0, z0], [x1, z0], [x0, z1], [x1, z1]]) { P.push(x, y - .10, z); B.push(x0, x1, z0, z1); D.push(y - .10, DEEP - (k === 2 ? .7 : 0), k * .31); } const o = k * 4; I.push(o, o + 2, o + 1, o + 1, o + 2, o + 3); });
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('room', new THREE.Float32BufferAttribute(B, 4)); g.setAttribute('deep', new THREE.Float32BufferAttribute(D, 3)); g.setIndex(I);
  const sun = new THREE.Color(), at = new THREE.Vector3(0, 1, 0), sky = new THREE.Color(), ground = new THREE.Color();
  every(() => {
    sun.copy(LIGHT.sun.color).multiplyScalar(LIGHT.sun.intensity / Math.PI); at.subVectors(LIGHT.sun.position, LIGHT.sun.target.position).normalize(); const e = world.environmentIntensity;
    sky.copy(LIGHT.hemi.color).multiplyScalar(LIGHT.hemi.intensity / Math.PI); ground.copy(LIGHT.hemi.groundColor).multiplyScalar(LIGHT.hemi.intensity / Math.PI); sky.r += e * (ENV.top[0] * .5 + ENV.mid[0] * .2); sky.g += e * (ENV.top[1] * .5 + ENV.mid[1] * .2); sky.b += e * (ENV.top[2] * .5 + ENV.mid[2] * .2);
  });
  const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ name: 'rock pools', uniforms: envUniforms({ uSun: { value: sun }, uSunAt: { value: at }, uSky: { value: sky }, uGround: { value: ground } }), vertexShader: POOL_V, fragmentShader: POOL_F, fog: true })); m.name = 'rock pools'; m.renderOrder = .5; addTile(world, m, 170); m.receiveShadow = false; return m;
}

export function buildPools({ world }) { return { stone: buildStone(world), water: buildWater(world) }; }
