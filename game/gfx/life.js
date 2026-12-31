// The small life of the island: wall lizards, hens, sheep with a bell, gulls that land, a hoopoe, cormorants, falcons, bats, crabs, fish in the shallows and bees.
// This file knows where everybody lives and what they do; gfx/zoo.js draws all of them in one draw call (two where they cast a shadow). The models come from sources/models/life.
// Nobody of them stands in the way, holds anything back or is needed for anything. Butterflies, swifts and the gulls over the sea belong to gfx/flora.js, frogs and dragonflies to gfx/spring.js.
import * as THREE from '../lib/three.js';
import { ENV, GFX, LITE, TEST, GROUND, every } from './core.js';
import { H, tab, COAST, INLAND } from './terrain.js';
import { pushOut } from './solid.js';
import { createZoo } from './zoo.js';
import { createLifeSound } from '../lifesound.js';
import '../places/lifetext.js';

const { sin, cos, abs, exp, floor, ceil, min, max, PI, atan2, hypot, sign } = Math, TAU = PI * 2;
const clamp = (x, a, b) => max(a, min(b, x)), sst = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }, ang = a => atan2(sin(a), cos(a));
const near = (now, want, speed, dt) => now + (want - now) * (1 - exp(-speed * dt)), rnd = (a, b) => a + Math.random() * (b - a), pick = l => l[floor(Math.random() * l.length)];
const wave = (t, a, b = 0) => sin(t * a + b) * .6 + sin(t * a * 1.73 + b * 2.1) * .4;

// what the dog has just noticed (gfx/acting.js turns its head there for a moment)
export const NOTICE = { at: new THREE.Vector3(), t: 0 };

/* ================= who there is ================= */
// n: how many at the same time, near: metres up to which all triangles are drawn, see: metres up to which one is drawn at all
const KINDS = {
  lizard: { n: 4, near: 2.6, see: 13, blob: [.022, .054, .66, .030, .10] }, crab: { n: 3, near: 2.4, see: 13, blob: [.075, .050, .80, 0, .42] },
  hen: { n: 5, near: 7, see: 62, cast: true, blob: [.10, .15, .42], coats: [0, 1, 0, 3, 2] }, cock: { n: 1, near: 8, see: 62, cast: true, blob: [.11, .16, .42] },
  gull: { n: 3, near: 8, see: 85, cast: true, blob: [.11, .22, .40] }, gullF: { n: 3, near: 14, see: 140 },
  hoopoe: { n: 1, near: 5, see: 40, cast: true, blob: [.05, .11, .40] }, hoopoeF: { n: 1, near: 8, see: 60 },
  shag: { n: 2, near: 11, see: 150, blob: [.11, .15, .40] }, shagW: { n: 1, near: 11, see: 150, blob: [.11, .15, .40] },
  falcon: { n: 3, near: 18, see: 280 }, bat: { n: 5, near: 7, see: 42 }, sheep: { n: 3, near: 12, see: 190, cast: true, blob: [.24, .42, .40], coats: [0, 4, 0] }, fish: { n: 14, near: 3.5, see: 24, blob: [.12, .34, .42, 0, .5] }, bee: { n: 10, near: 3, see: 8 }
};

/* ================= where they live ================= */
// walls and stones for the lizards: a line along the top from x0, z0 to x1, z1, the heights of the stones along it in millimetres above y (measured on the drawn stones, tests/game/n_life.js checks them), and the points of the line at which a stone is level enough to lie on, with its fall to the side.
// half: centimetres from the line to the edge, along both sides of a wall of loose stones, where it hides in a gap; one number: a smooth wall, there it runs down to the ground; 0: a rock, there it slips into a crack at the end of the line
export const WALLS = [];
const wall = (half, x0, z0, x1, z1, y, mm, rest) => { const n = mm.length - 1, l = hypot(x1 - x0, z1 - z0); WALLS.push({ p: mm.map((h, i) => [x0 + (x1 - x0) * i / n, y + h / 1000, z0 + (z1 - z0) * i / n]), rest: rest.map(i => (i[0] ?? i) / n), roll: new Map(rest.map(i => [(i[0] ?? i) / n, i[1] || 0])), side: [(z1 - z0) / l, -(x1 - x0) / l], half, deep: half > 0 ? .56 : .13, by: null }); };
wall([[17, 17, 18, 18, 18, 18, 22, 23, 24, 23, 18, 25, 24, 20, 18, 22, 22, 18, 20, 20, 20, 18, 18, 21, 22, 18], [21, 21, 20, 20, 20, 20, 20, 20, 20, 18, 20, 22, 20, 19, 19, 21, 23, 23, 21, 23, 25, 24, 25, 25, 22, 21]], -29, 38.81, -31, 38.51, 8.298, [28, 37, 47, 45, 36, 27, 48, 64, 68, 70, 75, 79, 69, 39, 42, 57, 61, 40, 51, 80, 84, 76, 47, 18, 13, 0], [[6, -.07], 7, [8, .04]]);      // the wall of the farm, right and left of its gate
wall([[19, 19, 19, 19, 18, 18, 18, 18, 23, 25, 24, 22, 18, 18, 22, 23, 22, 20, 20, 22, 23, 20, 18, 18], [23, 26, 28, 25, 18, 24, 26, 26, 26, 20, 22, 20, 20, 20, 20, 21, 21, 20, 20, 20, 20, 23, 24, 20]], -23.6, 39.65, -25.45, 39.35, 8.349, [28, 40, 51, 72, 81, 79, 70, 34, 24, 15, 25, 18, 28, 38, 51, 47, 36, 8, 5, 2, 23, 35, 36, 0], [[3, -.1], [10, .13], [15, .35], 20, 21]);
wall(21, 123.86, 26.87, 126.35, 24.34, 10.049, Array(34).fill(0), [3, 7, 12, 16, 20, 25, 29]); wall(21, 128.07, 24.39, 130.87, 26.08, 10.049, Array(32).fill(0), [3, 8, 13, 17, 22, 27]); wall(21, 119.63, 35.37, 121.77, 37.33, 10.049, Array(28).fill(0), [3, 7, 12, 17, 21, 25]);      // the low walls round the square of the village
wall([[18, 18, 18, 18, 18, 18, 18, 18, 18, 18, 18, 18, 19, 21, 21, 18, 18, 21, 21, 21, 21, 19, 22, 26, 18, 22, 23, 23], [30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 28, 27, 29, 29, 28, 25, 24, 18, 19, 21, 23, 23, 21, 20, 22, 25, 22, 18]], 51.8, 43.8, 54.2, 43.4, 7.884, [60, 101, 110, 110, 111, 111, 105, 76, 57, 79, 73, 68, 60, 44, 45, 97, 107, 122, 119, 109, 91, 60, 38, 35, 32, 10, 48, 44], [[12, -.04], [17, .05], [19, .08], [22, -.13], [23, -.1]]);      // the house above the bay, beside its gate
wall(0, -157.4, -4.6, -155.6, -4.4, 34.675, [130, 149, 167, 185, 202, 205, 208, 200, 185, 177, 172, 192, 216, 226, 229, 232, 202, 166, 136, 110, 89, 68, 43, 0], [[2, -.13], [5, -.45], [6, -.34], [7, -.31], [10, -.11], [13, -.3]]);      // rocks at the tower
wall(0, -260.5, -11.6, -257, -11.2, .796, [0, 63, 79, 89, 62, 39, 30, 41, 17, 4, 3, 34, 67, 110, 140, 150, 158, 153, 148, 143, 139, 155, 167, 177, 167, 121, 68, 25, 23, 30], [[2, -.1], [4, .13], [10, .13], 15, 16, 17, 18]);      // the rim of the pools at the quarry
// rocks in the sea for the cormorants: x, y, z and where they look. The last one is there only while the boat is on its way
export const PERCH = [
  [[136.5, 3.70, -17, -2.2], [129.6, 3.07, -17.6, 2.6], [130, .985, -16, 1.2]], [[-276, 1.98, -18.1, .6], [-279.5, 2.205, -15.6, 2.3], [-278.1, 1.115, -17, -.6]], [[58.6, 1.953, -71.4, .5], [57.4, 1.825, -72, 2.4], [57.3, .865, -70, -.5]]
];
// slopes for the sheep: middle and how far they stray
export const MEADOWS = [[-287, 104, 6], [33, 40, 5.5]];
// for the crabs, along the stones by the water: a is the side on which one is gone
export const ROCKS = [{ a: [-277.66, .50, -9], b: [-278.9, .522, -9.1] }, { a: [-275.30, .555, -9], b: [-274, .576, -8.95] }, { a: [-273.42, .54, -8.9], b: [-272.2, .546, -9.05] }, { a: [-259.2, .80, -11.4], b: [-258.3, .945, -11.4], arch: .26 }].map(r => ({ ...r, by: null }));
const FINCA = (x, z) => [-28 - .99281 * x + .11971 * z, 47 - .11971 * x - .99281 * z];      // a place in the yard of the farm: x, z as in gfx/houses.js

// where an owl may call from: tall pines, x and z
const OWLS = [[-58, 26], [-72, 34], [-86, 14], [-100, 30], [-40, 72], [-22, 98], [-46, 96], [6, 62], [36, 70], [48, 40], [84, 46], [104, 52], [140, 48], [-136, 22], [-164, 20], [-244, 66], [-262, 108], [-292, 78], [20, 44]];

/* ================= loading ================= */
let files = null, picture = null;
const coming = Promise.all([fetch('assets/gx_life.json').then(r => r.ok ? r.json() : Promise.reject(r.status)), new THREE.TextureLoader().loadAsync(`assets/gx_life_c${LITE ? '_m' : ''}.webp`)]).then(([j, t]) => { files = j; picture = t; t.flipY = false; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = LITE ? 2 : 4; }).catch(e => console.warn('asset', 'life', e));
export const lifeReady = () => coming;      // begins with the page, so that nobody waits for it later

