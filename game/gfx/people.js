// Skin, hair, fur and cloth. The light model of the engine stays, each kind of material gets one or two things it really does with light.
// Use inside onBeforeCompile:  sh.fragmentShader = asPeople( sh.fragmentShader, kindOf( material.name ) )   and put the kind into the cache key.
import * as THREE from '../lib/three.js';

const KIND = [[/skin/, 'SKIN'], [/hair|beard|brows|lashes/, 'HAIR'], [/coat/, 'FUR'], [/shirt|tee|trousers|jacket|straps|cap|hat|bow|cloth/, 'CLOTH']];
export const kindOf = name => (KIND.find(([re]) => re.test(name || '')) || [0, ''])[1];

// nl_, nv_: how far the surface looks towards the light and the eye. back_: the light stands behind the figure. All of it runs once per lamp, so keep it short
const LOOK = {
  // light travels a little way under the skin: the edge of the shadow gets soft and warm, thin edges glow against the sun. A second, sharper highlight for the natural shine
  SKIN: `vec3 w_ = vec3( .24, .08, .04 ), soft_ = .96 * pow( saturate( ( nl_ + w_ ) / ( 1. + w_ ) ), vec3( 1.15 ) );
    PhysicalMaterial shine_ = material; shine_.roughness = max( material.roughness * .6, .08 );
    reflectedLight.directSpecular += irradiance * .3 * BRDF_GGX( directLight.direction, geometryViewDir, geometryNormal, shine_ );
    reflectedLight.directDiffuse += directLight.color * ( soft_ + pow( back_, 3. ) * edge_ * edge_ * vec3( .5, .15, .07 ) ) * BRDF_Lambert( material.diffuseColor );`,
  // strands shine across their direction: one narrow white highlight and one wide one in the colour of the hair. The strands run down over the head
  HAIR: `vec3 up_ = ( viewMatrix * vec4( 0., 1., 0., 0. ) ).xyz, t_ = normalize( up_ - geometryNormal * dot( up_, geometryNormal ) + vec3( 1e-4 ) ), h_ = normalize( directLight.direction + geometryViewDir );
    float a_ = dot( normalize( t_ + geometryNormal * .1 ), h_ ), b_ = dot( normalize( t_ - geometryNormal * .2 ), h_ ), lit_ = saturate( nl_ * .8 + .2 );
    reflectedLight.directSpecular += directLight.color * lit_ * ( .012 * pow( max( 1. - a_ * a_, 0. ), 40. ) + .22 * pow( max( 1. - b_ * b_, 0. ), 9. ) * material.diffuseColor );
    reflectedLight.directDiffuse += directLight.color * ( saturate( ( nl_ + .25 ) / 1.25 ) + pow( back_, 4. ) * edge_ * edge_ * edge_ * 2.5 ) * BRDF_Lambert( material.diffuseColor );`,
  // short fur: the tips catch light at the outline of the body
  FUR: `reflectedLight.directSpecular += irradiance * .7 * BRDF_GGX( directLight.direction, geometryViewDir, geometryNormal, material );
    reflectedLight.directDiffuse += directLight.color * ( saturate( ( nl_ + .18 ) / 1.18 ) * BRDF_Lambert( material.diffuseColor ) + edge_ * edge_ * edge_ * saturate( nl_ * .6 + .4 ) * ( material.diffuseColor * .5 + .02 ) * RECIPROCAL_PI );`,
  // woven cloth: a little fuzz at the outline, softer shadow edge
  CLOTH: `reflectedLight.directSpecular += irradiance * BRDF_GGX( directLight.direction, geometryViewDir, geometryNormal, material );
    reflectedLight.directDiffuse += directLight.color * ( saturate( ( nl_ + .1 ) / 1.1 ) * BRDF_Lambert( material.diffuseColor ) + edge_ * edge_ * edge_ * edge_ * saturate( nl_ * .6 + .4 ) * ( material.diffuseColor * .5 + .015 ) * RECIPROCAL_PI );`
};
const SPEC = 'reflectedLight.directSpecular += irradiance * BRDF_GGX( directLight.direction, geometryViewDir, geometryNormal, material );', DIFF = 'reflectedLight.directDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );';
export function asPeople(fragmentShader, kind) {
  const c = THREE.ShaderChunk.lights_physical_pars_fragment; if (!LOOK[kind] || !c.includes(SPEC) || !c.includes(DIFF)) return fragmentShader;
  const head = 'float nl_ = dot( geometryNormal, directLight.direction ), nv_ = saturate( dot( geometryNormal, geometryViewDir ) ), back_ = saturate( - dot( geometryViewDir, directLight.direction ) ), edge_ = 1. - nv_;\n    ';
  return fragmentShader.replace('#include <lights_physical_pars_fragment>', c.replace(SPEC, kind === 'SKIN' ? SPEC : '').replace(DIFF, head + LOOK[kind]));
}

