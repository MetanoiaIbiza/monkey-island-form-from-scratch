# Music

An original score that the browser plays live. Nothing is loaded, every note is made by code. The present game has a generated guitar instead: an Andalusian cadence with a random melody, the same everywhere on the island.

`music.js` has no imports and no side effects before `start()`. It was the complete sound of an earlier state of the game, so it also contains the sea, the wind, animals, footsteps, effects and murmured speech. The music is what is worth taking over: the game has recorded surroundings and recorded voices now.

## Listen

From the root of the repository: `node tools/serve.js . 8080`, then open `http://localhost:8080/drafts/music/listen.html`. There is a button for every place, effect, step and voice.

## How it works

`makeSound(vol)` returns the player. `vol()` must return `{ mus, sfx }`, both 0 to 1.

| Call | What it does |
|---|---|
| `start()` | opens the sound. Only allowed after a touch or a key |
| `place(key)` | changes the arrangement: `title`, `beach`, `bar`, `path`, `tower`, `quarry`, `cave`, `sea`, `night`. The band changes at the end of the tune; from the title, and to and from the cave, the sea and the night, at once, with a short fade |
| `play(name)`, `step(kind, run)`, `voice(who, words)`, `hush()` | effects, footsteps, murmured speech |
| `volumes()`, `pause(on)` | after a change of the settings; when the page is hidden |
| `render(kind, name, seconds)` | gives the samples without a sound card (mono, 44 100 Hz), kind `place`, `fx`, `step` or `voice`. For checks |

- **Tunes.** `TUNE.A` and `TUNE.B` are in A minor, `TUNE.H` (the way home) is in A major. All are in 6/8 and eight bars long, written as `note:length` in eighths. `CHORDS` has one chord per bar.
- **Arrangements.** `SET` lists for each place the parts in order, the instruments and the speed in seconds per eighth. Letters: `g` guitar, `f` cane flute, `d` drum, `c` castanets, `p` soft pad, `b` bells. A part named `-` has no tune.
- **Instruments.** The guitar is a plucked string calculated once per pitch (Karplus-Strong), the flute two oscillators with breath noise, grace note and vibrato, the bells sound only through the echo.
- **Time.** `playBar(at)` writes one bar into the future and returns its length. `band()` keeps 0.7 s filled.

## How far it is

The tunes and all nine arrangements are written. In the earlier state nobody heard them: the echo was made with the wrong sample rate, browsers refuse that, and the error was swallowed. This is repaired here (a comment in `init()` marks the place), and `start()` now reports an error instead of swallowing it. Since then every button of the page has been pressed and every place rendered without an error. The balance of the instruments and the levels have not been judged by ear.

## Taking it into the game

1. In `game/audio.js` the present guitar is the block `const music = (() => { ... })()`. It only has to offer `start(wait)`. Replace what is inside with the tunes, `SET`, the instruments, `playBar` and `band` from here.
2. Send the instruments to `musicBus` instead of `mus`. The volume is set there already: from the setting, lower in the cave, lower while somebody speaks (`apply`, `duck`, `hush`). The game has an echo of its own on that bus, so `rev` can go. Then connect the bells (`bell`) to `musicBus` as well: they are connected to `revIn` only and would be silent.
3. The context can already exist (`window.INTRO.ctx`, opened by the film before the game). Make all buffers after `unlock()`.
4. Tell the music where the player is. `hear()` in `game/main.js` calls `AUDIO.setPlace({...})` every 15 pictures; add the key there: `'title'` while a stage is shown, `'sea'` while `trip.active`, otherwise `placeKey()`.
5. `placeKey()` also returns `village` and `cove`. Both need a line in `SET`.
6. `night` belongs to the time after the chart has been found (`has('chart')`).
7. Leave out `LEVEL`, `buildBeds`, `life`, `gull`, `drip`, `voice`, `VOICE`, `STEP`.

Some effects have no counterpart in the game and could be used: `goat`, `keeper`, `oar`, `reel`, `whistle`, `arch`, `chain`, `bark`.
