// Heaps of straw below high places: whoever leaps from there lands softly. HEAPS: where they lie, parkour.js looks for them.
import * as THREE from '../lib/three.js';
import { H, fbm, seeded } from './terrain.js';
import { every } from './core.js';

export const HEAPS = [];
const PLACES = [[-156.6, -4.2], [121.6, 29.4], [-26.2, 53.4]];      // below the watch tower, in front of the church, on the threshing floor of the farm
const SIZE = 1.55, HIGH = 1.05;
function mound(R) {      // a round heap with a soft top, uneven all around
  const g = new THREE.SphereGeometry(1, 30, 14, 0, Math.PI * 2, 0, Math.PI / 2), p = g.attributes.position, c = new Float32Array(p.count * 3), o = R() * 50;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), y = p.getY(i), z = p.getZ(i), a = Math.atan2(z, x), n = fbm(Math.cos(a) * 1.7 + o, Math.sin(a) * 1.7 + y * 2, 3), l = Math.hypot(x, z), k = SIZE * (1 + .20 * n) * (1 + .16 * (1 - y));
    p.setXYZ(i, x * k, Math.pow(y, .8) * HIGH * (1 + .13 * fbm(x * 2.6 + o, z * 2.6, 3)) - (l > .97 ? .12 : 0), z * k); const s = .50 + .42 * y + .22 * n + R() * .07; c.set([.93 * s, .71 * s, .36 * s], i * 3);
  }
  g.setAttribute('color', new THREE.BufferAttribute(c, 3)); g.computeVertexNormals(); return g;
}
export function strawHeap(world) {
  const R = seeded(88), N = 460, stalk = new THREE.BoxGeometry(.011, .011, .46), mat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .95 }), thin = new THREE.MeshStandardMaterial({ color: '#ffffff', roughness: .9 }), m = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), one = new THREE.Vector3(1, 1, 1), v = new THREE.Vector3(), col = new THREE.Color();
  for (const [x, z] of PLACES) {
    const y = H(x, z), root = new THREE.Group(), body = new THREE.Mesh(mound(R), mat), hair = new THREE.InstancedMesh(stalk, thin, N); root.position.set(x, y, z); root.add(body, hair); world.add(root); body.castShadow = body.receiveShadow = hair.receiveShadow = true;
    const p = body.geometry.attributes.position, nn = body.geometry.attributes.normal;
    for (let i = 0; i < N; i++) {      // single stalks lie on the heap, a few on the ground around it
      const far = i > N * .84, a = R() * 6.283, k = Math.floor(R() * p.count);
      if (far) { const l = SIZE * (1.1 + R() * .55), u = Math.cos(a) * l, w = Math.sin(a) * l; v.set(u, H(x + u, z + w) - y + .015, w); e.set(0, R() * 6.283, 0); } else { v.fromBufferAttribute(p, k); e.set((R() - .5) * 1.5 - nn.getZ(k) * .5, R() * 6.283, (R() - .5) * .5); }
      hair.setMatrixAt(i, m.compose(v, q.setFromEuler(e), one)); hair.setColorAt(i, col.setHSL(.105 + R() * .025, .5 + R() * .15, .42 + R() * .24));
    }
    const heap = { x, y, z, r: SIZE, k: 0, hit() { heap.k = 1; } }; HEAPS.push(heap);
    every((dt, tt) => { if (!heap.k) return; heap.k = Math.max(0, heap.k - dt * 1.4); const s = heap.k * heap.k; root.scale.set(1 + .16 * s, 1 - .42 * s + .05 * Math.sin(heap.k * 14) * s, 1 + .16 * s); });
  }
}
