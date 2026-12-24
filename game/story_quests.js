// Texts of the quests, English and Spanish, added to TXT.
// {you} and {dog} fill themselves in. Neither language ever gives the player a gender. The dog is always he / él.
import { TXT } from './story.js';

const deep = (a, b) => { for (const k in b) { const v = b[k]; if (v && typeof v === 'object' && !Array.isArray(v) && a[k] && typeof a[k] === 'object' && !Array.isArray(a[k])) deep(a[k], v); else a[k] = v; } return a; };

deep(TXT.en, {
 places: { cove: 'Smugglers’ Cove' },
 QU: {
  quests: 'Quests', active: 'Active', done: 'Completed', journal: 'Journal', track: 'Track quest', tracking: 'Tracking', showMap: 'Show on map',
  reward: 'Reward', newQ: 'New quest', updQ: 'Quest updated', doneQ: 'Quest complete', rankUp: 'New rank', xp: 'XP', steps: 'Steps', from: 'From',
  none: 'No active quests. Talk to people around the coast: a <b>!</b> above someone means they need a hand.', noneDone: 'Nothing finished yet. The island is patient.',
  next: 'Next rank', maxRank: 'Highest rank reached', raceGo: 'Go!', later: 'More steps will show up here.',
  medals: ['Gold', 'Silver', 'Bronze'], fullscreen: 'Full screen', sound: 'Sound', music: 'Music', effects: 'Effects', nature: 'Sea and wind', haptics: 'Vibration',
  cats: { main: 'Main story', villager: 'Villagers', explore: 'Explore', mystery: 'Mystery', challenge: 'Challenge' },
  ranks: ['Deckhand', 'Beachcomber', 'Pathfinder', 'Navigator', 'Cartographer', 'Keeper of the Rock'],
  mirador: 'Lookout found', open: 'Open', credits: 'Sound: CC0 field recordings by SecureSubset, felix.blume (Freesound) and the sfx-kit library. Motion capture: CMU Graphics Lab. Voices: Kokoro-82M, computer voices. 3D engine: three.js.'
 },
 Q: {
  main: { t: 'The Keeper is waiting', g: 'Your grandfather’s chart', d: 'Your grandfather’s last chart ends at Es Vedrà with four words: “The keeper is waiting.” Find a way across the water and finish what he started.',
   s: { meet: 'Talk to Tomeu on the beach', oar: 'Bring Tomeu a spare oar', lantern: 'Bring Tomeu a lit lantern', sail: 'Cross to Es Vedrà with Tomeu', keeper: 'Meet the Keeper in the sea cave' }, end: 'The last chart is complete, and it carries two new names.' },
  pages: { t: 'Grandfather’s journal', g: 'Your grandfather', d: 'Five torn pages of your grandfather’s journal are scattered along the coast. Each one is a memory of the island.', s: { find: 'Find the journal pages' }, end: 'All five pages, back where they belong.' },
  happy: { t: 'Grandfather’s sea chest', g: 'Your grandfather', d: 'By the old shed on the cliff path, right where you and {dog} met, stands your grandfather’s sea chest. It is locked. Somebody on this coast must know who has the key.',
   s: { ask: 'Ask Tomeu or Pepa about the old sea chest', key: 'Take the rusty key from Pepa’s chiringuito', free: 'Open your grandfather’s sea chest by the shed' }, end: 'The chest is open, the note is read, and {dog} has taken charge of the ball.' },
  hierbas: { t: 'Hierbas for Pepa', g: 'Pepa', d: 'Pepa wants to make her grandmother’s hierbas ibicencas, the island’s herb liqueur. She needs four wild herbs from around the coast.',
   s: { herbs: 'Gather wild herbs', give: 'Bring the herbs to Pepa' }, end: 'Pepa pours you the first glass. It tastes of the whole island.' },
  colours: { t: 'Colours of the coast', g: 'Bruno', d: 'Bruno wants to paint Es Vedrà at sunset, but he has run out of paint. The coast can give him three colours, if you know where to look.',
   s: { ochre: 'Scrape red ochre from the quarry wall', murex: 'Find a murex shell on the rocks past the chiringuito', charcoal: 'Take charcoal from the old lime kiln', give: 'Bring the pigments to Bruno' },
   end: 'Bruno paints you a map of the whole coast. Hidden things show up on it now.' },
  charm: { t: 'Tomeu’s lucky charm', g: 'Tomeu', d: 'A seagull stole Tomeu’s carved fish charm right out of his hand. He says it was the gull with the bad attitude. That narrows it down to all of them.',
   s: { feathers: 'Follow the trail of gull feathers', nest: 'Find the gull’s nest on the cliffs', give: 'Give the charm back to Tomeu' }, end: 'Tomeu lends you his old spyglass. “Bring it back. Or don’t. I can see fine.”' },
  miradors: { t: 'The five lookouts', g: 'Grandfather’s journal', d: 'Your grandfather marked five lookouts along the coast with stone cairns. Stand at each one and see the island the way he did.', s: { visit: 'Visit the stone cairns' }, end: 'You have seen the coast from every one of his lookouts.' },
  cowries: { t: 'Eight cowries', g: 'Pepa', d: 'Pepa says sailors wear cowrie shells for luck. Eight cowries make a necklace, and the beaches hide exactly eight.', s: { find: 'Collect cowrie shells on the beaches', give: 'Bring the cowries to Pepa' }, end: 'Pepa strings you a cowrie necklace. You feel luckier already.' },
  fire: { t: 'The watchtower’s fire', g: 'The carved stone', d: 'The tower’s old inscription speaks of a fire that Es Vedrà answers. Maybe it is just a story. Maybe it is a map.',
   s: { legend: 'Ask Tomeu about the old signal fires', wood: 'Gather bundles of dry sabina wood', build: 'Stack the wood in the beacon by the tower', steel: 'Find a fire steel (try the lime kiln)', light: 'Light the beacon', spy: 'Watch for an answer with a spyglass', marks: 'Read the mason’s marks in Sa Pedrera', chest: 'Open the smugglers’ chest in the hidden cove' },
   end: 'Inside the chest: a purse of old coins and a letter in your grandfather’s hand. “If you got this far, the rock already likes you.”' },
  race: { t: 'Faster than Tomeu', g: 'Tomeu', d: 'Tomeu claims that as a boy he ran from Cala d’Hort to the watchtower faster than a hungry goat. Prove you can do better.', s: { start: 'Go to the flag at the west end of the beach', run: 'Race through the rings to the tower' }, end: 'Tomeu goes very quiet about goats.' },
  fishing: { t: 'The fishing contest', g: 'Bruno', d: 'Bruno bets his best brush that you cannot land three fish. Bait comes from the tide pool by the quarry.', s: { catch: 'Catch fish at the water’s edge', give: 'Tell Bruno about your catch' }, end: 'Bruno hands over his brush and a golden hook. “Painting is easier. Fish don’t move. Wait, no, they do.”' },
  fetch: { t: 'Fetch, {dog}!', g: '{dog}', d: 'That leather ball has been waiting in a chest for twenty years. {dog} has been waiting for four minutes, which in his opinion is worse. Tap the paw button to throw it.', s: { play: 'Throw the ball for {dog}' }, end: '{dog}’s nose is wide awake now. Let him search, and he also finds herbs, shells, feathers and firewood.' }
 },
 L: { herb_thyme: 'Wild thyme', herb_fennel: 'Wild fennel', herb_sabina: 'Sabina berries', herb_chamomile: 'Chamomile', cairn: 'Stone cairn', kiln: 'Lime kiln', beacon: 'Old beacon', wood: 'Dry sabina wood',
  nest: 'Gull’s nest', feather: 'Gull feather', cowrie: 'Cowrie shell', murex: 'Murex shell', ochre: 'Red ochre', mark: 'Mason’s mark', smug: 'Smugglers’ chest', raceflag: 'Race flag' },
 items: {
  herbs: ['Wild herbs', 'A fragrant bundle of island herbs, tied with twine.'], hierbas: ['Hierbas ibicencas', 'A bottle of Pepa’s herb liqueur. Sweet, green and strong enough to strip paint.'],
  pigments: ['Pigments', 'Little pots of colour from the coast: red ochre, sea purple, charcoal black.'], charm: ['Carved fish charm', 'Tomeu’s lucky charm, olive wood, a little chewed by a seagull.'],
  spyglass: ['Spyglass', 'Tomeu’s brass spyglass. It makes faraway things near and nearby things blurry.'], firesteel: ['Fire steel', 'A C-shaped striker and a lump of flint. Hit one with the other and make sparks.'],
  wood: ['Sabina wood', 'Bundles of dry sabina branches. They burn hot and smell like a church.'],
  treasure: ['Smugglers’ coins', 'A purse of old silver and one pearl. Your grandfather would have drawn it.'], hook: ['Golden hook', 'Bruno’s golden fishing hook. Fish find it irresistible, or at least shiny.']
 },
 QS: {
  herbLook: 'A wild herb, smelling of sun and resin. Pepa would want this.', herbTake: 'You pick a handful of {h} and add it to your bundle.', herbEarly: 'It smells wonderful. You leave it be for now; maybe someone could use it.',
  herbName: { herb_thyme: 'wild thyme', herb_fennel: 'wild fennel', herb_sabina: 'sabina berries', herb_chamomile: 'chamomile' },
  cairnLook: 'A cairn of flat stones. On top, a slate tile scratched with a compass rose, the same one your grandfather drew on his charts.', cairnNames: ['Turó de Cala d’Hort', 'Sa Talaia', 'Cap des Savinar', 'Mirador de Sa Pedrera', 'Punta de ses Roques'],
  cairnText: ['The whole bay of Cala d’Hort, and Es Vedrà floating on the haze.', 'The highest point of the coast. On a clear day you can see Formentera. Today you can see a goat.', 'Straight down: a great deal of air, then the sea. Your knees file a complaint. {dog} signs it.', 'The old quarry below, cut into steps like a giant’s staircase.', 'Rocks, surf and a cove nobody seems to visit. Interesting.'],
  kilnLook: 'A forn de calç, an old lime kiln. Islanders burned limestone in here for whitewash. The floor is still black with charcoal.',
  kilnCharcoal: 'You scrape a pot of fine black charcoal from the kiln floor.', kilnSteel: 'Wedged between two stones you find a fire steel and a lump of flint. The kiln-burner must have left them.', kilnBoth: 'You take the charcoal and the old fire steel.', kilnNothing: 'Just soot and memories now. {dog} goes in white and comes out grey.',
  beaconLook: 'A ring of blackened stones on the cliff edge, facing Es Vedrà. Somebody lit fires here, long ago.', beaconBuilt: 'You stack the sabina wood into the beacon. It looks ready to say something.', beaconNoWood: 'The beacon needs three bundles of dry wood first.',
  beaconLit: 'Sparks, smoke, then a roar of flame. The beacon blazes against the sky…', beaconAnswer: '…and far out on the water, something answers: a light flashes three times. Too far to see where exactly.', beaconSpy: 'Through the spyglass the light is clear: it comes from a hidden cove behind the headland past Pepa’s chiringuito. A smugglers’ cove!',
  beaconSpyEarly: 'There is nothing to see yet. Light the beacon first.', beaconDone: 'The beacon burns, satisfied.',
  woodTake: 'You tie up a bundle of dry sabina branches. {dog} carries the smallest one, with a great deal of dignity.', nestLook: 'A messy nest of twigs, two speckled eggs and one very shiny carved fish.', nestTake: 'You lift the carved fish out of the nest. Somewhere above, a gull files a formal protest.', nestEmpty: 'Two eggs and a lot of opinions. Leave them be.',
  featherLook: 'A gull feather. The trail goes on along the cliffs.', featherTake: 'A gull feather. The trail heads toward the cliffs by the tower.',
  cowrieTake: 'A cowrie shell, smooth as a pebble. {n} of 8.', murexLook: 'A spiky murex shell. The ancients made royal purple from these.', murexTake: 'You take the murex shell. Bruno can grind its purple from it.',
  ochreLook: 'A seam of rust-red clay in the quarry wall. Painters have dug here for a thousand years.', ochreTake: 'You scrape a pot of red ochre from the wall.', ochreEarly: 'Red clay. Pretty, but what would you do with it?',
  markLook: 'A mason’s mark cut into the block: <b>{m}</b>. A number is scratched beside it: <b>{n}</b>.', marks: ['an anchor', 'a fish', 'a star'], markShort: ['Anchor', 'Fish', 'Star', 'Moon'],
  chestLook: 'An iron-bound sea chest, half buried in the sand. Its lock has three dials with carved symbols.', chestLocked: 'The dials won’t budge in that order. Somewhere there must be a clue.', chestOpen: 'Click, click, clunk. The lid groans open.', chestEarly: 'A sea chest with a three-symbol lock. You have no idea what the combination is. Yet.', chestDone: 'Empty now, except for sand and a faint smell of rum.',
  chestDials: 'Turn the dials, then open.', dial: 'Dial {n}: {m}',
  flagLook: 'A red and gold pennant marking the start of Tomeu’s race. The finish is at the watchtower door.',
  raceDone: 'Time: <b>{s} s</b>. {m}', raceMedal: '{m} medal!', raceFail: 'Over a minute! Try again when your legs stop complaining.',
  mapGift: 'Bruno’s painted map shows hidden things now.'
 },
 DQ: {
  pepaHelp: 'Need a hand with anything?', pepaHelpR: 'Since you ask: my grandmother made hierbas from <b>four wild herbs</b>. Thyme from the hills behind the beach, wild fennel near the quarry, sabina berries up by the tower and chamomile in the meadow. Bring me a bundle and I’ll make you a bottle.',
  pepaHerbs: 'I’ve got your herbs.', pepaHerbsR: 'Look at that! Thyme, fennel, sabina, chamomile… This smells like my grandmother’s kitchen. Here, the first bottle is yours.',
  pepaCowrie: 'Do you need shells?', pepaCowrieR: 'Cowries! Sailors wear them for luck. Find me <b>eight cowries</b> on the beaches and I’ll string you a necklace. They’re small, so look closely where the waves end.',
  pepaCowrieGive: 'Here are eight cowries.', pepaCowrieGiveR: 'Eight perfect cowries. Hold still… there. Now the sea knows you’re one of us.',
  brunoPaint: 'You look worried.', brunoPaintR: 'I want to paint Es Vedrà at sunset and I have run out of colours. Red ochre from this quarry wall, purple from a <b>murex shell</b> past Pepa’s place, and <b>charcoal</b> from the old lime kiln on the path. Bring me those and I’ll paint you something useful.',
  brunoGive: 'I’ve brought your pigments.', brunoGiveR: 'Ochre, purple, black! Give me ten minutes… There. A map of the whole coast, with everything I’ve noticed in thirty years of staring at it.',
  brunoFish: 'Fancy a bet?', brunoFishR: 'Always. I bet my best brush you can’t land <b>three fish</b>. Take mussels from the tide pool for bait and fish wherever the water is deep enough.',
  brunoFishDone: 'I caught three fish.', brunoFishDoneR: 'Three? I owe you a brush. And take this golden hook. My father swore by it, mostly at it.',
  tomeuCharm: 'Why so grumpy?', tomeuCharmR: 'A gull stole my lucky charm, a carved fish, right out of my hand! It flew west along the cliffs, dropping feathers like a guilty thief. If you find it, I’ll lend you my old spyglass.',
  tomeuCharmGive: 'I found your charm.', tomeuCharmGiveR: 'My fish! A bit chewed, but so am I. Here, take my spyglass. You’ll see further than I do these days.',
  tomeuFire: 'What were the old signal fires?', tomeuFireR: 'When pirates came, the tower guards lit a fire on the cliff. My grandmother said that one night, Es Vedrà <i>answered</i> with a light of its own, pointing at a cove where smugglers hid their silver. Nobody believed her. I believed her a little.',
  tomeuRace: 'Race you to the tower?', tomeuRaceR: 'My knees say no. But as a boy I ran from the <b>flag at the west end of the beach</b> to the tower door in under forty seconds. Through every ring, mind. Beat that and I’ll stop telling the story.',
  tomeuHierbas: 'Have some of Pepa’s hierbas.', tomeuHierbasR: 'Pepa’s hierbas! Ahh. That reminds me of the signal fires my grandmother used to talk about… ask me about them, if you have a minute. I have several.'
 }
});

