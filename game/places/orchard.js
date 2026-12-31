// The hidden orchard above the quarry: Tomeu and the grandfather built its water wheel, nobody has turned it since. How it looks stands in gfx/orchard.js.
// What is saved: F.wheelSeen, F.wheelPot (the lost pot hangs in the chain), F.wheelOil, F.donkeyFed, F.wheelTurns (from then on it simply runs), F.slateRead, F.wheelShare. The first three jobs may be done in any order, with or without the quest.
import * as THREE from '../lib/three.js';
import { ENV } from '../gfx/core.js';
import { H, QPOS } from '../gfx/terrain.js';
import { FINDS, makeOrchard } from '../gfx/orchard.js';
import { TXT, deep } from './text.js';

const V = (x, y, z) => new THREE.Vector3(x, y, z); let A = null, begun = false, drip = 0;
const TREE = [8.3, -11.2];      // the orange tree beside the gate, the one whose fruit hangs low

export const orchard = {
  get A() { return A; },
  quests({ G, F, got, posOf }) {
    const at = k => { const p = A.spots[k]; return V(p[0], H(...p), p[1]); }, ready = () => F().wheelTurns;
    return [{ id: 'wheel', cat: 'villager', giver: 'tomeu', avail: () => F().oarGiven || F().door || F().wheelTurns, xp: 220, steps: [
      { id: 'look', ok: () => ready() || F().wheelSeen || F().wheelPot || F().wheelOil || F().donkeyFed, to: () => at('wheel') },
      { id: 'pot', ok: () => ready() || F().wheelPot, to: () => got('pot') ? at('wheel') : posOf('pot') },
      { id: 'oil', ok: () => ready() || F().wheelOil, to: () => got('oil') ? at('wheel') : at('shed') },
      { id: 'feed', ok: () => ready() || F().donkeyFed, to: () => G.has('orange') ? A.donkey.root.position : posOf('orange') },
      { id: 'slate', ok: () => F().slateRead || F().wheelShare, to: () => at('basin') },
      { id: 'pick', ok: () => got('oranges') || F().wheelShare, to: () => posOf('oranges') },
      { id: 'give', ok: () => F().wheelShare, to: () => G.spotPos('tomeu') }] }];
  },
  build(api) {
    const { G, t, F, W, got, pick, put, find, active, evaluate, refresh, sfx, also } = api, say = (who, key, v) => api.say(who, key, v), S = k => t('QS.' + k);
    A = makeOrchard(G.world, G.canvasTex); const world = A.at, D = A.donkey, wants = () => active('wheel') && !F().wheelTurns, O = A.root.position;

    /* the lost pot, the oil in the shed, the orange that hangs low, the basket */
    put('pot', FINDS.pot(), QPOS.pot, .01, 1.1); find('pot', 'pot', 'wheelPot', wants, { look: () => S('potLook'), take: () => { pick('pot', 'pot'); return S('potTake'); } });
    { const o = FINDS.oil(), [x, y, z] = A.jar, [sx, sz] = A.spots.shed; o.position.set(O.x + x, O.y + y, O.z + z); G.world.add(o); W.oil = o; find('oil', 'oil', 'wheelOil', wants, { pos: V(sx, H(sx, sz), sz), r: 2.1, look: () => S('oilLook'), take: () => { pick('oil', 'oil'); return S('oilTake'); } }); }
    { const [x, z] = world(...TREE), o = new THREE.Mesh(new THREE.SphereGeometry(1.15, 8, 6), new THREE.MeshBasicMaterial({ visible: false })); o.position.set(x, H(x, z) + 1.6, z); G.world.add(o); W.orange = o;
      G.spot({ id: 'q_orange', label: 'orangeTree', obj: o, pos: V(x, H(x, z), z), r: 2.4, find: () => wants() && !F().donkeyFed && !G.has('orange'), look: () => S('orangeLook'), take: () => { if (G.has('orange')) return S('orangeEnough'); if (F().donkeyFed) { sfx('pop', .6); return S('orangeEat'); } G.add('orange'); sfx('pickup'); evaluate(); return S('orangeTake'); } }); }
    { const o = FINDS.basket(), [x, y, z] = A.basket; o.position.set(O.x + x, O.y + y, O.z + z); G.world.add(o); W.oranges = o; const p = A.spots.table; G.spot({ id: 'q_oranges', label: 'orangeBasket', obj: o, pos: V(p[0], H(...p), p[1]), r: 2.7, show: () => !got('oranges'), find: () => active('wheel') && !!F().wheelTurns, look: () => S(F().wheelTurns ? 'basketFull' : 'basketEmpty'), take: () => { if (!F().wheelTurns) return S('basketEarly'); pick('oranges', 'oranges'); return S('basketTake'); } }); }

    /* the wheel, the slate, the donkey */
    const usePot = () => { if (!G.has('pot')) return; G.drop('pot'); F().wheelPot = F().wheelSeen = 1; sfx('upd', .5, .8); refresh(); after('potUse'); }, useOil = () => { if (!G.has('oil')) return; G.drop('oil'); F().wheelOil = F().wheelSeen = 1; sfx('bubble', .8, .7); after('oilUse'); };
    const feed = () => { if (F().donkeyFed) return say(null, 'QS.donkeyFull'); G.drop('orange'); F().donkeyFed = 1; D.chewing = 6; sfx('pop', .8, .8); after('donkeyEat'); };
    // what is still missing? When nothing is, the film begins as soon as the card is laid aside (see update)
    const after = key => { const f = F(); evaluate(); G.save(); if (due(f)) return G.say(null, S(key), () => G.hideSheet()); const rest = [!f.wheelPot && 'needPot', !f.wheelOil && 'needOil', !f.donkeyFed && 'needFood'].filter(Boolean); G.say(null, `${S(key)}<br><br>${rest.map(k => S(k)).join(' ')}`); };
    const [wx, wz] = A.spots.wheel, w = new THREE.Mesh(new THREE.CylinderGeometry(1.35, 1.35, 2.4, 10), new THREE.MeshBasicMaterial({ visible: false })); w.position.set(wx, A.base + 2, wz); G.world.add(w); W.wheel = w;
    G.spot({ id: 'q_wheel', label: 'waterWheel', obj: w, pos: V(wx, A.base + 1, wz), r: 3.7, find: () => active('wheel') && !F().wheelSeen, look: () => { const f = F(); if (f.wheelTurns) return S('wheelRuns'); const first = !f.wheelSeen; f.wheelSeen = 1; evaluate(); G.save();
      return (first ? S('wheelLook') + '<br><br>' : '') + S(f.wheelPot && f.wheelOil ? 'wheelReady' : 'wheelNeeds') + ' ' + [!f.wheelPot && (G.has('pot') ? 'havePot' : 'needPot'), !f.wheelOil && (G.has('oil') ? 'haveOil' : 'needOil'), !f.donkeyFed && 'needFood'].filter(Boolean).map(k => S(k)).join(' '); },
      more: () => [G.has('pot') && { t: S('potDo'), a: usePot }, G.has('oil') && { t: S('oilDo'), a: useOil }].filter(Boolean), take: () => S(F().wheelTurns ? 'wheelTakeRuns' : 'wheelTake'), use: { pot: usePot, oil: useOil, orange: () => say(null, 'QS.wheelOrange') } });
    { const [x, z] = A.spots.basin; G.spot({ id: 'q_slate', label: () => F().wheelTurns ? 'slate' : 'dryStone', obj: A.parts.slate, pos: V(x, H(x, z), z), r: 2.1, find: () => active('wheel') && !!F().wheelTurns && !F().slateRead, look: () => { if (!F().wheelTurns) return S('slateDry'); if (!F().slateRead) { F().slateRead = 1; sfx('sparkle', .7); evaluate(); G.save(); return S('slateRead'); } return S('slateAgain'); } }); }
    G.spot({ id: 'q_donkey', label: 'donkey', obj: D.hit, pos: D.root.position, r: 2.5, find: () => active('wheel') && !F().donkeyFed && G.has('orange'), look: () => { A.hold = 7; return S(F().wheelTurns ? 'donkeyWork' : F().donkeyFed ? 'donkeyReady' : 'donkeyLook'); }, more: () => [!F().donkeyFed && G.has('orange') && { t: S('orangeDo'), a: feed }].filter(Boolean), take: () => S('donkeyTake'), use: { orange: feed, oranges: () => { D.chewing = 6; say(null, 'QS.donkeyShare'); } } });
    also('tomeu', { oranges: () => share(api) }); orchard.refresh(api);
  },
  talk(api, npc, ask, line) {
    if (npc !== 'tomeu') return; const { F, G, active } = api; ask('wheel', F().wheelTurns ? 'tomeuWheelLate' : 'tomeuWheel', 'Tomeu');
    line(active('wheel') && G.has('oranges') && F().wheelTurns && !F().wheelShare, 'tomeuOranges', () => share(api));
    line(active('wheel') && !!F().slateRead && !F().slateTold, 'tomeuSlate', () => { F().slateTold = 1; api.say('Tomeu', 'DQ.tomeuSlateR'); });
  },
  refresh({ F, W, got }) {
    if (!A || !W.pot) return; const f = F(); W.pot.visible = !got('pot'); W.oil.visible = !got('oil'); W.oranges.visible = !got('oranges'); W.oranges.userData.full.visible = !!f.wheelTurns; A.show({ pot: f.wheelPot || f.wheelTurns, turns: !!f.wheelTurns && !begun });
  },
  update(dt, tt, api) {
    const { G } = api; A.tick(dt, tt); notice(dt, tt, G); const far = Math.hypot(ENV.you[0] - A.spots.wheel[0], ENV.you[2] - A.spots.wheel[1]);
    // pots that tip over and water that runs, softly, when one stands near
    if (A.turning && A.water > 0 && far < 22 && (drip -= dt) < 0) { drip = .55 + .3 * Math.random(); G.AUDIO.play('bubble', .16 * (1 - far / 22) ** 1.5, .55 + .5 * Math.random()); }
    if (begun && G.state() === 'play') { begun = false; A.water = 60; api.refresh(); }      // the film was broken off
    if (!begun && far < 40 && due(api.F()) && G.state() === 'play' && !G.sheetOpen() && !G.talking()) begin(api);
  }
};

