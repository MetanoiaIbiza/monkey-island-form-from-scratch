// What a body does by itself, on top of the clips: breath, weight that goes from one leg to the other, arms that swing on after a stop, a lean into the bend, feet that find the slope, ears, tail, shirt and hair that follow later.
// duo.js calls before() ahead of the clips (takes the turns of the last picture out again) and after() behind them. Reduced motion: only breath and feet stay.
import * as THREE from '../lib/three.js';
import { ENV } from './core.js';
import { poser } from './face.js';
import { COAT } from './fur.js';

const AX = new THREE.Vector3(1, 0, 0), AY = new THREE.Vector3(0, 1, 0), AZ = new THREE.Vector3(0, 0, 1), clamp = (v, a, b) => Math.max(a, Math.min(b, v)), ss = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }, wrap = a => Math.atan2(Math.sin(a), Math.cos(a));
// something that hangs or bends and comes to rest a little later: goal, stiffness, damping (below 2 * sqrt( stiffness ) it swings over)
const spring = (k, c, max) => ({ x: 0, v: 0, step(dt, goal) { for (let n = Math.ceil(dt / .017), h = dt / n; n > 0; n--) { this.v += (k * (goal - this.x) - c * this.v) * h; this.x += this.v * h; } if (Math.abs(this.x) > max) { this.x = Math.sign(this.x) * max; this.v *= .5; } return this.x; }, rest() { this.x = this.v = 0; } });
const p0 = new THREE.Vector3(), p1 = new THREE.Vector3(), p2 = new THREE.Vector3(), off = new THREE.Vector3(), q0 = new THREE.Quaternion(), q1 = new THREE.Quaternion(), ax = new THREE.Vector3();

