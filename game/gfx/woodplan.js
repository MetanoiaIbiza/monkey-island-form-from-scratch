// The pine wood round the spring: where it is dense and where each trunk stands. Pure maths, so the ground (land.js), the meadow (flora.js), the trees (wood.js) and the walls (solid.js) all know the same wood.
import { INLAND, WAYS, FIELDS, QPOS, fbm, seeded, sstep, onWay, onTrack, distPath, nearKey, cleared, H } from './terrain.js';
import { SOLIDS } from './solid.js';

const [SX, SZ] = INLAND.spring, REACH = 39, OPEN = 9.6;
// 0 no wood .. 1 crowns that touch. It thins out towards the farm (north), the ruins (east) and the hill, and leaves the spring its piece of sky
export const woods = (x, z) => { const r = Math.hypot(x - SX, z - SZ); return r > REACH + 6 ? 0 : (1 - sstep(25, REACH, r + 7 * fbm(x * .07 + 9, z * .07, 2))) * sstep(50, 63, z) * sstep(9, -7, x); };
// the same for shaders, w: some noise around 0 that frays the rim. The clearing keeps its grass
export const GLSL_WOODS = /* glsl */`float woods( vec2 p, float w ) { float r = distance( p, vec2( ${SX}., ${SZ}. ) ) + w; return r > ${REACH}. ? 0. : ( 1. - smoothstep( 24., ${REACH}., r ) ) * smoothstep( 50., 63., p.y + w ) * smoothstep( 9., -7., p.x + w ) * smoothstep( 5., 10.5, r ); }`;
// Spring meadows: poppies, daisies and crown daisies so close together that they colour the slope. Below the ruins beside the track, where the path from the wood comes out at the ruins, and below the orchard.
// [middle x, z, half width, half depth]. Bushes make room for them (flora.js), ways and walls cut their edge
export const BLOOMS = [[36, 32, 10, 6.5], [6.5, 74.5, 6.5, 7], [-259, 50.5, 9, 5]];
const bloomAt = k => 1 - sstep(.7, 1.05, k);
export const blooms = (x, z) => Math.max(...BLOOMS.map(([a, b, w, d]) => bloomAt(Math.hypot((x - a) / w, (z - b) / d))));
// w: some noise around 0 that frays the rim
export const GLSL_BLOOMS = /* glsl */`float blooms( vec2 p, float w ) { float d = 9.; ${BLOOMS.map(([a, b, w, d]) => `d = min( d, length( ( p - vec2( ${a.toFixed(1)}, ${b.toFixed(1)} ) ) / vec2( ${w.toFixed(1)}, ${d.toFixed(1)} ) ) ); `).join('')}return 1. - smoothstep( .7, 1.05, d + w ); }`;
// from the spring one looks down to the sea and to Es Vedrà: nothing tall stands in this gap
export const outlook = (x, z) => z < SZ - 4 && Math.abs(x - SX - (SZ - z) * .012) < 2.2 + (SZ - z) * .085;
// The films of the five lookouts (visitCairn in quests.js) fly backwards from (5 m behind the cairn, 3 to its side) to (8, 6 on the other side) and 7 m up, then they look over it to Es Vedrà. No crown may reach up into this way or stand close before the lens
export const FILM = QPOS.cairns.map(([x, z]) => { const a = -30 - x, b = -485 - z, l = Math.hypot(a, b), at = (u, v) => [x + (a * u + b * v) / l, z + (b * u - a * v) / l]; return { from: at(-5, 3), to: at(-8, -6), eye: at(80, 0) }; });
const beside = (x, z, [a, b], [c, d]) => { const u = c - a, v = d - b, l = Math.hypot(u, v), k = ((x - a) * u + (z - b) * v) / l; return [k, Math.abs((x - a) * v - (z - b) * u) / l, l]; };      // metres along a line and to its side
export const filmed = (x, z, size) => FILM.some(({ from, to, eye }) => { const [k, d, l] = beside(x, z, from, to), [n, e] = beside(x, z, to, eye); return k > -1.5 && k < l + 1.5 && d < (size > 2.6 ? 1.6 + size * .3 : size * .55) && size * 1.05 > 2.2 + 4 * k / l || size > 4.4 && n > 0 && n < 18 && e < .8 + size * .3 + n * .12; });
// pines that grew here long before the wood was planted (flora.js draws them, they stay where they are)
const OLD = [[-55.2, 55.6], [-47.4, 54.2], [-41.2, 58.4], [-4.4, 69.5], [-69.3, 88.9], [-58.1, 88.7], [-44.3, 87.7], [-56.5, 93.1], [-42.7, 92.1], [-44.5, 97.3], [-33.9, 98.8], [-74.4, 105.4], [-46.2, 104.2], [-38.4, 103.2], [-23.9, 108.1], [-67.5, 115.1], [-66, 119.5], [-54.6, 123.8], [-49.4, 125.3], [-47.8, 129.6]];

// what lies and stands dead in it: a fallen pine (middle, half its length, radius, turn like rotation.y) and stumps [x, z, radius, height]
export const LOG = { x: -52.4, z: 72.6, half: 3.3, r: .24, turn: .5 }, STUMPS = [[-26.6, 77.4, .24, .42], [-48.9, 81.2, .28, .34], [-27.2, 96.6, .21, .5], [-14.4, 86.6, .26, .3], [-41.2, 109.6, .22, .4]];
const lying = (x, z) => { const s = Math.sin(LOG.turn), c = Math.cos(LOG.turn), dx = x - LOG.x, dz = z - LOG.z, u = Math.abs(dx * c - dz * s) - LOG.half, v = Math.abs(dx * s + dz * c); return Math.min(Math.hypot(Math.max(u, 0), v) - LOG.r, ...STUMPS.map(([a, b, r]) => Math.hypot(a - x, b - z) - r)); };

