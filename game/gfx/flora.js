// Plants and birds of the island: a meadow that stands wherever the camera looks, bushes, wind-bent pines, gulls and butterflies.
// Everything is instanced, one draw call per kind of plant. Light, shadow, wind and air are worked out per vertex, so the pixels stay cheap on phones.
import * as THREE from '../lib/three.js';
import { mergeGeometries } from '../lib/three/utils/BufferGeometryUtils.js';
import { AREA, COAST, CLIFF, PATH, KEYSPOTS, FLAT, FIELDS, GROVES, H, seeded, tab, fbm, sstep, distPath, nearBuild, nearKey, onOldLand, onWay, cleared, SPOTS, HUTS } from './terrain.js';
import { SOLIDS, DECKS, solid, within } from './solid.js';
import { places, sunMap } from './land.js';
import { buildWood, wildLeaves, wildFragment } from './wood.js';
import { GLSL_WOODS, GLSL_BLOOMS, BLOOMS, blooms, WILDTREES, filmed } from './woodplan.js';
import { buildCrowns, dress, isGrown } from './crowns.js';
import { LITE, ENV, GFX, LIGHT, LAND, GLSL_LAND, GLSL_SEE, SCREEN_V, envUniforms, screenPass, floatGeo, every } from './core.js';

const num = v => { const s = String(+v.toFixed(5)); return /[.e]/.test(s) ? s : s + '.'; };      // number -> GLSL float
const lin = (hex, k = 1) => new THREE.Color(hex).multiplyScalar(k);                              // painter's colour -> linear light

/* ================= the island from above ================= */
// Made once from the land picture of land.js. In the shaders: uGround = height, slope (x and z of the normal), sand | uMeadow = meadow, green, dune grass, flowers (all 0..1).
// In JavaScript: MAP.height(x, z) and MAP.at(picture, channel, x, z), so bushes stand exactly on the ground that is drawn. The numbers arrive a few frames after the start, until then MAP.h is null.
export const AW = AREA.x1 - AREA.x0, AD = AREA.z1 - AREA.z0, MAP = { h: null, land: null, meadow: null, plants: null };
// houses and other places where nothing can stand: middle x and z, half size x and z, turn, extra radius
const BUILT = [[84, 14, 7.2, 5.2, .22, .1], [-121, 25, 1.9, 1.9, .3, .1], [-150, -12, 0, 0, 0, 5.1], [-258, -8, 0, 0, 0, 2.9], [-286, -11, 7, 2, .15, .3]];
// the village: rooms, porches and paved ground, measured from the middle of the place in its own directions
for (const [k, ...l] of [['church', [0, -6.2, 3.6, 6.3], [-4.95, -3.6, 1.35, 3.5], [5.1, -7.75, 1.5, 2.3], [0, 3.6, 3.6, 2.3]], ['finca', [0, 1.4, 3.6, 4], [5.6, -.9, 2, 2.3], [-5.4, -1.3, 1.8, 1.9], [-6.1, 1.9, .9, .9], [6.4, 5.4, .7, .7]], ['small', [0, 1.1, 3.6, 3.6], [5, .6, .8, .8]], ['mill', [0, .4, 2.2, 2.9]]])
  for (const [a, b, w, d] of l) { const [x, z, t] = SPOTS[k], c = Math.cos(t), s = Math.sin(t); BUILT.push([x + a * c + b * s, z - a * s + b * c, w, d, t, .1]); }
for (const [x, z] of HUTS) BUILT.push([x, z + 2.4, 1.8, 2.8, 0, .1]);
const FREE = /* glsl */`
uniform vec4 uBuilt[ ${BUILT.length} ]; uniform vec2 uTurn[ ${BUILT.length} ]; uniform vec2 uKey[ ${KEYSPOTS.length} ], uPath[ ${PATH.length} ];
float house( vec2 p, float soft ) {   // 0 inside a house .. 1 outside
  float k = 1.; for ( int i = 0; i < ${BUILT.length}; i ++ ) { vec2 d = p - uBuilt[ i ].xy; float c = cos( uTurn[ i ].x ), s = sin( uTurn[ i ].x ); d = vec2( d.x * c - d.y * s, d.x * s + d.y * c );
    k *= smoothstep( uTurn[ i ].y, uTurn[ i ].y + soft, length( max( abs( d ) - uBuilt[ i ].zw, 0. ) ) ); } return k;
}
float toPath( vec2 p ) { float d = 1e3; for ( int i = 1; i < ${PATH.length}; i ++ ) { vec2 a = uPath[ i - 1 ], v = uPath[ i ] - a, q = p - a; d = min( d, length( q - v * clamp( dot( q, v ) / dot( v, v ), 0., 1. ) ) ); } return d; }
float story( vec2 p, float r ) { float k = 1.; for ( int i = 0; i < ${KEYSPOTS.length}; i ++ ) k *= smoothstep( r * .4, r, distance( p, uKey[ i ] ) ); return k; }`;
// Fetches a picture (8 bit) from the graphics chip through a buffer, so loading does not have to wait until the chip is done. Returns a function that gives null while the numbers are on the way
function fetchLater(renderer, target) {
  const gl = renderer.getContext(), buffer = gl.createBuffer(), old = renderer.getRenderTarget(), w = target.width, h = target.height; let tries = 0;
  renderer.setRenderTarget(target); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, buffer); gl.bufferData(gl.PIXEL_PACK_BUFFER, w * h * 4, gl.STREAM_READ); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, 0); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null); renderer.setRenderTarget(old);
  const done = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0); gl.flush();
  return () => {
    if (done && tries++ < 20 && gl.getSyncParameter(done, gl.SYNC_STATUS) !== gl.SIGNALED) return null;   // after 20 frames it would rather wait than leave the island bare
    const a = new Uint8Array(w * h * 4); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, buffer); gl.getBufferSubData(gl.PIXEL_PACK_BUFFER, 0, a); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null); gl.deleteBuffer(buffer); gl.deleteSync(done); return a;
  };
}
function bakeMaps(renderer) {
  const uniforms = envUniforms({ uLand: LAND, uPlaces: places, uBuilt: { value: BUILT.map(b => new THREE.Vector4(b[0], b[1], b[2], b[3])) }, uTurn: { value: BUILT.map(b => new THREE.Vector2(b[4], b[5])) }, uKey: { value: KEYSPOTS.map(k => new THREE.Vector2(k[0], k[1])) }, uPath: { value: PATH.map(p => new THREE.Vector2(p[0], p[1])) }, uPack: { value: 0 } });
  const pass = main => screenPass(new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms, vertexShader: SCREEN_V, fragmentShader: `#include <common>
    ${GLSL_LAND} ${FREE} ${GLSL_WOODS} ${GLSL_BLOOMS} varying vec2 vUv; uniform float uPack; uniform sampler2D uPlaces;
    void main() { vec2 p = vec2( ${num(AREA.x0)}, ${num(AREA.z0)} ) + ( uPack > .5 ? vec2( vUv.x, fract( vUv.y * 2. ) ) : vUv ) * vec2( ${num(AW)}, ${num(AD)} ); vec4 l = landAt( p ); ${main} }` }));
  const target = (w, h, type) => new THREE.WebGLRenderTarget(w, h, { type, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
  const ground = target(AW, AD, THREE.HalfFloatType), meadow = target(AW * 2, AD * 2, THREE.UnsignedByteType), small = target(AW, AD * 2, THREE.UnsignedByteType);
  const shape = pass(`float x = landAt( p + vec2( 1.2, 0. ) ).x - landAt( p - vec2( 1.2, 0. ) ).x, z = landAt( p + vec2( 0., 1.2 ) ).x - landAt( p - vec2( 0., 1.2 ) ).x;
    vec3 n = normalize( vec3( -x, 2.4, -z ) ); gl_FragColor = vec4( l.x, n.x, n.z, l.z );`);
  const grow = pass(`
    float big = texture2D( uNoise, p * .0047 + .13 ).r, mid = texture2D( uNoise, p * .019 + .41 ).r, small = texture2D( uNoise, p * .083 ).r, free = house( p, .5 ) * ( .35 + .65 * story( p, 1.7 ) ) * smoothstep( 1.1, 2.1, toPath( p ) + ( small - .5 ) * .8 );
    vec4 place = texture2D( uPlaces, ( p - vec2( ${num(AREA.x0)}, ${num(AREA.z0)} ) ) / vec2( ${num(AW)}, ${num(AD)} ) ); float trod = place.a * 4., field = place.x; free *= smoothstep( .95, 1.55, trod + ( small - .5 ) * .7 ) * ( 1. - .9 * smoothstep( .84, .94, field ) );
    float meadow = max( smoothstep( .02, .3, l.y ) * ( .55 + .45 * smoothstep( .3, .55, mid * .6 + small * .4 ) ), .34 * ( 1. - smoothstep( 0., .2, l.z ) ) * smoothstep( 1., 2., l.x ) * smoothstep( .42, .62, small * .6 + mid * .4 ) );
    meadow = max( meadow, .75 * smoothstep( 2.6, 1.7, trod ) * smoothstep( .35, .1, l.z ) * smoothstep( .9, 1.6, l.x ) );      // nobody treads on the edges of the tracks: the grass is thick there
    meadow *= 1. - .95 * smoothstep( .5, .85, place.y + ( small - .5 ) * .7 );      // where the ground is painted as bare rock (land.js), only the cracks carry a tuft
    float green = smoothstep( .3, .72, big * .45 + mid * .35 + small * .2 + l.w * .16 );
    float dune = mix( .8, 1., smoothstep( 1., .8, l.z ) ) * smoothstep( .1, .3, l.z ) * smoothstep( .92, 1.35, l.x + ( mid - .5 ) * .5 ) * smoothstep( .22, .5, texture2D( uNoise, p * .031 + .7 ).r );
    float flower = smoothstep( .53, .71, texture2D( uNoise, p * .013 + .77 ).r * .7 + small * .3 );
    { float w = woods( p, ( small - .5 ) * 9. + ( mid - .5 ) * 7. ); meadow *= 1. - w * ( .97 - .5 * smoothstep( .6, .72, small ) ); flower *= 1. - w; green = mix( green, .75, w ); }      // under the pines lie needles, only here and there a tuft finds light
    { float b = blooms( p, ( small - .5 ) * .7 + ( mid - .5 ) * .5 ) * smoothstep( .0, .1, l.y ); meadow = mix( meadow, .68 + .3 * small, b ); flower = max( flower, b ); green = mix( green, .95, b ); }
    float h = clamp( ( l.x + 30. ) / 120., 0., .999 ) * 255.;
    gl_FragColor = uPack * vUv.y > .5 ? vec4( floor( h ) / 255., fract( h ), l.y, l.z ) : vec4( meadow * free, green, dune * free, flower );`);
  // houses, walls, boats, floors: whatever somebody has built (solid.js knows it all) is cut out of the meadow
  const built = new THREE.Mesh(new THREE.BufferGeometry(), new THREE.MeshBasicMaterial({ color: 0, side: THREE.DoubleSide, depthTest: false, depthWrite: false, fog: false })), eye0 = new THREE.Camera(), P = []; built.frustumCulled = false; built.material.onBeforeCompile = s => { s.vertexShader = 'void main() { gl_Position = vec4( position, 1. ); }'; s.fragmentShader = 'void main() { gl_FragColor = vec4( 0. ); }'; };
  for (const o of [...SOLIDS, ...DECKS]) { const x = o.x ?? (o.x0 + o.x1) / 2, z = o.z ?? (o.z0 + o.z1) / 2, a = (o.r || o.hw || (o.x1 - o.x0) / 2) + .3, b = (o.r || o.hd || (o.z1 - o.z0) / 2) + .3, c = o.c ?? 1, s = o.s ?? 0, q = [[-a, -b], [a, -b], [a, b], [-a, b]].map(([u, v]) => [(x + u * c + v * s - AREA.x0) / AW * 2 - 1, (z - u * s + v * c - AREA.z0) / AD * 2 - 1, 0]); if ((o.r || 1) > .4) P.push(...q[0], ...q[1], ...q[2], ...q[0], ...q[2], ...q[3]); }
  built.geometry.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); const clear = rt => { const old = renderer.getRenderTarget(), ac = renderer.autoClear, au = renderer.shadowMap.autoUpdate; renderer.autoClear = renderer.shadowMap.autoUpdate = false; renderer.setRenderTarget(rt); renderer.render(built, eye0); renderer.setRenderTarget(old); renderer.autoClear = ac; renderer.shadowMap.autoUpdate = au; };
  const draw = () => { shape.draw(renderer, ground); grow.draw(renderer, meadow); clear(meadow); }; draw();
  renderer.domElement.addEventListener('webglcontextrestored', () => setTimeout(draw, 60));   // pictures made on the graphics chip are gone after a lost context
  uniforms.uPack.value = 1; grow.draw(renderer, small); uniforms.uPack.value = 0; small.viewport.set(0, 0, AW, AD); clear(small); small.viewport.set(0, 0, AW, AD * 2);   // for JavaScript, one metre per point: the lower half holds the plants, the upper half height (two numbers), growth and sand
  const fetch = fetchLater(renderer, small), n = AW * AD;
  const arrived = () => {
    const a = fetch(); if (!a) return false; small.dispose(); MAP.meadow = a.subarray(0, n * 4); MAP.land = a.subarray(n * 4);
    MAP.h = new Float32Array(n); for (let i = 0; i < n; i++) MAP.h[i] = (MAP.land[i * 4] + MAP.land[i * 4 + 1] / 255) / 255 * 120 - 30; return true;
  };
  return { maps: { uGround: { value: ground.texture }, uMeadow: { value: meadow.texture } }, arrived };
}
const cell = (x, z) => Math.max(0, Math.min(AD - 1, Math.floor(z - AREA.z0))) * AW + Math.max(0, Math.min(AW - 1, Math.floor(x - AREA.x0)));
MAP.at = (what, c, x, z) => MAP[what][cell(x, z) * 4 + c] / 255;
MAP.height = (x, z) => { const u = x - .5, w = z - .5, a = MAP.h, i = cell(u, w), fx = u - Math.floor(u), fz = w - Math.floor(w); const p = a[i], q = a[i + 1] ?? p, r = a[i + AW] ?? p, s = a[i + AW + 1] ?? q; return (p + (q - p) * fx) * (1 - fz) + (r + (s - r) * fx) * fz; };

