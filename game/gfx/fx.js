// Everything that people, dog and places stir up: contact of feet and ground, footprints, dust, splashes, dust in the light,
// fireflies, glitter on the sea, halos of lamps and the glint on things worth taking.
// Four instanced meshes do all of it. JavaScript writes a few numbers when something happens, every movement is in the vertex shaders.
import * as THREE from '../lib/three.js';
import { ENV, GFX, GLSL_LAND, LAND, LIGHT, SEA, envUniforms, every, frameNo, noiseTex, pickQ } from './core.js';
import { CLIFF, COAST, H, distPath, inlet, seeded, sstep, tab } from './terrain.js';

const CALM = matchMedia('(prefers-reduced-motion: reduce)');
const V = THREE.Vector3;

/* ================= light for things that are not lit by three.js ================= */
// sun and sky as plain numbers, and the shadow picture of the sun, so dust in the shadow of a rock stays dark
const LIT = { uSunC: { value: new V() }, uAmbC: { value: new V() }, uShadow: { value: noiseTex }, uShadowM: { value: new THREE.Matrix4() }, uShadowK: { value: new THREE.Vector4(0, 0, 0, 1024) } };
const GLSL_LIT = `
#include <packing>
uniform vec3 uSunC, uAmbC;       // light of the sun (on a surface that faces it) and of the sky
uniform sampler2D uShadow; uniform mat4 uShadowM; uniform vec4 uShadowK;   // bias, normal bias, 1 = there is a shadow picture, its size
vec3 fxSpot( vec3 wp ) { return ( uShadowM * vec4( wp, 1. ) ).xyz; }
float fxTap( vec2 uv, float z ) { return step( z, unpackRGBAToDepth( texture2D( uShadow, uv ) ) ); }
float fxIn( vec3 c ) { vec3 s = step( vec3( 0. ), c ) * step( c, vec3( 1. ) ); return s.x * s.y * s.z * uShadowK.z; }
// 1 where the sun arrives, 0 in the shadow
float fxSun( vec3 wp ) { vec3 c = fxSpot( wp ); return fxIn( c ) > .5 ? fxTap( c.xy, c.z + uShadowK.x ) : 1.; }
float fxSunSoft( vec3 wp ) {
  vec3 c = fxSpot( wp ); if ( fxIn( c ) < .5 ) return 1.; float z = c.z + uShadowK.x, e = 1. / uShadowK.w; vec2 s = c.xy * uShadowK.w - .5, f = fract( s ), b = ( floor( s ) + .5 ) * e;
  return mix( mix( fxTap( b, z ), fxTap( b + vec2( e, 0. ), z ), f.x ), mix( fxTap( b + vec2( 0., e ), z ), fxTap( b + e, z ), f.x ), f.y );
}
// moves a point towards the eye in depth only, so flat things win against the ground they lie on
vec4 fxNearer( vec4 mv, float metres ) {
  vec4 p = projectionMatrix * mv, q = projectionMatrix * vec4( mv.xyz * ( 1. - metres / max( length( mv.xyz ), metres * 2. ) ), 1. ); p.z = q.z / q.w * p.w; return p;
}`;
function readLight(inCave) {
  const S = LIT.uSunC.value, A = LIT.uAmbC.value, K = LIT.uShadowK.value, { sun, hemi } = LIGHT;
  if (inCave || !sun) { S.set(0, 0, 0); A.set(.34, .26, .2); K.z = 0; return; }
  const s = sun.intensity / Math.PI, a = hemi.intensity / Math.PI, e = .9;
  S.set(sun.color.r * s, sun.color.g * s, sun.color.b * s);
  A.set(hemi.color.r * a + e * (.2 * ENV.hor[0] + .3 * ENV.mid[0] + .5 * ENV.top[0]), hemi.color.g * a + e * (.2 * ENV.hor[1] + .3 * ENV.mid[1] + .5 * ENV.top[1]), hemi.color.b * a + e * (.2 * ENV.hor[2] + .3 * ENV.mid[2] + .5 * ENV.top[2]));
  const sh = sun.shadow, m = sh.map; LIT.uShadow.value = m ? m.texture : noiseTex; LIT.uShadowM.value.copy(sh.matrix); K.set(sh.bias, sh.normalBias, m ? 1 : 0, sh.mapSize.x);
}

/* ================= a ring of instances: the oldest one is replaced ================= */
// n quads per instance, their number is in position.z
function quads(n) {
  const p = [], i = []; for (let k = 0; k < n; k++) { p.push(-1, -1, k, 1, -1, k, 1, 1, k, -1, 1, k); i.push(k * 4, k * 4 + 1, k * 4 + 2, k * 4, k * 4 + 2, k * 4 + 3); }
  const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setIndex(i); return g;
}
function ring(n, names, pieces = 1) {
  const g = quads(pieces), w = names.length * 4, data = new THREE.InstancedInterleavedBuffer(new Float32Array(n * w), w), part = { start: 0, count: 0 };
  names.forEach((k, i) => g.setAttribute(k, new THREE.InterleavedBufferAttribute(data, 4, i * 4))); g.instanceCount = n;
  data.setUsage(THREE.DynamicDrawUsage); let lo = n, hi = -1; data.onUpload(() => { lo = n; hi = -1; });
  return { g, a: data.array, w, n,
    touch(i) { if (i < lo) lo = i; if (i > hi) hi = i; return i * w; },                    // place of instance i in the array
    send() { if (hi < lo) return; part.start = lo * w; part.count = (hi - lo + 1) * w; data.updateRanges.length = 1; data.updateRanges[0] = part; data.needsUpdate = true; }   // only the changed piece goes to the graphics card
  };
}
// how a layer is mixed with the picture behind it. The alpha channel of the picture stays as it is
const blend = (src, dst) => ({ blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: src, blendDst: dst, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor });
function layer(world, r, order, uniforms, vertexShader, fragmentShader, more) {
  const m = new THREE.Mesh(r.g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: envUniforms({ ...LIT, ...uniforms }), vertexShader: '#include <common>\n' + GLSL_LIT + vertexShader, fragmentShader: '#include <common>\n' + GLSL_LIT.replace(/vec4 fxNearer[\s\S]*$/, '') + fragmentShader, ...more }));
  m.frustumCulled = false; m.renderOrder = order; world.add(m); return m;
}

