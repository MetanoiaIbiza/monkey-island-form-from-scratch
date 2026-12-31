// The clothes of the figures: folds that change with hip and knee, weave, seams, and cloth that swings after the body and in the wind.
// Pictures (sources/hero/folds): in the picture of the directions blue holds the shade inside the folds. On the trousers red and blue of the gloss picture hold the folds of a bent leg, so nothing more has to be read.
// dressUp( model ) once per figure -> uniforms U for its materials; patch( sh, name, U ) inside onBeforeCompile, keyOf( name ) into the cache key.
import * as THREE from '../lib/three.js';
import { LITE } from './core.js';

const ss = (a, b, x) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
// [name of the material, what it has]. folds: blue is shade. deep: how dark a fold makes the colour and the light of the sky (a printed shirt has pale fields, there deep lines look like dirt). pale: how much flatter the folds are where the cloth is light. leg: the second set of folds. weave: [threads per picture, strength]. swing: how loose, by the place on the body in the rest pose (metres)
const CUT = [
  [/^hero_trousers/, { folds: 1, leg: 1, fuzz: .026, weave: [340, .2], swing: (x, y) => ss(.42, .1, y) * .55 }],
  [/^hero_shirt$/, { folds: 1, deep: [.15, .3], pale: .5, weave: [520, .1], gloss: .7, swing: (x, y) => x > .22 ? ss(.24, .38, x) * .3 : ss(1.2, .86, y) }],
  // what lies under or over the shirt goes with it; the pendant only to the sides and away from the chest; the hair on top a little
  [/^hero_straps/, { swing: (x, y) => ss(1.2, .86, y) * .85 }],
  [/^hero_tee/, { swing: (x, y) => ss(1.2, .86, y) * .85, under: (x, y, z) => y > 1.2 && y < 1.56 && z < .004 }],      // under: hidden below the shirt. There it lay up to 5 mm too far out and came through the back of the collar, so this part is left out
  [/^hero_boots/, { low: 1, woven: (x, y) => ss(-.01, .13, y) }],      // the sole stands in its own shade
  [/^hero_(pendant|chain)/, { front: 1, swing: (x, y) => ss(1.5, 1.22, y) * .6 }],
  [/^hero_hair_top/, { swing: (x, y) => ss(1.74, 1.86, y) * .4 }],
  // the islanders: one picture for everything they wear. woven: where it is cloth (not on shoes and hats)
  [/^tomeu_clothes/, { folds: 1, legs: .72, fuzz: .03, weave: [420, .16], woven: (x, y) => ss(.1, .16, y) * ss(1.56, 1.5, y), swing: (x, y) => x > .3 ? 0 : ss(.6, .12, y) * .4 }],
  [/^pepa_clothes/, { folds: 1, fuzz: .03, weave: [420, .14], woven: (x, y) => ss(.08, .14, y) * ss(1.5, 1.42, y), swing: (x, y) => x > .34 ? 0 : ss(.86, .1, y) * 1.1 }],
  [/^bruno_clothes/, { folds: 1, fuzz: .03, weave: [440, .16], woven: (x, y) => ss(.12, .2, y) * ss(1.66, 1.6, y), swing: (x, y) => y < .42 || x > .36 ? 0 : ss(1, .5, y) * .9 }]
];
// The models keep their points as whole numbers, the node of the mesh holds the scale. So: at( mesh, i, v ) gives metres in the figure, and in a shader METRE turns metres into the numbers of 'transformed'
export const at = (m, i, v) => m.getVertexPosition(i, v).applyMatrix4(m.matrixWorld), METRE = '( 1. / length( modelMatrix[ 0 ].xyz ) )';
export const cutOf = name => (CUT.find(([re]) => re.test(name || '')) || [0, null])[1];
export const keyOf = name => { const i = CUT.findIndex(([re]) => re.test(name || '')); return i < 0 ? '' : 'cut' + i; };

