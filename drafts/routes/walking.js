// How the older game used nav.js: what is solid, and walking along a route until something can be reached.
// Cut out of an older state of game/main.js. It does not run alone: README.md says which names came from the rest of that file and what they are called now.

/* ---------- floors and solid things ---------- */
const DECKS = [];   // raised floors
const deckAt = (x, z) => { for (const k of DECKS) { const dx = x - k.x, dz = z - k.z; if (Math.abs(dx * k.c - dz * k.s) < k.w && Math.abs(dx * k.s + dz * k.c) < k.d) return k; } return null; };
let nav = null;
function buildSolids() {
  nav = makeNav({ height: groundY, inside: walkable, x0: -300, x1: 150, z0: -45, z1: 95 });
  const c = Math.cos(.22), s = Math.sin(.22), by = H(84, 14), at = (x, z) => [84 + x * c + z * s, 14 - x * s + z * c];
  DECKS.push({ x: 84, z: 14, c, s, w: 7.05, d: 5.05, y: by + .3 });
  { const [x, z] = at(1, 1.2); nav.addBox(x, z, 3.65, .62, .22, { top: by + 1.6 }); }                                  // counter
  for (const [x, z] of [[-6.6, -4.6], [6.6, -4.6], [-6.6, 4.6], [6.6, 4.6], [0, -4.6], [0, 4.6]]) nav.addRound(...at(x, z), .17);
  for (const [x, z, r] of [[-4.2, 2.6, .62], [-1.5, -2.8, .62], [6, 3.4, .47]]) nav.addRound(...at(x, z), r);
  nav.addRound(-150, -12, 5.35, { top: H(-150, -12) + 13 });                                                          // tower
  nav.addBox(-121, 25, 2.05, 2.05, .3, { top: H(-121, 25) + 2.7 }); nav.addRound(-116.5, 22.5, .14);                   // shed, chain post
  nav.addBox(-286, -11, 7.1, 2.1, .15, { top: H(-286, -11) + 5.4 });                                                  // quarry face
  for (const b of QBLOCKS) { const w = new THREE.Vector3(); b.getWorldPosition(w); const g = b.geometry.parameters; nav.addBox(w.x, w.z, g.width / 2, g.depth / 2, .15 + b.rotation.y); }
  nav.addRound(-258, -8, 2.5); nav.addRound(-269.5, -3.6, .45); nav.addRound(-138, -2, .45, { off: () => F.rose });    // tide pool, easel, rosemary
  for (const n of [tomeu, pepa, bruno]) { const w = n.root.getWorldPosition(new THREE.Vector3()); nav.addRound(w.x, w.z, .36); }
  nav.addRound(-135.8, -1, .62, { off: () => F.goat }); nav.addRound(-164, 6, .62, { off: () => !F.goat });
  for (const o of SOLID) if (H(o.x, o.z) > -.4) nav.addRound(o.x, o.z, o.r);
}