/* ================= marks on the ground ================= */
// They multiply the ground that is already there (up to twice as bright), so sand, path and floor keep their own look in every light.
const SHOE = 0, PAW = 1, SOLE = 2, PAD = 3, KNEE = 3.4, BODY = 4, DENT = 5;        // prints that stay | what stands on the ground right now
const GLSL_REACH = 'float tWave;\n' + GLSL_LAND.slice(GLSL_LAND.indexOf('float shoreReach')).replace('shoreReach', 'reachAt').replace('return ( .06 + .2 * E_WAVES )', 'return ( .06 + .2 * E_WAVES ) * mix( 3.4, 1.9, E_WAVES )').replace(/E_TIME/g, 'tWave');   // the waves on the beach at any moment
const MARK_V = `
${GLSL_LAND}${GLSL_REACH}
attribute vec4 iPlace;   // x, height where there is no land picture, z, turn
attribute vec4 iTime;    // kind, start, seconds, strength
attribute vec4 iMore;    // scale (negative: mirrored), rain that had already fallen | height above the ground, dampness, number
uniform float uLandOn, uWashed;
varying vec2 vP; varying vec4 vK; varying vec3 vW, vN, vA, vB; varying vec3 vS;
void main() {
  float kind = iTime.x, age = E_TIME - iTime.y, stands = step( 1.5, kind ) * step( kind, 4.5 ), k = iTime.w;
  gl_Position = vec4( 2., 2., 2., 1. ); if ( k <= .01 || age > iTime.z || uLandOn < .5 && stands < .5 ) return;      // no prints on the rock of the cave
  vec2 at = iPlace.xz; float y0 = landAt( at ).x, land = uLandOn * step( abs( iPlace.y - y0 ), .14 ); if ( land < .5 ) y0 = iPlace.y;      // land 0: a floor somebody built, or the cave
  if ( stands < .5 ) {
    k *= 1. - smoothstep( iTime.z * .6, iTime.z, age ); k *= 1. - clamp( uWashed - iMore.y, 0., 1. );
    if ( y0 < .5 && land > .5 ) { float m = 0.; for ( int i = 0; i < 9; i ++ ) { tWave = min( E_TIME, iTime.y + .3 + float( i ) * 1.25 ); m = max( m, reachAt( at ) ); } tWave = E_TIME; m = max( m, reachAt( at ) ); k *= 1. - smoothstep( -.02, .015, m - y0 ); }
    if ( k <= .01 ) return;
  }
  float c = cos( iPlace.w ), s = sin( iPlace.w ), scale = abs( iMore.x ), side = sign( iMore.x );
  vec2 fw = vec2( s, c ), rt = vec2( c, -s ), sun = normalize( E_SUNDIR.xz + 1e-4 ); if ( E_MOON > .5 ) sun = normalize( E_MOONDIR.xz + 1e-4 );
  float rise = max( E_MOON > .5 ? E_MOONDIR.y : E_SUNDIR.y, .06 );
  // the shadow picture of the sun is too coarse right at the shoe: this mark draws the first piece of the shadow, as long as the gap is
  float gap = stands * clamp( ( uShadowK.y + .02 ) / rise * 1.25, .1, .62 );
  float size = kind < 1.5 ? ( kind < .5 ? .23 : .1 ) : kind < 2.5 ? .3 + gap * .5 : kind < 3.5 ? ( kind < 3.2 ? .16 : .2 ) + gap * .5 : kind < 4.5 ? .5 : .13; size *= scale;
  vec2 q = position.xy * size, d = rt * q.x + fw * q.y; if ( kind < 3.5 ) d -= sun * gap * .5;
  vec2 xz = at + d; float e = .7, y = iPlace.y; vec3 n = vec3( 0., 1., 0. );
  if ( land > .5 ) { y = landAt( xz ).x; n = normalize( vec3( landAt( at - vec2( e, 0. ) ).x - landAt( at + vec2( e, 0. ) ).x, 2. * e, landAt( at - vec2( 0., e ) ).x - landAt( at + vec2( 0., e ) ).x ) ); }
  vP = vec2( dot( d, rt ) * side, dot( d, fw ) ) / scale; vK = vec4( kind, k, iMore.z, stands > .5 ? iMore.y : iMore.w ); vN = n; vW = vec3( xz.x, y, xz.y );
  vA = normalize( cross( n, vec3( fw.x, 0., fw.y ) ) ) * side; vB = normalize( vec3( fw.x, -dot( n.xz, fw ) / n.y, fw.y ) ); vS = vec3( dot( sun, rt ) * side, dot( sun, fw ), gap );
  gl_Position = fxNearer( viewMatrix * vec4( vW + n * .006, 1. ), land > .5 ? .05 : .1 );
}`;
const MARK_F = `
varying vec2 vP; varying vec4 vK; varying vec3 vW, vN, vA, vB; varying vec3 vS;
float oval( vec2 p, vec2 c, vec2 r ) { return ( length( ( p - c ) / r ) - 1. ) * min( r.x, r.y ); }
// distance to the outline in metres, negative inside, toes at +y
float join( float a, float b, float k ) { float h = max( k - abs( a - b ), 0. ) / k; return min( a, b ) - h * h * k * .25; }     // two shapes that melt into each other
float boot( vec2 p ) { p.x += .012 * smoothstep( 0., .14, p.y ); return join( oval( p, vec2( .002, .060 ), vec2( .056, .104 ) ), oval( p, vec2( 0., -.115 ), vec2( .040, .052 ) ), .012 ); }
float bootFull( vec2 p ) { return min( boot( p ), oval( p, vec2( 0., -.03 ), vec2( .043, .09 ) ) ); }
float paw( vec2 p ) { p.x = abs( p.x ); return min( oval( p, vec2( 0., -.014 ), vec2( .025, .021 ) ), min( oval( p, vec2( .0125, .027 ), vec2( .0095, .0145 ) ), oval( p, vec2( .031, .008 ), vec2( .009, .013 ) ) ) ); }
float outline( vec2 p ) { return vK.x < .5 ? boot( p ) : vK.x < 1.5 ? paw( p ) : length( p ) - .06; }
// pressed into the sand, with a rim of sand that was pushed aside
float relief( vec2 p, float soft, float rough ) {
  bool isPaw = vK.x > .5 && vK.x < 1.5; float d = outline( p ) + rough, o = isPaw ? oval( p, vec2( 0., .008 ), vec2( .041, .045 ) ) + rough : d, r = ( o - soft * 1.3 ) / soft, crumbs = clamp( .5 + rough * ( isPaw ? 110. : 40. ), 0., 1. );
  return -( 1. - smoothstep( -soft * 1.2, soft * .5, d ) ) + ( isPaw ? .06 + .46 * crumbs : .32 + .36 * crumbs ) * smoothstep( -3., -.5, o / soft ) * exp( -r * r );
}
void main() {
  float kind = vK.x, k = vK.y; vec3 sunDir = E_MOON > .5 ? E_MOONDIR : E_SUNDIR; vec3 N = normalize( vN );
  float sh = fxSunSoft( vW + N * uShadowK.y ) * envCloud( vW ), s0 = max( dot( N, sunDir ), 0. ) + .11, s1 = s0, ao = 1., damp = 0.;
  if ( kind < 1.5 || kind > 4.5 ) {
    vec2 wob = texture2D( uNoise, vP * 1.7 + vK.w * .371 ).rb - .5; float soft = kind < .5 ? .015 : kind < 1.5 ? .0075 : .02, deep = kind < .5 ? .030 : kind < 1.5 ? .015 : .03, rough = ( wob.x * 1.4 + wob.y ) * soft * .9, e = soft * .3;
    float h = relief( vP, soft, rough ), hx = relief( vP + vec2( e, 0. ), soft, rough ), hy = relief( vP + vec2( 0., e ), soft, rough );
    vec3 n = normalize( N - ( vA * ( hx - h ) + vB * ( hy - h ) ) * deep / e );
    float up = max( relief( vP + vS.xy * soft * 1.3, soft, rough ) - soft * .4 * .1 / deep, relief( vP + vS.xy * soft * 3., soft, rough ) - soft * 3. * .1 / deep ) - h;   // the rim throws a shadow into the print
    s1 = max( dot( n, sunDir ) + .11, 0. ) * ( 1. - .8 * smoothstep( .1, .7, up ) ); float in_ = clamp( -h, 0., 1. ); ao = 1. - ( .5 - .2 * vK.z ) * in_; damp = in_ * vK.z;
  } else {
    float lift = vK.w, d, r; vec2 p = vP; float round_ = step( 2.5, kind );
    d = kind < 2.5 ? bootFull( p ) : kind < 3.2 ? oval( p, vec2( 0., .004 ), vec2( .034, .050 ) ) : kind < 3.5 ? length( p ) - .062 : oval( p, vec2( 0. ), vec2( .2, .24 ) );
    float o = max( d, 0. ), off = exp( -lift / .03 );
    if ( kind < 3.5 ) { ao = 1. - .66 * exp( -o / ( .011 + lift * .4 ) ) * off; ao *= 1. - .34 * exp( -o / ( .05 + lift ) ) * exp( -lift / .12 );
      float dark = 0.; for ( int i = 1; i < 6; i ++ ) { float t = vS.z * float( i ) * .19; vec2 g = p + vS.xy * t; float b = kind < 2.5 ? bootFull( g ) + .004 : length( g ) - ( kind < 3.2 ? .027 : .055 ); dark = max( dark, smoothstep( .006 + t * .05, -.008 - t * .02, b ) * ( 1. - smoothstep( vS.z * .5, vS.z * .98, t ) ) ); }
      s1 = s0 * ( 1. - dark * off ); }
    else ao = 1. - .55 * exp( -o / ( .06 + lift ) ) * exp( -lift / .16 );
  }
  vec3 was = uAmbC + uSunC * s0 * sh, now = uAmbC * ao + uSunC * s1 * sh * mix( 1., ao, .4 ); vec3 q = now / max( was, vec3( 1e-4 ) ) * ( 1. - damp * vec3( .17, .19, .21 ) );
  if ( kind < 1.5 || kind > 4.5 ) q = min( q, 1. ) + .34 * ( 1. - exp( -max( q - 1., 0. ) / .34 ) );      // a rim against the low sun would otherwise burn out
  q = mix( vec3( 1. ), clamp( q, 0., 2. ), k * envThrough( vW ) );
  #ifdef TONE_MAPPING
    q = sqrt( q );     // straight to the screen: the picture is already developed there
  #endif
  gl_FragColor = vec4( q * .5, 1. );
}`;

