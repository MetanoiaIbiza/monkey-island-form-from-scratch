// The hidden orchard above the quarry: a round platform with the water wheel, the channel, the tank, beds, fruit trees, pergola, shed, hives and the wall around it all.
// Everything is written in metres from the middle of the orchard (INLAND.orchard in terrain.js): x east, z inland, y up. What there is to do stands in places/orchard.js.
//   const A = makeOrchard(world)     A.at(x, z): place in the world; A.spots: where things are; A.donkey; A.show({ pot, turns }); A.flow: how far the water has come; A.cast(angle): the donkey takes her place for a picture of the film; A.tick(dt, time)
// The wheel is one mesh with bones: the upright axle with beam and toothed wheel, the drum, and one bone for each pot. The donkey leads: the angle of the axle is the way she has gone.
import * as THREE from '../lib/three.js';
import { ENV, LITE, envUniforms } from './core.js';
import { H, INLAND, lerp, noise2, onWay, sstep } from './terrain.js';
import { deck, solid, wallsAt } from './solid.js';
import { M, PLAIN, boulder, lie, tile } from './finds.js';
import { LEAF, LEAF_F, LEAF_V, bindShadow, leafMaterial, twigs } from './flora.js';
import { donkey } from './donkey.js';
import { Batch, CLAY, CLOTH, CORE, CUT, DARK, DRY, FINE, GREY, IRON, LIME, R, REED, ROPE, SHADE, STRAW, V3, WICKER, WOOD, basket, bowl, bunch, coil, crook, footed, footing, geometry, jit, lashing, limb, masonry, pick, piece, rope, shade, sow, tone, trunk } from './props.js';

const { sin, cos, abs, min, max, floor, ceil, round, sign, PI, sqrt, hypot, atan2, exp } = Math, TAU = PI * 2, clamp = (x, a = 0, b = 1) => x < a ? a : x > b ? b : x;
const O = INLAND.orchard, wheel = [-5.6, -2.6], TOP = 1, ROUND = 4.3, WALK = 3.1, DRUM = .71, POTS = 12, PITCH = TAU * DRUM / 8, SLOT = [.62, 1.46, .95];      // the platform: middle, height, radius, way of the donkey | the drum: radius, number of pots on the chain, way from pot to pot, opening of the well
const TO_TANK = .588, RAMP = -.835, tank = [5.2, 4.6], INNER = 2.1, RIM = .6, shed = [-10.6, -8.2, .927], arbor = [-7.5, 6.7, -.397], gate = [5, -14.3];
const beds = [[9, -7.35], [9, -4.4], [9, -1.45]], BED = [2.8, .72];
// kind: 0 orange, 1 lemon, 2 pomegranate, 3 fig
const TREES = [[9.7, 2.3, 0, 1.28], [12.7, 1.7, 0, 1.12], [9.8, 5.5, 0, 1.2], [12.7, 4.9, 0, 1.16], [9.5, 8.7, 0, 1.24], [-11.2, 7.4, 0, 1.22], [8.3, -11.2, 0, 1.1], [.3, 12.0, 1, 1.12], [3.5, 11.7, 1, 1.2], [6.6, 10.7, 1, 1.05], [-3.3, 11.3, 2, 1.05], [-2.3, 7.6, 2, .95], [-12.4, 1.6, 3, 1.95]];
const EARTH = { skin: 'stone', tint: '#8a5a3c', rough: 1, su: 1.6, sv: 1.6, vary: .08, keep: .95 }, TROD = { skin: 'stone', tint: '#b99a74', rough: 1, su: .8, sv: .8, vary: 0, keep: .7 }, SLAB = ['#cdb994', '#c4ad86', '#d6c4a2', '#b8a27e', '#c9b48e'];
const MARES = { ...CUT, keep: .7, su: .55, sv: .55 }, PAVE = { ...LIME, keep: .62, su: .5, sv: .5 };      // sandstone as warm as the quarry it comes from, and the slabs
const wood = (tint, o) => ({ ...DARK, tint, ...o }), LOG = { ...DARK, skin: 'bark', tint: '#8d7355', su: 1.2, sv: .7 };

export const ORCHARD = { at: O, wheel, tank, beds, gate, shed, arbor };

/* ================= leaves ================= */
// Every leaf of the orchard is one draw call: a twig on a card, drawn by sources/scenery/orchard and lit by the shader of flora.js. Fruit are cards too: round, whoever looks at them. kind 0 turns to the eye, 1 stands upright out of the ground
const CELL = { orange: 0, fig: 1, vine: 2, narrow: 3, grass: 4, herb: 5, dry: 6, fruit: 7 }, CELLS = [[0, 0, 512], [512, 0, 512], [0, 512, 512], [512, 512, 256], [768, 512, 256], [768, 768, 256], [512, 768, 128], [640, 768, 128], [640, 896, 128], [512, 896, 128]];      // left, top, size
let leafSet = null; const pictures = () => { if (leafSet) return leafSet; const get = n => { const t = new THREE.TextureLoader().load(`assets/gx_orchard_${n}.webp`); t.anisotropy = LITE ? 2 : 4; return t; }, tex = get('leaves'); tex.colorSpace = THREE.SRGBColorSpace; return leafSet = { uLeaf: { value: tex }, uRelief: { value: get('relief') } }; };
class Leaves {
  constructor() { this.a = { position: [], spot: [], puff: [], hull: [], tint: [] }; this.i = []; }
  card(x, y, z, rx, ry, n, open, cell, tint, l = 1, up = 0) {
    const a = this.a, o = a.position.length / 3, q = R(), L = hypot(...n) || 1, spin = up ? (R() < .5 ? 0 : 10) : jit(.55) + (R() < .5 ? 10 : 0), k = l * (.88 + .24 * R());
    for (const [u, v] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) { a.position.push(u, v, up); a.spot.push(x, y, z, q); a.puff.push(rx, ry, spin, cell); a.hull.push(n[0] / L, n[1] / L, n[2] / L, open); a.tint.push(tint[0] * k, tint[1] * k, tint[2] * k); }
    this.i.push(o, o + 1, o + 2, o + 1, o + 3, o + 2);
  }
  // a crown: humps on a ball, twigs that look out of it, dark ones in its heart. bottom: how far down it reaches (-1 .. 1)
  crown(x, y, z, rx, ry, n, s, cell, tint, o = {}) {
    const w = R() * 9, bottom = o.bottom ?? -.72, hump = (a, v) => .14 * sin(a * 3 + w + v * 2.6) + .10 * sin(a * 5 - w * 2 + v * 5) + .07 * sin(v * 7 + w);
    for (let i = 0; i < n; i++) { const v = lerp(1, bottom, (i + .5) / n), a = i * 2.39996 + w, q = sqrt(max(0, 1 - v * v)), m = hump(a, v), inner = i % 4 === 3, r = inner ? .62 : 1 + m + jit(.05), loose = !inner && i % 11 === 0 ? 1.14 : 1, d = r * loose, c = cos(a), e = sin(a);
      this.card(x + c * q * rx * d, y + v * ry * d, z + e * q * rx * d, s * (inner ? 1.25 : .86 + .3 * R()), s * (inner ? 1.25 : .86 + .3 * R()), [c * q, v * .9 + .25, e * q], clamp((inner ? .24 : .60) + .30 * v + m * 1.5, .1, 1), cell, tint, inner ? .8 : 1 + .25 * m); }
    return (a, v, d = 1) => { const q = sqrt(max(0, 1 - v * v)), r = (1 + hump(a, v)) * d; return [x + cos(a) * q * rx * r, y + v * ry * r, z + sin(a) * q * rx * r]; };      // a point on this crown, for its fruit
  }
  mesh(parent) {
    const g = new THREE.BufferGeometry(); for (const [k, n] of [['position', 3], ['spot', 4], ['puff', 4], ['hull', 4], ['tint', 3]]) g.setAttribute(k, new THREE.Float32BufferAttribute(this.a[k], n)); g.setIndex(this.i);
    const { mats, set } = twigs(), make = more => leafMaterial({ name: 'orchard leaves', vertexShader: LEAVES_V, fragmentShader: LEAF_F.replace('vec2( 2048., 1024. )', 'vec2( 1024. )'), ...more }, { ...set, ...pictures(), uShine: { value: 1.9 } }), m = make({}), s = make({ defines: { SHADOW: 1 } });
    mats.push(m); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 1.6, 0), 18); const o = new THREE.Mesh(g, m); o.customDepthMaterial = s; o.castShadow = true; o.onBeforeRender = bindShadow; o.raycast = () => {}; parent.add(o); return o;
  }
}
const LEAVES_V = /* glsl */`#include <common>
${LEAF} ${LEAF_V}
const vec3 CELLS[ ${CELLS.length} ] = vec3[ ${CELLS.length} ]( ${CELLS.map(([x, y, n]) => `vec3( ${(x / 1024).toFixed(4)}, ${(1 - (y + n) / 1024).toFixed(4)}, ${(n / 1024).toFixed(4)} )`).join(', ')} );
attribute vec4 spot, puff, hull; attribute vec3 tint;      // place and chance | half width, half height, turn (+ 10: mirrored), picture | way it looks, open sky | colour
void main() {
  vec3 c = ( modelMatrix * vec4( spot.xyz, 1. ) ).xyz, n = hull.xyz, f, side, up, at; float chance = spot.w, dim, flip = 1. - 2. * step( 5., puff.z ), a = puff.z - 5. + 5. * flip; vec2 r = puff.xy; vec3 cell = CELLS[ int( puff.w + .5 ) ]; vec3 wind = windAt( c.xz, chance );
  if ( position.z < .5 ) {
    r *= clearView( c, r.x ); f = normalize( toLight( c ) + n * .3 ); up = n - f * dot( n, f ); up += cross( f, aside( f ) ) * .4; up = normalize( up - f * dot( up, f ) + vec3( 0., 1e-4, 0. ) ); side = cross( up, f ); vec3 s0 = side; a += wind.z * E_WIND * .12 * sin( uWind.w + chance * 30. ); side = ( s0 * cos( a ) + up * sin( a ) ) * flip; up = up * cos( a ) - s0 * sin( a );
    at = c + side * position.x * r.x + up * ( position.y + .16 ) * r.y; at.xz += wind.xy * .07; n = normalize( n * .85 + ( side * position.x + up * position.y ) * .5 ); dim = .72 + .28 * position.y;
  } else {
    f = toLight( c ); f = normalize( vec3( f.x, 0., f.z ) + vec3( 1e-4, 0., 0. ) ); up = vec3( 0., 1., 0. ); side = cross( up, f ) * flip; float t = position.y * .5 + .5; at = c + side * position.x * r.x + up * t * 2. * r.y; at.xz += ( wind.xy * .5 + ( hull.xz ) * .3 ) * t * t * r.y; dim = .42 + .58 * t; n = normalize( n + side * position.x * .4 );
  }
  vUv = cell.xy + ( position.xy * .488 + .5 ) * cell.z; gl_Position = projectionMatrix * viewMatrix * vec4( at, 1. );
  #ifndef SHADOW
    shade( at, side, up, f, n, sunAt( mix( c, at, .6 ) + uSunD * .16 + n * .12 ), hull.w * dim, tint * ( .85 + .3 * chance ), vec3( .1 ) );
  #endif
}`;

