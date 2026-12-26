// Quests: what people ask for, the things that belong to it, marks over heads, the race, the lookouts, the card at the top and the quest log.
// main.js hands over G, a few functions of the game. How the things look is in gfx/finds.js, where they are in gfx/terrain.js.
import * as THREE from './lib/three.js';
import { H, QPOS as POS, shorePoint } from './gfx/terrain.js';

const SIGNS = [      // the symbols on the lock of the smugglers' chest, same order as QS.markShort
  '<path d="M24 14v27M15 20h18M8 28c1 9 8 14 16 14s15-5 16-14M8 28l-3 5M8 28l5 4M40 28l3 5M40 28l-5 4"/><circle cx="24" cy="9.5" r="4.5"/>',
  '<path d="M5 24c5-9 13-12 20-12 6 0 10 4 12 8l7-6v20l-7-6c-2 4-6 8-12 8-7 0-15-3-20-12z"/><circle cx="15" cy="21.5" r="1.6" fill="currentColor"/><path d="M23 17c3 4 3 10 0 14"/>',
  '<path d="M24 5l5.6 12.6 13.7 1.4-10.3 9.200 2.900 13.500L24 34.800 12.100 41.700 15 28.200 4.700 19l13.700-1.400z"/>',
  '<path d="M33 7a18 18 0 1 0 8 25A15 15 0 0 1 33 7z"/>'
];
const COMBO = [2, 0, 1], MARK_NUM = [2, 3, 1];      // star, anchor, fish: the numbers beside the mason's marks say which comes when
const RANKS = [0, 200, 500, 900, 1400, 2000], CATCOL = { main: '#f2c46d', villager: '#ff8a65', explore: '#7fd3c4', mystery: '#b89cff', challenge: '#a6dd6a' };
const REWARD = { hierbas: 'hierbas', colours: 'chart', charm: 'spyglass', fire: 'treasure', fishing: 'hook', cowries: 'necklace' };
const HERBS = ['herb_thyme', 'herb_fennel', 'herb_sabina', 'herb_chamomile'], MEDALS = [22, 29, 38], TOO_LONG = 55;

