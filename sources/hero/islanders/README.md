# The three islanders: Tomeu, Pepa and Bruno

The people the player talks to: `tomeu`, `pepa` and `bruno` in `game/assets`, each with a model (`.gltf.json`) and its textures (`_0.webp`, `_1.webp` …). The files with `_m` are the lighter versions for phones, see `sources/scenery`. `makeChar()` in `game/main.js` puts them on stage.

**There are no sources for these three.** They came finished out of an earlier version of this game, and the files they were made from were not kept. The names inside show how it was done: with MPFB for Blender on the free MakeHuman body. All of these parts are CC0:

| Part | From |
|---|---|
| body, eyes, teeth, brows, lashes, Pepa's hair (`braid01`) | MakeHuman's own assets |
| `toigo_fisherman_sweater`, `toigo_wool_pants`, `toigo_flats`, `toigo_long_full_skirt` | MargaretToigo, MakeHuman community, asset packs shirts01, pants01, shoes01, skirts01 |
| `culturalibre_male_boots` | culturalibre, MakeHuman community, asset pack shoes01 |
| cap, vests, sashes, apron, belt, lace, buttons | made for the game |

The asset packs and their licences are listed on static.makehumancommunity.org, under Assets, Asset packs.

The clips `idle`, `walk` and `run` are those of `sources/hero/src_bruno`. Walking and running follow captured steps from the CMU Graphics Lab Motion Capture Database, http://mocap.cs.cmu.edu. It is free to use, also in products, but the data itself may not be resold.

So the packed models of the game are the originals. `edit.py` unpacks them for Blender and packs them again.

## What you need

- Python 3.13 with Blender 5.3 as a module (`bpy`, GPL-3.0). The environment of `sources/models` has it
- Blender 5.3 to work in, from blender.org
- Node.js 22.15 or newer with the packers in `sources/npmtools`, installed there with `npm ci`

## Changing one of them

```
sources/setup.sh                                 # once: makes /tmp/vedra point to this repository
cd /tmp/vedra/hero/islanders
PY=/tmp/vedra/models/venv/bin/python
$PY edit.py open tomeu                           # makes tmp/tomeu/tomeu.blend, 2 seconds
#   change it in Blender and save it
$PY edit.py pack tomeu                           # packs it into tmp/packed/, 4 seconds
cp tmp/packed/tomeu* /tmp/vedra/game/assets/     # when you like the result
PY=$PY /tmp/vedra/scenery/phone/build.sh         # the lighter versions for phones, needs Pillow
cp /tmp/vedra/scenery/phone/tmp/{tomeu,pepa,bruno}*_m.* /tmp/vedra/game/assets/
```

## What the game expects

- **Names of the materials.** The ending says what a part is and how it takes the light: `_skin`, `_hair`, `_brows`, `_lashes`, `_eyes`, `_teeth`. Everything else is cloth.
- **Vertex colours of the skin.** They are not a colour. They say where beard and short hair grow and how long, `growHair()` in `game/gfx/people.js` reads them. The colours of the hair stand in `HAIR` in `main.js`.
- **Names of the bones.** The gestures turn `upperarm_r`, `spine_02`, `thigh_l` and others by name.
- **The clips** `idle`, `walk` and `run`, with 30 steps a second. `edit.py` sets Blender to 30 before it loads them. At Blender's own 24 the feet would end up to 2 cm beside their place.
- **Number of the skin texture.** Phones ask for `tomeu_8_m`, `pepa_4_m` and `bruno_0_m`. If a new texture shifts these numbers, change them in `main.js` and in `sources/scenery/phone/pictures.py`.

## Checked

All three were opened and packed again without a change: the same triangles, parts, textures and clips, every bone within 0.001 mm of its old place, and the same look side by side. The textures are compressed a second time, which costs a very little quality.