let route = null, pace = 0, stride = 0, idleLook = 0; const dir = { x: 0, z: 1 };
const free = () => STATE === 'play' && !talkCam && !scene && !fish;     // the player has control
function stopRoute() { route = null; pendingSpot = null; marker.visible = false; }
// walk to a point by a real route; `s` is the thing to use on arrival
function walkTo(x, z, s = null, act = null, mark = true) {
  const p = player.root.position; let pts = active === cave ? [[x, z]] : nav.route(p.x, p.z, x, z);
  if (!pts) { if (s) return arrive(s, true); return; }
  route = { pts, i: 0, s, act, best: 1e9, stuck: 0 }; pendingSpot = s; marker.visible = mark && !s && active === world; if (marker.visible) marker.position.set(x, groundY(x, z) + .06, z);
}
function updatePlayer(dt) {
  const p = player.root.position; let vx = 0, vz = 0, mag = 1, want = 0;
  if (free()) {
    const fx = -Math.sin(cam.yaw), fz = -Math.cos(cam.yaw);
    if (keys.w || keys.arrowup) { vx += fx; vz += fz; } if (keys.s || keys.arrowdown) { vx -= fx; vz -= fz; }
    if (keys.d || keys.arrowright) { vx -= fz; vz += fx; } if (keys.a || keys.arrowleft) { vx += fz; vz -= fx; }
    if (joy.on && Math.hypot(joy.x, joy.y) > .12) { vx += fx * joy.y - fz * joy.x; vz += fz * joy.y + fx * joy.x; mag = Math.min(1, Math.hypot(joy.x, joy.y)); }
  }
  const run = runHeld || keys.shift || (joy.on && mag > .88);
  if (vx || vz) { stopRoute(); const l = Math.hypot(vx, vz); dir.x = vx / l; dir.z = vz / l; want = (run ? 4.5 : 1.9) * Math.max(.45, mag); }
  else if (route && free()) {
    const r = route, last = r.pts.length - 1, [tx, tz] = r.pts[r.i], d = Math.hypot(tx - p.x, tz - p.z); let left = d; for (let i = r.i; i < last; i++) left += Math.hypot(r.pts[i + 1][0] - r.pts[i][0], r.pts[i + 1][1] - r.pts[i][1]);
    if (left < r.best - .05) { r.best = left; r.stuck = 0; } else r.stuck += dt;
    const reach = r.s ? Math.max(1.15, r.s.r * .62) : 0, close = r.s && Math.hypot(r.s.pos.x - p.x, r.s.pos.z - p.z) < reach;
    if (close || (r.i === last && d < .3) || r.stuck > 1.6) { const s = r.s, act = r.act, bad = r.stuck > 1.6 && !close; stopRoute(); if (s) arrive(s, bad, act); }
    else if (d < .5 && r.i < last) r.i++;
    else { dir.x = (tx - p.x) / d; dir.z = (tz - p.z) / d; want = run || left > 6 ? 4.5 : 1.9; }
  }
  pace += (want - pace) * (1 - Math.exp(-dt * (want > pace ? 6 : 12))); if (pace < .04) pace = 0;
  if (pace) {
    const step = pace * dt, h0 = groundY(p.x, p.z), onDeck = active === world && deckAt(p.x, p.z);
    const ok = (x, z) => { if (!walkable(x, z)) return false; if (active === cave) return true; const h = groundY(x, z), l = Math.max(.001, Math.hypot(x - p.x, z - p.z)); if (!!deckAt(x, z) !== !!onDeck) return Math.abs(h - h0) < .6; const g = (h - h0) / l; return route ? g < 2.6 && g > -3.2 : g < 1.15 && g > -1.7; };   /* planned routes were already checked for slope */
    const go = (x, z) => { if (active !== cave) [x, z] = nav.push(x, z); if (!ok(x, z)) return false; p.x = x; p.z = z; return true; };
    const x0 = p.x, z0 = p.z; if (!go(p.x + dir.x * step, p.z + dir.z * step) && !go(p.x + dir.x * step, p.z) && !go(p.x, p.z + dir.z * step)) pace *= .5;
    const moved = Math.hypot(p.x - x0, p.z - z0); stride += moved; const len = pace > 3 ? 1.12 : .72; if (stride > len) { stride %= len; footstep(); }
    if (want) { let dA = Math.atan2(dir.x, dir.z) - player.root.rotation.y; dA = Math.atan2(Math.sin(dA), Math.cos(dA)); player.root.rotation.y += dA * Math.min(1, dt * 10); }
  }
  p.y += (groundY(p.x, p.z) - p.y) * Math.min(1, dt * 14);
  player.anim(dt, pace);
  if (reachT > 0) { reachT = Math.max(0, reachT - dt / .75); const a = Math.sin(Math.PI * reachT), X = sideAxis(player), B = player.bones; turnBone(B.spine_01, X, .22 * a); turnBone(B.upperarm_r, X, -1.05 * a); turnBone(B.lowerarm_r, X, -.4 * a); }
  return pace;
}
function footstep() { const p = player.root.position; snd.step(active === cave ? 'cave' : deckAt(p.x, p.z) ? 'wood' : tab(CLIFF, p.x) < .35 && p.z - tab(COAST, p.x) < 30 ? 'sand' : distPath(p.x, p.z) < 2.6 ? 'rock' : 'grass', pace > 3); }