export function initQuests(G) {
  const { t, tRaw, $ } = G, V = (x, y, z) => new THREE.Vector3(x, y, z), row = (k, n) => Array.from({ length: n }, (_, i) => k + i);
  const S = () => { const s = G.S(); s.q = s.q || {}; s.col = s.col || {}; s.xp = s.xp || 0; s.track = s.track || 'main'; return s; }, F = () => G.F();
  const q = id => S().q[id], active = id => !!q(id) && q(id).st === 'active', done = id => !!q(id) && q(id).st === 'done';
  const got = k => !!S().col[k], count = list => list.filter(got).length, sfx = (n, v, r) => G.AUDIO.play(n, v, r), buzz = G.buzz;
  const W = {};      // the things of the quests by name, filled in build()
  const COWRIES = row('cowrie', 8), FEATHERS = row('feather', 3), WOOD = row('wood', 3), MARKS = row('mark', 3), CAIRNS = row('cairn', 5);
  const me = () => G.player().root.position, posOf = k => W[k] ? W[k].position : null, outside = () => G.active() === G.world;
  const nearestOf = list => { const p = me(); let best = null, bd = 1e9; for (const k of list) { const o = W[k]; if (!o || got(k)) continue; const d = o.position.distanceTo(p); if (d < bd) { bd = d; best = o.position; } } return best; };
  const nearestPage = () => { const p = me(); let best = null, bd = 1e9; for (const k of G.PAGEKEYS) { const o = G.pages[k]; if (!o || F()['pg_' + k] || k === 'cave') continue; const d = o.position.distanceTo(p); if (d < bd) { bd = d; best = o.position; } } return best; };
  const pigments = () => (got('ochre') ? 1 : 0) + (got('murex') ? 1 : 0) + (got('charcoal') ? 1 : 0), fishN = () => Math.min(3, S().fishN || 0), fetchN = () => Math.min(3, S().fetchN || 0);
  let race = null;

  /* ================= what there is to do ================= */
  // steps: ok() is the whole truth, so saves can never get stuck. n(): how many of how many. to(): where the gold marker leads
  const QUESTS = [
    { id: 'main', cat: 'main', xp: 300, stepXp: 60, autoDone: true, live: () => t('O.' + G.objective().k), to: () => G.objective().target,
      steps: [{ id: 'meet', ok: () => F().metTomeu }, { id: 'oar', ok: () => F().oarGiven }, { id: 'lantern', ok: () => F().lanternGiven }, { id: 'sail', ok: () => F().atSea }, { id: 'keeper', ok: () => G.has('chart') }] },
    { id: 'pages', cat: 'explore', auto: () => F().metTomeu, autoDone: true, xp: 150, stepXp: 30, quiet: true,
      steps: [{ id: 'find', ok: () => G.nPages() >= 5, n: () => [G.nPages(), 5], to: () => S().paintedMap ? nearestPage() : null }] },
    { id: 'happy', cat: 'explore', auto: () => F().metTomeu || F().askedDog, autoDone: true, xp: 120,
      steps: [{ id: 'ask', ok: () => F().askedDog || F().free, to: () => (G.sideQuest() || {}).target }, { id: 'key', ok: () => F().gotKey || F().free, to: () => G.spotPos('keyhook') }, { id: 'free', ok: () => F().free, to: () => G.spotPos('chest') }] },
    { id: 'hierbas', cat: 'villager', giver: 'pepa', avail: () => F().metTomeu, xp: 150,
      steps: [{ id: 'herbs', ok: () => count(HERBS) >= 4, n: () => [count(HERBS), 4], to: () => nearestOf(HERBS) }, { id: 'give', ok: () => done('hierbas'), to: () => G.spotPos('pepa') }] },
    { id: 'colours', cat: 'villager', giver: 'bruno', avail: () => F().metTomeu, xp: 160,
      steps: [{ id: 'ochre', ok: () => got('ochre'), to: () => posOf('ochre') }, { id: 'murex', ok: () => got('murex'), to: () => posOf('murex') }, { id: 'charcoal', ok: () => got('charcoal'), to: () => posOf('kiln') }, { id: 'give', ok: () => done('colours'), to: () => G.spotPos('bruno') }] },
    { id: 'charm', cat: 'villager', giver: 'tomeu', avail: () => F().oarGiven || F().door, xp: 150,
      steps: [{ id: 'feathers', ok: () => count(FEATHERS) >= 3 || got('charm'), n: () => [count(FEATHERS), 3], to: () => nearestOf(FEATHERS) }, { id: 'nest', ok: () => got('charm'), to: () => posOf('nest') }, { id: 'give', ok: () => done('charm'), to: () => G.spotPos('tomeu') }] },
    { id: 'miradors', cat: 'explore', auto: () => F().metTomeu, autoDone: true, xp: 200, stepXp: 30,
      steps: [{ id: 'visit', ok: () => count(CAIRNS) >= 5, n: () => [count(CAIRNS), 5], to: () => nearestOf(CAIRNS) }] },
    { id: 'cowries', cat: 'explore', giver: 'pepa', avail: () => F().metTomeu && (count(COWRIES) > 0 || done('hierbas') || F().gaveRose), xp: 150,
      steps: [{ id: 'find', ok: () => count(COWRIES) >= 8, n: () => [count(COWRIES), 8], to: () => S().paintedMap ? nearestOf(COWRIES) : null }, { id: 'give', ok: () => done('cowries'), to: () => G.spotPos('pepa') }] },
    { id: 'fire', cat: 'mystery', giver: 'carve', avail: () => F().metTomeu, xp: 320,
      steps: [{ id: 'legend', ok: () => F().legend, to: () => G.spotPos('tomeu') }, { id: 'wood', ok: () => count(WOOD) >= 3 || F().built, n: () => [count(WOOD), 3], to: () => nearestOf(WOOD) },
        { id: 'build', ok: () => F().built, to: () => posOf('beacon') }, { id: 'steel', ok: () => G.has('firesteel') || F().lit2, to: () => posOf('kiln') }, { id: 'light', ok: () => F().lit2, to: () => posOf('beacon') },
        { id: 'spy', ok: () => F().cove, to: () => G.has('spyglass') ? posOf('beacon') : got('charm') || !active('charm') ? G.spotPos('tomeu') : nearestOf(FEATHERS) || posOf('nest') },
        { id: 'marks', ok: () => count(MARKS) >= 3, n: () => [count(MARKS), 3], to: () => nearestOf(MARKS) }, { id: 'chest', ok: () => F().chest, to: () => posOf('chest') }] },
    { id: 'race', cat: 'challenge', giver: 'tomeu', avail: () => F().door || F().oarGiven, xp: 100,
      steps: [{ id: 'start', ok: () => !!race || S().raceBest, to: () => posOf('raceflag') }, { id: 'run', ok: () => !!S().raceBest, to: () => race ? rings[race.cp] && rings[race.cp].position : posOf('raceflag') }] },
    { id: 'fishing', cat: 'challenge', giver: 'bruno', avail: () => F().line, xp: 120,
      steps: [{ id: 'catch', ok: () => fishN() >= 3, n: () => [fishN(), 3], to: () => G.has('mussel') ? null : G.spotPos('pool') }, { id: 'give', ok: () => done('fishing'), to: () => G.spotPos('bruno') }] },
    { id: 'fetch', cat: 'challenge', auto: () => F().free, autoDone: true, xp: 100, steps: [{ id: 'play', ok: () => fetchN() >= 3, n: () => [fetchN(), 3] }] }
  ];
  const BY = Object.fromEntries(QUESTS.map(d => [d.id, d]));

  /* ================= progress ================= */
  const rankOf = xp => RANKS.reduce((r, v, i) => xp >= v ? i : r, 0), stepIndex = d => { const i = d.steps.findIndex(s => !s.ok()); return i < 0 ? d.steps.length : i; };
  function giveXp(n, quiet) {
    if (!n) return; const s = S(), before = rankOf(s.xp); s.xp += n; const now = rankOf(s.xp); if (!quiet) floatXp(n);
    if (now > before && !quiet) { banner('rank', t('QU.rankUp'), t('QU.ranks')[now], 'main'); sfx('rank', .9); setTimeout(() => sfx('confetti', .55), 300); buzz([30, 60, 30, 60, 80]); }
    renderRank();
  }
  function start(id, quiet) {
    const s = S(), d = BY[id]; if (!d || s.q[id]) return; s.q[id] = { st: 'active', at: Date.now(), step: stepIndex(d) }; if (id !== 'main' && !d.quiet) s.lastSide = id;
    if (!quiet) { banner('new', t('QU.newQ'), t(`Q.${id}.t`), d.cat); sfx('newq', .8); buzz(25); } G.save(); renderBadge();
  }
  function complete(id, quiet) {
    const s = S(), d = BY[id]; if (!d || done(id)) return; s.q[id] = { at: Date.now(), ...s.q[id], st: 'done', step: d.steps.length, doneAt: Date.now() }; if (s.track === id) s.track = 'main'; if (id === 'fetch') s.sniff = 1;
    if (!quiet) { banner('done', t('QU.doneQ'), t(`Q.${id}.t`), d.cat, `+${d.xp} ${t('QU.xp')}`); sfx('done', .9); setTimeout(() => sfx('coin', .5), 650); buzz([40, 50, 90]); if (outside()) G.celebrate(me()); }
    giveXp(d.xp, quiet); G.save(); renderBadge();
  }
  // looks at the state of the game: starts what starts by itself, notices finished steps. quiet: while a save is being loaded
  function evaluate(quiet) {
    const s = S(); if (!s.q.main) start('main', true);
    for (const d of QUESTS) {
      if (!s.q[d.id] && d.auto && d.auto()) { start(d.id, true); if (!quiet && !d.quiet) { G.toast(t('QU.newQ'), t(`Q.${d.id}.t`)); sfx('upd', .5); } }
      const st = s.q[d.id]; if (!st || st.st !== 'active') continue; const i = stepIndex(d);
      if (i >= d.steps.length && d.autoDone) { complete(d.id, quiet); continue; } if (i === st.step) continue;
      const more = i - st.step; st.step = i; if (more > 0) { if (!quiet) { banner('upd', t('QU.updQ'), t(`Q.${d.id}.t`), d.cat, stepText(d, i)); sfx('upd', .8); } giveXp((d.stepXp || 20) * more, quiet); } G.save();
    }
  }
  function stepText(d, i = stepIndex(d)) {
    const st = d.steps[i]; if (!st) return t('QU.done'); if (d.live) return d.live(); let x = t(`Q.${d.id}.s.${st.id}`); if (st.n) x += ` (${st.n().join('/')})`;
    return d.id === 'fire' && st.id === 'chest' ? `${x} · ${COMBO.map(c => t('QS.markShort')[c]).join(' → ')}` : x;
  }
  function targetOf(id) { const d = BY[id]; if (!d || !active(id)) return null; if (d.to) return d.to(); const st = d.steps[stepIndex(d)]; return st && st.to ? st.to() || null : null; }

  /* ================= the things in the world ================= */
  const put = (key, o, [x, z], dy = 0, turn = 0) => { G.placeAt(o, x, z, dy); o.rotation.y = turn; G.world.add(o); W[key] = o; return o; };
  const front = (o, turn, d) => o.position.clone().add(V(Math.sin(turn) * d, 0, Math.cos(turn) * d));
  // something goes into the bag
  function pick(key, item) { S().col[key] = 1; if (item && !G.has(item)) G.add(item); sfx('pickup'); if (W[key]) G.sparkle(W[key].position); refreshWorld(); evaluate(); }
  const find = (id, key, label, on, o) => G.spot({ id: 'q_' + id, label, obj: W[key], pos: W[key].position, r: 2, show: () => !got(key), find: on, ...o });      // find: when it glints, see gfx/fx.js
  let blaze = null, answer = null, pennant = null, lid = null, stack = null, charm = null; const rings = [];
  function build() {
    const D = G.finds, spot = G.spot;
    for (const k of HERBS) {
      put(k, D.herb(k), POS[k], 0, k.length);
      find(k, k, k, () => active('hierbas'), { r: 2.2, look: () => t('QS.herbLook'), take: () => { if (!active('hierbas')) return t('QS.herbEarly'); pick(k, 'herbs'); G.say(null, t('QS.herbTake', { h: t('QS.herbName')[k] })); } });
    }
    POS.cairns.forEach((p, i) => { put('cairn' + i, D.cairn(), p, -.05, i); spot({ id: 'q_cairn' + i, label: 'cairn', obj: W['cairn' + i], pos: W['cairn' + i].position, r: 3, look: () => got('cairn' + i) ? t('QS.cairnLook') : visitCairn(i) }); });
    { const turn = Math.PI - .5, o = put('kiln', D.kiln(), POS.kiln, -.1, turn);
      spot({ id: 'q_kiln', label: 'kiln', obj: o, pos: front(o, turn, 2.9), r: 3.4, look: () => t('QS.kilnLook'), take: () => {
        const coal = active('colours') && !got('charcoal'), steel = active('fire') && F().legend && !G.has('firesteel') && !F().lit2; if (!coal && !steel) return t('QS.kilnNothing');
        if (steel) G.add('firesteel'); if (coal) pick('charcoal', 'pigments'); else { sfx('pickup'); evaluate(); } return t(coal && steel ? 'QS.kilnBoth' : coal ? 'QS.kilnCharcoal' : 'QS.kilnSteel'); } }); }
    { const b = D.beacon(), o = put('beacon', b.root, POS.beacon, -.05); stack = b.wood; blaze = G.fire({ parent: o, y: .4, w: 2, h: 3.4 }); answer = D.light(); answer.position.set(130, 3, -8); G.world.add(answer);
      spot({ id: 'q_beacon', label: 'beacon', obj: o, pos: o.position, r: 3, look: () => t(F().lit2 ? 'QS.beaconDone' : 'QS.beaconLook'), use: { wood: useWood, firesteel: () => lightBeacon(), lantern: () => lightBeacon(true), spyglass: spyBeacon } }); }
    POS.wood.forEach((p, i) => { const k = 'wood' + i; put(k, D.wood(), p, .02, i * 1.3); find(k, k, 'wood', () => active('fire') && F().legend, { show: () => !got(k) && !F().built, look: () => t('items.wood')[1], take: () => { if (!active('fire') || !F().legend) return t('QS.herbEarly'); pick(k, 'wood'); return t('QS.woodTake'); } }); });
    { const n = D.nest(), o = put('nest', n.root, POS.nest); charm = n.charm;
      spot({ id: 'q_nest', label: 'nest', obj: o, pos: o.position, r: 2.4, find: () => active('charm') && !got('charm'), look: () => t(got('charm') ? 'QS.nestEmpty' : 'QS.nestLook'),
        take: () => { if (got('charm')) return t('QS.nestEmpty'); if (!active('charm')) return t('QS.nestLook'); pick('charm', 'charm'); return t('QS.nestTake'); } }); }
    POS.feathers.forEach((p, i) => { const k = 'feather' + i; put(k, D.feather(), p, .04, i * 2); find(k, k, 'feather', () => active('charm'), { show: () => !got(k) && !got('charm'), look: () => t('QS.featherLook'), take: () => { if (!active('charm')) return t('QS.featherLook'); pick(k); return t('QS.featherTake'); } }); });
    POS.cowrieX.forEach((x, i) => { const k = 'cowrie' + i; put(k, D.cowrie(), shorePoint(x), .01, i); find(k, k, 'cowrie', () => true, { r: 1.8, look: () => t('QS.cowrieTake', { n: count(COWRIES) }).split('.')[0] + '.', take: () => { S().col[k] = 1; if (!q('cowries') && BY.cowries.avail()) start('cowries'); pick(k); return t('QS.cowrieTake', { n: count(COWRIES) }); } }); });
    put('murex', D.murex(), shorePoint(POS.murexX), .02, 1); find('murex', 'murex', 'murex', () => active('colours'), { look: () => t('QS.murexLook'), take: () => { if (!active('colours')) return t('QS.murexLook'); pick('murex', 'pigments'); return t('QS.murexTake'); } });
    { const o = put('ochre', D.ochre(), POS.ochre); o.position.y = H(POS.ochre[0] + 1.5, POS.ochre[1]);
      spot({ id: 'q_ochre', label: 'ochre', obj: o, pos: o.position.clone().add(V(2.2, 0, -.2)), r: 2.6, find: () => active('colours') && !got('ochre'), look: () => t('QS.ochreLook'), take: () => { if (got('ochre')) return t('QS.ochreLook'); if (!active('colours')) return t('QS.ochreEarly'); pick('ochre', 'pigments'); return t('QS.ochreTake'); } }); }
    POS.marks.forEach((p, i) => { const k = 'mark' + i, turn = i * .7 - .3, o = put(k, D.mark(i), p, -.05, turn), hot = () => active('fire') && !!F().cove && !got(k);
      spot({ id: 'q_' + k, label: 'mark', obj: o, pos: front(o, turn, 1.4), r: 2.2, find: hot, look: () => { if (hot()) { S().col[k] = 1; sfx('paper', .8); G.sparkle(o.position); evaluate(); } return t('QS.markLook', { m: t('QS.marks')[i], n: MARK_NUM[i] }); } }); });
    { const turn = Math.PI + .25, c = D.chest(), o = put('chest', c.root, POS.chest, 0, turn); lid = c.lid; for (const [thing, dx, dz, r = 0, dy = 0, fire] of D.cove()) { G.placeAt(thing, POS.chest[0] + dx, POS.chest[1] + dz, dy); thing.rotation.y = r; G.world.add(thing); if (fire) G.fire({ parent: thing, on: true, ...fire }); }
      spot({ id: 'q_chest', label: 'smug', obj: o, pos: front(o, turn, 1.5), r: 2.4, find: () => !!F().cove && !F().chest, look: () => t(F().chest ? 'QS.chestDone' : 'QS.chestLook'), take: () => { if (F().chest) return t('QS.chestDone'); if (count(MARKS) < 3) return t('QS.chestEarly'); chestLock(); } }); }
    { const f = D.flag(), o = put('raceflag', f.root, POS.raceflag, 0, -.4); pennant = f.pennant; spot({ id: 'q_flag', label: 'raceflag', obj: o, pos: o.position, r: 2.6, look: () => t('QS.flagLook'), talk: startRace, take: startRace });
      for (const [x, z] of [...POS.cps, POS.finish]) { const m = D.ring(); G.placeAt(m, x, z, 2.75); m.visible = false; G.world.add(m); rings.push(m); } }
    buildMarks();
    // the people of the island take the new things
    const also = (id, uses) => { const s = G.spots.find(x => x.id === id); if (s) s.use = { ...s.use, ...uses }; };
    also('pepa', { herbs: pepaHerbs }); also('bruno', { pigments: brunoPigments }); also('tomeu', { charm: tomeuCharm, hierbas: tomeuHierbas });
    const stone = G.spots.find(s => s.id === 'carve'), look = stone.look; stone.look = () => { if (!q('fire') && F().metTomeu) setTimeout(() => start('fire'), 400); return look(); };
    refreshWorld();
  }
  function refreshWorld() {
    for (const k of [...COWRIES, 'murex']) if (W[k]) W[k].visible = !got(k); for (const k of WOOD) if (W[k]) W[k].visible = !got(k) && !F().built; for (const k of FEATHERS) if (W[k]) W[k].visible = !got(k) && !got('charm');
    if (charm) charm.visible = !got('charm'); if (stack) stack.visible = !!F().built; if (blaze) blaze.on = !!F().lit2; if (lid) lid.rotation.x = F().chest ? -1.9 : 0; G.necklace(!!S().necklace);
  }

  /* ================= marks over people who have something to say ================= */
  const marks = {}, badges = {}, _v = V(0, 0, 0);
  const badge = (sign, cat) => badges[sign + cat] || (badges[sign + cat] = G.canvasTex(128, 160, g => {
    g.shadowColor = 'rgba(0,0,0,.5)'; g.shadowBlur = 10; g.fillStyle = CATCOL[cat]; g.beginPath(); g.arc(64, 64, 46, 0, 7); g.fill(); g.beginPath(); g.moveTo(44, 100); g.lineTo(84, 100); g.lineTo(64, 132); g.closePath(); g.fill();
    g.shadowBlur = 0; g.strokeStyle = '#fff8e4'; g.lineWidth = 6; g.beginPath(); g.arc(64, 64, 46, 0, 7); g.stroke(); g.fillStyle = '#2a1d12'; g.font = 'bold 66px Nunito, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(sign, 64, 68);
  }));
  function buildMarks() {
    for (const id of ['tomeu', 'pepa', 'bruno', 'carve']) { const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: badge('!', 'main'), transparent: true, depthTest: false, fog: false, toneMapped: false })); sp.renderOrder = 10; sp.visible = false; G.world.add(sp); marks[id] = sp; }
  }
  // '?' something can be handed over, '!' something new. The second word is the colour
  function markOf(id) {
    if (id === 'tomeu') { if (!F().metTomeu) return ['!', 'main']; if (active('charm') && G.has('charm')) return ['?', 'villager']; if (active('fire') && !F().legend) return ['!', 'mystery']; }
    let best = null; for (const d of QUESTS) { if (d.giver !== id) continue; if (active(d.id)) { const st = d.steps[stepIndex(d)]; if (st && st.id === 'give') return ['?', d.cat]; } else if (!q(d.id) && d.avail()) best = best || ['!', d.cat]; } return best;
  }
  function updateMarks(tt) {
    const cam = G.camera.position, on = outside() && G.state() !== 'cine';
    for (const id in marks) {
      const sp = marks[id], ms = on && !(G.talking() && G.sheetOpen()) ? markOf(id) : null; if (!ms) { sp.visible = false; continue; }
      if (id === 'carve') { const s = G.spotPos('carve'); _v.copy(s); _v.y = H(s.x, s.z) + 2.7; } else G.npc[id]().root.getWorldPosition(_v);
      const d = _v.distanceTo(cam); sp.visible = d < 75; if (!sp.visible) continue; const s = Math.max(.62, Math.min(2.6, d / 13)); if (id !== 'carve') _v.y += Math.max(2.75, 2.1 + 60 * Math.min(d, 21) * Math.tan(G.camera.fov * Math.PI / 360) / innerHeight + .39 * s);      // always above the name, which stands at 2.1 m and is 26 points high
      sp.material.map = badge(...ms); sp.position.copy(_v); sp.position.y += Math.sin(tt * 2.2 + id.length) * .07; sp.scale.set(.62 * s, .78 * s, 1);
    }
  }

  /* ================= talking and handing over ================= */
  const say = (who, key, vars) => G.say(who, t(key, vars));
  // further things to say to somebody; they stand before the goodbye
  function talk(npc) {
    const o = [], ask = (id, line, who) => { if (!q(id) && BY[id].avail()) o.push({ t: t('DQ.' + line), a: () => { start(id); say(who, `DQ.${line}R`); } }); }, line = (on, key, a) => { if (on) o.push({ t: t('DQ.' + key), a }); };
    if (npc === 'pepa') { ask('hierbas', 'pepaHelp', 'Pepa'); line(active('hierbas') && count(HERBS) >= 4, 'pepaHerbs', pepaHerbs); ask('cowries', 'pepaCowrie', 'Pepa'); line(active('cowries') && count(COWRIES) >= 8, 'pepaCowrieGive', pepaCowries); }
    if (npc === 'bruno') { ask('colours', 'brunoPaint', 'Bruno'); line(active('colours') && pigments() >= 3, 'brunoGive', brunoPigments); ask('fishing', 'brunoFish', 'Bruno'); line(active('fishing') && fishN() >= 3, 'brunoFishDone', () => { G.add('hook'); say('Bruno', 'DQ.brunoFishDoneR'); complete('fishing'); }); }
    if (npc === 'tomeu') { ask('charm', 'tomeuCharm', 'Tomeu'); line(active('charm') && G.has('charm'), 'tomeuCharmGive', tomeuCharm); line(active('fire') && !F().legend, 'tomeuFire', () => { F().legend = 1; say('Tomeu', 'DQ.tomeuFireR'); evaluate(); }); ask('race', 'tomeuRace', 'Tomeu'); line(G.has('hierbas'), 'tomeuHierbas', tomeuHierbas); }
    return o;
  }
  function pepaHerbs() { if (!active('hierbas') || count(HERBS) < 4) return say('Pepa', 'DQ.pepaHelpR'); G.drop('herbs'); G.add('hierbas'); say('Pepa', 'DQ.pepaHerbsR'); complete('hierbas'); }
  function pepaCowries() { S().necklace = 1; say('Pepa', 'DQ.pepaCowrieGiveR'); complete('cowries'); refreshWorld(); }
  function brunoPigments() { if (!active('colours') || pigments() < 3) return say('Bruno', 'DQ.brunoPaintR'); G.drop('pigments'); S().paintedMap = 1; say('Bruno', 'DQ.brunoGiveR'); complete('colours'); G.toast(t('QU.reward'), t('QS.mapGift'), 'assets/icon_chart.webp'); }
  function tomeuCharm() { if (!G.has('charm')) return; G.drop('charm'); G.add('spyglass'); say('Tomeu', 'DQ.tomeuCharmGiveR'); complete('charm'); }
  function tomeuHierbas() { G.drop('hierbas'); if (active('fire')) F().legend = 1; say('Tomeu', 'DQ.tomeuHierbasR'); giveXp(25); evaluate(); }

  /* ================= the beacon ================= */
  const flash = k => { if (answer) answer.material.opacity = k; };
  function useWood() {
    if (F().built) return say(null, 'QS.beaconBuilt'); if (count(WOOD) < 3) return say(null, 'QS.beaconNoWood');
    F().built = 1; G.drop('wood'); sfx('paper', 1, .7); refreshWorld(); evaluate(); say(null, 'QS.beaconBuilt');
  }
  function lightBeacon(lantern) {
    if (F().lit2) return say(null, 'QS.beaconDone'); if (!F().built) return say(null, 'QS.beaconNoWood'); if (lantern) return say(null, 'Q.fire.s.steel');
    F().lit2 = 1; G.drop('firesteel'); refreshWorld(); sfx('sparkle', .8, .7); buzz([20, 40, 20]);
    const b = W.beacon.position, dir = V(-30, 40, -485).sub(b).setY(0).normalize();
    film({ dur: 7, from: b.clone().addScaledVector(dir, -7).add(V(2, 4, 0)), to: b.clone().addScaledVector(dir, -3).add(V(0, 2.2, 0)), look: b.clone().add(V(0, 1.2, 0)), look2: V(120, 4, -14), words: [t('L.beacon'), t('QS.beaconLit')],
      each: k => flash(k > .55 ? Math.max(0, Math.sin((k - .55) / .45 * Math.PI * 5)) * .95 : 0), end: () => { flash(0); evaluate(); say(null, 'QS.beaconAnswer'); } });
  }
  function spyBeacon() {
    if (!F().lit2) return say(null, 'QS.beaconSpyEarly'); if (F().cove) return say(null, 'QS.beaconSpy'); const at = W.beacon.position.clone().add(V(24, 6.4, -2)), cove = V(130, 3, -6);      // past the old tower, which stands between the beacon and the cove
    film({ dur: 6, fov: 18, from: at, to: at, look: cove, words: [t('items.spyglass')[0], t('QS.beaconSpy')], each: k => flash(k > .3 ? Math.max(0, Math.sin(k * 18)) * .9 : 0), end: () => { flash(0); F().cove = 1; G.discover('cove'); refreshWorld(); evaluate(); say(null, 'QS.beaconSpy'); } });
  }
  // three dials with four symbols each
  function chestLock(dials = [0, 0, 0]) {
    const names = t('QS.markShort'), sign = d => `<svg viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${SIGNS[d]}</svg>`;
    G.custom(`<b class="who">${G.cap(t('L.smug'))}</b><p>${t('QS.chestDials')}</p><div class="dials">${dials.map((d, i) => `<button class="dial" data-i="${i}">${sign(d)}</button>`).join('')}</div><button class="cont" id="dialOpen">${t('QU.open')} ›</button>`, el => {
      const label = b => b.setAttribute('aria-label', tRaw('QS.dial', { n: +b.dataset.i + 1, m: names[dials[b.dataset.i]] }));
      el.querySelectorAll('.dial').forEach(b => { label(b); b.onclick = () => { const i = +b.dataset.i; dials[i] = (dials[i] + 1) % 4; b.innerHTML = sign(dials[i]); label(b); sfx('pop', .7, 1 + i * .1); buzz(10); }; });
      el.querySelector('#dialOpen').onclick = () => {
        if (!dials.every((d, i) => d === COMBO[i])) { sfx('fail', .8); buzz(60); return say(null, 'QS.chestLocked'); }
        F().chest = 1; G.add('treasure'); refreshWorld(); sfx('win', 1); setTimeout(() => sfx('coin', .8), 400); buzz([30, 40, 120]); G.sparkle(W.chest.position); G.say(G.cap(t('L.smug')), `${t('QS.chestOpen')}<br><br>${t('Q.fire.end')}`); evaluate(); complete('fire');
      };
    });
  }

  /* ================= lookouts and other short films ================= */
  function visitCairn(i) {
    if (got('cairn' + i)) return; S().col['cairn' + i] = 1; sfx('sparkle', .9); buzz(30); const c = W['cairn' + i].position.clone(), out = V(-30, 0, -485).sub(c).setY(0).normalize(), side = V(out.z, 0, -out.x);
    film({ dur: 5.5, from: c.clone().addScaledVector(out, -5).addScaledVector(side, 3).add(V(0, 3, 0)), to: c.clone().addScaledVector(out, -8).addScaledVector(side, -6).add(V(0, 7, 0)), look: c.clone().add(V(0, 1.5, 0)), look2: c.clone().addScaledVector(out, 80).add(V(0, 8, 0)), words: [t('QS.cairnNames')[i], t('QS.cairnText')[i]], end: () => evaluate() });
    banner('mir', t('QU.mirador'), t('QS.cairnNames')[i], 'explore');
  }
  let shot = null; const _look = V(0, 0, 0);
  function film(o) { G.hideSheet(); G.hush(); G.camera.clearViewOffset(); shot = { t: 0, look2: o.look, ...o, fov0: G.camera.fov }; G.setState('cine'); if (o.words) caption(o.words); }
  // the camera of a film: true while it runs
  function filmCamera(dt) {
    if (!shot) return false; const c = shot; c.t += dt; const k = Math.min(1, c.t / c.dur), e = k * k * (3 - 2 * k);
    G.camera.position.lerpVectors(c.from, c.to, e); const y = H(G.camera.position.x, G.camera.position.z) + .5; if (G.camera.position.y < y) G.camera.position.y = y;
    G.camera.lookAt(_look.lerpVectors(c.look, c.look2, Math.min(1, e * 1.4))); if (c.fov) { G.camera.fov = c.fov0 + (c.fov - c.fov0) * Math.min(1, k * 3); G.camera.updateProjectionMatrix(); }
    if (c.each) c.each(k); if (k >= 1) endFilm(); return true;
  }
  function endFilm(quiet) { const c = shot; if (!c) return; shot = null; hideCaption(); G.setState('play'); G.resize(); G.snapCamera(); if (c.end && !quiet) c.end(); }
  const skip = () => { if (shot && shot.t > 1.2) endFilm(); };      // a tap ends a film early

  /* ================= race ================= */
  function startRace() {
    if (!q('race')) { if (!BY.race.avail()) return say(null, 'QS.flagLook'); start('race'); } if (race) return; race = { t: 0, cp: 0 }; S().track = 'race'; G.hideSheet();
    const m = $('#bigmsg'); m.textContent = tRaw('QU.raceGo'); m.classList.remove('go'); void m.offsetWidth; m.classList.add('go'); sfx('ding', 1); buzz(40); $('#racehud').hidden = false; document.body.classList.add('racing');
  }
  function updateRace(dt, tt) {
    if (!race) return; if (!outside()) return endRace(); if (G.state() === 'play') race.t += dt; const p = me(), T = race.t; $('#raceT').textContent = T.toFixed(1); $('#raceC').textContent = `${race.cp}/${rings.length}`;
    rings.forEach((m, i) => { m.visible = i >= race.cp; if (m.visible) { m.lookAt(G.camera.position.x, m.position.y, G.camera.position.z); m.userData.glow(i === race.cp ? 1 : .3, tt); } });
    const next = rings[race.cp]; if (Math.hypot(next.position.x - p.x, next.position.z - p.z) < 3.4) { race.cp++; sfx('ding', .9, 1 + race.cp * .06); buzz(18); if (race.cp >= rings.length) return finishRace(T); }
    if (T > TOO_LONG) { endRace(); sfx('fail', .8); say('Tomeu', 'QS.raceFail'); }
  }
  function endRace() { race = null; rings.forEach(m => { m.visible = false; }); $('#racehud').hidden = true; document.body.classList.remove('racing'); }
  function finishRace(T) {
    endRace(); const s = S(), m = MEDALS.findIndex(x => T <= x), sec = T.toFixed(1); if (m < 0) { sfx('fail'); return say('Tomeu', 'QS.raceDone', { s: sec, m: t('QS.raceFail') }); }
    if (!s.raceBest || T < s.raceBest) s.raceBest = +sec; s.raceMedal = Math.min(s.raceMedal ?? 9, m); sfx('win'); buzz([30, 40, 30]);
    G.say('Tomeu', `${t('QS.raceDone', { s: sec, m: t('QS.raceMedal', { m: t('QU.medals')[m] }) })}<br><br>${t('Q.race.end')}`); if (!done('race')) complete('race'); else if (m === 0) giveXp(20);
  }

  /* ================= fishing and the dog ================= */
  function onFish() { if (active('fishing')) { S().fishN = (S().fishN || 0) + 1; evaluate(); } }
  function onFetch() { S().fetchN = (S().fetchN || 0) + 1; sfx('pickup', .7, 1.2); buzz(20); evaluate(); G.save(); }
  // once his nose is awake he also finds the things people have asked for
  function scent(p) {
    if (!S().sniff || !outside()) return null;
    const list = [...COWRIES, ...(active('hierbas') ? HERBS : []), ...(active('colours') ? ['murex', 'ochre'] : []), ...(active('charm') && !got('charm') ? count(FEATHERS) < 3 ? FEATHERS : ['nest'] : []), ...(active('fire') && F().legend && !F().built ? WOOD : [])];
    let best = null, bd = 70; for (const k of list) { const o = W[k]; if (!o || got(k)) continue; const d = Math.hypot(o.position.x - p.x, o.position.z - p.z); if (d < bd) { bd = d; best = k; } }
    return best && { pos: W[best].position, gone: () => got(best) || best === 'nest' && got('charm') };
  }
  // where he leads when he searches: the next step of the quest that is being followed
  function goal() { const tr = tracked(), tg = tr === 'main' ? null : targetOf(tr); return tg ? { k: `${tr}:${stepIndex(BY[tr])}`, target: tg } : G.objective(); }

  /* ================= the card at the top ================= */
  const shown = {}; function text(id, v, html) { if (shown[id] === v) return; shown[id] = v; const el = $(id); if (el) { if (html) el.innerHTML = v; else el.textContent = v; } }
  function tracked() { const s = S(); if (outside() && active(s.track)) return s.track; const d = outside() && done('main') && QUESTS.find(x => !x.quiet && active(x.id)); return d ? d.id : 'main'; }      // after the ending whatever is still open
  function second() { const s = S(), tr = tracked(); if (!outside()) return null; if (tr !== 'main' && active('main')) return 'main'; if (s.lastSide && s.lastSide !== tr && active(s.lastSide)) return s.lastSide; const d = QUESTS.find(x => x.id !== tr && x.id !== 'main' && !x.quiet && active(x.id)); return d ? d.id : null; }
  let lastSign = '', calm = 0, rankT = 0; const wake = () => { calm = 0; };
  function hud() {
    const id = tracked(), d = BY[id], p = me(), tg = targetOf(id), dist = tg ? Math.hypot(tg.x - p.x, tg.z - p.z) : 0, st = d.steps[stepIndex(d)], sc = second();
    const sign = id + stepText(d) + sc; if (sign !== lastSign) { lastSign = sign; calm = 0; } $('#trk').parentElement.classList.toggle('slim', calm > 8);      // no news for a while: only one line stays, so the island can be seen
    $('#trk').dataset.cat = d.cat; text('#trkCat', tRaw('QU.cats.' + d.cat)); text('#trkTitle', tRaw(`Q.${id}.t`)); text('#trkStep', stepText(d), true); text('#trkDist', tg && dist > 3 ? `${Math.round(dist)} ${tRaw('U.m')}` : '');
    const bar = $('#trkBar'); bar.hidden = !(st && st.n); if (st && st.n) { const [a, b] = st.n(); bar.firstElementChild.style.width = a / b * 100 + '%'; }
    const el = $('#trk2'); el.hidden = !sc; if (sc) { el.dataset.cat = BY[sc].cat; el.dataset.q = sc; text('#trk2T', tRaw(`Q.${sc}.t`)); text('#trk2S', stepText(BY[sc]), true); }
    return { target: tg, dist };
  }
  const swap = () => { const id = $('#trk2').dataset.q; if (id && active(id)) { S().track = id; sfx('upd', .6); buzz(12); G.save(); hud(); } };
  function renderBadge() { const n = QUESTS.filter(d => active(d.id)).length; text('#qcount', String(n)); $('#qcount').hidden = !n; }
  function renderRank() { const s = S(), r = rankOf(s.xp), lo = RANKS[r], hi = RANKS[r + 1]; text('#rankN', tRaw('QU.ranks')[r]); text('#rankL', String(r + 1)); $('#rankBar').style.width = hi ? (s.xp - lo) / (hi - lo) * 100 + '%' : '100%'; }
  // on phones the rank only comes up for a moment when there is something new
  function showRank() { const el = $('#rankw'); el.classList.add('show'); clearTimeout(rankT); rankT = setTimeout(() => el.classList.remove('show'), 5200); }
  function floatXp(n) { showRank(); const f = document.createElement('span'); f.className = 'xpf'; f.textContent = `+${n} ${tRaw('QU.xp')}`; $('#rankw').appendChild(f); setTimeout(() => f.remove(), 1700); }
  const line = []; let showing = false, onHold = 0;
  function banner(kind, small, big, cat, sub) { line.push({ kind, small, big, cat, sub }); if (line.length > 4) line.shift(); nextBanner(); }
  function nextBanner() {
    if (showing || !line.length) return; clearTimeout(onHold); if (document.body.classList.contains('talking')) { onHold = setTimeout(nextBanner, 300); return; } showing = true;      // not over the face of the one who talks
    const b = line.shift(), el = $('#qbanner'); el.className = 'qb ' + b.kind; el.dataset.cat = b.cat; el.innerHTML = `<small>${b.small}</small><b>${b.big}</b>${b.sub ? `<em>${b.sub}</em>` : ''}`; el.hidden = false; void el.offsetWidth; el.classList.add('in');
    setTimeout(() => { el.classList.remove('in'); setTimeout(() => { el.hidden = true; showing = false; nextBanner(); }, 380); }, b.kind === 'upd' ? 2300 : 3200);
  }
  let capT = 0; function caption([a, b]) { const el = $('#caption'); clearTimeout(capT); el.innerHTML = `<b>${a}</b><span>${b}</span>`; el.hidden = false; void el.offsetWidth; el.classList.add('in'); }
  function hideCaption() { const el = $('#caption'); el.classList.remove('in'); capT = setTimeout(() => { el.hidden = true; }, 400); }

  /* ================= quest log ================= */
  let tab = 'active', open = null;
  const rewardIcon = id => REWARD[id] ? `<img src="assets/icon_${REWARD[id]}.webp" alt="" width="44" height="44">` : '';
  function renderLog() {
    const s = S(), box = $('#qlist'), det = $('#qdetail'), r = rankOf(s.xp), hi = RANKS[r + 1], ranks = t('QU.ranks'); $('#qtabs').querySelectorAll('[data-tab]').forEach(b => { const on = b.dataset.tab === tab; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); });
    $('#qrank').innerHTML = `<div class="rk"><span class="lv">${r + 1}</span><div><b>${ranks[r]}</b><small>${s.xp} ${t('QU.xp')}, ${hi ? `${t('QU.next').toLowerCase()}: ${ranks[r + 1]} (${hi})` : t('QU.maxRank').toLowerCase()}</small><div class="rbar"><i style="width:${hi ? (s.xp - RANKS[r]) / (hi - RANKS[r]) * 100 : 100}%"></i></div></div></div>`;
    if (open && !(tab === 'active' ? active(open) : tab === 'done' && done(open))) open = null; det.hidden = !open; box.hidden = !!open; if (open) return renderDetail(open);
    if (tab === 'journal') { box.innerHTML = `<ul class="jl2">${G.PAGEKEYS.map(k => { const [a, b] = t('pages.' + k); return F()['pg_' + k] ? `<li><b>${a}</b>${b}</li>` : `<li class="miss"><b>${t('missing')}</b>${t('somewhere', { p: a })}</li>`; }).join('')}</ul>`; return; }
    const now = tab === 'active', list = QUESTS.filter(d => now ? active(d.id) : done(d.id)).sort((a, b) => (b.id === 'main') - (a.id === 'main') || (q(b.id).at || 0) - (q(a.id).at || 0));
    box.innerHTML = list.length ? list.map(d => { const i = stepIndex(d); return `<button class="qcard" data-q="${d.id}" data-cat="${d.cat}"><span class="qc-cat">${t('QU.cats.' + d.cat)}${now && tracked() === d.id ? `<i>${t('QU.tracking')}</i>` : ''}</span><b>${t(`Q.${d.id}.t`)}</b><span class="qc-step">${now ? stepText(d) : t(`Q.${d.id}.end`)}</span><span class="qc-prog">${d.steps.map((_, k) => `<i class="${!now || k < i ? 'ok' : k === i ? 'cur' : ''}"></i>`).join('')}</span></button>`; }).join('') : `<p class="empty">${t(now ? 'QU.none' : 'QU.noneDone')}</p>`;
    box.querySelectorAll('[data-q]').forEach(b => { b.onclick = () => { open = b.dataset.q; sfx('paper', .7); renderLog(); $('#qback').focus({ preventScroll: true }); }; });
  }
  function renderDetail(id) {
    const d = BY[id], i = stepIndex(d), det = $('#qdetail'), over = done(id), step = (s, k) => `<li class="${over || k < i ? 'ok' : 'cur'}">${!over && k === i ? stepText(d) : t(`Q.${id}.s.${s.id}`)}</li>`; det.dataset.cat = d.cat;
    det.innerHTML = `<button class="qback" id="qback">‹ ${t('U.back')}</button><span class="qc-cat">${t('QU.cats.' + d.cat)}</span><h3>${t(`Q.${id}.t`)}</h3><p class="qgiver">${t('QU.from')}: ${t(`Q.${id}.g`)}</p><p>${t(`Q.${id}.d`)}</p><h4>${t('QU.steps')}</h4><ol class="qsteps">${d.steps.filter((_, k) => over || k <= i).map(step).join('')}</ol>${!over && i < d.steps.length - 1 ? `<p class="qmore">${t('QU.later')}</p>` : ''}
      <h4>${t('QU.reward')}</h4><p class="qrew"><span class="xpchip">+${d.xp} ${t('QU.xp')}</span>${rewardIcon(id)}</p>${over ? `<p class="qend">${t(`Q.${id}.end`)}</p>` : `<div class="prow"><button class="mb primary" id="qtrack">${t(tracked() === id ? 'QU.tracking' : 'QU.track')}</button><button class="mb glass" id="qmap">${t('QU.showMap')}</button></div>`}`;
    $('#qback').onclick = () => { open = null; renderLog(); const b = $(`#qlist [data-q="${id}"]`); if (b) b.focus({ preventScroll: true }); }; if (over) return;
    $('#qtrack').onclick = () => { S().track = id; G.save(); sfx('upd', .7); renderLog(); }; $('#qmap').onclick = () => { S().track = id; G.save(); G.openScreen('mapscreen'); };
  }
  function openLog(which) { if (which) { tab = which; open = null; } G.openScreen('quests'); }
  function bind() { $('#qtabs').querySelectorAll('[data-tab]').forEach(b => { b.onclick = () => { tab = b.dataset.tab; open = null; sfx('pop', .5); renderLog(); }; }); }

  /* ================= map ================= */
  function mapMarks(cv, g, s, toMap) {
    const edge = () => { g.strokeStyle = 'rgba(20,14,10,.8)'; g.lineWidth = .8 * s; g.stroke(); }, dot = (p, c, r) => { const [a, b] = toMap(cv, p[0], p[1]); g.fillStyle = c; g.beginPath(); g.arc(a, b, r * s, 0, 7); g.fill(); edge(); }, at = k => [W[k].position.x, W[k].position.z];
    if (q('miradors')) POS.cairns.forEach(([x, z], i) => { const [a, b] = toMap(cv, x, z); g.fillStyle = got('cairn' + i) ? '#8f8a80' : '#7fd3c4'; g.beginPath(); g.moveTo(a, b - 4 * s); g.lineTo(a + 3.5 * s, b + 3 * s); g.lineTo(a - 3.5 * s, b + 3 * s); g.closePath(); g.fill(); edge(); });
    if (S().paintedMap) for (const [list, c, r, on] of [[HERBS, '#9be070', 2, !done('hierbas')], [COWRIES, '#ffc0d8', 1.6, true], [WOOD, '#c08a50', 1.8, !F().built], [FEATHERS, '#ffffff', 1.6, !got('charm')]]) if (on) for (const k of list) if (!got(k)) dot(at(k), c, r);
    if (F().cove) dot(POS.chest, F().chest ? '#8f8a80' : '#ffd060', 2.6);
    const tr = tracked(), tg = targetOf(tr); if (tg && outside()) { const [a, b] = toMap(cv, tg.x, tg.z); g.strokeStyle = CATCOL[BY[tr].cat]; g.lineWidth = 2.5 * s; g.beginPath(); g.arc(a, b, 6 * s, 0, 7); g.stroke(); }
  }

  /* ================= every frame ================= */
  let wait = 0;
  function update(dt, tt) {
    calm += dt;
    if ((wait += dt) > .35) { wait = 0; evaluate(); renderBadge(); } updateMarks(tt); updateRace(dt, tt); if (pennant) pennant.rotation.y = Math.sin(tt * 2.2) * .18; if (lid && F().chest) lid.rotation.x += (-1.9 - lid.rotation.x) * Math.min(1, dt * 3);
    // standing at a cairn is enough to take in the view
    if (outside() && G.state() === 'play' && !shot && !race && !G.sheetOpen()) { const p = me(), i = POS.cairns.findIndex(([x, z], k) => !got('cairn' + k) && Math.hypot(x - p.x, z - p.z) < 2.6); if (i >= 0) visitCairn(i); }
  }
  const hint = () => { const tr = tracked(); return tr === 'main' ? null : stepText(BY[tr]); };
  // after a new start or a loaded save
  function reset() { wake(); if (race) endRace(); endFilm(true); line.length = 0; for (const k in shown) delete shown[k]; refreshWorld(); evaluate(true); renderRank(); renderBadge(); }
  const relabel = () => { for (const k in shown) delete shown[k]; renderRank(); renderBadge(); if (!$('#quests').hidden) renderLog(); };
  return { build, bind, update, hud, swap, talk, mapMarks, filmCamera, xp: giveXp, nDone: () => QUESTS.filter(d => d.id !== 'main' && done(d.id)).length, skip, onFish, onFetch, scent, goal, renderLog, openLog, hint, reset, relabel, wake, evaluate, start, complete, startRace, chestLock, visitCairn, get racing() { return !!race; }, get filming() { return !!shot; }, things: W };
}
