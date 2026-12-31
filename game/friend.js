/* Bagheera: the black cat, the second friend of the player beside the dog.
   gfx/bagheera.js is the animal (how it looks and moves), this file decides what it does: it comes along in its own way, likes to be up high, never swims,
   can be stroked, goes ahead to things worth finding, brings small gifts and has its scenes with the dog.
   main.js: loadFriend() while loading, createFriend(host) once people, walls and quests stand. Without the model there is no cat, and the game goes on as before.
   K.mode: with · roof (up where the player has climbed) · jump · climb · gone (out of the picture, comes back near by) · shore · boat · mark (a talk with its own pictures: the cat has a place in them) · staged (a film has the picture) · pet · explore · gift · scene · drink
   What is kept in the saved game: S.friend = { met, said: { line: 1 }, high: { place: 1 }, gifts }. Where the cat stands is not saved, it is simply there. */
import * as THREE from './lib/three.js';
import { ENV, GROUND, every } from './gfx/core.js';
import { SOLIDS, inSolid, sideOf, within } from './gfx/solid.js';
import { H } from './gfx/terrain.js';
import { seenY } from './gfx/land.js';
import { MAP } from './gfx/flora.js';

const { sin, cos, abs, hypot, atan2, max, min, PI } = Math, RAD = PI / 180;
const clamp = (x, a, b) => max(a, min(b, x)), mix = (a, b, k) => a + (b - a) * k, wrap = a => atan2(sin(a), cos(a)), rnd = (a, b) => a + Math.random() * (b - a), chance = p => Math.random() < p;
const gap = (a, b) => hypot(a.x - b.x, a.z - b.z), one = L => L[Math.floor(Math.random() * L.length)];

let make = null;
// asked for while the game loads. A missing or broken file only means: no cat
export const loadFriend = () => import('./gfx/bagheera.js').then(async m => { await m.loadBagheera(); make = m.makeBagheera; }).catch(e => { make = null; console.warn('the game goes on without the cat:', e.message); });

// roofs an offended cat knows: [x, z]. The bar, the porch of the farm house, the open hut of the fishermen
const ROOFS = [[80.5, 12.2], [84.5, 11.6], [-26.6, 44.9], [-31, 44.6], [100.9, 5.7]];
// high places the nose of the dog does not reach: the cat goes up and waits there. [name, x, z]: a wall, a cairn or a roof of gfx/solid.js stands at this place
const HIGH = [['kiln', -86, 32], ['cairn1', 36, 66], ['cairn2', -178, 88], ['cairn3', 143, 24], ['cairn4', -172, -13], ['church', 125.12, 25.59], ['farm', -28, 47], ['hut', 95.9, 8.2], ['quarry', -270.1, 13.7]];
const LOW = .2, HOP = 1.45, SEAT = { at: [0, 1.782, 3.17], turn: .35, tilt: 0 };      // what is worth a jump, how high the cat jumps from the ground, its place in the boat: on top of the stem, like a figurehead

