# Es Vedra

`build.sh` makes the rock in the sea: `gx_vedra.json` (mesh), `gx_vedra_skin.webp` (colours), `gx_vedra_form.webp` (direction of the surface), `gx_vedra_light.webp` (openness and four suns), and the same for phones with `_m`. `game/gfx/vedra.js` draws them.

| File | What it does |
|---|---|
| `shape.py` | Outline, ridges and buttresses, then gullies by running water, terraces, tilted beds, joints, notch of the waves, sea cave |
| `noise.py` | Noise and erosion |
| `colour.py` | Limestone, rust, water streaks, fallen stones, every single bush, tide bands |
| `look.py` | Quick picture without the game, for checking (`build/raw_*.png`) |
| `bake.py` | All islands, openness and shadows by rays. `bake.py .5 1` is a fast try with only the big rock |
| `out.py` | Writes the files for the game |

Needs Python 3.12 or 3.13 with numpy, scipy, numba, Pillow, embreex, trimesh and fast-simplification. The crest and the shore are lists of points in `shape.py`, set by hand after open elevation data (see `game/CREDITS.txt`).