/* ================= light and wind, the same for all plants ================= */
const shared = {
  uEye: { value: new THREE.Vector3() }, uPx: { value: .001 }, uWind: { value: new THREE.Vector4() }, uShadow: { value: null }, uShadowM: { value: new THREE.Matrix4() }, uPast: sunMap,
  uSunC: { value: new THREE.Color() }, uSunD: { value: new THREE.Vector3(0, 1, 0) }, uFillC: { value: new THREE.Color() }, uFillD: { value: new THREE.Vector3(0, 1, 0) }, uSkyC: { value: new THREE.Color() }, uEarthC: { value: new THREE.Color() }
};
const LEAF = /* glsl */`
#include <packing>
uniform sampler2D uGround, uMeadow, uShadow, uPast; uniform mat4 uShadowM; uniform vec3 uEye, uSunC, uSunD, uFillC, uFillD, uSkyC, uEarthC; uniform vec4 uWind; uniform float uPx;
vec2 mapUv( vec2 p ) { return clamp( ( p - vec2( ${num(AREA.x0)}, ${num(AREA.z0)} ) ) / vec2( ${num(AW)}, ${num(AD)} ), .001, .999 ); }
float shadowDepth( vec2 uv ) { return unpackRGBAToDepth( texture2D( uShadow, uv ) ); }
float sunAt( vec3 p ) {   // 1 in the sun .. 0 in the shadow
  vec3 s = ( uShadowM * vec4( p, 1. ) ).xyz; if ( abs( s.x - .5 ) > .498 || abs( s.y - .5 ) > .498 || s.z > 1. ) { vec2 m = mapUv( p.xz ); return envCloud( p ) * mix( texture2D( uPast, m ).r, 1., .5 * smoothstep( 3., 8., p.y - texture2D( uGround, m ).x ) ); }      // far away: the shade of the hills, tops of trees stand out of it
  vec2 size = vec2( textureSize( uShadow, 0 ) ), t = s.xy * size - .5, f = fract( t ), b = ( floor( t ) + .5 ) / size, o = 1. / size;
  vec4 l = step( vec4( s.z - .0005 ), vec4( shadowDepth( b ), shadowDepth( b + vec2( o.x, 0. ) ), shadowDepth( b + vec2( 0., o.y ) ), shadowDepth( b + o ) ) );
  return mix( mix( l.x, l.y, f.x ), mix( l.z, l.w, f.x ), f.y ) * envCloud( p );
}
vec3 moonEye( vec3 c ) { return mix( c, dot( c, vec3( .3, .55, .15 ) ) * vec3( .78, 1., 1.3 ), .65 * E_NIGHT ); }   // by moonlight the eye sees hardly any colour
vec3 skyLight( vec3 n ) { return mix( uEarthC, uSkyC, n.y * .5 + .5 ) + uFillC * max( dot( n, uFillD ), 0. ); }
// xy = how far the wind pushes a plant of one metre (x and z), z = the gust that runs over the land, 0..1
vec3 windAt( vec2 p, float chance ) {
  vec2 w = vec2( E_WINDX, E_WINDZ ); float along = dot( p, w ), across = dot( p, vec2( -w.y, w.x ) );
  float big = texture2D( uNoise, vec2( along * .021 - uWind.x, across * .009 ) ).r, g = smoothstep( .25, .7, big * .7 + texture2D( uNoise, vec2( along * .083 - uWind.y, across * .05 ) ).r * .3 );
  g *= .3 + .7 * smoothstep( -.5, .95, sin( along * .55 + across * .05 - uWind.z + big * 9. ) );   // crooked fronts, about eleven metres apart, that travel with the wind
  float push = E_WIND * ( .16 + .75 * g ) + E_GUST * .3 * g, shake = sin( uWind.z + chance * 6.2831 + along * .7 ) * ( .02 + .07 * E_WIND ) + sin( uWind.w + chance * 40. + across ) * ( .008 + .035 * E_WIND );
  return vec3( w * ( push + shake ) + vec2( -w.y, w.x ) * shake * .5, g );
}`;
function updateLight(camera, renderer) {
  const s = LIGHT.sun, f = LIGHT.fill, h = LIGHT.hemi, k = 1 / Math.PI, e = ENV.a, env = LIGHT.sun.parent ? (LIGHT.sun.parent.environmentIntensity ?? 1) : 1, up = shared.uSkyC.value, low = shared.uEarthC.value;
  shared.uEye.value.copy(camera.position); shared.uPx.value = 2 * Math.tan(camera.fov * Math.PI / 360) / Math.max(1, renderer.domElement.height);
  shared.uSunC.value.copy(s.color).multiplyScalar(s.intensity * k); shared.uSunD.value.copy(s.position).sub(s.target.position).normalize();
  shared.uFillC.value.copy(f.color).multiplyScalar(f.intensity * k); shared.uFillD.value.copy(f.position).sub(f.target.position).normalize();
  up.copy(h.color).multiplyScalar(h.intensity * k); low.copy(h.groundColor).multiplyScalar(h.intensity * k);
  for (let i = 0; i < 3; i++) { const c = 'rgb'[i]; up[c] += env * (e[24 + i] * .6 + e[20 + i] * .3 + e[16 + i] * .1); low[c] += env * (e[12 + i] * .3 + e[16 + i] * .2); }   // what the sky adds as soft light (ENV top, mid, low, hor)
  const t = ENV.windT; shared.uWind.value.set(t * .021 * 4.2 % 1, t * .083 * 4.6 % 1, t * 2.3 % 6.28318, t * 5.1 % 6.28318);
}
const bindShadow = () => { const sh = LIGHT.sun.shadow; shared.uShadow.value = sh.map ? sh.map.texture : null; shared.uShadowM.value.copy(sh.matrix); };
// the pictures of leaves and what all leaf materials share: soft 1 = soft rims (alpha to coverage)
let leafSet = null;
const twigs = () => {
  if (leafSet) return leafSet; const picture = n => { const t = new THREE.TextureLoader().load(`assets/${n}.webp`); t.anisotropy = LITE ? 2 : 4; return t; }, tex = picture(LITE ? 'gx_flora_cards_m' : 'gx_flora_cards'); tex.colorSpace = THREE.SRGBColorSpace;
  return leafSet = { mats: [], set: { uLeaf: { value: tex }, uRelief: { value: picture('gx_flora_relief') }, uShine: { value: 1 }, uFull: { value: .16 }, uSoft: { value: 0 } } };
};
const leafMaterial = (o, uniforms, maps) => new THREE.ShaderMaterial({ side: THREE.DoubleSide, ...o, uniforms: { ...envUniforms(), ...shared, ...maps, ...uniforms } });

