// The spring in the pine wood: Pepa needs its water, but its vault is blocked. Three things are in the way, and when the last is gone the water comes back.
// How it looks stands in gfx/spring.js. Saved are: col.clog0 to col.clog2 (taken away), f.springRuns (the water runs), the jug in the bag, and the quest itself.
import * as THREE from '../lib/three.js';
import { TXT, deep } from './text.js';
import { makeSpring } from '../gfx/spring.js';
import { WATER } from '../audio.js';
import { SHOTS } from '../gfx/shots.js';
import { CUES } from '../cues.js';

const CLOGS = ['clog0', 'clog1', 'clog2'], NEAR = 24, lap = () => WATER.plop(.1, 2.3);
let sp = null, mouth = null, basin = null, jugAt = null, clogAt = [], filming = false, thirst = false, wait = 0, drops = 0;
const V = (x, y, z) => new THREE.Vector3(x, y, z), at = (a, y, b) => { const [x, z] = sp.out(a, b); return V(x, sp.y + y, z); };

export const spring = {
  quests: ({ G, F, count, done }) => [
    { id: 'spring', cat: 'villager', giver: 'pepa', avail: () => F().metTomeu, xp: 180, stepXp: 25,
      steps: [
        { id: 'clear', ok: () => !!F().springRuns || count(CLOGS) >= 3, n: () => [count(CLOGS), 3], to: () => mouth },
        { id: 'fill', ok: () => G.has('jug') || done('spring'), to: () => jugAt },
        { id: 'give', ok: () => done('spring'), to: () => G.spotPos('pepa') }] }],

  build(api) {
    const { G, t, S, F, got, count, active, pick, film, say, sfx, buzz } = api, spot = G.spot, dry = () => !F().springRuns;
    sp = makeSpring(G.world); mouth = at(0, .5, 1.02); basin = at(.95, .4, 1.6); jugAt = at(-1.15, .5, 1.9);
    SHOTS.spring = { from: at(1.35, 1.4, 3.9).toArray(), to: at(.05, .82, .2).toArray(), fit: [3.6, 2.9], drift: [-.05, 0, .03], soft: .2, w: null };
    clogAt = sp.clogs.map(g => g.getWorldPosition(V(0, 0, 0)));
    spot({ id: 'q_spring', label: 'springhouse', obj: sp.touch.basin, pos: basin, r: 2.6, look: () => { if (!dry()) { thirst = true; return t('QS.springRuns'); } return t(count(CLOGS) ? 'QS.springHalf' : 'QS.springDry'); }, use: { jug: () => { say(null, 'QS.springFull'); } } });
    // what blocks the vault, each with the place at the basin from where one reaches it. The order does not matter; whoever comes before Pepa has asked may tidy up as well
    CLOGS.forEach((k, i) => {
      spot({ id: 'q_' + k, label: 'spring' + k, obj: sp.clogs[i], pos: [at(-1.4, .5, .85), at(-.62, .5, 2.4), at(.34, .5, 2.45)][i], r: 1.8, show: () => !got(k), find: () => active('spring'), look: () => t(`QS.${k}Look`), take: () => {
        pick(k); G.sparkle(clogAt[i]); buzz(20); sfx('pickup', .6, .7); if (count(CLOGS) < 3) return t(`QS.${k}Take`); G.save(); say(null, `QS.${k}Take`, () => G.hideSheet()); } }); });      // after the last one the water comes as soon as the card is laid aside (see update)
    spot({ id: 'q_springjug', label: 'springjug', obj: sp.jug, pos: jugAt, r: 1.8, show: () => !G.has('jug'), find: () => active('spring') && !dry(), look: () => t(dry() ? 'QS.springJugDry' : 'QS.springJugLook'),
      take: () => { if (dry()) return t('QS.springJugDry'); if (api.done('spring')) return t('QS.springJugDone'); pick('jug', 'jug'); WATER.plop(.5); return t('QS.springJugTake'); } });
    spot({ id: 'q_springniche', label: 'springniche', obj: sp.touch.niche, pos: at(1.2, 1.15, .6), r: 1.5, look: () => t('QS.springNiche'), take: () => t('QS.springNicheTake') });
    spot({ id: 'q_springbench', label: 'springbench', obj: sp.touch.bench, pos: at(-2.95, .5, 1.6), r: 1.7, look: () => t('QS.springBench') });
    api.also('pepa', { jug: () => give(api) });
  },

  talk(api, npc, ask, line) {
    if (npc !== 'pepa') return; const { G, F, active } = api;
    ask('spring', F().springRuns ? 'pepaSpringSoon' : 'pepaSpring', 'Pepa'); line(active('spring') && G.has('jug'), 'pepaSpringGive', () => give(api));
  },

  refresh({ G, F, got }) {
    if (!sp) return; CLOGS.forEach((k, i) => { sp.clogs[i].visible = !got(k) && !F().springRuns; }); sp.jug.visible = !G.has('jug'); if (!filming) sp.run(!!F().springRuns);
  },

  update(dt, time, api) {
    if (!sp) return; const { G, me, count } = api, p = me(), out = G.active() === G.world, [a, b] = out ? sp.away(p.x, p.z) : [99, 99], near = Math.min(a, b) < 60;
    if (near) sp.update(dt, filming ? [p.x, p.z - 40] : [p.x, p.z], d => WATER.plop(.55 * Math.max(0, 1 - d / 9)));
    if (a < 20 && !filming && !G.F().springRuns && count(CLOGS) >= 3 && G.state() === 'play' && !G.sheetOpen() && !G.talking()) comes(api);
    if (filming && G.state() === 'play') { filming = false; api.refresh(); }      // the film was broken off
    if (thirst && G.state() === 'play' && !G.sheetOpen() && !G.talking()) { thirst = false; G.duo().drink({ ...sp.drink, lap }); }      // he waits with it until the card is laid aside: the picture of the card shows the vault, not him
    if ((wait -= dt) > 0) return; wait = .2; const on = G.F().springRuns && !filming, k = d => Math.max(0, 1 - d / NEAR) ** 2.4; if (!filming) WATER.setBrook(on ? Math.max(k(a), .62 * k(b)) : 0);
    // as long as it is blocked, a drop falls now and then, and the vault makes it sound large
    if (!on && !filming && a < 7 && (drops -= .2) < 0) { drops = 2.2 + Math.random() * 4; WATER.plop(.22 * (1 - a / 7), 1.5); }
  }
};

