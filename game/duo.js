/* The two main characters: the player and their dog.
   Everything that can stand alone lives here, main.js only calls the small functions returned by createDuo():
   profile (names, clothes) · look (visible model parts) · actor (model + clips) · stage (title, sheet, ending) ·
   companion (follow, sit, pet, search, fetch) · paw menu · sheet "You and your friends" · old post and sea chest.
   A missing model, part, clip or text never breaks the game: every piece has a fallback. */
import * as THREE from './lib/three.js';
import { mergeGeometries } from './lib/three/utils/BufferGeometryUtils.js';
import * as SkeletonUtils from './lib/three/utils/SkeletonUtils.js';
import { LITE } from './gfx/core.js';
import { KEY, asPeople, keyLight, kindOf, skinLife, wetLook } from './gfx/people.js';
import { dressUp, keyOf, patch } from './gfx/figures.js';
import { coat, growFur, shells } from './gfx/fur.js';
import { createLiving } from './gfx/living.js';
import { growHair, isHair, layers, scalp, strands } from './gfx/hair.js';

const $ = s => document.querySelector(s);
const clamp = (x, a, b) => Math.max(a, Math.min(b, x)), mix = (a, b, k) => a + (b - a) * k, RAD = Math.PI / 180;
const wrap = a => Math.atan2(Math.sin(a), Math.cos(a));            // any angle -> -PI ... PI
export const CALM = matchMedia('(prefers-reduced-motion: reduce)');

/* ================= profile: names and clothes, kept only on this device ================= */
const PKEY = 'esvedra-duo', LETTERS = 16;
const PICKS = { outfit: ['island', 'gala'], hat: ['none', 'cap', 'black'], glasses: ['on', 'off'], neck: ['collar', 'bow'] };
const DEFAULT = { you: 'Ferrer', dog: 'Happy', cat: 'Bagheera' };
export const profile = { you: '', dog: '', cat: '', outfit: 'island', hat: 'none', glasses: 'on', neck: 'collar' };
const letters = s => typeof Intl !== 'undefined' && Intl.Segmenter ? Array.from(new Intl.Segmenter().segment(s), g => g.segment) : Array.from(s);
// what may be typed: no control, direction or invisible characters, no towers of accents, 16 characters (an emoji counts as one)
const limit = s => { const a = letters(String(s ?? '').normalize('NFC').replace(/[\p{Cc}\p{Cs}\p{Zl}\p{Zp}\u200b\u200e\u200f\u202a-\u202e\u2060-\u2069\ufeff]/gu, ' ').replace(/(\p{M}{3})\p{M}+/gu, '$1')).slice(0, LETTERS); while (a.join('').length > 180) a.pop(); return a.join(''); };
export const cleanName = s => limit(s).replace(/\s+/g, ' ').trim();
try {
  const p = JSON.parse(localStorage.getItem(PKEY)) || {};
  profile.you = cleanName(p.you); profile.dog = cleanName(p.dog); profile.cat = cleanName(p.cat);
  for (const k in PICKS) if (PICKS[k].includes(p[k])) profile[k] = p[k];
} catch (e) { /* no storage or damaged entry: defaults */ }
const store = () => { try { localStorage.setItem(PKEY, JSON.stringify(profile)); } catch (e) { /* names last for this visit only */ } };

