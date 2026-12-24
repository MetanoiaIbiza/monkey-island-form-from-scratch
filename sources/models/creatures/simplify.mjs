// node simplify.mjs <dir> <target triangles> [lock the border] : reads P.bin (float32 xyz used to measure the error) and T.bin (uint32), writes S.bin (uint32 indices)
import { createRequire } from 'module'; import fs from 'fs';
const require = createRequire('/tmp/vedra/npmtools/package.json'); const { MeshoptSimplifier: M } = await import(require.resolve('meshoptimizer').replace(/index\.(c?js|mjs)$/, 'index.js'));
await M.ready; const [,, d, n, lock] = process.argv, rd = (f, A) => { const b = fs.readFileSync(d + '/' + f); return new A(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)); };
const P = rd('P.bin', Float32Array), T = rd('T.bin', Uint32Array); const [r, e] = M.simplify(T, P, 3, +n * 3, 1, lock ? ['LockBorder'] : []); fs.writeFileSync(d + '/S.bin', Buffer.from(r.buffer, r.byteOffset, r.byteLength)); console.log('triangles', r.length / 3, 'error', e.toFixed(5));