/* ================= meadow ================= */
// The meadow is cut into tiles. Every frame the tiles in view are listed (a few hundred numbers), the shader puts the tufts of each tile in place:
// always the same ones, on the ground, combed by the wind, bent away from person and dog. Three rings of grass: fine near tufts, the same ones simpler, wide far clumps. One ring of flowers.
const TILE = 2.5;
const instanced = (sizes, V, I) => { const g = new THREE.InstancedBufferGeometry(); for (const k in sizes) g.setAttribute(k, new THREE.Float32BufferAttribute(V[k], sizes[k])); g.setIndex(I); return g; };
// One tuft. position = side (-1..1), way along the blade (0..1), part: 0 blade, 1 stalk, 2 ear, 3 flat leaf on the ground; +.25 = vanishes towards the end of the near ring.
// The first `core` blades are the same in the near and the middle ring, so nothing jumps from one to the other
function tuftGeo(blades, core, flat, fine, spread, stalk) {
  const V = { position: [], blade: [], root: [] }, I = [], R = seeded(71), n = () => V.position.length / 3;
  const add = (verts, tris, a, b) => { const o = n(); for (const v of verts) { V.position.push(...v); V.blade.push(...a); V.root.push(...b); } for (const t of tris) I.push(t + o); };
  for (let i = 0; i < 18; i++) {
    const a = (i * .618 + R() * .12) % 1 * 6.283, o = Math.sqrt(R()), r = spread * (.1 + .9 * o), q = a + (R() - .5) * 1.8, lean = .15 + .4 * o + .35 * R(), high = (1.05 - .4 * o) * (.7 + .3 * R()), w = .75 + .5 * R(), shade = R(), k = i < core ? 0 : .25, curved = fine && i < core; if (i >= blades) continue;
    add(curved ? [[-1, 0, k], [1, 0, k], [-1, .5, k], [1, .5, k], [0, 1, k]] : [[-1, 0, k], [1, 0, k], [0, 1, k]], curved ? [0, 1, 2, 1, 3, 2, 2, 3, 4] : [0, 1, 2], [Math.cos(a), Math.sin(a), lean, high], [Math.cos(q) * r, Math.sin(q) * r, w, shade]);
  }
  for (let i = 0; i < flat; i++) { const a = (i * .37 + R() * .1) * 6.283; const q = a + 2, r = spread * .6; add([[-1, 0, 3], [1, 0, 3], [0, 1, 3]], [0, 1, 2], [Math.cos(a), Math.sin(a), 1, .8 + .4 * R()], [Math.cos(q) * r, Math.sin(q) * r, .8 + .4 * R(), R()]); }
  if (stalk) { const S = seeded(5), a = S() * 6.283, d = [Math.cos(a), Math.sin(a), .3, 1], e = [0, 0, 1, .6]; if (fine) add([[-1, 0, 1], [1, 0, 1], [0, 1, 1]], [0, 1, 2], d, e); add([[0, -1, 2], [-1, 0, 2], [1, 0, 2], [0, 1, 2]], [0, 1, 2, 1, 3, 2], d, e); }
  return instanced({ position: 3, blade: 4, root: 4 }, V, I);
}
// the same start for grass and flowers: where a plant stands and what grows there
const PLACE_V = /* glsl */`#include <common>
${LEAF}
attribute vec4 seed;    // place in the tile (x, z), rank 0..1 (the last ones vanish first in the distance), chance
attribute vec4 tile;    // corner (x, z), shift of the pattern
uniform float uTile; uniform vec4 uRing, uThin; varying vec3 vCol;
vec3 hash( vec2 p ) { vec3 q = fract( vec3( p.xyx ) * vec3( .1031, .1030, .0973 ) ); q += dot( q, q.yzx + 33.33 ); return fract( ( q.xxy + q.yzz ) * q.zyx ); }
// person and dog are never hidden: everything stays below the line from the eye to their feet, and low right in front of the eye
float roomFor( vec2 p, float eye ) {
  float look = clamp( ( uEye.y - E_YOU.y ) / max( distance( uEye.xz, E_YOU.xz ), .1 ), .16, .7 );
  return min( min( .05 + look * max( distance( p, E_YOU.xz ) - .18, 0. ), .04 + look * max( distance( p, E_DOG.xz ) - .3, 0. ) ), .2 * max( eye - .7, 0. ) );
}
vec2 pressed( vec2 p ) { vec2 a = p - E_YOU.xz, b = p - E_DOG.xz; float d = length( a ), e = length( b ); return a / max( d, .05 ) * smoothstep( E_YOUR + .5, .1, d ) + b / max( e, .05 ) * smoothstep( E_DOGR + .4, .1, e ); }`;
// flowers stand in drifts: poppies here, daisies there, a few strangers in between
const DRIFT = /* glsl */`${GLSL_BLOOMS}
int drift( vec2 p, float q ) { if ( blooms( p, 0. ) > .1 ) { float n = texture2D( uNoise, p * .052 + .3 ).g + ( q - .5 ) * .22; return q > .96 ? 2 : n < .49 ? 3 : n < .61 ? 0 : 1; } float n = texture2D( uNoise, p * .017 + .3 ).g; return q > .8 ? int( mod( q * 19.9, 3.99 ) ) : n < .47 ? 3 : n < .55 ? 0 : n < .6 ? 1 : 2; }`;
const GRASS_V = /* glsl */`${PLACE_V}
attribute vec4 blade;   // where it leans to (x, z), how far, height
attribute vec4 root;    // where it stands in the tuft (x, z), width, shade
uniform float uFar; uniform vec3 uTip[ 3 ], uRoot[ 3 ], uFlower[ 4 ];
${DRIFT}
void main() {
  vec2 p = tile.xy + uTile * fract( seed.xy + tile.zw ); vec3 r = hash( floor( p * 37. ) ); p += ( r.xy - .5 ) * .16 * uTile / 2.5; vec4 m = texture2D( uMeadow, mapUv( p ) );
  float dune = step( m.r, m.b ), here = seed.w, amount = m.r, part = floor( position.z ), extra = step( .1, fract( position.z ) ), t = position.y;
  // it grows in round clumps, each with its own height and colour. Where the soil is good they close to a meadow, dune grass stands in single thick ones
  float cell = dune > .5 ? 1.9 : .8; vec2 id = floor( p / cell ), o = fract( p / cell ) * 2. - 1.; vec3 q = hash( id + 31. ); o *= max( abs( o.x ), abs( o.y ) ) / max( length( o ), 1e-3 );
  if ( dune > .5 ) { p = ( id + .3 + .4 * q.xy + o * .15 ) * cell; here = q.z * 1.2; amount = m.b; }
  else if ( uFar < .5 ) { float loose = .17 + .2 * smoothstep( .35, 1.2, amount + q.z * .5 - .2 ); p = ( id + .3 + .4 * q.xy + o * loose ) * cell; here = mix( here, q.y, mix( .94, .55, smoothstep( .15, .65, amount ) ) ); }   // on poor soil whole clumps are missing, not single blades
  else o = vec2( 0. );
  vec4 g = texture2D( uGround, mapUv( p ) ); vec3 foot = vec3( p.x, g.x, p.y ); float far = distance( p, uEye.xz ), eye = distance( foot, uEye );

  // how big: thinner in the distance (the rest gets wider), nothing at the rim of the ring, nothing on steep rock
  float thin = smoothstep( uThin.x, uThin.y, far ), keep = mix( 1., uThin.z, thin );
  float size = smoothstep( 0., .25, amount - here * .7 ) * smoothstep( uRing.x, uRing.y, far ) * smoothstep( uRing.w, uRing.z, far ) * smoothstep( seed.z - .03, seed.z + .12, keep * 1.12 ) * ( 1. - extra * thin ) * smoothstep( .62, .45, dot( g.yz, g.yz ) ) * ( part > 2.5 ? 1. - dune : 1. );
  float tall = ( dune > .5 ? mix( .6, 1., r.x ) : mix( .28, .54, amount * amount * .75 + r.z * .25 ) * ( .62 + .72 * q.z * q.z + .16 * r.x ) * mix( .42, 1., smoothstep( .05, .5, amount ) ) ) * mix( 1., 1.25, uFar ), wide = root.z * ( dune > .5 ? .0062 : .0052 ) * mix( 1., 2.1, thin ) * mix( 1., 3.4, uFar );
  float green = clamp( m.g + ( q.x - .5 ) * .7 + ( root.w - .5 ) * .45, 0., 1. ), ear = 0., reach = blade.z, high = blade.w;
  vec3 tip = mix( uTip[ 0 ], uTip[ 1 ], green ), low = mix( uRoot[ 0 ], uRoot[ 1 ], green ); if ( dune > .5 ) { tip = uTip[ 2 ]; low = uRoot[ 2 ]; }
  if ( uFar > .5 ) tip = mix( tip, uFlower[ drift( p, q.z ) ], ( .26 * smoothstep( .15, .6, m.a ) * step( .6, r.y ) + .2 * blooms( p, 0. ) * step( .55, r.y ) ) * ( 1. - .5 * smoothstep( 35., 80., far ) ) );      // a far drift is a shimmer of its colour
  float mat = part > 2.5 ? smoothstep( 9., 18., far ) : 0., lie = part > 2.5 ? smoothstep( 5., 9., far ) : 0.;   // ground leaves: slim near the eye, further away broad mats that cover the soil
  if ( part > 2.5 ) { reach = 1.; high *= mix( .5, 1., mat ); wide = mix( wide * 2.2, .075 * root.z, mat ); low = mix( low, tip, .25 ); tip = mix( low, tip, .5 - .25 * mat ); }
  else if ( part > .5 ) { size *= step( mix( .5, .93, green ) - .4 * smoothstep( .5, .62, texture2D( uNoise, p * .023 + .6 ).r ), r.z ) * ( 1. - dune ); high = 1.5; low = tip; wide *= .7; if ( part > 1.5 ) { ear = 1.; t = 1.; wide = .0085; tip = low = mix( uTip[ 0 ] * 1.15, tip, smoothstep( 9., 26., far ) ); } }   // some dry tufts carry an ear

  // the blade: a curve from the root to the tip that keeps its length when the wind pushes it down. Neighbours lean the same way, as if combed
  float full = min( tall * high * size * ( 1.08 - .34 * dot( o, o ) ), roomFor( p, eye ) * 1.25 ); vec3 wind = windAt( p, seed.w + root.w * .3 ); vec2 comb = ( texture2D( uNoise, p * .037 ).rg - vec2( .5, .57 ) ) * 1.7 + vec2( E_WINDX, E_WINDZ ) * .2, low2 = vec2( part > 2.5 ? .15 : 1. );
  vec2 lean = ( blade.xy * reach * mix( 1., .72, low2.x ) + ( comb * .55 + wind.xy * 1.15 ) * low2 + pressed( p ) * 1.3 + o * .32 ) * full; float side = length( lean ), most = 1.05 * full; lean *= min( 1., most / max( side, 1e-4 ) ); side = min( side, most );
  float h = full * sqrt( max( 1. - side * side / max( full * full, 1e-5 ) * .85, .06 ) ) * ( 1. - .9 * lie ), curve = mix( mix( t, t * t, .66 ), t, thin );
  vec2 spot = root.xy * ( dune > .5 ? 1.2 : 1. ) * ( .5 + .5 * size ), off = spot + lean * curve; foot.xz += spot; foot.y -= dot( g.yz, off ) / max( sqrt( max( 1. - dot( g.yz, g.yz ), 0. ) ), .4 ) + .015;
  vec3 at = foot + vec3( lean.x * curve, h * t, lean.y * curve ), way = normalize( vec3( lean.x * ( .4 + 1.2 * t ), h + .001, lean.y * ( .4 + 1.2 * t ) ) ), toEye = normalize( uEye - at );
  float w = max( wide, far * uPx * .6 ) * smoothstep( 0., .3, size ) * min( 1., eye * .3 ) * min( 1., .2 + full * 4. ); if ( t > .3 && t < .7 ) w *= mix( .74, .5, thin ); else if ( t < .1 ) w *= mix( .4, 1., thin );      // near by it comes thin out of the ground, not with a cut end.   // never thinner than a pixel
  at += normalize( mix( normalize( cross( way, toEye ) ), normalize( cross( way, vec3( g.y, 1., g.z ) ) ), lie ) + vec3( 1e-4, 0., 0. ) ) * position.x * w + way * position.y * ear * max( w, .011 ) * 2.6; at.y += .04 * lie;

  // light: the low sun reaches the tips, sky light the upper half, and against the sun the blades glow
  float sun = sunAt( foot + vec3( 0., .3, 0. ) + uSunD * .15 ), through = max( dot( -toEye, uSunD ), 0. ), up = mix( t, .55, uFar * .5 ); through *= through; vec3 n = normalize( vec3( g.y + blade.x * .3, 1., g.z + blade.y * .3 ) );
  vec3 c = mix( low, tip, up * ( .55 + .45 * up ) ) * ( .74 + .5 * root.w ) * ( .84 + .32 * r.x ) * ( 1. - .3 * E_WET );
  c *= uSunC * sun * mix( part > 2.5 ? .6 : mix( .34, .62, thin ), 1., up ) * ( .62 * max( dot( n, uSunD ), 0. ) + .3 + through * mix( vec3( .95, .9, .72 ), vec3( 1.1, 1.15, .5 ), green ) ) + skyLight( n ) * vec3( .95, 1., .8 ) * mix( mix( .42, .58, thin ), 1.12, up );
  c *= 1. + min( E_WIND * 1.5, 1. ) * mix( .5, 1., up ) * mix( .45, 1., smoothstep( 4., 14., far ) ) * mix( -.15, .95, wind.z * wind.z ); c = mix( c, vec3( dot( c, vec3( .4, .5, .1 ) ) ) * vec3( 1.06, 1., .9 ), .35 * wind.z * wind.z * min( E_WIND, 1. ) );   // the crest of a gust shines: a pale wave that runs over the meadow
  gl_Position = size < .02 ? vec4( 2., 2., 2., 1. ) : projectionMatrix * viewMatrix * vec4( at, 1. ); vCol = envAir( moonEye( c ), at );
}`;
// Between the blades stand photographed tufts on upright cards, in the same clumps: dead stems, seed heads and the fine tangle at the ground that no single blade can show
const TUFT_V = () => /* glsl */`${PLACE_V}
${LEAF_V}
void main() {
  vec2 p = tile.xy + uTile * fract( seed.xy + tile.zw ); vec3 r = hash( floor( p * 37. ) ); vec4 m = texture2D( uMeadow, mapUv( p ) ); float dune = step( m.r, m.b ), here = seed.w, amount = m.r, cell = dune > .5 ? 1.9 : .8;
  vec2 id = floor( p / cell ), o = fract( p / cell ) * 2. - 1.; vec3 q = hash( id + 31. ); o *= max( abs( o.x ), abs( o.y ) ) / max( length( o ), 1e-3 );
  if ( dune > .5 ) { p = ( id + .3 + .4 * q.xy + o * .12 ) * cell; here = q.z * 1.2; amount = m.b; } else { p = ( id + .3 + .4 * q.xy + o * ( .14 + .2 * smoothstep( .35, 1.2, amount + q.z * .5 - .2 ) ) ) * cell; here = mix( here, q.y, mix( .94, .55, smoothstep( .15, .65, amount ) ) ); }
  vec4 g = texture2D( uGround, mapUv( p ) ); vec3 foot = vec3( p.x, g.x, p.y ); float far = distance( p, uEye.xz ), eye = distance( foot, uEye ), thin = smoothstep( uThin.x, uThin.y, far );
  float size = smoothstep( 0., .25, amount - here * .7 ) * smoothstep( uRing.w, uRing.z, far ) * smoothstep( seed.z - .03, seed.z + .12, mix( 1., uThin.z, thin ) * 1.12 ) * smoothstep( .62, .45, dot( g.yz, g.yz ) ) * smoothstep( .5, 1.1, eye );
  float green = clamp( m.g * 1.15 + ( q.x - .5 ) * .8 + ( r.y - .5 ) * .3, 0., 1. ), stalk = step( .93, r.z ) * step( .35, amount ) * ( 1. - dune ), fresh = max( step( .55, green ), dune );
  float tall = ( dune > .5 ? mix( .7, 1.05, r.x ) : mix( .26, .6, amount * amount * .6 + r.x * .4 ) * ( .6 + .7 * q.z * q.z ) * mix( .45, 1., smoothstep( .05, .5, amount ) ) + stalk * .22 ) * size;
  float room = roomFor( p, eye ) * 1.3, high = min( tall, room ), wide = min( tall, high * 1.9 ) * mix( .52, .72, r.y ) * mix( 1., 1.35, thin ) * mix( 1., .5, stalk ), flip = r.x > .5 ? 1. : -1., t = position.y;
  vec3 wind = windAt( p, seed.w ), eyeWay = normalize( uEye - foot ), side = aside( eyeWay ); vec2 lean = wind.xy * .9 + pressed( p ) * 1.2 + ( r.yz - .5 ) * .35 - eyeWay.xz * max( eyeWay.y, 0. ) * .45;   // seen from above it leans back a little, so it never is a thin line
  vec3 up = normalize( vec3( lean.x, 1., lean.y ) ), at = foot + side * position.x * wide + normalize( mix( vec3( 0., 1., 0. ), up, t ) ) * high * t * 1.12, f = normalize( cross( side, up ) ); at.y -= .03 * high + .5 * dot( g.yz, side.xz ) * position.x * wide * ( 1. - t );
  vec2 c = position.xy * vec2( flip, 2. ) - vec2( 0., 1. ); vUv = stalk > .5 ? vec2( .9375 + c.x * .061, ( c.y * .488 + .5 ) * .5 ) : leafUv( c, vec2( fresh > .5 ? .5 : .25, 0. ) );
  gl_Position = size < .03 ? vec4( 2., 2., 2., 1. ) : projectionMatrix * viewMatrix * vec4( at, 1. );
  float sun = sunAt( foot + vec3( 0., .3, 0. ) + uSunD * .15 ); vec3 tint = mix( vec3( .95, 1., 1. ), vec3( .84, .84, .76 ), green * ( 1. - dune ) ) * mix( vec3( 1. ), vec3( .74, .92, 1.45 ), fresh ) * ( .84 + .32 * r.z ) * ( 1. + .5 * wind.z * wind.z * min( E_WIND * 1.5, 1. ) );
  shade( at, side * flip, up, f, normalize( vec3( g.y, 1., g.z ) + side * position.x * .35 + f * .3 ), sun * mix( .42, 1., t ), mix( .45, 1.05, t ), tint, vec3( .2 ) );
}`;
const GRASS_F = /* glsl */`#include <common>
varying vec3 vCol; void main() { gl_FragColor = vec4( vCol, 1. );
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;
// Flowers in small groups: daisies, crown daisies, wild lavender blue and poppies. position = point of the blossom (0, 0 in the middle), part: 0 stem, 1 leaf, 2 blossom
// petals: 10 near by. The crowd of a spring meadow makes do with 8 and without the leaf at the foot
function flowerGeo(petals = 10) {
  const P = [-1, 0, 0, 1, 0, 0, 0, 1, 0, -1, 0, 1, 1, 0, 1, 0, 1, 1, 0, 0, 2], I = petals > 8 ? [0, 1, 2, 3, 4, 5] : [0, 1, 2], a = 6.283 / petals;
  for (let i = 0; i < petals; i++) { P.push(Math.sin(i * a), Math.cos(i * a), i % 2 ? 2 : 2.25); I.push(6, 7 + i, 7 + (i + 1) % petals); }
  return instanced({ position: 3 }, { position: P }, I);
}
const FLOWER_V = /* glsl */`${PLACE_V}
uniform vec3 uFlower[ 4 ], uHeart[ 4 ], uRoot[ 3 ], uTip[ 3 ];
${DRIFT}
void main() {
  vec2 p = tile.xy + uTile * fract( seed.xy + tile.zw ); vec3 r = hash( floor( p * 41. ) ), h = hash( floor( p / 1.3 ) + 7. ); p = mix( p, ( floor( p / 1.3 ) + .25 + .5 * h.xy ) * 1.3, .45 );
  vec4 m = texture2D( uMeadow, mapUv( p ) ), g = texture2D( uGround, mapUv( p ) ); vec3 foot = vec3( p.x, g.x - .02, p.y ); float far = distance( p, uEye.xz ), eye = distance( foot, uEye ), part = floor( position.z ), t = part > .5 ? 1. : position.y;
  float rich = blooms( p, 0. ), size = smoothstep( .0, .2, m.a * mix( smoothstep( .15, .5, m.r ), smoothstep( .01, .12, m.r ), rich ) * ( 1. - step( m.r, m.b ) ) - seed.w * .85 ) * smoothstep( uRing.w, uRing.z, far ) * step( .4 * smoothstep( 20., 34., far ), r.z ); int kind = drift( p, h.z * .8 + r.z * .2 );
  float poppy = float( kind == 3 ), full = min( mix( .22, .42, r.x ) * ( 1. + .4 * rich ) * size, roomFor( p, eye ) * 1.1 ), wide = mix( .02, .029, r.y ) * ( 1. + .45 * poppy ) * ( 1. + .2 * rich ) * smoothstep( 0., .3, size ) * ( 1. + .5 * smoothstep( 8., 18., far ) + .3 * smoothstep( 18., 38., far ) ); vec3 wind = windAt( p, seed.w );
  vec2 lean = ( ( r.yz - .5 ) * .5 + wind.xy * 1.1 + pressed( p ) ) * full; float up = full * sqrt( max( 1. - dot( lean, lean ) / max( full * full, 1e-5 ) * .8, .1 ) );
  vec3 top = foot + vec3( lean.x, up, lean.y ), at = mix( foot, top, t ), way = normalize( top - foot + vec3( 0., 1e-4, 0. ) ), toEye = normalize( uEye - at ), side = normalize( cross( way, toEye ) ), n = vec3( 0., 1., 0. ), c;
  if ( part < .5 ) { at += side * position.x * max( .004, far * uPx * .5 ); c = mix( uRoot[ 1 ], uTip[ 1 ], t * .7 ); }
  else if ( part < 1.5 ) { at = foot + vec3( ( r.x - .5 ) * position.y, .5 * position.y, ( r.z - .5 ) * position.y ) * full + side * position.x * .012 * ( 1. - position.y ); c = mix( uRoot[ 1 ], uTip[ 1 ], position.y ); }
  else {   // looks up, a little to the sun and to the eye, so its petals can be seen
    n = normalize( way * .8 + toEye * .5 + uSunD * .25 ); vec3 q = normalize( cross( n, vec3( sin( r.x * 6. ), .1, cos( r.x * 6. ) ) ) ), o = cross( n, q ); float mid = step( dot( position.xy, position.xy ), .01 ), notch = mix( mix( .52, .86, poppy ), 1., step( 2.1, position.z ) );
    at += ( q * position.x + o * position.y ) * wide * notch + n * wide * ( mid * -.35 + .1 ); c = mix( uFlower[ kind ] * mix( .7, 1., step( 2.1, position.z ) ), uHeart[ kind ], mid ) * ( .85 + .3 * r.y ); c = mix( c, uTip[ 1 ], .45 * smoothstep( 16., 36., far ) );      // from some way off the green between the petals mixes in
  }
  float sun = sunAt( foot + vec3( 0., .35, 0. ) + uSunD * .15 ), back = max( dot( -toEye, uSunD ), 0. ); c *= uSunC * sun * ( .6 * max( dot( n, uSunD ), 0. ) + .35 + .8 * back * back ) * mix( .5, 1., t ) + skyLight( n ) * mix( .4, .72, t );
  gl_Position = size < .02 ? vec4( 2., 2., 2., 1. ) : projectionMatrix * viewMatrix * vec4( at, 1. ); vCol = envAir( moonEye( c ), at );
}`;
function buildMeadow(world, camera, maps, view, later) {
  const R = seeded(29), rings = [], v = new THREE.Vector3(), colour = l => ({ value: l.map(c => lin(c)) });
  const colours = { uTip: colour(['#cdb98a', '#8f9456', '#b9b18a']), uRoot: colour(['#77643f', '#565836', '#6f684a']), uFlower: colour(['#e6e0d2', '#d8a62e', '#8b80b4', '#b93420']), uHeart: colour(['#e0a020', '#b86a10', '#e8d9a0', '#1c0f10']) };
  // tile: size, per: tufts in a tile (low, med, high), max: tiles in the list
  const ring = (o, geo, vertexShader = GRASS_V, leaves = null) => {
    o.max = Math.ceil(o.max * 1.8); const list = new THREE.InstancedBufferAttribute(new Float32Array(o.max * 4), 4);      // room for the longer rings of "Max"
    geo.instanceCount = 0;
    const mat = leafMaterial({ vertexShader, fragmentShader: leaves ? LEAF_F : GRASS_F }, { ...colours, ...leaves, ...(leaves ? { uFull: { value: .05 } } : {}), uTile: { value: o.tile }, uFar: { value: o.far ? 1 : 0 }, uRing: { value: new THREE.Vector4() }, uThin: { value: new THREE.Vector4() } }, maps);
    const mesh = new THREE.Mesh(geo, mat); mesh.frustumCulled = false; mesh.onBeforeRender = bindShadow; mesh.renderOrder = leaves ? 0 : -1; if (leaves) twigs().mats.push(mat); world.add(mesh); const r = { ...o, geo, mesh, list, ring: mat.uniforms.uRing.value, thin: mat.uniforms.uThin.value, count: 0, many: 0, range: { start: 0, count: 0 } }; rings.push(r); return r;
  };
  const A = ring({ tile: TILE, per: [32, 54, 66], max: 30 }, tuftGeo(17, 7, 2, true, .24, true)), B = ring({ tile: TILE, per: [20, 32, 40], max: 120 }, tuftGeo(7, 7, 2, false, .24, true)), C = ring({ tile: 10, per: [44, 84, 140], max: 44, far: true }, tuftGeo(7, 7, 2, false, .8, false)), F = ring({ tile: TILE, per: [12, 18, 24], max: 70 }, flowerGeo(), FLOWER_V), G = ring({ tile: TILE, per: [56, 96, 140], max: 60 }, flowerGeo(8), FLOWER_V),
    T = ring({ tile: TILE, per: [9, 17, 24], max: 150 }, instanced({ position: 3 }, { position: [-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0] }, [0, 1, 2, 0, 2, 3]), TUFT_V(), twigs().set);
  GFX.on((level, max) => { for (const r of rings) { const n = r.many = Math.round(r.per[level] * (max ? 1.35 : 1)), seed = new Uint16Array(r.max * n * 4), one = []; for (let k = 0; k < n; k++) one.push((k * .7548776662 + .5) % 1, (k * .569840291 + .5) % 1, k / n, R());
    for (let i = 0; i < seed.length; i++) seed[i] = one[i % one.length] * 65535; r.geo.dispose(); r.geo.setAttribute('seed', new THREE.InstancedBufferAttribute(seed, 4, true)); r.list = new THREE.InstancedBufferAttribute(r.list.array, 4, false, n); r.list.setUsage(THREE.DynamicDrawUsage); r.geo.setAttribute('tile', r.list); delete r.geo._maxInstanceCount; } });
  // which tiles have anything growing on them
  const flags = (size, test) => {
    const nx = Math.ceil(AW / size), nz = Math.ceil(AD / size), f = new Uint8Array(nx * nz), M = MAP.meadow, tile = (a, n) => Math.min(n - 1, Math.floor(a / size));
    for (let z = 0; z < AD; z++) for (let x = 0; x < AW; x++) { const i = (z * AW + x) * 4; if (test(M[i], M[i + 2], M[i + 3])) f[tile(z, nz) * nx + tile(x, nx)] = f[tile(z + .9, nz) * nx + tile(x + .9, nx)] = 1; }
    return { f, nx, nz };
  };
  const grass = (m, d) => m > 12 || d > 40; let near, wide, blossom; later.push(() => { near = flags(TILE, grass); wide = flags(10, grass); blossom = flags(TILE, (m, d, f) => m > 40 && f > 12); });
  const rich = new Set(); for (const [x, z, w, d] of BLOOMS) for (let i = Math.floor((x - w * 1.3 - AREA.x0) / TILE); i <= (x + w * 1.3 - AREA.x0) / TILE; i++) for (let j = Math.floor((z - d * 1.3 - AREA.z0) / TILE); j <= (z + d * 1.3 - AREA.z0) / TILE; j++) rich.add(j * Math.ceil(AW / TILE) + i);      // tiles of the spring meadows
  // offsets of the tiles around the camera, nearest first
  const around = (size, far) => { const l = [], n = Math.ceil(far / size); for (let i = -n; i <= n; i++) for (let j = -n; j <= n; j++) { const d = Math.hypot(i, j) * size; if (d < far + size) l.push([i, j, d]); } return l.sort((a, b) => a[2] - b[2]); };
  const nearTiles = around(TILE, 46), farTiles = around(10, 122);
  const put = (r, i, j) => { if (r.count >= r.max) return false; const a = r.list.array, o = r.count++ * 4; a[o] = AREA.x0 + i * r.tile; a[o + 1] = AREA.z0 + j * r.tile; a[o + 2] = ((i * 127.1 + j * 311.7) * .013) % 1; a[o + 3] = ((i * 269.5 + j * 183.3) * .017) % 1; return true; };
  const seen = (i, j, size, r) => { const x = AREA.x0 + (i + .5) * size, z = AREA.z0 + (j + .5) * size; v.set(x, MAP.height(x, z), z); for (let k = 0; k < 4; k++) if (view.planes[k].distanceToPoint(v) < -r) return false; return true; };
  every(() => {
    if (!near) return;
    // the wider the view, the shorter the rings, so the number of tufts stays about the same
    const half = Math.atan(Math.tan(camera.fov * Math.PI / 360) * camera.aspect), k = Math.min(1.15, Math.max(.62, Math.sqrt(.34 / half))) * (GFX.max ? 1.3 : 1), r0 = 9 * k, r1 = 26 * k, r2 = 80 * k, r3 = 21 * k;
    A.ring.set(-2, -1, 900, 1000); A.thin.set(r0 * .35, r0 - 1.9, B.many / A.many, 0); B.ring.set(-2, -1, r1 - 9, r1 - 1.5); B.thin.copy(A.thin).setZ(1); T.ring.set(-2, -1, r1 - 7, r1); T.thin.set(r0, r1 - 4, .6, 0); C.ring.set(r1 - 13, r1 - 6, r2 - 24, r2 - 5); C.thin.set(r1, r2, .5, 0); F.ring.set(-2, -1, r3 - 6, r3 - 1); G.ring.set(-2, -1, Math.min(39, 33 * k), Math.min(45, 39 * k));
    const cx = camera.position.x - AREA.x0, cz = camera.position.z - AREA.z0, nx = Math.floor(cx / TILE), nz = Math.floor(cz / TILE), fx = Math.floor(cx / 10), fz = Math.floor(cz / 10);
    for (const r of rings) r.count = 0;
    for (const [i, j] of nearTiles) {
      const a = nx + i, b = nz + j, o = b * near.nx + a; if (a < 0 || b < 0 || a >= near.nx || b >= near.nz || !near.f[o]) continue;
      const d = Math.hypot((a + .5) * TILE - cx, (b + .5) * TILE - cz); if (d > 40 * k || d > r1 + 1 && !rich.has(o) || !seen(a, b, TILE, 2.1)) continue; if (rich.has(o)) put(G, a, b); if (d > r1 + 1) continue; put(d < r0 ? A : B, a, b); put(T, a, b); if (d < r3 + 1 && blossom.f[o]) put(F, a, b);
    }
    for (const [i, j, d] of farTiles) { if (d < r1 - 28 || d > r2 + 6) continue; const a = fx + i, b = fz + j; if (a < 0 || b < 0 || a >= wide.nx || b >= wide.nz || !wide.f[b * wide.nx + a] || !seen(a, b, 10, 10)) continue; if (!put(C, a, b)) break; }
    for (const r of rings) { r.geo.instanceCount = r.count * r.many; r.mesh.visible = r.count > 0; r.range.count = Math.max(4, r.count * 4); r.list.updateRanges.length = 0; r.list.updateRanges.push(r.range); r.list.needsUpdate = true; }
  });
}

/* ================= bushes and pines ================= */
// Leaves are photographed plants on cards that turn to the eye (in the shadow pass: to the sun): whole twigs, whose foot points into the plant and whose tips point out of it, so a crown has a ragged, airy rim.
// gx_flora_cards holds colour and outline, gx_flora_relief how every leaf is turned (r, g) and what it is (b: 0 wood, .5 leaf, 1 flower). So each leaf catches the light by itself, and against the sun it glows.
const LEAF_V = /* glsl */`
varying vec2 vUv;
#ifndef SHADOW
varying vec3 vSun, vSky, vLow, vTint, vBloom, vL, vH, vUp, vAir;
// at: point, s, u, f: right, up and front of the card, n: which way this part of the plant looks, sun: 0 in the shadow .. 1, open: how much sky it sees, tint: colour of the leaves, bloom: of the flowers
void shade( vec3 at, vec3 s, vec3 u, vec3 f, vec3 n, float sun, float open, vec3 tint, vec3 bloom ) {
  vec3 sky = uSkyC + uFillC * max( dot( n, uFillD ), 0. ); sky = mix( sky, vec3( dot( sky, vec3( .3, .55, .15 ) ) ) * vec3( 1.02, 1., .92 ), .5 );   // light that has come through other leaves has lost its blue
  vec3 air = envAir( vec3( 0. ), at ), t = envAir( vec3( 1. ), at ) - air; t *= 1. - .22 * E_WET;   // the air is a straight line in the colour
  vSun = uSunC * sun * t; vSky = sky * open * t; vLow = uEarthC * ( .35 + .65 * open ) * t; vAir = air; vTint = tint; vBloom = bloom;
  vL = vec3( dot( uSunD, s ), dot( uSunD, u ), dot( uSunD, f ) ); vH = vec3( dot( n, s ), dot( n, u ), dot( n, f ) ); vUp = vec3( s.y, u.y, f.y );
}
#endif
// nothing leafy between the eye and the person: 0 on the line of sight .. 1 free
float clearView( vec3 c, float r ) {
  #ifdef SHADOW
    return 1.;
  #else
    vec3 a = E_YOU + vec3( 0., 1.1, 0. ) - uEye; float l = max( length( a ), .1 ); a /= l; float t = clamp( dot( c - uEye, a ), 0., min( l, 16. ) ); return smoothstep( r * .7 + .2, r * 1.3 + 1.1, distance( c, uEye + a * t ) );
  #endif
}
vec3 toLight( vec3 c ) {
  #ifdef SHADOW
    return uSunD;
  #else
    return normalize( uEye - c );
  #endif
}
vec2 leafUv( vec2 corner, vec2 cell ) { return cell + ( corner * .488 + .5 ) * vec2( .25, .5 ); }   // one of eight pictures
vec3 aside( vec3 f ) { return normalize( vec3( f.z, 0., -f.x ) + vec3( 1e-4, 0., 0. ) ); }`;
const LEAF_F = /* glsl */`#include <common>
#include <packing>
uniform sampler2D uLeaf; uniform float uSoft, uFull; varying vec2 vUv;
#ifndef SHADOW
uniform sampler2D uRelief; uniform float uShine; varying vec3 vSun, vSky, vLow, vTint, vBloom, vL, vH, vUp, vAir;${GLSL_SEE}
#endif
void main() {
  vec4 s = texture2D( uLeaf, vUv ); vec2 d = fwidth( vUv ) * vec2( 2048., 1024. ); float small = log2( max( max( d.x, d.y ), 1. ) ), a = s.a * ( 1. + uFull * small );   // small pictures in the distance would get too thin
  #ifdef SHADOW
    if ( a < .4 ) discard; gl_FragColor = packDepthToRGBA( gl_FragCoord.z );
  #else
    if ( a < mix( .45, .04, uSoft ) || hides( 1. ) || tooNear() ) discard;
    vec3 m = texture2D( uRelief, vUv ).rgb, n = normalize( vec3( m.xy * 2. - 1., .35 ) + vH * 1.1 ); float leaf = smoothstep( .15, .4, m.b ), flower = smoothstep( .62, .85, m.b );
    vec3 c = mix( s.rgb * mix( vec3( 1.15 ), vTint * 1.4, leaf ), vBloom, flower ); float face = dot( n, vL ), eye = max( - vL.z, 0. );
    // light from the front, light that comes through the leaf (yellower, strongest when one looks into the sun), sky from above, ground from below, and the wax on the leaf
    vec3 through = c * ( .3 + c * vec3( 2.6, 2.5, .6 ) ) * leaf * ( max( - face, 0. ) * .55 + .12 + 1.15 * eye * eye * eye );
    vec3 col = vSun * ( c * max( face, 0. ) * .92 + through ) + c * mix( vLow, vSky, clamp( dot( n, vUp ) * .5 + .5, 0., 1. ) ) * 1.35;
    vec3 h = normalize( vL + vec3( 0., 0., 1.02 ) ); float w = max( dot( n, h ), 0. ); w *= w; w *= w; w *= w; w *= w; w *= w; col += ( vSun * w * .07 + vSky * .02 ) * uShine * leaf;
    if ( E_NIGHT > 0. ) col = mix( col, dot( col, vec3( .3, .55, .15 ) ) * vec3( .78, 1., 1.3 ), .65 * E_NIGHT );
    gl_FragColor = vec4( col + vAir, mix( 1., clamp( ( a - .45 ) / max( fwidth( a ), .001 ) + .5, 0., 1. ), uSoft ) );
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
  #endif
}`;

export { LEAF, LEAF_V, LEAF_F, leafMaterial, twigs, bindShadow };      // for plants that somebody plants by hand: gfx/orchard.js

// Five kinds of bushes from one list of cards, so all of them are one draw call. A card is [x, y, z, radius] in a plant of size 1.
// The first two kinds are domes, the others are stems with flowers that spread from the root. cell: picture, light: tint of its leaves (1 = as photographed)
const CARDS = 20, ring = (n, y, r, rad, turn = 0) => Array.from({ length: n }, (_, i) => new THREE.Vector4(Math.cos((i + turn) / n * 6.283 + turn) * r, y + .05 * Math.sin(i * 2.4 + turn), Math.sin((i + turn) / n * 6.283 + turn) * r, rad * (1 + .12 * Math.sin(i * 3.7 + turn))));
const KINDS = [
  { cards: [...ring(7, .24, .34, .3), ...ring(6, .48, .27, .29, .5), ...ring(4, .72, .16, .26, .2), ...ring(3, .92, .06, .22)], cell: [.25, .5], light: [.62, .62, .72], bloom: [.1, .06, .03] },        // sabina, a juniper
  { cards: [...ring(8, .2, .46, .34), ...ring(6, .42, .33, .34, .5), ...ring(4, .6, .18, .32, .3), ...ring(2, .72, .06, .3)], cell: [.5, .5], light: [.72, .8, .72], bloom: [.1, .06, .03] },         // mastic
  { cards: [...ring(8, .5, .5, .9), ...ring(6, .74, .3, 1, .5), ...ring(4, .9, .14, 1.05, .3), ...ring(2, 1, .04, 1)], cell: [0, 0], light: [.92, 1., .8], bloom: [.36, .33, .62] },                  // rosemary, pale violet
  { cards: [...ring(8, .3, .6, .74), ...ring(6, .5, .42, .78, .5), ...ring(4, .6, .2, .78, .3), ...ring(2, .66, .06, .74)], cell: [0, 0], light: [1.12, 1.02, .72], bloom: [.5, .27, .42] },          // thyme cushion, dusty pink
  { cards: [...ring(8, .8, .42, 1.05), ...ring(6, 1.02, .28, 1.15, .5), ...ring(4, 1.2, .14, 1.2, .3), ...ring(2, 1.3, .04, 1.2)], cell: [0, 0], light: [.86, .92, .6], bloom: [.72, .5, .05] }     // broom, yellow
];
const BUSH_V = /* glsl */`#include <common>
${LEAF} ${LEAF_V}
attribute vec4 place;   // where it stands (x, y, z), turn
attribute vec4 look;    // size, kind, tint, chance
uniform vec4 uCard[ ${CARDS * KINDS.length} ]; uniform vec3 uLight[ ${KINDS.length} ], uBloom[ ${KINDS.length} ]; uniform vec2 uSwap, uCell[ ${KINDS.length} ];
void main() {
  int kind = int( look.y + .5 ), i = int( position.z + .5 ); vec4 s = uCard[ kind * ${CARDS} + i ]; float size = look.x, turn = place.w, far = distance( place.xz, uEye.xz ), k = smoothstep( uSwap.x, uSwap.y, far ), chance = fract( look.w * 17. + float( i ) * .618 );
  if ( kind < 2 ) { vec3 q = fract( look.w * vec3( 23.7, 41.3, 7.9 ) ); s.xyz *= vec3( .8 + .55 * q.x, .72 + .5 * q.y, .8 + .35 * q.z ); s.x += s.y * ( q.z - .5 ) * .5; s.w *= .74 + .4 * q.z; }   // low and wide, tall, leaning: no two have the same outline
  vec3 p = vec3( s.x * cos( turn ) - s.z * sin( turn ), s.y, s.x * sin( turn ) + s.z * cos( turn ) ); vec3 wind = windAt( place.xz, look.w );
  vec3 mid = place.xyz + vec3( 0., size * .5, 0. ), f = toLight( mid ), side = aside( f ), up, at, n; float open = mix( .5, 1.05, clamp( s.y * 1.15, 0., 1. ) ), root = 1.;
  if ( kind < 2 ) {   // a twig on the hull; in the distance three big ones do the work of all
    // no two have the same outline: some low and wide, some tall, all of them ragged and leaning away from the sea wind
    float own = fract( look.w * 5.31 ); p += ( fract( chance * vec3( 3.1, 5.7, 9.3 ) ) - .5 ) * vec3( .26, .2, .26 ); p *= mix( vec3( 1.22, .74, 1.22 ), vec3( .92, 1.12, .92 ), own ); p.xz += vec2( E_WINDX, E_WINDZ ) * p.y * p.y * ( .08 + .3 * fract( look.w * 11.7 ) );
    float gap = step( .16, fract( chance * 5.3 + look.w ) ), r = s.w * ( .66 + .85 * chance * chance ) * ( i < 3 ? 1. : ( 1. - k ) * gap ); vec3 far3 = i == 0 ? vec3( 0., .44, 0. ) : side * ( i == 1 ? -.36 : .3 ) + vec3( 0., i == 1 ? .3 : .36, 0. ); if ( i < 3 ) { p = mix( p, far3, k ); r = mix( r, i == 0 ? .68 : .46 + .16 * chance, k ); }
    vec3 c = place.xyz + p * size; c.xz += wind.xy * p.y * p.y * size * .22; r *= size; r *= smoothstep( .3, .75, clearView( c, r ) ); vec3 out_ = normalize( p - vec3( 0., .06, 0. ) + vec3( 1e-4 ) ); f = normalize( toLight( c ) + out_ * .3 );
    // the foot of the twig points to the middle of the plant, what faces the eye stands upright. It nods in the wind
    float a = ( chance - .5 ) * .9 + wind.z * E_WIND * .12 * sin( uWind.w + chance * 30. ); up = out_ - f * dot( out_, f ); up += cross( f, aside( f ) ) * mix( .45, 5., k ); up = normalize( up - f * dot( up, f ) + vec3( 0., 1e-4, 0. ) ); side = cross( up, f ); vec3 s0 = side; side = s0 * cos( a ) + up * sin( a ); up = up * cos( a ) - s0 * sin( a );
    float flip = sign( fract( chance * 7.3 ) - .5 ); side *= flip; at = c + ( side * position.x + up * ( position.y + .12 ) * ( kind == 0 ? 1.12 : 1. ) ) * r; n = normalize( out_ * .9 + ( side * position.x + up * position.y ) * .45 + vec3( 0., .12, 0. ) ); vUv = leafUv( position.xy, uCell[ kind ] );
    open *= .74 + .42 * position.y; root = mix( .45, 1.25, position.y * .5 + .5 );   // dark at the stem of a twig, bright at its tips: so one sees the branches of the bush and not a cushion
  } else {   // a fan of stems from the root
    vec3 foot = vec3( p.x * .34, 0., p.z * .34 ), way = normalize( p - foot + vec3( wind.xy * .35, 0. ).xzy ); float l = s.w * ( .78 + .44 * chance ) * size * ( i < 3 ? 1. : 1. - k ), t = position.y * .5 + .5; l *= clearView( mid, size * .5 );
    f = toLight( mid ); side = normalize( cross( way, f ) + vec3( 1e-4, 0., 0. ) ); f = cross( side, way ); up = way; float flip = sign( fract( chance * 7.3 ) - .5 ); side *= flip; at = place.xyz + foot * size + way * l * t + side * position.x * l * mix( .46, .6, k ); n = normalize( way + vec3( 0., .5, 0. ) + side * position.x * .6 );
    vUv = leafUv( position.xy, uCell[ kind ] ); open = mix( .3, 1., t ); root = mix( .35, 1., t ); at.y -= .1 * l;   // dark inside, bright at the tips, the bare stems are in the ground
  }
  at.y -= .03;
  gl_Position = projectionMatrix * viewMatrix * vec4( at, 1. );
  #ifndef SHADOW
    float sun = sunAt( mix( at, mid + ( p - vec3( 0., .5, 0. ) ) * size * .8, .4 ) + uSunD * size * .22 ) * root; vec3 tint = uLight[ kind ] * mix( vec3( .78, .84, .92 ), vec3( 1.32, 1.12, .82 ), look.z ) * ( .86 + .28 * chance );   // some fresh, some dusty and dry
    float blooms = kind < 2 ? 0. : smoothstep( .35, .6, fract( look.w * 7.3 ) ); shade( at, side, up, f, n, sun, open, tint, mix( vec3( .07, .075, .035 ) * tint, uBloom[ kind ], blooms ) );
  #endif
}`;
const BUSH_F = LEAF_F.replace('mix( vec3( 1.15 ), vTint', 'mix( vTint * vTint.b * 1.15, vTint');   // and its wood is as dark as its leaves
function bushGeo(cards) {
  const P = [], I = []; for (let i = 0; i < cards; i++) { P.push(-1, -1, i, 1, -1, i, -1, 1, i, 1, 1, i); I.push(i * 4, i * 4 + 1, i * 4 + 2, i * 4 + 1, i * 4 + 3, i * 4 + 2); }
  const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I); return g;
}

// The pine of the coast: a crooked trunk, a few limbs, and flat pads of needles at their ends. All in a tree of height 1, stretched, turned and bent by the wind in the shader.
// detail: 2 near, 1 shadow, 0 far
function pineGeo(detail, grove) {
  const R = seeded(17), V = { position: [], spot: [], puff: [], hull: [] }, I = [];
  const card = (c, rx, ry, spin, order, n, open, pad) => { const o = V.position.length / 3, l = Math.hypot(...n); for (const [x, y] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) { V.position.push(x, y, 0); V.spot.push(...c, pad); V.puff.push(rx, ry, spin, order); V.hull.push(n[0] / l, n[1] / l, n[2] / l, open); } I.push(o, o + 1, o + 2, o + 1, o + 3, o + 2); };
  const tube = (pts, rad, sides, pad) => { const o = V.position.length / 3, w = sides + 1; pts.forEach((p, i) => { for (let s = 0; s < w; s++) { const a = s / sides * 6.283, x = Math.cos(a), z = Math.sin(a); V.position.push(0, 0, 1); V.spot.push(p[0] + x * rad[i], p[1], p[2] + z * rad[i], pad); V.puff.push(Math.abs(s / sides * 2 - 1), i % 2, 0, 0); V.hull.push(x, .1, z, .55 + .45 * p[1]); } });
    for (let i = 0; i < pts.length - 1; i++) for (let s = 0; s < sides; s++) { const a = o + i * w + s; I.push(a, a + w, a + 1, a + 1, a + w, a + w + 1); } };
  const trunk = grove ? [[0, -.05, 0], [.03, .10, .012], [-.022, .22, .03], [.012, .36, -.012], [0, .62, 0]] : [[0, -.04, 0], [.014, .16, .012], [-.012, .36, .02], [.02, .56, -.012], [.004, .8, 0]], tr = grove ? [.082, .052, .046, .034, .008] : [.036, .025, .02, .014, .006]; if (detail < 2) tube([trunk[0], trunk[2], trunk[4]], [tr[0], tr[2], tr[4]], 3, 0); else { const t = [trunk[0]], r = [tr[0]]; for (let i = 1; i < 5; i++) { t.push(trunk[i - 1].map((v, k) => (v + trunk[i][k]) / 2 + (k === 1 ? 0 : (i % 2 ? .004 : -.004))), trunk[i]); r.push((tr[i - 1] + tr[i]) / 2 - (i === 1 ? .003 : 0), tr[i]); } tube(t, r, 6, 0); }
  // grove: the round, loose crown of the trees people plant, on a short thick trunk that forks low
  const pads = grove ? [[.02, .80, 0, .20, 0], [.17, .70, .13, .19, 6], [-.16, .72, .10, .19, 7], [.02, .70, -.20, .19, 8]] : [[.01, .94, 0, .13, 0], [.1, .85, -.09, .15, 6], [-.11, .83, .05, .15, 7], [.05, .79, .13, .15, 8]], flat = grove ? 1.45 : 1.3;   // an Aleppo pine: no umbrella but a loose, uneven crown over half the height of the tree, with gaps one looks through
  if (grove) for (let k = 0; k < 5; k++) { const a = k * 1.257 + .4, r = .29 + .03 * Math.sin(k * 2.2), y1 = .50 + .05 * Math.sin(k * 3.1), x = Math.cos(a), z = Math.sin(a); pads.push([x * r, y1, z * r, .175, k + 1]); if (detail) tube([[0, .24, 0], [x * r * .55, .36, z * r * .55], [x * r, y1, z * r]], [.034, .022, .008], detail === 2 ? 4 : 3, k + 1); }
  else for (let k = 0; k < 5; k++) { const y0 = .3 + k * .085, a = k * 2.4 + .5, r = .31 - .034 * k + .05 * R(), y1 = y0 + .2 - .02 * k + R() * .06, x = Math.cos(a), z = Math.sin(a); pads.push([x * r, y1 + .02, z * r, .165 - .008 * k, k + 1]); if (detail) tube([[x * .01, y0, z * .01], [x * r * .5, y0 + .1, z * r * .5], [x * r * 1.02, y1, z * r * 1.02]], [.014, .01, .005], detail === 2 ? 4 : 3, k + 1); }
  for (const [x, y, z, r, id] of pads) {   // one card in the middle, a ring around it, two on top; those with order 0 stay in the distance and get bigger
    const Q = seeded(id * 31 + 7), N = 8, turn = () => (Q() - .5) * .7 + (Q() < .5 ? 10 : 0); card([x, y + r * .06, z], r * .95, r * .6 * flat, turn(), 0, [x * 1.6, 1, z * 1.6], .92, id);
    for (let i = 0; i < N; i++) { const a = (i + Q() * .6) / N * 6.283 + id, q = r * (.55 + .42 * Q()), up = (Q() - .58) * r * .42 * flat * flat, rx = r * (.48 + .24 * Q()), ry = r * (.36 + .16 * Q()) * flat, spin = turn(), stay = i % 3 === 0; if (detail < 2 && !stay) continue;
      card([x + Math.cos(a) * q, y + up, z + Math.sin(a) * q], rx, ry, spin, stay ? 0 : 1, [Math.cos(a) * .8 + x * 2.4, .6 + up * 9, Math.sin(a) * .8 + z * 2.4], .56 + up * 5, id); }
    if (detail === 2) for (let i = 0; i < 2; i++) { const a = i * 3.1 + id; card([x + Math.cos(a) * r * .3, y + r * .32, z + Math.sin(a) * r * .3], r * .58, r * .34, turn(), 1, [Math.cos(a) * .4, 1, Math.sin(a) * .4], 1, id); }
  }
  const g = new THREE.InstancedBufferGeometry(); for (const [k, n] of [['position', 3], ['spot', 4], ['puff', 4], ['hull', 4]]) g.setAttribute(k, new THREE.Float32BufferAttribute(V[k], n)); g.setIndex(I); return g;
}
const PINE_V = /* glsl */`#include <common>
${LEAF} ${LEAF_V}
attribute vec4 spot;    // point in the tree, number of the pad
attribute vec4 puff;    // card: half width, half height, turn (+ 10 = mirrored), 1 = only near | wood: place on the bark
attribute vec4 hull;    // which way it looks, how much sky it sees
attribute vec4 place;   // where it stands (x, y, z), turn
attribute vec4 look;    // size, how far the wind has bent it, tint, chance
uniform vec2 uSwap;
#ifdef GROVE
  uniform vec3 uLeafLight[ 7 ], uShape[ 7 ]; uniform vec2 uCell[ 7 ];      // olive, fig, carob, almond, savin, wild olive, tamarisk. Shape: width, height, how loose