export function createFriend(host) {
  const { world, cave, camera, duo, t } = host, V = new THREE.Vector3(), W = new THREE.Vector3();
  let ground = null;      // the wall under the paws, or null: the ground
  // the paws stand on the ground as it is drawn, not on the height the way is computed with. On planks and floors both are the same
  const soil = (x, z) => { const y = host.groundY(x, z); return host.active === cave || y > max(H(x, z), -.25) + .002 ? y : max(seenY(x, z), -.25); }, under = (x, z) => ground ? topY(ground, x, z) : soil(x, z);
  let cat = null; try { cat = make && make({ camera, lamp: host.lamp, ground: under }); } catch (e) { console.warn('the game goes on without the cat:', e); } if (!cat) return null;
  const root = cat.root, o = root.position; root.rotation.order = 'YXZ'; world.add(root);
  const box = new THREE.Mesh(new THREE.BoxGeometry(.34, .5, .72).translate(0, .22, 0), new THREE.MeshBasicMaterial({ visible: false })); root.add(box);      // easier to hit with a finger than the slim model
  const K = { mode: 'gone', phase: '', t: 0, faults: 0, v: 0, stuck: 0, lag: 0, off: null, offT: 0, still: 0, play: 'sit', playT: 0, seat: null, yaw: null, see: null, seeT: 0, wet: 0, sceneT: 40, giftT: rnd(240, 380), hopT: 6, sayT: 5, preyT: 4, push: 0, px: 0, pz: 0, seen: 0, enter: false, act: 'free' };
  const S = () => { const s = host.S(), f = s.friend; if (!f || typeof f !== 'object' || Array.isArray(f)) return s.friend = { said: {}, high: {}, gifts: 0 }; for (const k of ['said', 'high']) if (!f[k] || typeof f[k] !== 'object') f[k] = {}; if (!Number.isFinite(f.gifts)) f.gifts = 0; return f; };
  const me = () => host.player.root.position, feet = () => host.feet, dog = () => host.dog.root, inCave = () => host.active === cave, moving = () => host.speed > .3 && K.push < 1;      // push: you want to go on, but a wall does not let you. For the cat you are standing then
  const free = () => host.state === 'play' && !host.sheetOpen() && !host.staged() && !host.racing() && !duo.menuOpen;
  const eye = new THREE.Vector3(), look = (x, y, z) => { K.see = eye.set(x, y, z); }, atYou = () => { const p = me(); look(p.x, p.y + (host.player.pose === 'pet' ? 1 : 1.5), p.z); }, atDog = () => { const d = dog().position; look(d.x, d.y + .55, d.z); };

  /* ================= where one may stand ================= */
  const dry = (x, z) => host.walkable(x, z) && (inCave() || host.groundY(x, z) > .1);
  const wading = () => !inCave() && host.groundY(me().x, me().z) < .08;      // you have wet feet: the cat goes along on the dry sand
  const walker = { root, C: K, round: { way: [], x: 0, z: 0, wait: 0 }, wide: .16, push: 8, can: (x, z) => dry(x, z) || host.walkable(x, z) && host.groundY(x, z) > host.groundY(o.x, o.z), around: () => [[me(), .5, .72], [dog().position, .4, .62]] };
  const go = (dt, x, z, top, stop = .1) => duo.steerWith(walker, dt, x, z, top, stop);
  const stop = dt => { K.v = max(0, K.v - 12 * dt); }, turnTo = (yaw, dt, rate = 4) => duo.turn(root, dt, yaw, rate), face = (p, dt, rate) => turnTo(atan2(p.x - o.x, p.z - o.z), dt, rate);
  const open = (x, z, r = .2) => { if (!dry(x, z)) return false; if (inCave()) return true; V.set(x, 0, z); return !host.pushOut(V, r); };
  // the round of the donkey at the water wheel (gfx/orchard.js): no place to lie down, for the donkey has the right of way
  const onRound = (x, z) => { const m = ENV.round; return !!m && !inCave() && abs(hypot(x - m.x, z - m.z) - m.r) < .75 && abs(host.groundY(x, z) - m.y) < .4; };
  // the things of the story, and the people, keep some room around them
  const taken = (x, z) => onRound(x, z) || host.spots.some(s => !s.isSea && !s.far && !s.pal && s.id !== 'happy' && !!s.cave === inCave() && hypot(s.pos.x - x, s.pos.z - z) < min(.85, s.r * .5) && host.shown(s));
  // is this place outside the picture, or behind a wall? Then the cat may come or go there
  function hidden(x, y, z) {
    V.set(x, y + .2, z).project(camera); if (V.z > 1 || abs(V.x) > 1.14 || V.y > 1.18 || V.y < -1.3) return true; if (inCave()) return false;
    const c = camera.position, n = 16; for (let i = 2; i < n; i++) { const k = i / n; if (inSolid(mix(c.x, x, k), mix(c.y, y + .2, k), mix(c.z, z, k), .02)) return true; } return false;
  }
  // is this place in the part of the screen that shows the world? While words are open they cover the rest: on upright screens below, else on the right
  const tall = () => innerWidth < innerHeight;
  function seen(x, y, z, edge = .86) { V.set(x, y + .15, z).project(camera); const words = host.sheetOpen(), side = duo.menuOpen && !tall(); return V.z < 1 && abs(V.x) < edge && V.y < .9 && V.y > (words && tall() ? -.12 : -.84) && !(words && !tall() && V.x > .12) && !(side && V.x > .45) && !hidden(x, y, z); }
  const inView = () => root.visible && seen(o.x, o.y, o.z, .96);
  const away = () => root.parent === null || !root.visible || hidden(o.x, o.y, o.z);
  function put(x, z, yaw, on = null) { ground = on; o.set(x, under(x, z), z); K.trace = null; if (cat.reset) cat.reset(); if (yaw !== undefined) root.rotation.y = yaw; K.v = K.stuck = K.lag = 0; walker.round.way = []; }
  function set(mode, phase = '') { if (K.mode === 'pet' && K.on) { const e = K.on; K.on = null; e.end(); } if (K.mode === 'scene' && mode !== 'scene') endScene(); if (K.mode === 'gift' && mode !== 'gift') drop(); Object.assign(K, { mode, phase, t: 0, stuck: 0, lag: 0, still: 0, seat: null, see: null, told: false }); walker.round.way = []; }
  const show = on => { root.visible = on; };

  /* ================= low walls, benches, crates: measured on what is really drawn, one ray at a time ================= */
  // a dry stone wall has gaps and loose stones: the cat only stands where the top is level. s.perch = [{ a: from, b: to (along the wall), ys }], kept with the wall
  const ray = new THREE.Raycaster(), DOWN = new THREE.Vector3(0, -1, 0), jobs = []; ray.layers.enableAll(); let solidOnes = null;
  const axis = s => s.r ? [1, 0] : s.hw >= s.hd ? [s.c, -s.s] : [s.s, s.c], STEP = .2;
  function askTop(s) {
    if (s.perch !== undefined) return; s.perch = null; const g = host.groundY(s.x, s.z), up = s.y - g, thick = s.r || min(s.hw, s.hd); if (s.top || s.from !== undefined || up < LOW || up > HOP + .3 || thick < .09) return;
    const L = max(0, (s.r || max(s.hw, s.hd)) - .1), n = clamp(Math.ceil(L * 2 / STEP), 2, s.row === null ? 60 : 30), [ax, az] = axis(s), pts = []; for (let i = 0; i <= n; i++) { const u = -L + 2 * L * i / n; pts.push([s.x + ax * u, s.z + az * u, u]); } jobs.push({ s, pts, ys: [], real: [], g, st: 2 * L / n });
  }
  function collect() { if (!solidOnes) { solidOnes = []; world.traverse(m => { if (!m.isMesh || m.isSkinnedMesh || m.isInstancedMesh && m.count > 300 || GROUND.includes(m) || !m.geometry || !m.geometry.attributes.position) return; const a = [].concat(m.material)[0]; if (!a || a.transparent || a.alphaTest > 0 || a.depthWrite === false) return; if (!m.geometry.boundingSphere) m.geometry.computeBoundingSphere(); const b = m.geometry.boundingSphere; if (!b || !(b.radius > 0)) return; solidOnes.push(m); }); } }
  function measure() {
    const j = jobs[0]; if (!j) return; collect();
    if (!j.near) { const r = hypot(j.s.hw || j.s.r, j.s.hd || 0) + .3; j.near = solidOnes.filter(m => { if (m.isInstancedMesh) return true; const b = m.geometry.boundingSphere; W.copy(b.center).applyMatrix4(m.matrixWorld); return hypot(W.x - j.s.x, W.z - j.s.z) < b.radius * m.matrixWorld.getMaxScaleOnAxis() + r; }); return; }
    // one ray tells two heights: with the simple shape that throws the shadow (props.js), for it closes the joints between the stones of a wall, and without it (real), for over a counter it is a hand too high
    const [x, z] = j.pts[j.ys.length], y0 = max(j.s.y, j.g + .3) + .7; ray.set(V.set(x, y0, z), DOWN); ray.far = y0 - j.g + .5; let hits = [];
    const two = j.near.map(m => m.geometry).filter(g => g.userData.shade).map(g => [g, g.drawRange.start, g.drawRange.count]); for (const [g] of two) g.setDrawRange(0, Infinity);
    try { hits = ray.intersectObjects(j.near, false).filter(h => h.face); } catch (e) { /* a thing without corners */ } for (const [g, from, n] of two) g.setDrawRange(from, n);
    const top = h => h && W.copy(h.face.normal).transformDirection(h.object.matrixWorld).y > .8 ? h.point.y : NaN, drawn = h => { const u = h.object.geometry.userData; return !u.shade || h.faceIndex * 3 < u.core + u.fine; };
    j.ys.push(top(hits[0])); j.real.push(top(hits.find(drawn))); if (j.ys.length < j.pts.length) return;
    const over = j.ys.map((y, i) => y - j.real[i]).filter(d => d === d).sort((a, b) => a - b); if (over[over.length >> 1] > .06) j.ys = j.real; jobs.shift(); const s = j.s, out = []; let from = 0; const fits = (a, b) => abs(j.ys[a] - j.ys[b]) < .085, high = i => { const h = j.ys[i] - host.groundY(j.pts[i][0], j.pts[i][1]); return h > LOW && h < HOP; };
    for (let i = 0; i <= j.ys.length; i++) if (i === j.ys.length || !high(i) || i > from && !fits(i, i - 1)) { if (i - from >= 3 || i - from === 2 && j.st > .15) out.push({ a: j.pts[from][2], b: j.pts[i - 1][2], ys: j.ys.slice(from, i), st: j.st }); from = i < j.ys.length && high(i) ? i : i + 1; } if (out.length) s.perch = out.map(p => ({ ...p, s, axis: axis(s) }));
  }
  const at = (p, u) => [p.s.x + p.axis[0] * u, p.s.z + p.axis[1] * u], along = (p, x, z) => clamp((x - p.s.x) * p.axis[0] + (z - p.s.z) * p.axis[1], p.a, p.b);
  function topY(p, x, z) { if (!p.ys) return p.y; const k = clamp((along(p, x, z) - p.a) / p.st, 0, p.ys.length - 1), i = min(p.ys.length - 2, Math.floor(k)); return mix(p.ys[i], p.ys[i + 1], k - i); }
  // a long wall on a slope is solid in pieces (fence in gfx/houses.js), under the paws it is one
  const whole = s => s.row ? s.row.all || (s.row.all = { ...s, ...s.row, row: null, perch: undefined }) : s;
  // the best wall near a place; long: one can walk along it
  function perch(q, r, long = 0) {
    let best = null, bw = 1e9; for (const part of SOLIDS) { const d = hypot(part.x - q.x, part.z - q.z) - (part.r || max(part.hw, part.hd)); if (d > r) continue; const s = whole(part); askTop(s); if (!s.perch || taken(part.x, part.z)) continue;
      for (const p of s.perch) { if (p.b - p.a < long) continue; const u = along(p, q.x, q.z), [x, z] = at(p, u), w = hypot(x - q.x, z - q.z) + gap({ x, z }, o) * .3; if (w < bw && hypot(x - q.x, z - q.z) < r) { const f = foot(p, u); if (f) { bw = w; best = { p, u, ...f }; } } } } return best;
  }
  // the place on the ground from which the cat jumps up, on the side where it is
  function foot(p, u) { const [x, z] = at(p, u), s = p.s; if (s.r) { const a = atan2(o.x - s.x, o.z - s.z); for (const d of [0, .7, -.7, 1.5, -1.5, 3]) { const fx = s.x + sin(a + d) * (s.r + .42), fz = s.z + cos(a + d) * (s.r + .42); if (open(fx, fz)) return { fx, fz }; } return null; } const nx = -p.axis[1], nz = p.axis[0], w = min(s.hw, s.hd) + .42, side = (o.x - x) * nx + (o.z - z) * nz > 0 ? 1 : -1; for (const k of [side, -side]) if (open(x + nx * w * k, z + nz * w * k)) return { fx: x + nx * w * k, fz: z + nz * w * k }; return null; }

  // a high wall to climb: only where the wall one sees goes up in one piece, for a roof that stands on posts has none. Measured once for each house
  function side(s) {
    if (s.side !== undefined) return s.side; s.side = null; collect(); const r = hypot(s.hw || s.r, s.hd || s.r) + .8, a0 = atan2(o.x - s.x, o.z - s.z), to = new THREE.Vector3(), B = new THREE.Vector3();
    const near = solidOnes.filter(m => { if (m.isInstancedMesh) return true; const b = m.geometry.boundingSphere; B.copy(b.center).applyMatrix4(m.matrixWorld); return hypot(B.x - s.x, B.z - s.z) < b.radius * m.matrixWorld.getMaxScaleOnAxis() + r; });
    for (const a of [0, .5, -.5, 1, -1, 1.6, -1.6, 2.2, -2.2, 2.8, -2.8]) {
      const [x, z, nx, nz] = sideOf(s, s.x + sin(a0 + a) * r, s.z + cos(a0 + a) * r), fx = x + nx * .6, fz = z + nz * .6; if (!open(fx, fz)) continue; let lo = 9, hi = 0; to.set(-nx, 0, -nz); ray.far = 1.2;
      const far = y => min(...[-.08, .08].map(q => { ray.set(B.set(fx + nz * q, y, fz - nx * q), to); try { const h = ray.intersectObjects(near, false)[0]; return h ? h.distance : 9; } catch (e) { return 9; } }));      // 9: nothing there, or a thing without corners
      for (let y = host.groundY(fx, fz) + .2; y < s.y - .5 && hi - lo < .1; y += .45) { const l = far(y); lo = min(lo, l); hi = max(hi, l); } if (hi > 1.15 || hi - lo > .1) continue;
      s.side = { x: fx - nx * lo, z: fz - nz * lo, nx, nz, over: clamp(lo - min(far(s.y - .45), far(s.y - .3), far(s.y - .15), far(s.y - .02)), 0, .5) }; break;      // over: how far the edge of the roof sticks out
    } return s.side;
  }

  /* ================= jumping ================= */
  function leap(x, y, z, on, then) { const d = hypot(x - o.x, z - o.z), h = y - o.y, back = K.mode === 'jump' ? K.leap.back : K.mode; K.leap = { from: o.clone(), to: new THREE.Vector3(x, y, z), on, T: .26 + d * .09 + max(0, h) * .10, lift: .10 + d * .07 + max(0, h) * .16, wait: h > .1 ? .26 : .14, yaw: d > .05 ? atan2(x - o.x, z - o.z) : root.rotation.y, then, back, phase: K.phase, seat: K.seat }; K.mode = 'jump'; K.t = 0; K.v = 0; }
  function jumping(dt) {
    const L = K.leap, k = clamp((K.t - L.wait) / L.T, 0, 1); turnTo(L.yaw, dt, 12); K.act = 'jump'; cat.air = k; if (k > 0) { ground = null; o.lerpVectors(L.from, L.to, k); o.y += 4 * L.lift * k * (1 - k); }
    if (k < 1) return; ground = L.on; cat.air = 0; o.copy(L.to); K.mode = L.back; K.phase = L.phase; K.seat = L.seat; K.t = 0; K.v = 0; K.stuck = K.lag = 0; if (L.then) L.then();
  }
  // from a wall down to the ground, towards a place
  function down(q, then) { const p = ground, back = atan2(q.x - o.x, q.z - o.z); for (const l of [.75, 1, 1.35, 1.8]) for (const d of [0, .5, -.5, 1, -1, 1.7, -1.7, 2.5, -2.5, PI]) { const x = o.x + sin(back + d) * l, z = o.z + cos(back + d) * l; if (p.s && within(p.s, x, z, .1) || !open(x, z, .15) || o.y - host.groundY(x, z) > 2.4 || o.y - host.groundY(x, z) < -.4) continue; leap(x, soil(x, z), z, null, then); return true; } set('gone'); return false; }

  /* ================= coming along ================= */
  // where the cat wants to be while you walk: in front, to the side or behind, never on the heels of the dog. [angle to your way, distance]
  // an upright screen is narrow: there it is ahead or behind, hardly ever at the side. Of some places one is taken that the camera shows
  function wish(run) {
    const p = feet(), yaw = host.player.root.rotation.y, d = dog().position, his = (d.x - p.x) * cos(yaw) - (d.z - p.z) * sin(yaw) > 0 ? 1 : -1; K.offT = rnd(6, 14); K.blind = 0;
    for (let i = 0; i < 9; i++) {
      const side = chance(.8) ? -his : his, k = Math.random(); K.off = tall() ? k < .72 ? [side * rnd(8, 34), run ? rnd(1.9, 3.2) : rnd(2, 3.6)] : [side * rnd(150, 172), rnd(1.2, 2.1)] : run ? k < .3 ? [side * rnd(25, 50), rnd(2.2, 3.4)] : [side * rnd(80, 150), rnd(1.7, 3)] : k < .48 ? [side * rnd(14, 42), rnd(2.5, 4)] : k < .76 ? [side * rnd(60, 105), rnd(1.7, 2.8)] : [side * rnd(135, 170), rnd(1.9, 3.3)];
      const a = yaw + K.off[0] * RAD, x = p.x + sin(a) * K.off[1], z = p.z + cos(a) * K.off[1]; if (seen(x, host.groundY(x, z), z, .8)) return;      // uphill the ground behind you lies below the picture
    }
  }
  function follow(dt) {
    const p = feet(), d = gap(p, o), speed = host.speed, dy = p.y - o.y;
    if (moving()) {
      K.still = K.again = 0; K.seat = null; K.blind = inView() ? 0 : (K.blind || 0) + dt; if (!K.off || (K.offT -= dt) < 0 || K.blind > (tall() ? 1.3 : 2.2)) wish(speed > 4); const yaw = host.player.root.rotation.y + K.off[0] * RAD, l = K.off[1]; let x = p.x + sin(yaw) * l + sin(host.player.root.rotation.y) * speed * .3, z = p.z + cos(yaw) * l + cos(host.player.root.rotation.y) * speed * .3;
      if (!open(x, z, .25) || abs(host.groundY(x, z) - p.y) > 1.6 || !inCave() && host.overEdge(p.x, p.z, x, z)) { K.offT -= dt * 6; if (wading()) { x = o.x; z = o.z; for (let l = 1.4; l < 9; l += .8) if (open(p.x, p.z + l)) { x = p.x; z = p.z + l; break; } } else { const b = host.player.root.rotation.y + PI - Math.sign(K.off[0]) * .5; x = p.x + sin(b) * 1.6; z = p.z + cos(b) * 1.6; if (!open(x, z)) { x = p.x; z = p.z; } } }
      // now and then something is more interesting than you are. A moment later the cat trots after you as if that had been the plan
      if (speed < 4 && d < 3.6 && K.pause === undefined && chance(dt / 11)) { const b = beast(), a = rnd(0, 7); if (b || chance(.7)) { K.pause = rnd(1.1, 2.4); if (b) look(b.pos[0], b.pos[1] + .1, b.pos[2]); else look(o.x + sin(a) * 6, o.y + rnd(0, 2.5), o.z + cos(a) * 6); } }
      if (K.pause > 0) { K.pause -= dt; stop(dt); K.act = 'look'; if (d > 5.5 || K.pause <= 0) { K.pause = undefined; K.see = null; } return; } K.pause = undefined;
      const left = go(dt, x, z, clamp(speed * 1.02 + (gap(o, { x, z }) - .5) * 1.7, .7, 10.4), K.v > .1 ? .3 : .8); K.act = 'free'; K.see = null;
      // a wall runs along the way: then up there, of course
      if ((K.hopT -= dt) < 0 && speed < 4 && !inCave()) { K.hopT = 1.2; const w = perch({ x: o.x + sin(root.rotation.y) * .8, z: o.z + cos(root.rotation.y) * .8 }, 1.7, 1.1); if (w && gap(o, { x: w.fx, z: w.fz }) < 1.6 && chance(.7)) { up(w); return; } }
      K.lag = left > 6 && d > 6.5 ? K.lag + dt : 0;
    } else { K.still += dt; rest(dt, p, d); K.lag = d > 7 && !(K.seat && K.seat.roof) ? K.lag + dt : 0; }
    const lost = d > 24 || K.stuck > 1.1 || K.lag > 3.5 || abs(dy) > 3 && (K.high = (K.high || 0) + dt) > 1.6; if (abs(dy) <= 3) K.high = 0; if (lost && (away() || d > 15 || K.lag > 7 || K.stuck > 3.5)) set('gone');
  }
  function up(w) { const [x, z] = at(w.p, w.u); K.hopT = rnd(12, 24); leap(x, topY(w.p, x, z), z, w.p, () => { K.play = 'look'; K.playT = rnd(1.5, 3); K.yaw = null; }); }
  // on a wall: along with you as far as it goes, then down again
  // on a flat top, where it went exploring: it stays as long as you are near, then it comes down. From a high roof it is beside you again without anybody having seen how
  function onTop(dt) {
    const p = feet(), s = ground.s; K.lone = moving() || gap(p, o) > 5 ? (K.lone || 0) + dt : 0;
    if (K.lone > .7) { if (o.y - host.groundY(...sideOf(s, p.x, p.z)) < 2.2) { K.lone = 0; down(p); return; } if (away() || K.lone > 6) { K.lone = 0; set('gone'); return; } }
    stop(dt); K.still += dt; pastime(dt, null, true);
  }
  function onWall(dt) {
    if (!ground.axis) return onTop(dt);
    const p = feet(), g = ground, u = along(g, o.x, o.z), ahead = moving() ? 1.3 : 0, yaw = host.player.root.rotation.y, want = along(g, p.x + sin(yaw) * ahead, p.z + cos(yaw) * ahead), [x, z] = at(g, u), d = gap(p, o), end = abs(want - (want > u ? g.b : g.a)) < .08 && abs(want - u) < .25;
    o.x = mix(o.x, x, min(1, dt * 8)); o.z = mix(o.z, z, min(1, dt * 8));
    if (moving() ? d > 4.2 || end && d > 2.6 : d > 6) { if (!K.leaving) K.leaving = rnd(.1, .5); if ((K.leaving -= dt) < 0) { K.leaving = 0; K.hopT = rnd(6, 16); down(p); } } else K.leaving = 0;
    const far = want - u; if (moving() && abs(far) > .18) { K.still = 0; K.v = mix(K.v, clamp(abs(far) * 2.2, .5, min(3, host.speed + .6)), min(1, dt * 6)); const s = min(abs(far), K.v * dt) * Math.sign(far); o.x += g.axis[0] * s; o.z += g.axis[1] * s; turnTo(atan2(g.axis[0] * Math.sign(far), g.axis[1] * Math.sign(far)), dt, 9); K.act = 'free'; K.see = null; return; }
    stop(dt); K.still += dt; pastime(dt, null, true);
  }

  /* ================= when you stand still ================= */
  const covered = q => inCave() || ENV.rain <= .25 || host.sheltered(q.x, q.z) || ROOFS.some(r => hypot(r[0] - q.x, r[1] - q.z) < .9);
  // The camera looks past you and the dog: who sits behind one of you is not seen. And a black cat before a dark bush is not seen either
  const behind = (q, x, z, r) => inWay(camera.position, x, z, q, r);
  const bushesNear = p => MAP.plants ? MAP.plants.bushes.filter(b => b.size > .7 && abs(b.x - p.x) < 7 && abs(b.z - p.z) < 7) : [];
  const leafy = (x, z, plants) => plants.some(b => inWay(camera.position, x, z, b, b.size * .5, host.groundY(x, z) + .25, host.groundY(b.x, b.z) + b.size * .8));
  const dim = (x, z, plants) => { const c = camera.position, l = hypot(x - c.x, z - c.z) || 1, X = x + (x - c.x) / l * 1.6, Z = z + (z - c.z) / l * 1.6; return plants.some(b => hypot(b.x - x, b.z - z) < b.size * .6 + .2 || inWay({ x, z }, X, Z, b, b.size * .55)) || leafy(x, z, plants) ? 1 : 0; };
  function seat(p) {
    const e = errand(p); if (e) return e; const c = atan2(camera.position.x - p.x, camera.position.z - p.z), d = dog().position; let best = null, bw = 1e9; const plants = inCave() ? [] : bushesNear(p);
    if (!covered(p)) for (const [x, z] of ROOFS) { const l = hypot(x - p.x, z - p.z); if (l < 13 && l < bw && open(x, z)) { bw = l; best = { x, z, roof: true }; } } if (best) return best;
    for (let i = 0; i < 40; i++) { const near = i === 0, a = near ? 0 : rnd(0, PI * 2), l = rnd(1.35, 3.3), x = near ? o.x : p.x + sin(a) * l, z = near ? o.z : p.z + cos(a) * l, far = hypot(x - p.x, z - p.z); if (far < 1.2 || far > 4 || !open(x, z, .24) || taken(x, z) || abs(host.groundY(x, z) - p.y) > .9 || !inCave() && host.overEdge(p.x, p.z, x, z)) continue;
      const side = abs(wrap(atan2(x - p.x, z - p.z) - c)), w = hypot(x - o.x, z - o.z) * .55 + max(0, .9 - side) * 3 + max(0, side - 2.5) * .4 + max(0, 1 - hypot(x - d.x, z - d.z)) * 3 + (inCave() ? 0 : abs(host.groundY(x + .3, z) - host.groundY(x - .3, z)) + abs(host.groundY(x, z + .3) - host.groundY(x, z - .3))) * 2.4 + (seen(x, host.groundY(x, z), z) ? 0 : 4) + (behind(p, x, z, .34) ? 3 : 0) + (behind(d, x, z, .32) ? 2.4 : 0) + (inCave() ? 0 : dim(x, z, plants) * 1.5); if (w < bw) { bw = w; best = { x, z }; } } return best;
  }
  // small duties: in a storm it goes to the side of the dog, the goat it has to look at from in front. What is said about it is said when it sits there
  function errand(p) {
    const s = S(); if (!s.met || host.staged() && !host.sheetOpen()) return null; const try_ = (q, l, a0, more) => { for (const free of [true, false]) for (const e of [0, .5, -.5, 1, -1, 1.5, -1.5, 2.1, -2.1]) { const x = q.x + sin(a0 + e) * l, z = q.z + cos(a0 + e) * l; if (open(x, z, .2) && seen(x, host.groundY(x, z), z) && !(free && abs(V.x) < .45 && V.y < -.22 && V.y > -.66) && gap({ x, z }, p) > .8) return { x, z, face: q, ...more }; } return null; };      // free: not where the words about it will stand
    if (ENV.storm > .4 && !inCave()) { const d = dog(), q = d.position, y = d.rotation.y, side = (o.x - q.x) * cos(y) - (o.z - q.z) * sin(y) > 0 ? 1 : -1; if (duo.idle && gap(q, p) < 5) return try_(q, .60, y + side * PI / 2, { pal: true }); }
    if (!s.said.goat && near('goat', 7) && (F('goat') || F('goatJoke'))) { const g = host.spots.find(q => q.id === 'goat').pos; return try_(g, 1.75, atan2(p.x - g.x, p.z - g.z) + .45, { goat: true }); } return null;
  }
  function rest(dt, p, d) {
    if (K.still < .7) { stop(dt); K.act = 'free'; return; }
    if (K.seat && !K.seat.wet && !covered(o)) K.seat = null;      // it starts to rain: is there a roof?
    if (K.seat && !K.seat.face && (K.askT = (K.askT || 0) - dt) < 0) { K.askT = 2; if (errand(p)) K.seat = null; }      // the storm begins while it sits somewhere else
    if (!K.seat) { K.seat = seat(p) || { x: o.x, z: o.z, any: true }; K.seat.wet = !covered(o); K.play = 'come'; K.playT = 6; K.off = null; K.blind = 0; }
    if (K.play === 'come') { K.act = 'free'; const l = go(dt, K.seat.x, K.seat.z, K.seat.roof ? 6 : clamp(gap(o, K.seat) * .9 + .5, .9, 5), .1); if (l < .16 || (K.playT -= dt) < 0 || K.stuck > .5) { K.v = 0; K.play = ''; K.playT = 0; K.seat.x = o.x; K.seat.z = o.z; } return; }
    // you have turned round, one of you two, a bush or words cover the place: it gets up and sits down where one sees it. In a storm it stays with the dog
    if ((K.leafT = (K.leafT || 0) - dt) < 0) { K.leafT = 1; K.leafy = !inCave() && leafy(o.x, o.z, bushesNear(p)); }
    K.blind = K.seat.roof || inView() && !K.leafy && !behind(p, o.x, o.z, .28) && !behind(dog().position, o.x, o.z, .26) ? 0 : (K.blind || 0) + dt; if (K.blind > (host.sheetOpen() || duo.menuOpen ? .4 : 3) && K.still > (K.again || 0)) { K.blind = 0; K.again = K.still + 5; K.seat = null; return; } if (K.seat.pal && gap(dog().position, o) > 1.1 && duo.idle) { K.seat = null; return; }
    if (K.seat.face && K.play === '' && !K.seat.sat) { K.seat.sat = true; K.play = 'sit'; K.playT = 7; K.who = K.seat.pal ? 'dog' : 'it'; K.it = K.seat.face; K.yaw = K.seat.pal ? dog().rotation.y + rnd(-.3, .3) : atan2(K.it.x - o.x, K.it.z - o.z); }
    // somebody comes too close: a cat steps aside before one has to ask
    const q = dog().position; if (host.dogSpeed() > .6 && gap(q, o) < .5 && K.mode === 'with') { const a = atan2(o.x - q.x, o.z - q.z) + (chance(.5) ? .8 : -.8); K.seat = { x: o.x + sin(a) * 1.1, z: o.z + cos(a) * 1.1 }; if (open(K.seat.x, K.seat.z)) { K.play = 'come'; K.playT = 1.5; return; } }
    if (onRound(o.x, o.z) && gap(ENV.round.at, o) < 2 && K.still > (K.again || 0)) { K.again = K.still + 1.5; K.seat = null; return; }
    stop(dt); pastime(dt, d); if (K.play === 'hunt') return;
    if (K.still > 9 && free() && (K.sceneT -= dt) < 0 && scene()) return;
    if (K.still > 5 && (K.hopT -= dt) < 0 && !inCave() && !K.seat.roof && ENV.rain < .25) { K.hopT = rnd(7, 13); const w = chance(.75) && perch(p, 4.6); if (w) { K.seat = { x: w.fx, z: w.fz }; K.play = 'come'; K.playT = 5; K.wall = w; } }
  }
  const TIME = { sit: [4, 9], groom: [5, 10], look: [2.5, 5], lie: [14, 30], stretch: [2.4, 2.8] };
  // the nearest bird in front of the cat, as long as it is near enough to be worth a look
  function gull() {
    if (inCave() || ENV.night > .6 || !ENV.birds) return null; const l = b => hypot(b.px - o.x, b.py - o.y, b.pz - o.z), side = b => abs(wrap(atan2(b.px - o.x, b.pz - o.z) - root.rotation.y));
    if (!K.gull || l(K.gull) > 45 || side(K.gull) > 1.5) { K.gull = null; let n = 40; for (const b of ENV.birds) if (l(b) < n && side(b) < 1.1) { n = l(b); K.gull = b; } } return K.gull;
  }
  // hens, a gull on the sand, a lizard, a crab (gfx/life.js): how near it has to be, and whether one creeps up to it or only looks
  const PREY = { hen: [7, 1], gull: [9, 1], hoopoe: [8, 1], lizard: [4.5, 1], crab: [5, 1], cock: [6, 0], sheep: [9, 0] };
  function beast() { if (inCave() || !ENV.beasts || ENV.night > .7) return null; let b = null, w = 1; for (const s of ENV.beasts) { const r = s.on && PREY[s.k.name]; if (!r) continue; const l = hypot(s.pos[0] - o.x, (s.pos[1] - o.y) * 2, s.pos[2] - o.z) / r[0]; if (l < w) { w = l; b = s; } } return b; }
  // seen, measured, crept up to for two metres. And all at once it was never about that
  function hunt(dt, up) {
    const s = K.prey, [x, y, z] = s.pos, l = hypot(x - o.x, z - o.z), [r, creeps] = PREY[s.k.name], lost = !s.on || l > r + 2.5 || gap(o, me()) > 6, next = k => { K.hunt = k; K.huntT = 0; K.from = o.clone(); }; K.huntT += dt; look(x, y + .1, z);
    if (K.hunt === 'creep') { K.act = 'free'; K.low = 1; go(dt, x, z, .5, 1.1); if (lost || l < 1.5 || gap(o, K.from) > 2.1 || K.huntT > 6 || K.stuck > .3) { next('low'); K.crept = true; } return; }
    stop(dt); turnTo(atan2(x - o.x, z - o.z), dt, 2.6); K.act = K.hunt === 'low' ? 'pounce' : 'look';
    if (K.hunt === 'look' && K.huntT > (creeps && !up ? 1.5 : 3)) { if (creeps && !up && !lost && l > 1.7) { next('low'); K.crept = false; if (chance(.4)) voice('chirp', .5); return; } } else if (K.hunt === 'look' || K.huntT < 1.05) return; else if (!K.crept && !lost) return next('creep');      // 1.05: a moment later the pose would jump
    K.play = 'groom'; K.playT = rnd(5, 8); K.who = 'out'; K.yaw = root.rotation.y + rnd(.7, 1.3) * (chance(.5) ? 1 : -1); K.see = null; if (!up) K.seat = { x: o.x, z: o.z, wet: !covered(o) };
  }
  function pastime(dt, d, up = false) {
    if (K.play === 'hunt') return hunt(dt, up);
    if ((K.preyT -= dt) < 0 && (K.play === 'sit' || K.play === 'look') && !(K.seat && K.seat.face)) { K.preyT = 2; const b = free() && covered(o) && beast(); if (b) { K.preyT = rnd(28, 55); K.prey = b; K.play = 'hunt'; K.hunt = 'look'; K.huntT = 0; return hunt(dt, up); } }
    if (K.wall && K.play === '' && !up) { const w = K.wall; K.wall = null; if (gap(o, { x: w.fx, z: w.fz }) < .5) return void upTo(w); }
    if ((K.playT -= dt) < 0) {
      const was = K.play, wet = !covered(o), sun = ENV.sunVis > .5 && ENV.night < .3; K.play = !TIME[was] ? 'sit' : wet ? one(['sit', 'look', 'sit']) : was === 'lie' ? 'stretch' : was === 'stretch' ? one(['sit', 'groom']) : K.still > 11 && chance(sun ? .5 : .3) ? 'lie' : one(['groom', 'look', 'sit', 'groom', 'look'].filter(k => k !== was)); K.playT = rnd(...TIME[K.play]);
      if (was === 'groom' && K.play === 'groom') K.play = 'sit'; K.who = one(['you', 'dog', 'sky', 'out', 'you', 'low']); const him = K.who === 'you' ? me() : K.who === 'dog' ? dog().position : null; K.yaw = him ? atan2(him.x - o.x, him.z - o.z) + rnd(-.8, .8) : root.rotation.y + (up ? rnd(-.5, .5) : rnd(-1.1, 1.1)); const a = root.rotation.y + rnd(-1, 1); K.gaze = [sin(a), cos(a)];
      if (chance(.05) && free()) voice(chance(.5) ? 'chirp' : 'say', .6);
    }
    if (K.yaw !== null && K.play !== 'lie') { turnTo(K.yaw, dt, 1.8); } K.act = K.play || 'sit';
    // eyes and ears are never on holiday
    const g = K.gaze || [0, 1], n = K.playT; if (K.play === 'groom' || K.play === 'lie' && K.who !== 'dog') K.see = null; else if (K.who === 'you') atYou(); else if (K.who === 'dog' && gap(dog().position, o) < 7) atDog(); else if (K.who === 'sky' && gull()) look(K.gull.px, K.gull.py, K.gull.pz); else if (K.who === 'sky' && !inCave()) look(o.x + g[0] * 9 + sin(n * .8) * 4, o.y + 7 + sin(n * .5), o.z + g[1] * 9 + cos(n * .8) * 4); else if (K.who === 'it' && K.it) look(K.it.x, host.groundY(K.it.x, K.it.z) + .9, K.it.z); else if (K.who === 'low') look(o.x + g[0] * 1.4 + sin(n * 5) * .25, o.y + .03, o.z + g[1] * 1.4); else look(o.x + g[0] * 12, o.y + .6, o.z + g[1] * 12);
    if (host.folk) for (const q of host.folk()) if (hypot(q.x - o.x, q.z - o.z) < 5.5 && K.play === 'look') look(q.x, q.y + .35, q.z);
  }
  const upTo = w => { K.play = ''; up(w); };

  // the dog drinks (duo.js), and now and then the cat finds that she is thirsty too: beside him, a little nearer to the water. from: where he stands, to: where the water is, beside: [place, water], if there is a better one for her
  function drink({ from, to, beside }) {
    if (K.mode !== 'with' || ground || !root.visible || !S().met || gap(o, { x: from[0], z: from[1] }) > 8) return false; const l = hypot(to[0] - from[0], to[1] - from[1]) || 1, fx = (to[0] - from[0]) / l, fz = (to[1] - from[1]) / l, y = host.groundY(...from), side = (o.x - from[0]) * fz - (o.z - from[1]) * fx > 0 ? 1 : -1;
    const L = [side, -side].map(k => [from[0] + fz * k * .62 + fx * .26, from[1] - fx * k * .62 + fz * .26, atan2(fx, fz)]); if (beside) { const [[x, z], w] = beside; L.unshift([x, z, atan2(w[0] - x, w[1] - z)]); }
    for (const [x, z, yaw] of L) if (open(x, z, .12) && abs(host.groundY(x, z) - y) < .25) { set('drink'); K.goal = { x, z, yaw }; return true; } return false;
  }
  function drinking(dt) {
    const g = K.goal; if (K.phase !== 'do') { K.act = 'free'; const l = go(dt, g.x, g.z, 2.4, .06); if (l < .12 || l < .3 && K.stuck > .4) { K.phase = 'do'; K.t = 0; } else if (K.t > 9 || K.stuck > 1.2) set('with'); return; }
    stop(dt); turnTo(g.yaw, dt, 5); K.act = abs(wrap(g.yaw - root.rotation.y)) < .3 ? 'drink' : 'free'; if (K.t > 5.5 || K.t > .8 && gap(o, me()) > 5) { set('with'); K.still = 1; K.seat = { x: o.x, z: o.z }; K.play = 'groom'; K.playT = 5; }
  }

  /* ================= where you climb ================= */
  function above() { const p = host.climb(), on = p && p.busy && !inCave() ? p.on : null; return on && p.mode === 'roof' && on.top ? on : null; }      // the flat top under your boots
  const flatTop = s => ({ s, y: s.y });
  function topSpot(s, near, r = 1.5) { for (let i = 0; i < 30; i++) { const a = rnd(0, PI * 2), l = i < 20 ? rnd(.9, r) : rnd(.6, r + 1.5), x = near.x + sin(a) * l, z = near.z + cos(a) * l; if (within(s, x, z, -.18)) return { x, z }; } return null; }
  let climbT = 0;
  function climbing(dt) {      // you are up on something: the cat jumps after you, climbs in its own way, or is already there and washes a paw
    const s = above(), p = me(); const c = host.climb(); climbT = c && c.busy && p.y > feet().y + .8 ? climbT + dt : 0; if (!s) return false; if (ground && ground.s === s) { if (K.mode !== 'roof') set('roof'); return false; }
    if (K.mode === 'jump' || K.mode === 'climb' || K.mode === 'pet') return K.mode !== 'pet'; const h = s.y - o.y, q = topSpot(s, p); if (!q || gap(o, p) > 30) return false;
    if (away() || !root.visible) { if (hidden(q.x, s.y, q.z) || climbT > 1.2) { put(q.x, q.z, atan2(p.x - q.x, p.z - q.z), flatTop(s)); show(true); set('roof', 'first'); } return true; }
    const [x, z, nx, nz, d] = sideOf(s, o.x, o.z); if (h <= HOP + .3 || ground && abs(h) < 1.5 && d < 2.6) { if (d < .8 || ground) { const e = d < .1 ? q : { x: x - nx * .35, z: z - nz * .35 }; set('roof'); leap(within(s, e.x, e.z, -.1) ? e.x : q.x, s.y, within(s, e.x, e.z, -.1) ? e.z : q.z, flatTop(s)); return true; } go(dt, x + nx * .5, z + nz * .5, 6, .1); K.act = 'free'; return true; }
    if (ground) return down(p); const f = side(s); if (!f || K.stuck > .8 || climbT > 9) { if (away() || climbT > 3) show(false); else { stop(dt); face(p, dt, 4); K.act = 'look'; } return true; }      // no way up for a cat: when nobody looks, it is there
    if (gap(o, f) < .36) { set('climb'); K.goal = { s, x: f.x + f.nx * .10, z: f.z + f.nz * .10, nx: f.nx, nz: f.nz, over: f.over, to: s.y, in: { x: f.x - f.nx * .35, z: f.z - f.nz * .35 } }; return true; }
    go(dt, f.x + f.nx * .24, f.z + f.nz * .24, 6.5, .1); K.act = 'free'; return true;
  }
  function upWall(g, dt) { const e = g.over && o.y > g.to - .95 ? g.over + .03 : 0, k = min(1, dt * (e ? 14 : 10)), x = g.x + g.nx * e, z = g.z + g.nz * e; o.x = mix(o.x, x, k); o.z = mix(o.z, z, k); if (hypot(o.x - x, o.z - z) < .09) o.y += 1.9 * dt; }
  function climb(dt) { const g = K.goal; ground = null; K.act = 'climb'; K.v = 1.9; turnTo(atan2(-g.nx, -g.nz), dt, 14); upWall(g, dt); if (o.y > g.to - .28) { set('roof'); leap(g.in.x, g.to, g.in.z, flatTop(g.s)); } }
  function onRoof(dt) {
    const s = ground && ground.s, p = me(), on = above(), d = gap(p, o); if (!s) return set('with');
    if (on !== s) { K.lone = (K.lone || 0) + dt; if (on) { K.lone = 0; return; } if (K.lone > .6 && (moving() || K.lone > 2.5)) { K.lone = 0; if (o.y - host.groundY(...sideOf(s, p.x, p.z)) < 2.1) { set('with'); down(p); } else if (away() || K.t > 5) set('gone'); } } else K.lone = 0;
    if (K.phase === 'first') { K.phase = ''; K.play = 'groom'; K.playT = rnd(4, 7); K.yaw = null; }
    if (d > 2.6 && on === s) { if (!K.seat) K.seat = topSpot(s, p); if (K.seat) { const l = gap(o, K.seat); if (l < .15) K.seat = null; else { K.v = mix(K.v, clamp(l * 2, .8, 4), min(1, dt * 6)); const k = min(1, K.v * dt / l); const x = mix(o.x, K.seat.x, k), z = mix(o.z, K.seat.z, k); face(K.seat, dt, 9); if (within(s, x, z, 0)) { o.x = x; o.z = z; } else K.seat = null; K.act = 'free'; K.see = null; return; } } } else K.seat = null;
    stop(dt); K.still += dt; pastime(dt, d, true);
  }

  /* ================= out of sight, and back again ================= */
  function back(now) {      // a place near the player that is not in the picture; now: anywhere beside the player
    const p = feet(), plants = now && !inCave() ? bushesNear(p) : []; let best = null, bw = 1e9;
    for (let i = 0; i < 40; i++) { const a = rnd(0, PI * 2), l = now ? rnd(1.5, 2.6) : rnd(2.2, 7), x = p.x + sin(a) * l, z = p.z + cos(a) * l; if (!open(x, z, .24)) continue; const y = host.groundY(x, z), h = abs(y - p.y); if (h > .5 + l * .3 || !inCave() && host.overEdge(p.x, p.z, x, z) || taken(x, z)) continue; const w = (now ? abs(wrap(a - atan2(camera.position.x - p.x, camera.position.z - p.z))) < .7 ? 5 : 0 : hidden(x, y, z) ? 0 : 20) + h * 2 + l * .15 + (gap({ x, z }, dog().position) < .9 ? 4 : 0) + (now && (hidden(x, y, z) || behind(p, x, z, .34) || behind(dog().position, x, z, .32)) ? 3 : 0) + (plants.length ? dim(x, z, plants) * 2 : 0) + Math.random(); if (w < bw) { bw = w; best = { x, z, ok: now || w < 18 }; } }
    return best;
  }
  function gone(dt) { show(false); ground = null; if (K.t < .35 || host.swims) return; const b = back(false); if (!b || !b.ok && K.t < 5) return; put(b.x, b.z, atan2(feet().x - b.x, feet().z - b.z)); show(true); set('with'); wish(host.speed > 4); if (K.enter) { K.enter = false; K.greet = 1.6; } }
  function beside() { const p = feet(); ground = null; const b = back(true) || { x: p.x, z: p.z }; put(b.x, b.z, atan2(p.x - b.x, p.z - b.z) + rnd(-.8, .8)); show(true); set('with'); K.still = 1; K.seat = { x: b.x, z: b.z }; K.play = 'sit'; K.playT = rnd(3, 6); K.yaw = null; K.who = 'you'; }
  function shore(dt) {      // you swim, a cat does not
    if (!host.swims) { if (gap(o, feet()) < 9 && abs(feet().y - o.y) < 2) set('with'); else if (away() || K.t > 25) set('gone'); if (K.mode !== 'shore') return; }
    const p = me(); if (host.groundY(o.x, o.z) < .2) { const a = atan2(o.x - p.x, o.z - p.z); go(dt, o.x + sin(a), o.z + cos(a), 4, 0); K.act = 'free'; return; } stop(dt); face(p, dt, 2); atYou(); K.act = K.t % 14 > 9 ? 'groom' : K.t % 14 > 6 ? 'look' : 'sit'; if (K.act === 'groom') K.see = null; if (gap(p, o) > 60) { show(false); }
  }

  /* ================= on the boat ================= */
  function sea(dt, tt) {
    const trip = host.trip(); if (!trip || !trip.active || host.stageOn()) { return; } const boat = trip.boat;
    if (root.parent !== boat) { set('boat'); ground = null; K.masks = []; root.traverse(c => { K.masks.push([c, c.layers.mask]); if (!c.isLight) c.layers.set(1); }); boat.add(root); o.fromArray(SEAT.at); root.rotation.set(SEAT.tilt, SEAT.turn, 0); show(true); }
    K.t += dt; const k = K.t % 34; K.act = k > 22 && k < 29 ? 'groom' : 'sit'; boat.localToWorld(V.set(k < 20 ? 3 : -2, k > 14 ? 1.6 : .4, 12)); look(V.x, V.y, V.z); if (K.act === 'groom') K.see = null; feed(dt, tt, 0);
  }
  function ashore() { if (K.masks) { for (const [c, m] of K.masks) c.layers.mask = m; K.masks = null; } root.rotation.set(0, 0, 0); }

  /* ================= being stroked ================= */
  // the player kneels down and the hand goes over the back: duo.stroke() does that for every cat that can say where its back is
  // It ends at the loin: behind that is the tail, and the tail makes way for the hand. palmSide: on which side of the cat you kneel
  const fur = { root, tiny: true, ridge: (k, out, up = 0) => { const p = me(), a = root.rotation.y; cat.palm = clamp(k, 0, 1); cat.palmSide = (p.x - o.x) * cos(a) - (p.z - o.z) * sin(a) > 0 ? 1 : -1; cat.back(out, cat.palm * .82); out.y += up; return out; } };
  function pet() {
    if (host.state !== 'play' || host.busy || !cat || K.mode === 'boat' || duo.mode === 'cat') return; host.stop(); host.hideSheet(); const p = me(), h = o.y - host.groundY(o.x, o.z), d = gap(p, o);
    if (K.mode !== 'gone' && root.visible && d < 4.5 && h < .52 && (!ground || h > .1) && K.mode !== 'jump') return stroke(); if (K.mode === 'gone' || !root.visible || d > 14) { const b = back(false) || back(true); if (!b) return; put(b.x, b.z); show(true); }
    set('pet', 'come'); if (ground) down(p, () => { K.mode = 'pet'; K.phase = 'come'; }); say('duo.catCalled');
  }
  function called(dt) {
    if (K.phase === 'come') { const p = me(), c = atan2(camera.position.x - p.x, camera.position.z - p.z); if (!K.seat) { K.seat = null; let bw = 1e9; for (let i = 0; i < 12; i++) { const a = i * PI / 6, x = p.x + sin(a) * 1.15, z = p.z + cos(a) * 1.15, w = gap({ x, z }, o) + abs(abs(wrap(a - c)) - 1.4) * .5 + abs(host.groundY(x, z) - p.y) * 4; if (open(x, z, .24) && !taken(x, z) && w < bw) { bw = w; K.seat = { x, z }; } } if (!K.seat) return set('with'); }
      if (moving() && K.t > .8) return set('with'); K.act = 'free'; const l = go(dt, K.seat.x, K.seat.z, 5.5, .08); if (l < .2 && K.v < 1 || K.t > 4.5 || K.stuck > .6) { if (l > 1.2) put(K.seat.x, K.seat.z); stroke(); } return; }
    stop(dt); if (duo.mode !== 'cat') return set('with'); atYou(); K.act = K.phase === 'do' ? 'pet' : 'look';
    if (K.phase === 'do') K.see = null;
  }
  function stroke() {
    set('pet', 'wait'); K.v = 0; let hush = null; const on = {
      start() { K.phase = 'do'; const s = S(); s.strokes = (s.strokes || 0) + 1; duo.whisper(s.strokes === 2 ? t('duo.catDog') : duo.pickLine('duo.catLines')); host.save(); },
      touch() { hush = host.AUDIO.purr(6.2); host.buzz([10, 50, 10, 50, 10]); }, end() { K.on = null; cat.palm = 0; if (hush) hush(); if (K.mode === 'pet') { set('with'); K.still = 1; K.seat = { x: o.x, z: o.z }; K.play = chance(.6) ? 'stretch' : 'groom'; K.playT = 2.6; K.yaw = null; } } };
    duo.stroke(fur, on); if (duo.mode === 'cat') K.on = on; else set('with');
  }

  /* ================= exploring: ahead to something worth finding, or up to where no dog gets ================= */
  function target() {
    const p = me(), g = duo.nextGoal(), s = S(); if (inCave()) return g && { pos: g.pos, gone: g.gone };
    let best = null, bd = 85; for (const [k, x, z] of HIGH) { if (s.high[k]) continue; const d = hypot(x - p.x, z - p.z); if (d < bd) { const w = SOLIDS.find(q => abs(q.x - x) < .1 && abs(q.z - z) < .1); if (w) { bd = d; best = { key: k, wall: w, pos: { x, z } }; } } }
    if (g && best) return gap(g.pos, p) < bd * 1.15 && K.last !== 'goal' || gap(g.pos, p) < 22 ? (K.last = 'goal', { pos: g.pos, gone: g.gone }) : (K.last = 'high', best); K.last = g ? 'goal' : 'high'; return g ? { pos: g.pos, gone: g.gone } : best;
  }
  function explore() {
    if (host.state !== 'play' || host.busy || K.mode === 'boat') return; host.stop(); host.hideSheet(); const g = target(); if (!g) { if (K.mode === 'gone') beside(); say('duo.catNone', true); return; }
    if (K.mode === 'gone' || !root.visible || gap(o, me()) > 14) beside(); set('explore', 'go'); K.goal = g; let from = { x: o.x, z: o.z }; if (ground) down(g.pos, () => { K.mode = 'explore'; K.phase = 'go'; });
    if (g.wall) { const w = g.wall, l = gap(from, w) || 1, r = (w.r || max(w.hw, w.hd)) + 1.4; g.stand = { x: w.x + (from.x - w.x) / l * r, z: w.z + (from.z - w.z) / l * r }; const f = w.y - host.groundY(g.stand.x, g.stand.z) > 1.9 && side(w); if (f) g.stand = { x: f.x + f.nx * .3, z: f.z + f.nz * .3 }; } else { let b = null, bw = 1e9; for (let i = 0; i < 16; i++) { const a = i * PI / 8, x = g.pos.x + sin(a) * 1.05, z = g.pos.z + cos(a) * 1.05, w = gap({ x, z }, from); if (open(x, z) && w < bw) { bw = w; b = { x, z }; } } g.stand = b || { x: g.pos.x, z: g.pos.z }; }
    K.path = inCave() ? [g.stand] : duo.route(from.x, from.z, g.stand.x, g.stand.z); K.wait = false; voice('chirp', .8); say(g.wall ? 'duo.catUp' : 'duo.catGo', true);
  }
  function exploring(dt) {
    const g = K.goal, p = me(), d = gap(o, p), n = K.path[0]; if (!g || g.gone && g.gone()) return set('with'); if (d > 60) return set('gone');
    if (K.phase === 'go') {
      if (d > 11.5) { K.phase = 'wait'; K.t = 0; return; } if (K.stuck > 1 || K.lost) { K.lost = false; K.phase = 'skip'; K.t = 0; return; }
      if (n) { const last = K.path.length === 1, l = go(dt, n.x, n.z, clamp(host.speed + (9.5 - d) * .7, 1.5, 9), last ? .08 : 0); K.act = 'free'; K.see = null; if (l < (last ? .3 : 1.4)) K.path.shift(); } if (!K.path.length) arrive(g); return;
    }
    if (K.phase === 'wait') { stop(dt); face(p, dt, 4); atYou(); K.act = K.t > 2.5 ? 'sit' : 'look'; if (!K.wait && K.t > 1.2) { K.wait = true; voice('call', .8); say('duo.catWait', true); } if (d < 7.5) { K.phase = 'go'; K.t = 0; } return; }
    if (K.phase === 'skip') { stop(dt); K.act = 'look'; if (away() || K.t > 3) { show(false); if (hidden(g.stand.x, under(g.stand.x, g.stand.z), g.stand.z) || gap(p, g.stand) > 14 || K.t > 6) { put(g.stand.x, g.stand.z); show(true); arrive(g); } } return; }
    if (K.phase === 'vanish') { stop(dt); K.act = 'look'; look(K.up.in.x, g.wall.y, K.up.in.z); if (away() || K.t > 4) { show(false); const u = K.up; if (hidden(u.in.x, g.wall.y, u.in.z) || K.t > 5) { K.up = null; put(u.in.x, u.in.z, atan2(p.x - u.in.x, p.z - u.in.z), u.on); show(true); u.then(); } } return; }      // a roof without a wall: when nobody looks, it is up there
    // there: it sits and calls until you come
    stop(dt); if (K.t < 1.2 && !g.wall) { turnTo(atan2(g.pos.x - o.x, g.pos.z - o.z), dt, 5); look(g.pos.x, under(g.pos.x, g.pos.z), g.pos.z); K.act = 'look'; } else { face(p, dt, 3); atYou(); K.act = 'sit'; } if (d > 7 && K.t > (K.call || 1.5)) { K.call = K.t + 6; voice('call', 1); }
    if (!K.told && d < (g.wall ? 7.5 : 6)) { K.told = true; if (g.wall) { const s = S(), first = !s.high[g.key]; s.high[g.key] = 1; duo.whisper(t('duo.catHigh.' + g.key)); if (first) host.xp(10); host.save(); } else say('duo.catFound', true); K.t = 2; } if (K.told && K.t > 22 || !K.told && K.t > 90) set('with');
  }
  function arrive(g) {
    K.phase = 'there'; K.t = 0; K.call = 1.2; K.told = false; if (!g.wall) return; const w = g.wall, h = w.y - o.y, [x, z, nx, nz] = sideOf(w, o.x, o.z); let on = flatTop(w), e = { x: x - nx * .3, z: z - nz * .3 }; if (w.r && w.r < .8) e = { x: w.x, z: w.z };
    const then = () => { K.phase = 'there'; K.t = 0; }; if (w.perch) { const p = w.perch[0], u = along(p, o.x, o.z), [a, b] = at(p, u); on = p; e = { x: a, z: b }; } const y = on.ys ? topY(on, e.x, e.z) : w.y;
    if (h < 2.1) return leap(e.x, y, e.z, on, then); const f = side(w); if (!f || gap(o, f) > .8) { K.phase = 'vanish'; K.up = { in: e, on, then }; return; }
    K.mode = 'climb'; K.goal = g; K.up = { x: f.x + f.nx * .1, z: f.z + f.nz * .1, nx: f.nx, nz: f.nz, over: f.over, to: y, in: { x: f.x - f.nx * .35, z: f.z - f.nz * .35 }, on, then };
  }
  function climbUp(dt) { const g = K.up; ground = null; K.act = 'climb'; K.v = 1.9; turnTo(atan2(-g.nx, -g.nz), dt, 14); upWall(g, dt); if (o.y > g.to - .28) { K.up = null; K.mode = 'explore'; leap(g.in.x, g.to, g.in.z, g.on, g.then); } }

  /* ================= small gifts ================= */
  const GIFTS = { feather, shell, cork, lizard }; let thing = null;
  const skin = (c, r = .8, o = {}) => new THREE.MeshStandardMaterial({ color: c, roughness: r, ...o });
  function feather() { const g = new THREE.PlaneGeometry(.034, .15, 4, 10), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const y = p.getY(i) / .15 + .5, x = p.getX(i), w = Math.pow(sin(PI * clamp(y * .92 + .06, 0, 1)), .7); p.setXYZ(i, x * w + .012 * (y - .5) ** 2 * 4, p.getY(i), abs(x) * .35 + .014 * (y - .5) ** 2 * 4); } g.computeVertexNormals(); const m = new THREE.Mesh(g, skin('#e9e6de', .7, { side: THREE.DoubleSide })), q = new THREE.Mesh(new THREE.CylinderGeometry(.0009, .0016, .18, 5), skin('#cdbf9d')); q.position.y = -.018; m.add(q); m.rotation.x = -PI / 2 + .12; m.position.y = .012; return m; }
  function shell() { const pts = []; for (let i = 0; i <= 10; i++) { const k = i / 10; pts.push(new THREE.Vector2(.004 + .026 * sin(k * PI * .55), .012 * (1 - k) ** 1.6)); } const g = new THREE.LatheGeometry(pts, 26, -PI * .42, PI * .84), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const a = atan2(p.getX(i), p.getZ(i)), r = hypot(p.getX(i), p.getZ(i)); p.setY(i, p.getY(i) + .0022 * cos(a * 17) * r / .03); } g.computeVertexNormals(); const m = new THREE.Mesh(g, skin('#e7b9a2', .55, { side: THREE.DoubleSide })); m.position.y = .004; m.scale.setScalar(1.6); return m; }
  function cork() { const m = new THREE.Mesh(new THREE.CylinderGeometry(.0115, .0125, .042, 14), skin('#c39a68', .95)); m.rotation.z = PI / 2; m.position.y = .012; return m; }
  function lizard() {      // the wall lizard of the island, as long as a finger. Only the tail bends: that is all one sees of it anyway
    const n = 22, k = 7, P = [], I = [], C = []; for (let i = 0; i <= n; i++) { const u = i / n, z = .075 - u * .19, r = u < .12 ? .0055 + .045 * u * (.24 - u) * 4 : u < .2 ? .0072 : u < .48 ? .0072 + .0035 * sin((u - .2) / .28 * PI) : .0070 * (1 - (u - .48) / .53); for (let j = 0; j < k; j++) { const a = j / k * PI * 2, y = max(-.4, sin(a)); P.push(cos(a) * r * 1.25, .009 + y * r, z); const s = sin(a) > .5 ? 1 : .55 + .25 * sin(i * 2.3 + j); C.push(.30 * s, .46 * s, .20 * s); } } for (let i = 0; i < n; i++) for (let j = 0; j < k; j++) { const a = i * k + j, b = i * k + (j + 1) % k; I.push(a, a + k, b, b, a + k, b + k); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(C, 3)); g.setIndex(I); g.computeVertexNormals(); const m = new THREE.Mesh(g, skin('#ffffff', .6, { vertexColors: true, side: THREE.DoubleSide })), rest = P.slice(), legs = [];
    for (const [z, s] of [[.035, 1], [.035, -1], [-.005, 1], [-.005, -1]]) { const l = new THREE.Mesh(new THREE.CylinderGeometry(.0012, .0020, .024, 5).translate(0, -.012, 0), skin('#55703a')); l.position.set(s * .007, .010, z); l.rotation.z = s * 1.15; m.add(l); legs.push([l, s]); }
    m.userData.run = (tt, v) => { const p = g.attributes.position; for (let i = 0; i < p.count; i++) { const z = rest[i * 3 + 2], b = z < .03 ? (.03 - z) ** 1.3 * 3.2 : 0; p.setX(i, rest[i * 3] + sin(tt * 26 + z * 40) * b * .12 * v); } p.needsUpdate = true; legs.forEach(([l, s], i) => { l.rotation.x = sin(tt * 38 + (i === 0 || i === 3 ? 0 : PI)) * .8 * v; }); }; return m;
  }
  const kept = {};
  function drop() { if (thing && thing.phase === 'mouth') { thing.o.visible = false; thing = null; } }
  function gift() {      // one after the other, the lizard only once; later the three quiet things again
    if (host.state !== 'play') return false; const n = S().gifts, kind = n < 4 ? ['feather', 'shell', 'cork', 'lizard'][n] : one(['feather', 'shell', 'cork']); if (thing && thing.kind === kind) return false; if (thing) { thing.o.visible = false; thing = null; } set('gift', 'off'); K.gift = kind; if (ground) down(o, () => { K.mode = 'gift'; K.phase = 'off'; }); return true;
  }
  function giving(dt, tt) {
    const p = me(), d = gap(o, p); if (K.t > 26 || host.busy) { K.giftT = 45; return set('with'); }
    if (K.phase === 'off') {      // off the stage first: where it finds things is nobody's business
      if (!K.seat) { const b = back(false); if (!b) { K.giftT = 30; return set('with'); } K.seat = b; } K.act = 'free'; K.see = null; const l = go(dt, K.seat.x, K.seat.z, 4.5, .1); if (l < .3 || away() && K.t > .8 || K.t > 5) { const g = kept[K.gift] = kept[K.gift] || GIFTS[K.gift](); const box = g.parent || new THREE.Group(); if (!g.parent) { box.add(g); box.traverse(m => { m.castShadow = true; m.layers.mask = root.layers.mask | 2; }); } (inCave() ? cave : world).add(box); box.visible = true; thing = { kind: K.gift, o: box, phase: 'mouth', t: 0 }; K.phase = 'bring'; K.t = 0; K.seat = null; } return;
    }
    if (K.phase === 'bring') {
      const yaw = host.player.root.rotation.y; let b = K.seat; if (!b || moving() && K.t % .5 < dt) { b = null; for (const a of [.35, -.35, .8, -.8, 1.4, -1.4, 2.2]) { const x = p.x + sin(yaw + a) * 1.15, z = p.z + cos(yaw + a) * 1.15; if (open(x, z) && abs(host.groundY(x, z) - p.y) < .5) { b = { x, z }; break; } } K.seat = b; } if (!b) { K.giftT = 30; return set('with'); }
      K.act = 'free'; K.see = null; const l = go(dt, b.x, b.z, clamp(host.speed + 1.6, 1.8, 5), .1); if (l < .2 && !moving() && !host.sheetOpen()) { K.phase = 'lay'; K.t = 0; } return;
    }
    stop(dt); face(p, dt, 5); if (K.t < .7) { look(o.x + sin(root.rotation.y) * .3, o.y, o.z + cos(root.rotation.y) * .3); K.act = 'look'; return; }
    if (thing && thing.phase === 'mouth') { const y = root.rotation.y, x = o.x + sin(y) * .34, z = o.z + cos(y) * .34; thing.phase = 'ground'; thing.t = 0; thing.o.position.set(x, soil(x, z), z); thing.o.rotation.set(0, y + rnd(-.8, .8), 0); thing.way = y + PI + (chance(.5) ? 1 : -1) * rnd(.8, 1.4); const s = S(); s.gifts++; host.save(); const L = [].concat(t('duo.catGift.' + K.gift)); duo.chat(L[(s.gifts >> 2) % L.length]); voice('chirp', .8); }
    if (K.gift === 'lizard' && K.t < 3) { if (thing) look(thing.o.position.x, thing.o.position.y, thing.o.position.z); K.act = K.t > 1.3 && K.t < 2.2 ? 'pounce' : 'look'; } else { atYou(); K.act = 'sit'; } if (K.t > 6 || moving() && K.t > 1.5) { set('with'); K.still = 2; }
  }
  function things(dt, tt) {
    if (!thing) return; const g = thing.o, f = kept[thing.kind]; thing.t += dt; if (g.parent !== (inCave() ? cave : world)) { g.visible = false; thing = null; return; }
    if (thing.phase === 'mouth') { cat.head(V); const y = root.rotation.y; g.position.set(V.x + sin(y) * .055, V.y - .045, V.z + cos(y) * .055); g.rotation.set(0, y + (thing.kind === 'lizard' ? PI / 2 : .9), 0); if (f.userData.run) f.userData.run(tt, .5); return; }
    if (thing.kind === 'lizard') { const T = thing.t, on = T > 1.15; if (f.userData.run) f.userData.run(tt, on ? 1 : .12); if (on) { const a = thing.way + sin(T * 5) * .7, x = g.position.x + sin(a) * 2.1 * dt, z = g.position.z + cos(a) * 2.1 * dt; if (open(x, z, .02)) { g.position.set(x, soil(x, z), z); g.rotation.y = a; } else thing.way += 1.3; if (T > 5.5) { g.visible = false; thing = null; } } return; }
    if (thing.t > 20 && (gap(me(), g.position) > 14 || hidden(g.position.x, g.position.y, g.position.z) && thing.t > 60)) { g.visible = false; thing = null; }
  }

  /* ================= the two of them ================= */
  // duo.guest(step): for a small scene this file says what the dog does. step returns true while he sits
  let act = null; const endScene = () => { if (act) { act = null; duo.free(); } };
  const SCENES = {
    // they touch noses, as they do every morning, and both deny it
    noses: { dog: () => { atHim(); return K.phase !== 'go' && K.t > 2.6; }, run(dt, d) {
      const y = d.rotation.y, at = l => ({ x: d.position.x + sin(y) * l, z: d.position.z + cos(y) * l });
      if (K.phase === 'go') {      // not between your feet: a place in front of him with room around it. He turns to whoever comes
        if (K.yaw === null) { const a = atan2(o.x - d.position.x, o.z - d.position.z), room = e => { const x = d.position.x + sin(a + e) * 1.05, z = d.position.z + cos(a + e) * 1.05; return open(x, z, .25) && gap({ x, z }, me()) > .75; }; const e = [0, .6, -.6, 1.2, -1.2, 1.8, -1.8, 2.6].find(room); if (e === undefined) return set('with'); K.yaw = a + e; }
        K.act = 'free'; atDog(); const x = d.position.x + sin(K.yaw) * 1.25, z = d.position.z + cos(K.yaw) * 1.25, l = go(dt, x, z, 1.5, .06); if (l < .12 || K.t > 6) { K.phase = 'do'; K.t = 0; } return;
      }
      stop(dt); face(d.position, dt, 6); const near = K.t < 2.6; host.dog.pose = near ? 'sniff' : null; K.act = near ? 'free' : 'groom'; if (!near) { K.see = null; if (K.t > 6) set('with'); return; }
      const n = host.dog.mouth(nose); look(n.x, n.y, n.z); const q = at(clamp(hypot(n.x - d.position.x, n.z - d.position.z) + .56, .6, 1.5)), l = gap(q, o); if (l > .02) { const k = min(1, dt * .4 / l); o.x = mix(o.x, q.x, k); o.z = mix(o.z, q.z, k); K.v = .3; } if (K.t > .9) line('noses');
    } },
    // his warm place in the sand is taken before he has quite left it
    place: { dog(dt) { const g = act.move; if (K.phase === 'go') { atHim(); return true; } if (!g) return true; const l = duo.walk(dt, g.x, g.z, 1.6, .1); if (l < .2) { atHim(); return true; } return false; }, run(dt, d) { const s = act.spot = act.spot || { x: d.position.x, z: d.position.z }; if (K.phase === 'go') { K.act = 'free'; atDog(); const l = go(dt, s.x, s.z, 1.7, .62); if (l < .75 || K.t > 6) { const a = atan2(s.x - o.x, s.z - o.z); for (const e of [1.2, -1.2, .4, -.4, 2]) { const x = s.x + sin(a + e) * .95, z = s.z + cos(a + e) * .95; if (open(x, z, .28)) { act.move = { x, z }; break; } } K.phase = 'take'; K.t = 0; } return; } if (K.phase === 'take') { K.act = K.t < .7 ? 'look' : 'free'; if (K.t < .7) { stop(dt); return; } const l = go(dt, s.x, s.z, 1, .05); if (l < .1 || K.t > 5) { K.phase = 'do'; K.t = 0; K.yaw = root.rotation.y + 1; line('place'); } return; } stop(dt); turnTo(K.yaw, dt, 3); K.see = null; K.act = K.t < 1.4 ? 'sit' : 'lie'; if (K.t > 9) set('with'); } },
    // he brings the ball. It is looked at the way one looks at a bill
    ball: { when: () => host.F().free, dog(dt) { const b = duo.ball, d = dog(); if (K.phase === 'go') { if (!b.parent) world.add(b); b.visible = true; const a = atan2(d.position.x - o.x, d.position.z - o.z), l = duo.walk(dt, o.x + sin(a) * .85, o.z + cos(a) * .85, 1.8, .1); host.dog.mouth(b.position); if (l < .25 || K.t > 7) { K.phase = 'drop'; K.t = 0; act.y = b.position.y; } return false; } const g = soil(b.position.x, b.position.z) + .058; act.vy = (act.vy || 0) - 9.8 * dt; b.position.y += act.vy * dt; if (b.position.y < g) { b.position.y = g; act.vy *= -.35; } atHim(); return true; }, run(dt) { stop(dt); const b = duo.ball.position; if (K.phase === 'go') { K.act = 'sit'; atDog(); face(dog().position, dt, 3); return; } if (K.t < 3) { look(b.x, b.y, b.z); K.act = 'sit'; if (K.t > .8) line('ball'); return; } if (K.yaw === null) K.yaw = root.rotation.y + PI; turnTo(K.yaw, dt, 3.4); K.see = null; K.act = K.t < 4.2 ? 'free' : K.t < 8 ? 'groom' : 'lie'; if (K.t > 10) set('with'); } },
    // close against his side, and only because he is so warm
    sleep: { still: 26, dog: () => true, run(dt, d) { const y = d.rotation.y; if (!act.side) { const p = me(); act.side = (p.x - d.position.x) * cos(y) - (p.z - d.position.z) * sin(y) > 0 ? -1 : 1; } const x = d.position.x + cos(y) * .27 * act.side - sin(y) * .12, z = d.position.z - sin(y) * .27 * act.side - cos(y) * .12; if (K.phase === 'go') { K.act = 'free'; const l = go(dt, x, z, 1.2, .05); if (l < .12 || K.t > 7) { K.phase = 'do'; K.t = 0; } return; } stop(dt); K.see = null; o.x = mix(o.x, x, min(1, dt * 3)); o.z = mix(o.z, z, min(1, dt * 3)); turnTo(y + PI + .25 * act.side, dt, 2.4); K.act = K.t < 1.2 ? 'sit' : 'lie'; if (K.t > 2.5) line('sleep'); if (K.t > 40) set('with'); } },
    // his tail lives a life of its own. Somebody has to keep an eye on it
    tail: { dog: () => { if (K.phase === 'after') { atHim(); } return true; }, run(dt, d) { const y = d.rotation.y, x = d.position.x - sin(y) * 1.15, z = d.position.z - cos(y) * 1.15, T = { x: d.position.x - sin(y) * .42, z: d.position.z - cos(y) * .42 }; look(T.x, d.position.y + .1, T.z); if (K.phase === 'go') { K.act = 'free'; const l = go(dt, x, z, gap(o, { x, z }) > 1.5 ? 2 : .7, .06); if (l < .14 || K.t > 8) { K.phase = 'aim'; K.t = 0; } return; } if (K.phase === 'aim') { stop(dt); face(T, dt, 5); K.act = K.t < 1.3 ? 'look' : 'pounce'; if (K.t > 1.75) { const a = root.rotation.y, k = dt * 1.5; if (gap(o, T) > .42) { o.x += sin(a) * k; o.z += cos(a) * k; } } if (K.t > 2.3) { K.phase = 'after'; K.t = 0; K.yaw = root.rotation.y + 2.4; line('tail'); } return; } stop(dt); turnTo(K.yaw, dt, 5); K.see = null; K.act = K.t < .6 ? 'free' : 'groom'; if (K.t > 6) set('with'); } }
  };
  const nose = new THREE.Vector3();
  const atHim = () => { const d = dog(), dt = 1 / 30; duo.turn(d, dt, atan2(o.x - d.position.x, o.z - d.position.z), 3); };
  const line = k => { if (act && !act.said) { act.said = true; told('two.' + k); } };
  function scene(kind) {
    if (!duo.idle && !kind || gap(dog().position, me()) > 6 || ground) { K.sceneT = 8; return false; } const s = S(), L = Object.keys(SCENES).filter(k => (!SCENES[k].when || SCENES[k].when()) && K.still > (SCENES[k].still || 0) && k !== K.lastScene && (!inCave() || k !== 'ball')), known = L.filter(k => s.said['two.' + k]), fresh = L.filter(k => !known.includes(k)), k = kind || one(fresh.length && duo.mayChat() ? fresh : known); if (!k) { K.sceneT = 5; return false; }      // a scene comes the first time only when its line may be said, or the joke would be lost
    K.sceneT = rnd(38, 70); K.lastScene = k; const still = K.still; set('scene', 'go'); K.still = still; K.yaw = null; act = { k }; duo.guest(dt => act ? SCENES[k].dog(dt) : false); return true;
  }
  function playing(dt) { if (!act || duo.mode !== 'led' || moving() || host.sheetOpen() && K.t > .5) return set('with'); K.still += dt; SCENES[act.k].run(dt, dog()); }

  /* ================= what is said, and when ================= */
  function voice(kind, vol = 1) { const d = camera.position.distanceTo(o); if (d < 40) { V.copy(o).project(camera); host.AUDIO.meow(kind, vol * clamp(1.15 - d / 34, .12, 1), V.z < 1 ? V.x * .7 : 0); } }
  const say = (key, now) => { if (now || duo.quiet) duo.whisper(duo.pickLine(key)); };
  // lines that are only said once in a game; a scene that comes again plays without words. When a line may come, the clock for small talk in duo.js knows
  function told(key) { const s = S(); if (s.said[key] || !duo.mayChat() || act && !act.said || host.sheetOpen() || host.staged()) return false; const v = t('duo.cat1.' + key); if (!v || typeof v !== 'string') return false; s.said[key] = 1; duo.chat(v); return true; }      // kept with the next save of the game, a few seconds later; while a scene with the dog runs, only its own line
  const near = (id, r) => { const s = host.spots.find(q => q.id === id); return !!s && !inCave() && gap(s.pos, me()) < r; }, F = k => !!host.F()[k];
  // where you are, and since when. A place found only a moment ago has its own message and plenty to look at: the line about it keeps for the second visit, unless you stay and it has been quiet for long
  const at_ = k => K.here === k && (!K.fresh || K.hereT > 14 && duo.mayChat(150));
  function whereabouts() { const s = host.S(), k = host.place(); if (K.game !== s) { K.game = s; K.known = { ...s.disc }; K.here = ''; } if (k !== K.here) { K.here = k; K.hereT = 0; K.fresh = !K.known[k]; K.known[k] = 1; } }
  // [line, when]. The first one that fits is said
  const LINES = [
    ['cat0', () => near('cat0', 5)], ['cat1', () => near('cat1', 5)], ['cat2', () => near('cat2', 5)], ['goat', () => near('goat', 7) && (F('goat') || F('goatJoke')) && !!K.seat && !!K.seat.sat && !!K.seat.goat],
    ['landed', () => inCave() && F('atSea')], ['dark', () => inCave() && !F('lit')], ['lizard', () => inCave() && F('open')],
    ...['ruins', 'spring', 'orchard', 'bar', 'village', 'quarry', 'cove', 'tower', 'path'].map(k => [k, () => at_(k)]),
    ['swim', () => K.wasSwimming && K.mode === 'with' && gap(o, me()) < 5], ['roof', () => K.mode === 'roof' && K.t > 1.5], ['wall', () => K.mode === 'with' && ground && K.t > 2], ['storm', () => ENV.storm > .4 && !inCave() && !!K.seat && !!K.seat.sat && !!K.seat.pal && gap(dog().position, o) < .95], ['rain', () => ENV.rain > .35 && !inCave()], ['night', () => ENV.night > .75 && !inCave()],
    ['sail', () => host.has('oar') === false && F('lanternGiven') && near('tomeu', 6)], ['chart', () => host.has('chart') && !inCave()]
  ];
  function story(dt) {
    if (host.swims) K.wasSwimming = true; K.hereT = (K.hereT || 0) + dt; if ((K.sayT -= dt) > 0) return; K.sayT = 1; whereabouts(); if (!free() || !duo.mayChat() || !root.visible || duo.mode === 'pet' || duo.mode === 'cat' || K.mode === 'explore' || K.mode === 'gift' || host.busy && K.mode !== 'roof') return; const s = S();
    if (!s.met) return; if (gap(o, me()) > 9 || !inView()) return; for (const [k, when] of LINES) if (!s.said[k] && when() && told(k)) { if (/^cat\d$/.test(k)) voice(chance(.5) ? 'say' : 'chirp', .7); return; }
  }
  // the first time in this game: out of the grass, as if no time at all had passed
  function greet(dt) {
    const s = S(); if (s.met) return; if (K.enter === false && K.greet === undefined) { K.enter = true; K.old = F('metTomeu') || (host.S().xp || 0) > 20 || inCave(); if (K.mode === 'with') set('gone'); }
    if (K.greet > 0 && free() && duo.rest > 1 && (K.greet -= dt) <= 0) { s.met = 1; duo.chat(t(K.old ? 'duo.catBack' : 'duo.catFirst')); voice('say', .9); K.greet = undefined; host.save(); }
  }

  /* ================= during a talk ================= */
  // gfx/stage.js gives everybody a mark. The cat looks for its own: at the edge of the pictures, never between those who speak, never before a face, rather up on a wall than on the ground.
  // The views are cut: if the next one does not show its place, the cat sits somewhere else by then. That is how cats are
  const from = new THREE.Vector3(), to = new THREE.Vector3(), foot_ = new THREE.Vector3(), ahead_ = new THREE.Vector3(), right = new THREE.Vector3(), over = new THREE.Vector3(), UP = new THREE.Vector3(0, 1, 0), WEIGHT = { you: 2.4, two: 2.2, over: 1.4, dog: 1, tail: .6, close: .5, face: .5 };
  const spot_ = (st, out, p, up) => { const s = sin(st.set.yaw), c = cos(st.set.yaw), b = K.base; return out.set(b.x + p[0] * c + p[2] * s, b.y + p[1] + up, b.z - p[0] * s + p[2] * c); };
  function views(st) {
    const L = tall() ? st.set.p : st.set.w, zw = tall() ? innerWidth : innerWidth * .58, zh = tall() ? innerHeight * .6 : innerHeight; return Object.keys(L).filter(k => L[k] && L[k].from).map(k => {
      const v = L[k], up = st.up[v.on] || 0; spot_(st, from, v.from, up); spot_(st, to, v.to, up); const far = from.distanceTo(to), high = max(v.fit[1], v.fit[0] * zh / zw) / 2 / far; ahead_.subVectors(to, from).normalize(); right.crossVectors(ahead_, UP).normalize(); over.crossVectors(right, ahead_);
      return { k, w: WEIGHT[k] || 0, from: from.clone(), f: ahead_.clone(), r: right.clone(), u: over.clone(), high, wide: high * zw / zh }; });      // on wide screens the text fades in at the right edge
  }
  const clear = (a, x, y, z) => { if (!inCave()) for (let i = 1; i < 14; i++) { const k = i / 14; if (inSolid(mix(a.x, x, k), mix(a.y, y, k), mix(a.z, z, k), .02)) return false; } return true; };      // nothing solid between the camera and a place
  const inWay = (a, x, z, q, r, y = 0, h = 9) => { const dx = x - a.x, dz = z - a.z, k = clamp(((q.x - a.x) * dx + (q.z - a.z) * dz) / (dx * dx + dz * dz || 1), 0, 1); return k < .97 && hypot(a.x + dx * k - q.x, a.z + dz * k - q.z) < r && (h > 8 || mix(a.y, y, k) < h); };      // h: how high it is, one may look over it
  // all places around with what the views would show of them. The tops of walls come from measure(), so they get more while the talk goes on
  function marks(st) {
    const big = !!st.set.eye, b = K.base, p = me(), d = dog().position, L = views(st), heads = [{ x: b.x, y: b.y + (big ? 1.95 : 1.55), z: b.z }, { x: p.x, y: p.y + 1.6, z: p.z }], list = [];
    const rate = (x, y, z, on) => {
      if (hypot(x - b.x, z - b.z) < (big ? 1.75 : .62) || hypot(x - p.x, z - p.z) < .6 || !on && hypot(x - d.x, z - d.z) < .5 || inWay(b, p.x, p.z, { x, z }, .5)) return; const by = {}, no = {}; let w = 0;      // by: what a view would have of this place, no: in this view it would be in the way
      for (const v of L) {
        const mid = foot_.set(x, y + .22, z).sub(v.from), l = mid.dot(v.f), far = mid.length(); if (far < .8) { no[v.k] = true; continue; } if (l <= .2) continue; const X = mid.dot(v.r) / l / v.wide, Y = mid.dot(v.u) / l / v.high, size = 1 / v.high / l;
        for (const h of heads) { ahead_.set(h.x, h.y, h.z).sub(v.from); const hl = ahead_.length(); if (far < hl + .3 && ahead_.normalize().multiplyScalar(far).distanceTo(mid) < .12 + .18 * min(1, far / hl)) no[v.k] = true; }      // it would sit before a face
        for (const q of [b, p]) if (inWay(v.from, q.x, q.z, { x, z }, .2, q.y + 1.15, y + .42)) no[v.k] = true;      // or before somebody's chest
        if (no[v.k] || !v.w || abs(X) + .11 / v.wide / l > (X > 0 && !tall() ? .86 : .97) || Y + .27 * size > .97 || Y - .2 * size < (on ? -1.3 : -1) || inWay(v.from, x, z, b, big ? .9 : .4) || inWay(v.from, x, z, p, .4) || !on && inWay(v.from, x, z, d, .34, y + .2, d.y + .8)) continue;      // not behind an arm either
        w += v.w * (by[v.k] = .25 + min(1, .5 * size) * 1.3);
      }
      if (w) list.push({ x, y, z, on, by, no, w: w + (on ? .9 : 0) - .06 * hypot(x - p.x, z - p.z) });
    };
    if (!inCave()) for (const s of SOLIDS) { if (hypot(s.x - b.x, s.z - b.z) > 7 + (s.r || max(s.hw, s.hd)) || s.from !== undefined) continue; askTop(s); const e = (s.r || max(s.hw, s.hd)) - .12; for (const q of s.perch || (s.top && e > .1 ? [{ a: -e, b: e, y: s.y, s, axis: axis(s) }] : [])) for (let u = q.a + .1; u <= q.b - .08; u += .22) { const [x, z] = at(q, u), y = topY(q, x, z), h = y - host.groundY(x, z); if (h > .12 && h < 1.7) rate(x, y, z, q); } }
    for (let i = -14; i <= 14; i++) for (let j = -6; j <= 30; j++) { spot_(st, to, [i * .28, 0, j * .28], 0); const { x, z } = to, y = host.groundY(x, z); if (abs(y - b.y) < .4 + .15 * abs(j * .28)) rate(x, y, z, null); }      // far behind the player the ground may rise
    return { L, list };
  }
  // the best place for a view (none: for all of them); not: a view in which it must not be in the way
  function markFor(st, k, not) {
    const { L, list } = marks(st), v = L.find(q => q.k === k), was = K.mark, value = q => q.w + (v ? (q.by[k] || -9) * 4 : 0) + (was && hypot(q.x - was.x, q.z - was.z) < .1 ? .5 : 0); list.sort((a, b) => value(b) - value(a)); let n = 0;
    for (const q of list) { if (v && !q.by[k] || ++n > 90) break; if (q.no[not]) continue; if (!q.on && (!open(q.x, q.z, .17) || taken(q.x, q.z) && !q.by.dog)) continue; if (v && !q.on && !clear(v.from, q.x, q.y + .04, q.z)) continue; const ok = L.filter(v => q.by[v.k]).filter(v => clear(v.from, q.x, q.y + .2, q.z) || (q.by[v.k] = 0) > 0); if (v ? q.by[k] : ok.length) return q; } return null;
  }
  function sitAt(st, m, k) {
    K.mark = m; K.markT = 0; const p = me(), v = views(st).find(q => q.k === (m.by[k] ? k : 'two')), a = atan2((K.base.x + p.x) / 2 - m.x, (K.base.z + p.z) / 2 - m.z), c = v ? atan2(v.from.x - m.x, v.from.z - m.z) : a;
    K.act = 'sit'; put(m.x, m.z, c + clamp(wrap(a - c), -1.05, 1.05), m.on); show(true); K.play = 'sit'; K.playT = rnd(4, 7); K.who = one(['them', 'you']);      // turned half to them, half to the camera
  }
  // a new view, before one sees it (main.js)
  function cut() {
    const talk = host.talk(); if (K.mode !== 'mark' || !talk || talk.name === 'insert') return; const st = talk.state, k = st.name; const bad = K.mark && K.mark.no[k]; if (!bad && (K.mark && (K.mark.by[k] || K.markT < 1.2) || !WEIGHT[k])) return;
    const m = WEIGHT[k] && markFor(st, k) || bad && markFor(st, null, k);
    if (m) { sitAt(st, m, k); cat.act = 'sit'; cat.v = 0; cat.update(.001, host.time()); } else if (bad) { K.mark = null; show(false); }
  }
  function listen(talk, dt, tt) {
    const st = talk.state, id = talk.id + tall(); if (!st.n) return; if (K.mode !== 'mark' || K.markId !== id) {
      if (K.mode !== 'mark') { set('mark'); K.mark = null; } K.markId = id; K.base = K.base || new THREE.Vector3(); st.n.root.getWorldPosition(K.base); const byHim = (a, b) => gap(a.s, K.base) - gap(b.s, K.base); jobs.sort(byHim); for (let i = 0; i < 40 && jobs.length && gap(jobs[0].s, K.base) < 1.5; i++) measure();      // what is left of prepare(), mostly nothing
      const m = markFor(st, 'two') || markFor(st); jobs.sort(byHim); if (m) sitAt(st, m, st.name); else { K.mark = null; show(false); }      // no free place: only then it is not to be seen
    }
    for (let i = 0; i < 3 && jobs.length; i++) measure(); K.shot = talk.name; if (!K.mark) return; K.markT += dt; K.v = 0; if ((K.playT -= dt) < 0) { K.play = K.play === 'sit' ? one(['groom', 'look', 'sit']) : 'sit'; K.playT = K.play === 'sit' ? rnd(6, 11) : K.play === 'groom' ? rnd(5, 7) : 3; K.who = one(['them', 'you', 'dog', 'out']); }
    K.act = K.play; if (K.play === 'groom') K.see = null; else if (K.who === 'you') atYou(); else if (K.who === 'dog') atDog(); else if (K.who === 'out') look(o.x + sin(root.rotation.y + .9) * 9, o.y + 1.4, o.z + cos(root.rotation.y + .9) * 9); else look(K.base.x, K.base.y + (st.set.eye ? 1.9 : 1.5), K.base.z);
    o.y = under(o.x, o.z); K.soil = null; feed(dt, tt, 0);
  }
  // the talk is over: it goes on from where it sat
  function heard() { const g = ground; set('with'); if (!K.mark) return beside(); K.still = 1; K.seat = g ? null : { x: o.x, z: o.z }; K.play = 'sit'; K.playT = rnd(2, 4); K.yaw = null; K.who = 'you'; }

  /* ================= every frame ================= */
  // on a slow device one picture is a long step: the paws get it in short ones, along the way since the last picture
  function steps(c, dt, tt, m = {}) {
    const n = Math.ceil(dt / .033) || 1, p = c.root.position, x = p.x, y = p.y, z = p.z, q = m.trace || p.clone();
    for (let i = 1; i <= n; i++) { const k = i / n; if (n > 1) p.set(mix(q.x, x, k), mix(q.y, y, k), mix(q.z, z, k)); c.update(dt / n, tt - dt + dt * k); } p.set(x, y, z); (m.trace = q).copy(p);
  }
  function feed(dt, tt, v = K.v) {
    K.wet = clamp(K.wet + dt * (ENV.rain > .1 && !inCave() && !host.sheltered(o.x, o.z) && (ENV.rain <= .25 || !covered(o)) ? ENV.rain / 14 : -1 / 25), 0, 1);
    const far = K.at ? hypot(o.x - K.at.x, o.z - K.at.z) : 0; if (dt > 0) v = K.at && far < .5 && K.mode !== 'climb' ? min(far / dt, 11) : v; (K.at = K.at || o.clone()).copy(o);      // the legs get the speed the cat really has, or they run on the spot when it arrives
    cat.act = K.act; cat.low = K.low; cat.v = v; cat.turnRate = dt > 0 ? wrap(root.rotation.y - (K.was ?? root.rotation.y)) / dt : 0; K.was = root.rotation.y; cat.lookAt = K.see; cat.wet = K.wet; steps(cat, dt, tt, K);
  }
  function update(dt, tt) { if (K.broken) return; const p = me(); K.push = hypot(p.x - K.px, p.z - K.pz) > .2 * dt ? 0 : K.push + dt; K.px = p.x; K.pz = p.z; try { live(dt, tt); } catch (e) { if (++K.faults > 3) { K.broken = true; root.visible = false; } console.error('the cat stays at home:', e); } }      // whatever goes wrong with the cat, the game goes on
  const seenAt = [0, 0, 0];
  // near somebody one can talk to: what stands around him is measured before the talk begins, so the cat has its place on Pepa's counter from the first picture on
  function prepare() { K.meets = false; if (!inCave()) for (const q of host.spots) if (['tomeu', 'pepa', 'bruno'].includes(q.id) && gap(q.pos, me()) < 10) { K.meets = true; for (const s of SOLIDS) if (gap(s, q.pos) < 2.5) askTop(s); } }
  function live(dt, tt) {
    ENV.cat = null;
    const s = host.active; if (root.parent !== s) { if (K.masks) ashore(); s.add(root); } K.t += dt; if (jobs.length && ((K.odd = !K.odd) || K.meets)) measure(); things(dt, tt); if ((K.nearT = (K.nearT || 0) - dt) < 0) { K.nearT = .7; prepare(); }
    const talk = host.talk(); if (talk && S().met) return listen(talk, dt, tt);      // a talk with its own pictures: the cat has a place in them, like the dog
    if (host.filmed() || host.staged() && !S().met) { if (K.mode !== 'staged') set('staged'); show(false); return; }      // a film has the picture
    if (K.mode === 'staged') S().met ? beside() : set('gone'); if (K.mode === 'mark') heard();
    greet(dt); if (host.swims && !['shore', 'gone', 'jump'].includes(K.mode)) { if (ground) down(o); else set('shore'); }
    K.low = 0; if (!climbing(dt)) { if (K.mode === 'with') { if (ground) onWall(dt); else follow(dt); } else if (K.mode === 'roof') onRoof(dt); else if (K.mode === 'jump') jumping(dt); else if (K.mode === 'climb') K.up ? climbUp(dt) : climb(dt); else if (K.mode === 'gone') gone(dt); else if (K.mode === 'shore') shore(dt); else if (K.mode === 'pet') called(dt); else if (K.mode === 'explore') exploring(dt); else if (K.mode === 'gift') giving(dt, tt); else if (K.mode === 'scene') playing(dt); else if (K.mode === 'drink') drinking(dt); else set('with'); } else if (K.mode === 'jump') jumping(dt); else if (K.mode === 'climb') K.up ? climbUp(dt) : climb(dt);
    if ((K.giftT -= dt) < 0) { K.giftT = 12; if (K.mode === 'with' && !ground && ENV.rain < .1 && S().met && free() && !host.busy && duo.idle && duo.mayChat() && K.still > 2 && gap(o, me()) < 8 && gift()) K.giftT = rnd(370, 560); } story(dt);
    if (root.visible && !inCave()) { seenAt[0] = o.x; seenAt[1] = o.y; seenAt[2] = o.z; ENV.cat = seenAt; }      // whoever sits in the village sees it
    if (!root.visible) return; const soft = K.mode !== 'jump' && K.mode !== 'climb'; if (soft) { const y = under(o.x, o.z), l = K.soil ? hypot(o.x - K.soil.x, o.z - K.soil.z) * 1.3 + .004 : 0, up = K.soil && K.soil.g === ground ? clamp(y - K.soil.y, -l, l) : 0, d = o.y + up - y; o.y = y + (abs(d) > 1.5 ? 0 : clamp(d * Math.exp(-dt * 16), -.07, .3)); K.soil = { x: o.x, y, z: o.z, g: ground }; } else K.soil = null;      // it goes along with a slope exactly; only steps and edges are smoothed
    feed(dt, tt);
  }
  every((dt, tt) => { try { sea(dt, tt); } catch (e) { /* the crossing goes on without the cat */ } });
  // after every journey: beside you again. Before it has met you in this game it comes out of the grass by itself
  function reset() { if (K.masks) ashore(); (host.active || world).add(root); if (thing) { thing.o.visible = false; thing = null; } if (K.mode === 'scene') act = null; K.on = null; set('with'); K.wall = null; K.climbT = 0; K.greet = undefined; K.enter = false; K.off = null; K.wasSwimming = false; if (S().met) beside(); else { set('gone'); show(false); } }

  /* ================= title, sheet and ending ================= */
  // the pictures on the beach have a cat of their own, as they have their own pair. group: the pair; pivot: the middle it turns around
  function sitter(group, pivot) {
    let c = null; try { c = make({ camera, lamp: host.lamp }); } catch (e) { c = null; } if (!c) return null; const r = c.root; group.add(r); let mode = '', k = 0; const see = new THREE.Vector3();
    return { cat: c, set(m) { mode = m; k = 0; if (!m) return; const [x, z, yaw] = m === 'end' ? [-.85, .6, .5] : [.44, .30, -.30];      // at the fire on the free side of the dog: before the hearth stones a black cat is one stone more
      r.position.set(x - pivot.x, 0, z - pivot.z); r.rotation.y = yaw; r.visible = true; },
      update(dt, tt, { petting, seen }) {
        k += dt; const a = k % 31; c.act = mode === 'end' ? a < 12 ? 'sit' : 'lie' : petting || a > 21 && a < 27 ? 'groom' : 'sit'; r.getWorldPosition(V); r.position.y += seenY(V.x, V.z) - V.y; group.updateMatrixWorld(true);
        c.lookAt = c.act !== 'sit' ? null : seen || a < 8 || a > 15 && a < 20 ? see.copy(camera.position) : see.set(V.x + (mode === 'end' ? 3 : 5), V.y + (mode === 'end' ? .9 : 1.6), V.z + (mode === 'end' ? 5 : 4)); c.v = 0; c.turnRate = 0; c.air = 0; c.wet = 0; steps(c, dt, tt); } };
  }
  return { cat, root, box, state: K, cut, update, reset, sitter, pet, explore, gift, scene, drink, at: o, stage(on) { root.visible = !on && !['gone', 'staged'].includes(K.mode); }, get touchable() { return root.visible && !['gone', 'staged', 'mark', 'boat', 'pet'].includes(K.mode); }, get low() { return root.visible && !ground && root.parent === host.active; }, get mode() { return K.mode; }, get ground() { return ground; }, hold(menu) { if (K.mode !== 'with' || ground) return; if (!menu || inView()) { K.seat = { x: o.x, z: o.z }; K.play = 'sit'; K.playT = max(K.playT, 1); } else { K.still = 1; K.seat = seat(feet()); if (K.seat) { K.play = 'come'; K.playT = 5; } } }, get seen() { return inView(); }, perch, askTop, HIGH, LINES: LINES.map(l => l[0]), SCENES: Object.keys(SCENES), GIFTS: Object.keys(GIFTS) };
}
