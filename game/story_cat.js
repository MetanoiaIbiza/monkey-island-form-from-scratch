// The words of Bagheera, the black cat (friend.js). {cat} fills itself in like {you} and {dog}; the name can be changed on the sheet "You and your friends".
// Bagheera is never "he" or "she" (Spanish: no word that shows it either): the name is used instead. The dog is always "he".
// duo.cat1: lines said only once in a game, when and where stands in LINES of friend.js; two: scenes with the dog. duo.catHigh: what lies on the high places, see HIGH in friend.js
import { TXT, deep } from './places/text.js';

const how = (L, title, text) => L.U.how.map((h, i) => i === 4 ? [title, text] : h);      // the page about the dog becomes the page about both

deep(TXT.en, {
  L: { bagheera: '{cat}' },
  U: { tagline: 'A sun-baked adventure on ten legs. Ibiza, 1712',
    how: how(TXT.en, 'Your friends', 'Tap the paw button to pet {dog} or to let him search for what you are missing. Once you have found a ball, you can throw it for him. Tap the name of {cat} in the same menu for more: stroking and exploring. {cat} also knows the high places where no dog can go. To stroke {cat}, a tap on the fur is enough. On a keyboard, press <b>F</b>.') },
  endCat: '{cat} sits in the bow and looks ahead. Somebody has to know the way.', endAllCat: 'And right at the top there is a third one, small and black, looking the other way.',
  duo: {
    title: 'You and your friends', menu: 'You and your friends', paw: 'Your friends', cat: 'Your cat’s name', catPh: 'A name your cat can ignore',
    view: '{you}, {dog} and {cat}, live on the beach', endAlt: '{you} crouching beside {dog} on the beach, {cat} close by, Es Vedrà behind them',
    catMenu: '{cat}', dogMenu: '{dog}', catPet: 'Stroke', catExplore: 'Explore',
    catFirst: 'Something black steps out of the grass, sits down and looks past you. {cat} has decided to come along.',
    catBack: '{cat} steps out of the grass as if no time at all had passed. Questions about that are not answered.',
    catLines: [
      '{cat} allows it. For now.',
      '{cat} lifts the chin by one finger. That is where you may continue.',
      'A purr as deep as a mill. {cat} looks away, so that nobody connects the two.',
      '{cat} leans into your hand and then checks whether anyone saw it.',
      'You stop. {cat} gives you the look of a customs officer. You carry on.',
      '{cat} closes both eyes. The sea, the rock and the treasure can wait.',
      'Warm from the sun and smooth as a wet pebble. {cat} is aware of it.',
      '{cat} turns round once, so that you can do the other side as well.',
      'The tail of {cat} says that is enough. The purring says five more minutes.',
      '{dog} counts along. {cat} is at eleven strokes, he is at nine.'
    ],
    catDog: '{dog} pushes his head under your other hand. {cat} was here first and says so with one ear.',
    catCalled: ['{cat} has heard you. {cat} is thinking about it.', 'You call. {cat} comes, but only because the way happens to lead past you.', 'One ear turns. Then, after a decent pause, comes the rest of {cat}.'],
    catGo: ['{cat} looks past you and sets off. Following is permitted.', '{cat} knows something. And is not going to say so, of course.', 'Tail up like a mast: {cat} is in charge now.'],
    catUp: ['{cat} has noticed something up there. {dog} only sees a wall.', '{cat} looks up. Whatever is high belongs to {cat}.', 'This one is too high for noses. {cat} goes alone.'],
    catWait: ['{cat} waits, and lets you know how long.', '{cat} looks back. Two legs only. It must be hard.', '{cat} sits down until you have finished being slow.'],
    catFound: ['{cat} sits down beside it and washes a paw. No further questions.', 'There. {cat} has known since this morning.', '{cat} looks at it, at you, at it. It does not get any clearer.'],
    catNone: ['{cat} sits down and starts to wash. Nothing around here is worth getting up for.', '{cat} knows every stone here. Twice.'],
    catHigh: {
      kiln: '{cat} looks down into the old lime kiln and pushes a pebble over the rim. It takes a while. {cat} is satisfied.',
      cairn1: 'On top of the cairn lies an empty snail shell. {cat} sits down on it. Found and filed.',
      cairn2: 'From the top of the cairn {cat} can see the whole coast, and you in it, rather small.',
      cairn3: 'Between the top stones somebody lost a button, long ago. {cat} leaves it there. {cat} has no coat to go with it.',
      cairn4: 'Up here the wind smells of fish from three villages. {cat} sorts it by quality.',
      church: 'On the churchyard wall the stone is still warm from yesterday. {cat} shows you the place as if it were for sale.',
      farm: 'Half a swallow’s nest from last year sticks to the farmhouse roof. {cat} studies it with purely scientific interest.',
      hut: 'On the roof of the hut somebody is drying a fish. {cat} looks out to sea. Nobody has seen anything.',
      quarry: 'Into the top of the block a mason has cut his mark. {cat} sits down in the middle of it. Now it is countersigned.'
    },
    catGift: {
      feather: ['{cat} lays a gull’s feather at your feet. The gull does not know about it yet.', 'Another feather. {cat} thinks you could do with wings.'],
      shell: ['A shell. {cat} has carried it all the way and not bitten it once. That is affection.', 'Another shell. {cat} seems to be moving the beach, one piece at a time.'],
      cork: ['A cork. {cat} has looked into the matter: the bottle was empty.', 'Another cork. Somewhere on this island somebody is having a better day.'],
      lizard: ['A lizard, alive and very surprised. {cat} had planned this part differently.']
    },
    cat1: {
      cat0: 'Safrà and {cat} look at each other for a long time. Then both of them look at the fish. Business comes first.',
      cat1: 'Boira blinks at {cat}. {cat} blinks back. For cats that was a long conversation.',
      cat2: 'Pirata stretches until he is twice as big. {cat} yawns. One nil.',
      goat: 'The goat lowers its horns. {cat} sits down in front of it and washes an ear. The goat has not practised for this.',
      landed: 'The whole way across {cat} sat in the bow and steered with both ears. Tomeu will get the credit.',
      dark: 'It is pitch dark. Two amber lights look at you from the rock. {dog} very much hopes that this is {cat}.',
      lizard: '{cat} has been chasing lizards all summer. Now {cat} sits up very straight and hopes that word has not got round.',
      ruins: 'Walls two thousand years old, and still warm. {cat} takes the one with the best view. The owners raise no objection.',
      spring: 'Under all these pines there is exactly one patch of sun. {cat} is already sitting in it.',
      orchard: 'Orange trees, warm stones, and nobody has asked {cat} for an opinion yet. The opinion is: this stays.',
      bar: 'Pepa’s chiringuito smells of fish. {cat} suddenly has plenty of time.',
      village: '{cat} walks down the middle of the lane. In this village people step aside.',
      tower: 'The tower was built to see pirates coming. {cat} looks out, sees {dog} and considers that alarming enough.',
      path: 'It is a long way down here. {cat} walks along the edge. Somebody has to show {dog} where it is.',
      quarry: 'So many blocks of stone. {cat} tests them one after the other. All of them turn out to be chairs.',
      cove: 'Ropes, barrels, a sea chest. {cat} inspects the smugglers’ cove and finds it adequately furnished.',
      swim: '{cat} has waited on the shore and is dry down to the last hair. You are not. There is no comment.',
      roof: 'You have climbed all the way up. {cat} is already there, washing a paw. It is better not to ask.',
      wall: 'A wall. {cat} takes the upper floor.',
      storm: 'Thunder. {cat} sits down very close to {dog}. Officially, to calm him.',
      rain: 'Rain. {cat} looks at every single drop as if it had come without knocking.',
      night: 'Night falls, and the eyes of {cat} light up. Somebody has to work the night shift.',
      sail: 'Tomeu counts: you, {dog}, {cat}. “Whiskers on board bring luck,” he says, and clears the bow. {cat} has never doubted it.',
      chart: 'The chart is finished. {cat} has slept on it once, right on top of Es Vedrà. The rock is still warm.',
      two: {
        noses: '{dog} and {cat} greet each other, noses first. Both of them will deny it.',
        place: '{cat} lies down exactly where {dog} was a moment ago. The place is warm. {dog} suspects nothing.',
        ball: '{dog} brings his ball to {cat}. {cat} looks at it the way one looks at a bill.',
        sleep: '{cat} lies down against {dog}, purely for the warmth. He does not dare to move a single paw now.',
        tail: 'The tail of {dog} moved. {cat} had warned it twice.'
      }
    }
  }
});

