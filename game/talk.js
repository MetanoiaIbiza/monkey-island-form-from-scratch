// The words of the game: what somebody says, what the player can answer, what a thing is and what can be done with it.
// This file decides what stands there and what comes next. Where it stands and how it comes: talkview.js, its colours: the block "talk" of the styles in index.html, whom the picture shows meanwhile: gfx/stage.js.
//   speech  somebody (or the storyteller) says something, word by word with the voice      ask    what the player can answer
//   thing   a thing: its name, what can be done with it, and what comes of it              note   a line at the edge while the game goes on
//   play    a small task: a lock, a fishing line                                           page   a page of the log
import { plain } from './beat.js';
import { createView } from './talkview.js';
import { mark, cross, GOLD } from './course.js';

// every word gets a piece of its own, so that it can appear when it is spoken. Tags stay where they are, so one word may consist of several pieces
function inWords(el) {
  const walk = document.createTreeWalker(el, 5), nodes = [], words = []; while (walk.nextNode()) nodes.push(walk.currentNode); let gap = true;      // 5: elements and texts
  for (const node of nodes) {
    if (node.nodeType === 1) { if (node.tagName === 'BR') gap = true; continue; } const out = document.createDocumentFragment();
    for (const part of node.data.split(/(\s+)/)) { if (!part) continue; if (!part.trim()) { out.append(part); gap = true; continue; } if (gap) { words.push([]); gap = false; } const s = document.createElement('span'); s.className = 'w'; s.textContent = part; words[words.length - 1].push(s); out.append(s); }
    node.replaceWith(out);
  }
  // a word of one letter does not stay behind alone at the end of a line
  for (let i = 0; i < words.length - 1; i++) { const a = words[i], b = words[i + 1][0], s = a[0]; if (a.length > 1 || !/^[(“«¿¡]?[a-zA-Z]$/.test(s.textContent) || s.parentNode !== b.parentNode) continue; const tie = document.createElement('span'); tie.className = 'tie'; s.before(tie); while (tie.nextSibling !== b) tie.append(tie.nextSibling); tie.append(b); }
  return words;
}

/* host: $, t, tRaw, beats, calm(), cave(), S() the save, you() name of the player for the page, who(name) → { id, n: the figure when it is near } or null, person(spot) → id, keyOf(text), save(), stage(), hush(), stopVoice(), focus(), byKey(), playing(), spotTitle(s), spotName(s), useItem(s, k), asks(text, seconds, key) = the player's lips, at() feet of the player, sound(name), changed() after a card opens or closes */
export function createTalk(host) {
  const { $, t, beats } = host, card = $('#sheet'), msg = $('#msg'), view = createView({ card, msg, calm: host.calm }), RING = `<svg viewBox="-13 -13 26 26" aria-hidden="true"><circle r="3.300" fill="${GOLD}"/></svg>`; $('#sheetX').innerHTML = cross;
  // what is open: mode, scene = the game waits for it, who = { id, n }, next = what comes after this line, words = pieces of the line, on = how many of them can be seen
  const C = { mode: null, scene: false, who: null, next: null, auto: false, words: [], on: 0, wait: 0, start: null, spot: null, note: null, turn: 0, age: 0 }; let asked = null, from = null, doing = null, back = null;      // asked: what the player has just asked, from: where that answer stood, doing: the thing that is being used, back: the way back into the talk after a look at the person

  function open(mode, { scene = false, who = null, next = null, spot = null } = {}) {
    host.hush(); Object.assign(C, { mode, scene, who, next, auto: false, words: [], on: 0, wait: 0, start: null, spot, note: scene ? null : host.at() }); C.turn++; C.age = 0; C.then = null; msg.classList.toggle('fresh', mode === 'ask'); card.dataset.mode = mode; if (!scene) view.clear(); const box = scene ? $('#hud') : $('.bottom'); if (card.parentNode !== box) scene ? box.append(card) : box.insertBefore(card, $('#inv')); card.hidden = false; card.scrollTop = 0; msg.classList.remove('done', 'asking');
    document.body.classList.toggle('talking', scene); host.changed(); focus();
  }
  const focus = () => { if (host.byKey() && host.playing() && !card.hidden) (msg.querySelector('.cont, .opts button, .verbs button, button') || $('#sheetX')).focus({ preventScroll: true }); };      // players without a pointer go on in the card
  function hide() {
    host.stopVoice(); beats.stop(); const back = card.contains(document.activeElement), stage = host.stage(); card.hidden = true; view.clear(); Object.assign(C, { mode: null, scene: false, who: null, next: null, words: [], start: null, then: null, spot: null, note: null }); C.turn++;
    document.body.classList.remove('talking'); if (stage && stage.on) stage.end(); host.changed(); if (back) host.focus();
  }
  const show = (kind, o) => { view.show(kind, o); host.changed(); };      // the picture makes room for what stands there now
  // all words of the line at once
  function all() { for (; C.on < C.words.length; C.on++) for (const s of C.words[C.on]) s.classList.add('on'); }
  function line(el, txt, who, voice) {
    C.words = inWords(el); C.on = 0; const begin = () => { C.start = null; const id = who ? who.id : voice || null; beats.start(id || 'story', txt, { key: host.keyOf(txt), mute: !id || id === 'dog', cave: host.cave() }); if (host.calm()) all(); };
    return begin;
  }
  /* somebody says something. after: what comes next, then there is a button for it. o.auto: it comes by itself when the line is over. o.voice: the storyteller speaks with the voice of somebody */
  function say(name, txt, after, o = {}) {
    if (doing && !name && !after) return answer(txt); const stage = host.stage(), keep = !name && back && stage.on ? back : null; if (keep) { after = after || keep; back = null; }
    const who = name ? host.who(name) : keep ? C.who : null, near = !!(who && who.n), said = asked;
    msg.innerHTML = (said ? `<p class="said"><b>${host.you()}</b> <span>${said}</span></p>` : '') + (name ? `<b class="who">${name}</b>` : '') + `<div class="things"></div><p class="line${name ? '' : ' told'}">${txt}</p><button class="${after ? 'cont' : 'fin'}"><span class="sr">${t(after ? 'cont' : 'U.close')}</span>${RING}</button>`;
    msg.querySelector('.cont, .fin').onclick = go;
    open(near || after ? 'speech' : 'note', { scene: near || !!after, who, next: after }); C.auto = !!o.auto; const start = line(msg.querySelector('.line'), txt, keep ? null : who, o.voice), begin = () => { start(); if (C.scene) show('speech', { beat: () => beats.cur, full: () => C.on >= C.words.length, auto: o.auto }); }; if (o.auto && after) msg.querySelector('.cont').dataset.auto = '';
    if (near) stage.begin(who); else if (stage.on) stage.end();
    if (said && near && !host.calm()) { C.start = begin; C.wait = stage.ask(plain(said)); host.asks(plain(said), C.wait, host.keyOf(said)); msg.classList.add('asking'); show('asking', from); } else { msg.classList.remove('asking'); begin(); }      // first one sees who asks, then the answer
  }
  // what the player can answer. A greeting or a question is said first; it stays there if there is room for it
  function dialog(name, opts, q) { if (q && opts.every(o => o.fork)) q = q.replace(/([.?!]) /g, '$1\n').split('\n').map(s => `<span class="verse">${s}</span>`).join(' '); if (q) say(name, q, () => choose(name, opts, opts.length < 5 ? q : ''), { auto: true }); else choose(name, opts, ''); }
  const KINDS = o => o.kind || 'story', WAY = { side: 'U.waySide', quest: 'U.wayQuest' }; let person = null;
  // somebody one can talk to: the talk begins at once
  function meet(s) { person = s; if (s.talk) s.talk(); }
  function tool(v, again) {
    const s = person; if (!s) return; if (v === 'use') { const L = host.S().inv, b = msg.querySelector('.bag'), on = b.hidden; msg.querySelector('.opts').hidden = on; b.hidden = !on; msg.querySelector('[data-v="use"]').setAttribute('aria-expanded', on); if (on) bagOf(b, L, k => { back = again; try { host.useItem(s, k); } finally { back = null; } }); show('ask'); host.changed(); return; }
    back = again; try { const h = s[v], r = typeof h === 'function' ? h() : h; if (typeof r === 'string') say(null, r); else if (r === undefined && !h) say(null, t('fall.' + v)); } finally { back = null; } host.save();
  }
  const tools = (s, few) => `<div class="tools">${['look', 'take', ...(host.S().inv.length && !few ? ['use'] : [])].filter(v => v === 'use' ? s.use : true).map(v => `<button data-v="${v}" title="${t('verbs.' + v)}" aria-label="${t('verbs.' + v)}">${mark(v)}</button>`).join('')}</div>`;
  const bagOf = (b, L, f) => { b.innerHTML = L.map(k => `<button data-u="${k}" title="${t('items.' + k)[0]}" aria-label="${t('items.' + k)[0]}"><img src="assets/icon_${k}.webp" alt="" draggable="false"></button>`).join(''); b.querySelectorAll('button').forEach(x => x.onclick = () => { f(x.dataset.u); host.save(); }); };
  function choose(name, opts, q) {
    const who = host.who(name), near = !!(who && who.n), stage = host.stage(), S = host.S(), old = S.said || (S.said = {}), keys = opts.map(o => host.keyOf(o.t) || '');
    if (host.soon) host.soon(keys); const split = opts.every(o => o.fork), isOld = i => old[keys[i]] && KINDS(opts[i]) === 'story', with_ = near && person && host.person(person) === who.id ? person : null;
    msg.innerHTML = `<b class="who">${name}</b>${with_ ? tools(with_, split) : ''}${q ? `<p class="line">${q}</p>` : ''}<div class="bag" hidden></div><div class="opts${split ? ' fork' : ''}">${opts.map((o, i) => `<button data-i="${i}" data-kind="${KINDS(o)}"${o.cat ? ` data-cat="${o.cat}"` : ''}${isOld(i) ? ' data-old=""' : ''} aria-label="${plain(o.t).replace(/"/g, '&quot;')}${isOld(i) ? ', ' + t('U.wayOld') : WAY[KINDS(o)] ? ', ' + t(WAY[KINDS(o)]) : ''}"><span>${o.t}</span>${mark(isOld(i) ? 'asked' : KINDS(o))}</button>`).join('')}</div>`;
    msg.querySelectorAll('.opts button').forEach(b => b.onclick = () => { const i = +b.dataset.i, o = opts[i], k = keys[i], act = () => { if (k) old[k] = 1; const w = b.firstChild, r = w.getBoundingClientRect(); from = { right: r.right, top: r.top, size: parseFloat(getComputedStyle(w).fontSize) }; asked = o.t; view.leave(i); try { o.a(); } finally { asked = from = null; } host.save(); }; if (C.then) return; const wait = split ? view.pick(i, o.right) : 0; if (wait) Object.assign(C, { then: act, hold: wait }); else act(); });      // the answer shows what the player asked
    msg.querySelectorAll('.tools button').forEach(b => b.onclick = () => tool(b.dataset.v, () => choose(name, opts, q)));
    host.stopVoice(); beats.stop(); open('ask', { scene: true, who }); if (near) { stage.begin(who); stage.choose(); } show(split ? 'fork' : 'ask');
  }
  // a card with its own content, e.g. the lock of a chest
  function custom(html, bind, name) { msg.innerHTML = html; bind(msg); host.stopVoice(); beats.stop(); open('play', { scene: true }); const stage = host.stage(); if (stage.on) stage.end(); show('play'); }

  // a page of the log: a leaf of paper to read, it stays until it is laid aside
  function page(name, title, txt) { msg.innerHTML = `<b class="who">${name}</b><h3>${title}</h3><p class="line">${txt}</p>`; host.stopVoice(); open('page', { scene: true }); const stage = host.stage(); if (stage.on) stage.end(); line(msg.querySelector('.line'), txt, null)(); show('page'); }

  /* ---------- things ---------- */
  function thing(s) {
    const more = s.more ? s.more() : [];
    msg.innerHTML = `<b class="who">${host.spotTitle(s)}</b><p class="line told" hidden></p><div class="bag" hidden></div><div class="verbs">${['look', 'take', 'talk', 'use'].map(v => `<button data-v="${v}"><span>${t('verbs.' + v)}</span>${mark(v)}</button>`).join('')}</div>` + (more.length ? `<div class="opts two">${more.map((o, i) => `<button data-m="${i}"><span>${o.t}</span>${mark('story')}</button>`).join('')}</div>` : '');
    msg.querySelectorAll('[data-m]').forEach(b => b.onclick = () => act(s, () => more[+b.dataset.m].a()));
    msg.querySelectorAll('[data-v]').forEach(b => b.onclick = () => { const v = b.dataset.v; msg.querySelectorAll('[data-v]').forEach(x => x.classList.toggle('chosen', x === b)); if (v === 'use') bag(s); else act(s, () => { const h = s[v], r = typeof h === 'function' ? h() : h; return r === undefined && !h ? t('fall.' + v) : r; }); });
    host.stopVoice(); beats.stop(); open('thing', { scene: true, spot: s }); const stage = host.stage(); if (stage.on) stage.end(); show('thing');
  }
  // does something with a thing. What the storyteller says about it stands in the same card, unless something else has opened meanwhile
  function act(s, f) { const turn = C.turn; let r; doing = s; try { r = f(); } finally { doing = null; } if (typeof r === 'string' && turn === C.turn) { doing = s; try { answer(r); } finally { doing = null; } } host.save(); }
  function answer(txt) {
    const p = msg.querySelector('.line'), b = msg.querySelector('.bag'); if (C.mode !== 'thing' || !p) { doing = null; return say(null, txt); } const unpacked = b && !b.hidden; p.innerHTML = txt; p.hidden = false; if (b) b.hidden = true; card.scrollTop = 0; C.turn++;
    if (C.spot && C.spot.show && !C.spot.show()) { msg.querySelectorAll('.verbs, .opts, .bag').forEach(e => e.remove()); msg.insertAdjacentHTML('beforeend', `<button class="fin"><span class="sr">${t('U.close')}</span>${RING}</button>`); msg.querySelector('.fin').onclick = go; }
    line(p, txt, null)(); if (!msg.querySelector('.verbs')) show('speech', { beat: () => beats.cur, full: () => C.on >= C.words.length }); else if (unpacked) show('thing'); else view.relay(); host.changed();
  }
  // what is in the bag, to be used with this thing
  function bag(s) {
    const L = host.S().inv, b = msg.querySelector('.bag'); answer(t('useWhat', { t: host.spotName(s) })); if (!L.length || !b) return; bagOf(b, L, k => host.useItem(s, k)); b.hidden = false; show('thing'); host.changed();
  }

  /* ---------- going on ---------- */
  // a tap on the picture or on the card: first the whole line, then what comes next
  function go() {
    if (card.hidden || !C.scene) return false; if (C.start) { C.wait = 0; return true; } if (C.mode === 'ask' || C.mode === 'play') { view.hurry(); return C.mode === 'ask'; }
    if (C.on < C.words.length) { all(); return true; } if (C.mode === 'thing') { hide(); return true; } if (C.next) { const f = C.next; f(); host.save(); } else hide(); return true;
  }
  card.addEventListener('click', e => { if (!e.target.closest('button')) go(); });
  $('#sheetX').onclick = hide;
  // the things that are spoken about in a line, or that change hands (cues.js: item, give, take): their pictures stand ready behind the line, their words are written in gold
  const stem = w => w.toLowerCase().normalize('NFD').replace(/[^a-z]/g, '').slice(0, 5);
  beats.on('line', (c, b) => {
    const box = msg.querySelector('.things'), L = new Map(); if (!box || C.start || !C.scene) return;
    for (const c of b.cues) if (c.kind === 'item' || c.kind === 'give' || c.kind === 'take') {
      if (!L.has(c.name) || c.kind !== 'item') L.set(c.name, c); const said = c.at && c.at[c.at.length > 1 && host.lang() === 'es' ? 1 : 0]; if (!said) continue;
      const own = String([].concat(t('items.' + c.name) || c.name)[0]).split(' ').filter(w => w.length > 2).map(stem), W = said.split(' '), n = W.reduce((n, w, i) => w.length > 2 && own.includes(stem(w)) ? i : n, -1); for (let k = 0; k <= n; k++) for (const s of C.words[c.i + k] || []) s.classList.add('thing');
    }
    box.innerHTML = [...L.values()].map(c => `<span class="rise"><img data-k="${c.name}" data-way="${c.kind}" data-from="${c.from.toFixed(2)}" src="assets/icon_${c.name}.webp" alt="" draggable="false"></span>`).join('');
  });
  beats.on('done', () => { all(); msg.classList.add('done'); if (C.auto && C.next && !card.hidden) { const f = C.next, turn = C.turn; setTimeout(() => { if (turn === C.turn) { f(); host.save(); } }, host.calm() ? 0 : 260); } });
  function update(dt) {
    if (C.then && (C.hold -= dt) <= 0) { const f = C.then; C.then = null; f(); }
    if (!card.hidden && C.age < .3 && (C.age += dt) >= .3) msg.classList.remove('fresh');
    if (C.start) { C.wait -= dt; if (C.wait <= 0) { msg.classList.remove('asking'); C.start(); } } else words(); if (!card.hidden) view.update(dt);
  }
  function words() {
    const b = beats.cur; if (!b) { if (C.on < C.words.length) all(); return; } while (C.on < C.words.length && (b.times[C.on] ?? 0) <= b.t + .06) { for (const s of C.words[C.on]) s.classList.add('on'); C.on++; }
  }
  const relay = () => { if (!card.hidden && C.scene) view.relay(); }; addEventListener('resize', relay); if (document.fonts) { document.fonts.addEventListener && document.fonts.addEventListener('loadingdone', relay); for (const f of ['400 20px Grenze', '500 20px Grenze', 'italic 400 20px Grenze', '40px "Pirata One"']) document.fonts.load(f).catch(() => {}); }
  return { view, relay, get top() { return view.top; }, say, dialog, custom, page, thing, meet, hide, go, update, focus, get mode() { return C.mode; }, get scene() { return !card.hidden && C.scene; }, get who() { return C.who; }, get note() { return C.note; }, get open() { return !card.hidden; }, get asking() { return !!(C.start || C.then); }, get turn() { return C.turn; }, get auto() { return C.auto; }, get spot() { return C.spot; } };
}
