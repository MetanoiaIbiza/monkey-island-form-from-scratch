// Fishing as a small duel: a float on the real water, a bite after a while, then a needle and three hits. The fish flies into the hand.
// Cut out of an older state of game/main.js. It does not run alone: README.md says which names came from the rest of that file and what they are called now.

/* ---------- fishing: a float on real water, then a duel with the needle ---------- */
let fish = null, floatObj, fishObj, fishLine, ring;
function buildTackle() {
  floatObj = new THREE.Group(); mesh(new THREE.SphereGeometry(.085, 14, 10), std('#d6402a', .35), 0, .03, 0, floatObj); mesh(new THREE.SphereGeometry(.087, 14, 10, 0, 6.3, 1.75, 1.4), std('#f6ecd4', .5), 0, .03, 0, floatObj); mesh(new THREE.CylinderGeometry(.009, .009, .24, 5), std('#2a1d12'), 0, .16, 0, floatObj);
  fishObj = new THREE.Group(); { const red = std('#c23a24', .4), dk = std('#7a1d14', .5), b = mesh(new THREE.SphereGeometry(.17, 18, 14), red, 0, 0, 0, fishObj); b.scale.set(.62, .85, 1.55); const h = mesh(new THREE.SphereGeometry(.13, 14, 12), red, 0, -.01, .17, fishObj); h.scale.set(.8, .85, 1); for (const s of [-1, 1]) { mesh(new THREE.SphereGeometry(.026, 8, 8), std('#f2d27a', .2), s * .085, .055, .23, fishObj); mesh(new THREE.SphereGeometry(.013, 6, 6), std('#0d0a08', .2), s * .1, .058, .24, fishObj); const fn = mesh(new THREE.ConeGeometry(.1, .22, 5), dk, s * .13, -.03, .06, fishObj); fn.rotation.set(-1.2, 0, s * 1.1); fn.scale.z = .25; } for (let i = 0; i < 7; i++) { const sp = mesh(new THREE.ConeGeometry(.018, .13 - Math.abs(i - 2) * .012, 5), dk, 0, .16 - Math.abs(i - 2) * .012, .14 - i * .055, fishObj); sp.rotation.x = -.45; } const tl = mesh(new THREE.ConeGeometry(.13, .2, 6), dk, 0, 0, -.33, fishObj); tl.rotation.x = Math.PI / 2; tl.scale.x = .22; }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(16 * 3), 3)); fishLine = new THREE.Line(g, new THREE.LineBasicMaterial({ color: '#fff3d8', transparent: true, opacity: .75 })); fishLine.frustumCulled = false;
  ring = new THREE.Mesh(new THREE.RingGeometry(.8, 1, 40).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: '#ffffff', transparent: true, opacity: 0, depthWrite: false })); ring.userData.t = 9;
  for (const o of [floatObj, fishObj, fishLine]) o.visible = false; world.add(floatObj, fishObj, fishLine, ring);
}
function splashAt(p, s = 1) { ring.position.set(p.x, .05, p.z); ring.userData.t = 0; ring.userData.s = s; }
function fishing() {
  if (fish) return; if (!nearWater()) return say(null, t('S.fishFar')); if (!has('mussel')) return say(null, t('S.seaBare')); const p = player.root.position, yaw = player.root.rotation.y; let best = null, bs = -1e9;
  for (let a = 0; a < 6.28; a += .2) { const x = p.x + Math.sin(a) * 7, z = p.z + Math.cos(a) * 7; if (H(x, z) > -.35 || H(p.x + Math.sin(a) * 5, p.z + Math.cos(a) * 5) > .1) continue; const sc = Math.cos(a - yaw) * .4 + Math.min(1.5, -H(x, z)) - Math.abs(wrap(a - Math.atan2(-30 - p.x, -485 - p.z))) * .3 - (Math.hypot(x - 13, z + 6.5) < 4.5 ? 3 : 0); if (sc > bs) { bs = sc; best = [x, z]; } }
  if (!best) return say(null, t('S.fishFar')); hideSheet(); stopRoute(); pace = 0; sel = null; renderInv(); lookAtY(player.root, best[0], best[1]);
  fish = { phase: 'cast', t: 0, to: V3(best[0], 0, best[1]), at: V3(p.x, p.y + 1.4, p.z), ph: 0, speed: 1, zw: .28, z0: Math.random() * .5 + .1, pos: 0, hits: 0, miss: 0 }; body.classList.add('fishing'); snd.play('cast');
}
function stopFish() { if (!fish || fish.phase === 'land') return; endFish(); snd.play('reel'); say(null, t('S.fishStop')); }
function endFish() { fish = null; body.classList.remove('fishing'); for (const o of [floatObj, fishLine, fishObj]) o.visible = false; }
const dots = n => '<i class="f"></i>'.repeat(n) + '<i></i>'.repeat(3 - n);
function fishCard(bite) {
  const f = fish; msg.innerHTML = `<b class="who">${t('S.fishTitle')}</b><p>${t(bite ? 'S.fishText' : 'S.fishWait')}</p>${bite ? `<div class="fishn"><span id="fh"></span><span id="fm"></span></div><div class="track"><div class="zone" id="fz"></div><div class="needle" id="fn"></div></div><button class="cont" id="reel">${t('S.reel')}</button>` : ''}`;
  openSheet('card'); sheetPlainAt = null; onTap = null; if (!bite) return; fishShow(); const b = $('#reel'); b.onpointerdown = e => { e.preventDefault(); reelIn(); }; b.focus({ preventScroll: true });
}
function fishShow() { const f = fish, z = $('#fz'); if (!f || !z) return; $('#fh').innerHTML = t('U.reels') + dots(f.hits); $('#fm').innerHTML = t('U.slips') + dots(f.miss); z.style.left = f.z0 * 100 + '%'; z.style.width = f.zw * 100 + '%'; }
function reelIn() {
  const f = fish; if (!f || f.phase !== 'bite') return; const p = player.root.position;
  if (f.pos >= f.z0 && f.pos <= f.z0 + f.zw) { f.hits++; f.speed += .3; f.zw = Math.max(.18, f.zw - .04); f.z0 = Math.random() * (1 - f.zw); snd.play('reel'); f.to.lerp(_ba.set(p.x, 0, p.z), .2); } else { f.miss++; snd.play('slip'); f.to.lerp(_ba.set(p.x, 0, p.z), -.1); } splashAt(f.to, .8); fishShow();
  if (f.hits >= 3) { f.phase = 'land'; f.t = 0; f.at.copy(f.to); hideSheet(); snd.play('splash'); splashAt(f.to, 1.6); }
  else if (f.miss >= 3) { drop('mussel'); endFish(); snd.play('plop'); say(null, t('S.fishLose')); save(); }
}
function updateFish(dt, tt) {
  if (ring.userData.t < 1) { ring.userData.t += dt * 1.1; const k = ring.userData.t; ring.scale.setScalar((.15 + k * 1.1) * ring.userData.s); ring.material.opacity = Math.max(0, .7 * (1 - k)); } ring.visible = ring.userData.t < 1;
  const f = fish; if (!f) return; if (STATE === 'paused') return; f.t += dt; const X = sideAxis(player), B = player.bones; turnBone(B.upperarm_r, X, -.75 - (f.phase === 'cast' ? Math.sin(Math.min(1, f.t / .4) * Math.PI) * 1.2 : f.phase === 'bite' ? .12 * Math.sin(tt * 17) : 0)); turnBone(B.lowerarm_r, X, -.55); turnBone(B.upperarm_l, X, -.55); turnBone(B.lowerarm_l, X, -.8);
  const hand = (B.hand_r || player.root).getWorldPosition(_ba), P = floatObj.position; floatObj.visible = fishLine.visible = true; let slack = .5;
  if (f.phase === 'cast') { const k = clamp((f.t - .28) / .75, 0, 1); P.lerpVectors(f.at, f.to, k); P.y = lerp(f.at.y, 0, k) + Math.sin(Math.PI * k) * 1.6; if (k >= 1) { f.phase = 'wait'; f.t = 0; f.wait = 1.3 + Math.random() * 1.9; snd.play('plop'); splashAt(f.to, .7); fishCard(false); } }
  else if (f.phase === 'wait') { P.set(f.to.x, Math.sin(tt * 2.2) * .03, f.to.z); if (f.t > f.wait) { f.phase = 'bite'; f.t = 0; snd.play('splash'); splashAt(f.to, 1.2); fishCard(true); } }
  else if (f.phase === 'bite') { P.set(lerp(P.x, f.to.x, .15) + Math.sin(tt * 13) * .03, -.05 + Math.sin(tt * 11) * .06, lerp(P.z, f.to.z, .15) + Math.cos(tt * 15) * .03); slack = .06; f.ph += dt * f.speed * Math.PI; f.pos = (Math.sin(f.ph - 1.57) + 1) / 2; const n = $('#fn'); if (n) n.style.left = f.pos * 100 + '%'; else { endFish(); } }
  else if (f.phase === 'land') { const k = Math.min(1, f.t / .95); fishObj.visible = true; fishObj.position.lerpVectors(f.at, _bb.copy(hand), k); fishObj.position.y += Math.sin(Math.PI * k) * 1.7; fishObj.rotation.set(Math.sin(k * 9) * .8 - k * 2, player.root.rotation.y + Math.PI, Math.sin(k * 14) * .5); P.copy(fishObj.position); slack = 0; if (k >= 1) { endFish(); drop('mussel'); add('fish'); F.caught = 1; snd.play('win'); say(null, t('S.fishWin')); save(); return; } }
  const a = fishLine.geometry.attributes.position; for (let i = 0; i < 16; i++) { const k = i / 15; a.setXYZ(i, lerp(hand.x, P.x, k), lerp(hand.y, P.y + .1, k) - Math.sin(Math.PI * k) * slack, lerp(hand.z, P.z, k)); } a.needsUpdate = true;
}

