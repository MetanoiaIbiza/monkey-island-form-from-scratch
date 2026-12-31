// node fur.mjs <folder>      the coat of the dog: which way the hairs lie (as numbers for fur.py) and game/assets/dog_fur.json, a light version of the shape for shells and shadow
// needs sources/npmtools (npm ci), or NPMTOOLS=<folder with node_modules>
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { open, GAME } from '../folds/model.mjs';
import { net, lay } from '../folds/wrinkle.mjs';
const code = fs.readFileSync(path.join(GAME, 'gfx/fur.js'), 'utf8'), { comb } = await import('data:text/javascript,' + encodeURIComponent(code.slice(code.indexOf('const WAY'), code.indexOf('let hairTex'))));      // the same directions as in the game
const { MeshoptSimplifier } = await import(createRequire((process.env.NPMTOOLS || path.join(GAME, '../sources/npmtools')) + '/').resolve('meshoptimizer').replace(/\.cjs$/, '.js')); await MeshoptSimplifier.ready;
const out = process.argv[2], m = open('dog.gltf.json'), p = m.part(/^dog_coat/)[0], q = p.pose(m.local), C = new Float64Array(p.n * 4), c = [0, 0, 0, 0];
for (let i = 0; i < p.n; i++) { const w = [0, 1, 2, 3].map(k => [p.joints[p.J[i * 4 + k]], p.W[i * 4 + k]]).filter(x => x[1] > 0); comb(w, [q.P[i * 3], q.P[i * 3 + 1], q.P[i * 3 + 2]], [q.N[i * 3], q.N[i * 3 + 1], q.N[i * 3 + 2]], c); C.set(c, i * 4); }
// the same direction in the picture: how many parts of the picture one metre along the hair goes
const S = 2048, g = net(p, q, S), dir = lay(g, C, 4), flow = new Float32Array(S * S * 2), e = (a, b, F, n) => Array.from({ length: n }, (_, d) => F[a * n + d] - F[b * n + d]);
for (let k = 0; k < S * S; k++) { const t = g.tri[k]; if (t < 0) continue; const [a, b, d] = [p.I[t], p.I[t + 1], p.I[t + 2]], e1 = e(b, a, q.P, 3), e2 = e(d, a, q.P, 3), u1 = e(b, a, p.UV, 2), u2 = e(d, a, p.UV, 2), h = [dir[k * 4], dir[k * 4 + 1], dir[k * 4 + 2]], dot = (x, y) => x[0] * y[0] + x[1] * y[1] + x[2] * y[2], A = dot(e1, e1), B = dot(e1, e2), D = dot(e2, e2), E1 = dot(e1, h), E2 = dot(e2, h), det = A * D - B * B; if (det < 1e-16) continue; const x = (E1 * D - E2 * B) / det, y = (E2 * A - E1 * B) / det; flow[k * 2] = x * u1[0] + y * u2[0]; flow[k * 2 + 1] = x * u1[1] + y * u2[1]; }
fs.writeFileSync(out + '/fur_flow.f32', Buffer.from(flow.buffer)); fs.writeFileSync(out + '/fur_mask.f32', Buffer.from(Float32Array.from(g.tri, t => t < 0 ? 0 : 1).buffer)); fs.writeFileSync(out + '/fur_long.f32', Buffer.from(Float32Array.from({ length: S * S }, (_, k) => dir[k * 4 + 3]).buffer)); fs.writeFileSync(out + '/fur_place.f32', Buffer.from(lay(g, q.P).buffer));
// the shape for the layers of fur has to lie closer to the body than the hair is long, with the same directions, else it dips into the coat and leaves patches. Paws, ears and face have hardly any hair: no layers there
const simple = (I, n, w) => { const [index, error] = MeshoptSimplifier.simplifyWithAttributes(Uint32Array.from(I), Float32Array.from(q.P), 3, Float32Array.from(q.N), 3, [w, w, w], null, n * 3, .05, ['LockBorder']); console.log('triangles', I.length / 3, '->', index.length / 3, 'error', error.toFixed(4)); return Buffer.from(Uint16Array.from(index).buffer).toString('base64'); };
const furry = []; for (let i = 0; i < p.I.length; i += 3) { const t = [p.I[i], p.I[i + 1], p.I[i + 2]]; if (t.every(k => C[k * 4 + 3] > .45)) furry.push(...t); }
fs.writeFileSync(path.join(GAME, 'assets/dog_fur.json'), JSON.stringify({ about: 'light versions of the shape of the dog, for its shadow (cast) and for its layers of fur (fur): numbers of the points of dog_coat in dog.gltf.json, three for each triangle', cast: simple(p.I, 2800, .1), fur: simple(furry, 3400, .8) }));
let far = 0; { const raw = p; for (const P of [m.clip('idle', 0)]) { const z = p.pose(P); for (let i = 0; i < p.n; i++) far = Math.max(far, Math.hypot(z.P[i * 3] - q.P[i * 3], z.P[i * 3 + 1] - q.P[i * 3 + 1], z.P[i * 3 + 2] - q.P[i * 3 + 2])); } } console.log('idle moves by', far.toFixed(3));