/* ================= short-lived bits ================= */
// GRAIN and DROP: one instance is a whole burst of six pieces, all others are a single picture
const DUST = 0, GRAIN = 1, DROP = 2, RING = 3, CROWN = 4, GLINT = 5, MOTE = 6;
const BIT_V = `
${GLSL_LAND}
attribute vec4 iFrom;    // place, start
attribute vec4 iSpeed;   // speed, kind. Ring: slope of the water in x and z
attribute vec4 iLook;    // size, seconds, number, strength
attribute vec4 iTint;    // colour, how fast the pieces of a burst fly apart. Ring: 1 = foam that lies on the water
uniform float uLandOn, uPx;
varying vec2 vQ; varying vec4 vK; varying vec4 vC; varying vec3 vL; varying vec2 vS;
void main() {
  float kind = iSpeed.w, piece = position.z, t = E_TIME - iFrom.w, u = t / iLook.y, n = fract( iLook.z + piece * .618034 );
  gl_Position = vec4( 2., 2., 2., 1. ); if ( t < 0. || u >= 1. || piece > .5 && abs( kind - 1.5 ) > .6 ) return;
  vec3 p = iFrom.xyz, v = iSpeed.xyz, wind = vec3( E_WINDX, 0., E_WINDZ ) * ( .1 + 1.3 * E_WIND + .7 * E_GUST ), c = iTint.rgb;
  vec3 R = vec3( viewMatrix[0][0], viewMatrix[1][0], viewMatrix[2][0] ), U = vec3( viewMatrix[0][1], viewMatrix[1][1], viewMatrix[2][1] ), ax = R, ay = U;
  vec2 q = position.xy, wide = vec2( iLook.x ); float a = iLook.w, turn = n * 6.2831853, far = length( p - cameraPosition );
  if ( kind < .5 ) {                                          // dust: thrown out, slows down in the air, then the wind has it
    p += v * ( 1. - exp( -3. * t ) ) / 3. + wind * t * t / ( t + .8 ); p.y += .13 * t * ( 1. - .35 * u );
    wide *= ( .45 + 1.35 * sqrt( u ) ); a *= smoothstep( 0., .06, u ); turn += t * ( n - .5 ) * 1.4;
  } else if ( kind < 2.5 ) {                                  // grains and drops fly
    vec3 h = fract( sin( vec3( n * 91.7, n * 47.3 + 1., n * 173.1 + 2. ) ) * 4375.85 ); float way = h.x * 6.2831853, s = iTint.w * ( .3 + .7 * h.y );
    bool straw = kind < 1.5 && iLook.x > .03;                // a big grain is a bit of straw: it whirls about and sinks slowly
    v += vec3( cos( way ) * s, iTint.w * ( h.z - .4 ), sin( way ) * s ); if ( straw ) { float slow = ( 1. - exp( -3. * t ) ) / 3.; p += v * slow + wind * ( t - slow ) * .5; p.y -= 1.3 * ( t - slow ); } else { p += v * t; p.y -= 4.9 * t * t; }
    if ( p.y < ( uLandOn > .5 ? max( landAt( p.xz ).x, min( iFrom.y - .02, 0. ) ) : .5 ) ) return;
    wide *= .5 + h.z * h.y * 1.3; if ( kind > 1.5 ) wide.x *= .72; if ( straw ) { wide.x *= .11; c *= .6 + .6 * h.x; float way = turn + t * ( n - .5 ) * 18., cw = cos( way ), sw = sin( way ); ax = R * cw + U * sw; ay = U * cw - R * sw; turn = 0.; } float thin = wide.x; wide = max( wide, vec2( far / uPx * ( kind < 1.5 ? 1. : .8 ) ) ); a *= mix( 1., thin / wide.x, .5 ) * ( 1. - smoothstep( .85, 1., u ) );
    if ( kind > 1.5 ) { vec3 d = ( p - cameraPosition ) / far, l = v - vec3( 0., 9.8 * t, 0. ); l -= d * dot( l, d ); float speed = length( l ); if ( speed > .2 ) { ay = l / speed; ax = normalize( cross( ay, d ) ); wide.y *= 1. + min( speed * .55, 2.8 ); turn = 0.; } }
  } else if ( kind < 3.5 ) {                                  // ring on the water
    ax = vec3( 1., v.x, 0. ); ay = vec3( 0., -v.z, -1. ); wide *= mix( .12, .5, iTint.w ) + mix( .88, .5, iTint.w ) * sqrt( u ); a *= ( 1. - u ) * mix( 1. - u, smoothstep( 0., .1, u ), iTint.w ); turn = 0.;
  } else if ( kind < 4.5 ) {                                  // sheet of water that jumps up around a foot
    float up = 1. - ( 1. - min( u * 2.6, 1. ) ) * ( 1. - min( u * 2.6, 1. ) ); p += v * t; ay = vec3( 0., 1., 0. ); q.y = q.y * .5 + .5; turn = 0.;
    wide *= vec2( .5 + .75 * sqrt( u ), 1.5 * up - .7 * u * u );
  } else if ( kind < 5.5 ) {                                  // glint on a find: grows with the distance, so it can be seen from afar
    float s = sin( 3.1415927 * u ); wide *= ( .35 + .65 * s ) * max( 1., far * .085 ); a *= s * s; turn = .25 * ( n - .5 ) + .5 * u;
  } else {                                                    // mote that rises from a find
    p += v * t; p.xz += vec2( sin( t * 1.3 + n * 60. ), cos( t * 1.1 + n * 80. ) ) * .05 * t;
    a *= sin( 3.1415927 * u ) * ( .75 + .25 * sin( t * 5. + n * 70. ) ); wide *= max( 1., far * .16 );
  }
  float cs = cos( turn ), sn = sin( turn ); vec2 r = mat2( cs, sn, -sn, cs ) * q; if ( kind < .5 ) r.y *= .72;
  vec3 wp = p + ax * r.x * wide.x + ay * r.y * wide.y;
  // light: sun, sky and the air in between. A cloud glows when the sun is behind it
  vec3 eye = ( p - cameraPosition ) / max( far, .01 ), sunDir = E_MOON > .5 ? E_MOONDIR : E_SUNDIR; float thr = envThrough( p );
  vK = vec4( kind, u, n, 1. ); vS = vec2( dot( sunDir, ax ), dot( sunDir, ay ) ); vQ = kind < .5 ? r : q;
  if ( kind > 4.5 ) { vC = vec4( c, a * thr ); vL = vec3( 0. ); }
  else {
    float glow = kind > .5 && kind < 1.5 ? .5 : .75 / pow( max( 1.25 - dot( eye, sunDir ), .05 ), 1.5 ), sun = fxSun( p + vec3( 0., .06, 0. ) ) * envCloud( p );
    vec3 haze = envSky( normalize( vec3( eye.x, clamp( eye.y, .004, .1 ), eye.z ) ) ) * ( 1. - thr ), day = c * uAmbC;
    if ( kind > 1.5 && kind < 3.5 ) day = c * ( envSky( normalize( vec3( eye.x, .35, eye.z ) ) ) * .8 + uAmbC * .5 );
    vC = vec4( day * thr + haze, a ); if ( kind < 1.5 ) { float low = smoothstep( .02, .30, sunDir.y ); sun *= .3 + .7 * low; if ( kind < .5 ) sun *= 1.35; c = mix( vec3( dot( c, vec3( .3, .59, .11 ) ) ), c, .5 + .25 * low ); }      // a low sun does not reach what floats just over the ground: no embers. In the high sun a cloud is brighter than the ground
    vL = c * uSunC * sun * ( .3 + .36 * min( glow, 2.2 ) ) * thr;
    if ( kind > 2.5 && kind < 3.5 ) vK.w = iTint.w;
    if ( kind < .5 ) vK.w = clamp( ( wp.y - ( uLandOn > .5 ? landAt( wp.xz ).x : .5 ) ) / ( .16 + wide.x * .25 ), 0., 1. );      // fades where it touches the ground
  }
  gl_Position = kind > 2.5 && kind < 4.5 ? fxNearer( viewMatrix * vec4( wp, 1. ), uLandOn > .5 ? .25 : .012 ) : projectionMatrix * viewMatrix * vec4( wp, 1. );
}`;
const BIT_F = `
varying vec2 vQ; varying vec4 vK; varying vec4 vC; varying vec3 vL; varying vec2 vS;
void main() {
  float kind = vK.x, u = vK.y, r = length( vQ ), a = vC.a, glow = 0.; vec3 c = vC.rgb;
  if ( kind < .5 ) {                                  // a billowing cloud that breaks up while it gets older
    vec2 at = vQ * .17 + vK.z * vec2( 7.3, 3.1 ); float b = texture2D( uNoise, at ).g, w = texture2D( uNoise, at * 1.9 + .3 ).r, lit = b - texture2D( uNoise, at + vS * .035 ).g;
    float body = 1. - r * r - ( 1. - b ) * .95 - ( .5 - w ) * .5 - u * .55; a *= smoothstep( 0., .5, body ) * smoothstep( 1., .8, r ) * ( 1. - u * u ) * vK.w;
    c += vL * clamp( .55 + lit * 2.4 + .45 * dot( vQ, vS ), .1, 1.6 );
  } else if ( kind < 1.5 ) { a *= 1. - smoothstep( .55, 1., r ); c += vL; }
  else if ( kind < 2.5 ) {                            // drop: clear, with a small image of the sun
    a *= ( 1. - smoothstep( .3, 1., r ) ) * ( .45 + .55 * r ); c += vL * .7 + ( uSunC * 1.1 + .1 ) * ( 1. - smoothstep( .1, .5, length( vQ - vS * .3 ) ) ); glow = .3;
  } else if ( kind < 3.5 && vK.w > .5 ) {             // foam: water full of air, pale green, and on it white bubbles that draw together to a net and dissolve
    vec2 at = vQ * .21 + vK.z * vec2( 5.1, 2.3 ); float n = texture2D( uNoise, at ).r * .55 + texture2D( uNoise, at * 2.9 + .4 ).g * .45, m = texture2D( uNoise, at * 1.7 + .7 ).r * .55 + texture2D( uNoise, at * 4.7 ).g * .45, hole = .47 + .34 * u, torn = r + 1.7 * ( n - .5 ) + .7 * ( m - .5 );      // torn: no round edge
    float full = smoothstep( hole, hole + .22, n * .6 + m * .4 + .24 * ( .8 - torn ) - .1 * u ), net = smoothstep( .09, .02, abs( m - .5 ) ) * smoothstep( .28 + .2 * u, .46 + .2 * u, n + .12 * ( 1. - r ) ), white = max( full, net * .85 );
    a *= mix( .5 * ( 1. - u ), 1., white ) * smoothstep( .95, .45, torn ) * smoothstep( 1., .85, r ); c = c * mix( vec3( .40, .74, .76 ), vec3( 1.15 ), white ) + vL * ( .12 + .5 * white );
  } else if ( kind < 3.5 ) {                          // waves running outwards
    vec2 n = texture2D( uNoise, vQ * .12 + vK.z ).rg; float x = ( 1. - r + ( n.x - .5 ) * .12 ) * ( 6. + 7. * u ), h = cos( x * 3.1415927 ) * exp( -x * .9 ) * step( r, 1. ) * smoothstep( 1., .9, r );
    a *= abs( h ) * smoothstep( .30, .75, n.y + .25 * dot( vQ, vS ) ); c = h > 0. ? c * 1.2 + uSunC * .35 * E_SUNVIS : c * .15;     // broken by the waves, clearest towards the light
  } else if ( kind < 4.5 ) {                          // sheet of water, torn into fingers
    vec2 q = vec2( vQ.x / ( .8 + .5 * vQ.y ), vQ.y - .12 * vQ.x * vQ.x ); float n1 = texture2D( uNoise, vec2( q.x * .13 + vK.z * 5.3, vK.z * 3.7 ) ).r, n2 = texture2D( uNoise, vec2( q.x * .30 + vK.z, q.y * .14 - u * .15 + vK.z * 2. ) ).b;
    float top = max( 1. - q.x * q.x, 0. ) * ( .25 + n1 ); a *= smoothstep( top, top * .45, q.y ) * smoothstep( 0., .10 + .34 * n2, q.y ) * smoothstep( .3 + .4 * u, .62 + .4 * u, n2 + ( 1. - q.y / max( top, .05 ) ) * .35 ) * ( 1. - u * u );
    c = c * ( .7 + .3 * n2 ) + vL * ( .25 + .65 * n2 );
  } else {
    glow = 1.;
    if ( kind < 5.5 ) { vec2 q = abs( vQ ); a *= ( exp( -r * r * 26. ) * 1.2 + ( exp( -q.x * 22. - q.y * 3.4 ) + exp( -q.y * 22. - q.x * 3.4 ) ) * .9 + exp( -r * r * 5. ) * .13 ) * smoothstep( 1., .7, r ); }
    else a *= max( exp( -r * r * 6.5 ) - .002, 0. );
  }
  if ( a < .003 ) discard;
  gl_FragColor = vec4( c, 1. );
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
  gl_FragColor = vec4( gl_FragColor.rgb * a, a * ( 1. - glow ) );
}`;

