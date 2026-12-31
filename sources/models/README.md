# The goat, the Keeper, the cats and Bagheera

| In the game | Made by | Used by |
|---|---|---|
| `goat.gltf.json`, `goat_0.webp`, `goat_1.webp` | `creatures/`, completely from code | `game/gfx/creatures.js` |
| `keeper.gltf.json`, `keeper_0.webp` … `keeper_3.webp` | `creatures/`, completely from code | `game/gfx/creatures.js` |
| `gx_cats_cat.json` | `cats/mk_cat.mjs` out of `cats/cat.json` | `game/gfx/cats.js` |
| `gx_donkey.json` | `donkey/`, completely from code | `game/gfx/donkey.js` |
| `gx_life.json`, `gx_life_c.webp`, `gx_life_c_m.webp` | `life/`, completely from code | `game/gfx/zoo.js` |
| `gx_bagheera.json` | `bagheera/`, completely from code | `game/gfx/bagheera.js` |

The Keeper is the giant lizard in the cave. He and the goat were not modelled by hand, and nothing is downloaded for them: their shapes are formulas in Python, and fur and scales are painted by code. The movements of all animals are not here, they are written in `creatures.js` and `cats.js`.

## What you need

- Python 3.13 with the packages of `requirements.txt`. `bpy` is Blender 5.3 as a Python module (GPL-3.0, 430 MB) and is only used to lay out the textures
- Node.js 22.15 or newer, gcc
- the packers in `sources/npmtools`: meshoptimizer (MIT), sharp (Apache-2.0)

```
sources/setup.sh                        # once: makes /tmp/vedra point to this repository
(cd /tmp/vedra/npmtools && npm ci)
cd /tmp/vedra/models
python3.13 -m venv venv && venv/bin/pip install -r requirements.txt
```

## Goat and Keeper

```
PY=$PWD/venv/bin/python creatures/build.sh          # both, 2 to 3 minutes. Or only one: creatures/build.sh goat
cp creatures/tmp/packed/* /tmp/vedra/game/assets/   # when you like the result
```

Everything that is made lands in `creatures/tmp/`. The game is only changed by the last line.

`tmp/goat/goat_low.jpg` and `tmp/keeper/keeper_low.jpg` show the result from six sides, `*_wire.jpg` its triangles. The eyes are white there and the Keeper's body is smooth: the game itself paints the eyes and the scales of the body.

What happens for each animal:

1. `goat_shape.py`, `keeper_shape.py`: the body as a distance field. Capsules, ellipsoids and curves melt into each other on a grid. `kit.py` and `../sdf.py` hold the tools for that
2. The field becomes a fine model (200,000 triangles for the goat), `simplify.mjs` reduces it
3. `unwrap.py` lays out the texture in Blender
4. `goat_paint.py` paints overlapping tufts of hair, `keeper_skin.py` shields and scales. Colour and fine relief of the fine model are written into the textures of the small one. `rast.c` does the heavy calculation and also draws the check pictures. It is compiled when it is first needed
5. `goat_make.py`, `keeper_make.py` run steps 1 to 4, add hair, moss, eyes, chart and bones, and write a plain glTF
6. `enc.mjs` packs it: numbers in few bits, meshopt compression, webp textures

Sizes can be given: `goat_make.py [grid step .0055] [triangles of the body 3700] [texture 512]` and `keeper_make.py [half a head 1900] [body 6200] [texture 512]`. A bigger grid step is faster, good for trying out shapes. The quality of the textures stands in `build.sh`.

### Good to know when you change something

- The finished distance fields are kept in `tmp/` and made again when `goat_shape.py` or `keeper_shape.py` changes. After a change in `kit.py` or `sdf.py`, delete `tmp/`.
- The second texture coordinates are not places in a picture. They tell the game what a point is: eye, lock of hair, moss, ear, twig. The first lines of each animal in `creatures.js` list the numbers. `enc.mjs` stores them as (v + 8) / 16.
- The transparency of the vertex colours says how much a point shines: alpha = 1 - gloss.
- The Keeper has four pictures: 0 colour, 1 relief, 2 one tile of the scales, 3 the pattern with one pixel for each scale. The number of rows of scales travels in the model (`extras.rows`).
- Only one half of the skin of the Keeper's head is in the file, marked with 8 in the second texture coordinates. The game adds the other half as its mirror picture.
- The names `keeper_head`, `keeper_body`, `keeper_chart` and the names of the bones are used by the game.

## Cats

```
mkdir -p cats/tmp && node cats/mk_cat.mjs cats/cat.json cats/tmp/gx_cats_cat.json      # one second
```

One set of points with two lists of triangles, 3000 for near and 1100 for far. Other numbers can be given at the end of the line. All three cats of the game are this one model, `cats.js` paints a different coat on each.

`cat.json` is the cat of an earlier version of this game. The files it was modelled with were not kept, so this file is the source.

## Donkey

```
venv/bin/python donkey/donkey_make.py      # writes creatures/tmp/donkey/gx_donkey.json
```

`donkey_shape.py` is her body as a formula, `donkey_make.py` turns it into 9000 triangles for near and 2200 for far, adds bones and colours and writes `gx_donkey.json`. There are no pictures: hair, stripes and eyes are drawn by the shader in `donkey.js`, which also works out her walk from the way she has gone. That is why her hooves do not slide.

## Bagheera

```
PY=$PWD/venv/bin/python
$PY bagheera/cat_make.py creatures/tmp/gx_bagheera.json      # one to two minutes, a few seconds when only the bones have changed
cp creatures/tmp/gx_bagheera.json /tmp/vedra/game/assets/    # when you like the result
```

The black cat that walks with the player is a model of its own, slimmer than the village cats and with bones everywhere a cat has them.

1. `cat_shape.py`: the body as a distance field, with the tools of `creatures/kit.py`. All joints stand at the top of the file, the bones of the game begin at the same places. The head is built in a space of its own (origin in the skull, z along the muzzle)
2. `cat_make.py`: turns the field into a fine model and works out for each point the direction and length of the hair, the shade, bare skin, inside of the ears, and the weights of the bones
3. `lod.mjs`: reduces it to 5850 triangles near and 1400 far, both over the same points. The error is measured in the standing pose, in three bent ones and with the tail raised, so that knees, elbows and tail keep enough points
4. `creatures/tmp/low.jpg`, `wire.jpg` and `bent.jpg` show the result, its triangles and the three bent poses

49 bones: hips, three for the back, chest, two for the neck, head, jaw, ears, shoulder blade, upper arm, forearm, wrist and paw, thigh, shin, hind foot and paw, seven for the tail, and twelve half bones. A half bone sits in a joint that bends far and turns half as much as the bone below it, that keeps elbow, knee and heel round.

Eyes, whiskers, tongue and the shade under the paws are added in `bagheera.js`, all movements are written there, too. `tests/game/n_bagheera.js` makes contact sheets of every gait and action.

## Checked

Built from an empty `tmp/`, all files came out byte for byte the same as those in the game. That was on Linux with an x86 processor and the versions above. `rast.c` is compiled for the processor it runs on, so on another one the last digits can differ.
