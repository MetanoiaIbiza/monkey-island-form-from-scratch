/* Jumping, climbing, swimming: everything in which the player leaves the ground.
   main.js asks update() before it walks. As long as it answers false the player simply walks and nothing here takes part.
     ground   main.js walks                             air    jump and fall
     roof     walking on something with a flat top      hang   at a ledge            climb  on a wall or a cliff
     move     a short fixed way: vault, up, hop         swim   in the sea
   The figure plays the clips of the same names (sources/hero/poses/moves). Without them it still moves, only less nicely. */
import { topAt, within, sideOf, wallsAt, pushOut, onDeck, inSolid } from './gfx/solid.js';
import { H, inlet, lerp } from './gfx/terrain.js';

const { hypot, atan2, sin, cos, min, max, abs, sign, PI, sqrt } = Math, clamp = (v, a, b) => max(a, min(b, v)), turn = a => atan2(sin(a), cos(a)), smooth = u => { u = clamp(u, 0, 1); return u * u * (3 - 2 * u); };
const G = 12.5, UP = 5.7, REACH = 2.08, OFF = .34, WIDE = .36, SEA = -1.3, BODY = [.3, 1, 1.6];      // gravity and jump (1.3 m high), hands above the feet, distance to a wall, water above the feet of a swimmer, knee, hip and head of a climber
export function createParkour(host) {
  const P = { mode: 'ground', clip: null, tilt: 0, on: null, wall: null, vx: 0, vy: 0, vz: 0, t: 0, peak: 0, want: 0, low: 0, below: { x: 0, y: 0, z: 0 }, safe: null, can: '', used: {}, no: 0, v: 0, rate: 1, wade: false, get busy() { return P.mode !== 'ground'; } };
  const pos = () => host.player.root.position, rot = () => host.player.root.rotation, world = () => host.world;
  const _p = { x: 0, z: 0 }, box = (x, z) => { _p.x = x; _p.z = z; return _p; };
  const free = (x, z, y, but = null, r = .28) => !pushOut(box(x, z), r, y, but);
  // the floor at a place, seen from the height y
  function floor(x, z, y) { const g = !world() ? .5 : deep(x, z) ? H(x, z) : host.groundY(x, z), s = world() && topAt(x, z, y + .35, .02); return s && s.y > g ? { y: s.y, s } : { y: g, s: null }; }
  const slope = (x, z, e = .5) => { const gx = (H(x + e, z) - H(x - e, z)) / (2 * e), gz = (H(x, z + e) - H(x, z - e)) / (2 * e); return [gx, gz, hypot(gx, gz)]; };
  // rock one can climb: steep, and neither in the quarry nor in the cove, where cut stone and boulders stand in front of the slope
  const rock = (x, z) => world() && !onDeck(x, z) && x > -299 && x < 149 && z > -44 && z < 90 && !(x < -236 && z > 2) && inlet(x, z) > 3.2;
  const deep = (x, z) => H(x, z) < -.3 && !onDeck(x, z);
  const set = (mode, clip, o = {}) => { P.mode = mode; P.t = 0; P.no++; P.wade = false; P.skip = 0; P.clip = clip; P.rate = 1; if (mode !== 'climb' && mode !== 'hang') P.wall = null; if (mode !== 'roof') P.on = null; Object.assign(P, o); };
  const face = (a, dt, k = 12) => { const d = turn(a - rot().y); rot().y += d * min(1, dt * k); };

  /* ---------- the beginnings ---------- */
  function jump(dx, dz, speed) {
    const p = pos(), dir = speed > .3 ? [dx, dz] : [sin(rot().y), cos(rot().y)]; let v = speed; const here = p.y; if (P.mode === 'ground') host.kick(p.x, p.z, .35 + .06 * min(speed, 6), dir[0], dir[1]);
    // is there straw below? then the leap goes right into it
    const heap = world() && (host.heaps || []).find(h => { const a = h.x - p.x, b = h.z - p.z, l = hypot(a, b); return here - h.y > 3 && l < 13 && l > .8 && (a * dir[0] + b * dir[1]) / l > .72; }); let vy = UP;
    if (heap) { const a = heap.x - p.x, b = heap.z - p.z, l = hypot(a, b), T = (vy + sqrt(vy * vy + 2 * G * (here - heap.y - .6))) / G; if (l / T < 9.5) { dir[0] = a / l; dir[1] = b / l; v = l / T; } }
    set('air', 'jump', { vx: dir[0] * v, vz: dir[1] * v, vy, peak: here, from: here, heap: heap || null, jumped: true }); P.dive = !!heap || fallsInto(p, dir, v, vy) > 4.5; if (P.dive) P.clip = 'dive';
    if (v > .3) rot().y = atan2(dir[0], dir[1]); P.used.jump = 1; host.sound('jump');
  }
  // how deep a leap ends in the sea; 0 when it ends on land
  function fallsInto(p, dir, v, vy) { if (!world()) return 0; let x = p.x, z = p.z, y = p.y; for (let i = 0; i < 90; i++) { x += dir[0] * v * .05; z += dir[1] * v * .05; vy -= G * .05; y += vy * .05; const s = topAt(x, z, y + .3); if (s && s.y > y) return 0; if (y < max(H(x, z), -.4)) return H(x, z) < -1.3 ? p.y : 0; } return 0; }
  const fall = (vx, vz, vy = 0) => set('air', 'fall', { vx, vz, vy, peak: pos().y, from: pos().y, heap: null, dive: false, jumped: false });
  // along a wall the ground can rise until the feet touch it: then one stands
  function hangAt(s, x, z, quick) { const [bx, bz, nx, nz] = sideOf(s, x, z), p = pos(); set('hang', 'hang', { wall: s, n: [nx, nz], push: 0, snap: quick ? 1 : 0 }); P.goal = [bx + nx * OFF, s.y - REACH, bz + nz * OFF]; P.used.climb = 1; host.sound('grab'); if (quick) { p.x = P.goal[0]; p.y = P.goal[1]; p.z = P.goal[2]; } }
  function climbWall(s, x, z) { const [, , nx, nz] = sideOf(s, x, z); set('climb', 'cling', { wall: s, n: [nx, nz] }); P.used.climb = 1; host.sound('grab'); }
  function climbRock(x, z) { set('climb', 'cling', { wall: null, q: { x, z } }); P.used.climb = 1; host.sound('grab'); }
  // from a to b in T seconds: up(u) and along(u) say how much of the way is made
  function way(clip, T, to, up, along, then) { const p = pos(); set('move', clip, { T, a: [p.x, p.y, p.z], b: to, up, along, then }); }
  // low: the hands reach the edge while the feet still stand. Then the clip begins where the body is that high already
  const pullUp = (s, n, low = false) => {
    const p = pos(); let to = null; for (const [a, b] of [[.8, 0], [.8, .4], [.8, -.4], [.56, 0], [.56, .5], [.56, -.5]]) { const x = p.x - n[0] * a + n[1] * b, z = p.z - n[1] * a - n[0] * b; if (within(s, x, z) && free(x, z, s.y)) { to = [x, s.y, z]; break; } }
    if (!to) { const next = wallsAt(p.x - n[0] * .6, p.z - n[1] * .6).find(w => w !== s && w.top && w.from === undefined && w.y > s.y + .3 && sideOf(w, p.x, p.z)[4] < 1.1); if (next) { P.wall = next; const q = sideOf(next, p.x, p.z); P.mode = 'climb'; P.t = 0; P.clip = 'cling'; P.n = [q[2], q[3]]; return true; } return false; } let u0 = 0; if (low) { const have = 1 - (s.y - p.y) / REACH; while (u0 < .5 && smooth(u0 / .68) < have) u0 += .01; }
    const y0 = smooth(u0 / .68), z0 = smooth((u0 - .42) / .58); way('up', .95 * (1 - u0), to, u => (smooth((u0 + u * (1 - u0)) / .68) - y0) / (1 - y0), u => (smooth((u0 + u * (1 - u0) - .42) / .58) - z0) / (1 - z0), 'roof'); P.skip = u0 * .95; P.used.climb = 1; host.sound('effort'); return true;
  };
  // in the clip the body goes .7 m forward. What is more than that is covered before the hands reach the stone
  const hop = (to, y) => { const p = pos(), l = hypot(to[0] - p.x, to[1] - p.z) || 1, more = max(0, 1 - .7 / l); way('hop', .7, [to[0], y, to[1]], u => smooth(u / .7), u => more * smooth(u / .3) + (1 - more) * u, 'land'); };

  // what stands in front of the player within `far`? { s, rise, gap }
  function ahead(dx, dz, far) {
    const p = pos(); let best = null; if (!world()) return null;
    for (let l = .3; l <= far; l += .1) for (const s of wallsAt(p.x + dx * l, p.z + dz * l)) if (s.from === undefined && s.y > p.y + .3 && within(s, p.x + dx * l, p.z + dz * l) && (!best || s.y < best.s.y)) best = { s, rise: s.y - p.y, gap: l };
    return best;
  }
  // over something low: is there room behind it?
  function over(dx, dz, a) {
    const p = pos(), h = a.rise; if (h > 1.3) return false;
    for (let l = a.gap + .4; l < a.gap + 2.3; l += .1) { const x = p.x + dx * l, z = p.z + dz * l; if (inSolid(x, p.y + h * .5, z, .3) || !free(x, z, p.y - .2)) continue; const f = floor(x, z, p.y + .3); if (abs(f.y - p.y) > 1.1 || !f.s && !host.walkable(x, z)) return false;
      way('vault', max(.45, l / 6.4), [x, f.y, z], u => u, u => u, 'run'); P.arc = max(.35, h - .15); rot().y = atan2(dx, dz); P.used.climb = 1; host.sound('effort'); return true; }
    return false;
  }
  function start(dx, dz, speed) {      // the jump button on the ground or on a roof
    const p = pos(), a = ahead(dx, dz, speed > 3 ? 1.5 : 1); if (host.held()) return false;
    if (a) {
      if (speed > 3 && over(dx, dz, a)) return true;
      if (a.s.top) { const [bx, bz, nx, nz] = sideOf(a.s, p.x, p.z), inX = bx - nx * .36, inZ = bz - nz * .36; rot().y = atan2(-nx, -nz);
        if (a.rise < 1.35 && free(inX, inZ, a.s.y)) { hop([inX, inZ], a.s.y); P.used.climb = 1; host.sound('effort'); return true; }
        if (a.rise < REACH + .12) { p.x = bx + nx * OFF; p.z = bz + nz * OFF; if (pullUp(a.s, [nx, nz], true)) return true; }
        else if (a.rise < REACH + 1.15) { hangAt(a.s, p.x, p.z); return true; }
        if (a.rise < REACH + .12) { jump(dx, dz, speed); return true; } climbWall(a.s, p.x, p.z); return true; }
      if (over(dx, dz, a)) return true;
    }
    if (rock(p.x + dx * .7, p.z + dz * .7)) { const [gx, gz, l] = slope(p.x + dx * .7, p.z + dz * .7); if (l > 1.2 && (gx * dx + gz * dz) / l > .35) { climbRock(p.x + dx * .35, p.z + dz * .35); return true; } }
    jump(dx, dz, speed); return true;
  }
  // over the edge, face to the wall
  function letDown() {
    const p = pos(), dx = sin(rot().y), dz = cos(rot().y);
    if (P.on) { const [bx, bz, nx, nz, d] = sideOf(P.on, p.x, p.z), out = -d; if (out > 1.1) return false; const low = floor(bx + nx * .5, bz + nz * .5, p.y - .4).y; if (p.y - low < 1 || !free(bx + nx * .45, bz + nz * .45, p.y - REACH, P.on)) return false; const s = P.on; rot().y = atan2(-nx, -nz); if (p.y - low < REACH) { p.x = bx + nx * .4; p.z = bz + nz * .4; fall(nx * .5, nz * .5); } else { hangAt(s, p.x, p.z); } return true; }
    const e = brink(p, dx, dz); if (!e) return false; climbRock(e[0], e[1]); return true;
  }
  function brink(p, dx, dz) { if (!world() || P.on || onDeck(p.x, p.z)) return null; for (let l = .3; l < 1.7; l += .2) { const x = p.x + dx * l, z = p.z + dz * l; if (!rock(x, z)) return null; const [gx, gz, k] = slope(x, z); if (k > 1.35 && (gx * dx + gz * dz) / k < -.35 && H(x, z) > -.2) return [x, z]; } return null; }

  /* ---------- the states ---------- */
  function land(f, x, z) {
    const p = pos(), drop = P.peak - f.y, v = hypot(P.vx, P.vz); p.y = f.y;
    if (P.heap && hypot(x - P.heap.x, z - P.heap.z) < 2.6 || (P.heap = (host.heaps || []).find(h => world() && hypot(x - h.x, z - h.z) < 1.5))) { host.sound('straw'); host.straw(P.heap); const h = P.heap, a = atan2(x - h.x, z - h.z) || rot().y; const to = [h.x + sin(a) * 1.75, 0, h.z + cos(a) * 1.75]; to[1] = floor(to[0], to[2], h.y + .5).y; if (!P.used.leap && drop > 5) { P.used.leap = 1; host.cheer(); } way('land', .55, to, u => u, u => smooth(u), 'ground'); return; }
    host.touch(x, z, clamp(drop / 6, .25, 1)); host.sound(drop > 2.4 ? 'landHard' : 'land');
    const next = f.s ? 'roof' : 'ground';
    if (drop > 2 && v > 2.5) { const l = 2.8, T = .8; set('roll', 'roll', { T, dx: P.vx / v, dz: P.vz / v, v: l / T, on: f.s }); return; }
    if (drop > 1.7) { set('rest', 'land', { T: drop > 7 ? .7 : .4, on: f.s }); P.rate = drop > 7 ? .57 : 1; if (drop > 7) { host.buzz(40); host.hurt(); } return; }
    if (next === 'roof') set('roof', null, { on: f.s }); else set('ground', null); host.pace(v);
  }
  function air(dt, I) {
    const p = pos(), v = hypot(P.vx, P.vz); if (I.on) { const a = min(1, dt * (P.dive ? .3 : 1.6)), s = max(v, 2.6); P.vx = lerp(P.vx, I.vx * s, a); P.vz = lerp(P.vz, I.vz * s, a); if (v > .5) face(atan2(P.vx, P.vz), dt, 6); }
    if (P.heap === null || P.heap) for (const h of world() ? host.heaps : []) if (P.vy < 0 && pos().y < h.y + .8 && pos().y > h.y - .5 && hypot(pos().x - h.x, pos().z - h.z) < 1.5) { P.heap = h; return land({ y: h.y + .5, s: null }, pos().x, pos().z); }
    P.vy = max(-24, P.vy - G * dt); const x0 = p.x, z0 = p.z, y0 = p.y; p.x += P.vx * dt; p.z += P.vz * dt; p.y += P.vy * dt; P.peak = max(P.peak, p.y); const top = P.clip; P.clip = P.dive && p.y - max(H(p.x, p.z), 0) > 1.6 && P.t > .12 ? 'dive' : P.t > .3 || !P.jumped ? 'fall' : 'jump'; if (top !== P.clip && !P.jumped) P.clip = P.dive ? 'dive' : 'fall';
    if (!world()) { if (!host.walkable(p.x, p.z)) { p.x = x0; p.z = z0; } if (p.y <= .5) land({ y: .5, s: null }, p.x, p.z); return; }
    p.x = clamp(p.x, -299, 149); p.z = clamp(p.z, -58, 94);
    // a wall in the way: hands on its edge, feet on top of it, or down along it
    const dx = v > .1 ? P.vx / v : -(P.wallN || [0])[0], dz = v > .1 ? P.vz / v : 0;
    if (P.t > .08) for (const s of wallsAt(p.x, p.z)) {
      if (s.from !== undefined || s.y < p.y + .3) continue; const q = sideOf(s, p.x, p.z); if (q[4] > OFF + .02) continue; const to = -(q[2] * dx + q[3] * dz), up = s.y - p.y;
      if (s.top && s !== P.left && (v < .3 || to > .3)) {
        if (up < .95 && free(q[0] - q[2] * .36, q[1] - q[3] * .36, s.y)) { rot().y = atan2(-q[2], -q[3]); hop([q[0] - q[2] * .36, q[1] - q[3] * .36], s.y); P.T = .5; return; }
        if (up < 2.5 && P.vy < 3.5) { rot().y = atan2(-q[2], -q[3]); if (s.y - REACH < floor(p.x, p.z, p.y + .3).y + .1) { if (pullUp(s, [q[2], q[3]], true)) return; } else { hangAt(s, p.x, p.z); return; } }
        if (I.jump && up >= 2.5) { rot().y = atan2(-q[2], -q[3]); climbWall(s, p.x, p.z); return; }
      }
    }
    if (pushOut(p, WIDE - .04, p.y)) { const mx = (p.x - x0) / dt, mz = (p.z - z0) / dt; P.vx = lerp(P.vx, mx, .5); P.vz = lerp(P.vz, mz, .5); }
    if (deep(p.x, p.z) && p.y <= max(SEA + .5, H(p.x, p.z))) { host.sound('dive'); host.plunge(p.x, p.z, hypot(P.vx * .5, P.vy)); if (P.peak > 5 && !P.used.sea) { P.used.sea = 1; host.cheer(); } set('swim', 'tread', { sv: min(3, hypot(P.vx, P.vz) * .4), sink: clamp(P.vy * -.05, 0, 1.1), sa: rot().y }); return; }
    if (P.vy > 0) return; const f = floor(p.x, p.z, y0);
    if (p.y > f.y) return;
    if (!f.s && !deep(p.x, p.z) && rock(p.x, p.z)) { const k = slope(p.x, p.z); if (k[2] > 1.5) { p.y = H(p.x, p.z); P.vx = P.vz = 0; climbRock(p.x, p.z); host.touch(p.x, p.z, .6); return; } }
    if (!f.s && !host.walkable(p.x, p.z) && !deep(p.x, p.z)) { p.x = x0; p.z = z0; P.vx *= -.2; P.vz *= -.2; }
    land(f, p.x, p.z);
  }
  // walking on a roof. At its edge one stops; only a sprint goes on into the air
  function roof(dt, I) {
    const p = pos(); P.clip = null; if (!P.on) { set('ground', null); return 0; }
    if (!I.speed) return 0; const go = I.speed * dt, ok = (x, z) => { if (!free(x, z, p.y)) return 0; const f = floor(x, z, p.y); return f.y > p.y - .55 ? f : 1; };
    face(atan2(I.vx, I.vz), dt); const x = p.x + I.vx * go, z = p.z + I.vz * go; let f = ok(x, z);
    if (f === 1 && (I.run || I.goal)) { if (I.goal) fall(I.vx * 2.2, I.vz * 2.2); else jump(I.vx, I.vz, I.speed); return 0; }
    if (f && f !== 1) { p.x = x; p.z = z; } else if ((f = ok(x, p.z)) && f !== 1) p.x = x; else if ((f = ok(p.x, z)) && f !== 1) p.z = z; else return 0;
    p.y = f.y; P.on = f.s; if (!f.s) set('ground', null); return I.speed;
  }
  function hang(dt, I) {
    const p = pos(), s = P.wall, n = P.n; face(atan2(-n[0], -n[1]), dt, 16);
    if (P.snap < 1) { P.snap = min(1, P.snap + dt / .22); const k = min(1, dt * 14); p.x = lerp(p.x, P.goal[0], k); p.y = lerp(p.y, P.goal[1], k); p.z = lerp(p.z, P.goal[2], k); if (P.snap < 1) return; }
    p.y = s.y - REACH; P.clip = 'hang'; { const low = floor(p.x, p.z, p.y + .5).y; if (low > p.y + .05) { p.y = low; return done(low); } }
    if (I.tap) { if (I.sy < -.4) return leapBack(n); if (pullUp(s, n)) return; }
    if (I.down) return drop(n);
    P.push = I.sy > .5 && abs(I.sy) > abs(I.sx) ? P.push + dt : 0; if (P.push > .18 && pullUp(s, n)) return;
    if (I.sy < -.5 && abs(I.sy) > abs(I.sx)) { const low = floor(p.x, p.z, p.y + .2).y; if (p.y - low > .25) { set('climb', 'climb', { wall: s, n }); return; } if (P.t > .4) { p.y = low; done(low); } return; }
    if (abs(I.sx) > .35) { P.clip = I.sx < 0 ? 'shimmy' : 'shimmy_r'; if (along(s, I.sx * .56 * (I.run ? 1.6 : 1) * dt)) P.rate = I.run ? 1.6 : 1; else P.clip = 'hang'; }
  }
  // sideways along a wall, round its corners as well. Right is where the right hand is
  function along(s, d) { const p = pos(), n = P.n, x = p.x + n[1] * d, z = p.z - n[0] * d, q = sideOf(s, x, z), u = q[0] + q[2] * OFF, v = q[1] + q[3] * OFF; if (!free(u, v, p.y, s, .26) || floor(u, v, p.y + .3).y > p.y + .3) return false; p.x = u; p.z = v; P.n = [q[2], q[3]]; return true; }
  function done(y) { const p = pos(), f = floor(p.x, p.z, y + .3); if (!f.s && deep(p.x, p.z)) return set('swim', 'tread', { sv: 0, sink: 0, sa: rot().y }); p.y = f.y; if (f.s) set('roof', null, { on: f.s }); else set('ground', null); }
  function drop(n) { const s = P.wall; fall(n[0] * .4, n[1] * .4); P.left = s; }
  function leapBack(n) { const s = P.wall; rot().y = atan2(n[0], n[1]); set('air', 'jump', { vx: n[0] * 4.4, vz: n[1] * 4.4, vy: 4.6, peak: pos().y, from: pos().y, heap: null, dive: false, jumped: true }); P.left = s; host.sound('jump'); }
  // every half metre a few small stones come loose
  function crumbs(way, x, y, z, nx, nz, rock) { if ((P.loose = (P.loose === undefined ? .2 : P.loose) - way) < 0) { P.loose = rock ? .5 : .9; host.crumble(x, y, z, nx, nz, rock); } }
  function climb(dt, I) {
    const p = pos(), v = I.run ? 2.5 : 1.7, sy = abs(I.sy) > .25 ? I.sy : 0, sx = abs(I.sx) > .35 && abs(I.sx) > abs(I.sy) ? I.sx : 0; P.clip = sx ? sx < 0 ? 'side' : 'side_r' : sy ? 'climb' : 'cling'; P.rate = sx ? 1.7 : sy * v / 1.1;
    if (P.wall) {
      const s = P.wall, q = sideOf(s, p.x, p.z), k = min(1, dt * 14); p.x = lerp(p.x, q[0] + q[2] * OFF, k); p.z = lerp(p.z, q[1] + q[3] * OFF, k); if (!sx) P.n = [q[2], q[3]]; const n = P.n; face(atan2(-n[0], -n[1]), dt, 16);
      if (I.tap && P.t > .2) return leapBack(n); if (I.down) return drop(n); if (sx && !along(s, sx * .95 * dt)) P.clip = 'cling'; p.y += sx ? 0 : sy * v * dt;
      crumbs(sx || sy ? dt * v : 0, p.x - n[0] * OFF, p.y, p.z - n[1] * OFF, n[0], n[1], false);
      if (p.y + REACH >= s.y) { hangAt(s, p.x, p.z); return; } const low = floor(p.x, p.z, p.y + .3).y; if (p.y < low) { p.y = low; if (sy < 0 || P.t > .5) done(low); } return;
    }
    // rock: q is the place on the slope, the body leans against it
    const q = P.q, [gx, gz, l] = slope(q.x, q.z), ux = gx / (l || 1), uz = gz / (l || 1), d = sx ? 0 : sy * v * dt / sqrt(1 + l * l), r = sx * .95 * dt, x = q.x + ux * d + -uz * r, z = q.z + uz * d + ux * r; face(atan2(ux, uz), dt, 10);
    if (I.tap && P.t > .2) { P.n = [-ux, -uz]; return leapBack(P.n); } if (I.down) { fall(-ux * 3, -uz * 3, 1); return; }
    const go = (sx || sy) && rock(x, z) && free(x, z, H(x, z) + .2); if (go) { q.x = x; q.z = z; } else if (sx || sy) P.clip = 'cling';
    const y = H(q.x, q.z), c = 1 / sqrt(1 + l * l), k = min(1, dt * 12), lean = 1 / max(l, 1); let out = 0; for (const h of BODY) out = max(out, host.crag(q.x + ux * h * lean, y + h, q.z + uz * h * lean, -ux, -uz)); if (go) crumbs(dt * v, q.x - ux * out, y, q.z - uz * out, -ux, -uz, true); P.tilt = lerp(P.tilt, -clamp(PI / 2 - Math.atan(l), 0, 1), k); p.x = lerp(p.x, q.x - ux * (OFF * l * c + out), k); p.y = lerp(p.y, y + OFF * c, k); p.z = lerp(p.z, q.z - uz * (OFF * l * c + out), k);      // out: the rock one sees stands in front of the map of heights
    const hx = q.x + ux * .8, hz = q.z + uz * .8, top = slope(hx, hz);
    if (sy > 0 && (top[2] < 1.1 || (top[0] * ux + top[1] * uz) < .8) && host.walkable(hx, hz)) { const e = [q.x + ux * 1.15, q.z + uz * 1.15]; hop(e, host.groundY(...e)); return; }
    if (deep(q.x, q.z) && y < -.7) { p.x = q.x - ux * .6; p.z = q.z - uz * .6; return done(SEA); }
    if (sy < 0 && l < .95 && host.walkable(q.x, q.z)) { p.x = q.x; p.z = q.z; p.y = y; done(y); }
  }
  function move(dt) {
    const p = pos(), u = min(1, P.t / P.T), a = P.a, b = P.b, h = P.along(u); p.x = lerp(a[0], b[0], h); p.z = lerp(a[2], b[2], h); p.y = lerp(a[1], b[1], P.up(u)) + (P.clip === 'vault' ? 4 * P.arc * u * (1 - u) : 0); P.rate = ((CLIP[P.clip] || P.T) - P.skip) / P.T;
    if (u < 1) return; const then = P.then, f = floor(b[0], b[2], b[1] + .2); if (f.s) set('roof', null, { on: f.s }); else set('ground', null); if (then === 'run') host.pace(5.4); else host.touch(p.x, p.z, .25);
  }
  const CLIP = { up: .95, hop: .7, vault: .6, land: .4 };
  function roll(dt) { const p = pos(), v = P.v; if ((P.dust = (P.dust || 0) - dt) < 0 && P.t < P.T * .8) { P.dust = .1; if (!P.on) host.kick(p.x, p.z, .55, P.dx, P.dz); }
    const x = p.x + P.dx * v * dt, z = p.z + P.dz * v * dt, f = floor(x, z, p.y + .1); P.rate = 1; rot().y = atan2(P.dx, P.dz); if (free(x, z, p.y) && f.y > p.y - .5 && f.y < p.y + .5 && (f.s || host.walkable(x, z) && !(!P.on && host.overEdge(p.x, p.z, x, z)))) { p.x = x; p.z = z; p.y = f.y; P.on = f.s; } if (P.t >= P.T) { const s = P.on; if (s) set('roof', null, { on: s }); else set('ground', null); host.pace(5); } }
  function rest() { if (P.t >= P.T) { const s = P.on; if (s) set('roof', null, { on: s }); else set('ground', null); } }
  function swim(dt, I) {
    const p = pos(), want = I.speed ? min(3.1, I.run ? 3.1 : 2.1) : 0; P.sv = lerp(P.sv, want, min(1, dt * 2.5)); P.sink = max(0, P.sink - dt * 1.3); if (I.speed) P.sa = P.sa + turn(atan2(I.vx, I.vz) - P.sa) * min(1, dt * 4); rot().y = P.sa;
    const g = H(p.x, p.z), stand = g > -1.12, v = stand ? min(P.sv, 1.6) : P.sv, x = p.x + sin(P.sa) * v * dt, z = p.z + cos(P.sa) * v * dt, h = H(x, z);
    const go = (x, z) => { const h = H(x, z); if (x < -299 || x > 149 || z < -58 || !free(x, z, max(SEA, h), null, .3) || h - max(g, SEA) > .95) return false;      // the shore can be a step
      p.x = x; p.z = z; return true; };
    if (v > .01 && !go(x, z) && !go(x, p.z) && !go(p.x, z)) { const q = box(x, z); pushOut(q, .32, max(SEA, h)); if (hypot(q.x - p.x, q.z - p.z) > .001 && go(q.x, q.z)) ; else P.sv *= .5; }
    const lvl = host.sea(p.x, p.z); p.y = lerp(p.y, max(SEA + lvl - P.sink, H(p.x, p.z)), min(1, dt * 8)); P.wade = stand; P.clip = stand ? null : P.sv > .5 ? 'swim' : 'tread'; P.rate = P.clip === 'swim' ? clamp(P.sv / 1.7 * 1.4 * .72, .7, 1.6) : 1; if ((P.ring = (P.ring || 0) - dt) < 0) { if (P.sv > .4) { P.ring = stand ? .7 : .6; if (stand) host.touch(p.x, p.z, .1, true); else host.stroke(p.x, p.z, sin(P.sa), cos(P.sa), P.sv / 2.1); host.sound('swim'); } else { P.ring = 1.3; if (!stand) host.stroke(p.x, p.z, 0, 0, 0); } }
    if (host.walkable(p.x, p.z)) { P.used.swim = 1; set('ground', null); return P.sv; }
    // out of the water onto a rock
    if (I.tap) { const dx = sin(P.sa), dz = cos(P.sa); for (let l = .4; l < 2.4; l += .3) { const [gx, gz, k] = slope(p.x + dx * l, p.z + dz * l); if (k > 1.2 && (gx * dx + gz * dz) / k > .3 && H(p.x + dx * l, p.z + dz * l) > -.6 && rock(p.x + dx * l, p.z + dz * l)) { climbRock(p.x + dx * l, p.z + dz * l); return 0; } } const a = ahead(dx, dz, 1.3); if (a && a.s.top) { climbWall(a.s, p.x, p.z); return 0; } }
    return stand ? P.sv : 0;
  }

  /* ---------- every picture ---------- */
  // I: { vx, vz (direction in the world), speed, on (something is pushed), sx, sy (the stick itself), run, goal (on the way to a tapped place) }
  P.update = (dt, I) => {
    const p = pos(); P.want = max(0, P.want - dt); P.low = max(0, P.low - dt); P.t += dt; if (P.left && P.t > .5) P.left = null; const was = P.mode;
    I.tap = P.want > 0; I.down = P.low > 0; I.jump = I.tap || P.holding; if (P.mode !== 'climb') P.tilt = lerp(P.tilt, 0, min(1, dt * 10)); let v = 0;
    if (P.mode === 'ground' && world() && !host.held() && deep(p.x, p.z) && !host.walkable(p.x, p.z)) set('swim', 'tread', { sv: 0, sink: 0, sa: rot().y });      // whoever stands in the sea wades or swims
    if (P.mode === 'ground' || P.mode === 'roof') {
      const dx = I.speed ? I.vx : sin(rot().y), dz = I.speed ? I.vz : cos(rot().y);
      if (I.tap) { P.want = 0; if (start(dx, dz, P.mode === 'roof' ? I.speed : host.speed())) v = I.speed; }
      else if (I.down) { P.low = 0; letDown(); }
      else if (I.run && I.on && !I.goal && host.speed() > 5 && P.mode === 'ground') { const a = ahead(dx, dz, .95); if (a && a.rise > .35 && a.rise < 1.3 && !over(dx, dz, a) && a.s.top) start(dx, dz, 2); }
      I = { ...I, tap: false, down: false };      // one press does one thing
      if (P.mode === 'ground') { if ((P.look = (P.look || 0) + 1) % 6 === 0) P.can = offer(dx, dz); follow(p, dt); return was !== 'ground' ? (host.walk(0), true) : false; }
    }
    if (P.mode === 'roof') { v = roof(dt, I); if ((P.look = (P.look || 0) + 1) % 6 === 0) P.can = offer(I.speed ? I.vx : sin(rot().y), I.speed ? I.vz : cos(rot().y)); }
    else if (P.mode === 'air') air(dt, I); else if (P.mode === 'hang') hang(dt, I); else if (P.mode === 'climb') climb(dt, I); else if (P.mode === 'move') move(dt); else if (P.mode === 'roll') roll(dt); else if (P.mode === 'rest') rest(dt); else if (P.mode === 'swim') v = swim(dt, I) || 0;
    if (P.mode !== was) { if (P.want < .1) P.want = 0; if (was !== 'air' && was !== 'roof') P.want = P.low = 0; } if (P.mode === 'hang' || P.mode === 'climb') P.can = 'drop'; else if (P.mode !== 'roof' && P.mode !== 'ground') P.can = '';
    follow(p, dt); host.walk(v); return true;
  };
  // what the second button would do here
  function offer(dx, dz) { const p = pos(); if (P.on) { const q = sideOf(P.on, p.x, p.z); return -q[4] < 1.1 && p.y - floor(q[0] + q[2] * .5, q[1] + q[3] * .5, p.y - .4).y > 1 ? 'down' : ''; } return brink(p, dx, dz) ? 'down' : ''; }
  // the dog runs along on the ground below; saved is the last good place on foot
  function follow(p) {
    if (P.mode === 'ground') { P.below.x = p.x; P.below.y = p.y; P.below.z = p.z; if (world() && host.walkable(p.x, p.z)) P.safe = [p.x, p.z]; return; } if (!world()) return;
    const q = box(p.x, p.z); pushOut(q, .55); if (host.walkable(q.x, q.z) && !host.edgeAt(q.x, q.z)) { const y = host.groundY(q.x, q.z), d = host.dog(); if (abs(y - d.y) < 3 + hypot(q.x - d.x, q.z - d.z) * .8) { P.below.x = q.x; P.below.y = y; P.below.z = q.z; } }
  }
  P.press = () => { P.want = .18; P.holding = true; }; P.release = () => { P.holding = false; }; P.let = () => { P.low = .15; };
  P.reset = () => { set('ground', null); P.vx = P.vy = P.vz = P.want = P.low = P.tilt = 0; P.can = ''; P.heap = null; const p = pos(); P.below.x = p.x; P.below.y = p.y; P.below.z = p.z; P.safe = world() ? [p.x, p.z] : P.safe; };
  P.floor = floor;
  return P;
}
