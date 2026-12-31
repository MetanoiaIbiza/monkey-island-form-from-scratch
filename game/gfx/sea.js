// The sea: one surface from the beach to the horizon. Moved waves, colour by depth, broken mirror image, sun path, foam, rings.
// Order in this file: small pictures made once at the start - the shape of the waves - the surface - foam on the rocks - the mirror image - all together.
import * as THREE from '../lib/three.js';
import { AREA, COAST, H, cliffAt, tab, seeded } from './terrain.js';
import { buildSpray } from './spray.js';
import { ENV, LIGHT, LAND, GROUND, SEA, GFX, GLSL_LAND, LITE, SCREEN_V, envUniforms, every, frameNo, noiseTex, pickQ, screenPass } from './core.js';

const TAU = Math.PI * 2, f1 = n => n.toFixed(5), clamp = (x, a, b) => Math.min(b, Math.max(a, x)), step01 = (a, b, x) => { const k = clamp((x - a) / (b - a), 0, 1); return k * k * (3 - 2 * k); };

/* ================= small pictures, drawn once by the graphics chip ================= */
// ripples: rg slope of the water (1 = usual steepness), b height. foam: r lace of foam (high = lasts longest), g net of light on the sea floor
const RIPPLES = 60;
function rippleSet() {     // many small waves that repeat after one tile. They run along +x, the long ones stay together, the short ones spread
  const rnd = seeded(77), a = new Float32Array(RIPPLES * 4); let slope = 0, vary = 0;
  for (let i = 0; i < RIPPLES; i++) {
    const k = 2.2 * Math.pow(15, (i + rnd()) / RIPPLES), side = (rnd() + rnd() + rnd() - 1.5) * (.75 + .9 * i / RIPPLES), x = Math.max(1, Math.round(k * Math.cos(side))), y = Math.round(k * Math.sin(side)), l = Math.hypot(x, y), h = Math.pow(l, -1.85) * (.6 + .8 * rnd());
    a.set([x, y, h, rnd() * TAU], i * 4); slope += (h * l * TAU) ** 2 * .10763; vary += h * h * .09158;
  }
  return { a, mean: a.reduce((s, v, i) => i % 4 === 2 ? s + v * .46576 : s, 0), slope: Math.sqrt(slope / 2), vary: Math.sqrt(vary) };
}
function bakePictures(renderer) {
  const make = () => { const rt = new THREE.WebGLRenderTarget(512, 512, { depthBuffer: false, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: true }); rt.texture.anisotropy = LITE ? 2 : 8; return rt; };
  const ripples = make(), foam = make(), set = rippleSet();
  const wave = screenPass(new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms: { uW: { value: set.a } }, vertexShader: SCREEN_V, fragmentShader: `
    varying vec2 vUv; uniform vec4 uW[${RIPPLES}];
    float hill( vec2 p ) {
      p += .012 * vec2( sin( ${f1(TAU)} * ( p.y * 2. + .3 ) ) + .6 * sin( ${f1(TAU)} * ( p.y * 3. + p.x + .7 ) ), sin( ${f1(TAU)} * ( p.x * 2. + .8 ) ) + .5 * sin( ${f1(TAU)} * ( p.x * 3. - p.y * 2. ) ) );
      float h = 0.; for ( int i = 0; i < ${RIPPLES}; i ++ ) h += uW[ i ].z * exp( sin( ${f1(TAU)} * dot( p, uW[ i ].xy ) + uW[ i ].w ) - 1. );
      return h;
    }
    void main() {
      const float e = 1. / 512.; float h = hill( vUv ); vec2 s = ( vec2( hill( vUv + vec2( e, 0. ) ), hill( vUv + vec2( 0., e ) ) ) - h ) / e;
      gl_FragColor = vec4( s / ${f1(set.slope)} * .15 + .5, ( h - ${f1(set.mean)} ) / ${f1(set.vary)} * .16 + .5, 1. );
    }` }));
  const lace = screenPass(new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, vertexShader: SCREEN_V, fragmentShader: `
    varying vec2 vUv;
    vec2 spot( vec2 c, float n, float s ) { c = mod( c, n ) + s; return fract( sin( vec2( dot( c, vec2( 127.1, 311.7 ) ), dot( c, vec2( 269.5, 183.3 ) ) ) ) * 43758.5453 ); }
    float soft( vec2 uv, float n, float s ) { vec2 p = uv * n, c = floor( p ), f = p - c; f = f * f * ( 3. - 2. * f ); return mix( mix( spot( c, n, s ).x, spot( c + vec2( 1., 0. ), n, s ).x, f.x ), mix( spot( c + vec2( 0., 1. ), n, s ).x, spot( c + vec2( 1. ), n, s ).x, f.x ), f.y ); }
    // round holes of all sizes. x: 0 in the middle of a hole, 1 in the skin between the holes, y: 1 on the thread half way between two holes
    vec2 holes( vec2 uv, float n, float s, float even ) {
      vec2 p = uv * n, c = floor( p ), f = p - c; float a = 9., b = 9.;
      for ( int j = -2; j < 3; j ++ ) for ( int i = -2; i < 3; i ++ ) { vec2 g = vec2( float( i ), float( j ) ), h = spot( c + g, n, s ); float r = spot( c + g, n, s + 57. ).x; r = length( g + h - f ) / ( even + ( 1.3 - even ) * r * r ); b = min( b, max( a, r ) ); a = min( a, r ); }
      return vec2( smoothstep( 0., 1.1, a ), 1. - min( b - a, 1. ) );
    }
    void main() {
      vec2 u = vUv, w = vec2( soft( u, 7., 3. ), soft( u, 7., 9. ) ) - .5, v = vec2( soft( u, 19., 13. ), soft( u, 19., 17. ) ) - .5; w = u + .06 * w + .026 * v;
      vec2 A = holes( w, 7., 1., .56 ), B = holes( w, 16., 2., .52 ), C = holes( w, 39., 5., .5 ), D = holes( w, 90., 8., .5 );
      // foam is a skin full of holes: here large ones, there small ones, and threads between them
      float n = soft( u, 5., 41. ) * .6 + soft( u, 11., 43. ) * .4, t = smoothstep( .35, .7, soft( w, 4., 61. ) );
      float l = mix( A.x, 1., t * .7 ) * ( .40 + .60 * B.x ) * ( .62 + .38 * C.x ) * ( .80 + .20 * D.x ) * ( .74 + .5 * n );
      // the threads: those between the large holes are the thickest and the last ones to go
      float a = A.y * A.y, b = pow( B.y, 1.8 ), c = pow( C.y, 1.5 ), k = max( max( a * ( .62 + .38 * n ) * ( .86 + .14 * c ), ( .48 + .45 * n ) * b * ( .8 + .2 * c ) ), ( .26 + .44 * n ) * c ) * ( .72 + .56 * n ) * ( .92 + .16 * D.x );
      l = .66 * l + .52 * k; gl_FragColor = vec4( clamp( ( ( 3.022 - 2.448 * l ) * l + .516 ) * l - .082, 0., 1. ), 0., n, 1. );      // the curve spreads the values evenly: half cov, half of the water white
    }` }));
  // net of light: a grid of light rays that a wavy surface bends. Where the rays come together it is bright (old area : new area of each small triangle)
  const RAYS = LITE ? 160 : 240, G = new THREE.PlaneGeometry(1.4, 1.4, RAYS, RAYS), rnd = seeded(5), few = new Float32Array(56); G.deleteAttribute('normal'); G.deleteAttribute('uv');
  for (let i = 0; i < 14; i++) { const k = 2.2 + 5.6 * i / 13, an = rnd() * TAU, x = Math.round(k * Math.cos(an)), y = Math.round(k * Math.sin(an)), l = Math.max(1, Math.hypot(x, y)); few.set([x, y, .0175 / Math.pow(l, 1.05), rnd() * TAU], i * 4); }
  const light = new THREE.Mesh(G, new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, transparent: true, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, uniforms: { uW: { value: few } },
    vertexShader: `uniform vec4 uW[ 14 ]; varying vec4 vP; void main() { vec2 p = position.xy + .5, d = vec2( 0. ); for ( int i = 0; i < 14; i ++ ) d += uW[ i ].z * uW[ i ].xy * cos( ${f1(TAU)} * dot( p, uW[ i ].xy ) + uW[ i ].w ); vP = vec4( p, p + d ); gl_Position = vec4( vP.zw * 2. - 1., 0., 1. ); }`,
    fragmentShader: `varying vec4 vP; void main() { vec2 a = dFdx( vP.xy ), b = dFdy( vP.xy ); gl_FragColor = vec4( 0., clamp( abs( a.x * b.y - a.y * b.x ) * ${f1(512 * 512)} * .16, 0., .9 ), 0., 0. ); }` })); light.frustumCulled = false;
  const rays = screenPass(light.material); rays.draw = r => { const old = r.getRenderTarget(), au = r.shadowMap.autoUpdate, ac = r.autoClear; r.shadowMap.autoUpdate = false; r.autoClear = false; r.setRenderTarget(foam); r.render(light, new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1)); r.setRenderTarget(old); r.shadowMap.autoUpdate = au; r.autoClear = ac; };
  const draw = () => { wave.draw(renderer, ripples); lace.draw(renderer, foam); rays.draw(renderer); }; draw();
  return { ripples: ripples.texture, foam: foam.texture, draw };
}
// the coast as a strip: for each x where the sea begins (r), how the line slants (g), beach 0 .. cliff 1 (b), how high the rocks out at sea stand against the sky (a, filled in at the first frame)
const X0 = -360, X1 = 190, STRIP = 512;
const shoreZ = x => { let s = 0; for (let k = -4; k < 5; k++) s += tab(COAST, x + k * 1.6) * (5 - Math.abs(k)); return s / 25; };      // waves do not follow every corner of the shore
function coastStrip() {
  const a = new Uint16Array(STRIP * 4), h = THREE.DataUtils.toHalfFloat;
  for (let i = 0; i < STRIP; i++) { const x = X0 + (X1 - X0) * (i + .5) / STRIP; a[i * 4] = h(shoreZ(x)); a[i * 4 + 1] = h((shoreZ(x + 1.5) - shoreZ(x - 1.5)) / 3); a[i * 4 + 2] = h(cliffAt(x)); }
  const t = new THREE.DataTexture(a, STRIP, 1, THREE.RGBAFormat, THREE.HalfFloatType); t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; return t;
}

