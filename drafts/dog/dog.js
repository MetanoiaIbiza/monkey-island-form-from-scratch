// The dog leads the way to a missing page, and the goat leaves on its own legs.
// Cut out of an older state of game/main.js. It does not run alone: README.md says which names came from the rest of that file and what they are called now.

let dogSpeed = 0;
const turnTo = (o, x, z, k) => { o.rotation.y += wrap(Math.atan2(x - o.position.x, z - o.position.z) - o.rotation.y) * Math.min(1, k); };
function updateDog(dt, tt) {
  const d = dog.root.position, pp = player.root.position; if (dog.root.parent !== active || ride) return;
  let tx = null, tz, top = 9.5, stop = .6; const r = active === world ? seek : null;
  if (r) {   // leading the way: runs ahead, waits, sits down at the page and barks
    const gap = Math.hypot(pp.x - d.x, pp.z - d.z), there = r.i >= r.pts.length; if (F['pg_' + r.k]) seek = null;
    else if (there || r.hold) { turnTo(dog.root, pp.x, pp.z, dt * 5); r.bark -= dt; if (r.bark <= 0) { r.bark = 3.5 + Math.random() * 2.5; snd.play('bark'); } if (r.hold && gap < 7) r.hold = false; dogSpeed = lerp(dogSpeed, 0, .2); d.y = lerp(d.y, groundY(d.x, d.z), .4); dog.anim(dt, dogSpeed, true); return; }
    else { if (gap > 15) r.hold = true; [tx, tz] = r.pts[r.i]; if (Math.hypot(tx - d.x, tz - d.z) < .7) r.i++; top = clamp(6.4 - gap * .22, 3.4, 5.2); stop = 0; }
  }
  if (tx === null) { const y = player.root.rotation.y, s = Math.sin(y), c = Math.cos(y); tx = pp.x - s * 1.7 + c * .9; tz = pp.z - c * 1.7 - s * .9; }
  const dx = tx - d.x, dz = tz - d.z, dist = Math.hypot(dx, dz) || 1e-6; let sp = 0;
  if (!seek && dist > 30) { d.x = tx; d.z = tz; }
  else if (dist > stop) { sp = seek ? top : Math.min(top, dist * 2.2); const st = Math.min(dist, sp * dt), nx = d.x + dx / dist * st, nz = d.z + dz / dist * st; if (seek || walkable(nx, nz)) { d.x = nx; d.z = nz; } else { d.x = lerp(d.x, pp.x, .05); d.z = lerp(d.z, pp.z, .05); } dog.root.rotation.y += wrap(Math.atan2(dx, dz) - dog.root.rotation.y) * Math.min(1, dt * 8); }
  else turnTo(dog.root, pp.x, pp.z, dt * 3);
  dogSpeed = lerp(dogSpeed, sp, .2); d.y = lerp(d.y, groundY(d.x, d.z), .4); dog.anim(dt, dogSpeed, dogSpeed < .3);
}

/* ---------- the dog's nose: he leads the way to a missing page ---------- */
let seek = null;
function seekPages() {
  if (!F.free || active !== world || ride || talkCam || fish) return; if (seek) { seek = null; snd.play('whistle'); return say(null, t('S.seekBack')); }
  const d = dog.root.position; let best = null, bd = 1e9; for (const k of PAGEKEYS) { if (k === 'cave' || F['pg_' + k]) continue; const o = pageObjs[k].position, l = Math.hypot(o.x - d.x, o.z - d.z); if (l < bd) { bd = l; best = k; } }
  const o = best && pageObjs[best].position, pts = o && nav.route(d.x, d.z, o.x, o.z); if (!pts) return say(null, t('S.seekNone')); seek = { pts, k: best, i: 0, bark: 2.5, hold: false }; snd.play('bark'); say(null, t('S.seekGo'));
}

/* ---- the button with the paw ---- */
// in updateHUD(): $('#paw').hidden = !(F.free && active === world && nPages(true) < 4); $('#paw').classList.toggle('on', !!seek);
$('#paw').onclick = () => seekPages();

/* ---------- the goat leaves, on its own legs ---------- */
let goatRun = null;
function sendGoat() { nav.reset(); const g = goat.root.position; goatRun = { pts: [...(nav.route(g.x, g.z, -164, 6) || []), [-164, 6]], i: 0 }; }
function updateGoat(dt, tt) {
  const r = goatRun, g = goat.root.position; let sp = 0;
  if (r) { const [x, z] = r.pts[r.i], dx = x - g.x, dz = z - g.z, d = Math.hypot(dx, dz); if (d < .3) { if (++r.i >= r.pts.length) { goatRun = null; placeGoat(); } } else { sp = 3.4; const s = Math.min(d, sp * dt); g.x += dx / d * s; g.z += dz / d * s; goat.root.rotation.y += wrap(Math.atan2(dx, dz) - goat.root.rotation.y) * Math.min(1, dt * 7); } g.y = H(g.x, g.z); }
  if (goat.root.visible && active === world) goat.update(dt, tt, sp, !!F.goat && !r);
}

// the dog can scare the goat too
function happyGoat() { if (F.free && !F.goat && goat && !talkCam && sheetEl.hidden && player.root.position.distanceTo(goat.root.position) < 5 && active === world) { F.goat = 1; snd.play('bark'); setTimeout(() => snd.play('goat'), 500); sendGoat(); say(null, t('S.goatHappy')); save(); } }