/* A: the actor of duo.js. reach: its two bone solver. calm(): less movement is wanted. A.ground( x, z ): height of the ground, or missing */
export function createLiving(A, reach, calm) {
  const { root, model, U } = A, P = poser(root, model), dog = A.kind === 'dog', bone = P.bone, hips = bone(dog ? 'hips' : 'pelvis'); if (!hips) return { before() {}, after() {} };
  const B = {}; for (const n of dog ? ['hips', 'spine', 'chest', 'neck', 'head', 'ear.L', 'ear.R', 'tail1', 'tail2', 'tail3'] : ['pelvis', 'spine_01', 'spine_02', 'spine_03', 'neck_01', 'head', 'clavicle_l', 'clavicle_r', 'upperarm_l', 'upperarm_r', 'lowerarm_l', 'lowerarm_r', 'hand_l', 'hand_r']) B[n] = bone(n);
  const legs = dog ? [] : ['l', 'r'].map(s => ({ side: s === 'l' ? 1 : -1, up: bone('thigh_' + s), low: bone('calf_' + s), foot: bone('foot_' + s), g: 0, tilt: 0, roll: 0, at: new THREE.Vector3() })).filter(l => l.up && l.low && l.foot);
  const S = { lean: spring(70, 9, .16), roll: spring(60, 8.5, .14), arm: spring(26, 3, .42), fore: spring(34, 3.4, .5), side: spring(30, 3.4, .3), x: spring(130, 7.5, .05), y: spring(160, 9, .03), z: spring(130, 7.5, .05), ear: spring(190, 9, .6), tail: spring(42, 4.2, .7), tail2: spring(30, 3.4, .8) };
  let last = null, t = Math.random() * 60, ph = 0, tired = 0, quiet = 0, drop = 0, moved = null, backs = []; const vel = new THREE.Vector3(), acc = new THREE.Vector3(), hem = new THREE.Vector3(), hemV = new THREE.Vector3();
  const nv = new THREE.Vector3(), local = new THREE.Vector3();
  const L = {
    before() { P.before(); for (const [b, q] of backs) b.quaternion.copy(q); backs = []; if (moved) { hips.position.copy(moved); moved = null; } },
    // firm: 1 on both feet .. 0 in a jump, on a wall, in the water. still: standing, not in the middle of a gesture
    after(dt, speed, firm, still) {
      if (!root.visible) { last = null; return; } const less = calm && calm(), yaw = root.rotation.y; root.getWorldPosition(p0); hips.getWorldPosition(p1);
      if (!last || p0.distanceTo(last.p) > 1.5 || !(dt > 0)) { if (!last || p0.distanceTo(last.p) > 1.5) { last = { p: p0.clone(), h: p1.clone(), yaw, v: 0 }; vel.set(0, 0, 0); acc.set(0, 0, 0); hem.set(0, 0, 0); hemV.set(0, 0, 0); for (const k in S) S[k].rest(); for (const l of legs) l.g = NaN; } if (!(dt > 0)) dt = 1e-4; }
      dt = Math.min(dt, .05); t += dt; const k = 1 - Math.exp(-dt * 16), cs = Math.cos(yaw), sn = Math.sin(yaw), turnRate = clamp(wrap(yaw - last.yaw) / dt, -8, 8), into = (v, o) => o.set(v.x * cs - v.z * sn, v.y, v.x * sn + v.z * cs);
      nv.copy(p0).sub(last.p).divideScalar(dt); acc.lerp(off.copy(nv).sub(vel).divideScalar(dt).clampLength(0, 40), k * .6); vel.lerp(nv, k); const a = into(acc, local), az = clamp(a.z, -16, 16), sideA = clamp(turnRate * speed, -18, 18);
      const gust = A.windless ? 0 : ENV.wind * (.45 + .75 * ENV.gust); into(off.set(ENV.windX * gust, 0, ENV.windZ * gust), off); const wx = off.x, wz = off.z;
      // the hip moves, what hangs on it follows
      { const hx = (p1.x - last.h.x) / dt, hy = (p1.y - last.h.y) / dt, hz = (p1.z - last.h.z) / dt; into(off.set(hx, hy, hz), off); if (Math.abs(hx) + Math.abs(hz) < 30) { for (const [c, s] of [['x', S.x], ['y', S.y], ['z', S.z]]) { s.v -= (off[c] - hemV[c]) * (less ? .2 : .55); hemV[c] = off[c]; } }
        const flap = Math.sin(t * 5.3) * .5 + Math.sin(t * 8.9 + 1) * .3; hem.set(S.x.step(dt, wx * (.012 + .008 * flap * gust)), S.y.step(dt, 0), S.z.step(dt, -speed * .003 + wz * (.012 + .008 * flap * gust))); }
      last.p.copy(p0); last.h.copy(p1); last.yaw = yaw;
      tired += ((speed > 3.2 ? 1 : 0) - tired) * (1 - Math.exp(-dt * (speed > 3.2 ? .12 : .09))); ph += dt * (dog ? 1.9 + 9 * tired : 1.5 + 2.2 * tired); if (ph > 6.2831853) ph -= 6.2831853; const breath = Math.sin(ph) + .25 * Math.sin(ph * 2 + .6);
      quiet += ((still && speed < .2 ? 1 : 0) - quiet) * (1 - Math.exp(-dt * 3)); const lean = S.lean.step(dt, less ? 0 : az * .011 * firm), roll = S.roll.step(dt, less ? 0 : -sideA * .0055 * firm);
      if (dog) return four(dt, speed, breath, less, turnRate, az, lean, roll, gust, wx, wz);
      /* the player */
      const ground = A.ground && firm > .05 && Math.abs(A.ground(p0.x, p0.z) - p0.y) < .09 ? A.ground : null, amp = 1 + 1.4 * tired, e = less || !ground ? 0 : quiet * firm,      // ground: not on a boat, a roof or in a jump
        sway = Math.tanh(2.4 * Math.sin(t * .43 + .9 * Math.sin(t * .17))), idle = Math.sin(t * .61) + .6 * Math.sin(t * .37 + 2);
      for (const l of legs) { l.foot.getWorldPosition(l.at); l.lift = l.at.y - p0.y; }
      // the ground under each foot: it goes up or down by so much, the hip only down
      const run = speed > .2 ? ss(.2, 5, speed) : 0; let low = 0; for (const l of legs) { let g = 0; if (ground) { const x = l.at.x + sn * .05, z = l.at.z + cs * .05, y = ground(x, z) - p0.y; if (Math.abs(y) < .34) { g = y; const up = ground(x + sn * .09, z + cs * .09) - ground(x - sn * .09, z - cs * .09), out = ground(x + cs * .05, z - sn * .05) - ground(x - cs * .05, z + sn * .05); l.up_ = clamp(Math.atan2(up, .18), -.5, .5); l.out = clamp(Math.atan2(out, .1), -.35, .35); } else l.up_ = l.out = 0; } else l.up_ = l.out = 0;
        g *= (1 - ss(.1, .24, l.lift)) * (1 - .45 * run); if (l.g !== l.g) l.g = g; else l.g += (g - l.g) * (1 - Math.exp(-dt * 17)); l.tilt += (l.up_ - l.tilt) * k; l.roll += (l.out - l.roll) * k; low = Math.min(low, l.g); }
      drop += (low - drop) * (1 - Math.exp(-dt * 14)); const down = (drop - e * .011 - (less ? 0 : run * .012)) * firm, over = e * sway * .026;
      if (Math.abs(down) + Math.abs(over) > .0004) { moved = hips.position.clone(); p2.copy(p1); p2.y += down; p2.x += cs * over; p2.z -= sn * over; hips.parent.worldToLocal(p2); hips.position.copy(p2); hips.updateWorldMatrix(false, true); }
      if (e > .01) { P.turn(B.pelvis, AZ, sway * .034 * e); P.turn(B.pelvis, AY, sway * .05 * e); P.turn(B.spine_01, AZ, -sway * .032 * e); P.turn(B.spine_02, AZ, -sway * .026 * e); P.turn(B.spine_03, AY, -sway * .035 * e); P.turn(B.neck_01, AZ, sway * .014 * e); hips.updateWorldMatrix(false, true); }
      if (moved || e > .01 || legs.some(l => Math.abs(l.g) > .002)) for (const l of legs) { off.copy(l.at); off.y += l.g * firm; backs.push(...reach(l.up, l.low, l.foot, v => l.foot.getWorldPosition(v), off, 1)); }
      for (const l of legs) { const on = firm * (1 - ss(.1, .22, l.lift)); if (Math.abs(l.tilt) + Math.abs(l.roll) > .01 && on > .02) { P.turn(l.foot, AX, -l.tilt * on * .9); P.turn(l.foot, AZ, l.roll * on * .7); } }
      const b = breath * amp * (less ? .6 : 1); P.turn(B.spine_02, AX, lean * .4 - b * .005); P.turn(B.spine_03, AX, lean * .35 - b * .011); P.turn(B.neck_01, AX, -lean * .35 + b * .009); P.turn(B.clavicle_l, AZ, b * .012); P.turn(B.clavicle_r, AZ, -b * .012);
      if (Math.abs(roll) > .002) { P.turn(B.spine_01, AZ, roll * .45); P.turn(B.spine_03, AZ, roll * .35); P.turn(B.head, AZ, -roll * .45); }
      if (!less) { const swing = S.arm.step(dt, az * .02) * firm, late = S.fore.step(dt, swing * 1.2 + az * .006) * firm, wide = S.side.step(dt, -sideA * .008) * firm;
        for (const [s, d] of [['_l', 1], ['_r', -1]]) { const own = e * (.022 * Math.sin(t * .83 + d) + .012 * idle), h = d * sway * e; P.turn(B['upperarm' + s], AX, swing * .7 + own - e * (.05 + .035 * h)); P.turn(B['upperarm' + s], AZ, wide * .6 + d * e * (.012 + .012 * Math.sin(t * .53 + d * 2)) ); P.turn(B['lowerarm' + s], AX, Math.min(.03, late * .8) - e * (.09 + .04 * h + .02 * Math.sin(t * .47 + d))); P.turn(B['hand' + s], AX, late * .35 + e * .06 * Math.sin(t * .39 + d * 1.7)); } }
      // the cloth: how far hip and knee are bent, how the hem hangs behind
      const F = U && U.figBend.value; if (F) { for (const l of legs) { l.up.getWorldPosition(p0); l.low.getWorldPosition(p1); l.foot.getWorldPosition(p2); p2.sub(p1).normalize(); p1.sub(p0).normalize(); const kn = ss(.12, 1.35, Math.acos(clamp(p1.dot(p2), -1, 1))), hp = ss(.05, .85, (p1.x * sn + p1.z * cs) + .04); if (l.side > 0) { F.x = kn; F.y = hp; } else { F.z = kn; F.w = hp; } }
        U.figSway.value.copy(hem); U.figWave.value.set((t * (4 + 3 * gust)) % 6.2831853, less ? .002 : .003 + .009 * gust + .0022 * Math.min(6, speed), gust, 0); }
    }
  };
  function four(dt, speed, breath, less, turnRate, az, lean, roll, gust, wx, wz) {
    const b = breath * (.6 + 1.2 * tired); P.turn(B.chest, AX, b * .008 + lean * .3); P.turn(B.spine, AX, -b * .01); P.turn(B.neck, AX, -b * .008 - lean * .2); if (tired > .15) P.turn(B.head, AX, b * .02 * tired); if (less) return;
    if (Math.abs(roll) > .002) { P.turn(B.spine, AZ, roll * .5); P.turn(B.chest, AZ, roll * .4); P.turn(B.head, AZ, -roll * .6); } P.turn(B.spine, AY, clamp(turnRate, -4, 4) * .022); P.turn(B.neck, AY, clamp(turnRate, -4, 4) * .035);
    B.head.getWorldPosition(p2); const vy = (p2.y - (last.head ?? p2.y)) / dt; last.head = p2.y; S.ear.v += clamp(vy - (last.vy ?? vy), -3, 3) * 1.5; last.vy = vy; const ear = S.ear.step(dt, -speed * .02), puff = gust * .12 * (Math.sin(t * 7.1) + Math.sin(t * 11.3 + 1) * .5);
    P.turn(B['ear.L'], AZ, -ear * .8 + puff); P.turn(B['ear.R'], AZ, ear * .8 + puff * .8); P.turn(B['ear.L'], AX, ear * .3); P.turn(B['ear.R'], AX, ear * .3);
    const one = S.tail.step(dt, -clamp(turnRate, -5, 5) * .11), two = S.tail2.step(dt, one * 1.3); P.turn(B.tail1, AY, one * .5); P.turn(B.tail2, AY, two * .55); P.turn(B.tail3, AY, two * .7 + .05 * Math.sin(t * 1.3)); P.turn(B.tail2, AX, .05 * Math.sin(t * .9) - speed * .012); P.turn(B.tail3, AX, .07 * Math.sin(t * .9 - .8));
    COAT.furBlow.value.set(wx * .22, 0, wz * .22 - Math.min(.3, speed * .04));
  }
  return L;
}
// the clothes of the people who stand on the coast: skirt, smock and sash hang in the wind and swing after the body
export function createHang(U, root, bone, calm) {
  const x = spring(60, 5, .05), z = spring(60, 5, .05), at = new THREE.Vector3(), last = new THREE.Vector3(NaN); let t = Math.random() * 60, vx = 0, vz = 0;
  return dt => {
    if (!root.visible || !(dt > 0)) return; dt = Math.min(dt, .05); t += dt; const yaw = root.rotation.y, cs = Math.cos(yaw), sn = Math.sin(yaw), w = ENV.wind * (.45 + .75 * ENV.gust), less = calm(), flap = Math.sin(t * 4.1) * .5 + Math.sin(t * 6.7 + 1) * .3, wx = (ENV.windX * cs - ENV.windZ * sn) * w, wz = (ENV.windX * sn + ENV.windZ * cs) * w;
    (bone || root).getWorldPosition(at); if (last.distanceTo(at) < 1) { const hx = (at.x - last.x) / dt, hz = (at.z - last.z) / dt, lx = hx * cs - hz * sn, lz = hx * sn + hz * cs; if (!less) { x.v -= (lx - vx) * .4; z.v -= (lz - vz) * .4; } vx = lx; vz = lz; } last.copy(at);
    U.figSway.value.set(x.step(dt, wx * (.022 + .014 * flap)), 0, z.step(dt, wz * (.022 + .014 * flap))); U.figWave.value.set((t * (3 + 2 * w)) % 6.2831853, less ? .001 : .002 + .012 * w, w, 0);
  };
}