#endif
void main() {
  #ifdef GROVE
    int kind = int( look.y + .01 ); float size = look.x, bend = .05 + .09 * fract( look.w * 7.7 ) + fract( look.y + .01 ),
  #elif defined( WOOD )
    float size = look.x, young = step( 1.5, look.y ), bend = look.y - 2. * young,
  #else
    float size = look.x, bend = look.y,
  #endif
    co = cos( place.w ), si = sin( place.w ), chance = fract( look.w * 13.7 + spot.w * .618 ), k = smoothstep( uSwap.x, uSwap.y, distance( place.xz, uEye.xz ) );
  vec3 p = spot.xyz, w = vec3( .5, 0., .866 ), n = vec3( hull.x * co - hull.z * si, hull.y, hull.x * si + hull.z * co ); p.xz = vec2( p.x * co - p.z * si, p.x * si + p.z * co );
  #ifdef GROVE
    p *= mix( vec3( 1. ), uShape[ kind ].xyx, smoothstep( .1, .45, spot.y ) );
    float plume = step( 5.5, look.y );      // a tamarisk is no ball of leaves: long loose plumes of uneven length that hang over at their ends
    if ( spot.w > .5 ) { p.xz *= mix( 1., .55 + 1.05 * fract( chance * 5.7 ), plume ); p.y += plume * ( .4 * fract( chance * 9.1 ) - .8 * dot( p.xz, p.xz ) - .1 ); }
  #endif
  #ifdef WOOD
    if ( spot.y > .4 && spot.w > .5 ) { float y = .1 + ( spot.y - .45 ) / .55 * .92; p = mix( p, vec3( p.x * 1.75 * ( 1.15 - y ), y, p.z * 1.75 * ( 1.15 - y ) ), young ); }      // a young tree is green down to the ground and pointed
  #endif
  #ifndef GROVE
    if ( spot.w > .5 ) p.xz *= ( .74 + .56 * fract( chance * 5.7 ) ) * mix( .86, 1.14, fract( look.w * 5.3 ) );
  #endif
  if ( spot.w > .5 ) p.y += ( chance - .5 ) * .12 * step( .3, p.y );                                                          // no two trees the same
  p += w * ( bend * pow( max( p.y, 0. ), 1.6 ) - min( dot( p, w ), 0. ) * bend * .75 ); p.y *= 1. - .3 * bend;                 // years of wind: bent, and short on the weather side
  vec3 wind = windAt( place.xz, look.w ); p.xz += wind.xy * p.y * p.y * .07;
  vec3 c = place.xyz + p * size, at = c, f, side, up; float have = spot.w < .5 ? 1. : step( .14, chance ), sun = 0., wood = position.z, dim = 1.;
  if ( wood < .5 ) {
    vec2 r = puff.xy * size * ( .82 + .4 * chance ) * ( puff.w > .5 ? 1. - k : 1. + .28 * k ) * have;
    #ifdef GROVE
      r *= uShape[ kind ].z * mix( 1., .72 + .6 * fract( chance * 3.3 ), plume );
    #else
      r.y = r.x * .74;
    #endif
    #ifdef WOOD
      r *= 1. + .5 * young;
    #endif
    r *= clearView( c, r.x ); f = normalize( toLight( c ) + n * .25 ); r.y = mix( r.y, r.x, abs( f.y ) );   // flat from the side, round from below
    // the bough grows out of the pad and up to the light
    #ifdef GROVE
      float lift_ = mix( .55, .12, plume );
    #else
      float lift_ = .55;
    #endif
    float flip = 1. - 2. * step( 5., puff.z ), a = ( puff.z - 5. + 5. * flip ) * .8 + wind.z * E_WIND * .15 * sin( uWind.w + chance * 30. + puff.z ); up = n - f * dot( n, f ); up += cross( f, aside( f ) ) * lift_; up = normalize( up - f * dot( up, f ) + vec3( 0., 1e-4, 0. ) ); side = cross( up, f ); vec3 s0 = side; side = ( s0 * cos( a ) + up * sin( a ) ) * flip; up = up * cos( a ) - s0 * sin( a );
    vec3 o = side * position.x + up * position.y; 
    #ifdef GROVE
      at += side * position.x * r.x * 1.12 + up * ( position.y + .16 ) * mix( r.y, r.x, .45 ) * 1.18;
    #else
      at += side * position.x * r.x * 1.22 + up * ( position.y + .22 ) * mix( r.y, r.x, .12 ) * 1.16;
    #endif
    n = normalize( n * .85 + o * .5 ); dim = .74 + .26 * position.y;
    #ifdef GROVE
      vUv = leafUv( position.xy, uCell[ kind ] );
    #else
      vUv = vec2( .252, .668 ) + position.xy * vec2( .245, .164 );
    #endif
  } else {
    up = normalize( vec3( bend * .5, 1., bend * .8 ) ); f = n; side = normalize( cross( up, f ) );
    #ifdef GROVE
      vUv = vec2( .753 + puff.x * .119, .01 + puff.y * .48 );
    #else
      vUv = vec2( .01 + puff.y * .48, .853 + puff.x * .138 );      // the bark lies in the picture, its upper end to the right
    #endif
  }
  gl_Position = projectionMatrix * viewMatrix * vec4( at, 1. );
  #ifndef SHADOW
    vec3 tint = mix( vec3( .74, .84, .9 ), vec3( 1.22, 1.06, .8 ), look.z ) * ( .85 + .3 * fract( chance * 9.1 + puff.z ) ); sun = sunAt( mix( c, at, .6 * ( 1. - wood ) ) + uSunD * ( wood > .5 ? .25 : size * .07 ) + n * .15 );
    #ifdef GROVE
      if ( wood > .5 ) shade( at, side, up, f, n, sun, hull.w, vec3( 1. ), vec3( .1 ) );
    #else
      if ( wood > .5 ) shade( at, up, -side, f, n, sun, hull.w, vec3( 1. ), vec3( 1.15 ) * mix( vec3( 1. ), vec3( 1.26, 1.3, 1.34 ), smoothstep( .08, .55, spot.y ) ) * mix( .86, 1.14, look.z ) );      // old bark is rusty, the upper trunk silver grey
    #endif
    #ifdef GROVE
      else shade( at, side, up, f, n, sun, hull.w * dim, uLeafLight[ kind ] * tint * mix( vec3( 1. ), vec3( 1.12, 1., 1.05 ), plume * max( position.y, 0. ) ), vec3( .1 ) );
    #else
      else shade( at, side, up, f, n, sun, hull.w * dim, vec3( .70, .77, .72 ) * mix( tint, vec3( dot( tint, vec3( .33 ) ) ), .45 ), vec3( .34 ) );
    #endif
  #endif
}`;

/* ---------- agave and prickly pear ---------- */
// Solid plants with a few hundred triangles, painted per corner. Size 1, turned and placed like the bushes; look.b > 0 lets an agave carry its flower mast.
function solidGeo(build) {
  const P = [], N = [], C = [], I = [], n = new THREE.Vector3(), a = new THREE.Vector3(), b = new THREE.Vector3();
  const add = (p, nn, colour, k = 1, mast = 0) => { const c = lin(colour, k); P.push(...p); N.push(...nn); C.push(c.r, c.g, c.b, mast); return P.length / 3 - 1; };
  build({ add, tri: (...i) => I.push(...i), normal: (p, q, r) => n.crossVectors(a.fromArray(q).sub(b.fromArray(p)), new THREE.Vector3(...r).sub(b)).normalize().toArray() });
  const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('paint', new THREE.Float32BufferAttribute(C, 4)); g.setIndex(I); return g;
}
const agaveGeo = () => solidGeo(({ add, tri }) => {
  const R = seeded(61);
  for (let i = 0; i < 18; i++) {   // leaves like gutters: old ones lie low, young ones stand upright in the middle
    const u = i / 17, a = i * 2.4 + R() * .3, tilt = 1.32 - 1.12 * u, l = .82 + .28 * R() - .18 * u, w = .1 * (1 - .35 * u), ca = Math.cos(a), sa = Math.sin(a), rows = [];
    for (const t of [0, .3, .68, 1]) {
      const b = tilt + (.3 - .12 * u) * (t - .4), r = .05 + Math.sin(b) * l * t, y = .02 + Math.cos(b) * l * t, s = w * [.75, 1, .72, 0][rows.length], out = [ca * Math.cos(b), Math.sin(b), sa * Math.cos(b)].map((v, k) => k === 1 ? v : -v), k = .62 + .5 * t;
      const at = (q, up) => [ca * r - sa * q + out[0] * up, y + out[1] * up, sa * r + ca * q + out[2] * up], n = q => [out[0] - sa * q, out[1], out[2] + ca * q];
      rows.push(t < 1 ? [add(at(-s, s * .45), n(.75), '#93a392', k), add(at(0, 0), n(0), '#64786f', k), add(at(s, s * .45), n(-.75), '#93a392', k)] : [add(at(0, 0), n(0), '#7a6650')]);
    }
    for (let k = 0; k < 2; k++) for (let j = 0; j < 2; j++) { const p = rows[k], q = rows[k + 1]; tri(p[j], p[j + 1], q[j], p[j + 1], q[j + 1], q[j]); }
    tri(rows[2][0], rows[2][1], rows[3][0], rows[2][1], rows[2][2], rows[3][0]);
  }
  const H = 4.6; let last = null;   // the mast: a pole with arms that carry cushions of blossom and get smaller towards the top
  for (const [t, r] of [[0, .05], [.5, .035], [1, .012]]) { const row = [0, 1, 2, 3].map(s => { const a = s * 1.571; return add([Math.cos(a) * r, .1 + t * H, Math.sin(a) * r], [Math.cos(a), 0, Math.sin(a)], '#7d7352', .7 + .3 * t, 1); }); if (last) row.forEach((v, s) => { const m = (s + 1) % 4; tri(last[s], last[m], v, last[m], row[m], v); }); last = row; }
  for (let i = 0; i < 15; i++) {
    const t = .55 + i * .0312, a = i * 2.4, o = 1.2 * (1.03 - t) + .05, w = .07 + .32 * (1.03 - t), y = .1 + t * H, x = Math.cos(a), z = Math.sin(a), c = [x * o, y + .14 + o * .2, z * o];
    tri(add([0, y - .05, 0], [0, 1, 0], '#73694a', .8, 1), add([0, y + .03, 0], [0, 1, 0], '#73694a', .8, 1), add(c, [0, 1, 0], '#73694a', .8, 1));
    // plates of upright blossoms, two or three to an arm: small fans that spread from one point, green below, yellow along their upper rim
    for (let k = 0, n = i < 7 ? 3 : 2; k < n; k++) { const b = k / n * 6.283 + a + .5, v = w * (.86 + .2 * R()), p = [c[0] + Math.cos(b) * w * .52, c[1] + (k ? -.02 : .08) * w, c[2] + Math.sin(b) * w * .52], foot = add([p[0], p[1] - v * .30, p[2]], [0, .3, 0], '#4d5a33', .8, 1);
      for (let q = 0; q < 11; q++) { const e = Math.sqrt((q + .5) / 11), h = q * 2.4 + b, x = Math.cos(h) * e, z = Math.sin(h) * e, m = [p[0] + x * v * .72, p[1] + v * (.34 - .26 * e * e + .10 * R()), p[2] + z * v * .72], r = h + 1.2 + R() * .8, u = [Math.cos(r) * v * .26, (R() - .5) * v * .16, Math.sin(r) * v * .26], g = .86 + .26 * R();
        tri(foot, add(m.map((d, t) => d - u[t]), [x * .8, .8, z * .8], '#d2bb5c', g, 1), add(m.map((d, t) => d + u[t]), [x * .8, .8, z * .8], '#a39d4c', g, 1)); } }
  }
});
const pearGeo = () => solidGeo(({ add, tri }) => {
  const R = seeded(47), sub = (v, k) => v.map(x => x * k), plus = (...l) => [0, 1, 2].map(i => l.reduce((s, v) => s + v[i], 0)), unit = v => sub(v, 1 / Math.hypot(...v)), cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const pad = (foot, up, face, h, depth) => {   // an oval slice, thick in the middle, from which the next ones grow
    const side = unit(cross(up, face)), f = cross(side, up), c = plus(foot, sub(up, h * .5)), k = .72 + .14 * depth, front = add(plus(c, sub(f, h * .1)), f, '#5b6a48', k), back = add(plus(c, sub(f, -h * .1)), sub(f, -1), '#5b6a48', k), rim = [];
    for (let s = 0; s < 9; s++) { const a = s / 9 * 6.283, x = Math.sin(a) * h * .36, y = -Math.cos(a) * h * .52; rim.push(add(plus(c, sub(side, x * (1 + .12 * y / h)), sub(up, y)), unit(plus(sub(side, Math.sin(a)), sub(up, -Math.cos(a)))), '#717d5a', k * (.8 + .25 * (y / h + .5)))); }
    rim.forEach((v, s) => { const m = rim[(s + 1) % 9]; tri(front, v, m, back, m, v); });
    const spots = [-.62, .1, .66]; if (depth < 3) for (const q of spots) { if (depth && R() < .34) continue; const a = q + (R() - .5) * .3, turn = (R() - .5) * 1.9, d = unit(plus(sub(up, Math.cos(a)), sub(side, Math.sin(a)), sub(f, (R() - .5) * .5), [0, .25, 0])); pad(plus(c, sub(side, Math.sin(a) * h * .34), sub(up, Math.cos(a) * h * .48)), d, unit(plus(sub(f, Math.cos(turn)), sub(side, Math.sin(turn)))), h * (.8 + .16 * R()), depth + 1); }
    else for (let i = 0; i < 4; i++) { const a = (i - 1.5) * .42, p = plus(c, sub(side, Math.sin(a) * h * .35), sub(up, Math.cos(a) * h * .5)), d = unit(plus(sub(side, Math.sin(a)), sub(up, Math.cos(a)))), r = h * .085, red = R() < .6 ? '#a5402f' : '#c07a3c', e = add(plus(p, sub(d, r * 2.1)), d, red), ring = [0, 1, 2].map(s => { const b = s * 2.094, o = plus(sub(side, Math.cos(b)), sub(f, Math.sin(b))); return add(plus(p, sub(d, r * .9), sub(o, r)), unit(plus(o, d)), red, .85); }), z = add(p, sub(d, -1), red, .6); ring.forEach((v, s) => tri(v, ring[(s + 1) % 3], e, v, z, ring[(s + 1) % 3])); }
  };
  pad([0, -.03, 0], unit([.1, 1, .05]), [0, 0, 1], .42, 0); pad([.2, -.03, .12], unit([.35, 1, .1]), unit([.5, 0, 1]), .38, 1); pad([-.2, -.03, -.1], unit([-.3, 1, -.15]), unit([1, 0, .4]), .4, 1);
});
const SOLID_V = /* glsl */`#include <common>
${LEAF} ${LEAF_V}
attribute vec4 paint, place, look;   // colour, 1 = mast | x, y, z, turn | size, mast 0..1, tint, chance
varying vec3 vCol; varying vec2 vSkin;
void main() {
  float size = look.x, co = cos( place.w ), si = sin( place.w ); size *= clearView( place.xyz + vec3( 0., size * .5, 0. ), size * .7 );
  vec3 p = position * mix( 1., look.y, paint.a ), n = vec3( normal.x * co - normal.z * si, normal.y, normal.x * si + normal.z * co ); p.xz = vec2( p.x * co - p.z * si, p.x * si + p.z * co ) + windAt( place.xz, look.w ).xy * p.y * p.y * mix( .03, .012, paint.a );
  vec3 at = place.xyz + p * size; gl_Position = projectionMatrix * viewMatrix * vec4( at, 1. ); vSkin = position.xz * 1.1 + vec2( position.y * .7, position.y * .9 ) + look.w;
  #ifndef SHADOW
    vec3 toEye = normalize( uEye - at ); if ( dot( n, toEye ) < 0. ) n = -n; float back = max( dot( -toEye, uSunD ), 0. ), open = mix( clamp( .35 + position.y * 1.1, .35, 1. ), 1., paint.a );
    vec3 c = paint.rgb * mix( vec3( .86, .94, 1. ), vec3( 1.1, 1.04, .88 ), look.z ); vec3 lit = uSunC * sunAt( at + uSunD * .3 + n * .08 ) * ( max( dot( n, uSunD ), 0. ) * .85 + .1 + .3 * back * back ) + skyLight( n ) * open; lit = mix( lit, vec3( dot( lit, vec3( .3, .5, .2 ) ) ), .25 );
    vCol = envAir( moonEye( c * lit ) * ( 1. - .2 * E_WET ), at );
  #endif
}`;
const SOLID_F = GRASS_F.replace('varying vec3 vCol;', '#include <packing>\nvarying vec3 vCol; varying vec2 vSkin;' + GLSL_SEE).replace('gl_FragColor = vec4( vCol, 1. );', `
  #ifdef SHADOW
    gl_FragColor = packDepthToRGBA( gl_FragCoord.z ); return;
  #endif
  if ( hides( 1. ) || tooNear() ) discard;
  gl_FragColor = vec4( vCol * ( .72 + .3 * texture2D( uNoise, vSkin ).r + .26 * texture2D( uNoise, vSkin * 3.1 ).b ), 1. );   // dust, scars and old spots on the skin`);