/* ================= the shape of the waves: the same in GLSL (vertices) and in JS (heightAt) ================= */
// open sea: [length in metres, height in a storm, turned away from the wind (rad), how much of it is there in a light breeze]
const SWELL = [[27, .50, .10, .08], [16, .30, -.36, .22], [9.4, .165, .52, .4], [5.7, .085, -.78, .6], [3.5, .046, .24, .75]];
const WIND = Math.atan2(.866, .5);      // the waves always come from the open sea
const swell = SWELL.map(([len, high, side, soft]) => { const k = TAU / len; return { x: Math.cos(WIND + side) * k, z: Math.sin(WIND + side) * k, w: Math.sqrt(9.81 * k), high, soft }; });
const uSwell = new Float32Array(20);    // per wave: direction times 2 pi / length, phase, height
const uBeat = new Float32Array(4);      // phases of: small waves at the beach, the slow run up the beach, two slow groups that make waves come in sets
const NEAR = 30;                        // from here on (metres to the shore) the waves turn towards the beach
const BOAT = [13, -6.5, 1.25];          // where it is moored: x, z, turned by
const REACH = [3.4, 1.9];               // the beach has a steep lip where the sea begins. So that the waves run over it onto the flat sand they reach this many times higher than shoreReach says (calm, storm)
const ROOT = 3.7, LEAN = .72, CREST = .975;      // beach waves: how close they follow each other, how far they lean forward, where in the wave its crest is (CREST + LEAN sin CREST = pi / 2)
const GLSL_TOP = `float reachTop() { return ( .06 + .2 * E_WAVES ) * mix( ${f1(REACH[0])}, ${f1(REACH[1])}, E_WAVES ); }     // height up to which the waves run on the beach`;
export const GLSL_WAVES = `
uniform vec4 uSwell[ 5 ]; uniform vec4 uBeat, uBoat; uniform sampler2D uCoast;
${GLSL_TOP}
// open sea at p: height, slope x, slope z. cell: size of the triangles here; waves too short for them are left out
vec3 openSea( vec2 p, float cell ) {
  vec3 o = vec3( 0. ); float g1 = 1. + .42 * sin( dot( p, vec2( .031, .054 ) ) - uBeat.z ), g2 = 1. + .42 * sin( dot( p, vec2( -.047, .029 ) ) - uBeat.w );
  for ( int i = 0; i < 5; i ++ ) {
    vec4 w = uSwell[ i ]; float q = dot( p, w.xy ) - w.z, u = .5 + .5 * sin( q ), a = w.w * ( i == 0 || i == 2 || i == 4 ? g1 : g2 ) * ( 1. - smoothstep( .7, 1.5, cell * length( w.xy ) ) );
    o += a * vec3( 2. * u * u - .75, 2. * u * cos( q ) * w.xy );     // u squared: pointed crests, wide valleys
  }
  return o;
}
vec2 beachWay;                // set by seaAt: towards the shore, for the slope of the beach waves
// the whole surface at p: height, slope x, slope z | b: metres to the shore, place in the beach wave, its height, slow run up the beach | g: height of the ground, cliff 0..1
vec3 seaAt( vec2 p, float cell, out vec4 b, out vec2 g ) {
  vec2 lo = vec2( ${AREA.x0}., -400. ) - p, hi = p - vec2( ${AREA.x1}., ${AREA.z1}. ); float land = 1. - smoothstep( -4., 3., max( max( lo.x, lo.y ), max( hi.x, hi.y ) ) );   // around the map there is only sea
  vec4 co = texture2D( uCoast, vec2( ( p.x - ( ${X0}. ) ) / ${X1 - X0}., .5 ) ); float ca = inversesqrt( 1. + co.g * co.g ), s = mix( 300., ( co.r - p.y ) * ca, land );
  float ground = mix( -30., landAt( p ).x, land ), dep = -ground, near = ( 1. - smoothstep( 8., ${NEAR}., s ) ) * ( 1. - co.b );
  vec2 d = p - uBoat.xy; float lee = 1. - .8 * exp( -dot( d, d ) * .04 ) * smoothstep( .3, .8, E_WAVES );      // the moored boat lies in calmer water
  vec3 w = openSea( p, cell ) * smoothstep( -.2, 3.2, dep ) * ( 1. - .62 * near ) * lee;
  float slow = textureLod( uNoise, p * .013, 0. ).r * 11., sm = textureLod( uNoise, p * .013, 3.5 ).r * 11., root = sqrt( max( s, 0. ) + .4 );
  // small waves that come in, get steep and break: the front is short, the back is long. Their slope is worked out for every dot (SEA_F), so the front stays crisp between two corners of the net
  float q = uBeat.x + sm + ${f1(ROOT)} * root, u = .5 + .5 * sin( q + ${f1(LEAN)} * sin( q ) ), sets = .5 + .5 * sin( uBeat.y + sm + s * .14 );
  float a = ( .055 + .37 * E_WAVES + .19 * E_WAVES * E_WAVES ) * ( .42 + .58 * sets ) * near * lee * smoothstep( .1, 1.3 + 2.7 * E_WAVES, s );
  a = min( a, max( dep, 0. ) * .55 ) * ( 1. - smoothstep( .35, .9, cell / root ) );
  w.x += 2. * a * ( u * u - .375 ); beachWay = ca * vec2( co.g, -1. );
  w.x += shoreReach( p ) * mix( ${f1(REACH[0])}, ${f1(REACH[1])}, E_WAVES ) * ( 1. - smoothstep( 0., 1.6, dep ) ) * land;                     // the edge of the water runs up and down the beach
  b = vec4( s, q, a, uBeat.y + slow ); g = vec2( ground, co.b * land ); return w;
}
`;

/* ================= the surface ================= */
// a fan of triangles in front of the camera: rows are narrow near the eye and wide far away. x: -1 .. 1 across the view, y: distance, z: length of the triangles there
function fanGeometry(cols, near, grow) {
  const rows = [0]; let r = 0; while (r < 9000) { const s = r > 120 ? r * .2 : Math.max(near, r * grow); r += s; rows.push(r); }
  const P = [], I = [], n = rows.length;
  for (let j = 0; j < n; j++) for (let i = 0; i <= cols; i++) P.push(i / cols * 2 - 1, rows[j], j ? rows[j] - rows[j - 1] : near);
  for (let j = 0; j < n - 1; j++) for (let i = 0; i < cols; i++) { const a = j * (cols + 1) + i, b = a + cols + 1; I.push(a, b, a + 1, a + 1, b, b + 1); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I); return g;
}

// rotated, scaled copies of the ripple picture: [metres per tile, turned (rad), speed in m/s]
const LAYERS = [[3.3, .34, .36], [12.5, -.30, .85], [44, .12, 2.6]];
const layerM = ([, turn]) => { const a = WIND + turn, c = Math.cos(a), s = Math.sin(a); return `mat2( ${f1(c)}, ${f1(-s)}, ${f1(s)}, ${f1(c)} )`; };   // world -> picture (columns)

const SEA_V = `#include <common>
#include <fog_pars_vertex>
${GLSL_LAND}
${GLSL_WAVES}
uniform vec4 uFan;             // middle of the view (rad), half its width (rad), nearest distance, stretch of all distances
varying vec4 vA, vB, vC;       // A: slope xz, height of the wave, sun through the clouds | B: metres to the shore, place in the beach wave, its height, slow run up | C: roughness, cliff, ground height, patches
varying vec3 vLobe;            // edge of the water in tongues | way to the shore
void main() {
  float an = uFan.x + position.x * uFan.y, r = min( uFan.z + position.y * uFan.w, 8900. ), cell = max( position.z * uFan.w, r * uFan.y * FAN_STEP );
  vec2 p = cameraPosition.xz + vec2( sin( an ), cos( an ) ) * r, g; vec3 w = seaAt( p, cell, vB, g );
  vA = vec4( w.yz, w.x, envCloud( vec3( p.x, 0., p.y ) ) );
  // gusts make the water dark and rough, between them lie smooth streaks
  float gust = texture2D( uNoise, p * vec2( .0051, .0083 ) - vec2( E_WINDX, E_WINDZ ) * mod( E_WINDT * .006, 1. ) ).r, slick = texture2D( uNoise, p.yx * vec2( .0072, .0023 ) + .37 ).r;
  vC = vec4( mix( .55, 1.5, smoothstep( .3, .75, gust ) ) * mix( .38, 1., smoothstep( .36, .52, slick + .28 * E_WAVES ) ), g.y, g.x, texture2D( uNoise, p * .021 + .11 ).r );
  vLobe = vec3( textureLod( uNoise, p * .055 + vec2( 0., mod( E_TIME * .0021, 1. ) ), 1. ).r, beachWay );
  // where a wave has just left the sand the surface stays on the ground as a thin film
  float beach = ( 1. - g.y ) * smoothstep( .4, .1, w.x - g.x ), y = mix( w.x, max( w.x, min( g.x, reachTop() ) + .012 ), step( .01, beach ) );
  vec4 mvPosition = viewMatrix * vec4( p.x, y, p.y, 1. ); gl_Position = projectionMatrix * mvPosition;
  if ( beach > 0. && mvPosition.z < -.5 ) {     // the ground is drawn with coarse triangles: water less than a hand below it still counts as above, so the edge of the water is where the shader wants it and not where two triangles meet
    vec3 to = mvPosition.xyz; float l = length( to ); vec4 q = projectionMatrix * vec4( to * ( 1. - beach * min( .12 / max( cameraPosition.y - y, .05 * l ), .5 ) ), 1. ); gl_Position.z = q.z / q.w * gl_Position.w;
  }
  #include <fog_vertex>
}`;

