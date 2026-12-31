// One mesh for all small animals of the island: gfx/life.js says who is where and what it does, this file draws them.
// Every animal has its own points in one large shape, each point hangs on two bones. JavaScript turns the bones, a small picture of numbers carries them to the shader (3 points per bone).
// Only who is near enough stands in the index of the triangles, close by with all its triangles, further off with a quarter. So the whole zoo is one draw call and, where somebody casts a shadow, a second one.
import * as THREE from '../lib/three.js';
import { GFX, LITE, pickQ } from './core.js';

const clamp = (x, a, b) => Math.max(a, Math.min(b, x)), sst = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const { sin, cos, hypot, max, min } = Math, WIDE = 63, bytes = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
// up to this many different coats: colour, and how much of the painted colour gives way to it
const TINT = [[1, 1, 1, 0], [.26, .17, .13, .72], [1.02, .93, .78, .78], [.62, .34, .17, .45], [.085, .060, .046, .90]];

const POSE = `
uniform highp sampler2D uBones; attribute vec2 aBone; attribute vec4 aMix;      // two bones | weight of the first, gloss, coat, 1: the shade below
varying vec3 vMix;
vec4 bone_( float i, int row ) { int k = int( i + .5 ); return texelFetch( uBones, ivec2( ( k % ${WIDE / 3} ) * 3 + row, k / ${WIDE / 3} ), 0 ); }
void lifePose( inout vec3 p, inout vec3 n ) {
  vec4 a = mix( bone_( aBone.y, 0 ), bone_( aBone.x, 0 ), aMix.x ), b = mix( bone_( aBone.y, 1 ), bone_( aBone.x, 1 ), aMix.x ), c = mix( bone_( aBone.y, 2 ), bone_( aBone.x, 2 ), aMix.x );
  vec4 q = vec4( p, 1. ); p = vec3( dot( a, q ), dot( b, q ), dot( c, q ) ); n = normalize( vec3( dot( a.xyz, n ), dot( b.xyz, n ), dot( c.xyz, n ) ) + vec3( 0., 1e-6, 0. ) );
}
`;
function edit(m, key, edits, u) {
  m.onBeforeCompile = s => { Object.assign(s.uniforms, u); for (const [part, from, to] of edits) { if (!s[part].includes(from)) console.warn('zoo: not found in the shader', from.slice(0, 50)); s[part] = s[part].replace(from, to); } };
  m.customProgramCacheKey = () => key; return m;
}

