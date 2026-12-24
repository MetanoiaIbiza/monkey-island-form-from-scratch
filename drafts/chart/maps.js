// The same drawing as compass map in the corner and as big map: a place stays faint until it has been found.
// Cut out of an older state of game/main.js. It does not run alone: README.md says which names came from the rest of that file and what they are called now.

function discover(k) { S.disc = S.disc || {}; if (!S.disc[k]) { S.disc[k] = 1; chart.stale(); if (STATE === 'play' && k !== 'beach' && k !== 'cave') { toast(t('U.newPlace'), t('U.onChart'), 'assets/icon_chart.webp'); snd.play('page'); } } }
const chart = makeChart({ H, distPath, t: k => t(k), found: k => !!(S.disc && S.disc[k]), done: () => !!F.done });
const mapC = $('#map'), mg = mapC.getContext('2d');
const goalPos = () => { const o = objective(); return o && o.target && active === world ? o.target : null; };
function drawMini() {
  const p = player.root.position, R = 52, w = mapC.width, base = chart.base(), k = base.k; mg.save(); mg.clearRect(0, 0, w, w); mg.beginPath(); mg.arc(w / 2, w / 2, w / 2, 0, 7); mg.clip(); mg.fillStyle = '#d9c391'; mg.fillRect(0, 0, w, w);
  const [cx, cy] = base.at(p.x, p.z); mg.drawImage(base.cv, cx - R * k, cy - R * k, 2 * R * k, 2 * R * k, 0, 0, w, w); const s = w / (2 * R), at = (x, z) => [w / 2 + (x - p.x) * s, w / 2 + (z - p.z) * s];
  const dot = (x, z, c, r) => { const [a, b] = at(x, z); if (Math.hypot(a - w / 2, b - w / 2) > w / 2) return; mg.fillStyle = c; mg.strokeStyle = '#2a1d12'; mg.lineWidth = 3; mg.beginPath(); mg.arc(a, b, r, 0, 7); mg.stroke(); mg.fill(); };
  if (!F.free) dot(-116, 23, '#3b7ea1', 7); for (const q of ['beach', 'bar', 'tower', 'quarry']) if (!F['pg_' + q]) { const o = pageObjs[q].position; if (Math.hypot(o.x - p.x, o.z - p.z) < 26) dot(o.x, o.z, '#fffbe6', 7); }
  const g = goalPos(); if (g && SET.wp) { let [a, b] = at(g.x, g.z); const dx = a - w / 2, dy = b - w / 2, l = Math.hypot(dx, dy), m = w / 2 - 15; if (l > m) { a = w / 2 + dx / l * m; b = w / 2 + dy / l * m; } mg.fillStyle = '#c8401f'; mg.strokeStyle = '#fff3d2'; mg.lineWidth = 4; mg.beginPath(); mg.arc(a, b, 10, 0, 7); mg.stroke(); mg.fill(); }
  mg.translate(w / 2, w / 2); mg.rotate(-player.root.rotation.y + Math.PI); mg.fillStyle = '#8a2f1c'; mg.strokeStyle = '#fff3d2'; mg.lineWidth = 4; mg.beginPath(); mg.moveTo(0, -17); mg.lineTo(12, 13); mg.lineTo(0, 7); mg.lineTo(-12, 13); mg.closePath(); mg.stroke(); mg.fill(); mg.restore();
}
function renderBigMap() {
  const tall = innerHeight > innerWidth * 1.15, wrap = $('#mapwrap'); wrap.classList.toggle('tall', tall); const r = wrap.getBoundingClientRect(), dpr = Math.min(2, devicePixelRatio), cv = $('#bigmap'); cv.width = Math.round(r.width * dpr); cv.height = Math.round(r.height * dpr);
  const at = chart.draw(cv.getContext('2d'), cv.width, cv.height, tall, dpr), here = placeKey(), g = goalPos(), pct = (x, z) => { const [a, b] = at(x, z); return `left:${(a / cv.width * 100).toFixed(2)}%;top:${(b / cv.height * 100).toFixed(2)}%`; };
  $('#pins').innerHTML = Object.entries(PLACES).map(([k, [x, z]]) => { const ok = S.disc && S.disc[k]; return `<button class="pin${ok ? '' : ' locked'}${here === k ? ' here' : ''}" data-place="${k}" style="${pct(x, z)}"${ok ? '' : ' disabled'}><i></i><span>${ok ? t('places.' + k) : t('U.notFound')}</span></button>`; }).join('')
    + (g && SET.wp ? `<b class="goal" style="${pct(g.x, g.z)}"></b>` : '') + (active === world ? `<b class="me" style="${pct(player.root.position.x, player.root.position.z)}"></b>` : '');
  $('#pins').querySelectorAll('[data-place]').forEach(b => b.onclick = () => { if (S.disc[b.dataset.place]) travel(b.dataset.place); });
}
