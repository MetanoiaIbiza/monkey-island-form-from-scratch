// node fold.mjs <garment> <folder>      folds one garment and leaves plain numbers for paint.py (float32): <garment>_<map>.f32 and <garment>.json
import fs from 'node:fs';
import { open } from './model.mjs';
import { fold, lean, net, lay } from './wrinkle.mjs';
const [what, out] = process.argv.slice(2), ss = (a, b, x) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); }, X = [1, 0, 0], Z = [0, 0, 1];
const hash = (i, j, k) => { let h = (i * 374761393 + j * 668265263 + k * 2147483647 + 91) | 0; h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967295; };
const no = (x, y, z) => { const i = Math.floor(x), j = Math.floor(y), k = Math.floor(z), f = t => t * t * (3 - 2 * t), u = f(x - i), v = f(y - j), w = f(z - k); let s = 0; for (let a = 0; a < 8; a++) s += hash(i + (a & 1), j + (a >> 1 & 1), k + (a >> 2)) * (a & 1 ? u : 1 - u) * (a & 2 ? v : 1 - v) * (a & 4 ? w : 1 - w); return s; };
const WHAT = {
  // stiff cotton trousers. rest: standing. bent: hip and knee as in a long step. More cloth than leg above the boot, some behind the knee
  hero_trousers: () => { const m = open('hero.gltf.json'), p = m.part(/^hero_trousers/)[0], room = q => { const y = q[1], top = ss(1.03, .93, y), low = ss(.6, .2, y); return [.006 * top * (1 - .5 * ss(.22, .1, y)) + .0002, (.009 + .009 * low) * top + .0003]; };
    const o = { keep: q => q[0] > 0, sizes: [40, 80, 160], metre: 1.03, chance: .003, free: 0, bend: [[2, .3], [4, .22]], smooth: .02, seed: 77, rounds: [500, 260, 60], room,
      slack: q => { const y = q[1], n = no(q[0] * 9, y * 7, q[2] * 9), k = no(q[0] * 7 + 9, y * 5 + 3, q[2] * 7); return [(.01 + .03 * ss(.95, .15, y)) * (.3 + 1.4 * k), (.012 + .03 * ss(.8, .5, y) * ss(.3, .5, y) + .075 * ss(.36, .08, y)) * (.15 + 1.7 * n)]; } };
    return { m, p, size: 1024, poses: { rest: [p.pose(m.clip('idle', 0)), o], bent: [p.pose(m.turn(m.turn(m.local, 'thigh_l', X, -.75), 'calf_l', X, 1.35)), { ...o, room: q => { const r = room(q), z = ss(.35, 0, Math.abs(q[1] - .53)); return [r[0] * (1 + z), r[1] * (1 + 1.2 * z)]; } }] } }; },
  // thin wide shirt: it lies on the shoulders, hangs from the chest and the shoulder blades, folds under the arms that hang down
  hero_shirt: () => { const m = open('hero.gltf.json'), p = m.part(/^hero_shirt$/)[0];
    return { m, p, size: 1024, poses: { rest: [p.pose(m.clip('idle', 0)), { sizes: [44, 88, 176], metre: 1.22, chance: .003, free: 0, bend: [[2, .26], [4, .16]], smooth: .022, seed: 31, rounds: [600, 300, 60], pull: .00012,
      room: q => { const y = q[1], arm = ss(.2, .27, Math.abs(q[0])), free = ss(1.42, 1.18, y) * (1 - arm) + arm * ss(1.46, 1.3, y) * .8, hem = ss(.853, .875, y); return [.0012 + .006 * free, .0015 + .013 * free * (.35 + .65 * hem)]; },
      slack: q => { const y = q[1], n = no(q[0] * 8, y * 4, q[2] * 8), k = no(q[0] * 9 + 9, y * 6 + 3, q[2] * 9), side = ss(.08, .19, Math.abs(q[0])); return [(.016 + .05 * ss(1.35, .95, y)) * (.35 + 1.3 * k), (.012 + .04 * side * ss(1.5, 1.3, y) + .02 * ss(1.15, .95, y)) * (.25 + 1.5 * n)]; } }] } }; }
};
// the islanders wear linen, wool and cotton over each other, all of it in one picture. Shoes, hats, belts and hems stay as they are
for (const [name, top, bottom, wide, metre] of [['tomeu', 1.42, .1, 1, 1.65], ['pepa', 1.42, .1, .9, 1.6], ['bruno', 1.5, .14, 1.15, 1.8]]) WHAT[name + '_clothes'] = () => { const m = open(name + '.gltf.json'), p = m.part(new RegExp('^' + name + '_clothes'))[0], free = q => ss(top, top - .14, q[1]) * ss(bottom, bottom + .12, q[1]);
  return { m, p, size: 1024, poses: { rest: [p.pose(m.clip('idle', 0)), { sizes: [56, 112, 224], metre, chance: .003, free: 0, bend: [[2, .28], [4, .18]], smooth: .014, seed: 13, rounds: [420, 220, 50], pull: .00006, room: q => [.0008 + .004 * free(q), .001 + .009 * free(q) * wide],
    slack: q => { const y = q[1], n = no(q[0] * 8, y * 4, q[2] * 8), k = no(q[0] * 9 + 9, y * 6 + 3, q[2] * 9), arm = ss(.2, .3, Math.abs(q[0])) * ss(.95, 1.05, y); return [(.018 + .02 * arm + .012 * ss(1, .3, y)) * (.3 + 1.4 * k), (.014 + .04 * arm + .012 * ss(1, .3, y)) * (.25 + 1.5 * n)]; } }] } }; };
const { m, p, size, poses } = WHAT[what](), bind = p.pose(m.local), save = (n, a) => fs.writeFileSync(`${out}/${what}_${n}.f32`, Buffer.from(Float32Array.from(a).buffer)), info = { size, nets: {} };
{ const g = net(p, bind, size, Object.values(poses)[0][1].keep); save('place', lay(g, bind.P)); save('look', lay(g, bind.N)); save('mask', Array.from(g.tri, t => t < 0 ? 0 : 1)); }
// what lies close above the cloth and takes light away from it: points of the harness
if (what === 'hero_shirt') { const q = m.part(/^hero_straps/)[0], P = q.pose(m.local).P, out = []; for (let i = 0; i < q.I.length; i += 3) for (const [a, b, c] of [[1, 0, 0], [0, 1, 0], [0, 0, 1], [.5, .5, 0], [0, .5, .5], [.5, 0, .5], [.34, .33, .33]]) for (let k = 0; k < 3; k++) out.push(P[q.I[i] * 3 + k] * a + P[q.I[i + 1] * 3 + k] * b + P[q.I[i + 2] * 3 + k] * c); save('over', out); }
for (const [k, [pose, o]] of Object.entries(poses)) { const f = fold(p, bind, pose, o); info.nets[k] = f.N; save(k + '_n', lean(f)); save(k + '_h', f.h); save(k + '_m', Array.from(f.tri, t => t < 0 ? 0 : 1)); const h = Array.from(f.h); console.log(what, k, f.N, 'in', Math.min(...h).toFixed(4), 'out', Math.max(...h).toFixed(4)); }
fs.writeFileSync(`${out}/${what}.json`, JSON.stringify(info));
