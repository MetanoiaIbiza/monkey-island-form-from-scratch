// Tries the routes on the land of the present game and compares them with findWay of game/way.js, without a browser:  node drafts/routes/try.mjs
// Both get the present rules: how steep one can walk, and nobody steps over the edge of a cliff (edgeAt in game/main.js).
// Only the shape of the land is known here. Houses, walls and jetties belong to the running game (gfx/solid.js) and are missing.
import { makeNav } from './nav.js';
import { findWay } from '../../game/way.js';
import { H, distPath, flattenPlaces, levelVillage } from '../../game/gfx/terrain.js';
levelVillage(); flattenPlaces();
const PLACES = { beach: [8, 8], bar: [74, 4], path: [-108, 26], tower: [-140, 0], quarry: [-254, 5], cove: [112, -6], church: [124, 29], mill: [83, 79], finca: [-28, 40] };
const walkable = (x, z) => x >= -300 && x <= 150 && z >= -45 && z <= 95 && H(x, z) > -.3, onPath = (x, z) => distPath(x, z) < 4.5, ground = (x, z) => Math.max(H(x, z), -.25);
const edge = (x, z) => { const gx = H(x + .6, z) - H(x - .6, z), gz = H(x, z + .6) - H(x, z - .6), l = Math.hypot(gx, gz); return l > 1.2 && H(x, z) - H(x - gx / l * 1.2, z - gz / l * 1.2) > (onPath(x, z) ? 2.5 : 2); };

const nav = makeNav({ height: ground, inside: (x, z) => walkable(x, z) && !edge(x, z), x0: -300, x1: 150, z0: -45, z1: 95, maxSlope: .95 });
nav.addRound(-150, -12, 5.35);      // the tower, as an example of something solid
const at = (x, z) => !walkable(x, z) || edge(x, z) ? NaN : ground(x, z), climb = (x, z) => (onPath(x, z) ? 2 : 1.15) * .85, p = a => ({ x: a[0], z: a[1] });
const finders = { draft: (a, b) => (nav.route(...a, ...b) || []).map(p), 'way.js': (a, b) => findWay(p(a), p(b), .4, at, climb) || [p(b)] };      // way.js answers null when the straight line is free

const gap = (a, b) => Math.hypot(a.x - b.x, a.z - b.z), long = w => w.reduce((s, q, i) => i ? s + gap(q, w[i - 1]) : 0, 0);
function way(name, a, b) {
  const t = performance.now(), w = finders[name](a, b), ms = performance.now() - t, rest = w.length ? gap(w[w.length - 1], p(b)) : gap(p(a), p(b)); return { ms, rest, m: long([p(a), ...w]), corners: w.length };
}
const K = Object.keys(PLACES), pairs = [...K.slice(1).map((k, i) => [K[i], k]), ['beach', 'quarry'], ['cove', 'quarry'], ['quarry', 'mill']];
for (const [a, b] of pairs) console.log(`${a} - ${b}`.padEnd(16) + Object.keys(finders).map(f => { const r = way(f, PLACES[a], PLACES[b]); return `${f}: ${r.rest < 2 ? `${r.m.toFixed(0)} m, ${r.corners} corners` : `ends ${r.rest.toFixed(0)} m before the goal`}, ${r.ms.toFixed(0)} ms`.padEnd(42); }).join(''));

let s = 7; const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647, spot = () => { for (;;) { const a = [-290 + rnd() * 430, -30 + rnd() * 120]; if (at(...a) > .2) return a; } };
const N = 120, sum = Object.fromEntries(Object.keys(finders).map(f => [f, { ok: 0, ms: 0 }])); for (let n = 0; n < N; n++) { const a = spot(), b = spot(); for (const f in finders) { const r = way(f, a, b); sum[f].ms += r.ms; if (r.rest < 2) sum[f].ok++; } }
for (const f in sum) console.log(`${N} ways between random places, ${f}: ${sum[f].ok} arrive, ${(sum[f].ms / N).toFixed(1)} ms each`);