/* ================= texts: {you}, {dog} and {cat} fill themselves in ================= */
export const esc = s => String(s).replace(/[&<>"'`]/g, c => `&#${c.charCodeAt(0)};`);
const nameOf = k => profile[k] || DEFAULT[k];
// one pass over the template, so braces inside a typed name stay harmless. html = true: names are escaped for innerHTML
export function fillText(v, vars, html) {
  if (typeof v === 'string') return v.replace(/\{(\w+)\}/g, (_, k) => vars && vars[k] != null ? vars[k] : k in DEFAULT ? (html ? esc(nameOf(k)) : nameOf(k)) : '');
  return Array.isArray(v) ? v.map(x => fillText(x, vars, html)) : v;
}

/* ================= look: parts of the models are shown and hidden by material name ================= */
const RULES = {
  hero: [[/^hero_(skin_gala|jacket|shirt_black|pendant)/, p => p.outfit === 'gala'], [/^hero_(skin_island|tee(?!th)|shirt|straps|chain)/, p => p.outfit !== 'gala'],
    [/^hero_hair_top/, p => p.hat === 'none'], [/^hero_cap/, p => p.hat === 'cap'], [/^hero_hat/, p => p.hat === 'black'], [/^hero_glasses/, p => p.glasses === 'on']],
  dog: [[/^dog_(collar|ring)/, p => p.neck !== 'bow'], [/^dog_bow/, p => p.neck === 'bow']]
};
const matOf = m => (Array.isArray(m.material) ? m.material[0] : m.material) || {};
function dress(kind, parts) {
  const has = re => parts.some(m => re.test(matOf(m).name || '')), p = { ...profile };
  // a choice whose parts are missing in the model falls back to the other one: nobody ever stands there without clothes
  if (kind === 'hero') {
    const gala = has(/^hero_(jacket|shirt_black)/), island = has(/^hero_(tee(?!th)|shirt(?!_black))/);
    if (p.outfit === 'gala' ? !gala && island : !island && gala) p.outfit = gala ? 'gala' : 'island';
    if ((p.hat === 'cap' && !has(/^hero_cap/)) || (p.hat === 'black' && !has(/^hero_hat/))) p.hat = 'none';
  } else if (p.neck === 'bow' && !has(/^dog_bow/)) p.neck = 'collar';
  for (const m of parts) { const r = RULES[kind].find(([re]) => re.test(matOf(m).name || '')); m.visible = !r || r[1](p); }
}

/* ================= soft warm key light, only on the two of them, only in title, sheet and ending ================= */
// built into their materials, so the world pays nothing for it and nothing has to be recompiled when it goes on or off
export const SOAKED = { hero: { value: 0 }, dog: { value: 0 } };      // how wet the two are (0 .. 1), moods.js counts
function tune(mt, who, U) {
  if (!mt || mt.userData.duo) return; mt.userData.duo = true;
  mt.envMapIntensity = .9; mt.defines = { ...mt.defines, ENV_NOOCC: '', ENV_SOAK: '.45' }; if (mt.alphaTest > 0) { mt.transparent = false; mt.depthWrite = true; }   // gfx/core.js: no contact shadow on themselves, rain wets them a little
  if (mt.isMeshStandardMaterial) { const fur = U.fur && /^dog_coat/.test(mt.name) && (/shell/.test(mt.name) ? 2 : 1), short = mt.name === 'hero_scalp', kind = fur ? 'COAT' : short ? 'HAIR' : kindOf(mt.name); mt.onBeforeCompile = sh => { patch(sh, mt.name, U); if (fur) coat(sh, fur > 1); if (short) scalp(sh); if (isHair(mt.name)) strands(sh); if (/^hero_skin/.test(mt.name) && !LITE) skinLife(sh); keyLight(sh); wetLook(sh, SOAKED[who], kind); sh.fragmentShader = asPeople(sh.fragmentShader, kind); }; mt.customProgramCacheKey = () => 'duo-key' + kind + (fur || '') + (short || isHair(mt.name) ? mt.name : '') + keyOf(mt.name); }
}

/* ================= actor: model + clips ================= */
// natural speeds of the clips in m/s; the time scale follows the real speed, so feet and paws do not slide
const GAIT = { hero: { walk: 1.49, run: 3.56, runAt: 2.9, slow: .4, fast: 1.85, long: .5, most: 1.6, gain: .95 }, dog: { walk: 1.35, run: 4.5, sniff: .5, runAt: 3.1, slow: .5, fast: 1.8, long: .5, most: 1.5, gain: .9 } };
// whoever runs fast takes longer steps, not only quicker ones: the swing of legs and arms about its middle grows with the pace [bone, share]. So the standing foot still rests on the ground and nobody patters
const LONG = { hero: [['thigh_l', 1], ['thigh_r', 1], ['calf_l', .4], ['calf_r', .4], ['foot_l', .3], ['foot_r', .3], ['upperarm_l', .7], ['upperarm_r', .7]], dog: [['thigh.L', 1], ['thigh.R', 1], ['shin.L', .4], ['shin.R', .4], ['scap.L', .8], ['scap.R', .8], ['humer.L', .8], ['humer.R', .8], ['fore.L', .4], ['fore.R', .4], ['spine', .5], ['chest', .5]] };
const NEXT = { listen: 'idle', talk: 'listen', pet: 'crouch', crouch: 'idle', throw: 'idle', sit: 'idle', run: 'walk', walk: 'idle', sniff: 'idle' }, GEST = /^(greet|point|shrug|think|laugh|offer|take|no|rest_\w+)$/, ONCE = /^(throw|jump|land|roll|vault|up|hop|greet|point|shrug|think|laugh|offer|take|no|rest_\w+)$|_(in|out)$/, FADE = { land: .06, roll: .1, vault: .1, jump: .08, up: .12, hop: .1, dive: .22, fall: .2 };      // parkour.js names the clip in `act`; turnNo changes when the same one begins again
const MOUTH = new THREE.Vector3(0, .52, .53);                         // of the dog in his rest pose, model space

// keeps soles, knees, paws and claws on the ground while two clips blend (from the pose worker, hero/poses/ground.js): joint turns are blended, not foot positions,
// so half way between standing and squatting the feet would sink into the ground. Clips named in `air` may leave the ground, but nothing ever goes below it
const PAW = { fpaw: [[.01, 0], [.058, 0], [.08, .0066]], hpaw: [[.012, 0], [.067, 0], [.091, .0066]] };      // underside of a paw: [forward from the joint, height]: heel pad, toe pads, claws
function groundLock(model, acts, air = ['run'], max = .5) {      // share: 0 while climbing, where feet have other ground
  const base = model.position.y, sole = clamp(base, 0, .06), pts = [], v = new THREE.Vector3(), inv = new THREE.Matrix4(), B = n => model.getObjectByName(n) || model.getObjectByName(n.replace('.', ''));
  model.updateWorldMatrix(true, true); inv.copy(model.matrixWorld).invert();
  const rest = b => v.setFromMatrixPosition(b.matrixWorld).applyMatrix4(inv).clone(), add = (b, p, off = 0) => pts.push({ b, off, l: b.worldToLocal(p.clone().applyMatrix4(model.matrixWorld)) });
  for (const s of ['l', 'r']) {
    const f = B('foot_' + s), t = B('ball_' + s), k = B('calf_' + s); if (!f || !t) continue;
    const F = rest(f), T = rest(t); add(f, F.clone().setY(0).add({ x: 0, y: 0, z: -.076 })); add(t, T.clone().setY(0)); add(t, T.clone().setY(0).add({ x: 0, y: 0, z: .054 }));
    if (k) add(k, rest(k).add({ x: 0, y: -.035, z: .05 }), sole);      // the knee has no boot sole: it may reach the real ground
  }
  for (const s of ['.L', '.R']) for (const n in PAW) { const b = B(n + s); if (!b) continue; const P = rest(b); for (const [z, y] of PAW[n]) add(b, P.clone().setY(y).add({ x: 0, y: 0, z })); }
  return (share = 1) => {
    let a = 0, g = 0; for (const n in acts) { const e = acts[n].isRunning() || acts[n].paused ? acts[n].getEffectiveWeight() : 0; g += e; if (air.includes(n)) a += e; }
    model.position.y = base; model.updateWorldMatrix(true, true); inv.copy(model.matrixWorld).invert(); let lo = Infinity; for (const p of pts) lo = Math.min(lo, v.copy(p.l).applyMatrix4(p.b.matrixWorld).applyMatrix4(inv).y + p.off);
    if (isFinite(lo) && g > 0) model.position.y = base - clamp(lo, -max, max) * (lo < 0 ? 1 : 1 - a / g) * model.scale.y * share;
  };
}

// the right palm goes to a place in the world (k 0..1): shoulder and elbow follow, the hand keeps its direction. Gives back what puts the clip in its place again
const _a = Array.from({ length: 7 }, () => new THREE.Vector3()), _q = Array.from({ length: 8 }, () => new THREE.Quaternion());
function reachArm(up, low, hand, palm, to, k) {
  const [S, E, W, T, u, w, axis] = _a, [qc, qu, ql, qh, bend, swing, inv, kept] = _q; up.getWorldPosition(S); low.getWorldPosition(E); hand.getWorldPosition(W); palm(T); u.copy(W).sub(T); T.lerp(to, k).add(u);
  up.parent.getWorldQuaternion(qc); up.getWorldQuaternion(qu); low.getWorldQuaternion(ql); hand.getWorldQuaternion(qh); const back = [up, low, hand].map(b => [b, b.quaternion.clone()]);
  u.copy(S).sub(E); w.copy(W).sub(E); const a = u.length(), b = w.length(), d = clamp(S.distanceTo(T), Math.abs(a - b) + .02, a + b - .006), had = u.angleTo(w); axis.crossVectors(u, w); if (axis.lengthSq() < 1e-8) return back; axis.normalize();
  bend.setFromAxisAngle(axis, Math.acos(clamp((a * a + b * b - d * d) / (2 * a * b), -1, 1)) - had); w.applyQuaternion(bend).add(E).sub(S).normalize(); swing.setFromUnitVectors(w, u.copy(T).sub(S).normalize());
  up.quaternion.copy(kept.copy(qc).invert().multiply(swing).multiply(qu)); low.quaternion.copy(kept.copy(qu).invert().multiply(bend).multiply(ql)); hand.quaternion.copy(inv.copy(swing).multiply(bend).multiply(ql).invert().multiply(qh)); return back;
}
function makeActor(gltf, kind, standIn) {
  if (!gltf || !gltf.scene) { // the file did not load: simple figure from the first version
    const s = standIn(), at = (v, x, y, z) => s.root.localToWorld(v.set(x, y, z));
    return { ...s, kind, real: false, pose: null, parts: [], dress() {}, tilt() {}, seconds: () => 0, reach() {}, hand: v => at(v, -.3, 1.1, .25), mouth: v => at(v, 0, .55, .6) };
  }
  const root = new THREE.Group(), model = SkeletonUtils.clone(gltf.scene), parts = []; root.add(model); model.updateMatrixWorld(true); const U = dressUp(model); U.fur = growFur(model); U.hair = growHair(model);
  model.traverse(m => {
    if (!m.isMesh) return; parts.push(m); (Array.isArray(m.material) ? m.material : [m.material]).forEach(mt => tune(mt, kind, U)); const n = matOf(m).name || '';
    m.receiveShadow = true; m.castShadow = !/lashes|brows|lens|beard|chain|eyes|glasses|hair_top_soft|hair_top_2|rings|tee|watch/.test(n); m.frustumCulled = false; if (/lens/.test(n)) m.renderOrder = 2;
  });
  shells(U.fur, mt => tune(mt, kind, U)); layers(U.hair, mt => tune(mt, kind, U));
  { const bb = new THREE.Box3().setFromObject(model); if (isFinite(bb.min.y) && Math.abs(bb.min.y) > .02 && Math.abs(bb.min.y) < .3) model.position.y -= bb.min.y; }
  model.updateMatrixWorld(true);
  const bone = n => model.getObjectByName(n), headB = bone('head'), handB = bone('hand_r'), palmB = bone('middle_01_r');
  const mouthL = headB && kind === 'dog' ? headB.worldToLocal(model.localToWorld(MOUTH.clone())) : null;
  const mixer = new THREE.AnimationMixer(model), acts = {}, G = GAIT[kind];
  for (const c of gltf.animations || []) acts[c.name] = mixer.clipAction(c);
  const lock = groundLock(model, acts), known = n => { while (n && !acts[n]) n = NEXT[n]; return n || null; };
  // the middle of each swing, taken from the clip itself
  const long = (() => {
    const clip = acts.run && acts.run.getClip(), out = []; if (!clip) return out;
    for (const [n, share] of LONG[kind]) { const b = bone(n) || bone(n.replace('.', '')), tr = b && clip.tracks.find(t => t.name === b.name + '.quaternion'); if (!tr) continue; const m = new THREE.Quaternion(0, 0, 0, 0), v = tr.values; for (let i = 0; i < v.length; i += 4) { const s = m.x * v[i] + m.y * v[i + 1] + m.z * v[i + 2] + m.w * v[i + 3] < 0 ? -1 : 1; m.set(m.x + s * v[i], m.y + s * v[i + 1], m.z + s * v[i + 2], m.w + s * v[i + 3]); } out.push({ b, share, mid: m.normalize(), was: new THREE.Quaternion(), q: new THREE.Quaternion() }); }
    return out;
  })(); let far = 1, stretched = false;
  const armB = ['upperarm_r', 'lowerarm_r', 'hand_r'].map(bone); let bent = null;
  let cur = null, want = null, wait = 0, firm = 1, no = 0;
  const start = (n, fade) => {
    const a = acts[n], old = acts[cur], once = ONCE.test(n); if (!a) return 0;
    a.reset(); a.setLoop(once ? THREE.LoopOnce : THREE.LoopRepeat, once ? 1 : Infinity); a.clampWhenFinished = once; a.timeScale = 1; a.play();
    if (old && old !== a) a.crossFadeFrom(old, fade, false); cur = n; return a.getClip().duration;
  };
  // the way into and out of a pose is an own clip when the model has one (crouch_in, pet_out ...)
  const show = (name, fade, direct) => {
    const n = known(name); if (!n || n === want) return; want = n; const from = (cur || '').replace(/_(in|out)$/, '');
    const way = direct || from === n ? null : acts[n + '_in'] ? n + '_in' : acts[from + '_out'] ? from + '_out' : null;
    if (way) wait = start(way, fade) - .08; else { wait = 0; start(n, fade); }
  };
  const A = {
    root, model, parts, acts, kind, real: true, U, pose: null, act: null, rate: 1, turnNo: 0,
    // one gesture during a talk; the feet stay where they are
    doing: () => A.act,
    gesture(n) { if (!acts[n] || A.act) return false; A.act = n; A.turnNo++; A.rate = 1; A.left = acts[n].getClip().duration - .3; return true; },
    dress: () => dress(kind, parts), seconds: n => acts[n] ? acts[n].getClip().duration : 0, tilt: a => { model.rotation.x = -a; },
    anim(dt, speed = 0, sit = false) {
      if (A.act && A.act.startsWith('rest_') && (speed > .25 || A.pose)) { A.act = null; want = null; }      // whoever walks on stops stretching
      const act = A.act && acts[A.act] ? A.act : null; if (act) { if (act !== want || A.turnNo !== no && ONCE.test(act)) { want = act; wait = 0; start(act, FADE[act] || .16); if (A.skip) acts[act].time = A.skip; } no = A.turnNo; acts[act].timeScale = A.rate ?? 1; }
      if (act && GEST.test(act) && (A.left -= dt) < 0) { A.act = null; want = null; }
      firm = clamp(firm + (act && !GEST.test(act) ? -dt : dt) / .15, 0, 1); const nose = A.pose === 'sniff', pose = nose && !acts.sniff ? null : A.pose;                                   // sniffing is a slow walk, everything else stands still
      if (act) { /* it plays already */ } else if (pose && (nose || speed < .25)) show(pose, .25, nose); else show(speed > G.runAt ? 'run' : speed > .25 ? 'walk' : sit ? 'sit' : 'idle', sit ? .3 : .22, speed > .25);
      if (acts.sniff) acts.sniff.timeScale = clamp(speed / G.sniff, .25, 1.6);
      if (acts.walk) acts.walk.timeScale = clamp(speed / G.walk, G.slow, G.fast); if (acts.run) { far = A.far || clamp(1 + (speed / G.run - 1) * G.long, 1, G.most); acts.run.timeScale = clamp(speed / (G.run * (1 + (far - 1) * G.gain)), .75, G.fast); }
      if (wait > 0 && (wait -= dt) <= 0) start(want, .1);
      if (bent) { for (const [b, q] of bent) b.quaternion.copy(q); bent = null; } live.before();
      if (stretched) { for (const o of long) o.b.quaternion.copy(o.was); stretched = false; }
      mixer.update(dt); const k = acts.run && acts.run.isRunning() ? acts.run.getEffectiveWeight() * (far - 1) : 0;
      if (k > .01) { stretched = true; for (const o of long) { o.was.copy(o.b.quaternion); o.b.quaternion.copy(o.q.copy(o.mid).slerp(o.was, 1 + k * o.share)); } }
      lock(firm); live.after(dt, speed, firm, !act && !pose && !sit);
    },
    hand(v) { if (!handB) return root.localToWorld(v.set(-.3, 1.1, .25)); handB.getWorldPosition(v); if (palmB) { const w = palmB.getWorldPosition(new THREE.Vector3()).sub(v); v.addScaledVector(w, 1.05); } return v; },
    reach(to, k) { if (k > .001 && armB.every(Boolean)) bent = reachArm(...armB, v => A.hand(v), to, k); },
    mouth(v) { return mouthL ? headB.localToWorld(v.copy(mouthL)) : root.localToWorld(v.copy(MOUTH)); }
  };
  const live = createLiving(A, reachArm, () => CALM.matches);
  A.dress(); A.anim(0); return A;
}

/* ================= props: opened chain at the old post, sea chest, leather ball ================= */
function tint(geo, m) { const g = geo.index ? geo.toNonIndexed() : geo; if (m) g.applyMatrix4(m); for (const k of Object.keys(g.attributes)) if (!['position', 'normal', 'uv'].includes(k)) g.deleteAttribute(k); return g; }
const put = (geo, x, y, z, rx = 0, ry = 0, rz = 0) => tint(geo, new THREE.Matrix4().compose(new THREE.Vector3(x, y, z), new THREE.Quaternion().setFromEuler(new THREE.Euler(rx, ry, rz)), new THREE.Vector3(1, 1, 1)));
const solid = (list, mat, parent) => { const m = new THREE.Mesh(mergeGeometries(list), mat); m.castShadow = m.receiveShadow = true; parent.add(m); return m; };
// the chain nobody needs any more: from the post down to the ground, an open collar ring at the end
function makeOpenChain(post, H) {
  const N = 26, m = new THREE.InstancedMesh(new THREE.TorusGeometry(.034, .0095, 5, 10), new THREE.MeshStandardMaterial({ color: '#7a4a2c', roughness: .75, metalness: .55 }), N), M = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), one = new THREE.Vector3(1, 1, 1);
  const pts = [[.09, .62, .1], [.17, .3, .16], [.26, .05, .24], [.45, .02, .42], [.72, .02, .38], [.92, .02, .58], [1.18, .02, .6]].map(([x, y, z]) => new THREE.Vector3(x, y > .1 ? y : y + H(post.position.x + x, post.position.z + z) - post.position.y, z));
  const c = new THREE.CatmullRomCurve3(pts), T = new THREE.Vector3();
  for (let i = 0; i < N; i++) { const p = c.getPointAt(i / (N - 1)); c.getTangentAt(i / (N - 1), T); e.set(i % 2 ? Math.PI / 2 : 0, Math.atan2(-T.z, T.x), Math.asin(clamp(T.y, -1, 1)), 'YZX'); q.setFromEuler(e); m.setMatrixAt(i, M.compose(p, q, one)); }
  m.castShadow = true; post.add(m);
  const ring = new THREE.Mesh(new THREE.TorusGeometry(.085, .013, 7, 26, 5.1), m.material), end = pts[pts.length - 1]; ring.rotation.set(-Math.PI / 2, 0, 2.2); ring.position.set(end.x + .1, end.y, end.z + .02); ring.castShadow = true; post.add(ring);
}
function makeChest({ TX, canvasTex }) {
  const root = new THREE.Group(), lid = new THREE.Group(), W = .98, Hh = .4, D = .54, R = D / 2;
  const wood = new THREE.MeshStandardMaterial({ map: TX.wood, color: '#c9b9a4', roughness: .88 }), iron = new THREE.MeshStandardMaterial({ color: '#4a4038', roughness: .55, metalness: .75 }), inside = new THREE.MeshStandardMaterial({ color: '#2a1c12', roughness: .95, side: THREE.DoubleSide });
  const box = (w, h, d, x, y, z) => put(new THREE.BoxGeometry(w, h, d), x, y, z);
  solid([box(W, Hh, .04, 0, Hh / 2 + .03, D / 2 - .02), box(W, Hh, .04, 0, Hh / 2 + .03, -D / 2 + .02), box(.04, Hh, D - .08, -W / 2 + .02, Hh / 2 + .03, 0), box(.04, Hh, D - .08, W / 2 - .02, Hh / 2 + .03, 0), box(W + .04, .05, D + .04, 0, .03, 0)], wood, root);
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(W - .08, D - .08).rotateX(-Math.PI / 2), inside); floor.position.y = .12; floor.receiveShadow = true; root.add(floor);
  const straps = [-.36, 0, .36], bands = []; for (const x of straps) bands.push(box(.055, Hh, .012, x, Hh / 2 + .03, D / 2 + .004), box(.055, Hh, .012, x, Hh / 2 + .03, -D / 2 - .004));
  for (const x of [-W / 2, W / 2]) for (const z of [-D / 2, D / 2]) bands.push(box(.05, Hh, .05, x * .985, Hh / 2 + .03, z * .975));
  bands.push(box(.17, .19, .02, 0, Hh - .06, D / 2 + .014)); for (const s of [-1, 1]) bands.push(put(new THREE.TorusGeometry(.07, .012, 6, 16, Math.PI), s * (W / 2 + .012), .27, 0, Math.PI, Math.PI / 2, 0));
  solid(bands, iron, root);
  const hole = new THREE.Mesh(mergeGeometries([put(new THREE.CircleGeometry(.017, 14), 0, .012, 0), put(new THREE.PlaneGeometry(.014, .045), 0, -.014, 0)]), new THREE.MeshBasicMaterial({ color: '#0c0806' })); hole.position.set(0, Hh - .06, D / 2 + .0255); root.add(hole);
  // the name somebody scratched beside the keyhole
  const tx = canvasTex(256, 80, (g, w, h) => { g.clearRect(0, 0, w, h); g.lineCap = 'round'; const L = { F: [[0, 1, 0, 0], [0, 0, .62, 0], [0, .48, .5, .48]], E: [[0, 1, 0, 0], [0, 0, .62, 0], [0, .5, .5, .5], [0, 1, .62, 1]], R: [[0, 1, 0, 0], [0, 0, .5, .08], [.5, .08, .55, .4], [.55, .4, 0, .52], [.15, .52, .62, 1]] }; let x = 16; [...'FERRER'].forEach((ch, i) => { for (const [a, b, c, d] of L[ch]) for (const [o, col, lw] of [[1.6, 'rgba(30,18,8,.75)', 5], [0, 'rgba(236,214,176,.95)', 3.4]]) { g.strokeStyle = col; g.lineWidth = lw; g.beginPath(); g.moveTo(x + a * 30 + o, 18 + b * 40 + o + (i % 2 ? 3 : 0)); g.lineTo(x + c * 30 + o, 18 + d * 40 + o - (i % 3)); g.stroke(); } x += 38; }); }, 1);
  const scratch = new THREE.Mesh(new THREE.PlaneGeometry(.27, .085), new THREE.MeshStandardMaterial({ map: tx, transparent: true, roughness: .9, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 })); scratch.position.set(.215, Hh - .1, D / 2 + .003); scratch.rotation.z = -.04; root.add(scratch);
  // lid: half barrel, turns around the upper back edge
  lid.position.set(0, Hh + .035, -D / 2); root.add(lid); const half = (r, w, x) => { const g = new THREE.CylinderGeometry(r, r, w, 20, 1, false, -Math.PI / 2, Math.PI); g.rotateZ(Math.PI / 2); g.scale(1, .72, 1); return tint(g, new THREE.Matrix4().makeTranslation(x, 0, D / 2)); };
  const top = solid([half(R + .005, W, 0), put(new THREE.BoxGeometry(W + .02, .035, D + .02), 0, .012, D / 2)], wood, lid); top.material = wood;
  solid([...straps.map(x => half(R + .016, .055, x)), box(.09, .12, .018, 0, -.02, D + .016)], iron, lid);
  // the note, visible once the lid is open
  const note = new THREE.Mesh(new THREE.PlaneGeometry(.3, .22, 5, 1), new THREE.MeshStandardMaterial({ map: TX.paper, roughness: .85, side: THREE.DoubleSide, emissive: '#ffe2a0', emissiveIntensity: .12 })); { const a = note.geometry.attributes.position; for (let i = 0; i < a.count; i++) a.setZ(i, Math.sin(a.getX(i) * 9) * .025); note.geometry.computeVertexNormals(); } note.rotation.set(-1.15, 0, .2); note.position.set(-.12, .27, -.02); note.castShadow = true; root.add(note);
  return { root, lid, note, open: k => { lid.rotation.x = -1.95 * k; note.visible = k > .05; } };
}
export function makeBall(canvasTex) {
  const tx = canvasTex(256, 128, (g, w, h) => {
    g.fillStyle = '#9a5a30'; g.fillRect(0, 0, w, h); for (let i = 0; i < 900; i++) { g.fillStyle = `rgba(${40 + Math.random() * 120},${20 + Math.random() * 60},10,.12)`; g.beginPath(); g.arc(Math.random() * w, Math.random() * h, 1 + Math.random() * 5, 0, 7); g.fill(); }
    g.lineCap = 'round'; for (const x of [0, 64, 128, 192, 256]) { g.strokeStyle = '#4a2612'; g.lineWidth = 3; g.beginPath(); g.moveTo(x, 0); g.lineTo(x, h); g.stroke(); g.strokeStyle = '#ead2a2'; g.lineWidth = 2; for (let y = 6; y < h; y += 9) { g.beginPath(); g.moveTo(x - 5, y); g.lineTo(x + 5, y + 3); g.stroke(); } }
  }, 1);
  const m = new THREE.Mesh(new THREE.SphereGeometry(.058, 22, 16), new THREE.MeshStandardMaterial({ map: tx, roughness: .72 })); m.castShadow = true; m.visible = false; return m;
}