/* ================= bones ================= */
const turn = (s, n, x = 0, y = 0, z = 0) => { const i = s.k.ix[n] * 3; s.e[i] = x; s.e[i + 1] = y; s.e[i + 2] = z; }, shift = (s, n, x = 0, y = 0, z = 0) => { const i = s.k.ix[n] * 3; s.t[i] = x; s.t[i + 1] = y; s.t[i + 2] = z; };
function stand(s, x, y, z, yaw) { s.pos[0] = x; s.pos[1] = y; s.pos[2] = z; const a = sin(yaw), c = cos(yaw); s.F[0] = a; s.F[1] = 0; s.F[2] = c; s.R[0] = c; s.R[1] = 0; s.R[2] = -a; s.U[0] = s.U[2] = 0; s.U[1] = 1; }
// feet on a slope or on a wall: up is the direction away from the ground
function lean(s, nx, ny, nz) { const F = s.F, R = s.R, U = s.U, l = hypot(nx, ny, nz) || 1; U[0] = nx / l; U[1] = ny / l; U[2] = nz / l; const d = F[0] * U[0] + F[1] * U[1] + F[2] * U[2]; let a = F[0] - U[0] * d, b = F[1] - U[1] * d, c = F[2] - U[2] * d; const m = hypot(a, b, c) || 1; a /= m; b /= m; c /= m; F[0] = a; F[1] = b; F[2] = c; R[0] = U[1] * c - U[2] * b; R[1] = U[2] * a - U[0] * c; R[2] = U[0] * b - U[1] * a; }
// in the air: heading, climb, bank (positive: into a turn to the right of the picture's x)
function soar(s, x, y, z, yaw, climb, bank) { const a = sin(yaw), c = cos(yaw), p = sin(climb), q = cos(climb), b = sin(bank), d = cos(bank), F = s.F, R = s.R, U = s.U; s.pos[0] = x; s.pos[1] = y; s.pos[2] = z; F[0] = a * q; F[1] = p; F[2] = c * q; const ux = -a * p, uy = q, uz = -c * p, rx = c, rz = -a; R[0] = rx * d - ux * b; R[1] = -uy * b; R[2] = rz * d - uz * b; U[0] = ux * d + rx * b; U[1] = uy * d; U[2] = uz * d + rz * b; }
// two legs of a bird: ph phase, k how wide the steps, sit 0..1 folded below the body, tilt of the body that the legs do not follow
function strut(s, ph, k, sit = 0, tilt = 0) {
  for (const [n, o] of [['L', 0], ['R', PI]]) { const c = cos(ph + o), up = max(0, -sin(ph + o)) * min(1, k * 2.2), a = -c * k - up * .30 - tilt + sit * 1.2, b = up * 1.15 - sit * 2.3; turn(s, 'legA' + n, a); turn(s, 'legB' + n, b); turn(s, 'footE' + n, -(a + b + tilt) + up * .35); }
}
// a bird that walks keeps its head where it is while the body moves on, then the head catches up
const nod = (ph, amp) => { const u = (ph / PI + .15) % 1; return u < .68 ? amp * (1 - 2 * u / .68) : amp * (-1 + 2 * (u - .68) / .32); };
function flap(s, up, late, sweep = 0) { turn(s, 'wingAL', 0, sweep, up); turn(s, 'wingAR', 0, -sweep, -up); turn(s, 'wingBL', 0, -sweep * 1.6, late); turn(s, 'wingBR', 0, sweep * 1.6, -late); }

