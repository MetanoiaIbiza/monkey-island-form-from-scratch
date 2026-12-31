// Ses Païsses, the Punic ruins behind the beach: Bruno wants to draw the old floor, but three handfuls of its little stones have been carried off.
// Who brings them back lays the picture: three rings that are turned until it fits. How the place looks stands in gfx/ruins.js, the mosaic in gfx/mosaic.js.
import { TXT, deep } from './text.js';
import { AT, buildRuins } from '../gfx/ruins.js';
import { RINGS, layStones } from '../gfx/mosaic.js';

const TESS = ['tess0', 'tess1', 'tess2'], KIND = ['nest', 'goat', 'board'], STEPS = 12, START = [5, 8, 4];      // how far the rings are turned at first, from the outer one inwards
let site = null, bits = null, sweeping = false;

/* ================= the riddle: three rings ================= */
const CSS = `.rings{display:flex;flex-direction:column;align-items:center;gap:12px;margin:14px 0 0!important}.rings .disc{position:relative;flex:none;width:min(100%,330px,calc(100vh - 300px));width:min(100%,330px,calc(100dvh - 300px));aspect-ratio:1;pointer-events:auto;border-radius:50%;touch-action:none;cursor:grab;box-shadow:0 8px 26px rgba(0,0,0,.55),0 0 0 3px #8a6a45,0 0 0 4px rgba(255,240,200,.35)}.rings .disc:active{cursor:grabbing}
.rings canvas{position:absolute;left:0;top:0;width:100%;height:100%;border-radius:50%;pointer-events:none}.rings canvas.ring{transition:transform .26s cubic-bezier(.3,1.3,.5,1)}.rings canvas.held{transition:none}.rings .whole{opacity:0;transition:opacity .7s}.rings.done .whole{opacity:1}
.rings .halo{position:absolute;border-radius:50%;border:2px solid #ffdf9f;opacity:0;pointer-events:none}.rings .halo.fit{animation:fit 1s ease-out}@keyframes fit{0%{opacity:1;box-shadow:0 0 26px 4px rgba(255,214,140,.9),inset 0 0 26px 4px rgba(255,214,140,.9)}100%{opacity:0}}
.rings .turns{display:flex;justify-content:center;gap:4px;width:100%}#hud>.sheet .rings .turns button{position:relative;display:flex;flex:1 1 0;flex-direction:column;align-items:center;gap:4px;min-height:48px;padding:4px 2px;font-size:1.06em;line-height:1.05;text-align:center;color:var(--cream);border-radius:12px;transition:color .3s}.rings .turns svg{flex:none;width:34px;height:34px}.rings .turns button.fits{color:var(--gold)!important}#hud>.sheet .rings .turns button:focus-visible{outline:2px solid var(--cream);outline-offset:-2px}
@media (max-height:480px) and (orientation:landscape){.rings{flex-direction:row;gap:10px}.rings .disc{width:min(calc(100% - 66px),calc(100vh - 134px));width:min(calc(100% - 66px),calc(100dvh - 134px))}.rings .turns{flex-direction:column;width:56px}#hud>.sheet .rings .turns button{flex:none;height:56px;justify-content:center}.rings .turns span{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}}
@media (prefers-reduced-motion:reduce){.rings canvas.ring,.rings .whole{transition:none}.rings .halo.fit{animation:none}}`;
// the sign of a ring: which of the three it is, or a tick when it fits
const sign = (i, fits) => `<svg viewBox="0 0 34 34" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${[14.5, 10, 5.5].map((r, k) => `<circle cx="17" cy="17" r="${r}" stroke-width="${k === i ? 3.4 : 1}" opacity="${k === i ? 1 : .45}"/>`).join('')}${fits ? '<path d="M11 17.5l4.4 4.4L24 12.6" stroke-width="2.8"/>' : ''}</svg>`;

