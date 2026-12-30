// The golden line of a conversation, like the course on an old sea chart, and the marks of the harbours it calls at.
// It is ink from a broad pen on a small canvas: thin on the level, fat on the way down, and never quite steady. A leg is first only planned (dashes) and then sailed (ink).
export const clamp = (a, v, b) => Math.max(a, Math.min(b, v)), px = v => v + 'px', inOut = t => t < .5 ? 2 * t * t : 1 - (2 - 2 * t) ** 2 / 2, out = t => 1 - (1 - clamp(0, t, 1)) ** 3, part = (t, a, b) => clamp(0, (t - a) / (b - a), 1);
export const GOLD = '#f2c46d';

/* ---------- marks, all with the same broad pen: a path drawn three times, a little apart ---------- */
export const pen = (d, col = 'currentColor', w = 1.05, k = .62) => `<g fill="none" stroke="${col}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round">${[-1, 0, 1].map(i => `<path transform="translate(${(i * k).toFixed(2)} ${(-i * k * .72).toFixed(2)})" d="${d}"/>`).join('')}</g>`;
const ring = r => `M${-r} 0a${r} ${r} 0 1 1 ${2 * r} 0a${r} ${r} 0 1 1 ${-2 * r} 0z`, STAR = 'M0-12.500C.900-3.700 3.700-.900 12.500 0 3.700.900.900 3.700 0 12.500-.900 3.700-3.700.900-12.500 0-3.700-.900-.900-3.700 0-12.500Z';
export const MARK = {
  story: pen(ring(7.6), GOLD) + `<circle r="3" fill="${GOLD}"/>`, asked: pen(ring(4.4), '#d2b67c', .8, .45),
  side: `<path d="${STAR}" fill="none" stroke="var(--qc,#ff9a78)" stroke-width="1.7" stroke-linejoin="round"/>`, quest: `<path d="${STAR}" fill="var(--qc,#ff9a78)"/>`,      // a side story: outlined when it is new, filled when it is under way
  bye: `<path d="M-10.500 4.800c6.500 1.500 14 1.200 21-.900-1.500 3.900-4.900 5.900-10.300 5.900S-9.100 8.400-10.500 4.800ZM-2.400 3.500C-2.800-2-2.400-7.500-.700-12.600 4.800-9 8.200-3.600 8.800 2.500 5.200 3.300 1.200 3.700-2.400 3.500Z" fill="${GOLD}"/>`,
  reef: pen('M-5 0H5M0-5V5', '#ffd0b4', 1, .4) + '<g fill="#ffd0b4"><circle cx="-5" cy="-5" r="1.1"/><circle cx="5" cy="-5" r="1.1"/><circle cx="-5" cy="5" r="1.1"/><circle cx="5" cy="5" r="1.1"/></g>',      // a rock in the water, as charts draw it
  look: pen('M-11 .5C-7-6.500 7-6.500 11 .5 7 6.700-7 6.700-11 .5Z') + '<circle r="3.300" cy=".2" fill="currentColor"/>',
  take: pen('M-5-1V-7a1.600 1.600 0 0 1 3.200 0V-2M-1.800-2.500V-8.600a1.600 1.600 0 0 1 3.200 0V-2.500M1.400-2.500V-7.400a1.600 1.600 0 0 1 3.200 0V-1.800M4.600-1V-4.400a1.600 1.600 0 0 1 3.200 0V2.500C7.800 7.200 4.700 10.400.300 10.400S-6.200 8.200-8.200 4L-9.900.600A1.600 1.600 0 0 1-7.100-1L-5 1.900', undefined, .95, .5),
  talk: pen('M9.500-.900C9.500 4 5.300 7.300.200 7.300-1.200 7.300-2.500 7.100-3.700 6.600L-8.600 9.600-7.300 4.700C-8.700 3.200-9.500 1.300-9.500-.900-9.500-5.700-5.200-9-.100-9S9.500-5.700 9.500-.900Z'),
  use: pen(ring(6)) + pen('M0-10.600V10.600M-10.600 0H10.600M-7.500-7.500 7.500 7.500M-7.500 7.500 7.500-7.500', undefined, .9, .4)
};
export const mark = (k, size = 26) => `<svg class="mark" aria-hidden="true" viewBox="-13 -13 26 26" width="${size}" height="${size}">${MARK[k]}</svg>`;
const CROSS = 'M-7.500-7.500C-3-3.200 3 2.600 7.500 7.500M7.500-7.500C3.200-2.800-3 3.400-7.500 7.500';
export const cross = `<svg viewBox="-12 -12 24 24" aria-hidden="true"><path class="case" d="${CROSS}"/>${pen(CROSS, undefined, 1.1, .55)}</svg>`;