const SEA_F = `#include <common>
#define ROOT ${f1(ROOT)}
#define LEAN ${f1(LEAN)}
#define CREST ${f1(CREST)}
#include <fog_pars_fragment>
${GLSL_LAND}
uniform sampler2D uRipple, uFoam, uMirror, uCoast; uniform mat4 uMirrorM; uniform vec4 uFlow[ 3 ];
uniform vec3 uLightDir, uGlow, uGlint, uDeep, uBed, uWeed, uSoup, uFoamCol, uRock; uniform vec4 uBoat, uMoor[ 2 ], uBeat; uniform float uNet;
varying vec4 vA, vB, vC; varying vec3 vLobe;
${GLSL_TOP}
// way along the beach in metres for a height above the sea: steep below the lip, nearly flat above it
float run( float h ) { return min( h + .4, 0. ) * 4. + clamp( h, -.4, .25 ) * 2.6 + max( h - .25, 0. ) * 15.; }
// height of the ground once more, but rounded: four readings make a curved surface out of the straight triangles of the land, so the edge of the water has no corners
float softLand( vec2 p ) {
  vec2 n = vec2( textureSize( uLand, 0 ) ), q = ( p - vec2( ${AREA.x0}., ${AREA.z0}. ) ) / vec2( ${AREA.x1 - AREA.x0}., ${AREA.z1 - AREA.z0}. ) * n - .5, f = fract( q ), u = 1. - f, i = q - f + .5, w0 = u * u * u / 6., w1 = ( 4. - 3. * f * f * ( 2. - f ) ) / 6., w3 = f * f * f / 6., g = w0 + w1;
  vec4 a = vec4( i - 1. + w1 / g, i + 1. + w3 / ( 1. - g ) ) / n.xyxy; return mix( mix( texture2D( uLand, a.zw ).x, texture2D( uLand, a.xw ).x, g.x ), mix( texture2D( uLand, a.zy ).x, texture2D( uLand, a.xy ).x, g.x ), g.y );
}
const mat2 M1 = ${layerM(LAYERS[0])}, M2 = ${layerM(LAYERS[1])}, M3 = ${layerM(LAYERS[2])};

vec3 hash3( vec2 p ) { vec3 q = fract( vec3( p.xyx ) * vec3( .1031, .1030, .0973 ) ); q += dot( q, q.yxz + 33.33 ); return fract( ( q.xxy + q.yzz ) * q.zyx ); }
// rings of rain drops: slope of the water
vec2 dropRings( vec2 p, float rate ) {
  vec2 c = floor( p ), f = p - c - .5; vec3 h = hash3( c ); float t = E_TIME * rate + h.z * 7., k = fract( t ); h = hash3( c + 19.7 * mod( floor( t ), 61. ) );
  vec2 d = f - ( h.xy - .5 ) * .55; float r = length( d ), e = r - k * .4; return d / max( r, .02 ) * sin( e * 60. ) * smoothstep( .11, 0., abs( e ) ) * ( 1. - k ) * step( h.z, E_RAIN * 1.2 );
}
// somebody stands in the water: rings run away from the legs
vec2 stir( vec3 feet, float size, vec2 p, float level ) {
  vec2 d = p - feet.xz; float r = length( d ); if ( r > 4. ) return vec2( 0. );
  return d / max( r, .02 ) * cos( r * 13. - mod( E_TIME * 7., 6.2831853 ) ) * exp( -r * 1.25 ) * smoothstep( size * .4, size, r ) * .26 * smoothstep( -.01, .06, level - feet.y );
}
// foam around one leg
float collar( vec4 leg, float size, vec2 p ) { float r = length( p - leg.xz ); return 1. - smoothstep( size * .8, size + .09, r ); }
// soft dark reflection of a standing figure: how much of it lies in direction r from p
float figure( vec3 c, float wide, float tall, vec2 p, vec3 r ) {
  vec2 d = c.xz - p; float t = dot( d, r.xz ) / max( dot( r.xz, r.xz ), 1e-3 ); if ( t < 0. ) return 0.;
  return 1. - smoothstep( .55, 1.2, length( vec2( length( d - r.xz * t ) / wide, r.y * t / tall * 1.9 - .9 ) ) );
}

void main() {
  vec2 p = vWpos.xz; vec3 eye = cameraPosition - vWpos; float dist = length( eye ); vec3 v = eye / dist;
  float s = vB.x, cliff = vC.y, ruf = vC.x, level = vA.z, tongue = 0., ground = vC.z;
  if ( s < 16. && cliff < .5 && dist < 90. ) { ground = softLand( p ); tongue = ( texture2D( uNoise, p * .19 + vLobe.x * .06 ).r - .5 ) * ( 1.3 + 3.2 * E_WAVES * E_WAVES ); } else if ( s < 45. ) ground = landAt( p ).x;      // tongue: the edge of the water runs out in small tongues, some a hand, some a step further than the rest
  float dep = level - ground, px = dist * .0016 / max( v.y, .06 );     // px: how many metres of water one dot of the screen covers
  // the boat in its own frame (x across, y along). off: metres to its hull, which is pointed at both ends
  // uMoor: the two boats at anchor that are nearest to the eye. A dot of the sea belongs to one boat at a time
  vec4 ship = uBoat; for ( int i = 0; i < 2; i ++ ) { vec2 d = p - uMoor[ i ].xy; if ( dot( d, d ) < 49. ) ship = uMoor[ i ]; }
  vec2 hull = p - ship.xy; hull = vec2( hull.x * ship.z - hull.y * ship.w, hull.x * ship.w + hull.y * ship.z ); float off = 9.;
  if ( dot( hull, hull ) < 49. ) { vec2 q = abs( hull ); float e = min( q.y / 3.02, 1. ), w = pow( max( 1. - pow( e + 1e-4, 2.6 ), 0. ), .77 ); off = q.y > 3.02 ? length( vec2( q.x, q.y - 3.02 ) ) : ( q.x - w ) * mix( 1., .72, e * e ); }

  /* ---- slope of the surface: moved waves + three sizes of ripples ---- */
  float near = 1. - smoothstep( 35., 75., dist ), flatten = .3 + .7 * smoothstep( 0., .6, dep );
  float a1 = ( .078 + .07 * E_WAVES ) * ( .45 + .55 * ruf ) * near * flatten, a2 = ( .05 + .05 * E_WAVES + .13 * E_WAVES * E_WAVES ) * ruf * flatten, a3 = ( .020 + .115 * E_WAVES ) * ( .6 + .4 * ruf ) * smoothstep( 0., 2.5, dep );
  // from: the look goes down on the water from above, from a cliff or a tower. There the dots of the screen lie close together even far out, and the ripples stay to be seen: without them only broad soft patches would be left. row: metres into the part where they lie in rows
  float from = smoothstep( .05, .12, v.y ), row = min( dist - 95., ( .075 - v.y ) * 900. );
  vec2 p3 = M3 * p; vec4 w2 = texture2D( uRipple, row < 0. ? M2 * p * ${f1(1 / LAYERS[1][0])} + uFlow[ 1 ].xy : vec2( log2( dist ) * .9 - uFlow[ 1 ].x * 2., atan( v.x, v.z ) * 3.2 ), .4 + .7 * E_WAVES ), w3 = texture2D( uRipple, p3 * ${f1(1 / LAYERS[2][0])} + uFlow[ 2 ].xy, .3 );
  // far away these waves are smaller than a dot of the screen. There the same picture lies in rows before the eye, so the water still breaks up into fine short dashes; where one takes over from the other both are gone
  w2 = mix( vec4( .5 ), w2, smoothstep( 0., 18., abs( row ) ) ); float mid = smoothstep( 20., 70., dist ) * ( 1. - from );
  vec2 sl = vA.xy * mix( 1., .55, smoothstep( 25., 110., dist ) * ( 1. - .8 * from ) ) + ( ( row > 0. ? v.xz * ( w2.x - .5 ) * 1.3 : ( w2.xy - .5 ) * M2 ) * a2 * mix( 1., .62, mid ) + ( w3.xy - .5 ) * M3 * a3 * mix( 1., .6, smoothstep( 20., 90., dist ) ) ) * 6.67;
  // the smallest ripples, in two sizes that run across each other: without them the water looks like glass
  if ( near > 0. ) { vec2 q1 = M1 * p * ${f1(1 / LAYERS[0][0])}; sl += ( texture2D( uRipple, q1 + uFlow[ 0 ].xy ).xy - .5 ) * M1 * a1 * 6.67;
    if ( dist < 30. ) sl += ( texture2D( uRipple, ( M2 * p ) * .83 - uFlow[ 0 ].yx * 1.7 ).xy - .5 ) * M2 * a1 * 4.4 * ( 1. - smoothstep( 12., 30., dist ) ); }
  float shoal = 1. - smoothstep( .02, .42, dep ); sl *= 1. - .6 * shoal;      // a hand's depth of water over sand lies almost still: a mirror
  if ( E_RAIN > .02 && dist < 26. ) sl += smoothstep( 26., 8., dist ) * .6 * ( dropRings( p * 2.3, 1.3 ) + dropRings( p * 3.7 + 4.7, 1.6 ) );
  // somebody swims: the water closes around the whole body, not around the legs, and he pushes rings away. corps: metres to the body
  float corps = 9.; if ( dist < 30. && abs( level - E_YOU.y - 1.5 ) < .7 ) {
    vec2 back = ( uOcc[ 1 ].xz + uOcc[ 3 ].xz ) * .5 - E_YOU.xz, d = p - E_YOU.xz + back * .3, b = back * .9; d -= b * clamp( dot( d, b ) / max( dot( b, b ), 1e-3 ), 0., 1. ); float r = length( d ); corps = r - .21;
    sl += d / max( r, .02 ) * cos( corps * 11. - mod( E_TIME * 5., 6.2831853 ) ) * exp( -max( corps, 0. ) * 1.1 ) * smoothstep( -.05, .08, corps ) * .34 * smoothstep( 4., 2., corps );
    if ( dist < 30. ) sl += stir( E_DOG, .26, p, level );
  } else if ( dist < 30. ) sl += stir( E_YOU, .2, p, level ) + stir( E_DOG, .26, p, level );
  if ( off < 3. && dist < 18. ) { vec2 g = hull / vec2( .85, 8.7 ); g = normalize( vec2( g.x * ship.z + g.y * ship.w, g.y * ship.z - g.x * ship.w ) + 1e-4 ); sl += g * cos( off * 7. - mod( E_TIME * 3., 6.2831853 ) ) * exp( -max( off, 0. ) * 1.7 ) * ( .025 + .08 * E_WAVES ) * smoothstep( 18., 8., dist ); }
  // the wave that comes in to the beach. steep: its slope (above 0 on the front, which looks at the beach), behind: 0 at the crest .. 1 at the next one out at sea, front: 0 at the crest .. 1 at the foot
  float root = 1., crest = .5, steep = 0., turn = 0., behind = 1., front = 3.2, strong = 0., breaks = 1., broken = 0.;
  if ( vB.z > .0005 ) {
  root = sqrt( max( s, 0. ) + .4 ); float lean = vB.y + LEAN * sin( vB.y ); crest = .5 + .5 * sin( lean ); steep = 2. * vB.z * crest * cos( lean ) * ( 1. + LEAN * cos( vB.y ) ) * ROOT * .5 / root;
  turn = mod( vB.y - CREST, 6.2831853 ); behind = turn * .15915; front = ( 6.2831853 - turn ) * .5128; float usual = .055 + .37 * E_WAVES + .19 * E_WAVES * E_WAVES;
  strong = smoothstep( .40, .72, vB.z / ( usual * max( smoothstep( .1, 1.3 + 2.7 * E_WAVES, s ), .02 ) ) ); breaks = ( 1.7 + 6.5 * E_WAVES ) * ( .45 + 1.1 * vLobe.x ); broken = strong * smoothstep( breaks, breaks * .45, s );
  sl += vLobe.yz * steep * 1.25; }
  // what the eye cannot see any more as single ripples makes the surface rough
  float rough = sqrt( .0004 + a1 * a1 * .12 + a2 * a2 * smoothstep( 15., 90., dist ) + a3 * a3 * smoothstep( 140., 480., dist ) ) + E_RAIN * .03 + .012 * shoal;
  vec3 n = normalize( vec3( -sl.x, 1., -sl.y ) );

  /* ---- mirror image and Fresnel ---- */
  float nv = clamp( dot( n, v ), 0., 1. ), flat3 = ( 1. - nv ) * ( 1. - nv ) * ( 1. - nv ), fr = .02 + .98 * flat3 * ( 1. - nv ) * ( 1. - nv ) / ( 1. + 7. * rough ); fr = mix( fr, .03 + .9 * flat3, .55 * shoal * ( 1. - .85 * E_STORM ) );
  vec3 r = reflect( -v, n ); float under = clamp( -r.y * 3.5, 0., 1. ) * ( 1. - smoothstep( 12., 45., dist ) );      // under: the back of a wave mirrors only the next wave
  r.y = max( r.y, mix( .07, .01, smoothstep( 10., 60., dist ) ) ) + rough * 1.7;       // of a rough sea the eye sees the sides that are turned towards it: they mirror higher parts of the sky
  #if SEA_Q > 0
    vec4 mq = uMirrorM * vec4( vec3( p.x, 0., p.y ) + r * ( 5. + dist * 1.1 ), 1. ); vec2 mu = clamp( mq.xy / max( mq.w, .01 ), .004, .996 );
    vec3 sky = textureLod( uMirror, mu, min( rough * 26. + .8 + 1.0 * smoothstep( 2., 24., dist ), 3.5 ) ).rgb;
    // the many small ripples mix cloud and blue sky: a white cloud never lies in the water as a hard white patch. Only while the sun is low the bright sky keeps its glow
    float lum = dot( sky, vec3( .3, .5, .2 ) ), most = dot( E_HOR, vec3( .3, .5, .2 ) ) * mix( .52, 1., max( E_GILD, shoal * ( .85 - .8 * E_STORM ) ) ); sky *= ( min( lum, most ) + .3 * max( lum - most, 0. ) ) / max( lum, .01 );
  #else
    r = normalize( r ); vec3 sky = envSky( r );
    { float t = ( -485. - p.y ) / min( r.z, -.02 ); vec2 q = vec2( p.x + r.x * t, max( r.y, .8 * v.y ) * t ); float top = texture2D( uCoast, vec2( ( q.x - ( ${X0}. ) ) / ${X1 - X0}., .5 ) ).a; sky = mix( sky, envAir( uRock, vec3( q.x, q.y, -485. ) ), .85 * ( 1. - smoothstep( top * .6, top * 1.1 + 6., q.y ) ) * smoothstep( .5, 16., top ) * step( r.z, -.02 ) * smoothstep( -484., -420., p.y ) ); }      // not for the sea behind the rock
  #endif
  sky *= mix( vec3( .86, .96, 1.05 ), vec3( 1. ), max( E_GILD, E_NIGHT ) );      // by day the sea gives back less of the warm haze over the horizon
  if ( dist < 30. && min( E_YOU.y, E_DOG.y ) < 1. ) { float f = figure( E_YOU, .26, 1.8, p, r ) * step( E_YOU.y, 1. ), g = figure( E_DOG, .24, .68, p, r ) * step( E_DOG.y, 1. ); sky *= 1. - .75 * max( f, g ); }

  /* ---- inside the water: red goes first, the ground shows through at the edge ---- */
  // behind the lip of the beach a flat look goes past the sand and never meets the sea floor that is drawn: the bright sky behind it must not shine through the water. k: metres below the surface along the look
  float past = 0.; if ( s < 16. && cliff < .5 && dep > -.15 && dep < 1.2 && v.y < .4 ) {
    vec2 w = v.xz / max( v.y, .04 ); float k = max( dep, 0. ) + .1; past = smoothstep( 0., .03, vWpos.y - k - landAt( p - w * k ).x ) * smoothstep( -.10, .10, vWpos.y - max( landAt( p - w ).x + 1., landAt( p - w * 2.4 ).x + 2.4 ) ); }
  float deepC = min( dep, 1. ) + max( dep - 1., 0. ) * .52, way = max( deepC, .5 * past ) * ( 1. + .45 / max( v.y, .3 ) ) * ( 1. + 1.2 * E_STORM ); vec3 through = exp( -vec3( .46, .112, .088 ) * way );
  float weed = smoothstep( .5, .62, vC.w + .22 * ( w2.b - .5 ) ) * smoothstep( 1.5, 3., dep ); vec3 bed = mix( uBed, uWeed, weed );
  float keep = through.r * ( 1. - smoothstep( .75, 1.2, dep ) ) * ( 1. - past );
  vec3 body = uDeep * ( .82 + .36 * vC.w ) * ( 1. - through ) + bed * ( through - keep );
  body *= 1. + clamp( ( w2.b - .5 ) * 2. + ( w3.b - .5 ) * 2.5, -.7, .9 ) * ( .12 + .6 * E_WAVES ) * smoothstep( .2, 1.5, dep );      // the small waves: light tops, dark valleys
  if ( dep < 7. && dist < 70. && uNet > .01 ) {     // net of light on the sea floor: where the eye really looks at the floor
    vec2 b = p - v.xz / max( v.y, .12 ) * max( dep, 0. ) * .8 + sl * dep * .6;
    float net = texture2D( uFoam, b * .31 + uFlow[ 0 ].zw ).g, soft = smoothstep( 0., .0015, E_MIST );      // in mist one net is enough, its light is soft anyway
    if ( soft < 1. ) net = min( net, mix( texture2D( uFoam, b * vec2( .35, .29 ) - uFlow[ 1 ].zw ).g, 1., soft ) ); net *= 1. - .5 * soft;
    body += bed * through * vec3( 1., .92, .78 ) * net * uNet * vA.w * smoothstep( .02, .5, dep ) * exp( -dep * .28 ) * ( 1. - smoothstep( 25., 70., dist ) );
  }
  sky *= mix( vec3( 1. ), vec3( .50, .68, .78 ), E_STORM * .85 ); sky = mix( sky, uDeep * 1.5 + uBed * .25, under * .7 );
  float toLight = max( dot( -v, uLightDir ), 0. ), thin = max( vA.z, 0. ) * ( .5 + .5 * smoothstep( 0., .3, length( vA.xy ) ) ); body += uSoup * ( thin * ( .5 + 2.2 * toLight * toLight * toLight ) + smoothstep( .02, .34, steep ) * crest * crest * min( vB.z * 7., 1. ) * ( 1. - .7 * broken ) * ( 1.5 + 2. * toLight * toLight ) );   // light shines through the crests

  /* ---- foam: first how much of it (cov), then the lace decides where ---- */
  vec2 ride = p + vLobe.yz * sin( vB.w ) * ( .75 + .8 * E_WAVES ) * ( 1. - smoothstep( 2., 9., s ) );      // the foam rides up and down the beach with the water
  float far = smoothstep( 17., 25., dist ), blur = smoothstep( .015, .16, px ), wide_ = texture2D( uFoam, p3 * vec2( .13, .10 ) + uFlow[ 2 ].zw ).r, lace = wide_;      // two sizes of lace: the large one tears holes into the small one
  if ( dist > 25. ) lace = wide_ = mix( wide_, texture2D( uFoam, p3 * vec2( .052, .043 ) ).r, smoothstep( 25., 60., dist ) );      // far away the cells are larger
  if ( far < 1. ) lace = mix( texture2D( uFoam, ride * .4 + uFlow[ 2 ].zw ).r * ( .52 + .8 * wide_ ), wide_, far );
  float cut = ( .018 + .055 * E_WAVES ) * smoothstep( .32, .7, vLobe.x ), edge = dep - cut, out_ = mix( run( level - cut ) - run( ground ) + tongue, edge * 1.4, cliff );      // out_: metres to the edge of the water, which has tongues
  // sand that a wave has just left. since: time after the water ran back, from the same curve as shoreReach
  float film = 0.; if ( out_ < .3 && s < 14. && cliff < .5 ) {
    float q = ( ground + cut - tongue * .06 ) / reachTop(), k = clamp( q, 0., 1. ); k = sqrt( k ) * ( .79 + .21 * pow( k + 1e-4, .78 ) ); float since = mod( vB.w - 3.1415927 + asin( clamp( 2. * k - 1., -1., 1. ) ), 6.2831853 );
    film = exp( -since * 1.1 ) * smoothstep( 1.02, .94, q ) * ( 1. - 2. * cliff );
  }
  float rise = smoothstep( -.5, .7, cos( vB.w ) ), line = max( .09 + .20 * E_WAVES + .07 * rise, px * 2.2 );      // rise: 1 while the water runs up
  float cov = max( ( 1. - smoothstep( line * .3, line * 1.3, out_ ) ) * ( .80 + .2 * rise ), ( 1. - smoothstep( 0., 1.9 + 3. * E_WAVES + px, out_ ) ) * ( .34 + .40 * rise ) ), wetIn = max( past, smoothstep( 0., max( .24, px * .5 ), out_ ) );      // wetIn: 1 in the water, 0 on the sand
  // breaking waves: foam falls from the crest down the front, behind the wave it stays and tears into lace
  float tip = 0.; if ( strong > 0. ) { float ragged = ( lace - .5 ) * .5; cov = max( cov, broken * ( 1. - smoothstep( broken * 1.25 - .15, broken * 1.25 + .1, front + ragged ) ) * step( front, 1.4 ) );
  cov = max( cov, sqrt( broken ) * pow( 1. - behind, 1.7 ) * ( .74 + .2 * blur ) );
  float heavy = smoothstep( .5, 1., E_WAVES ); if ( heavy > 0. ) cov = max( cov, heavy * strong * ( 1. - smoothstep( 18., 32., s ) ) * max( .80 * pow( 1. - behind, 3. ), .74 * ( 1. - smoothstep( .05, .85, front ) ) ) );      // rough sea: the rows behind carry foam on their backs too
  tip = strong * ( 1. - smoothstep( breaks, breaks * 1.6, s ) ) * smoothstep( .30, .48, vLobe.x ) * ( 1. - smoothstep( 0., .10 + .3 * E_WAVES + px * 1.6, min( turn, 6.2831853 - turn ) * root / ( ROOT * .5 ) ) ); cov = max( cov, tip * .95 ); }      // the lip that is about to fall
  cov = max( cov, cliff * max( ( 1. - smoothstep( .3, 1.6 + 4. * E_WAVES, dep * .8 ) ) * ( .45 + .35 * sin( vB.w * 2. ) ), ( 1. - smoothstep( .5, 1.8 + 3.6 * E_WAVES, s ) ) * ( .56 + .2 * E_WAVES + .22 * sin( vB.w * 2. ) ) ) );      // the swell never rests at the foot of a cliff
  cov = max( cov, .54 * E_WAVES * E_WAVES * ( 1. - smoothstep( 8., 28., s ) ) * mix( smoothstep( .05, .5, dep ), .86, E_STORM ) );      // in a storm the whole surf is full of foam
  // white caps: near ones on the crests, far ones as small dashes that come and go
  float wild = smoothstep( .38, .95, E_WAVES + .1 * ( ruf - 1. ) ), dash = 0.;
  if ( wild > 0. ) {
    float c = smoothstep( .55, .92, w3.b - .35 * ( w3.x - .5 ) + .11 * vA.z / ( .26 * E_WAVES + .84 * E_WAVES * E_WAVES ) + .22 * ( vC.w - .5 ) ); cov = max( cov, wild * c * ( .5 + .45 * c ) );
    if ( dist > 60. ) { vec2 q = vec2( atan( v.x, v.z ) * 85., log2( dist ) * 15. ), c = floor( q ); q -= c + .5; vec3 h = hash3( c ); float t = sin( 3.1416 * fract( E_TIME * .23 + h.x * 3.7 ) );
      dash = smoothstep( 60., 140., dist ) * t * t * step( 1. - .34 * wild, h.z ) * smoothstep( .5, .12, length( ( q + ( h.xy - .5 ) * .4 ) * vec2( 1.2, 2. ) ) ); }
  }
  vec2 toYou = p - E_YOU.xz, toDog = p - E_DOG.xz; if ( min( dot( toYou, toYou ), dot( toDog, toDog ) ) < 3. ) {     // around legs and paws
    float k = 0.; if ( level > E_YOU.y - .01 ) k = max( collar( uOcc[ 3 ], .085, p ), collar( uOcc[ 4 ], .085, p ) );
    if ( level > E_DOG.y - .01 ) k = max( k, max( max( collar( uOcc[ 7 ], .05, p ), collar( uOcc[ 8 ], .05, p ) ), max( collar( uOcc[ 9 ], .05, p ), collar( uOcc[ 10 ], .05, p ) ) ) ); cov = max( cov, k * .75 );
  }
  cov = max( cov, max( ( 1. - smoothstep( .02, .2 + .3 * E_WAVES, off ) ) * ( .5 + .2 * rise ), ( 1. - smoothstep( .0, .30, corps ) ) * .66 ) );
  #if SEA_Q < 1
    cov = min( cov, .8 );      // at low quality a point of the screen is large and no picture is joined with the next: a closed cover of foam would be a flat white sheet, so the lace always keeps its holes
  #endif
  cov = mix( film * .62, cov, wetIn ); float d = lace - 1. + cov, foam = max( smoothstep( -.28 * blur, .16 + .3 * blur, d ) * mix( .6, 1., smoothstep( .03, .5, d ) ) * smoothstep( .01, .12, cov ), dash * .85 );
  vec3 white = uFoamCol * ( .68 + .46 * smoothstep( 0., .6, d ) ) * ( .55 + .45 * vA.w ) * mix( 1., .66 + .62 * wide_, .35 + .65 * E_STORM );      // heaps and hollows in the white
  #if SEA_Q < 1
    white *= .74 + .4 * lace;
  #endif
  #if SEA_Q > 1
    if ( foam > .02 && dist < 16. ) white *= 1. + clamp( ( lace - textureLod( uFoam, ( ride + uLightDir.xz * .045 ) * .4 + uFlow[ 2 ].zw, 0. ).r ) * 1.5, -.3, .3 );      // the lace is a little thick: light on one side
  #endif

  /* ---- sun and moon path: a steady shine plus many small sparks ---- */
  vec3 hv = v + uLightDir; vec2 miss = sl + hv.xz / max( hv.y, .03 ); float wide = 2. * ( mix( .0003, rough * rough + .0014, smoothstep( 3., 20., dist ) ) + E_RAIN * .0004 ), m2 = dot( miss, miss );
  float shine = 1.8 * exp( -m2 / wide ) / ( .35 + 160. * wide ), spark = exp( -m2 / ( .034 + .06 * E_WAVES ) ) * smoothstep( 6., 30., dist ) * ( 1. - .85 * E_STORM );
  if ( spark > .01 ) {
    vec2 q = vec2( dot( v.xz, vec2( uLightDir.z, -uLightDir.x ) ), v.y ) * 300., c = floor( q ); q -= c + .5; vec3 h = hash3( c );
    float on = smoothstep( .75, 1., .5 + .5 * sin( 6.2831853 * ( h.x + fract( E_TIME * .37 ) * ( 1. + floor( h.y * 3. ) ) ) ) );
    shine += spark * on * 6. * smoothstep( .5, .1, length( ( q + ( fract( h.yz * vec2( 7.3, 11.9 ) ) - .5 ) * .45 ) * vec2( .9, 1.7 ) ) );
  }
  vec3 glint = uGlint * shine * vA.w * ( .15 + fr );

  /* ---- together. The part of the ground that is still seen comes from the blending: darker under water, because low sun hardly gets in ---- */
  float a = 1. - ( 1. - fr ) * keep * mix( 1., .5 + .28 * smoothstep( .1, .6, E_SUNDIR.y ) * E_SUNVIS, smoothstep( .0, .22, dep ) ), shade = 1. - .45 * ( 1. - smoothstep( 0., .7, min( off, corps * 1.6 ) ) ); 
  // blue sky over brown sand would come out as lilac; the eye and the camera see silver there. So very thin water mirrors without much colour
  vec3 pale = mix( vec3( dot( sky, vec3( .3, .5, .2 ) ) ), sky, .04 ) * vec3( 1., 1., .95 + .09 * E_NIGHT ); sky = mix( pale, sky, wetIn * smoothstep( .04, .5, dep ) );
  vec3 c = ( ( 1. - fr ) * body + fr * sky ) * shade * ( 1. + E_WAVES * .3 * clamp( vA.z / ( .13 * E_WAVES + .42 * E_WAVES * E_WAVES ), -1., 1. ) ) + glint;      // valleys between the waves are darker
  c = mix( c, vec3( dot( c, vec3( .3, .55, .15 ) ) ) * vec3( 1.02, 1., .91 + .15 * E_NIGHT ), .92 * ( 1. - smoothstep( .07, .38, dep ) ) );      // a hand's depth of water has no colour of its own yet
  // on the sand only the film: it mirrors the sky, the ground under it is darker
  float gloss = min( fr * 1.7, 1. ) * film, dark = 1. - ( 1. - gloss ) * ( 1. - .3 * film * ( 1. - E_WET ) * smoothstep( .1, .3, ground ) );
  gloss *= 1. - .5 * E_STORM; c = mix( pale * gloss * .8, c, wetIn ); a = mix( dark, a, wetIn );
  c = mix( c / max( a, .02 ), white, foam ); a = mix( a, 1., foam ) * smoothstep( -.06, 0., off );       // no water inside the boat
  // at night tiny animals in the water shine blue where it is stirred up: in the breaking wave, along the edge that runs up the beach, around legs and paws
  if ( uGlow.b > .002 && dist < 60. ) {
    float k = max( broken * ( 1. - smoothstep( .2, 1.15, front ) ), max( sqrt( broken ) * pow( 1. - behind, 5. ), max( tip * .8, ( 1. - smoothstep( line * .4, line * 2.2, out_ ) ) * rise * wetIn * .55 ) ) );
    if ( min( dot( toYou, toYou ), dot( toDog, toDog ) ) < 6. ) k = max( k, smoothstep( .02, .2, length( stir( E_YOU, .2, p, level ) + stir( E_DOG, .26, p, level ) ) ) * .8 );
    k *= smoothstep( .25, .95, lace ) * ( .55 + .45 * smoothstep( .3, .7, vLobe.x ) ) * smoothstep( -.06, 0., off ); c += uGlow * k; a = max( a, min( k, 1. ) );
  }
  gl_FragColor = vec4( c, a );
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

/* ================= foam where rocks stand in the sea ================= */
// a narrow ribbon along the line where the rocks meet the water: its inner edge climbs a little up the rock, its outer edge lies on the sea
export const SURF_V = `#include <common>
#include <fog_pars_vertex>
${GLSL_LAND}
${GLSL_WAVES}
attribute vec4 out4;           // direction away from the rock (xz), 0 at the rock .. 1 outside, size in metres
varying vec4 vS; varying float vDeep;               // across 0..1, along in metres, size, slow run up | depth of the water here
void main() {
  float side = out4.z, size = out4.w * ( .7 + 1.5 * E_WAVES ); vec2 p = position.xz + out4.xy * size * ( side * 1.15 - .12 ), g; vec4 b; vec3 w = seaAt( p, 1.5, b, g );
  vS = vec4( side, position.y, out4.w, b.w ); vDeep = w.x - g.x; float y = w.x + .025 + ( 1. - side ) * size * ( .2 + .3 * smoothstep( 1., 3., out4.w ) ) * ( .6 + .4 * sin( b.w * 2. ) );
  vec4 mvPosition = viewMatrix * vec4( p.x, y, p.y, 1. ); gl_Position = projectionMatrix * mvPosition; gl_Position.z -= .0004 * gl_Position.w;
  #include <fog_vertex>
}`;
export const SURF_F = `#include <common>
#include <fog_pars_fragment>
uniform sampler2D uFoam; uniform vec3 uFoamCol; varying vec4 vS; varying float vDeep;
void main() {
  float k = .5 + .5 * sin( vS.w * 2. ), lace = texture2D( uFoam, vec2( vS.y, vS.x * vS.z * 1.3 + k * .3 * vS.z ) * .42 / max( vS.z, .8 ), max( 0., vS.z - 1. ) * .4 ).r;
  float cov = ( .5 + .3 * k ) * ( 1. - smoothstep( .2 + .3 * k, 1., vS.x ) ) + .3 * ( 1. - smoothstep( 0., .22, vS.x ) ), d = lace - 1. + cov;
  gl_FragColor = vec4( uFoamCol * ( .7 + .4 * smoothstep( 0., .6, d ) ) * ( .55 + .45 * envCloud( vWpos ) ), smoothstep( 0., .22, d ) * mix( .6, 1., smoothstep( .03, .5, d ) ) * smoothstep( .0, .08, vDeep ) * mix( 1., .75, smoothstep( 1., 3., vS.z ) ) );
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;
// cuts everything hard that does not move at sea level and collects the line. People and animals are left out: they have bones
function surfGeometry(world, strip, rock = strip.userData.rock) {
  const ends = new Map(), P = [new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3()], E1 = new THREE.Vector3(), E2 = new THREE.Vector3(), box = new THREE.Box3(), sky = new Float32Array(STRIP);
  const end = (x, z, nx, nz) => { const key = Math.round(x * 40) + '_' + Math.round(z * 40); let e = ends.get(key); if (!e) ends.set(key, e = { x, z, nx: 0, nz: 0, to: [] }); e.nx += nx; e.nz += nz; return e; };
  for (const top of world.children) { let alive = false; top.traverse(o => { alive = alive || o.isSkinnedMesh || o.isBone; }); if (!alive) top.traverseVisible(o => {
    if (!o.isMesh || o.isInstancedMesh || o.geometry.isInstancedBufferGeometry || o.material.isShaderMaterial && o.name !== 'vedra' || GROUND.includes(o)) return;      // crowds (crowns.js, flora.js): the numbers of their points are no places
    const g = o.geometry, pos = g.attributes.position, idx = g.index; if (!g.boundingBox) g.computeBoundingBox(); box.copy(g.boundingBox).applyMatrix4(o.matrixWorld);
    if (box.min.y > -.15 || box.max.y < .1 || Math.hypot((box.min.x + box.max.x) / 2 - BOAT[0], (box.min.z + box.max.z) / 2 - BOAT[1]) < 4) return;
    const at = (i, v) => v.fromBufferAttribute(pos, idx ? idx.getX(i) : i).applyMatrix4(o.matrixWorld);
    if (box.max.z < -380) for (let i = 0; i < pos.count; i++) { P[0].fromBufferAttribute(pos, i).applyMatrix4(o.matrixWorld); const k = Math.floor((P[0].x - X0) / (X1 - X0) * STRIP); for (let d = -2; d < 3; d++) if (k + d >= 0 && k + d < STRIP) sky[k + d] = Math.max(sky[k + d], P[0].y - Math.abs(d) * 1.2); }
    if (o.name === 'vedra') return;      // its foam is in its own shader
    for (let i = 0, n = idx ? idx.count : pos.count; i < n; i += 3) {
      for (let j = 0; j < 3; j++) at(i + j, P[j]); const a = P[0].y > 0, b = P[1].y > 0, c = P[2].y > 0; if (a === b && b === c) continue;
      E1.subVectors(P[1], P[0]); E2.subVectors(P[2], P[0]); E1.cross(E2); const l = Math.hypot(E1.x, E1.z); if (l < 1e-6) continue; const nx = E1.x / l, nz = E1.z / l, hit = [];
      for (let j = 0; j < 3; j++) { const A = P[j], B = P[(j + 1) % 3]; if (A.y > 0 === B.y > 0) continue; const k = A.y / (A.y - B.y); hit.push(end(A.x + (B.x - A.x) * k, A.z + (B.z - A.z) * k, nx, nz)); }
      if (hit[0] !== hit[1]) { hit[0].to.push(hit[1]); hit[1].to.push(hit[0]); }
    }
  }); }
  // the pieces are joined to lines, open ones first, then closed rings
  const V = [], O = [], I = [], all = [...ends.values()];
  for (const first of [...all.filter(e => e.to.length === 1), ...all]) while (first.to.length) {
    const line = []; let e = first; for (;;) { line.push(e); const n = e.to.pop(); if (!n) break; const k = n.to.indexOf(e); if (k >= 0) n.to.splice(k, 1); e = n; if (e === first) { line.push(e); break; } }
    // a narrow seam where somebody can walk, broad surf far out
    const size = clamp(Math.hypot(Math.max(0, X0 - first.x, first.x - X1), shoreZ(first.x) - first.z) / 45, .5, 4.5), kept = line.filter((q, i) => { if (!i) return e = q; if (i < line.length - 1 && Math.hypot(q.x - e.x, q.z - e.z) < size * .4) return false; return e = q; }); if (kept.length < 3) continue;
    const ring = kept[0] === kept[kept.length - 1], n = kept.length; let along = 0;
    kept.forEach((q, i) => {
      const a = kept[i ? i - 1 : ring ? n - 2 : 0], b = kept[i < n - 1 ? i + 1 : ring ? 1 : i], l = Math.hypot(b.x - a.x, b.z - a.z) || 1; let nx = (b.z - a.z) / l, nz = (a.x - b.x) / l; if (nx * q.nx + nz * q.nz < 0) { nx = -nx; nz = -nz; }
      if (i) { along += Math.hypot(q.x - kept[i - 1].x, q.z - kept[i - 1].z); const v = V.length / 3; I.push(v - 2, v - 1, v, v, v - 1, v + 1); }
      if (i % 2) rock(q.x, q.z, nx, nz, size);
      V.push(q.x, along, q.z, q.x, along, q.z); O.push(nx, nz, 0, size, nx, nz, 1, size);
    });
  }
  const h = THREE.DataUtils.toHalfFloat; for (let i = 0; i < STRIP; i++) strip.image.data[i * 4 + 3] = h(sky[i]); strip.needsUpdate = true;
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(V, 3)); g.setAttribute('out4', new THREE.Float32BufferAttribute(O, 4)); g.setIndex(I); return g;
}