/* ================= shared scenes: positions of the dog relative to the person (hero/poses/stage.json) ================= */
const PLACE = { crouch: { x: -.43, z: .55, yaw: -15, clip: 'sit' }, pet: { x: -.63, z: .24, yaw: 8, clip: 'pet' } };
const beside = (p, yaw, o) => [p.x + o.x * Math.cos(yaw) + o.z * Math.sin(yaw), p.z - o.x * Math.sin(yaw) + o.z * Math.cos(yaw)];

// The last picture: the two beside a small fire on the beach, behind them the island under the first stars. The camera stands low, so that the summit rises over their heads.
// fire: metres to the right and towards the camera, as seen in the picture. key: glow of the fire on the pair, rim: the last light of the sky. fit: what has to be seen, wide: how far a wide window looks to the right
export const EVENING = { hour: .92, az: .2, eye: .4, fit: { x: -.1, y: .84, w: 2.15, h: 1.92 }, wide: .62, fire: [.92, .34], key: [1, .58, .27], keyK: .9, rim: [.5, .62, 1], rimK: .6, lamp: .16 };
const BYDAY = { key: [1, .86, .68], keyK: 2.1, from: [.5, .55, .8], rim: [1, .7, .42], rimK: .55, back: [-.75, .45, .15] };

export function createDuo(host) {
  const { world, cave, H, t, tRaw } = host, V = new THREE.Vector3(), V2 = new THREE.Vector3();
  let friend = null;      // the cat (friend.js)
  const F = () => host.F, me = () => host.feet || host.player.root.position, dog = () => host.dog, inCave = () => host.active === cave;
  const actor = kind => Object.assign(makeActor(host.GLB[kind], kind, host.standIn[kind]), { ground: host.groundY });
  const pickLine = (() => { const last = {}; return key => { const L = [].concat(t(key) || []); if (!L.length) return ''; let i = Math.floor(Math.random() * L.length); if (i === last[key]) i = (i + 1) % L.length; last[key] = i; return L[i]; }; })();

  /* ---------- a short line that closes itself ---------- */
  const wEl = $('#whisper'); let wLeft = 0;
  const hush = () => { wLeft = 0; wEl.textContent = ''; };
  function whisper(html) { if (!html) return; host.hideSheet(); wEl.innerHTML = `<p class="soft">${html}</p>`; wLeft = 2.4 + html.length * .055; }
  // small talk is what nobody has asked for: the cat, her presents, a remark about the weather. There is one clock for all of it (friend.js, moods.js), or every one of them speaks in turn and the player gets no rest:
  // long pauses, and never on the heels of another text, whether that was an answer, a card, a banner or a message
  const PAUSE = 75, BREATH = 10; let chatT = PAUSE - 35, restT = 0;
  const mayChat = (pause = PAUSE) => chatT > pause && restT > BREATH, chat = html => { whisper(html); chatT = 0; };

  /* ================= stage: title, sheet and ending play on the beach of Cala d'Hort, with their own pair ================= */
  // the pair of the running game never moves for it, so the saved position stays what it is
  const stage = (() => {
    const SPOT = { x: 2, z: 9.5 }, PIVOT = { x: -.28, z: .1 }, DIST = 3.9;
    const FIT = { pair: { x: -.3, y: .9, w: 1.6, h: 2.2 }, wide: { x: -.3, y: 1.02, w: 1.6, h: 2.45 }, face: { x: 0, y: 1.68, w: .62, h: .62 }, body: { x: -.05, y: 1.2, w: 1.2, h: 1.42 }, dog: { x: -.63, y: .52, w: .8, h: .86 }, cat: { x: .40, y: .34, w: .74, h: .74 }, end: EVENING.fit };
    const group = new THREE.Group(); group.visible = false; world.add(group); let puss = null;      // the cat of these pictures (friend.js), or null
    const lens = { x: 0, y: 0, w: 1, h: 1, l: 0, t: 0, rw: 1, rh: 1, ok: false }; let you = null, pal = null, mode = null, clock = 0, spin = 0, spinTo = 0, come = 0, film = null, look = 'pair', lookT = 0, sun = null, wide = null;
    const at = new THREE.Vector3(SPOT.x, 0, SPOT.z);
    function build() { if (you) return; you = actor('hero'); pal = actor('dog'); group.add(you.root, pal.root); puss = friend && friend.sitter(group, PIVOT); if (puss) { FIT.pair = { x: -.17, y: .9, w: 1.86, h: 2.2 }; FIT.wide = { ...FIT.wide, x: -.17, w: 1.86 }; } at.y = H(SPOT.x, SPOT.z); }
    const placePal = o => { pal.root.position.set(o.x - PIVOT.x, 0, o.z - PIVOT.z); pal.root.rotation.y = o.yaw * RAD; };
    // right and towards the camera of the last picture -> east and south
    const seen = (r, n) => { const c = Math.cos(EVENING.az), s = Math.sin(EVENING.az); return [r * c + n * s, n * c - r * s]; }, hearth = () => { const [x, z] = seen(...EVENING.fire); return [SPOT.x + x, SPOT.z + z]; };
    function light(on) {
      const E = EVENING, [kx, kz] = seen(.9, .55), [bx, bz] = seen(-.7, -.6), L = on === 'end' ? { ...E, from: [kx, .2, kz], back: [bx, .5, bz] } : BYDAY;
      KEY.duoKeyDir.value.set(...L.from).normalize(); KEY.duoRimDir.value.set(...L.back).normalize(); KEY.duoKeyCol.value.setRGB(...L.key).multiplyScalar(on ? L.keyK : 0); KEY.duoRimCol.value.setRGB(...L.rim).multiplyScalar(on ? L.rimK : 0);
      if (!sun) { sun = host.sun(); wide = { r: sun.shadow.camera.right, bias: sun.shadow.normalBias }; }                 // finer shadows for the close view
      const c = sun.shadow.camera, r = on ? 8 : wide.r; c.left = c.bottom = -r; c.right = c.top = r; c.updateProjectionMatrix(); sun.shadow.normalBias = on ? .02 : wide.bias;
    }
    function set(next) {
      if (next === mode) return; const was = mode; mode = next; S.on = !!next; film = null; if (S.burn) S.burn(next === 'end');
      if (!next) { group.visible = false; light(false); host.player.root.visible = dog().root.visible = true; if (friend) friend.stage(false); host.camera.clearViewOffset(); host.resize(); host.snapCamera(); return; }
      build(); group.visible = true; light(next); host.player.root.visible = dog().root.visible = false; if (friend) friend.stage(true); clock = 0; look = next === 'end' ? 'end' : 'pair'; lookT = 0; you.pose = pal.pose = null;
      if (next !== 'sheet') spin = spinTo = 0; if (!was || next === 'end' || was === 'end') lens.ok = false;
      you.root.position.set(-PIVOT.x, 0, -PIVOT.z); you.root.rotation.y = 0; placePal(next === 'end' ? PLACE.crouch : PLACE.pet); if (next === 'end') you.pose = 'crouch'; if (puss) puss.set(next);
    }
    function update(dt, tt) {
      if (!mode) return; clock += dt; const still = CALM.matches;
      if (mode === 'title' && !still) { const k = clock % 19; const on = k > 9 && k < 15.6; you.pose = on ? 'pet' : null; pal.pose = on && k > 9.7 ? 'pet' : null; } else if (mode !== 'end') you.pose = pal.pose = null;
      spin = still ? spinTo : mix(spin, spinTo, Math.min(1, dt * 5)); group.position.copy(at); group.rotation.y = .1 + spin + (mode === 'end' ? EVENING.az - .02 : 0);
      if (lookT > 0 && (lookT -= dt) <= 0) look = 'pair';
      you.anim(dt, 0); pal.anim(dt, 0, true);
      group.updateMatrixWorld(true); for (const a of [you, pal]) { a.root.getWorldPosition(V); a.root.position.y += H(V.x, V.z) - V.y; }   // the beach is not quite flat
      if (puss) puss.update(dt, tt, { petting: you.pose === 'pet', seen: look === 'cat' });
    }
    // The last picture before the last words has the whole screen. film: 0 the camera looks up to the stars .. 1 it has come down to the two
    const full = (W, Hh) => { const up = film === null ? 0 : 1 - (x => x * x * (3 - 2 * x))(clamp(film, 0, 1)), t = W < Hh; return { l: t ? -W * .045 : W * .1, t: Hh * ((t ? .47 : .15) + up * (t ? .62 : .95)), rw: t ? W : W * .8, rh: Hh * (t ? .4 : .72) }; };
    // the free part of the screen is a real element ([data-view]); the camera is shifted and scaled so that the pair fits into it
    function frame(camera, tt, dt) {
      const W = Math.max(1, innerWidth), Hh = Math.max(1, innerHeight), el = document.querySelector('.screen:not([hidden]) [data-view]') || document.querySelector('#title [data-view]'), r = el ? el.getBoundingClientRect() : null;
      const free = r && r.width > 30 && r.height > 30, box = free ? { l: r.left, t: r.top, rw: r.width, rh: r.height } : mode === 'end' ? full(W, Hh) : lens.ok ? lens : { l: 0, t: 0, rw: W, rh: Hh }, f = (look === 'pair' && mode === 'title' && box.rw > box.rh) || (look === 'end' && !(you.acts && you.acts.crouch)) ? FIT.wide : FIT[look], to = { x: f.x + (look === 'end' ? EVENING.wide * clamp(box.rw / box.rh - 1.2, 0, 1) : 0), y: f.y, w: f.w, h: f.h, l: box.l, t: box.t, rw: box.rw, rh: box.rh };
      const k = lens.ok && !CALM.matches && (free || mode !== 'end') ? 1 - Math.exp(-dt * (mode === 'end' ? 7 : 6)) : 1; for (const n in to) lens[n] = mix(lens[n], to[n], k); lens.ok = true;
      const sway = CALM.matches || mode === 'sheet' ? 0 : Math.sin(tt * .13) * .06, D = DIST, eye = at.y + (mode === 'end' ? EVENING.eye : .9), az = (mode === 'end' ? EVENING.az : .02) + sway;
      camera.position.set(at.x + Math.sin(az) * D, eye, at.z + Math.cos(az) * D); camera.position.y = Math.max(eye, H(camera.position.x, camera.position.z) + (mode === 'end' ? .3 : .4));
      camera.up.set(0, 1, 0); camera.lookAt(at.x, camera.position.y, at.z);
      // centre of the wanted box in units of tan(angle); it turns with the pair
      const a = group.rotation.y, bx = lens.x - PIVOT.x; V.set(at.x + bx * Math.cos(a), at.y + lens.y, at.z - bx * Math.sin(a)); camera.updateMatrixWorld(); V.applyMatrix4(camera.matrixWorldInverse);
      const uc = V.x / -V.z, vc = V.y / -V.z, s = Math.min(lens.rw * .96 / (lens.w / D), lens.rh * .97 / (lens.h / D));
      camera.fov = clamp(2 * Math.atan(Hh / 2 / s) / RAD, 6, 120); camera.aspect = W / Hh; const px = Hh / 2 / Math.tan(camera.fov * RAD / 2);
      camera.setViewOffset(W, Hh, W / 2 + uc * px - (lens.l + lens.rw / 2), Hh / 2 - vc * px - (lens.t + lens.rh / 2), W, Hh);
      if (come > 0) glide(camera, dt);
    }
    // the arrival after the film: a little closer, lower and from the side, then it glides into the usual place. It turns and moves around the pair, so the pair keeps its place in the picture
    const ARRIVE = 3.4, UP = new THREE.Vector3(0, 1, 0), Q0 = new THREE.Quaternion(), X = new THREE.Vector3(), O = new THREE.Vector3();
    function glide(camera, dt) {
      come = Math.max(0, come - dt / ARRIVE); if (!come) return; const k = .5 + .5 * Math.cos(Math.PI * Math.pow(1 - come, .8));      // most of the way is made when the light has gone, and it lands softly
      O.set(at.x, at.y + .95, at.z); X.copy(camera.position).sub(O).applyQuaternion(Q0.setFromAxisAngle(UP, .23 * k)).multiplyScalar(1 - .26 * k); camera.position.copy(O).add(X); camera.quaternion.premultiply(Q0);
      const low = Math.min(.28 * k, camera.position.y - H(camera.position.x, camera.position.z) - .3); if (low > 0) { const far = Math.hypot(X.x, X.z); camera.position.y -= low; camera.rotateX(Math.atan(low / far)); } camera.updateMatrixWorld();
    }
    const S = { on: false, at, hearth, set, update, frame, arrive() { if (!CALM.matches) come = 1; }, film(k) { film = k; }, get mode() { return mode; }, get pair() { return you ? { you, pal, group } : null; }, dress() { if (you) { you.dress(); pal.dress(); } }, turn(a = Math.PI) { spinTo += a; }, lookAt(what) { if (mode === 'sheet') { look = what; lookT = 4.5; } } };
    return S;
  })();

  /* ================= companion: what the dog does during play ================= */
  const C = { mode: 'follow', phase: '', t: 0, v: 0, rest: 0, lag: 0, side: -1, stuck: 0, pitch: 0, yaw: 0, zoom: 0, armed: true, goal: null, path: [], told: false, warned: false };
  const ball = makeBall(host.canvasTex), fly = { v: new THREE.Vector3(), bounces: 0, rest: false, left: 0 };
  function setMode(mode, phase = '') { if (C.mode === 'cat' && C.on && C.phase === 'do') C.on.end(); Object.assign(C, { mode, phase, t: 0, rest: 0, lag: 0, stuck: 0, hold: null, told: false, warned: false }); round.way = []; round.wait = 0; host.player.pose = null; dog().pose = null; if (mode !== 'fetch' && !(mode === 'follow' && ball.visible && phase === 'ball')) ball.visible = false; }
  const turn = (o, dt, to, rate) => { o.rotation.y += wrap(to - o.rotation.y) * Math.min(1, dt * rate); };
  const gapTo = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
  // walks or runs towards a point, around the legs of the player and around walls; returns the distance that is left
  const round = { way: [], x: 0, z: 0, wait: 0 };      // the way around a wall that stood in front of him: its corners and where it leads
  // w: who walks. root, state (v, stuck), round, around(): what he walks around [place, how near, how far away], wide. The cat of friend.js walks with it as well
  const his = { get root() { return dog().root; }, C, round, around: () => [[me(), .5, .8]], wide: .25 }, steer = (...a) => steerWith(his, ...a);
  function steerWith(w, dt, tx, tz, max, stop) {
    const { C, round } = w, d = w.root.position, p = me(), dist = Math.hypot(tx - d.x, tz - d.z), to = q => Math.hypot(q.x - d.x, q.z - d.z); round.wait -= dt;
    if (round.wait < 0 && (C.stuck > .15 || round.way.length && Math.hypot(round.x - tx, round.z - tz) > 2)) { Object.assign(round, { way: dist > .8 && host.way(d, { x: tx, z: tz }, Math.max(.3, stop)) || [], x: tx, z: tz, wait: 1.2 }); if (round.way.length) C.stuck = 0; }
    while (round.way.length && to(round.way[0]) < .4) round.way.shift();
    const next = round.way[0]; let dx = (next ? next.x : tx) - d.x, dz = (next ? next.z : tz) - d.z, all = 0; const leg = Math.hypot(dx, dz); if (next) { all = leg; round.way.forEach((q, i, w) => { if (i) all += gapTo(q, w[i - 1]); }); } all = Math.max(all, dist);
    const want = all > stop ? Math.min(max, .45 + (all - stop * .5) * 2.3) : 0;
    const top = w.push && Math.abs(wrap(Math.atan2(dx, dz) - w.root.rotation.y)) > .9 ? Math.min(want, 1) : want;      // the cat turns first and runs then
    C.v = top > C.v ? Math.min(top, C.v + (w.push || 14) * dt) : Math.max(top, C.v - 14 * dt);
    if (C.v > .02 && leg > .015) {
      for (const [p, close, by] of w.around()) {
        const k = clamp(((p.x - d.x) * dx + (p.z - d.z) * dz) / (leg * leg), 0, 1), ox = d.x + dx * k - p.x, oz = d.z + dz * k - p.z, near = Math.hypot(ox, oz);
        if (near < close && k > .02 && k < .98) { const s = near > .01 ? 1 / near : 0, qx = s ? ox * s : dz / leg, qz = s ? oz * s : -dx / leg; dx = p.x + qx * by - d.x; dz = p.z + qz * by - d.z; break; }
      }
      const l = Math.hypot(dx, dz) || 1, step = Math.min(l, C.v * dt), nx = d.x + dx / l * step, nz = d.z + dz / l * step;
      const ax = d.x, az = d.z, high = p.y > d.y - 1.5, go = (x, z) => (w.can || host.walkable)(x, z) && !(high && host.overEdge(d.x, d.z, x, z));      // he stays on top of a cliff as long as the player does
      if (go(nx, nz)) { d.x = nx; d.z = nz; } else if (go(nx, d.z)) d.x = nx; else if (go(d.x, nz)) d.z = nz; else C.v = 0;
      if (host.pushOut(d, w.wide) && !host.walkable(d.x, d.z)) { d.x = ax; d.z = az; }
      C.stuck = Math.hypot(d.x - ax, d.z - az) < step * .3 ? C.stuck + dt : 0;      // pushes against a wall and gets no further: then he looks for the way around it
      turn(w.root, dt, Math.atan2(dx, dz), 9);
    }
    return dist;
  }
  function home() { // right beside the player, without a walk
    const p = me(), yaw = host.player.root.rotation.y, d = dog().root;
    for (const o of [{ x: -.95, z: 0 }, { x: .95, z: 0 }, { x: 0, z: -.95 }, { x: 0, z: .95 }, { x: 0, z: 0 }]) { const [x, z] = beside(p, yaw, o); if (host.walkable(x, z) || (!o.x && !o.z)) { d.position.set(x, host.groundY(x, z), z); break; } }
    d.rotation.y = yaw; C.v = C.stuck = C.lag = 0; round.way = []; C.hold = null;
  }
  const comeBack = () => setMode('follow');
  function follow(dt) {
    const p = me(), d = dog().root, yaw = host.player.root.rotation.y, lx = Math.cos(yaw), lz = -Math.sin(yaw), on = (d.position.x - p.x) * lx + (d.position.z - p.z) * lz;
    if (on * C.side < -.55) C.side = -C.side;                          // he keeps to the side where he already is
    let tx = p.x + lx * C.side * .95 - Math.sin(yaw) * .2, tz = p.z + lz * C.side * .95 - Math.cos(yaw) * .2; if (!host.walkable(tx, tz)) { tx = p.x - Math.sin(yaw); tz = p.z - Math.cos(yaw); }
    if (C.hold && gapTo(C.hold, p) > .5) C.hold = null; const far = C.hold ? gapTo(d.position, { x: tx, z: tz }) : steer(dt, tx, tz, 9.6, C.v > .1 ? .3 : 1.1); C.lag = far > 5 ? C.lag + dt : 0;
    if (C.stuck > .35 && far < 3) { C.hold = { x: p.x, z: p.z }; C.v = C.stuck = 0; }      // a wall stands where he wants to be: he stays beside it until the player goes on
    if (far > 26 || C.lag > (Math.abs(p.y - d.position.y) > 4 ? 2.2 : 6) || C.stuck > 1.2) home();
    if (C.v < .05) { C.rest += dt; const there = Math.atan2(p.x - d.position.x, p.z - d.position.z), to = host.sheetOpen() ? yaw : yaw + wrap(there - yaw) * (C.rest > 5 ? .45 : .2); if (Math.abs(wrap(to - d.rotation.y)) > .12) turn(d, dt, to, C.rest < 2 ? 4 : 1.6); } else C.rest = 0;
    return C.rest > 2.2 || (C.rest > .25 && host.sheetOpen());
  }
  /* --- pet --- */
  const ready = () => host.state === 'play' && !host.busy;
  function pet() {
    if (!ready() || C.mode === 'pet') return; host.stop(); host.hideSheet();
    // both turn so that the camera sees them from the side; the direction with the most level ground wins
    const p = me(), y0 = host.groundY(p.x, p.z); let best = 1e9, yaw = host.cam.yaw + .8;
    for (const a of [.8, 1.1, .5, 1.5, .2, 2, -.3, 2.6]) { const [x, z] = beside(p, host.cam.yaw + a, PLACE.pet); if (!host.walkable(x, z)) continue; const bad = Math.abs(host.groundY(x, z) - y0) * 7 + Math.abs(a - .8); if (bad < best) { best = bad; yaw = host.cam.yaw + a; } }
    setMode('pet', 'come'); C.yaw = yaw; C.armed = false; const d = dog().root.position, g = gapTo(d, p); if (g > 9) { d.x = p.x + (d.x - p.x) * 6 / g; d.z = p.z + (d.z - p.z) * 6 / g; if (!host.walkable(d.x, d.z)) home(); }
  }
  function petting(dt) {
    const d = dog().root, [x, z] = beside(me(), C.yaw, PLACE.pet); turn(host.player.root, dt, C.yaw, 5);
    if (C.phase === 'come') { const left = steer(dt, x, z, 5.5, .05); if ((left < .14 && C.v < .8) || C.t > 3.2 || C.stuck > .5) { C.phase = 'do'; C.t = 0; C.v = 0; host.player.pose = 'pet'; whisper(pickLine('duo.petLines')); } return false; }
    d.position.x = mix(d.position.x, x, Math.min(1, dt * 7)); d.position.z = mix(d.position.z, z, Math.min(1, dt * 7)); turn(d, dt, C.yaw + PLACE.pet.yaw * RAD, 6);
    if (C.t > .7) dog().pose = 'pet'; if (C.t > .8 + 2.4 * 2.5) comeBack(); return true;
  }
  /* --- search: ahead to the nearest thing that is still worth finding --- */
  function nextGoal() {
    const p = me(), all = inCave() ? ['cave'] : ['beach', 'bar', 'tower', 'quarry'];
    const pg = all.filter(k => !F()['pg_' + k] && host.pages[k] && (k !== 'cave' || F().lit)).map(k => ({ pos: host.pages[k].position, near: k === host.place() || gapTo(host.pages[k].position, p) < 40, gone: () => !!F()['pg_' + k] })).sort((a, b) => gapTo(a.pos, p) - gapTo(b.pos, p));
    const ob = host.goal(), sq = host.sideQuest(), last = !ob || !ob.target || ob.k === 'row', near = pg.find(g => g.near) || host.scent(p); if (near) return near;      // first what lies near: a page, a herb, a shell
    // the last step is the crossing: before that he remembers the other pages and the chest
    if (last && pg[0]) return pg[0]; const g = last && sq ? sq : ob; if (!g || !g.target || host.has('chart')) return null;
    const key = g.k; return { pos: g.target, gone: () => { const o = host.goal(), s = host.sideQuest(); return !(o && o.k === key) && !(s && s.k === key); } };
  }
  function search() {
    if (!ready()) return; host.stop(); host.hideSheet(); const g = nextGoal(); if (!g) { setMode('none'); return; }
    setMode('search', 'nose'); C.goal = g; const d = dog().root.position; C.path = inCave() ? [{ x: g.pos.x, z: g.pos.z }] : route(d.x, d.z, g.pos.x, g.pos.z);
    const end = C.path[C.path.length - 1], from = C.path.length > 1 ? C.path[C.path.length - 2] : d, l = gapTo(end, from) || 1; const k = Math.min(1, 1.05 / l), sx = end.x + (from.x - end.x) * k, sz = end.z + (from.z - end.z) * k;
    if (host.walkable(sx, sz)) C.path[C.path.length - 1] = { x: sx, z: sz }; whisper(pickLine('duo.searchGo'));
  }
  function searching(dt) {
    const d = dog().root, p = me(), gap = gapTo(d.position, p), n = C.path[0]; if (!C.goal || C.goal.gone()) { comeBack(); return false; }
    if (C.phase === 'nose') { dog().pose = 'sniff'; if (n) steer(dt, n.x, n.z, .5, .6); if (C.t > 1.5) { dog().pose = null; C.phase = 'go'; C.t = 0; } return false; }
    if (gap > 48 || C.stuck > 1.5) { comeBack(); return false; }
    if (C.phase === 'go') {
      if (gap > 11) { C.phase = 'wait'; C.t = 0; if (!C.warned) { C.warned = true; whisper(t('duo.searchWait')); } return false; }
      const last = C.path.length === 1, left = n ? steer(dt, n.x, n.z, clamp(host.speed + (10.5 - gap) * .8, 2.3, 9.2), last ? .08 : 0) : 0;
      if (left < (last ? .22 : 1.4)) { C.path.shift(); if (!C.path.length) { C.phase = 'there'; C.t = 0; C.v = 0; } } return false;
    }
    C.v = Math.max(0, C.v - 14 * dt); turn(d, dt, Math.atan2(p.x - d.position.x, p.z - d.position.z), 5);
    if (C.phase === 'wait') { if (gap < 7) { C.phase = 'go'; C.t = 0; } return C.t > .4; }
    if (!C.told && gap < 6.5) { C.told = true; whisper(pickLine('duo.searchFound')); } if (gap > 24 || (C.told && C.t > 40)) comeBack(); return true;
  }
  function nothing(dt) { // one round with the nose to the ground, then he sits down
    const d = dog().root, on = C.t < 2.6; dog().pose = on ? 'sniff' : null; if (on) steer(dt, d.position.x + Math.sin(d.rotation.y + .5), d.position.z + Math.cos(d.rotation.y + .5), .5, .1); else C.v = 0;
    if (!C.told && !on) { C.told = true; whisper(pickLine('duo.searchNone')); } if (C.t > 6.5) comeBack(); return !on;
  }
  // coarse walking grid of the coast (4 m), made when he searches for the first time: slopes cost, water and walls are closed, the path is cheap
  const GX = -300, GZ = -44, GS = 4, NX = 113, NZ = 35, WALLS = [[-150, -12, 6.4], [-121, 25, 3.2], [-286, -11, 8]]; let cost = null;
  function makeGrid() {
    cost = new Float32Array(NX * NZ); const h = new Float32Array(NX * NZ); for (let j = 0; j < NZ; j++) for (let i = 0; i < NX; i++) h[j * NX + i] = H(GX + i * GS, GZ + j * GS);
    for (let j = 0; j < NZ; j++) for (let i = 0; i < NX; i++) { const c = j * NX + i, x = GX + i * GS, z = GZ + j * GS; let s = 0; if (i) s = Math.max(s, Math.abs(h[c] - h[c - 1])); if (i < NX - 1) s = Math.max(s, Math.abs(h[c] - h[c + 1])); if (j) s = Math.max(s, Math.abs(h[c] - h[c - NX])); if (j < NZ - 1) s = Math.max(s, Math.abs(h[c] - h[c + NX])); s /= GS; cost[c] = h[c] < .05 || s > 1.05 || WALLS.some(([a, b, r]) => Math.hypot(x - a, z - b) < r) ? Infinity : (1 + s * s * 5) * (host.distPath(x, z) < 3.4 ? .55 : 1); }
  }
  function clearWay(a, b) { // straight line without cliffs, water and walls?
    const l = gapTo(a, b), n = Math.ceil(l / .8); let y = H(a.x, a.z); for (let i = 1; i <= n; i++) { const x = mix(a.x, b.x, i / n), z = mix(a.z, b.z, i / n), h = H(x, z); if (h < .02 || Math.abs(h - y) > .62 * l / n || WALLS.some(([wx, wz, r]) => Math.hypot(x - wx, z - wz) < r - 1)) return false; y = h; } return true;
  }
  function route(ax, az, bx, bz) {
    const A = { x: ax, z: az }, B = { x: bx, z: bz }; if (gapTo(A, B) < 40 && clearWay(A, B)) return [B]; if (!cost) makeGrid();
    const cell = (x, z) => clamp(Math.round((z - GZ) / GS), 0, NZ - 1) * NX + clamp(Math.round((x - GX) / GS), 0, NX - 1), s = cell(ax, az), e = cell(bx, bz), G = new Float32Array(NX * NZ).fill(Infinity), from = new Int32Array(NX * NZ).fill(-1), heap = [[0, s]]; G[s] = 0;
    const push = v => { heap.push(v); let i = heap.length - 1; while (i) { const q = (i - 1) >> 1; if (heap[q][0] <= heap[i][0]) break; [heap[q], heap[i]] = [heap[i], heap[q]]; i = q; } };
    const pop = () => { const r = heap[0], l = heap.pop(); if (heap.length) { heap[0] = l; let i = 0; for (;;) { let c = 2 * i + 1; if (c >= heap.length) break; if (c + 1 < heap.length && heap[c + 1][0] < heap[c][0]) c++; if (heap[c][0] >= heap[i][0]) break; [heap[c], heap[i]] = [heap[i], heap[c]]; i = c; } } return r; };
    while (heap.length) { const [g, c] = pop(); if (c === e) break; if (g > G[c]) continue; const ci = c % NX, cj = (c - ci) / NX; for (let dj = -1; dj <= 1; dj++) for (let di = -1; di <= 1; di++) { const i = ci + di, j = cj + dj; if ((!di && !dj) || i < 0 || j < 0 || i >= NX || j >= NZ) continue; const n = j * NX + i, w = n === e || n === s ? 1 : cost[n]; if (w === Infinity) continue; const ng = g + w * (di && dj ? 1.414 : 1); if (ng < G[n]) { G[n] = ng; from[n] = c; push([ng, n]); } } }
    if (from[e] < 0) return [B]; const raw = []; for (let c = e; c >= 0; c = from[c]) raw.unshift({ x: GX + (c % NX) * GS, z: GZ + Math.floor(c / NX) * GS }); raw[0] = A; raw[raw.length - 1] = B;
    const out = []; let i = 0; while (i < raw.length - 1) { let j = raw.length - 1; while (j > i + 1 && (gapTo(raw[i], raw[j]) > 45 || !clearWay(raw[i], raw[j]))) j--; out.push(raw[j]); i = j; } return out;
  }
  /* --- throw the ball --- */
  function landing() {
    const p = me(), a0 = host.cam.yaw + Math.PI; for (const a of [0, .35, -.35, .7, -.7, 1.2, -1.2, 1.9, -1.9]) for (let d = 10; d >= 4; d -= 1.5) {
      const x = p.x + Math.sin(a0 + a) * d, z = p.z + Math.cos(a0 + a) * d; if (host.walkable(x, z) && H(x, z) > .12 && clearWay(p, { x, z })) return { x, z, d, yaw: a0 + a };
    } return null;
  }
  function throwBall() {
    if (!ready()) return; host.stop(); const l = inCave() ? null : landing(); if (!l) return whisper(t('duo.ballNot'));
    host.hideSheet(); setMode('fetch', 'wind'); C.goal = l; C.armed = false; if (!ball.parent) world.add(ball); ball.visible = true; host.player.pose = 'throw';
  }
  function launch() {
    const l = C.goal, p = ball.position, T = .62 + l.d * .06, g = 9.8; fly.v.set((l.x - p.x) / T, (H(l.x, l.z) + .06 - p.y + g * T * T / 2) / T, (l.z - p.z) / T); fly.bounces = 0; fly.rest = false;
  }
  function flying(dt) {
    if (fly.rest) return; const p = ball.position; fly.v.y -= 9.8 * dt; const nx = p.x + fly.v.x * dt, nz = p.z + fly.v.z * dt; if (host.walkable(nx, nz) && (H(nx, nz) > .1 || p.y > .4)) { p.x = nx; p.z = nz; } else { fly.v.x *= -.2; fly.v.z *= -.2; }
    p.y += fly.v.y * dt; const y = H(p.x, p.z) + .058; if (p.y < y) { p.y = y; if (fly.v.y < -1) { fly.v.y *= -.46; fly.v.x *= .6; fly.v.z *= .6; fly.bounces++; } else { fly.v.y = 0; const k = Math.exp(-dt * 2.6); fly.v.x *= k; fly.v.z *= k; if (Math.hypot(fly.v.x, fly.v.z) < .12) fly.rest = true; } }
    ball.rotation.x += Math.hypot(fly.v.x, fly.v.z) * dt / .058 * .5; ball.rotation.y = Math.atan2(fly.v.x, fly.v.z);
  }
  function fetching(dt) {
    const d = dog().root, p = me(), P = host.player;
    if (C.phase === 'wind') { turn(P.root, dt, C.goal.yaw, 9); P.hand(ball.position); turn(d, dt, C.goal.yaw, 6); C.v = 0; if (C.t > (P.seconds('throw') ? .5 : .15)) { launch(); C.phase = 'run'; C.t = 0; } return false; }
    if (P.pose && C.t > .55) P.pose = null; if (C.phase === 'run' || C.phase === 'grab') flying(dt);
    if (C.phase === 'run') { if (C.t < .22) return false; const left = steer(dt, ball.position.x, ball.position.z, 7.2, .42); if (left < .56 && ball.position.y - H(ball.position.x, ball.position.z) < .5) { C.phase = 'grab'; C.t = 0; } if (C.t > 12 || C.stuck > 1) { home(); C.phase = 'back'; } return false; }
    if (C.phase === 'grab') { C.v = 0; fly.rest = true; dog().pose = 'sniff'; if (C.t > .3) { dog().pose = null; C.phase = 'back'; C.t = 0; } return false; }
    if (C.phase === 'back') { const a = Math.atan2(d.position.x - p.x, d.position.z - p.z), left = steer(dt, p.x + Math.sin(a) * .85, p.z + Math.cos(a) * .85, 5.4, .1); dog().mouth(ball.position); if (left < .22 || C.t > 14) { C.phase = 'drop'; C.t = 0; host.onFetch(); fly.v.set(0, 0, 0); fly.rest = false; if (!host.sheetOpen()) whisper(pickLine('duo.ballLines')); } return false; }
    C.v = 0; flying(dt); turn(d, dt, Math.atan2(p.x - d.position.x, p.z - d.position.z), 5); if (C.t > 5 || gapTo(d.position, p) > 3) comeBack(); return C.t > .25;
  }
  // out of the open chest: he helps himself
  function unpack() { if (!ball.parent) world.add(ball); setMode('fetch', 'run'); ball.visible = true; ball.position.copy(chest.root.localToWorld(V.set(.2, .3, .02))); fly.rest = true; }
  /* --- small scenes with the goat --- */
  function hide(from) { setMode('hide'); C.goal = { pos: from.clone() }; }                                       // behind the legs of the player
  function hiding(dt) { const p = me(), g = C.goal.pos, l = gapTo(p, g) || 1; const left = steer(dt, p.x + (p.x - g.x) / l * .62, p.z + (p.z - g.z) / l * .62, 5, .12); if (left < .2) turn(dog().root, dt, Math.atan2(g.x - p.x, g.z - p.z), 6); if (C.t > 7 || l > 14 || F().goat) comeBack(); return left < .2 && C.t > .6; }
  // he lays the ball in front of the goat, she butts it down the hill, he brings it back
  function chase(goat, to) { if (!ball.parent) world.add(ball); setMode('chase'); ball.visible = true; C.goal = { goat, to }; }
  function chasing(dt) {
    const { goat, to } = C.goal, left = steer(dt, goat.x, goat.z, 5.6, 1.5); dog().mouth(ball.position); if (left > 1.7 && C.t < 2.5 && C.stuck < .4) return false;
    const l = gapTo(goat, to) || 1, x = goat.x + (to.x - goat.x) * 8 / l, z = goat.z + (to.z - goat.z) * 8 / l; to.go(); setMode('fetch', 'run'); ball.visible = true; ball.position.set(goat.x, H(goat.x, goat.z) + .3, goat.z); C.goal = { x, z, d: 8 }; launch(); return false;
  }

  // he drinks where there is water. from: where he stands, to: where the water is, lap: the sound of one sip
  // While he is stroked or on an errand he keeps it in mind for a while
  let thirst = null;
  function drink(o) {
    if (F().goat || gapTo(dog().root.position, { x: o.from[0], z: o.from[1] }) > 14) return false; if (C.mode !== 'follow') { thirst = { o, t: 20 }; return false; }
    thirst = null; setMode('drink'); C.goal = { ...o, next: .3 }; if (friend && friend.drink && Math.random() < .6) friend.drink(o); return true;
  }
  function drinking(dt) {
    const { from, to } = C.goal, d = dog().root; if (C.phase !== 'do') { const left = steer(dt, from[0], from[1], 4.6, .1); if (left < .3 || C.stuck > .6 && left < 1.2) { C.phase = 'do'; C.t = 0; } else if (C.t > 7 || C.stuck > 2) comeBack(); return false; }
    C.v = 0; turn(d, dt, Math.atan2(to[0] - d.position.x, to[1] - d.position.z), 7); if (C.t > .5) dog().pose = 'sniff'; if ((C.goal.next -= dt) < 0 && C.t > 1) { C.goal.next = .23 + Math.random() * .1; if (C.goal.lap) C.goal.lap(); } if (C.t > 5.2 || gapTo(me(), d.position) > 9) comeBack(); return false;
  }

  /* --- stroking a cat (gfx/cats.js): the person kneels down beside it, the dog sits at a polite distance and looks at it --- */
  const BY = { x: -.50, z: .27 }, bySide = Math.atan2(BY.x, BY.z), byFar = Math.hypot(BY.x, BY.z), palm = new THREE.Vector3(); let touch = 0;
  function stroke(cat, on) {
    if (!ready() || C.mode === 'cat') return; host.stop(); host.hideSheet(); const c = cat.root.position, p = me(), d = dog().root.position, y = host.groundY(c.x, c.z), face = cat.root.rotation.y, a0 = Math.atan2(p.x - c.x, p.z - c.z), PI = Math.PI;
    const best = (n, f) => { let b = null; for (let i = 0; i < n; i++) { const o = f(i); if (o && (!b || o.w > b.w)) b = o; } return b; };
    const free = (a, l, r) => { const x = c.x + Math.sin(a) * l, z = c.z + Math.cos(a) * l; V.set(x, 0, z); return host.walkable(x, z) && !host.pushOut(V, r) && Math.abs(host.groundY(x, z) - y) < .3 ? { a, x, z, w: 0 } : null; };
    // he kneels beside the cat and not in front of its face, on the side that is nearer to him
    const at = best(16, i => { const q = i * PI / 8, o = free(face + q, byFar, .33); if (o) o.w = -Math.abs(wrap(o.a - a0)) * .3 - Math.max(0, Math.cos(q) - .45) * 1.3 + Math.sin(q) * .12; return o; }) || { a: a0, x: c.x + Math.sin(a0) * byFar, z: c.z + Math.cos(a0) * byFar }, yaw = at.a + PI - bySide;
    // the camera goes round to where one sees both faces, where his back does not hide the cat and nothing stands in between
    const mx = (at.x + c.x) / 2, mz = (at.z + c.z) / 2, shut = v => { let n = 0; for (let l = .8; l < 3.3; l += .4) { V.set(mx + Math.sin(v) * l, 0, mz + Math.cos(v) * l); if (host.pushOut(V, .14)) n++; } return n; };
    const view = best(16, i => { const k = i * PI / 8, v = at.a + k; return { v, w: (cat.tiny ? Math.cos(Math.abs(wrap(v - face)) - 1.05) * 1.2 : Math.cos(v - face) * .7) + Math.cos(v - yaw) * .35 - Math.max(0, Math.cos(k) - .2) * 2 - Math.abs(wrap(v - host.cam.yaw)) * .2 - shut(v) * .6 }; }).v;
    // the dog sits where he covers nobody and nobody covers him: beside the two, not between them and the camera
    const across = (x, z) => (x - c.x) * Math.cos(view) - (z - c.z) * Math.sin(view), la = across(at.x, at.z), way = (x, z) => { for (let k = .1; k < 1; k += .1) { V.set(mix(d.x, x, k), 0, mix(d.z, z, k)); if (host.pushOut(V, .24)) return false; } return true; };
    const seat = best(32, i => { const o = free(i * PI / 8, i < 16 ? 1.35 : 1.75, .3); if (!o || Math.hypot(o.x - at.x, o.z - at.z) < .95) return null; const l = across(o.x, o.z), by = Math.abs(l - la), near = (o.x - c.x) * Math.sin(view) + (o.z - c.z) * Math.cos(view);
      o.w = -Math.hypot(o.x - d.x, o.z - d.z) * .05 - Math.max(0, .6 - by) * 2 - Math.max(0, by - 1) - Math.max(0, .5 - Math.abs(l)) * 1.5 - Math.max(0, near - .3) * 1.2 - (way(o.x, o.z) ? 0 : .8) - (i < 16 ? 0 : .15); return o; });
    setMode('cat', 'come'); Object.assign(C, { goal: cat, on, at, seat, view, seen: null, yaw, armed: false }); host.go(at.x, at.z);
  }
  function catting(dt) {
    if (C.seat && (C.stuck > .3 || C.t > 3.4 && C.phase === 'do')) { C.seat = null; C.v = 0; }      // something is in his way: then he sits down where he is
    const c = C.goal.root.position, y = host.player.root, p = y.position, d = dog().root, left = C.seat ? steer(dt, C.seat.x, C.seat.z, 7.4, .12) : 0, sit = left < .3 && C.v < .5; if (sit) { C.v = 0; turn(d, dt, Math.atan2(c.x - d.position.x, c.z - d.position.z), 4); }
    if (C.phase === 'come') { if (gapTo(p, C.at) < .32) { host.stop(); C.phase = 'do'; C.t = 0; C.told = false; C.goal.ridge(0, palm, .1); host.player.pose = 'pet'; C.on.start(); } else { const to = host.going; if (!to || to.x !== C.at.x || to.z !== C.at.z || C.t > 6) comeBack(); } return sit; }      // he was sent somewhere else
    p.x = mix(p.x, C.at.x, Math.min(1, dt * 6)); p.z = mix(p.z, C.at.z, Math.min(1, dt * 6)); turn(y, dt, C.yaw, 6); const cam = host.cam; if (C.seen === null || Math.abs(cam.yaw - C.seen) < 1e-4) { if (!CALM.matches) cam.yaw += wrap(C.view - cam.yaw) * Math.min(1, dt * 1.9 * Math.min(1, C.t * 2)); C.seen = cam.yaw; }      // whoever turns the view himself keeps it
    if (C.t > .85 && !C.told) { C.told = true; C.on.touch(); }
    // the hand of the clip strokes a dog. Its way from front to back becomes the way over the cat, and it lifts where the clip lifts it
    host.player.hand(V); y.worldToLocal(V); const k = clamp((.40 - V.z) / .30, 0, 1), up = clamp((V.y - .56 - (V.z - .136) * 1.1) * .6, 0, .12); C.goal.ridge(k, palm, .018 + up);
    if (C.t > .8 + 2.4 * 2.5) comeBack(); return sit;
  }

  // {cat} is stroked nearer by than the dog, and from the side: one sees the face, the back and the hand on it. How far the camera has come nearer, and where it looks
  const nearBy = new THREE.Vector3(); let tiny = 0;
  const smaller = dt => { const on = C.mode === 'cat' && C.phase === 'do' && C.goal.tiny && !CALM.matches; tiny = mix(tiny, on ? 1 : 0, Math.min(1, dt * 2.6)); if (tiny < .002) tiny = 0; if (on) { const c = C.goal.root.position, p = me(); nearBy.set(mix(c.x, p.x, .34), c.y + .42, mix(c.z, p.z, .34)); } };

  const marking = dt => { const d = dog().root, g = C.goal; C.v = 0; d.position.x = g.x; d.position.z = g.z; turn(d, dt, g.yaw, 5); return true; };      // during a talk he sits at his place in the picture
  const led = dt => C.goal && C.goal.step ? C.goal.step(dt) : (comeBack(), false);      // small scenes with the cat: friend.js says what he does
  const DO = { follow, led, mark: marking, cat: catting, pet: petting, search: searching, none: nothing, fetch: fetching, hide: hiding, chase: chasing };
  function update(dt, tt) {
    if (wLeft > 0 && (wLeft -= dt) <= 0) hush();
    chest.k = mix(chest.k, F().free ? 1 : 0, Math.min(1, dt * 3)); chest.open(chest.k);
    if (stage.on) { stage.update(dt, tt); return; }
    chatT += dt; restT = wLeft > 0 || host.sheetOpen() || host.news() ? 0 : restT + dt;
    if (thirst && ((thirst.t -= dt) < 0 || C.mode === 'follow')) { const { o, t } = thirst; thirst = null; if (t > 0) drink(o); }
    C.t += dt; const sit = DO[C.mode](dt), d = dog(), r = d.root, p = r.position; { const gy = host.groundY(p.x, p.z); p.y = mix(p.y, gy, 1 - Math.exp(-dt * (Math.abs(gy - p.y) > .2 ? 20 : 50))); }
    if (!inCave()) { const s = Math.sin(r.rotation.y) * .3, c = Math.cos(r.rotation.y) * .3, rise = Math.atan2(host.groundY(p.x + s, p.z + c) - host.groundY(p.x - s, p.z - c), .6); C.pitch = mix(C.pitch, clamp(rise, -.5, .5) * (sit || d.pose ? .3 : .9), Math.min(1, dt * 8)); } else C.pitch = 0;
    d.tilt(C.pitch); d.anim(dt, C.v, sit); const near = C.mode === 'pet' || C.mode === 'cat';
    touch = clamp(touch + (C.mode === 'cat' && C.phase === 'do' && C.t > .55 ? dt / .35 : -dt / .25), 0, 1); if (touch > 0) host.player.reach(palm, touch * touch * (3 - 2 * touch));
    C.zoom = CALM.matches ? 0 : mix(C.zoom, near ? 1 : 0, Math.min(1, dt * 3)); smaller(dt);
    paw.classList.toggle('wait', C.mode === 'search' && C.phase === 'wait');
  }
  DO.drink = drinking;

  /* ================= old post and sea chest beside the shed ================= */
  const chest = Object.assign(makeChest(host), { k: F().free ? 1 : 0 });
  function buildMemory(post, x, z, yaw) { makeOpenChain(post, H); chest.root.position.set(x, H(x, z) - .02, z); chest.root.rotation.y = yaw; world.add(chest.root); chest.open(chest.k); return chest.root; }

  /* ================= paw button ================= */
  const paw = $('#paw'), menu = $('#pawmenu'), items = () => [...menu.querySelectorAll('button')].filter(b => !b.hidden);
  // two pages: what the dog can do and, behind the name of the cat, what the cat can do
  const backTo = menu.querySelector('[data-dog="dog"]');
  const page = cat => { menu.dataset.page = cat ? 'cat' : 'dog'; menu.setAttribute('aria-label', cat ? t('duo.catMenu') : t('duo.paw')); if (cat && friend.hold) friend.hold(true); for (const b of menu.querySelectorAll('button')) { const k = b.dataset.dog; b.hidden = b.dataset.of === 'cat' ? !cat : cat || k === 'throw' && !F().free || k === 'cat' && !friend; } menu.querySelector('.whose').hidden = !cat; };
  function openMenu(on, byKey) {
    on = !!on && ready(); if (on === !menu.hidden) return; menu.hidden = !on; paw.setAttribute('aria-expanded', on); paw.classList.toggle('on', on);
    if (on) { page(false); if (byKey) items()[0].focus(); } else if (menu.contains(document.activeElement)) host.focus();
  }
  const ACT = { pet, search, throw: throwBall, catPet: () => friend.pet(), catGo: () => friend.explore() };
  paw.onclick = e => openMenu(menu.hidden, e.detail === 0);
  menu.addEventListener('click', e => { const b = e.target.closest('[data-dog]'); if (!b) return; if (b === backTo) return turnBack(e.detail === 0); if (b.dataset.dog === 'cat') { page(true); if (e.detail === 0) items()[0].focus(); return; } openMenu(false); ACT[b.dataset.dog](); });
  // from the page of the cat back to the page of the dog: the entry with his name, arrow to the left or backspace
  const turnBack = byKey => { page(false); if (byKey) menu.querySelector('[data-dog="cat"]').focus(); };
  menu.addEventListener('keydown', e => {
    if (menu.dataset.page === 'cat' && (e.key === 'ArrowLeft' || e.key === 'Backspace')) { e.preventDefault(); e.stopPropagation(); return turnBack(true); }
    const L = items(), i = L.indexOf(document.activeElement), k = e.key; if (k === 'Tab') return openMenu(false); if (k !== 'Enter' && k !== ' ') e.stopPropagation();
    if (k === 'ArrowDown' || k === 'ArrowUp') { e.preventDefault(); L[(i + (k === 'ArrowDown' ? 1 : L.length - 1)) % L.length].focus(); } if (k === 'Escape' || k.toLowerCase() === 'f') { e.preventDefault(); openMenu(false); }
  });
  let shut = false; addEventListener('pointerdown', e => { shut = !menu.hidden && !menu.contains(e.target) && !paw.contains(e.target); if (shut) openMenu(false); }, true);      // a tap beside the menu closes it and does nothing else

  /* ================= sheet "You and your friends" ================= */
  function changed(names) { store(); stage.dress(); host.player.dress(); dog().dress(); if (names) host.renamed(); }
  for (const [id, key] of [['#dYou', 'you'], ['#dDog', 'dog'], ['#dCat', 'cat']]) {
    const el = $(id), pal = key !== 'you', read = () => { const v = limit(el.value); if (v !== el.value) { const c = el.selectionStart; el.value = v; el.setSelectionRange(c, c); } profile[key] = cleanName(v); changed(true); };
    el.addEventListener('input', e => { if (!e.isComposing) read(); }); el.addEventListener('compositionend', read);
    el.addEventListener('change', () => { read(); el.value = pal ? nameOf(key) : profile[key]; });
    let fresh = false; el.addEventListener('focus', () => { fresh = true; if (pal) stage.lookAt(key); });
    el.addEventListener('click', () => { if (fresh && pal && !profile[key]) el.select(); fresh = false; });      // the name that is only suggested goes away with the first letter
    el.addEventListener('keydown', e => { if (e.key === 'Enter') { e.preventDefault(); el.blur(); } });
  }
  const FOCUS = { outfit: 'body', hat: 'face', glasses: 'face', neck: 'dog' };
  document.querySelectorAll('#duo input[type=radio]').forEach(r => r.addEventListener('change', () => { if (!r.checked) return; profile[r.name] = r.value; changed(false); stage.lookAt(FOCUS[r.name]); }));
  function fillSheet() { $('#dYou').value = profile.you; $('#dDog').value = nameOf('dog'); $('#dCat').value = nameOf('cat'); document.querySelectorAll('#duo input[type=radio]').forEach(r => { r.checked = profile[r.name] === r.value; }); }
  $('#duoTurn').onclick = () => stage.turn();
  { const v = $('#duo [data-view]'); let id = null, x0 = 0; v.addEventListener('pointerdown', e => { if (e.target.closest('button')) return; id = e.pointerId; x0 = e.clientX; v.setPointerCapture(id); }); v.addEventListener('pointermove', e => { if (e.pointerId === id) { stage.turn((e.clientX - x0) * .012); x0 = e.clientX; } }); for (const n of ['pointerup', 'pointercancel']) v.addEventListener(n, () => { id = null; }); }

  /* ================= what main.js uses ================= */
  return {
    get tiny() { return tiny; }, nearBy, get friend() { return friend; }, set friend(f) { friend = f; $('#catFld').hidden = !f; $('#catFld').parentNode.classList.toggle('three', !!f); }, steerWith, nextGoal, route, turn, pickLine, guest(step) { setMode('led'); C.goal = { step }; }, walk: steer, free: () => C.mode === 'led' && comeBack(), get quiet() { return wLeft <= 0; }, get rest() { return restT; }, mayChat, chat,      // for friend.js, the cat
    stage, actor, update, whisper, hush, openMenu, buildMemory, pet, stroke, search, throwBall, unpack, hide, chase,
    drink,
    get speaker() { return profile.you ? esc(profile.you) : t('duo.youLabel'); }, get gala() { return profile.outfit === 'gala'; }, get glasses() { return profile.glasses === 'on'; },
    reset() { if (host.landed) host.landed(); setMode('follow'); C.side = -1; thirst = null; chest.k = F().free ? 1 : 0; hush(); home(); if (friend) friend.reset(); },
    mark(x, z, yaw) { setMode('mark'); C.goal = { x, z, yaw }; const d = dog().root; d.position.set(x, host.groundY(x, z), z); d.rotation.y = yaw; C.v = 0; }, unmark() { if (C.mode === 'mark') comeBack(); },
    // which screen is open decides whether the pair on the beach is shown
    onScreen(id, title) { openMenu(false); if (id) hush(); if (id === 'duo') fillSheet(); const real = host.player.real && dog().real; if (id === 'end') $('#endView').classList.toggle('still', !real); stage.set(id === 'duo' ? 'sheet' : id === 'end' && real ? 'end' : title ? 'title' : null); },
    // scenes in which the player stands still. A new push of the stick or a tap on the ground ends the petting
    hold(moving) { const cat = C.mode === 'cat' && C.phase === 'do', pinned = C.mode === 'pet' || cat || (C.mode === 'fetch' && C.phase === 'wind'); if (!pinned) return false; if (!moving) C.armed = true; else if (C.armed && (cat || C.mode === 'pet')) { comeBack(); return false; } return true; },
    // while petting a line stands at their feet: so many pixels the picture goes up until paws and shoes are above it (now = present shift)
    lift(camera, now) {
      if ((C.mode !== 'pet' && C.mode !== 'cat') || C.phase !== 'do' || !wEl.firstChild) return 0;
      const px = (o, up) => { const dx = camera.position.x - o.x, dz = camera.position.z - o.z, l = Math.hypot(dx, dz) || 1, k = up ? 0 : .35 / l; V.set(o.x + dx * k, o.y + up, o.z + dz * k).project(camera); return (.5 - V.y * .5) * innerHeight + now; };
      return clamp(Math.max(px(me(), 0), px(dog().root.position, 0)) + 10 - wEl.firstChild.getBoundingClientRect().top, 0, Math.max(0, px(me(), 1.25) - (innerWidth < 700 ? 142 : 16)));
    },
    get close() { return C.mode === 'pet' || C.mode === 'cat'; },      // the two are busy with paws: no names, no arrows
    get zoom() { return C.zoom; }, get mode() { return C.mode; }, get phase() { return C.phase; }, get menuOpen() { return !menu.hidden; }, get shut() { return shut; }, get idle() { return C.mode === 'follow' && C.rest > 1.5; }, state: C, ball
  };
}