// The dog notices her as she notices him: he looks up at her, the first time with his head on one side, later now and then. His head belongs to gfx/acting.js, which lets it sink back by itself as soon as nobody writes here
let met = 0, eye = 0, side = 0;
function notice(dt, tt, G) {
  const dog = G.dog(), L = dog && dog.life; if (!L || !L.P) return; const p = A.donkey.root.position, q = dog.root.position, x = p.x - q.x, z = p.z - q.z, d = Math.hypot(x, z); if (d > 12) met = 0; if (d > 12 && eye < .01) return;
  let a = Math.atan2(x, z) - dog.root.rotation.y; a = Math.atan2(Math.sin(a), Math.cos(a)); const free = G.state() === 'play' && !G.busy() && !G.duo().stage.on && !(L.eye > 0) && !dog.pose;
  const on = free && d < 5.5 && Math.abs(a) < 2.1 && (met < 5 || Math.sin(tt * .47) > .1); eye += ((on ? 1 : 0) - eye) * Math.min(1, dt * 4); if (eye < .01) return;
  if (on) { side += (Math.max(-1.05, Math.min(1.05, a)) - side) * Math.min(1, dt * 5); const was = met; met += dt; if (was < 1.2 && met >= 1.2 && !L.act) { L.act = 'tilt'; L.t = 0; } } if (free) { L.yaw = side * eye; L.pitch = .16 * eye; L.ear = Math.max(L.ear || 0, .22 * eye); }
}