function riddle(api, solved) {
  const { G, t, tRaw, sfx, buzz } = api, px = Math.min(660, Math.round(330 * Math.min(2, devicePixelRatio || 1)));
  if (!document.querySelector('#ringsCss')) { const s = document.createElement('style'); s.id = 'ringsCss'; s.textContent = CSS; document.head.append(s); }
  const names = t('QS.ruRings'), left = START.slice(), turned = START.map(k => k * 360 / STEPS), fits = i => left[i] === 0;
  G.custom(`<b class="who">${G.cap(t('L.ruFloor'))}</b><p>${t('QS.ruRiddle')}</p><div class="rings"><div class="disc"></div><div class="turns">${names.map((n, i) => `<button data-wheel="${i}"><i>${sign(i)}</i><span>${n}</span></button>`).join('')}</div></div><p class="sr" aria-live="polite"></p>`, el => {
    const box = el.querySelector('.rings'), disc = el.querySelector('.disc'), said = el.querySelector('.sr'), buttons = [...el.querySelectorAll('[data-wheel]')]; let over = false;
    // the whole picture once, then the same picture cut into rings
    const canvas = c => { const o = document.createElement('canvas'); o.width = o.height = px; if (c) o.className = c; return o; }, whole = canvas('whole'), w = whole.getContext('2d'), r = px / 2, im = w.createImageData(px, px); layStones(im, r, r, r - 1, { fresh: true }); w.putImageData(im, 0, 0);
    const cut = (from, to, c) => { const o = canvas(c), g = o.getContext('2d'); g.beginPath(); g.arc(r, r, to * r, 0, Math.PI * 2); if (from) g.arc(r, r, from * r, 0, Math.PI * 2, true); g.clip(); g.drawImage(whole, 0, 0); g.lineWidth = Math.max(1, px * .005); g.strokeStyle = 'rgba(44,30,18,.85)'; for (const q of [from, to]) if (q && q < 1) { g.beginPath(); g.arc(r, r, q * r, 0, 7); g.stroke(); } return o; };
    disc.append(cut(RINGS[3], 1), cut(0, RINGS[0])); const rings = [0, 1, 2].map(i => cut(RINGS[2 - i], RINGS[3 - i], 'ring')); disc.append(...rings, whole);
    const halos = [0, 1, 2].map(i => { const h = document.createElement('div'), q = RINGS[3 - i]; h.className = 'halo'; h.style.cssText = `inset:${(1 - q) * 50}%`; disc.append(h); return h; });
    const show = i => { rings[i].style.transform = `rotate(${turned[i]}deg)`; const b = buttons[i]; b.classList.toggle('fits', fits(i)); b.querySelector('i').innerHTML = sign(i, fits(i)); b.setAttribute('aria-label', fits(i) ? tRaw('QS.ruRingFits', { r: names[i] }) : tRaw('QS.ruRingLeft', { r: names[i], n: STEPS - left[i] })); };
    // a ring has come to rest: does it fit?
    const settle = i => { show(i); if (!fits(i)) { sfx('pop', .6, .8 + i * .12); buzz(8); return; } halos[i].classList.add('fit'); sfx('ding', .7, 1 + (3 - left.filter(k => k).length) * .12); buzz([20, 30, 30]); said.textContent = tRaw('QS.ruRingFits', { r: names[i] });
      if (left.some(k => k) || over) return; over = true; box.classList.add('done'); said.textContent = tRaw('QS.ruDone'); setTimeout(() => sfx('sparkle', .8), 350); solved(); };
    const turn = (i, d) => { if (over || fits(i)) return; left[i] = (left[i] + d + STEPS) % STEPS; turned[i] += d * 360 / STEPS; settle(i); };
    buttons.forEach((b, i) => { b.onclick = () => turn(i, 1); show(i); });
    // the arrows: up and down from ring to ring, left and right turn it. The keys must not reach the card, which would jump from button to button
    box.addEventListener('keydown', e => { const i = buttons.indexOf(document.activeElement), k = { ArrowLeft: -1, ArrowRight: 1 }[e.key], v = { ArrowUp: 2, ArrowDown: 1 }[e.key]; if (i < 0 || !k && !v) return; e.preventDefault(); e.stopPropagation(); if (k) turn(i, k); else buttons[(i + v) % 3].focus(); });
    // with the finger: a tap turns the ring one step, or one takes hold of it
    let held = null; const at = e => { const b = disc.getBoundingClientRect(), x = e.clientX - b.left - b.width / 2, y = e.clientY - b.top - b.height / 2; return { a: Math.atan2(y, x) * 180 / Math.PI, r: Math.hypot(x, y) / b.width * 2 }; };
    disc.addEventListener('pointerdown', e => { if (over || held) return; const p = at(e), i = p.r > RINGS[2] ? 0 : p.r > RINGS[1] ? 1 : 2; if (p.r > 1.04) return; e.preventDefault(); if (fits(i)) { sfx('pop', .35, .6); return; } held = { i, id: e.pointerId, a: p.a, sum: 0 }; disc.setPointerCapture(e.pointerId); });
    disc.addEventListener('pointermove', e => { if (!held || e.pointerId !== held.id) return; const p = at(e); let d = p.a - held.a; d -= Math.round(d / 360) * 360; held.a = p.a; held.sum += d; if (Math.abs(held.sum) > 4) { rings[held.i].classList.add('held'); rings[held.i].style.transform = `rotate(${turned[held.i] + held.sum}deg)`; } });
    const drop = e => { if (!held || e.pointerId !== held.id) return; const { i, sum } = held; held = null; rings[i].classList.remove('held'); if (e.type === 'pointercancel') return show(i); const d = Math.abs(sum) < 5 ? 1 : Math.round(sum / (360 / STEPS)); if (!d) return show(i); left[i] = ((left[i] + d) % STEPS + STEPS) % STEPS; turned[i] += d * 360 / STEPS; settle(i); };
    for (const k of ['pointerup', 'pointercancel']) disc.addEventListener(k, drop);
  });
}

