// The shade of trees, bushes and houses far away. The shadow picture of the sun (sky.js) reaches some 40 metres, beyond it trees used to stand in full light without any shadow.
// Here the island is drawn once from above: how high crowns and roofs reach, and where they begin. When land.js works out how the hills shade each other, it looks at this picture as well.
// So all this shade lies in a picture that is read anyway: it costs nothing while the game runs, on phones neither, and wanders with the sun.
import * as THREE from '../lib/three.js';
import { GROUND, every } from './core.js';
import { AREA } from './terrain.js';

const none = new THREE.DataTexture(new Uint8Array([0, 0, 0, 0]), 1, 1); none.needsUpdate = true;
// r: top, g: underside (its negative), both in metres above the sea. news: true once the picture is there
export const CROWNS = { value: none, news: false };
const W = AREA.x1 - AREA.x0, D = AREA.z1 - AREA.z0, FLOOR = 40;

// what a plant looks like from below, as shares of its size: middle of the crown, half its height, its radius
const FORMS = { pines: [.82, .15, .30], wood: [.80, .17, .27], grove: [.70, .22, .40], bushes: [.40, .42, .46], pears: [.45, .5, .5], agaves: [.3, .3, .5], wild: [.5, .5, .3] };
function crowns(MAP) {
  const list = []; for (const [k, [mid, half, wide]] of Object.entries(FORMS)) for (const p of (k === 'wood' ? MAP.wood : MAP.plants[k]) || []) if (p.size > .75) list.push(p.x, p.z, p.y + p.size * mid, wide * p.size, half * p.size, p.y);
  const g = new THREE.InstancedBufferGeometry(), a = new THREE.InstancedInterleavedBuffer(new Float32Array(list), 6); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
  g.setAttribute('place', new THREE.InterleavedBufferAttribute(a, 3, 0)); g.setAttribute('form', new THREE.InterleavedBufferAttribute(a, 3, 3)); g.instanceCount = list.length / 6; return g;
}
const TO = `( ( p - vec2( ${AREA.x0}., ${AREA.z0}. ) ) / vec2( ${W}., ${D}. ) ) * 2. - 1.`;
// plants: the lists of flora.js (MAP), which come a few pictures after the start
export function buildFarShade(renderer, world, MAP) {
  const mix = { depthTest: false, depthWrite: false, blending: THREE.CustomBlending, blendEquation: THREE.MaxEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, side: THREE.DoubleSide };
  const tree = new THREE.ShaderMaterial({ ...mix, vertexShader: `attribute vec3 place, form; varying vec4 vC; varying vec2 vQ; void main() { vQ = position.xy; vC = vec4( place.z, form ); vec2 p = place.xy + position.xy * max( form.x, .4 ); gl_Position = vec4( ${TO}, 0., 1. ); }`,
    fragmentShader: 'varying vec4 vC; varying vec2 vQ; void main() { float q = 1. - dot( vQ, vQ ); if ( q < 0. ) discard; q = sqrt( q ); gl_FragColor = vec4( vC.x + vC.z * q, - max( vC.x - vC.z * q, vC.w ), 0., 1. ); }' });
  const roof = new THREE.ShaderMaterial({ ...mix, vertexShader: `varying float vY; void main() { vec4 w = modelMatrix * vec4( position, 1. ); vec2 p = w.xz; vY = w.y; gl_Position = vec4( ${TO}, 0., 1. ); }`, fragmentShader: `varying float vY; void main() { gl_FragColor = vec4( vY, ${FLOOR}., 0., 1. ); }` });
  let wait = 0; every(() => {
    if (CROWNS.news || CROWNS.value !== none || !MAP.plants || !MAP.plants.wild || ++wait < 20) return;
    const old = renderer.getRenderTarget(), ac = renderer.autoClear, au = renderer.shadowMap.autoUpdate, nu = renderer.shadowMap.needsUpdate, eye = new THREE.Camera(), colour = renderer.getClearColor(new THREE.Color()), alpha = renderer.getClearAlpha();
    const rt = new THREE.WebGLRenderTarget(1024, 672, { type: THREE.HalfFloatType, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false }), one = new THREE.Mesh(crowns(MAP), tree); one.frustumCulled = false;
    renderer.autoClear = renderer.shadowMap.autoUpdate = renderer.shadowMap.needsUpdate = false; renderer.setRenderTarget(rt); renderer.setClearColor(0x000000, 0); renderer.clear(true, false, false); renderer.render(one, eye);
    // houses, walls, boats on the beach: everything solid that throws a shadow and does not walk about
    const still = []; world.updateMatrixWorld(); world.traverse(o => { if (o.isMesh && o.castShadow && !o.isSkinnedMesh && !o.isInstancedMesh && !o.geometry.isInstancedBufferGeometry && !o.customDepthMaterial && !GROUND.includes(o)) { let p = o; while (p && !p.isSkinnedMesh && !p.userData.moves) p = p.parent; if (!p) still.push(o); } });
    const part = new THREE.Mesh(one.geometry, roof); part.frustumCulled = part.matrixAutoUpdate = part.matrixWorldAutoUpdate = false; for (const o of still) { part.geometry = o.geometry; part.matrixWorld.copy(o.matrixWorld); renderer.render(part, eye); }
    renderer.setRenderTarget(old); renderer.setClearColor(colour, alpha); renderer.autoClear = ac; renderer.shadowMap.autoUpdate = au; renderer.shadowMap.needsUpdate = nu; one.geometry.dispose(); tree.dispose(); roof.dispose(); CROWNS.value = rt.texture; CROWNS.news = true;
  });
}
