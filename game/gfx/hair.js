// Hair: finer strands in shape and shine for hair and beard, and on the short sides and the neck of the player a few thin layers, so that the hair stands up from the skin and its edge gets soft.
import * as THREE from '../lib/three.js';
import { METRE, at } from './figures.js';
import { EDGE, LIFT, UNDER } from './fur.js';
import { GFX } from './core.js';

const has = (s, a, b) => { if (!s.includes(a)) throw new Error('hair.js: ' + a); return s.replace(a, b); };
// strands: the picture of the hair runs from root to tip along v. The same picture, narrower: its light and dark without the slow change of colour. It darkens the gaps and breaks up the highlight (LOOK.HAIR in people.js)
export const isHair = name => /^hero_hair_top$/.test(name || '');
export function strands(sh) {
  sh.fragmentShader = '#define STRANDS\nfloat strand_ = .5;\n' + has(sh.fragmentShader, '#include <map_fragment>', `#include <map_fragment>
    { vec2 at_ = vMapUv * vec2( 2.7, .8 ); strand_ = clamp( .5 + dot( texture2D( map, at_ ).rgb - texture2D( map, at_, 4. ).rgb, vec3( 6. ) ), 0., 1. ); diffuseColor.rgb *= .62 + .76 * strand_; }`);
  // the sky shines in the hair too: a band across the strands, also in the shade
  sh.fragmentShader = has(sh.fragmentShader, '#include <aomap_fragment>', `#include <aomap_fragment>
    { vec3 up_ = ( viewMatrix * vec4( 0., 1., 0., 0. ) ).xyz, t_ = normalize( up_ - normal * dot( up_, normal ) + normal * ( .12 + .35 * ( strand_ - .5 ) ) ); float a_ = dot( t_, normalize( normalize( vViewPosition ) + up_ ) ), s_ = max( 1. - a_ * a_, 1e-3 ); s_ *= s_; s_ *= s_; s_ *= s_;
      reflectedLight.indirectSpecular += reflectedLight.indirectDiffuse / max( diffuseColor.rgb, vec3( .01 ) ) * ( .006 + .3 * diffuseColor.rgb ) * s_ * ( .3 + 1.4 * strand_ ); }`);
}

/* ---------- the short hair at the sides and at the neck: the painted hairs of the skin once more, a little higher each time ---------- */
const MANY = [0, 2, 4], NEAR = [0, 3.4, 6], U = { hairMany: { value: 4 }, hairLong: { value: 1 } };
export function growHair(model) {
  let skin = null; model.traverse(m => { if (m.isSkinnedMesh && (m.material || {}).name === 'hero_skin' && m.geometry.attributes.uv && !skin) { const v = new THREE.Vector3(); let hi = -9; for (let i = 0; i < m.geometry.attributes.position.count; i += 7) hi = Math.max(hi, at(m, i, v).y); if (hi > 1.7) skin = m; } }); if (!skin || !skin.material.map) return null;
  // only the triangles where the picture shows hair on the head (left part of the head in the picture of the skin)
  const g = skin.geometry, uv = g.attributes.uv, p = new THREE.Vector2(), v = new THREE.Vector3(), n = uv.count, long = new Float32Array(n), idx = [], T = skin.material.map; T.updateMatrix(); const ss = (a, b, x) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
  for (let i = 0; i < n; i++) { p.fromBufferAttribute(uv, i).applyMatrix3(T.matrix); at(skin, i, v); const here = p.x > .625 && p.x < .87 && p.y > .18 && p.y < .84 && v.y > 1.62; long[i] = here ? (.0012 + .0052 * (1 - ss(.7, .82, p.x))) * (1 - ss(.83, .87, p.x)) : 0; }
  for (let i = 0; i < g.index.count; i += 3) { const a = g.index.getX(i), b = g.index.getX(i + 1), c = g.index.getX(i + 2); if (long[a] > 0 && long[b] > 0 && long[c] > 0) idx.push(a, b, c); } if (!idx.length) return null;
  const s = new THREE.InstancedBufferGeometry(); for (const k in g.attributes) s.setAttribute(k, g.attributes[k]); s.setAttribute('aLong', new THREE.BufferAttribute(long, 1)); s.setIndex(idx); s.instanceCount = 0; return { skin, geo: s, mesh: null };
}
export function scalp(sh) {
  Object.assign(sh.uniforms, U);
  sh.vertexShader = 'attribute float aLong; uniform float hairMany, hairLong; varying float vLayer;\n' + has(sh.vertexShader, '#include <skinning_vertex>', `#include <skinning_vertex>
    vLayer = ( float( gl_InstanceID ) + 1. ) / hairMany; lift_ = ( normalize( objectNormal ) - vec3( 0., .7 * vLayer, 0. ) ) * aLong * hairLong * vLayer * ${METRE}; transformed += lift_;`);
  sh.vertexShader = LIFT + has(sh.vertexShader, '#include <worldpos_vertex>', UNDER);
  // dark and hardly red: a hair. The higher the layer, the fewer
  sh.fragmentShader = 'uniform float hairLong; varying float vLayer;\n' + has(sh.fragmentShader, '#include <map_fragment>', `#include <map_fragment>
    { float red_ = diffuseColor.r - diffuseColor.b, dark_ = dot( diffuseColor.rgb, vec3( .33 ) ), hair_ = ( 1. - smoothstep( .02, .11, red_ ) ) * ( 1. - smoothstep( .05, .16, dark_ ) );
      float tip_ = hair_ * ( .55 + 9. * dark_ ) - vLayer * .8 - 1.5 * ( 1. - smoothstep( 0., .36, hairLong ) );      // far away the layers thin out before they lie flat on the skin
      ${EDGE}
      diffuseColor.rgb *= .8 + .55 * vLayer; }`);
}
export function layers(F, dressed) {
  if (!F) return; const mt = F.skin.material.clone(), at = new THREE.Vector3(); mt.name = 'hero_scalp'; mt.userData = {}; dressed(mt);
  const m = F.mesh = new THREE.SkinnedMesh(F.geo, mt), head = F.skin.skeleton.bones.find(b => b.name === 'head') || F.skin.skeleton.bones[0]; m.bind(F.skin.skeleton, F.skin.bindMatrix); m.frustumCulled = m.castShadow = false; m.receiveShadow = true; m.renderOrder = 1; m.name = 'short hair'; F.skin.parent.add(m); m.position.copy(F.skin.position); m.quaternion.copy(F.skin.quaternion); m.scale.copy(F.skin.scale);
  F.skin.onBeforeRender = (r, s, camera) => { const q = GFX.level, k = Math.max(0, Math.min(1, (NEAR[q] - at.setFromMatrixPosition(head.matrixWorld).distanceTo(camera.position)) / (NEAR[q] * .35 || 1))); F.geo.instanceCount = k > 0 ? MANY[q] : 0; U.hairMany.value = MANY[q] || 1; U.hairLong.value = k; };
}