function give(api) {
  const { G, active, done, say, complete, start } = api; if (done('spring')) return say('Pepa', 'DQ.pepaSpringDone'); if (!G.has('jug')) return say('Pepa', 'DQ.pepaSpringR'); if (!active('spring')) start('spring', true);
  G.drop('jug'); say('Pepa', 'DQ.pepaSpringGiveR'); complete('spring');
}

// the water comes back: a cough, the first gush, the basin fills, and then it finds its old way down, stone by stone
function comes(api) {
  const { G, t, film, say } = api, A = WATER, W = sp.WAY, S = 9.2, ease = q => q * q * (3 - 2 * q), part = (s, a, b) => Math.min(1, Math.max(0, (s - a) / (b - a))); const tall = G.camera.aspect < 1, A0 = tall ? at(-.05, .78, .25) : at(0, .28, .4), A1 = tall ? at(2.9, -.35, 6) : at(2.75, -.85, 5.3), eye = A0.clone(); let step = 0; filming = true; api.F().springRuns = 1; G.save();      // first the arch and the basin, then along the brook
  sp.set(0, 0); A.gush('cough');
  film({ dur: S, fov: tall ? 64 : 52, from: at(2.3, 1.45, 2.75), to: at(2.7, 2.5, 3), look: eye, look2: eye, words: [t('places.spring'), t('QS.springComes')],
    each(q) { const s = q * S; eye.lerpVectors(A0, A1, ease(part(s, 3.6, 7.2))); const first = part(s, 1.5, 2.1), fill = ease(part(s, 2.0, 4.4)), down = part(s, 4.1, 8.7);
      sp.set(first * W.basin + part(s, 3.9, 4.3) * (W.spout - W.basin) + down ** .9 * (sp.total - W.spout), fill); A.setBrook(.25 * first + .75 * part(s, 2, 5));
      if (step === 0 && s > .7) { step = 1; A.gush('cough'); } if (step === 1 && s > 1.5) { step = 2; A.gush(); G.buzz(40); } if (step === 2 && s > 7.6) { step = 3; A.plop(.5); } },
    end() { filming = false; sp.run(true); sp.wake(); say(null, 'QS.springDrink'); G.duo().drink({ ...sp.drink, lap }); api.refresh(); api.evaluate(); G.save(); } });
}