/* ================= air around the camera, without any memory ================= */
const AIR_V = `
${GLSL_LAND}
attribute vec4 seed;    // three random numbers, kind: 0 dust in the light (at night a firefly too), 1 firefly, 2 glitter on the sea
uniform float uCalm, uPx;   // 1 reduced motion, pixels per metre at a distance of one metre
varying vec2 vQ; varying vec4 vC; varying float vKind;     // vC: colour, how much it covers
float hash( float n ) { return fract( sin( n * 12.9898 ) * 4375.5453 ); }
float wave( float speed, float start ) { return sin( mod( E_TIME * speed, 6.2831853 ) + start ); }
void main() {
  float kind = seed.w < .5 && E_NIGHT > .3 ? 1. : seed.w;      // no dust to see at night: those flakes are fireflies then
  gl_Position = vec4( 2., 2., 2., 1. ); vQ = position.xy; vKind = kind; vec3 p, c; float px = 1., cover = 0.; vec3 sunDir = E_MOON > .5 ? E_MOONDIR : E_SUNDIR;
  if ( kind < .5 ) {                                          // dust: a box of it moves along in front of the camera
    if ( E_DUST * E_SUNVIS < .01 ) return;
    vec3 box = vec3( 6., 3.4, 6. ), mid = cameraPosition - 3. * vec3( viewMatrix[0][2], 0., viewMatrix[2][2] ); float slow = 1. - .7 * uCalm;
    vec3 way = vec3( E_WINDX, 0., E_WINDZ ) * E_WINDT * .22 + vec3( wave( .31 * slow, seed.x * 40. ), wave( .23 * slow, seed.y * 50. ) * .7, wave( .27 * slow, seed.z * 60. ) ) * .35;
    p = mod( seed.xyz * box + mod( way, box ) - vec3( mid.x, 0., mid.z ), box ); p.xz += mid.xz - box.xz * .5;
    float edge = min( 1., 4. * ( 1. - length( p.xz - mid.xz ) / ( box.x * .5 ) ) ) * smoothstep( 0., .3, p.y ) * smoothstep( 3.4, 2.4, p.y ); if ( edge <= 0. ) return;
    p.y += max( landAt( p.xz ).x, 0. ) + .05; vec3 e = p - cameraPosition; float d = length( e );
    // flakes turn and flash. Near the eye they are out of focus: large and faint
    float flake = .35 + .65 * pow( abs( wave( .5 + seed.x * 1.4, seed.y * 30. ) ), 3. ), r = max( uPx * ( .012 + .026 * seed.z * seed.z ) / d, 2.6 ), blur = uPx * ( .009 * max( 1. / d - .36, 0. ) + .009 * E_BLUR );
    px = min( r + blur, uPx * .02 ); cover = mix( r * r / ( px * px ), 1., .05 + .2 * E_BLUR ) * flake * edge;
    float back = .675 / pow( max( 1.3225 - 1.15 * dot( e / d, sunDir ), .02 ), 1.5 ), sun = fxSun( p ) * envCloud( p );      // strongest against the light
    c = uSunC * vec3( 1., .95, .8 ) * ( .45 + 1.1 * back ) + uAmbC * .1; cover *= sun * min( ( .1 + 2.2 * E_DUST ) * ( .5 + back ), 1. );
  } else if ( kind < 1.5 ) {                                  // fireflies: where something grows, at night, not in the rain
    float dark = smoothstep( .1, .7, E_NIGHT ) * ( 1. - smoothstep( .05, .3, E_RAIN ) ); if ( dark < .02 ) return;
    vec3 box = vec3( 22., 1., 22. ); vec2 way = vec2( wave( .11 + .1 * seed.x, seed.y * 40. ) + .5 * wave( .37 + .1 * seed.z, seed.x * 40. ), wave( .09 + .1 * seed.z, seed.x * 47. ) + .5 * wave( .31, seed.y * 31. ) ) * 1.3;
    vec2 mid = cameraPosition.xz - 7. * vec2( viewMatrix[0][2], viewMatrix[2][2] ), xz = mod( seed.xz * box.xz + way - mid, box.xz ) - box.xz * .5 + mid; vec4 l = landAt( xz ); float grow = smoothstep( .10, .35, l.y ); if ( grow <= 0. ) return;
    p = vec3( xz.x, l.x + .3 + seed.y * 1.1 + .25 * wave( .7, seed.x * 30. ), xz.y ); float d = length( p - cameraPosition ), beat = pow( max( wave( 1.1 + seed.y * .8, seed.z * 50. ), 0. ), 2.5 );
    px = clamp( uPx * .17 / d, 5., uPx * .06 ); c = vec3( .70, 1., .16 ) * 2.8 * beat * grow * dark * ( 1. - smoothstep( 8., 11., length( xz - mid ) ) );
  } else {                                                    // glitter: short flashes in the path of the light
    float light = max( E_SUNVIS * step( .3, E_DISC ), E_MOON * .5 ); if ( light < .05 ) return;
    float life = ( .5 + .7 * seed.x ) * ( 1. + uCalm ), t = E_TIME / life + seed.y * 7., i = mod( floor( t ), 512. ), f = fract( t ), h1 = hash( i + seed.x * 91. ), h2 = hash( i * 1.7 + seed.z * 57. );
    float far = 7. * pow( 24., h1 ), az = ( h2 - .5 ) * ( .5 + 6.4 / far ); vec2 s = normalize( sunDir.xz ); s = mat2( cos( az ), sin( az ), -sin( az ), cos( az ) ) * s;
    vec2 xz = cameraPosition.xz + s * far; if ( landAt( xz ).x > -.2 ) return; p = vec3( xz.x, .04 + .1 * E_WAVES, xz.y );
    px = ( 5. + 5. * seed.z ) * uPx / 620.; c = ( uSunC * 1.6 + .1 ) * light * sin( 3.1415927 * f ) * ( .5 + .5 * seed.z );
  }
  vec4 q = projectionMatrix * viewMatrix * vec4( p, 1. ); q.xy += position.xy * px / uPx * q.w * vec2( projectionMatrix[0][0], projectionMatrix[1][1] ); vC = vec4( c, cover ); vC.rgb *= mix( envThrough( p ), 1., step( .001, cover ) ); vC.a *= envThrough( p );
  if ( kind > 1.5 ) { vec4 n = projectionMatrix * viewMatrix * vec4( mix( p, cameraPosition, .12 ), 1. ); q.z = n.z / n.w * q.w; }      // the next wave must not cut a flash in half
  gl_Position = q;
}`;
const AIR_F = `
varying vec2 vQ; varying vec4 vC; varying float vKind;
void main() {
  float r = length( vQ ), a; if ( r > 1. ) discard;
  if ( vKind < .5 ) a = exp( -r * r * 10. ) + .12 * ( 1. - r ) * ( 1. - r );
  else if ( vKind < 1.5 ) a = exp( -r * r * 90. ) * 2.2 + ( exp( -r * 8. ) * .5 + .05 * ( 1. - r ) ) * ( 1. - r );
  else { vec2 q = abs( vQ ); a = exp( -r * r * 30. ) + ( exp( -q.x * 16. - q.y * 4. ) + exp( -q.y * 16. - q.x * 4. ) ) * .6 * ( 1. - r ); }
  gl_FragColor = vec4( vC.rgb, 1. );
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
  gl_FragColor = vKind < .5 ? vec4( gl_FragColor.rgb, .75 ) * min( a, 1. ) * vC.a : vec4( gl_FragColor.rgb * a, 0. );      // dust covers a little, everything else only adds light
}`;

