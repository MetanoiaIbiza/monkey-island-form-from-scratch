# A finer Tomeu

![The figure from three sides](look.jpg)

The fisherman once more, in the old dress of Ibiza: red cap, vest, sash, wide trousers, espadrilles, a rope over the shoulder. White beard and hair, wrinkles, weathered hands. Modelled and painted by scripts, without any part from an asset library except the free MakeHuman body underneath (CC0).

## How far it is

The figure is finished and packed. It was tried in a copy of the present game: it loads without an error, stands on the beach and moves.

It is not in the game because three things are missing that the present Tomeu has:

- **The mouth does not move.** The present figure has four face shapes in its skin, brows, lashes and teeth, and `game/main.js` moves them with the recorded voice. This one has none.
- There are no clips `walk` and `run`, only `idle` and `talk`.
- His arms rest at the sash. The gestures of `game/main.js` bend the arms on top of that, and in the try one hand went through the beard. They have to be adapted one by one.

## Trying it

Copy the files over those in a copy of the game, for phones under the second name too:

```
cp drafts/tomeu/tomeu* <copy of game>/assets/
cp drafts/tomeu/tomeu.gltf.json <copy of game>/assets/tomeu_m.gltf.json
```

## The files

- `tomeu.gltf.json`, `tomeu_0.webp` to `tomeu_5.webp`: the packed model, 19,500 triangles, 53 bones with the same names as in the present figure
- `tex/`: the textures in full quality: skin, clothes, hair, eyes

`sources/hero/islanders/edit.py` opens models of the game in Blender and packs them again; it was not tried with this one. The scripts that made the figure are not included.