/* ================= the mirror image ================= */
// draws the world once more from below the water (only layer 0), into a small picture
function makeMirror(renderer, world, camera, uniforms) {
  const half = renderer.extensions.has('EXT_color_buffer_float') || renderer.extensions.has('EXT_color_buffer_half_float');
  const cam = new THREE.PerspectiveCamera(); cam.matrixAutoUpdate = cam.matrixWorldAutoUpdate = false;
  const plane = new THREE.Plane(), cut = new THREE.Vector4(), q = new THREE.Vector4(), up = new THREE.Vector3(0, 1, 0), at = new THREE.Vector3(0, -.04, 0), bias = new THREE.Matrix4().set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1);
  let rt = null, w = 0, h = 0;
  function size() {   // same shape as the screen, but lower: reflections are stretched upwards anyway
    const P = camera.projectionMatrix.elements, area = pickQ(0, LITE ? 320 * 320 : 400 * 400, 640 * 640, 880 * 880), shape = P[5] / P[0] * 1.35, nw = Math.round(Math.sqrt(area * shape) / 8) * 8;
    if (rt && Math.abs(nw - w) < w * .12) return; w = nw; h = Math.max(8, Math.round(area / w / 8) * 8); if (rt) rt.dispose();
    rt = new THREE.WebGLRenderTarget(w, h, { type: half ? THREE.HalfFloatType : THREE.UnsignedByteType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }); uniforms.uMirror.value = rt.texture;
  }
  return {
    drop() { if (rt) rt.dispose(); rt = null; w = 0; uniforms.uMirror.value = null; },
    draw() {
      size(); const m = camera.matrixWorld.elements, e = cam.matrixWorld.elements;
      // the camera turned over at the water. Its x axis is turned as well, otherwise all triangles would show their back
      for (let i = 0; i < 3; i++) { const f = i === 1 ? -1 : 1; e[i] = -f * m[i]; e[4 + i] = f * m[4 + i]; e[8 + i] = f * m[8 + i]; e[12 + i] = f * m[12 + i]; } e[3] = e[7] = e[11] = 0; e[15] = 1;
      cam.matrixWorldInverse.copy(cam.matrixWorld).invert(); cam.far = camera.far; const P = cam.projectionMatrix.copy(camera.projectionMatrix), pe = P.elements; pe[8] = -pe[8];
      uniforms.uMirrorM.value.copy(bias).multiply(P).multiply(cam.matrixWorldInverse);
      // the near plane is laid into the water, so nothing below it is drawn
      plane.setFromNormalAndCoplanarPoint(up, at).applyMatrix4(cam.matrixWorldInverse); cut.set(plane.normal.x, plane.normal.y, plane.normal.z, plane.constant);
      q.set((Math.sign(cut.x) + pe[8]) / pe[0], (Math.sign(cut.y) + pe[9]) / pe[5], -1, (1 + pe[10]) / pe[14]); cut.multiplyScalar(2 / cut.dot(q)); pe[2] = cut.x; pe[6] = cut.y; pe[10] = cut.z + 1; pe[14] = cut.w;
      const old = renderer.getRenderTarget(), sh = renderer.shadowMap, au = sh.autoUpdate, nu = sh.needsUpdate, ac = renderer.autoClear;
      const see = ENV.see[3]; ENV.see[3] = 0;      // the window of the clear view belongs to the other picture
      sh.autoUpdate = sh.needsUpdate = false; renderer.autoClear = true; renderer.setRenderTarget(rt); renderer.render(world, cam); ENV.see[3] = see;
      renderer.setRenderTarget(old); sh.autoUpdate = au; sh.needsUpdate = nu; renderer.autoClear = ac;
    }
  };
}