// kinds: name -> { n: how many at most, near: metres with all triangles, cast: has a shadow, blob: [half width, half length, darkness, forward, how uneven the ground is 0..1] of the soft shade below }
export function createZoo(files, map, kinds) {
  const K = {}, slots = []; let nv = 0, nb = 0, ni = 0;
  for (const [name, o] of Object.entries(kinds)) {
    const j = files[name]; if (!j) continue; const q = new Uint16Array(bytes(j.p).buffer), P = new Float32Array(j.n * 3); for (let i = 0; i < q.length; i++) P[i] = q[i] * j.q + j.o[i % 3];
    const k = K[name] = { name, ...o, P, N: new Int8Array(bytes(j.nn).buffer), U: new Uint16Array(bytes(j.u).buffer), J: bytes(j.j), a: new Uint16Array(bytes(j.a).buffer), b: new Uint16Array(bytes(j.b).buffer), bones: j.bones.length, up: j.bones.map(b => b[1]), at: j.bones.flatMap(b => b.slice(2)), ix: Object.fromEntries(j.bones.map((b, i) => [b[0], i])), free: [] };
    k.r = k.top = 0; for (let i = 1; i < P.length; i += 3) k.top = max(k.top, P[i]); for (let i = 0; i < P.length; i += 3) k.r = max(k.r, hypot(P[i], P[i + 1], P[i + 2])); const extra = o.blob ? 4 : 0; nv += (j.n + extra) * o.n; nb += (k.bones + 1) * o.n; ni += (k.a.length + (o.cast ? k.b.length : 0) + 6) * o.n;
  }
  const rows = Math.ceil(nb / (WIDE / 3)), data = new Float32Array(WIDE * rows * 4), tex = new THREE.DataTexture(data, WIDE, rows, THREE.RGBAFormat, THREE.FloatType); tex.needsUpdate = true;
  const pos = new Float32Array(nv * 3), nor = new Int8Array(nv * 4), uv = new Uint16Array(nv * 2), bon = new Uint16Array(nv * 2), mix = new Uint8Array(nv * 4), index = new (nv > 65535 ? Uint32Array : Uint16Array)(ni);
  // the bones of a row start at a multiple of three points: 21 to a row, see bone_ in the shader
  let v = 0, b0 = 0; for (const k of Object.values(K)) for (let c = 0; c < k.n; c++) {
    const s = { k, v, b: b0, e: new Float32Array(k.bones * 3), t: new Float32Array(k.bones * 3), pos: new Float32Array(3), R: Float32Array.of(1, 0, 0), U: Float32Array.of(0, 1, 0), F: Float32Array.of(0, 0, 1), size: 1, lift: 0, fall: 0, on: false, near: false, was: '', used: false, coat: c };
    if (k.blob) { const [w, l, dark, fwd = 0, up = 0] = k.blob; for (const [x, z] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { pos.set([x * w * 1.6, .0015, z * l * 1.6 + fwd], v * 3); nor.set([0, 127, 0, 0], v * 4); uv.set([(x + 1) * 32767, (z + 1) * 32767], v * 2); bon.set([b0 + k.bones, b0 + k.bones], v * 2); mix.set([255, dark * 255, up * 255, 255], v * 4); v++; } }
    const n = k.P.length / 3; pos.set(k.P, v * 3); uv.set(k.U, v * 2); const coat = k.coats ? k.coats[c % k.coats.length] : 0;
    for (let i = 0; i < n; i++) { nor.set(k.N.subarray(i * 3, i * 3 + 3), (v + i) * 4); bon[(v + i) * 2] = b0 + k.J[i * 4]; bon[(v + i) * 2 + 1] = b0 + k.J[i * 4 + 1]; const low = k.blob ? (1 - sst(0, .62, k.P[i * 3 + 1] / k.top)) * clamp(.60 - .55 * k.N[i * 3 + 1] / 127, 0, 1) : 0; mix.set([k.J[i * 4 + 2], k.J[i * 4 + 3], coat * 51 + (k.blob ? (k.blob[4] || 0) * 40 : 0), low * 120], (v + i) * 4); }      // low: how much light the ground and the own body take away down there
    v += n; b0 += k.bones + 1; k.free.push(s); slots.push(s);
  }
  const g = new THREE.BufferGeometry(), attr = (n, a, w, norm) => g.setAttribute(n, new THREE.BufferAttribute(a, w, norm)); attr('position', pos, 3); attr('normal', nor, 4, true); attr('uv', uv, 2, true); attr('aBone', bon, 2); attr('aMix', mix, 4, true); g.setIndex(new THREE.BufferAttribute(index, 1)); g.index.setUsage(THREE.DynamicDrawUsage); g.setDrawRange(0, 0);
  const u = { uBones: { value: tex }, uTint: { value: TINT.map(t => new THREE.Vector4(...t)) } };
  const mat = edit(new THREE.MeshStandardMaterial({ map, roughness: .92, metalness: 0, envMapIntensity: .8, transparent: true, shadowSide: THREE.DoubleSide }), 'zoo', [
    ['vertexShader', '#include <common>', '#include <common>' + POSE], ['vertexShader', '#include <beginnormal_vertex>', 'vec3 objectNormal = normal, lifeP = position; lifePose( lifeP, objectNormal ); vMix = aMix.yzw;'], ['vertexShader', '#include <begin_vertex>', 'vec3 transformed = lifeP;'],
    ['vertexShader', '#include <project_vertex>', `#include <project_vertex>
      mvPosition.xyz *= 1. - ( aMix.w > .5 ? .012 + .06 * aMix.z : .014 + .0765 * max( 0., fract( aMix.z * 5. + .05 ) - .05 ) ) / max( length( mvPosition.xyz ), .3 ); gl_Position = projectionMatrix * mvPosition;      // on the way to the eye a little nearer, so that uneven stones cut neither the shade nor the feet: what one sees stays in its place`],
    ['fragmentShader', '#include <common>', '#include <common>\nvarying vec3 vMix; uniform vec4 uTint[ 5 ];'],
    ['fragmentShader', '#include <map_fragment>', `
      vec4 tint_ = uTint[ int( vMix.y * 5. + .05 ) ]; bool shade_ = vMix.z > .5; diffuseColor.rgb = texture2D( map, vMapUv ).rgb;
      diffuseColor.rgb = mix( diffuseColor.rgb, dot( diffuseColor.rgb, vec3( .35, .55, .10 ) ) * 2.4 * tint_.rgb, tint_.a * ( 1. - smoothstep( .12, .3, diffuseColor.r - max( diffuseColor.g, diffuseColor.b ) * 2.2 ) ) );      // another coat, but the comb stays red
      if ( shade_ ) { float d_ = length( vMapUv * 2. - 1. ); diffuseColor = vec4( 0., 0., 0., vMix.x * ( 1. - smoothstep( .12, 1., d_ ) ) ); if ( diffuseColor.a < .01 ) discard; }
      else diffuseColor.a = vMix.x > .985 ? .42 : 1.;`],
    ['fragmentShader', '#include <roughnessmap_fragment>', 'float roughnessFactor = mix( roughness, .16, vMix.x * vMix.x );'],
    ['fragmentShader', '#include <aomap_fragment>', '#include <aomap_fragment>\nif ( ! shade_ ) reflectedLight.indirectDiffuse *= 1. - 1.45 * vMix.z;'],
    ['fragmentShader', '#include <opaque_fragment>', 'if ( shade_ ) outgoingLight = vec3( 0. );\n#include <opaque_fragment>']
  ], u); mat.defines = { ...mat.defines, ENV_SOAK: '.45', ENV_NOOCC: '' };
  const deep = edit(new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }), 'zoo-deep', [['vertexShader', '#include <common>', '#include <common>' + POSE], ['vertexShader', '#include <begin_vertex>', 'vec3 transformed = position, lifeN = vec3( 0., 1., 0. ); lifePose( transformed, lifeN ); vMix = vec3( 0. );']], u);
  const mesh = Object.assign(new THREE.Mesh(g, mat), { name: 'zoo', customDepthMaterial: deep, frustumCulled: false, receiveShadow: true, castShadow: true, raycast() {} }); let seen = 0, cast = 0;
  mesh.onBeforeRender = () => g.setDrawRange(0, seen); mesh.onBeforeShadow = () => g.setDrawRange(seen, cast);

  /* ---------- the bones of one animal ---------- */
  const r = new Float32Array(9);
  function write(s) {
    const { k, e, t, size: z, pos: p, R, U, F } = s, at = k.at; let o = s.b;
    for (let i = 0; i <= k.bones; i++, o++) {
      const d = ((o % (WIDE / 3)) * 3 + ((o / (WIDE / 3)) | 0) * WIDE) * 4, q = i * 3, par = i < k.bones ? k.up[i] : -1;
      if (i === k.bones) { for (let a = 0; a < 3; a++) { const f = a === 1 ? s.fall : 0; data[d + a * 4] = (R[a] + f * R[2]) * z; data[d + a * 4 + 1] = (U[a] + f * U[2]) * z; data[d + a * 4 + 2] = (F[a] + f * F[2]) * z; data[d + a * 4 + 3] = p[a] - U[a] * s.lift; } continue; }
      const x = e[q], y = e[q + 1], w = e[q + 2], sx = sin(x), cx = cos(x), sy = sin(y), cy = cos(y), sz = sin(w), cz = cos(w), ax = at[q], ay = at[q + 1], az = at[q + 2];
      r[0] = cy * cz + sy * sx * sz; r[1] = -cy * sz + sy * sx * cz; r[2] = sy * cx; r[3] = cx * sz; r[4] = cx * cz; r[5] = -sx; r[6] = -sy * cz + cy * sx * sz; r[7] = sy * sz + cy * sx * cz; r[8] = cy * cx;
      const lx = ax + t[q] - r[0] * ax - r[1] * ay - r[2] * az, ly = ay + t[q + 1] - r[3] * ax - r[4] * ay - r[5] * az, lz = az + t[q + 2] - r[6] * ax - r[7] * ay - r[8] * az, f = par < 0 ? -1 : s.b + par, m = f < 0 ? 0 : ((f % (WIDE / 3)) * 3 + ((f / (WIDE / 3)) | 0) * WIDE) * 4;
      for (let a = 0; a < 3; a++) {
        const A = f < 0 ? R[a] * z : data[m + a * 4], B = f < 0 ? U[a] * z : data[m + a * 4 + 1], C = f < 0 ? F[a] * z : data[m + a * 4 + 2], D = f < 0 ? p[a] : data[m + a * 4 + 3], c = d + a * 4;
        data[c] = A * r[0] + B * r[3] + C * r[6]; data[c + 1] = A * r[1] + B * r[4] + C * r[7]; data[c + 2] = A * r[2] + B * r[5] + C * r[8]; data[c + 3] = A * lx + B * ly + C * lz + D;
      }
    }
  }
  const ball = new THREE.Sphere(), view = new THREE.Frustum(), vm = new THREE.Matrix4();
  function flush(camera) {
    let any = false, dirty = false, shadow = false; const c = camera.position, q = pickQ(.6, LITE ? .75 : 1, LITE ? 1 : 1.5); camera.updateMatrixWorld(); view.setFromProjectionMatrix(vm.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
    for (const s of slots) {
      const was = s.on2; s.on2 = false; if (!s.on || s.size <= .02) { if (was || s.casts) dirty = true; s.casts = false; continue; }
      const d = hypot(c.x - s.pos[0], c.y - s.pos[1], c.z - s.pos[2]), near = d < s.k.near * q * (s.near ? 1.12 : 1); let casts = s.k.cast && d < 42;
      ball.center.set(s.pos[0], s.pos[1], s.pos[2]); ball.radius = s.k.r * s.size * 1.2 + (was ? .5 : .1); s.on2 = view.intersectsSphere(ball); if (casts && !s.on2) { ball.radius += 2.5; casts = view.intersectsSphere(ball); }      // what the camera does not see is not drawn, only its shadow may still fall into the picture
      if (s.on2 !== was || (s.on2 && near !== s.near) || casts !== s.casts) dirty = true; s.near = near; s.casts = casts; shadow = shadow || casts; if (s.on2 || casts) { write(s); any = true; }
    }
    mesh.visible = any; mesh.castShadow = shadow; if (!any && !dirty) return;
    if (dirty) {
      let n = 0; const put = (l, base) => { for (let i = 0; i < l.length; i++) index[n++] = l[i] + base; };
      for (const s of slots) if (s.on2) { const b = s.v; if (s.k.blob) { index[n++] = b; index[n++] = b + 2; index[n++] = b + 1; index[n++] = b; index[n++] = b + 3; index[n++] = b + 2; } put(s.near ? s.k.a : s.k.b, b + (s.k.blob ? 4 : 0)); }
      seen = n; for (const s of slots) if (s.casts) put(s.k.b, s.v + (s.k.blob ? 4 : 0)); cast = n - seen; g.index.clearUpdateRanges(); g.index.addUpdateRange(0, n); g.index.needsUpdate = true;
    }
    tex.needsUpdate = true;
  }
  return { mesh, K, slots, flush, data, take(name) { const k = K[name], s = k && k.free.pop(); if (s) s.used = true; return s || null; }, get counts() { return { points: nv, bones: nb, seen: seen / 3, cast: cast / 3, bytes: pos.byteLength + nor.byteLength + uv.byteLength + bon.byteLength + mix.byteLength + index.byteLength + data.byteLength }; } };
}
