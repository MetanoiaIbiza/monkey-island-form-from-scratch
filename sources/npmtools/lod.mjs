// node lod.mjs <in.gltf.json> <out.gltf.json> <ratio> <err> [extra gltfpack flags]
// decompress -> gltfpack simplify+compress -> single JSON with embedded buffer (same packing as the existing assets)
import { NodeIO } from '@gltf-transform/core'; import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions'; import { dequantize } from '@gltf-transform/functions';
import { MeshoptDecoder } from 'meshoptimizer'; import fs from 'fs'; import path from 'path'; import { execFileSync } from 'child_process'; import { fileURLToPath } from 'url';
const [,, inp, out, ratio, err, ...extra] = process.argv; await MeshoptDecoder.ready;
const tmp = fs.mkdtempSync(path.join(path.dirname(out), 'tmp_')); const dir = path.dirname(inp);
const src = JSON.parse(fs.readFileSync(inp, 'utf8')); const imgs = (src.images || []).map(i => i.uri).filter(Boolean);
for (const i of imgs) fs.copyFileSync(path.join(dir, i), path.join(tmp, i)); fs.writeFileSync(path.join(tmp, 'a.gltf'), JSON.stringify(src));
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const doc = await io.read(path.join(tmp, 'a.gltf')); doc.createExtension(EXTMeshoptCompression).dispose(); await doc.transform(dequantize());
await io.write(path.join(tmp, 'b.gltf'), doc);
const b = JSON.parse(fs.readFileSync(path.join(tmp, 'b.gltf'), 'utf8'));
execFileSync(fileURLToPath(new URL('./node_modules/.bin/gltfpack', import.meta.url)), ['-i', path.join(tmp, 'b.gltf'), '-o', path.join(tmp, 'c.gltf'), '-cc', '-tr', '-kn', '-km', '-si', ratio, '-se', err, ...extra], { stdio: 'inherit' });
const c = JSON.parse(fs.readFileSync(path.join(tmp, 'c.gltf'), 'utf8'));
for (const bf of c.buffers) if (bf.uri && !bf.uri.startsWith('data:')) bf.uri = 'data:application/octet-stream;base64,' + fs.readFileSync(path.join(tmp, bf.uri)).toString('base64');
(c.images || []).forEach(im => { if (im.uri) im.uri = path.basename(im.uri); });
fs.writeFileSync(out, JSON.stringify(c)); fs.rmSync(tmp, { recursive: true, force: true });
let tris = 0; for (const m of c.meshes) for (const p of m.primitives) tris += c.accessors[p.indices].count / 3;
console.log(path.basename(out), 'tris', tris, 'KB', Math.round(fs.statSync(out).size / 1024), 'imgs', (c.images || []).map(i => i.uri).join(',').slice(0, 90), 'mats', (c.materials || []).length, 'anims', (c.animations || []).map(a => a.name).join(','));
