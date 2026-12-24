// Fingers, mouse and keys: a thumb stick that starts where the thumb lands, taps that accept a near miss, walking to what was tapped.
// Cut out of an older state of game/main.js. It does not run alone: README.md says which names came from the rest of that file and what they are called now.

// pointer input on the 3D view: drag = look, tap = walk / interact
const ray = new THREE.Raycaster(), ndc = new THREE.Vector2(); ray.layers.enable(1);
const ptrs = new Map(); let dragMoved = 0, pinch0 = 0;
canvas.addEventListener('contextmenu', e => e.preventDefault());
canvas.addEventListener('pointerdown', e => { if (STATE !== 'play' || scene) return; canvas.setPointerCapture(e.pointerId); ptrs.set(e.pointerId, { x: e.clientX, y: e.clientY, b: e.button }); dragMoved = 0; if (ptrs.size === 2) { const [a, b] = [...ptrs.values()]; pinch0 = Math.hypot(a.x - b.x, a.y - b.y); } });
canvas.addEventListener('pointermove', e => {
  const pr = ptrs.get(e.pointerId);
  if (!pr) { if (!MOBILE && STATE === 'play') hover(e); return; }
  const dx = e.clientX - pr.x, dy = e.clientY - pr.y; pr.x = e.clientX; pr.y = e.clientY;
  if (ptrs.size === 2) { const [a, b] = [...ptrs.values()]; const d = Math.hypot(a.x - b.x, a.y - b.y); cam.dist = Math.max(3, Math.min(16, cam.dist * pinch0 / d)); pinch0 = d; dragMoved += 99; return; }
  dragMoved += Math.abs(dx) + Math.abs(dy); lastDrag = clock.elapsedTime; cam.yaw -= dx * .006 * SET.sens; cam.pitch = Math.max(.05, Math.min(1.25, cam.pitch + dy * .004 * SET.sens * (SET.inv ? -1 : 1)));
});
canvas.addEventListener('pointerup', e => { const pr = ptrs.get(e.pointerId); ptrs.delete(e.pointerId); if (pr && pr.b === 0 && dragMoved < 8 && ptrs.size === 0) clickAt(e); });
canvas.addEventListener('pointercancel', e => ptrs.delete(e.pointerId));
canvas.addEventListener('wheel', e => { e.preventDefault(); cam.dist = Math.max(3, Math.min(16, cam.dist * (1 + Math.sign(e.deltaY) * .1))); }, { passive: false });
// thumb stick (touch): starts wherever the thumb lands in the lower left; a short tap there still taps the 3D view
{
  const J = $('#joy'), R = J.querySelector('.ring'), K = J.querySelector('.knob'), RAD = 50; let id = null, ox = 0, oy = 0, x0 = 0, y0 = 0, t0 = 0, far = 0;
  const upd = e => { let x = (e.clientX - ox) / RAD, y = (e.clientY - oy) / RAD; const l = Math.hypot(x, y); if (l > 1) { x /= l; y /= l; } joy.x = x; joy.y = -y; joy.on = far > 7; K.style.transform = `translate(${x * 38}px,${y * 38}px)`; J.classList.toggle('run', joy.on && l > .88); };
  J.addEventListener('pointerdown', e => { if (id !== null || STATE !== 'play' || scene) return; id = e.pointerId; J.setPointerCapture(id); const r = R.getBoundingClientRect(), cx = r.left + r.width / 2, cy = r.top + r.height / 2; far = 0; x0 = e.clientX; y0 = e.clientY; t0 = performance.now();
    if (Math.hypot(x0 - cx, y0 - cy) < r.width * .62) { ox = cx; oy = cy; far = 9; } else { ox = x0; oy = y0; R.style.transform = `translate(${x0 - cx}px,${y0 - cy}px)`; } upd(e); });
  J.addEventListener('pointermove', e => { if (e.pointerId !== id) return; far = Math.max(far, Math.hypot(e.clientX - x0, e.clientY - y0)); upd(e); });
  const end = (e, tap) => { if (e.pointerId !== id) return; id = null; const quick = tap && Math.hypot(e.clientX - x0, e.clientY - y0) < 8 && performance.now() - t0 < 260 && R.style.transform; joy.on = false; joy.x = joy.y = 0; K.style.transform = R.style.transform = ''; J.classList.remove('run'); if (quick) clickAt(e); };
  J.addEventListener('pointerup', e => end(e, true)); J.addEventListener('pointercancel', e => end(e, false));
}
addEventListener('keydown', e => {
  const k = e.key.toLowerCase();
  if (scene) { if (['escape'].includes(k)) skipFilm(); else if (['enter', ' ', 'e'].includes(k)) nextLine(); if (k !== 'tab') e.preventDefault(); return; }
  if (k === 'escape') { e.preventDefault(); if (STATE === 'play') return fish ? stopFish() : sheetEl.hidden ? openPause() : hideSheet(); if (STATE === 'paused' && $('#sign').hidden && $('#end').hidden) return backScreen(); return; }
  if (STATE !== 'play' || fish && !['enter', ' ', 'e'].includes(k)) return;
  const onButton = document.activeElement && document.activeElement.tagName === 'BUTTON' && document.activeElement !== canvas;
  if (!sheetEl.hidden) {
    const n = +k, list = msg.querySelectorAll('.opts button,.verbs button,.pickr button'); if (n > 0 && list[n - 1]) { list[n - 1].click(); return; }
    if ($('#reel')) { if (['e', 'enter', ' '].includes(k)) { e.preventDefault(); if (!e.repeat) reelIn(); } return; }
    if (k === 'e' || ((k === 'enter' || k === ' ') && !onButton)) { e.preventDefault(); if (!e.repeat) tapSheet(); return; }
  } else if ((k === 'e' || (k === 'enter' && !onButton)) && !e.repeat) { if (promptSpot) doMain(promptSpot); return; }
  keys[k] = true;
  if (k === 'm') openScreen('mapscreen'); if (k === 'j') openScreen('journal'); if (k === 'h') showHint(); if (k === 'q') seekPages();
  if (['arrowup', 'arrowdown', 'arrowleft', 'arrowright', ' '].includes(k)) e.preventDefault();
});
addEventListener('keyup', e => { keys[e.key.toLowerCase()] = false; });
addEventListener('blur', () => { for (const k in keys) keys[k] = false; });
function pick(e) {
  const r = canvas.getBoundingClientRect(); ndc.set((e.clientX - r.left) / r.width * 2 - 1, -(e.clientY - r.top) / r.height * 2 + 1); ray.setFromCamera(ndc, camera);
  const cand = pickables.filter(m => { const s = m.userData.spot; return s && !!s.cave === (active === cave) && visibleSpot(s) && !s.isSea; });
  const hits = ray.intersectObjects(cand, false);
  const ground = active === world ? ray.intersectObjects(terrainChunks, false)[0] : ray.intersectObject(CAVE.ledge, false)[0];
  if (hits[0] && (!ground || hits[0].distance < ground.distance + .5)) return { spot: hits[0].object.userData.spot, point: hits[0].point };
  // small things are hard to hit with a finger: accept a near miss
  let near = null, nd = MOBILE ? 34 : 16; for (const s of spots) { if (!!s.cave !== (active === cave) || s.isSea || s.far || !s.obj || !visibleSpot(s)) continue; s.obj.getWorldPosition(_lv); if (_lv.distanceTo(camera.position) > 26) continue; _lv.y += Math.min(.9, (s.lift || 1.8) * .5); _lv.project(camera); if (_lv.z > 1) continue; const d = Math.hypot((_lv.x * .5 + .5) * r.width - (e.clientX - r.left), (-_lv.y * .5 + .5) * r.height - (e.clientY - r.top)); if (d < nd) { nd = d; near = s; } }
  if (near) return { spot: near };
  if (ground) return { ground: ground.point };
  if (active === world) { const wh = ray.intersectObject(water, false)[0]; if (wh) return { sea: wh.point }; }
  return null;
}
let hoverSpot = null, talkCam = null;
function hover(e) { const h = pick(e); hoverSpot = h && h.spot; canvas.style.cursor = hoverSpot ? 'pointer' : 'default'; }
function clickAt(e) {
  if (busy || scene || fish) return; if (talkCam) return tapSheet(); body.classList.remove('bagopen'); const h = pick(e); if (!h) return;
  if (h.spot) return tapSpot(h.spot);
  if (h.sea) {
    const p = player.root.position; const dv = new THREE.Vector3(h.sea.x - p.x, 0, h.sea.z - p.z); const L = Math.min(60, dv.length()); dv.normalize(); let best = p.clone();
    for (let s = 0; s < L; s += .5) { const q = p.clone().addScaledVector(dv, s); if (H(q.x, q.z) > -.2) best = q; else break; }
    const sea = spots.find(s => s.id === 'sea'); sea.pos = best; return tapSpot(sea);
  }
  if (h.ground) { if (sheetPlainAt) hideSheet(); walkTo(h.ground.x, h.ground.z); }
}
function visibleSpot(s) { return !s.show || s.show(); }
function tapSpot(s, act = null) {
  const p = player.root.position, sp = s.pos, d = Math.hypot(sp.x - p.x, sp.z - p.z);
  if (s.far) { lookAtY(player.root, sp.x, sp.z); return arrive(s, false, act); }
  if (d <= Math.max(1.3, s.r * .8)) { stopRoute(); return arrive(s, false, act); }
  if (sheetPlainAt) hideSheet(); walkTo(sp.x, sp.z, s, act);
}
function arrive(s, blocked, act) {
  if (blocked) { const p = player.root.position; if (Math.hypot(s.pos.x - p.x, s.pos.z - p.z) > s.r * 2.2) return say(null, t('tooFar')); }
  if (act === 'stop') return;
  face(s);
  if (act) return doAct(s, act);
  if (sel) return useOn(s, sel);
  if (s.direct) { s.direct(); save(); return; }
  if (PERSON[s.id] || s.id === 'happy' && F.free) return doAct(s, 'talk');
  sheet(s);
}
function face(s) { if (s.far) return; const v = s.obj && s.obj.getWorldPosition && !s.isSea ? s.obj.getWorldPosition(new THREE.Vector3()) : s.isSea ? new THREE.Vector3(s.pos.x, 0, s.pos.z - 9) : s.pos; lookAtY(player.root, v.x, v.z); }
const spotName = s => t('L.' + (typeof s.label === 'function' ? s.label() : s.label));
const cap = s => s.charAt(0).toUpperCase() + s.slice(1);
// name inside a sentence: "the tower door" but "Pepa"; Spanish names already carry their article
const PROPER = { tomeu: 1, ctomeu: 1, pepa: 1, bruno: 1, happy: 1, boat: 1, vedra: 1 };
const inText = s => { const n = spotName(s); return LANG === 'en' && !PROPER[s.id] ? 'the ' + n.replace(/^The /, '').toLowerCase().replace('keeper', 'Keeper') : n; };