/* ================= the quest ================= */
export const ruins = {
  quests({ F, got, count, done, posOf, nearestOf, G }) {
    return [{ id: 'mosaic', cat: 'mystery', giver: 'bruno', avail: () => F().metTomeu, auto: () => F().metTomeu && (TESS.some(got) || F().mosaic), xp: 200, steps: [
      { id: 'find', ok: () => count(TESS) >= 3 || F().mosaic, n: () => [count(TESS), 3], to: () => nearestOf(TESS) },
      { id: 'lay', ok: () => F().mosaic && !sweeping, to: () => posOf('ruFloor') },
      { id: 'coin', ok: () => got('bes'), to: () => posOf('bes') },
      { id: 'give', ok: () => done('mosaic'), to: () => G.spotPos('bruno') }] }];
  },
  build(api) {
    const { G, t, F, W, V, got, count, put, find, pick, active } = api; site = buildRuins({ world: G.world }); bits = site.finds;
    TESS.forEach((k, i) => {
      put(k, bits[KIND[i]].root, AT.tess[i], AT.up[i], AT.turn + [0, 0, .3][i]);
      find(k, k, () => got(k) ? ['ruNest', 'ruHollow', 'ruGame'][i] : 'ruTess', () => active('mosaic') && !got(k), { r: 2.1, show: () => true, look: () => t(`QS.ruTess${i}${got(k) ? 'After' : 'Look'}`), take: () => { if (got(k)) return t(`QS.ruTess${i}After`); pick(k, 'tess'); return `${t(`QS.ruTess${i}Take`)} ${t('QS.ruCount', { n: count(TESS) })}`; } });
    });
    put('bes', bits.coin.root, AT.coin, .058, AT.turn);
    find('bes', 'bes', 'ruCoin', () => !got('bes'), { r: 1.7, show: () => !!F().mosaic && !sweeping && !got('bes'), look: () => t('QS.ruCoinLook'), take: () => { pick('bes', 'bes'); return t('QS.ruCoinTake'); } });
    // the floor. Its point is the middle of the round
    const [mx, mz] = AT.mosaic, mid = V(mx, site.root.position.y + .05, mz); W.ruFloor = { position: mid, visible: true };
    const lay = () => { if (F().mosaic) return t('QS.ruFloorWhole'); if (count(TESS) < 3) return count(TESS) ? t('QS.ruFloorGaps', { n: count(TESS) }) : t('QS.ruFloorNo'); const now = F(); riddle(api, () => setTimeout(() => { if (F() === now) finish(api); }, G.calm() ? 700 : 1500)); };
    G.spot({ id: 'q_ruFloor', label: () => F().mosaic ? 'ruBes' : 'ruFloor', obj: site.touch.mosaic, pos: mid, r: 2.5, find: () => active('mosaic') && count(TESS) >= 3 && !F().mosaic, look: () => F().mosaic ? t('QS.ruFloorWhole') : count(TESS) >= 3 ? t('QS.ruFloorReady') : count(TESS) ? t('QS.ruFloorGaps', { n: count(TESS) }) : t('QS.ruFloorLook'), take: lay, use: { tess: () => { const r = lay(); if (r) G.say(null, r); } } });
    for (const [k, at, r] of [['cistern', AT.cistern, 2.0], ['press', AT.press, 2.0], ['tomb', AT.tomb, 2.4], ['columns', AT.columns, 1.8], ['olive', AT.olive, 1.9], ['load', AT.load, 2.0]]) { const T = 'QS.ru' + k[0].toUpperCase() + k.slice(1); G.spot({ id: 'q_ru_' + k, label: 'ru' + k[0].toUpperCase() + k.slice(1), obj: site.touch[k], pos: V(at[0], site.root.position.y, at[1]), r, look: () => t(T), take: () => t(T + 'Take') }); }
    api.also('bruno', { tess: () => api.say('Bruno', 'DQ.brunoMosaicR'), bes: () => give(api) });
  },
  talk(api, npc, ask, line) { if (npc !== 'bruno') return; ask('mosaic', 'brunoMosaic', 'Bruno'); line(api.active('mosaic') && api.got('bes'), 'brunoMosaicGive', () => give(api)); },
  // a film that was broken off (a new game, another save) must not leave the sand half way
  update(dt, time, api) { if (sweeping && api.G.state() !== 'cine') { sweeping = false; this.refresh(api); } },
  refresh({ F, got }) {
    if (!site) return; TESS.forEach((k, i) => { const b = bits[KIND[i]]; b.stones.visible = !got(k); if (b.left) b.left.visible = got(k); });
    if (!sweeping) { site.set(!!F().mosaic); site.sweep(F().mosaic ? 1 : 0); } bits.coin.root.visible = !!F().mosaic && !sweeping && !got('bes');
  }
};

