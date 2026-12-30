// The rock one sees and the rock one touches. The cliffs wear a skin (buildCliffs in land.js) that the graphics chip pushes up to two and a half metres out of the map of heights, with beds and buttresses.
// Whoever climbs has to lean against what is seen, otherwise he disappears in the stone. Here the same push is worked out once for the processor: the relief is read back in a small size, the corners of the skin are moved like in the shader.
import * as THREE from '../lib/three.js';
import { SCREEN_V, screenPass } from './core.js';

const SIZE = 24, LAYER = 6, N = 128, PIECE = 60;      // metres one picture of the cliff covers, its place among the pictures of the ground, size of the copy, triangles in one box
export async function buildCrag(renderer, world, relief) {
  const raw = new Uint8Array(N * N * 4), rt = new THREE.WebGLRenderTarget(N, N, { depthBuffer: false }), skins = [];
  const pass = screenPass(new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms: { uRelief: { value: relief } }, vertexShader: SCREEN_V, fragmentShader: `uniform sampler2DArray uRelief; varying vec2 vUv; void main() { gl_FragColor = textureLod( uRelief, vec3( vUv, ${LAYER}. ), 3. ); }` }));
  // read without waiting for the graphics chip. The library leaves its buffer bound meanwhile, that would disturb others
  pass.draw(renderer, rt); const job = renderer.readRenderTargetPixelsAsync(rt, 0, 0, N, N, raw), gl = renderer.getContext(); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null); await job; rt.dispose(); pass.material.dispose();
  const at = (i, j) => raw[((j & N - 1) * N + (i & N - 1)) * 4 + 2] / 255, high = (u, v) => { const x = u * N - .5, y = v * N - .5, i = Math.floor(x), j = Math.floor(y), a = x - i, b = y - j; return (at(i, j) * (1 - a) + at(i + 1, j) * a) * (1 - b) + (at(i, j + 1) * (1 - a) + at(i + 1, j + 1) * a) * b; };
  world.traverse(o => {
    const g = o.geometry, w = g && g.attributes.wall, l = g && g.attributes.along; if (!w || !l || !g.index) return;
    const V = Float32Array.from(g.attributes.position.array), I = g.index.array, n = Math.ceil(I.length / 3 / PIECE), box = new Float32Array(n * 6);
    for (let i = 0; i < w.count; i++) { const k = -.8 + (.65 + high(w.getX(i) / SIZE, w.getY(i) / SIZE) * 2.6) * w.getZ(i); V[i * 3] += l.getZ(i) * k; V[i * 3 + 1] += .12 * k; V[i * 3 + 2] -= l.getX(i) * k; }      // the same numbers as in land.js
    for (let c = 0; c < n; c++) { let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9, z0 = 1e9, z1 = -1e9; for (let i = c * PIECE * 3; i < Math.min(I.length, (c + 1) * PIECE * 3); i++) { const k = I[i] * 3; x0 = Math.min(x0, V[k]); x1 = Math.max(x1, V[k]); y0 = Math.min(y0, V[k + 1]); y1 = Math.max(y1, V[k + 1]); z0 = Math.min(z0, V[k + 2]); z1 = Math.max(z1, V[k + 2]); } box.set([x0, x1, y0, y1, z0, z1], c * 6); }
    skins.push({ V, I, n, box });
  });
  // how far in front of the place x, y, z the visible rock stands, in metres; nx, nz: the way out of the rock, length 1. Only the pieces near by are looked at, the list is made anew when the climber has moved on
  const near = []; let cx = NaN, cz = 0;
  return (x, y, z, nx, nz) => {
    if (!(Math.hypot(x - cx, z - cz) < 2)) { cx = x; cz = z; near.length = 0; for (const s of skins) for (let c = 0; c < s.n; c++) { const b = c * 6, B = s.box; if (B[b] < x + 5.5 && B[b + 1] > x - 5.5 && B[b + 4] < z + 5.5 && B[b + 5] > z - 5.5) near.push([s, c]); } }
    let far = 0; const X = x + nx * 3.2, Z = z + nz * 3.2, xa = Math.min(x, X), xb = Math.max(x, X), za = Math.min(z, Z), zb = Math.max(z, Z);
    for (const [{ V, I, box }, c] of near) {
      const b = c * 6; if (box[b] > xb || box[b + 1] < xa || box[b + 2] > y || box[b + 3] < y || box[b + 4] > zb || box[b + 5] < za) continue;
      for (let i = c * PIECE * 3, e = Math.min(I.length, i + PIECE * 3); i < e; i += 3) {      // where the line out of the rock goes through a triangle
        const A = I[i] * 3, B = I[i + 1] * 3, C = I[i + 2] * 3, ax = V[A], ay = V[A + 1], az = V[A + 2], ux = V[B] - ax, uy = V[B + 1] - ay, uz = V[B + 2] - az, vx = V[C] - ax, vy = V[C + 1] - ay, vz = V[C + 2] - az, hx = -nz * vy, hy = nz * vx - nx * vz, hz = nx * vy, d = ux * hx + uy * hy + uz * hz; if (Math.abs(d) < 1e-7) continue;
        const sx = x - ax, sy = y - ay, sz = z - az, u = (sx * hx + sy * hy + sz * hz) / d; if (u < 0 || u > 1) continue; const qx = sy * uz - sz * uy, qy = sz * ux - sx * uz, qz = sx * uy - sy * ux, v = (nx * qx + nz * qz) / d; if (v < 0 || u + v > 1) continue;
        const t = (vx * qx + vy * qy + vz * qz) / d; if (t > far && t < 3.2) far = t;
      }
    }
    return far;
  };
}
