// The page of a conversation: where the name, the words, the things and the answers stand on this screen, and how they come. What stands there is decided in talk.js.
// One rule: left is them, right is you. The golden line (course.js) begins with whoever speaks and carries the name, and it arrives at your harbour on the right.
//   speech  the line is planned under the name and sailed while the voice speaks. A thing that is named comes up over it like a ship over the horizon, what changes hands sails across. Then your ring: go on
//   asking  the other way round, from you to them: the words you have chosen fly to your side       ask   the line goes on, bends down on your side and calls at every answer
//   fork    a riddle: the line comes round and parts into three courses
//   thing   the harbours are look, take, talk and use, the storyteller answers beside them           play  a small task below the name        page  a leaf of the log
// While an old story is told, an engraving lies over the picture (plates.js). The line climbs into its paper, turns into brown ink and becomes the frame: plate(true).
// Notes at the edge of the running game have no layout here, only styles.
import { plotter, mark, MARK, GOLD, clamp, px, inOut, out, part } from './course.js';

// where a thing stands in its picture (assets/icon_<name>.webp), as parts of the width: empty edge below, left and right edge
const STAND = { ball: [.062, .07, .94], biscuit: [.206, 0, 1], charm: [.231, .07, .93], chart: [.3, 0, 1], cowrie: [.256, .07, .93], driftwood: [.325, 0, 1], feather: [.075, .34, .66], firesteel: [.269, .07, .93], fish: [.319, 0, 1], herbs: [.131, .12, .78], hierbas: [.075, .35, .65], hook: [.088, .34, .67], key: [.319, 0, 1], lantern: [.006, .23, .77], line: [.137, 0, 1], mussel: [.25, .01, 1], necklace: [.262, .07, .93], oar: [.075, 0, 1], pigments: [.238, .07, .93], rosemary: [0, .06, .94], shell: [.169, 0, .99], spyglass: [.338, .07, .93], treasure: [.238, .07, .93], wood: [.338, .07, .93] };
STAND.jug = [.075, .15, .8];
const HOLE = { story: 7.6, asked: 4.3, bye: 12.5 }, INK = '#4a2d15';