// all three jobs are done and it has not turned yet
const due = f => !!(f.wheelPot && f.wheelOil && f.donkeyFed && !f.wheelTurns);

// The moment: she puts her shoulder to it, the pots come up, the water runs from stone to stone
function begin(api) {
  const { G, F, film, t, refresh, evaluate, sfx } = api, f = F(), y = A.base, P = (x, h, z) => { const [a, b] = A.at(x, z); return V(a, y + h, b); }, M = (x, h, z) => { const [a, b] = A.mill(x, z); return V(a, y + h, b); };      // P: from the middle of the orchard, M: from the axle, x to the tank
  f.wheelTurns = f.wheelSeen = 1; begun = true; G.save(); A.mode = 'go'; A.water = -1; refresh(); clear(api);
  const run = (from, to, k) => { A.water = from + (to - from) * k; }, tall = G.camera.aspect < 1, her = V(0, 0, 0), axle = P(-5.6, 1.9, -2.6);
  // 1: the camera goes along with her, she stays in the upper half, above the words. 2: from inside her circle on the pots, while she passes behind the wheel. 3: after the water
  const follow = () => { const r = A.donkey.root, a = r.rotation.y, s = tall ? .6 : 0; her.copy(r.position).y += tall ? .75 : .4; her.x += Math.sin(a) * s; her.z += Math.cos(a) * s;      // an upright picture is hardly wider than she is long: there it looks at her shoulder, so that her head stays in
    G.camera.lookAt(her.lerp(axle, tall ? .12 : .3)); };
  const one = { dur: 7, from: P(-.9, 2.1, -7.3), to: tall ? P(-.4, 2, -6.8) : P(-.3, 1.9, -6.2), look: axle, words: [t('QS.film1'), t('QS.film1b')], wordsFor: 4.6, each: follow };
  const two = { dur: 6.5, fov: tall ? 52 : 38, from: M(2.75, 2.9, -1.9), to: M(2.5, 2.6, -1.5), look: M(.95, 1.25, -.1), look2: M(1.15, 1.15, .1), words: [t('QS.film2'), t('QS.film2b')], wordsFor: 3.8, each: k => run(-.6, 3.4, k * k) }, three = { dur: 8.5, from: P(1.6, 4.2, -5.6), to: P(9.8, 5.4, -12.4), look: P(1, .3, 1.8), look2: P(5.8, 0, 0), words: [t('QS.film3'), t('QS.film3b')], each: k => run(3.4, 32, k) };
  one.end = () => { A.cast(2.2, .72); film({ ...two, end: () => film({ ...three, end: () => { A.water = 60; A.mode = 'work'; begun = false; sfx('win', .7); refresh(); evaluate(); G.save(); G.say(null, t('QS.filmEnd')); } }) }); }; A.cast(4.1); film(one);
}
// whoever stands on the platform would be in her way and in the picture: you and the dog wait at the foot of the ramp
function clear({ G }) {
  const p = G.player().root, d = G.dog().root, [wx, wz] = A.spots.wheel; if (Math.hypot(p.position.x - wx, p.position.z - wz) > 4.6) return;
  for (const [o, x, z] of [[p, .1, -8.6], [d, 1.1, -8.3]]) { const [a, b] = A.at(x, z); o.position.set(a, H(a, b), b); o.rotation.y = Math.atan2(wx - a, wz - b); }
}
function share(api) { const { F, G, active, complete, evaluate, say } = api; if (F().wheelShare) return say('Tomeu', 'DQ.tomeuOrangesMore'); if (!active('wheel')) return say('Tomeu', 'DQ.tomeuOrangesEarly'); F().wheelShare = 1; say('Tomeu', 'DQ.tomeuOrangesR'); evaluate(); complete('wheel'); G.save(); }