/* ================= all together ================= */
export function buildSea({ renderer, world, camera }) {
  const pics = bakePictures(renderer), strip = coastStrip(), color = () => ({ value: new THREE.Color() }), waves = { uLand: LAND, uCoast: { value: strip }, uSwell: { value: uSwell }, uBeat: { value: uBeat }, uBoat: { value: new THREE.Vector4(BOAT[0], BOAT[1], Math.cos(BOAT[2]), Math.sin(BOAT[2])) }, uFoam: { value: pics.foam }, uFoamCol: color() };
  const U = envUniforms({ ...waves, uFan: { value: new THREE.Vector4(0, 1, 0, 1) }, uFlow: { value: new Float32Array(12) }, uRipple: { value: pics.ripples }, uMirror: { value: null }, uMirrorM: { value: new THREE.Matrix4() },
    uLightDir: { value: new THREE.Vector3() }, uNet: { value: 1 }, uGlow: color(), uGlint: color(), uDeep: color(), uBed: color(), uWeed: color(), uSoup: color(), uRock: color() });
  const mat = new THREE.ShaderMaterial({ name: 'sea', transparent: true, fog: true, uniforms: U, vertexShader: SEA_V, fragmentShader: SEA_F, defines: { SEA_Q: 1, FAN_STEP: '.02' } });
  const water = new THREE.Mesh(new THREE.BufferGeometry(), mat); water.frustumCulled = false; water.renderOrder = 1; water.name = 'water'; world.add(water);
  const surf = new THREE.Mesh(new THREE.BufferGeometry(), new THREE.ShaderMaterial({ name: 'surf', transparent: true, depthWrite: false, side: THREE.DoubleSide, forceSinglePass: true, fog: true, uniforms: envUniforms(waves), vertexShader: SURF_V, fragmentShader: SURF_F }));
  surf.frustumCulled = false; surf.renderOrder = 2; surf.name = 'surf'; surf.raycast = () => {}; world.add(surf);
  // the boats at anchor call this in every picture (boats.js): the two nearest get their own ripples, foam and shade
  const moor = [new THREE.Vector4(0, 1e5, 1, 0), new THREE.Vector4(0, 1e5, 1, 0)], how = [1e9, 1e9]; U.uMoor = { value: moor.map(v => v.clone()) };
  SEA.moor = (x, z, turn, d) => { if (d >= how[1]) return; const i = d < how[0] ? 0 : 1; if (!i) { how[1] = how[0]; moor[1].copy(moor[0]); } how[i] = d; moor[i].set(x, z, Math.cos(turn), Math.sin(turn)); };
  SEA.waves = waves; SEA.boat = waves.uBoat.value;      // for things that ride on the waves (crossing.js): uniforms of GLSL_WAVES, and where the boat lies (x, z, cos, sin of its turn)
  // tapping the sea: the ray meets the flat sea at y 0
  const flat = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0), hit = new THREE.Vector3();
  water.raycast = (ray, list) => { if (ray.ray.intersectPlane(flat, hit)) { const d = ray.ray.origin.distanceTo(hit); if (d >= ray.near && d <= ray.far) list.push({ distance: d, point: hit.clone(), object: water }); } };

  const spray = buildSpray({ world, camera, uFoamCol: waves.uFoamCol }); strip.userData.rock = spray.rock;      // water that flies up at cliffs and rocks
  const mirror = makeMirror(renderer, world, camera, U);
  GFX.on(() => {
    const cols = pickQ(48, 72, 90); water.geometry.dispose(); water.geometry = fanGeometry(cols, pickQ(.26, .17, .12), pickQ(.045, .028, .023)); mat.defines.FAN_STEP = f1(2 / cols); mat.defines.SEA_Q = GFX.level; mat.needsUpdate = true; mirror.drop();
  });

  /* ---- before the main picture: lay the fan into the view, draw the mirror image ---- */
  const V = new THREE.Vector3(), O = new THREE.Vector3(); let drawn = -1, seen = 0, ready = false, dry = false, away = false;
  const ray = (x, y) => V.set(x, y, .5).applyMatrix4(camera.projectionMatrixInverse).applyMatrix4(camera.matrixWorld).sub(O).normalize();
  function layFan() {
    O.setFromMatrixPosition(camera.matrixWorld); const e = camera.matrixWorld.elements, mid = Math.atan2(-e[8], -e[10]), top = O.y - .7; let half = .1, near = 1e9;
    for (let y = -1; y < 2; y++) for (let x = -1; x < 2; x += 2) { ray(x, y); if (V.y > .05) continue; const a = Math.atan2(V.x, V.z) - mid; half = Math.max(half, Math.abs(Math.atan2(Math.sin(a), Math.cos(a)))); }
    for (let x = -1; x < 2; x++) { ray(x, -1); near = Math.min(near, V.y < -.02 && top > 0 ? top / -V.y * Math.hypot(V.x, V.z) : top > 0 ? 60 : 0); }
    V.set(O.x, O.y - 1, O.z).applyMatrix4(camera.matrixWorldInverse); if (V.z < 0) { V.applyMatrix4(camera.projectionMatrix); if (Math.abs(V.x) < 1.1 && Math.abs(V.y) < 1.1) { half = Math.PI; near = 0; } }     // looking straight down: all around
    U.uFan.value.set(mid, Math.min(Math.PI, half + .07), Math.max(0, near * .92 - .6), clamp(O.y / 4, .7, 9)); mat.uniformsNeedUpdate = true;
    const inland = O.z - tab(COAST, O.x); away = inland > 45; dry = half < 3 && Math.abs(mid) + half < 1.2 && inland > 14;      // well behind the coast and looking inland: no sea in this picture, so nothing to mirror
  }
  SEA.before = cam => {
    if (cam !== camera || drawn === frameNo.n) return; drawn = frameNo.n; layFan();
    if (!ready) { ready = true; surf.geometry = surfGeometry(world, strip); }
    // phones: every second picture, and never together with the shadows, so that the work is even. High up in the hills the sea is so far away that every second picture is enough everywhere
    if (dry && U.uMirror.value) { seen = 9; return; }
    if (GFX.level > 0 && (!U.uMirror.value || (!LITE || GFX.max) && !away || ++seen > 1 && (!renderer.shadowMap.needsUpdate || seen > 2))) { seen = 0; mirror.draw(); }
  };
  if (!world.userData.seaHook) { world.userData.seaHook = true; const prev = world.onBeforeRender; world.onBeforeRender = (r, sc, cam, t) => { prev.call(world, r, sc, cam, t); SEA.before(cam); }; }
  renderer.domElement.addEventListener('webglcontextrestored', () => setTimeout(pics.draw, 0));

  /* ---- every frame: phases and colours ---- */
  const sky = new THREE.Color(), sun = new THREE.Color(), all = new THREE.Color(), C = new THREE.Color();
  const lit = (u, r, g, b) => u.value.setRGB(r, g, b).multiply(all);
  every((dt, tt) => {
    const W = ENV.waves, wind = .8 + .45 * ENV.wind, F = U.uFlow.value; for (let i = 0; i < 2; i++) { U.uMoor.value[i].copy(moor[i]); moor[i].y = 1e5; how[i] = 1e9; }
    for (let i = 0; i < 5; i++) { const w = swell[i]; uSwell[i * 4] = w.x; uSwell[i * 4 + 1] = w.z; uSwell[i * 4 + 2] = tt * w.w % TAU; uSwell[i * 4 + 3] = w.high * (w.soft * W + (1 - w.soft) * W * W); }
    uBeat[0] = tt * 1.7 % TAU; uBeat[1] = tt * .62 % TAU; uBeat[2] = tt * .23 % TAU; uBeat[3] = tt * .17 % TAU;
    for (let i = 0; i < 3; i++) { const size = LAYERS[i][0], v = LAYERS[i][2]; F[i * 4] = (F[i * 4] - dt * v * wind / size) % 1; F[i * 4 + 1] = (F[i * 4 + 1] + dt * .06 * v / size * (i % 2 ? 1 : -1)) % 1; }
    F[2] = (F[2] + dt * .024) % 1; F[3] = (F[3] + dt * .015) % 1; F[6] = (F[6] + dt * .019) % 1; F[7] = (F[7] - dt * .022) % 1; F[10] = Math.sin(tt * .21) * .02; F[11] = Math.sin(tt * .17 + 1) * .02;
    // sun or moon
    const night = ENV.night, sunK = ENV.sunVis * (1 - step01(.2, .5, night)), moonK = ENV.moon * step01(.5, .8, night), flash = 1 + ENV.flash * 2;
    U.uLightDir.value.fromArray(night > .5 ? ENV.moonDir : ENV.sunDir); U.uNet.value = 3.9 * sunK + .5 * (1 - night) + .9 * moonK;
    sky.copy(LIGHT.hemi.color).multiplyScalar(LIGHT.hemi.intensity); sun.copy(LIGHT.sun.color).multiplyScalar(LIGHT.sun.intensity);
    if (moonK > 0) U.uGlint.value.setRGB(.62, .74, 1).multiplyScalar(moonK * 1.6); else U.uGlint.value.setRGB(1, .66, .36).lerp(C.copy(LIGHT.sun.color), .5 + .5 * step01(.1, .5, ENV.sunDir[1])).multiplyScalar(sunK * 5.5 * (1 - .6 * ENV.rain));
    // light that goes into the water, a little less coloured than the sky itself
    all.copy(sky).multiplyScalar(.9).add(C.copy(sun).multiplyScalar(.22)).multiplyScalar(1 / Math.PI); const l = (all.r + all.g + all.b) / 3; all.lerp(C.setRGB(l, l, l), .45).multiplyScalar(flash);
    const high = step01(.15, .6, ENV.sunDir[1]) * sunK;      // a high sun shines deep into the water: turquoise over the sand
    lit(U.uDeep, .006, .050 + .012 * high, .098 + .016 * high); lit(U.uBed, .48 + .14 * high, .47 + .22 * high, .37 + .16 * high); lit(U.uWeed, .030, .080, .070); U.uGlow.value.setRGB(.004, .235, .58).multiplyScalar(1.35 * step01(.72, 1, night)); lit(U.uSoup, .012, .105 + .035 * high, .105 + .03 * high); lit(U.uRock, .50, .47, .42);
    C.copy(sky).multiplyScalar(.85).add(sun.multiplyScalar(.42)).multiplyScalar(.82 / Math.PI * flash); const w = (C.r + C.g + C.b) / 3; waves.uFoamCol.value.copy(C).lerp(sun.setRGB(w, w, w), .15 + .4 * ENV.wet).multiplyScalar(1 - .4 * step01(.72, 1, night));      // under grey clouds foam is white, not blue
  });

  /* ---- the same waves for everything that floats ---- */
  const px = noiseTex.image.data, small = n => { const k = 256 / n, a = new Float32Array(n * n); for (let y = 0; y < 256; y++) for (let x = 0; x < 256; x++) a[(y / k | 0) * n + (x / k | 0)] += px[(y * 256 + x) * 4] / 255 / k / k; return a; }, fine = small(256), n32 = small(32), n16 = small(16);
  const read = (a, n, u, v) => { const x = (u - Math.floor(u)) * n - .5, y = (v - Math.floor(v)) * n - .5, i = Math.floor(x), j = Math.floor(y), p = x - i, q = y - j, m = n - 1, y0 = (j & m) * n, y1 = (j + 1 & m) * n, x0 = i & m, x1 = i + 1 & m; return (a[y0 + x0] * (1 - p) + a[y0 + x1] * p) * (1 - q) + (a[y1 + x0] * (1 - p) + a[y1 + x1] * p) * q; };
  SEA.heightAt = (x, z) => {
    const land = x > AREA.x0 && x < AREA.x1 && z < AREA.z1, W = ENV.waves, dep = land ? -H(x, z) : 30, slant = (shoreZ(x + 1.5) - shoreZ(x - 1.5)) / 3, s = land ? (shoreZ(x) - z) / Math.hypot(1, slant) : 300, near = (1 - step01(8, NEAR, s)) * (1 - cliffAt(x));
    const g1 = 1 + .42 * Math.sin(x * .031 + z * .054 - uBeat[2]), g2 = 1 + .42 * Math.sin(-x * .047 + z * .029 - uBeat[3]), lee = 1 - .8 * Math.exp(-((x - SEA.boat.x) ** 2 + (z - SEA.boat.y) ** 2) * .04) * step01(.3, .8, W); let y = 0;
    for (let i = 0; i < 5; i++) { const u = .5 + .5 * Math.sin(x * uSwell[i * 4] + z * uSwell[i * 4 + 1] - uSwell[i * 4 + 2]); y += uSwell[i * 4 + 3] * (i % 2 ? g2 : g1) * (2 * u * u - .75); }
    y *= step01(-.2, 3.2, dep) * (1 - .62 * near) * lee;
    const u0 = x * .013, v0 = z * .013, n = read(fine, 256, u0, v0) * 11, sm = (read(n32, 32, u0, v0) + read(n16, 16, u0, v0)) * 5.5, q = uBeat[0] + sm + ROOT * Math.sqrt(Math.max(s, 0) + .4), u = .5 + .5 * Math.sin(q + LEAN * Math.sin(q));
    const a = Math.min((.055 + .37 * W + .19 * W * W) * (.42 + .58 * (.5 + .5 * Math.sin(uBeat[1] + sm + s * .14))) * near * lee * step01(.1, 1.3 + 2.7 * W, s), Math.max(dep, 0) * .55), k = .5 + .5 * Math.sin(uBeat[1] + n);
    return y + 2 * a * (u * u - .375) + (land ? (REACH[0] + (REACH[1] - REACH[0]) * W) * (.06 + .2 * W) * (k * k * (1.6 - .6 * k) + .12 * Math.sin(uBeat[0] + n * 3 + x * .6)) * (1 - step01(0, 1.6, dep)) : 0);
  };
  return { water, pics, mirror, spray };
}