// what the picture does while Pepa speaks (see cues.js)
Object.assign(CUES, {
  'DQ.pepaSpring': { mood: 'calm', cues: [{ you: 'think' }] },
  'DQ.pepaSpringR': { mood: 'calm', cues: [{ at: ['a whole sea', 'un mar entero'], look: 'away' }, { at: ['But my best', 'Pero mi mejor'], look: 'you' }, { at: ['pine spring', 'fuente del'], shot: 'spring', until: ['For weeks', 'Lleva semanas'] }, { at: ['Go and see', 'Sube a ver'], act: 'point' }, { at: ['a full jug', 'un cántaro'], item: 'jug' }] },
  'DQ.pepaSpringSoon': { mood: 'proud', cues: [{ you: 'greet' }] },
  'DQ.pepaSpringSoonR': { mood: 'merry', cues: [{ face: 'surprise' }, { at: ['a saint', 'de santos'], face: 'squint' }, { at: ['full jug', 'cántaro lleno'], item: 'jug' }, { at: ['My stew', 'Mi guiso'], mood: 'warm' }] },
  'DQ.pepaSpringGive': { mood: 'proud', cues: [{ you: 'offer' }] },
  'DQ.pepaSpringGiveR': { mood: 'merry', cues: [{ give: 'jug' }, { at: ['a branch', 'una rama'], face: 'squint' }, { at: ['Half the coast', 'Media costa'], act: 'laugh' }, { at: ['Now sit', 'Ahora siéntate'], mood: 'warm' }, { at: ['the bone', 'el hueso'], look: 'dog' }, { at: ['the bone', 'el hueso'], dog: 'wag' }] },
  'DQ.pepaSpringDone': { mood: 'merry', cues: [{ act: 'laugh' }] }
});

