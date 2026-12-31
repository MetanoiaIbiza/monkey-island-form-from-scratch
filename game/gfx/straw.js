// Heaps of straw below high places: whoever leaps from there lands softly. HEAPS: where they lie, parkour.js looks for them.
import * as THREE from '../lib/three.js';
import { H, fbm, seeded } from './terrain.js';
import { every } from './core.js';

export const HEAPS = [];
const PLACES = [[-156.6, -4.2], [121.6, 29.4], [-26.2, 53.4]];      // below the watch tower, in front of the church, on the threshing floor of the farm
const SIZE = 1.55, HIGH = 1.05;
function mound(R) {      // a round heap with a soft top, uneven all around
  const g = new THREE.SphereGeometry(1, 30, 14, 0, Math.PI * 2, 0, Math.PI / 2), p = g.attributes.position, uv = g.attributes.uv, c = new Float32Array(p.count * 3), o = R() * 50;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), y = p.getY(i), z = p.getZ(i), a = Math.atan2(z, x), n = fbm(Math.cos(a) * 1.7 + o, Math.sin(a) * 1.7 + y * 2, 3), l = Math.hypot(x, z), k = SIZE * (1 + .20 * n) * (1 + .16 * (1 - y));
    p.setXYZ(i, x * k, Math.pow(y, .8) * HIGH * (1 + .13 * fbm(x * 2.6 + o, z * 2.6, 3)) - (l > .97 ? .12 : 0), z * k); const s = .56 + .46 * y + .22 * n + R() * .07; c.set([1.02 * s, .97 * s, .92 * s], i * 3); uv.setXY(i, (x * k + y * .45) * .72, (z * k - y * .6) * .72);
  }
  g.setAttribute('color', new THREE.BufferAttribute(c, 3)); g.computeVertexNormals(); return g;
}
// thousands of loose stalks as a picture: colour, and the same as heights so that the light catches them. Lighter ones lie on top
function stalks(R) {
  const W = 512, g = document.createElement('canvas').getContext('2d'), b = document.createElement('canvas').getContext('2d'); for (const c of [g, b]) { c.canvas.width = c.canvas.height = W; c.lineCap = 'round'; } g.fillStyle = '#4a3a20'; b.fillStyle = '#000'; g.fillRect(0, 0, W, W); b.fillRect(0, 0, W, W);
  for (let i = 0, n = 5200; i < n; i++) {
    const k = i / n, x = R() * W, y = R() * W, a = (R() + R() + R() - 1.5) * 1.5 + (R() < .3 ? 1.4 : .1), l = 14 + R() * 34, X = Math.cos(a) * l, Y = Math.sin(a) * l, l0 = (.34 + .5 * k) * (.72 + .5 * R()), w = 1.1 + R() * 1.5; g.lineWidth = b.lineWidth = w;
    g.strokeStyle = `rgb(${Math.min(255, 262 * l0) | 0},${Math.min(255, 218 * l0) | 0},${(134 + 34 * R()) * l0 | 0})`; b.strokeStyle = `rgba(255,255,255,${(.12 + .5 * k * R()).toFixed(2)})`;
    for (const u of [-W, 0, W]) for (const v of [-W, 0, W]) { if (x + u < -50 || x + u > W + 50 || y + v < -50 || y + v > W + 50) continue; for (const c of [g, b]) { c.beginPath(); c.moveTo(x + u - X / 2, y + v - Y / 2); c.lineTo(x + u + X / 2, y + v + Y / 2); c.stroke(); } }
  }
  const t = [g, b].map(c => { const m = new THREE.CanvasTexture(c.canvas); m.wrapS = m.wrapT = THREE.RepeatWrapping; m.anisotropy = 4; return m; }); t[0].colorSpace = THREE.SRGBColorSpace; return t;
}
export function strawHeap(world) {
  const R = seeded(88), N = 900, [map, bumpMap] = stalks(seeded(31)), stalk = new THREE.BoxGeometry(.011, .011, .46), mat = new THREE.MeshStandardMaterial({ map, bumpMap, bumpScale: 1.6, vertexColors: true, roughness: .95 }), thin = new THREE.MeshStandardMaterial({ color: '#ffffff', roughness: .9 }), m = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), one = new THREE.Vector3(1, 1, 1), v = new THREE.Vector3(), col = new THREE.Color();
  for (const [x, z] of PLACES) {
    const y = H(x, z), root = new THREE.Group(), body = new THREE.Mesh(mound(R), mat), hair = new THREE.InstancedMesh(stalk, thin, N); root.position.set(x, y, z); root.add(body, hair); world.add(root); body.castShadow = body.receiveShadow = hair.receiveShadow = true;
    hair.onBeforeRender = (r, s, cam) => { hair.count = v.setFromMatrixPosition(cam.matrixWorld).distanceToSquared(root.position) < 700 ? N : 0; };      // beyond 26 m the picture on the heap says it all
    const p = body.geometry.attributes.position, nn = body.geometry.attributes.normal;
    for (let i = 0; i < N; i++) {      // single stalks lie on the heap, a few on the ground around it
      const far = i > N * .84, a = R() * 6.283, k = Math.floor(R() * p.count);
      if (far) { const l = SIZE * (1.1 + R() * .55), u = Math.cos(a) * l, w = Math.sin(a) * l; v.set(u, H(x + u, z + w) - y + .015, w); e.set(0, R() * 6.283, 0); } else { v.fromBufferAttribute(p, k); e.set((R() - .5) * 1.5 - nn.getZ(k) * .5, R() * 6.283, (R() - .5) * .5); }
      hair.setMatrixAt(i, m.compose(v, q.setFromEuler(e), one)); hair.setColorAt(i, col.setHSL(.105 + R() * .025, .30 + R() * .16, .34 + R() * .28));
    }
    const heap = { x, y, z, r: SIZE, k: 0, hit() { heap.k = 1; } }; HEAPS.push(heap);
    every((dt, tt) => { if (!heap.k) return; heap.k = Math.max(0, heap.k - dt * 1.4); const s = heap.k * heap.k; root.scale.set(1 + .16 * s, 1 - .42 * s + .05 * Math.sin(heap.k * 14) * s, 1 + .16 * s); });
  }
}
