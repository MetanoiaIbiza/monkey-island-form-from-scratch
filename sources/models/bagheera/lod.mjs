// node lod.mjs <dir> <near triangles> <far triangles>: reads P.bin (places used to measure the error), T.bin, A.bin (19 numbers per point), writes S0.bin (near), S1.bin (far) and order.bin (the points in use)
import fs from 'fs';
const { MeshoptSimplifier: M } = await import((process.env.NPMTOOLS || '/tmp/vedra/npmtools') + '/node_modules/meshoptimizer/meshopt_simplifier.js');
await M.ready; M.useExperimentalFeatures = true; const [, , d, near, far] = process.argv, rd = (f, A) => { const b = fs.readFileSync(d + '/' + f); return new A(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)); };
const P = rd('P.bin', Float32Array), T = rd('T.bin', Uint32Array), A = rd('A.bin', Float32Array), W = [.010, .010, .010, .002, .008, .006, .004, .001, .001, .001, ...Array(9).fill(1.1)];      // direction of the surface | shade, bare skin, inside of the ear, length of the hair | direction of the hair | place in three bent poses
const cut = (I, want, k) => { const [ix, e] = M.simplifyWithAttributes(I, P, 3, A, 19, W.map(v => v * k), null, want * 3, 1, []); console.log('  wanted', want, 'got', ix.length / 3, 'error', e.toFixed(4)); return ix; };
const a = cut(T, +near, 1), b = cut(T, +far, .6), seen = new Set(), order = []; for (const L of [b, a]) for (const v of L) if (!seen.has(v)) { seen.add(v); order.push(v); }
const wr = (f, x) => fs.writeFileSync(d + '/' + f, Buffer.from(x.buffer, x.byteOffset, x.byteLength)); wr('S0.bin', a); wr('S1.bin', b); wr('order.bin', Uint32Array.from(order));