/* ================= water ================= */
// One mesh for all water. way: when it gets here (metres from the wheel, compared with uFlow), kind: 0 running, 1 the tank, 2 falling (2.3: thin, over the slate), 3 the well
const flow = { uFlow: { value: -1 }, uLevel: { value: .06 }, uPour: { value: 0 } };
class Water {
  constructor() { this.p = []; this.q = []; this.i = []; }
  // a strip along points: w half width, way at its start, kind. up: which way is across it
  strip(pts, w, way, kind, speed = 1, across = null) {
    const n = pts.length, o = this.p.length / 3; let s = 0;
    pts.forEach((p, k) => { const a = pts[max(0, k - 1)], b = pts[min(n - 1, k + 1)], dx = b[0] - a[0], dz = b[2] - a[2], L = hypot(dx, dz) || 1, c = across || [-dz / L, 0, dx / L]; if (k) s += hypot(p[0] - pts[k - 1][0], p[1] - pts[k - 1][1], p[2] - pts[k - 1][2]);
      for (const e of [-1, 1]) { this.p.push(p[0] + c[0] * e * w, p[1] + c[1] * e * w, p[2] + c[2] * e * w); this.q.push(s * speed, e, way + s, kind); } });
    for (let k = 0; k < n - 1; k++) { const a = o + k * 2; this.i.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); } return way + s;
  }
  // a level sheet, finely cut only where it needs to be: x0..x1, z0..z1. The second number is how near its rim is
  sheet(x0, x1, z0, z1, y, way, kind) { const o = this.p.length / 3, N = 4; for (let j = 0; j <= N; j++) for (let i = 0; i <= N; i++) { this.p.push(lerp(x0, x1, i / N), y, lerp(z0, z1, j / N)); this.q.push(0, i % N && j % N ? 0 : 1, way, kind); } for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) { const a = o + j * (N + 1) + i; this.i.push(a, a + N + 1, a + 1, a + 1, a + N + 1, a + N + 2); } }
  mesh(parent) {
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(this.p, 3)); g.setAttribute('aWater', new THREE.Float32BufferAttribute(this.q, 4)); g.setIndex(this.i); g.computeBoundingSphere();
    const o = new THREE.Mesh(g, leafMaterial({ name: 'orchard water', transparent: true, depthWrite: false, vertexShader: WATER_V, fragmentShader: WATER_F }, flow)); o.renderOrder = 6; o.raycast = () => {}; o.onBeforeRender = bindShadow; parent.add(o); return o;
  }
}
const WATER_V = /* glsl */`#include <common>
uniform float uLevel; attribute vec4 aWater; varying vec4 vWater; varying vec3 vAt;
void main() { vec4 p = modelMatrix * vec4( position, 1. ); if ( abs( aWater.w - 1. ) < .1 ) p.y += uLevel; vWater = aWater; vAt = p.xyz; gl_Position = projectionMatrix * viewMatrix * p; }`;
const WATER_F = /* glsl */`#include <common>
${LEAF}
uniform float uFlow, uPour; varying vec4 vWater; varying vec3 vAt;
void main() {
  float kind = vWater.w, on = uFlow - vWater.z; vec3 v = normalize( uEye - vAt ), n = vec3( 0., 1., 0. ), air = envAir( vec3( 0. ), vAt ), clear = envAir( vec3( 1. ), vAt ) - air, col; float al, sun = sunAt( vAt + vec3( 0., .05, 0. ) );
  if ( kind > 1.5 && kind < 2.5 ) {      // falling: threads that tear
    if ( on < 0. ) discard; float s = texture2D( uNoise, vec2( vWater.y * .11 + vAt.x * .7, vWater.x * .22 - E_TIME * 1.15 ) ).r, t = texture2D( uNoise, vec2( vWater.y * .31 + .3, vWater.x * .5 - E_TIME * 1.9 ) ).b;
    al = smoothstep( .36, .62, s * .7 + t * .3 + .12 * ( 1. - abs( vWater.y ) ) ) * smoothstep( 1., .72, abs( vWater.y ) ) * mix( .75, uPour, step( vWater.z, .4 ) ) * smoothstep( 0., .25, on ) * mix( 1., .24, step( 2.2, kind ) );      // over the slate only a film: it has to be read
    float thread = smoothstep( .40, .66, texture2D( uNoise, vec2( vWater.y * .62 + vAt.x * .4, vWater.x * .09 - E_TIME * .9 ) ).g * .65 + s * .35 ); if ( kind < 2.2 ) al *= mix( .26, .80, thread ); if ( al < .01 ) discard;      // clear between the threads
    col = ( uSkyC * .95 + uSunC * sun * .55 ) * vec3( .86, .94, .96 ) * ( kind < 2.2 ? mix( .55, 1., thread ) : 1. );
  } else {
    if ( kind < .5 && on < 0. ) discard; float still_ = step( .5, kind ); vec2 q = vAt.xz, e = still_ > .5 ? q * .27 : vec2( vWater.x * .55 - E_TIME * .34, vWater.y * .10 + vWater.z * .13 );
    vec4 a = texture2D( uNoise, e + E_TIME * vec2( .010, .006 ) * still_ ), b = texture2D( uNoise, e.yx * 1.31 - E_TIME * vec2( .007, -.011 ) * still_ - vec2( 0., E_TIME * .21 ) * ( 1. - still_ ) ); vec2 g = ( vec2( a.r, b.r ) - .5 ) * mix( .5, .045 + .22 * E_WIND, still_ );
    if ( kind < .5 ) g += ( vec2( a.b, b.b ) - .5 ) * .55;
    if ( E_RAIN > .01 ) for ( int i = 0; i < 2; i ++ ) { vec2 p = q * 3.7 + float( i ) * vec2( .37, .71 ), c = floor( p ), f = p - c - .5; float h = fract( sin( dot( mod( c, 57. ), vec2( 12.99, 78.23 ) ) + float( i ) ) * 4375.5 ), k = fract( E_TIME * 1.4 + h ), d = length( f - ( h - .5 ) * .4 ); g += f / max( d, .01 ) * smoothstep( .09, 0., abs( d - k * .42 ) ) * ( 1. - k ) * E_RAIN * .4; }
    n = normalize( vec3( g.x, 1., g.y ) ); vec3 r = reflect( -v, n ); r.y = abs( r.y ) + .01; float fr = .03 + .97 * pow( 1. - clamp( dot( n, v ), 0., 1. ), 5. ), amb = dot( uSkyC, vec3( .33 ) );
    // a mirror between trees: low down it shows leaves, higher up the sky
    vec3 green = ( uSkyC * .30 + uSunC * .16 ) * vec3( .30, .40, .16 ), sky = mix( envSky( r ), green, smoothstep( .62, .20, r.y + ( a.r - .5 ) * .35 + ( b.g - .5 ) * .25 ) * step( kind, 1.5 ) * .92 );
    vec3 light = uSkyC * .8 + uSunC * sun * .7; float glint = pow( max( dot( r, uSunD ), 0. ), 300. ) * 5. * sun;
    if ( kind < .5 ) { float foam = smoothstep( .35, 0., on ) * smoothstep( .3, .6, a.b ) + smoothstep( .62, .78, b.b ) * .07; float bank = smoothstep( .45, 1., abs( vWater.y ) ); vec3 body = light * mix( vec3( .030, .027, .016 ), vec3( .075, .062, .036 ), a.g ); al = clamp( fr * 1.5 + .62 + foam * .4, 0., 1. ) * smoothstep( 1.04, .70, abs( vWater.y ) + ( a.b + b.g - 1. ) * .45 ); col = ( mix( body, sky, clamp( fr * 1.4 + .04 + .22 * smoothstep( .50, .72, a.b * .6 + b.r * .4 ), 0., 1. ) ) + uSunC * glint ) * ( 1. - .55 * bank ) + light * foam * .5; }
    else if ( kind < 1.5 ) { vec3 body = light * mix( vec3( .050, .078, .030 ), vec3( .085, .115, .040 ), a.g ); float weed = smoothstep( .57, .66, texture2D( uNoise, q * .9 ).r * .6 + texture2D( uNoise, q * 3.1 ).b * .4 + .12 * vWater.y * vWater.y - .02 ) * smoothstep( .25, .9, vWater.y + texture2D( uNoise, q * .31 ).r * .55 ), fine = texture2D( uNoise, q * 9. ).a;
      al = .97; col = mix( body * ( 1. - fr ) + sky * clamp( fr * 1.5 + .06, 0., 1. ) + uSunC * glint, light * mix( vec3( .10, .15, .035 ), vec3( .20, .27, .07 ), fine ), weed * .9 ); }
    else { al = 1.; col = uSkyC * vec3( .012, .016, .018 ) + envSky( r ) * fr * .8 * smoothstep( .55, .98, r.y ); }
  }
  gl_FragColor = vec4( moonEye( col * clear + air ), al );
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;
// Earth that has drunk: a veil that darkens what lies under it, once the water has come there. dark: how much, way: when
class Damp {
  constructor() { this.p = []; this.d = []; this.i = []; }
  sheet(nu, nv, f) { const o = this.p.length / 3, W = nu + 1; for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) { const [x, y, z, d, way] = f(i / nu, j / nv); this.p.push(x, y, z); this.d.push(d, way); } for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { const a = o + j * W + i; this.i.push(a, a + 1, a + W, a + 1, a + W + 1, a + W); } }
  mesh(parent) {
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(this.p, 3)); g.setAttribute('aDamp', new THREE.Float32BufferAttribute(this.d, 2)); g.setIndex(this.i); g.computeBoundingSphere();
    const m = new THREE.ShaderMaterial({ name: 'orchard damp', side: THREE.DoubleSide, transparent: true, depthWrite: false, blending: THREE.MultiplyBlending, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, uniforms: envUniforms(flow), vertexShader: `
      attribute vec2 aDamp; varying vec2 vDamp; varying vec3 vP; void main() { vec4 p = modelMatrix * vec4( position, 1. ); vec3 e = cameraPosition - p.xyz; float d = length( e ); vP = p.xyz; vDamp = vec2( aDamp.x * ( 1. - smoothstep( 38., 52., d ) ), aDamp.y ); gl_Position = projectionMatrix * viewMatrix * vec4( p.xyz + e / d * .02, 1. ); }`, fragmentShader: `
      #include <common>
      uniform float uFlow; varying vec2 vDamp; varying vec3 vP;
      void main() { float n = texture2D( uNoise, vP.xz * .43 ).r, f = texture2D( uNoise, vP.xz * 2.3 ).b, k = vDamp.x * smoothstep( 0., 2.4, uFlow - vDamp.y - ( n - .5 ) * 2. ), e = smoothstep( .30, .62, k + ( n - .5 ) * .55 + ( f - .5 ) * .22 ) * ( 1. - .7 * E_WET ); if ( e < .004 ) discard; gl_FragColor = vec4( mix( vec3( 1. ), vec3( .47, .42, .40 ), e ), 1. ); }` });
    const o = new THREE.Mesh(g, m); o.renderOrder = .15; o.raycast = () => {}; parent.add(o); return o;
  }
}

/* ================= masonry and small parts ================= */
// a dry wall along points, both faces and a rounded top, as in houses.js, but with larger stones
function dry(b, land, pts, h = .75, t = .46) {
  for (let i = 0; i < pts.length - 1; i++) { const a = pts[i], c = pts[i + 1], dx = c[0] - a[0], dz = c[1] - a[1], L = hypot(dx, dz), ux = dx / L, uz = dz / L, F = 2 * h + t + .5;
    const put = (x, y, d) => { const q = y - .25, T = t / 2 * (1 - .16 * clamp((q < h ? q : F - .5 - q) / h)), s = q < h ? 1 : q > h + t ? -1 : 0, top = h + .07 * noise2(x * 1.1 + a[0], a[1]), o = s ? s * (T + d) : lerp(T, -T, (q - h) / t), v = s > 0 ? min(q, top) : s < 0 ? min(h + t - q + h, top) : top + d; const X = a[0] + ux * x - uz * o, Z = a[1] + uz * x + ux * o; return [X, land(X, Z) + v, Z]; };
    b.part = SHADE; b.use(LIME, { tint: '#c9b18b', vary: 0 }).sheet(1, 3, (u, v) => put(u * L, [.1, h + .25, h + t + .25, F - .1][round(v * 3)], 0), { tu: L * .7, tv: 2 }); b.part = CORE;
    b.use(LIME, { tint: '#6f5f4b', vary: 0 }).sheet(max(1, ceil(L / 2)), 5, (u, v) => put(u * L, [0, h * .5 + .25, h + .25, h + t + .25, h * 1.5 + t + .25, F][round(v * 5)], -.035), { tu: L * .7, tv: 2 });
    masonry(b, put, 0, L, .0, F, { hh: [.21, .34], ww: [.34, .78], d: .055, gap: .01, j: .032, tints: DRY, edge: .78, soft: .05 });
  }
}
// a surface that looks up. f(x, z) may give the height
const level = (b, x0, x1, z0, z1, y, nu = 1, nv = 1, o = {}) => b.sheet(nu, nv, (u, v) => { const x = lerp(x0, x1, u), z = lerp(z1, z0, v); return [x, typeof y === 'function' ? y(x, z, u, v) : y, z, o.l ?? 1]; }, { tu: (x1 - x0) * (o.k || .7), tv: (z1 - z0) * (o.k || .7) });
const flag = (b, x0, x1, z0, z1, y, h = .1) => b.use(PAVE, { tint: pick(SLAB), vary: .1 }).board([x0 + .012, y - h / 2, (z0 + z1) / 2], [x1 - .012, y - h / 2 + jit(.008), (z0 + z1) / 2], z1 - z0 - .024, h, { up: [0, 1, 0], e: .025, j: .012, open: true });

/* ================= the parts of the orchard ================= */
function platform(b, land) {
  const [X, Z] = wheel, ring = (r, y) => (s, h, d) => { const a = -s / r; return [cos(a) * (r + d), h + y, sin(a) * (r + d)]; }, L = TAU * ROUND, near = (s, a, w) => { let d = (-s / ROUND - a) % TAU; if (d > PI) d -= TAU; if (d < -PI) d += TAU; return abs(d * ROUND) < w; };
  b.at(X, 0, Z); b.part = SHADE; b.use(LIME, { tint: '#c4ad86' }).lathe([[ROUND, -.2], [ROUND, TOP], [0, TOP]], 16); b.part = CORE;
  b.use(LIME, { tint: '#6b5b48', vary: 0 }).lathe([[ROUND - .03, -.3, .7], [ROUND - .03, TOP - .06, .9]], 40, {});
  masonry(b, ring(ROUND, 0), 0, L, -.12, TOP - .11, { hh: [.2, .3], ww: [.32, .74], d: .05, gap: .011, j: .026, tints: DRY, edge: .74, soft: .045, holes: (y0) => [] });
  // slabs along the rim: worn, uneven, no two alike
  for (let i = 0, n = 25; i < n; i++) { const a = i / n * TAU + .05, e = a + TAU / n * .975, r = ROUND - .34 + jit(.03), w = .74 + jit(.05), h = .12; b.use(PAVE, { tint: pick(SLAB), vary: .12 }).board([cos(a) * r, TOP - .055 + jit(.008), sin(a) * r], [cos(e) * r, TOP - .055 + jit(.008), sin(e) * r], w, h, { up: [0, 1, 0], e: .028, j: .014, n: 1 }); }
  // the way of the donkey: earth trodden hollow in twenty years and more
  b.use(TROD).sheet(44, 6, (u, v) => { const a = u * TAU, r = lerp(3.72, 1.72, v), q = exp(-(((r - WALK) / .38) ** 2)), n = noise2(cos(a) * r * 1.7, sin(a) * r * 1.7), m = noise2(cos(a) * r * 5 + 7, sin(a) * r * 5); return [cos(a) * r, TOP - .012 - .035 * q + .018 * n + .008 * m - (v === 0 || v === 1 ? .05 : 0), sin(a) * r, 1 - .16 * q + .10 * n, tone(q > .5 ? '#a98a64' : '#b99c74')]; }, { tu: 13, tv: 1.6, flip: true });
  b.part = FINE; for (let i = 0; i < 90; i++) { const a = R() * TAU, r = 2.1 + R() * 1.6, s = R() * PI, l = .05 + .09 * R(); b.use(STRAW, { tint: pick(['#c9a55f', '#b8924e', '#d8bd7c']), su: 1.6 }).stick([cos(a) * r - cos(s) * l, TOP + .012, sin(a) * r - sin(s) * l], [cos(a) * r + cos(s) * l, TOP + .016, sin(a) * r + sin(s) * l], .0045, 3); } b.part = CORE; b.back();
  // paving around the well, its kerb and the shaft
  b.at(X, 0, Z, -TO_TANK); const [s0, s1, sz] = SLOT;
  for (let x = -1.75; x < 1.7; x += .5) for (let z = -1.75; z < 1.7; z += .5) { const x1 = min(1.78, x + .5), z1 = z + .5, cx = (x + x1) / 2, cz = z + .25; if (hypot(cx, cz) > 1.98) continue; let p = x, q = x1; if (z1 > -sz - .1 && z < sz + .1) { if (cx > s0 - .1 && cx < s1 + .1) continue; if (p < s0 && q > s0 - .1) q = s0 - .1; if (q > s1 && p < s1 + .1) p = s1 + .1; } if (q - p > .12) flag(b, p, q, z, z1, TOP + .012 + jit(.007), .1); }
  b.use(TROD, { tint: '#8d7355' }); level(b, -1.9, s0 - .05, -1.9, 1.9, TOP - .045); level(b, s1 + .05, 1.9, -1.9, 1.9, TOP - .045); level(b, s0 - .05, s1 + .05, -1.9, -sz, TOP - .045); level(b, s0 - .05, s1 + .05, sz, 1.9, TOP - .045);
  for (const [p, q, w] of [[[s0 - .04, -sz - .1], [s0 - .04, sz + .1], .17], [[s1 + .04, sz + .1], [s1 + .04, -sz - .1], .17], [[s0, -sz - .04], [s1, -sz - .04], .17], [[s1, sz + .04], [s0, sz + .04], .17]]) { const n = 3; for (let i = 0; i < n; i++) { const u = i / n, v = (i + .97) / n; b.use(MARES, { tint: pick(['#bfa883', '#b39b76', '#cbb590']) }).board([lerp(p[0], q[0], u), TOP + .02, lerp(p[1], q[1], u)], [lerp(p[0], q[0], v), TOP + .02, lerp(p[1], q[1], v)], w, .17, { up: [0, 1, 0], e: .03, j: .008 }); } }
  const wall = (x0, z0, x1, z1) => { const l = hypot(x1 - x0, z1 - z0); b.use(LIME, { tint: '#8f8065', vary: 0 }).sheet(max(1, round(l * 2)), 4, (u, v) => [lerp(x0, x1, u), TOP - v * 1.05, lerp(z0, z1, u), .75 * (1 - v) ** 1.6 + .05], { tu: l, tv: 1, flip: true }); }; wall(s0, sz, s0, -sz); wall(s1, -sz, s1, sz); wall(s0, -sz, s1, -sz); wall(s1, sz, s0, sz);
  // two pillars and the beam that holds the axle. The long beam turns above them
  for (const s of [-1, 1]) { for (let i = 0; i < 5; i++) b.use(MARES, { tint: pick(['#cdb58d', '#c0a67d', '#d3bd97']) }).box(jit(.012), TOP + i * .29, s * 1.27 + jit(.012), .44 - i * .008, .286, .44 - i * .008, { e: .022, j: .008 }); b.use(LIME, { tint: '#d8c8a8' }).box(0, TOP + 1.45, s * 1.27, .52, .07, .52, { e: .02 }); }
  b.use(wood('#7f6549')).board([.01, TOP + 1.62, -1.72], [-.01, TOP + 1.63, 1.72], .22, .21, { e: .026, n: 4, j: .012 }); for (const s of [-1, 1]) lashing(b, 0, TOP + 1.5, s * 1.27, .19, 3, .02);
  b.part = SHADE; b.use(DARK).box(0, TOP + 1.5, 0, .2, .2, 3.4); for (const s of [-1, 1]) b.use(LIME).box(0, TOP, s * 1.27, .42, 1.5, .42); b.part = CORE;
  // where the drum turns: two blocks of olive wood, black with old grease. The trough that catches the water, and the stone box it runs into
  for (const x of [s0 - .10, s1 + .10]) b.use(wood('#4c3a2a')).box(x, TOP + .02, 0, .16, .13, .42, { e: .02 });
  b.use(wood('#6d5842')); const T = (x, z, y) => [x, TOP + y, z]; b.board(T(.93, .30, .20), T(1.72, .30, .09), .24, .025, { e: .004 }); for (const z of [.18, .42]) b.board(T(.93, z, .24), T(1.72, z, .13), .024, .12, { e: .004 }); b.board(T(.935, .30, .25), T(.96, .30, .25), .24, .1, { e: .004, up: [0, 1, 0] });
  b.use(MARES, { tint: '#c4ac84' }); for (const [x, z, w, d] of [[1.86, .06, .5, .1], [1.86, .54, .5, .1], [2.06, .3, .1, .4]]) b.box(x, TOP - .02, z, w, .13, d, { e: .02 }); b.use(LIME, { tint: '#3a3026', vary: 0 }); level(b, 1.62, 2.05, .1, .5, TOP + .004, 1, 1, { l: .5 }); b.back();
  // the ramp: five broad treads of stone
  b.at(X, 0, Z, -RAMP); const W = .98; for (let i = 0; i < 5; i++) { const y = TOP - (i + 1) * TOP / 6, x0 = ROUND - .1 + i * .72, x1 = x0 + .72; let z = -W; while (z < W - .1) { const w = min(W - z, .42 + R() * .34), e = W - z - w < .25 ? W : z + w; flag(b, x0 - .05, x1, z, e, y + jit(.006), .16); z = e; } b.use(LIME, { tint: '#7d6c56', vary: 0 }); level(b, x0 - .05, x1 - .01, -W + .02, W - .02, y - .05);
    for (const s of [-1, 1]) masonry(b, (x, h, d) => [s > 0 ? x0 + x : x1 - x, h, s * (W - .03 + d)], 0, .72, -.1, y - .07, { hh: [.15, .26], ww: [.26, .5], d: .045, gap: .01, j: .02, tints: DRY, edge: .74, soft: .04 }); b.part = SHADE; b.use(LIME, { tint: '#c4ad86' }).box((x0 + x1) / 2, -.1, 0, .72, y + .1, W * 2); b.part = CORE; } b.back();
}

// where the channel leaves the platform: a slate set into the wall, a basin before it, and the way to the tank
export const SLATE = { w: .74, h: .43, y: .40 };
function channel(b, wet, pour, damp) {
  const [X, Z] = wheel, F = ROUND + .045; b.at(X, 0, Z, -TO_TANK); const block = (x, y, z, w, h, d, t = pick(SLAB)) => b.use(MARES, { tint: t }).box(x, y, z, w, h, d, { e: .02, j: .006 });
  for (const s of [-1, 1]) block(F + .02, -.1, s * (SLATE.w / 2 + .12), .16, 1.0, .2, '#cbb48c'); block(F + .0, -.1, 0, .14, .48, SLATE.w + .1, '#a8936f'); block(F + .02, .86, 0, .2, .07, SLATE.w + .5, '#d3bf99');
  block(F + .84, -.1, 0, .14, .56, 1.12); for (const s of [-1, 1]) block(F + .42, -.1, s * .49, .98, .56, .14); b.use(LIME, { tint: '#4c4335', vary: 0 }); level(b, F, F + .8, -.45, .45, .2);
  const c = cos(-TO_TANK), s = sin(-TO_TANK), P = (x, y, z) => [X + x * c + z * s, y, Z - x * s + z * c];
  // pots .. trough .. box
  const across = [P(0, 0, 1)[0] - X, 0, P(0, 0, 1)[2] - Z], along = [P(1, 0, 0)[0] - X, 0, P(1, 0, 0)[2] - Z];
  wet.strip([P(1.06, TOP + .60, .40), P(1.06, TOP + .44, .37), P(1.06, TOP + .26, .33)], .07, 0, 2, 1, along); wet.strip([P(.96, TOP + .235, .30), P(1.4, TOP + .17, .30), P(1.74, TOP + .125, .30)], .10, .2, 0); wet.strip([P(1.72, TOP + .125, .30), P(1.77, TOP + .09, .30), P(1.80, TOP + .02, .30)], .09, .5, 2, 1, across);
  wet.strip([P(1.66, TOP + .03, .30), P(2.02, TOP + .03, .30)], .18, .6, 0);
  // down the slate, basin, channel, tank
  wet.strip([P(F + .055, .855, 0), P(F + .085, .84, 0), P(F + .092, .6, 0), P(F + .10, .345, 0)], SLATE.w / 2 - .02, 1.2, 2.3, 1, across); wet.strip([P(F + .06, .34, 0), P(F + .42, .34, 0), P(F + .8, .335, 0)], .43, 1.8, 0, .35);
  const x0 = F + .76, x1 = (tank[0] - INNER - .1 - X) / cos(TO_TANK); wet.strip([P(x0, .33, 0), P(x0 + .2, .30, 0), P((x0 + x1) / 2, .29, 0), P(x1 + .1, .28, 0)], .105, 2.2, 0); wet.strip([P(x1 + .1, .28, 0), P(x1 + .2, .24, 0), P(x1 + .24, .02, 0)], .10, 7.4, 2, 1, across);
  const side = (z, sg) => masonry(b, (x, y, d) => [sg > 0 ? x0 + .1 + x : x1 - x, y, sg * (z + d)], 0, x1 - x0 - .1, -.1, .27, { hh: [.16, .24], ww: [.3, .62], d: .04, gap: .01, j: .02, tints: DRY, edge: .74, soft: .04 }); side(.25, 1); side(.25, -1);
  for (const sg of [-1, 1]) for (let x = x0 + .06; x < x1; ) { const e = min(x1, x + .5 + R() * .4); b.use(MARES, { tint: pick(SLAB) }).board([x + .008, .30, sg * .195], [e - .008, .30, sg * .195], .16, .13, { up: [0, 1, 0], e: .02, j: .006 }); x = e; } b.use(LIME, { tint: '#5d5140', vary: 0 }); level(b, x0, x1 + .1, -.13, .13, .235, 4, 1, { l: .8 });
  damp.sheet(10, 1, (u, v) => { const [p, , q] = P(lerp(x0, x1, u), 0, lerp(-.7, .7, v)); return [p, .02, q, .0 + (v ? .5 : .5), 3 + 4 * u]; });
  b.part = SHADE; b.use(LIME).box((x0 + x1) / 2, -.1, 0, x1 - x0, .45, .5); b.use(LIME).box(F + .45, -.1, 0, .95, .55, 1.1); b.part = CORE;
  // a slab to walk over it, with a stone on each side to step on
  const m = (x0 + x1) / 2 + .1; flag(b, m - .76, m + .02, -.48, .48, .44, .08); flag(b, m, m + .76, -.5, .47, .435, .08); for (const sg of [-1, 1]) flag(b, m - .7, m + .7, sg > 0 ? .42 : -.86, sg > 0 ? .86 : -.42, .22, .28); b.back();
  return { m, x0, x1, P };
}

function pond(b, wet, damp) {
  const [X, Z] = tank, A = INNER, T = .36, E = A + T, h = RIM; b.at(X, 0, Z);
  for (let k = 0; k < 4; k++) { b.at(0, 0, 0, k * PI / 2); b.use(LIME, { tint: '#6b5b48', vary: 0 }).sheet(1, 1, (u, v) => [lerp(-E, E, u), lerp(-.2, h - .05, v), E - .035]); masonry(b, (x, y, d) => [x - E, y, E + d - .02], 0, E * 2, -.12, h - .1, { hh: [.19, .27], ww: [.3, .7], d: .045, gap: .01, j: .022, tints: DRY, edge: .74, soft: .04 });
    b.use({ skin: 'lime', tint: '#cfc6ae', rough: .9, su: .4, sv: .4, vary: 0, wear: .4 }).sheet(6, 4, (u, v) => { const y = [h - .05, .36, .27, .1, -.3][round(v * 4)], g = y < .3 ? 1 : 0; return [lerp(-A, A, u), y, A, y < .2 ? .6 : 1, tone(g ? '#5d6a3c' : '#cbbf9f')]; }, { tu: 2, tv: .4 });
    for (let x = -E; x < E - .05; ) { const e = min(E, x + .55 + R() * .4), q = E - e < .3 ? E : e; if (!(k === 3 && x < -.2 && q > .9)) b.use(MARES, { tint: pick(SLAB) }).board([x + .008, h - .045, E - T / 2 + .01], [q - .008, h - .045 + jit(.006), E - T / 2 + .01], T + .07, .1, { up: [0, 1, 0], e: .022, j: .01 }); x = q; } b.back(); }
  b.part = SHADE; for (const s of [-1, 1]) { b.use(LIME).box(s * (A + T / 2), -.1, 0, T, h + .1, E * 2); b.box(0, -.1, s * (A + T / 2), E * 2, h + .1, T); } b.part = CORE; b.back();
  wet.sheet(X - A - .02, X + A + .02, Z - A - .02, Z + A + .02, 0, 0, 1); const [wx, wz] = wheel, c = cos(-TO_TANK), s = sin(-TO_TANK), q = [SLOT[0], SLOT[1], SLOT[2]];
  // the mirror deep down in the well
  { const o = wet.p.length / 3; for (const [x, z] of [[q[0], -q[2]], [q[1], -q[2]], [q[1], q[2]], [q[0], q[2]]]) { wet.p.push(wx + x * c + z * s, .09, wz - x * s + z * c); wet.q.push(0, 0, 0, 3); } wet.i.push(o, o + 2, o + 1, o, o + 3, o + 2); }
  // rushes stand in one corner; two buckets on the rim are how it was done until now
  for (const [x, z, r] of [[X - 1.0, Z - E + .16, 0], [X - .52, Z - E + .2, 1]]) { b.at(x, h, z, r * 2, 0, 0); b.use(WOOD, { tint: '#94734f' }).lathe([[.115, 0], [.15, .29], [.135, .29], [.105, .06], [0, .05, .4]], 10, {}); for (const y of [.05, .22]) b.use(IRON).lathe([[.119 + y * .12, y], [.123 + y * .12, y + .025]], 10, {}); b.use(ROPE).tube(Array.from({ length: 7 }, (_, i) => [cos(i / 6 * PI) * .15, .28 + sin(i / 6 * PI) * .15, 0]), .009, { k: 4 }); b.back(); }
}

// little channels of earth between two ridges. Returns the way at the end
function ditch(b, wet, damp, pts, way, w = .085, tint = '#80563b') {
  const P = pts.map(p => V3(p[0], 0, p[1])), C = new THREE.CatmullRomCurve3(P, false, 'catmullrom', .02), n = ceil(C.getLength() / .8), Q = C.getSpacedPoints(n), L = C.getLength(), prof = [[-.43, -.03], [-.235, .105], [-w, .012], [w, .012], [.235, .105], [.43, -.03]], N = i => { const a = Q[max(0, i - 1)], c = Q[min(n, i + 1)], l = hypot(c.x - a.x, c.z - a.z); return [-(c.z - a.z) / l, (c.x - a.x) / l]; };
  b.use(EARTH, { tint }).sheet(n, 5, (u, v) => { const i = round(u * n), [nx, nz] = N(i), [o, y] = prof[round(v * 5)], k = 1 + .16 * noise2(i * .9 + pts[0][0], o * 4), e = i === 0 || i === n ? .4 : 1; return [Q[i].x + nx * o * k, y * e + (y > .05 ? .02 * noise2(i * 1.7, o * 9) : 0), Q[i].z + nz * o * k, abs(o) <= w ? .72 : 1]; }, { tu: L, tv: .9, flip: true });
  wet.strip(Q.map(p => [p.x, .052, p.z]), w * 1.62, way, 0); damp.sheet(n, 6, (u, v) => { const i = round(u * n), [nx, nz] = N(i), j = round(v * 6) - 3, o = [0, .235, .43, .66][abs(j)] * sign(j); return [Q[i].x + nx * o, [.03, .121, .02, .012][abs(j)], Q[i].z + nz * o, [1.2, 1.1, .7, 0][abs(j)], way + u * L]; });
  return way + L;
}

const soil = (x, z, cx, cz) => { const u = clamp((BED[0] + .12 - abs(x - cx)) / .22), v = clamp((BED[1] + .06 - abs(z - cz)) / .3); return -.05 + .22 * sstep(0, 1, min(u, v)) + .022 * noise2(x * 3, z * 3) * min(u, v) - .035 * max(0, cos((z - cz) * TAU / .72)) * min(u, v); };
function garden(b, t, L, wet, damp, ways) {
  beds.forEach(([X, Z], k) => {
    b.use(EARTH).sheet(18, 10, (u, v) => { const x = X + lerp(-BED[0] - .12, BED[0] + .12, u), z = Z + lerp(BED[1] + .08, -BED[1] - .08, v); return [x, soil(x, z, X, Z), z, .92 + .12 * noise2(x * 2.3, z * 2.3)]; }, { tu: 6, tv: 1.6 }); damp.sheet(18, 10, (u, v) => { const x = X + lerp(-BED[0] - .12, BED[0] + .12, u), z = Z + lerp(BED[1] + .08, -BED[1] - .08, v); return [x, soil(x, z, X, Z) + .012, z, u > 0 && u < 1 && v > 0 && v < 1 ? 1.1 : .5, ways[k] + u * 5.6 + abs(v - .1) * 1.6]; });
    b.part = FINE; for (let i = 0; i < 26; i++) { const x = X + jit(BED[0]), z = Z + jit(BED[1]), r = .018 + .03 * R(); b.use(EARTH, { tint: pick(['#7b4f35', '#93623f', '#6c452f']) }).rock(x, soil(x, z, X, Z) + r * .4, z, r, r * .7, r, { n: 2 }); } b.part = CORE; b.part = SHADE; b.use(EARTH).box(X, -.05, Z, BED[0] * 2, .15, BED[1] * 2); b.part = CORE; });
  // cabbages: leaves like bowls, the outer ones lie open, the inner ones close to a head
  { const [X, Z] = beds[0]; for (let i = 0; i < 8; i++) for (const s of [-1, 1]) { const x = X - 2.4 + i * .685 + jit(.05), z = Z + s * .36 + jit(.04), y = soil(x, z, X, Z), g = .8 + .35 * R(), hue = R(); if (i === 5 && s > 0) continue;
    // the heart is a tight ball, three leaves hold it, six lie round it like bowls with a turned rim. Pale ribs
    const r0 = .098 * g, leafy = ['#7d9a80', '#88a488', '#739177'], rib = tone('#c3d2ae'), heart = tone('#97b184'); t.use(PLAIN, { tint: '#a9bf88', rough: .5, vary: .05, su: 2, sv: 2 }).sheet(10, 4, (u, v) => { const a = -u * TAU, e = lerp(-.3, 1.5, v), k = r0 * (1 + .035 * sin(a * 3 + v * 4)); return [x + cos(a) * cos(e) * k, y + .07 * g + r0 * .5 + sin(e) * k, z + sin(a) * cos(e) * k, .7 + .35 * v]; });
    for (let j = 0; j < 3; j++) { const a = j * 2.094 + hue * 6, k = r0 * 1.09; t.use(PLAIN, { tint: '#97b184', rough: .52, vary: .06, su: 2, sv: 2 }).sheet(6, 3, (u, v) => { const q = u * 2 - 1, e = lerp(-.6, 1.02 - .3 * q * q, v), w = a + q * 1.15 * (1 - .15 * v), o = k * (1 + .10 * v * v * (.4 + q * q)); return [x + cos(w) * cos(e) * o, y + .07 * g + r0 * .5 + sin(e) * o, z + sin(w) * cos(e) * o, .62 + .42 * v, abs(q) < .1 ? rib : heart]; }); }
    for (let j = 0; j < 6; j++) { const a = j * 1.047 + hue * 9 + jit(.14), l = g * (.225 + .03 * (j % 2)), w = l * .56, cx = cos(a), cz = sin(a), lift = .10 + .10 * (j % 2), c = tone(pick(leafy)); t.use(PLAIN, { tint: '#ffffff', rough: .58, vary: .06, su: 2, sv: 2 }).sheet(6, 5, (u, v) => { const q = u * 2 - 1, f = v * (1 - .20 * q * q * v), sd = q * w * sin(PI * (.13 + .74 * v)) ** .55, out = .03 + l * (f * .92 - .10 * sin(f * PI)), up = l * (lift * 1.6 * f + .62 * f * f - .55 * max(0, f - .62) ** 1.4 * 2) + q * q * w * .34 * (.35 + .65 * v) + (v > .7 || abs(q) > .9 ? .012 * sin(u * 21 + v * 13 + j) : 0);
      return [x + cx * out - cz * sd, y + .005 + up, z + cz * out + cx * sd, (.55 + .5 * v) * (.94 + .06 * sin(u * 9 + v * 7)), abs(q) < .1 && v < .9 ? rib : c]; }); } } }
  // onions: tufts of round green pipes
  { const [X, Z] = beds[1]; for (let i = 0; i < 15; i++) for (const s of [-1, 0, 1]) { const x = X - 2.6 + i * .37 + jit(.05), z = Z + s * .36 + jit(.04), y = soil(x, z, X, Z), n = 5; b.part = CORE; if (R() < .06) continue; b.use(PLAIN, { tint: pick(['#c98d5a', '#d8b98c', '#b06a4a']), rough: .5 }).ball(x, y + .018, z, .034, 6, .9);
    for (let j = 0; j < n; j++) { const a = j * 2.4 + i, l = .26 + .16 * R(), o = .05 + .10 * R(), kn = R() < .2; b.use(PLAIN, { tint: pick(['#6d8f4c', '#7f9f57', '#5d8045']), rough: .55, vary: .1 }).tube([[x, y + .03, z], [x + cos(a) * o * .4, y + l * .55, z + sin(a) * o * .4], [x + cos(a) * o * (kn ? 2 : 1), y + l * (kn ? .7 : 1), z + sin(a) * o * (kn ? 2 : 1)]], q => .0095 - .0075 * q, { k: 4 }); } } }
  // beans climb on canes that lean together in pairs
  { const [X, Z] = beds[2], top = 1.72; for (let i = 0; i < 8; i++) { const x = X - 2.45 + i * .7; for (const s of [-1, 1]) { const x1 = x + jit(.03); b.use(REED, { tint: pick(['#c9a766', '#b9955a', '#d6b878']) }).tube([[x1, -.05, Z + s * .46], [x1 + jit(.02), top * .55, Z + s * .2], [x1, top + .14, Z - s * .05]], .012, { k: 5 });
      for (let j = 0; j < 9; j++) { const v = (j + R()) / 9, y = .2 + v * (top - .25), z = Z + s * lerp(.44, .03, y / top), a = R() * TAU; L.card(x1 + cos(a) * .07, y, z + sin(a) * .06, .19, .19, [cos(a) * .4, .5, s], .62 + .3 * v, CELL.orange, [.86, .90, .56], .9 + .2 * v); if (R() < .33) { b.part = FINE; b.use(PLAIN, { tint: '#8fae58', rough: .6 }).tube([[x1 + jit(.08), y, z + s * .06], [x1 + jit(.08), y - .13, z + s * .075]], .008, { k: 4 }); b.part = CORE; } } } }
    b.use(REED, { tint: '#c4a262' }).tube([[X - 2.6, top + .02, Z], [X + 2.6, top + .04, Z]], .014, { k: 5 }); for (let i = 0; i < 8; i++) lashing(b, X - 2.45 + i * .7, top - .03, Z, .026, 2, .012); }
}

const FRUIT = [{ tint: ['#ff8c12', '#f97d08', '#ffa127', '#f2700a'], n: 62, r: .055, leaf: [.62, .64, .52], s: .41 }, { tint: ['#ffdf38', '#f8cf22', '#ffe95c', '#dcd63c'], n: 44, r: .046, leaf: [.82, .82, .58], s: .38 }, { tint: ['#b8402c', '#a5322a', '#c9593a'], n: 26, r: .055, leaf: [.84, .84, .60], s: .36 }];
function trees(b, L, damp, ways) {
  TREES.forEach(([x, z, kind, r], i) => {
    const F = FRUIT[kind], y0 = 0, bark = kind === 3 ? { light: tone('#b9ae9c'), dark: tone('#7f776b') } : { light: tone('#a08c74'), dark: tone('#5f5042') };
    if (kind < 3) {
      const h = kind === 2 ? .35 : .62, cy = kind === 2 ? 1.42 : 1.62, lx = jit(.1), lz = jit(.1); b.use({ ...LIME, skin: 'bark', tint: '#ffffff', keep: 1, vary: 0 });
      if (kind === 2) for (let k = 0; k < 4; k++) { const a = k * 1.6 + i; limb(b, [[x + cos(a) * .07, -.1, z + sin(a) * .07], [x + cos(a) * .16, .6, z + sin(a) * .16], [x + cos(a) * .42, 1.5, z + sin(a) * .42]], .05, .018, { k: 6, n: 6, ...bark }); }
      else { limb(b, [[x, -.12, z], [x + lx * .4, h * .6, z + lz * .4], [x + lx, h + .1, z + lz]], .1 * r, .085 * r, { k: 8, n: 6, flare: .5, ...bark }); for (let k = 0; k < 4; k++) { const a = k * 1.571 + i; limb(b, [[x + lx, h, z + lz], [x + lx + cos(a) * .3, h + .42, z + lz + sin(a) * .3], [x + lx + cos(a) * .6 * r, h + 1.0, z + lz + sin(a) * .6 * r]], .062, .02, { k: 6, n: 5, ...bark }); }
        // the trunks are limed against ants and sun
        b.at(x + lx * .3, 0, z + lz * .3).use({ skin: 'lime', tint: '#efe8d8', rough: .95, su: .5, sv: .5, vary: 0, wear: .35 }).lathe([[.165 * r, -.02, .8], [.128 * r, .1, .95], [.112 * r, .34], [.107 * r, .52 + jit(.05)]], 9, { round: true, wob: .02 }).back(); }
      const at = L.crown(x + lx, cy, z + lz, r, r * (kind === 2 ? .98 : .95), LITE ? 120 : 165, F.s, kind === 2 ? CELL.narrow : CELL.orange, F.leaf, { bottom: kind === 2 ? -.85 : -.78 });
      for (let k = 0; k < F.n; k++) { const v = lerp(.72, -.76, (k + R()) / F.n), a = k * 2.4 + i * 1.7 + jit(.3), p = at(a, v, 1.02 + .09 * R()), q = F.r * (.86 + .26 * R()) / .92, l = .82 + .22 * R(); L.card(p[0], p[1] - .04, p[2], q, q, [p[0] - x, .2, p[2] - z], .72 + .28 * max(v, 0), CELL.fruit + kind, [.71, .71, .71], l); }
      // what has fallen
      if (kind < 2) { b.part = FINE; for (let k = 0; k < (kind ? 3 : 6); k++) { const a = R() * TAU, d = .35 + R() * r * .95; b.use(PLAIN, { tint: pick(F.tint), rough: .6, vary: .1 }).ball(x + cos(a) * d, F.r * .8, z + sin(a) * d, F.r * (.9 + .2 * R()), 10, kind ? 1.1 : .96); } b.part = CORE; }
    } else {
      // the fig: a grey, smooth, twisted trunk that forks low, leaves like hands in broad layers
      limb(b, [[x, -.15, z], [x + .1, .4, z + .05], [x + .02, .9, z - .08]], .2, .15, { k: 10, n: 8, flare: .6, ...bark }); const heads = []; for (let k = 0; k < 6; k++) { const a = k * 1.05 + .3, d = r * (.56 + .12 * R()), hy = 1.55 + .6 * R(); limb(b, [[x + .02, .75, z - .08], [x + cos(a) * d * .45, 1.15 + .2 * R(), z + sin(a) * d * .45], [x + cos(a) * d, hy, z + sin(a) * d]], .1, .03, { k: 7, n: 7, ...bark }); heads.push([x + cos(a) * d, hy + .12, z + sin(a) * d, .9 + .2 * R()]); } heads.push([x - .1, 2.6, z + .1, 1.15]);
      for (const [hx, hy, hz, q] of heads) L.crown(hx, hy, hz, q, q * .82, LITE ? 30 : 44, .5, CELL.fig, [.76, .74, .60], { bottom: -.72 });
      b.part = FINE; for (let k = 0; k < 18; k++) { const [hx, hy, hz, q] = pick(heads), a = R() * TAU; b.use(PLAIN, { tint: pick(['#5f4660', '#6f7b48', '#7d5a62']), rough: .6 }).ball(hx + cos(a) * q * .8, hy - .3 + jit(.12), hz + sin(a) * q * .8, .03, 6, 1.2); } b.part = CORE;
    }
    // a ring of earth keeps the water at the roots
    const q = kind === 3 ? 1.1 : .78, k0 = R() * 9; b.use(EARTH, { tint: '#85583b' }).sheet(20, 5, (u, v) => { const a = -u * TAU, d = q * [.04, .66, .82, 1, 1.18, 1.36][round(v * 5)] * (1 + .07 * sin(a * 3 + k0)), h = [.03, .014, .07, .10, .05, -.03][round(v * 5)] + .012 * noise2(a * 4 + k0, v * 3); return [x + cos(a) * d, h, z + sin(a) * d]; }, { tu: 5, tv: .7, flip: true });
    if (ways[i] !== undefined) damp.sheet(20, 5, (u, v) => { const a = -u * TAU, j = round(v * 5), d = q * [0, .66, .82, 1, 1.18, 1.36][j] * (1 + .07 * sin(a * 3 + k0)); return [x + cos(a) * d, [.045, .03, .085, .115, .065, .012][j] + .012 * noise2(a * 4 + k0, v * 3), z + sin(a) * d, j < 4 ? 1.15 : j < 5 ? .6 : 0, ways[i] + v]; });
    footed(b, x, .02, z, kind === 3 ? .34 : .22); b.part = SHADE; b.use(LOG).stick([x, 0, z], [x, 1.1, z], kind === 3 ? .16 : .09, 5); b.part = CORE; solid({ x: O[0] + x, z: O[1] + z, r: kind === 3 ? .3 : .24, y: H(O[0] + x, O[1] + z) + 2 });
  });
}

// Foot shades write themselves down without the place and turn of the batch: this moves those from number 'from' on to where their things stand
function settle(b, from, X, Z, turn) { const c = cos(turn), s = sin(turn); for (const f of (b.feet || []).slice(from)) { const [x, , z] = f; f[0] = X + x * c + z * s; f[2] = Z - x * s + z * c; } }
function pergola(b, t, L) {
  const [X, Z, turn] = arbor, W = 2.3, D = 1.6, h = 2.3, from = (b.feet || []).length; b.at(X, 0, Z, turn); const posts = []; for (const x of [-W, 0, W]) for (const z of [-D, D]) { posts.push([x, z]); footed(b, x, 0, z, .12); trunk(b, x, -.25, z, h, .085, { stumps: 2 }); }
  for (const z of [-D, D]) b.use(LOG, { tint: '#8a7053' }).tube(crook([-W - .4, h + .03, z], [W + .4, h + .05, z], 6, .025), .075, { k: 7, cap: 1.3 }); for (let i = 0; i < 8; i++) { const x = lerp(-W - .15, W + .15, i / 7); b.use(LOG, { tint: pick(['#93795b', '#86694b']) }).tube(crook([x, h + .14, -D - .5], [x + jit(.08), h + .15, D + .5], 4, .025), .042, { k: 6, cap: 1.3 }); } for (let i = 0; i < 7; i++) { const z = lerp(-D - .3, D + .3, i / 6); b.use(REED, { tint: '#b5925a' }).tube(crook([-W - .4, h + .20, z], [W + .4, h + .20, z + jit(.1)], 3, .02), .014, { k: 4 }); }
  // the vine: two old stems, a roof of leaves with holes where the sun falls through, shoots that hang down, grapes
  const c = cos(turn), s = sin(turn), P = (x, y, z) => [X + x * c + z * s, y, Z - x * s + z * c];
  for (const [x, z] of [[-W, D], [W, -D]]) { const q = z > 0 ? -1 : 1, e = x > 0 ? -1 : 1; limb(b, [[x + .16 * e, -.1, z + .04], [x + .06 * e, .7, z - .1 * q], [x + .14 * e, 1.5, z + .1 * q], [x + .1 * e, h + .1, z + .1 * q], [x + 1.0 * e, h + .24, z + .5 * q], [x + 2.4 * e, h + .22, z + 1.2 * q]], .06, .022, { k: 7, n: 16, ridge: .22, light: tone('#8d745a'), dark: tone('#4e3d2f') }); }
  for (let i = 0; i < (LITE ? 190 : 270); i++) { const x = jit(W + .55), z = jit(D + .6); if (noise2(x * 1.3 + 3, z * 1.3) < -.30) continue; const edge = max(abs(x) - W, abs(z) - D), y = h + .24 + .10 * R() + .10 * noise2(x * 2, z * 2) - max(0, edge) * .35, p = P(x, y, z); L.card(...p, .30, .28, [jit(.4), 1, jit(.4)], .82 + .16 * R(), CELL.vine, [.86, .84, .56], .95 + .15 * R()); }
  for (let i = 0; i < 30; i++) { const e = i % 4, u = jit(1), x = e < 2 ? u * W : (e === 2 ? 1 : -1) * (W + .45), z = e < 2 ? (e ? 1 : -1) * (D + .5) : u * D, n = 2 + floor(R() * 3); for (let k = 0; k < n; k++) { const p = P(x + jit(.05), h + .08 - k * .19, z + jit(.05)); L.card(...p, .2 - .02 * k, .2 - .02 * k, [x, .3, z], .8, CELL.vine, [.92, .90, .58], 1.05); } }
  b.part = FINE; for (let i = 0; i < 13; i++) { const x = jit(W * .9), z = jit(D * .85), ink = i % 3, y0 = h + .06; b.use(LOG).stick([x, y0 + .08, z], [x, y0 - .05, z], .005, 3); for (let k = 0; k < 20; k++) { const v = k / 20, a = k * 2.4, r = .055 * (1 - v) ** .6 + .008; b.use(PLAIN, { tint: ink ? pick(['#4a2f4e', '#5a3a55', '#3d2a48']) : pick(['#a9b566', '#b9bf6c', '#98a858']), rough: .4, vary: .1 }).ball(x + cos(a) * r, y0 - .06 - v * .19, z + sin(a) * r, .017, 5, 1.05); } } b.part = CORE;
  // table and benches. What is left of somebody's bread and cheese
  b.use(WOOD, { tint: '#a08362' }); for (let i = 0; i < 4; i++) b.board([-.95, .745, -.33 + i * .2], [.95, .745 + jit(.004), -.33 + i * .2], .192, .045, { up: [0, 1, 0], n: 3, e: .008, j: .005 }); for (const x of [-.7, .7]) { b.use(LOG); for (const z of [-.3, .26]) b.tube(crook([x + jit(.03), -.05, z * 1.15], [x, .72, z], 3, .012), .042, { k: 6 }); b.use(DARK).board([x, .69, -.36], [x, .69, .32], .08, .06, { e: .01 }); }
  for (const z of [-.86, .82]) { b.use(WOOD, { tint: '#9a7d5b' }).board([-.95, .435, z], [.95, .44, z], .27, .05, { up: [0, 1, 0], n: 3, e: .012, j: .008 }); for (const x of [-.72, .72]) b.use(LIME, { tint: pick(DRY) }).box(x, -.05, z, .24, .46, .24, { e: .03, j: .012 }); }
  b.part = FINE; bowl(b, .3, .77, -.05, .15, '#d8c49a'); for (let i = 0; i < 6; i++) { const a = i * 1.05; b.use(PLAIN, { tint: pick(FRUIT[0].tint), rough: .55 }).ball(.3 + (i < 5 ? cos(a) * .075 : 0), .77 + (i < 5 ? .085 : .14), -.05 + (i < 5 ? sin(a) * .075 : 0), .043, 9); } b.at(-.28, .768, .05).use(CLAY, { tint: '#b9713f' }).lathe([[.055, 0], [.09, .06], [.085, .13], [.04, .19], [.045, .23]], 12, { round: true }).tube([[.05, .2, 0], [.1, .19, 0], [.08, .1, 0]], .009, { k: 5 }).back(); b.use(CLAY, { tint: '#c4834f' }).at(-.08, .768, .2).lathe([[.03, 0], [.038, .07], [.034, .07], [.026, .01], [0, .01, .5]], 9).back();
  // a hat of straw lies on the bench
  b.at(.62, .465, .82, .4).use(STRAW, { tint: '#d9b871', su: 3, sv: 2 }).lathe([[.19, .012], [.21, .02], [.105, .03], [.1, .09], [.075, .13], [0, .14]], 14, { round: true, wob: .02 }).use(CLOTH, { tint: '#8f3f33' }).lathe([[.107, .032], [.104, .055]], 14).back(); b.part = CORE;
  b.part = SHADE; for (const [x, z] of posts) b.use(LOG).stick([x, 0, z], [x, h, z], .08, 4); b.use(WOOD).box(0, .7, 0, 1.9, .06, .8); for (const z of [-.86, .82]) b.box(0, .4, z, 1.9, .06, .28); b.part = CORE; b.back();
  settle(b, from, X, Z, turn);
  const wx = p => [O[0] + p[0], O[1] + p[2]]; for (const [x, z] of posts) { const [a, e] = wx(P(x, 0, z)); solid({ x: a, z: e, r: .13, y: H(a, e) + h }); } { const [a, e] = wx(P(0, 0, 0)); solid({ x: a, z: e, hw: .98, hd: .42, turn, y: H(a, e) + .77, top: true }); } for (const z of [-.86, .82]) { const [a, e] = wx(P(0, 0, z)); solid({ x: a, z: e, hw: .95, hd: .15, turn, y: H(a, e) + .46, top: true }); }
}

// the tool shed: three walls of field stones, a front of posts, a thick roof of straw
function hut(b, t) {
  const [X, Z, turn] = shed, W = 1.35, D = 1.0, h = 1.75, rise = .8, from = (b.feet || []).length; b.at(X, 0, Z, turn); t.at(X, 0, Z, turn); const T = .28;
  const face = (x0, z0, x1, z1, top, y0 = -.12) => { const l = hypot(x1 - x0, z1 - z0), ux = (x1 - x0) / l, uz = (z1 - z0) / l; b.use(LIME, { tint: '#6b5b48', vary: 0 }).sheet(4, 1, (u, v) => [lerp(x0, x1, u) + uz * .035, lerp(y0, top(u * l), v), lerp(z0, z1, u) - ux * .035]); const m = 9; masonry(b, (x, y, d) => [x0 + ux * x - uz * d, min(y, top(clamp(x, 0, l))), z0 + uz * x + ux * d], 0, l, y0, max(top(0), top(l), top(l / 2)), { hh: [.17, .28], ww: [.26, .6], d: .045, gap: .01, j: .024, tints: DRY, edge: .72, soft: .04, holes: y => { const out = []; let a = null; for (let i = 0; i <= m; i++) { const x = i / m * l, low = y > top(x) - .05; if (low && a === null) a = x; if ((!low || i === m) && a !== null) { out.push([a - l / m * .4, i === m && low ? l + .1 : x]); a = null; } } return out; } }); };
  const flat = () => h, gable = l => x => h + rise * (1 - abs(x / l * 2 - 1)) - .06; face(W, -D - T, -W, -D - T, flat); face(-W - T, -D - T, -W - T, D, gable(2 * D + T)); face(W + T, D, W + T, -D - T, gable(2 * D + T)); face(-W - T, D, -W, D, flat); face(W, D, W + T, D, flat);
  b.use(LIME, { tint: '#a38d6c', vary: 0 }); b.sheet(4, 3, (u, v) => [lerp(-W, W, u), lerp(-.05, h, v), -D, lerp(.45, .7, v)]); b.sheet(3, 3, (u, v) => [-W, lerp(-.05, h + .3, v), lerp(D, -D, u), .8 - .35 * u]); b.sheet(3, 3, (u, v) => [W, lerp(-.05, h + .3, v), lerp(-D, D, u), .45 + .35 * u]); b.use(TROD, { tint: '#8f7354' }); level(b, -W, W, -D, D + .1, .02, 2, 2, { l: .75 });
  b.use(LOG); for (const x of [-W + .02, W - .02]) b.tube(crook([x, -.2, D - .02], [x, h, D - .02], 4, .012), .075, { k: 7 }); b.use(LOG, { tint: '#7e6448' }).tube(crook([-W - .35, h + .02, D], [W + .35, h + .03, D], 5, .015), .08, { k: 7, cap: 1.3 }).tube(crook([-W - .4, h + rise - .08, -.1], [W + .4, h + rise - .06, -.1], 5, .012), .07, { k: 7, cap: 1.3 });
  // straw: two thick leaves over a ridge, combed, darker where it is old, ragged along the eaves
  const zr = -.14, roof = (u, v, o) => { const x = lerp(-W - .52, W + .52, u), side = v < .5 ? -1 : 1, q = abs(v * 2 - 1), z = zr + side * q * (D + T + .42), y = h + rise + .16 - q * (rise + .30) * (1 - .12 * q) + .035 * noise2(x * 2.2, z * 2.2) + .02 * noise2(x * 7, z * 5) + o; return [x + .03 * noise2(z * 3, side), y, z]; };
  b.use(STRAW, { tint: '#b99455', su: .9, sv: 1.1 }).sheet(14, 14, (u, v) => { const p = roof(u, v, 0), q = abs(v * 2 - 1), e = min(u, 1 - u); return [p[0], p[1] - (e < .01 ? .1 : 0), p[2], .82 + .22 * noise2(p[0] * 1.7, p[2] * 3) + .08 * q, tone(q < .14 ? '#a5814a' : noise2(p[0] * .9 + 4, p[2] * .8) > .25 ? '#94794e' : '#c09b5b')]; }, { tu: 3.4, tv: 3, turn: false, flip: true }); b.use(STRAW, { tint: '#6d5433', l: .5 }).sheet(4, 6, (u, v) => { const p = roof(u, v, -.16); return p; }, { tu: 3, tv: 3 });
  for (const s of [0, 1]) b.use(STRAW, { tint: '#a78349' }).sheet(12, 1, (u, v) => { const p = roof(s ? 1 : 0, s ? 1 - u : u, v ? -.02 : -.2); return [p[0] + (s ? .02 : -.02), p[1] - (v ? .06 : 0), p[2], .7]; }, { tu: 3, tv: .3 });
  for (const s of [0, 1]) for (let i = 0; i < 26; i++) { const u = (i + .5 + jit(.3)) / 26, p = roof(clamp(u, .03, .97), s, -.02 - .07 * (i % 2)), w = .34; t.use({ skin: 'fringe', tint: pick(['#c39c5a', '#b18a4b', '#a5824a', '#cfaa66']), rough: .95, sway: .04, phase: R(), vary: .1 }).card([p[0] - w / 2, p[1] + .05 + jit(.02), p[2] - (s ? 1 : -1) * .05 * (i % 2)], [w, jit(.03), 0], [jit(.03), -.17 - .13 * R(), (s ? 1 : -1) * .06], [0, .4, s ? 1 : -1]); }
  for (const u of [.12, .37, .63, .88]) b.use(REED, { tint: '#8f7348' }).tube([0, .15, .3, .5, .7, .85, 1].map(v => { const p = roof(u, .06 + v * .88, .02); return p; }), .014, { k: 4 }); b.use(REED, { tint: '#8f7348' }).tube([[-W - .45, h + rise + .19, zr], [W + .45, h + rise + .2, zr]], .03, { k: 5 });
  // tools: hoes with broad blades, a rake, baskets, ropes, a shelf with the jar of oil
  b.part = CORE; const hoe = (x, z, ry, l) => { b.at(x, 0, z, ry, -.16); b.use(WOOD, { tint: '#a88a62' }).tube(crook([0, .02, 0], [0, l, 0], 3, .008), .017, { k: 6, cap: 1.2 }).use(IRON).board([0, l - .02, .0], [0, l - .16, .19], .2, .012, { e: .003, up: [0, 1, .4] }).lathe([[.032, l - .05], [.032, l + .03]], 7).back(); }; hoe(-1.05, -.72, .2, 1.35); hoe(-.82, -.74, -.1, 1.42); b.at(-.5, 0, -.76, 0, -.12).use(WOOD, { tint: '#b29468' }).stick([0, .02, 0], [0, 1.4, 0], .015, 6).board([-.26, 1.4, 0], [.26, 1.4, 0], .04, .04, { e: .006 }); for (let i = 0; i < 9; i++) b.stick([-.24 + i * .06, 1.4, 0], [-.24 + i * .06, 1.31, .015], .006, 4); b.back();
  b.use(WOOD, { tint: '#93765a' }).board([.05, 1.02, -.84], [1.3, 1.03, -.84], .28, .035, { up: [0, 1, 0], n: 2, e: .006 }); for (const x of [.2, 1.15]) b.use(DARK).board([x, .8, -.97], [x, 1.0, -.76], .04, .04, { e: .006 });
  for (const [x, r, c] of [[.95, .07, '#a8623a'], [1.13, .055, '#c4834f'], [.78, .05, '#8c6a4c']]) b.at(x, 1.047, -.85, R() * 6).use(CLAY, { tint: c }).lathe([[r * .6, 0], [r, r * .9], [r * .95, r * 1.7], [r * .5, r * 2.4], [r * .62, r * 2.8], [r * .45, r * 2.7], [0, r * 2.3, .3]], 11, { round: true }).back(); basket(b, .95, .0, -.55, .24, .26, { handle: 1 }); basket(b, .62, .0, -.62, .19, .2); coil(b, -1.15, 1.2, -.9, .14, 3, .02); b.use(CLOTH, { tint: '#cdbf9c' }).at(.42, 0, -.5, .5).lathe([[.2, 0], [.24, .12], [.2, .3], [.1, .4], [.13, .46], [0, .42, .5]], 9, { round: true, wob: .06 }).back();
  b.part = SHADE; b.use(LIME); b.box(0, -.1, -D - T / 2, W * 2 + T * 2, h, T); for (const s of [-1, 1]) b.box(s * (W + T / 2), -.1, -T / 2, T, h + .2, D * 2 + T); b.use(STRAW).sheet(1, 2, (u, v) => roof(u, v, 0), { flip: true }); b.part = CORE; b.back(); t.back();
  settle(b, from, X, Z, turn); const c = cos(turn), s = sin(turn), wall = (x, z, hw, hd) => { const a = O[0] + X + x * c + z * s, e = O[1] + Z - x * s + z * c; solid({ x: a, z: e, hw, hd, turn, y: H(a, e) + h + .2 }); }; wall(0, -D - T / 2, W + T, T / 2 + .03); for (const q of [-1, 1]) wall(q * (W + T / 2), -T / 2, T / 2 + .03, D + T / 2 + .05); wall(.62, -D + .22, .68, .24); wall(-.8, -D + .14, .45, .14);
  return (x, y, z) => [X + x * c + z * s, y, Z - x * s + z * c];
}

// hives as they have always been here: a roll of cork, a slab on top, a stone on the slab
function hives(b, t) {
  const L = [[-13.55, -3.9], [-13.95, -2.95], [-14.0, -1.9], [-13.75, -.95]]; for (const [i, [x, z]] of L.entries()) { footed(b, x, 0, z, .36); const r = .165 + .02 * R(), h = .56 + .1 * R(), a = atan2(-z - 1, -x), y = .22; b.use(LIME, { tint: pick(DRY), su: .6, sv: .6 }).box(x, -.06, z, .56, .28, .56, { e: .03, j: .015 });
    b.at(x, y, z, -a + jit(.2), jit(.03), jit(.03)); b.use({ skin: 'bark', tint: pick(['#a5815c', '#94714e', '#b18d66']), rough: .95, su: 2.2, sv: 1.4, vary: .08 }).lathe([[r * 1.03, 0], [r * 1.0, h * .3], [r * .98, h * .66], [r * 1.02, h]], 13, { round: true, wob: .035, wrap: 3 }); for (const q of [.16, .8]) b.use(REED, { tint: '#8a6d45' }).lathe([[r * 1.05, h * q], [r * 1.07, h * q + .014], [r * 1.05, h * q + .03]], 13); b.use({ skin: 'plain', tint: '#1f1710', rough: 1, vary: 0 }).board([r * .985, .05, 0], [r * 1.045, .05, 0], .07, .035, { up: [0, 1, 0] });
    b.use(LIME, { tint: pick(SLAB), su: .6, sv: .6 }).board([-r * 1.35, h + .03, 0], [r * 1.35, h + .03, 0], r * 2.5, .05, { up: [0, 1, 0], e: .016, j: .012 }); b.use(LIME, { tint: pick(DRY) }).rock(jit(.05), h + .10, jit(.05), .1, .07, .085, { n: 2 }); b.back(); b.part = SHADE; b.use(LIME).box(x, 0, z, .35, .85, .35); b.part = CORE; const X = O[0] + x, Z = O[1] + z; solid({ x: X, z: Z, r: .32, y: H(X, Z) + .9 }); } }

function border(b, L, land) {
  const g = atan2(gate[1], gate[0]), half = 1.45 / 15.1, ring = a => 15.35 + .3 * sin(a * 3 + 1) + .18 * sin(a * 5 + 2), N = 22, pts = []; for (let i = 0; i <= N; i++) { const a = g + half + (TAU - 2 * half) * i / N; pts.push([cos(a) * ring(a), sin(a) * ring(a)]); } dry(b, land, pts, .74, .46);
  for (let i = 0; i < N; i++) { const p = pts[i], q = pts[i + 1], x = O[0] + (p[0] + q[0]) / 2, z = O[1] + (p[1] + q[1]) / 2; solid({ x, z, hw: hypot(q[0] - p[0], q[1] - p[1]) / 2 + .1, hd: .26, turn: atan2(-(q[1] - p[1]), q[0] - p[0]), y: H(x, z) + .74, top: true }); }
  // two posts of stone at the way in, limed on top, a gate of branches that nobody has closed for years
  const G = [pts[0], pts[N]]; for (const p of G) { b.at(p[0], land(...p), p[1], -g + jit(.06)); for (let i = 0; i < 4; i++) b.use(MARES, { tint: pick(['#cdb58d', '#c0a67d', '#d3bd97']) }).box(jit(.012), -.1 + i * .31, jit(.012), .5 - i * .01, .305, .5 - i * .01, { e: .024, j: .01 }); b.use({ skin: 'lime', tint: '#efe8d8', rough: .95, su: .5, sv: .5, vary: 0, wear: .4 }).box(0, 1.14, 0, .56, .09, .56, { e: .025 }); b.lathe([[.2, 1.22], [.14, 1.3], [0, 1.34]], 8, { round: true }); b.part = SHADE; b.box(0, 0, 0, .5, 1.25, .5); b.part = CORE; b.back(); const X = O[0] + p[0], Z = O[1] + p[1]; solid({ x: X, z: Z, r: .36, y: H(X, Z) + 1.21, top: true }); }
  { const p = G[1], a = -g - .55; b.at(p[0] + .06, 0, p[1] + .34, a + 2.75); for (const y of [.28, .66, 1.0]) b.use(LOG, { tint: '#9a8468' }).tube(crook([.05, y, 0], [1.42, y + jit(.03), 0], 3, .012), .026, { k: 6, cap: 1.3 }); for (let i = 0; i < 5; i++) b.use(LOG, { tint: '#8d775c' }).tube(crook([.1 + i * .31, .1, .035], [.1 + i * .31 + jit(.03), 1.14 + jit(.05), .035], 3, .012), .022, { k: 6, cap: 1.3 }); b.tube([[.08, .3, -.03], [1.38, .98, -.03]], .022, { k: 6 }); b.back(); }
  return { pts, G };
}

// a manger of stone and a heap of hay beside the way: here the donkey waits
export const HAY = [-.9, -11.0];
function hay(b, t) { const [x, z] = HAY; for (const [w, d, X, Z] of [[1.3, .14, 0, -.32], [1.3, .14, 0, .32], [.14, .5, -.58, 0], [.14, .5, .58, 0]]) b.use(MARES, { tint: pick(SLAB) }).box(x + X, -.05, z + Z, w, .37, d, { e: .025, j: .008 });
  b.use(STRAW, { tint: '#b99a56', su: 2, sv: 2 }).sheet(10, 5, (u, v) => { const X = lerp(-.52, .52, u), Z = lerp(.26, -.26, v), k = (1 - (X / .56) ** 2) * (1 - (Z / .3) ** 2); return [x + X, .22 + .18 * k + .04 * noise2(X * 9, Z * 9), z + Z, .9 + .2 * noise2(X * 11, Z * 13)]; }, { tu: 2, tv: 1 });
  for (let i = 0; i < 40; i++) { const X = jit(.55), Z = jit(.3), a = R() * TAU, l = .10 + .1 * R(); b.use(STRAW, { tint: pick(['#c9a85f', '#a88b4c', '#9b9a55', '#d9bf7a']) }).stick([x + X, .30 + .1 * R(), z + Z], [x + X + cos(a) * l, .30 + .12 * R(), z + Z + sin(a) * l], .005, 3); } const X = O[0] + x, Z = O[1] + z; solid({ x: X, z: Z, hw: .66, hd: .4, turn: 0, y: H(X, Z) + .4 }); }

/* ================= the wheel ================= */
// Written in its own directions: x to the tank, middle on the axle. Angle a of a pot: 0 on top of the drum, + where it goes down (z > 0)
const HUB = TOP - .05, potAt = s => { const L = POTS * PITCH, arc = PI * DRUM, D = (L - 2 * arc) / 2; s = ((s % L) + L) % L; const c = s - arc / 2; if (c < 0 || s >= L - arc / 2) { const a = (s < arc / 2 ? s : s - L) / DRUM; return [HUB + cos(a) * DRUM, sin(a) * DRUM, a]; } if (c < D) return [HUB - c, DRUM, PI / 2]; if (c < D + arc) { const a = PI / 2 + (c - D) / DRUM; return [HUB - D + cos(a) * DRUM, sin(a) * DRUM, a]; } return [HUB - D + (c - D - arc), -DRUM, 1.5 * PI]; };
const LOST = 1;      // the pot that is missing. While the wheel stands still its place is on top, a little on the way down
function machine(w) {
  const parts = [], bone = (k, f) => { const from = w.n; f(); parts.push([k, from, w.n]); }, gear = TOP + .78, GR = .80;
  bone(0, () => {      // the axle with everything that turns around it
    w.use(wood('#7d6348')).board([0, TOP - .06, 0], [0, TOP + 2.16, 0], .21, .21, { e: .045, n: 3, j: .006 }); for (const y of [.62, 1.42, 1.80]) w.use(IRON).lathe([[.135, TOP + y], [.14, TOP + y + .02], [.135, TOP + y + .04]], 10);
    w.use(wood('#8a6d4e')); for (const [x0, z0, x1, z1] of [[-GR, .1, GR, .1], [-GR, -.1, GR, -.1]]) w.board([x0, gear + .035, z0], [x1, gear + .035, z1], .09, .075, { up: [0, 1, 0], e: .01, n: 2 }); for (const x of [-.1, .1]) w.board([x, gear - .035, -GR], [x, gear - .035, GR], .09, .075, { up: [0, 1, 0], e: .01, n: 2 });
    for (let i = 0; i < 8; i++) { const a = i / 8 * TAU + .2, e = a + TAU / 8, m = (a + e) / 2, q = GR + .01, p = [a, m, e].map(k => [cos(k) * q, sin(k) * q]); w.use(wood(pick(['#8b6e50', '#7f6347', '#947657']))); w.sheet(3, 4, (u, v) => { const k = lerp(a + .008, e - .008, u), c = [[.075, .05], [.075, -.05], [-.075, -.05], [-.075, .05], [.075, .05]][round(v * 4)]; return [cos(k) * (q + c[0]), gear + c[1], sin(k) * (q + c[0]), round(v * 4) === 1 || round(v * 4) === 2 ? .8 : 1]; }, { tu: .6, tv: .4, turn: true, flip: true }); w.use(IRON).stick([p[0][0] * .98, gear + .055, p[0][1] * .98], [p[0][0] * .98, gear + .066, p[0][1] * .98], .014, 5); }
    for (let i = 0; i < 18; i++) { const a = (i + .5) / 18 * TAU; w.use(wood('#a58a66')).tube([[cos(a) * GR, gear + .02, sin(a) * GR], [cos(a) * GR, gear - .19, sin(a) * GR], [cos(a) * GR, gear - .215, sin(a) * GR]], q => q > .9 ? .018 : .027, { k: 6, cap: 1.1 }); }
    // the beam: a crooked pine trunk, fixed high up so that it passes over the pillars, bent down to the height of a donkey's shoulder
    w.use({ ...LOG, tint: '#927659' }).tube([[-.55, TOP + 1.98, 0], [0, TOP + 1.99, 0], [.8, TOP + 1.98, .0], [1.5, TOP + 1.88, .01], [2.1, TOP + 1.55, .0], [2.65, TOP + 1.12, -.02], [WALK + .02, TOP + .90, 0], [WALK + .16, TOP + .87, 0]], q => .092 - .034 * q, { k: 9, knob: .05, cap: 1.25 }); w.stick([.09, TOP + 1.05, 0], [1.02, TOP + 1.90, 0], .04, 6); lashing(w, 0, TOP + 1.9, 0, .15, 3, .022); lashing(w, .98, TOP + 1.8, 0, .1, 3, .018);
    w.use(IRON).tube(Array.from({ length: 9 }, (_, i) => [WALK + cos(i / 8 * TAU) * .0, TOP + .80 + sin(i / 8 * TAU) * .055, cos(i / 8 * TAU) * .055]), .009, { k: 5 }); w.use(wood('#97795a')).tube([[WALK - .36, TOP + .735, 0], [WALK, TOP + .745, 0], [WALK + .36, TOP + .735, 0]], q => .021 + .014 * sin(q * PI), { k: 7, cap: 1.2 }); rope(w, [[WALK, TOP + .85, 0], [WALK, TOP + .74, 0]], .013, { k: 4 }); for (const s of [-1, 1]) w.use(ROPE).tube(Array.from({ length: 6 }, (_, i) => [WALK + s * .27, TOP + .735 + sin(i / 5 * TAU) * .03, cos(i / 5 * TAU) * .03]), .008, { k: 4 });
  });
  bone(1, () => {      // the drum: one side has spokes, the other is open for the trough
    const A = .80, B = 1.30, rim = (x, r0, r1, th) => { for (let i = 0; i < 8; i++) { const a = i / 8 * TAU, e = a + TAU / 8; w.use(wood(pick(['#836749', '#75593f', '#8d7050']))).sheet(3, 4, (u, v) => { const k = lerp(a + .006, e - .006, u), c = [[r1, th], [r1, -th], [r0, -th], [r0, th], [r1, th]][round(v * 4)]; return [x + c[1], HUB + cos(k) * c[0], sin(k) * c[0], 1]; }, { tu: .6, tv: .4, turn: true }); } };
    rim(A, .53, .66, .032); rim(B, .55, .66, .032); w.use(wood('#6d553d')).tube([[SLOT[0] - .16, HUB, 0], [SLOT[1] + .16, HUB, 0]], .062, { k: 9, cap: 1.1 }); w.use(wood('#86694b')); for (const [y0, z0, y1, z1] of [[-.58, .08, .58, .08], [-.58, -.08, .58, -.08]]) w.board([A - .02, HUB + y0, z0], [A - .02, HUB + y1, z1], .07, .06, { e: .008 }); for (const y of [-.08, .08]) w.board([A + .02, HUB + y, -.58], [A + .02, HUB + y, .58], .06, .07, { e: .008, up: [1, 0, 0] });
    for (let i = 0; i < 16; i++) { const a = (i + .5) / 16 * TAU, y = HUB + cos(a) * .665, z = sin(a) * .665; w.use(wood('#a38763')).tube([[A - .13, y, z], [B + .06, y, z]], .024, { k: 6, cap: 1.1 }); }
  });
  for (let i = 0; i < POTS; i++) bone(2 + i, () => {      // a pot with its piece of the two ropes. Built standing, mouth up at the start of the way; the bone brings it to its place
    const x = 1.06, [y, z, a] = potAt(i * PITCH), T = V3(), out = V3(); w.at(x, y, z, 0, a, 0); if (i !== LOST) { w.at(0, .095, 0, 0, PI / 2, 0); w.use(CLAY, { tint: pick(['#b06a40', '#bd7a4c', '#a45f38', '#c08656']), rough: .9, wear: .3 }).lathe([[.035, -.125, .8], [.058, -.10], [.07, -.03], [.058, .005], [.054, .02], [.062, .05], [.078, .11], [.082, .135], [.072, .137], [.060, .06, .6], [.03, -.08, .25], [0, -.09, .2]], 10, { round: true }); w.use(ROPE).lathe([[.060, .0], [.069, .010], [.060, .024]], 9); w.back(); }
    for (const s of [-1, 1]) { w.use(ROPE, { tint: '#b29a6c' }).tube([[s * .17, .004, -PITCH / 2], [s * .17, 0, 0], [s * .17, .004, PITCH / 2]], .014, { k: 5, wrap: 1 }); } w.use(wood('#9b7f5b')).stick([-.21, .012, 0], [.21, .012, 0], .015, 5); if (i === LOST) for (const q of [-1, 1]) w.use(ROPE, { tint: '#a08a60' }).tube([[q * .05, .02, 0], [q * .07, .05, .05], [q * .055 + .02, .03, .12]], .007, { k: 4 }); w.back();
  });
  bone(2 + POTS, () => { const x = 1.06, [y, z, a] = potAt(LOST * PITCH); w.at(x, y, z, 0, a, 0).at(0, .095, 0, 0, PI / 2, 0); w.use(CLAY, { tint: '#c98d5e', rough: .9 }).lathe([[.035, -.125, .8], [.058, -.10], [.07, -.03], [.058, .005], [.054, .02], [.062, .05], [.078, .11], [.082, .135], [.072, .137], [.060, .06, .6], [.03, -.08, .25], [0, -.09, .2]], 10, { round: true }); w.use(ROPE).lathe([[.060, .0], [.069, .010], [.060, .024]], 9); w.back().back(); });
  // lilies float in the tank: they rise with its water
  bone(3 + POTS, () => { w.at(-wheel[0], 0, -wheel[1], 0); w.back(); });
  return parts;
}
// the lily pads: round leaves with a slit, some with a flower. They lie at height 0 and are lifted by their bone
function lilies(w) {
  const [X, Z] = tank; for (let i = 0; i < 26; i++) { const c = i % 3, [cx, cz, s] = [[-.95, .85, .75], [1.05, .95, .6], [.75, -1.15, .5]][c], x = X + clamp(cx + jit(s), -1.8, 1.8), z = Z + clamp(cz + jit(s), -1.8, 1.8), r = .10 + .11 * R(), a0 = R() * TAU, tilt = jit(.05); w.use(PLAIN, { tint: pick(['#5f7f3a', '#6d8c42', '#4f7034', '#80934a']), rough: .38, vary: .1 });
    w.sheet(11, 2, (u, v) => { const a = a0 + .16 + u * (TAU - .32), q = v * r; return [x + cos(a) * q, .008 + (v > .9 ? .010 + .006 * sin(a * 3) : 0) + tilt * cos(a) * q + i * .0004, z + sin(a) * q, .8 + .2 * v]; });
    if (i % 5 === 2) { const y = .035; for (let k = 0; k < 14; k++) { const e = k < 8 ? 0 : 1, a = k * TAU / 8 + e * .4, l = .075 - e * .02, up = .5 + e * .5, cx = cos(a), sz = sin(a), wd = .022; w.use(PLAIN, { tint: e ? '#fff4ee' : '#f6d9de', rough: .55, vary: .03 }).sheet(2, 2, (u, v) => { const q = (u - .5) * 2 * wd * sin(PI * min(1, .12 + v * .86)), o = .012 + v * l * cos(up); return [x + .05 + cx * o - sz * q, y + sin(up) * v * l + abs(u - .5) * .012, z + .03 + sz * o + cx * q, .8 + .25 * v]; }, { back: .001 }); } w.use(PLAIN, { tint: '#f0b63a' }).ball(x + .05, y + .02, z + .03, .014, 6); } }
}

/* ================= put together ================= */
export function makeOrchard(world, canvasTex) {
  sow(1712); const flat = lie(O), root = new THREE.Group(); root.name = 'orchard'; root.position.set(O[0], H(O[0], O[1]), O[1]); world.add(root); root.updateMatrixWorld(true);
  const g = tile(root, [O[0], O[1]], 16, 170), close = tile(root, [O[0], O[1]], 16, 44), b = new Batch(90000), t = new Batch(9000), w = new Batch(9000), L = new Leaves(), wet = new Water(), damp = new Damp(), at = (x, z) => [O[0] + x, O[1] + z], land = (x, z) => flat(x, z);
  platform(b, land); const canal = channel(b, wet, null, damp); pond(b, wet, damp);
  // out of the tank: south to the beds, east to the oranges, north to the lemons
  const [TX, TZ] = tank, E = INNER + .36, out = 14.5; for (const [x, z, dx, dz] of [[TX + .4, TZ - E, 0, -1], [TX + E, TZ - .6, 1, 0], [TX + .2, TZ + E, 0, 1]]) { wet.strip([[x - dx * .3, .20, z - dz * .3], [x + dx * .02, .18, z + dz * .02], [x + dx * .10, .12, z + dz * .10], [x + dx * .12, .06, z + dz * .12]], .08, out - .4, 2, 1, [dz, 0, dx]); b.use(MARES, { tint: '#c4ac84' }).at(x + dx * .0, 0, z + dz * .0, atan2(dx, dz)); b.box(0, .09, .03, .2, .07, .14, { e: .012 }); for (const s of [-1, 1]) b.box(s * .15, -.05, .05, .1, .36, .16, { e: .015 }); b.box(0, .30, .05, .42, .08, .18, { e: .015 }); b.back(); }
  const main = ditch(b, wet, damp, [[TX + .4, TZ - E - .06], [TX + .4, 1.4], [TX + .45, -1], [TX + .4, -4], [TX + .42, -8.3]], out), zs = beds.map(q => q[1] + BED[1] + .34), ways = zs.map(z => out + (TZ - E - z)); zs.forEach((z, k) => ditch(b, wet, damp, [[TX + .55, z], [8, z + .02], [BED[0] + 9, z]], ways[k]));
  const east = ditch(b, wet, damp, [[TX + E + .06, TZ - .6], [9.4, 3.9], [11.2, 3.75], [11.25, 3.3]], out); ditch(b, wet, damp, [[11.2, 3.7], [11.3, 2.4], [11.2, 1.0]], east); ditch(b, wet, damp, [[11.2, 3.7], [11.15, 6.4], [10.9, 8.9]], east);
  const north = ditch(b, wet, damp, [[TX + .2, TZ + E + .06], [5.1, 8.6], [4.9, 9.6]], out); ditch(b, wet, damp, [[5.0, 9.6], [2, 10.2], [-1.6, 10.3], [-3.2, 9.9]], north); ditch(b, wet, damp, [[4.8, 9.6], [6.0, 9.4], [7.6, 9.5]], north);
  garden(b, t, L, wet, damp, ways); trees(b, L, damp, [east + 1.6, east + 3.6, east + 2, east + 1.6, east + 6, undefined, undefined, north + 5.4, north + 2, north + 2, north + 8.6]); pergola(b, t, L); const inShed = hut(b, t); hives(b, t); const wall = border(b, L, land); hay(b, t);
  plants(b, t, L, wall); const parts = (w.at(wheel[0], 0, wheel[1], -TO_TANK), machine(w)); w.back(); const from = w.n; lilies(w); parts[parts.length - 1] = [3 + POTS, from, w.n];
  shade([b, w], { cell: .2, ground: land, low: .2, soft: [t], lift: .3 }); const body = piece(b, M.solid, g, { near: 40, far: 95 }); piece(t, M.thin, close, { shadow: false }); footing(b, close); L.mesh(g); const water = wet.mesh(g), wetness = damp.mesh(close);

  /* the wheel gets its bones */
  const geo = geometry(w), idx = new Uint8Array(w.n * 4), wgt = new Uint8Array(w.n * 4); for (const [k, a, e] of parts) for (let i = a; i < e; i++) { idx[i * 4] = k; wgt[i * 4] = 255; } geo.setAttribute('skinIndex', new THREE.BufferAttribute(idx, 4)); geo.setAttribute('skinWeight', new THREE.BufferAttribute(wgt, 4, true));
  const skin = new THREE.SkinnedMesh(geo, M.solid), rig = new THREE.Group(), bones = Array.from({ length: 4 + POTS }, () => new THREE.Bone()); skin.castShadow = skin.receiveShadow = true; skin.raycast = () => {}; skin.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 1, 0), 14); rig.position.set(wheel[0], 0, wheel[1]); rig.rotation.y = -TO_TANK; g.add(skin); g.add(rig); rig.add(...bones); bones[1].position.set(0, HUB, 0);
  const pose = (axle, way, level) => { bones[0].rotation.y = -axle; bones[1].rotation.x = way / DRUM; for (let i = 0; i < POTS; i++) { const [y, z, a] = potAt(i * PITCH + way), q = bones[2 + i]; q.position.set(1.06, y, z); q.rotation.x = a; } const [y, z, a] = potAt(LOST * PITCH + way), q = bones[2 + POTS]; q.position.set(1.06, y, z); q.rotation.x = a; bones[3 + POTS].position.y = level; };
  // the lilies' bone hangs in the world of the tank, not of the wheel, but it only ever moves up and down
  pose(0, 0, 0); g.updateMatrixWorld(true); const inv = new THREE.Matrix4().copy(skin.matrixWorld).invert(); skin.bind(new THREE.Skeleton(bones, bones.map(q => new THREE.Matrix4().multiplyMatrices(inv, q.matrixWorld).invert())), new THREE.Matrix4());

  /* the slate behind the falling water */
  const slate = slateOf(canvasTex); { const [x, , z] = canal.P(ROUND + .135, 0, 0); slate.position.set(x, SLATE.y + SLATE.h / 2, z); slate.rotation.y = PI / 2 - TO_TANK; close.add(slate); }

  /* what one walks on and what is in the way */
  const [WX, WZ] = at(...wheel), base = H(WX, WZ), put = (x, y, z, o) => solid({ x: O[0] + x, z: O[1] + z, y: base + y, ...o }); solid({ x: WX, z: WZ, r: ROUND - .04, y: base + TOP, top: true, deck: true }); for (let i = 0; i < 6; i++) deck({ x: WX, z: WZ, hw: ROUND * .985, hd: ROUND * sin(PI / 12) * 1.02, turn: i * PI / 6, y: base + TOP, sound: 'stone' });
  for (let i = 0; i < 5; i++) { const r = ROUND - .1 + (i + .5) * .72; deck({ x: WX + cos(RAMP) * r, z: WZ + sin(RAMP) * r, hw: .37, hd: .98, turn: -RAMP, y: base + TOP - (i + 1) * TOP / 6, sound: 'stone' }); }
  const mill = (x, z) => canal.P(x, 0, z), box = (x, z, hw, hd, y, o) => { const [X, , Z] = mill(x, z); put(X, y, Z, { hw, hd, turn: -TO_TANK, ...o }); }; put(...[wheel[0], TOP + 1.6, wheel[1]], { r: 1.3 }); box(1.3, 0, .84, 1.12, TOP + .75); for (const s of [-1, 1]) box(0, s * 1.27, .24, .24, TOP + 1.6);
  box(ROUND + .5, 0, .52, .58, .5); { const { m, x0, x1 } = canal; box((x0 + m - .72) / 2, 0, (m - .72 - x0) / 2, .28, .38, { top: true }); box((m + .72 + x1) / 2, 0, (x1 - m - .72) / 2, .28, .38, { top: true }); const [X, , Z] = mill(m, 0); deck({ x: O[0] + X, z: O[1] + Z, hw: .78, hd: .5, turn: -TO_TANK, y: base + .44, sound: 'stone' }); for (const s of [-1, 1]) { const [X, , Z] = mill(m, s * .64); deck({ x: O[0] + X, z: O[1] + Z, hw: .72, hd: .24, turn: -TO_TANK, y: base + .22, sound: 'stone' }); } }
  for (const s of [-1, 1]) { put(TX + s * (E - .18), RIM, TZ, { hw: .19, hd: E, turn: 0, top: true }); put(TX, RIM, TZ + s * (E - .18), { hw: E, hd: .19, turn: 0, top: true }); } put(TX, RIM + 1.2, TZ, { hw: E - .42, hd: E - .42, turn: 0, thin: true }); for (const [x, z] of beds) put(x, .36, z, { hw: BED[0] + .02, hd: BED[1], turn: 0 });

  const A = { root, at, base, mill: (x, z) => { const [X, , Z] = mill(x, z); return at(X, Z); }, parts: { body, skin, water, wetness, slate }, spots: { wheel: at(...wheel), shed: at(...(p => [p[0], p[2]])(inShed(.95, 0, -.3))), hay: at(...HAY), basin: at(...(p => [p[0], p[2]])(mill(ROUND + 1.0, 0))), table: at(arbor[0], arbor[1]), tank: at(...tank), gate: at(...gate) }, jar: inShed(.42, 1.048, -.8), basket: (() => { const [X, Z, turn] = arbor, c = cos(turn), s = sin(turn), x = -.62, z = -.86; return [X + x * c + z * s, .465, Z - x * s + z * c]; })(), water: -1 };
  return life(A, { pose, bones, slate, land, base });
}

// grass and herbs where water comes by, weeds at the foot of the walls, reeds at the tank
function plants(b, t, L, wall) {
  const green = [.46, .60, .36], tuft = (x, z, s = 1, k = 1) => L.card(x, -.02, z, .24 * s, .15 * s, [jit(.6), 1, jit(.6)], .75 + .2 * R(), CELL.grass, green, k * (.85 + .3 * R()), 1);
  const along = (x0, z0, x1, z1, n, o, s) => { for (let i = 0; i < n; i++) { const u = R(); tuft(lerp(x0, x1, u) + jit(o), lerp(z0, z1, u) + jit(o), s * (.7 + .6 * R())); } }, [TX, TZ] = tank, E = INNER + .5;
  for (const [a, e] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) along(TX + a * E, TZ + e * E, TX + (a === e ? -a : a) * E, TZ + (a === e ? e : -e) * E, LITE ? 9 : 16, .12, 1); along(5.0, 1.6, 5.05, -8.2, LITE ? 14 : 26, .12, .8); along(6.2, 1.6, 6.15, -8.2, 8, .1, .7); along(8, 3.4, 11, 3.3, 9, .1, .8); along(-3, 9.6, 4.6, 9.2, 16, .16, .9);
  for (let i = 0; i < (LITE ? 34 : 60); i++) { const a = R() * TAU, r = ROUND + .14 + R() * .22; if (abs(((a - RAMP + PI * 3) % TAU) - PI) < .27 || abs(((a - TO_TANK + PI * 3) % TAU) - PI) < .16) continue; tuft(wheel[0] + cos(a) * r, wheel[1] + sin(a) * r, .8 + .5 * R()); }
  for (let i = 0; i < (LITE ? 60 : 110); i++) { const k = R() * (wall.pts.length - 1), j = floor(k), p = wall.pts[j], q = wall.pts[j + 1], x = lerp(p[0], q[0], k - j), z = lerp(p[1], q[1], k - j), r = hypot(x, z), o = 1 - (.36 + .25 * R()) / r; tuft(x * o, z * o, .9 + .7 * R(), .95); }
  for (const [x, z, k, r] of TREES) for (let i = 0; i < (LITE ? 8 : 15); i++) { const a = R() * TAU, q = (k === 3 ? 1.5 : 1.05) + R() * r * .7; tuft(x + cos(a) * q, z + sin(a) * q, .6 + .7 * R(), .95); }
  for (let i = 0; i < (LITE ? 70 : 170); i++) { const a = R() * TAU, r = sqrt(R()) * 14, x = cos(a) * r, z = sin(a) * r; if (hypot(x - wheel[0], z - wheel[1]) < ROUND + .3 || x > 5.6 && z < 1.4 || abs(x - TX) < E && abs(z - TZ) < E || onWay(O[0] + x, O[1] + z) < .75) continue; tuft(x, z, .6 + .6 * R()); }
  // tall cane at the corner of the tank and along the wall behind the shed
  const cane = (x, z, h) => { const lx = jit(.35), lz = jit(.35), y = v => v * h, P = v => [x + lx * v * v, y(v), z + lz * v * v]; b.use(REED, { tint: pick(['#a9a45c', '#8f9a4e', '#bda867']) }).tube([P(0), P(.4), P(.75), P(1)], q => .013 - .006 * q, { k: 5 }); for (let k = 0; k < 9; k++) { const v = .22 + k * .085, p = P(v), a = k * PI + jit(.5) + lx * 9, l = .42 + .2 * R(), cx = cos(a), cz = sin(a); t.use(PLAIN, { tint: pick(['#7f9a4c', '#8fa857', '#6f8d45', '#a3ab62']), rough: .7, sway: .12, phase: R(), vary: .08 }); t.sheet(1, 4, (u, q) => { const wd = .024 * (1 - q) ** .7, o = q * l * .8, d = .22 * sin(q * PI * .7) - q * q * .30; return [p[0] + cx * o - cz * (u - .5) * 2 * wd, p[1] + d, p[2] + cz * o + cx * (u - .5) * 2 * wd, .75 + .3 * q]; }); }
    if (R() < .5) for (let k = 0; k < 4; k++) { const q = P(.99); L.card(q[0] + jit(.02), q[1] - .06 + k * .05, q[2] + jit(.02), .06, .13, [jit(.5), 1, jit(.5)], .95, CELL.dry, [.86, .82, .74], 1, 1); } };
  for (let i = 0; i < 22; i++) cane(TX - E - .35 + jit(.28), TZ + 1.45 + jit(.65), 2.0 + .8 * R()); for (let i = 0; i < 26; i++) { const a = 3.62 + jit(.06); cane(cos(a) * 14.2 + jit(.35), sin(a) * 14.2 + jit(.7), 2.2 + 1.0 * R()); }
  // rosemary and lavender at the gate, a pot of basil on the rim of the platform
  for (const [x, z, s] of [[2.6, -13.3, .5], [7.1, -13.0, .55], [-3.9, -12.2, .42], [-8.7, -11.3, .5]]) for (let k = 0; k < 9; k++) { const a = k * 2.4, d = sqrt(k / 9) * s; L.card(x + cos(a) * d, 0, z + sin(a) * d, .3, .3 + .1 * R(), [cos(a) * .7, 1, sin(a) * .7], .9, CELL.herb, [.92, 1, .8], 1, 1); }
}

// The slate: grey dust while it is dry, dark and legible when water runs over it
function slateOf(canvasTex) {
  const tex = canvasTex(512, 300, (g, w, h) => {
    g.fillStyle = '#000'; g.fillRect(0, 0, w, h); g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = '#fff'; g.strokeStyle = '#fff'; g.lineCap = 'round';
    const cut = (s, y, size, gap) => { g.font = `600 ${size}px Georgia, "Times New Roman", serif`; let x = w / 2 - [...s].reduce((a, c) => a + g.measureText(c).width + gap, -gap) / 2; g.textAlign = 'left'; for (const c of s) { g.save(); g.translate(x, y + (Math.sin(x * 3.1) * 2.5)); g.rotate(Math.sin(x * 1.7) * .025); g.fillText(c, 0, 0); g.restore(); x += g.measureText(c).width + gap; } g.textAlign = 'center'; };
    cut('FERRER · TOMEU', 74, 47, 3); g.lineWidth = 4; g.beginPath(); g.moveTo(118, 112); g.quadraticCurveTo(256, 118, 396, 110); g.stroke(); cut('1668', 152, 46, 8);
    // a wheel with pots, and a donkey on either side of it
    g.lineWidth = 5; g.beginPath(); g.arc(256, 232, 36, 0, 7); g.stroke(); g.lineWidth = 3.5; for (let i = 0; i < 8; i++) { const a = i / 8 * 6.283 + .2; g.beginPath(); g.moveTo(256 + Math.cos(a) * 10, 232 + Math.sin(a) * 10); g.lineTo(256 + Math.cos(a) * 36, 232 + Math.sin(a) * 36); g.stroke(); g.fillRect(256 + Math.cos(a) * 46 - 5, 232 + Math.sin(a) * 46 - 6, 10, 12); }
    const line = [[.97, .62], [.95, .70], [.86, .80], [.85, 1], [.80, .98], [.79, .80], [.70, .74], [.60, .64], [.40, .60], [.22, .63], [.13, .56], [.15, .32], [.13, .02], [.20, .02], [.23, .26], [.30, .38], [.52, .36], [.57, .28], [.56, .02], [.63, .02], [.65, .34], [.71, .46], [.79, .56], [.90, .54]], tail = [[.13, .56], [.07, .46], [.06, .28]];
    g.lineWidth = 4; for (const s of [-1, 1]) for (const L of [line, tail]) { const P = L.map(([x, y]) => [256 + s * (172 - x * 100), 280 - y * 96]), n = P.length; g.beginPath(); if (L === tail) { g.moveTo(...P[0]); g.quadraticCurveTo(...P[1], ...P[2]); } else for (let i = 0; i <= n; i++) { const a = P[i % n], b = P[(i + 1) % n], m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]; i ? g.quadraticCurveTo(...a, ...m) : g.moveTo(...m); } g.stroke(); }
  }, 1, false);
  const m = leafMaterial({ name: 'slate', side: THREE.FrontSide, vertexShader: `#include <common>
    varying vec2 vUv; varying vec3 vAt; void main() { vUv = uv; vec4 p = modelMatrix * vec4( position, 1. ); vAt = p.xyz; gl_Position = projectionMatrix * viewMatrix * p; }`, fragmentShader: `#include <common>
    ${LEAF}
    uniform sampler2D uCut; uniform float uFlow; varying vec2 vUv; varying vec3 vAt;
    void main() {
      float n = texture2D( uNoise, vUv * vec2( .9, .5 ) ).r, f = texture2D( uNoise, vUv * vec2( 3.1, 1.7 ) + .3 ).b, layer = texture2D( uNoise, vec2( vUv.x * .25 + n * .2, vUv.y * 1.3 ) ).g, k = texture2D( uCut, vUv ).r, k2 = texture2D( uCut, vUv + vec2( -.004, .007 ) ).r;
      float wet = smoothstep( 1.1, 2.6, uFlow - ( 1. - vUv.y ) * .5 - n * .6 ), seen = wet; wet = max( wet, .55 * E_WET ); vec3 dry = mix( vec3( .36, .35, .33 ), vec3( .50, .48, .44 ), n * .6 + f * .4 ), dark = mix( vec3( .035, .042, .050 ), vec3( .075, .085, .092 ), layer );
      vec3 c = mix( dry, dark, wet ); c = mix( c, mix( dry * 1.25, vec3( .62, .60, .52 ), wet ), k * mix( .13 * smoothstep( .35, .62, n ), .92, seen ) ); c *= 1. - .45 * clamp( k2 - k, 0., 1. ) * ( .1 + .9 * seen );
      vec3 q = normalize( vec3( ${cos(TO_TANK).toFixed(4)}, 0., ${sin(TO_TANK).toFixed(4)} ) ), nn = normalize( q + vec3( n - .5, f - .5, layer - .5 ) * .25 ), v = normalize( uEye - vAt ); float sun = sunAt( vAt + q * .05 ); vec3 col = c * ( uSunC * sun * max( dot( nn, uSunD ), 0. ) + skyLight( nn ) * .85 );
      float run = texture2D( uNoise, vec2( vUv.x * 1.3, vUv.y * .5 + E_TIME * .5 ) ).r; vec3 r = reflect( -v, normalize( q + vec3( run - .5, 0., run - .5 ) * .5 ) ); r.y = abs( r.y ); col += wet * ( envSky( r ) * .05 + uSunC * sun * pow( max( dot( r, uSunD ), 0. ), 40. ) * .35 ); vec3 air = envAir( vec3( 0. ), vAt );
      gl_FragColor = vec4( moonEye( col * ( envAir( vec3( 1. ), vAt ) - air ) + air ), 1. );
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }` }, { ...flow, uCut: { value: tex } });
  const o = new THREE.Mesh(new THREE.PlaneGeometry(SLATE.w, SLATE.h), m); o.onBeforeRender = bindShadow; o.raycast = () => {}; return o;
}

/* ================= the small things one can carry ================= */
const soft = (pts, n) => { const c = new THREE.CatmullRomCurve3(pts.map(p => V3(p[0], p[1], 0)), false, 'catmullrom', .4); return c.getPoints(n).map(p => [max(0, p.x), p.y]); };
export const potShape = b => { b.use(CLAY, { tint: '#c08257', rough: .9, wear: .4 }).lathe([[.035, -.125, .8], [.058, -.10], [.07, -.03], [.058, .005], [.054, .02], [.062, .05], [.078, .11], [.082, .135], [.072, .137], [.060, .06, .6], [.03, -.08, .25], [0, -.09, .2]], 18, { round: true }); b.use(ROPE).lathe([[.060, .0], [.070, .010], [.060, .024]], 14); };
export const FINDS = {
  // the lost pot lies on its side among a few stones, a snail lives on it
  pot() { sow(77); const o = new THREE.Group(), b = new Batch(1500); b.at(0, .075, 0, .5, 0, 1.42, 1.25); potShape(b); b.back(); for (const [x, z, s] of [[-.22, .06, .09], [.2, -.14, .12], [.27, .1, .06]]) b.use(LIME, { tint: pick(DRY) }).rock(x, s * .35, z, s, s * .7, s * .85, { n: 2 }); footed(b, 0, 0, 0, .13); shade([b], { cell: .05, ground: 0 }); piece(b, M.solid, o, { far: 60 }); footing(b, o); return o; },
  oil() { sow(78); const o = new THREE.Group(), b = new Batch(900); b.use({ ...CLAY, tint: '#6f7b46', rough: .35 }).lathe([[0, 0], [.036, 0], ...soft([[.040, .003], [.053, .035], [.056, .08], [.044, .122], [.021, .150], [.017, .172], [.024, .186]], 16)], 20, { round: true }); b.use(WOOD, { tint: '#b99467' }).stick([0, .18, 0], [0, .206, 0], .015, 8); b.use({ ...CLAY, tint: '#6f7b46', rough: .35 }).tube(soft([[.042, .118], [.066, .128], [.066, .160], [.042, .176], [.017, .172]], 10).map(p => [...p, 0]), .0055, { k: 7 }); b.use(ROPE).lathe([[.02, .15], [.026, .156], [.02, .163]], 8); shade([b], { cell: .04, ground: 0 }); piece(b, M.solid, o, { shadow: false }); return o; },
  // the basket stands on the bench of the pergola; what lies in it comes later
  basket() { sow(79); const o = new THREE.Group(), b = new Batch(3000), f = new Batch(3000), full = new THREE.Group(); basket(b, 0, 0, 0, .19, .2, { handle: 1 }); footed(b, 0, 0, 0, .2); for (let i = 0; i < 13; i++) { const top = i > 8, a = i * (top ? 1.6 : .7), r = top ? .055 : .115; f.use(PLAIN, { tint: pick(FRUIT[0].tint), rough: .52, vary: .06 }).ball(cos(a) * r, top ? .235 : .185, sin(a) * r, .046, 10, .97); } shade([b, f], { cell: .05, ground: 0 }); piece(b, M.solid, o, { far: 60 }); piece(f, M.solid, full, { shadow: false }); o.add(full); o.userData.full = full; return o; }
};

/* ================= the donkey and the wheel, every frame ================= */
const FAR = 1e5, PACE = .72;
function life(A, { pose, bones, base }) {
  const D = A.donkey = donkey({ ground: () => D.root.position.y }), [WX, WZ] = A.spots.wheel, back = .343, turnAt = (x, z) => Math.atan2(x, z); A.root.parent.add(D.root); D.hit.userData.donkey = 1;
  // where she waits before anybody asks her to work: at the manger, with her side to the way in
  const wait = A.at(-1.25, -9.75), waitTurn = PI - .12, waitY = H(...wait); let mode = '', nextRest = 40, rest = 0, seen = 0, dogT = 0, still = 0, greet = 12;
  const ringTo = a => { const c = cos(a) * WALK, s = sin(a) * WALK; const [x, z] = A.mill(c, s); return [x, z, -a - TO_TANK]; }, idle = () => [wait[0], wait[1], waitTurn], circle = s => ringTo(s / WALK);
  // walls that go with her: three round ones along her back and one at the end of the beam. They are filed once with a wide radius, so that the grid of solid.js knows them all around the platform
  const guard = [0, 1, 2, 3].map(() => solid({ x: WX, z: WZ, r: 5.5, y: base + TOP + 1.3 })), post = [0, 1, 2].map(i => solid({ x: wait[0], z: wait[1] + (i - 1) * .52, r: .34, y: waitY + 1.3 })); wallsAt(WX, WZ); guard.forEach(o => { o.r = .33; o.x = FAR; });
  // she stands where her way says, at once: nobody may look for her at the corner of the world before the first tick
  const stand = () => { const [x, z, h] = D.path(D.s); D.root.position.x = x; D.root.position.z = z; D.root.rotation.y = h; };
  const round = { x: WX, z: WZ, r: WALK, y: base + TOP, at: D.root.position };      // for the cat (friend.js), who does not lie down there
  const wrap = a => { a = (a + PI) % TAU; return (a < 0 ? a + TAU : a) - PI; }, near = (p, min_, max_) => { const x = p[0] - WX, z = p[2] - WZ, r = hypot(x, z); if (r < 1.6 || r > 3.95 || p[1] < base + .5) return false; const c = cos(TO_TANK), s = sin(TO_TANK), a = atan2(-x * s + z * c, x * c + z * s), d = wrap(a - D.s / WALK); return d > min_ && d < max_; };
  Object.defineProperties(A, Object.getOwnPropertyDescriptors({
    // 'wait': loose at the manger, 'stand': in front of the beam, 'work': she walks and rests as she likes
    set mode(m) { if (m === mode) return; const was = mode; mode = m; if (was === 'go') greet = 0; if (m === 'wait') { D.path = idle; D.harness = false; D.root.position.y = waitY; guard.forEach(o => { o.x = FAR; }); post.forEach((o, i) => { o.x = wait[0]; }); } else if (was === 'wait' || !was) { D.path = circle; D.harness = true; D.root.position.y = base + TOP - .03; post.forEach(o => { o.x = FAR; }); D.s = 4.1 * WALK; } stand(); nextRest = 40; rest = 0; }, get mode() { return mode; },
    show({ pot, turns }) { bones[2 + POTS].scale.setScalar(pot ? 1 : 1e-4); if (turns) { A.water = 60; A.mode = 'work'; } },
    // angle on her circle, seen from the tank: 0 is next to it, PI behind the wheel. v: how fast she is already going. Whatever held her back before is over
    cast(angle, v = 0) { D.path = circle; D.s = angle * WALK; D.v = v; A.hold = still = rest = 0; stand(); },
    get turning() { return D.v > .05; }, get mouth() { return D.head(new THREE.Vector3()); },
    tick(dt, tt) {
      const far = hypot(ENV.you[0] - WX, ENV.you[2] - WZ); ENV.round = mode === 'work' ? round : null; if (far > 150) { D.root.visible = false; return; } const you = ENV.you, dog = ENV.dog; dt = min(dt, .1);
      if (mode === 'work' || mode === 'go') {
        const blocked = mode === 'work' && (near(you, -.55, .95) || near(dog, .12, .72) || ENV.cat && near(ENV.cat, .12, .66)); still = blocked ? .7 : Math.max(0, still - dt); if (mode === 'work') { if (rest > 0) { rest -= dt; if (rest <= 0) nextRest = 45 + 30 * Math.random(); } else if ((nextRest -= dt) < 0) rest = 9 + 7 * Math.random(); }
        // somebody who comes up to her is looked over for twelve seconds at most, then the work goes on. She is only curious again after they have been away, and never right after the film. 3.4 is as far as her name reaches in main.js (r + .9)
        const o = D.root.position, by = hypot(you[0] - o.x, you[2] - o.z); if (mode === 'work' && by < 3.4 && greet > 0) { greet -= dt; still = max(still, .4); } else if (by > 5) greet = min(12, greet + dt * 1.2);
        A.hold = max(0, (A.hold || 0) - dt); D.want = still > 0 || rest > 0 || A.hold > 0 ? 0 : PACE;
      } else D.want = 0;
      // whom does she look at? You when you are close, else the dog, else what is in the manger
      const p = D.root.position, dy = hypot(you[0] - p.x, you[2] - p.z), dd = hypot(dog[0] - p.x, dog[2] - p.z); seen = dy < 5.5 ? min(1, seen + dt) : max(0, seen - dt); const curious = seen > .3 && (sin(tt * .23) > -.55 || dy < 2.6); dogT = dd < 3.4 && sin(tt * .61) > .15 ? 1 : 0;
      LOOK.set(dogT ? dog[0] : you[0], (dogT ? dog[1] + .5 : you[1] + 1.5), dogT ? dog[2] : you[2]); D.look = curious || dogT ? LOOK : null; const eats = mode === 'wait' && !curious && !dogT && sin(tt * .17 + 1) > -.35; D.graze += ((eats ? 1 : 0) - D.graze) * min(1, dt * 1.4); if (eats && D.graze > .8) D.chewing = max(D.chewing || 0, .6);
      D.root.visible = far < 110; if (D.root.visible) D.update(dt, tt, far);
      const s = D.s, a = mode === 'wait' || !mode ? 4.1 : s / WALK, axle = a - back, way = A.start === undefined ? 0 : (a - A.start) * DRUM * 18 / 16; if (A.start === undefined && mode && mode !== 'wait') A.start = a;
      if (mode && mode !== 'wait') { const [x, z] = circle(s), h = -a - TO_TANK, fx = sin(h), fz = cos(h); for (let i = 0; i < 3; i++) { guard[i].x = x + fx * (i - 1) * .52; guard[i].z = z + fz * (i - 1) * .52; } }
      { const [x, z] = ringTo(axle); guard[3].x = x; guard[3].z = z; }
      const full = sstep(7.5, 14, A.water); flow.uFlow.value = A.water; flow.uLevel.value = lerp(.06, .27, full) + .004 * sin(tt * .7); flow.uPour.value += ((D.v > .1 && A.water > 0 ? 1 : 0) - flow.uPour.value) * min(1, dt * 1.5); if (far < 60 || !A.posed) { pose(axle, way, flow.uLevel.value); A.posed = true; }
    }
  }));
  A.mode = 'wait'; return A;
}
const LOOK = new THREE.Vector3();
