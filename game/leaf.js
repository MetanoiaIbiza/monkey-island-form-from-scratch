// The leaves of the grandfather's log: everything that is a menu. Old paper (assets/leaf, book, slip), brown ink, and the same line as over the picture: what one can choose lies on it as a ring.
// This file only draws the ink: lines under headings, courses with their harbours, the ring around the chosen word, a slider as a course with a boat. It draws when a leaf opens or something on it changes, never in between.
import { clamp } from './course.js';
import { SIZE, fill, hoop, icon, line } from './marks.js';
const INK = '#3a2111';
const flat = (a, b, y) => [[a, y + .4], [a + (b - a) * .3, y - .7], [a + (b - a) * .7, y + .6], [b, y - .3]];

export function createLeaves({ $ }) {
  fill();
  const canvas = host => { let c = host.querySelector(':scope > canvas.ln'); if (!c) { c = document.createElement('canvas'); c.className = 'ln'; c.setAttribute('aria-hidden', 'true'); host.prepend(c); } return c; };
  const ink = gold => gold ? {} : { color: INK, alpha: .9 }, seen = e => e.offsetWidth > 0;
  // centre and half width of a ring inside its list, as laid out: a leaf that is just being put down is turned a little
  const at = (e, root) => { let x = e.offsetWidth / 2, y = e.offsetHeight / 2; const r = x; for (let q = e; q && q !== root; q = q.offsetParent) { x += q.offsetLeft; y += q.offsetTop; } return [x, y, r]; };

  // the ring around the chosen word, drawn by hand: it goes round once and a little further
  function loop(el, gold) {
    const w = el.offsetWidth, h = el.offsetHeight, a = w / 2 - 2, b = Math.min(h / 2 - 3, 21), P = [], k = Math.sign, seed = (w * 7 + el.textContent.length) % 5; if (!w) return;
    for (let i = 0; i <= 28; i++) { const u = -2.62 + i / 28 * 6.72, c = Math.cos(u), s = Math.sin(u), g = 1 + (i / 28 - .5) * .075 + .012 * Math.sin(i * 1.7 + seed); P.push([w / 2 + a * g * k(c) * Math.abs(c) ** .82, h / 2 + b * g * k(s) * Math.abs(s) ** .82]); }
    line(canvas(el), -6, -4, w + 12, h + 8, [[P, { ...ink(gold), w: 2.3, tin: 16, tout: 26, wob: .5, seed: 3 + seed * 11 }]], [], gold ? .5 : 0);
  }
  function choice(root, gold) { for (const b of root.querySelectorAll('.ch > *')) { const on = b.classList.contains('on') || !!b.querySelector('input:checked'), host = b.querySelector('input') ? b.querySelector('span') : b; if (on) loop(host, gold); else { const c = host.querySelector(':scope > canvas.ln'); if (c) c.remove(); } } }

  // a list of harbours: the course runs through their rings from the first to the last, and in the title on to the edge of the screen
  function way(nav, gold) {
    const rows = [...nav.children].filter(e => seen(e) && e.querySelector('.rb')).map(e => at(e.querySelector('.rb'), nav)), cols = []; if (!rows.length) return;
    for (const q of rows) { const c = cols.find(c => Math.abs(c[0][0] - q[0]) < 14); c ? c.push(q) : cols.push([q]); }
    const down = gold ? (innerHeight - nav.getBoundingClientRect().top) / SIZE.z + 24 : 0, H = Math.max(nav.offsetHeight, down) + 24, x0 = Math.min(...rows.map(r => r[0])) - 30, L = [];
    for (const c of cols) { const x = c[0][0], a = c[0][1], b = down || (c.length > 1 ? c[c.length - 1][1] : a), n = Math.max(2, Math.round((b - a) / 70)); L.push([Array.from({ length: n + 1 }, (_, i) => [x + (i && i < n ? (i % 2 ? .9 : -.9) : 0), a + (b - a) * i / n]), { ...ink(gold), w: gold ? 2.7 : 2.3, tin: 2, tout: 2 }]); }
    line(canvas(nav), x0, -20, Math.max(...rows.map(r => r[0])) + 30 - x0, H, L, rows.map(([x, y, r]) => [x, y, r - 1.6]), gold ? .75 : 0);
  }

  // a slider: sailed up to the boat, planned behind it
  function sea(el) {
    const i = el.querySelector('input'), w = el.offsetWidth, v = (i.value - i.min) / (i.max - i.min), x = 15 + (w - 30) * v; if (!w) return; el.querySelector('.boat').style.transform = `translate(${x - 17}px,0)`;
    line(canvas(el), 0, 24, w, 18, [[flat(3, w - 9, 33), { ...ink(), s1: Math.max(.1, x - 3), plan: .85, w: 2.4, tin: 3, tout: 4, dash: [4, 6], dw: 1.5 }]], [[w - 7, 33, 5]]);
  }

  // straight ones: under a heading, the way from one rank to the next
  const rule = el => { const w = el.offsetWidth; if (w) line(canvas(el), 0, 0, w, 10, [[flat(1, w - 1, 5), { ...ink(), w: 2.4, tin: 12, tout: w * .5 }]]); };
  const part = el => { const w = el.offsetWidth, v = clamp(0, +el.dataset.v, 1); if (w) line(canvas(el), 0, 0, w, 14, [[flat(1, w - 11, 7), { ...ink(), s1: Math.max(.1, (w - 12) * v), plan: .8, w: 2.7, tin: 3, tout: 5, dash: [4, 6], dw: 1.5 }]], [[w - 7, 7, 5]]); };
  // the entries of the log and the steps of a quest: marks on a course that runs down the page
  function down(list) {
    const R = [...list.children].map(e => e.querySelector('.mk')).filter(m => m && seen(m)).map(m => [...at(m, list), m.dataset.at]); if (!R.length || (R.length < 2 && !list.dataset.on)) return;
    const x = R[0][0], a = R[0][1], b = R[R.length - 1][1] + (list.dataset.on ? 34 : 0), now = R.find(r => r[3] === 'cur'), n = Math.max(2, Math.round((b - a) / 80)); line(canvas(list), x - 14, a - 14, 28, b - a + 28, [[Array.from({ length: n + 1 }, (_, i) => [x + (i && i < n ? (i % 2 ? .8 : -.8) : 0), a + (b - a) * i / n]), { ...ink(), s1: list.dataset.sail ? Math.max(.1, (now ? now[1] : b) - a) : .1, plan: .62, w: 2.3, tin: 2, tout: 3, dash: [4, 6.5], dw: 1.4 }]], R.map(([x, y, r]) => [x, y, r - 1]));
  }

  // a heading stands in one line: long ones get smaller letters, down to 28 px
  const head = h => { h.style.cssText = 'white-space:nowrap'; const r = document.createRange(); r.selectNodeContents(h); const s = getComputedStyle(h), f = parseFloat(s.fontSize), k = (h.clientWidth - parseFloat(s.paddingRight)) * h.getBoundingClientRect().width / h.offsetWidth / r.getBoundingClientRect().width, to = Math.floor(f * k * 2) / 2; h.style.cssText = k >= 1 ? '' : to < 28 ? 'font-size:28px' : `white-space:nowrap;font-size:${to}px`; };
  function draw() {
    const s = document.querySelector('.screen:not([hidden])'); if (!s) return; s.querySelectorAll('.leaf h2').forEach(h => { if (h.offsetWidth) head(h); }); const gold = s.id === 'title', all = (q, f) => s.querySelectorAll(q).forEach(f);
    all('.mbtns', e => way(e, gold)); choice(s, gold); all('.rule', rule); all('.part', part); all('.down', down); all('.sea', sea); more();
  }
  let id = 0; const again = () => { cancelAnimationFrame(id); id = requestAnimationFrame(draw); };
  // a small arrow at the foot of a leaf as long as it goes on below
  const more = () => document.querySelectorAll('.screen:not([hidden]) .panel').forEach(e => { e.classList.toggle('more', e.scrollHeight - e.scrollTop - e.clientHeight > 20); e.classList.toggle('past', e.scrollTop > 6); });
  document.addEventListener('scroll', more, { capture: true, passive: true }); addEventListener('resize', again); if (document.fonts && document.fonts.ready) document.fonts.ready.then(again);
  // a long page moves with the arrow keys and the page keys, also without a mouse. Sliders, choices and names keep their own keys
  function turn(e) {
    const s = document.querySelector('.screen:not([hidden])'), a = document.activeElement; if (!s || a && a.tagName === 'INPUT') return; const L = [...s.querySelectorAll('.panel')].filter(q => q.scrollHeight > q.clientHeight + 6), q = L.find(q => q.contains(a)) || L[L.length - 1]; if (!q) return;
    const page = q.clientHeight * .85, to = { ArrowDown: 70, ArrowUp: -70, PageDown: page, PageUp: -page, Home: -1e5, End: 1e5 }[e.key]; if (!to) return; e.preventDefault(); q.scrollTop += to;
  }
  // the arrow keys go from harbour to harbour
  document.addEventListener('keydown', e => {
    const d = { ArrowDown: 1, ArrowUp: -1 }[e.key], s = d && document.querySelector('.screen:not([hidden])'); if (!s) return turn(e); const a = document.activeElement, on = a && a.closest && a.closest('.mb'), nav = on ? on.closest('.mbtns') : ['title', 'pause', 'confirm'].includes(s.id) && (!a || a === s || a === document.body) ? s.querySelector('.mbtns') : null; if (!nav) return turn(e);
    const L = [...nav.querySelectorAll('.mb')].filter(b => seen(b) && !b.disabled), i = L.indexOf(on); if (!L.length) return; e.preventDefault(); L[i < 0 ? d > 0 ? 0 : L.length - 1 : (i + d + L.length) % L.length].focus();
  });
  document.addEventListener('input', e => { const q = e.target.closest && e.target.closest('.sea'); if (q) sea(q); }); document.addEventListener('change', e => { if (e.target.type === 'radio') again(); });

  /* ---------- the chart: the places are rings on it, what has not been found yet is only pencilled in. Below it (upright) the same places as a list along the coast ---------- */
  const upright = () => innerHeight > innerWidth;
  // list: [{ k, x, y (in percent of the chart), name, known, here }] from west to east
  function places(list, notFound, youAreHere, go) {
    const up = upright(), say = p => p.known ? p.name + (p.here ? ', ' + youAreHere : '') : notFound;
    $('#pins').innerHTML = list.map(p => `<button class="pin${p.known ? '' : ' locked'}${p.here ? ' here' : ''}" data-place="${p.k}" style="left:${p.x}%;top:${p.y}%" aria-label="${say(p)}"${up ? ' tabindex="-1"' : ''}><i>${hoop(30)}${p.known ? '' : icon('pencil', 22)}</i>${p.known ? `<b>${p.name}</b>` : ''}</button>`).join('');
    $('#pins').setAttribute('aria-hidden', up);      // upright the list says it all
    $('#plist').innerHTML = list.map(p => `<button class="mb${p.here ? ' here' : ''}" data-place="${p.k}"${p.known ? '' : ' disabled'}><i class="rb" aria-hidden="true">${hoop(32)}</i><span>${p.known ? p.name : notFound}${p.here ? ` <em>${youAreHere}</em>` : ''}</span></button>`).join('');
    document.querySelectorAll('#mapscreen [data-place]').forEach((b, i) => { const p = list[i % list.length]; if (p.known) b.onclick = () => go(p.k); });
  }
  // a name that would be cut by the edge of the screen is not shown until it fits: its ring is there, and the list below says it all. The same for one that finds no free place
  let names = []; const edge = () => { const w = $('.mapwrap'), a = w.scrollLeft, b = a + w.clientWidth, wide = w.scrollWidth > w.clientWidth + 2; for (const q of names) q.e.classList.toggle('cut', wide && (q.l < a + 3 || q.r > b - 3)); }; $('.mapwrap').addEventListener('scroll', edge, { passive: true });
  // the names keep clear of each other, of the rings and of the edge. Upright the chart is wider than the screen: it is moved with the finger and begins where you are
  // on large monitors the whole leaf is scaled (Z): what is measured are pixels of the screen, a shift is written in those of the leaf
  // marks: signs on the chart that the names keep clear of: x and y as parts of the chart, half their size in pixels
  function spread(marks = []) {
    const w = $('.mapwrap'), h = document.querySelector('#pins .here'), wide = w.scrollWidth > w.clientWidth + 2; if (wide) w.scrollLeft = h ? h.offsetLeft - w.clientWidth / 2 : w.scrollWidth * .4;
    const box = $('.chart').getBoundingClientRect(), Z = box.width / $('.chart').offsetWidth || 1, pins = [...document.querySelectorAll('#pins .pin')], taken = pins.map(p => { const { left, right, top, bottom } = p.getBoundingClientRect(); return { left, right, top, bottom, p }; }), hit = (a, b) => a.left < b.right + 3 && a.right + 3 > b.left && a.top < b.bottom && a.bottom > b.top;
    for (const [a, b, r] of marks) { const x = box.left + a * box.width, y = box.top + b * box.height; taken.push({ left: x - r, right: x + r, top: y - r, bottom: y + r }); }
    for (const p of pins) { const e = p.querySelector('b'); if (!e) continue; e.style.transform = ''; const r = e.getBoundingClientRect(); if (!r.width) return; const v = r.height, u = r.width / 2, rim = Math.max(20, box.width * .024); e.lost = true;
      for (const [ox, oy] of [[0, 0], [0, -v - 31 * Z], [u + 19 * Z, -v * .5 - 15 * Z], [-u - 19 * Z, -v * .5 - 15 * Z], ...[0, -v - 31 * Z, v + 1, -v * 2 - 32 * Z].flatMap(y => [.35, -.35, .7, -.7, 1, -1].map(k => [u * k, y])), [0, v + 1], [0, -v * 2 - 32 * Z]]) { const at = { left: r.left + ox, right: r.right + ox, top: r.top + oy, bottom: r.bottom + oy }; if (at.left < box.left + rim || at.right > box.right - rim || at.top < box.top + 12 || at.bottom > box.bottom - 12 || taken.some(q => q.p !== p && hit(at, q))) continue; e.style.transform = `translate(calc(-50% + ${ox / Z}px),${oy / Z}px)`; taken.push(at); e.lost = false; break; } }
    names = []; const o = w.getBoundingClientRect(), from = w.scrollLeft, room = w.clientWidth; for (const p of pins) { const e = p.querySelector('b'); if (!e) continue; const r = e.getBoundingClientRect(); names.push({ e, l: e.lost && wide ? -1e9 : r.left - o.left + from, r: r.right - o.left + from, v: p === h ? 9 : 1 }); }
    if (wide) { const full = x => names.reduce((n, q) => n + (q.l > x + 5 && q.r < x + room - 5 ? q.v : 0), 0); let best = from, n = full(from); for (let i = 1; i < 23; i++) for (const d of [i * 5, -i * 5]) { const x = clamp(0, from + d, w.scrollWidth - room); if (full(x) > n) { n = full(x); best = x; } } w.scrollLeft = best; }      // moved a little so that more names can be read
    edge();
  }
  return { again, places, spread, upright };
}
