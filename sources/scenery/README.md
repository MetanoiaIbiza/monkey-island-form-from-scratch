# Clouds, cave, leaves and the versions for phones

Pictures of the game that are calculated by scripts, and the lighter files for phones. Nothing here was drawn by hand. The ground, the clouds, the plants and the surfaces of wood and plaster start from photographs and scans of Poly Haven (CC0), listed in `game/CREDITS.txt`; everything else is calculated.

| In `game/assets` | Folder | What it is | Takes |
|---|---|---|---|
| `gx_vedra*` | `vedra/` | The rock Es Vedrà with its colours, surface and shadows, see its own README | – |
| `gx_ground_*.webp` | `ground/` | Scanned sand, soil, path and stone | – |
| `gx_sky_photo_*.webp` | `sky_photo/` | Clouds of photographed skies | – |
| `gx_flora_cards*`, `gx_flora_relief`, `gx_props_skins` (`.webp`) | `flora_photo/` | Leaves and bark; wood, plaster, thatch, cloth, metal | – |
| `gx_orchard_leaves`, `gx_orchard_relief` (`.webp`) | `orchard/` | Twigs of orange, fig, vine and pomegranate and their fruit, for the hidden orchard. `leaves.py` calculates them, only the grasses come from `gx_flora_cards` | 15 seconds |
| `gx_sky_*.webp` of old | `sky/` | The painted clouds. The game does not use them any more | 1.5 minutes |
| `gx_cave_*.webp` | `cave/` | Rock, net of light on the water, stone door and paving of the cave, and its light | 1.5 minutes |
| `gx_flora_wild`, `gx_flora_wild_m`, `gx_flora_wild_r` (`.webp`) | `flora_wild/` | Wild plants, boughs of pine, needles and bark; `_m` is the size for phones, `_r` the direction of the leaves | 2 minutes |
| `gx_crowns*`, `gx_pines*`, `gx_bushes*` (`.webp`) | `crowns/` | Boughs of pine, savin, mastic and rosemary, needle by needle; pictures of the grown trees and bushes for the distance. `_m` for phones, `_r` direction and thickness of the leaves | 3 minutes |
| `gx_flora_leaves.webp` | `flora/` | The calculated leaves. The game does not use them any more | 15 seconds |
| `tower_m`, `vedra_m` (`.gltf.json`), `hero_A_24_m`, `hero_A_35_m`, `dog_2_m` (`.webp`) | `phone/` | Smaller models and textures. `main.js` and `duo.js` load them on phones, except `tower_m` and `vedra_m`, see below | 5 seconds |
| `gx_spring_leaves.webp` | `spring/` | Fern, maidenhair, ivy, mint, grass and moss of the spring | 20 seconds |
| `icon_jug.webp` | `jug/` | The jug of spring water in the bag | 10 seconds |
| `icon_ball.webp` | `ball/` | The leather ball in the bag | 10 seconds |
| `gx_far_trees.webp`, `gx_far_trees_m.webp` | `far_trees/` | Trees and bushes for the far hills, pictures of the game's own plants with their openness and direction | 1 minute |
| (colours in `game/gfx/looks.js`) | `colours/` | Helper: which colour has to be written there to get a wanted one on the screen | – |

## What you need

- Python 3.12 or 3.13 with numpy 2.5.5 and Pillow 13.0.0. The environment of `sources/models` has both
- `cave/`: gcc, and Node.js 22.15 or newer. `build.sh` loads three.js 0.170.0 (MIT) from registry.npmjs.org
- `phone/`: Node.js with the packers in `sources/npmtools`, installed there with `npm ci`: gltfpack (MIT), glTF Transform (MIT), sharp (Apache-2.0)
- `ball/`: Playwright with its Chromium, as for the tests (`tests/README.md`)

```
sources/setup.sh                                    # once: makes /tmp/vedra point to this repository
cd /tmp/vedra/scenery
python3 -m venv venv && venv/bin/pip install numpy==2.5.5 Pillow==13.0.0
export PY=$PWD/venv/bin/python
sky/build.sh                                        # or only some: sky/build.sh fair high
cave/build.sh
flora/build.sh
phone/build.sh
```

Every `build.sh` writes into `tmp/` in its own folder, or into another one if `OUT` is set. The game stays as it is until you copy the finished `.webp` and `.gltf.json` files to `game/assets`.

## Clouds: `sky/`

No picture of a cloud with fixed light, but numbers from which the shader in `game/gfx/sky.js` works out the light of any time of the day. The table at the top of that shader says what red, green and blue mean in each picture.

1. `tower.py`, `fair.py` pile up soft balls in a box and send light through it from the left and from the right (`vox.py`). `high.py`, `deck.py`, `torn.py` do the same with flat layers seen from below, as tiles (`slab.py`)
2. The results are exact numbers, `*_raw.npz`. `pack.py` turns them into the pictures of the game and prints how much is lost
3. `fine.py` works finer bulges into `fair` and into the towers. The towers become four pictures, because they need twice the resolution

**The towers.** `vox.py` was improved after the towers of the game had been calculated, so `tower.py` now makes towers that are alike but not the same. That is why their numbers are kept here as `tower_raw.npz`, and `build.sh` uses them. `NEW=1 sky/build.sh tower` calculates new ones.

## Cave: `cave/`

| File | What it does |
|---|---|
| `detail.py` | `gx_cave_rock`: wet limestone, a tile |
| `net.py` | `gx_cave_net`: the net of light that small waves throw on the rock, two patterns |
| `door.py` | `gx_cave_door`: relief of the stone door with its four sockets |
| `slabs.py` | `gx_cave_slabs`: old paving, a tile of 4 x 4 m |
| `shape.mjs` | Asks `game/gfx/cave.js` for the shape of the cave and writes it as numbers |
| `trace.c` | Follows light rays: how much of the sea, the beam from the ceiling, the lamp and the passage arrives at every corner of the rock, with shadows and reflections between the walls |
| `pack.py` | Puts this light into `gx_cave_light_*.webp`, without loss |

