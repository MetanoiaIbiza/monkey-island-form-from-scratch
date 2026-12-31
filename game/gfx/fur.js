// The coat of the dog: every hair has a direction. The highlight runs across the hairs, a few thin shells near the camera give the outline a soft edge.
// Pictures: dog_3.webp holds the direction of the strands (red, green) and light between them (blue), made by sources/hero/dog/fur.mjs with the same comb() as here
import * as THREE from '../lib/three.js';
import { METRE, at } from './figures.js';
import { GFX, LITE } from './core.js';

/* ---------- which way the hairs lie: along the back to the tail, down the legs, away from the nose. b: names and weights of the bones, p, n: place and direction in the rest pose (metres, looking along +z) ---------- */
const WAY = { hips: [0, -.22, -1], spine: [0, -.24, -1], chest: [0, -.42, -1], neck: [0, -.62, -.8], scap: [0, -.75, -.65], humer: [0, -1, -.35], fore: [0, -1, -.12], pastern: [0, -1, .05], fpaw: [0, -.5, .9], thigh: [0, -.72, -.75], shin: [0, -1, -.55], meta: [0, -1, .12], hpaw: [0, -.5, .9], tail1: [0, -.25, -1], tail2: [0, -.3, -1], tail3: [0, -.35, -1], ear: [.1, -1, .25] };
const LONG = { head: .32, ear: .3, lid: .05, fpaw: .3, hpaw: .3, pastern: .4, meta: .5, fore: .5, neck: 1, hips: 1.05, thigh: 1.05, tail1: 1.15, tail2: 1.3, tail3: 1.4 };       // length of the hairs, 1 = 9 mm
export function comb(b, p, n, out = [0, 0, 0, 0]) {
  let x = 0, y = 0, z = 0, l = 0; for (const [name, w] of b) { const k = name.replace(/\.?[LR]$/, ''), d = k === 'head' || k === 'lid' ? [p[0] * 1.3, (p[1] - .585) * 1.1 - .03, p[2] - .64] : WAY[k] || WAY.spine, m = Math.hypot(...d) || 1, s = k === 'ear' ? Math.sign(p[0]) : 1; x += d[0] / m * w * s; y += d[1] / m * w; z += d[2] / m * w; l += (LONG[k] ?? .9) * w; }
  x += Math.sign(p[0]) * .12 * Math.max(0, n[1]) + .16 * Math.sin(p[2] * 17 + p[1] * 9); y += .16 * Math.sin(p[0] * 21 + p[2] * 13); z += .1 * Math.sin(p[1] * 19 + p[0] * 11);      // it parts along the back and is never quite even
  const d = x * n[0] + y * n[1] + z * n[2]; x -= d * n[0]; y -= d * n[1]; z -= d * n[2]; const m = Math.hypot(x, y, z) || 1; out[0] = x / m; out[1] = y / m; out[2] = z / m; out[3] = l; return out;
}

let hairTex = null;
// hairs seen from their tips: the longer the hair, the brighter its middle
function hairs() {
  if (hairTex) return hairTex; const N = 128, C = 44, d = new Uint8Array(N * N * 4); let s = 99173; const r = () => (s = (s * 16807) % 2147483647) / 2147483647, h = new Float32Array(N * N), t = new Float32Array(N * N);
  for (let i = 0; i < C * C * 1.15; i++) { const x = r() * N, y = r() * N, R = 1.25 + r() * .7, a = .35 + .65 * Math.sqrt(r()), c = r(); for (let v = -3; v <= 3; v++) for (let u = -3; u <= 3; u++) { const X = Math.floor(x) + u, Y = Math.floor(y) + v, q = Math.hypot(X + .5 - x, Y + .5 - y) / R, k = ((Y + N) % N) * N + (X + N) % N, e = a * Math.max(0, 1 - q * q * .8); if (e > h[k]) { h[k] = e; t[k] = c; } } }
  for (let i = 0; i < N * N; i++) { d[i * 4] = h[i] * 255; d[i * 4 + 1] = t[i] * 255; d[i * 4 + 2] = 0; d[i * 4 + 3] = 255; }
  hairTex = new THREE.DataTexture(d, N, N); hairTex.wrapS = hairTex.wrapT = THREE.RepeatWrapping; hairTex.magFilter = THREE.LinearFilter; hairTex.minFilter = THREE.LinearMipmapLinearFilter; hairTex.generateMipmaps = true; hairTex.anisotropy = LITE ? 1 : 4; hairTex.needsUpdate = true; return hairTex;
}

