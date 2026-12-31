// What everybody does during a talk: who looks where, who nods, which gesture belongs to which word, how the dog takes it. All of it follows the clock of the spoken line (beat.js) and its notes (cues.js).
// How a face moves is in gfx/face.js, which part of it the camera shows in gfx/stage.js.
import * as THREE from '../lib/three.js';
import { MOODS, eyesOf, faceOf, lettersOf, lipsAt, poser } from './face.js';
import { NOTICE } from './life.js';

const clamp = (v, a, b) => Math.max(a, Math.min(b, v)), wrap = a => Math.atan2(Math.sin(a), Math.cos(a)), AX = new THREE.Vector3(1, 0, 0), AY = new THREE.Vector3(0, 1, 0), AZ = new THREE.Vector3(0, 0, 1);
export const GESTURES = ['greet', 'point', 'shrug', 'think', 'laugh', 'offer', 'take', 'no'];
// looks without a goal in the world: to the left, up (radians, as seen from the body)
const ASIDE = { away: [.75, .05], down: [.12, -.5], sky: [.35, .5] };

/* host: camera, beats, voice, lite, calm(), stage(), free() the two stand about with nothing to do, open() under the sky, player(), dog(), figure(id) the one who is meant now, idOf(n), near(n), loud(), rock() a place on Es Vedrà, aim() what the player walks towards or null, bark(), talk() (talk.js) */
export function createActing(host) {
  const { camera, beats, voice } = host, at = new THREE.Vector3(), to = new THREE.Vector3(), eye = new THREE.Vector3(), live = new Map(), said = { open: 0, ee: 0, oo: 0, mbp: 0, fv: 0, stress: 0 };
  // everything that belongs to one figure. A figure is known by its root
  function lifeOf(n, head, P, face, eyes) {
    let L = live.get(n.root); if (L) return L; L = { n, head, neck: P && P.bone('neck_01'), chest: P && P.bone('spine_03'), P, face, eyes, look: null, lookT: 0, yaw: 0, pitch: 0, ey: 0, ep: 0, cy: 0, cp: 0, hold: 0, jx: 0, jy: 0, jump: 0, glance: 0, glanceT: 2, nods: 0, nodT: 9, beat: 0, was: 0, letters: null, clock: 0, tilt: 0 };
    live.set(n.root, L); return L;
  }
  const body = id => id === 'you' ? pairLife().you : id === 'dog' ? null : (n => n && n.P ? lifeOf(n, n.headBone, n.P, n.face, n.eyes) : null)(host.figure(id));
  function pairLife() {      // the player's figure is made in duo.js; face and eyes are found the first time
    const p = host.player(), d = host.dog(); if (!p.life) { const P = p.real ? poser(p.root, p.model) : null, head = P && P.bone('head'); p.life = lifeOf(p, head, P, p.real ? faceOf(p.model) : null, p.real ? eyesOf(p.model, head) : null); }
    if (!d.life) { const P = d.real ? poser(d.root, d.model) : null; d.life = { P, head: P && P.bone('head'), neck: P && P.bone('neck'), ears: P ? [P.bone('ear.L'), P.bone('ear.R')] : [], lids: P ? [P.bone('lid.L'), P.bone('lid.R')] : [], tail: P ? ['tail1', 'tail2', 'tail3'].map(P.bone) : [], act: null, t: 0, yaw: 0, pitch: 0, roll: 0, ear: 0, wag: 0, ph: 0 }; }
    return { you: p.life, dog: d.life };
  }
  const speaking = n => { const b = beats.cur; return !!b && !b.done && b.who === host.idOf(n) && (b.t > 0 || !b.voiced) && host.near(n); };

  /* ---------- notes of the line ---------- */
  beats.on('line', (c, b) => { const L = body(b.who); if (!L) return; b.lips = null; L.look = null; if (L.face && !b.cues.some(c => c.kind === 'mood')) L.face.mood('calm'); });
  beats.on('mood', (c, b) => { const L = body(b.who); if (L && L.face) L.face.mood(c.name); });
  beats.on('face', (c, b) => { const L = body(b.who); if (L && L.face) L.face.flash(c.name); });
  beats.on('look', (c, b) => { const L = body(b.who); if (L) { L.look = c.name; L.lookT = c.name === 'you' ? .1 : 1.9; } });
  beats.on('act', (c, b) => { const L = body(b.who); if (L && L.n.play) L.n.play(c.name); });
  for (const [kind, who, other] of [['take', 'offer', 'take'], ['give', 'take', 'offer']]) beats.on(kind, (c, b) => { const L = body(b.who); if (L && L.n.play) L.n.play(who); youDo(other); });      // take: the player takes it, so the speaker holds it out
  beats.on('dog', c => dogDo(c.name)); beats.on('you', c => youDo(c.name));
  beats.on('end', (c, b) => { const L = body(b.who); if (L) L.look = null; });
  function youDo(name) { const L = pairLife().you; if (GESTURES.includes(name)) { if (L.n.gesture) L.n.gesture(name); } else if (name === 'nod') L.nodT = 0; else if (L.face) MOODS[name] ? L.face.mood(name) : L.face.flash(name); }
  function dogDo(name) { const D = pairLife().dog; D.act = name; D.t = 0; if (name === 'bark') host.bark(); if (name === 'sneeze') host.sneeze(); }
  // the player asks something: the lips move without a voice
  function asks(text, seconds, key) { const N = beats.notes(key) || {}, L = pairLife().you, w = text.split(' '), k = (seconds - .25) / w.length; L.letters = lettersOf(w, w.map((x, i) => i * k), seconds - .25); L.clock = 0; L.length = seconds; if (L.face) L.face.mood(N.mood || 'warm'); for (const c of N.cues || []) { if (c.you) youDo(c.you); if (c.look) { L.look = c.look; L.lookT = seconds; } if (c.dog) dogDo(c.dog); } }

  /* ---------- where somebody looks ---------- */
  function headOf(who, out) { const p = host.player(), L = p.life; if (who === 'dog') { const d = host.dog(); return (d.life && d.life.head ? d.life.head.getWorldPosition(out) : out.copy(d.root.position).setY(d.root.position.y + .6)); } if (who === 'you') return L && L.eyes ? L.eyes.world(out) : out.copy(p.root.position).setY(p.root.position.y + 1.62); const n = host.figure(who); if (!n) return null; return n.eyes ? n.eyes.world(out) : n.headBone ? (n.headBone.getWorldPosition(out), out.setY(out.y + .09)) : n.root.getWorldPosition(out).setY(out.y + 1.55); }
  // turns head and eyes of a figure towards a place (or an angle), like people do it: the eyes first, then the head, never quite the whole way.
  // What the clip itself does with the head counts: slow turns are made up for, so nobody looks past their goal, a shake of the head stays. Whoever points looks where they point
  function gaze(L, dt, goal, reach = 1) {
    const { P, head, eyes, face } = L; if (!P || !head) return; reach *= L.small || 1; L.small = 0; const r = L.n.root; r.getWorldPosition(at); let yaw = 0, pitch = 0;
    if (Array.isArray(goal)) [yaw, pitch] = goal; else if (goal) { (eyes ? eyes.world(eye) : head.getWorldPosition(eye)); const q = r.getWorldQuaternion(_q); to.copy(goal).sub(eye).applyQuaternion(q.invert()); yaw = Math.atan2(to.x, to.z); pitch = Math.atan2(to.y, Math.hypot(to.x, to.z)); if (Math.abs(yaw) > 1.9) yaw = pitch = 0; }
    L.nodT += dt; const nod = L.nodT < .95 ? Math.sin(L.nodT / .95 * Math.PI * 4) * -.075 * (1 - L.nodT) : 0, k = 1 - Math.exp(-dt * 4.2), does = L.n.doing && L.n.doing(), points = does === 'point'; if (points) reach *= .2; else if (/^(laugh|no|think)$/.test(does)) reach *= .6;      // there the clip moves the head itself
    if (eyes) { head.updateWorldMatrix(true, false); eyes.ahead(to).applyQuaternion(r.getWorldQuaternion(_q).invert()); const s = 1 - Math.exp(-dt * 2.4); L.cy += (Math.atan2(to.x, to.z) - L.cy) * s; L.cp += (Math.atan2(to.y, Math.hypot(to.x, to.z)) - L.cp) * s; L.hold += ((goal && !points ? .85 : 0) - L.hold) * (1 - Math.exp(-dt * 3)); }
    const hy = clamp(clamp(yaw * .74, -.95, .95) * reach - L.cy * L.hold, -1.25, 1.25), hp = clamp(clamp(pitch * .6, -.42, .4) * reach - L.cp * L.hold, -.6, .6); L.yaw += (hy - L.yaw) * k; L.pitch += (hp - L.pitch) * k;
    const down = L.pitch * -1 + (face ? face.nod : 0) + nod + L.beat * .05, lean = (face ? face.lean : 0) + L.tilt;
    P.turn(L.chest, AY, L.yaw * .14); for (const [b, s] of [[L.neck, .4], [head, .46]]) { P.turn(b, AY, L.yaw * s); P.turn(b, AX, down * (s + .07)); P.turn(b, AZ, lean * (s + .07)); }
    if (!eyes) return; if ((L.jump -= dt) < 0) { L.jump = .35 + Math.random() * 1.5; L.jx = (Math.random() - .5) * .05; L.jy = (Math.random() - .5) * .03; if (Math.random() < .12 && face) face.blink(); }
    let ey, ep; if (Array.isArray(goal)) { ey = yaw - L.yaw; ep = pitch - L.pitch; } else if (goal) { const s = eyes.seen(goal); ey = s[0]; ep = s[1]; if (Math.abs(ey) > 1.5) ey = ep = 0; } else ey = ep = 0;
    if (face && face.roll) { ey += Math.sin(face.roll * 2.4) * .3; ep += face.roll * .5; } const e = 1 - Math.exp(-dt * 26); L.ey += (clamp(ey + L.jx, -.38, .38) - L.ey) * e; L.ep += (clamp(ep + L.jy, -.34, .22) - L.ep) * e; const far = goal && !Array.isArray(goal) ? goal.distanceTo(eye) : 9; eyes.look(L.ey, L.ep, clamp(.031 / Math.max(.5, far), 0, .05));
  }
  const _q = new THREE.Quaternion(), aimed = new THREE.Vector3();
  // the place a look means. Without a note: at whom somebody talks to, now and then a short way off, as people do
  function goalOf(L, dt, partner) {
    if (L.look) { if ((L.lookT -= dt) < 0) L.look = null; else { if (ASIDE[L.look]) return ASIDE[L.look]; if (L.look === 'rock') return aimed.copy(host.rock()); if (L.look === 'dog') return headOf('dog', aimed); if (L.look === 'item' || L.look === 'work') return ASIDE.down; } }
    if ((L.glanceT -= dt) < 0) { L.glance = L.glance ? 0 : Math.random() < .3 ? 2 : 1; L.glanceT = L.glance ? .5 + Math.random() * .7 : 2.4 + Math.random() * 3.4; L.gx = (Math.random() < .5 ? -1 : 1) * (.18 + Math.random() * .16); L.gy = -.05 - Math.random() * .12; }
    const g = headOf(partner, aimed); if (!g || !L.glance) return g; if (L.glance === 2 && partner !== 'dog') { L.small = .3; return headOf('dog', aimed); }      // done with the eyes: he sits so near that the whole head would turn away from the picture
    L.n.root.getWorldPosition(at); const d = g.distanceTo(at); return g.set(g.x + L.gx * d * .7, g.y + L.gy * d, g.z);
  }

  /* ---------- the people ---------- */
  function lips(b, L) {
    if (b.lips === undefined || b.lips === null) b.lips = lettersOf(b.words, b.times, b.dur); const T = b.voiced && voice.track ? voice.track(b.who) : null, M = T && T.mouth; if (M) { let p = M[0]; for (const q of M) if (q[0] <= b.t) p = q; lipsAt(p[1], b.t - p[0] + .045, said); } else lipsAt(b.lips, b.t + .045, said);
    const loud = b.voiced && host.loud() ? voice.mouth(b.who) : null; if (loud) said.open *= .72 + .5 * loud.open; return said;
  }
  function person(n, dt, tt) {
    const S = host.stage(), id = host.idOf(n), inTalk = S.who === n, talks = speaking(n), b = beats.cur, L = n.P ? lifeOf(n, n.headBone, n.P, n.face, n.eyes) : null; n.root.getWorldPosition(at); const far = at.distanceTo(camera.position), p = host.player().root.position;
    // whoever was spoken to goes back to what they were doing before
    if (!n.sit && !inTalk) { if (n.home === undefined) n.home = n.root.rotation.y; const d = wrap(n.home - n.root.rotation.y); n.root.rotation.y += Math.sign(d) * Math.min(Math.abs(d), Math.abs(d) * dt * 3.2 + dt * .15); }
    if (n.base) n.base(inTalk || talks ? talks ? 'talk' : 'listen' : 'idle'); if (n.gest) n.gest.want = talks && !n.sit && !n.clips.talk ? 1 : 0;
    if (L) {
      const mouth = talks ? lips(b, L) : null, up = mouth && mouth.stress > .55 ? 1 : 0; if (up && !L.was && Math.random() < .6) L.beat = 1; L.was = up; L.beat *= Math.exp(-dt * 7);
      const goal = inTalk || at.distanceTo(p) < 7 ? goalOf(L, dt, 'you') : null; gaze(L, dt, goal, inTalk ? 1 : .85);
      if (L.face && (far < 26 || inTalk)) { if (!inTalk && !talks) L.face.mood(id === 'pepa' ? 'warm' : 'calm'); L.face.update(dt, mouth, clamp(-L.ep * 2.2, -1, 1)); }
    }
    if (far < 14 && host.loud()) voice.warm(id);      // the voice is there before the first word
  }
  // what the Keeper gets for the mouth
  function keeperMouth() { const b = beats.cur; if (!b || b.who !== 'keeper' || b.done) return null; const m = lips(b); return { open: m.open, wide: m.ee * .6 }; }

  /* ---------- nobody talks, nobody walks: the two look about, at each other, at people, out to the rock. Whoever waits longer shades the eyes or stretches ---------- */
  const R = { t: 0, what: null, was: '', left: 0, next: 1.4, play: 9, dog: 14 };
  function resting(dt, D) {
    if (!host.free()) { if (R.t) Object.assign(R, { t: 0, what: null, was: '', next: 1 + Math.random(), play: 7 + Math.random() * 5, dog: 10 + Math.random() * 10 }); return null; }
    R.t += dt; const p = host.player(), q = p.root.position, open = host.open(), place = id => id === 'rock' ? open ? aimed.copy(host.rock()) : null : headOf(id, aimed), side = g => Math.abs(wrap(Math.atan2(g.x - q.x, g.z - q.z) - p.root.rotation.y));
    if (R.what) { if ((R.left -= dt) < 0) { R.was = R.what; R.what = null; R.next = 1 + Math.random() * 2.6; } }
    else if (!p.act && (R.next -= dt) < 0) {
      const list = []; for (const [id, n, far] of [['dog', 4, 5], ['rock', 2, 9999], ['tomeu', 3, 11], ['pepa', 3, 11], ['bruno', 3, 11]]) { const g = id === R.was ? null : place(id); if (g && g.distanceTo(q) < far && side(g) < 1.7) for (let i = 0; i < n; i++) list.push(id); }
      R.what = list[Math.floor(Math.random() * list.length)] || null; R.left = 1.5 + Math.random() * 2; R.next = 1.5; R.was = '';
      if (R.what === 'dog' && D.P) { D.eye = R.left + .9; if (!D.act && Math.random() < .6) dogDo(Math.random() < .55 ? 'wag' : 'tilt'); }      // a look is answered
    }
    if (!host.calm()) {
      if (!p.act && p.gesture && (R.play -= dt) < 0) { const g = place('rock'), L = ['rest_roll', 'rest_hips']; if (g && side(g) < .7) L.push('rest_sea', 'rest_sea'); R.play = 13 + Math.random() * 12; if (p.gesture(L[Math.floor(Math.random() * L.length)])) { R.what = null; R.next = 4; } }
      if (D.P && !D.act && (R.dog -= dt) < 0) { R.dog = 12 + Math.random() * 14; dogDo(['yawn', 'sniff', 'tilt', 'wag'][Math.floor(Math.random() * 4)]); }
    }
    return R.what ? place(R.what) : null;
  }

  /* ---------- the player and the dog, after duo.js has moved them ---------- */
  function pair(dt, tt) {
    const S = host.stage(), p = host.player(), d = host.dog(), { you: L, dog: D } = pairLife(), talk = S.on; if (!p.real) return;
    const asking = L.letters && L.clock < L.length; if (talk && p.root.visible) p.pose = asking ? 'talk' : 'listen';
    let mouth = null; if (L.letters) { L.clock += dt; if (L.clock > L.length + .1) L.letters = null; else { mouth = lipsAt(L.letters, L.clock, said); mouth.open *= .8; } }
    const a = talk ? null : host.aim(), around = resting(dt, D), goal = talk ? goalOf(L, dt, S.id) : around || (a ? aimed.copy(a) : null); if (talk && !asking) { const b = beats.cur; if (b && b.done && b !== L.heard) { L.heard = b; if (Math.random() < .6) L.nodT = -.25; } }
    if (talk || goal || Math.abs(L.yaw) > .01 || Math.abs(L.pitch) > .01) gaze(L, dt, goal, talk ? 1 : .8); else if (L.eyes) L.eyes.look(0, 0);
    if (L.face) { if (!talk && !L.letters) L.face.mood('calm'); L.face.update(dt, mouth, clamp(-L.ep * 2.2, -1, 1)); } if (D.P) dogLife(D, d, dt, tt, S);
  }
  const DOG = { tilt: 1.7, wag: 2.6, lookaway: 2.2, proud: 2.4, yawn: 1.9, bark: .7, sniff: 1.7, hide: 2.6, sit: 1, leave: 1.6, sneeze: 1.8 };
  function dogLife(D, d, dt, tt, S) {
    const sees = !S.on && NOTICE.t > 0, looks = S.on || sees || (D.eye = (D.eye || 0) - dt) > 0; if (!looks && !D.act && D.wag < .02 && Math.abs(D.yaw) + Math.abs(D.pitch) + Math.abs(D.roll) < .015) { D.yaw = D.pitch = D.roll = D.ear = D.wag = 0; return; } const { P } = D, b = beats.cur; D.t += dt; if (D.act && D.t > (DOG[D.act] || 1.5)) D.act = null;
    const e = D.act ? Math.sin(Math.min(1, D.t / DOG[D.act]) * Math.PI) ** .6 : 0, act = D.act; let yaw = 0, pitch = 0, roll = 0, ear = 0, lid = 0;
    if (looks) { const who = !S.on ? 'you' : b && !b.done && host.figure(b.who) ? b.who : D.other || 'you'; if (S.on && (D.next = (D.next || 0) - dt) < 0) { D.next = 2.5 + Math.random() * 4; D.other = Math.random() < .6 ? S.id : 'you'; if (Math.random() < .22 && !act) dogDo('tilt'); } const g = sees ? aimed.copy(NOTICE.at) : headOf(who, aimed); if (g) { D.head.getWorldPosition(eye); d.root.getWorldQuaternion(_q); to.copy(g).sub(eye).applyQuaternion(_q.invert()); yaw = clamp(Math.atan2(to.x, to.z), -1.05, 1.05); pitch = clamp(Math.atan2(to.y, Math.hypot(to.x, to.z)) * .45, -.3, .24); } }
    if (act === 'tilt') { roll = .5 * e * (D.side || 1); ear = .3 * e; if (D.t < dt * 1.5) D.side = Math.random() < .5 ? -1 : 1; } if (act === 'lookaway') { yaw = yaw * (1 - e) - Math.sign(yaw || 1) * .9 * e; pitch += .1 * e; } if (act === 'proud') { pitch += .32 * e; lid = .4 * e; } if (act === 'yawn') { pitch += .4 * e; lid = e; ear = -.4 * e; } if (act === 'bark') { pitch += Math.sin(D.t * 26) * .12 * e; ear = .3 * e; } if (act === 'hide') { pitch -= .5 * e; ear = -.6 * e; } if (act === 'sniff') pitch -= .7 * e;
    if (act === 'sneeze') { const q = D.t, a = Math.min(1, q / .55); if (q < .58) { pitch += .24 * a + .06 * Math.sin(q * 24) * a; ear = -.35 * a; lid = .6 * a; } else if (q < .84) { pitch -= .7; ear = .55; lid = 1; } else if (q > .98 && q < 1.65) { const f = 1 - (q - .98) / .67; roll = Math.sin(q * 34) * .42 * f; ear = Math.sin(q * 34 + 1.2) * .7 * f; lid = f > .35 ? .8 : 0; } }      // two short breaths, the burst, a shake of the head
    const k = 1 - Math.exp(-dt * (act === 'sneeze' ? 26 : 6)); D.yaw += (yaw - D.yaw) * k; D.pitch += (pitch - D.pitch) * k; D.roll += (roll - D.roll) * k; D.ear += (ear - D.ear) * k; if ((D.blink = (D.blink ?? 2) - dt) < 0) D.blink = 1.8 + Math.random() * 4; const shut = Math.max(lid, D.blink > 0 && D.blink < .16 ? 1 : 0);
    P.turn(D.neck, AY, D.yaw * .5); P.turn(D.neck, AX, -D.pitch * .45); P.turn(D.head, AY, D.yaw * .5); P.turn(D.head, AX, -D.pitch * .55); P.turn(D.head, AZ, D.roll); D.ears.forEach((q, i) => P.turn(q, AZ, (i ? -1 : 1) * D.ear)); D.shut = (D.shut || 0) + (shut - (D.shut || 0)) * (1 - Math.exp(-dt * 24)); for (const q of D.lids) P.spin(q, AX, -1.08 * D.shut);
    const want = act === 'wag' || act === 'proud' ? 1 : 0; D.wag += (want - D.wag) * k; if (D.wag > .02) { D.ph += dt * 17; D.tail.forEach((q, i) => P.turn(q, AY, Math.sin(D.ph - i * .5) * .34 * D.wag)); }
  }
  // the turns of the last picture go out again before the clips move the bones
  const before = () => { const p = host.player(), d = host.dog(); if (p.life && p.life.P) p.life.P.before(); if (d.life && d.life.P) d.life.P.before(); };
  return { person, pair, before, eyesAt: headOf, speaking, asks, keeperMouth, dogDo, youDo, live };
}