/* ---------- one small piece of woven cloth, repeated: r, g the direction of the threads, b the shade between them, a light and dark yarn ---------- */
let weaveTex = null;
function weave() {
  if (weaveTex) return weaveTex; const N = 128, n = 16, q = N / n, h = new Float32Array(N * N), d = new Uint8Array(N * N * 4); let s = 4711; const r = () => (s = (s * 16807) % 2147483647) / 2147483647, yarn = Array.from({ length: n * 2 }, r), slub = Array.from({ length: n * n }, r);
  // twill: every thread goes over two and under two, the next one is a step further
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const i = x / q | 0, j = y / q | 0, u = (x + .5) / q - i - .5, v = (y + .5) / q - j - .5, over = (i + j) % 4 < 2; h[y * N + x] = over ? Math.sqrt(Math.max(0, 1 - u * u * 3.4)) * (.86 + .14 * Math.cos(v * 3.14)) : Math.sqrt(Math.max(0, 1 - v * v * 3.4)) * .72; d[(y * N + x) * 4 + 3] = 128 + 90 * ((over ? yarn[i] : yarn[n + j]) - .5) + 60 * (slub[j * n + i] - .5); }
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const at = (a, b) => h[((y + b + N) % N) * N + (x + a + N) % N], nx = (at(-1, 0) - at(1, 0)) * 1.3, ny = (at(0, -1) - at(0, 1)) * 1.3, l = Math.hypot(nx, ny, 1), k = (y * N + x) * 4; d[k] = (nx / l * .5 + .5) * 255; d[k + 1] = (-ny / l * .5 + .5) * 255; d[k + 2] = 255 * Math.min(1, .35 + .65 * at(0, 0)); }
  weaveTex = new THREE.DataTexture(d, N, N); weaveTex.wrapS = weaveTex.wrapT = THREE.RepeatWrapping; weaveTex.magFilter = THREE.LinearFilter; weaveTex.minFilter = THREE.LinearMipmapLinearFilter; weaveTex.generateMipmaps = true; weaveTex.anisotropy = LITE ? 2 : 8; weaveTex.needsUpdate = true; return weaveTex;
}

/* ---------- where every point of the cloth sits on the body: side and height of the leg, how loose it hangs ---------- */
export function dressUp(model) {
  const U = { figBend: { value: new THREE.Vector4() }, figSway: { value: new THREE.Vector3() }, figWave: { value: new THREE.Vector4() }, figWeave: { value: weave() } }, v = new THREE.Vector3();
  model.traverse(m => { if (!m.isMesh) return; const c = cutOf((Array.isArray(m.material) ? m.material[0] : m.material || {}).name); if (!c) return; const g = m.geometry; if (g.attributes.aFold) return;
    const n = g.attributes.position.count, a = new Float32Array(n * 3); for (let i = 0; i < n; i++) { at(m, i, v); a[i * 3] = v.x >= 0 ? 0 : 1; a[i * 3 + 1] = c.leg ? ss(.68, .84, v.y) : c.woven ? c.woven(Math.abs(v.x), v.y, v.z) : 1; a[i * 3 + 2] = c.swing ? c.swing(Math.abs(v.x), v.y, v.z) : 0; }
    g.setAttribute('aFold', new THREE.BufferAttribute(a, 3));
    // away from the body, for every point: from the middle of the trunk or of its leg at this height. Not the normal: a hem is doubled, and its two layers have to move together
    const o = new Float32Array(n * 2), sum = {}, key = p => Math.abs(p.x) > .22 && p.y > 1 ? '' : (c.leg || (c.legs && p.y < c.legs) ? p.x < 0 ? 'l' : 'r' : 't') + Math.round(p.y * 16);
    if (c.swing && !/hair/.test(m.material.name)) for (let i = 0; i < n; i++) { const k = key(at(m, i, v)); if (!k) continue; const q = sum[k] ||= [9, -9, 9, -9]; q[0] = Math.min(q[0], v.x); q[1] = Math.max(q[1], v.x); q[2] = Math.min(q[2], v.z); q[3] = Math.max(q[3], v.z); }
    for (let i = 0; i < n; i++) { const q = sum[key(at(m, i, v))]; if (!q) continue; const x = v.x - (q[0] + q[1]) / 2, z = v.z - (q[2] + q[3]) / 2, l = Math.hypot(x, z); if (l > .004) { o[i * 2] = x / l; o[i * 2 + 1] = z / l; } }
    g.setAttribute('aOut', new THREE.BufferAttribute(o, 2));
    if (c.under && g.index) { const tri = [0, 1, 2].map(() => new THREE.Vector3()), I = g.index.array, keep = []; for (let i = 0; i < I.length; i += 3) { tri.forEach((p, k) => at(m, I[i + k], p)); const mid = k => (tri[0][k] + tri[1][k] + tri[2][k]) / 3; if (!c.under(mid('x'), mid('y'), mid('z'))) keep.push(I[i], I[i + 1], I[i + 2]); } g.setIndex(keep); } });
  return U;
}

