// Directed moments outside of the talks (stage.js) and the crossing (crossing.js): the first look into the cave, the wall that sinks and who waits behind it,
// and the end of the story: the way home under the stars, then the two beside their fire.
// Who walks, taps or presses a key goes on at once. With reduced motion nothing of this happens, the camera stays where it is.
import * as THREE from '../lib/three.js';
import { every } from './core.js';
import { H } from './terrain.js';
import { BARK, Batch, LAMP, LIME, chance, jit, limb, pick, piece, shade, sow, tone } from './props.js';
import { M } from './finds.js';
import { EVENING } from '../duo.js';

const { sin, cos, abs, sign, PI, min, max } = Math, V = () => new THREE.Vector3(), ease = x => { const k = min(1, max(0, x)); return k * k * (3 - 2 * k); };

// A shot: s = seconds, from, to = camera and what it looks at, from2, to2 = where both are at its end, fit, fit2 = [width, height] in metres that have to be seen there. p: where the player stands
const S = (s, from, to, from2, to2, fit, fit2 = fit) => ({ s, from, to, from2, to2, fit, fit2 }), hold = (v, a, b) => min(b, max(a, v));
export const SCENES = {
  // the crack in the rock with the turquoise water, the boat and Tomeu; then the camera goes back until the two stand in front of it with their lantern
  arrive: () => [S(4.8, [1.3, 1.45, 1.7], [-7.6, 1.9, 4.9], [5.8, 1.5, .7], [-6.5, 1.75, 5.1], [5.2, 5.4], [7.2, 6.2])],
  // low behind the two: the wall sinks and the light falls on them. Then what they see: eyes in the golden light, and he comes.
  // Whoever pressed the stone stands left or right of the middle, wherever that was; close to the wall he steps back, the one behind it needs the room
  door: p => { p.z = max(p.z, -1.7); const { x, z } = p, b = z + 4.2, far = b + 5.4, k = 1 / 4.2 - 1 / far, off = (2.85 - x) / far, left = (.19 - off) / k, right = -(.19 + off) / k, c = x + (abs(left) < abs(right) ? left : right), e = hold(x + (x > 3 ? -1.1 : 1.1), 1.4, 4.6), f = hold(z - .2, -1, 1.2);
    return [S(2.6, [c, .95, b], [2.85, 2.7, -5.4], [c - .15 * sign(c - x), .9, b - .4], [2.85, 2.5, -5.4], [5, 5.2]), S(3.6, [e, 1.42, f], [3.25, 2.2, -4.9], [e, 1.5, f + .1], [3.3, 2.15, -2.9], [2, 2], [1.85, 1.85])]; }
};
export const LAST = { home: 4.6, fire: 5.6 }, LATE = 1;      // seconds of the two pictures at the end, and how much longer they may take on a slow device

/* host: world, camera, wx, state(), at() where the player stands, bare() the wall in the cave is down, calm(), cut() after every cut, leave() back to the camera of the game, moved() the player walks, reading() the words are still there, talking(),
   fire(options) of fire.js, stage (duo.js), sail(tour, done) the way home of crossing.js, landfall() ends it, words() the last words */
