# Films

Four short films with the camera of the game, each made of steps: a moving camera, black bars, one line of text, a button to skip.

| Film | Steps | What is seen |
|---|---|---|
| `intro()` | 3 (5.6, 5.6, 6.4 s) | the rock from the sea, the old chart unrolls with its one line of handwriting, then the camera rises from the feet of the player to the whole beach |
| `crossing()` | 4 (5.4, 6, 5.6, 5 s) | Tomeu rows the pair to the rock: pushing off, his face, the haze, the crack in the cliff |
| `openArch()` | 2 (3.6, 6 s) | the slab sinks, dust and light, something large moves behind it |
| `wayHome()` | 2 (6.6, 6.4 s) | the boat at night under the stars, the dog asleep on the player's feet; then the end card |

## The files

- `player.js`: the engine. `playFilm(steps, done)` with steps `{ txt, who, sec, start(), cam(k, seconds, time) }`; without `sec` the time comes from the length of the text. `nextLine()` on a tap, `skipFilm()`, `updateFilm(dt, tt)` once per picture. `view(...)` moves the camera between two points, `deckView(...)` does it in the frame of the boat, `note(true)` shows the old chart (`drawNote` of `../chart/chart.js`).
- `scenes.js`: the four films, the boat with oars and wake (`buildRide`, `board`, `unboard`, `updateRide`), and `setNight`.
- `bodies.js`: bends bones on top of a running clip: `turnBone`, `handTo` (an arm reaches for a point), `sit`, `unbend` before the next picture.
- `page.html`, `texts.js`: styles, elements, texts. New wording for texts the game has already: `introP1`, `S.stoneOpen`.

## How far it is

All four ran in the earlier state of the game, from the opening to the end card. Two weak points were known: in the crossing the mast stood in the picture at times, and in the second picture of the way home the camera was so close to mast and oars that the dog could hardly be seen.

## What the game has today

- **Opening:** a rendered film before the title (`game/intro.js`). `intro()` is not needed any more. Its idea of the unrolling chart is in that film.
- **Crossing:** the player steers a sailing boat (`game/gfx/crossing.js`). `crossing()` is not needed any more.
- **Arch:** the slab sinks in 1.9 s with rumble, dust and light (`game/gfx/cave.js`, from `press()` in `game/main.js`), but the camera stays behind the player.
- **Way home:** only the text on the end card.

So `openArch()` and `wayHome()` are the parts worth finishing.

## What has to be adapted

1. **The engine.** `game/quests.js` has a small one: `film({ dur, from, to, look, look2, fov, words: [title, text], each(k), end })`, with `STATE === 'cine'`, its own caption and a tap to skip. It knows one camera move per film. Either give it a list of steps, or bring `player.js` in; then `updateCamera` has to give way to it, as it does for `quests.filmCamera(dt)`. The element `#film` in the page belongs to the film before the game now: use another id.
2. **Arch.** Call it from `press()` in place of `say(null, t('S.stoneOpen'))`. The opening itself runs from `F.open`. The place of the arch is `NICHE` in `game/gfx/cave.js` (x 3, z -5.55, 4.4 m up to the curve).
3. **Way home.** `createTrip(tripHost())` in `game/gfx/crossing.js` already puts all three into the boat (`SEATS`, `puppet(actor)` with `sit`, `leg`, `arm`, `hand`, `fist`), has waves, a wake and sounds, and gives everything back afterwards. A way home should be a second mode of this trip, not `board()` and `updateRide()` from here. The dog asleep needs a pose of his own: his model has no clip for lying down.
4. **Night.** Not `setNight`, but the looks of `game/gfx/looks.js`. With the chart in the bag the hour is night already (`HOURS.night`, `storyTime()`).
5. **Where it starts.** After the riddle, or after signing if the chart draft is taken over, and before `showEnd()`.
6. Reduced motion: no shaking (`!CALM` becomes `!CALM.matches`) and cuts instead of moves.