The light picture belongs to one exact shape. When `caveShape()` or `LIGHTS` in `cave.js` has changed:

1. give the picture a new name in `LIGHT_PICTURE` in `cave.js`, so that nobody gets the old one out of a cache
2. run `cave/build.sh`, it reads that name
3. copy the new picture to `game/assets` and delete the old one

If the picture does not fit, the game leaves it out and says so in the console: "the light picture does not fit the shape any more, run bake/bake.sh". That means `cave/build.sh` here.

For a quick look: `cave/build.sh 24` takes 24 rays for each corner instead of 128.

## From photographs: `ground/`, `sky_photo/`, `flora_photo/`

These scripts have no `build.sh`: first the materials named in `game/CREDITS.txt` have to be downloaded from polyhaven.com by hand.

- `ground/prep.py`: the first lines say which files it wants. Makes even what is lighter on one side, gives each material its colour and packs height and slope
- `sky_photo/clouds.py`: takes the clouds out of an HDR photograph of the sky (needs scipy). `sky_photo/ship.py` writes the final files. The transparency has to keep all its steps, otherwise thin clouds get visible borders
- `flora_photo/`: `run.js` with `cards.js` draws the plant models as flat pictures, `save.py` and `pack.py` join them; `skins.py` packs the surfaces

## Wild plants: `flora_wild/`

`grow.js` lets eleven plants grow from a few rules (how often a stem divides, how leaves sit on it, where flowers open) and draws each of them flat, once in colour and once as the direction of its leaves. `pack.py` puts them into one picture of 1024 points and adds the strip of bark from the scan in `gx_flora_cards`. `flora_wild/build.sh <folder>` does both; it needs the packages of the tests (Playwright, three.js) and Python with Pillow and numpy. Where each plant lies in the picture stands in `CUT` in `game/gfx/wood.js`.

## Trees and bushes: `crowns/`

Three steps, all in Python with numpy and Pillow, the drawing itself in C (gcc). `<work>` is any folder for the files in between (about 400 MB while it runs), `<bark>` a folder with `diff.jpg` and `nor_gl.jpg` of the texture Pine Bark from polyhaven.com (CC0).

    python3 grow.py <work>              # lets the boughs grow, needle by needle
    python3 pack.py <work> <bark>       # gx_crowns: seven boughs and the bark
    python3 bake.py <work>              # gx_pines, gx_bushes: pictures of whole trees, grown by game/gfx/crownplan.js (needs Node.js)

Who changes a tree in `crownplan.js` only needs the last step.

## Leaves: `flora/`

One picture for all plants: pine, juniper, mastic, rosemary stems and bark. Red is brightness, green flowers and twigs, blue the light that shines through, transparency the shape. The colours of each plant stand in `game/gfx/flora.js`. `flora/tmp/leaves_look.png` shows the leaves for a check.

## Versions for phones: `phone/`

`build.sh` holds the list: how many triangles stay and how large the error may be. `pictures.py` halves six large textures of the figures. Run it again after every change of the full files. It also makes the lighter textures of the player and the dog.

## Ball: `ball/`

Draws the ball of the game (`makeBall()` in `game/duo.js`) in a browser without a window. From the main folder, after Playwright was installed for the tests:

```
mkdir -p sources/scenery/ball/tmp
NODE_PATH="tests/node_modules:$NODE_PATH" THREE=tests/node_modules/three node sources/scenery/ball/icon.js sources/scenery/ball/tmp/icon_ball.webp
cp sources/scenery/ball/tmp/icon_ball.webp game/assets/          # when you like it
```

The dirt on the leather is random, so every picture is a little different.

## Jug: `jug/`

Turns the outline of the clay jug of the spring (`JUG` in `game/gfx/spring.js`) into its picture for the bag, the same way as the ball:

```
NODE_PATH="tests/node_modules:$NODE_PATH" THREE=tests/node_modules/three node sources/scenery/jug/icon.js game/assets/icon_jug.webp
```

## Colours: `colours/`

```
$PY colours/pal.py '#ffcf90' sh=.94,.99,1.07        # wanted on the screen -> to be written in looks.js, with the factor for bright light
$PY colours/film.py '#ffbd7a'                       # the other way round
```

Both use the formulas of `game/gfx/grade.js`. If those change, change `film.py` too.

## Not made here

These files came finished out of an earlier version of this game. What they were made with was not kept, so there are no sources for them:

- all `icon_*.webp` except the ball and the jug: the things in the bag
- `vedra`, `tower`, `rocks`, `finds` and `happy` (`.gltf.json`), and `happy_0.webp`. The game does not load them any more, nor `tower_m` and `vedra_m`: its islands, rocks, tower and finds are built by code in `game/gfx` (`land.js`, `props.js`, `finds.js`), and the dog is `dog.gltf.json`
- the three islanders, see `sources/hero/islanders`
- the shape of the cats, see `sources/models`

The painted clouds (`gx_sky_fair`, `gx_sky_tower1` and so on) and `gx_flora_leaves` were taken out of `game/assets` when the photographed ones came.

## Checked

Clouds, cave, leaves and phone versions were built with these scripts from an empty `tmp/` (the towers from `tower_raw.npz`), and all 26 files came out byte for byte the same as those in the game. The ball looks the same except for its dirt. That was on Linux with an x86 processor. `trace.c` is compiled for the processor it runs on, so on another one the last digits can differ.