deep(TXT.es, {
  L: { bagheera: '{cat}' },
  U: { tagline: 'Sol, salitre y diez patas. Ibiza, 1712',
    how: how(TXT.es, 'Tus amigos', 'Toca el botón de la huella para acariciar a {dog} o para que busque lo que te falta. Cuando encuentres una pelota, podrás lanzársela. Toca el nombre de {cat} en ese mismo menú y tendrás más: acariciar y explorar. {cat} conoce además los sitios altos adonde no llega ningún perro. Para acariciar a {cat} basta con tocar su pelaje. Con teclado, pulsa <b>F</b>.') },
  endCat: '{cat} va en la proa y mira hacia delante. Alguien tiene que saberse el camino.', endAllCat: 'Y arriba del todo hay una tercera, pequeña y negra, que mira hacia otro lado.',
  duo: {
    title: 'Tú y tus amigos', menu: 'Tú y tus amigos', paw: 'Tus amigos', cat: 'El nombre de tu felino', catPh: '¿A qué nombre no responde?',
    view: '{you}, {dog} y {cat}, en directo en la playa', endAlt: '{you} y {dog} en la playa, muy juntos, con {cat} al lado y Es Vedrà al fondo',
    catMenu: '{cat}', dogMenu: '{dog}', catPet: 'Acariciar', catExplore: 'Explorar',
    catFirst: 'Una sombra negra sale de entre la hierba, se sienta y mira hacia otra parte, como si no estuvieras. {cat} ha decidido acompañarte.',
    catBack: '{cat} sale de entre la hierba como si nunca se hubiera ido. No se admiten preguntas al respecto.',
    catLines: [
      '{cat} lo consiente. De momento.',
      '{cat} levanta la barbilla un dedo. Es ahí donde puedes seguir.',
      'Un ronroneo hondo, como de molino. {cat} mira hacia otro lado para que nadie ate cabos.',
      '{cat} se apoya en tu mano y luego comprueba si lo ha visto alguien.',
      'Paras. {cat} te mira como un agente de aduanas. Sigues.',
      '{cat} cierra los dos ojos. El mar, el peñón y el tesoro pueden esperar.',
      'Un pelaje tibio de sol y liso como un canto mojado. {cat} lo sabe de sobra.',
      '{cat} da media vuelta para que puedas hacer también el otro lado.',
      'La cola de {cat} dice que ya basta. El ronroneo pide cinco minutos más.',
      '{dog} lleva la cuenta. {cat}, once caricias. Él, nueve.'
    ],
    catDog: '{dog} mete la cabeza debajo de tu otra mano. {cat} estaba aquí primero y lo hace saber con una oreja.',
    catCalled: ['{cat} te ha oído. {cat} se lo está pensando.', 'Llamas. {cat} viene, pero solo porque el camino pasa por donde estás tú.', 'Se gira una oreja. Después de una pausa razonable llega el resto de {cat}.'],
    catGo: ['{cat} mira hacia otra parte, como si no estuvieras, y se pone en marcha. Se tolera la compañía.', '{cat} sabe algo. Y no piensa decirlo, claro.', 'La cola en alto como un mástil: ahora manda {cat}.'],
    catUp: ['{cat} ha visto algo ahí arriba. {dog} solo ve un muro.', '{cat} mira hacia arriba. Todo lo que está alto pertenece a {cat}.', 'Demasiado alto para un hocico. {cat} se encarga.'],
    catWait: ['{cat} te espera y te hace saber cuánto.', '{cat} mira hacia atrás. Solo dos patas. Tiene que ser duro.', '{cat} se sienta hasta que termines de ir despacio.'],
    catFound: ['{cat} se sienta al lado y se lava una pata. No hay más preguntas.', 'Ahí está. {cat} lo sabía desde esta mañana.', '{cat} mira aquello, te mira a ti y vuelve a mirarlo. Más claro no se puede.'],
    catNone: ['{cat} se sienta y empieza a lavarse. Por aquí no hay nada que merezca levantarse.', '{cat} conoce aquí todas las piedras. Dos veces.'],
    catHigh: {
      kiln: '{cat} se asoma al viejo horno de cal y empuja una piedrecita por el borde. Tarda un rato en llegar. Experimento concluido.',
      cairn1: 'Encima del mojón hay una concha de caracol vacía. {cat} se le sienta encima. Encontrada y archivada.',
      cairn2: 'Desde lo alto del mojón {cat} ve toda la costa, y a ti en ella, más bien en pequeño.',
      cairn3: 'Entre las piedras de arriba alguien perdió un botón hace mucho. {cat} lo deja donde está. No tiene abrigo que le haga juego.',
      cairn4: 'Aquí arriba el viento huele al pescado de tres pueblos. {cat} lo clasifica por calidad.',
      church: 'En el muro del cementerio la piedra sigue tibia desde ayer. {cat} te enseña el sitio como si estuviera en venta.',
      farm: 'En el tejado de la finca queda medio nido de golondrina del año pasado. {cat} lo estudia con un interés puramente científico.',
      hut: 'En el tejado de la caseta alguien ha puesto un pescado a secar. {cat} mira al mar. Nadie ha visto nada.',
      quarry: 'Un cantero dejó su marca en lo alto del bloque. {cat} se sienta justo en medio. Ahora lleva dos firmas.'
    },
    catGift: {
      feather: ['{cat} te deja a los pies una pluma de gaviota. La gaviota aún no lo sabe.', 'Otra pluma. A {cat} le parece que te vendrían bien unas alas.'],
      shell: ['Una concha. {cat} la ha traído todo el camino sin morderla ni una vez. Eso es cariño.', 'Otra concha. Se ve que {cat} se está llevando la playa pieza a pieza.'],
      cork: ['Un corcho. {cat} ha investigado el asunto: la botella estaba vacía.', 'Otro corcho. En algún lugar de esta isla alguien está teniendo un día mejor.'],
      lizard: ['Una lagartija, viva y muy sorprendida. {cat} tenía pensada esta parte de otra manera.']
    },
    cat1: {
      cat0: 'Safrà y {cat} se miran durante un buen rato. Luego miran el pescado. Lo primero son los negocios.',
      cat1: 'Boira parpadea mirando a {cat}. {cat} parpadea también. Entre felinos, eso ha sido una larga conversación.',
      cat2: 'Pirata se estira hasta parecer el doble de grande. {cat} bosteza. Uno a cero.',
      goat: 'La cabra baja los cuernos. {cat} se le sienta delante y se lava una oreja. Para esto la cabra no había ensayado.',
      landed: 'Durante toda la travesía {cat} ha ido en la proa y ha llevado el rumbo con las orejas. El mérito se lo llevará Tomeu.',
      dark: 'Está negro como boca de lobo. Dos luces de ámbar te miran desde la roca. {dog} espera de todo corazón que sea {cat}.',
      lizard: '{cat} se ha pasado el verano persiguiendo lagartijas. Ahora se sienta con la espalda muy recta y confía en que no se haya corrido la voz.',
      ruins: 'Muros de hace dos mil años, y todavía tibios. {cat} se queda con el de las mejores vistas. Los dueños no ponen objeciones.',
      spring: 'Debajo de tantos pinos hay exactamente una mancha de sol. {cat} ya la ocupa.',
      orchard: 'Naranjos, piedras tibias, y nadie le ha pedido aún su opinión a {cat}. La opinión es: esto se queda.',
      bar: 'El chiringuito de Pepa huele a pescado. De repente {cat} tiene todo el tiempo del mundo.',
      village: '{cat} va por el centro de la calle. En este pueblo es la gente quien se aparta.',
      tower: 'La torre se construyó para ver venir a los piratas. {cat} se asoma, ve a {dog} y lo considera bastante alarmante.',
      path: 'Por aquí hay una buena caída. {cat} camina por el borde. Alguien tiene que enseñarle a {dog} dónde está.',
      quarry: '¡Cuántos bloques de piedra! {cat} los prueba uno por uno. Resulta que todos son sillas.',
      cove: 'Cuerdas, barriles, un cofre. {cat} inspecciona la cala de los contrabandistas y le parece correctamente amueblada.',
      swim: '{cat} te ha esperado en la orilla y no se ha mojado ni un pelo. Tú sí. No hay comentarios.',
      roof: 'Has trepado hasta aquí arriba. {cat} ya estaba, lavándose una pata. Mejor no preguntar.',
      wall: 'Un muro. {cat} va por el piso de arriba.',
      storm: 'Truenos. {cat} se sienta muy cerca de {dog}. Oficialmente, para calmarlo.',
      rain: 'Lluvia. {cat} mira cada gota como si hubiera entrado sin llamar.',
      night: 'Cae la noche y a {cat} se le encienden los ojos. Alguien tiene que hacer el turno de noche.',
      sail: 'Tomeu cuenta: tú, {dog}, {cat}. «Unos bigotes a bordo traen suerte», dice, y despeja la proa. {cat} nunca lo ha dudado.',
      chart: 'La carta está terminada. {cat} ya ha dormido encima, justo sobre Es Vedrà. El peñón sigue tibio.',
      two: {
        noses: '{dog} y {cat} se saludan con la nariz por delante. Los dos piensan negarlo.',
        place: '{cat} se tumba justo donde estaba {dog} hace un momento. El sitio está calentito. {dog} no sospecha nada.',
        ball: '{dog} le lleva su pelota a {cat}. {cat} la mira como quien mira una factura.',
        sleep: '{cat} se tumba contra {dog}, solo por el calor. Él ya no se atreve a mover ni una pata.',
        tail: 'La cola de {dog} se ha movido. {cat} ya la había avisado dos veces.'
      }
    }
  }
});