const has = (s, a, b) => { if (!s.includes(a)) throw new Error('fur.js: ' + a); return s.replace(a, b); };
// a thin thing ends softly. tip_ above 0: it is there. In a multisampled picture (high) by coverage, else by a pattern that changes with every picture, the pictures are averaged
export const EDGE = `#ifdef ALPHA_TO_COVERAGE
    tip_ = clamp( tip_ / max( fwidth( tip_ ) * 1.2, .02 ) + .5, 0., 1. ); if ( tip_ < .04 ) discard;
    #else
    if ( tip_ + ( fract( 52.9829189 * fract( dot( gl_FragCoord.xy, vec2( .06711056, .00583715 ) ) + float( int( E_TIME * 60. ) % 8 ) * .618 ) ) - .5 ) * .22 * max( 0., 1. - E_RAIN * 1.5 ) < 0. ) discard; tip_ = 1.;      // in the rain they are not averaged
    #endif`;
// a layer stands in the sun or in the shadow like the skin under it. A few millimetres further out it would look out of the shadow of a thin leg, and light patches would stand between dark ones
export const LIFT = 'vec3 lift_ = vec3( 0. );\n', UNDER = 'transformed -= lift_;\n#include <worldpos_vertex>';
export const softEdge = mt => { mt.alphaToCoverage = GFX.level === 2; GFX.on(level => { if (mt.alphaToCoverage !== (level === 2)) { mt.alphaToCoverage = level === 2; mt.needsUpdate = true; } }); };
const SHELLS = [0, 3, 6], NEAR = [0, 4.5, 8];       // how many, and how near the camera has to be (metres), for each quality
export const COAT = { furTex: { value: null }, furLong: { value: 1 }, furMany: { value: 6 }, furBlow: { value: new THREE.Vector3() } };
// inside onBeforeCompile of the coat; shell: the same coat once more, thin layers over it
export function coat(sh, shell) {
  COAT.furTex.value = hairs(); Object.assign(sh.uniforms, COAT);
  sh.vertexShader = 'attribute vec4 aComb; uniform float furLong, furMany; uniform vec3 furBlow; varying vec3 vComb;' + (shell ? 'varying float vShell;' : '') + '\n' + has(sh.vertexShader, '#include <skinning_vertex>', `#include <skinning_vertex>
    { vec3 c_ = normalize( ( skinMatrix * vec4( aComb.xyz, 0. ) ).xyz + furBlow * .5 ); vComb = normalMatrix * c_;
    ${shell ? 'vShell = ( float( gl_InstanceID ) + 1. ) / furMany; lift_ = ( normalize( objectNormal ) * ( 1. - .42 * vShell ) + ( c_ + furBlow ) * vShell * .75 ) * ( .0085 * furLong * aComb.w * vShell ) * ' + METRE + '; transformed += lift_;' : ''} }`);
  if (shell) sh.vertexShader = LIFT + has(sh.vertexShader, '#include <worldpos_vertex>', UNDER);
  let f = 'uniform sampler2D furTex; uniform float furLong; varying vec3 vComb; vec3 comb_ = vec3( 0., 0., 1. );' + (shell ? 'varying float vShell;' : '') + '\n' + sh.fragmentShader;
  f = has(f, '#include <map_fragment>', `vec4 hair_ = texture2D( furTex, vMapUv * 15. );
    ${shell ? `// a layer is there where the strands are high enough: the same strands as in the directions, their tips broken up a little
    float tip_ = ( texture2D( normalMap, vNormalMapUv ).b - .3 ) * 1.25 + ( hair_.r - .4 ) * .3 - vShell;
    ${EDGE}` : ''}
    #include <map_fragment>${shell ? '\n    diffuseColor.a = tip_;' : ''}`);
  f = has(f, '#include <normal_fragment_maps>', `vec4 lie_ = texture2D( normalMap, vNormalMapUv ); vec2 dir_ = ( lie_.xy * 2. - 1. ) * normalScale; normal = normalize( tbn * vec3( dir_, sqrt( max( .08, 1. - dot( dir_, dir_ ) ) ) ) );
    float deep_ = ${shell ? 'min( 1., lie_.b * .7 + .2 + .25 * vShell )' : 'lie_.b'}; deep_ = mix( deep_, .76 + .2 * deep_, smoothstep( .08, .35, diffuseColor.g ) );      // light shines through white hair: tufts are hardly darker inside, else a white coat looks spotted
    diffuseColor.rgb *= ( .5 + .62 * deep_ ) * ( .88 + .24 * hair_.g ); comb_ = normalize( vComb + tbn * vec3( dir_ * .45, 0. ) + ( hair_.g - .5 ) * .18 * normal );`);
  f = has(f, '#include <aomap_fragment>', `#include <aomap_fragment>
    reflectedLight.indirectDiffuse *= .35 + .65 * deep_; reflectedLight.indirectSpecular *= .45 + .55 * deep_; reflectedLight.directSpecular *= deep_;
    // the bright sky lies on the back as a soft band across the hairs, also in the shade
    { vec3 h_ = normalize( normalize( ( viewMatrix * vec4( 0., 1., 0., 0. ) ).xyz ) + geometryViewDir ); float t_ = dot( comb_, h_ ), up_ = saturate( dot( geometryNormal, h_ ) ); reflectedLight.indirectSpecular += reflectedLight.indirectDiffuse / max( diffuseColor.rgb, vec3( .006 ) ) * .085 * pow( max( 0., 1. - t_ * t_ ), 10. ) * up_; }`);
  sh.fragmentShader = f;
}

