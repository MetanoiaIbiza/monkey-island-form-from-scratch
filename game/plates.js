// The old stories: while somebody tells one, an engraving on the paper of the grandfather's chart lies over the picture and draws itself.
//   assets/plate_<name>.webp     grey: white is paper, black is ink (_m: a smaller one for phones)
//   assets/plate_<name>_t.webp   when a place gets its ink, the darkest first
//   assets/plate_<name>_c.webp   where the outlines are: they run ahead, so a thing is there as a drawing before it is shaded
//   assets/plate_paper.webp      the paper. plate_words.webp: the small Latin line under each of them, in the order of ROWS
// The golden line of the conversation becomes the frame of the engraving, see engraving() in talkview.js: from there comes the place, rect.
const INK = [52, 30, 14], SOFT = 26;      // the colour of the ink. How softly a place gets it, in steps of the time picture
const ROWS = ['legend', 'sardine', 'papergoat', 'ferrer_table', 'ferrer_boat', 'signalfires', 'gullthief', 'oldrace'], ROW = 92, WIDE = 720;      // the rows of plate_words.webp
const FOCUS = { legend: [50, 62], sardine: [72, 45], papergoat: [48, 50], ferrer_table: [62, 60], ferrer_boat: [50, 66], signalfires: [30, 52], gullthief: [42, 32], oldrace: [56, 50] };      // the picture comes slowly nearer to this place, in per cent
const picture = src => new Promise((yes, no) => { const i = new Image(); i.decoding = 'async'; i.onload = () => yes(i); i.onerror = () => no(new Error(src)); i.src = src; });
const canvas = (w, h = w) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };

