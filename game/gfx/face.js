// A face that lives: lids, brows, lips and eyes. It works with the fourteen shapes of the figures (SHAPES, in this order when names got lost) and, with less expression, with the four of older ones.
// Who feels what and looks where is decided in gfx/acting.js.
import * as THREE from '../lib/three.js';

const clamp = (v, a, b) => Math.max(a, Math.min(b, v)), OLD = ['blink', 'open', 'smile', 'brow'];
export const SHAPES = ['blink_l', 'blink_r', 'squint', 'wide', 'brow_up', 'brow_down', 'brow_sad', 'open', 'ee', 'oo', 'mbp', 'fv', 'smile', 'frown'];
// how a mood sits in a face. lid: how far the lids hang, nod and lean: how the head is held (radians, forward and sideways)
export const MOODS = {
  calm: { smile: .07 }, warm: { smile: .34, squint: .16, brow_up: .1, lean: .05 }, merry: { smile: .7, squint: .36, brow_up: .22, nod: -.04, lean: .04 }, grumpy: { brow_down: .55, frown: .32, squint: .16, nod: .07 },
  sly: { smile: .3, squint: .34, brow_down: .16, lid: .1, nod: .04, lean: -.07 }, sad: { brow_sad: .7, frown: .34, lid: .16, nod: .12, lean: .03 }, proud: { brow_up: .2, smile: .22, lid: .14, nod: -.09 },
  worried: { brow_sad: .5, brow_up: .28, frown: .14, wide: .12, lean: .05 }, awe: { wide: .42, brow_up: .55, open: .12, nod: -.09 }, stern: { brow_down: .5, squint: .22, mbp: .16, nod: .03 }
};
// short expressions: how long, and what the face does
export const FLASHES = {
  wink: [.55, { blink_l: 1, smile: .35, squint: .2 }], frown: [1.3, { brow_down: .8, frown: .55 }], surprise: [1.1, { wide: .75, brow_up: .95, open: .26 }], eyeroll: [1.1, { wide: .15, brow_up: .3, lid: .1 }], smirk: [1.5, { smile: .5, squint: .26 }], squint: [1.4, { squint: .85, brow_down: .22 }]
};
// lips for the letters of the timing file: . closed, m pressed, f lip under the teeth, a e i o u. A capital letter is stressed
const LIPS = { '.': {}, m: { mbp: 1 }, f: { fv: 1, open: .05 }, a: { open: .78 }, e: { open: .42, ee: .48 }, i: { open: .19, ee: .6 }, o: { open: .48, oo: .62 }, u: { open: .2, oo: .92 } }, STEP = .04;
// the lips at a moment (seconds) in such a row of letters: neighbours melt into each other, but pressed lips really close
export function lipsAt(m, t, out) {
  out.open = out.ee = out.oo = out.mbp = out.fv = out.stress = 0; const at = t / STEP, i0 = Math.floor(at); let sum = 0;
  for (let i = i0 - 2; i <= i0 + 3; i++) { const c = m[i] || '.', k = c.toLowerCase(), d = (i + .5 - at) / 1.2, w = Math.exp(-d * d) * (k === 'm' || k === 'f' ? 1.7 : 1), L = LIPS[k] || LIPS['.'], up = c !== k ? 1.18 : 1; sum += w; for (const s in L) out[s] += L[s] * w * (s === 'open' ? up : 1); if (up > 1) out.stress += w; }
  for (const s in out) out[s] /= sum; out.open *= 1 - .92 * out.mbp; return out;
}
// letters for words without a recording: written vowels and lips, spread over the time of each word. times: when each word begins
export function lettersOf(words, times, end) {
  let s = ''; const V = { a: 'a', á: 'a', à: 'a', e: 'e', é: 'e', è: 'e', i: 'i', í: 'i', y: 'i', o: 'o', ó: 'o', ò: 'o', u: 'u', ú: 'u', ü: 'u', w: 'u', m: 'm', b: 'm', p: 'm', f: 'f', v: 'f' };
  words.forEach((w, i) => { const t0 = Math.round(times[i] / STEP), gap = Math.round(((times[i + 1] ?? end) - times[i]) / STEP), L = [...w.toLowerCase()].filter(c => /[a-zà-ÿ]/.test(c)), n = Math.min(gap, Math.max(2, L.length * 2)); while (s.length < t0) s += '.'; if (!L.length) return;
    const long = L.map(c => 'aeiou'.includes(V[c]) ? 2 : 1), all = long.reduce((a, b) => a + b, 0); let k = 0, used = 0; for (let j = 0; j < n; j++) { while (k < L.length - 1 && used + long[k] <= j / n * all) used += long[k++]; const c = V[L[k]] || 'i'; s += k < 3 && L.length > 3 && 'aeo'.includes(c) ? c.toUpperCase() : c; } });
  return s;
}