// Soft dark earth under every plant, so it stands on the ground also where no sun throws a shadow. Drawn after the ground and before the plants, so it never lies over a stem
const FOOT_V = /* glsl */`#include <common>
${LEAF}
attribute vec4 place, look; uniform vec2 uWide; varying vec3 vSpot;   // uWide: radius for a plant of size 1, end of the visible distance
void main() {
  vec2 p = place.xz + position.xy * look.x * uWide.x; float far = distance( place.xz, uEye.xz ); vec3 at = vec3( p.x, texture2D( uGround, mapUv( p ) ).x + .05, p.y ); at += normalize( uEye - at ) * ( .06 + far * .006 );
  gl_Position = projectionMatrix * viewMatrix * vec4( at, 1. ); vSpot = vec3( position.xy, .62 * smoothstep( uWide.y, uWide.y * .6, far ) );
}`;
const FOOT_F = 'varying vec3 vSpot; void main() { float d = max( 1. - dot( vSpot.xy, vSpot.xy ), 0. ); gl_FragColor = vec4( .012, .008, .012, vSpot.z * d * d ); }';
const footGeo = () => { const p = [], I = [], n = 4; for (let j = 0; j <= n; j++) for (let i = 0; i <= n; i++) { p.push(i / n * 2 - 1, j / n * 2 - 1, 0); if (i < n && j < n) { const a = j * (n + 1) + i; I.push(a, a + 1, a + n + 1, a + 1, a + n + 2, a + n + 1); } } const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setIndex(I); return g; };

