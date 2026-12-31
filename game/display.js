// The display over the running picture. Everything stands on the golden line of course.js: names, things, messages. What one can do is a harbour on it, a ring.
// Lines are drawn once on small canvases and again only when a size or a value changes. Nothing here runs in every frame.
import { GOLD, clamp, inOut, mark, pen } from './course.js';
import { SIZE, fill, hoop, icon, line, ring } from './marks.js';

// where the things stand in their pictures: empty edge below, left and right edge, as parts of the width (measured, the same as in talkview.js)
const STAND = { ball: [.062, .07, .94], biscuit: [.206, 0, 1], charm: [.231, .07, .93], chart: [.3, 0, 1], cowrie: [.256, .07, .93], driftwood: [.325, 0, 1], feather: [.075, .34, .66], firesteel: [.269, .07, .93], fish: [.319, 0, 1], herbs: [.131, .12, .78], hierbas: [.075, .35, .65], hook: [.088, .34, .67], key: [.319, 0, 1], lantern: [.006, .23, .77], line: [.137, 0, 1], mussel: [.25, .01, 1], necklace: [.262, .07, .93], oar: [.075, 0, 1], pigments: [.238, .07, .93], rosemary: [0, .06, .94], shell: [.169, 0, .99], spyglass: [.338, .07, .93], treasure: [.238, .07, .93], wood: [.338, .07, .93] };
const BROAD = 2.6, THIN = 2.1;