// all trunks: x, z, height, young, bend, chance. The dice are thrown once and the same way on every device; what people have built is left alone
export function plantWood() {
  const R = seeded(881), trees = [], walls = SOLIDS.filter(o => Math.hypot((o.x ?? 0) - SX, (o.z ?? 0) - SZ) < REACH + 14);
  const room = (x, z, gap) => { for (const t of trees) if (Math.hypot(t.x - x, t.z - z) < gap) return false; for (const [a, b] of OLD) if (Math.hypot(a - x, b - z) < Math.max(gap, 2.7)) return false; return true; };
  const free = (x, z) => Math.hypot(x - SX, z - SZ) > OPEN && onWay(x, z) > 1.75 && onTrack(x, z) > 2.6 && distPath(x, z) > 3 && !outlook(x, z) && !cleared(x, z) && !nearKey(x, z, 3.4) && lying(x, z) > 2 && !FIELDS.some(([a, b, w, d]) => Math.abs(x - a) < w + 2 && Math.abs(z - b) < d + 2)
    && walls.every(o => { if (o.from !== undefined) return true; const dx = x - o.x, dz = z - o.z, u = Math.abs(dx * (o.c ?? 1) - dz * (o.s ?? 0)) - (o.r || o.hw || 0), v = Math.abs(dx * (o.s ?? 0) + dz * (o.c ?? 1)) - (o.r || o.hd || 0); return Math.hypot(Math.max(u, 0), Math.max(v, 0)) > 2.1; });
  const add = (x, z, tall, young) => trees.push({ x, z, y: H(x, z), size: tall, young, bend: .06 + .3 * R() * R() + (young ? .1 : 0), chance: R(), tint: R(), turn: R() * 6.283, r: tall * .5 });
  // first the ones beside the footpaths, now left, now right: their crowns meet above the head
  for (const P of WAYS) for (let i = 1, side = 1, rest = 2; i < P.length; i++) { const [ax, az] = P[i - 1], [bx, bz] = P[i], l = Math.hypot(bx - ax, bz - az), dx = (bx - ax) / l, dz = (bz - az) / l;
    for (; rest < l; rest += 3.1 + 1.5 * R()) { side = -side; const o = side * (1.95 + 1.1 * R()), x = ax + dx * rest - dz * o, z = az + dz * rest + dx * o, k = woods(x, z), s = R(); if (k > .3 && free(x, z) && room(x, z, 3.1)) add(x, z, 8.6 + 3.6 * s, 0); } rest -= l; }
  // then the wood: tall ones, and young ones where there is still light between them
  for (let i = 0; i < 2600; i++) { const a = R() * 6.283, r = Math.sqrt(R()) * (REACH + 3), x = SX + Math.cos(a) * r, z = SZ + Math.sin(a) * r, k = woods(x, z), q = R(), s = R(); if (q > k * 1.15 - .04 || !free(x, z)) continue; if (room(x, z, 3.5 + 2.4 * (1 - k))) add(x, z, (7 + 5.6 * s) * (.72 + .28 * k), 0); }
  for (let i = 0; i < 900; i++) { const a = R() * 6.283, r = Math.sqrt(R()) * (REACH + 5), x = SX + Math.cos(a) * r, z = SZ + Math.sin(a) * r, k = woods(x, z), q = R(), s = R(); if (q > .12 + .5 * k * (1.3 - k) || k < .04 || !free(x, z) || onWay(x, z) < 2.1) continue; if (room(x, z, 2.5)) add(x, z, 1.5 + 2.7 * s * s, 1); }
  return trees;
}

// old trees that nobody has planted: savins on the cliffs, bent inland by the sea wind (kind 4), wild olives (5), tamarisks behind the beaches (6). x, z, kind, height, how far bent. Drawn like the fruit trees of the farms
export const WILDTREES = [[-105.5,1,4,3.3,.63],[-159.9,-6.8,4,2.4,.61],[-180.6,-13.4,4,2.4,.62],[-110.3,-10.1,4,3.8,.43],[-132.1,-11.2,4,2.8,.52],[-191.1,-.7,4,3.7,.65],[-172.5,-5.5,4,3.1,.44],[-138.5,-17.1,4,3.9,.41],[-188.8,-8.6,4,3.6,.57],[-161.5,-20.5,4,3.4,.74],[-119.3,-11.7,4,2.5,.62],[120.7,13.4,4,3,.58],[147.7,-9.6,4,3.2,.67],[118.1,4.4,4,3.4,.66],
  [-115.5,33.2,5,3.6,.1],[-112,59.4,5,3.1,.2],[-113.1,73.8,5,2.9,.1],[-95.5,48.6,5,3.5,.05],[-104.1,84.8,5,3,.21],[67.2,84.1,5,3.4,.13],[114.8,67.3,5,3,.19],[56.2,34.6,5,3.8,.11],[114.8,78.4,5,3,.23],[11.4,48.2,5,3.9,.09],[86.4,30.7,5,3.8,.14],[-286.9,55.5,5,2.9,.21],[-288.4,38.1,5,3.8,.22],[-230.8,56.8,5,2.9,.16],
  [9.2,18.7,6,3.1,.26],[-48.8,15.1,6,2.8,.16],[-11.4,23.8,6,3,.36],[1.6,20.1,6,2.8,.28],[67.6,14.5,6,2.6,.28],[-21,22.2,6,2.6,.21],[66.1,22.6,6,3.1,.23],[55.3,14.8,6,2.3,.16],[-233.1,14.2,6,3.1,.17]];