/* card: #sheet, msg: #msg, calm() = nothing moves */
export function createView({ card, msg, calm }) {
  const add = (tag, cls, next) => { const e = document.createElement(tag); e.className = cls; e.setAttribute('aria-hidden', 'true'); return card.insertBefore(e, next); };
  const shade = add('div', 'shade', card.firstChild), cv = add('canvas', 'course', shade.nextSibling), ink = plotter(cv), chart = plotter(add('canvas', 'course', cv)), q = s => msg.querySelector(s), all = s => [...msg.querySelectorAll(s)], css = (e, o) => { for (const k in o) e.style[k] = typeof o[k] === 'number' && k !== 'opacity' && k !== 'lineHeight' && k !== 'zIndex' ? px(o[k]) : o[k]; return e; };
  let m = null, V = null, last = '', top = 0, frame = null;      // m: the measures of this screen, V: what is on the page, last: whose name stood there before, top: upper edge of the words, frame: of an engraving

  /* ---------- measures: phone upright, phone sideways, computer ---------- */
  function page() {
    const W = innerWidth, H = innerHeight, st = getComputedStyle(card), safe = k => parseFloat(st.getPropertyValue('--safe-' + k)) || 0, up = H >= W, low = !up && H < 540, k = up ? clamp(.8, W / 390, 1.45) : low ? clamp(.86, H / 390, 1.3) : clamp(.95, Math.min(H / 720, W / 1280), 1.55), edge = up ? Math.round(24 * k) : low ? 26 : Math.round(56 * k), x0 = up ? edge + safe('left') : Math.round(W * .585), x1 = W - edge - safe('right');
    const o = { W, H, up, low, k, x0, x1, w: x1 - x0, sky: safe('top'), cross: W - safe('right') - 58, name: (up ? 38 : low ? 37 : 58) * k, big: (up ? 24.5 : low ? 21.5 : 29) * k, small: up && k < 1 ? 18 : (up ? 21 : low ? 18 : 24) * k, way: (up ? 21 : low ? 20 : 25) * k, row: Math.max(44, (up || low ? 44 : 50) * k), foot: (up ? 12 : low ? 8 : 40 * k) + safe('bottom'), mark: (up || low ? 26 : 31) * k, r: (up || low ? 8.6 : 10.5) * k };
    card.classList.toggle('wide', !up); card.style.setProperty('--x', px(x0)); card.style.setProperty('--s', px((low ? 92 : 128) * k)); return o;
  }
  // the dark lies where the words are, from y0 to y1, and nowhere else
  function dark(y0, y1, whole) { top = y0; const v = m.up ? { t: px(Math.round(y0)) } : m.low || whole ? { m0: 1, m1: '0%', m2: '100%', m3: 1 } : { m0: .5, m1: Math.max(0, (y0 - 14 * m.k) / m.H * 100) + '%', m2: Math.min(100, (y1 + 24 * m.k) / m.H * 100) + '%', m3: .5 }; for (const k in v) card.style.setProperty('--' + k, v[k]); }
  const base = e => { const i = document.createElement('i'); i.className = 'base'; e.append(i); const y = i.getBoundingClientRect().bottom - e.getBoundingClientRect().top; i.remove(); return y; };      // how far below its upper edge the letters stand
  // what else can be done with somebody, at the right of the name. The cross in the corner keeps its room
  function beside(tools, name, L, w) {
    const z = Math.min(46, Math.max(40, m.row)), top = L - z - 3, x = Math.min(m.x1 + 8, top < m.sky + 50 ? m.cross : m.W), free = x - tools.length * z - m.x0 - 12;
    tools.forEach((b, i) => css(b, { left: x - (tools.length - i) * z, top, width: z, height: z })); if (tools.length && w > free) name.style.fontSize = px(m.name * free / w);
  }
  // a name stands on the line, at the left or at the right end. It gets smaller if it is too long
  function nameOn(e, L, right, room = m.w) {
    css(e, { fontSize: m.name, top: 0, left: right ? 'auto' : m.x0, right: right ? m.W - m.x1 : 'auto', clipPath: '' }); if (e.offsetWidth > room) e.style.fontSize = px(m.name * room / e.offsetWidth);
    e.style.top = px(L - base(e) - m.name * (/[gjpqy]/.test(e.textContent) ? .25 : .19)); return e.offsetWidth;
  }
  // the level part of the line: from them (left) to you (right)
  const level = (L, x1) => { const a = m.up ? -8 : m.x0 - 104 * m.k, w = x1 - a; return [[a, L + (m.up ? 3 : 10 * m.k)], ...(m.up ? [] : [[m.x0 - 50 * m.k, L + 2]]), [a + w * (m.up ? .18 : .3), L - .3], [a + w * .46, L + 1.5], [a + w * .76, L - 1.3], [x1, L]]; };
  const ring = (x, y, r) => `M${x - r} ${y}a${r} ${r} 0 1 1 ${2 * r} 0a${r} ${r} 0 1 1 ${-2 * r} 0`, sheet = (y0, y1) => ink.fit(m.up ? 0 : m.x0 - 112 * m.k, y0, m.up ? m.W : m.W - m.x0 + 112 * m.k, y1 - y0);
  const uncover = (e, w, x) => { e.style.clipPath = x > m.x0 + w + 12 ? '' : `inset(-30% ${px(Math.max(0, m.x0 + w - x))} -30% -10px)`; };
  // the largest letters with which the words have room
  function fit(p, big, small, max) { for (let s = big; ; s -= .5) { p.style.fontSize = px(s); if (s <= small || p.offsetHeight <= max) return p.offsetHeight; } }
  function balance(p, lo) { const h = p.offsetHeight; let a = p.offsetWidth * lo, b = p.offsetWidth; while (b - a > 2) { const w = (a + b) / 2; p.style.width = px(w); if (p.offsetHeight > h) a = w; else b = w; } p.style.width = px(Math.ceil(b)); }      // lines of about the same length, no lonely last word

  // the frame of an engraving: upright the line climbs into the paper from your ring, on wide screens it comes out of the frame and runs to the name
  function engraving(L, p) {
    const k = m.k, pad = (m.up ? 24 : m.low ? 26 : 46) * k, x = m.up ? pad : Math.max(pad, parseFloat(getComputedStyle(card).getPropertyValue('--safe-left')) || 0), y = m.up ? Math.max(53, 54 * k) + m.sky * .6 : pad, w = m.up ? m.W - 2 * pad : m.x0 - x - pad - (m.low ? 58 : 88) * k, line = (m.up || m.low ? 23 : 30) * k, h = (m.up ? Math.min(L - m.name * 1.5 - y - 26 * k, w * 1.2) : m.H - 2 * pad) - line; if (h < 110 || w < 110) return null;
    const o = 7 * k, l = x - o, t = y - o, r = x + w + o, b = y + h + line + o * .7, c = 5 * k, join = r + 26 * k, [d0, y1] = m.up ? [`M${m.x1 - m.r * .3} ${L - m.r * .8}C${r + 4 * k} ${L - (L - b) * .55} ${r} ${b + 10 * k} ${r} ${b - 30 * k}`, b - 30 * k] : [`M${p.x} ${p.y}C${p.x - 14 * k} ${p.y} ${join + 12 * k} ${L} ${join} ${L}C${r + 9 * k} ${L} ${r} ${L - 10 * k} ${r} ${L - 34 * k}`, L - 34 * k];
    const tone = q => { const f = m.up ? q.createLinearGradient(0, b + 34 * k, 0, b - 40 * k) : q.createLinearGradient(join, 0, r - 2, 0); f.addColorStop(0, GOLD); f.addColorStop(.45, '#a8793a'); f.addColorStop(1, INK); return f; }; chart.clear();
    const g = chart.leg(`${d0}L${r} ${t + c}q0 ${-c} ${-c} ${-c}L${l + c} ${t}q${-c} 0 ${-c} ${c}L${l} ${b - c}q0 ${c} ${c} ${c}L${r - c} ${b}q${c} 0 ${c} ${-c}L${r} ${y1}`, { w: m.up ? 2.2 : 2.6, fill: tone, tin: m.up ? 20 : .5, tout: 14, wob: .4 }); chart.fit(0, 0, m.up ? m.W : p.x + 2, m.up ? L + 4 : m.H);
    let was = -1; return { rect: { x, y, w, h, line, k }, t: 0, at(dt) { this.t += dt; const q = calm() ? 1 : inOut(part(this.t, .1, 1.9)); if (q !== was) { was = q; g.s1 = g.L * q; chart.draw(); } } };
  }

  /* ---------- somebody speaks. beat(): the running line (beat.js), full(): all its words can be seen ---------- */
  function speech({ beat, full, auto }) {
    const name = q('.who'), who = name ? name.textContent : '', kept = !!who && who === last; last = who; let g, rg, T = [], keys, sName, begin = kept ? 0 : .42, drawn = '', w = 0, old = false, at = [0, 0, 0];
    function lay() {
      m = page(); ink.clear(); const p = q('.line'), said = q('.said'), dot = q('.cont, .fin'), gap = (m.up ? 17 : m.low ? 15 : 24) * m.k, want = Math.round(m.H * (m.up ? .672 : m.low ? .36 : .42)), ex = m.x1 - m.r; let h, L;
      if (p.querySelector('.verse')) ({ L, h } = poem(p)); else { css(p, { left: m.x0, width: m.w, lineHeight: m.low ? 1.22 : 1.25 }); h = fit(p, m.big, m.small, m.H - want - gap - m.foot - (m.up ? 26 * m.k : 0)); L = Math.max(m.sky + m.name + 8, Math.min(want, Math.round(m.H - m.foot - h - gap))); balance(p, .8); css(p, { top: L + gap, maxHeight: m.H - m.foot - L - gap }); }
      w = name ? nameOn(name, L) : 0; g = ink.leg(level(L, ex - m.r), { plan: .5, tin: 90 * m.k, tout: 8 }); rg = ink.leg(ring(ex, L, m.r), { w: 2.5, wob: .2, tin: 3, tout: 3 }); sName = ink.near(g, m.x0 + (w ? w + 8 : 14), L); at = [L, L - m.name * .95, L + gap + h]; story(old, 1e3);
      // the things: what you give comes to rest beside the name, what you get beside your ring, what is only named between them
      const x0 = m.x0 + w, free = ex - m.r - 12 - x0, imgs = all('.things img'), give = imgs.filter(i => i.dataset.way === 'give'), take = imgs.filter(i => i.dataset.way === 'take'), item = imgs.filter(i => i.dataset.way === 'item'), size = Math.min((m.up ? 66 : m.low ? 60 : 92) * m.k, free / Math.max(1, imgs.length) * 1.15), a = x0 + give.length * size * .9, b = x0 + free - take.length * size * .9, was = new Map(T.map(x => [x.k, x]));
      T = imgs.map(img => {
        const way = img.dataset.way, k = img.dataset.k, i = (way === 'give' ? give : way === 'take' ? take : item).indexOf(img), x = way === 'give' ? x0 + size * (.6 + i * .9) : way === 'take' ? x0 + free - size * (.42 + i * .9) : a + (b - a) * (i + .5) / item.length + 6, start = way === 'give' ? x0 + free - size * .42 : way === 'take' ? x0 + size * .6 : x, box = img.parentNode;
        css(box, { left: x - size / 2, top: L - size, width: size, height: size + .5 }); css(img, { bottom: -size * (STAND[k] || [0])[0] }); return { k, way, img, box, x, from: +img.dataset.from, dx: start - x, t: was.has(k) ? was.get(k).t : 0 };
      });
      if (said) { said.classList.remove('big'); for (const e of said.children) e.style.cssText = ''; css(said, { left: 'auto', right: m.W - ex + m.r + 7 * m.k, top: 'auto', bottom: m.H - L + 9 * m.k, width: 'auto', maxWidth: Math.max(80, free - 8), fontSize: m.small * .8, transform: '', opacity: '' }); }
      if (dot) css(dot, { left: ex - 26, top: L - 26, width: 52, height: 52 }); keys = [[0, sName], ...T.filter(x => x.way === 'item').map(x => [x.from + .26, ink.near(g, x.x, L)])]; sheet(L - 20 * m.k, L + 20 * m.k); drawn = '';
    }
    // an engraving comes or goes. later: it was there before, only the screen has changed
    function story(on, later = 0) {
      const s = m.up ? 0 : ink.near(g, m.x0 - 50 * m.k, at[0] + 2), f = on ? engraving(at[0], ink.spot(g, s + 3)) : null; old = !!f; frame = f; card.classList.toggle('old', old); if (f) f.t = later; else chart.clear(); dark(at[1], at[2], old); if (!m.up) { g.s0 = old ? s : 0; g.tin = old ? .5 : 90 * m.k; } drawn = ''; return f && f.rect;
    }
    lay();
    return {
      kind: 'speech', t: 0, s: 0, r: 0, lay, plate: story, at(dt) {
        if (frame) frame.at(dt || 0);
        const b = beat(), done = full(), t = b ? b.t : 1e9, U = this; let want = g.L; if (!done && b) { const K = [...keys, [Math.max(b.dur, .1), g.L]]; let i = 1; while (i < K.length - 1 && t >= K[i][0]) i++; const [t0, s0] = K[i - 1], [t1, s1] = K[i]; want = s0 + (s1 - s0) * part(t, t0, Math.max(t1, t0 + .01)); }
        if (calm()) { U.s = g.L; U.r = 1; } else if (U.t < begin) U.s = sName * inOut(U.t / begin); else U.s = Math.max(U.s, sName, U.s + (want - U.s) * Math.min(1, dt * 11)); if (g.L - U.s < 3) U.r = Math.min(1, U.r + dt / .32);
        for (const x of T) { if (x.t < 2 && (t >= x.from || done)) { x.t = calm() ? 2 : x.t + dt; } const k = out(x.t / .62), s = inOut(part(x.t, .3, 1.7)); x.img.style.transform = `translateY(${((1 - k) * 104).toFixed(1)}%)`; if (x.dx) x.box.style.transform = `translateX(${(x.dx * (1 - s)).toFixed(1)}px) rotate(${(Math.sin(s * Math.PI * 3) * 3 * (1 - s)).toFixed(2)}deg)`; }
        const said = q('.said'), dot = q('.cont, .fin'); if (said) said.classList.toggle('away', T.some(x => x.t > 0)); if (dot) dot.classList.toggle('ready', !auto && U.r > .9);
        const now = U.s.toFixed(1) + '|' + U.r.toFixed(2); if (now === drawn) return; drawn = now; g.s1 = U.s; g.head = U.s < g.L - 2 ? 1 : 0; rg.s1 = auto ? 0 : rg.L * inOut(U.r); if (name) uncover(name, w, begin && U.t < begin ? ink.spot(g, U.s).x : 1e4); ink.draw();
      }
    };
  }

  /* ---------- the player asks: name and question stand on the right. from: where the chosen answer stood ---------- */
  function asking(from) {
    last = ''; let g, w = 0, fly = null, drawn = -1; const said = q('.said'), b = said.querySelector('b'), p = said.querySelector('span');
    function lay() {
      m = page(); ink.clear(); said.classList.add('big'); css(said, { left: 0, right: 0, top: 0, bottom: 'auto', width: '', maxWidth: '', fontSize: '', transform: '', opacity: '' }); const gap = (m.up ? 17 : m.low ? 15 : 24) * m.k, want = Math.round(m.H * (m.up ? .672 : m.low ? .36 : .42));
      css(p, { left: 'auto', right: m.W - m.x1, top: 0, width: m.w, lineHeight: 1.22, transform: '' }); const h = fit(p, m.big, m.small, m.H - want - gap - m.foot), L = want; balance(p, .3); p.style.top = px(L + gap); w = nameOn(b, L, true); dark(L - m.name * .95, L + gap + h);
      const a = m.W + 8, e = m.up ? m.x0 - 6 : m.x0 - 40 * m.k, d = e - a; g = ink.leg([[a, L + 3], [a + d * .18, L - .3], [a + d * .46, L + 1.5], [a + d * .76, L - 1.3], [e, L + 1]], { tin: 30 * m.k, tout: 90 * m.k }); sheet(L - 20 * m.k, L + 20 * m.k); drawn = -1;
      if (from) { const r = p.getBoundingClientRect(); fly = { x: from.right - r.right, y: from.top - r.top, k: from.size / parseFloat(p.style.fontSize) }; }
    }
    lay();
    return { kind: 'asking', t: 0, lay, at() {
      const k = calm() ? 1 : inOut(part(this.t, 0, .5)), f = calm() ? 1 : inOut(part(this.t, 0, .34)); if (fly) p.style.transform = f < 1 ? `translate(${(fly.x * (1 - f)).toFixed(1)}px,${(fly.y * (1 - f)).toFixed(1)}px) scale(${(1 + (fly.k - 1) * (1 - f)).toFixed(3)})` : '';
      if (k === drawn) return; drawn = k; g.s1 = g.L * k; g.head = k < 1 ? 1 : 0; b.style.clipPath = k < 1 ? `inset(-30% -10px -30% ${px(Math.max(0, w - (m.x1 - m.W - 8 + (m.W + 8 - ink.spot(g, g.s1).x))))})` : ''; ink.draw();
    } };
  }

  /* ---------- your ways: the line goes on from the name, bends down on your side and calls at every harbour. Things off the main story lie off the course ---------- */
  function ways(rows, L, y, row, { size = m.mark, tight = 0 } = {}) {
    const n = rows.length, bow = 17 * m.k, turn = 40 * m.k, off = (m.up || m.low ? 33 : 40) * m.k, x0 = tight || (m.up ? 0 : m.x0 - 24), kind = b => b.dataset.old !== undefined ? 'asked' : b.dataset.kind || b.dataset.v || 'story';
    const X = rows.map((_, i) => m.x1 - bow - 1 + bow * Math.sin(Math.PI * (.5 + (.38 * (2 * i / Math.max(1, n - 1) - 1)) * Math.min(1, n / 7 + .1)))), Y = rows.map((_, i) => y + row * (i + .5)), d = Math.min(Y[0] - L, turn * 2.1), down = Y[0] - L > d + 20 ? [[X[0] + 1, L + d], ...(Y[0] - L > d + 90 ? [[X[0] + 3, (L + d + Y[0]) / 2]] : [])] : [];
    const g = ink.leg([...level(L, X[0] - turn - 24 * m.k), [X[0] - turn, L], [X[0] - turn * .5, L + d * .134], [X[0] - turn * .134, L + d * .5], ...down, ...X.map((x, i) => [x, Y[i]])], { tin: 90 * m.k, tout: 4 }), end = rows[n - 1], bye = kind(end) === 'bye' && ink.leg([[X[n - 1] + 5 * m.k, Y[n - 1] + 12 * m.k], [X[n - 1] + 11 * m.k, Y[n - 1] + 22 * m.k], [X[n - 1] + 26 * m.k, Y[n - 1] + 40 * m.k]], { plan: 0, dash: [4.5, 6.5] }), spurs = [], S = [];      // whoever says goodbye sails out to sea
    rows.forEach((b, i) => {
      const k = kind(b), side = k === 'side' || k === 'quest', mx = X[i] - (side ? off : 0), mk = b.querySelector('.mark'), sp = b.querySelector('span'); css(b, { left: x0, width: m.W - x0, top: Y[i] - row / 2, height: row, paddingRight: m.W - mx + size * .5 + 9 * m.k, paddingLeft: tight ? 0 : m.x0 - x0, fontSize: m.way });
      css(mk, { right: m.W - mx - size / 2, top: (row - size) / 2, width: size, height: size }); for (let f = m.way; sp.offsetHeight > (f > m.way * .93 ? f * 1.3 : row - 1) && f > 14; ) b.style.fontSize = px(f = f > m.way * .93 ? m.way * .9 : f - .5);
      if (side) spurs.push(Object.assign(ink.leg([[X[i] - 3, Y[i]], [X[i] - off * .3, Y[i] - 2.5], [mx + size * .52, Y[i]]], { plan: 0, dash: [3, 4.5], dw: 1.4, color: getComputedStyle(b).getPropertyValue('--qc').trim() || '#ff9a78' }), { i })); else ink.hole(X[i], Y[i], HOLE[k] ? HOLE[k] * size / 26 : size * .52); S.push(ink.near(g, X[i], Y[i]));
    });
    const bend = ink.near(g, X[0] - turn, L); return { g, bend, foot: Y[n - 1] + (bye ? 44 * m.k : 10), sail(k) {
      const s = g.s1 = k < .34 ? bend * inOut(k / .34) : bend + (g.L - bend) * inOut((k - .34) / .66); g.head = k > 0 && k < 1 ? 1 : 0; rows.forEach((b, i) => b.classList.toggle('on', s >= S[i] - 3)); for (const q of spurs) q.plan = s >= S[q.i] ? .85 : 0; if (bye) bye.plan = k >= 1 ? .6 : 0; } };
  }
  // the things of the bag, standing on shelves. Gives back how high they are
  function shelves(L, y) {
    const b = all('.bag button'), cell = (m.up ? 63 : m.low ? 58 : 78) * m.k, cols = Math.max(1, Math.floor((m.w + 6) / cell)), step = m.w / cols, high = cell * 1.06, rows = Math.ceil(b.length / cols); if (y === undefined) return rows * high;
    b.forEach((e, i) => { const x = m.x0 + step * (i % cols), r = Math.floor(i / cols), s = cell * .86, k = e.dataset.u; css(e, { left: x + (step - cell) / 2, top: y + r * high, width: cell, height: high }); css(e.firstChild, { left: (cell - s) / 2, width: s, height: s, bottom: high * .1 - s * (STAND[k] || [0])[0] }); });
    return Array.from({ length: rows }, (_, r) => ink.leg([[m.x0 - 6, y + (r + .9) * high + 1], [m.x0 + m.w * .5, y + (r + .9) * high - .6], [m.x1 + 4, y + (r + .9) * high + .6]], { w: 2, tin: 40, tout: 40 }));
  }

  // the riddle stands there like a verse, with room for its three answers below. Gives back where
  function poem(p) {
    const tall = m.up || m.low, rowH = (tall ? 72 : 90) * m.k * .78, deep = (tall ? 36 : 50) * m.k, gap = (m.up ? 17 : m.low ? 14 : 24) * m.k; css(p, { left: m.x0, width: m.w - 26 * m.k, lineHeight: m.up ? 1.25 : 1.22, top: 0, maxHeight: 'none' }); p.querySelectorAll('.verse').forEach(e => { e.style.width = ''; });
    const h = fit(p, m.big, m.small * .9, m.H * (m.up ? .47 : .93) - m.sky - m.name - gap - deep - rowH - m.foot); p.querySelectorAll('.verse').forEach(e => { if (e.offsetHeight > parseFloat(p.style.fontSize) * 1.9) balance(e, .55); }); const L = Math.round(m.up ? m.H - m.foot - rowH - deep - h - gap : (m.H + m.sky - m.name - gap - h - deep - rowH) / 2 + m.name); p.style.top = px(L + gap); return { L, h, y: L + gap + h + deep, rowH: rowH / .78 };
  }
  // the line of the riddle comes round and parts into three: planned courses to three answers. The right one is sailed to its end, a wrong one stops at a rock
  function fork() {
    const name = q('.who'); last = name.textContent; let g, F, s0, w, P, drawn = '', X; const rows = all('.opts button');
    function lay() {
      m = page(); ink.clear(); P = poem(q('.line')); w = nameOn(name, P.L); const { L, y } = P, k = m.k, ex = m.x1 - m.r, n = rows.length, cw = m.w / n; X = [.15, .5, .845].map(f => m.x0 + m.w * f); dark(L - m.name * .95, y + P.rowH * .78);
      g = ink.leg([...level(L, ex - 38 * k), [ex - 8 * k, L + 18 * k], [ex + 3 * k, L + 58 * k], [ex + 5 * k, y - 84 * k], [ex - k, y - 52 * k], [ex - 22 * k, y - 33 * k]], { tin: 90 * k, tout: 14 * k }); s0 = ink.near(g, ex - 38 * k, L); const e0 = [ex - 9 * k, y - 40 * k], e1 = [ex - 22 * k, y - 33 * k];
      F = X.map((x, i) => { const f = ink.leg([e0, e1, ...[[[x + (e1[0] - x) * .8, y - 41 * k], [x + (e1[0] - x) * .45, y - 40 * k], [x + 36 * k, y - 28 * k]], [[x + (e1[0] - x) * .66, y - 25.5 * k], [x + 34 * k, y - 23 * k]], [[x + 11 * k, y - 21 * k]]][i], [x + 4 * k, y - m.r - 1]], { tin: 2, tout: 3, dw: 1.7, dash: [5, 7] }); f.p0 = ink.near(f, ...e1) + 4; return f; });
      rows.forEach((b, i) => { css(b, { left: m.x0 + cw * i, width: cw, top: y - m.mark * .62, height: P.rowH, paddingTop: m.mark * 1.16, fontSize: m.way }); css(b.querySelector('.mark'), { left: X[i] - m.x0 - cw * i - m.mark / 2, top: m.mark * .12, width: m.mark, height: m.mark }); css(b.querySelector('span'), { transform: `translateX(${X[i] - m.x0 - cw * (i + .5)}px)` }); }); beside(all('.tools button'), name, L, w); sheet(L - 14 * k, y + 30 * k); drawn = '';
    }
    lay();
    return { kind: 'fork', t: 0, lay, took: -1, tt: 0, hurry() { this.t = 9; },
      pick(i, right) { if (calm()) return 0; const x = F[i], a = ink.spot(x, x.p0 + (x.L - x.p0) * .6), r = 22 * m.k; this.took = i; this.right = right; rows.forEach((b, j) => { if (j !== i) b.classList.remove('on'); b.classList.toggle('chosen', j === i); }); if (!right) { msg.insertAdjacentHTML('beforeend', `<i class="reef" style="left:${a.x - r / 2}px;top:${a.y - r / 2}px;width:${r}px;height:${r}px"><svg viewBox="-11 -11 22 22" width="${r}" height="${r}" aria-hidden="true">${MARK.reef}</svg></i>`); } return right ? .95 : 1.15; },
      at(dt) {
        const t = calm() ? 9 : this.t, a = inOut(part(t, 0, .42)), b = inOut(part(t, .42, 1.2)); if (this.took >= 0) this.tt += dt || 0; const now = a.toFixed(3) + b.toFixed(3) + this.tt.toFixed(2); if (now === drawn) return; drawn = now; g.s1 = s0 + (g.L - s0) * a; g.head = a < 1 ? 1 : 0;
        F.forEach((f, i) => { f.plan = b ? .9 : 0; f.p1 = f.p0 + (f.L - f.p0) * b; if (this.took < 0) rows[i].classList.toggle('on', b > .96); else { f.plan = i === this.took ? .9 : .9 * (1 - part(this.tt, 0, .2)); if (i === this.took) f.s1 = f.p0 + (f.L - f.p0) * (this.right ? 1 : .6) * inOut(part(this.tt, .06, this.right ? .52 : .42)); if (i === this.took) f.s0 = f.p0; } });
        const reef = q('.reef'); if (reef) reef.style.opacity = part(this.tt, .4, .48); ink.draw();
      } };
  }

  // what the player can answer. A question stands above the answers
  function ask() {
    const name = q('.who'), kept = name.textContent === last; last = name.textContent; let P, boards, w = 0, drawn = -1, L = 0;
    function lay() {
      m = page(); ink.clear(); boards = null; const rows = all('.opts button'), p = q('.line'), tools = all('.tools button'), bag = q('.bag'), open = bag && !bag.hidden, n = rows.length, head = m.name * 1.02, gap = (m.up || m.low ? 9 : 18) * m.k, lead = (m.up ? 17 : m.low ? 14 : 24) * m.k; let row = m.row, text = 0;
      const room = m.up ? m.H * .7 : m.H - m.sky - m.foot - 6; if (p) { css(p, { left: m.x0, width: m.w - 30 * m.k, lineHeight: 1.22, top: 0 }); text = lead + fit(p, m.big, m.small, room - head - gap - n * row - lead) + (m.up ? 4 : 0); balance(p, .8); }
      if (head + gap + text + n * row > room) row = Math.max(n > 10 ? 29 : 33, (room - head - gap - text) / n); const h = open ? shelves() + 6 : n * row, all_ = head + gap + text + h; L = m.up ? Math.round(m.H - m.foot - h - gap - text + 2) : Math.round((m.H + m.sky - all_) / 2 + head - (m.low ? 2 : 16 * m.k)); L = Math.max(L, m.sky + head + 2); w = nameOn(name, L, false, m.w - 60 * m.k); if (p) p.style.top = px(L + lead); const y = L + gap + text;
      msg.classList.toggle('unpacked', open); if (open) { boards = shelves(L, y); P = { g: ink.leg(level(L, m.x1), { tin: 90 * m.k, tout: 60 }), bend: 1, sail(k) { this.g.s1 = this.g.L * inOut(k); boards.forEach((b, i) => { b.s1 = b.L * inOut(part(k, .2 + i * .15, .8)); }); } }; } else P = ways(rows, L, y, row);
      // what else can be done with somebody: at the left, on the row of the goodbye
      if (tools.length) { const end = rows[n - 1].querySelector('span'), free = open ? 0 : end.getBoundingClientRect().left - m.x0, size = Math.min(46, Math.max(40, m.row)), low = !open && free > tools.length * size + 14, yy = y + row * (n - .5) - size / 2; if (low) { const x = m.x0 + tools.length * size + 2; tools.forEach((b, i) => css(b, { left: m.x0 - 10 + i * size, top: yy, width: size, height: size })); css(rows[n - 1], { left: x, width: m.W - x, paddingLeft: 0 }); } else beside(tools, name, L, w); }
      dark(L - m.name * .95, L + gap + text + h); sheet(L - 14 * m.k, Math.min(m.H, Math.max(P.foot || 0, y + h) + 6)); drawn = -1;
    }
    lay(); const from = kept ? .3 : 0, long = kept ? .75 : .95;
    return { kind: 'ask', t: 0, lay, hurry() { this.t = 9; }, at() { const k = calm() ? 1 : clamp(0, from + this.t / long * (1 - from), 1); if (k === drawn) return; drawn = k; P.sail(k); if (!kept && !calm()) uncover(name, w, k < .34 ? ink.spot(P.g, P.g.s1).x : 1e4); ink.draw(); } };
  }

  // a thing: its name, what can be done with it, and what the storyteller says about it
  function thing() {
    const name = q('.who'); last = ''; let P, w = 0, drawn = -1;
    function lay() {
      m = page(); ink.clear(); const verbs = all('.verbs button'), more = all('.opts button'), rows = [...verbs, ...more], p = q('.line'), bag = q('.bag'), open = bag && !bag.hidden, gap = (m.up || m.low ? 12 : 20) * m.k, told = !p.hidden; let row = m.row;
      const room = m.H - m.sky - m.foot - m.name - 8; if (gap + rows.length * row > room) row = Math.max(33, (room - gap) / rows.length); msg.classList.toggle('unpacked', open);
      if (open) {
        css(p, { left: m.x0, width: m.w, lineHeight: 1.22, top: 0 }); const text = fit(p, m.big, m.small, m.big * 2.6), h = shelves(), L = m.up ? Math.round(m.H - m.foot - h - text - gap * 2.2) : Math.max(m.sky + m.name + 6, Math.round((m.H - h - text - gap * 2.2 - m.name) / 2 + m.name)); w = nameOn(name, L); p.style.top = px(L + gap * 1.3); const boards = shelves(L, L + gap * 1.9 + text);
        P = { g: ink.leg(level(L, m.x1), { tin: 90 * m.k, tout: 60 }), sail(k) { this.g.s1 = this.g.L; boards.forEach((b, i) => { b.s1 = b.L * inOut(part(k, .1 + i * .15, .8)); }); } }; dark(L - m.name * .95, m.H - m.foot); sheet(L - 14 * m.k, Math.min(m.H, L + gap * 2.2 + text + h + 8));
      } else {
        const h = rows.length * row, L = m.up ? Math.min(Math.round(m.H * .695), Math.round(m.H - m.foot - h - gap)) : Math.max(m.sky + m.name + 6, Math.min(Math.round(m.H * (m.low ? .33 : .36)), Math.round(m.H - m.foot - h - gap))); w = nameOn(name, L); P = ways(rows, L, L + gap, row, { size: m.mark * 1.08, tight: more.length ? 0 : m.x0 + m.w * .5 });
        verbs.forEach(b => { b.style.left = px(m.x0 + m.w * .56); b.style.width = px(m.W - m.x0 - m.w * .56); b.style.paddingLeft = 0; }); let deep = 0;
        if (told) { const left = Math.min(...verbs.map(b => b.querySelector('span').getBoundingClientRect().left)) - m.x0 - 18 * m.k; const pw = Math.min(left, m.w * .76), from = m.x0 + pw + 6 * m.k; css(p, { left: m.x0, lineHeight: 1.22, width: pw, top: L + (m.up ? 19 : m.low ? 17 : 26) * m.k }); verbs.forEach(b => css(b, { left: from, width: m.W - from })); deep = fit(p, m.big, m.small * .82, verbs.length * row + gap - 14 * m.k); balance(p, .84); }
        dark(L - m.name * .95, L + gap + Math.max(h, deep)); sheet(L - 14 * m.k, Math.min(m.H, L + gap + h + 20 * m.k));
      }
      drawn = -1;
    }
    lay();
    return { kind: 'thing', t: 0, lay, at() { const k = calm() ? 1 : part(this.t, 0, .8); if (k === drawn) return; drawn = k; P.sail(k); if (!calm()) uncover(name, w, k < .34 && !msg.classList.contains('unpacked') ? ink.spot(P.g, P.g.s1).x : 1e4); ink.draw(); } };
  }

  // a small task below its name (a lock, a fishing line): the contents stay in the flow, the line carries the name
  function play() {
    const name = q('.who'), go = q('.cont'); last = ''; let g, drawn = -1; if (go) go.insertAdjacentHTML('beforeend', mark('story', 34));
    function lay() {
      m = page(); ink.clear(); css(msg, { left: m.x0, width: m.w, bottom: m.up ? m.foot + 14 * m.k : 'auto', top: m.up ? 'auto' : 0, fontSize: m.small * .95 }); css(name, { fontSize: m.name, marginBottom: 14 * m.k }); if (name.scrollWidth > m.w) name.style.fontSize = px(m.name * m.w / name.scrollWidth); if (!m.up) msg.style.top = px(Math.max(m.sky + 8, (m.H - msg.offsetHeight) / 2));
      const r = msg.getBoundingClientRect(), n = name.getBoundingClientRect(), L = n.bottom + 2; dark(L - m.name * .95, r.bottom); g = ink.leg(level(L, m.x1), { tin: 90 * m.k, tout: 60 }); sheet(L - 14 * m.k, L + 14 * m.k); drawn = -1;
    }
    lay(); return { kind: 'play', t: 0, lay, at() { const k = calm() ? 1 : inOut(part(this.t, 0, .5)); if (k === drawn) return; drawn = k; g.s1 = g.L * k; g.head = k < 1 ? 1 : 0; ink.draw(); } };
  }

  // a leaf of the log: old paper over the whole picture, brown ink
  function leaf() {
    last = ''; let g, drawn = -1; const name = q('.who'), h3 = q('h3'), p = q('.line');
    function lay() {
      m = page(); ink.clear(); const w = Math.min(m.W - 2 * (m.up ? m.x0 : 90 * m.k), 640 * m.k), x = (m.W - w) / 2, room = m.H - m.sky - m.foot - (m.low ? 20 : 70 * m.k); css(name, { left: x, top: 0, right: 'auto', fontSize: m.small * .86, clipPath: '' }); css(h3, { left: x, width: w, top: 0, fontSize: m.name * (m.up || m.low ? .92 : .8) }); css(p, { left: x, width: w, top: 0, lineHeight: 1.3 });
      const a = name.offsetHeight + 2, b = h3.offsetHeight + (m.low ? 16 : 26) * m.k, h = fit(p, m.big * .98, m.small * .86, room - a - b), y = Math.max(m.sky + (m.low ? 12 : 40), (m.H - a - b - h) / 2 - (m.low ? 0 : 10)); css(name, { top: y }); css(h3, { top: y + a }); css(p, { top: y + a + b, maxHeight: m.H - m.foot - y - a - b }); top = m.H;
      const L = y + a + h3.offsetHeight + 6 * m.k; g = ink.leg([[x - 8, L + 2], [x + w * .3, L - .6], [x + w * .62, L + 1.2], [x + w + 4, L]], { tin: 30, tout: 70, color: INK, w: 2.4 }); ink.fit(x - 20, L - 12, w + 40, 24); drawn = -1;
    }
    lay(); return { kind: 'page', t: 0, lay, at() { const k = calm() ? 1 : inOut(part(this.t, 0, .7)); if (k === drawn) return; drawn = k; g.s1 = g.L * k; ink.draw(); } };
  }

  // an answer is taken: the others go out and a ring spreads from its harbour. The next page opens at once, this one fades behind it
  function leave(i) {
    if (calm() || !V || V.kind !== 'ask') return; const old = card.querySelector('.ghost'), g = add('div', 'ghost', null), c = document.createElement('canvas'); if (old) old.remove(); c.width = cv.width; c.height = cv.height; c.style.cssText = cv.style.cssText; if (c.width && c.height) c.getContext('2d').drawImage(cv, 0, 0); g.append(c);
    all('.opts button').forEach((b, j) => { const s = b.querySelector('span'), k = b.querySelector('.mark'), r = s.getBoundingClientRect(), o = k.getBoundingClientRect(), d = Math.min(o.width, o.height); if (j === i) { const e = document.createElement('i'); e.className = 'spread'; css(e, { left: o.left + o.width / 2 - d / 2, top: o.top + o.height / 2 - d / 2, width: d, height: d }); g.append(e); return; } const e = document.createElement('i'); e.textContent = s.textContent; css(e, { left: r.left - 4, top: r.top, width: r.width + 4, fontSize: getComputedStyle(s).fontSize, fontStyle: getComputedStyle(s).fontStyle }); const m2 = k.cloneNode(true); css(m2, { left: o.left, top: o.top, right: 'auto', transform: '' }); if (b.dataset.cat) m2.style.setProperty('--qc', getComputedStyle(b).getPropertyValue('--qc')); g.append(e, m2); });
    setTimeout(() => g.remove(), 600);
  }

  const KINDS = { speech, asking, fork, ask, thing, play, page: leaf };
  return {
    // shows the page of this kind with what stands in the card now
    show(kind, o) { msg.style.cssText = ''; frame = null; chart.clear(); card.classList.remove('old'); V = KINDS[kind] ? KINDS[kind](o || {}) : null; if (!V) { ink.clear(); last = ''; } else V.at(0); },
    // an engraving is shown (true) or goes. Gives back where it has room, or null
    plate(on) { return V && V.plate ? V.plate(on) : null; }, get plateRect() { return frame && frame.rect; },
    clear() { V = null; last = ''; frame = null; card.classList.remove('old'); chart.clear(); ink.clear(); msg.style.cssText = ''; msg.classList.remove('unpacked'); }, relay() { if (V) { V.lay(); V.at(0); } }, hurry() { if (V && V.hurry) V.hurry(); }, leave, pick: (i, right) => V && V.pick ? V.pick(i, right) : 0,
    update(dt) { if (!V) return; V.t += dt; V.at(dt); }, get kind() { return V && V.kind; }, get top() { return top; }, get state() { return V; }
  };
}
