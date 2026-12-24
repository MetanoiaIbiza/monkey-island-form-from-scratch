# Chart

Grandfather's chart as the thread of the whole game. The map shows a coast in brown ink that stays faint where the player has not been yet. The last page has one blank corner, and the player signs it with a finger or the mouse. The end card shows the signed page.

The present game has a detailed sea chart (`game/gfx/map.js`) that is complete from the start, and an ending with texts and a 3D picture of the pair. Nobody signs anything there.

## Look at it

From the root of the repository: `node tools/serve.js . 8080`, then open `http://localhost:8080/drafts/chart/look.html`. The page draws everything with the land of the present game. `?found=beach,bar` shows only these places as finished. The box on the last page can be signed.

## The files

- `chart.js`: the drawing, no imports.
  - `makeChart({ H, distPath, t, found, done })` returns `draw(g, w, h, tall)` for the big map (lying or, for phones, standing), `base()` for a small copy with 2.4 pixels per metre, and `stale()`, to be called when something was found. `found(key)` says which places are finished.
  - `drawNote(g, w, h, words)`: the old chart that starts the story, with one line of handwriting.
  - `drawLast(g, w, h, { sig, name, label, person, dog })`: the last page. `sig` is a list of strokes, each a list of points from 0 to 1 inside the box `SIGBOX`. Without strokes `name` is written there. `person` and `dog` draw two small figures on top of the rock.
- `maps.js`: compass map in the corner and big map, both from `makeChart`.
- `signing.js`: the page to sign and the end card.
- `page.html`, `texts.js`: styles, elements, texts.

## How far it is

The drawings run and were checked on the page above: big map on a wide screen and on a phone, small copy, note, last page signed with a mouse, last page with a name. The signing, the way home behind it and the end card were played through in the earlier state.

## What has to be adapted

1. **The edges of the map.** `makeChart` draws x from -312 to 162 and z from -112 to 102. The present island is larger: `AREA` in `game/gfx/terrain.js` goes to z 230. The village is inside the drawn part, but its houses, the jetty and the cove have no small pictures and no part in `ZONES`. Church, houses and mill stand at `SPOTS`, the jetty at `JETTY`, both in `terrain.js`.
2. **The place of the drawing.** The game builds its map once in `boot()` (`mapBase = paintMap(mapC)`) and again for the big map (`renderBigMap`). To let it grow with the journey, call `stale()` from `discover()` and draw again. `game/gfx/map.js` is far more detailed than `chart.js`; the simplest way to the same idea is to keep it and to cover the unknown parts with faint paper.
3. **The ending.** In `keeperRiddle()` the right answer calls `add('chart')` and then `showEnd()`. `ending()` belongs between the two. Add `'sign'` to `SCREENS`. The present `endP1` tells that the name has just been written; with signing, the text of this draft belongs on the page to sign.
4. **The save.** `S.sig` and `F.done` are new. `tidy()` keeps unknown fields, so older saves stay fine; it should check that `S.sig` is a list of strokes, each a list of `[x, y]` pairs of numbers. A save with the chart but without `F.done` goes back to `ending()` when it is loaded, see the last line of `signing.js`. Saves of players who finished the present game also look like that: decide whether they may sign later.
5. **The end card.** The present one has a stage with the pair (`#endView`) and the buttons `#endBack` and `#again`. The signed page can take the place of the picture or stand below it. The text `endNoHappy` (in `../films/texts.js`) is only needed if somebody could finish without the dog, which is no longer possible.
6. **Reduced motion.** `CALM ? 1 : ...` in `signOk` becomes `CALM.matches ? 1 : ...`.
7. **The small figure** on top of the rock wears a red cap. It belongs to the first figure of the game; draw the present one.
8. Sounds: `snd.play('sign')` was the scratch of a pen. The game has a recorded one, `AUDIO.play('upd')`.
