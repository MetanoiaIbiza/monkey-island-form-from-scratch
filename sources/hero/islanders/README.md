# The three islanders: Tomeu, Pepa and Bruno

The people the player talks to: `tomeu`, `pepa` and `bruno` in `game/assets`, each with a model (`.gltf.json`) and its pictures (`_0.webp`, `_1.webp` …). The files with `_m` are the lighter versions for phones. `makeChar()` in `game/main.js` puts them on stage, `game/gfx/acting.js` and `game/gfx/face.js` move them.

All three are invented. Face, hair, clothes, things in their hands, pictures and movements are made by the scripts in this folder. They stand on the free body of MakeHuman (MPFB, CC0) and use its face units (CC0) as raw material.

| Folder | Who |
|---|---|
| `tomeu/src` | the old fisherman: white beard, red cap, rope over the shoulder |
| `pepa/src` | the cook of the beach bar: bun, bodice, apron, bowl and ladle |
| `bruno/src` | the painter: moustache, beret, smock, palette and brush |

Every figure has 14 face shapes in this order: `blink_l, blink_r, squint, wide, brow_up, brow_down, brow_sad, open, ee, oo, mbp, fv, smile, frown`, two eyeballs that turn, and eleven clips: `idle, listen, talk, greet, point, shrug, think, laugh, offer, take, no`.

## What the scripts are good for

They show how every part was made, and every script says in its first lines what it does. `build.sh` (Tomeu, Pepa) names the steps in their order; Bruno has the same steps in `skin_all.sh`, `cloth_all.sh` and `export.sh`.

**They do not run from here as they are.** The files with the settings of body and face (`targets.json`) are not in this repository, and some steps expect helpers of the workshop they were made in. The packed models in `game/assets` are therefore the originals.

`edit.py` was written for the earlier figures: it unpacks a model for Blender and packs it again. With the new ones, which have face shapes, it has not been tried.

## What the game expects

- **Names of the materials.** The ending says what a part is and how it takes the light: `_skin`, `_hair`, `_brows`, `_lashes`, `_eyes`, `_teeth`. Parts with `_prop_` in the name are held in the hand and can be hidden. Everything else is cloth.
- **Names and order of the face shapes** and the two eyeballs: `game/gfx/face.js` finds them by itself.
- **Names of the bones.** The turn of head and neck uses them.
- **The clips** by the names above.
