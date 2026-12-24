// node plain.mjs <in.gltf.json> <outdir> <name> : decode meshopt/quantised glTF to a plain .gltf + .bin + textures that Blender can import
import { NodeIO } from '@gltf-transform/core'; import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions'; import { dequantize } from '@gltf-transform/functions';
import { MeshoptDecoder } from 'meshoptimizer'; import fs from 'fs'; import path from 'path'; import sharp from 'sharp';
const [,, inp, outdir, name] = process.argv; await MeshoptDecoder.ready; fs.mkdirSync(outdir, { recursive: true });
const dir = path.dirname(inp); const src = JSON.parse(fs.readFileSync(inp, 'utf8'));
for (const i of (src.images || []).map(i => i.uri).filter(u => u && !u.startsWith('data:'))) fs.copyFileSync(path.join(dir, i), path.join(outdir, i));
fs.writeFileSync(path.join(outdir, name + '_in.gltf'), JSON.stringify(src));
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const doc = await io.read(path.join(outdir, name + '_in.gltf')); doc.createExtension(EXTMeshoptCompression).dispose(); await doc.transform(dequantize());
for (const tx of doc.getRoot().listTextures()) { const u = (tx.getURI() || tx.getName() || 'tex').replace(/\.\w+$/, ''); if (tx.getMimeType() !== 'image/png') { tx.setImage(new Uint8Array(await sharp(tx.getImage()).png().toBuffer())); tx.setMimeType('image/png'); } tx.setURI(u + '.png'); }
await io.write(path.join(outdir, name + '.gltf'), doc); fs.rmSync(path.join(outdir, name + '_in.gltf'));
const r = doc.getRoot(); console.log(name, 'nodes', r.listNodes().length, 'joints', r.listSkins().map(s => s.listJoints().length));
for (const m of r.listMeshes()) for (const p of m.listPrimitives()) console.log('  ', (m.getName() || '-').padEnd(18), (p.getMaterial() ? p.getMaterial().getName() : '-').padEnd(34), 'tris', p.getIndices().getCount() / 3, 'attrs', p.listSemantics().join(','), p.getMaterial() && p.getMaterial().getBaseColorTexture() ? p.getMaterial().getBaseColorTexture().getURI() : '', p.getMaterial() ? p.getMaterial().getAlphaMode() : '');
for (const a of r.listAnimations()) { let d = 0; for (const s of a.listSamplers()) d = Math.max(d, s.getInput().getMax([])[0]); console.log('  anim', a.getName(), a.listChannels().length, 'channels', d.toFixed(2) + 's'); }