/* before: the element that lies over the engraving. small: phones take the smaller pictures. calm(): nothing moves */
export function createPlates({ before, small, calm }) {
  const el = document.createElement('div'), mark = document.createElement('i'), win = document.createElement('div'), art = canvas(1), line = canvas(1), pen = art.getContext('2d'); el.className = 'plates'; el.setAttribute('aria-hidden', 'true'); win.append(art); el.append(mark, win, line); before.parentNode.insertBefore(el, before);
  const files = new Map(), row = ROWS.map(() => null); let on = false, cur = null, turn = 0, raf = 0, words = null;
  const preload = name => { el.classList.add('near'); if (!files.has(name)) { const a = 'assets/plate_' + name, p = Promise.all([picture(a + (small ? '_m' : '') + '.webp'), picture(a + '_t.webp'), picture(a + '_c.webp').catch(() => null), words || (words = picture('assets/plate_words.webp').catch(() => null))]); p.catch(() => files.delete(name)); files.set(name, p); } return files.get(name); };
  // a grey picture becomes ink on nothing
  function inked(img, w, h, y = 0) { const c = canvas(w, h), a = c.getContext('2d'); a.drawImage(img, 0, -y); const d = a.getImageData(0, 0, w, h), p = d.data; for (let i = 0; i < p.length; i += 4) { p[i + 3] = 255 - p[i]; p[i] = INK[0]; p[i + 1] = INK[1]; p[i + 2] = INK[2]; } a.putImageData(d, 0, 0); return c; }
  // the picture, and the time picture as a list of numbers
  function develop([img, time, lines, words], name) {
    const n = img.naturalWidth, ink = inked(img, n, n), r = ROWS.indexOf(name); if (words && r >= 0 && !row[r]) row[r] = inked(words, WIDE, ROW, r * ROW); const text = row[r] || null;
    const k = (lines || time).naturalWidth, veil = canvas(k), b = veil.getContext('2d', { willReadFrequently: true }), read = pic => { b.drawImage(pic, 0, 0, k, k); return b.getImageData(0, 0, k, k); }, mask = read(time), edge = lines && read(lines).data, when = new Uint8Array(k * k); for (let i = 0; i < when.length; i++) { const v = mask.data[i * 4]; when[i] = edge && edge[i * 4] < 128 ? 8 + v * .48 : 14 + v * .9; } return { ink, veil, vb: b, mask, when, text };
  }
  // part: how much of it is drawn, 0 to 1
  function draw(q, part) {
    const n = art.width; pen.globalCompositeOperation = 'copy'; if (part >= 1) { pen.drawImage(q.ink, 0, 0, n, n); return; } const t = part * (255 + SOFT), p = q.mask.data, w = q.when; for (let i = 0, j = 3; i < w.length; i++, j += 4) { const v = (t - w[i]) * (255 / SOFT); p[j] = v < 0 ? 0 : v > 255 ? 255 : v; }
    q.vb.putImageData(q.mask, 0, 0); pen.drawImage(q.veil, 0, 0, n, n); pen.globalCompositeOperation = 'source-in'; pen.drawImage(q.ink, 0, 0, n, n);
  }
  // r: x, y, w, h of the picture, line: height of the strip below it for the small words
  function place(r, q) {
    const s = Math.max(r.w, r.h) * 1.02, k = Math.min(3, devicePixelRatio || 1), h = r.line || 0, o = 13 * (r.k || 1), w = h * WIDE / ROW * 1.16; Object.assign(mark.style, { left: r.x - o + 'px', top: r.y - o + 'px', width: r.w + 2 * o + 'px', height: r.h + h + 2 * o + 'px' }); Object.assign(win.style, { left: r.x + 'px', top: r.y + 'px', width: r.w + 'px', height: r.h + 'px' });
    line.width = Math.max(1, Math.round(w * k)); line.height = Math.max(1, Math.round(h * 1.16 * k)); Object.assign(line.style, { left: r.x + (r.w - w) / 2 + 'px', top: r.y + r.h - h * .02 + 'px', width: w + 'px', height: h * 1.16 + 'px' }); if (q.text && h) line.getContext('2d').drawImage(q.text, 0, 0, line.width, line.height);
    Object.assign(art.style, { width: s + 'px', height: s + 'px', left: (r.w - s) / 2 + 'px', top: (r.h - s) / 2 + 'px', transformOrigin: (FOCUS[q.name] || [50, 50]).map(v => v + '%').join(' ') }); return s;
  }
  function hide() { turn++; cancelAnimationFrame(raf); on = false; cur = null; el.classList.remove('on', 'told'); }
  return {
    el, preload, hide, get on() { return on; }, get name() { return cur && cur.name; }, get full() { return on && el.classList.contains('on') && performance.now() - cur.at > 420; },
    // seconds: how long it stands there. It is finished in good time before that
    show(name, { rect, seconds = 6 }) {
      hide(); const mine = turn; on = true; cur = { name, at: 1e12 }; return preload(name).then(files => {
        if (mine !== turn) return; const q = Object.assign(develop(files, name), { name }), s = place(rect, q), n = art.width = art.height = Math.min(q.ink.width, Math.round(s * Math.min(3, devicePixelRatio || 1))), t0 = cur.at = performance.now(), long = Math.max(1, Math.min(3.4, seconds * .6)) * 1000; if (!n) return hide(); art.style.animation = 'none'; void art.offsetWidth; art.style.animation = ''; cur.q = q; draw(q, calm() ? 1 : 0); el.classList.add('on'); if (calm()) el.classList.add('told');
        const step = now => { if (mine !== turn) return; const p = Math.min(1, Math.max(0, (now - t0 - 180) / long)); draw(q, 1 - (1 - p) ** 1.25); if (p > .72) el.classList.add('told'); if (p < 1) raf = requestAnimationFrame(step); }; if (!calm()) raf = requestAnimationFrame(step);
      }, () => { if (mine === turn) hide(); });
    },
    // the screen was turned: the engraving stays, in its new place
    move(rect) { if (!on || !cur.q) return; const s = place(rect, cur.q); art.width = art.height = Math.min(cur.q.ink.width, Math.round(s * Math.min(3, devicePixelRatio || 1))); draw(cur.q, 1); }
  };
}