export function createScenes(host) {
  const { camera, stage } = host, from = V(), to = V(), a = V(); let cur = null, last = null, rest = null, come = 1;
  const tall = () => innerWidth < innerHeight;

  /* ---------- scenes in the cave ---------- */
  function play(name) { if (host.calm() || !SCENES[name]) return; cur = { name, L: SCENES[name](host.at()), i: 0, t: 0, all: 0, seen: false }; if (name === 'door') come = 0; document.body.classList.add('talking'); show(); host.cut(); }
  function stop() { if (!cur) return; cur = null; document.body.classList.toggle('talking', !!host.talking()); camera.clearViewOffset(); host.leave(); }
  function show() {
    const v = cur.L[cur.i], k = ease(cur.t / v.s) * .6 + min(1, cur.t / v.s) * .4, wide = v.fit[0] + (v.fit2[0] - v.fit[0]) * k, high = v.fit[1] + (v.fit2[1] - v.fit[1]) * k; from.fromArray(v.from).lerp(a.fromArray(v.from2), k); to.fromArray(v.to).lerp(a.fromArray(v.to2), k);
    // the words have the lower part of the screen for themselves
    const W = max(1, innerWidth), Hh = max(1, innerHeight), zh = Hh * (tall() ? .64 : .82), need = max(high, wide * zh / W); camera.position.copy(from); camera.aspect = W / Hh; camera.fov = min(96, 2 * Math.atan(need / 2 / from.distanceTo(to) * Hh / zh) * 180 / PI);
    camera.setViewOffset(W, Hh, 0, Hh / 2 - zh / 2, W, Hh); camera.lookAt(to); camera.updateProjectionMatrix(); camera.updateMatrixWorld();
  }
  // true while a scene holds the camera
  function update(dt) {
    if (!cur) return false; if (host.state() !== 'play') { stop(); return false; } cur.t += dt; cur.all += dt; const reading = host.reading(); if (reading) cur.seen = true;
    if (host.moved() || cur.seen && !reading && cur.all > .5) { stop(); return false; }
    if (cur.t > cur.L[cur.i].s) { cur.t -= cur.L[cur.i].s; if (++cur.i >= cur.L.length) { stop(); return false; } show(); host.cut(); return true; }
    show(); return true;
  }

  /* ---------- the fire on the beach: only there in the last picture ---------- */
  const [fx, fz] = stage.hearth(), fy = H(fx, fz), hearth = new THREE.Group(), land = (x, z) => H(fx + x, fz + z) - fy; hearth.position.set(fx, fy, fz);
  {
    sow(907); const b = new Batch(3200);
    for (let i = 0; i < 10; i++) { const q = i / 10 * PI * 2 + jit(.12), r = .30 + jit(.02), s = .062 + chance() * .03, x = cos(q) * r, z = sin(q) * r; b.use(LIME, { tint: pick(['#8b7b68', '#75665a', '#a3917a']), vary: .2 }).rock(x, land(x, z) + s * .3, z, s * 1.2, s * .85, s, { n: 2 }); }
    for (let i = 0; i < 6; i++) { const q = i / 6 * PI * 2 + .4 + jit(.2), r = .2 + chance() * .05; b.use(BARK, { tint: i % 2 ? '#3a2c22' : '#6b5442' }).tube([[cos(q) * r, .015, sin(q) * r], [-cos(q) * .045, .25 + chance() * .08, -sin(q) * .045]], .021, { k: 6, cap: 1.2 }); }
    // drift wood for later
    for (const [x, z, t, l] of [[.62, .1, 1.1, .3], [.7, -.05, .8, .36], [.64, .02, 1.5, .28]]) limb(b, [[x - cos(t) * l, land(x, z) + .05 + chance() * .06, z - sin(t) * l], [x, land(x, z) + .07 + chance() * .05, z + .02], [x + cos(t) * l, land(x, z) + .05, z + sin(t) * l]], .036, .026, { k: 6, n: 5, light: tone('#d8c7a8'), dark: tone('#8a7560') });
    shade([b], { cell: .07, ground: land, low: .3 }); piece(b, M.solid, hearth, { near: 1e9, far: 1e9 });
  }
  host.world.add(hearth); const blaze = host.fire({ parent: hearth, y: .03, w: .46, h: .66 }); hearth.visible = false;
  { const q = blaze.o.geometry.attributes.seed; for (let i = 0; i < q.count && q.getW(i) === 0; i++) if (i % 4) q.setW(i, 4); }      // dry drift wood: hardly any smoke, more sparks
  // under a clear sky, whatever the weather was; it comes back afterwards
  let kept = null; stage.burn = on => { hearth.visible = blaze.on = on; blaze.k = on ? .5 : 0; const wx = host.wx; if (on && kept === null) { kept = wx.choice; wx.choose('clear', 0); } else if (!on && kept !== null) { const k = kept; kept = null; wx.choose(k, 0); } };
  every(() => { if (blaze.on && LAMP.lent && LAMP.light) LAMP.light.intensity *= EVENING.lamp; });      // the real light of the world is made for a fire as tall as a man

  /* ---------- the end of the story ---------- */
  // part: the boat comes home and the camera looks up to the stars; from the same stars it comes down to the two beside their fire; then the last words. Never longer than planned, also on a slow device
  // News of the quests wait until the last words are read (class `talking`, whoever closes the last words takes it away)
  function evening() { last = { part: 'home', t: 0, real: performance.now() }; document.body.classList.add('talking'); host.sail({ s: LAST.home, hour: EVENING.hour }, clean => { rest = clean; }); host.cut(); }
  function atFire() { if (!rest) host.landfall(); if (rest) rest(); rest = null; last.part = 'fire'; last.t = 0; last.real = performance.now(); stage.set('end'); stage.film(0); host.cut(); }
  function tick(dt) {
    // the one behind the wall: he comes during the second picture, or, when somebody goes on before that, as soon as the wall is down
    if (cur && cur.name === 'door') come = hold(cur.i - 1 + cur.t / cur.L[cur.i].s, 0, 1); else if (come < 1 && host.bare()) come = min(1, come + dt / 1.2);
    if (!last) return; last.t += dt; const late = performance.now() - last.real > 1000 * (LAST[last.part] + LATE);
    if (last.part === 'home') { if (rest || late) atFire(); return; }
    stage.film(last.t / (LAST.fire * .58)); if (last.t > LAST.fire || late) end();
  }
  function end() { last = null; stage.film(null); host.words(); }
  // a tap or a key goes on: from the boat to the fire, from the fire to the last words. True when it was meant for a scene
  function skip() { if (cur) { if (cur.all > .4) stop(); return true; } if (last) { if (last.t > .6) last.part === 'home' ? atFire() : end(); return true; } return false; }
  return { play, stop, update, tick, skip, evening, get on() { return !!cur; }, get name() { return cur ? cur.name : last ? last.part : ''; },
    // how far the one behind the wall has come: 0 not yet .. 1 he sits where he always sits
    get come() { return come; } };
}
