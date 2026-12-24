# The intro film

The film that opens the game: one take of 12 seconds from an old sea chart to the real rock and back to the traveller and the dog on the ledge, then a loop of 8 seconds on which the page shows the title. Everything is modelled, rendered and finished with scripts (Blender/Cycles as a Python module, numpy, a little C, ffmpeg). There is no .blend file to open: `src/shot.py` builds the scene from the parts.

The finished film is in `game/media` (`intro_p/o/l`: upright, square, wide). This folder holds what is needed to change it and to make it again. The music is in `parts/score`, the step that puts the film into the page in `parts/page`; both have their own README.

## What is where

| Place | What |
|---|---|
| `src/shot.py` | the master scene: sizes, places, wind, camera, focus, light. Loads the parts |
| `src/fx.py` | helpers around Blender (meshes, materials, Cycles settings, saving EXR) |
| `src/render.py`, `src/master.sh` | renders the pictures of the film to EXR |
| `src/post.py`, `src/flow.py`, `src/finish.sh` | noise, in-between pictures, grading, grain -> PNG |
| `src/encode.py`, `src/enc2.sh`, `src/enc_queue.sh` | PNG -> film files |
| `parts/rock` | Es Vedrà and its neighbours, sculpted by own code |
| `parts/sky`, `parts/sea`, `parts/air` | evening sky, computed waves, haze |
| `parts/ledge` | the ledge, the flat stone, lantern, compass, quill, plants |
| `parts/chart` | the hand-drawn chart with the ink line that draws itself |
| `parts/pair` | the traveller and the dog from behind: skinning, cloth, hair, fur |
| `parts/title` | the lettering of the title (pictures on the page, not in the 3D scene) and the caption font |

Every part has a `SOURCES.md` with the origin and licence of what it uses. The first lines of each script say what it does and how it is called.

## Facts that hold everything together

- 30 pictures per second, 600 pictures: 0 to 12 s is the take, 12 to 20 s the loop. The film files hold 621 pictures, the last 21 are the start of the loop again.
- What happens: 0 to 4 s over the chart, the ink line runs from Cala d'Hort to an empty place in the sea; 4 to 5.3 s the focus moves to the real rock; 5.3 to 6.2 s rock and sun; 6.2 to 10 s the camera glides back past lantern, compass and stone to the dog and the traveller, who look at each other between 9.6 and 11 s; 10 to 12 s it comes to rest; in the loop it stands exactly still.
- Metres, z up. The view goes along +Y from the ledge to the rock, +X is right. Sea z = 0, ledge 6.0, top of the flat stone 6.62. Traveller at (-.50, -.30), dog at (.07, -.12), middle of the chart at (.62, .86), rock 1350 m away at 2.5° to the right. Sun at 11.4° to the right, 3.3° high.
- The wind blows from the rock to the viewer, `gust(t,x,y,seed)` in `shot.py`, and repeats every 8 s. Everything that moves in the loop has to repeat after 8 s: the waves have frequencies of n/8 Hz for that reason.
- A part is `parts/<name>/<name>.py` with `build(ctx)` (once) and `animate(ctx,t)` (for every picture). The same t must give the same picture in any order and in any process, because several processes share the work. If a part is missing, a plain stand-in is used (without the stones, the traveller and the dog, their models are not here).
- The master picture is a square of 1920 x 1920. Upright (1080 x 1920) and wide (1920 x 1080) are cut out of it in `encode.py`; the title stands in the upper part, over the sky.

## Programs