// the last ring has clicked: the sand runs off, and what lay under it is whole. The state is saved at once, the film only shows it
function finish(api) {
  const { G, t, F, V } = api; if (F().mosaic) return; F().mosaic = 1; G.drop('tess'); G.save(); sweeping = true; site.set(true); site.sweep(0); api.refresh();
  const c = Math.cos(AT.turn), s = Math.sin(AT.turn), [mx, mz] = AT.mosaic, y = site.root.position.y, P = (x, h, z) => V(mx + x * c + z * s, y + h, mz - x * s + z * c);
  // whoever laid the last stone steps aside to look at it, otherwise the back of a head would hide the god
  const me = G.player().root, at = P(2.55, .06, -1.7); me.position.copy(at); me.rotation.y = Math.atan2(mx - at.x, mz - at.z);
  // while the words stand below, the camera looks past him, so that he lies in the upper half. After that they go, and he has the picture for himself
  const tall = G.camera.aspect < 1, DUR = 9.5, WORDS = 3.2, a = tall ? P(.3, 8.2, 3.6) : P(.3, 9, 4.6), b = tall ? P(-.2, 6.9, 2.9) : P(-.4, 4.9, 3), low = P(0, 0, tall ? 1.8 : 2.3), mid = P(0, 0, .1), aim = V(0, 0, 0);
  const each = k => { const s = k * DUR, u = Math.min(1, Math.max(0, (s - WORDS) / 3.4)), e = u * u * (3 - 2 * u); site.sweep(Math.min(1, Math.max(0, (s - .8) / 5))); G.camera.position.lerpVectors(a, b, e * .85 + k * .15); G.camera.lookAt(aim.lerpVectors(low, mid, e)); };
  api.sfx('paper', .8, .5); api.film({ dur: DUR, wordsFor: WORDS, from: a, to: b, look: low, words: [t('L.ruBes'), t('QS.ruSweep')], each, end: () => { sweeping = false; site.sweep(1); api.refresh(); G.sparkle(V(AT.coin[0], y + .1, AT.coin[1])); api.sfx('coin', .6); api.evaluate(); } });
}
function give(api) {
  const { G, F, got, active, done, say } = api; if (done('mosaic')) return say('Bruno', 'DQ.brunoMosaicAgain'); if (!active('mosaic') || !F().mosaic || !got('bes')) return say('Bruno', 'DQ.brunoMosaicR');
  say('Bruno', 'DQ.brunoMosaicGiveR'); api.complete('mosaic');
}