// A crowd of standing plants. Every frame those in view go into the list of the right mesh: near, far, or shadow. layers: { mesh, geo, from, to, room, shadow }. Returns the function that takes the plants
function crowd(world, layers, camera, view) {
  const SIZE = 24, v = new THREE.Vector3(), sh = shared.uShadowM.value.elements; let all = [];
  for (const l of layers) { const few = l.room, many = l.room = few * 2; GFX.on((level, max) => { l.room = max ? many : few; }); l.n = 0; l.most = many; }      // "Max" looks further, so more of them are near enough
  const fill = plants => {
    const cells = new Map(); for (const p of plants) { const k = Math.floor(p.x / SIZE) + ',' + Math.floor(p.z / SIZE); if (!cells.has(k)) cells.set(k, { list: [], x: (Math.floor(p.x / SIZE) + .5) * SIZE, z: (Math.floor(p.z / SIZE) + .5) * SIZE, y: 0, r: SIZE * .75 }); const c = cells.get(k); c.list.push(p); c.y += p.y; }
    all = [...cells.values()]; for (const c of all) { c.y /= c.list.length; for (const p of c.list) c.r = Math.max(c.r, Math.hypot(p.x - c.x, p.y - c.y, p.z - c.z) + p.r); }
  };
  // drawn before everything else, the near ones first: the ground, the meadow and the things behind them are not worked out for nothing. Leaves are cut out and not blended, so the picture stays the same; only the soft shadow on the ground (foot, .1) now also lies on the lowest hand of a trunk
  for (const l of layers) {
    for (const k of ['place', 'look']) { l[k] = new THREE.InstancedBufferAttribute(new Float32Array(l.most * 4), 4); l[k].setUsage(THREE.DynamicDrawUsage); l[k].range = { start: 0, count: 0 }; l.geo.setAttribute(k, l[k]); }
    l.mesh.frustumCulled = false; l.mesh.renderOrder ||= l.shadow ? .2 : l.from ? -1.9 : -2; l.n = 0; l.geo.instanceCount = 0; world.add(l.mesh);
    if (l.shadow) { l.mesh.castShadow = true; l.mesh.onBeforeShadow = () => { l.geo.instanceCount = l.n; }; l.mesh.onAfterShadow = () => { l.geo.instanceCount = 0; }; }   // drawn in the shadow pass only
    else l.mesh.onBeforeRender = bindShadow;
  }
  const inView = (x, y, z, r) => { v.set(x, y, z); for (let k = 0; k < 4; k++) if (view.planes[k].distanceToPoint(v) < -r) return false; return true; };
  const inShadow = (x, y, z, r) => { for (let k = 0; k < 2; k++) { const s = sh[k] * x + sh[4 + k] * y + sh[8 + k] * z + sh[12 + k], m = r * Math.hypot(sh[k], sh[4 + k], sh[8 + k]); if (s < -m || s > 1 + m) return false; } return true; };
  every(() => {
    if (!all.length) return; for (const l of layers) l.n = 0; const cx = camera.position.x, cz = camera.position.z;
    for (const c of all) c.d = Math.hypot(c.x - cx, c.z - cz); all.sort((a, b) => a.d - b.d);      // the nearest first: when a list is full, only the farthest plants are left out. From frame to frame the order hardly changes, so this costs next to nothing
    for (const c of all) {
      const see = inView(c.x, c.y, c.z, c.r), dark = inShadow(c.x, c.y, c.z, c.r); if (!see && !dark) continue;
      if (see && c.d < 60) { for (const p of c.list) p.d = Math.hypot(p.x - cx, p.z - cz); c.list.sort((a, b) => a.d - b.d); }      // and near by one by one: what stands in front hides the boughs behind it before they are worked out
      for (const p of c.list) {
        const d = Math.hypot(p.x - cx, p.z - cz), y = p.y + p.r * .6, s = see && inView(p.x, y, p.z, p.r), k = dark && inShadow(p.x, y, p.z, p.r);
        for (const l of layers) { if (!(l.shadow ? k : s) || d < l.from || d >= l.to || l.n >= l.room || l.only && !l.only(p)) continue; const o = l.n++ * 4, a = l.place.array, b = l.look.array; a[o] = p.x; a[o + 1] = p.y; a[o + 2] = p.z; a[o + 3] = p.turn; b[o] = p.size; b[o + 1] = p.b; b[o + 2] = p.tint; b[o + 3] = p.chance; }
      }
    }
    for (const l of layers) { if (!l.shadow) { l.geo.instanceCount = l.n; l.mesh.visible = l.n > 0; } for (const k of [l.place, l.look]) { k.range.count = Math.max(4, l.n * 4); k.updateRanges.length = 0; k.updateRanges.push(k.range); k.needsUpdate = true; } }
  });
  return fill;
}

