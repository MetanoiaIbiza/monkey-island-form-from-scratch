// The screen during play: goals with a button that walks there, one big action button, names that never overlap.
// Cut out of an older state of game/main.js. It does not run alone: README.md says which names came from the rest of that file and what they are called now.

const SP = id => { const s = spots.find(x => x.id === id); return s ? s.pos : null; };
const CASTPOS = new THREE.Vector3(2, 0, -1);
function objective() {
  let k, tg;
  if (active === cave) { if (has('chart')) return { k: 'done', target: null }; if (!F.lit) [k, tg] = ['cave1', SP('niche')]; else if (!F.open) [k, tg] = ['cave2', SP('niche')]; else [k, tg] = ['cave3', SP('keeper')]; return { k, target: tg }; }
  if (F.done) return nPages() < 5 ? { k: 'pages', target: null, n: nPages() } : { k: 'done', target: null };
  if (!F.metTomeu) [k, tg] = ['meet', SP('tomeu')];
  else if (!F.oarGiven) { if (!F.door) [k, tg] = has('driftwood') ? ['door', SP('door')] : ['drift', SP('drift')]; else if (!F.oar) [k, tg] = ['oar', SP('oar')]; else [k, tg] = ['giveOar', SP('tomeu')]; }
  else if (!F.lanternGiven) {
    if (!F.gotLantern) {
      if (!F.gaveRose) { if (has('rosemary')) [k, tg] = ['rose', SP('pepa')]; else if (!F.goat) [k, tg] = has('biscuit') ? ['goat', SP('goat')] : ['jar', SP('jar')]; else [k, tg] = ['pick', SP('rose')]; }
      else if (has('fish')) [k, tg] = ['fish', SP('pepa')];
      else if (!F.line) [k, tg] = has('shell') ? ['bruno', SP('bruno')] : ['shell', SP('shell')];
      else if (!has('mussel')) [k, tg] = ['bait', SP('pool')];
      else [k, tg] = ['cast', CASTPOS];
    } else [k, tg] = ['lamp', SP('tomeu')];
  } else [k, tg] = ['row', SP('tomeu')];
  return { k, target: tg };
}
function sideQuest() {
  if (F.free || active === cave || !F.metTomeu) return null;
  if (!F.askedDog) return { k: 'dog1', target: SP('chain') };
  if (!has('key') && !F.gotKey) return { k: 'dog2', target: SP('keyhook') };
  return { k: 'dog3', target: SP('chain') };
}
const wpEl = $('#wp'), wpdEl = $('#wpd'), castSpot = { id: 'cast', label: 'cast', pos: CASTPOS, r: 3, look: () => t('S.seaLook'), take: () => t('S.seaTake'), talk: () => say(null, t('S.seaTalk')) };
let promptSpot = null, atWater = false, lastGoal = '', lastPrompt = '';
const _wv = new THREE.Vector3();
function updateHUD(tt) {
  const ob = objective(), sq = sideQuest(), p = player.root.position, on = STATE === 'play' && !scene && !talkCam, W = innerWidth, Hh = innerHeight;
  setT($('#objT'), t('O.' + ob.k, { n: ob.n })); if (lastGoal !== ob.k) { if (lastGoal && STATE === 'play') { const o = $('#obj'); o.classList.remove('new'); void o.offsetWidth; o.classList.add('new'); snd.play('goal'); } lastGoal = ob.k; }
  const dist = ob.target ? Math.hypot(ob.target.x - p.x, ob.target.z - p.z) : 0;
  setT($('#objD'), ob.target && dist > 3 && SET.wp ? `${Math.round(dist)} ${t('U.m')}` : ''); $('#objgo').hidden = !(ob.target && dist > 4 && active === world && SET.wp);
  $('#side').hidden = !sq; if (sq) { setT($('#sideT'), t('O.' + sq.k)); $('#sidego').hidden = !SET.wp || Math.hypot(sq.target.x - p.x, sq.target.z - p.z) < 4; }
  // 3D waypoint + edge arrow
  const show = SET.wp && ob.target && dist > 4 && on;
  if (active === world && wpMarker) { wpMarker.visible = !!show; if (show) { wpMarker.position.set(ob.target.x, Math.max(groundY(ob.target.x, ob.target.z), 0) + 3.2 + Math.sin(tt * 2.4) * .15, ob.target.z); wpMarker.userData.dm.rotation.y = tt * 1.5; wpMarker.scale.setScalar(Math.min(4, Math.max(1, dist / 18))); } }
  let edge = false;
  if (show) {
    const v = _wv.set(ob.target.x, (active === world ? Math.max(H(ob.target.x, ob.target.z), 0) : 0) + 3.2, ob.target.z).project(camera), behind = v.z > 1; let x = (v.x * .5 + .5) * W, y = (-v.y * .5 + .5) * Hh;
    // keep the arrow clear of the panels at the top and the controls at the bottom
    const m = 34, top = MOBILE ? (Hh < 480 ? 96 : 190) : 120, bot = MOBILE ? (Hh < 480 ? 150 : 215) : 120;
    if (behind || x < m || x > W - m || y < top - 60 || y > Hh - bot) { let dx = v.x, dy = -v.y; if (behind) { dx = -dx; dy = -dy; } const a = Math.atan2(dy, dx), cy = (top + Hh - bot) / 2, r = Math.min((W / 2 - m) / Math.abs(Math.cos(a) || 1e-3), ((Hh - bot - top) / 2) / Math.abs(Math.sin(a) || 1e-3)); x = W / 2 + Math.cos(a) * r; y = cy + Math.sin(a) * r; edge = true; wpEl.style.transform = `translate(${x}px,${y}px) rotate(${a + Math.PI / 2}rad)`; wpdEl.style.transform = `translate(${Math.max(26, Math.min(W - 26, x))}px,${y + 22}px) translateX(-50%)`; setT(wpdEl, `${Math.round(dist)} ${t('U.m')}`); }
  }
  wpEl.style.display = wpdEl.style.display = edge ? 'block' : 'none';
  // the nearest thing within reach goes on the action button
  let best = null, bd = 1e9; const fx = Math.sin(player.root.rotation.y), fz = Math.cos(player.root.rotation.y);
  if (on) for (const s of spots) { if (!!s.cave !== (active === cave) || s.isSea || s.far || !visibleSpot(s)) continue; const dx = s.pos.x - p.x, dz = s.pos.z - p.z, d = Math.hypot(dx, dz); if (d > s.r + .9) continue; const sc = d - (dx * fx + dz * fz) / (d || 1) * .7 + (s.id === 'tower' || s.id === 'cuts' ? 6 : 0) - (PERSON[s.id] ? .6 : 0) - (s.id.startsWith('page_') ? 1.5 : 0) - (s.id === 'oar' ? 1 : 0) - (s === promptSpot ? .35 : 0) - (s.direct ? stoneBias(s) : 0) - (s.pos === ob.target || sq && s.pos === sq.target ? 1.2 : 0); if (sc < bd) { bd = sc; best = s; } }
  if (on && frames % 12 === 0) atWater = has('line') && !F.gaveFish && !has('fish') && active === world && nearWater();
  if (on && atWater && (!best || bd > 1 && has('mussel'))) { castSpot.pos.set(p.x, 0, p.z); best = castSpot; } else castSpot.pos.set(2, 0, -1);
  promptSpot = best; const pr = $('#prompt'); pr.hidden = !(best && sheetEl.hidden && !body.classList.contains('bagopen'));
  if (best) { const v = mainOf(best), key = best.id + v + LANG + (typeof best.label === 'function' ? best.label() : ''); if (key !== lastPrompt) { lastPrompt = key; const nm = v === 'fish' ? t('U.castHere') : cap(spotName(best)); $('#promptT').textContent = nm; $('#promptI').innerHTML = best.direct && !sel ? VICON.take : actIcon(v); pr.setAttribute('aria-label', (v.startsWith('use:') ? t('verbs.use') : v === 'fish' ? '' : t('verbs.' + v)) + ' ' + nm); } }
  $('#paw').hidden = !(F.free && active === world && nPages(true) < 4); $('#paw').classList.toggle('on', !!seek);
  // cards close themselves once you walk away
  if (sheetPlainAt && !$('#reel') && p.distanceTo(sheetPlainAt) > 2.6) hideSheet();
}
// stones in the cave sit side by side: the one the player looks at wins
function stoneBias(s) { s.obj.getWorldPosition(_wv).project(camera); return 1.2 - Math.min(1.2, Math.abs(_wv.x) * 2.4); }
$('#prompt').onclick = () => { if (promptSpot) doMain(promptSpot); };
$('#objbtn').onclick = $('#hintbtn').onclick = () => { if (STATE === 'play') showHint(); };
$('#sidebtn').onclick = () => { const q = sideQuest(); if (q && STATE === 'play') say(t('U.side'), t('H.' + q.k)); };
const goThere = g => { if (!g || !g.target || !free()) return; hideSheet(); snd.play('pick'); walkTo(g.target.x, g.target.z, spots.filter(s => s.pos === g.target && visibleSpot(s)).sort((a, b) => a.r - b.r)[0] || null, 'stop'); };
$('#objgo').onclick = () => goThere(objective());
$('#sidego').onclick = () => goThere(sideQuest());
$('#paw').onclick = () => seekPages();