/* ================= the words ================= */
deep(TXT.en, {
  places: { ruins: 'Ses Païsses' },
  Q: { mosaic: { t: 'Two thousand years of sand', g: 'Bruno', d: 'Above the beach lie the walls of a house that was built two thousand years ago. There is a picture in its floor, and Bruno would love to draw it. Unfortunately three handfuls of the picture have gone for a walk.',
    s: { find: 'Find the missing little stones in and around the ruins', lay: 'Put the old floor in the ruins back together', coin: 'See what the sand has left behind', give: 'Show Bruno the little coin' }, end: 'Bes is dancing on his floor again, and Bruno has drawn him from every side. The coin stays with you.' } },
  L: { ruFloor: 'Old floor', ruBes: 'The dancing Bes', ruTess: 'Little coloured stones', ruNest: 'Gull’s nest', ruHollow: 'Goat’s bed', ruGame: 'Three in a row', ruCoin: 'Small bronze coin', ruCistern: 'Cistern', ruPress: 'Oil press', ruTomb: 'Tomb in the rock', ruColumns: 'Old columns', ruOlive: 'Wild olive', ruLoad: 'Stones on a sledge' },
  items: { tess: ['Little mosaic stones', 'Coloured stones, each one no bigger than a tooth. Together they are part of somebody’s portrait.'], bes: ['Coin with Bes', 'Bronze, two thousand years old. On one side the god dances, on the other stand five worn letters: ’ybšm, the island of Bes.'] },
  QS: {
    ruFloorLook: 'Thousands of little coloured stones, half under the sand. An eye looks up at you, and a little below it somebody is sticking out his tongue. There are gaps, as if one handful had gone missing here and another there.',
    ruFloorNo: 'You leave the stones where they are. Enough of them have gone for a walk already.', ruFloorGaps: 'You hold your stones against the gaps. They belong here, but it isn’t enough yet: {n} of 3 handfuls.', ruFloorReady: 'Three handfuls for three gaps. {dog} sits down at the edge, as if tickets had been sold.',
    ruFloorWhole: 'Bes, with feathers on his head, a snake in his fist and his tongue out. For two thousand years he has been dancing here for anyone who comes by. Today that is you, {dog} and a lizard.',
    ruRiddle: 'Turn the rings until the picture fits. A ring that fits stays where it is.', ruRings: ['Outer ring', 'Middle ring', 'Inner ring'], ruRingLeft: '{r}, turns to go: {n}', ruRingFits: '{r}: it fits', ruDone: 'The picture is whole.',
    ruSweep: 'The last stone clicks into place, and the sand runs off as if it had only been waiting for that.', ruCount: '<b>{n} of 3.</b>',
    ruTess0Look: 'A gull has built on the corner of the wall and laid out her nest with little coloured stones. Good taste. No receipt.', ruTess0Take: 'You take the stones and leave her a snail shell. She looks at it from the left, then from the right. Accepted.', ruTess0After: 'The snail shell lies in the best place in the nest. You have an admirer.',
    ruTess1Look: 'A hollow under the mastic bush, still warm from a goat. In it lies a heap of little stones: tried, sucked, found tasteless.', ruTess1Take: 'You pick up the stones with two fingers. {dog} sniffs at your hand with new respect.', ruTess1After: 'A goat’s bed with a sea view. Some people pay for that.',
    ruTess2Look: 'Children have scratched three in a row into the slab and play it with stones from the old floor. Red is about to win.', ruTess2Take: 'You take the stones and set snails and pebbles on exactly the same squares. Red is still about to win. Fair is fair.', ruTess2After: 'Snails against pebbles. The snails have the better position, but they are slow.',
    ruCoinLook: 'Something round and green lies where the sand was. A coin, no bigger than a thumbnail.', ruCoinTake: 'A little bronze coin. The same dancer is on it, with the same tongue. On the back you can make out five letters that nobody around here has written for a long time.',
    ruCistern: 'Rain from the roof used to run in here. The roof has been gone for more than a thousand years, but nobody has told the cistern: it still collects.', ruCisternTake: 'You let the rope down and pull up a bucketful of nothing. The bucket has gone the way of the roof.',
    ruPress: 'The bed of an olive press. A beam and a heavy stone pushed the oil out, and it ran along the channel into the jar. After two thousand years the stone still feels a little greasy. Or that was {dog}.', ruPressTake: 'It weighs as much as a fishing boat. That is probably why it is still here.',
    ruTomb: 'A low door in the rock, and behind it a chamber with a stone chest. Somebody has been resting here since before anyone counted the years. {dog} lies down in front of it and is quiet for once.', ruTombTake: 'You stay outside. There are doors one only looks through.',
    ruColumns: 'Two columns are still standing. One of them has even kept its head, which is a lot to ask after two thousand years. Between them stands Es Vedrà, exactly in the middle. Don’t let anybody tell you that was an accident.', ruColumnsTake: 'You put your arms around the column. It doesn’t come along, but it is pleasantly warm.',
    ruOlive: 'A wild olive has grown straight through the wall. The wall was here first, but the olive had more patience.', ruOliveTake: 'The olives are as small as peas and as bitter as a tax bill. You leave them to the birds.',
    ruLoad: 'Fine square stones on a sledge, ready to leave. Half the walls down in the village have made the same journey.', ruLoadTake: 'You pull once on the rope. The stones have seen Carthage fall. You do not impress them.'
  },
  DQ: {
    brunoMosaic: 'What would you like to draw next?', brunoMosaicR: 'The floor in the ruins of Ses Païsses, on the hill behind the beach. Two thousand years old, and under the sand somebody is sticking his tongue out at me! But <b>three handfuls of the little stones</b> are missing. A gull took some, a goat took some and the children took the rest. Look around up there, then lay them back where they belong.',
    brunoMosaicGive: 'The floor is whole again. Look what was lying there.', brunoMosaicGiveR: 'That’s Bes! The first people who settled here brought him along, because he chases away snakes and makes children laugh. They named the whole island after him: <i>Iboshim</i>, the island of Bes. Say that for two thousand years with your mouth full and it comes out as Ibiza. Keep the coin. I’m off to draw him before the goat comes back.',
    brunoMosaicAgain: 'Hold on to him. An island that is named after a dancer can’t be all bad.'
  }
});

