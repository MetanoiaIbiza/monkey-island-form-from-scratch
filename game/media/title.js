// Title, captions, loading line and sound button of the intro film. No library. Pictures and title.css lie next to this file (or give {base}).
const NAME = { en: 'The Rock of Es Vedrà', es: 'La Roca de Es Vedrà' };
export const TEXT = {
  en: { load: 'Loading the island…', tap: 'Tap to begin', sound: 'Sound', cap: [[1.9, 4.3, 'Ibiza, 1712. Your grandfather mapped every cove but one.'], [4.8, 7.4, '“The keeper is waiting.”']] },
  es: { load: 'Cargando la isla…', tap: 'Toca para empezar', sound: 'Sonido', cap: [[1.9, 4.3, 'Ibiza, 1712. Tu abuelo dibujó todas las calas menos una.']] },
};
const el = (tag, cls, parent, html) => { const e = document.createElement(tag); if (cls) e.className = cls; if (html) e.innerHTML = html; if (parent) parent.append(e); return e; };
const quiet = () => matchMedia('(prefers-reduced-motion:reduce)').matches;

/** createTitle(root, {lang:'en'|'es', calm, base}) -> { el, show(), hide(), set(lang), ready } ; show() plays the reveal (about 2 s) and answers with a promise */
export function createTitle(root, { lang = 'en', calm = quiet(), base = new URL('.', import.meta.url).href } = {}) {
  const box = el('div', 'ttl' + (calm ? ' calm' : ''), root), b = el('div', 'ttl-b', box); b.setAttribute('role', 'img');
  const z = el('div', 'ttl-z', b, '<div class="ttl-g"></div><div class="ttl-f"></div><div class="ttl-m"><img alt=""></div><div class="ttl-l"><img alt=""></div><div class="ttl-s"></div>'), [A, B] = z.querySelectorAll('img'), S = z.lastChild;
  let run = 0, timer = 0, cur = '';
  // wide windows get the set that is lit from the left (_w), because there the sun stands left below the title
  const wide = matchMedia('(min-aspect-ratio:29/20)'), one = (img, l, lit) => { const go = (w) => { img.src = `${base}title_${l}${w}${lit}.webp`; return img.decode(); }; return wide.matches ? go('_w').catch(() => go('')) : go(''); };
  const load = (l) => { cur = l; b.setAttribute('aria-label', NAME[l]); return Promise.allSettled(calm ? [one(A, l, '')] : [one(A, l, ''), one(B, l, '_lit')]); };
  const sparks = () => { S.textContent = ''; const d = +getComputedStyle(b).getPropertyValue('--d') || 1, k = Math.max(1, b.clientWidth / 340); for (let i = 0; i < 16; i++) { const r = (k) => { const v = Math.sin(i * 91.7 + k * 47.3) * 43758.5; return v - Math.floor(v); }, x = 97 - i * 5.9 + r(1) * 5, y = 40 + r(2) * 46, s = 0.45 + r(3) * 0.95, e = el('i', '', S); e.style.cssText = `left:${d > 0 ? x : 100 - x}%;top:${y}%`;
    e.animate([{ opacity: 0, transform: `translate(${d * k * (-6 - r(4) * 10)}px,${k * (8 + r(5) * 14)}px) scale(${s * 0.4})` }, { opacity: 1, offset: 0.18, transform: `translate(0,0) scale(${s})` }, { opacity: 0.75, offset: 0.55 }, { opacity: 0, transform: `translate(${d * k * (14 + r(6) * 34)}px,${k * (-26 - r(7) * 48)}px) scale(${s * 0.3})` }], { duration: 1100 + r(8) * 900, delay: 330 + (97 - x) * 11 + r(9) * 180, easing: 'cubic-bezier(.2,.6,.4,1)', fill: 'both' }); } };
  const T = { el: box, ready: load(lang),
    async show() { const n = ++run; clearTimeout(timer); await Promise.race([T.ready, new Promise((r) => setTimeout(r, 900))]); if (n !== run) return; box.classList.remove('out', 'on', 'in'); void b.offsetWidth;
      if (calm) { box.classList.add('on'); return new Promise((r) => setTimeout(r, 1000)); }
      box.classList.add('in'); sparks(); return new Promise((r) => { timer = setTimeout(() => { if (n === run) { box.classList.replace('in', 'on'); S.textContent = ''; } r(); }, 2700); }); },
    hide() { run++; clearTimeout(timer); if (box.matches('.in,.on')) { box.classList.add('out'); box.classList.remove('in', 'on'); } return new Promise((r) => { timer = setTimeout(() => { box.classList.remove('out'); r(); }, 800); }); },
    async set(l) { if (!NAME[l] || l === cur) return; const on = box.matches('.on,.in'); if (on) { box.classList.add('swap'); await new Promise((r) => setTimeout(r, 230)); } await (T.ready = load(l)); box.classList.remove('swap'); } };
  if (wide.addEventListener) wide.addEventListener('change', () => { T.ready = load(cur); });
  return T;
}
/** createCaptions(root, {lang}) -> { el, at(seconds of the film), set(lang) } ; call at() from the video's time (4 times a second is enough) */
export function createCaptions(root, { lang = 'en' } = {}) {
  const p = el('p', 'fcap', root); let now = null; p.setAttribute('role', 'status');
  return { el: p, set(l) { lang = l; now = null; p.classList.remove('on'); }, at(t) { const c = TEXT[lang].cap.find((q) => t >= q[0] && t < q[1]) || null; if (c === now) return; now = c; if (c) p.textContent = c[2]; p.classList.toggle('on', !!c); } };
}
/** createProgress(root, {lang}) -> { el, set(0..1), ready(), lang(l), hide() } */
export function createProgress(root, { lang = 'en' } = {}) {
  const d = el('div', 'ldl', root, '<span class="ldl-t"></span><span class="ldl-r"><i></i><b></b></span>'), t = d.firstChild; d.setAttribute('role', 'progressbar'); d.setAttribute('aria-valuemin', 0); d.setAttribute('aria-valuemax', 100); let done = false; const say = () => { t.textContent = TEXT[lang][done ? 'tap' : 'load']; }; say();
  return { el: d, set(v) { v = Math.min(1, Math.max(0, v)); d.style.setProperty('--p', v.toFixed(3)); d.setAttribute('aria-valuenow', Math.round(v * 100)); }, ready() { done = true; d.classList.add('ready'); say(); }, lang(l) { lang = l; say(); }, hide() { d.classList.add('off'); } };
}
/** createSound(root, {lang, on, change(on)}) -> { el, set(on), lang(l) } ; round button, 48 px */
export function createSound(root, { lang = 'en', on = false, change } = {}) {
  const b = el('button', 'snd', root, '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3.5 9.500v5h3.500l5 4.200V5.300L7 9.500z" fill="currentColor" fill-opacity=".22"/><g class="w"><path d="M15.300 9.200a4 4 0 0 1 0 5.600"/><path d="M18 6.500a7.800 7.800 0 0 1 0 11"/></g><g class="x"><path d="M15.700 9.500l5 5M20.700 9.500l-5 5"/></g></svg>'); b.type = 'button';
  const set = (v) => { on = !!v; b.setAttribute('aria-pressed', on); }; const name = (l) => b.setAttribute('aria-label', TEXT[l].sound); set(on); name(lang); b.addEventListener('click', (e) => { e.stopPropagation(); set(!on); change && change(on); });
  return { el: b, set, lang: name };
}