/* ================= labels ================= */
const lblBox = $('#labels'), lblPool = Array.from({ length: 5 }, () => { const e = document.createElement('span'); e.className = 'lb'; e.hidden = true; $('#labels').appendChild(e); return e; });
const _lv = new THREE.Vector3();
function updateLabels() {
  let n = 0;
  if (STATE === 'play' && !talkCam && !scene && !fish) {
    const p = player.root.position, reach = active === cave ? 9 : 14, W = innerWidth, Hh = innerHeight, used = [];
    const list = spots.filter(s => !!s.cave === (active === cave) && !s.isSea && !s.far && visibleSpot(s)).map(s => [s, Math.hypot(s.pos.x - p.x, s.pos.z - p.z)]).filter(([, d]) => d < reach).sort((a, b) => a[1] - b[1]).slice(0, 5);
    for (const [s] of list) {
      if (s.obj && s.obj.getWorldPosition) s.obj.getWorldPosition(_lv); else _lv.copy(s.pos);
      _lv.y += s.lift || 2.1; _lv.project(camera); if (_lv.z > 1 || Math.abs(_lv.x) > 1.02 || Math.abs(_lv.y) > 1.02) continue;
      const x = (_lv.x * .5 + .5) * W, y = (-_lv.y * .5 + .5) * Hh, name = cap(spotName(s)), hw = name.length * 4 + 14;
      if (used.some(u => Math.abs(u.x - x) < u.hw + hw && Math.abs(u.y - y) < 25)) continue;   // nearest name wins, no overlaps
      used.push({ x, y, hw }); const e = lblPool[n++]; if (e.textContent !== name) e.textContent = name; e.hidden = false; e.classList.toggle('on', hoverSpot === s || promptSpot === s); e.style.transform = `translate(${x.toFixed(1)}px,${y.toFixed(1)}px) translate(-50%,-100%)`;
    }
  }
  for (; n < lblPool.length; n++) if (!lblPool[n].hidden) lblPool[n].hidden = true;
}