/* ---------- the line ---------- */
export function plotter(cv) {
  const c = cv.getContext('2d'), P = document.createElementNS('http://www.w3.org/2000/svg', 'path'), legs = [], holes = []; let B = [0, 0, 1, 1], D = 1;
  const rnd = [...Array(256)].map((_, i) => Math.abs(Math.sin(i * 127.1 + 11.7) * 43758.5453) % 1), noise = x => { const i = Math.floor(x), f = x - i, u = f * f * (3 - 2 * f); return (rnd[i & 255] * (1 - u) + rnd[(i + 1) & 255] * u) * 2 - 1; };
  const through = p => { let d = `M${p[0][0]} ${p[0][1]}`; for (let i = 0; i < p.length - 1; i++) { const a = p[Math.max(0, i - 1)], b = p[i], q = p[i + 1], e = p[Math.min(p.length - 1, i + 2)]; d += `C${b[0] + (q[0] - a[0]) / 6} ${b[1] + (q[1] - a[1]) / 6} ${q[0] - (e[0] - b[0]) / 6} ${q[1] - (e[1] - b[1]) / 6} ${q[0]} ${q[1]}`; } return d; };
  // way: points for one smooth curve, or an SVG path. s0..s1 is the part that is sailed, plan how clearly the rest can be seen
  function leg(way, o = {}) {
    P.setAttribute('d', typeof way === 'string' ? way : through(way)); const L = P.getTotalLength(), n = Math.max(2, Math.ceil(L / 2)), g = { L, s0: 0, s1: 0, w: 2.7, plan: 0, alpha: 1, head: 0, wob: .32, tin: 10, tout: 10, seed: legs.length * 17.3 + 3, ...o }, p = g.p = [];
    for (let i = 0; i <= n; i++) { const s = L * i / n, q = P.getPointAtLength(s); p.push({ x: q.x, y: q.y, s }); }
    p.forEach((q, i) => { const a = p[Math.max(0, i - 1)], b = p[Math.min(n, i + 1)]; q.a = Math.atan2(b.y - a.y, b.x - a.x); });
    p.forEach(q => { const t = noise(q.s / 44 + g.seed) * g.wob; q.x -= Math.sin(q.a) * t; q.y += Math.cos(q.a) * t; q.h = .5 * g.w * (.46 + .66 * Math.abs(Math.sin(q.a + .34))) * (1 + .13 * noise(q.s / 27 + g.seed * 3)); });
    legs.push(g); return g;
  }
  const spot = (g, s) => { const i = clamp(0, s / g.L * (g.p.length - 1), g.p.length - 1), a = g.p[Math.floor(i)], b = g.p[Math.ceil(i)], f = i - Math.floor(i); return { x: a.x + (b.x - a.x) * f, y: a.y + (b.y - a.y) * f, a: a.a }; };
  const near = (g, x, y) => g.p.reduce((m, q) => { const d = (q.x - x) ** 2 + (q.y - y) ** 2; return d < m.d ? { d, s: q.s } : m; }, { d: 1e9, s: 0 }).s;
  const metal = () => { const q = c.createLinearGradient(B[0], B[1], B[0] + B[2], B[1] + B[3] * .5); [[0, '#e3b05c'], [.16, GOLD], [.31, '#ffdf9f'], [.44, GOLD], [.63, '#e5b260'], [.8, '#fbd68c'], [1, '#e0ac56']].forEach(([a, b]) => q.addColorStop(a, b)); return q; };
  function dashes(g) {
    const from = Math.max(g.s1, g.p0 || 0), pts = g.p.filter(q => q.s >= from && q.s <= (g.p1 || g.L)); if (pts.length < 2) return;
    c.save(); c.lineCap = 'round'; c.setLineDash(g.dash || [5, 7.5]); c.lineDashOffset = from; c.beginPath(); pts.forEach((q, i) => i ? c.lineTo(q.x, q.y) : c.moveTo(q.x, q.y));
    if (g.edge) { c.globalAlpha = g.plan * g.alpha; c.strokeStyle = g.edge; c.lineWidth = (g.dw || 1.5) + 2.6; c.stroke(); } c.globalAlpha = g.plan * g.alpha; c.strokeStyle = g.color || GOLD; c.lineWidth = g.dw || 1.5; c.stroke(); c.restore();
  }
  function ink(g, s0, s1, alpha) {
    const pts = g.p.filter(q => q.s >= s0 && q.s <= s1), n = pts.length; if (n < 2 || alpha <= 0) return; const h = q => q.h * (.16 + .84 * Math.sqrt(clamp(0, Math.min((q.s - s0 + .5) / g.tin, (s1 - q.s + .5) / g.tout), 1)));
    c.save(); c.globalAlpha = alpha; c.fillStyle = g.fill ? g.fill(c) : g.color || metal(); c.beginPath(); pts.forEach((q, i) => { const w = h(q), x = q.x - Math.sin(q.a) * w, y = q.y + Math.cos(q.a) * w; i ? c.lineTo(x, y) : c.moveTo(x, y); });
    for (let i = n - 1; i >= 0; i--) { const q = pts[i], w = h(q); c.lineTo(q.x + Math.sin(q.a) * w, q.y - Math.cos(q.a) * w); } c.closePath(); c.fill(); c.restore();
  }
  function light(x, y, r, a) { const q = c.createRadialGradient(x, y, 0, x, y, r); q.addColorStop(0, `rgba(255,248,226,${a})`); q.addColorStop(.4, `rgba(255,232,176,${a * .5})`); q.addColorStop(1, 'rgba(255,214,140,0)'); c.fillStyle = q; c.fillRect(x - r, y - r, 2 * r, 2 * r); }
  return {
    leg, spot, near, hole: (x, y, r) => holes.push([x, y, r]), clear() { legs.length = holes.length = 0; cv.style.display = 'none'; },
    // the canvas is only as large as the line needs it
    fit(x, y, w, h, z = 1) { D = Math.min(2.5, (devicePixelRatio || 1) * z); B = [x, y, w, h]; cv.width = Math.ceil(w * D); cv.height = Math.ceil(h * D); Object.assign(cv.style, { display: 'block', left: px(x), top: px(y), width: px(w), height: px(h) }); },
    draw() {
      c.setTransform(D, 0, 0, D, -B[0] * D, -B[1] * D); c.clearRect(...B); for (const g of legs) if (g.plan) dashes(g);
      for (const g of legs) { ink(g, g.s0, g.s1, g.alpha); if (g.head) { const q = spot(g, g.s1); light(q.x, q.y, 6, .9 * g.head); } }
      c.save(); c.globalCompositeOperation = 'destination-out'; c.fillStyle = '#000'; for (const [x, y, r] of holes) { c.beginPath(); c.arc(x, y, r, 0, 7); c.fill(); } c.restore();
    }
  };
}