/* ================= everybody together ================= */
// The ground that is drawn is a net of triangles and lies up to 10 cm beside H(). Under a man nobody sees that, under a hen everybody does: where animals walk, the true height is read out of the triangles once. x0, x1, z0, z1
const WALKED = [[-37, -19, 29, 46], [-34, 67, -2, 17], [-252, -238, -14, -1], [117, 132, -16, -5], [-97, -54, 9, 30], [-268, -258, 54, 77], ...MEADOWS.map(m => [m[0] - m[2] - 2, m[0] + m[2] + 2, m[1] - m[2] - 2, m[1] + m[2] + 2])];
function trueGround(walkY) {
  const STEP = .25, maps = WALKED.map(([x0, x1, z0, z1]) => { const w = ceil((x1 - x0) / STEP) + 1, h = ceil((z1 - z0) / STEP) + 1; return { x0, z0, w, h, a: new Float32Array(w * h).fill(-99) }; });
  for (const t of GROUND) { const g = t.geometry, p = g.attributes.position.array, I = g.index.array, B = g.boundingBox; for (const m of maps) {
    const X1 = m.x0 + (m.w - 1) * STEP, Z1 = m.z0 + (m.h - 1) * STEP; if (B.min.x > X1 || B.max.x < m.x0 || B.min.z > Z1 || B.max.z < m.z0) continue;
    for (let i = 0; i < I.length; i += 3) { const a = I[i] * 3, b = I[i + 1] * 3, c = I[i + 2] * 3, ax = p[a], az = p[a + 2], bx = p[b], bz = p[b + 2], cx = p[c], cz = p[c + 2], lx = min(ax, bx, cx), hx = max(ax, bx, cx), lz = min(az, bz, cz), hz = max(az, bz, cz); if (hx < m.x0 || lx > X1 || hz < m.z0 || lz > Z1) continue;
      const D = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz); if (abs(D) < 1e-9) continue; const u1 = min(m.w - 1, floor((hx - m.x0) / STEP)), v1 = min(m.h - 1, floor((hz - m.z0) / STEP));
      for (let v = max(0, ceil((lz - m.z0) / STEP)); v <= v1; v++) for (let u = max(0, ceil((lx - m.x0) / STEP)); u <= u1; u++) { const x = m.x0 + u * STEP - cx, z = m.z0 + v * STEP - cz, k = ((bz - cz) * x + (cx - bx) * z) / D, l = ((cz - az) * x + (ax - cx) * z) / D; if (k > -1e-4 && l > -1e-4 && k + l < 1.0002) { const y = k * p[a + 1] + l * p[b + 1] + (1 - k - l) * p[c + 1], q = v * m.w + u; if (y > m.a[q]) m.a[q] = y; } } } } }
  return (x, z) => { const y = walkY(x, z); for (const m of maps) { const u = (x - m.x0) / STEP, v = (z - m.z0) / STEP, i = floor(u), j = floor(v); if (i < 0 || j < 0 || i > m.w - 2 || j > m.h - 2) continue; if (y - H(x, z) > .02) return y;      // a floor, a step, a terrace
    const q = j * m.w + i, a = m.a, f = u - i, g = v - j, d = (a[q] * (1 - f) + a[q + 1] * f) * (1 - g) + (a[q + m.w] * (1 - f) + a[q + m.w + 1] * f) * g; return abs(d - y) < .25 ? d : y; } return y; };
}
// cat: where a cat is that walks with the player, if there is one; level: how much of the voices may be heard at this moment, atSea: the boat is on its way
export function buildLife({ world, camera, groundY: walkY, spot, say, t, audio, still = () => false, hour = () => .2, level = () => 1, cat = () => null, atSea = () => false }) {
  const groundY = trueGround(walkY);
  if (!files || TEST.has('nolife')) return null;
  const zoo = createZoo(files, picture, KINDS), herds = [], _p = { x: 0, z: 0 }; world.add(zoo.mesh); let now = 0, calm = false, dark = 0, wet = 0, fast = 0, lx = 0, lz = 0, told = 0;
  const voices = audio ? createLifeSound({ audio, camera, level, trees: OWLS.map(([x, z]) => [x, H(x, z) + 5, z]), ponds: [[INLAND.spring[0], H(INLAND.spring[0], INLAND.spring[1]) + .3, INLAND.spring[1]], [INLAND.orchard[0], H(INLAND.orchard[0], INLAND.orchard[1]) + .3, INLAND.orchard[1]]], church: [128, H(128, 33) + 11, 33] }) : null, sound = voices && voices.make;
  const you = ENV.you, dog = ENV.dog, eye = camera.position, snd = (n, s, k = 1) => { if (sound) sound(n, s.pos[0], s.pos[1], s.pos[2], k); };
  const far = (x, y, z) => hypot(eye.x - x, eye.y - y, eye.z - z), show = (s, d, size = 1) => { const e = s.k.see * (GFX.level ? 1 : .8); s.size = size * sst(e, e * .86, d); s.on = s.size > .02; return s.on; }, hide = s => { if (s) s.on = false; };
  // the nearest one to be afraid of: distance as it feels (a dog feels nearer, a runner too), and where it stands
  const puss = [1e4, 0, 1e4], F = { d: 99, x: 0, z: 0, dog: false, by: null }, movers = [you, dog, puss].map(p => ({ p, x: p[0], z: p[2], vx: 0, vz: 0 })); const fear = (x, z, dogK = .55) => { const a = hypot(you[0] - x, you[2] - z) / (1 + fast * .5), b = hypot(dog[0] - x, dog[2] - z) * dogK, c = hypot(puss[0] - x, puss[2] - z) * dogK; F.dog = b < a; F.d = min(a, b, c); const w = c < min(a, b) ? puss : F.dog ? dog : you; F.x = w[0]; F.z = w[2]; F.by = movers[w === you ? 0 : w === dog ? 1 : 2]; return F.d; };
  // the dog looks at what moves close to it, not more often than every few seconds
  const notice = s => { if (now - told < 5 || hypot(dog[0] - s.pos[0], dog[2] - s.pos[2]) > 8) return; told = now; NOTICE.at.set(s.pos[0], s.pos[1] + .1, s.pos[2]); NOTICE.t = 1.5; };
  // one step on the ground: turns towards the goal, walks, keeps out of walls. Returns the metres that are left
  function step(a, dt, tx, tz, v, spin = 5) {
    const dx = tx - a.x, dz = tz - a.z, d = hypot(dx, dz), q = d > .01 ? ang(atan2(dx, dz) - a.yaw) : 0; a.yaw += clamp(q, -spin * dt, spin * dt); a.v = near(a.v, d < .03 ? 0 : v * clamp(cos(q) * 1.15, .12, 1), 7, dt);
    const l = min(d, a.v * dt); _p.x = a.x + sin(a.yaw) * l; _p.z = a.z + cos(a.yaw) * l; pushOut(_p, a.r || .15, groundY(_p.x, _p.z)); a.x = _p.x; a.z = _p.z; return d;
  }
  const flat = (s, a, y) => { stand(s, a.x, y, a.z, a.yaw); const e = .25, nx = (groundY(a.x - e, a.z) - groundY(a.x + e, a.z)) / (2 * e), nz = (groundY(a.x, a.z - e) - groundY(a.x, a.z + e)) / (2 * e); if (abs(nx) + abs(nz) < 1.2) lean(s, nx * (a.tilt ?? 1), 1, nz * (a.tilt ?? 1)); };

  // a group that belongs to a place goes to another one: it fades away, moves, and comes again
  const move = (g, to, dt, then) => { if (g.at !== to) { g.k -= dt * 1.4; if (g.k <= 0 || !g.at) { g.at = to; g.k = 0; if (to && then) then(to); } } else g.k = min(1, g.k + dt); return g.at; };

  /* ---------- hens: they scratch, peck, and run from the dog ---------- */
  {
    const [cx, cz] = FINCA(-.6, 6.4), R = 3.6, sleepers = [], birds = [];
    for (let i = 0; i < 6; i++) { const s = zoo.take(i ? 'hen' : 'cock'); if (!s) continue; const [rx, rz] = FINCA(-2.9 + i * .36, 3.55 + (i % 2) * .16), a = i * 1.05; birds.push(s.me = { s, r: .13, x: cx + cos(a) * R * .6, z: cz + sin(a) * R * .55, yaw: a * 2.1, v: 0, ph: i, do: 'look', left: rnd(.2, 2), tx: 0, tz: 0, peck: 0, down: 0, beat: 0, hy: 0, hp: 0, wy: 0, wp: 0, sit: 0, tilt: .35, size: i ? .94 + .025 * i : 1.04, bed: [rx, rz], cock: !i }); }
    const LOW = [[-8.6, 7.6, -1.6, 7.9], [1.5, 8, 9, 8.2]].map(([a, b, c, d]) => [...FINCA(a, b), ...FINCA(c, d)]);      // the two low walls beside the gate: people may step over them, hens walk round
    const round = b => { for (const [ax, az, bx, bz] of LOW) { const X = bx - ax, Z = bz - az, k = clamp(((b.x - ax) * X + (b.z - az) * Z) / (X * X + Z * Z), 0, 1), dx = b.x - ax - X * k, dz = b.z - az - Z * k, l = hypot(dx, dz); if (l < .42 && l > 1e-4) { b.x += dx / l * (.42 - l); b.z += dz / l * (.42 - l); } } };
    const inYard = (x, z, k = 1) => { const d = hypot(x - cx, z - cz); return d > R * k ? [cx + (x - cx) / d * R * k, cz + (z - cz) / d * R * k] : [x, z]; };
    herds.push(dt => {
      const D = far(cx, 8, cz), go = D < 70; if (!go) { for (const b of birds) hide(b.s); return; }
      for (const b of birds) {
        const s = b.s, d = far(b.x, 8, b.z); if (!show(s, d, b.size)) continue; const f = fear(b.x, b.z), bed = dark > .55 || wet > .35; b.left -= dt;
        if (f < (b.cock ? 1.15 : 1.5) && b.do !== 'run') { b.do = 'run'; b.left = rnd(.9, 1.7); b.side = Math.random() < .5 ? -1 : 1; snd(b.cock ? 'cock' : 'hen', s, 1); notice(s); }
        if (b.do === 'run') {      // away from it, and where the yard ends round the side
          let ax = b.x - F.x, az = b.z - F.z; const l = hypot(ax, az) || 1; ax /= l; az /= l; const w = F.by, sp = hypot(w.vx, w.vz), aside = sst(1, 2.6, sp) * (1 - sst(1.6, 3, l)); if (aside > 0) { const c = (-ax * w.vx - az * w.vz) / sp, o = (ax * w.vz - az * w.vx) / sp; if (abs(o) > .12) b.side = o < 0 ? -1 : 1; if (c < .3) { ax += (w.vz / sp * b.side - ax) * aside; az += (-w.vx / sp * b.side - az) * aside; } }      // who comes fast is not outrun but dodged
          let [tx, tz] = inYard(b.x + ax * 2.4, b.z + az * 2.4); if (hypot(tx - b.x, tz - b.z) < .8) [tx, tz] = inYard(b.x - az * b.side * 2.4 + ax * .4, b.z + ax * b.side * 2.4 + az * .4); step(b, dt, tx, tz, calm ? .9 : 2.7 + 1.1 * aside, 12 + 10 * aside); if (b.left < 0 && f > 1.9) { b.do = 'look'; b.left = rnd(.8, 2.4); }
        } else if (bed) { if (step(b, dt, b.bed[0], b.bed[1], .75) < .12) { b.v = 0; b.sit = near(b.sit, 1, 1.6, dt); } else b.sit = near(b.sit, 0, 4, dt); b.do = 'bed'; b.wy = b.hy; b.wp = .1; }
        else {
          b.sit = near(b.sit, 0, 3, dt); if (b.do === 'walk') { if (step(b, dt, b.tx, b.tz, b.cock ? .42 : .5, 4) < .1) b.left = -1; } else b.v = near(b.v, 0, 9, dt);
          if (b.left < 0) { const q = Math.random(); if (q < .42) { const a = rnd(0, TAU), l = rnd(.5, 2.2);[b.tx, b.tz] = inYard(b.x + cos(a) * l, b.z + sin(a) * l, .95); b.do = 'walk'; b.left = 6; } else if (q < (b.cock ? .6 : .86)) { b.do = 'peck'; b.left = rnd(1.2, 3.6); } else { b.do = 'look'; b.left = rnd(.8, 3); if (Math.random() < .16) snd(b.cock && hour() < .5 ? 'crow' : 'hen', s, .6); } b.wy = rnd(-.9, .9); b.wp = rnd(-.15, .2); }
          if (b.do === 'look' && Math.random() < dt * 1.3) { b.wy = rnd(-1, 1); b.wp = rnd(-.2, .25); }
        }
        if (b.do === 'run') { const dx = b.x - F.x, dz = b.z - F.z, l = hypot(dx, dz); if (l < .42 && l > 1e-4) { const k = min(.42 - l, 4 * dt) / l; b.x += dx * k; b.z += dz * k; } }      // nobody treads on one
        round(b);
        // the head of a hen moves in short jerks. While it pecks: down, tap, up a little, tap
        const k = calm ? 6 : 20; b.hy = near(b.hy, b.do === 'look' ? b.wy : 0, k, dt); b.hp = near(b.hp, b.do === 'look' ? b.wp : 0, k, dt); b.down = near(b.down, b.do === 'peck' ? 1 : 0, 6, dt); b.beat += dt; const tap = b.do === 'peck' ? max(0, sin(b.beat * 9)) ** 3 * (sin(b.beat * 1.7) > -.3 ? 1 : 0) : 0, rake = b.do === 'peck' && sin(b.beat * .9 + b.ph) > .82 ? sin(b.beat * 16) : 0;
        b.ph = (b.ph + b.v * dt * TAU / .24) % (TAU * 8); const go2 = sst(.03, .3, b.v), run = sst(1, 2.2, b.v), tilt = .54 * b.down + .18 * run, low = max(b.sit, .46 * b.down), y = groundY(b.x, b.z); flat(s, b, y + .002);
        shift(s, 'body', 0, -.112 * low + abs(sin(b.ph)) * .006 * go2, 0); turn(s, 'body', tilt, rake * .05, sin(b.ph) * .04 * go2); strut(s, b.ph, .40 * go2 + .24 * run, low, tilt); if (rake) turn(s, rake > 0 ? 'legAL' : 'legAR', .5 * abs(rake) - tilt);
        shift(s, 'neck', 0, -.02 * b.sit - .008 * b.down, nod(b.ph, .016) * go2 * (1 - run * .5) + .022 * b.down); turn(s, 'neck', 1.78 * b.down + tap * .14 + run * .25 + b.sit * .25, b.hy * .35); turn(s, 'head', b.hp - .70 * b.down + tap * .10 - run * .3 - tilt * (1 - b.down), b.hy * .75, b.hy * .1); turn(s, 'tail', -.10 * run - .12 * b.down + .03 * sin(now * 1.3 + b.size * 40), 0);
        const w = run * (calm ? 0 : .5 + .5 * sin(b.beat * 34)); turn(s, 'wingL', 0, -.35 * w, .75 * w); turn(s, 'wingR', 0, .35 * w, -.75 * w);
      }
    });
  }

  /* ---------- lizards: they lie in the sun, do press-ups, and are gone ---------- */
  {
    const own = []; for (let i = 0; i < KINDS.lizard.n; i++) { const s = zoo.take('lizard'); if (s) own.push(s.me = { s, home: null, u: 0, v: 0, dir: 1, ph: 0, run: 0, left: 1, gone: 0, over: 0, up: 0, hy: 0, wy: 0, size: 1.08 + .07 * i, side: i % 2 ? 1 : -1, off: 0, woff: 0, yaw: 0, tip: 0 }); }
    const at = (W, u, o) => { const P = W.p, n = P.length - 1, i = min(n - 1, max(0, floor(u * n))), f = u * n - i, a = P[i], b = P[i + 1]; o.x = a[0] + (b[0] - a[0]) * f; o.y = a[1] + (b[1] - a[1]) * f; o.z = a[2] + (b[2] - a[2]) * f; return o; }, q = {}, q2 = {}, long = W => W.len || (W.len = W.p.slice(1).reduce((s, b, i) => s + hypot(b[0] - W.p[i][0], b[2] - W.p[i][2]), 0));
    let look = 0; herds.push(dt => {
      if ((look -= dt) < 0) { look = .5; const list = WALLS.map((W, i) => ({ W, d: far(...W.p[W.p.length >> 1]) })).filter(e => e.d < KINDS.lizard.see + 3).sort((a, b) => a.d - b.d).slice(0, own.length); for (const l of own) if (l.home && !list.some(e => e.W === l.home)) { l.home.by = null; l.home = null; } for (const e of list) if (!e.W.by) { const l = own.find(o => !o.home); if (l) { l.home = e.W; e.W.by = l; l.u = l.to = pick(e.W.rest); l.over = l.gone = 0; l.run = l.v = 0; l.left = rnd(1, 5); l.dir = l.side; } } }
      const cold = dark > .35 || wet > .12 || ENV.sunVis < .02 && ENV.cover > .9;
      for (const l of own) {
        const s = l.s, W = l.home; if (!W) { hide(s); continue; } at(W, l.u, q); const d = far(q.x, q.y, q.z), L = long(W), f = min(hypot(you[0] - q.x, (you[1] + .9 - q.y) * .5, you[2] - q.z) / (1 + fast * .45), hypot(dog[0] - q.x, (dog[1] + .4 - q.y) * .5, dog[2] - q.z) * .8, hypot(puss[0] - q.x, (puss[1] + .3 - q.y) * .5, puss[2] - q.z) * .8); l.left -= dt;
        // off: over the edge and into a gap between the stones; it comes back when it has been quiet for a while
        if (l.gone > 0) { l.gone -= dt; if (l.gone <= 0) { if (f < 3.6 || cold) l.gone = 1.5; else { l.to = pick(W.rest); l.dir = l.to > l.u ? 1 : -1; l.back = 1; } } if (l.gone > 0) { hide(s); continue; } }
        if ((f < 1.75 || cold) && !l.flee && !calm) { l.flee = true; l.back = 0; { const b = hypot(dog[0] - q.x, dog[2] - q.z) < hypot(you[0] - q.x, you[2] - q.z) ? dog : you; l.over2 = (q.x - b[0]) * W.side[0] + (q.z - b[2]) * W.side[1] < 0 ? -1 : 1; } l.to = l.u < .5 ? 0 : 1; if (abs(l.to - l.u) * L > .9) l.to = l.u + sign(l.to - l.u) * .9 / L; notice(s); if (f < 1.75 && d < 5) snd('lizard', s); }
        if (calm && cold) { hide(s); continue; }
        const want = l.flee ? 1.35 : .55, gap = (l.to - l.u) * L, there = abs(gap) < .012; l.v = near(l.v, there || l.over > 0 && l.flee ? 0 : want, 14, dt); if (!there && !(l.back && l.over > .02)) { l.u += sign(gap) * min(abs(gap), l.v * dt) / L; l.dir = sign(gap); }
        const edge = W.half.length ? W.half[(l.over2 || 1) > 0 ? 0 : 1][floor(clamp(l.u, 0, 1) * (W.p.length - 1) + .5)] / 100 : W.half / 100, way = edge + W.deep;
        if (l.flee && there) { l.over += dt * (W.half ? 1.35 : .5) / way; l.v = 1; if (l.over > 1) { l.over = 1; l.flee = false; l.gone = rnd(9, 18); hide(s); continue; } } else if (l.back) { l.over = max(0, l.over - dt * .5 / way); if (l.over > 0) l.v = .5; else l.back = 0; }
        if (!l.flee && !l.back && there && l.left < 0 && !calm) { const near2 = W.rest.filter(r => abs(r - l.u) * L > .05 && abs(r - l.u) * L < .7); if (near2.length && Math.random() < .7) l.to = pick(near2); l.woff = rnd(-1, 1); l.left = rnd(2.5, 9); l.push = Math.random() < .4 ? now + 1 : 0; }
        if (Math.random() < dt * .5) l.wy = rnd(-.6, .6); l.hy = near(l.hy, there ? l.wy : 0, calm ? 3 : 11, dt); l.run = near(l.run, there && !l.flee && !l.back ? 0 : 1, 16, dt); l.off = near(l.off, there ? l.woff : 0, 5, dt); l.ph = (l.ph + l.v * dt * TAU / .115) % (TAU * 8);
        if (!show(s, d, l.size)) continue; at(W, clamp(l.u + .04, 0, 1), q2); if (l.u > .955) { q2.x = 2 * q.x - at(W, l.u - .04, q2).x; q2.y = 2 * q.y - q2.y; q2.z = 2 * q.z - at(W, l.u - .04, {}).z; } const yaw = atan2((q2.x - q.x) * l.dir, (q2.z - q.z) * l.dir) + l.off * .55, slope = (q2.y - q.y) / max(.01, hypot(q2.x - q.x, q2.z - q.z)); l.yaw += clamp(ang(yaw - l.yaw), -14 * dt, 14 * dt); l.tip = near(l.tip, there && !l.over ? W.roll.get(l.to) || 0 : 0, 14, dt);
        const nx = W.side[0] * (l.over2 || 1), nz = W.side[1] * (l.over2 || 1), o = l.over, a = o * way, e = sst(max(0, edge - .05), max(.05, edge + .03), a), drop = max(0, a - edge), out = min(a, edge), sx = q2.x - q.x, sz = q2.z - q.z, sl = hypot(sx, sz) || 1; const yo = o > 0 ? atan2(nx, nz) : l.yaw; stand(s, q.x + nx * out, q.y - drop + .001, q.z + nz * out, o > 0 ? l.yaw + ang(yo - l.yaw) * sst(0, .1, a) : l.yaw); lean(s, -sx / sl * slope * .8 + nx * e * 5 - W.side[0] * l.tip, 1.02 - e * .99, -sz / sl * slope * .8 + nz * e * 5 - W.side[1] * l.tip); if (o > .75) { const c = sst(.75, 1, o); s.size *= 1 - .4 * c; s.pos[0] -= nx * .07 * c; s.pos[2] -= nz * .07 * c; s.pos[1] -= .02 * c; }
        const r = l.run, w = sin(l.ph), c = cos(l.ph), up = l.push && now > l.push && now < l.push + 1.6 ? max(0, sin((now - l.push) / 1.6 * PI * 6)) * .5 : 0, lie = (1 - r) * (1 - up);
        shift(s, 'body', 0, -.0012 * lie, 0); turn(s, 'body', -.02 * lie - up * .16, w * .05 * r); turn(s, 'chest', -.07 * lie, .24 * w * r + .10 * l.hy * (1 - r)); turn(s, 'head', -.16 * lie - .1 * up, -.26 * w * r + l.hy * .6, 0); turn(s, 'hip', .02 * lie + up * .10, -.26 * w * r); for (let i = 1; i < 5; i++) turn(s, 'tail' + i, (i === 1 ? -.01 : .004) * lie + (i === 1 ? up * .06 : 0), .34 * sin(l.ph - .9 * i) * r + (1 - r) * (.10 + .05 * sin(now * .3 + l.size * 50)) * l.side * i * .6, 0);
        for (const [n, m, k] of [['L', 1, 1], ['R', -1, -1]]) { const a = c * k * .62 * r, b = -c * k * .62 * r, ua = max(0, -w * k) * .3 * r, ub = max(0, w * k) * .3 * r; turn(s, 'armA' + n, 0, -a * m, m * (ua - .06 * lie + up * -.3)); turn(s, 'armB' + n, up * .25, 0, m * -ua * .5); turn(s, 'handE' + n, 0, a * m * .7, 0); turn(s, 'legA' + n, 0, -b * m, m * (ub - .025 * lie)); turn(s, 'legB' + n, 0, 0, m * -ub * .5); turn(s, 'footE' + n, 0, b * m * .7, 0); }
      }
    });
  }

  /* ---------- gulls on the beach: they walk along the water, rest, and fly up when somebody comes ---------- */
  {
    const SPOTS = [[24.5, 1.1], [30.5, 1.2], [-9.5, 1.3], [38, 1.0], [-15.5, 1.4], [62, .6], [-246, -8.2], [-243.5, -6.4], [126, -11.2], [122.5, -9]], birds = []; for (let i = 0; i < 3; i++) { const s = zoo.take('gull'), w = zoo.take('gullF'); if (s && w) { const [x, z] = SPOTS[i]; birds.push(s.me = w.me = { s, w, r: .12, x, z, y: 0, hx: x, hz: z, out: false, yaw: rnd(0, 6), v: 0, ph: i, do: 'look', left: rnd(1, 4), tx: x, tz: z, down: 0, hy: 0, wy: 0, hp: 0, beat: i, air: 0, climb: 0, bank: 0, k: 1, sit: 0, tilt: .35, size: .93 + .05 * i }); } }
    const free = (b, tries = 12) => { let best = null, bd = 1e9; for (const p of SPOTS) { const dy = min(hypot(you[0] - p[0], you[2] - p[1]), hypot(dog[0] - p[0], dog[2] - p[1])), taken = birds.some(o => o !== b && hypot(o.hx - p[0], o.hz - p[1]) < 3); if (taken || dy < 10) continue; const q = dy + hypot(b.x - p[0], b.z - p[1]) * .4 + rnd(0, 12); if (q < bd) { bd = q; best = p; } } return best; };
    herds.push(dt => {
      for (const b of birds) {
        const { s, w } = b, d = far(b.x, b.y, b.z); b.left -= dt; b.beat += dt;
        if (b.do !== 'fly') {      // on the ground
          if (d > 95 && atSea() === false) { const p = free(b); if (p && hypot(p[0] - you[0], p[1] - you[2]) < 60 && far(b.hx, 0, b.hz) > 60) { b.x = b.hx = p[0] + rnd(-1, 1); b.z = b.hz = p[1] + rnd(-.3, .3); } hide(s); hide(w); continue; }      // nobody sees it there: it waits where somebody walks
          const f = fear(b.x, b.z, .7), rest = dark > .5; b.y = groundY(b.x, b.z);
          if (f < 3.6 && !calm) { const p = free(b); if (p) { b.do = 'fly'; b.air = 0; b.left = rnd(5, 9); b.to = p; b.hx = p[0] + rnd(-1.2, 1.2); b.hz = p[1] + rnd(-.3, .3); b.out = hypot(b.hx - b.x, b.hz - b.z) > 42; const a = atan2(b.x - F.x, b.z - F.z); b.head = abs(ang(a - PI)) < 1.9 ? a : PI + sign(ang(a - PI)) * 1.4; b.vy = 1.6; b.sp = max(2.2, b.v); b.k = 1; snd('gull', s, 1); snd('wings', s, 1); notice(s); if (Math.random() < .5) for (const o of birds) if (o !== b && o.do !== 'fly' && hypot(o.x - b.x, o.z - b.z) < 5) o.scare = now + rnd(.2, .6); } }
          if (b.scare && now > b.scare) { b.scare = 0; const p = free(b); if (p && !calm) { b.do = 'fly'; b.air = 0; b.left = rnd(6, 10); b.hx = p[0] + rnd(-1.2, 1.2); b.hz = p[1] + rnd(-.3, .3); b.out = hypot(b.hx - b.x, b.hz - b.z) > 42; b.head = PI + rnd(-.8, .8); b.vy = 1.5; b.sp = 2.2; b.k = 1; } }
          if (b.do === 'fly') { hide(s); } else {
            if (f < 5.5 && b.do !== 'walk') { const a = atan2(b.x - F.x, b.z - F.z); b.tx = clamp(b.x + sin(a) * 1.6, b.hx - 5, b.hx + 5); b.tz = clamp(b.z + cos(a) * .5, b.hz - .7, b.hz + 1.2); b.do = 'walk'; b.left = 3; }
            b.sit = near(b.sit, rest && b.do === 'look' ? 1 : 0, 2, dt); if (b.do === 'walk') { if (step(b, dt, b.tx, b.tz, f < 5.5 ? .75 : .34, 4) < .1) b.left = min(b.left, -1); } else b.v = near(b.v, 0, 8, dt);
            if (b.left < 0) { const q = Math.random(); if (rest) { b.do = 'look'; b.left = 5; } else if (q < .45) { b.do = 'walk'; b.left = 7; b.tx = b.hx + rnd(-3.2, 3.2); b.tz = b.hz + rnd(-.45, .8); } else if (q < .62) { b.do = 'peck'; b.left = rnd(.7, 1.6); } else { b.do = 'look'; b.left = rnd(1.5, 6); if (Math.random() < .13) { b.call = now; snd('gull', s, .7); } } b.wy = rnd(-1.1, 1.1); }
            if (!show(s, d, b.size)) { hide(w); continue; } if (Math.random() < dt * .8) b.wy = rnd(-1.2, 1.2); b.hy = near(b.hy, b.do === 'look' ? b.wy : b.wy * .2, 7, dt); b.down = near(b.down, b.do === 'peck' ? 1 : 0, 9, dt); b.ph = (b.ph + b.v * dt * TAU / .30) % (TAU * 8); const g = sst(.03, .3, b.v), tilt = .60 * b.down + .05 * g, cry = b.call && now - b.call < 1.3 ? sin((now - b.call) / 1.3 * PI) : 0, wind = b.do === 'look' && ENV.wind > .35 ? ang(atan2(-ENV.windX, -ENV.windZ) - b.yaw) * dt * .8 : 0; b.yaw += wind;      // in strong wind they all look into it
            flat(s, b, b.y - .004); shift(s, 'body', 0, -.098 * b.sit - .050 * b.down, 0); turn(s, 'body', tilt - cry * .12, 0, sin(b.ph) * .055 * g); strut(s, b.ph, .36 * g, b.sit, tilt); shift(s, 'neck', 0, -.03 * b.sit - .012 * (1 - g) + .012 * cry, nod(b.ph, .014) * g); turn(s, 'neck', 1.12 * b.down - cry * .5, b.hy * .3); turn(s, 'head', -.35 * b.down - tilt * (1 - b.down) + cry * -.35 + .06 * sin(now * .7 + b.size * 30), b.hy * .8); turn(s, 'tail', -.05 * b.down + .03 * sin(now * .9)); hide(w); continue;
          }
        }
        // in the air: up and out over the water, one wide turn, and down where nobody stands
        b.air += dt; if (b.out && (d > 138 || b.air > 45)) { b.out = false; b.x = b.hx + rnd(-14, 14); b.z = b.hz - 34; b.y = 7; b.head = 0; b.air = 2; b.left = -1; }
        const home = b.left < 0 && !b.out, tx = home ? b.hx : clamp(b.hx * .5 + b.x * .5, b.x - 9, b.x + 9), tz = home ? b.hz : tab(COAST, clamp(b.x, -285, 135)) - (b.out ? 150 : 13), dist = hypot(b.hx - b.x, b.hz - b.z), want = b.air < 1 ? b.head : atan2(tx - b.x, tz - b.z), dy = clamp(ang(want - b.head), -1.5 * dt, 1.5 * dt); b.head = ang(b.head + dy); b.bank = near(b.bank, clamp(-dy / max(dt, .001) * .55, -.7, .7), 4, dt);
        const g = max(H(b.x, b.z), 0) + .02, flare = home ? sst(3.4, .3, dist) : 0, high = home ? g + min(4.5, dist * .34) * (dist > .5 ? 1 : dist * 2) : (b.out ? 11 : 4.2) + sin(b.beat * .5 + b.size * 40) * .8; b.sp = near(b.sp, home ? 1.2 + 5.4 * sst(.2, 7, dist) : b.out ? 8.5 : 6.6, 1.6, dt); b.vy = near(b.vy, clamp((high - b.y) * 1.6, -2.6, 2.6), 3, dt); b.x += sin(b.head) * b.sp * dt; b.z += cos(b.head) * b.sp * dt; b.y = max(g, b.y + b.vy * dt); if (home && dist > 14) b.left = -1;
        b.k = near(b.k, b.air < 1.6 || b.vy > .5 ? 1 : flare > .1 ? .9 : .12 + .5 * max(0, sin(b.beat * .8)), 3, dt); b.climb = near(b.climb, flare * .75 + clamp(b.vy * .12, -.35, .5), 5, dt);
        if (home && (dist < .28 || b.air > 40) && b.y < g + .4) { b.do = 'look'; b.left = rnd(2, 5); b.yaw = b.head; b.v = .3; b.x += (b.hx - b.x) * .5; hide(w); snd('wings', s, .4); show(s, d, b.size); flat(s, b, b.y); continue; }
        hide(s); if (!show(w, d, b.size)) continue; const ph = b.beat * (16 - 3 * b.size), beat = sin(ph) * b.k * (.62 + .25 * flare), late = sin(ph - 1.1) * b.k * .5; soar(w, b.x, b.y + .27 * (1 - sst(0, 1, b.air)) + .3 * flare, b.z, b.head, b.climb, b.bank); flap(w, .13 + beat + .25 * flare, -.20 + late, 0); turn(w, 'head', -b.climb * .7, 0); turn(w, 'tail', flare * .5, 0, 0);
      }
    });
  }

  /* ---------- the hoopoe: it walks on the path in front of somebody, flies up and sits down again further on ---------- */
  {
    const s = zoo.take('hoopoe'), w = zoo.take('hoopoeF'), LINES = [[[-24, 12], [-6, 12.6], [12, 12.6], [28, 12]], [[-58, 13.5], [-70, 20], [-80, 26], [-92, 24]], [[-262, 58], [-263, 66], [-264.6, 73]]]; let line = LINES[0], b = { r: .07, tilt: .4, x: -12, z: 12.6, y: 0, yaw: 1, v: 0, ph: 0, do: 'walk', left: 1, u: 1, down: 0, hy: 0, wy: 0, beat: 0, hops: 0, gone: 0, bank: 0 };
    if (s && w) s.me = w.me = b; if (s && w) herds.push(dt => {
      const d = far(b.x, b.y, b.z); b.beat += dt; b.left -= dt; if (b.gone > 0) { b.gone -= dt; hide(s); hide(w); return; } const bad = dark > .4 || wet > .3;
      if (d > 55 || bad) { hide(s); hide(w); if (bad) return; if ((b.check = (b.check || 0) - dt) < 0) { b.check = 2; let best = 1e9; for (const L of LINES) for (let i = 0; i < L.length; i++) { const q = hypot(L[i][0] - you[0], L[i][1] - you[2]); if (q > 14 && q < best) { best = q; if (q < 48) { line = L; b.u = i; b.x = L[i][0]; b.z = L[i][1]; b.do = 'walk'; b.hops = 0; b.tx = b.x; b.tz = b.z; } } } } return; }
      if (b.do !== 'fly') {
        const f = fear(b.x, b.z, .75); b.y = groundY(b.x, b.z); if (f < 4 && !calm) { b.hops++; const next = b.hops > 3 ? null : line.map((p, i) => [i, hypot(p[0] - you[0], p[1] - you[2]), hypot(p[0] - b.x, p[1] - b.z)]).filter(e => e[1] > 9 && e[2] > 5).sort((a, c) => a[2] - c[2])[0]; b.from = [b.x, b.y, b.z]; if (next) { b.u = next[0]; const p = line[b.u]; b.to = [p[0] + rnd(-.8, .8), 0, p[1] + rnd(-.5, .5)]; b.to[1] = groundY(b.to[0], b.to[2]); b.leave = false; } else { const a = atan2(b.x - F.x, b.z - F.z); b.to = [b.x + sin(a) * 26, b.y + 13, b.z + cos(a) * 26]; b.leave = true; } b.air = 0; b.time = max(1.2, hypot(b.to[0] - b.x, b.to[2] - b.z) / 6.2); b.do = 'fly'; snd('wings', s, .6); notice(s); hide(s); }
        else {
          if (f < 7) b.crest = now; if (b.do === 'walk') { if (step(b, dt, b.tx ?? b.x, b.tz ?? b.z, .36, 5) < .08) b.left = min(b.left, -1); } else b.v = near(b.v, 0, 10, dt); if (b.left < 0) { const q = Math.random(); if (q < .5) { const p = line[b.u]; b.do = 'walk'; b.left = 5; b.tx = p[0] + rnd(-2.2, 2.2); b.tz = p[1] + rnd(-.7, .7); } else if (q < .86) { b.do = 'peck'; b.left = rnd(.9, 2.6); } else { b.do = 'look'; b.left = rnd(1, 3); if (Math.random() < .5) snd('hoopoe', s, 1); } b.wy = rnd(-.9, .9); }
          if (!show(s, d)) { hide(w); return; } b.hy = near(b.hy, b.do === 'look' ? b.wy : 0, 12, dt); b.down = near(b.down, b.do === 'peck' ? 1 : 0, 9, dt); b.ph = (b.ph + b.v * dt * TAU / .10) % (TAU * 8); const g = sst(.03, .2, b.v), tilt = .40 * b.down, tap = b.down * max(0, sin(b.beat * 11)) ** 2;
          flat(s, b, b.y + .001); turn(s, 'body', tilt, 0, sin(b.ph) * .05 * g); shift(s, 'body', 0, -.013 * b.down, 0); strut(s, b.ph, .55 * g, 0, tilt); shift(s, 'neck', 0, 0, nod(b.ph, .009) * g); turn(s, 'neck', .75 * b.down + tap * .2 + .10 * g * sin(b.ph * 2), b.hy * .3); turn(s, 'head', .30 * b.down - tilt * (1 - b.down) + tap * .12, b.hy * .8); turn(s, 'tail', -.10 * b.down + .05 * sin(now * 2.1)); hide(w); return;
        }
      }
      b.air += dt; const u = min(1, b.air / b.time), e = u * u * (3 - 2 * u), [x0, y0, z0] = b.from, [x1, y1, z1] = b.to, arc = (b.leave ? 0 : sin(u * PI) * 2.2) + sin(b.air * 5.2) * .22 * sin(u * PI), x = x0 + (x1 - x0) * e, z = z0 + (z1 - z0) * e, y = max(y0 + (y1 - y0) * (b.leave ? u : e) + arc, H(x, z) + min(1.4, b.air * 2, (1 - u) * 6)), head = atan2(x1 - x0, z1 - z0) + sin(b.air * 2.6) * .22;
      if (u >= 1) { if (b.leave) { b.gone = rnd(40, 80); b.x = 1e4; } else { b.do = 'look'; b.left = rnd(1, 2); b.x = x1; b.z = z1; b.y = y1; b.yaw = head; b.tx = x1; b.tz = z1; } hide(w); return; }
      b.x = x; b.y = y; b.z = z; hide(s); if (!show(w, d)) return; const k = .55 + .45 * sin(b.air * 5.2 + 1), ph = b.air * 21; soar(w, x, y + .1, z, head, .1 + .3 * cos(u * PI) + .15 * sin(ph), sin(b.air * 2.6) * .3); flap(w, .15 + sin(ph) * 1.0 * k, sin(ph - .9) * .55 * k, .1); turn(w, 'head', -.1); turn(w, 'tail', .1 * sin(ph));      // a floppy flight, like a very large butterfly
    });
  }

  /* ---------- cormorants on the rocks in the sea: one dries its wings ---------- */
  {
    const own = [zoo.take('shagW'), zoo.take('shag'), zoo.take('shag')].filter(Boolean).map((s, i) => ({ s, hy: 0, wy: 0, hp: 0, wp: 0, size: 1.02 - .05 * i, shake: 0 })); let set = null, look = 0;
    herds.push(dt => {
      if ((look -= dt) < 0) { look = 1; let best = 1e9; const was = set; for (const P of PERCH) { if (P === PERCH[2] && !atSea()) continue; const d = far(...P[0]); if (d < best) { best = d; set = P; } } if (best > 160) set = null; if (set !== was && set) own.forEach((o, i) => { o.p = set[i]; o.yaw = o.p ? o.p[3] : 0; }); }
      own.forEach((o, i) => { const s = o.s, p = set && o.p; if (!p) return hide(s); const d = far(p[0], p[1], p[2]); if (!show(s, d, o.size)) return; if (Math.random() < dt * .45) { o.wy = rnd(-1.2, 1.2); o.wp = rnd(-.3, .12); } if (dark > .5) { o.wy = 1.5; o.wp = .5; } o.hy = near(o.hy, o.wy, 4, dt); o.hp = near(o.hp, o.wp, 4, dt); if (o.shake > 0) o.shake -= dt; else if (Math.random() < dt * .06 && !calm) o.shake = 1.3;
        stand(s, p[0], p[1] - .004, p[2], o.yaw); const q = o.shake > 0 ? sin(o.shake * 24) * sst(0, .3, o.shake) * sst(1.3, 1, o.shake) : 0; turn(s, 'body', -.04 + .02 * sin(now * 1.1 + i), 0, q * .05); turn(s, 'neck', .10 * sin(now * .5 + i * 2), o.hy * .45); turn(s, 'head', o.hp, o.hy * .55, q * .3); turn(s, 'tail', .03 * sin(now * .8)); if (s.k.ix.wingAL !== undefined) { const wet2 = max(wet, dark > .6 ? 1 : 0), a = .10 * sin(now * 1.6) * (.4 + ENV.wind) + q * .35; turn(s, 'wingAL', 0, .15 + wet2 * .9, a - wet2 * .7); turn(s, 'wingAR', 0, -.15 - wet2 * .9, -a + wet2 * .7); } }); });
  }

  /* ---------- Eleonora's falcons: they hang in the wind before the cliffs ---------- */
  {
    const CLIFFS = [[-163, 47, -44, 21], [-232, 34, -40, 16], [-40, 78, -372, 34]], own = [], G = { at: null, k: 0 }; for (let i = 0; i < 3; i++) { const s = zoo.take('falcon'); if (s) own.push(s.me = { s, a: i * 2.1, x: 0, y: 40, z: 0, px: 0, pz: 0, yaw: 0, bank: 0, k: 0, off: i * 7.7, dir: i % 2 ? 1 : -1, size: 1.12 + .04 * i }); }
    herds.push(dt => {
      let C = null, cd = 290; for (const c of CLIFFS) { const d = far(c[0], c[1], c[2]) * (c === G.at ? .8 : 1); if (d < cd) { cd = d; C = c; } } if (dark > .5 || wet > .45) C = null; C = move(G, C, dt); const none = !C;
      for (const o of own) { const s = o.s; if (none) { hide(s); continue; } const t1 = now * .8 + o.off, r = C[3] * (.75 + .4 * wave(now, .11, o.off)), v = 9.5 + 3 * sin(now * .19 + o.off); o.a += o.dir * v / r * dt * (calm ? .5 : 1); const x = C[0] + cos(o.a) * r + wave(now, .07, o.off * 2) * 10, z = C[2] + sin(o.a) * r * .55 + wave(now, .06, o.off * 3) * 5, y = C[1] + wave(now, .17, o.off) * 7 + (o.off % 5); const vx = (x - o.px) / max(dt, .001), vz = (z - o.pz) / max(dt, .001), sp = hypot(vx, vz); if (sp > .5 && sp < 80) { const h = atan2(vx, vz), dh = ang(h - o.yaw); o.yaw += dh * min(1, dt * 6); o.bank = near(o.bank, clamp(-o.dir * .45 + -dh * 3, -.95, .95) * -1, 3, dt); } const vy = (y - o.y) / max(dt, .001); o.px = x; o.pz = z; o.y = y;
        if (!show(s, far(x, y, z), o.size * G.k)) continue; o.k = near(o.k, sin(t1 * .55) + sin(t1 * .83) > .9 ? 1 : 0, 3, dt); const ph = now * 19 + o.off, sw = .12 + .12 * sin(t1 * .4); soar(s, x, y, z, o.yaw, clamp(vy * .05, -.4, .4), -o.bank); flap(s, .06 + .02 * sin(now * 3 + o.off) + sin(ph) * .5 * o.k, .02 + sin(ph - 1) * .32 * o.k, sw); turn(s, 'tail', 0, 0, .15 * sin(now * 1.3 + o.off)); turn(s, 'head', -.05, .2 * sin(now * .6 + o.off)); if (Math.random() < dt * .02) snd('falcon', s, 1); }
    });
  }

  /* ---------- bats: from dusk on, where lamps draw the moths ---------- */
  {
    // middle of their ways and height above the ground there: tried out so that no way leads through a wall or a roof
    const HAUNT = [[-22, 41, 5.4], [121, 24, 3.8], [76, 0, 3.4], [-149, 1, 3.5], [16, 14, 3.6], [103, 19, 3.9], [-268, 82, 3.6]], own = [], G = { at: null, k: 0 }; for (let i = 0; i < KINDS.bat.n; i++) { const s = zoo.take('bat'); if (s) own.push(s.me = { s, off: i * 5.3, x: 0, y: 0, z: 0, yaw: 0, bank: 0 }); }
    herds.push(dt => {
      const on = !calm && dark > .22 && wet < .2 && ENV.wind < .75; let C = null, cd = 48; if (on) for (const c of HAUNT) { const d = hypot(eye.x - c[0], eye.z - c[1]) * (c === G.at ? .75 : 1); if (d < cd) { cd = d; C = c; } } C = move(G, C, dt);
      for (const o of own) { const s = o.s; if (!C) { hide(s); continue; } const t1 = now * 1.0 + o.off, x = C[0] + sin(t1 * .83) * 5.5 + sin(t1 * 2.3 + o.off) * 1.7 + sin(t1 * 5.1) * .35, z = C[1] + cos(t1 * .71 + o.off) * 5.5 + cos(t1 * 2.05) * 1.7 + cos(t1 * 4.7) * .35, y = groundY(C[0], C[1]) + C[2] + sin(t1 * 1.27) * 1.1 + sin(t1 * 3.9) * .35, vx = x - o.x, vz = z - o.z, vy = y - o.y; if (hypot(vx, vz) > 1e-4 && hypot(vx, vz) < 4) { const h = atan2(vx, vz), dh = ang(h - o.yaw); o.yaw += dh * min(1, dt * 10); o.bank = near(o.bank, clamp(dh * 3, -.9, .9), 6, dt); } o.x = x; o.y = y; o.z = z;
        if (!show(s, far(x, y, z), G.k)) continue; const ph = now * 52 + o.off * 9, k = .8 + .2 * sin(t1 * 7); soar(s, x, y, z, o.yaw, clamp(vy / max(dt, .001) * .12, -.5, .5), -o.bank); flap(s, .12 + sin(ph) * .85 * k, sin(ph - 1.2) * .7 * k, .12); turn(s, 'head', -.1); if (Math.random() < dt * .10) snd('bat', s, .6); }
    });
  }

  /* ---------- sheep on the slope: they graze, one wears a bell ---------- */
  {
    const own = []; for (let i = 0; i < 3; i++) { const s = zoo.take('sheep'); if (s) own.push(s.me = { s, r: .4, x: 0, z: 0, yaw: i * 2, v: 0, ph: i, do: 'graze', left: rnd(1, 5), down: 1, hy: 0, wy: 0, chew: i, size: i ? .97 - .05 * i : 1.05, tx: 0, tz: 0, i, tilt: .7, ear: 0 }); } let M = null, look = 0;
    herds.push(dt => {
      if ((look -= dt) < 0) { look = 2; let best = 230, to = null; for (const m of MEADOWS) { const d = far(m[0], H(m[0], m[1]), m[1]) * (m === M ? .8 : 1); if (d < best) { best = d; to = m; } } if (to !== M) { M = to; if (M) for (const o of own) { const a = o.i * 2.1 + 1; o.x = o.tx = M[0] + cos(a) * M[2] * .5; o.z = o.tz = M[1] + sin(a) * M[2] * .5; } } }
      for (const o of own) { const s = o.s; if (!M) { hide(s); continue; } const y = groundY(o.x, o.z), d = far(o.x, y + .5, o.z); if (!show(s, d, o.size)) continue; o.left -= dt; const f = fear(o.x, o.z, .7);
        if (f < 3.4 && o.do !== 'run') { o.do = 'run'; o.left = rnd(1.2, 2.2); if (Math.random() < .6) snd('sheep', s, 1); notice(s); }
        if (o.do === 'run') { let ax = o.x - F.x, az = o.z - F.z; const l = hypot(ax, az) || 1, out = hypot(o.x - M[0], o.z - M[1]) > M[2]; if (out) { ax = ax / l * .5 + (M[0] - o.x) / M[2]; az = az / l * .5 + (M[1] - o.z) / M[2]; } else { ax /= l; az /= l; } step(o, dt, o.x + ax * 3, o.z + az * 3, calm ? .8 : 2.5, 4); if (o.left < 0 && f > 4) { o.do = 'look'; o.left = rnd(2, 4); } }
        else if (o.do === 'walk') { if (step(o, dt, o.tx, o.tz, .42, 1.2) < .15 || o.left < 0) { o.do = 'graze'; o.left = rnd(5, 14); } } else { o.v = near(o.v, 0, 5, dt); if (f < 9 && o.do === 'graze' && Math.random() < dt * .5) { o.do = 'look'; o.left = rnd(1.5, 4); o.wy = clamp(ang(atan2(F.x - o.x, F.z - o.z) - o.yaw), -1.1, 1.1); } if (o.left < 0) { if (dark > .6) { o.do = 'look'; o.left = 8; o.wy = 0; } else if (Math.random() < .5) { const a = rnd(0, TAU), r = rnd(.1, 1) * M[2]; const wx = M[0] + cos(a) * r, wz = M[1] + sin(a) * r, l = hypot(wx - o.x, wz - o.z) || 1, k = min(1, 2.6 / l); o.tx = o.x + (wx - o.x) * k; o.tz = o.z + (wz - o.z) * k; o.do = 'walk'; o.left = 9; } else { o.do = Math.random() < .7 ? 'graze' : 'look'; o.left = rnd(4, 11); o.wy = rnd(-1, 1); } if (Math.random() < .06) snd('sheep', s, .8); } }
        const eats = o.do === 'graze' ? 1 : o.do === 'walk' ? .55 : dark > .6 ? .3 : 0; o.down = near(o.down, eats, o.do === 'run' ? 7 : 2.2, dt); o.hy = near(o.hy, o.do === 'look' ? o.wy : .25 * wave(now, .5, o.i * 3), 3, dt); o.ph = (o.ph + o.v * dt * TAU / (o.v > 1.2 ? .95 : .62)) % (TAU * 8); o.chew += dt; const g = sst(.03, .35, o.v), trot = sst(1, 2, o.v), munch = o.do === 'graze' ? sin(o.chew * 7) * .03 + max(0, sin(o.chew * 1.1)) ** 8 * .12 : sin(o.chew * 5) * .02; if (o.i === 0 && (o.bell = (o.bell || 1) - dt * (.6 + 3 * g + 5 * trot + o.down * .6)) < 0) { o.bell = rnd(1.2, 4.2); snd('bell', s, .7 + .4 * trot); }
        flat(s, o, y - .01); turn(s, 'body', .05 * o.down, 0, sin(o.ph) * .018 * g); shift(s, 'body', 0, abs(sin(o.ph)) * .012 * g - .015 * o.down, 0); shift(s, 'neck', 0, -.16 * o.down, .07 * o.down); shift(s, 'head', 0, .08 * o.down, .08 * o.down); turn(s, 'neck', 1.38 * o.down - .1 * trot + munch * .5, o.hy * .45, 0); turn(s, 'head', .08 * o.down + munch + .08 * sin(now * .9 + o.i), o.hy * .55); turn(s, 'tail', 0, 0, .35 * sin(now * 9) * max(0, sin(now * .43 + o.i * 2) - .8) * 5); const ear = max(0, sin(now * .8 + o.i * 2.2) - .85) * 5; turn(s, 'earL', 0, ear * .5, ear * .3); turn(s, 'earR', 0, -ear * .3, -ear * .2);
        for (const [n, q] of [['foreL', 0], ['hindR', trot > .5 ? 0 : PI / 2], ['foreR', PI], ['hindL', trot > .5 ? PI : PI * 1.5]]) { const [a, e] = [n.slice(0, 4), n.slice(4)], c = cos(o.ph + q), up = max(0, -sin(o.ph + q)) * g, sw = -c * (.26 + .14 * trot) * g; if (a === 'fore') { turn(s, 'foreA' + e, sw - .05 * o.down - up * .15); turn(s, 'foreB' + e, up * .75); turn(s, 'foreC' + e, up * .5 - .02); } else { turn(s, 'hindA' + e, sw + up * -.2 - .05 * o.down); turn(s, 'hindB' + e, up * .6); turn(s, 'hindC' + e, up * -.1); } } }
    });
  }

  /* ---------- crabs on the rocks of the shore ---------- */
  {
    const own = []; for (let i = 0; i < KINDS.crab.n; i++) { const s = zoo.take('crab'); if (s) own.push(s.me = { s, home: null, x: 0, z: 0, yaw: 0, u: 0, v: 0, ph: i, left: 1, dir: 1, gone: 0, size: .85 + .2 * i, i }); } let look = 0;
    herds.push(dt => {
      if ((look -= dt) < 0) { look = .7; for (const o of own) if (o.home && far(...o.home.a) > KINDS.crab.see + 4) { o.home.by = null; o.home = null; } for (const R of ROCKS) if (!R.by && far(...R.a) < KINDS.crab.see + 2) { const o = own.find(q => !q.home); if (o) { o.home = R; R.by = o; o.u = rnd(.2, .8); o.gone = 0; o.v = 0; } } }
      for (const o of own) { const s = o.s, R = o.home; if (!R) { hide(s); continue; } const [ax, ay, az] = R.a, [bx, by, bz] = R.b, L = hypot(bx - ax, bz - az), x = ax + (bx - ax) * o.u, y = ay + (by - ay) * o.u + (R.arch || 0) * o.u * (1 - o.u), z = az + (bz - az) * o.u, d = far(x, y, z), f = min(hypot(you[0] - x, you[2] - z) / (1 + fast * .4), hypot(dog[0] - x, dog[2] - z) * .75); o.left -= dt;
        if (o.gone > 0) { o.gone -= dt; if (o.gone <= 0 && f < 3.5) o.gone = 1; if (o.gone > 0) { hide(s); continue; } o.u = .02; o.to = rnd(.3, .8); o.left = 3; }
        if (f < 1.7 && !o.flee && !calm) { o.flee = true; o.to = 0; notice(s); if (d < 5) snd('crab', s, .7); }      // a is the side of the water
        const gap = ((o.to ?? o.u) - o.u) * L, there = abs(gap) < .01; o.v = near(o.v, there ? 0 : o.flee ? .85 : .13, 10, dt); if (!there) { o.u += sign(gap) * min(abs(gap), o.v * dt) / L; o.dir = sign(gap); } else if (o.flee) { o.flee = false; o.gone = rnd(8, 15); hide(s); continue; } else if (o.left < 0 && !calm) { o.left = rnd(2, 8); if (Math.random() < .55) o.to = clamp(o.u + rnd(-.25, .25), .12, .95); }
        if (!show(s, d, o.size * (o.u < .1 ? sst(0, .1, o.u) : 1))) continue; o.ph = (o.ph + o.v * dt * TAU / .055) % (TAU * 8); stand(s, x, y, z, atan2(bx - ax, bz - az) + PI / 2 + .25 * sin(o.i * 9 + floor(now / 9))); if (R.n) lean(s, ...R.n); const g = sst(.01, .1, o.v), eat = there && !o.flee ? max(0, sin(now * .5 + o.i * 2)) : 0;
        shift(s, 'body', 0, .0025 * sin(now * 1.7 + o.i) * (1 - g) - .003, 0); turn(s, 'body', -.03, 0, sin(o.ph * 2) * .02 * g); for (let i = 0; i < 4; i++) for (const [n, m] of [['L', 1], ['R', -1]]) { const q = o.ph + i * PI * .5 + (m > 0 ? 0 : PI), up = max(0, sin(q)) * .32 * g; turn(s, 'leg' + i + n, 0, .16 * cos(q) * g * m, m * (up + .13 * cos(q) * g * o.dir * m)); }
        const l = eat * (.5 + .5 * sin(now * 3.1 + o.i)), r = eat * (.5 - .5 * sin(now * 3.1 + o.i)); turn(s, 'clawAL', -.15 * l - .1 * (f < 2.6 ? 1 : 0), .35 * l, .12 * l); turn(s, 'clawBL', -.25 * l, .55 * l); turn(s, 'clawAR', -.15 * r - .1 * (f < 2.6 ? 1 : 0), -.35 * r, -.12 * r); turn(s, 'clawBR', -.25 * r, -.55 * r); }
    });
  }

  /* ---------- fish in the clear shallows: the shoal parts when somebody wades ---------- */
  {
    // x, the z at which the drawn ground lies 38 cm under the water and the one at which it lies 80 cm under it, half the length of the strip: behind the foam, still where you can wade. The ground that is drawn differs from H() near the edge of the water
    const BAYS = [[46.8, -3.9, -5.45, 2], [28.5, -3.65, -4.65, 2.4], [10, -2.75, -4.05, 3.4], [-8, -2.25, -2.95, 3], [-267.5, -8.75, -9.35, 2.2], [124.4, -13.95, -15.1, 1.8], [121, -12.6, -13.8, 2.2], [97, -8.1, -9.65, 3]], own = []; for (let i = 0; i < KINDS.fish.n; i++) { const s = zoo.take('fish'); if (s) own.push(s.me = { s, x: 0, z: 0, y: 0, yaw: 0, sp: .2, ph: i * 1.7, off: i * 3.7, size: .8 + .5 * ((i * .618) % 1), dart: 0, a: 0, b: 0 }); } let to = null, look = 0; const S = { at: null, k: 0 };
    herds.push(dt => {
      if ((look -= dt) < 0) { look = 1; let best = 30; to = null; for (const b of BAYS) { const d = far(b[0], 0, b[1]) * (b === S.at ? .75 : 1); if (d < best) { best = d; to = b; } } } const B = move(S, to, dt, b => { for (const o of own) { o.x = b[0] + rnd(-1, 1) * b[3] * .6; o.z = rnd(b[2], b[1]); o.y = 0; } }); if (!B) { for (const o of own) hide(o.s); return; }
      const cx = B[0] + wave(now, .10, B[0]) * B[3] * .75, wide = B[1] - B[2], cz = B[1] - wide * (.5 + .3 * wave(now, .13, 2)), inYou = you[1] < .12, inDog = dog[1] < .12, many = GFX.level ? own.length : own.length * .6;
      own.forEach((o, i) => { const s = o.s; if (i > many) return hide(s); const gx = cx + sin(o.off * 2.3) * 1.25 + wave(now, .31, o.off) * .4, gz = cz + cos(o.off * 1.9) * .34 + wave(now, .27, o.off * 2) * .16; let ax = (gx - o.x) * .55, az = (gz - o.z) * .8; const flee = (px, pz, R) => { const dx = o.x - px, dz = o.z - pz, l = hypot(dx, dz) || .01; if (l < R) { const k = (1 - l / R) * (calm ? 1.2 : 4.6); ax += dx / l * k * 1.4; az += dz / l * k * .7; o.dart = max(o.dart, 1 - l / R); } }; if (inYou) flee(you[0], you[2], 1.7 + fast * .3); if (inDog) flee(dog[0], dog[2], 1.9);
        const deep = (B[1] - o.z) / wide; if (deep < 0) az -= 2.4; else if (deep > 1) az += 1.6; const wantYaw = atan2(ax, az), v = clamp(hypot(ax, az) * .55, .05, calm ? .35 : 1.7), dh = clamp(ang(wantYaw - o.yaw), -(3 + 7 * o.dart) * dt, (3 + 7 * o.dart) * dt); o.yaw += dh; o.sp = near(o.sp, v, 3 + 5 * o.dart, dt); o.dart = max(0, o.dart - dt * .9); o.x += sin(o.yaw) * o.sp * dt; o.z += cos(o.yaw) * o.sp * dt; o.b = near(o.b, dh / max(dt, .001) * .06, 8, dt); const bed = -.38 - .42 * clamp((B[1] - o.z) / wide, -.4, 1.4), y = bed * (.40 + .30 * ((o.off * .37) % 1)) + .012 * sin(now * .7 + o.off); o.y = near(o.y || y, y, 3, dt); s.lift = (o.y - bed) / (o.size * S.k); s.fall = .42 / wide;
        const d = far(o.x, o.y, o.z); if (!show(s, d, o.size * S.k)) return hide(s); o.ph = (o.ph + dt * (3.2 + 15 * o.sp)) % (TAU * 8); const k = .10 + .22 * min(1, o.sp * 1.4); soar(s, o.x, o.y, o.z, o.yaw, 0, .06 * sin(now * .9 + o.off)); turn(s, 'body', 0, -.35 * k * sin(o.ph)); turn(s, 'mid', 0, k * sin(o.ph - .7) + o.b * -.6); turn(s, 'tail', 0, 1.5 * k * sin(o.ph - 1.7) + o.b * -.8); }); });
  }

  /* ---------- bees: at the hives of the orchard and at the flowers of the houses ---------- */
  {
    const P = (x, y, z) => { const [a, b] = FINCA(x, z); return [a, y, b]; }, GARDENS = [      // hive: they come out of a hole and go in again. Otherwise the blossoms they visit, heights above the ground
      { hive: true, at: [[-281.55, .42, 80.1], [-281.95, .42, 81.05], [-282.0, .42, 82.1], [-281.75, .42, 83.05]], out: [1, 0] }, { at: [P(-1.3, .55, 2.95), P(.88, .55, 2.95), P(3.6, 1.3, 2.75), P(3.9, 2.1, 2.7), P(4.6, 1.9, 2.5), P(-3.35, .6, 5.75)] }
    ], own = []; for (let i = 0; i < KINDS.bee.n; i++) { const s = zoo.take('bee'); if (s) own.push(s.me = { s, off: i * 4.1, g: i, u: Math.random(), T: rnd(2.5, 6), sit: 0, x: 0, y: 0, z: 0, yaw: 0, a: null, b: null }); } let G = null, look = 0, hum = 0;
    herds.push(dt => {
      if ((look -= dt) < 0) { look = 1; let best = 16, to = null; for (const g of GARDENS) { const p = g.at[g.at.length >> 1], d = hypot(eye.x - p[0], eye.z - p[2]); if (d < best) { best = d; to = g; } } if (to !== G) { G = to; for (const o of own) o.a = null; } } if (!G || calm || dark > .3 || wet > .15 || ENV.wind > .7) { for (const o of own) hide(o.s); return; }
      const put = p => [p[0], groundY(p[0], p[2]) + p[1], p[2]], air = o => { const p = put(pick(G.at)); if (!G.hive) return p.map((v, i) => v + rnd(-.16, .16) * (i === 1 ? .7 : 1)); return o.home ? (o.home = false, [p[0] + rnd(2, 5), p[1] + rnd(.4, 2.2), p[2] + rnd(-2.5, 2.5)]) : (o.home = true, p); };
      for (const o of own) { const s = o.s; if (!o.a) { o.a = air(o); o.b = air(o); o.u = Math.random(); } if (o.sit > 0) o.sit -= dt; else o.u += dt / o.T; if (o.u >= 1) { o.a = o.b; o.b = air(o); o.u = 0; o.sit = G.hive ? (o.home ? 0 : rnd(.2, 1)) : rnd(.6, 3); const l = hypot(o.b[0] - o.a[0], o.b[1] - o.a[1], o.b[2] - o.a[2]); o.T = max(.7, l / rnd(.5, 1.0)); }
        const e = o.sit > 0 ? 0 : o.u * o.u * (3 - 2 * o.u), w = o.sit > 0 ? 0 : sin(o.u * PI), t1 = now + o.off, x = o.a[0] + (o.b[0] - o.a[0]) * e + w * (sin(t1 * 5.3) * .06 + sin(t1 * 2.1) * .13), y = o.a[1] + (o.b[1] - o.a[1]) * e + w * (sin(t1 * 6.7) * .04 + .10 + .06 * sin(t1 * 2.9)), z = o.a[2] + (o.b[2] - o.a[2]) * e + w * (cos(t1 * 4.7) * .06 + cos(t1 * 1.9) * .13), vx = x - o.x, vz = z - o.z; if (hypot(vx, vz) > 1e-5) o.yaw += ang(atan2(vx, vz) - o.yaw) * min(1, dt * 9); o.x = x; o.y = y; o.z = z;
        if (!show(s, far(x, y, z), 1.3)) continue; soar(s, x, y, z, o.yaw, .12, .15 * sin(t1 * 7)); const b = o.sit > 0 ? 0 : 1; const beat = calm ? 0 : b * .5 * sin(now * 171 + o.off); turn(s, 'wingL', 0, .7 * (1 - b), .12 + b * .36 + beat); turn(s, 'wingR', 0, -.7 * (1 - b), -.12 - b * .36 - beat); }
      if ((hum -= dt) < 0) { hum = .8; const p = G.at[1], d = hypot(eye.x - p[0], eye.z - p[2]); if (sound && d < 9) sound('bees', p[0], groundY(p[0], p[2]) + 1, p[2], G.hive ? 1 : .45); }
    });
  }

  /* ---------- a tap on an animal: one dry line ---------- */
  const NAMES = ['lizard', 'hen', 'gull', 'hoopoe', 'sheep', 'crab', 'shag'], SIZE = { lizard: [.22, .16, .26], hen: [.42, .5, .5], gull: [.4, .55, .6], hoopoe: [.3, .34, .4], sheep: [.6, .95, 1.1], crab: [.3, .2, .26], shag: [.5, .8, .5] }, boxes = [];
  if (spot) for (const n of NAMES) {
    const kinds = n === 'hen' ? ['hen', 'cock'] : n === 'shag' ? ['shag', 'shagW'] : [n], m = new THREE.Mesh(new THREE.BoxGeometry(...SIZE[n]), new THREE.MeshBasicMaterial({ visible: false })), pos = new THREE.Vector3(), b = { n, m, pos, on: false, s: null, list: zoo.slots.filter(s => kinds.includes(s.k.name)), turn: 0 }; m.visible = true; m.name = 'tap ' + n; world.add(m); boxes.push(b);
    spot({ id: 'life_' + n, label: 'life_' + n, obj: m, pos, r: 9, far: true, show: () => b.on && !atSea(), direct: () => { const id = n === 'hen' && b.s && b.s.k.name === 'cock' ? 'cock' : n; say(null, t('S.life_' + id)); snd(id === 'shag' ? 'wings' : id, b.s, .7); } });
  }
  let turnTo = 0; function taps() {      // one kind after the other: the nearest of it carries the box
    const b = boxes[turnTo = (turnTo + 1) % max(1, boxes.length)]; if (!b) return; let best = b.n === 'shag' || b.n === 'sheep' ? 22 : 9, s = null; for (const q of b.list) if (q.on) { const d = far(q.pos[0], q.pos[1], q.pos[2]); if (d < best) { best = d; s = q; } } b.s = s; b.on = !!s;
  }

  let faults = 0; const live = (dt, tt) => {
    { const p = cat(); if (p) { puss[0] = p.x; puss[1] = p.y; puss[2] = p.z; } }
    dt = min(dt, .1); now = tt % 3600; calm = still(); dark = max(ENV.night, sst(.80, .90, hour())); wet = ENV.rain; const v = hypot(you[0] - lx, you[2] - lz) / max(dt, .01); lx = you[0]; lz = you[2]; if (v < 30) fast = near(fast, sst(2.4, 5, v), 5, dt); if (NOTICE.t > 0) NOTICE.t -= dt;
    for (const m of movers) { const k = min(1, dt * 12), dx = m.p[0] - m.x, dz = m.p[2] - m.z, on = hypot(dx, dz) < 1.5; m.vx += ((on ? dx / max(dt, .001) : 0) - m.vx) * k; m.vz += ((on ? dz / max(dt, .001) : 0) - m.vz) * k; m.x = m.p[0]; m.z = m.p[2]; }
    for (const f of herds) f(dt); taps(); for (const b of boxes) if (b.on && b.s) { b.pos.set(b.s.pos[0], b.s.pos[1], b.s.pos[2]); b.m.position.copy(b.pos).y += SIZE[b.n][1] * .45; }
    zoo.flush(camera); if (voices) voices.tick(dt, { t: 8 + hour() * 14, dark, rain: wet, wind: ENV.wind, x: you[0], z: you[2] });
  };
  every((dt, tt) => { if (faults > 3) return; try { live(dt, tt); } catch (e) { if (++faults > 3) zoo.mesh.visible = false; console.error('the small animals stay at home:', e); } });      // whatever goes wrong here, the game goes on
  return { zoo, herds, boxes, voices, get dark() { return dark; } };
}
