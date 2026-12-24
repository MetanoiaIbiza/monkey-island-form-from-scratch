# Drafts

Ideas that were started but are not in the game yet. Nothing in `game/` uses this folder.

They come from an earlier state of the game that had all of them built in. Automatic play-throughs of that state, in English and on the screen of an upright phone (390 x 844), reached every scene up to the end card. The present game grew out of another state: the island is larger and has a village, and the figures, the side quests, the weather and the recorded voices are new. These ideas were not carried over. The code here is cut out of the earlier state piece by piece and unchanged apart from small repairs; the texts were adapted to the present story.

Only `tomeu/` is of another kind: a finished figure, not code.

| Folder | The idea | How far it is | What is left to do |
|---|---|---|---|
| [music/](music/) | An own score, played live by the browser: guitar, cane flute, drum, castanets, with an arrangement for every place | Runs on its own page. Rendered and measured, not yet judged by ear | Put the band into `game/audio.js`, arrange the two new places |
| [chart/](chart/) | The map as grandfather's chart, finished only where you have been, and a last page that is signed with a finger | The drawing runs on its own page, the signing ran in the earlier state | Larger edges for the present island, connect it with the ending |
| [fishing/](fishing/) | Fishing in the real water: cast, wait, bite, reel in, the fish flies into the hand | Complete, played through in the earlier state | New names for arms and sounds, the present sea |
| [films/](films/) | Short films with the camera of the game: opening, crossing, the arch opens, the way home under the stars | Complete, played through in the earlier state | The arch and the way home are still missing in the game, the other two are solved in another way |
| [talk/](talk/) | Conversations: words appear one after the other, asked questions turn grey, a button to give things, answers to wrong gifts | Complete, played through in the earlier state | Many small steps, each useful alone |
| [phone/](phone/) | The phone screen: a stick that starts under the thumb, one large action button, a button that walks to the goal | Complete, played through in the earlier state, upright only | Many small steps, each useful alone |
| [dog/](dog/) | The dog leads to a missing page and barks there; the goat walks away around things | Built into the earlier state; the goat was seen walking, the leading was not checked | The game has the leading in a better form by now. Left are the barking and the way of the goat |
| [routes/](routes/) | Ways across the whole island, also to far places | Runs, compared with the route finder of the game: `node drafts/routes/try.mjs` | Connect it with the list of solid things |
| [tomeu/](tomeu/) | A finer figure of the fisherman, in the old dress of Ibiza | Modelled, painted and packed, loads in a copy of the game | Mouth shapes for speaking, the clips for walking and running |

## What is in a folder

- `README.md`: what the draft does, how far it is, what has to be adapted.
- `*.js`: the code. `music/music.js`, `chart/chart.js` and `routes/nav.js` are finished modules without any import. All other pieces were part of one large main module and do not run alone; the README of the folder says what they need.
- `page.html`: the styles and elements the draft needs in `game/index.html`.
- `texts.js`: its texts in English and Spanish, in the shape of `game/story.js`. A key that exists in the game already is meant as new wording for it; the README of the folder names those keys.

### Which piece needs which

| Piece | Needs from the other drafts |
|---|---|
| `music/music.js`, `chart/chart.js`, `routes/nav.js`, `films/bodies.js` | nothing |
| `chart/maps.js` | `chart.js` |
| `chart/signing.js` | `chart.js`, `clamp` (`films/bodies.js`), `wayHome` (`films/scenes.js`) |
| `films/player.js` | `V3` (`bodies.js`), `drawNote` (`chart/chart.js`), `stopRoute` (`routes/walking.js`) |
| `films/scenes.js` | `bodies.js`, `player.js`, `stopRoute` (`routes/walking.js`), `snapCam` (`talk/talk.js`) |
| `fishing/fishing.js` | `films/bodies.js`, the cards of `talk/talk.js` (`openSheet`, `onTap`, `close`), `stopRoute`, `pace` (`routes/walking.js`) |
| `talk/talk.js` | names of things from `phone/controls.js` (`spotName`, `inText`, `face`), `setFov` (`films/player.js`), `hidesCamera` (`routes/nav.js`), `V3`, `clamp` (`films/bodies.js`), `stopRoute` (`routes/walking.js`), `fishShot`, `stopFish` (`fishing/fishing.js`), `crossing` (`films/scenes.js`), `ending` (`chart/signing.js`) |
| `phone/controls.js` | `doMain`, `doAct`, `useOn`, `tapSheet`, `PERSON` (`talk/talk.js`), `walkTo`, `stopRoute` (`routes/walking.js`), `skipFilm`, `nextLine` (`films/player.js`), `stopFish`, `reelIn` (`fishing/fishing.js`), `_lv` (`screen.js`), `seekPages` (`dog/dog.js`) |
| `phone/screen.js` | `mainOf`, `doMain`, `actIcon`, `setT`, `PERSON` (`talk/talk.js`), `spotName` (`controls.js`), `nearWater` (`fishing/fishing.js`), `walkTo`, `free` (`routes/walking.js`), `seek`, `seekPages` (`dog/dog.js`) |
| `dog/dog.js` | `clamp`, `wrap` (`films/bodies.js`), `routes/nav.js` |
| `routes/walking.js` | `nav.js`, `arrive` (`phone/controls.js`), `sideAxis`, `turnBone` (`films/bodies.js`) |

