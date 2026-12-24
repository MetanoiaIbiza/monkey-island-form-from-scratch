// The last page: the chart has one blank corner, the player signs it with a finger or the mouse, and it is shown once more at the end.
// Cut out of an older state of game/main.js. It does not run alone: README.md says which names came from the rest of that file and what they are called now.
// S.sig = the signature: strokes, each a list of [x, y] in 0..1 of the box SIGBOX. F.done = signed.

/* ---- sign it ---- */
let ink = [];
let signBase = null; const CORNER = [.53, .53, .47, .47];
function drawSign(z = 0) {
  if (!signBase) { signBase = document.createElement('canvas'); signBase.width = 1620; signBase.height = 1080; drawLast(signBase.getContext('2d'), 1620, 1080); }
  const g = $('#signC').getContext('2d'), e = z * z * (3 - 2 * z), [x, y, w, h] = CORNER.map((v, i) => v + ((i < 2 ? 0 : 1) - v) * e); g.drawImage(signBase, x * 1620, y * 1080, w * 1620, h * 1080, 0, 0, 1080, 720);
  g.save(); g.scale(1 / w, 1 / h); g.translate(-x * 1080, -y * 720); drawSig(g, 1080, 720, ink, t('U.signHere'), F.done ? fillText('{you}') : ''); g.restore();
}
{ const c = $('#signC'); let cur = null; const at = e => { const r = c.getBoundingClientRect(), [x, y, w, h] = SIGBOX, [X, Y, WW, HH] = CORNER; return [clamp((X + (e.clientX - r.left) / r.width * WW - x) / w, .01, .99), clamp((Y + (e.clientY - r.top) / r.height * HH - y) / h, .02, .98)].map(v => +v.toFixed(3)); };
  c.addEventListener('pointerdown', e => { e.preventDefault(); if (F.done) return; c.setPointerCapture(e.pointerId); cur = [at(e)]; ink.push(cur); drawSign(); snd.play('sign'); });
  c.addEventListener('pointermove', e => { if (!cur) return; const q = at(e), l = cur[cur.length - 1]; if (Math.hypot(q[0] - l[0], q[1] - l[1]) > .012 && cur.length < 400) { cur.push(q); drawSign(); } });
  for (const n of ['pointerup', 'pointercancel']) c.addEventListener(n, () => { cur = null; }); }
$('#signNo').onclick = () => { if (F.done) return; ink = []; drawSign(); };
$('#signOk').onclick = () => {
  if (F.done) return; S.sig = ink; F.done = 1; save(); snd.play('win'); ink = S.sig; $('#signOk').disabled = $('#signNo').disabled = true; const t0 = performance.now() + 350;
  const out = () => { const z = CALM ? 1 : clamp((performance.now() - t0) / 1500, 0, 1); drawSign(z); if (z < 1) return requestAnimationFrame(out); setTimeout(() => { closeAll(); STATE = 'play'; body.classList.remove('menu'); wayHome(); }, 1100); }; out();
};
function ending() { ink = []; signBase = null; $('#signOk').disabled = $('#signNo').disabled = false; hideSheet(); STATE = 'paused'; body.classList.add('menu'); stack.length = 0; show('sign'); drawSign(); snd.play('page'); }

/* ---- the end card shows the signed chart ---- */
function showEnd() {
  const n = nPages();
  $('#endTitle').textContent = t('endTitle'); $('#endP1').innerHTML = F.free ? t('endHappy') : t('endNoHappy');
  $('#pages').innerHTML = n === 5 ? t('endAll') : t('endSome', { n }); $('#theEnd').textContent = t('theEnd'); drawLast($('#endC').getContext('2d'), 1080, 720, { sig: S.sig || [], name: fillText('{you}'), person: true, dog: !!F.free });
  STATE = 'paused'; body.classList.add('menu'); stack.length = 0; show('end');
}

/* ---- a game that was left before signing goes on there: in startGame(), after the saved place is shown ---- */
// if (has('chart') && !F.done) return ending();
