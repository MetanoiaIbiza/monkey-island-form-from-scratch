// The camera of a conversation. A talk is shot like a scene of a film: everybody has a place, whoever speaks is seen from close by, whoever asks is seen from the other side,
// and in between the picture shows what the talk is about (gfx/shots.js). The camera always stays on one side of the two, so nobody seems to change places.
import * as THREE from '../lib/three.js';
import { ENV } from './core.js';
import { KEY } from './people.js';

/* Every person has a stage of their own. Measured from the feet of the person, who looks along +z; their left is +x. yaw: where they look, you / dog: where the player and the dog stand (dog: third number = where he looks, as an angle from yaw).
   Views: from, to = camera and what it looks at, fit = [width, height] in metres that have to be seen, on = what is sharp. Heights are meant for eyes 1.55 m (person) and 1.62 m (player) above the ground and move along with the real ones.
   p: upright phones, w: wide screens. what is not named is taken from TALL and WIDE. */
const v = (from, to, fit, on) => ({ from, to, fit, on });
const TALL = { two: v([2.55, 1.6, 2.95], [-.05, 1.02, .8], [2.15, 1.95], 'two'), over: v([.72, 1.86, 2.95], [-.1, 1.34, .3], [1.2, 1.35], 'n'), close: v([.27, 1.62, 1.75], [0, 1.52, 0], [.47, .57], 'n'), tight: v([-.35, 1.57, 1.5], [0, 1.545, 0], [.36, .44], 'n'),
  you: v([-.6, 1.66, -.3], [-.02, 1.38, 1.8], [.95, 1.05], 'you'), face: v([-.38, 1.6, .2], [.13, 1.58, 1.81], [.46, .56], 'you'), dog: v([.6, .85, 1.5], [-.8, .5, .4], [.85, .92], 'dog') };
const WIDE = { two: v([2.8, 1.6, 2.85], [-.12, 1.02, .85], [2.5, 1.95], 'two'), over: v([.78, 1.9, 2.95], [-.32, 1.4, .15], [1.55, 1.5], 'n'), close: v([.42, 1.64, 1.7], [0, 1.5, 0], [.66, .6], 'n'), tight: v([-.35, 1.6, 1.5], [0, 1.54, 0], [.5, .46], 'n'),
  you: v([-.7, 1.7, -.35], [-.12, 1.34, 1.75], [1.25, 1.12], 'you'), face: v([-.42, 1.62, .2], [.1, 1.57, 1.8], [.62, .56], 'you'), dog: v([.6, .85, 1.5], [-.8, .5, .4], [1, .9], 'dog') };
