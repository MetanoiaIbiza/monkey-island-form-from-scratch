// Writes the shape of the cave (caveShape in game/gfx/cave.js) as numbers for trace.c:  node shape.mjs <three.module.js> <shape.bin>
import { registerHooks } from 'node:module';
import { pathToFileURL } from 'node:url';
import { writeFileSync } from 'node:fs';
const [three, out] = process.argv.slice(2);
registerHooks({ resolve: (s, c, next) => s.startsWith('https://cdn.jsdelivr.net/npm/three@') ? { url: pathToFileURL(three).href, shortCircuit: true } : next(s, c) });
Object.assign(globalThis, { location: { search: '' }, matchMedia: () => ({ matches: false, addEventListener() {} }), innerWidth: 1280 });      // the little that the game's files ask of a browser while they load
const { caveShape, LIGHTS } = await import('/tmp/vedra/game/gfx/cave.js'), t0 = performance.now(), R = caveShape(), ms = performance.now() - t0;
const KIND = { door: 1, moon: 1, star: 1, sun: 1, wave: 1, passage: 3 }, P = [], N = [], I = [];
for (const r of R) { const b = P.length / 3; for (const v of r.p) P.push(v); for (const v of r.n) N.push(v); for (let t = 0; t < r.i.length; t += 3) I.push(b + r.i[t], b + r.i[t + 1], b + r.i[t + 2], KIND[r.name] || 0); }
const L = LIGHTS, K = [...L.lamp, ...L.top, ...L.foot, L.r, ...L.quad];
writeFileSync(out, Buffer.concat([Buffer.from(new Int32Array([P.length / 3, I.length / 4, 0]).buffer), Buffer.from(new Float32Array(K).buffer), Buffer.from(new Float32Array(P).buffer), Buffer.from(new Float32Array(N).buffer), Buffer.from(new Int32Array(I).buffer)]));
console.log(`${ms.toFixed(0)} ms`, R.map(r => `${r.name} ${r.p.length / 3}/${r.i.length / 3}`).join('  '), 'together', P.length / 3, 'corners', I.length / 4, 'triangles');
if (P.some(v => !Number.isFinite(v)) || N.some(v => !Number.isFinite(v))) { console.error('there are numbers missing'); process.exit(1); }
