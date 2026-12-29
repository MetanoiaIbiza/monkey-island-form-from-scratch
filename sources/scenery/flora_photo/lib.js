import * as THREE from 'three'; import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
export { THREE }; const L = new GLTFLoader(), TL = new THREE.TextureLoader();
export const renderer = new THREE.WebGLRenderer({ alpha: true, preserveDrawingBuffer: true, antialias: false }); renderer.setClearColor(0, 0); document.body.append(renderer.domElement);
const tex = async (u, srgb) => { const t = await TL.loadAsync(u); t.flipY = false; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; t.colorSpace = THREE.NoColorSpace; return t; };
// every material draws one of: 0 colour (as stored), 1 normal in the view, 2 depth, 3 leaf (red) or wood
export const mode = { value: 0 }, range = { value: new THREE.Vector2(0, 1) };
export const mat = (map, alpha, nor, leaf, tint = [1, 1, 1], sat = 1) => new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: { map: { value: map }, al: { value: alpha }, nor: { value: nor }, leaf: { value: leaf }, tint: { value: new THREE.Vector3(...tint) }, sat: { value: sat }, mode, range },
  vertexShader: 'varying vec2 vUv; varying vec3 vN, vP; varying float vR; void main() { vUv = uv; mat4 m = modelViewMatrix;\n#ifdef USE_INSTANCING\nm = m * instanceMatrix;\nvR = fract( sin( dot( instanceMatrix[ 3 ].xyz, vec3( 12.98, 78.2, 37.7 ) ) ) * 4375.5 );\n#else\nvR = .5;\n#endif\n vN = mat3( m ) * normal; vec4 p = m * vec4( position, 1. ); vP = p.xyz; gl_Position = projectionMatrix * p; }',
  fragmentShader: `uniform sampler2D map, al, nor; uniform float leaf, sat; uniform vec3 tint; uniform int mode; uniform vec2 range; varying vec2 vUv; varying vec3 vN, vP; varying float vR;
  void main() { if ( ${alpha ? 'texture2D( al, vUv ).r < .45' : 'false'} ) discard; vec3 n = normalize( vN ); if ( ! gl_FrontFacing ) n = -n;
    ${nor ? 'vec3 q0 = dFdx( vP ), q1 = dFdy( vP ); vec2 s0 = dFdx( vUv ), s1 = dFdy( vUv ); vec3 p1 = cross( q1, n ), p0 = cross( n, q0 ), T = p1 * s0.x + p0 * s1.x, B = p1 * s0.y + p0 * s1.y; float d = max( dot( T, T ), dot( B, B ) ); if ( d > 0. ) { vec3 t = texture2D( nor, vUv ).xyz * 2. - 1.; d = inversesqrt( d ); n = normalize( T * d * t.x - B * d * t.y + n * max( t.z, .2 ) ); } if ( n.z < 0. ) n.z = -n.z;' : ''}
    vec3 c = ${map ? 'texture2D( map, vUv ).rgb' : 'vec3( 1. )'} * tint; c = mix( vec3( dot( c, vec3( .3, .59, .11 ) ) ), c, sat ) * ( .88 + .24 * vR );
    gl_FragColor = vec4( mode == 0 ? c : mode == 1 ? n * .5 + .5 : mode == 2 ? vec3( clamp( ( -vP.z - range.x ) / ( range.y - range.x ), 0., 1. ) ) : vec3( min( leaf, 1. ), 1. - min( leaf, 1. ), max( leaf - 1., 0. ) ), 1. ); }` });
export async function load(a, pick = {}) {   // meshes of a model with their own pictures
  const g = await L.loadAsync(`/dl/${a}/${a}.gltf`), out = {}, base = `/dl/${a}/`;
  const t = {}; const T = u => t[u] ||= tex(u);
  const meshes = []; g.scene.updateMatrixWorld(true); g.scene.traverse(o => { if (o.isMesh) meshes.push(o); });
  for (const o of meshes) { const m = o.material, n = m.name, cut = pick.cut ? pick.cut(n) : null; const map = pick.map && cut ? await T(base + pick.map) : (m.map && (m.map.colorSpace = THREE.NoColorSpace, m.map.needsUpdate = true, m.map)); const s = { ...pick, ...(pick.of ? pick.of(n) : {}) };
    const M = mat(map, cut ? await T(base + cut) : null, m.normalMap, s.leaf ?? (cut ? 1 : 0), s.tint, s.sat); const k = o.parent && o.parent.isGroup && o.parent.name && o.parent.name !== 'Scene' && meshes.filter(q => q.parent === o.parent).length > 1 ? o.parent.name : o.name; (out[k] ||= []).push({ geo: o.geometry, mat: M, m: o.matrixWorld.clone().setPosition(0, 0, 0) }); }
  return out;
}
export const place = (scene, parts, list) => { for (const q of parts) { const m = new THREE.InstancedMesh(q.geo, q.mat, list.length); list.forEach((l, i) => m.setMatrixAt(i, l.clone().multiply(q.m))); m.frustumCulled = false; scene.add(m); } };
export const M4 = (p, r, s) => new THREE.Matrix4().compose(new THREE.Vector3(...p), new THREE.Quaternion().setFromEuler(new THREE.Euler(...r, 'YXZ')), new THREE.Vector3().setScalar(s));
export async function shoot(scene, name, w, h, W, H, cx = 0, cy = 0, only) {   // orthographic, W x H units around cx, cy
  renderer.setSize(w, h, false); const c = new THREE.OrthographicCamera(-W / 2, W / 2, H / 2, -H / 2, 0, 200); c.position.set(cx, cy, 100); c.updateMatrixWorld(); const b = new THREE.Box3().setFromObject(scene); range.value.set(100 - b.max.z, 100 - b.min.z);
  for (const [i, k] of ['c', 'n', 'd', 'l'].entries()) { if (only && !only.includes(k)) continue; mode.value = i; renderer.render(scene, c); await save(`${name}_${k}.png`, renderer.domElement.toDataURL('image/png')); }
  console.log(name, 'ok'); }
renderer.outputColorSpace = THREE.LinearSRGBColorSpace;