// where everything stands. The dice belong to the place, so all devices get the same island
const dice = (x, z) => { const R = seeded(Math.abs(Math.round(x * 31) * 7349 + Math.round(z * 17) * 9151) % 99991 + 1); R(); R(); return R; };
function placePlants() {   // places all tall plants, returns the function that places the bushes
  // The lot is drawn on the land as it was before the village: the same plants in the same places. Where the land has changed since, its old height and growth are worked out like in land.js; afterwards those that would stand in a house, on a track or in the quarry are taken away
  const moved = (x, z) => x > 94.5 && z < 24.5 || x < -229.5 && x > -304.5 && H(x, z) < 9.5 || FLAT.some(f => f.n && Math.hypot(x - f.x, z - f.z) < f.r + 2.5);
  const before = (x, z) => { const h = H(x, z), n = fbm(x * .05, z * .05, 3), n2 = fbm(x * .3, z * .3, 2), C = tab(CLIFF, x), e = 2.4, ny = 1 / Math.hypot((H(x + e, z) - H(x - e, z)) / (2 * e), 1, (H(x, z + e) - H(x, z - e)) / (2 * e)), sand = h < .55 && C < .5 ? 1 : (1 - C) * (1 - sstep(14, 34, z - tab(COAST, x))); return h < .6 ? 0 : (1 - sand) * sstep(.62, .86, ny) * sstep(1.3, 2.6, distPath(x, z)) * (.35 + .65 * sstep(-.25, .3, n + n2 * .3)); };
  const bushes = [], pines = [], agaves = [], pears = [], grow = (x, z) => moved(x, z) ? before(x, z) : MAP.at('land', 2, x, z), high = (x, z) => moved(x, z) ? H(x, z) : MAP.height(x, z), coast = (x, z) => z - tab(COAST, x);
  const put = (list, x, z, size, b, r) => { const R = dice(x, z); list.push({ x, y: MAP.height(x, z), z, r: size * r, turn: R() * 6.283, size, b, tint: R(), chance: R() }); };
  const taken = (list, x, z, d) => { for (const p of list) if ((p.x - x) ** 2 + (p.z - z) ** 2 < d * d) return true; return false; }, free = (x, z, d) => distPath(x, z) > d && !nearBuild(x, z, d - 1) && !nearKey(x, z, d);
  // by hand: these frame the best views
  for (const [x, z, size, bend] of [[-163, -11, 6.2, .5], [-95, 13.4, 5.8, .5], [-98.6, 26.6, 7, .35], [-76, 18.6, 6, .35], [2, 33, 7.4, .2], [-15, 35.5, 6.4, .2], [70, 31, 7, .2], [98, 29, 6.2, .3], [-128, 31, 6.4, .3], [-212, 9.5, 5.6, .4]]) put(pines, x, z, size, bend, .75);
  for (const [x, z, size, mast] of [[-90.6, 14.2, 1.1, 1], [-92.6, 14.9, .7, 0], [-137.6, -9, .95, .9], [-139.4, -10.4, .6, 0], [-141.6, -8.4, .8, 0], [-68.6, 6.6, 1, .95], [-70.4, 5.6, .65, 0], [-12, 31, 1.1, 1], [-9.6, 31.8, .7, 0], [22, 33.6, 1, 0], [47, 31.6, 1.1, 1], [49, 32.8, .7, 0], [-33, 29, .9, 0], [-205, -3, .9, 0]]) put(agaves, x, z, size, mast, mast ? 3.2 : .95);
  for (const [x, z, size] of [[-116.8, 29, 1.35], [-126.4, 28, 1.2], [96.4, 19.6, 1.3], [72.6, 21.4, 1.15], [-157.4, -4.4, 1.1], [-31, 31, 1.2], [8, 32.4, 1.25], [-247, 6.8, 1.2]]) put(pears, x, z, size, 0, 1.5);
  for (let i = 1, side = 1, rest = 6; i < PATH.length; i++) {   // pines along the path
    const [ax, az] = PATH[i - 1], [bx, bz] = PATH[i], l = Math.hypot(bx - ax, bz - az), dx = (bx - ax) / l, dz = (bz - az) / l, R = dice(ax, az);
    for (; rest < l; rest += 9 + 6 * R()) { side = -side; const o = side * (4.8 + 2.4 * R()), x = ax + dx * rest - dz * o, z = az + dz * rest + dx * o, s = R(); if (grow(x, z) > .3 && free(x, z, 4.4) && !taken(pines, x, z, 7) && !taken(agaves, x, z, 3) && coast(x, z) > 5) put(pines, x, z, 4.8 + 2 * s, .25 + .4 * s * (1 - sstep(8, 60, coast(x, z))), .75); }
    rest -= l;
  }
  for (let z = -24; z < 205; z += 6.5) for (let x = -335; x < 158; x += 6.5) {
    const R = dice(x, z), a = x + (R() - .5) * 6, b = z + (R() - .5) * 6, q = R(), s = R(), sea = coast(a, b); if (high(a, b) < 2.2 || grow(a, b) < .2 || sea < 5) continue;
    const grove = sstep(.0, .26, fbm(a * .017 + 3, b * .017 - 8, 3)), near = 1 - sstep(8, 70, sea), wild = near * sstep(.4, 1, tab(CLIFF, a));
    if (q < .03 + .62 * grove + .1 * wild) { if (free(a, b, 4.5) && !taken(pines, a, b, 4.2) && !taken(agaves, a, b, 3)) put(pines, a, b, 4.6 + 3.6 * s * (1 - .45 * near) + grove, .12 + .75 * near * (.6 + .4 * s), .75); }
    else if (q > 1 - .16 * near && free(a, b, 4) && !taken(pines, a, b, 2.5)) { if (s < .72) put(agaves, a, b, .7 + .5 * s, s > .4 ? .8 + .5 * (s - .4) : 0, s > .4 ? 3.2 : .95); else put(pears, a, b, .9 + .5 * R(), 0, 1.5); }
  }
  MAP.plants = { bushes, pines, agaves, pears };
  return () => { for (let z = -26; z < 200; z += 3.1) for (let x = -335; x < 158; x += 3.1) {
    const R = dice(x, z), a = x + (R() - .5) * 3, b = z + (R() - .5) * 3, q = R(), s = R(), t = R(); if (high(a, b) < 1.4 || grow(a, b) < .12 || nearKey(a, b, 2.6) || nearBuild(a, b, -1) || taken(agaves, a, b, 1.7) || taken(pears, a, b, 1.9)) continue;
    const path = distPath(a, b), thick = sstep(-.02, .3, fbm(a * .045 - 5, b * .045 + 2, 3)), herbs = fbm(a * .06 + 30, b * .06, 2);
    if (path > 2.4 && q < .07 + .5 * thick) { const k = t < .5 + herbs ? 1 : 0, size = k ? .8 + 1.1 * s : 1 + 1.7 * s * s; if (path > 3.4 && !nearKey(a, b, 4)) put(bushes, a, b, size, k, .9); }
    else if (path > 1.7 && q < .2 + .3 * sstep(-.1, .3, herbs)) put(bushes, a, b, t < .42 ? .55 + .5 * s : t < .86 ? .35 + .3 * s : .9 + .6 * s, t < .42 ? 2 : t < .86 ? 3 : 4, .9);
  } };
}
// what people have planted near their houses: trees, prickly pears as a fence, herbs along the walls
const HEDGE = [[-36.6, 20.6, 1.1], [-51.4, 31.6, 1.25], [60.6, 60.4, 1.2], [95.2, 35.4, 1.15], [112.6, 47.6, 1.3], [-19.4, 61.8, 1.2], [-1.2, 62, 1.05]];
function plantFarms() {
  const { bushes, pears } = MAP.plants, put = (list, x, z, size, b, r) => { const R = dice(x, z); list.push({ x, y: MAP.height(x, z), z, r: size * r, turn: R() * 6.283, size, b, tint: R(), chance: R() }); }, open = (x, z) => !cleared(x, z) && onWay(x, z) > 1.2 && distPath(x, z) > 2.4 && !nearKey(x, z, 2.6);
  const grove = MAP.plants.grove = []; for (const [x, z, kind, size, bend = 0] of [...GROVES, ...WILDTREES]) put(grove, x, z, size, kind + bend, bend ? .85 : .62); for (const [x, z, size] of HEDGE) if (open(x, z)) put(pears, x, z, size, 0, 1.5);
  for (const [x, z, w, d] of FIELDS) { const R = dice(x, z); for (let i = 0; i < 9; i++) { const side = i % 4, t = R() * 2 - 1, o = 1 + R() * .7, a = side < 2 ? x + t * w : x + (side === 2 ? w + o : -w - o), b = side < 2 ? z + (side ? d + o : -d - o) : z + t * d, s = R(); if (open(a, b)) put(bushes, a, b, .45 + .45 * s, 2 + i % 3 % 2 + (s > .8 ? 1 : 0), .9); } }
}
function buildPlants(world, camera, maps, view, later) {
  const { mats, set } = twigs(), soft = set.uSoft, LEAF_W = wildFragment(LEAF_F), crowns = buildCrowns({ LEAF, LEAF_V, leafMaterial, maps, mats, set });
  const make = (vertexShader, geo, uniforms, shadow, wild) => { const m = leafMaterial({ vertexShader, fragmentShader: wild ? LEAF_W : vertexShader === BUSH_V ? BUSH_F : LEAF_F, defines: shadow ? { SHADOW: 1 } : {} }, { ...set, ...uniforms }, maps); if (!shadow) { mats.push(m); return new THREE.Mesh(geo, m); } const o = new THREE.Mesh(geo, new THREE.MeshBasicMaterial()); o.customDepthMaterial = m; return o; };
  const swapB = { value: new THREE.Vector2() }, swapT = { value: new THREE.Vector2(40, 58) }, none = { value: new THREE.Vector2(9e3, 9.1e3) }, colour = k => ({ value: KINDS.map(o => new THREE.Vector3(...o[k])) }), kinds = { uCard: { value: KINDS.flatMap(k => k.cards) }, uLight: colour('light'), uBloom: colour('bloom'), uCell: { value: KINDS.map(k => new THREE.Vector2(...k.cell)) } };
  const B = crowns.layers('bushes');
  const P = crowns.layers('coast');
  const v3 = list => ({ value: list.map(c => new THREE.Vector3(...c)) }), farm = { uLeafLight: v3([[1.05, 1.08, 1.02], [.95, 1.12, .7], [.62, .72, .55], [1.1, 1.2, .7], [.66, .68, .72], [.86, .95, .88], [.80, 1.06, 2.1]]), uCell: { value: [[.75, .5], [.5, .5], [.5, .5], [.75, .5], [.25, .5], [.75, .5], [0, .5]].map(c => new THREE.Vector2(...c)) }, uShape: { value: [[1.0, .95, 1], [1.22, .74, 1.12], [1.18, .86, 1.2], [.86, 1.12, .92], [1.42, .7, 1.05], [1.12, .8, .9], [1.12, 1.08, 1.02]].map(v => new THREE.Vector3(...v)) } };
  const T = [[pineGeo(2, true), 0, 60, 40], [pineGeo(0, true), 60, 330, 70], [pineGeo(1, true), 0, 110, 40, true]].map(([geo, from, to, room, shadow]) => ({ geo, from, to, room, shadow, mesh: make('#define GROVE\n' + PINE_V, geo, { ...farm, uSwap: shadow ? none : swapT }, shadow) }));
  const solidPlant = geo => [[geo, 0, 130, 60], [geo.clone(), 0, 60, 24, true]].map(([g, from, to, room, shadow]) => { const m = leafMaterial({ vertexShader: SOLID_V, fragmentShader: SOLID_F, defines: shadow ? { SHADOW: 1 } : {} }, {}, maps), mesh = new THREE.Mesh(g, shadow ? new THREE.MeshBasicMaterial() : m); if (shadow) mesh.customDepthMaterial = m; return { geo: g, from, to, room, shadow, mesh }; });
  const foot = (wide, to, room) => { const geo = footGeo(), mesh = new THREE.Mesh(geo, leafMaterial({ vertexShader: FOOT_V, fragmentShader: FOOT_F, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor }, { uWide: { value: new THREE.Vector2(wide, to) } }, maps)); mesh.renderOrder = .1; return { geo, from: 0, to, room, mesh }; };
  const stand = layers => crowd(world, layers, camera, view), fillB = stand([...B, foot(.85, 38, 160)]), fill = { bushes: list => fillB(dress.bushes(list, MAP.height)), pines: stand([...P, foot(.16, 45, 60)]), agaves: stand([...solidPlant(agaveGeo()), foot(.8, 38, 30)]), pears: stand([...solidPlant(pearGeo()), foot(.8, 38, 20)]), grove: stand([...T, foot(.34, 45, 30)]) };
  for (const [x, z, , size] of [...GROVES, ...WILDTREES]) solid({ x, z, r: .26, y: H(x, z) + size * .4 });
  let bushes; later.push(() => { bushes = onOldLand(placePlants); }, () => { onOldLand(bushes); for (const k in MAP.plants) MAP.plants[k] = MAP.plants[k].filter(p => !cleared(p.x, p.z) && onWay(p.x, p.z) > .9 && (k === 'pines' || blooms(p.x, p.z) < .3)); plantFarms();
    for (const k of ['pines', 'bushes']) MAP.plants[k] = MAP.plants[k].filter(p => k === 'bushes' && p.size < 1.1 || !filmed(p.x, p.z, p.size));
    MAP.plants.bushes = MAP.plants.bushes.filter(p => onWay(p.x, p.z) > .9 + .5 * Math.max(0, p.size - 1) && !SOLIDS.some(s => s.from === undefined && within(s, p.x, p.z, .1)));      // no stem in a garden wall or a stone, and no branches over a way
  }, () => { for (const k in fill) fill[k](k === 'pines' ? dress.coast(MAP.plants.pines, MAP.plants.grove) : k === 'grove' ? MAP.plants.grove.filter(p => !isGrown(p)) : MAP.plants[k]); });
  buildWood(world, { MAP, later, make, stand, foot, fill, set, LEAF, LEAF_V, crowns, dice });
  GFX.on(level => {
    soft.value = level === 1 ? 0 : 1; for (const m of mats) { m.alphaToCoverage = level !== 1; m.needsUpdate = true; }   // where the picture is multisampled, the edges of the leaves get smooth for free
  });
}