/* ---------- directions for every point, the shells, and a light version of the shape for the shadow ---------- */
const file = fetch('assets/dog_fur.json').then(r => r.ok ? r.json() : null).catch(() => null);
export function growFur(model) {
  let skin = null; model.traverse(m => { if (m.isSkinnedMesh && /^dog_coat/.test((m.material || {}).name)) skin = m; }); if (!skin || skin.geometry.attributes.aComb) return null;
  const g = skin.geometry, J = g.attributes.skinIndex, W = g.attributes.skinWeight, N = g.attributes.normal, n = J.count, a = new Float32Array(n * 4), v = new THREE.Vector3(), c = [0, 0, 0, 0], names = skin.skeleton.bones.map(b => b.name);
  for (let i = 0; i < n; i++) { at(skin, i, v); const w = [0, 1, 2, 3].map(k => [names[J.getComponent(i, k)], W.getComponent(i, k)]).filter(x => x[1] > 0), l = Math.hypot(N.getX(i), N.getY(i), N.getZ(i)) || 1; comb(w, [v.x, v.y, v.z], [N.getX(i) / l, N.getY(i) / l, N.getZ(i) / l], c); a.set(c, i * 4); }
  for (let i = 3; i < n * 4; i += 4) { const t = Math.max(0, Math.min(1, (a[i] - .42) / .2)); a[i] *= t * t * (3 - 2 * t); }      // the layers begin flat (assets/dog_fur.json leaves out paws, ears and face)
  // around the collar the hair is pressed flat
  const ring = []; model.traverse(m => { if (m.isMesh && /^dog_collar/.test((m.material || {}).name)) for (let i = 0; i < m.geometry.attributes.position.count; i += 3) ring.push(at(m, i, new THREE.Vector3())); });
  if (ring.length) { const box = new THREE.Box3().setFromPoints(ring).expandByScalar(.035); for (let i = 0; i < n; i++) { if (!box.containsPoint(at(skin, i, v))) continue; let d = 1; for (const r of ring) d = Math.min(d, r.distanceToSquared(v)); d = Math.max(0, Math.min(1, (Math.sqrt(d) - .012) / .022)); a[i * 4 + 3] *= d * d * (3 - 2 * d); } }
  g.setAttribute('aComb', new THREE.BufferAttribute(a, 4));
  const s = new THREE.InstancedBufferGeometry(); for (const k in g.attributes) s.setAttribute(k, g.attributes[k]); s.setIndex([0, 0, 0]); s.instanceCount = 0; s.boundingSphere = g.boundingSphere;
  const F = { skin, geo: s, mesh: null, ready: false };
  file.then(j => { if (!j) return; const list = k => { const b = atob(j[k] || ''), u = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); const l = new Uint16Array(u.buffer); return l.length && l.length % 3 === 0 && l.every(i => i < n) ? l : null; };
    const light = list('cast'), fur = list('fur'); if (fur) { s.setIndex(new THREE.BufferAttribute(fur, 1)); F.ready = true; } if (!light) return;
    // the shadow needs no fine shape: the same buffer, its second part
    const full = g.index, L = full.count, both = new (n > 65535 ? Uint32Array : Uint16Array)(L + light.length); both.set(full.array); both.set(light, L); g.setIndex(new THREE.BufferAttribute(both, 1)); g.setDrawRange(0, L);
    skin.onBeforeShadow = () => g.setDrawRange(L, light.length); skin.onAfterShadow = () => g.setDrawRange(0, L); });
  return F;
}
// the layers themselves: made from the finished material of the coat, so they get the same light. How many are drawn is decided right before the coat is drawn
export function shells(F, dressed) {
  if (!F) return; const mt = F.skin.material.clone(), at = new THREE.Vector3(); mt.name = 'dog_coat_shell'; mt.userData = {}; softEdge(mt); dressed(mt);
  const m = F.mesh = new THREE.SkinnedMesh(F.geo, mt); m.bind(F.skin.skeleton, F.skin.bindMatrix); m.frustumCulled = false; m.castShadow = false; m.receiveShadow = true; m.renderOrder = 1; m.name = 'fur'; F.skin.parent.add(m); m.position.copy(F.skin.position); m.quaternion.copy(F.skin.quaternion); m.scale.copy(F.skin.scale); m.layers.mask = F.skin.layers.mask;
  F.skin.onBeforeRender = (r, s, camera) => { const q = GFX.level, k = Math.max(0, Math.min(1, (NEAR[q] - at.setFromMatrixPosition(F.skin.skeleton.bones[0].matrixWorld).distanceTo(camera.position)) / (NEAR[q] * .35 || 1))); F.geo.instanceCount = F.ready && k > 0 ? SHELLS[q] : 0; COAT.furMany.value = SHELLS[q] || 1; COAT.furLong.value = k; };
}
