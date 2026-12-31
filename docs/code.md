# How the code is organised

The game is plain JavaScript. There is no build step and no framework: the browser loads the files in `game/` as they are. Change a file, reload the page, done.

Start it in the main folder with `node tools/serve.js` and open http://localhost:8080. This server sends the same security rules as the page the game is played on, see [page.md](page.md). How the picture is made is in [picture.md](picture.md), how a conversation is shown in [conversations.md](conversations.md), how the display and the menus are drawn in [display.md](display.md). Pieces that were started but are not in the game are in [drafts/](../drafts/README.md).

- [The files](#the-files)
- [Start, main loop, state](#start-main-loop-state)
- [Adding things](#adding-things): [text](#a-text), [spot](#something-to-look-at-or-to-take-a-spot), [conversation](#a-line-in-a-conversation), [item](#an-item-for-the-bag), [place](#a-place-on-the-map), [wall](#walls-and-floors), [sound](#a-sound), [setting or screen](#a-setting-or-a-screen)
- [A complete example: a new side quest](#a-complete-example-a-new-side-quest)
- [Changing the main story](#changing-the-main-story)
- [Checking](#checking)

## The files

`index.html` is the page: styles, all screens and buttons, the loading picture. It loads two scripts. `intro.js` is an ordinary script and runs first; it shows the film while the island loads. `main.js` is the game, an ES module that imports all the others. three.js 0.170.0 comes from cdn.jsdelivr.net, the address stands in `lib/three.js`.

| File | What is in it |
|---|---|
| `main.js` | Start, main loop, saving, walking, camera, menus, the main story, places, goals |
| `talk.js`, `talkview.js`, `course.js`, `plates.js` | The page of a conversation: what stands there, where and how it comes, its golden line, the engravings of the old stories |
| `display.js`, `leaf.js`, `marks.js` | The display over the picture, the menus as leaves of the grandfather's log, and the small drawings of both: rings, marks, lines. See [display.md](display.md) |
| `beat.js`, `cues.js` | The clock of a spoken line, and the shot list: gestures, looks, views and engravings, each of them hangs on a word |
| `gfx/stage.js`, `shots.js`, `acting.js`, `face.js` | The camera of a conversation, short views of things and places, gestures and faces |
| `story.js`, `story_quests.js` | All words of the game itself, in English and Spanish |
| `quests.js` | The quests: what there is to do, the things that belong to them, marks over heads, the race, the quest log |
| `duo.js` | The player and the dog: figures, clothes, movements, names, the paw menu, the two on the title and in the ending |
| `friend.js`, `story_cat.js` | Bagheera as a companion: following, sitting on walls, the roof in the rain, the shore, the bow of the boat, petting, exploring, small gifts and the scenes with the dog, and all words about it in both languages. The first lines of `friend.js` name every state |
| `moods.js` | What people say about the weather, wet clothes, the wet dog |
| `way.js` | The way round a house to a place that was tapped. Places above a cliff are reached by the footpaths in `UPHILL` (`gfx/terrain.js`): a new place up there needs its path in that list |
| `lib/three.js`, `lib/three/` | Where three.js comes from, and its four helper files (figures, joining shapes) with their licences |
| `audio.js`, `voice.js` | Sound and music, spoken lines and when which word of them is heard |
| `gfx/core.js`, `looks.js`, `weather.js`, `sky.js`, `air.js`, `surface.js`, `grade.js`, `post.js` | Light, weather and the finished picture |
| `parkour.js` | Jumping, climbing, swimming: everything in which the player leaves the ground |
| `gfx/tops.js`, `straw.js`, `crag.js` | Roofs and blocks one can stand on, the heaps of straw one can leap into, and where the visible rock of a cliff stands for somebody who climbs it |
| `gfx/terrain.js`, `solid.js` | The shape of the island, walls and floors. Pure maths, no drawing |
| `gfx/vedra.js`, `scans.js` | The rock Es Vedrà, the scanned pictures of the ground |
| `gfx/farland.js`, `faraway.js` | The hills, islands and sails far away: their shape, and how they are drawn |
| `gfx/wood.js`, `woodplan.js` | The pine wood round the spring and the wild plants of the island; where each trunk stands |
| `gfx/crownplan.js`, `crowns.js` | How the pines, savins and bushes grow (pure maths), and how they are drawn near by and far away |
| `gfx/land.js`, `farshade.js`, `sea.js`, `pools.js`, `flora.js`, `cave.js`, `fx.js`, `fire.js`, `signs.js` | Ground, water, plants, cave, dust and sparks, fire, the signs of light |
| `gfx/trail.js` | The golden line on the ground that a hint draws to the next goal |
| `gfx/props.js`, `houses.js`, `village.js`, `boats.js`, `finds.js`, `cove.js` | Things and buildings |
| `gfx/ruins.js`, `gfx/mosaic.js`, `places/ruins.js` | Ses Païsses: the stones, the picture of its floor (the same code lays it in the world and on the card), and what one finds and does there |
| `gfx/people.js`, `creatures.js`, `cats.js` | Skin and cloth, the goat and the Keeper, the cats |
| `gfx/figures.js`, `fur.js`, `hair.js`, `living.js` | Folds and weave of the clothes, coat of the dog, hair; what a body does on top of its clips: breath, weight, cloth and ears that follow later, feet on slopes |
| `gfx/mend.js` | What happens when a picture of a figure does not arrive |
| `gfx/orchard.js`, `donkey.js` | The orchard with the water wheel, the donkey that turns it |
| `gfx/bagheera.js` | Bagheera: the black cat, body, coat and all movements. Every paw is set on the ground as it is drawn: `seenY` in `land.js` gives the height of the picture, `groundY` the one for walking, and on slopes they differ by some centimetres |
| `gfx/crossing.js`, `gfx/map.js` | The boat trip, the map |
| `gfx/spray.js` | Water that flies up at cliffs and rocks when the sea is rough |
| `gfx/spring.js`, `places/spring.js` | The pine spring: house, basin, brook and frogs, and the quest of the blocked water |
| `gfx/scenes.js` | The directed moments: the first look into the cave, the wall that sinks, the way home and the fire at the end |
| `gfx/life.js`, `gfx/zoo.js`, `lifesound.js`, `places/lifetext.js` | The small animals: who lives where and what they do, how all of them are drawn in one call, their voices with the owl and the church bell, their names and lines |

Every file except `main.js` says in its first lines what it does. `main.js` is divided by headings such as `/* ===== player, camera, input ===== */`.

`duo.js`, `quests.js`, `gfx/crossing.js` and `gfx/scenes.js` know nothing about `main.js`. It hands each of them one object with everything they may see and use: `host`, `questHost()`, `tripHost()` and `sceneHost()`, all of them just above `boot()`. If a module needs something new from the game, add it there.

## Start, main loop, state

**Start.** `boot()` at the end of `main.js` runs once: textures and figures, the shape of the land, sky and weather, land and sea, player and dog, places and walls, village, quests, cats, plants, cave, boat trip, map, the last steps of the picture. Then it repairs the saved place, shows the title and builds the shaders. The order matters in two points. `levelVillage()` and `flattenPlaces()` make the ground level for the houses, so nothing may ask for a height before them. And everything that belongs to the world has to be there before `sortLayers(world)`, see [picture.md](picture.md).

**Main loop.** `loop()` runs once per picture:

1. Time. On a slow device one picture stands for up to 0.2 seconds; walking, dog and camera are then moved in several steps of at most 0.05 seconds.
2. The boat trip, or walking, dog and camera
3. The goat, the islanders, things that come and go with the story, and everything in the list `anims`
4. The light follows the player; what is far away is switched off
5. Quests, every 15th picture the sounds of the place, every 20th the hour and the lamps
6. Everything registered with `every(f)` in the graphics files, then the weather
7. The picture (`post.render`)
8. Every 3rd picture the names over things, the goal and the display, every 10th the small map, every 4 seconds a save

**State.** These few values say what is going on:

| Name | Meaning |
|---|---|
| `STATE` | `'title'`, `'play'`, `'paused'`, `'cine'` (a short camera flight, for example at a lookout), `'sail'` (the boat trip) |
| `active` | The scene the player is in: `world` or `cave` |
| `S` | The saved game: place, bag `S.inv`, quests `S.q`, found things `S.col`, known places `S.disc`, points `S.xp`. All fields are in [page.md](page.md#saved-games) |
| `F` | `S.f`, the flags of the story, for example `F.metTomeu`, `F.door`, `F.oarGiven` |

## Adding things

x grows to the east, z grows inland, y is up, all in metres. The beach is at x 8, z 8, the tower at x −150. `H(x, z)` is the height of the ground.

### A text

All words of the game itself are in `story.js`, `story_quests.js` and, for the places inland, at the end of the files in `places/`, once under `en` and once under `es`, with the same key. The words of the film and of the loading picture are in `intro.js`, `media/title.js` and the last script of `index.html`.

```js
t('S.postLook')                  // for innerHTML: may contain <b>
tRaw('U.map')                    // for textContent and attributes
t('S.pageTitle', { n: 3 })       // fills in {n}
```

- `{you}` and `{dog}` fill themselves in with the typed names.
- `{cat}` is the name of the black cat. No text says he or she about the cat, in neither language.
- If a Spanish text is missing, the English one is shown.
- Texts of the page itself have no code: `<h2 data-t="U.settings">`, `data-t-aria` for the name read out by screen readers, `data-t-ph` for the grey text in an empty field.
- Neither language ever gives the player a gender. The dog is always he / él.
- Many lines of the four people of the island are spoken. A changed line stays silent until it is spoken again, see [sources/voice](../sources/voice/README.md). Its notes in `cues.js` (Pepa's lines about the spring: in `places/spring.js`) have to be found in the new text too: `node tests/game/check_cues.mjs` names those that got lost.

### Something to look at or to take: a spot

A spot is anything that opens the card with Look, Take, Talk and Use. The spots of the story are made in `buildPlaces()` in `main.js`. Two of them:

```js
spot({ id: 'post', label: 'post', obj: post, pos: post.position, r: 1.9, look: () => t('S.postLook') });

spot({ id: 'rose', label: 'rose', obj: roseBush, pos: roseBush.position, r: 2, show: () => !F.rose, look: () => t('S.roseLook'),
  take: () => { if (!F.goat) return say(null, t('S.roseGoat')); F.rose = 1; add('rosemary'); say(null, t('S.roseTake')); } });
```

| Field | Meaning |
|---|---|
| `id` | Its own name. `SP('rose')` is where it is |
| `label` | Key of its name in `L`, for example `L.rose`, or a function that returns the key. The name also stands inside sentences, so in Spanish it is written in lower case with its article: `la cisterna`. The game makes the capital for the sign itself |
| `obj` | The thing one can tap |
| `pos`, `r` | Where one goes to use it, and how near one has to be (metres, 2.4 if left out) |
| `show` | When the spot is there. It only switches the spot; the thing itself has to be hidden as well, by a line in `loop()` or in `anims` |
| `look`, `take`, `talk` | What happens. A text that is returned is shown on the card. Without a function there is a general answer from `fall` |
| `use` | What happens with an item from the bag: `{ key: openChest }` |
| `more` | Function that returns further buttons for the card: `[{ t: 'text', a: () => … }]` |
| `direct` | Function that runs at once, without a card |
| `find` | When it glints from afar, for things somebody is looking for |
| `far` | `true`: can be tapped from anywhere and nobody walks there, for example the rock of Es Vedrà |
| `isSea` | `true`: only for the sea, its place is wherever one stands at the water |
| `cave` | `true` if it is in the cave |

### A line in a conversation

`tomeuTalk`, `pepaTalk` and `brunoTalk` in `main.js` list what can be said. Each line has a text `t` and what happens then, `a`:

```js
{ t: t('D.b1'), a: () => say('Bruno', t('D.b1r'), brunoTalk) },
```

`say(who, text, next)` shows the answer, moves the mouth and plays the recording if there is one. With `next` a ring leads on, here back to the questions. What the picture does meanwhile stands in `cues.js` under the name of the text, see [conversations.md](conversations.md). `who` is `null` when nobody speaks. Lines that belong to side quests are in `talk()` in `quests.js` and are put in front of these.

### An item for the bag

Its name and description go into `items` in both languages, its picture is `game/assets/icon_<name>.webp`, 160 × 160 points with a clear background. Then `add('name')`, `drop('name')` and `has('name')` work. Items without a text are removed when a saved game is loaded.

### A place on the map

A line in `PLACES` in `main.js` gives a pin on the map and a button to travel there: `[x, z, direction of view]`. `placeKey()` says which place one is in, and `places.<name>` is its name in both languages. The place becomes known when one walks there. The village, for example, has a name but no pin yet. This line would give it one:

```js
// main.js, in PLACES
village: [100, 26, .6],
```

### Walls and floors

What nobody walks through and what one can stand on, from `gfx/solid.js`. `y` is the height of the upper side:

```js
solid({ x: -116.5, z: 22.5, r: .15, y: H(-116.5, 22.5) + 1.3 });                            // round
solid({ x: -121, z: 25, hw: 2.1, hd: 2.1, turn: .3, y: H(-121, 25) + 2.6 });                 // box: half width, half depth, turned
deck({ x: 20, z: 6, hw: 2, hd: 1, turn: 0, y: 1.05, sound: 'wood' });                         // a floor; sound: what steps sound like on it
```

A step of less than half a metre is climbed, a higher edge stops the player. Both only work in the outer world. The cave is a simple rectangle, see `walkable()`.

### A roof or a wall to climb

`main.js` moves the player on the ground. `parkour.js` takes over as soon as the feet leave it. `park.update()` answers `true` while it is in charge, and `park.mode` says what is going on: `ground`, `air`, `roof`, `hang`, `climb`, `move`, `roll`, `rest` or `swim`.

- **A top to stand on** needs a wall from `solid()` whose `y` is the drawn upper side, and `top: true`. For walls that were there before, a line in `gfx/tops.js` does the same: place, and how far the drawn top lies above the `y` of the wall. Nothing else can be climbed. Then run `tests/run.sh job n:n_tops`. It measures the drawn world and says where the feet would float or sink. `n:n_park:places` plays it with the keys at the three places inland.
- **The edge of a floor that decks lie on**, like the round platform of the water wheel, gets `top: true, deck: true`: whoever walks is on the decks and does not feel it, whoever jumps or climbs finds it. `thin: true` keeps a wall out of the way of the camera, for example the unseen one around a water tank.
- **Rock** needs no list. Every slope that is steep enough can be climbed, except in the quarry and the cove.
- **A soft landing** is a place in the list of `gfx/straw.js`. Who leaps from above in that direction is guided into it. Deep water catches every fall as well. A hard landing never hurts for long: nobody can die in this game.
- **The dog** stays on the ground. `park.below` is the place under the player where he waits, and `park.safe` is the last good place on foot. That one is saved.
- **Who speaks when nobody was asked.** The cat, the moods of the dog, small gifts and the lines about weather and places share one clock in `duo.js`: `mayChat()` says whether it is time, `chat()` says it. There are at least `PAUSE` seconds between two of them, and `BREATH` seconds after a message, a banner or a card. A new line that comes by itself has to go through it.
- **What the cat knows of the others.** `ENV.cat` is where it is, `ENV.beasts` are the small animals of `gfx/life.js` (it looks at them and creeps up, see `PREY`), and `ENV.round` is the way of the donkey at the water wheel while she works: nobody rests there. A wall that is solid in pieces (`fence()` in `gfx/houses.js`) names the whole one in `row`, so the cat walks on over the joints.
- **The cat** may go up by itself. `friend.js` looks for tops in reach with `perch()`, jumps, and is on the roof before you are. What is too high for a jump it climbs, but only where `side()` finds a wall that is really drawn from the ground to the edge of the roof. Where its way is blocked it comes back somewhere outside the picture.
- **The cat is where one sees it.** `seen()` in `friend.js` asks the camera: places to walk and to sit are taken from what the screen shows, on upright screens rather ahead or behind than at the side. A seat behind you, behind the dog, behind a bush or right before a dark one counts less (`behind()`, `leafy()`, `dim()`). In a talk `markFor()` looks for a place in the views of `gfx/stage.js`, never between the two who speak and never before a face. If the next view does not show it, the cat sits elsewhere after the cut (`cut()`). The tops of things around a person, such as Pepa's counter, are measured while you walk up (`prepare()`), because it takes some seconds. What is said about the cat is said when it is in the picture.
- **The movements** are clips in `assets/hero.gltf.json` with the names used in `parkour.js`. [sources/hero](../sources/hero/README.md) makes them.

### A sound

Put a file `sfx_<file>.mp3` into `game/assets/audio/`, add a line to `SFX` in `audio.js`, and play it with `AUDIO.play(name, volume, speed)`:

```js
// audio.js, in SFX
splash: 'water-splash',
```

New sounds and pictures belong into `game/CREDITS.txt` with their source and licence.

### A setting or a screen

A setting needs four things: its default in `SET` (`main.js`), a row in the section `settings` of `index.html`, a line in `renderSettings()` that shows its state, and a handler that changes `SET` and calls `saveSet()`. The goal sign (`SET.wp`, `#sWp`) is a good one to copy. The ring around the chosen word comes by itself.

A screen is a `<div class="screen" id="…" hidden>` in `index.html` and its id in the list `SCREENS`. A button with `data-open="id"` opens it, one with `data-back` goes back. How such a leaf is built stands in [display.md](display.md#a-new-leaf).

## A complete example: a new side quest

Pepa has lost a bucket. It lies on the beach, one brings it back to her. These are all the changes.

**1. Where it is.** Things that somebody could need stand in `QPOS`. The names in `KEYSPOTS` keep plants and stones away.

```js
// gfx/terrain.js, in QPOS
bucket: [32, 7],
```
```js
// gfx/terrain.js, in the list of names in KEYSPOTS
'bucket',
```

**2. What there is to do.** One entry in `QUESTS`:

```js
// quests.js, in QUESTS
{ id: 'bucket', cat: 'villager', giver: 'pepa', avail: () => F().metTomeu, xp: 80,
  steps: [{ id: 'find', ok: () => got('bucket'), to: () => posOf('bucket') }, { id: 'give', ok: () => done('bucket'), to: () => G.spotPos('pepa') }] },
```

| Field | Meaning |
|---|---|
| `cat` | `main`, `villager`, `explore`, `mystery` or `challenge`: the group and colour |
| `giver`, `avail` | Who offers it (`tomeu`, `pepa`, `bruno`, or `carve`, the carved stone) and from when on. The mark over the head follows from this |
| `auto` | Instead of `giver`: a condition that starts it by itself |
| `autoDone` | It is finished as soon as all steps are. Without it, call `complete(id)` |
| `xp`, `stepXp` | Points for the whole quest and for each step (20 if left out) |
| `steps` | `ok()`: is it done? `n()`: `[have, needed]` for a counter. `to()`: where the goal sign leads, or `null` for "find it yourself". Call the step in which something is handed over `give`: only then does a question mark stand over the head of the giver |

`ok()` has to look at the state of the game and must not count events. That way an old saved game can never get stuck.

**3. The thing itself**, with its spot. `put` places it, `find` makes the spot, `pick` puts it into the bag and looks whether a step is finished:

```js
// quests.js, in build()
{ const o = new THREE.Group(), wood = new THREE.MeshStandardMaterial({ color: '#8a5a32', roughness: .9, side: THREE.DoubleSide });
  o.add(new THREE.Mesh(new THREE.CylinderGeometry(.17, .13, .3, 14, 1, true).translate(0, .15, 0), wood), new THREE.Mesh(new THREE.CircleGeometry(.13, 14).rotateX(-Math.PI / 2).translate(0, .03, 0), wood));
  for (const m of o.children) m.castShadow = m.receiveShadow = true;
  put('bucket', o, POS.bucket);
  find('bucket', 'bucket', 'bucket', () => active('bucket'), { look: () => t('QS.bucketLook'), take: () => { if (!active('bucket')) return t('QS.bucketLook'); pick('bucket', 'bucket'); return t('QS.bucketTake'); } }); }
```
```js
// quests.js, in refreshWorld()
if (W.bucket) W.bucket.visible = !got('bucket');
```

The other things of the quests are made in `gfx/finds.js` with the tools of `gfx/props.js`: wood grain, worn edges, shade in the corners.

**4. Talking and handing over.** `ask` offers the quest, `line` appears when the condition is true. `also` lets Pepa take the bucket out of the bag as well.

```js
// quests.js, in talk(), in the line for Pepa
ask('bucket', 'pepaBucket', 'Pepa'); line(active('bucket') && G.has('bucket'), 'pepaBucketGive', pepaBucket);
```
```js
// quests.js, next to pepaHerbs()
function pepaBucket() { if (!active('bucket') || !G.has('bucket')) return say('Pepa', 'DQ.pepaBucketR'); G.drop('bucket'); say('Pepa', 'DQ.pepaBucketGiveR'); complete('bucket'); }
```
```js
// quests.js, at the end of build()
also('pepa', { bucket: pepaBucket });
```

**5. The words**, in both languages. In `Q.bucket`, `t` is the title, `g` who it comes from, `d` the description, `s` the steps, `end` what the log says afterwards. In `DQ`, the answer to a line has the same key with an `R` at the end.

```js
// story_quests.js, at the end
deep(TXT.en, {
  L: { bucket: 'Wooden bucket' }, items: { bucket: ['Bucket', 'Pepa’s bucket. Her name is burnt into it, three times.'] },
  Q: { bucket: { t: 'Pepa’s bucket', g: 'Pepa', d: 'The sea has taken Pepa’s bucket. It usually brings things back.', s: { find: 'Look for the bucket on the beach', give: 'Take the bucket to Pepa' }, end: 'Pepa has her bucket back. The sea has been warned.' } },
  QS: { bucketLook: 'A wooden bucket with Pepa’s name on it. {dog} checks it for stew.', bucketTake: 'You take the bucket. {dog} reports: no stew.' },
  DQ: { pepaBucket: 'Have you lost something?', pepaBucketR: 'My bucket! The sea took it. Would you have a look along the beach?', pepaBucketGive: 'Here is your bucket.', pepaBucketGiveR: 'That’s the one! Next time the sea can ask first.' }
});
deep(TXT.es, {
  L: { bucket: 'el cubo de madera' }, items: { bucket: ['Cubo', 'El cubo de Pepa. Lleva su nombre grabado a fuego, tres veces.'] },
  Q: { bucket: { t: 'El cubo de Pepa', g: 'Pepa', d: 'El mar se ha llevado el cubo de Pepa. Suele devolver las cosas.', s: { find: 'Busca el cubo en la playa', give: 'Llévale el cubo a Pepa' }, end: 'Pepa ha recuperado su cubo. El mar está avisado.' } },
  QS: { bucketLook: 'Un cubo de madera con el nombre de Pepa. {dog} comprueba si queda guiso.', bucketTake: 'Coges el cubo. {dog} informa: ni rastro de guiso.' },
  DQ: { pepaBucket: '¿Has perdido algo?', pepaBucketR: '¡Mi cubo! Se lo llevó el mar. ¿Echas un vistazo por la playa?', pepaBucketGive: 'Aquí tienes tu cubo.', pepaBucketGiveR: '¡Ese es! La próxima vez, que el mar pregunte primero.' }
});
```

**6. The picture for the bag**, `game/assets/icon_bucket.webp`.

That is all. The mark over Pepa's head, the card at the top, the goal sign, the quest log, points and saving follow from the entry in `QUESTS`. Two things can be added by hand: the names of found things in `mapMarks()` (Bruno's painted map) and in `scent()` (what the dog can smell out).

## Changing the main story

The main story is not a list. `objective()` in `main.js` works out from the flags what comes next and where that is, `hint()` gives the tip that belongs to it. A new step therefore needs its flag, a line in both functions, and the texts `O.<name>` (goal) and `H.<name>` (tip). The five big chapters are the steps of the quest `main` in `quests.js`.

The time of day follows the story as well, see `storyTime()`.

Saved games of players contain the old flags. Never rename or reuse one, see [page.md](page.md#saved-games).

## Checking

`tests/` plays the whole game in a browser, see [tests/README.md](../tests/README.md). Good ones after a small change: `tests/run.sh job t:lang t:saves` (both languages, saved games), the lane `story-en` (the whole story) and the lane `screens` (every screen at five sizes). In the browser console, `gfx: three.js changed` means that another version of three.js was loaded than the one the shaders were made for.