export function createDisplay({ $, calm, name }) {
  fill();
  // the stick: a ring with four points like a compass
  document.querySelector('#joy .rose').outerHTML = `<svg aria-hidden="true" viewBox="-62 -62 124 124">${pen(ring(59.8), undefined, .8, .42)}<path fill="currentColor" d="M0-55 3.200-44 0-46.500-3.200-44ZM0 55 3.200 44 0 46.500-3.200 44ZM-55 0-44-3.200-46.500 0-44 3.200ZM55 0 44-3.200 46.500 0 44 3.200Z"/></svg>`;
  const canvas = host => { let c = host.querySelector(':scope > canvas.ln'); if (!c) { c = document.createElement('canvas'); c.className = 'ln'; c.setAttribute('aria-hidden', 'true'); host.prepend(c); } return c; }, wide = el => el.offsetWidth, flat = (a, b, y) => [[a, y], [(a + b) / 2, y - .5], [b, y]];
  // one number runs to another: only while something changes
  const runs = new Map(); function run(key, to, show, ms = 700) { const was = runs.get(key), from = was ? was.v : to; if (was) cancelAnimationFrame(was.id); const o = { v: from, id: 0 }; runs.set(key, o); if (calm() || from === to) { o.v = to; return show(to); } const t0 = performance.now(); const step = () => { const k = clamp(0, (performance.now() - t0) / ms, 1); o.v = from + (to - from) * inOut(k); show(o.v); if (k < 1) o.id = requestAnimationFrame(step); }; step(); }

  /* ---------- the quest at the top left: a course from the edge of the screen. The mark stands where you are, the ring at its end is where you go ---------- */
  const trk = $('#trk'), way = trk.querySelector('.tk-l'), at = trk.querySelector('.tk-m'), two = $('#trk2'), spur = two.querySelector('.tk-l'), T = { p: 0, k: '' };
  function course(p, story) {
    if (T.k !== story) { T.k = story; at.innerHTML = mark(story ? 'story' : 'quest', story ? 26 : 24); } T.p = p; const W = wide(way), L = way.getBoundingClientRect().left / SIZE.k, a = 9, b = W - 8; if (!W) return;
    run('course', clamp(0, p, 1), v => { const x = a + (b - 22 - a) * v; at.style.transform = `translate(${x - 13}px,-50%)`; line(canvas(way), -L - 4, 0, W + L + 4, 22, [[flat(-L - 4, b - 6, 11), { s1: x + L + 4, plan: .9, w: BROAD, tin: 2, dash: [4.5, 6], dw: 1.6 }]], [[x, 11, story ? 11 : 9]]); });
  }
  function side(story) { spur.querySelector('i').innerHTML = mark(story ? 'story' : 'quest', story ? 22 : 20); const W = wide(spur), L = spur.getBoundingClientRect().left / SIZE.k; if (W) line(canvas(spur), -L - 4, 0, W + L + 4, 22, [[flat(-L - 4, W - 12, 11), { s1: 0, plan: .8, dash: [4.5, 6], dw: 1.5 }]]); }

  /* ---------- the rank: a short course from one rank to the next ---------- */
  const rk = document.querySelector('#rankw .rk-l'); let R = 0;
  function rank(p) { R = p; const W = wide(rk); if (W) run('rank', clamp(0, p, 1), v => line(canvas(rk), 0, 0, W, 10, [[flat(1, W - 1, 5), { s1: Math.max(1, (W - 2) * v), plan: .8, w: BROAD, tin: 6, tout: 6, dash: [3, 5], dw: 1.4 }]])); }

  /* ---------- lines that belong to the buttons ---------- */
  const bar = document.querySelector('.tr .ibtns'), thumb = $('#thumb');
  function harbours() {
    // hint, log, menu: they lie on one line that comes in from the edge of the screen
    { const W = wide(bar), h = bar.offsetHeight, right = (innerWidth - bar.getBoundingClientRect().left) / SIZE.k, B = [...bar.querySelectorAll('button')]; if (W) line(canvas(bar), -20, 0, right + 24, h, [[[[-16, h / 2 + 1], [W * .3, h / 2 - .6], [W * .7, h / 2 + .8], [right + 4, h / 2 - .5]], { w: THIN, tin: 26, tout: 2 }]], B.map(b => [b.offsetLeft + b.offsetWidth / 2, h / 2, b.offsetWidth / 2 - 1.5]), .8); }
    // jump, and on a circle around it run, let go and paw: the line goes from the lower edge of the screen to its right edge
    if (thumb.offsetWidth) { const o = thumb.getBoundingClientRect(), mid = q => { const e = $(q), r = e.getBoundingClientRect(); return [r.left + r.width / 2 - o.left, r.top + r.height / 2 - o.top, r.width / 2, e.classList.contains('on') || q !== '#let' && !(q === '#paw' && document.body.classList.contains('racing'))]; }, [cx, cy] = mid('#jump'), S = ['#run', '#let', '#paw'].map(mid), rr = S.reduce((s, [x, y]) => s + Math.hypot(x - cx, y - cy), 0) / 3, W = o.width, H = o.height, low = Math.asin(clamp(-1, (H + 4 - cy) / rr, 1)), P = [], end = Math.acos(clamp(-1, (W + 4 - cx) / rr, 1));
      for (let i = 0; i <= 16; i++) { const w = Math.PI - low + (Math.PI + low - end) * i / 16; P.push([cx + Math.cos(w) * rr, cy + Math.sin(w) * rr]); } line(canvas(thumb), 0, 0, W, H, [[P, { w: THIN, tin: 3, tout: 3 }]], S.filter(s => s[3]).map(([x, y, r]) => [x, y, r - 1.5]), .8); }
  }

  // the paw is open: what the dog can do are more harbours, on a branch that grows out of the paw
  const paws = $('#pawmenu'); function branch() {
    paws.parentElement.classList.toggle('paws', !paws.hidden); if (paws.hidden) return; const k = document.body.classList.contains('touch') ? 1 : SIZE.k, p = $('#paw'), w = p.offsetWidth, W = paws.offsetWidth, h = paws.offsetHeight;      // as laid out: while it opens it still moves
    const H = [[W + (p.offsetLeft + w - paws.offsetLeft - W) / k - w / 2, h + (p.offsetTop + w - paws.offsetTop - h) / k - w / 2, w / 2], ...[...paws.querySelectorAll('button:not([hidden]) i')].reverse().map(e => [e.offsetLeft + e.offsetWidth / 2, e.offsetTop + e.offsetHeight / 2, e.offsetWidth / 2])], xs = H.map(q => q[0]), x = Math.min(...xs) - 30, y = H[H.length - 1][1] - 30;
    line(canvas(paws), x, y, Math.max(...xs) + 30 - x, H[0][1] + 10 - y, [[H.map(([a, b]) => [a, b]), { w: THIN, tin: 3, tout: 3 }]], H.map(([a, b, r]) => [a, b, r - 1.5]), .8);
  }
  new MutationObserver(branch).observe(paws, { attributes: true, attributeFilter: ['hidden'], subtree: true });      // the menu has a second page, for the cat

  /* ---------- the bag: things on a shelf, and the shelf is the line ---------- */
  const inv = $('#inv'); let bag = [], chosen = null, fitted = 0;
  function shelf(list = bag, sel = chosen) {
    bag = list; chosen = sel; inv.classList.toggle('none', !list.length); inv.innerHTML = list.map((k, i) => `<div class="slot${k === sel ? ' on' : ''}" data-k="${k}" tabindex="0" role="button" title="${name(k)}" aria-label="${name(k)}" aria-pressed="${k === sel}"><img src="assets/icon_${k}.webp" alt="" draggable="false">${i < 9 ? `<kbd aria-hidden="true">${i + 1}</kbd>` : ''}</div>`).join(''); if (list.length) stand();
  }
  function stand() {
    const room = inv.parentElement.clientWidth, touch = document.body.classList.contains('touch'), big = touch ? innerHeight < 480 ? 46 : 50 : 62, n = bag.length, rows = Math.ceil(n / Math.max(1, Math.floor(room / 44))), per = Math.ceil(n / rows), c = Math.min(big, Math.floor(room / per)), high = Math.round(c * .94) + 7, foot = touch ? 7 : 24; fitted = room; if (!room || !n) return;
    inv.style.width = per * c + 'px'; inv.style.setProperty('--c', c + 'px'); inv.style.setProperty('--h', high + foot + 'px');
    [...inv.querySelectorAll('.slot')].forEach((el, i) => { const [u, l, r] = STAND[bag[i]] || [.1, 0, 1], s = c * .94, img = el.firstElementChild; img.style.width = img.style.height = s + 'px'; img.style.left = (c - s) / 2 + (.5 - (l + r) / 2) * s + 'px'; img.style.bottom = foot - s * u + .5 + 'px'; });
    const L = [], o = inv.getBoundingClientRect(), more = Math.min(46, o.left / SIZE.k + 6, (room - per * c) / 2 + 12); for (let i = 0; i < rows; i++) { const w = (i < rows - 1 ? per : n - per * (rows - 1)) * c, x = (per * c - w) / 2, y = (i + 1) * (high + foot) - foot + 1; L.push([[[x - more, y + .8], [x + w * .33, y - .5], [x + w * .7, y + .7], [x + w + more, y - .4]], { w: BROAD, tin: 44, tout: 44 }]); }
    line(canvas(inv), -more - 4, 0, per * c + more * 2 + 8, rows * (high + foot) + 6, L, [], .7);
  }

  // something came into the bag while the display was away (the lantern on the crossing): it finds its size and place when the display is back
  if (window.ResizeObserver) new ResizeObserver(() => { if (inv.parentElement.clientWidth !== fitted) stand(); }).observe(inv.parentElement);

  /* ---------- the prompt: a word on the line, below it the harbour with what is done ---------- */
  const pr = $('#prompt'), prT = $('#promptT'), prL = pr.querySelector('.pr-l'), prI = pr.querySelector('.pr-i'); let P = '', PK = '';
  function prompt(text, kind) {
    if (text === P && kind === PK) return; if (text && kind !== PK) prI.innerHTML = hoop(46) + icon(kind, 27) + '<kbd>E</kbd>'; const was = P; P = text; PK = text ? kind : PK; if (!text) { pr.style.display = 'none'; return; }
    prT.textContent = text; if (!was) { pr.style.display = 'flex'; const W = wide(prL); line(canvas(prL), 0, 0, W, 46, [[flat(2, W - 2, 23), { w: BROAD, tin: 60, tout: 60 }]], [[W / 2, 23, 22]], .7); }
  }

  /* ---------- names over people and things ---------- */
  const box = $('#labels'), pool = [], pencil = document.createElement('canvas').getContext('2d'), widths = {};
  // how wide a name is, asked once
  const width = s => { if (!widths[s]) { pencil.font = '500 16px Grenze, Georgia, serif'; widths[s] = Math.ceil(pencil.measureText(s).width) + 16; } return widths[s] * SIZE.k; };
  if (document.fonts && document.fonts.load) document.fonts.load('500 16px Grenze').then(() => { for (const k in widths) delete widths[k]; }, () => {});
  function labels(list) {
    list.forEach((o, i) => { let q = pool[i]; if (!q) { const el = document.createElement('span'); el.className = 'lb'; el.innerHTML = '<b></b>'; box.append(el); q = pool[i] = { el, b: el.firstChild }; } if (q.n !== o.name) q.b.textContent = q.n = o.name; if (q.on !== o.on) q.el.classList.toggle('on', q.on = o.on); const x = Math.round(o.x * 2) / 2, y = Math.round(o.y * 2) / 2; if (q.x !== x || q.y !== y) { q.x = x; q.y = y; q.el.style.transform = `translate(${x}px,${y}px)`; } if (!q.shown) { q.shown = true; q.el.hidden = false; } });
    for (let i = list.length; i < pool.length; i++) if (pool[i].shown !== false) { pool[i].shown = false; pool[i].el.hidden = true; }
  }

  /* ---------- way point: a ring with an arrow, the distance below it ---------- */
  const wp = $('#wp'), wpd = $('#wpd'); let W = null; wp.innerHTML = hoop(40) + icon('to', 24);
  function point(x, y, a, text) { if (!text) { if (W) { W = null; wp.style.display = wpd.style.display = 'none'; } return; } if (!W) { W = {}; wp.style.display = wpd.style.display = 'block'; } const k = `translate(${x.toFixed(1)}px,${y.toFixed(1)}px) rotate(${a.toFixed(2)}rad) scale(${SIZE.k.toFixed(2)})`; if (W.k !== k) { W.k = wp.style.transform = k; wpd.style.transform = `translate(${x.toFixed(1)}px,${(y + 23 * SIZE.k).toFixed(1)}px) translateX(-50%)`; } if (W.t !== text) wpd.textContent = W.t = text; }

  /* ---------- news ---------- */
  function toast(small, big, img) {
    const el = document.createElement('div'); el.className = 'toast soft'; el.innerHTML = `${img ? `<img src="${img}" alt="">` : ''}<div><small>${small}</small><b>${big}</b></div>`; $('#toasts').append(el);
    const k = img && (img.match(/icon_(\w+)/) || [])[1], i = el.querySelector('img'); if (i) i.style.marginBottom = -(STAND[k] || [.1])[0] * 52 - 5 + 'px'; const w = wide(el), h = el.offsetHeight; line(canvas(el), -26, h - 8, w + 52, 10, [[flat(-22, w + 22, h - 3.5), { w: BROAD, tin: 34, tout: 50 }]]); return el;
  }
  // a new quest, a new step: like the name of a chapter in a film. The line draws itself, the name stands on it
  function banner(kind, small, big, cat, sub) {
    const el = $('#qbanner'); el.className = 'qb soft ' + kind; el.dataset.cat = cat || ''; el.innerHTML = `<small>${small}</small><b>${big}</b><span class="qb-l"><i>${mark(cat === 'main' ? 'story' : 'quest', kind === 'upd' ? 22 : 26)}</i></span>${sub ? `<em>${sub}</em>` : ''}`; el.hidden = false; under(el.querySelector('.qb-l'), 13); void el.offsetWidth; el.classList.add('in'); document.body.classList.add('news'); return el;
  }
  function under(box, gap) { const w = wide(box), h = box.offsetHeight; line(canvas(box), 0, 0, w, h, [[flat(2, w - 2, h / 2), { w: BROAD + .1, tin: w * .3, tout: w * .3 }]], gap ? [[w / 2, h / 2, gap]] : []); }
  function caption(a, b) { const el = $('#caption'); el.innerHTML = `<b>${a}</b><span class="qb-l"></span><span class="cp">${b}</span>`; el.hidden = false; under(el.querySelector('.qb-l')); void el.offsetWidth; el.classList.add('in'); }

  /* ---------- the race: a course with one harbour for every ring ---------- */
  const race = $('#racehud'), rT = $('#raceT'), rC = $('#raceC'), rL = race.querySelector('.rc-l'); let K = '';
  function racing(time, got, all) {
    const s = time.toFixed(1); if (rT.textContent !== s) rT.textContent = s; const k = got + '/' + all + '/' + innerWidth; if (k === K) return; K = k; rC.textContent = `${got}/${all}`; const w = wide(rL); if (!w) { K = ''; return; } const a = 8, d = (w - 16) / (all - 1), X = i => a + d * i, r = Math.min(6, d * .3);
    line(canvas(rL), 0, 0, w, 18, [[flat(1, w - 1, 9), { s1: got ? X(got - 1) : .1, plan: .9, w: BROAD, tin: 4, tout: 3, dash: [2.5, 4], dw: 1.4 }]], Array.from({ length: all }, (_, i) => [X(i), 9, r + 1]));
    rL.querySelector('svg').innerHTML = Array.from({ length: all }, (_, i) => `<circle cx="${X(i)}" cy="9" r="${r - .6}" fill="${i < got ? GOLD : 'none'}" stroke="${GOLD}" stroke-width="1.5"${i === got ? ' class="next"' : ''}/>`).join('');
  }

  /* ---------- the strip of the chart at the top right: torn on all sides, with its shadow, painted into the picture once ---------- */
  function tear(img, scale = 1) {
    const { width: w, height: h, data: d } = img, s = w / 420 * scale, rnd = [...Array(256)].map((_, i) => Math.abs(Math.sin(i * 91.7 + 4.3) * 43758.5453) % 1), n1 = x => { const i = Math.floor(x), f = x - i, u = f * f * (3 - 2 * f); return rnd[i & 255] * (1 - u) + rnd[(i + 1) & 255] * u; }, rough = (x, o) => (n1(x / (26 * s) + o) * 5 + n1(x / (7 * s) + o * 3) * 2.6 + n1(x / (2.2 * s) + o * 7) * 1.5) * s, base = 6 * s;
    const T = new Float32Array(w), B = new Float32Array(w), L = new Float32Array(h), R = new Float32Array(h); for (let x = 0; x < w; x++) { T[x] = base + rough(x, 3) - 3 * s; B[x] = h - base - rough(x, 41) + 1 * s; } for (let y = 0; y < h; y++) { L[y] = base + rough(y, 77) - 2 * s; R[y] = w - base - rough(y, 113) + 2 * s; }
    const side = (x, y) => Math.min(y - T[Math.max(0, Math.min(w - 1, Math.round(x)))], B[Math.max(0, Math.min(w - 1, Math.round(x)))] - y, x - L[Math.max(0, Math.min(h - 1, Math.round(y)))], R[Math.max(0, Math.min(h - 1, Math.round(y)))] - x);
    const M = 27 * s; for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { if (x > M && x < w - M && y > M && y < h - M) { x = Math.floor(w - M); continue; } const i = (y * w + x) * 4, e = side(x, y); if (e > 9 * s) continue; const a = clamp(0, e / (1.1 * s) + .5, 1), rim = clamp(0, 1 - e / (2.6 * s), 1), dark = clamp(0, 1 - e / (9 * s), 1) * .22, sh = clamp(0, (side(x - .6 * s, y - 2.2 * s) + 6 * s) / (7.5 * s), 1) ** 1.6 * .62, A = a + sh * (1 - a); for (let c = 0; c < 3; c++) { const v = d[i + c] * (1 - dark) + ([255, 240, 205][c] - d[i + c] * (1 - dark)) * rim * .5; d[i + c] = A ? (v * a + [5, 16, 24][c] * sh * (1 - a)) / A : 0; } d[i + 3] = A * 255; }
    return img;
  }

  // sizes have changed: every line that can be seen is drawn once more
  let wait = 0; const again = () => { cancelAnimationFrame(wait); wait = requestAnimationFrame(() => { const story = T.k !== false; course(T.p, story); if (!two.hidden) side(two.dataset.cat === 'main'); rank(R); harbours(); branch(); stand(); if (P) { const [t, k] = [P, PK]; prompt(''); prompt(t, k); } K = ''; }); };
  addEventListener('resize', again); if (document.fonts && document.fonts.ready) document.fonts.ready.then(again); again();
  return { course, side, rank, harbours, shelf, stand, prompt, labels, width, point, toast, banner, caption, racing, tear, again };
}