/* ================= beards and cropped hair that grow out of the skin ================= */
let hairTex = null;
function strands() {
  if (hairTex) return hairTex;
  let s = 31337; const r = () => (s = (s * 16807) % 2147483647) / 2147483647, N = 256, h = new Float32Array(N * N), g = new Float32Array(N * N).fill(.5), R = 2.3;
  for (let i = 0; i < 6200; i++) { const x = r() * N, y = r() * N, H = .45 + .55 * Math.sqrt(r()), tn = r(); for (let dy = -3; dy <= 3; dy++) for (let dx = -3; dx <= 3; dx++) { const px = (Math.floor(x) + dx + N) % N, py = (Math.floor(y) + dy + N) % N, q = Math.hypot(Math.floor(x) + dx + .5 - x, Math.floor(y) + dy + .5 - y), v = H * (1 - q / R), k = py * N + px; if (v > h[k]) { h[k] = v; g[k] = tn; } } }
  const d = new Uint8Array(N * N * 4); for (let i = 0; i < N * N; i++) { d[i * 4] = h[i] * 255; d[i * 4 + 1] = g[i] * 255; d[i * 4 + 3] = 255; }
  hairTex = new THREE.DataTexture(d, N, N); hairTex.wrapS = hairTex.wrapT = THREE.RepeatWrapping; hairTex.magFilter = THREE.LinearFilter; hairTex.minFilter = THREE.LinearMipmapLinearFilter; hairTex.generateMipmaps = true; hairTex.anisotropy = 4; hairTex.needsUpdate = true; return hairTex;
}