/* ================= halos of lamps ================= */
const HALO_V = `
attribute vec4 iLamp;   // place, size (0: not there)
attribute vec4 iGlow;   // colour, number
varying vec2 vQ; varying vec3 vC;
void main() {
  vec4 mv = viewMatrix * vec4( iLamp.xyz, 1. ); float wetAir = min( E_MIST * 40. + E_RAIN * .6 + E_STORM * .3, 1.2 );
  float n = iGlow.w * 17., t = mod( E_TIME, 628.31853 ), flame = 1. - .07 * ( sin( t * 9. + n ) * sin( t * 5.3 + n * 2. ) + sin( t * 2.1 + n ) );
  vC = iGlow.rgb * flame * ( .3 + .7 * ( 1. - E_SUNVIS ) ) * envThrough( iLamp.xyz ) * ( 1. + .6 * wetAir ); vQ = position.xy;
  mv.xy += position.xy * iLamp.w * ( 1. + .6 * wetAir ); gl_Position = fxNearer( mv, .3 ); if ( iLamp.w <= 0. ) gl_Position = vec4( 2., 2., 2., 1. );
}`;
const HALO_F = `
varying vec2 vQ; varying vec3 vC;
void main() {
  float r = length( vQ ); if ( r > 1. ) discard; float e = 1. - r;
  gl_FragColor = vec4( vC * ( exp( -r * 7.5 ) * .62 + e * e * e * .18 ) * smoothstep( 0., .25, e ), 1. );
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

/* ================= what the ground is like at a place, for the processor ================= */
const sandAt = (x, z, y) => { const c = tab(CLIFF, x); return y < .55 && c < .5 || x > 98 && inlet(x, z) < .4 ? 1 : (1 - c) * (1 - sstep(14, 34, z - tab(COAST, x))); };
const onDeck = (x, z) => { const dx = x - 84, dz = z - 14, u = dx * .976 - dz * .218, v = dx * .218 + dz * .976; return Math.abs(u) < 7 && v > -5.05 && v < 4.8; };      // the boards of the beach bar: no sand to stir up
const lapped = () => (.06 + .2 * ENV.waves) * (3.4 - 1.5 * ENV.waves) + .05;      // up to this height the waves wet the sand, same as sea.js
const EARTH = [.50, .31, .17], SAND = [.88, .60, .33], SOIL = [.56, .45, .30], POOL = .474;      // colour of the dust | height of the water in the cave
const WATER = [1, 1, 1], FOAM = [.92, .95, .96], GOLD = [2.1, 1.5, .72];
const R = (a, b) => a + (b - a) * Math.random();
const findBone = (root, name) => { const bare = name.replace('.', ''); let hit = null; root.traverse(o => { if (!hit && o.isBone && (o.name === name || o.name === bare)) hit = o; }); return hit; };
const place = (o, v) => { const e = o.matrixWorld.elements; return v.set(e[12], e[13], e[14]); };      // where something was when its matrix was last computed

export function buildFx({ world, cave, host }) {
  const rnd = seeded(211), outside = { value: 1 }, px = { value: 620 }, washed = { value: 0 }, calm = { value: CALM.matches ? 1 : 0 };
  const shared = { uLand: LAND, uLandOn: outside, uPx: px };

  /* ---------- the four meshes ---------- */
  // ring of marks: first what stands on the ground right now (person, dog, islanders), then shoe prints, then paw prints
  const PEOPLE = 10, LIVE = PEOPLE + 6, SHOES = 90, marks = ring(LIVE + SHOES + 150, ['iPlace', 'iTime', 'iMore']);
  const markMesh = layer(world, marks, 0, { ...shared, uWashed: washed }, MARK_V, MARK_F, blend(THREE.DstColorFactor, THREE.SrcColorFactor));
  const bits = ring(240, ['iFrom', 'iSpeed', 'iLook', 'iTint'], 6);
  const bitMesh = layer(world, bits, 20, shared, BIT_V, BIT_F, blend(THREE.OneFactor, THREE.OneMinusSrcAlphaFactor));
  const AIR = 300, airG = quads(1), seeds = new Float32Array(AIR * 4);
  for (let i = 0; i < AIR; i++) { seeds[i * 4] = rnd(); seeds[i * 4 + 1] = rnd(); seeds[i * 4 + 2] = rnd(); seeds[i * 4 + 3] = [0, 1, 0, 2, 0, 0, 1][i % 7]; }
  airG.setAttribute('seed', new THREE.InstancedBufferAttribute(seeds, 4)); GFX.on(() => { airG.instanceCount = pickQ(100, 200, AIR); });
  const airMesh = layer(world, { g: airG }, 30, { ...shared, uCalm: calm }, AIR_V, AIR_F, blend(THREE.OneFactor, THREE.OneMinusSrcAlphaFactor));

  /* ---------- marks ---------- */
  let nShoe = 0, nPaw = 0;
  function mark(i, kind, x, y, z, turn, seconds, strength, scale, b, c, d) {
    const o = marks.touch(i), a = marks.a;
    a[o] = x; a[o + 1] = y; a[o + 2] = z; a[o + 3] = turn; a[o + 4] = kind; a[o + 5] = ENV.time; a[o + 6] = seconds; a[o + 7] = strength; a[o + 8] = scale; a[o + 9] = b; a[o + 10] = c; a[o + 11] = d;
  }
  // side: 1 right, -1 left. damp: how wet the shoe was
  function print(kind, x, z, turn, strength, side = 1, damp = 0, seconds = 70, scale = 1) {
    const isPaw = kind === PAW, first = isPaw ? LIVE + SHOES : LIVE, n = isPaw ? pickQ(80, 140, 150) : pickQ(50, 80, SHOES), near = isPaw ? .055 : .13; let i = -1;
    for (let j = 0; j < n && i < 0; j++) { const o = (first + j) * marks.w, a = marks.a; if (Math.abs(a[o] - x) < near && Math.abs(a[o + 2] - z) < near && a[o + 7] > 0 && ENV.time - a[o + 5] < a[o + 6]) i = first + j; }      // treading on the spot: the new print takes the place of the old one
    if (i < 0) i = first + (isPaw ? nPaw++ : nShoe++) % n;
    mark(i, kind, x, H(x, z), z, turn, seconds, strength, side * scale, washed.value, damp, Math.random() * 9);
  }

  /* ---------- bits ---------- */
  let nBit = 0;
  function bit(kind, x, y, z, vx, vy, vz, size, seconds, strength, tint, spread = 0, later = 0) {      // later: seconds until it begins
    const o = bits.touch(nBit++ % bits.n), a = bits.a;
    a[o] = x; a[o + 1] = y; a[o + 2] = z; a[o + 3] = ENV.time + later; a[o + 4] = vx; a[o + 5] = vy; a[o + 6] = vz; a[o + 7] = kind;
    a[o + 8] = size; a[o + 9] = seconds; a[o + 10] = Math.random(); a[o + 11] = strength; a[o + 12] = tint[0]; a[o + 13] = tint[1]; a[o + 14] = tint[2]; a[o + 15] = spread;
    if (kind === RING && host.active !== cave) afloat.push({ i: o / bits.w, x, z, up: y - SEA.heightAt(x, z), d: Math.max(.3, size * .5), born: a[o + 3], end: ENV.time + later + seconds });
  }
  // rings and foam ride on the waves as long as they last: height and slope of the water below them
  const afloat = [];
  function ride() {
    for (let k = afloat.length; k--;) {
      const r = afloat[k], a = bits.a, o = r.i * bits.w; if (ENV.time > r.end || a[o + 3] !== r.born) { afloat[k] = afloat[afloat.length - 1]; afloat.pop(); continue; }
      const h = SEA.heightAt(r.x, r.z); bits.touch(r.i); a[o + 1] = h + r.up; a[o + 4] = (SEA.heightAt(r.x + r.d, r.z) - h) / r.d; a[o + 6] = (SEA.heightAt(r.x, r.z + r.d) - h) / r.d;
    }
  }
  // sand and earth thrown up at a step. power 0..1, dx dz: the way the thing moves, the sand flies back
  function puff(x, y, z, power, tint, dx = 0, dz = 0) {
    const n = power > .55 ? 4 : power > .2 ? 3 : 2, wide = .4 + power;
    for (let i = 0; i < n; i++) {
      const back = R(.2, 1.6) * power;
      bit(DUST, x + R(-.06, .06), y + .03, z + R(-.06, .06), -dx * back + R(-.5, .5) * wide, R(.1, .5) * wide, -dz * back + R(-.5, .5) * wide, R(.11, .2) * (.8 + power * .9), R(.7, 1.3) * (.7 + .6 * power), .32 + .34 * power, tint);
    }
    for (let i = 0; i < 1 + 2 * power; i++) bit(GRAIN, x, y + .02, z, -dx * 1.1 * power, R(.8, 1.3) * (.5 + power), -dz * 1.1 * power, R(.007, .010), 1, 1, tint, .35 + .65 * power);
  }
  // a foot, a paw or a ball meets the water. level: height of the surface
  function splash(x, z, level, power) {
    bit(RING, x, level + .02, z, 0, 0, 0, .3 + .35 * power, .9 + .4 * power, .6, WATER);
    if (power > .3) bit(RING, x, level + .025, z, 0, 0, 0, .55 + .5 * power, 1.5 + .4 * power, .4, WATER);
    for (let i = 0; i < 1 + 3 * power; i++) bit(DROP, x, level + .02, z, 0, R(1, 1.6) * (.45 + .8 * power), 0, R(.006, .009), 1.2, .9, WATER, .45 + .75 * power);
    for (let i = 0; i < 1 + power; i++) bit(CROWN, x + R(-.04, .04), level - .02, z + R(-.04, .04), 0, 0, 0, .12 + .2 * power, R(.34, .46) + .15 * power, .34 + .24 * power, FOAM);
    if (power > .5) bit(DUST, x, level + .1, z, 0, R(.5, .9), 0, .16 + .12 * power, .8, .28 * power, FOAM);
  }
  // anything that hits the ground: sand flies, or water
  function hit(x, z, power, dx = 0, dz = 0) {
    if (onDeck(x, z)) return; const y = H(x, z), level = SEA.heightAt(x, z); if (y < level - .015) return splash(x, z, level, power);
    const dry = 1 - Math.max(ENV.wet, y < lapped() ? 1 : 0), sand = sandAt(x, z, y) > .5, path = distPath(x, z) < 2.2;
    if (dry > .15) puff(x, y, z, power * dry * (sand || path ? 1 : .6), sand ? SAND : path ? EARTH : SOIL, dx, dz);
    else if (ENV.puddle > .3) bit(DROP, x, y + .02, z, 0, .7 + .6 * power, 0, .005, .6, .8, WATER, .4 + .4 * power);
  }

  /* ---------- person and dog: contact with the ground, steps ---------- */
  const P = new V(), figures = new Map();
  function figure(a, isDog) {
    let f = figures.get(a); if (f) return f;
    const foot = (heel, toe, side) => ({ heel: findBone(a.root, heel), toe: toe && findBone(a.root, toe), side, x: 0, z: 0, turn: 0, low: 0, ox: NaN, oz: 0, up: false, wet: 0 });
    f = {
      isDog, x: NaN, z: 0, speed: 0, dx: 0, dz: 0, shake: 0, shook: 0,
      feet: isDog ? [foot('fpaw.L', '', -1), foot('fpaw.R', '', 1), foot('hpaw.L', '', -1), foot('hpaw.R', '', 1)] : [foot('foot_l', 'ball_l', -1), foot('foot_r', 'ball_r', 1)],
      body: (isDog ? ['hips', 'spine', 'chest'] : ['pelvis', 'calf_l', 'calf_r']).map(n => findBone(a.root, n))
    };
    figures.set(a, f); return f;
  }
  // the balls that take light away on the ground and on everything else (GLSL_CONTACT in surface.js): first one around all, then five small ones
  function ball(group, k, x, y, z, r) { const o = ENV.occ, j = group * 24 + k * 4; o[j] = x; o[j + 1] = y; o[j + 2] = z; o[j + 3] = r; }

  function follow(a, group, dt, steps, inCave) {
    const isDog = group === 1, f = figure(a, isDog), root = a.root, first = isDog ? 5 : 0, seen = root.visible ? 1 : 0;
    root.updateWorldMatrix(true, true); place(root, P); const rx = P.x, ry = P.y, rz = P.z, e = root.matrixWorld.elements, yaw = Math.atan2(e[8], e[10]);
    let v = dt > 0 && f.x === f.x ? Math.hypot(rx - f.x, rz - f.z) / dt : 0; const jumped = v > 12; if (jumped) v = 0;       // moved by the story, not by walking
    f.speed = v; f.dx = v > .2 ? (rx - f.x) / dt / v : 0; f.dz = v > .2 ? (rz - f.z) / dt / v : 0; f.x = rx; f.z = rz;
    ball(group, 0, rx, ry + .3, rz, isDog ? 1.4 : 1.6);
    for (let i = 0; i < f.feet.length; i++) {
      const k = f.feet[i]; let x = rx + k.side * .1, z = rz, low = 0; k.turn = yaw;
      if (k.toe && k.heel) {
        place(k.heel, P); const hx = P.x, hy = P.y, hz = P.z; place(k.toe, P); const l = Math.hypot(P.x - hx, P.z - hz) || 1, sx = (P.x - hx) / l, sz = (P.z - hz) / l;
        ball(group, i * 2 + 1, hx, Math.max(ry, hy - .03), hz, .085); ball(group, i * 2 + 2, P.x, Math.max(ry, P.y + .03), P.z, .085);
        low = Math.min(hy - .074, P.y - .009) - ry; k.turn = Math.atan2(sx, sz); x = hx + sx * .078; z = hz + sz * .078;          // from the ankle to the middle of the sole
      } else if (k.heel) {
        place(k.heel, P); low = P.y - ry - .038; x = P.x + Math.sin(yaw) * .03; z = P.z + Math.cos(yaw) * .03; ball(group, i + 1, x, Math.max(ry + .02, P.y - .02), z, .055);
      }
      // a foot that was moving and stops low over the ground has touched down
      if (!steps || jumped || k.ox !== k.ox || !(dt > 0)) k.up = false;
      else {
        const s = Math.hypot(x - k.ox, z - k.oz) / dt;
        if (s > Math.max(.45, v * .8)) k.up = true; else if (k.up && low < .05 && s < Math.max(.3, v * .45)) { k.up = false; step(f, k, x, z, ry, inCave); }
      }
      k.ox = x; k.oz = z; k.x = x; k.z = z; mark(first + i, isDog ? PAD : SOLE, x, ry, z, k.turn, 9, seen, k.side, Math.max(0, low), 0, 0);
    }
    // knees and seat: one knee on the ground, sitting, lying
    let lowest = 9, bx = rx, bz = rz, seat = 9, sx = rx, sz = rz;
    for (let i = 0; i < 3; i++) {
      if (!f.body[i]) continue; place(f.body[i], P); const h = P.y - ry; if (h < lowest) { lowest = h; bx = P.x; bz = P.z; }
      if (!isDog && i) mark(first + 1 + i, KNEE, P.x, ry, P.z, yaw, 9, h < .3 ? seen : 0, 1, Math.max(0, h - .07), 0, 0); else if (h < seat) { seat = h; sx = P.x; sz = P.z; }
    }
    ball(group, 5, bx, ry + (lowest < 9 ? Math.max(lowest, .05) : .6), bz, isDog ? .15 : .16);
    mark(first + 4, BODY, sx, ry, sz, yaw, 9, seat < .45 ? seen : 0, isDog ? .7 : .8, Math.max(0, seat - .1), 0, 0);
    const o = isDog ? ENV.dog : ENV.you; o[0] = rx; o[1] = ry; o[2] = rz; if (isDog) ENV.dogR = .4; else ENV.youR = .55;
    if (f.shake > 0) wring(f, dt, yaw);
  }
  function step(f, k, x, z, ry, inCave) {
    const run = sstep(2.2, 4.6, f.speed), power = (f.isDog ? .45 : .75) * (.22 + .78 * run);
    if (inCave) {      // wet rock with pools: the ring lies on the level of the water, where the rock is higher it stays hidden
      bit(RING, x, POOL + .004, z, 0, 0, 0, .3 + .3 * power, 1, .5, WATER); if (run > .2) bit(DROP, x, ry + .01, z, 0, .7, 0, .005, .7, .8, WATER, .5); return;
    }
    if (onDeck(x, z)) return; hit(x, z, power, f.dx, f.dz); const y = H(x, z); if (y < SEA.heightAt(x, z) - .015) { k.wet = 1; return; }
    const damp = Math.max(k.wet, ENV.wet * .8, y < lapped() ? .8 : 0), soft = Math.max(sandAt(x, z, y), ENV.wet > .4 ? .55 : distPath(x, z) < 2.2 ? .35 : 0);
    if (soft > .3) print(f.isDog ? PAW : SHOE, x, z, k.turn, soft * (.85 + .15 * run), k.side, damp, 70, f.isDog ? 1.35 : 1);
    if (k.wet > .3) bit(DROP, x, y + .12, z, f.dx * .3, .3, f.dz * .3, .005, .5, .8, WATER, .35);       // fresh out of the water he drips
    k.wet = Math.max(0, k.wet - .12);
  }

  /* ---------- the dog shakes himself ---------- */
  // the player comes down after a jump: what lies there flies away to all sides. On walls, roofs and boards only a little dust
  const STONE = [.70, .64, .54], DARK = [.10, .085, .065], STRAW = [.86, .66, .32], ground = (x, z, y) => sandAt(x, z, y) > .5 ? SAND : distPath(x, z) < 2.2 ? EARTH : SOIL;
  function comeDown(x, z, power, wet) {
    if (wet) return splash(x, z, SEA.heightAt(x, z), .4 + 1.6 * power); const y = host.player.root.position.y, land = H(x, z), high = y > land + .3 || onDeck(x, z) || host.active === cave, dry = high ? .45 : 1 - .8 * Math.max(ENV.wet, y < lapped() ? 1 : 0), tint = high ? STONE : ground(x, z, y), n = Math.round((high ? 4 : 6) + 6 * power), turn = R(0, 6.28);
    for (let i = 0; i < n; i++) { const a = turn + (i + R(-.3, .3)) / n * 6.283, c = Math.cos(a), s = Math.sin(a), v = R(.8, 1.2) * (1 + 1.6 * power); bit(DUST, x + c * .17, y + .05, z + s * .17, c * v, R(.12, .42), s * v, R(.17, .25) * (1 + .7 * power), R(.9, 1.3) * (1 + .4 * power), (.55 + .35 * power) * dry, tint); }
    if (!high) for (let i = 0; i < 1 + 3 * power; i++) bit(GRAIN, x, y + .03, z, 0, R(.9, 1.4) * (.6 + power), 0, R(.007, .011), 1, dry, tint, .8 + 1.1 * power);
  }
  // somebody falls or dives into the sea. v: how fast, in metres per second (from a boat 6, from the high cliff 24)
  function plunge(x, z, v) {
    const y = SEA.heightAt(x, z), p = Math.min(1.8, Math.max(.3, v / 12)), n = Math.round(5 + 3 * p), turn = R(0, 6.28), S = Math.sqrt(p);
    // white water all round the hole, then a column from its middle
    for (let i = 0; i < n; i++) { const a = turn + (i + R(-.3, .3)) / n * 6.283, c = Math.cos(a), s = Math.sin(a); bit(CROWN, x + c * .3 * p, y - .05, z + s * .3 * p, c * .5 * p, 0, s * .5 * p, R(.24, .34) * (.5 + p), R(.5, .65) * (.8 + .3 * p), .34, FOAM); }
    bit(CROWN, x, y - .05, z, 0, 0, 0, .25 + .62 * p, .8 + .35 * p, .34, FOAM, 0, .10); bit(CROWN, x + R(-.1, .1), y - .05, z + R(-.1, .1), 0, 0, 0, .15 + .42 * p, .7 + .35 * p, .4, FOAM, 0, .16);
    for (let i = 0; i < 5 + 6 * p; i++) bit(DROP, x + R(-.25, .25) * p, y + .05, z + R(-.25, .25) * p, 0, R(2.2, 4.6) * S, 0, i % 2 ? R(.008, .014) : R(.016, .026) * S, 1.7, .9, WATER, R(1, 1.9) * S, i % 3 * .06);
    for (let i = 0; i < 1 + 2 * p; i++) bit(DUST, x + R(-.35, .35) * p, y + .2 * p, z + R(-.35, .35) * p, R(-.8, .8) * S, R(.4, 1.5) * S, R(-.8, .8) * S, R(.24, .38) * (.4 + p), R(.9, 1.3) * (.8 + .3 * p), .10 + .05 * p, FOAM, 0, .08);
    for (let i = 0; i < 3; i++) bit(RING, x, y + .02, z, 0, 0, 0, (.8 + .9 * i) * (.5 + .7 * p), 1.5 + 1.1 * i + .4 * p, .8 - .2 * i, WATER, 0, i * .22);
    // it lies there for a while, and bubbles come up
    bit(RING, x, y + .03, z, 0, 0, 0, .5 + .75 * p, 3.4 + 1.8 * p, .85, FOAM, 1, .1); bit(RING, x + R(-.3, .3), y + .03, z + R(-.3, .3), 0, 0, 0, .35 + .4 * p, 3 + p, .75, FOAM, 1, .9 + .3 * p);
  }
  // one stroke of a swimmer; dx, dz: where to, k: how fast (0: he only treads water). The hands go in front, the feet leave foam behind
  let arm = 1;
  function stroke(x, z, dx, dz, k) {
    const y = SEA.heightAt(x, z), at = (f, s) => [x + dx * f - dz * s, z + dz * f + dx * s]; arm = -arm;
    if (!k) { bit(RING, x + R(-.1, .1), y + .02, z + R(-.1, .1), 0, 0, 0, R(.6, .85), 2, .5, WATER); return; }
    const [hx, hz] = at(.62, arm * .26), [fx, fz] = at(-.95, arm * .08), [bx, bz] = at(-.35, arm * .3);
    bit(DROP, hx, y + .03, hz, dx * .7, R(.7, 1.1) * k, dz * .7, R(.005, .008), .8, .9, WATER, .45); bit(CROWN, hx, y - .03, hz, dx * .3, 0, dz * .3, R(.09, .13), .34, .24, FOAM); bit(RING, hx, y + .02, hz, 0, 0, 0, .42, 1.4, .5, WATER);
    bit(DROP, fx, y + .03, fz, -dx * .3, R(.8, 1.3) * k, -dz * .3, R(.005, .008), .8, .9, WATER, .5); bit(RING, fx, y + .025, fz, 0, 0, 0, R(.26, .38) * (.6 + .5 * k), 2.2, .6, FOAM, 1); bit(RING, bx, y + .02, bz, 0, 0, 0, .95, 2.4, .5, WATER);
  }
  // somebody leaps into a heap of straw
  function chaff(x, y, z) {
    for (let i = 0; i < 8; i++) { const a = i * .785 + R(0, .6), s = R(.6, 1.6); bit(GRAIN, x + Math.cos(a) * .4, y + .1, z + Math.sin(a) * .4, Math.cos(a) * s, R(2.4, 4.6), Math.sin(a) * s, R(.06, .10), R(1.8, 2.6), 1, STRAW, R(1.2, 2.6)); }
    for (let i = 0; i < 5; i++) { const a = i * 1.257 + R(0, 1); bit(DUST, x + Math.cos(a) * .7, y - .1, z + Math.sin(a) * .7, Math.cos(a) * 1.3, R(.3, .9), Math.sin(a) * 1.3, R(.26, .4), R(1.1, 1.7), .3, STRAW); }
  }
  // small stones come loose under the hands and feet of somebody who climbs. nx, nz: away from the wall
  function crumble(x, y, z, nx, nz, rock) {
    const tint = rock ? DARK : EARTH; for (let i = 0; i < (rock ? 3 : 2); i++) { const s = R(-.3, .3), h = i ? R(.1, .5) : R(1.2, 1.7); bit(GRAIN, x + nx * .3 - nz * s, y + h, z + nz * .3 + nx * s, nx * R(.3, .8), R(0, .4), nz * R(.3, .8), R(.010, .017), 1.8, 1, tint, .3); }
    bit(DUST, x + nx * .22 + nz * .15, y + .25, z + nz * .22 - nx * .15, nx * .25, -.2, nz * .25, R(.11, .16), 1, .28, rock ? EARTH : STONE);
  }
  function shake(a = host.dog) { const f = a && figure(a, true); if (f) { f.shake = .95; f.shook = 0; } }
  function wring(f, dt, yaw) {
    f.shake -= dt; f.shook += Math.min(dt, .06) * (CALM.matches ? 12 : 42) * Math.min(1, f.shake * 3 + .3);
    while (f.shook > 1) {
      f.shook--; const b = f.body[Math.floor(Math.random() * 3)]; if (!b) return; place(b, P);
      const side = Math.sin(ENV.time * 38) > 0 ? 1 : -1, up = R(.1, 1.3), out = Math.cos(up) * side, ox = Math.cos(yaw) * out, oz = -Math.sin(yaw) * out, s = R(1.3, 2.6);   // away from the back, left and right in turn
      bit(DROP, P.x + ox * .12, P.y + .04 + Math.sin(up) * .1, P.z + oz * .12, ox * s + f.dx * f.speed, Math.sin(up) * s * .9 + .4, oz * s + f.dz * f.speed, R(.0045, .007), 1.2, .9, WATER, .7);
      if (Math.random() < .3) bit(DUST, P.x + ox * .15, P.y + .1, P.z + oz * .15, ox * 1.2, .5, oz * 1.2, R(.12, .2), .6, .15, FOAM);
    }
  }

  /* ---------- the people of the island stand on the ground too ---------- */
  const others = host.npcs.map(n => [findBone(n.root, 'foot_l'), findBone(n.root, 'ball_l'), findBone(n.root, 'foot_r'), findBone(n.root, 'ball_r'), n.root]);
  function islanders(i) {
    const n = others[i]; if (!n || !n[0] || !n[1] || !n[2] || !n[3]) return; const root = n[4], cam = host.camera.position; place(root, P); const y = P.y, near = root.visible && Math.hypot(P.x - cam.x, P.z - cam.z) < 32;
    for (let k = 0; k < 2; k++) {
      place(n[k * 2], P); const x = P.x, z = P.z; place(n[k * 2 + 1], P); const l = Math.hypot(P.x - x, P.z - z) || 1;
      mark(PEOPLE + i * 2 + k, SOLE, x + (P.x - x) / l * .078, y, z + (P.z - z) / l * .078, Math.atan2(P.x - x, P.z - z), 9, near ? 1 : 0, k ? 1 : -1, 0, 0, 0);
    }
  }

  /* ---------- ball and goat ---------- */
  let toy = null, tx = 0, ty = 0, tz = 0, fall = 0, rolled = 0; const goat = host.spots.find(s => s.id === 'goat'); let gx = NaN, gz = 0;
  function playthings(dt) {
    if (!toy && frameNo.n % 40 === 0) toy = world.children.find(o => o.isMesh && o.geometry.parameters && o.geometry.parameters.radius === .058) || null;
    if (toy && toy.visible && dt > 0) {
      const p = toy.position, vy = (p.y - ty) / dt, far = Math.hypot(p.x - tx, p.z - tz), low = p.y - Math.max(H(p.x, p.z), -.05) < .16;
      if (low && fall < -.8 && vy > fall * .3) { hit(p.x, p.z, Math.min(.9, -fall * .13)); if (sandAt(p.x, p.z, p.y) > .5) mark(LIVE + nShoe++ % 50, DENT, p.x, H(p.x, p.z), p.z, 0, 40, .9, 1, washed.value, 0, Math.random() * 9); }
      rolled = low && far < 1 ? rolled + far : 0; if (rolled > .4) { rolled = 0; hit(p.x, p.z, .08); } tx = p.x; ty = p.y; tz = p.z; fall = vy;
    } else fall = 0;
    if (goat && goat.obj) { place(goat.obj, P); if (gx !== gx) { gx = P.x; gz = P.z; } const far = Math.hypot(P.x - gx, P.z - gz); if (far > .4) { if (far < 2) hit(P.x, P.z, .14); gx = P.x; gz = P.z; } }
  }

  /* ---------- things worth taking: a quiet glint now and then, a few golden motes ---------- */
  const FINDS = { drift: 0, shell: 0, jar: F => !F.bisc, keyhook: F => F.askedDog && !F.gotKey, oar: 0, rose: F => F.goat && !F.rose, pool: F => F.line && !F.caught && !host.has('mussel'), page_beach: 0, page_bar: 0, page_tower: 0, page_quarry: 0, page_cave: 0 };
  const finds = host.spots.filter(s => (s.id in FINDS || s.find) && s.obj).map(s => ({ cave: !!s.cave, obj: s.obj, on: () => (!s.show || s.show()) && (s.find ? s.find() : !FINDS[s.id] || FINDS[s.id](host.F)), at: null, r: 0, glint: R(0, 2), mote: R(0, 1) }));
  finds.push({ cave: true, at: new V(4.6, .4, -3.4), r: .2, on: () => host.F.open && !host.has('chart'), glint: 0, mote: 0 });
  const box = new THREE.Box3(), part = new THREE.Box3();
  function measure(f) {      // where to put the light: in the middle of the thing, but low on something that lies there with a branch in the air
    box.makeEmpty(); f.obj.updateWorldMatrix(true, true); f.obj.traverse(o => { if (o.isMesh && o.visible) { if (!o.geometry.boundingBox) o.geometry.computeBoundingBox(); box.union(part.copy(o.geometry.boundingBox).applyMatrix4(o.matrixWorld)); } });
    if (box.isEmpty()) { f.at = f.obj.getWorldPosition(new V()); f.r = .15; return; }
    f.at = box.getCenter(new V()); f.r = Math.min(.4, box.getSize(P).length() * .3); if (P.x + P.z > P.y * 2.5) f.at.y = Math.min(f.at.y, box.min.y + .28);
  }
  function glints(tt, inCave) {
    if (frameNo.n % 6) return; const cam = host.camera.position;
    for (const f of finds) {
      if (f.cave !== inCave || tt < f.glint && tt < f.mote || !f.on()) continue;
      if (!f.at) measure(f);
      const far = f.at.distanceTo(cam); if (far > 28) continue; const k = 1 / Math.max(far, .1), x = f.at.x, y = f.at.y, z = f.at.z, tx = (cam.x - x) * k, tz = (cam.z - z) * k;
      if (tt >= f.glint) { f.glint = tt + R(1.8, 3) * (CALM.matches ? 2 : 1); bit(GLINT, x + tx * f.r + tz * R(-.6, .6) * f.r, y + R(-.1, .7) * f.r, z + tz * f.r - tx * R(-.6, .6) * f.r, 0, .02, 0, .19, R(.8, 1.1), .95, GOLD); }
      if (tt >= f.mote) { f.mote = tt + R(.5, .9); bit(MOTE, x + R(-1, 1) * f.r, y + R(-.5, .3) * f.r, z + R(-1, 1) * f.r, 0, R(.14, .26), 0, .011, R(1.8, 2.8), .8, GOLD); }
    }
  }

  /* ---------- the way they came: a trail from the water to the pair of the title picture ---------- */
  function along(points, stride, f) {
    const c = new THREE.CatmullRomCurve3(points.map(p => new V(p[0], 0, p[1])), false, 'centripetal'), n = Math.round(c.getLength() / stride), p = new V(), d = new V();
    for (let i = 0; i <= n; i++) { c.getPointAt(i / n, p); c.getTangentAt(i / n, d); f(p.x, p.z, Math.atan2(d.x, d.z), i % 2 ? 1 : -1); }
  }
  function trail(you, dog) {      // he came up from the water in a curve, the dog ran round him once before he sat down
    const A = you.root.getWorldPosition(new V()), B = dog.root.getWorldPosition(new V()), j = k => (rnd() - .5) * k, stays = 1e7;
    along([[3.9, .5], [2.2, 2.6], [.75, 4.9], [1.2, 7.2], [A.x - .02, A.z - .42]], .62, (x, z, a, s) => print(SHOE, x - Math.cos(a) * s * .1, z + Math.sin(a) * s * .1, a - s * .1 + j(.08), .95, -s, 0, stays));
    along([[5.2, .5], [3.6, 3], [2.4, 5.2], [3.4, 7.6], [A.x + .95, A.z + .1], [A.x + .3, A.z + .85], [B.x - .1, B.z + .85], [B.x - .72, B.z + .2], [B.x - .45, B.z - .55], [B.x, B.z - .45]], .17,
      (x, z, a, s) => print(PAW, x - Math.cos(a) * s * .075 + j(.03), z + Math.sin(a) * s * .075 + j(.03), a + j(.2), .95, -s, 0, stays, 1.3));
  }

  /* ---------- lamps: whatever glows by itself in the things of the island, and whatever carries userData.halo = { size, color } ---------- */
  const lamps = [], flame = new THREE.Color('#ff9a3c'); world.updateMatrixWorld(true);
  world.traverse(o => {
    const h = o.userData.halo; if (h) { place(o, P); lamps.push({ o, x: P.x, y: P.y, z: P.z, n: 1, size: h.size || 1.2, color: new THREE.Color(h.color || '#ff9a3c') }); }
    const own = o.isMesh && o.geometry.attributes.aMove; if (!own || own.itemSize < 4) return; const at = o.geometry.attributes.position;      // third number: how much a corner glows by itself. Corners close together are one flame or bulb
    for (let i = 0; i < at.count; i++) {
      if (own.getZ(i) < .98) continue; P.fromBufferAttribute(at, i).applyMatrix4(o.matrixWorld); let l = lamps.find(l => l.o === o && Math.abs(l.x / l.n - P.x) + Math.abs(l.y / l.n - P.y) + Math.abs(l.z / l.n - P.z) < .3);
      if (!l) lamps.push(l = { o, x: 0, y: 0, z: 0, n: 0, size: 0, color: flame }); l.x += P.x; l.y += P.y; l.z += P.z; l.n++;
    }
  });
  for (const l of lamps) { l.x /= l.n; l.y /= l.n; l.z /= l.n; }
  for (const l of lamps) if (!l.size) {      // a large lampshade, a bulb in a chain, a single flame. Most light goes down
    l.size = l.n > 40 ? 1.4 : lamps.some(k => k !== l && Math.hypot(k.x - l.x, k.y - l.y, k.z - l.z) < .9) ? .3 : .8; if (l.size > .5) l.y -= l.size * .2;
  }
  const halo = lamps.length ? ring(lamps.length, ['iLamp', 'iGlow']) : null, there = o => { for (; o; o = o.parent) if (!o.visible) return false; return true; };
  if (halo) { lamps.forEach((l, i) => halo.a.set([l.x, l.y, l.z, l.size, l.color.r, l.color.g, l.color.b, i % 23 + 1], i * 8)); layer(world, halo, 32, {}, HALO_V, HALO_F, blend(THREE.OneFactor, THREE.OneFactor)); }
  // the lantern of the boat goes along when the boat sails, and rocks with it
  const carried = []; function carry(root) { root.updateWorldMatrix(true, true); lamps.forEach((l, i) => { for (let o = l.o; o; o = o.parent) if (o === root) { l.root = root; carried.push({ l, i, at: root.worldToLocal(new V(l.x, l.y, l.z)) }); break; } }); }
  function carryOn() { for (const c of carried) { P.copy(c.at).applyMatrix4(c.l.root.matrixWorld); const k = c.i * 8; if (Math.abs(halo.a[k] - P.x) + Math.abs(halo.a[k + 1] - P.y) + Math.abs(halo.a[k + 2] - P.z) > .002) { halo.touch(c.i); halo.a[k] = P.x; halo.a[k + 1] = P.y; halo.a[k + 2] = P.z; halo.send(); } } }
  function lanterns(i) { const l = lamps[i]; if (!l) return; const size = there(l.root || l.o) ? l.size : 0; if (halo.a[i * 8 + 3] !== size) { halo.a[halo.touch(i) + 3] = size; halo.send(); } }      // one lamp per frame: a lantern that was taken away has no halo

  /* ---------- every frame ---------- */
  const me = { shake, puff, splash, comeDown, hit, bit, carry, plunge, stroke, crumble, chaff, still: false };      // still: the finds do not glint, a scene has the picture for itself
  let trailed = false;
  every((dt, tt) => {
    const pair = host.pair(), you = pair[0], dog = pair[1], onStage = !!you && you !== host.player, inCave = !onStage && host.active === cave, scene = inCave ? cave : world;
    if (markMesh.parent !== scene) {      // the meshes go along into the cave and back, what was flying stays behind
      for (const m of [markMesh, bitMesh]) { scene.add(m); m.layers.set(inCave ? 0 : 1); } for (let i = 0; i < bits.n; i++) bits.a[bits.touch(i) + 3] = -999;
    }
    outside.value = inCave ? 0 : 1; px.value = innerHeight * .5 * GFX.dpr / Math.tan((host.camera.fov || 55) * Math.PI / 360); washed.value += ENV.rain * dt / 26; readLight(inCave);
    if (you) follow(you, 0, dt, !onStage, inCave); if (dog) follow(dog, 1, dt, !onStage, inCave);
    if (onStage && you.root.parent.visible) { if (!trailed) { trailed = true; trail(you, dog); } } else trailed = false;
    if (!inCave) { islanders(frameNo.n % 24); playthings(dt); lanterns(frameNo.n % Math.max(lamps.length, 60)); carryOn(); }
    if (!onStage && !me.still) glints(tt, inCave);
    if (!inCave && afloat.length) ride(); marks.send(); bits.send();
  });
  return me;
}
