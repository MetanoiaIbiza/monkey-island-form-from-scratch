// Conversations: the camera goes to the speaker, words come one by one, questions that were asked turn grey, things are given from the chest.
// Cut out of an older state of game/main.js. It does not run alone: README.md says which names came from the rest of that file and what they are called now.

/* ---- camera: follows the player; steps in close for conversations and fishing ---- */
const CALM = matchMedia('(prefers-reduced-motion:reduce)').matches;
const close = { k: 0, pos: V3(), aim: V3(), fov: 40, new: true }, baseFov = () => camera.aspect < 1 ? 68 : 55;
cam.pos = V3();
function snapCam() { const p = player.root.position; cam.target.set(p.x, p.y + 1.45, p.z); cam.free = cam.dist; close.k = 0; cam.pos.set(p.x + Math.sin(cam.yaw) * cam.dist, p.y + 1.6 + Math.sin(cam.pitch) * cam.dist, p.z + Math.cos(cam.yaw) * cam.dist); camera.position.copy(cam.pos); cullTiles(); }
function talkShot(dt) {
  const tc = talkCam, c = tc.c, p = player.root.position, w = c.root.getWorldPosition(_tw), small = c === dog, big = c === keeper, tall = camera.aspect < 1; let dx = p.x - w.x, dz = p.z - w.z; const d = Math.hypot(dx, dz) || 1; dx /= d; dz /= d; tc.t += dt;
  const hy = small ? .55 : big ? 1.75 : 1.5, D = (small ? 1.9 : big ? 4.6 : tall ? 2.55 : 2.75) * (1 - .06 * Math.min(1, tc.t / 8)), off = small ? .75 : big ? 1.6 : .82, spot = (s, o) => o.set(w.x + dx * D - dz * off * s, w.y + hy + (small ? .5 : big ? .5 : .1), w.z + dz * D + dx * off * s);
  if (!tc.side) { tc.side = 1; if (active === world) for (const s of [1, -1]) { spot(s, _cp); let ok = H(_cp.x, _cp.z) < _cp.y - .3; for (let k = .25; ok && k <= 1; k += .25) if (nav.hidesCamera(lerp(w.x, _cp.x, k), lerp(w.y + hy, _cp.y, k), lerp(w.z, _cp.z, k))) ok = false; if (ok) { tc.side = s; break; } } }
  spot(tc.side, _cp); _ct.set(w.x, w.y + hy - (small ? .2 : big ? (tall ? 1 : .55) : tall ? .42 : .3), w.z); const k = close.k < .05 ? 1 : 1 - Math.exp(-dt * 7); close.pos.lerp(_cp, k); close.aim.lerp(_ct, k); close.fov = small ? (tall ? 46 : 34) : big ? (tall ? 60 : 42) : tall ? 40 : 30;
}
// in updateCamera(): from the usual place of the camera to the close one and back
  const near = talkCam || fish; if (talkCam) talkShot(dt); else if (fish) fishShot(); close.k = clamp(close.k + (near ? dt / .5 : -dt / .45), 0, 1); if (CALM) close.k = near ? 1 : 0; const e = close.k * close.k * (3 - 2 * close.k);
  camera.position.lerpVectors(cam.pos, close.pos, e); camera.lookAt(_ct.lerpVectors(T, close.aim, e)); setFov(lerp(baseFov(), close.fov, e));
  player.root.visible = camera.position.distanceTo(_cp.set(p.x, p.y + 1.35, p.z)) > .95;   // never look out from inside the head

/* ---- words, answers, cards ---- */
const msg = $('#msg'), inv = $('#inv'), sheetEl = $('#sheet'), body = document.body;
const WANTS = { tomeu: ['oar', 'lantern'], pepa: ['rosemary', 'fish'], bruno: ['shell'] };
const PERSON = { tomeu: 'Tomeu', ctomeu: 'Tomeu', pepa: 'Pepa', bruno: 'Bruno', keeper: 'keeper' };
const setT = (el, v) => { if (el.textContent !== v) el.textContent = v; };
let busy = false, sheetPlainAt = null, onTap = null, wordsDone = 0;
const charOf = who => { const c = who === 'Tomeu' ? (active === cave ? tomeuCave : tomeu) : who === 'Pepa' ? pepa : who === 'Bruno' ? bruno : who === 'Happy' ? dog : who && who === cap(t('L.keeper')) ? keeper : null;
  if (!c || !player) return null; const w = c.root.getWorldPosition(new THREE.Vector3()), p = player.root.position; return Math.hypot(w.x - p.x, w.z - p.z) < 9 && (c !== dog || active === world) ? c : null; };