export const SETS = {
  // on the beach, the sea and his boat behind him
  tomeu: { yaw: .35, you: [.14, 1.81], dog: [-.8, .4, .85] },
  // behind her counter; the player leans on it from outside, with the sea and Es Vedrà behind
  pepa: { yaw: -2.922, you: [.1, 2.3], dog: [1.05, 2.45, -2.9],
    p: { two: v([1.5, 1.6, 3.95], [.05, 1.08, 1.2], [1.9, 1.95], 'two'), over: v([.5, 1.72, 3.35], [-.12, 1.38, .2], [1.15, 1.3], 'n'), you: v([-.5, 1.62, .1], [-.02, 1.4, 2.28], [.95, 1.05], 'you'), face: v([-.35, 1.6, .62], [.09, 1.6, 2.3], [.46, .56], 'you'), dog: v([1.7, 1.56, 1.64], [.98, .47, 2.37], [.8, .92], 'dog') },
    w: { two: v([1.7, 1.6, 4.05], [-.05, 1.08, 1.2], [2.4, 1.95], 'two'), over: v([.6, 1.76, 3.35], [-.36, 1.42, .1], [1.5, 1.45], 'n'), you: v([-.6, 1.65, .05], [-.14, 1.36, 2.25], [1.3, 1.15], 'you'), face: v([-.4, 1.62, .6], [.07, 1.59, 2.3], [.62, .56], 'you'), dog: v([1.72, 1.34, 1.6], [1.03, .5, 2.4], [1.05, .92], 'dog') } },
  // he turns his back on the mountain he is arguing with; easel and rock stay in the picture
  bruno: { yaw: -.44, you: [.12, 1.85], dog: [-.85, .45, .85],
    p: { tail: v([-1.5, .92, 2.3], [-1.16, .75, -.2], [2.2, 1.75], 'dog') }, w: { tail: v([-1.6, 1.05, 2.3], [-1.05, .98, -.2], [2.7, 1.95], 'dog') } },      // tail: the dog, his tail, and how near the canvas is
  // the old lizard at the end of the cave: its head is as long as an arm and higher than the player
  keeper: { yaw: .35, eye: 2.1, you: [.1, 2.75], dog: [-1.15, 2.5, 2.7],
    p: { two: v([2.9, 1.5, 3.9], [-.1, 1.35, 1.3], [2.9, 2.9], 'two'), over: v([.85, 1.75, 4.1], [-.1, 1.75, .6], [1.9, 2.1], 'n'), close: v([.75, 1.75, 2.9], [0, 1.98, .7], [1.3, 1.45], 'n'), tight: v([-.95, 1.95, 2.2], [-.1, 2.08, .85], [.75, .85], 'n'),
      you: v([-1.25, 1.85, 1], [-.02, 1.38, 2.72], [.95, 1.05], 'you'), face: v([-.9, 1.7, 1.3], [.08, 1.58, 2.75], [.46, .56], 'you'), dog: v([-.3, .85, 1.3], [-1.15, .5, 2.5], [.85, .92], 'dog') },
    w: { two: v([3.2, 1.5, 3.9], [-.2, 1.35, 1.3], [3.4, 2.7], 'two'), over: v([.95, 1.8, 4.1], [-.5, 1.75, .5], [2.4, 2.1], 'n'), close: v([.85, 1.8, 2.85], [0, 1.95, .7], [1.6, 1.45], 'n'), tight: v([-1, 2, 2.15], [-.1, 2.06, .85], [.95, .85], 'n'),
      you: v([-1.35, 1.85, 1], [-.15, 1.34, 2.7], [1.3, 1.15], 'you'), face: v([-.95, 1.7, 1.3], [.05, 1.57, 2.75], [.62, .56], 'you'), dog: v([-.3, .85, 1.3], [-1.15, .5, 2.5], [1, .9], 'dog') } },
  // he stays in the boat; the cave wall is close on his right, so everything is seen from the other side
  tomeuCave: { yaw: 1.5, you: [-.1, 1.95], dog: [.75, 2.75, 3.35],
    p: { two: v([2.7, 1.7, 2.7], [.05, 1, 1], [2.3, 2.1], 'two'), over: v([.8, 1.9, 3.05], [-.1, 1.36, .3], [1.25, 1.4], 'n'), close: v([.4, 1.62, 1.75], [0, 1.52, 0], [.47, .57], 'n'), tight: v([.05, 1.56, 1.6], [0, 1.54, 0], [.36, .44], 'n'),
      you: v([.75, 1.7, -.2], [0, 1.38, 1.93], [.95, 1.05], 'you'), face: v([.45, 1.6, .3], [-.08, 1.58, 1.95], [.46, .56], 'you'), dog: v([.6, .85, 1.3], [.75, .5, 2.75], [.85, .92], 'dog') },
    w: { two: v([3, 1.7, 2.7], [-.1, 1, 1.1], [2.8, 2.1], 'two'), over: v([.85, 1.95, 3], [-.45, 1.45, .1], [1.6, 1.6], 'n'), close: v([.5, 1.66, 1.7], [0, 1.5, 0], [.66, .6], 'n'), tight: v([.1, 1.6, 1.55], [0, 1.54, 0], [.5, .46], 'n'),
      you: v([.9, 1.75, -.25], [.12, 1.34, 1.9], [1.25, 1.12], 'you'), face: v([.5, 1.62, .3], [-.06, 1.57, 1.95], [.62, .56], 'you'), dog: v([.6, .85, 1.3], [.75, .5, 2.75], [1, .9], 'dog') } }
};
for (const k in SETS) { SETS[k].p = { ...TALL, ...SETS[k].p }; SETS[k].w = { ...WIDE, ...SETS[k].w }; }
const wrap = a => Math.atan2(Math.sin(a), Math.cos(a)), END = /[.!?…]["”’»)]*$/;

/* host: camera, player(), dog(), duo(), eyes(id, out) where somebody's eyes are, groundY(x, z), calm(), scene() 'world' | 'cave', cut() after every cut, leave() back to the camera of the game, shots (gfx/shots.js), people (gfx/acting.js) or null */
export function createStage(host) {
  const { camera } = host, V = () => new THREE.Vector3(), from = V(), to = V(), a = V(), base = V(), sharp = V();
  const S = { on: false, id: null, n: null, set: null, name: '', shot: null, t: 0, lines: 0, plan: [], insert: null, choosing: 0, aside: 0, at: V(), up: { n: 0, you: 0, dog: 0, two: 0 } };      // at: what the picture shows now, for shadows and sound
  const tall = () => innerWidth < innerHeight, place = (out, x, y, z) => { const s = Math.sin(S.set.yaw), c = Math.cos(S.set.yaw); return out.set(base.x + x * c + z * s, base.y + y, base.z - x * s + z * c); };
  const facing = (n, yaw) => { const q = n.root.parent && n.root.parent.rotation ? n.root.parent.rotation.y : 0; n.root.rotation.y = yaw - q; };
  function begin(who) {
    if (S.on && S.id === who.id) return; const set = SETS[host.scene() === 'cave' && who.id === 'tomeu' ? 'tomeuCave' : who.id] || SETS.tomeu, n = who.n; Object.assign(S, { on: true, id: who.id, n, set, lines: 0, plan: [], insert: null, choosing: 0 }); host.near(true);      // finer shadows for faces: no sun through a nose
    n.root.getWorldPosition(base); if (n.home === undefined) n.home = n.root.rotation.y; facing(n, set.yaw); const P = host.player().root, D = host.dog().root;
    place(a, set.you[0], 0, set.you[1]); P.position.set(a.x, host.groundY(a.x, a.z), a.z); P.rotation.y = Math.atan2(base.x - a.x, base.z - a.z); place(a, set.dog[0], 0, set.dog[1]); host.duo().mark(a.x, a.z, set.yaw + set.dog[2]); P.updateWorldMatrix(true, true); n.root.updateWorldMatrix(true, true); S.up.n = set.eye ? 0 : host.eyes(who.id, a).y - base.y - 1.55; S.up.you = host.eyes('you', a).y - base.y - 1.62; S.up.dog = host.groundY(...dogAt()) - base.y; S.up.two = (S.up.n + S.up.you) / 2; cut('two');
  }
  const dogAt = () => { place(a, S.set.dog[0], 0, S.set.dog[1]); return [a.x, a.z]; };
  function cut(name) { const L = S.set && (tall() ? S.set.p : S.set.w); if (!L || !L[name]) return; S.name = name; S.t = 0; S.insert = null; S.own = false; S.hold = 0; show(0); host.cut(); }
  // which picture at which moment of a line: changes only where a sentence ends, never too short
  function line(b) {
    if (!S.on) return; S.choosing = 0; const n = S.lines++, ends = b.words.map((w, i) => END.test(w) && i < b.words.length - 1 ? b.times[i + 1] : 0).filter(Boolean), next = after => ends.find(t => t >= after && t < b.dur - 1.3); S.plan = [];
    if (host.calm()) return cut('close'); const short = b.dur < 3.4, first = n === 0 && S.name === 'two' ? 'two' : short ? 'close' : n % 2 ? 'over' : 'close'; if (S.insert || S.own || first !== S.name) cut(first); S.hold = 0;
    let t = first === 'two' ? next(1.2) || Math.min(1.9, b.dur * .45) : next(2.4), k = first === 'close' ? 1 : 0; const order = first === 'over' || first === 'two' ? ['close', 'tight', 'over', 'close'] : ['close', 'tight', 'close', 'over'];
    const soon = t => b.cues.some(c => (c.kind === 'shot' || c.kind === 'plate') && c.from > t && c.from < t + 1.4);      // not when another view comes right after it
    while (t && k < 6) { if (!soon(t)) S.plan.push([t, order[k++ % 4]]); t = next(t + 2.6); }
  }
  // the player asks: a short look at them. Returns how long
  function ask(text) { if (!S.on) return 0; S.plan = []; S.choosing = 0; cut('face'); return Math.max(.8, Math.min(1.7, .45 + text.length * .022)); }
  // the player thinks about what to say: the two of them, now and then the other side
  function choose() { if (!S.on) return; S.plan = []; S.choosing = .001; cut(host.calm() ? 'over' : 'you'); }
  const TURNS = ['you', 'over', 'dog', 'over'];
  // a short view of something else; afterwards back to the face
  function insert(name, on) {
    if (!S.on) return; const i = on && host.shots ? host.shots.get(name) : null; if (on && (!i || !!i.cave !== (host.scene() === 'cave') && !i.own)) return; if (!on) { if (S.insert || S.own) { S.own = false; cut('close'); } return; }
    if (i.own) { cut(i.own); S.own = true; } else { S.insert = i; S.t = 0; show(0); host.cut(); }
  }
  // after the last word: the answer of a face that has said nothing
  function after(name, seconds) { if (!S.on || S.choosing || host.calm()) return; insert(name, true); S.hold = seconds; }
  function end() { if (!S.on) return; S.on = false; S.insert = null; S.n = null; host.near(false); host.duo().unmark(); camera.clearViewOffset(); light(false); host.leave(); }

  // the picture has a part of the screen for itself, the words have the rest: the middle of the lens lies in the middle of that part
  function lens(size) {
    const W = Math.max(1, innerWidth), H = Math.max(1, innerHeight), t = tall(), zw = t ? W : W * .58, zh = t ? H * .6 : H, far = from.distanceTo(to), need = Math.max(size[1], size[0] * zh / zw);
    camera.aspect = W / H; camera.fov = Math.min(100, 2 * Math.atan(need / 2 / far * H / zh) * 180 / Math.PI); camera.setViewOffset(W, H, W / 2 - zw / 2, H / 2 - zh / 2, W, H); camera.updateProjectionMatrix();
  }
  // faces get a soft light from beside the camera and an edge from behind, as on a film set. At night the light is that of a lantern, further from the side, and the edge comes from the moon (at the bar from the lamps behind)
  const LAMP = new THREE.Color(1, .58, .26), MOON = new THREE.Color(.5, .68, 1), v = V(), aim = (u, x, y, z) => u.value.set(x, y, z).normalize(); function light(on) {
    const key = KEY.duoKeyCol.value, rim = KEY.duoRimCol.value; if (!on) { key.setRGB(0, 0, 0); rim.setRGB(0, 0, 0); return; }
    const cave = host.scene() === 'cave', night = cave ? 0 : ENV.night || 0, sun = ENV.sunDir || [0, 1, 0]; v.subVectors(camera.position, sharp).setY(0).normalize(); const side = v.x * sun[2] - v.z * sun[0] > 0 ? 1 : -1, r = (.62 + .45 * night) * side, c = Math.cos(r), s = Math.sin(r);
    aim(KEY.duoKeyDir, v.x * c - v.z * s, .55, v.x * s + v.z * c); aim(KEY.duoRimDir, -v.x * .7 + v.z * .7 * side, .5, -v.z * .7 - v.x * .7 * side);
    key.setRGB(1, .9, .78).lerp(LAMP, night).multiplyScalar(cave ? .9 : .55 + 2 * night); rim.setRGB(1, .84, .62).lerp(S.id === 'pepa' ? LAMP : MOON, night).multiplyScalar(cave ? .65 : .35 + 1.1 * night);
  }
  // from close by the camera goes along with a head that moves aside (somebody points or leans), so that a face never leaves the picture. dt 0: a new picture, it is right at once
  const side = V(); function follow(dt) {
    if (!host.eyes(S.id, a)) return; side.copy(to).sub(from).setY(0).normalize(); side.set(-side.z, 0, side.x); const off = a.sub(from).dot(side), want = Math.sign(off) * Math.max(0, Math.abs(off) - .025);
    S.aside = dt ? S.aside + (want - S.aside) * (1 - Math.exp(-dt * 5)) : want; from.addScaledVector(side, S.aside); to.addScaledVector(side, S.aside);
  }
  const lift = q => { if (host.scene() === 'world') q.y = Math.max(q.y, host.groundY(q.x, q.z) + .3); };      // never into the ground
  function show(dt) {
    S.t += dt; const still = host.calm(), i = S.insert, s = i || (tall() ? S.set.p : S.set.w)[S.name]; if (!s) return;
    if (i) { const v = !tall() && i.w || i; from.fromArray(v.from || i.from); to.fromArray(v.to || i.to); sharp.copy(to); if (!still) { a.fromArray(v.drift || i.drift).multiplyScalar(S.t); from.add(a); } lift(from); lens(v.fit || i.fit); S.at.copy(to); }
    else {
      const up = S.up[s.on] || 0; place(from, s.from[0], s.from[1] + up, s.from[2]); place(to, s.to[0], s.to[1] + up, s.to[2]); if (/^(close|tight)$/.test(S.name) && !S.set.eye) follow(dt); if (!still) { a.copy(to).sub(from).multiplyScalar(Math.min(.09, S.t * .011)); from.add(a); }      // it moves in very slowly
      const at = s.on === 'you' ? host.player().root.position : s.on === 'dog' ? host.dog().root.position : base; sharp.copy(at).setY(at.y + (s.on === 'dog' ? .5 : s.on === 'n' && S.set.eye || 1.45)); if (s.on === 'two') sharp.copy(to); lift(from); lens(s.fit); S.at.copy(base);
    }
    camera.position.copy(from); camera.lookAt(to); ENV.focus = camera.position.distanceTo(sharp); ENV.blur = s.soft === undefined ? i ? .35 : .8 : s.soft; camera.updateMatrixWorld(); light(!i);
  }
  function update(dt, now) {      // now: seconds since the line began
    if (!S.on) return false; if (S.hold > 0 && (S.hold -= dt) <= 0) insert('', false); if (!S.insert && !S.own && S.plan.length && now >= S.plan[0][0]) { const [, name] = S.plan.shift(); if (S.t > 1.2) cut(name); }
    if (S.choosing) { S.choosing += dt; const i = Math.floor(S.choosing / 6.5) % TURNS.length; if (!host.calm() && S.t > 6 && TURNS[i] !== S.name) cut(TURNS[i]); } show(dt); return true;
  }
  return { begin, line, ask, choose, insert, after, end, update, cut, get on() { return S.on; }, get who() { return S.on ? S.n : null; }, get id() { return S.id; }, get at() { return S.at; }, get name() { return S.insert ? 'insert' : S.name; }, SETS, state: S };
}
