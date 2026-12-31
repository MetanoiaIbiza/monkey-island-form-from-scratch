# How the picture is made

Light, weather, the way from the scene to the screen, and what a phone can bear. How the code is organised is in [code.md](code.md).

- [What it should look like](#what-it-should-look-like)
- [One light for everything](#one-light-for-everything)
- [Stone, sand, plants: scanned surfaces](#stone-sand-plants-scanned-surfaces)
- [Es Vedrà](#es-vedrà)
- [Hours and weather](#hours-and-weather)
- [From the scene to the screen](#from-the-scene-to-the-screen)
- [Quality and speed](#quality-and-speed)
- [Phones](#phones)
- [Rules](#rules)
- [Adding something to the picture](#adding-something-to-the-picture)
- [Looking at the result](#looking-at-the-result)

## What it should look like

Like a photograph taken on the real coast. By day: pale grey limestone, beige sand, dry straw and dull green, deep blue sea that turns green only over shallow sand, a sky that pales towards the horizon. Shade is nearly neutral, never violet. In the evening the light gets warm, but white walls stay white enough to be recognised. What is far is paler and a little bluer than what is near.

Strong colours belong to small things only: the shirt, the boats, a door. In rain and storm the player and the dog must stay easy to see.

Whoever adds a colour should compare it with a photograph of the same thing, not with the rest of the game. Most colours from memory are far too strong.

## One light for everything

`gfx/core.js` is the base of all graphics files. It holds `ENV`, one list of 22 × 4 numbers with everything that light and weather consist of: direction and colour of the sun, colours of the sky, mist, wind, rain, clouds, where the player and the dog stand. Every shader gets this list as `uEnv` and reads it with names such as `E_SUNDIR`, `E_RAIN` or `E_NIGHT`. When the weather turns, only numbers change. No shader is built again and no material has to be touched.

At the start `core.js` also changes parts of three.js itself, so that every ordinary three.js material does the following without any work:

- distant things fade into the air of the hour and the weather
- shadows of the clouds run over it
- rain makes it darker and shinier
- the player and the dog throw a soft shadow where they touch it
- its colours go through the same film curve

This is why the version of three.js is fixed. With another version a warning such as "gfx: three.js changed, not found in …" can appear in the console. Then the part of `core.js` that it names has to be adapted.

## Stone, sand, plants: scanned surfaces

Sand, soil, path, limestone and cliff are scans of real ground (`gfx/scans.js`, files `gx_ground_*`; `_c` is the colour, `_r` height and slope). At the start `gfx/land.js` puts them into the layers of one array texture and adds what a flat scan cannot have: ripples of the wind, beds and gullies of the cliffs. Seaweed and the broad humps are still painted there. If a file is missing, the painted layer of old takes its place and the console says so.

Rock near the camera is read a second time (`rockNear` in `gfx/land.js`): the scan of the cliff at its true size of 5.3 m, laid on from the side the stone really looks to. So steep faces are never drawn out. The slopes, the front of the cliffs and the boulders of the cove all use it.

Each scan has its true size in metres in the list `SIZES`. At high quality the pictures also change their starting point every few metres, so that nothing repeats.

The leaves (`gx_flora_cards`, with the direction of every leaf in `gx_flora_relief`) and wood, plaster, thatch, cloth and metal (`gx_props_skins`) come from scans as well. Where all of them are from stands in [CREDITS.txt](../game/CREDITS.txt).

The wild plants (`gx_flora_wild`: cane, oleander, asphodel, fennel, lavender, thistle, fern, rockrose, ivy, the boughs of the pines and the needles on the ground) were grown by a script, see `sources/scenery/flora_wild/`. All of them are drawn by one list of cards in `gfx/wood.js`, so the whole kingdom costs four draw calls. Which kind likes which ground stands in `plantWild()`; groups placed by hand stand in `GROUPS`.

The pine wood round the spring is planned in `gfx/woodplan.js`, in plain numbers without three.js. The trunks and their walls, the needles on the ground, the thin meadow under the crowns and the gap towards Es Vedrà all ask the same functions `woods()` and `outlook()`. Savins, wild olives and tamarisks (`WILDTREES`) stand in the same file, and `filmed()`: where the camera flies in the films of the five lookouts no crown may stand. Measured at six places, the wood and the wild plants cost 1 to 8 % more triangles at medium quality and 3 to 14 % at high, the most in the wood itself.

The same file holds `BLOOMS`, the three spring meadows, where poppies, daisies and crown daisies stand so close that they colour the slope: `[x, z, half width, half depth]`. The ground, the grass and the flowers of `gfx/flora.js` ask `blooms()`. Bushes make room for them; ways and walls cut their edge. Their flowers are drawn up to about 38 m away, elsewhere the ring of flowers ends earlier.

## The figures

`gfx/people.js` says how skin, hair, coat and cloth take the light. Three files add what one sees from near:

- `gfx/figures.js`: the list `CUT` says for each garment whether its picture holds folds, how fine it is woven and where it hangs loose. On the trousers two sets of folds lie in two pictures that were read anyway; hip and knee decide between them.
- `gfx/fur.js`: near the camera the dog gets thin layers of fur, all in one draw call. How many and up to what distance stands in `SHELLS` and `NEAR` (low, medium, high). Its shadow is drawn from a seventh of the triangles, which pays for the layers. The layers have a light shape of their own (`assets/dog_fur.json`) that lies closer to the body than the hair is long: a coarser one cuts through the coat and leaves grey patches. Paws, ears and face get no layers. The soft edge (`EDGE`) is a pattern that changes with every picture, not `alphaToCoverage`: `gfx/post.js` reads the alpha channel of solid things, and edges by coverage get dark lines in the shade.
- `gfx/hair.js`: the same for the short hair of the player.

A picture of a figure can get lost on the way, for example when a phone changes from one mast to the next. `gfx/mend.js` asks for it a second time, and if it still does not come, a plain one of one point takes its place: the trousers are then plain blue instead of invisible.

The models of the figures keep their points as whole numbers, the node of each mesh holds the scale. `transformed` in a shader and `getVertexPosition` therefore are not metres. Use `METRE` and `at()` from `gfx/figures.js`, or a movement of some centimetres is invisible.

`gfx/living.js` moves what the clips leave stiff. It takes its turns out again before the clips run, so nothing adds up. With reduced motion only breath and the feet on the ground stay.

### Trees and bushes

Pines, stone pines, savins, bushes and the trees people have planted (olive, fig, carob, almond) are grown, not modelled. `gfx/crownplan.js` is pure maths: a trunk that forks, limbs, side branches, and on each branch the boughs of needles, with how much sky every bough sees (`shade()`). There are 16 kinds in its list `TREES`. `gfx/crowns.js` draws them:

- All shapes lie in one table (a picture of numbers, `uTree`). The vertex shader reads the kind of each tree out of it, so all kinds that stand in one crowd are one draw call.
- A bough is a card with a picture out of `gx_crowns`: single needles, drawn four times larger and then made smaller. It is fixed to its branch and only turns round it to the eye, so a branch keeps its shape when one walks past.
- The light comes from the front, through the leaf (strongest when one looks into the sun), from the sky and from the ground. Inside the crown it gets darker because less sky is seen there, nothing is painted black. For the shadow map a crown has fewer, larger boughs (`dark` in `CROWDS`) and `dense` says how much light they hold back: the pine wood lets sun spots through to its floor.
- Further away a tree becomes a picture of itself (`gx_pines`, `gx_bushes`, four views and their mirrored backs). The change takes 5 to 8 m, point by point, so nothing jumps. The table `CROWDS` says where it happens and how many boughs each quality draws.
- `dress.coast()`, `dress.wood()` and `dress.bushes()` choose the kind for each place. Only the tamarisks (kind 6 in the list of the planted trees) are still drawn by `flora.js`. Trees stand exactly where they stood, because their trunks are walls. Bushes get smaller neighbours where the ground is good, so they grow into thickets; paths, houses and keys stay free.

`sources/scenery/crowns/` draws the pictures. It reads `crownplan.js` as well, so who changes a tree there has to run `bake.py` again, otherwise the tree in the distance is another one than near by.

## Es Vedrà

The rock is one mesh (`gfx/vedra.js`), carved by scripts from real elevation data. Four things are calculated beforehand and lie in pictures: colour (`gx_vedra_skin`), direction of the surface and openness (`gx_vedra_form`), and the shadows of the sun at four heights (`gx_vedra_light`), between which the game blends. Phones load smaller files that end in `_m`. The crossing (`gfx/crossing.js`) shows the part around the cave with finer stone, but takes colour and light from the same pictures, so there is no seam. The painted pictures are smeared on the flat scree at the right foot. When the camera is closer than about 200 m, only their soft version counts there, and stones and bushes come from the pictures of the cliffs and the noise. Close to the gate `gfx/crossing.js` lays a finer picture over the stone; the real direction of the surface decides from which side it is laid on, otherwise walls and roof show long streaks.

In the evening the real sun stands behind the rock. The light on it is moved round to the left on purpose, otherwise it would only be a black shape.

If one of the files is missing, a plain grey mountain appears and the game goes on.

### The sea before the beach

Everything about the water is worked out in `gfx/sea.js`, in one draw call. The small waves of the last 30 m come from one phase (`uBeat.x` plus noise plus the distance to the shore): the vertex shader lifts the water, the fragment shader takes the same phase and works out slope, glassy front, white water and the lace that stays behind, so nothing needs a texture of its own. `ROOT`, `LEAN` and `CREST` at the top of the wave functions say how close the waves follow each other and how far they lean. **`SEA.heightAt` in JavaScript has to give the same height as `seaAt` in the shader**, or the boat and the swimmer do not lie on the water.

Two small pictures are painted once at the start: the ripples, and one with the lace of foam (red) and the net of light on the sea floor (green, a grid of light rays that a wavy surface bends). How much foam there is (`cov`, 0 to 1) and where it is (the lace) are kept apart; the lace is spread evenly, so `cov` .5 means half of the water is white. At night `uGlow` lets tiny animals shine blue where the water is stirred up. `gfx/spray.js` throws up water at the foot of cliffs and rocks, only when the sea is rough (`E_WAVES` above .4), in one draw call for all of it. The white water that runs up the foot of a wall is painted on the wall itself (`WALL_PAINT` in `gfx/land.js`), so nothing see-through is added.

Water that is only a hand deep (`shoal`) lies still and mirrors the sky without much colour, so people and boats are seen in it. The wet sand above it belongs to the ground: `shoreWet` in `gfx/land.js` works out from the same waves how long ago the last one left, and lets the sand shine and dry.

What lies in the water needs an edge, or it looks pasted on: `off` is the way to the hull of our boat or of one of the two nearest boats at anchor (`gfx/boats.js` reports them with `SEA.moor`), `corps` the way to the body of a swimmer. Both bring ripples, a seam of foam and shade.

## The land behind the land

The piece of the island one can walk on ends about 230 m inland. What lies behind it is `gfx/farland.js` (the shape: ridges up to Sa Talaiassa, capes, woods, all calculated) and `gfx/faraway.js` (what is drawn: hills, tree cards, white farms, a church, the Bledes in the west, Formentera in the south-east, sails, thin smoke). The far ground starts exactly at the height of the near ground, so there is no edge. It takes its colour from the same air as everything else (`envHaze` and `envVeil` in `gfx/air.js`), and adds a little of its own from ridge to ridge. That makes about 45 000 triangles in three draw calls (28 000 on phones), plus one call with 10 000 (7 000) in the mirror of the sea for the coasts and sails.

The tree cards (`gx_far_trees`) are pictures of the game's own trees, made by `sources/scenery/far_trees`.

## Hours and weather

**The colours** of light and sky stand in one file, `gfx/looks.js`:

| Table | What it holds |
|---|---|
| `TIMES` | A clear day at five times: `day`, `late`, `dusk`, `blue`, `night` |
| `GOLD` | Every weather in the golden evening: `clear`, `windy`, `mist`, `rain`, `storm`, `after` (just after the rain) |
| `CHANGE` | Which colour a weather takes on at any other time. The rest is worked out from the two tables above |
| `FIX` | Corrections of single looks by hand |
| `CAVE` | Inside the rock |

Colours are written as on a web page. `['#ffbd7a', 1.8]` is that colour, 1.8 times as bright.

**The hour** is a number from 0 to 1:

| 0 – .38 | .54 | .68 | .84 | .9 | 1 |
|---|---|---|---|---|---|
| day | late afternoon | golden hour | dusk | blue hour | night |

It follows the story (`storyTime()` in `main.js`): .05 at the start, .34 once Tomeu has the oar, .58 once he has the lantern, .70 to .94 during the boat trip, .88 in the cave and 1 when the chart is found. Every finished side quest moves it on by .025, but not past the next chapter. In the settings the player can choose a fixed hour. The title always plays in the golden hour, the way home and the last picture under the first stars (`EVENING` in `duo.js`).

**The weather** (`gfx/weather.js`) changes by itself in the order of the list `DAY`: clear, windy, rain, storm, after the rain, clear, mist and so on, 35 to 95 seconds each. A change takes about half a minute. First comes the wind, then the clouds, then the rain, and they leave the other way round. The ground gets wet within seconds and dries within minutes. The settings can fix the weather too.

**The sky** (`gfx/sky.js`) is a dome with one shader. The clouds come from three photographed skies (`gx_sky_photo_fair`, `_many` and `_deck`). The pictures hold only how bright and how thick a cloud is. Sun, evening red and lightning are added by the shader. Their transparency must be saved without loss (`alpha_quality` 100), otherwise thin clouds get borders like on a map. Four lights come from it: the sun or the moon with a shadow, the light of the sky from all around, a soft light from behind, and a small picture of the sky for reflections. That picture is only made again when the look has changed, and not twice within two seconds, except when the light jumps from one frame to the next.

## From the scene to the screen

1. **Shadows.** One shadow map. It covers a field 60 m wide in front of the camera (at "Max" 88 m, on phones 68 m) and moves in whole shadow pixels, otherwise the edges would swim. What lies further away still stands in the shade of its trees and houses: `gfx/farshade.js` draws once, from above, how high every crown and roof is, and `gfx/land.js` works out from it where the sun is covered, together with the shade of the hills, whenever the sun has moved. That costs nothing per picture.
2. **Mirror of the sea.** The world is drawn once more, seen from below, but only the things that are marked for it. Left out at low quality, and when no sea is in the picture. More than 45 m inland every second picture is enough.
3. **The world**, with its real brightness (half float) and its depth. Solid things come first, then the sky, only where nothing covers it.
4. **Up to five small passes** (`gfx/post.js`):

| Pass | Size | What it does |
|---|---|---|
| `soft` | half | Shadow in corners and under things, shafts of light |
| `lens` | half | Blur, only when something is out of focus, for example in a conversation |
| `join` | full | Joins the picture with the ones before. Every frame is shifted by a part of a point, so edges, grass and leaves become smooth |
| `glow`, `wide` | quarter | Light that spreads from bright places |
| `last` | full | Sharpens, adds the glow, develops the colours (`gfx/grade.js`), adds a little grain |

`soft` and the glow take turns while something is out of focus, so there are never more than five.

At low quality, or if the graphics chip cannot draw half-float pictures, step 4 falls away. The materials then draw straight to the screen and develop the colours themselves. Both ways use the same code for this, so the colours are the same.

Behind a menu only every third picture is drawn.

## Quality and speed

The player can choose four levels. A phone starts with medium, a computer with high. `GFX.level` is 0, 1 or 2. "Max" is for strong devices, and nobody gets it without choosing it: it is level 2 with `GFX.max`, so whatever knows only three levels treats it like high. Shaders ask `E_LEVEL > 2.5`.

| | Low | Medium | High | Max |
|---|---|---|---|---|
| Points per CSS pixel, at most | 1 | 1.6 | 2 | 1.5 to 2.5, up to 8.3 million in all |
| Shadow map | 1024 | 1024 | 2048, on phones 1024 | 4096, on phones 2048, drawn for every picture; sharp near the thing, soft far from it |
| Sea mirrors | only the sky | also the land | also the land, sharper | sharper still, new in every picture on phones too |
| Passes of step 4 | none | yes | yes, with more samples | as high, on computers corner shadows, shafts and blur in full size |
| Drops of rain | 2400 | 4600 | 5800 | 5800 |
| Tufts of grass near the player, per square | 40 | 74 | 96 | 130, and all rings reach a third further |
| Bushes and single trees become pictures from | 22 and 34 m | 34 and 46 m | 60 and 90 m | 90 and 140 m |
| Pines of the wood become pictures, wild plants simple shapes from | 24 and 16 m | 36 and 24 m | 70 and 40 m | 110 and 58 m |

Underneath works an automatic control (`speedControl()` in `gfx/post.js`). It measures the real time per frame and moves along this ladder:

| Step | 0 | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| Points per side | 1 | .88 | .77 | .77 | .68 | .58 |
| Corner shadows and light shafts | full | full | full | half | none | none |
| Distance up to which plants and rocks are drawn | 1 | 1 | .9 | .8 | .7 | .6 |

More than 23 ms per frame is too slow: one step down, or two if it is much too slow. Less than 18.4 ms for about ten seconds: one step up. If a step up turns out too heavy it is taken back, and the next try waits longer. If going down does not help at all, the display itself is slow, for example because the phone saves power, and the full picture comes back.

If "Max" has to stay on the lower half of the ladder for 45 seconds, or if the control has given up although fewer than 25 pictures a second come, the game says once, in a friendly line, that high may run more smoothly. It never changes the setting by itself.

With one exception: a phone that runs out of memory closes the page, and would do it again at every start. So a mark is set while a phone runs at "Max" or high (`maxMark` in `gfx/core.js`) and taken away when the page is left in good order. If the mark is still there at the next start, the game goes back and says so once: from "Max" to the level that was set before it, from high to medium (`stepDown`). The same happens if the phone takes the graphics chip away from the page at "Max". `tests/run.sh job n:n_safe:crash n:n_safe:control` plays all of this through.

## Phones

A device counts as a phone if a finger is its main pointer or if the window is narrower than 700 points (`MOBILE`, `LITE` in `gfx/core.js`). `?full=1` in the address gives it the models, textures and shapes of a computer; the quality stays as it is in the settings. On a phone:

- the shadow and the mirror are drawn in turns, each in every second picture
- a shadow is softened with 4 samples instead of 17
- the islanders have lighter models, and some textures of the figures, the ground, the clouds, the leaves and Es Vedrà come in half the size. Their file names end in `_m`, [sources/scenery](../sources/scenery/README.md) makes them
- textures of the figures are at most 1024 points wide (512 at low quality), the player's skin twice that, boots and trousers half of it
- skin and cloth use a simpler material
- the land and the rocks are built from fewer triangles
- islanders are drawn up to 75 m away instead of 160 m

A phone that tells the page it has 6 GB of memory or more, and whose player has chosen "Max", gets the full pictures from the next start on (`RICH` in `gfx/core.js`). The lighter shapes stay. In the app the full pictures are not there, so `android/build.py` turns `FULL` in the same file off and nobody asks for them.

What a whole picture costs, with shadow, mirror and all passes, on a phone at medium and on a computer at high quality:

| Place | Phone: draw calls | Phone: triangles | Computer: draw calls | Computer: triangles |
|---|---|---|---|---|
| Beach | 80 | 231,000 | 124 | 498,000 |
| Beach, looking along the sea | 167 | 346,000 | 213 | 717,000 |
| Bar | 100 | 302,000 | 127 | 547,000 |
| Village | 138 | 437,000 | 214 | 922,000 |
| Pine path | 132 | 378,000 | 207 | 861,000 |
| Watchtower | 87 | 316,000 | 120 | 613,000 |
| Quarry | 80 | 252,000 | 102 | 448,000 |
| Cove | 95 | 299,000 | 119 | 455,000 |

The memory of a phone is small, and the browser closes a page that takes too much of it. Medium takes about 290 MB on the graphics chip. So at "Max" a phone gets the full pictures of figures, trees, sky and rock, but keeps the smaller pictures of the ground and the half-size passes, and it has two samples per point instead of four. The passes alone are measured by `tests/game/n_safe.js memory`.

The places inland, measured one after the other in the same way, as an average over several pictures because the shadow and the mirror take turns. The two known places are there to compare with:

| Place | Phone, low: calls | triangles | Phone, medium: calls | triangles | Computer, medium: calls | triangles | Computer, high: calls | triangles |
|---|---|---|---|---|---|---|---|---|
| Village, for comparison | 101 | 275,000 | 119 | 339,000 | 161 | 592,000 | 161 | 656,000 |
| Pine path, for comparison | 105 | 317,000 | 125 | 440,000 | 150 | 649,000 | 151 | 716,000 |
| Ses Païsses | 95 | 272,000 | 107 | 343,000 | 126 | 526,000 | 126 | 594,000 |
| Pine spring | 103 | 282,000 | 109 | 348,000 | 131 | 518,000 | 130 | 582,000 |
| From the spring to the sea | 127 | 385,000 | 176 | 498,000 | 213 | 775,000 | 213 | 822,000 |
| In the pine wood | 143 | 341,000 | 176 | 463,000 | 215 | 747,000 | 214 | 809,000 |
| Meadow below Ses Païsses | 118 | 405,000 | 191 | 564,000 | 238 | 849,000 | 239 | 924,000 |
| Hidden orchard | 87 | 303,000 | 98 | 363,000 | 116 | 528,000 | 117 | 577,000 |

Two kinds of views are the heaviest: over the meadow, with dense grass and flowers in front and Ses Païsses behind, and out of the wood, where the sea, Es Vedrà and the far hills stand between the trees all at once. What keeps them in bounds: pines and wild plants become simple early (table above), the loose stones lie in heaps of 62 m so that only those in sight are drawn, the spring throws the shadow of a few plain boxes, more than 45 m inland the sea mirrors only in every second picture, and the donkey is not drawn from more than 150 m away.

The photographed surfaces changed these numbers by less than 5 %. What they do cost is download (about 7.7 MB more on a computer, 2.7 MB more on a phone) and memory for textures, and at high quality 5 to 15 % more time per picture.

Whoever adds something can compare with these numbers. In the tests `__g.renderer.info.render` holds them after each picture.

## Rules

- **No new shaders during play.** Building one stops the picture for a moment. `warmUp()` builds all shaders of the world behind the loading picture, and those of the cave after twelve seconds of play. So put everything into the scene at the start and switch it with `visible` or with numbers. Lights are the exception: a different number of lights builds every material again, so a lamp that goes out keeps its place and gets `intensity = 0`.
- **At most 16 textures in one shader.** More do not work on every phone. The shadow map, the reflections and the noise count too. Today no shader uses more than nine.
- **At most 15 varyings.**
- **Nothing new per frame:** no new objects, arrays or materials, no large buffers sent to the graphics chip. Rain, leaves, waves and cloth move in the vertex shader.
- **Many equal things are one draw call.** Use instances, or `Batch` in `gfx/props.js`, which joins the parts of a thing into one mesh.
- **Large transparent surfaces cost most** on a phone, more than triangles.
- **Time is wrapped before it goes into `sin`:** `sin( fract( E_WINDT * .21 ) * 6.2831853 + phase )`. Phones calculate with less precision, and the movement would start to jitter after some minutes.
- **No undefined numbers.** Write numbers with a point, no `pow` of something negative, no division by zero, no `normalize` of a vector without length, no `isnan`. One such point spreads into a black or white patch, because later passes make smaller copies of the picture.
- **Transparent things have a fixed order** (`renderOrder`): sea 1, foam 2, boat trip 2 – 5, small water and glass 6, curtains of rain, wind and lightning 7 – 9, marks over heads 10, flames, finds, mist and leaves 11 – 14, sparks 20, dust in the air 30, halos of the lamps 32, goal sign 52, splashes and rain 940 – 950. Solid things need no number, only the sky has 900: it is the last of them. The plants of `crowd()` have −2 (near) and −1.9 (far): they come first and the nearest of them first, so what lies behind a crown is not worked out for nothing. In the pine wood that took 10 to 15 % off a picture; the leaves are cut out, not blended, so nothing looks different.

## Adding something to the picture

**Where.** Every graphics file has a function that `boot()` in `main.js` calls once. Add yours there, after `flattenPlaces()`, because only then `H(x, z)` gives the final height, and before `sortLayers(world)`.

**Tools**, all from `gfx/core.js` except one:

| Name | What it does |
|---|---|
| `mirrored(o)` | The sea shall mirror this thing. Only large things near the coast need it |
| `addTile(world, o, far)` | Puts a thing into the world that is not drawn when it is further away than `far` metres |
| `inTiles(list, size)` | Divides points into squares, so that each square can be one draw call |
| `seeded(n)` (`gfx/terrain.js`) | Makes a source of random numbers that are the same on every start: `const rnd = seeded(7)`, then `rnd()`. Use it for everything that is placed, not `Math.random` |
| `every((dt, time) => …)` | Runs once per frame |
| `pickQ(low, medium, high, max)` | One of the values, by quality. Without a fourth, "Max" gets the third |
| `GFX.on((level, max) => …)` | Runs now and whenever the quality changes. `max` is true at "Max" |

`sortLayers(world)` runs once: layer 0 is what the sea mirrors, layer 1 is the rest. A thing that is added later has to set its layer itself, `o.layers.set(1)`.

**A solid thing** takes an ordinary three.js material. If it moves, change the vertex shader and give the material its own key. three.js uses this key to decide which materials may share a shader:

```js
// gfx/flag.js, a new file
import * as THREE from '../lib/three.js';
import { envUniforms, mirrored } from './core.js';
import { H } from './terrain.js';

// a cloth that hangs from its left edge and moves in the wind of the game
export function buildFlag(world, x, z) {
  const cloth = new THREE.MeshStandardMaterial({ color: '#b8402c', roughness: .9, side: THREE.DoubleSide });
  cloth.onBeforeCompile = s => {
    s.vertexShader = s.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>
      transformed.z += sin( fract( E_WINDT * .21 ) * 6.2831853 - position.x * 5. ) * .1 * position.x;`);
  };
  cloth.customProgramCacheKey = () => 'flag';
  const flag = new THREE.Mesh(new THREE.PlaneGeometry(1.2, .8, 16, 4).translate(.6, 0, 0), cloth);
  flag.position.set(x, H(x, z) + 2, z); flag.castShadow = flag.receiveShadow = true; world.add(mirrored(flag));
}
```

**Light, water, smoke** need an own shader. This is the frame it needs. `envUniforms()` hands over the values of the game, `fog: true` and the includes switch on the air and the film curve. `ENV_GLOW` says that the shader adds light; without it the glow would turn into haze in the distance. Colours in a shader are linear: `new THREE.Color('#ffb070')` converts them.

```js
// gfx/flag.js, at the end
// a soft light that always faces the camera and is brighter at night
export function buildGlow(world, x, y, z) {
  const glow = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: true, defines: { ENV_GLOW: '' },
    uniforms: envUniforms({ uColour: { value: new THREE.Color('#ffb070') } }),
    vertexShader: `
#include <common>
#include <fog_pars_vertex>
varying vec2 vAt;
void main() {
  vAt = position.xy * 2.;
  vec4 mvPosition = modelViewMatrix * vec4( 0., 0., 0., 1. ); mvPosition.xy += position.xy * 1.6;
  gl_Position = projectionMatrix * mvPosition;
  #include <fog_vertex>
}`,
    fragmentShader: `
#include <common>
#include <fog_pars_fragment>
uniform vec3 uColour;
varying vec2 vAt;
void main() {
  float near = max( 0., 1. - length( vAt ) );
  gl_FragColor = vec4( uColour * near * near * ( .3 + 1.7 * E_NIGHT ), 1. );
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}` });
  const o = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), glow);
  o.position.set(x, y, z); o.renderOrder = 12; world.add(o);
}
```

Useful functions in own shaders: `envSky( direction )` is the colour of the sky there, `envCloud( vWpos )` the shadow of the clouds, `uNoise` a tile with soft clouds (r), billows (g), fine grain (b) and white noise (a).

**In front of the player.** Plants, roofs and cloth between the camera and the player dissolve. A material takes part if its shader asks `hides( 1. )` and discards the point, see `GLSL_SEE` in `gfx/core.js` and its use in `gfx/flora.js`. The points are taken away in a pattern that is another one in each picture (`E_TURN`), and joining the pictures turns it into smooth glass. Every new point pattern should add `E_TURN` to its noise: it is 0 wherever pictures are not joined (low quality, heavy rain).

**The light of the cave** is calculated once and lies in a picture. It fits exactly one shape. After a change of `caveShape()` or `LIGHTS` in `gfx/cave.js` it has to be calculated again, see [sources/scenery](../sources/scenery/README.md).

## Looking at the result

Add these to the address of the game:

| Switch | What it does |
|---|---|
| `?wx=rain` | Starts in this weather and keeps it: `clear`, `windy`, `mist`, `rain`, `storm`, `after` |
| `?full=1` | A phone gets the models, textures and shapes of a computer |
| `?adapt=0` | The automatic control stays off |
| `?nohalf` | As if the graphics chip had no half-float pictures |
| `?test=nointro` | No film |
| `#preview` | Straight into the game. Together with `?at=x,z,yaw` at a certain place, with `?look=hero`, `dog`, `tomeu`, `pepa` or `bruno` close to a figure |

For example `http://localhost:8080/?wx=storm&at=-140,0,-.7#preview`. The hour is chosen in the settings of the game.

`tests/game/g_shot.js` and `tests/game/n_look.js` take pictures without a screen while the small web server runs, see [tests](../tests/README.md#pictures-and-loading-times). Look at every change in the golden hour, at night and in a storm, on a wide and on an upright screen.