deep(TXT.en, {
  places: { orchard: 'The hidden orchard' },
  L: { waterWheel: 'Water wheel', wheelPot: 'Clay pot', wheelOil: 'Jar of oil', orangeTree: 'Orange tree', orangeBasket: 'Basket', slate: 'Slate', dryStone: 'Dry basin', donkey: 'Paciència' },
  items: {
    pot: ['Clay pot', 'It belongs in the chain of the water wheel. For twenty years it belonged to a lizard.'], oil: ['Jar of oil', 'Olive oil, last pressing, too old for a salad and just right for an axle.'],
    orange: ['Orange', 'Warm from the sun. You are holding a bribe.'], oranges: ['Basket of oranges', 'From the orchard that gave Cala d’Hort its name. Watered by a donkey, on her terms.']
  },
  Q: { wheel: { t: 'The wheel of Cala d’Hort', g: 'Tomeu', d: 'Behind the old quarry lies an orchard with a water wheel that Tomeu and your grandfather built when both still had good backs. Since your grandfather sailed off, nobody has turned it, and Tomeu carries the water by the bucket.',
    s: { look: 'Have a look at the water wheel in the orchard', pot: 'Hang the lost pot back into the chain. It fell into the quarry', oil: 'Oil the axle. There is a jar in the shed', feed: 'Win Paciència over with an orange', slate: 'Read what the water has uncovered at the platform', pick: 'Fill the basket under the vines', give: 'Bring Tomeu his share of the oranges' },
    end: 'The wheel turns, the tank is full, and Tomeu has given both buckets a holiday.' } },
  QS: {
    wheelLook: 'A big toothed wheel lying flat, a small one standing in the well, and a long beam for somebody with four legs. Your grandfather’s kind of drawing, only in wood.', wheelNeeds: 'It does not move.', wheelReady: 'Everything is in its place.',
    needPot: 'One pot is missing from the chain.', needOil: 'The axle is so dry that it screeches when you look at it.', needFood: 'And the engine stands over there, chewing.', havePot: 'The pot from the quarry would fit into the gap.', haveOil: 'The axle is waiting for that oil.',
    potDo: 'Tie the pot into the chain', oilDo: 'Oil the axle', potUse: 'Two loops, one knot, the way it is done on boats. The chain has all its teeth again.', oilUse: 'The axle drinks the whole jar, and the screeching stops in the middle of a word.',
    wheelTake: 'It took two young men a summer to carry it here. You are one person with a dog.', wheelRuns: 'Pot after pot comes up, bows, empties itself and goes down again for more. You could watch this until supper. {dog} has already started.', wheelTakeRuns: 'It has work to do.', wheelOrange: 'The wheel does not run on fruit. The donkey does.',
    potLook: 'A small clay pot with a groove for a rope. It must have rolled all the way down from the orchard.', potTake: 'You shake out the pot. A lizard leaves without paying the rent. {dog} sees him to the door.',
    oilLook: 'A little green jar with a wooden stopper. On it, in chalk: “AXLE. Not for salad. I mean you, Tomeu.”', oilTake: 'You take the jar. The handwriting is your grandfather’s.',
    orangeLook: 'An orange tree, so full that it has begun to let go. This is the “hort” in Cala d’Hort.', orangeTake: 'You pick the one that comes off by itself. Those are the good ones.', orangeEnough: 'You already have one in your bag. Donkeys can count to one.', orangeEat: 'You eat one on the spot. It runs down to your elbows. {dog} takes care of the elbows.',
    basketEmpty: 'An empty basket under the vines. It looks at the trees, the trees look at it.', basketEarly: 'First the water, then the harvest. You can hear Tomeu say it.', basketFull: 'The basket stands ready, and the trees are generous today.', basketTake: 'You fill the basket. {dog} carries one orange, very gently, and only as far as the gate, where it turns out to be a ball.',
    slateDry: 'A stone basin, dry as a sermon. In the wall above it sits a grey slate, dusty all over. Something may once have been scratched into it.', slateRead: 'The water runs over the slate, and the dust lets go of two lines: “Ferrer · Tomeu. 1668.” Below them a wheel and two pairs of long ears. One of the donkeys wears a hat. You have a feeling it is meant to be Tomeu.', slateAgain: '“Ferrer · Tomeu. 1668.” It can only be read when the water runs. That sounds like your grandfather.',
    donkeyLook: 'Paciència. She was a foal when your grandfather sailed off. She has thought about work ever since, and she is against it.', donkeyReady: 'Paciència licks her lips. She would be ready now. She will not say so twice.', donkeyWork: 'Paciència walks when she likes, rests when she likes, and gets paid in fruit. {dog} is taking notes.', donkeyTake: 'You could carry her for about as long as she could carry a tune.',
    orangeDo: 'Offer her the orange', donkeyEat: 'She sniffs it, looks at you, looks at the wheel, and sees through the whole plan. Then she eats it, peel and all.', donkeyFull: 'She has eaten. Now she would like to be asked nicely.', donkeyShare: 'One for her. It is gone before you have finished deciding which.',
    film1: 'Paciència leans into it.', film1b: 'For twenty years nobody has asked her properly.', film2: 'A drop. A pot. Then all of them.', film2b: 'The well gives back what it has saved.', film3: 'And the water finds its old way.', film3b: 'Basin, channel, tank, beds. Not one leak. They really could build.',
    filmEnd: 'The earth drinks, turns dark and smells of rain. Behind you Paciència goes round as if she had never done anything else. At the platform the water is running over an old slate.'
  },
  DQ: {
    tomeuWheel: 'What is up there, behind the old quarry?', tomeuWheelR: 'The orchard! That’s the “hort” in Cala d’Hort, or did you think it was named after me? Your grandfather and I built a water wheel there, one whole summer. He drew, I carried. Since he sailed off it hasn’t turned once. I bring the trees two buckets a day, and my back sends its regards. A pot fell into the quarry, the axle screams, and Paciència, that’s the donkey, goes nowhere without an orange. Have a look, would you?',
    tomeuWheelLate: 'I got the old water wheel going.', tomeuWheelLateR: 'You what? The wheel, up in the orchard? The one your grandfather and I built? I’ve been carrying buckets up there for twenty years! Is it wet at the platform? Then go and see what it says on the slate. And I wouldn’t say no to a few oranges.',
    tomeuSlate: 'I read the slate.', tomeuSlateR: 'He scratched that in at night so I’d find it in the morning. I told him a hundred times: the one with the hat is him.', tomeuOranges: 'These are from your orchard.', tomeuOrangesR: 'Would you look at that. They smell the way they did when I still had knees. Half for me, half for you, that was the deal with your grandfather, too. He always counted. I always let him. Keep the basket, {you}. From today the buckets are on holiday, and so am I.',
    tomeuOrangesMore: 'You’ll have me round as an orange. Keep them, they’re yours.', tomeuOrangesEarly: 'Oranges? From up there? So somebody has turned the wheel. Sit down and tell me.'
  }
});
// the donkey is Paciència in English, like all names of the island. In Spanish she is Paciencia: there her name is a word, and Tomeu says it aloud (sources/voice/lines.mjs)
deep(TXT.es, {
  places: { orchard: 'El huerto escondido' },
  L: { waterWheel: 'la noria', wheelPot: 'el cangilón', wheelOil: 'la aceitera', orangeTree: 'el naranjo', orangeBasket: 'la cesta', slate: 'la pizarra', dryStone: 'la pila seca', donkey: 'Paciencia' },
  items: {
    pot: ['Cangilón', 'Su sitio está en la cadena de la noria. Durante veinte años fue el de una lagartija.'], oil: ['Aceitera', 'Aceite de oliva de cuando Matusalén era mozo. Para ensalada, ni hablar; para un eje, perfecto.'],
    orange: ['Naranja', 'Aún guarda el calor del sol. Técnicamente, es un soborno.'], oranges: ['Cesta de naranjas', 'Del huerto que le puso nombre a Cala d’Hort. Regadas por una burra, con condiciones.']
  },
  Q: { wheel: { t: 'La noria de Cala d’Hort', g: 'Tomeu', d: 'Detrás de la vieja cantera hay un huerto con una noria que Tomeu y tu abuelo levantaron cuando a los dos aún les respondía la espalda. Desde que tu abuelo se hizo a la mar no la ha movido nadie, y Tomeu sube el agua a cubos.',
    s: { look: 'Echa un vistazo a la noria del huerto', pot: 'Devuelve a la cadena el cangilón perdido. Se cayó a la cantera', oil: 'Engrasa el eje. En la caseta hay una aceitera', feed: 'Convence a Paciencia con una naranja', slate: 'Lee lo que el agua ha destapado al pie de la noria', pick: 'Llena la cesta bajo la parra', give: 'Llévale a Tomeu su parte de las naranjas' },
    end: 'La noria gira, la alberca está llena y Tomeu les ha dado vacaciones a los dos cubos.' } },
  QS: {
    wheelLook: 'Una rueda dentada grande, tumbada; otra pequeña, de pie en el pozo; y un palo largo para alguien con cuatro patas. Parece un dibujo de tu abuelo, pero en madera.', wheelNeeds: 'No se mueve.', wheelReady: 'Ya está todo en su sitio.',
    needPot: 'En la cadena falta un cangilón.', needOil: 'El eje está tan seco que chirría solo con mirarlo.', needFood: 'Y el motor está ahí al lado, masticando.', havePot: 'El cangilón de la cantera encajaría en el hueco.', haveOil: 'El eje está esperando ese aceite.',
    potDo: 'Atar el cangilón a la cadena', oilDo: 'Engrasar el eje', potUse: 'Dos vueltas y un nudo, como se hace en las barcas. A la cadena ya no le falta ni un diente.', oilUse: 'El eje se bebe la aceitera entera y el chirrido se calla a media palabra.',
    wheelTake: 'A dos mozos les costó un verano subirla hasta aquí. Tú tienes dos brazos y un perro.', wheelRuns: 'Los cangilones suben uno tras otro, hacen una reverencia, se vacían y bajan a por más. Podrías mirarlo hasta la hora de cenar. {dog} ya ha empezado.', wheelTakeRuns: 'Está trabajando. No molestes.', wheelOrange: 'La noria no funciona con fruta. La burra, sí.',
    potLook: 'Un cangilón de barro con una ranura para la cuerda. Habrá bajado rodando desde el huerto.', potTake: 'Sacudes el cangilón. Una lagartija se marcha sin pagar el alquiler. {dog} la acompaña a la puerta.',
    oilLook: 'Una aceitera verde con tapón de madera. Alguien ha escrito con tiza: «EJE. Para ensalada, no. Va por ti, Tomeu».', oilTake: 'Coges la aceitera. La letra es de tu abuelo.',
    orangeLook: 'Un naranjo tan cargado que ha empezado a soltar lastre. De aquí viene el «Hort» de Cala d’Hort.', orangeTake: 'Coges la que se suelta sola. Esas son las buenas.', orangeEnough: 'Ya llevas una. Las burras saben contar hasta uno.', orangeEat: 'Te comes una allí mismo. El zumo te llega hasta los codos. De los codos se encarga {dog}.',
    basketEmpty: 'Una cesta vacía bajo la parra. Ella mira a los árboles y los árboles la miran a ella.', basketEarly: 'Primero se riega y luego se recoge. Casi oyes a Tomeu decirlo.', basketFull: 'La cesta está lista y los árboles hoy están generosos.', basketTake: 'Llenas la cesta. {dog} lleva una naranja con muchísimo cuidado, pero solo hasta la entrada, donde resulta que era una pelota.',
    slateDry: 'Una pila de piedra, más seca que un sermón. En el muro, encima, hay una pizarra gris cubierta de polvo. Puede que alguien grabara algo en ella hace tiempo.', slateRead: 'El agua corre por la pizarra y el polvo suelta lo que guardaba: «Ferrer · Tomeu. 1668». Debajo, una noria y dos pares de orejas largas. Uno de los burros lleva sombrero. Sospechas que es Tomeu.', slateAgain: '«Ferrer · Tomeu. 1668». Solo se lee cuando corre el agua. Muy propio de tu abuelo.',
    donkeyLook: 'Paciencia. Era una pollina cuando tu abuelo se hizo a la mar. Desde entonces ha meditado mucho sobre el trabajo y está en contra.', donkeyReady: 'Paciencia se relame. Ahora sí estaría dispuesta. No piensa repetirlo.', donkeyWork: 'Paciencia anda cuando quiere, descansa cuando quiere y cobra en fruta. {dog} toma nota.', donkeyTake: 'A cuestas no la llevas ni tú ni nadie.',
    orangeDo: 'Ofrecerle la naranja', donkeyEat: 'La huele, te mira, mira la noria y cala el plan entero. Luego se la come, con piel y todo.', donkeyFull: 'Ya ha comido. Ahora le gustaría que se lo pidieran por favor.', donkeyShare: 'Una para ella. Desaparece antes de que termines de elegir cuál.',
    film1: 'Paciencia arrima el hombro.', film1b: 'En veinte años nadie se lo había pedido como es debido.', film2: 'Una gota. Un cangilón. Y luego, todos.', film2b: 'El pozo devuelve lo que tenía ahorrado.', film3: 'Y el agua encuentra su camino de siempre.', film3b: 'Pila, acequia, alberca, bancales. Ni una fuga. Construir, sabían.',
    filmEnd: 'La tierra bebe, se oscurece y huele a lluvia. A tu espalda, Paciencia da vueltas como si no hubiera hecho otra cosa en su vida. Al pie de la noria, el agua corre sobre una vieja pizarra.'
  },
  DQ: {
    tomeuWheel: '¿Qué hay ahí arriba, detrás de la cantera?', tomeuWheelR: '¡El huerto! El «Hort» de Cala d’Hort. ¿O creías que la cala se llama así por mí? Tu abuelo y yo levantamos allí una noria, un verano entero. Él dibujaba y yo cargaba. Desde que se fue no ha dado ni una vuelta. Les subo a los árboles dos cubos al día, y mi espalda te manda saludos. Un cangilón se cayó a la cantera, el eje chilla y Paciencia, que es la burra, no da un paso sin una naranja. ¿Le echas un vistazo?',
    tomeuWheelLate: 'He puesto en marcha la vieja noria.', tomeuWheelLateR: '¿Que has hecho qué? ¿La noria del huerto? ¿La que hicimos tu abuelo y yo? ¡Pero si llevo veinte años subiendo cubos! ¿Corre el agua al pie de la noria? Pues ve a ver qué pone en la pizarra. Y a unas naranjas tampoco les haría ascos.',
    tomeuSlate: 'He leído la pizarra.', tomeuSlateR: 'Lo grabó de noche para que yo lo encontrara por la mañana. Se lo dije cien veces: el del sombrero es él.', tomeuOranges: 'Son de vuestro huerto.', tomeuOrangesR: 'Pero mira esto. Huelen como cuando yo todavía tenía rodillas. La mitad para mí y la mitad para ti: ese era también el trato con tu abuelo. Él siempre las contaba. Yo siempre le dejaba. Quédate la cesta, {you}. Desde hoy los cubos están de vacaciones, y yo también.',
    tomeuOrangesMore: 'Me vas a poner redondo como una naranja. Quédatelas, son tuyas.', tomeuOrangesEarly: '¿Naranjas? ¿De ahí arriba? Entonces alguien ha movido la noria. Siéntate y cuéntamelo.'
  }
});
