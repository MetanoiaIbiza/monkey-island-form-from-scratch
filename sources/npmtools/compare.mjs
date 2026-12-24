// node compare.mjs <a.gltf.json> <b.gltf.json> : is a rebuilt model the same as the one in the game? Compares meshes, joints, clips, textures and the largest differences of all numbers
import { NodeIO } from '@gltf-transform/core'; import { ALL_EXTENSIONS } from '@gltf-transform/extensions'; import { dequantize } from '@gltf-transform/functions'; import { MeshoptDecoder } from 'meshoptimizer'; import fs from 'fs'; import path from 'path';
await MeshoptDecoder.ready; const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder }); let bad = 0;
const unit = new Map();      // packed positions are whole numbers: how many metres is one step? The size is in the first inverse bind matrix, for things without bones in the node
function metres(n) { const I = n.getSkin()?.getInverseBindMatrices(); if (!I) return Math.max(...n.getWorldScale().map(Math.abs)); const e = I.getElement(0, []); return Math.hypot(e[0], e[1], e[2]); }
async function load(f) {
  const json = JSON.parse(fs.readFileSync(f, 'utf8')), dir = path.dirname(f), resources = {}; for (const x of [...(json.images || []), ...(json.buffers || [])]) if (x.uri && !x.uri.startsWith('data:')) resources[x.uri] = new Uint8Array(fs.readFileSync(path.join(dir, x.uri)));
  for (const b of json.buffers || []) if (b.uri && b.uri.startsWith('data:')) { resources[b.uri = 'embedded.bin'] = new Uint8Array(Buffer.from(fs.readFileSync(f, 'utf8').match(/"uri":\s*"data:[^,]*,([^"]*)"/)[1], 'base64')); }
  const doc = await io.readJSON({ json, resources }); await doc.transform(dequantize()); const r = doc.getRoot(), m = new Map();
  for (const n of r.listNodes()) if (n.getMesh()) n.getMesh().listPrimitives().forEach((p, i) => { let k = n.getName() + ' / ' + (p.getMaterial() ? p.getMaterial().getName() : '-') + (i ? ' ' + i : ''); while (m.has(k)) k += '+'; m.set(k, p); unit.set(p, metres(n)); });
  return { r, m, joints: r.listSkins().map(s => s.listJoints().map(j => j.getName())), clips: new Map(r.listAnimations().map(a => [a.getName(), a])), tex: r.listTextures().map(t => Buffer.from(t.getImage())) };
}
const diff = (a, b) => { if (!a && !b) return 0; if (!a || !b || a.length !== b.length) return NaN; let d = 0; for (let i = 0; i < a.length; i++) d = Math.max(d, Math.abs(a[i] - b[i])); return d; };
const say = (ok, t) => { if (!ok) bad++; console.log((ok ? 'same      ' : 'DIFFERENT ') + t); }; const e = x => Number.isNaN(x) ? 'not comparable' : x.toExponential(1);
const [A, B] = [await load(process.argv[2]), await load(process.argv[3])];
say([...A.m.keys()].sort().join() === [...B.m.keys()].sort().join(), `meshes ${A.m.size} / ${B.m.size}`); say(JSON.stringify(A.joints) === JSON.stringify(B.joints), `joints ${A.joints.map(j => j.length)} / ${B.joints.map(j => j.length)}`); say([...A.clips.keys()].sort().join() === [...B.clips.keys()].sort().join(), `clips ${[...A.clips.keys()].sort()} / ${[...B.clips.keys()].sort()}`);
say(A.tex.length === B.tex.length && A.tex.every((t, i) => t.equals(B.tex[i])), `textures ${A.tex.length} / ${B.tex.length}, byte for byte the same: ${A.tex.filter((t, i) => B.tex[i] && t.equals(B.tex[i])).length}`);
let va = 0, vb = 0, ta = 0, tb = 0; const worst = {};
for (const [k, p] of A.m) {
  const q = B.m.get(k); const n = x => x.getAttribute('POSITION').getCount(), t = x => x.getIndices() ? x.getIndices().getCount() / 3 : 0; va += n(p); ta += t(p); if (!q) continue; vb += n(q); tb += t(q);
  if (n(p) !== n(q) || t(p) !== t(q)) { say(false, `${k}: vertices ${n(p)} / ${n(q)}, triangles ${t(p)} / ${t(q)}`); continue; }
  const D = { INDEX: diff(p.getIndices()?.getArray(), q.getIndices()?.getArray()) }; for (const s of new Set([...p.listSemantics(), ...q.listSemantics()])) D[s] = diff(p.getAttribute(s)?.getArray(), q.getAttribute(s)?.getArray());
  D.POSITION *= unit.get(p);
  for (const [s, d] of Object.entries(D)) if (!(d <= (worst[s] ?? 0))) worst[s] = d; if (process.argv[4]) console.log('   ', k, Object.entries(D).map(([s, d]) => s + ' ' + e(d)).join('  '));
}
say(va === vb && ta === tb, `vertices ${va} / ${vb}, triangles ${ta} / ${tb}`); console.log('largest differences of the meshes (POSITION in metres):', Object.entries(worst).map(([s, d]) => s + ' ' + e(d)).join('  ') || 'none');
for (const [k, a] of A.clips) {
  const b = B.clips.get(k); if (!b) continue; const K = x => new Map(x.listChannels().map(c => [c.getTargetNode()?.getName() + ' ' + c.getTargetPath(), c.getSampler()])), ka = K(a), kb = K(b); let dt = 0, dv = 0, other = 0;
  for (const [n, s] of ka) { const q = kb.get(n); if (!q) { other++; continue; } const x = diff(s.getInput().getArray(), q.getInput().getArray()), y = diff(s.getOutput().getArray(), q.getOutput().getArray()); if (Number.isNaN(x) || Number.isNaN(y)) other++; else { dt = Math.max(dt, x); dv = Math.max(dv, y); } }
  say(ka.size === kb.size && !other, `clip ${k}: channels ${ka.size} / ${kb.size}${other ? ', with other keys ' + other : ''}, largest difference time ${e(dt)} value ${e(dv)}`);
}
console.log(bad ? `${bad} lines are different` : 'the same structure'); process.exit(bad ? 1 : 0);