Many pieces ask whether another one is at work: `talkCam` (a conversation), `fish`, `scene` (a film), `ride` (the crossing), `seek` (the dog leads). Leave these questions out together with the draft they belong to.

Two folders can be tried in a browser. From the root of the repository: `node tools/serve.js . 8080`, then open

- `http://localhost:8080/drafts/music/listen.html`
- `http://localhost:8080/drafts/chart/look.html`

## Names that changed

The pieces use the names of the earlier state. Many are still the same in `game/main.js` (`t`, `say`, `dialog`, `sheet`, `spot`, `save`, `add`, `drop`, `has`, `S`, `F`, `STATE`, `fade`, `enterWorld`, `groundY`, `walkable`, `placeAt`, `cam`, `joy`, `keys`, `spots`, `pickables`). These are not:

| In the drafts | In the game now |
|---|---|
| `snd.play(name)` | `AUDIO.play(name, volume, rate)`. The effects have other names, see `SFX` at the top of `game/audio.js` |
| `snd.step(kind, run)` | `AUDIO.step(kind, volume)` |
| `snd.voice(who, words)`, `snd.hush()` | recorded voices: `say` and `dialog` call `speaker(who, text)`, `VOICE.stop()` ends it |
| `snd.place(key)` | nothing. `hear()` tells `AUDIO.setPlace({...})` how much there is of coast, height, inland, rain, wind, storm and night (0 to 1), and whether one is in the cave or under a roof |
| `player.bones`, `dog.bones`, `turnBone`, `handTo`, `sit` | `duo.actor('hero')` and `duo.actor('dog')` with `anim(dt, speed, sit)`, `pose`, `hand(v)`, `reach(to, k)`, `mouth(v)`. Seated in the boat: `puppet(actor)` in `game/gfx/crossing.js` |
| `talkCam`, `talkShot`, `close` | `TALK`, `talkCamera` in `game/main.js` |
| `nav.route`, `route`, `walkTo` | `moveTarget`, `pendingSpot`, `findWay` in `game/way.js` |
| `nav.addRound`, `nav.addBox`, `DECKS`, `deckAt` | `solid`, `deck`, `onDeck`, `pushOut`, `inSolid` in `game/gfx/solid.js` |
| `scene` (a film runs) | `STATE === 'cine'`, films of `game/quests.js` |
| `ride`, `crossing()` | `trip` of `game/gfx/crossing.js`, `STATE === 'sail'` |
| `snapCam()`, `toCave()` | `snapCamera()`, `enterCave(first)` |
| `setNight(1)`, `sunLight`, `sky.material`, `lightFrom` | the looks of `game/gfx/looks.js`; the hour comes from `hourNow()` in `game/main.js` |
| `CALM` (true or false) | `CALM.matches` |
| `body`, `clamp`, `wrap`, `V3` | `document.body`; the other three are defined in `films/bodies.js` |
| `stopRoute()` | `moveTarget = pendingSpot = null` |
| `spotBy(id)` | `spots.find(s => s.id === id)` |
| `QBLOCKS`, `SOLID` | the blocks of the quarry and round obstacles, today all in `game/gfx/solid.js` |
| `terrainChunks` | `GROUND` in `game/gfx/core.js` |
| `makeLantern(true)` | `lantern(true)` of `game/gfx/props.js` |
| `MOON`, `SUN` | the directions of the light: `ENV.moonDir`, `ENV.sunDir` in `game/gfx/core.js` |
| `wpMarker` | the sign of light over the goal, `game/gfx/signs.js` |
| `_ct`, `_cp`, `_tw`, `_np` | `new THREE.Vector3()`, only there so that no new ones are made all the time |
| `reachT`, `reach()` | the swing of the arm when something is taken: `reach()` sets `reachT` to 1, `routes/walking.js` counts it down |
| `lastDrag` | when the camera was last turned with the finger |
| `T` in `talk/talk.js` | the point the camera looks at in `updateCamera` |
| `data-a="..."` in the page | `data-t-aria="..."` |

Two conditions have another meaning now. The dog is with the player from the first minute on, so everything that asks `F.free` ("the dog has been freed") should be done always; `F.free` now means that the sea chest is open and the dog has his ball. And the player is never called by a gender in either language.

## Not worth keeping

The earlier state also had its own versions of these things. The present game has something better for each of them, so they were left out: the automatic control of the picture size, the colour grading, the night sky, the sparkle on the sea, the plants, the gestures of the islanders, the arch of the cave and the Keeper behind it, the end card with a button to stay on the island.