// kind: 'talk' (camera on the speaker, controls hidden) or 'card' (you can walk away from it)
function openSheet(kind, who) {
  const c = kind === 'talk' ? charOf(who) : null, was = !sheetEl.hidden;
  sheetEl.hidden = false; sheetEl.classList.remove('all'); sheetEl.scrollTop = 0; if (was) sheetEl.style.animation = 'none'; else sheetEl.style.animation = '';
  body.classList.add('sheet-on'); body.classList.remove('bagopen'); body.classList.toggle('talk', !!c); stopRoute();
  sheetPlainAt = c ? null : player.root.position.clone();
  if (!c) talkCam = null; else if (!talkCam || talkCam.c !== c) talkCam = { c, side: 0, t: 0 };
}
function hideSheet() { if (sheetEl.hidden) return; sheetEl.hidden = true; sheetPlainAt = null; onTap = null; talkCam = null; body.classList.remove('sheet-on', 'talk'); if (msg.contains(document.activeElement)) canvas.focus(); }
$('#sheetX').onclick = e => { e.stopPropagation(); fish ? stopFish() : hideSheet(); };
// words appear one after the other while the speaker murmurs; a tap shows them all, the next tap goes on
function words(txt) { let i = 0; const h = txt.replace(/(<[^>]+>)|([^<\s]+)/g, (m, tag, w) => tag || `<span class="w" style="animation-delay:${(i++ * .05).toFixed(2)}s">${w}</span>`); wordsDone = performance.now() + i * 50 + 160; return [h, i]; }
function tapSheet() { if (performance.now() < wordsDone) { wordsDone = 0; sheetEl.classList.add('all'); snd.hush(); return; } if (onTap) { const f = onTap; onTap = null; f(); save(); } }
sheetEl.addEventListener('click', e => { if (e.target.closest('button') || String(getSelection())) return; tapSheet(); });
function say(who, txt, next) {
  const [h, n] = words(txt);
  msg.innerHTML = (who ? `<b class="who">${who}</b>` : '') + `<p>${h}</p>` + (next ? `<button class="cont">${t('U.next')}</button>` : '');
  if (next) msg.querySelector('.cont').onclick = () => { onTap = null; next(); save(); };
  openSheet('talk', who); onTap = next || hideSheet; snd.voice(who, n);
}
function dialog(who, opts, q, s) {
  const [h, n] = q ? words(q) : ['', 0]; if (!q) wordsDone = 0;
  const extra = s ? ['look', 'take'].map(v => `<button data-v="${v}" aria-label="${t('verbs.' + v)}">${VICON[v]}</button>`).join('') + `<button data-v="give" class="gv${S.inv.some(k => (WANTS[s.id] || []).includes(k)) ? ' hot' : ''}">${VICON.give}<span>${t('U.give')}</span></button>` : '';
  msg.innerHTML = `<div class="dhead"><b class="who">${who}</b>${extra}</div>${q ? `<p>${h}</p>` : ''}<div class="opts">${opts.map((o, i) => `<button data-i="${i}"${o.old ? ' class="old"' : ''}>${o.t}</button>`).join('')}</div>`;
  msg.querySelectorAll('.opts button').forEach(b => b.onclick = () => { opts[+b.dataset.i].a(); save(); });
  msg.querySelectorAll('.dhead button').forEach(b => b.onclick = () => { if (b.dataset.v === 'give') return picker(s); const r = typeof s[b.dataset.v] === 'function' ? s[b.dataset.v]() : s[b.dataset.v]; if (typeof r === 'string') dialog(who, opts, r, s); });
  openSheet('talk', who); onTap = null; if (q && n) snd.voice(null, n);
}
const SVG = d => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${d}</svg>`;
const VICON = {
  look: SVG('<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>'),
  take: SVG('<path d="M7 11V5a1.5 1.5 0 0 1 3 0v5M10 10V4a1.5 1.5 0 0 1 3 0v6M13 10V5a1.5 1.5 0 0 1 3 0v6M16 11V8a1.5 1.5 0 0 1 3 0v6c0 4-3 7-7 7s-6-2-8-6l-1-3a1.5 1.5 0 0 1 2.7-1.2L7 13"/>'),
  talk: SVG('<path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1.2-4.4A8 8 0 1 1 21 12z"/>'),
  use: SVG('<path d="M14.7 6.3a4 4 0 0 0-5.6 5L3 17.4V21h3.6l6.1-6.1a4 4 0 0 0 5-5.6l-2.5 2.5-2.8-.7-.7-2.8z"/>'),
  give: SVG('<path d="M4 9h16v3H4zM5.5 12v8h13v-8M12 9v11M12 9c-1.5-4-6-4-6-1.5C6 9 9 9 12 9zm0 0c1.5-4 6-4 6-1.5C18 9 15 9 12 9z"/>'),
  fish: SVG('<path d="M12 3v9a4 4 0 1 1-8 0l2.5 2M12 3a2 2 0 1 1 .1 0M16 14c2-2.5 4-2.5 5.5 0-1.5 2.5-3.5 2.5-5.5 0zm0 0l-2.5-1.8v3.6z"/>'),
  chest: SVG('<path d="M4 10V9a4 4 0 0 1 4-4h8a4 4 0 0 1 4 4v1M4 10h16v9H4zM10 10v3h4v-3"/>')
};
/* ---- acting on things ---- */
// the one natural action for the big button
const MAIN = {
  tomeu: 'talk', ctomeu: 'talk', pepa: 'talk', bruno: 'talk', keeper: 'talk', happy: () => !F.free && has('key') ? 'use:key' : 'talk', chain: () => has('key') ? 'use:key' : 'look',
  drift: 'take', shell: 'take', oar: 'take', rose: 'take', jar: () => F.bisc ? 'look' : 'take', keyhook: () => F.askedDog ? 'take' : 'look', pool: () => has('mussel') ? 'look' : 'take',
  niche: () => !F.lit && has('lantern') ? 'use:lantern' : 'look', cast: 'fish'
};
const mainOf = s => { if (sel) return 'use:' + sel; if (s.id.startsWith('page_')) return 'take'; const m = MAIN[s.id]; return (typeof m === 'function' ? m() : m) || 'look'; };
const actIcon = v => v.startsWith('use:') ? `<img src="assets/icon_${v.slice(4)}.webp" alt="">` : VICON[v];
function doMain(s) { if (busy || scene || fish) return; face(s); doAct(s, mainOf(s)); }
function doAct(s, v) {
  if (v === 'fish') { fishing(); return; }
  if (v.startsWith('use:')) return useOn(s, v.slice(4));
  if (v === 'look') return sheet(s);
  if (v === 'use') return picker(s);
  const h = s[v], r = typeof h === 'function' ? h() : h;
  if (typeof r === 'string') PERSON[s.id] ? say(PERSON[s.id], r) : sheet(s, r); else if (h === undefined) sheet(s, t('fall.' + v));
  save();
}
function useOn(s, k) {
  sel = null; renderInv(); const fn = s.use && s.use[k], P = PERSON[s.id];
  if (fn) fn(); else if (P) say(P === 'keeper' ? cap(t('L.keeper')) : P, t('D.no_' + (P === 'keeper' ? 'keeper' : P.toLowerCase())), P === 'keeper' ? null : s.talk); else sheet(s, t('tryUse', { i: t('items.' + k)[0].toLowerCase(), t: inText(s) }));
  save();
}
// card for a thing: what you see, and what you could do with it. It stays open, so trying everything is quick
function sheet(s, txt) {
  const look = typeof s.look === 'function' ? s.look() : s.look, [h] = words(txt || look || t('fall.look'));
  msg.innerHTML = `<b class="who">${cap(spotName(s))}</b><p>${h}</p><div class="verbs three">${['take', 'talk', 'use'].map(v => `<button data-v="${v}">${VICON[v]}<span>${t('verbs.' + v)}</span></button>`).join('')}</div>`;
  msg.querySelectorAll('[data-v]').forEach(b => b.onclick = () => doAct(s, b.dataset.v));
  openSheet('card'); onTap = null;
}
// choose something from the chest for this person or thing
function picker(s) {
  const P = PERSON[s.id], name = P === 'keeper' ? cap(t('L.keeper')) : P || cap(spotName(s)); if (!S.inv.length) return P ? say(null, t('U.emptyGive')) : sheet(s, t('fall.use')); wordsDone = 0;
  msg.innerHTML = `<b class="who">${name}</b><p>${P ? t('U.giveWhat') : t('U.useOn', { t: inText(s) })}</p><div class="pickr">${S.inv.map(k => `<button data-k="${k}"><img src="assets/icon_${k}.webp" alt=""><span>${t('items.' + k)[0]}</span></button>`).join('')}</div>`;
  msg.querySelectorAll('[data-k]').forEach(b => b.onclick = () => useOn(s, b.dataset.k)); openSheet(P ? 'talk' : 'card', P === 'keeper' ? name : P); onTap = null;
}

/* ---- chest ---- */
function renderInv() {
  let h = `<div class="none">${t('U.emptyChest')}</div>`; const n = Math.max(6, S.inv.length);
  for (let i = 0; i < n; i++) { const k = S.inv[i]; h += k ? `<button class="slot${k === sel ? ' on' : ''}" data-k="${k}" aria-label="${t('items.' + k)[0]}" title="${t('items.' + k)[0]}"><img src="assets/icon_${k}.webp" alt="" draggable="false"><span>${t('items.' + k)[0]}</span></button>` : '<div class="slot empty"></div>'; }
  inv.innerHTML = h; inv.classList.toggle('bare', !S.inv.length);
  $('#bagI').innerHTML = sel ? `<img src="assets/icon_${sel}.webp" alt="">` : VICON.chest; $('#bagN').textContent = S.inv.length || ''; $('#bag').classList.toggle('on', !!sel);
}
function pickItem(k) {
  if (!k) return; if (sel === k) { sel = null; renderInv(); return hideSheet(); }
  sel = k; renderInv(); snd.play('pick'); const near = promptSpot, [h] = words(t('items.' + k)[1]);
  msg.innerHTML = `<b class="who">${t('items.' + k)[0]}</b><p>${h}</p><p><i>${t('tapUse')}</i></p>${near ? `<button class="cont">${t('U.useOnBtn', { t: inText(near) })}</button>` : ''}`;
  if (near) msg.querySelector('.cont').onclick = () => { face(near); useOn(near, k); };
  openSheet('card'); onTap = hideSheet;
}
inv.addEventListener('click', e => { const el = e.target.closest('[data-k]'); if (el) pickItem(el.dataset.k); });
$('#bag').onclick = () => { if (sel) { sel = null; renderInv(); hideSheet(); return; } hideSheet(); body.classList.toggle('bagopen'); };

/* ---- who says what ---- */
const readQ = () => (S.q = S.q || {});
const ask = (k, who, ans, back) => ({ t: t('D.' + k), old: !!readQ()[k], a: () => { readQ()[k] = 1; say(who, ans(), back); } });
const firstLook = (id, txt) => { if (readQ()['met_' + id]) return ''; readQ()['met_' + id] = 1; return t(txt); };
const tomeuTalk = () => dialog('Tomeu', [
  { t: t('D.t1'), old: !!F.metTomeu, a: () => { F.metTomeu = 1; if (F.oarGiven && F.lanternGiven) return depart(); say('Tomeu', t('D.t1r'), tomeuTalk); } },
  ask('t2', 'Tomeu', () => t('D.t2r'), tomeuTalk), ask('t3', 'Tomeu', () => t('D.t3r'), tomeuTalk),
  ...(!F.free ? [{ t: t('D.t5'), old: !!readQ().t5, a: () => { F.askedDog = readQ().t5 = 1; say('Tomeu', t('D.t5r'), tomeuTalk); } }] : []),
  { t: t('D.t4'), a: () => say('Tomeu', t('D.t4r')) }
], firstLook('tomeu', 'S.tomeuLook'), spotBy('tomeu'));
function giveTomeu(k) {
  reach(); if (k === 'oar') { F.oarGiven = 1; drop('oar'); } else { F.lanternGiven = 1; drop('lantern'); }
  if (F.oarGiven && F.lanternGiven) say('Tomeu', F.free ? t('D.tBothHappy') : t('D.tBoth'), depart);
  else say('Tomeu', k === 'oar' ? t('D.tOarGiven') : t('D.tLampGiven'));
}
function depart() { hideSheet(); F.atSea = 1; add('lantern', true); save(); crossing(); }
const pepaTalk = () => dialog('Pepa', [
  ask('p1', 'Pepa', () => t('D.p1r'), pepaTalk),
  ask('p2', 'Pepa', () => F.gotLantern ? t('D.p2have') : t('D.p2r', { r: F.gaveRose ? t('D.p2rose') : '', f: F.gaveFish ? t('D.p2fish') : '' }), pepaTalk),
  ask('p3', 'Pepa', () => t('D.p3r'), pepaTalk),
  { t: t('D.p5'), old: !!readQ().p5, a: () => { F.askedDog = readQ().p5 = 1; say('Pepa', F.free ? t('D.p5free') : t('D.p5r'), pepaTalk); } },
  { t: t('D.p4'), a: () => say('Pepa', t('D.p4r')) }
], firstLook('pepa', 'S.pepaLook'), spotBy('pepa'));
function pepaGive(k) {
  reach(); drop(k); if (k === 'rosemary') F.gaveRose = 1; else F.gaveFish = 1;
  if (F.gaveRose && F.gaveFish) { F.gotLantern = 1; add('lantern'); say('Pepa', t('D.pBoth')); }
  else say('Pepa', k === 'rosemary' ? t('D.pRose') : t('D.pFish'));
}
const brunoTalk = () => dialog('Bruno', [
  ask('b1', 'Bruno', () => t('D.b1r'), brunoTalk), ask('b2', 'Bruno', () => F.line ? t('D.b2have') : t('D.b2r'), brunoTalk), ask('b3', 'Bruno', () => t('D.b3r'), brunoTalk),
  { t: t('D.b4'), a: () => say('Bruno', t('D.b4r')) }
], firstLook('bruno', 'S.brunoLook'), spotBy('bruno'));

/* ---- in the cave ---- */
const caveTalk = () => dialog('Tomeu', [{ t: t('D.c1'), a: () => say('Tomeu', F.lit ? t('S.caveTomeuLit') : t('S.caveTomeuDark'), caveTalk) }, { t: t('D.c2'), a: () => say('Tomeu', t('D.c2r'), rowBack) }, { t: t('D.t4'), a: hideSheet }]);
function rowBack() { hideSheet(); fade(() => { enterWorld(9, 6); player.root.rotation.y = 0; cam.yaw = Math.PI; cam.dist = 7.5; snapCam(); snd.play('oar'); refreshWhere(); save(); }); }
const kName = () => cap(t('L.keeper'));
const keeperTalk = () => has('chart') ? say(kName(), t(F.done ? 'S.keeperAfter' : 'S.keeperDone'), F.done ? null : () => { hideSheet(); ending(); }) : say(kName(), t('S.keeperTalk'), F.free ? () => say(kName(), t('S.keeperHappy'), keeperRiddle) : keeperRiddle);
const keeperRiddle = () => dialog(kName(), [
  { t: t('S.riddleA1'), a: () => say(kName(), t('S.riddleR1'), keeperRiddle) },
  { t: t('S.riddleA2'), a: () => say(kName(), t('S.riddleR2'), () => { add('chart', true); save(); hideSheet(); ending(); }) },
  { t: t('S.riddleA3'), a: () => say(kName(), t('S.riddleR3'), keeperRiddle) }
], t('S.riddleQ'));