deep(TXT.en, {
  places: { spring: 'The pine spring' },
  L: { springhouse: 'Pine spring', springclog0: 'Fallen branch', springclog1: 'Fallen stones', springclog2: 'Nest of leaves', springjug: 'Clay jug', springniche: 'Little niche', springbench: 'Stone bench' },
  items: { jug: ['Jug of spring water', 'A clay jug from the pine spring, full to the neck and so cold that it sweats. Pepa’s stew is waiting for it.'] },
  Q: { spring: { t: 'Water for the stew', g: 'Pepa', d: 'Pepa’s best stew needs water from the old spring in the pine wood, up the footpath behind the farm. For weeks nothing has come out of it. Nobody knows why, because everybody was waiting for somebody else to walk up and look.',
    s: { clear: 'Clear whatever is blocking the pine spring', fill: 'Fill the clay jug at the spring', give: 'Bring the spring water to Pepa' }, end: 'The spring runs again and the stew is on the fire. Pepa says the first spoon tasted of being nineteen.' } },
  QS: {
    springDry: 'An old spring house, whitewashed by people who are long gone. The stone lip has been worn hollow by a few hundred years of water. All that comes now is a dark wet line and, every so often, one drop. Something is stuck in the vault.',
    springHalf: 'Deep in the vault it gurgles, like somebody clearing his throat before a speech. There is still something in the way.',
    springRuns: 'It comes cold out of the rock, over the lip, into the basin and off down the wood, stone by stone. The frogs behave as if they had arranged all of it.',
    springFull: 'The jug is full. If you put more in, it only gets your feet wet.',
    clog0Look: 'A dead pine branch, wedged right across the arch. Some storm left it here and never came back for it.', clog0Take: 'You pull. It holds, it holds, and then it does not hold at all. {dog} carries off the best twig before you can thank him for his help.',
    clog1Look: 'Stones from the bank, washed down by the rain and piled up exactly where the water wants to get out. Rain has no manners.', clog1Take: 'You lift the stones out one after the other and build a small, honest heap beside the house. Behind them it smells of wet earth.',
    clog2Look: 'Leaves, needles and moss, packed as tight as a mattress. Something small spent the winter in here and left without paying.', clog2Take: 'You scoop the nest out in armfuls. Nobody is at home. {dog} makes sure of it, twice, and wears some of it on his nose.',
    springComes: 'A cough, a gurgle, and it remembers the way.', springDrink: 'The water is back. {dog} drinks like somebody who dug the spring with his own paws, and you let him believe it.',
    springJugDry: 'A clay jug stands on the rim for whoever comes by. It is empty. So is the basin, so nobody can blame the jug.', springJugLook: 'A clay jug, left on the rim for whoever comes by. The rule up here is simple: fill it, use it, bring it back.',
    springJugTake: 'You hold the jug under the lip until it is full to the neck. It is heavier than it looks, and so cold that your fingers write you a letter about it.', springJugDone: 'The jug is back in its place, waiting for the next thirst. You leave it there.',
    springNiche: 'A candle stub, a shell and a little wooden boat. Somebody asked for a safe crossing here and thought it would help to bring a drawing in three dimensions.', springNicheTake: 'It was not left for you. You put a finger on the little boat, for luck, and leave the rest.',
    springBench: 'A stone bench, polished by generations of people who were only going to sit down for as long as it takes to fill a jug.' },
  DQ: {
    pepaSpring: 'What does your stew still need?', pepaSpringR: 'Water, cariño. Yes, I know, I live next to a whole sea of it. But my best stew only works with water from the <b>pine spring</b>, up the footpath behind the farm. For weeks nothing has come down but a wet line. Go and see what ails it, and bring me a full jug.',
    pepaSpringSoon: 'The pine spring is running again.', pepaSpringSoonR: 'You cleared the pine spring? Just like that, without anybody asking? Cariño, on this island that makes you a saint or a suspect. Bring me a <b>full jug</b> from up there. There’s one on the rim. My stew has been sulking for weeks.',
    pepaSpringGive: 'Here’s your water from the pine spring.', pepaSpringGiveR: 'Look how clear it is! And cold! What was it, a branch? Half the coast has been discussing that spring for a month, and you simply went up and looked. Now sit down. The first bowl is yours, and the bone is for {dog}.',
    pepaSpringDone: 'I have enough water, cariño. What I need now is somebody to eat the stew.' }
});
deep(TXT.es, {
  places: { spring: 'La fuente del pinar' },
  L: { springhouse: 'la fuente del pinar', springclog0: 'la rama caída', springclog1: 'las piedras caídas', springclog2: 'el nido de hojarasca', springjug: 'el cántaro', springniche: 'la hornacina', springbench: 'el banco de piedra' },
  items: { jug: ['Cántaro de agua', 'Un cántaro de barro de la fuente del pinar, lleno hasta el cuello y tan frío que suda. El guiso de Pepa lo está esperando.'] },
  Q: { spring: { t: 'Agua para el guiso', g: 'Pepa', d: 'El mejor guiso de Pepa pide agua de la vieja fuente del pinar, subiendo por el sendero de detrás de la finca. Lleva semanas seca. Nadie sabe por qué, porque todo el mundo esperaba a que subiera otro a mirar.',
    s: { clear: 'Quita lo que atasca la fuente del pinar', fill: 'Llena el cántaro en la fuente', give: 'Llévale el agua a Pepa' }, end: 'La fuente vuelve a correr y el guiso está al fuego. Pepa dice que la primera cucharada le supo a sus diecinueve años.' } },
  QS: {
    springDry: 'Una fuente antigua, encalada por gente que ya no está. El labio de piedra lo han ido gastando unos cuantos siglos de agua. Ahora solo queda una raya oscura y húmeda y, de vez en cuando, una gota. Algo se ha atascado en la bóveda.',
    springHalf: 'Al fondo de la bóveda se oye un gorgoteo, como quien carraspea antes de un discurso. Todavía hay algo que estorba.',
    springRuns: 'Sale fría de la roca, pasa por el labio, cae en la pila y se va monte abajo, de piedra en piedra. Las ranas se comportan como si lo hubieran organizado todo ellas.',
    springFull: 'El cántaro está lleno. Si le echas más, solo conseguirás mojarte los pies.',
    clog0Look: 'Una rama seca de pino, atravesada en el arco. Algún temporal la dejó aquí y no ha vuelto a por ella.', clog0Take: 'Tiras. Aguanta, aguanta, y de pronto ya no aguanta nada. {dog} se lleva la mejor ramita antes de que puedas darle las gracias por la ayuda.',
    clog1Look: 'Piedras del talud que ha arrastrado la lluvia y que han ido a parar justo por donde quiere salir el agua. La lluvia no tiene modales.', clog1Take: 'Sacas las piedras una a una y haces con ellas un montoncito decente al lado de la fuente. Detrás huele a tierra mojada.',
    clog2Look: 'Hojas, pinocha y musgo, apretados como un colchón. Algún bicho pasó aquí el invierno y se marchó sin pagar.', clog2Take: 'Sacas el nido a brazadas. No hay nadie en casa. {dog} lo comprueba dos veces y se queda con un trozo en el hocico.',
    springComes: 'Una tos, un gorgoteo, y se acuerda del camino.', springDrink: 'Ha vuelto el agua. {dog} bebe como quien ha cavado la fuente con sus propias patas, y tú le dejas creérselo.',
    springJugDry: 'Un cántaro de barro, en el borde, para quien pase. Está vacío. La pila también, así que no es culpa del cántaro.', springJugLook: 'Un cántaro de barro, en el borde, para quien pase. Aquí arriba la norma es sencilla: llenar, usar y devolver.',
    springJugTake: 'Pones el cántaro bajo el chorro hasta que se llena hasta el cuello. Pesa más de lo que parece, y está tan frío que tus dedos piensan presentar una queja por escrito.', springJugDone: 'El cántaro ha vuelto a su sitio y espera la próxima sed. Lo dejas donde está.',
    springNiche: 'Un cabo de vela, una concha y un barquito de madera. Alguien pidió aquí una buena travesía y, por si acaso, trajo una maqueta.', springNicheTake: 'Eso no lo dejaron para ti. Le pones un dedo al barquito, para que dé suerte, y no tocas nada más.',
    springBench: 'Un banco de piedra, pulido por generaciones de gente que solo iba a sentarse lo que tarda en llenarse un cántaro.' },
  DQ: {
    pepaSpring: '¿Qué le falta a tu guiso?', pepaSpringR: 'Agua, cariño. Ya lo sé, vivo al lado de un mar entero. Pero mi mejor guiso solo sale con agua de la <b>fuente del pinar</b>, subiendo por el sendero de detrás de la finca. Lleva semanas sin bajar más que una raya húmeda. Sube a ver qué le duele y tráeme un cántaro lleno.',
    pepaSpringSoon: 'La fuente del pinar vuelve a correr.', pepaSpringSoonR: '¿Que has desatascado la fuente? ¿Así, sin que te lo pidiera nadie? Cariño, en esta isla eso es de santos o de sospechosos. Tráeme un <b>cántaro lleno</b> de allí arriba, que hay uno en el borde. Mi guiso lleva semanas de morros.',
    pepaSpringGive: 'Te traigo agua de la fuente del pinar.', pepaSpringGiveR: '¡Mira qué clara! ¡Y qué fría! ¿Qué era, una rama? Media costa lleva un mes debatiendo sobre esa fuente, y tú simplemente has subido a mirar. Ahora siéntate. El primer plato es para ti y el hueso, para {dog}.',
    pepaSpringDone: 'Agua tengo de sobra, cariño. Lo que me hace falta es alguien que se coma el guiso.' }
});
