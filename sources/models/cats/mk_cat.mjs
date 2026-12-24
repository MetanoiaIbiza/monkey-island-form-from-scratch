// Makes gx_cats_cat.json for the game from cat.json, the cat of the earlier version of the game: one set of points, two lists of triangles (near, far).
// node mk_cat.mjs cat.json <out> [near triangles 3000] [far triangles 1100]
import fs from 'fs';
const { MeshoptSimplifier: M } = await import('/tmp/vedra/npmtools/node_modules/meshoptimizer/meshopt_simplifier.js');
await M.ready; M.useExperimentalFeatures = true;
const [, , IN, OUT, near = 3000, far = 1100] = process.argv, j = JSON.parse(fs.readFileSync(IN, 'utf8')), B = s => new Uint8Array(Buffer.from(s, 'base64'));
const q = new Uint16Array(B(j.p).buffer), N8 = new Int8Array(B(j.nn).buffer), C = B(j.c), T = B(j.t), I = new Uint32Array(new Uint16Array(B(j.i).buffer)), n = j.n;
const P = new Float32Array(n * 3); for (let i = 0; i < n * 3; i++) P[i] = q[i] * j.q + j.o[i % 3];
// what must not get lost: direction of the surface, stripes, white and pink places, length of the hair
const W = [.02, .02, .02, .006, .010, .012, .012], A = new Float32Array(n * 7); for (let i = 0; i < n; i++) { for (let k = 0; k < 3; k++) A[i * 7 + k] = N8[i * 3 + k] / 127; for (let k = 0; k < 4; k++) A[i * 7 + 3 + k] = C[i * 4 + k] / 255; }
const cut = (want, w, err) => { const [ix, e] = M.simplifyWithAttributes(I, P, 3, A, 7, W.map(v => v * w), null, want * 3, err, []); console.log('wanted', want, 'got', ix.length / 3, 'error', e.toFixed(4)); return ix; };
const a = cut(+near, 1, .2), b = cut(+far, .5, .5), map = new Map(), order = [];
for (const L of [b, a]) for (const v of L) if (!map.has(v)) { map.set(v, order.length); order.push(v); }
const m = order.length, p = new Uint16Array(m * 3), nn = new Int8Array(m * 3), c = new Uint8Array(m * 4), t = new Uint8Array(m), S = x => Buffer.from(x.buffer).toString('base64');
order.forEach((v, i) => { for (let k = 0; k < 3; k++) { p[i * 3 + k] = q[v * 3 + k]; nn[i * 3 + k] = N8[v * 3 + k]; } for (let k = 0; k < 4; k++) c[i * 4 + k] = C[v * 4 + k]; t[i] = T[v]; });
const ix = L => S(Uint16Array.from(L, v => map.get(v)));
fs.writeFileSync(OUT, JSON.stringify({ n: m, q: j.q, o: j.o, p: S(p), nn: S(nn), c: S(c), t: S(t), a: ix(a), b: ix(b) })); console.log('points', m, 'bytes', fs.statSync(OUT).size);