/* ---- the camera while fishing: over the shoulder, out to the float ---- */
function fishShot() { const p = player.root.position, f = fish.to, yaw = Math.atan2(f.x - p.x, f.z - p.z), s = Math.sin(yaw), c = Math.cos(yaw), k = close.k < .05 ? 1 : .08; _cp.set(p.x - s * 2.7 - c * 1.25, p.y + 2.15, p.z - c * 2.7 + s * 1.25); _ct.set(p.x + s * 4.6, p.y + (camera.aspect < 1 ? -.7 : .2), p.z + c * 4.6); close.pos.lerp(_cp, k); close.aim.lerp(_ct, k); close.fov = camera.aspect < 1 ? 58 : 46; }

/* ---- where one may cast: anywhere at the water. The action button offers it, no spot has to be found ---- */
function nearWater() { const p = player.root.position; for (let a = 0; a < 6.28; a += .5) for (const r of [1.5, 3, 4.5]) if (H(p.x + Math.cos(a) * r, p.z + Math.sin(a) * r) < -.05) return true; return false; }
const CASTPOS = new THREE.Vector3(2, 0, -1);
const castSpot = { id: 'cast', label: 'cast', pos: CASTPOS, r: 3, look: () => t('S.seaLook'), take: () => t('S.seaTake'), talk: () => say(null, t('S.seaTalk')) };
// in updateHUD(), after the nearest spot has been found (`best`, `bd` = how near it is):
// if (on && frames % 12 === 0) atWater = has('line') && !F.gaveFish && !has('fish') && active === world && nearWater();
// if (on && atWater && (!best || bd > 1 && has('mussel'))) { castSpot.pos.set(p.x, 0, p.z); best = castSpot; } else castSpot.pos.set(2, 0, -1);
