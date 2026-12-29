// gltf.mjs: reads the clips out of a packed model of the game. meshoptimizer comes from sources/npmtools (npm ci), NPMTOOLS = another folder that holds node_modules
import fs from 'fs'; import path from 'path'; import { createRequire } from 'module'; import { fileURLToPath } from 'url';
export const HERE = path.dirname(fileURLToPath(import.meta.url)), GAME = path.join(HERE, '../../../../game/assets/hero.gltf.json');
const need = createRequire(path.resolve(process.env.NPMTOOLS || path.join(HERE, '../../../npmtools')) + '/x.js');
export const { MeshoptDecoder, MeshoptEncoder } = need('meshoptimizer'); await MeshoptDecoder.ready; await MeshoptEncoder.ready;
const data = b => b._d ??= Buffer.from(b.uri.slice(b.uri.indexOf(',') + 1), 'base64');
export const gltf = async (f = GAME) => JSON.parse(fs.readFileSync(f, 'utf8'));
export function view(g, i) {
  const v = g.bufferViews[i], x = (v.extensions || {}).EXT_meshopt_compression; if (!x) return data(g.buffers[v.buffer]).subarray(v.byteOffset || 0, (v.byteOffset || 0) + v.byteLength);
  const out = new Uint8Array(x.count * x.byteStride); MeshoptDecoder.decodeGltfBuffer(out, x.count, x.byteStride, data(g.buffers[x.buffer]).subarray(x.byteOffset || 0, (x.byteOffset || 0) + x.byteLength), x.mode, x.filter || 'NONE'); return out;
}
export function accessor(g, i, memo = {}) {
  const a = g.accessors[i], u = memo[a.bufferView] ??= view(g, a.bufferView), n = { SCALAR: 1, VEC3: 3, VEC4: 4 }[a.type], dv = new DataView(u.buffer, u.byteOffset + (a.byteOffset || 0)), short = a.componentType === 5122;
  return Array.from({ length: a.count }, (_, k) => Array.from({ length: n }, (_, j) => short ? Math.max(-1, dv.getInt16((k * n + j) * 2, true) / 32767) : dv.getFloat32((k * n + j) * 4, true)));
}
// every channel of a clip: { bone, path, times, values }
export function channels(g, clip, memo = {}) {
  const a = g.animations.find(a => a.name === clip); if (!a) throw new Error('no clip ' + clip);
  return a.channels.map(c => { const s = a.samplers[c.sampler]; return { bone: g.nodes[c.target.node].name, path: c.target.path, times: accessor(g, s.input, memo).map(t => t[0]), values: accessor(g, s.output, memo) }; });
}
export function sample(g, clip, t) {
  const turn = {}; let pelvis = null;
  for (const c of channels(g, clip)) { let i = c.times.findIndex(x => x >= t - 1e-4); if (i < 0) i = c.times.length - 1; if (c.path === 'rotation') turn[c.bone] = c.values[i]; else pelvis = c.values[i]; }
  return { turn, pelvis };
}