deep(TXT.es, {
  places: { ruins: 'Ses Païsses' },
  Q: { mosaic: { t: 'Dos mil años de arena', g: 'Bruno', d: 'Encima de la playa quedan los muros de una casa que se levantó hace dos mil años. En el suelo hay una figura y Bruno se muere por dibujarla. Lo malo es que tres puñados de esa figura se han ido de paseo.',
    s: { find: 'Busca las piedrecitas que faltan, en las ruinas y alrededor', lay: 'Recompón el suelo antiguo de las ruinas', coin: 'Mira qué ha dejado la arena', give: 'Enséñale la monedita a Bruno' }, end: 'Bes vuelve a bailar en su suelo y Bruno lo ha dibujado por los cuatro costados. La moneda se queda contigo.' } },
  L: { ruFloor: 'el suelo antiguo', ruBes: 'Bes bailando', ruTess: 'las piedrecitas de colores', ruNest: 'el nido de gaviota', ruHollow: 'la cama de la cabra', ruGame: 'el tres en raya', ruCoin: 'la monedita de bronce', ruCistern: 'la cisterna', ruPress: 'la prensa de aceite', ruTomb: 'la tumba en la roca', ruColumns: 'las columnas antiguas', ruOlive: 'el acebuche', ruLoad: 'las piedras de la rastra' },
  items: { tess: ['Piedrecitas de mosaico', 'Piedras de colores, ninguna más grande que un diente. Todas juntas son parte del retrato de alguien.'], bes: ['Moneda de Bes', 'De bronce, con dos mil años encima. Por un lado baila el dios; por el otro quedan cinco letras gastadas: ’ybšm, la isla de Bes.'] },
  QS: {
    ruFloorLook: 'Miles de piedrecitas de colores, medio tapadas por la arena. Un ojo te mira desde el suelo y, un poco más abajo, alguien te saca la lengua. Hay huecos, como si faltara un puñado por aquí y otro por allá.',
    ruFloorNo: 'Dejas las piedras donde están. Bastantes se han ido ya de paseo.', ruFloorGaps: 'Pruebas tus piedras en los huecos. Son de aquí, pero todavía no bastan: {n} de 3 puñados.', ruFloorReady: 'Tres puñados para tres huecos. {dog} se sienta en el borde, como si hubieran vendido entradas.',
    ruFloorWhole: 'Bes, con plumas en la cabeza, una serpiente en el puño y la lengua fuera. Lleva dos mil años bailando para quien pase por aquí. Hoy el público sois tú, {dog} y una lagartija.',
    ruRiddle: 'Gira los anillos hasta que la figura encaje. El que encaja ya no se mueve.', ruRings: ['Anillo exterior', 'Anillo central', 'Anillo interior'], ruRingLeft: '{r}, giros que faltan: {n}', ruRingFits: '{r}: encaja', ruDone: 'La figura está completa.',
    ruSweep: 'La última piedra encaja con un clic y la arena se escurre, como si solo hubiera estado esperando eso.', ruCount: '<b>{n} de 3.</b>',
    ruTess0Look: 'Una gaviota ha anidado en la esquina del muro y ha decorado el nido con piedrecitas de colores. Buen gusto tiene. Recibo, no.', ruTess0Take: 'Te llevas las piedras y le dejas una concha de caracol. La mira por la izquierda, la mira por la derecha. Trato hecho.', ruTess0After: 'La concha ocupa el mejor sitio del nido. Tienes una admiradora.',
    ruTess1Look: 'Un hoyo bajo la mata de lentisco, todavía caliente de alguna cabra. Dentro hay un montón de piedrecitas: probadas, chupadas y descartadas por sosas.', ruTess1Take: 'Recoges las piedras con dos dedos. {dog} te huele la mano con un respeto nuevo.', ruTess1After: 'Una cama de cabra con vistas al mar. Hay quien paga por eso.',
    ruTess2Look: 'Unos niños han rayado un tres en raya en la losa y juegan con piedras del suelo antiguo. Las rojas están a punto de ganar.', ruTess2Take: 'Te llevas las piedras y pones caracoles y guijarros en las mismas casillas. Las rojas siguen a punto de ganar. Lo justo es justo.', ruTess2After: 'Caracoles contra guijarros. Los caracoles van ganando, pero sin prisa.',
    ruCoinLook: 'Donde antes había arena asoma algo redondo y verde. Una moneda, no más grande que la uña del pulgar.', ruCoinTake: 'Una monedita de bronce. Lleva al mismo bailarín, con la misma lengua. En el reverso se adivinan cinco letras que por aquí hace mucho que nadie escribe.',
    ruCistern: 'Aquí caía la lluvia del tejado. El tejado falta desde hace más de mil años, pero a la cisterna no se lo ha dicho nadie y sigue recogiendo.', ruCisternTake: 'Echas la cuerda y subes un cubo de nada. El cubo se fue por el mismo camino que el tejado.',
    ruPress: 'La base de una prensa de aceitunas. Una viga y un buen pedrusco exprimían el aceite, que corría por el canal hasta la tinaja. Dos mil años después, la piedra aún parece algo grasienta. O ha sido {dog}.', ruPressTake: 'Pesa como una barca de pesca. Será por eso que sigue aquí.',
    ruTomb: 'Una puerta baja en la roca y, detrás, una cámara con un arca de piedra. Alguien descansa ahí desde antes de que se contaran los años. {dog} se tumba delante y, por una vez, no dice nada.', ruTombTake: 'Te quedas fuera. Hay puertas por las que solo se mira.',
    ruColumns: 'Quedan dos columnas en pie. Una hasta conserva la cabeza, que después de dos mil años no es poco pedir. Entre las dos se ve Es Vedrà, justo en el centro. Que nadie te diga que fue casualidad.', ruColumnsTake: 'Le das un abrazo a la columna. No se viene contigo, pero está calentita.',
    ruOlive: 'Un acebuche ha crecido atravesando el muro. El muro estaba antes, pero el acebuche tuvo más paciencia.', ruOliveTake: 'Las aceitunas son como guisantes y amargan como una carta de Hacienda. Se las dejas a los pájaros.',
    ruLoad: 'Unos buenos sillares sobre una rastra, listos para el viaje. Medio pueblo tiene paredes que bajaron por el mismo camino.', ruLoadTake: 'Das un tirón a la cuerda. Estas piedras vieron caer Cartago. Tú no las impresionas.'
  },
  DQ: {
    brunoMosaic: '¿Qué te gustaría dibujar ahora?', brunoMosaicR: 'El suelo de las ruinas de Ses Païsses, en la loma de detrás de la playa. Tiene dos mil años y, bajo la arena, ¡hay alguien que me saca la lengua! Pero faltan <b>tres puñados de piedrecitas</b>. Unas se las llevó una gaviota; otras, una cabra, y el resto, los niños. Busca por allí arriba y luego vuelve a ponerlas en su sitio.',
    brunoMosaicGive: 'El suelo vuelve a estar entero. Mira lo que había allí.', brunoMosaicGiveR: '¡Pero si es Bes! Lo trajeron los primeros que se instalaron aquí, porque espanta a las serpientes y hace reír a los niños. Y le pusieron su nombre a la isla entera: <i>Iboshim</i>, la isla de Bes. Repite eso dos mil años con la boca llena y te sale Ibiza. Quédate la moneda. Yo me voy a dibujarlo antes de que vuelva la cabra.',
    brunoMosaicAgain: 'Guárdalo bien. Una isla que lleva el nombre de un bailarín no puede ser mala del todo.'
  }
});
