// pack.mjs [air] [wall]   bakes the clips of air.py and wall.py (30 pictures/s) and adds them to the player of the game. Everything else in the file stays as it is; a second run gives the same file.
//   With `air` or `wall` only those clips are made again, the others added earlier stay. IN, OUT = other files than game/assets/hero.gltf.json. PY = Python with bpy, NPMTOOLS = folder with node_modules/meshoptimizer (default sources/npmtools, npm ci)
// The new numbers lie in one buffer of their own at the end of the file, named `moves`, compressed like the rest. Run it again after sources/hero/build.sh has made a new hero.gltf.json.
import fs from 'fs'; import path from 'path'; import { execFileSync } from 'child_process'; import { gltf, channels, HERE, GAME, MeshoptEncoder, MeshoptDecoder } from './gltf.mjs';
const IN = process.env.IN || GAME, OUT = process.env.OUT || IN, ask = process.argv.slice(2).filter(a => a === 'air' || a === 'wall'), PY = process.env.PY || path.join(HERE, '../../../bl/venv/bin/python');
const g = await gltf(IN), old = {}, MARK = 'moves';
// take out what an earlier run has added: it is always the tail of every list
const at = g.buffers.findIndex(b => b.name === MARK);
if (at >= 0) {
  const bv = g.bufferViews.findIndex(v => v.buffer > at || (v.extensions?.EXT_meshopt_compression?.buffer ?? -1) === at), ac = g.accessors.findIndex(a => a.bufferView >= bv), names = g.animations.filter(a => a.extras?.from === MARK).map(a => a.name);
  if (at !== g.buffers.length - 2 || bv < 0 || ac < 0) throw new Error('the clips of an earlier run are not at the end of the file');
  if (ask.length) { const memo = {}; for (const n of names) old[n] = channels(g, n, memo); }
  g.animations = g.animations.filter(a => a.extras?.from !== MARK); g.accessors.length = ac; g.bufferViews.length = bv; g.buffers.length = at;
}
const made = JSON.parse(execFileSync(PY, ['-B', path.join(HERE, 'bake.py'), ...ask], { maxBuffer: 1 << 28, stdio: ['ignore', 'pipe', 'inherit'], env: { ...process.env, PYTHONDONTWRITEBYTECODE: '1' } }));
for (const [n, c] of Object.entries(made)) {
  const T = c.pelvis.map((_, i) => Math.fround(i * c.dur / (c.pelvis.length - 1)))          // a length that is no whole number of pictures (up: .95 s) stretches them a little
    , still = v => v.every(x => x.every((y, j) => Math.abs(y - v[0][j]) < 2e-5)), one = v => still(v) ? [[0], [v[0]]] : [T, v]; let [t, v] = one(c.pelvis);
  // three.js takes the length of a clip from its last key: the pelvis always has all of them
  old[n] = [{ bone: 'pelvis', path: 'translation', times: T, values: c.pelvis }, ...c.bones.map((b, i) => { [t, v] = one(c.turn.map(q => q[i])); return { bone: b, path: 'rotation', times: t, values: v }; })];
}
const node = new Map(g.nodes.map((n, i) => [n.name, i])), taken = new Set(g.animations.map(a => a.name)), names = Object.keys(old).sort(); for (const n of names) if (taken.has(n)) throw new Error('the game already has a clip ' + n);
// three streams: times, places, turns. Turns as 16 bit numbers
const times = [], place = [], turn = [], tAt = new Map(), key = a => a.length + ':' + a[a.length - 1].toFixed(4);
const V0 = g.bufferViews.length, anims = [], acc = [], add = a => g.accessors.length + acc.push(a) - 1;
const timeAcc = new Map(), timeOf = t => { const k = key(t); if (!timeAcc.has(k)) { timeAcc.set(k, add({ bufferView: V0, byteOffset: times.length * 4, componentType: 5126, count: t.length, type: 'SCALAR', min: [t[0]], max: [t[t.length - 1]] })); times.push(...t); } return timeAcc.get(k); };
for (const n of names) {
  const a = { name: n, extras: { from: MARK }, samplers: [], channels: [] };
  for (const c of old[n]) {
    const input = timeOf(c.times), rot = c.path === 'rotation', list = rot ? turn : place;
    const output = add({ bufferView: V0 + (rot ? 2 : 1), byteOffset: list.length * (rot ? 2 : 4), componentType: rot ? 5122 : 5126, ...(rot ? { normalized: true } : {}), count: c.values.length, type: rot ? 'VEC4' : 'VEC3' });
    for (const v of c.values) list.push(...(rot ? v.map(x => Math.round(Math.max(-1, Math.min(1, x)) * 32767)) : v)); a.channels.push({ sampler: a.samplers.length, target: { node: node.get(c.bone), path: c.path } }); a.samplers.push({ input, output });
  }
  anims.push(a);
}
const parts = [[new Float32Array(times), 4], [new Float32Array(place), 12], [new Int16Array(turn), 8]], B = g.buffers.length; let bin = [], off = 0, plain = 0;
const views = parts.map(([arr, stride]) => {
  const u = new Uint8Array(arr.buffer), count = u.length / stride, e = MeshoptEncoder.encodeGltfBuffer(u, count, stride, 'ATTRIBUTES'), back = new Uint8Array(u.length); MeshoptDecoder.decodeGltfBuffer(back, count, stride, e, 'ATTRIBUTES', 'NONE'); if (Buffer.compare(Buffer.from(back), Buffer.from(u))) throw new Error('packing failed');
  const v = { buffer: B + 1, byteOffset: plain, byteLength: u.length, extensions: { EXT_meshopt_compression: { buffer: B, byteOffset: off, byteLength: e.length, byteStride: stride, mode: 'ATTRIBUTES', count } } }, pad = Buffer.alloc(Math.ceil(e.length / 4) * 4); pad.set(e); bin.push(pad); off += pad.length; plain += Math.ceil(u.length / 8) * 8; return v;
});
g.buffers.push({ name: MARK, uri: 'data:application/octet-stream;base64,' + Buffer.concat(bin).toString('base64'), byteLength: off }, { byteLength: plain, extensions: { EXT_meshopt_compression: { fallback: true } } });
g.bufferViews.push(...views); g.accessors.push(...acc); g.animations.push(...anims);
const text = JSON.stringify(g); if (!names.length) throw new Error('no clips'); fs.writeFileSync(OUT + '.new', text); fs.renameSync(OUT + '.new', OUT);
console.log(names.length, 'clips added:', names.map(n => n + ' ' + old[n][0].times.at(-1).toFixed(2)).join(', '), '| file', Math.round(text.length / 1024), 'KB');