/* ---------- eyes: two balls in one mesh, turned in the shader about the middle of each ---------- */
function ballOf(pos, list) {      // the sphere that fits these points best
  const M = Array.from({ length: 4 }, () => new Float64Array(5)); let ox = 0, oy = 0, oz = 0; for (const i of list) { ox += pos.getX(i); oy += pos.getY(i); oz += pos.getZ(i); } ox /= list.length; oy /= list.length; oz /= list.length;
  for (const i of list) { const x = pos.getX(i) - ox, y = pos.getY(i) - oy, z = pos.getZ(i) - oz, r = [x, y, z, 1], b = x * x + y * y + z * z; for (let a = 0; a < 4; a++) { for (let c = 0; c < 4; c++) M[a][c] += r[a] * r[c]; M[a][4] += r[a] * b; } }
  for (let a = 0; a < 4; a++) { let p = a; for (let i = a + 1; i < 4; i++) if (Math.abs(M[i][a]) > Math.abs(M[p][a])) p = i; [M[a], M[p]] = [M[p], M[a]]; if (Math.abs(M[a][a]) < 1e-14) return null; for (let i = 0; i < 4; i++) if (i !== a) { const f = M[i][a] / M[a][a]; for (let c = a; c < 5; c++) M[i][c] -= f * M[a][c]; } }
  const c = [0, 1, 2].map(a => M[a][4] / M[a][a] / 2); return new THREE.Vector3(c[0] + ox, c[1] + oy, c[2] + oz);
}
/* the eyes of a figure: look(yaw, pitch) turns both, world(v) gives the place between them. head: the bone they hang on */
// two figures made from one model share their materials, but everybody looks somewhere else
function twin(m) { const c = m.clone(); c.defines = { ...m.defines }; c.onBeforeCompile = m.onBeforeCompile; c.customProgramCacheKey = m.customProgramCacheKey; return c; }
export function eyesOf(model, head) {
  let mesh = null; model.traverse(m => { if (m.isSkinnedMesh && /_eyes$/.test(m.material.name || '')) mesh = m; }); if (!mesh || !head) return null;
  const pos = mesh.geometry.attributes.position, all = [...Array(pos.count).keys()]; let lo = 1e9, hi = -1e9; for (const i of all) { const x = pos.getX(i); lo = Math.min(lo, x); hi = Math.max(hi, x); } const mid = (lo + hi) / 2;
  const L = ballOf(pos, all.filter(i => pos.getX(i) > mid)), R = ballOf(pos, all.filter(i => pos.getX(i) <= mid)), k = mesh.skeleton.bones.indexOf(head); if (!L || !R || k < 0) return null;
  const inv = mesh.skeleton.boneInverses[k], between = L.clone().add(R).multiplyScalar(.5).applyMatrix4(mesh.bindMatrix).applyMatrix4(inv), dir = v => v.transformDirection(inv), F = dir(new THREE.Vector3(0, 0, 1)), U = dir(new THREE.Vector3(0, 1, 0)), S = dir(new THREE.Vector3(1, 0, 0));
  const u = { eyeL: { value: L }, eyeR: { value: R }, eyeMid: { value: mid }, eyeTurnL: { value: new THREE.Matrix3() }, eyeTurnR: { value: new THREE.Matrix3() } }, mt = mesh.material = twin(mesh.material), old = mt.onBeforeCompile, key = mt.customProgramCacheKey ? mt.customProgramCacheKey() : '', m4 = new THREE.Matrix4(), e = new THREE.Euler(0, 0, 0, 'YXZ');
  mt.onBeforeCompile = (sh, r) => { if (old) old.call(mt, sh, r); Object.assign(sh.uniforms, u); if (sh.vertexShader.includes('eyeTurnL')) return; /* set up once already: only the values are new */ sh.vertexShader = 'uniform vec3 eyeL, eyeR; uniform float eyeMid; uniform mat3 eyeTurnL, eyeTurnR;\n' + sh.vertexShader.replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\n bool el_ = position.x > eyeMid; mat3 et_ = el_ ? eyeTurnL : eyeTurnR; objectNormal = et_ * objectNormal;').replace('#include <begin_vertex>', '#include <begin_vertex>\n { vec3 ec_ = position.x > eyeMid ? eyeL : eyeR; mat3 em_ = position.x > eyeMid ? eyeTurnL : eyeTurnR; transformed = ec_ + em_ * ( transformed - ec_ ); }'); };
  mt.customProgramCacheKey = () => 'eyes' + key; mt.needsUpdate = true; const v = new THREE.Vector3(), f = new THREE.Vector3(), a = new THREE.Vector3(), s = new THREE.Vector3();
  return {
    world: out => out.copy(between).applyMatrix4(head.matrixWorld), ahead: out => out.copy(F).transformDirection(head.matrixWorld),      // where the face points to
    // where a place lies as seen by the head: [to the left, up] in radians
    seen(to) { this.world(v); v.subVectors(to, v); f.copy(F).transformDirection(head.matrixWorld); a.copy(U).transformDirection(head.matrixWorld); s.copy(S).transformDirection(head.matrixWorld); const x = v.dot(s), y = v.dot(a), z = v.dot(f); return [Math.atan2(x, z), Math.atan2(y, Math.hypot(x, z))]; },
    // near: how much they turn towards each other
    look(yaw, pitch, near = 0) { for (const [un, d] of [[u.eyeTurnL, -near], [u.eyeTurnR, near]]) { e.set(-pitch, yaw + d, 0); un.value.setFromMatrix4(m4.makeRotationFromEuler(e)); } }
  };
}

/* ---------- the face ---------- */
export function faceOf(model) {
  const parts = []; model.traverse(o => { if (o.isMesh && o.morphTargetInfluences && o.morphTargetInfluences.length) parts.push(o); }); if (!parts.length) return null;
  const n = parts[0].morphTargetInfluences.length, rich = n >= SHAPES.length, names = rich ? SHAPES : OLD, map = new Map(), index = m => { const d = m.morphTargetDictionary; return names.map((k, i) => d && d[k] !== undefined ? d[k] : i < m.morphTargetInfluences.length ? i : -1); };
  for (const m of parts) map.set(m, index(m)); const w = Object.fromEntries(SHAPES.map(k => [k, 0])), now = { ...w }, lip = { open: 0, ee: 0, oo: 0, mbp: 0, fv: 0, stress: 0 }; let mood = MOODS.calm, flash = null, flashT = 0, next = 1 + Math.random() * 3, shut = 9, brow = 0, held = {};
  const F = {
    rich, w: now, lip, nod: 0, lean: 0, roll: 0,
    mood(name) { mood = MOODS[name] || MOODS.calm; }, flash(name) { if (FLASHES[name]) { flash = FLASHES[name]; flashT = 0; } }, blink() { next = 0; }, add(m) { if (m.morphTargetInfluences) { parts.push(m); map.set(m, index(m)); } },
    // said: lips { open, ee, oo, mbp, fv, stress } or null. down: how far the eyes look down (0..1) or up (0..-1), the lids go along with the eye
    update(dt, said, down = 0) {
      const slow = 1 - Math.exp(-dt * 5.5), fast = 1 - Math.exp(-dt * 34); for (const k of SHAPES) w[k] = 0; let lid = 0, nod = 0, lean = 0;
      for (const k in mood) held[k] = held[k] || 0; for (const k in held) held[k] += ((mood[k] || 0) - held[k]) * slow;
      for (const k in held) k === 'lid' ? lid += held[k] : k === 'nod' ? nod = held[k] : k === 'lean' ? lean = held[k] : w[k] += held[k]; F.nod = nod; F.lean = lean;
      if (flash) { flashT += dt; const k = clamp(Math.min(flashT / .12, (flash[0] + .3 - flashT) / .3), 0, 1), s = k * k * (3 - 2 * k); for (const q in flash[1]) q === 'lid' ? lid += flash[1][q] * s : w[q] = Math.max(w[q] * (1 - s * .5), flash[1][q] * s); F.roll = flash === FLASHES.eyeroll ? s : 0; if (flashT > flash[0] + .3) flash = null; } else F.roll = 0;
      for (const k in lip) lip[k] += ((said ? said[k] : 0) - lip[k]) * fast; const busy = said ? 1 : 0; brow += ((lip.stress > .5 ? 1 : 0) - brow) * (1 - Math.exp(-dt * 7));
      w.open = Math.max(w.open * (1 - busy), 0) + lip.open; w.ee += lip.ee; w.oo += lip.oo; w.mbp = Math.max(w.mbp * (1 - busy), lip.mbp); w.fv += lip.fv; w.smile *= 1 - .55 * lip.oo - .3 * lip.mbp; w.frown *= 1 - .5 * lip.ee; w.brow_up += brow * .22 * (1 - w.brow_down);
      if ((next -= dt) < 0) { shut = 0; next = Math.random() < .16 ? .3 : (busy ? 1.6 : 2.2) + Math.random() * 3.6; } shut += dt; const b = shut < .075 ? shut / .075 : shut < .115 ? 1 : shut < .25 ? 1 - (shut - .115) / .135 : 0, close = Math.max(clamp(lid + Math.max(0, down) * .34, 0, .6), b);
      w.blink_l = Math.max(w.blink_l, close); w.blink_r = Math.max(w.blink_r, close); w.wide = Math.max(w.wide, -down * .42) * (1 - close); for (const k of SHAPES) now[k] = clamp(w[k], 0, 1.1);
      const old = rich ? null : [Math.max(now.blink_l, now.blink_r), now.open, clamp(now.smile + now.ee * .4 - now.frown * .3, 0, 1), clamp(now.brow_up + now.brow_sad * .5, 0, 1)];
      for (const m of parts) { const I = m.morphTargetInfluences, ix = map.get(m); for (let i = 0; i < names.length; i++) if (ix[i] >= 0) I[ix[i]] = rich ? now[names[i]] : old[i]; }
    }
  };
  return F;
}

/* ---------- bones turned about axes of the figure's own frame, on top of the running clip. before() takes last frame's turns out again, so nothing adds up ---------- */
export function poser(root, model) {
  const q0 = new THREE.Quaternion(), q1 = new THREE.Quaternion(), q2 = new THREE.Quaternion(), q3 = new THREE.Quaternion(), v = new THREE.Vector3(), was = new Map();
  return {
    bone: n => model.getObjectByName(n) || model.getObjectByName(n.replace('.', '')) || null,
    before() { for (const [b, q] of was) b.quaternion.copy(q); was.clear(); },
    spin(b, ax, ang) { if (!b || !ang) return; if (!was.has(b)) was.set(b, b.quaternion.clone()); b.quaternion.multiply(q2.setFromAxisAngle(ax, ang)); },      // around an axis of its own, e.g. a lid
    turn(b, ax, ang) { if (!b || !ang) return; if (!was.has(b)) was.set(b, b.quaternion.clone()); b.parent.getWorldQuaternion(q0); root.getWorldQuaternion(q1); v.copy(ax).applyQuaternion(q1); q2.setFromAxisAngle(v, ang); q3.copy(q0).invert().multiply(q2).multiply(q0); b.quaternion.premultiply(q3); b.updateWorldMatrix(false, false); }
  };
}