/* ================= gulls, swifts and butterflies ================= */
// All birds are one draw call. JavaScript flies them (a few numbers per bird), the shader bends the wings. x to the right, z forward, half a wing span is 1.
function birdGeo() {
  const P = [], C = [], I = [], W = '#ffffff', G = '#a9b0ba', K = '#23252b', Y = '#f0b23a', col = (h, a = 1) => { const c = lin(h); return [c.r, c.g, c.b, a]; };   // the last number: 1 = a swift is dark here
  const add = (x, y, z, h) => { P.push(x, y, z); C.push(...col(h)); return P.length / 3 - 1; };
  // body: rings from the beak to the tail
  const rings = [[.44, .008, -.012, Y], [.375, .024, .004, Y], [.36, .046, .012, W], [.3, .07, .022, W], [.23, .068, .012, W], [.12, .105, -.012, W], [-.03, .108, -.01, W], [-.18, .066, .002, W], [-.28, .03, .006, W]], S = 6;
  rings.forEach(([z, r, y, h]) => { for (let s = 0; s < S; s++) { const a = s / S * 6.283 + .52, up = Math.sin(a); add(Math.cos(a) * r, y + up * r * .85, z, h === W && up > .3 && z < .2 && z > -.2 ? G : h); } });
  for (let i = 0; i < rings.length - 1; i++) for (let s = 0; s < S; s++) { const a = i * S + s, b = i * S + (s + 1) % S; I.push(a, a + S, b, b, a + S, b + S); }
  const t = [add(-.03, .006, -.24, W), add(.03, .006, -.24, W), add(-.1, .006, -.4, W), add(.1, .006, -.4, W)]; I.push(t[0], t[2], t[1], t[1], t[2], t[3]);
  // wings: front edge, middle and back edge at seven places, black towards the tip
  for (const side of [-1, 1]) { const o = P.length / 3, wing = [[.05, .14, -.15], [.2, .155, -.17], [.4, .185, -.12], [.52, .17, -.095], [.7, .09, -.11], [.86, -.005, -.135], [1, -.13, -.17]];
    for (const [x, f, b] of wing) { const tip = x > .8 ? K : x > .65 ? '#6d7078' : G; add(x * side, .02, f, x > .8 ? K : W); add(x * side, .035, f * .55 + b * .45, tip); add(x * side, .02, b, x > .8 ? K : W); }
    for (let i = 0; i < wing.length - 1; i++) for (let j = 0; j < 2; j++) { const a = o + i * 3 + j; I.push(a, a + 1, a + 3, a + 1, a + 4, a + 3); } }
  const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('paint', new THREE.Float32BufferAttribute(C, 4)); g.setIndex(I); return g;
}
const BIRD_V = /* glsl */`#include <common>
${LEAF}
attribute vec4 paint, place, pose, look;   // place: x, y, z, heading | pose: climb, bank, shoulder, wrist (angles) | look: half span in metres, how dark, wing width, 0
varying vec3 vCol;
void main() {
  vec3 p = position; float s = sign( p.x ), x = abs( p.x ); p.z *= mix( 1., look.z, step( .11, x ) );
  if ( x > .11 ) {   // shoulder and wrist
    float a = pose.z, b = pose.z + pose.w, i = min( x, .42 ) - .05, o = max( x - .42, 0. ), y = p.y; p.x = s * ( .05 + cos( a ) * i + cos( b ) * o - sin( a ) * y * .5 ); p.y = y + sin( a ) * i + sin( b ) * o; p.z -= o * abs( pose.w ) * .25;
  }
  vec3 side = normalize( vec3( position.x * sin( - ( x > .42 ? pose.z + pose.w : pose.z ) * step( .11, x ) ) * s * 3., 1., 0. ) );
  float cb = cos( pose.y ), sb = sin( pose.y ), cc = cos( pose.x ), sc = sin( pose.x ), ch = cos( place.w ), sh = sin( place.w ); mat3 m = mat3( ch, 0., -sh, 0., 1., 0., sh, 0., ch ) * mat3( 1., 0., 0., 0., cc, -sc, 0., sc, cc ) * mat3( cb, sb, 0., -sb, cb, 0., 0., 0., 1. );
  vec3 at = place.xyz + m * p * look.x, n = m * side, toEye = normalize( uEye - at ); if ( dot( n, toEye ) < 0. ) n = -n; if ( x < .11 && p.y < 0. ) n = normalize( m * vec3( position.x * 8., p.y * 10., 0. ) );
  float through = max( dot( -toEye, uSunD ), 0. ) * step( .11, x ); vec3 c = mix( paint.rgb, vec3( .035, .03, .032 ), look.y );
  c *= uSunC * envCloud( at ) * ( .9 * max( dot( n, uSunD ), 0. ) + .12 + .45 * through * through ) + skyLight( n ) * 1.15; gl_Position = projectionMatrix * viewMatrix * vec4( at, 1. ); vCol = envAir( c, at );
}`;
// Butterflies: two pairs of wings that fold up and down and a small body, from JavaScript only the place. position: out along the wing, along the body, and what is there: -1 the middle of a wing, 0 the wing, 1 its rim, 3 the body (what is above or below 3 is its height)
const FLY_V = /* glsl */`#include <common>
${LEAF}
attribute vec4 place, look;   // x, y, z, heading | size, colour, beat, 0
uniform vec3 uFly[ 4 ]; varying vec3 vCol;
void main() {
  bool body = position.z > 1.5; float s = sign( position.x ), x = abs( position.x ), hind = step( position.y, -.06 ), a = .5 + .78 * sin( look.z - x * .5 - hind * .35 ), c = cos( place.w ), d = sin( place.w );
  vec3 p = body ? vec3( position.x, position.z - 3., position.y ) : vec3( s * x * cos( a ), x * sin( a ) + .03, position.y ), at = place.xyz + vec3( p.x * c + p.z * d, p.y, p.z * c - p.x * d ) * look.x;
  int kind = int( look.y + .5 ); float rim = clamp( position.z, 0., 1. ), mid = max( - position.z, 0. ), tip = smoothstep( .5, .95, x ) * smoothstep( .15, .6, position.y ); vec3 col = uFly[ kind ];
  if ( kind == 0 ) col = mix( col, vec3( .95, .36, .06 ), mid * ( 1. - hind ) * .85 ) * ( 1. - .25 * rim ); else if ( kind == 1 ) col *= 1. - .9 * max( rim * .85, tip * .8 ); else if ( kind == 2 ) col = mix( col, vec3( .03, .035, .08 ), rim * .9 ); else col *= 1. - .92 * max( tip, rim * .12 );
  if ( body ) col = vec3( .045, .036, .03 ); float through = body ? 0. : pow( max( dot( normalize( at - uEye ), uSunD ), 0. ), 2. );
  col *= uSunC * sunAt( at ) * ( .55 + .9 * through ) + skyLight( vec3( 0., 1., 0. ) ); gl_Position = projectionMatrix * viewMatrix * vec4( at, 1. ); vCol = envAir( col, at );
}`;
function buildBirds(world, maps) {
  const R = seeded(23), N = 19, birds = [], calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const attr = (g, name, n) => { const a = new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(name, a); return a; };
  const g = birdGeo(), place = attr(g, 'place', N), pose = attr(g, 'pose', N), look = attr(g, 'look', N); g.instanceCount = N;
  const m = new THREE.Mesh(g, leafMaterial({ vertexShader: BIRD_V, fragmentShader: GRASS_F }, {}, maps)); m.frustumCulled = false; m.onBeforeRender = bindShadow; world.add(m);
  // flocks: over the boat, along the cliffs, at the quarry, one that keeps the person company, and swifts high above
  const flocks = [[10, -16, 4, 7, 9, 0], [-150, -46, 4, 22, 16, 0], [-262, -26, 2, 8, 9, 0], [0, -20, 4, 9, 11, 1], [0, 26, 5, 17, 13, 2]];
  flocks.forEach(([x, z, n, high, wide, kind]) => { for (let i = 0; i < n; i++) birds.push({ x, z, kind, high: high * (.8 + .7 * R()), r: wide * (.7 + .9 * R()), turn: (i % 3 ? 1 : -1) * (.7 + .5 * R()), a: R() * 6.283, w: R() * 6.283, off: R() * 99, beat: R() * 6, flap: 0, bank: 0, cx: x, cz: z, px: 0, py: 0, pz: 0, yaw: 0, size: kind === 2 ? .3 + .06 * R() : .62 + .12 * R() }); });
  ENV.birds = birds;      // px, py, pz: where each one is. The cat watches them
  every((dt, t) => {
    if (!MAP.h) return; const d = Math.min(dt, .1), wind = ENV.wind;
    birds.forEach((b, i) => {
      const swift = b.kind === 2, o = i * 4;
      if (b.kind) { const tx = Math.max(-285, Math.min(110, ENV.you[0])), tz = swift ? ENV.you[2] + 14 : tab(COAST, tx) - 20, gap = Math.hypot(tx - b.cx, tz - b.cz), k = gap > 160 ? 1 : Math.min(1, d * 7 / Math.max(gap, .1)); b.cx += (tx - b.cx) * k; b.cz += (tz - b.cz) * k; }   // these follow the person, no faster than a bird can
      const speed = (swift ? 11 : 6.5) * (1 + .3 * Math.sin(t * .13 + b.off)); b.a += b.turn * speed / b.r * d * .8;
      // a wide loop whose size and middle wander, so no circle is like the last one
      const r = b.r * (1 + .35 * Math.sin(t * .11 + b.off)), x = b.cx + Math.cos(b.a) * r + Math.sin(t * .07 + b.off * 2) * b.r * .7, z = b.cz + Math.sin(b.a) * r * .7 + Math.cos(t * .06 + b.off) * b.r * .4, ground = Math.max(0, MAP.height(x, z)), y = b.high + ground * (b.kind === 1 ? .9 : swift ? 1 : .6) + Math.sin(t * .23 + b.off) * b.high * .16;
      const vx = (x - b.px) / Math.max(d, .001), vz = (z - b.pz) / Math.max(d, .001), vy = (y - b.py) / Math.max(d, .001), v = Math.hypot(vx, vz); if (v > .3 && v < 60) { const h = Math.atan2(vx, vz), dh = Math.atan2(Math.sin(h - b.yaw), Math.cos(h - b.yaw)); b.yaw += dh * Math.min(1, d * 6); b.bank += (Math.max(-.85, Math.min(.85, -dh * 2.4 - b.turn * .28)) - b.bank) * Math.min(1, d * 3); } b.px = x; b.py = y; b.pz = z;
      // a few strong beats, then a long glide; more beats when it climbs, fewer in strong wind
      const want = Math.sin(t * (swift ? .9 : .42) + b.off * 3) + .5 * Math.sin(t * .97 + b.off) + (vy > .3 ? .6 : 0) - wind * .4 > (swift ? -.1 : .35) ? 1 : 0; b.flap += (want - b.flap) * Math.min(1, d * 2.2); b.beat = (b.beat + d * (swift ? 34 : 15) * (.7 + .3 * b.flap)) % 6.28318;
      const beat = Math.sin(b.beat) * b.flap, late = Math.sin(b.beat - .9) * b.flap, still = Math.sin(t * 1.7 + b.off) * .03;
      place.array[o] = x; place.array[o + 1] = y; place.array[o + 2] = z; place.array[o + 3] = b.yaw;
      pose.array[o] = Math.max(-.4, Math.min(.4, vy * .06)); pose.array[o + 1] = b.bank; pose.array[o + 2] = .16 + still + beat * (swift ? .45 : .55); pose.array[o + 3] = -.26 + late * .5 - (1 - b.flap) * .08;
      const hide = swift ? Math.max(ENV.rain, sstep(.3, .7, ENV.night)) : sstep(.5, .9, ENV.night); look.array[o] = b.size * (1 - hide); look.array[o + 1] = swift ? 1 : 0; look.array[o + 2] = swift ? .62 : 1;
    });
    for (const a of [place, pose, look]) a.needsUpdate = true;
  });
  // butterflies live where flowers are, around the person, when it is dry, light and not too windy
  const F = 9, fg = new THREE.InstancedBufferGeometry(), fp = [], fi = [], fly = [];
  // the outline of the upper and of the lower wing; a ring a little further in carries the colour, so that the rim is a narrow band
  const UPPER = [[.03, .16], [.34, .56], [.72, .86], [.95, .9], [1, .68], [.88, .34], [.74, .06], [.06, -.03]], LOWER = [[.05, -.07], [.5, -.07], [.76, -.16], [.83, -.4], [.7, -.66], [.44, -.82], [.22, -.74], [.06, -.36]];
  for (const s of [-1, 1]) for (const W of [UPPER, LOWER]) { const o = fp.length / 3, n = W.length, mx = W.reduce((q, p) => q + p[0], 0) / n, my = W.reduce((q, p) => q + p[1], 0) / n; fp.push(mx * s, my, -1); W.forEach(([x, y]) => fp.push(s * x, y, x > .1 ? 1 : 0, s * (mx + (x - mx) * .8), my + (y - my) * .8, 0));
    for (let i = 0; i < n; i++) { const a = o + 1 + i * 2, b = o + 1 + (i + 1) % n * 2; fi.push(o, a + 1, b + 1, a + 1, a, b, a + 1, b, b + 1); } }
  { const o = fp.length / 3, S = [[.4, .012], [.3, .05], [.1, .06], [-.2, .045], [-.52, .012]]; for (const [y, r] of S) for (let i = 0; i < 5; i++) fp.push((Math.cos(i * 1.2566) || .01) * r, y, 3 + Math.sin(i * 1.2566) * r); for (let k = 0; k < 4; k++) for (let i = 0; i < 5; i++) { const a = o + k * 5 + i, b = o + k * 5 + (i + 1) % 5; fi.push(a, b, a + 5, b, b + 5, a + 5); }
    for (const s of [-1, 1]) { const q = fp.length / 3; fp.push(s * .012, .38, 3.02, s * .03, .36, 3.02, s * .17, .78, 3.16); fi.push(q, q + 1, q + 2); } }      // and two feelers
  fg.setAttribute('position', new THREE.Float32BufferAttribute(fp, 3)); fg.setIndex(fi); const fa = attr(fg, 'place', F), fb = attr(fg, 'look', F); fg.instanceCount = F;
  const fm = new THREE.Mesh(fg, leafMaterial({ vertexShader: FLY_V, fragmentShader: GRASS_F }, { uFly: { value: ['#fff2c0', '#ff9a30', '#7fb2ff', '#fff6ee'].map(c => lin(c)) } }, maps)); fm.frustumCulled = false; fm.onBeforeRender = bindShadow; world.add(fm);
  for (let i = 0; i < F; i++) fly.push({ x: 1e4, z: 0, a: R() * 6.283, off: R() * 99, beat: R() * 6, show: 0 });
  every((dt, t) => {
    if (!MAP.h) return; const d = Math.min(dt, .1), nice = (1 - sstep(.05, .3, ENV.rain)) * (1 - sstep(.45, .7, ENV.wind)) * (1 - sstep(.2, .5, ENV.night)); fm.visible = nice > .01; if (!fm.visible) return;
    fly.forEach((b, i) => {
      const gone = Math.hypot(b.x - ENV.you[0], b.z - ENV.you[2]) > 17; b.show += ((gone ? 0 : 1) - b.show) * Math.min(1, d * 2);
      if (gone && b.show < .05) { const a = Math.random() * 6.283, r = 3 + Math.random() * 11, x = ENV.you[0] + Math.cos(a) * r, z = ENV.you[2] + Math.sin(a) * r; if (MAP.at('meadow', 0, x, z) > .35) { b.x = x; b.z = z; } }   // a new place in the meadow
      b.a += (Math.sin(t * 1.9 + b.off) * 2.6 + Math.sin(t * 4.3 + b.off * 2) * 2) * d; const v = (.9 + .5 * Math.sin(t * .7 + b.off)) * (calm ? .3 : 1); b.x += (Math.sin(b.a) * v + ENV.windX * ENV.wind) * d; b.z += (Math.cos(b.a) * v + ENV.windZ * ENV.wind) * d; b.beat = (b.beat + d * 31 * (Math.sin(t * 1.3 + b.off) > .75 ? .15 : 1)) % 6.28318;
      const o = i * 4; fa.array[o] = b.x; fa.array[o + 1] = MAP.height(b.x, b.z) + .75 + .4 * Math.sin(t * .9 + b.off) + .12 * Math.sin(t * 5.1 + b.off * 3); fa.array[o + 2] = b.z; fa.array[o + 3] = b.a; fb.array[o] = .062 * b.show * nice; fb.array[o + 1] = i % 4; fb.array[o + 2] = b.beat;
    });
    fa.needsUpdate = fb.needsUpdate = true;
  });
}

/* ================= helper for the other files ================= */
export function sceneGeo(scene, filter = () => true) {   // all meshes of a model as one geometry with vertex colours
  scene.updateMatrixWorld(true); const parts = [];
  scene.traverse(m => { if (m.isMesh && filter(m)) { const g = floatGeo(m.geometry); g.applyMatrix4(m.matrixWorld); for (const k of Object.keys(g.attributes)) if (!['position', 'normal', 'color'].includes(k)) g.deleteAttribute(k); if (!g.attributes.color) { const c = new Float32Array(g.attributes.position.count * 4).fill(1); g.setAttribute('color', new THREE.BufferAttribute(c, 4)); } if (g.attributes.color.itemSize === 3) { const a = g.attributes.color, c = new Float32Array(a.count * 4); for (let i = 0; i < a.count; i++) { c[i * 4] = a.getX(i); c[i * 4 + 1] = a.getY(i); c[i * 4 + 2] = a.getZ(i); c[i * 4 + 3] = 1; } g.setAttribute('color', new THREE.BufferAttribute(c, 4)); } parts.push(g); } });
  return parts.length ? mergeGeometries(parts) : null;
}

export function buildFlora({ renderer, world, camera }) {
  const { maps, arrived } = bakeMaps(renderer), later = [];   // later: what can only happen when the numbers of the map are here, one step per frame
  const view = new THREE.Frustum(), M = new THREE.Matrix4();
  every(() => { if (MAP.h ? later.length : arrived()) later.shift()(); camera.updateMatrixWorld(); view.setFromProjectionMatrix(M.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)); updateLight(camera, renderer); });
  buildMeadow(world, camera, maps, view, later); buildPlants(world, camera, maps, view, later); buildBirds(world, maps);
  return {};
}