// The skin mesh carries the hair length in its vertex colour (red = beard, green = head hair, full scale 5 cm).
export function growHair(skin, { beard = ['#1d130c', '#4a3322'], hair = beard, shells = 16 } = {}) {
  const src = skin.geometry, col = src.attributes.color; if (!col || !skin.isSkinnedMesh) return null;
  const S = new THREE.Vector3().setFromMatrixColumn(skin.skeleton.boneInverses[0], 0).length() || 1;   // compressed meshes keep their scale in the bind matrices
  const idx = src.index, use = new Map(), tris = [];
  for (let i = 0; i < idx.count; i += 3) { const t = [idx.getX(i), idx.getX(i + 1), idx.getX(i + 2)]; if (t.some(v => col.getX(v) > .012 || col.getY(v) > .012)) tris.push(t.map(v => { if (!use.has(v)) use.set(v, use.size); return use.get(v); })); }
  if (!tris.length) return null;
  const list = [...use.keys()], n = list.length, order = []; for (let k = 0; k < shells; k++) if (k % 4 === 3) order.push(k); const coarse = order.length; for (let k = 0; k < shells; k++) if (k % 4 !== 3) order.push(k);
  const stack = (a, size) => { const o = new Float32Array(n * shells * size); for (let k = 0; k < shells; k++) for (let i = 0; i < n; i++) for (let c = 0; c < size; c++) o[(k * n + i) * size + c] = a.getComponent(list[i], c); return new THREE.BufferAttribute(o, size); };
  const g = new THREE.BufferGeometry(); g.setAttribute('position', stack(src.attributes.position, 3)); g.setAttribute('normal', stack(src.attributes.normal, 3)); g.setAttribute('skinWeight', stack(src.attributes.skinWeight, 4));
  { const si = new Uint16Array(n * shells * 4), a = src.attributes.skinIndex; for (let k = 0; k < shells; k++) for (let i = 0; i < n; i++) for (let c = 0; c < 4; c++) si[(k * n + i) * 4 + c] = a.getComponent(list[i], c); g.setAttribute('skinIndex', new THREE.BufferAttribute(si, 4)); }
  { const f = new Float32Array(n * shells * 3); for (let k = 0; k < shells; k++) for (let i = 0; i < n; i++) { const o = (k * n + i) * 3; f[o] = col.getX(list[i]) * .05; f[o + 1] = col.getY(list[i]) * .05; f[o + 2] = (order[k] + 1) / shells; } g.setAttribute('aFur', new THREE.BufferAttribute(f, 3)); }
  const ix = new Uint32Array(tris.length * 3 * shells); for (let k = 0; k < shells; k++) tris.forEach((t, i) => { for (let c = 0; c < 3; c++) ix[(k * tris.length + i) * 3 + c] = t[c] + k * n; }); g.setIndex(new THREE.BufferAttribute(ix, 1));
  if (src.morphAttributes.position) { g.morphAttributes.position = src.morphAttributes.position.map(a => stack(a, 3)); g.morphTargetsRelative = src.morphTargetsRelative; }
  const m = new THREE.MeshStandardMaterial({ roughness: .5, envMapIntensity: .8, defines: { ENV_NOOCC: '', ENV_SOAK: '.45' } }), c = h => ({ value: new THREE.Color(h) });
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, { uFur: { value: strands() }, uS: { value: S }, uB0: c(beard[0]), uB1: c(beard[1]), uH0: c(hair[0]), uH1: c(hair[1]) });
    sh.vertexShader = 'attribute vec3 aFur; uniform float uS; varying vec3 vFP; varying vec3 vFN; varying vec3 vFur;\n' + sh.vertexShader.replace('#include <begin_vertex>', `
      vec3 transformed = position; { vec3 n0 = normalize(normal); float isB = step(aFur.y, aFur.x), L = max(aFur.x, aFur.y), s = aFur.z;
        vec3 off = mix(n0 * .72 * s + vec3(0., -.10, -.62) * s * s, n0 * .50 * s + vec3(0., -.70, .16) * (s * .45 + s * s * .55), isB) * L; transformed += off / uS; vFP = position * uS; vFN = normal; vFur = vec3(isB, L, s); }`);
    sh.fragmentShader = 'uniform sampler2D uFur; uniform vec3 uB0, uB1, uH0, uH1; varying vec3 vFP; varying vec3 vFN; varying vec3 vFur; float hairV_ = .5;\n' + sh.fragmentShader.replace('#include <color_fragment>', `
      vec3 an_ = abs(vFN); vec2 fu_ = an_.x > an_.y && an_.x > an_.z ? vFP.zy : (an_.y > an_.z ? vFP.xz : vFP.xy); vec2 hr_ = texture2D(uFur, fu_ * 13., -1.2).rg;
      float s_ = vFur.z, dens_ = smoothstep(.0002, .0070, vFur.y) * 1.08; if (hr_.g > dens_ || hr_.r < s_ * .94 || vFur.y < .0004) discard; hairV_ = hr_.g;
      vec3 c0_ = mix(uH0, uB0, vFur.x), c1_ = mix(uH1, uB1, vFur.x); diffuseColor.rgb = mix(c0_, c1_, clamp(pow(max(s_, 0.), .7) * (.45 + .95 * fract(hr_.g * 7.3)), 0., 1.));`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
      { vec3 dn_ = normalize((viewMatrix * vec4(0., -1., 0., 0.)).xyz); normal = normalize(normal + dn_ * (fract(hairV_ * 13.7) - .5) * .9); }`);
    sh.fragmentShader = asPeople(sh.fragmentShader, 'HAIR');
  };
  m.customProgramCacheKey = () => 'hairshells';
  const h = new THREE.SkinnedMesh(g, m); h.bind(skin.skeleton, skin.bindMatrix); h.frustumCulled = false; h.receiveShadow = true; h.castShadow = false; h.raycast = () => {}; h.name = 'hair_shells';
  skin.parent.add(h); h.position.copy(skin.position); h.quaternion.copy(skin.quaternion); h.scale.copy(skin.scale);
  const all = tris.length * 3 * shells, few = tris.length * 3 * coarse; let near = true;
  return { mesh: h, detail(on) { if (on !== near) { near = on; g.setDrawRange(0, on ? all : few); } } };
}

/* ================= pores you can see up close (not on phones) ================= */
let poreTex = null;
function pores() {
  if (poreTex) return poreTex;
  let s = 77123; const r = () => (s = (s * 16807) % 2147483647) / 2147483647, N = 256, h = new Float32Array(N * N), at = (x, y) => h[((y + N) % N) * N + (x + N) % N];
  for (let o = 0, f = 16, a = .5; o < 3; o++, f *= 2, a *= .5) { const g = Array.from({ length: f * f }, r); for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const u = x / N * f, v = y / N * f, i = u | 0, j = v | 0, e = u - i, w = v - j, q = (a_, b_) => g[(b_ % f) * f + a_ % f], E = e * e * (3 - 2 * e), W = w * w * (3 - 2 * w); h[y * N + x] += a * ((q(i, j) * (1 - E) + q(i + 1, j) * E) * (1 - W) + (q(i, j + 1) * (1 - E) + q(i + 1, j + 1) * E) * W); } }
  for (let i = 0; i < 1500; i++) { const x = r() * N, y = r() * N, R = 1.5 + r() * 1.5, d = .5 + r() * .7; for (let dy = -4; dy <= 4; dy++) for (let dx = -4; dx <= 4; dx++) { const px = Math.floor(x) + dx, py = Math.floor(y) + dy, q = Math.hypot(px + .5 - x, py + .5 - y) / R; if (q < 1.6) h[((py + N) % N) * N + (px + N) % N] -= d * Math.exp(-q * q * 2) * .55; } }
  const d = new Uint8Array(N * N * 4); for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const nx = at(x - 1, y) - at(x + 1, y), ny = at(x, y - 1) - at(x, y + 1), l = Math.hypot(nx, ny, 1), i = (y * N + x) * 4; d[i] = (nx / l * .5 + .5) * 255; d[i + 1] = (ny / l * .5 + .5) * 255; d[i + 2] = (1 / l * .5 + .5) * 255; d[i + 3] = 255; }
  poreTex = new THREE.DataTexture(d, N, N); poreTex.wrapS = poreTex.wrapT = THREE.RepeatWrapping; poreTex.magFilter = THREE.LinearFilter; poreTex.minFilter = THREE.LinearMipmapLinearFilter; poreTex.generateMipmaps = true; poreTex.anisotropy = 4; poreTex.needsUpdate = true; return poreTex;
}
export function withPores(sh) {
  sh.uniforms.uPore = { value: pores() };
  sh.fragmentShader = 'uniform sampler2D uPore;\n' + sh.fragmentShader.replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
      #ifdef USE_MAP
      { vec3 pn_ = texture2D(uPore, vMapUv * 19.).xyz * 2. - 1.; vec3 t_ = normalize(cross(normal, vec3(.13, .97, .21))), b_ = cross(normal, t_); normal = normalize(normal + (t_ * pn_.x + b_ * pn_.y) * .42); }
      #endif`);
}