Linux, 4 cores, 16 GB of memory (one render process with all parts needs 5 to 8 GB), about 12 GB of free disk for a full film (2 GB of it for the Python environments). ffmpeg 6.1 with libx264 and libvpx-vp9, gcc, and three Python environments, made with [uv](https://docs.astral.sh/uv/) by `src/envs.sh`:

| Environment | Python | Used for |
|---|---|---|
| `/tmp/vedra/bl/venv` | 3.13, bpy 5.3.1 (Blender, GPL 3) | everything that renders or reads models |
| `/tmp/vedra/film/post/venv` | 3.13, numpy, OpenCV, OpenEXR, OpenColorIO | finishing and encoding |
| `/tmp/vedra/fit/venv` | 3.12, numpy, scipy, OpenCV, Pillow, contourpy, fontTools, shapely, numba | preparation of the parts |

The scripts use the fixed path `/tmp/vedra`; run `sources/setup.sh` once, it makes the link.

## Downloads

`python3 -I src/fetch.py` loads 60 files (407 MB) and checks them. Names, sizes, checksums and addresses are in `src/downloads.txt`.

- Sky "The Sky Is On Fire" by Greg Zaal, Poly Haven, CC0
- Stones, lantern, compass and rock pictures, Poly Haven, CC0 (list in `parts/ledge/SOURCES.md`)
- Terrain tile N38 E001 of the Copernicus DEM GLO-30, free with credit: "produced using Copernicus WorldDEM-30 (c) DLR e.V. 2010-2014 and (c) Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved". The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.
- Fonts IM Fell English Italic, IM Fell DW Pica Italic, IM Fell Great Primer (Igino Marini) and Italianno (TypeSETit), SIL Open Font License 1.1

## 1. Prepare the parts

Everything here is made once. All commands run in `/tmp/vedra/film`. The times are from a machine with 4 cores that was busy with other work.

```
cd /tmp/vedra/film
B="../bl/venv/bin/python -I"; Q="post/venv/bin/python -I"; P="../fit/venv/bin/python -I"
src/envs.sh; python3 -I src/fetch.py
$B src/camtable.py                    # out/cam.npz, the camera of every picture (5 s)

# sky (1 min)
$B src/sky_small.py; $B parts/sky/crop16.py; $P parts/sky/haze.py; $P parts/sky/bake.py; $Q parts/sky/bake2.py

# sea (9 min, one core, 1.1 GB)
$P parts/sea/sea_pre.py; $P parts/sea/sea_pre_far.py; $P parts/sea/caps_pre.py

# ledge (2 min)
$B parts/ledge/bake_assets.py; $P parts/ledge/bake_ground.py; $P parts/ledge/bake_table.py

# chart (3 min, 2 GB of memory)
$P src/tiff_dem.py; $P parts/chart/coast.py; $P parts/chart/bake.py; $P parts/chart/mesh.py

# traveller and dog (30 s)
parts/pair/make.sh
```

The rock is stored as the film used it (`parts/rock/vedra.npz` and its outline `outline.npy`). Only if you want to change it (2.5 min):

```
gcc -O3 -march=native -ffast-math -shared -fPIC -o parts/rock/libsculpt.so parts/rock/sculpt.c -lm
$P parts/rock/small.py; $P parts/rock/sculpt.py
```

This C code uses everything the processor has. On the machine of the film it gives the stored file again, on another processor a rock with the same outline, cave and cliffs but with other details (ribs, single stones, bushes).

## 2. Render

A quick look at single moments (`src/r` waits until enough memory is free):

```
src/r t=5.2,12 h=480 spp=16 out=test/look          # one or several times in seconds; parts=, skip=, crop= see shot.py
```

The film, two processes side by side, each can be stopped and started again:

```
src/master.sh m1 A &  src/master.sh m1 B &         # out/m1/*.exr: 339 pictures of 1440 x 1440, 5 rays per pixel, 3 for the chart at the beginning
```

45 to 85 s per picture and process, about three and a half hours in all. Only every second picture is rendered; the 78 pictures from 236 to 313, where the traveller comes into the picture close by, are all rendered.

## 3. Finish

```
src/finish.sh m1                                   # out/m1_f/0000..0599.png, 1920 x 1920
```

`post.py` takes out the noise over several pictures (it knows the movement of the camera and the depth), makes the pictures between two rendered ones, calms the loop, grades (AgX, "Medium High Contrast"), and adds glow and grain. It needs 170 to 300 s for 20 pictures on one core, about half an hour for all with 4 processes. `src/flow.py m1` does the same while the rendering is still running; from picture 300 on it waits for the mean of the loop, which has to be made once when the loop is rendered: `$Q src/post.py frames=out/m1 base=1`.

## 4. Encode

```
src/enc_queue.sh m1                                # out/mid/*.mkv without loss (1.5 GB), then out/film_final/intro_*.mp4 and .webm (20 min)
```

Then cut the files into four pieces each, make the small first pictures and put all into the game, see [parts/page](parts/page/README.md):

```
$P parts/page/install.py out/film_final
```

## 5. The title

The lettering is not in the film; the page lays it over the picture. `parts/title`:

```
$P parts/title/relief.py en,es                     # outlines (glyphs.py) -> relief of the letters, 20 s
parts/title/passes.sh "en big" "en small" "es small"   # every lamp on its own, 3 to 8 min; the large letters are the same in both languages
$P parts/title/leftlight.py                        # light from the left for wide windows
$P parts/title/compose.py                          # the eight title_*.webp
$P parts/title/mkfont.py                           # vedra-text.woff2, the letters used by the captions
$P parts/page/install.py -                      # puts the new lettering into the game; the - means: leave the film as it is
```

`title.css` and `title.js` are written by hand and live only in `game/media`.

## The figures

`parts/pair` moves both figures without Blender's own animation: weights and rigs from `data/base.npz`, poses in `pair_act.py`, geometry in `pair_geo.py`. The cloth was simulated once and stored in a small form (mean shape and 64 or 28 basic movements):

- `data/shirt_sim.npz`: `$P parts/pair/dev/sim_shirt.py`, 2 min
- `data/trousers_a.npz`: `$P parts/pair/dev/sim_trousers.py`, 1 to 5 min

Both are in the repository, together with the garments they start from (`clothes/`), because a new run gives folds that differ by some millimetres. If you change the pose of the figure in `pair_act.py`, run them again and then `parts/pair/make.sh`.

`data/base.npz`, `data/hair.npz` and `tex/` come from the figures of the game and are stored, so the film needs nothing from `sources/hero`. How they were made: `src/hero_blend.py` puts the traveller of `sources/hero` into `pair/hero.blend`; `dev/export.py` reads that file and `hero/out/dog.blend` (made by `sources/hero/dog/A/make.sh`); `dev/mkhair.py` lays the hair. The first two run again and give the same numbers; `export.py` also replaces the pictures in `tex/` and adds ten that the film does not need (`git status` shows them). `mkhair.py` is only here to read, it needs two working files of the head that are not in the repository. The skin textures are filled with one plain colour where clothes cover the figure.

## Checking a change

- `src/sheet.sh out.jpg <height> <pictures ...>`: puts pictures side by side
- `src/loopcheck.py pics=out/m1_f ext=png` (environment `post`): is the loop without a joint and calm
- `parts/pair/dev/loopcheck.py` (start it in `parts/pair`, 1.5 min): the same for the movement of the figures, without Blender
- `parts/rock/look.py out=rock`: the rock alone, without Blender -> `test/rock.jpg`; `parts/pair/dev/lampfind.py` (start it in `parts/pair`): how a lamp falls on the figures

## Not included

- The rendered pictures (EXR, 3.2 GB), the finished pictures (PNG, 2.6 GB) and the files without loss (1.5 GB). Steps 2 to 4 make them again; `parts/page/join.py` gives the finished film files back from the game.
- Everything that step 1 makes, see `.gitignore`, and the downloads.
- The scripts of the first drafts and of single tests.

## What to expect from a new run

Steps 1 and 5 were run again completely from this folder, steps 2 to 4 on samples, and the results were compared with the files of the film (same machine, same programs). The whole way was also gone once at a small size (160 pixels), from an empty folder to the film playing in the game:

- Exactly the same: everything in step 1 (camera, sky, sea, ledge, chart, folds of the clothes, trouser textures) and the rock; the eight title pictures; eight finished pictures made from the original renderings (40, 41, 150, 151, 240, 241, 420, 421); all 621 pictures of the square film without loss.
- Nearly the same: the dog's fur (the colour of one strand in a thousand differs by less than 0.003) and the caption font (same letters, only the date inside the file differs).
- Picture 420 rendered again at full size: 99.98 % of the raw points are exactly the same, the others differ by less than 0.003.
- 79 of the 339 rendered pictures (most of them between 0 and 112 and between 236 and 312) were made shortly before the last small changes to the light. Rendered again (tried with 60 and 300) they show the same with other noise.
- The square H.264 file made again has the same settings and the same quality (difference 0.01 dB), but not the same bytes: x264 is not repeatable with two threads and a rate limit. VP9 was tried on 16 pictures only.
- Cloth simulations made again: the same fall of the cloth, single folds differ by up to 16 mm. The film uses the stored ones.