deep(TXT.es, {
 places: { cove: 'Cala de los Contrabandistas' },
 QU: {
  quests: 'Misiones', active: 'Activas', done: 'Completadas', journal: 'Diario', track: 'Seguir misión', tracking: 'Siguiendo', showMap: 'Ver en el mapa',
  reward: 'Recompensa', newQ: 'Nueva misión', updQ: 'Misión actualizada', doneQ: 'Misión completada', rankUp: 'Nuevo rango', xp: 'PX', steps: 'Pasos', from: 'De',
  none: 'No tienes misiones activas. Habla con la gente de la costa: un <b>!</b> sobre alguien significa que necesita ayuda.', noneDone: 'Aún no has terminado ninguna. La isla tiene paciencia.',
  next: 'Siguiente rango', maxRank: 'Has alcanzado el rango más alto', raceGo: '¡Ya!', later: 'Aquí irán apareciendo más pasos.',
  medals: ['Oro', 'Plata', 'Bronce'], fullscreen: 'Pantalla completa', sound: 'Sonido', music: 'Música', effects: 'Efectos', nature: 'Mar y viento', haptics: 'Vibración',
  cats: { main: 'Historia', villager: 'Vecinos', explore: 'Exploración', mystery: 'Misterio', challenge: 'Desafío' },
  ranks: ['Grumete', 'Buscaplayas', 'Guía de sendas', 'Navegante', 'Mano de cartógrafo', 'Guardia de la Roca'],
  mirador: 'Mirador descubierto', open: 'Abrir', credits: 'Sonido: grabaciones CC0 de SecureSubset y felix.blume (Freesound) y la biblioteca sfx-kit. Captura de movimiento: CMU Graphics Lab. Voces: Kokoro-82M, voces sintéticas. Motor 3D: three.js.'
 },
 Q: {
  main: { t: 'El guardián te espera', g: 'La carta de tu abuelo', d: 'La última carta de tu abuelo termina en Es Vedrà con cuatro palabras: «El guardián te espera». Busca la forma de cruzar el agua y termina lo que él empezó.',
   s: { meet: 'Habla con Tomeu en la playa', oar: 'Llévale a Tomeu un remo de repuesto', lantern: 'Llévale a Tomeu un farol encendido', sail: 'Cruza con Tomeu hasta Es Vedrà', keeper: 'Reúnete con el Guardián en la cueva' }, end: 'La última carta está completa y lleva dos nombres nuevos.' },
  pages: { t: 'El diario del abuelo', g: 'Tu abuelo', d: 'Cinco páginas rotas del diario de tu abuelo andan repartidas por la costa. Cada una guarda un recuerdo de la isla.', s: { find: 'Encuentra las páginas del diario' }, end: 'Las cinco páginas, de vuelta en su sitio.' },
  happy: { t: 'El cofre del abuelo', g: 'Tu abuelo', d: 'Junto a la vieja caseta del camino del acantilado, justo donde os encontrasteis {dog} y tú, está el cofre de tu abuelo. Cerrado con llave. Alguien de esta costa sabrá quién la guarda.',
   s: { ask: 'Pregunta a Tomeu o a Pepa por el cofre viejo', key: 'Coge la llave oxidada del chiringuito de Pepa', free: 'Abre el cofre de tu abuelo, junto a la caseta' }, end: 'El cofre está abierto, la nota leída y {dog} se ha hecho cargo de la pelota.' },
  hierbas: { t: 'Hierbas para Pepa', g: 'Pepa', d: 'Pepa quiere hacer las hierbas ibicencas de su abuela, el licor de la isla. Necesita cuatro hierbas silvestres de la costa.',
   s: { herbs: 'Recoge hierbas silvestres', give: 'Llévale las hierbas a Pepa' }, end: 'Pepa te sirve la primera copa. Sabe a toda la isla.' },
  colours: { t: 'Los colores de la costa', g: 'Bruno', d: 'Bruno quiere pintar Es Vedrà al atardecer, pero se ha quedado sin pintura. La costa puede darle tres colores, si sabes dónde buscar.',
   s: { ochre: 'Raspa ocre rojo de la pared de la cantera', murex: 'Busca una caracola de múrex en las rocas, pasado el chiringuito', charcoal: 'Coge carbón del viejo horno de cal', give: 'Llévale los pigmentos a Bruno' },
   end: 'Bruno te pinta un mapa de toda la costa. Ahora aparecen en él cosas escondidas.' },
  charm: { t: 'El amuleto de Tomeu', g: 'Tomeu', d: 'Una gaviota le robó a Tomeu su amuleto, un pez tallado, de la mano. Dice que fue la gaviota con mala actitud. Eso deja a todas como sospechosas.',
   s: { feathers: 'Sigue el rastro de plumas de gaviota', nest: 'Encuentra el nido en los acantilados', give: 'Devuélvele el amuleto a Tomeu' }, end: 'Tomeu te presta su viejo catalejo. «Devuélvemelo. O no. Yo veo perfectamente».' },
  miradors: { t: 'Los cinco miradores', g: 'El diario del abuelo', d: 'Tu abuelo marcó cinco miradores de la costa con montones de piedras. Ponte en cada uno y mira la isla como la miraba él.', s: { visit: 'Visita los montones de piedras' }, end: 'Has visto la costa desde todos sus miradores.' },
  cowries: { t: 'Ocho porcelanas', g: 'Pepa', d: 'Pepa dice que los marineros llevan porcelanas, unas conchas pequeñas, para tener suerte. Con ocho se hace un collar, y en las playas hay exactamente ocho.', s: { find: 'Recoge porcelanas en las playas', give: 'Llévale las porcelanas a Pepa' }, end: 'Pepa te ensarta un collar de porcelanas. Ya notas la suerte.' },
  fire: { t: 'El fuego de la torre', g: 'La piedra tallada', d: 'La vieja inscripción de la torre habla de un fuego al que Es Vedrà responde. Quizá sea solo una historia. Quizá sea un mapa.',
   s: { legend: 'Pregúntale a Tomeu por las viejas hogueras de aviso', wood: 'Reúne haces de leña seca de sabina', build: 'Apila la leña en la almenara, junto a la torre', steel: 'Busca un eslabón para encender fuego (prueba en el horno de cal)', light: 'Enciende la almenara', spy: 'Busca una respuesta con un catalejo', marks: 'Lee las marcas de cantero en Sa Pedrera', chest: 'Abre el cofre de los contrabandistas en la cala escondida' },
   end: 'Dentro del cofre: una bolsa de monedas antiguas y una carta con la letra de tu abuelo. «Si has llegado hasta aquí, la roca ya te tiene cariño».' },
  race: { t: 'Más rápido que Tomeu', g: 'Tomeu', d: 'Tomeu dice que de niño corría de Cala d’Hort a la torre más rápido que una cabra con hambre. Demuéstrale que se puede mejorar.', s: { start: 'Ve a la bandera del extremo oeste de la playa', run: 'Corre por todos los aros hasta la torre' }, end: 'Tomeu deja de hablar de cabras.' },
  fishing: { t: 'El concurso de pesca', g: 'Bruno', d: 'Bruno se apuesta su mejor pincel a que no pescas tres peces. El cebo está en la poza, junto a la cantera.', s: { catch: 'Pesca en la orilla', give: 'Cuéntale a Bruno lo que has pescado' }, end: 'Bruno te da su pincel y un anzuelo dorado. «Pintar es más fácil. Los peces no se mueven. Bueno, sí que se mueven».' },
  fetch: { t: '¡A por ella, {dog}!', g: '{dog}', d: 'Esa pelota de cuero lleva veinte años esperando en un cofre. {dog} lleva esperando cuatro minutos, que según él es peor. Toca el botón de la huella para lanzarla.', s: { play: 'Lánzale la pelota a {dog}' }, end: 'A {dog} se le ha despertado el olfato. Si lo dejas buscar, también encuentra hierbas, conchas, plumas y leña.' }
 },
 L: { herb_thyme: 'el tomillo silvestre', herb_fennel: 'el hinojo silvestre', herb_sabina: 'las bayas de sabina', herb_chamomile: 'la manzanilla', cairn: 'el montón de piedras', kiln: 'el horno de cal', beacon: 'la vieja almenara', wood: 'la leña de sabina',
  nest: 'el nido de gaviota', feather: 'la pluma de gaviota', cowrie: 'la porcelana', murex: 'la caracola de múrex', ochre: 'el ocre rojo', mark: 'la marca de cantero', smug: 'el cofre de los contrabandistas', raceflag: 'la bandera de salida' },
 items: {
  herbs: ['Hierbas silvestres', 'Un ramillete aromático de hierbas de la isla, atado con cordel.'], hierbas: ['Hierbas ibicencas', 'Una botella del licor de hierbas de Pepa. Dulce, verde y capaz de quitar la pintura.'],
  pigments: ['Pigmentos', 'Botes pequeños con los colores de la costa: ocre rojo, púrpura de mar, negro de carbón.'], charm: ['Amuleto de pez', 'El amuleto de Tomeu, de madera de olivo, un poco mordido por una gaviota.'],
  spyglass: ['Catalejo', 'El catalejo de latón de Tomeu. Acerca lo lejano y emborrona lo cercano.'], firesteel: ['Eslabón', 'Un eslabón de acero en forma de C y un pedernal. Golpea uno con el otro y saltan chispas.'],
  wood: ['Leña de sabina', 'Haces de ramas secas de sabina. Arden con fuerza y huelen a iglesia.'],
  treasure: ['Monedas de contrabando', 'Una bolsa de plata antigua y una perla. Tu abuelo la habría dibujado.'], hook: ['Anzuelo dorado', 'El anzuelo dorado de Bruno. A los peces les resulta irresistible, o al menos brillante.']
 },
 QS: {
  herbLook: 'Una hierba silvestre que huele a sol y a resina. A Pepa le encantaría.', herbTake: 'Coges un puñado de {h} para tu ramillete.', herbEarly: 'Huele de maravilla. De momento lo dejas donde está; quizá alguien le encuentre uso.',
  herbName: { herb_thyme: 'tomillo silvestre', herb_fennel: 'hinojo silvestre', herb_sabina: 'bayas de sabina', herb_chamomile: 'manzanilla' },
  cairnLook: 'Un montón de piedras planas. Encima, una losa de pizarra con una rosa de los vientos grabada, la misma que tu abuelo dibujaba en sus cartas.', cairnNames: ['Turó de Cala d’Hort', 'Sa Talaia', 'Cap des Savinar', 'Mirador de Sa Pedrera', 'Punta de ses Roques'],
  cairnText: ['Toda la bahía de Cala d’Hort, y Es Vedrà flotando en la bruma.', 'El punto más alto de la costa. En un día claro se ve Formentera. Hoy se ve una cabra.', 'Justo debajo: muchísimo aire y luego el mar. Tus rodillas presentan una queja. {dog} la firma.', 'La vieja cantera, allá abajo, tallada como una escalera de gigantes.', 'Rocas, oleaje y una cala que nadie parece visitar. Interesante.'],
  kilnLook: 'Un forn de calç, un viejo horno de cal. Aquí se quemaba piedra caliza para encalar las casas. El suelo sigue negro de carbón.',
  kilnCharcoal: 'Raspas un bote de carbón fino del suelo del horno.', kilnSteel: 'Entre dos piedras encuentras un eslabón y un pedernal. Se los debió de dejar el calero.', kilnBoth: 'Coges el carbón y el viejo eslabón.', kilnNothing: 'Ahora solo quedan hollín y recuerdos. {dog} entra blanco y sale gris.',
  beaconLook: 'Un círculo de piedras ennegrecidas al borde del acantilado, mirando a Es Vedrà. Alguien encendía hogueras aquí hace mucho.', beaconBuilt: 'Apilas la leña de sabina en la almenara. Parece lista para decir algo.', beaconNoWood: 'La almenara necesita primero tres haces de leña seca.',
  beaconLit: 'Chispas, humo y luego un rugido de llamas. La almenara arde contra el cielo…', beaconAnswer: '…y a lo lejos, sobre el agua, algo responde: una luz parpadea tres veces. Está demasiado lejos para ver de dónde viene.', beaconSpy: 'Con el catalejo la luz se ve clara: viene de una cala escondida detrás del cabo, pasado el chiringuito de Pepa. ¡Una cala de contrabandistas!',
  beaconSpyEarly: 'Aún no hay nada que ver. Primero enciende la almenara.', beaconDone: 'La almenara arde, satisfecha.',
  woodTake: 'Atas un haz de ramas secas de sabina. {dog} lleva la más pequeña, con muchísima dignidad.', nestLook: 'Un nido revuelto de ramitas, dos huevos moteados y un pez tallado muy brillante.', nestTake: 'Sacas el pez tallado del nido. Allá arriba, una gaviota presenta una protesta formal.', nestEmpty: 'Dos huevos y muchas opiniones. Mejor dejarlos.',
  featherLook: 'Una pluma de gaviota. El rastro sigue por los acantilados.', featherTake: 'Una pluma de gaviota. El rastro va hacia los acantilados de la torre.',
  cowrieTake: 'Una porcelana, lisa como un guijarro. {n} de 8.', murexLook: 'Una caracola de múrex llena de púas. Los antiguos sacaban de ellas el púrpura real.', murexTake: 'Coges la caracola de múrex. Bruno podrá sacarle el púrpura.',
  ochreLook: 'Una veta de arcilla rojiza en la pared de la cantera. Los pintores excavan aquí desde hace mil años.', ochreTake: 'Raspas un bote de ocre rojo de la pared.', ochreEarly: 'Arcilla roja. Bonita, pero ¿qué harías con ella?',
  markLook: 'Una marca de cantero tallada en el bloque: <b>{m}</b>. A su lado hay un número rayado: <b>{n}</b>.', marks: ['un ancla', 'un pez', 'una estrella'], markShort: ['Ancla', 'Pez', 'Estrella', 'Luna'],
  chestLook: 'Un cofre de marinero con herrajes, medio enterrado en la arena. Su cerradura tiene tres ruedas con símbolos tallados.', chestLocked: 'En ese orden las ruedas no ceden. Tiene que haber una pista en algún sitio.', chestOpen: 'Clic, clic, clonc. La tapa se abre con un gemido.', chestEarly: 'Un cofre con una cerradura de tres símbolos. No tienes ni idea de la combinación. Todavía.', chestDone: 'Ahora está vacío, salvo por la arena y un ligero olor a ron.',
  chestDials: 'Gira las ruedas y abre.', dial: 'Rueda {n}: {m}',
  flagLook: 'Un banderín rojo y dorado que marca la salida de la carrera de Tomeu. La meta está en la puerta de la torre.',
  raceDone: 'Tiempo: <b>{s} s</b>. {m}', raceMedal: '¡Medalla de {m}!', raceFail: '¡Más de un minuto! Vuelve a intentarlo cuando tus piernas dejen de quejarse.',
  mapGift: 'El mapa pintado de Bruno ahora muestra cosas escondidas.'
 },
 DQ: {
  pepaHelp: '¿Necesitas ayuda con algo?', pepaHelpR: 'Ya que lo preguntas: mi abuela hacía hierbas con <b>cuatro hierbas silvestres</b>. Tomillo de las colinas de detrás de la playa, hinojo junto a la cantera, bayas de sabina cerca de la torre y manzanilla en el prado. Tráeme un ramillete y te hago una botella.',
  pepaHerbs: 'Te traigo las hierbas.', pepaHerbsR: '¡Mira eso! Tomillo, hinojo, sabina, manzanilla… Huele a la cocina de mi abuela. Toma, la primera botella es tuya.',
  pepaCowrie: '¿Necesitas conchas?', pepaCowrieR: '¡Porcelanas! Los marineros las llevan para tener suerte. Encuéntrame <b>ocho porcelanas</b> en las playas y te hago un collar. Son pequeñas, así que mira bien donde rompen las olas.',
  pepaCowrieGive: 'Aquí tienes ocho porcelanas.', pepaCowrieGiveR: 'Ocho porcelanas perfectas. No te muevas… ya está. Ahora el mar sabe que eres de aquí.',
  brunoPaint: 'Te veo cara de preocupación.', brunoPaintR: 'Quiero pintar Es Vedrà al atardecer y me he quedado sin colores. Ocre rojo de esta pared, púrpura de una <b>caracola de múrex</b> pasado el chiringuito de Pepa y <b>carbón</b> del viejo horno de cal del camino. Tráemelos y te pintaré algo útil.',
  brunoGive: 'Te traigo tus pigmentos.', brunoGiveR: '¡Ocre, púrpura, negro! Dame diez minutos… Ya está. Un mapa de toda la costa, con todo lo que he visto en treinta años mirándola.',
  brunoFish: '¿Una apuesta?', brunoFishR: 'Siempre. Me apuesto mi mejor pincel a que no pescas <b>tres peces</b>. Coge mejillones de la poza como cebo y pesca donde el agua sea profunda.',
  brunoFishDone: 'He pescado tres peces.', brunoFishDoneR: '¿Tres? Te debo un pincel. Y llévate este anzuelo dorado. Mi padre juraba por él, sobre todo cuando no picaban.',
  tomeuCharm: '¿Por qué ese mal humor?', tomeuCharmR: '¡Una gaviota me ha robado el amuleto, un pez tallado, de la mano! Se fue volando hacia el oeste por los acantilados, soltando plumas como un ladrón con mala conciencia. Si lo encuentras, te presto mi viejo catalejo.',
  tomeuCharmGive: 'He encontrado tu amuleto.', tomeuCharmGiveR: '¡Mi pez! Un poco mordido, pero yo también. Toma, llévate mi catalejo. Verás más lejos que yo a estas alturas.',
  tomeuFire: '¿Qué eran las viejas hogueras de aviso?', tomeuFireR: 'Cuando venían piratas, los guardias de la torre encendían un fuego en el acantilado. Mi abuela decía que una noche Es Vedrà <i>respondió</i> con una luz propia, señalando una cala donde los contrabandistas escondían su plata. Nadie la creyó. Yo la creí un poco.',
  tomeuRace: '¿Una carrera hasta la torre?', tomeuRaceR: 'Mis rodillas dicen que no. Pero de niño corría desde la <b>bandera del extremo oeste de la playa</b> hasta la puerta de la torre en menos de cuarenta segundos. Pasando por todos los aros, ojo. Mejora eso y dejaré de contar la historia.',
  tomeuHierbas: 'Toma un poco de las hierbas de Pepa.', tomeuHierbasR: '¡Las hierbas de Pepa! Ahh. Esto me recuerda a las hogueras de aviso de las que hablaba mi abuela… Pregúntame por ellas, si tienes un minuto. Yo tengo varios.'
 }
});