/* ================= faces: blinking, talking, smiling ================= */
// Expression targets exported from Blender, in this order when names were stripped by compression.
const KEYS = ['blink', 'open', 'smile', 'brow'];
export function faceOf(model) {
  const ms = []; model.traverse(o => { if (o.isMesh && o.morphTargetInfluences && o.morphTargetInfluences.length) ms.push(o); }); if (!ms.length) return null;
  const at = (m, k) => { const d = m.morphTargetDictionary; return d && d[k] !== undefined ? d[k] : KEYS.indexOf(k); };
  const v = { blink: 0, open: 0, smile: 0, brow: 0 }; let next = 1 + Math.random() * 3, t0 = -9, ph = Math.random() * 9;
  return {
    v, add(m) { if (m.morphTargetInfluences) ms.push(m); },
    // talk = 0..1, mood = resting smile
    update(tt, dt, talk = 0, mood = .15, mouth = null) {
      if (tt > next) { t0 = tt; next = tt + (Math.random() < .18 ? .28 : 2.2 + Math.random() * 4.2); }
      const b = tt - t0; v.blink = b < .07 ? b / .07 : b < .11 ? 1 : b < .21 ? 1 - (b - .11) / .10 : 0;
      const q = tt * 1.0 + ph, syl = Math.max(0, Math.sin(q * 15.7) * .55 + Math.sin(q * 9.3 + 1.3) * .45 + Math.sin(q * 23.1 + .4) * .25), pause = Math.max(0, Math.min(1, Math.sin(q * 1.9) * 1.6 + 1.05));
      const k = 1 - Math.exp(-dt * (mouth ? 30 : 16)), want = mouth ? mouth.open * (.86 - .2 * mouth.wide) : talk * pause * (.10 + .62 * syl); v.open += (want - v.open) * k; v.smile += (mood + talk * .18 * Math.sin(q * 2.3) + (mouth ? mouth.wide * .25 : 0) - v.smile) * k * .3; v.brow += (talk * Math.max(0, Math.sin(q * 1.3 + 2)) * .75 - v.brow) * k * .3;
      for (const m of ms) for (const key of KEYS) { const i = at(m, key); if (i >= 0 && i < m.morphTargetInfluences.length) m.morphTargetInfluences[i] = v[key]; }
    }
  };
}