const has = (s, a, b) => { if (!s.includes(a)) throw new Error('figures.js: ' + a); return s.replace(a, b); };
export function patch(sh, name, U) {
  const c = cutOf(name); if (!c) return; for (const k in U) if (/^fig/.test(k)) sh.uniforms[k] = U[k];
  sh.vertexShader = 'attribute vec3 aFold; attribute vec2 aOut; uniform vec4 figBend, figWave; uniform vec3 figSway; varying float vFold;\n' + has(sh.vertexShader, '#include <skinning_vertex>', `#include <skinning_vertex>
    { vec2 leg_ = aFold.x < .5 ? figBend.xy : figBend.zw; vFold = ${c.leg ? 'mix( leg_.x, leg_.y, aFold.y )' : 'aFold.y'};      // knee and hip of this side, or how much it is woven
      float w_ = aFold.z, m_ = ${METRE}, p_ = dot( transformed, vec3( 9., 5., 7. ) ) / m_; vec3 o_ = vec3( aOut.x, 0., aOut.y );
      #ifdef USE_SKINNING
      o_ = ( skinMatrix * vec4( o_, 0. ) ).xyz;
      #endif
      o_ /= max( length( o_ ), 1e-9 );
      vec3 s_ = ${c.front ? 'vec3( figSway.x, 0., max( 0., figSway.z ) )' : 'figSway - o_ * min( 0., dot( o_, figSway ) ) * .85'};      // cloth is stopped by the body, it swings away from it
      transformed += ( s_ + o_ * figWave.y * ( .5 + .5 * sin( figWave.x + p_ ) ) ) * w_ * m_; }`);
  let f = 'uniform sampler2D figWeave; varying float vFold;\n' + sh.fragmentShader;
  if (c.low) f = has(f, '#include <aomap_fragment>', '#include <aomap_fragment>\n      { float low_ = .55 + .45 * vFold; reflectedLight.indirectDiffuse *= low_; reflectedLight.indirectSpecular *= low_; }');
  const deep = (c.deep || [.45, .7]).map(v => v.toFixed(2));
  if (c.folds) {      // in light cloth the light goes from fold to fold: the deeper ones stay lighter than in dark cloth
    f = has(f, '#include <normal_fragment_maps>', `vec4 fold_ = texture2D( normalMap, vNormalMapUv ), yarn_ = texture2D( figWeave, vNormalMapUv * ${c.weave[0].toFixed(1)} / 16. ); vec2 dir_ = fold_.xy * 2. - 1.;${c.pale ? ` dir_ *= 1. - ${c.pale.toFixed(2)} * smoothstep( .15, .5, diffuseColor.g );` : ''}
      ${c.leg ? `bool cloth_ = vNormalMapUv.x < .652 || vNormalMapUv.y < .766; if ( cloth_ ) dir_ = mix( dir_, texelRoughness.rb * 2. - 1., vFold );` : ''}
      dir_ = dir_ * normalScale + ( yarn_.xy * 2. - 1. ) * ${c.weave[1].toFixed(2)}${c.leg ? '' : ' * vFold; yarn_ = mix( vec4( 1., 1., 1., .5 ), yarn_, vFold )'};
      normal = normalize( tbn * vec3( dir_, sqrt( max( .06, 1. - dot( dir_, dir_ ) ) ) ) );
      float shade_ = pow( fold_.b, 1. - .6 * smoothstep( .15, .6, diffuseColor.g ) ) * mix( 1., yarn_.b, .45 ), up_ = dot( normal - normalize( vNormal ), ( viewMatrix * vec4( 0., 1., 0., 0. ) ).xyz ); diffuseColor.rgb *= mix( 1., shade_, ${deep[0]} ) * ( .86 + .28 * yarn_.a );`);
    f = has(f, '#include <aomap_fragment>', `#include <aomap_fragment>
      { // in the shade light still comes more from above and from the side of the sun: a fold is seen there too. Cloth with loose threads is a little lighter at its outline
        float side_ = 0., rim_ = 1. - saturate( dot( normal, normalize( vViewPosition ) ) );
        #if NUM_DIR_LIGHTS > 0
        side_ = dot( normal - normalize( vNormal ), directionalLights[ 0 ].direction );
        #endif
        vec3 around_ = reflectedLight.indirectDiffuse * mix( 1., shade_, ${deep[1]} ) * clamp( 1. + 1.1 * up_ + .7 * side_, .3, 2. ); reflectedLight.indirectDiffuse = around_${c.fuzz ? ` * ( 1. + rim_ * rim_ * rim_ * ${c.fuzz.toFixed(3)} / max( diffuseColor.rgb, vec3( .02 ) ) )` : ''}; }
      reflectedLight.indirectSpecular *= shade_; reflectedLight.directSpecular *= shade_;`);
    if (c.gloss) f = has(f, '#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>\n      roughnessFactor *= ${c.gloss.toFixed(2)};`);
    if (c.leg) f = has(f, '#include <metalnessmap_fragment>', 'float metalnessFactor = metalness; if ( vMetalnessMapUv.x < .652 || vMetalnessMapUv.y < .766 ) metalnessFactor = 0.; else metalnessFactor *= texelRoughness.b;');      // blue is metal only on belt and buckle
  }
  sh.fragmentShader = f;
}
