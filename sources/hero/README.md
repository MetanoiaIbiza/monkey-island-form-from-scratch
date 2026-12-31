# The player and the dog

The two main figures of the game with everything they wear and all their movements. The game loads four things from `game/assets`:

| File | What | Contents |
|---|---|---|
| `hero.gltf.json`, `hero_m.gltf.json` | the player, and the lighter model for phones | 28 parts, 53 bones, 62,383 triangles (phones 29,809), 40 clips |
| `hero_A_0.webp` … `hero_A_39.webp` | its 39 textures (there is no number 9) | |
| `dog.gltf.json` | the dog | 6 parts, 30 bones, 24,895 triangles, 6 clips |
| `dog_0.webp` … `dog_10.webp` | its 11 textures | |

The islanders have their own folder and description, see [islanders/](islanders/README.md).

## What is where

| Place | What |
|---|---|
| `fetch.sh`, `build.sh` | get the programs; put both figures together from their finished parts and compare them with the game |
| `herolib.py`, `mpfb_boot.py`, `assemble.py` | body, bones and shared helpers; puts the player together |
| `heads/A` | the finished head: shape, skin, eyes, hair, beard |
| `clothes_island` | shirt, T-shirt, harness, chain, and trousers and boots for both outfits. Sewn from patterns and draped by a cloth simulation |
| `clothes_gala` | white jacket, black shirt, pendant, watch, rings; glasses, cap and hat. Modelled by scripts |
| `poses` | the movements of the player: stand, walk, run, crouch, pet, throw |
| `face` | the living face of the player: 14 face shapes, inside of the mouth, eyes that turn, ten clips for conversations, standing at ease and three short rests; also makes `hero_m.gltf.json`. `face/src/build.sh` does it all, last of all steps |
| `poses/moves` | jumping, climbing and swimming: 17 more movements of the player, see below |
| `dog/A`, `dog/clips.py` | the dog: sculpture, coat, collar, bow tie; its movements. `dog/clips_work` holds two helpers that `poses/publish.sh` uses |
| `src_bruno` | bones and clips of a figure from an earlier version of the game. The player takes the legs of walk and run from it |
| `view.html`, `sky.js` | looks at a model in the light of the game |
| `stride.py` | prints how fast the feet move in walk and run |

## Programs and downloads

Linux, [uv](https://docs.astral.sh/uv/), curl and Node.js 22.15 or newer. `fetch.sh` gets the rest and puts it into this folder, `../bl` and `../npmtools`; git ignores it.

| What | Version | From | Licence |
|---|---|---|---|
| bpy (Blender as a Python module, Python 3.13) | 5.3.1 | pypi.org | GPL-3.0 |
| MPFB, the MakeHuman plugin: the plain body, its bones and weights | 2.0.18, commit `30c159e4632ce72a6c0c6ec9650987cf432608cc` | github.com/makehumancommunity/mpfb2 | code GPL-3.0, body and all shapes CC0 |
| gltfpack and meshoptimizer 1.3.0, glTF Transform 4.5.1 | `../npmtools/package-lock.json` | registry.npmjs.org | MIT |
| sharp (pictures) | 0.35.6 | registry.npmjs.org | Apache-2.0, with libvips, LGPL-3.0-or-later |
| numpy, scipy, numba, OpenCV, skia and others, only for making parts again | `requirements.txt`, `dog/A/requirements.txt` | pypi.org | BSD, MIT, Apache-2.0 |

## Put the figures together

```
sources/setup.sh              # once: makes /tmp/vedra point to this repository
cd /tmp/vedra/hero
./fetch.sh                    # once, 1.2 GB
./build.sh                    # both figures, about 1 minute, results in out/. ./build.sh dog or ./build.sh player makes one of them
```

At the end `build.sh` compares the result with the game. Unchanged parts give the same files, byte for byte. Only `hero_A_37.webp`, the skin, comes out different: the picture in the game is also painted where clothes cover the figure, `heads/A/skin.png` has one plain colour there. Nobody can see that in the game. Blender prints some warnings on the way (Draco, MeshOptimizer, shader nodes, a mesh that "is not valid"); they do no harm.

To look at them, start the small web server from the main folder and open one of the addresses (three.js comes from the web, so you have to be online):

```
FREE=1 node tools/serve.js sources/hero 8081
http://localhost:8081/view.html?m=out/hero_A.gltf.json&wear=island&anim=walk
http://localhost:8081/view.html?m=out/hero_A.gltf.json,out/dog.gltf.json&pos=-.4,0,0;.5,.2,-30&anim=idle,sit&wear=gala
```

To put them into the game:

```
cp out/hero_A.gltf.json ../game/assets/hero.gltf.json
cp out/hero_A_*.webp out/dog.gltf.json out/dog_*.webp ../game/assets/
PY=/tmp/vedra/bl/venv/bin/python ../scenery/phone/build.sh     # makes the lighter pictures for phones again, in ../scenery/phone/tmp
cp ../scenery/phone/tmp/*_m.webp ../game/assets/
```

## Change a part

The parts lie here finished, so only the changed one has to be made again. `./fetch.sh clothes dog` gets the extra packages (0.8 GB). Every script says in its first lines what it does.

A part that is made again is never exactly the one in the game: a few of the 39 pictures differ slightly, and most points lie within 1 mm (up to 15 mm in the folds of the trousers). `build.sh` then says "not the same as in the game", which is fine.

| Part | Command | Time | Result |
|---|---|---|---|
| shape of the head | `heads/A/src/save_face.py` after changing `heads/A/face.blend` in Blender | seconds | `heads/A/head_shape.npz` |
| pictures of eyes, hair, beard | `heads/A/src/tex_*.py`, then `pack_tex.py` | seconds | pictures inside `heads/A/head.blend` |
| eyes, hair, beard, brows, lashes | by hand in `heads/A/head.blend` | | |
| island outfit, trousers, boots | `clothes_island/make.sh` | 6 min | `clothes.blend`, `hide.json`, `mats.json` |
| white jacket, black shirt, pendant, watch, rings | `clothes_gala/build_all.sh` | 2 min | `clothes.blend`, `hide.json`, `mats.json` |
| glasses, cap, hat | `clothes_gala/build_all.sh acc` | 20 s | `accessories.blend` |
| dog | `dog/A/make.sh`, then `dog/A/make.sh keep` | 5 min | `dog/A/final`, `dog/A/tex` |
| movements of the player | change `poses/poses.py`, then `poses/publish.sh` | 1 min | `palm`, `sole`, `stroke` and `throw.json` in `poses` |
| jumping, climbing, swimming | change `poses/moves/air.py` or `wall.py`, then `poses/moves/pack.mjs` | under 1 min | written straight into `game/assets/hero.gltf.json` |
| movements of the dog | change `dog/clips.py`, then `./build.sh dog` | seconds | |

The Python scripts run with `/tmp/vedra/bl/venv/bin/python`; the shell scripts find it themselves.

Some parts are fitted to others. In this order everything is made from the beginning, and after a change everything below it that is named here has to follow:

1. **Head.** Glasses, cap and hat are measured on it: `clothes_gala/build_all.sh acc`.
2. **Island outfit.** Fitted to the body and to the clips. The jacket hangs over its trousers: `clothes_gala/build_all.sh`. The boots carry the soles: `poses/publish.sh`.
3. **Outfit with the white jacket.** Fitted to the clips as well. After larger changes in `poses.py` run `clothes_island/make.sh clips.py` and `clothes_gala/build_all.sh`.
4. **Dog.** `./build.sh dog`, then `poses/publish.sh`: the hand of the player is fitted to the coat.
5. **Player.** `./build.sh player`, last, because it takes in all the others.

## Jumping, climbing and swimming

These 17 clips are kept apart from the others. They are written by hand as numbers over time and added to the finished `hero.gltf.json` of the game.

| File in `poses/moves` | Clips |
|---|---|
| `air.py` | `jump`, `fall`, `land`, `roll`, `vault` (over something low, one hand on it), `dive`, `swim`, `tread` (staying in place in the water) |
| `wall.py` | `hang`, `shimmy` and `shimmy_r` (sideways along a ledge, to the own left and right), `climb`, `side` and `side_r` (sideways on a bare wall), `cling` (resting on the wall), `up` (from hanging onto the ledge), `hop` (onto something 1 m high) |

To make them again, from the main folder of the repository, after `fetch.sh`:

```
node sources/hero/poses/moves/pack.mjs          # all 17. With air or wall behind it only those of that file
/tmp/vedra/bl/venv/bin/python sources/hero/poses/moves/check_air.py          # numbers of the clips in air.py, has to end with GATE OK
node sources/hero/poses/moves/check_pack.mjs old.gltf.json          # compares with an older copy of the file: everything else has to be the same
```

- **Run `pack.mjs` again every time a new `hero.gltf.json` from `build.sh` has been copied into the game.** `build.sh` does not know these clips, and its comparison with the game will name the player as different because of them.
- `pack.mjs` replaces its own clips and touches nothing else in the file. If nothing was changed, it writes the same file again.
- All clips stay in place; the game moves the figure (`game/parkour.js`). In `up`, `hop` and `vault` hands and feet only stay put if the game uses the path the clip was made for: `PATH` in `wall.py`, `LIFT` and `RUN` in `air.py`. If one side changes, change the other too.
- The wall stands .34 m in front of the figure, the ledge is 2.08 m high, the water reaches 1.30 m. `vault` is made for an edge .9 m high.
- `land`, `up` and `hop` end in the first picture of `idle`, `roll` and `vault` in the first picture of `run`. If `run` changes, run `node first.mjs > run0.json` in `poses/moves` before `pack.mjs`.

## Folds, weave and fur

These steps come last, after `build.sh` and after the pictures for phones: they work on the finished models in `game/assets` and write pictures back there. They need Node.js, Python with numpy, OpenCV and Pillow, and a folder for numbers on the way (`mkdir tmp`, about 200 MB, delete it afterwards).

| Command | What it does | Time |
|---|---|---|
| `node folds/fold.mjs <garment> tmp`, then `python folds/paint.py <garment> tmp` | Lays a net over a garment (`hero_trousers`, `hero_shirt`, `tomeu_clothes`, `pepa_clothes`, `bruno_clothes`) that is a little too large for it and lets it settle: that gives the folds. Then paints directions, shade, seams, wear and dust | under 1 min each |
| `python folds/leather.py tmp` | Wear on the harness (needs `old_straps_c.webp`) | seconds |
| `node dog/fur.mjs tmp`, then `python dog/fur.py tmp` | Combs the coat of the dog (the rule is `comb()` in `game/gfx/fur.js`) and draws the hairs along it; also the lists of triangles for its shadow and for the layers of fur, `dog_fur.json` | 1 min |

- `paint.py` and `fur.py` keep seams, buttons, belt and buckle of the first version. They look for the pictures of `build.sh` in the same folder under the names `old_trousers_c`, `_n`, `_r`, `old_shirt_n`, `old_tomeu_6`, `old_pepa_7`, `old_bruno_5` and `old_dog_n` (`.webp`).
- In the pictures of the directions (`hero_A_25`, `hero_A_35`, `dog_3`, `tomeu_6`, `pepa_7`, `bruno_5`) blue is not the third direction but the shade inside folds and between hairs. In `hero_A_36` red and blue are the folds of a bent leg. `gfx/figures.js` and `gfx/fur.js` know that; other programs show these places wrongly.

## Good to know

- **Units.** Metres, 30 pictures per second. In Blender z is up, the figures look along -y, their own left is +x, the soles stand on z = 0.
- **Names are the link to the game.** `game/duo.js` shows and hides parts by the names of their materials. Island: `hero_skin_island`, `hero_tee`, `hero_shirt`, `hero_straps`, `hero_chain`. White jacket: `hero_skin_gala`, `hero_jacket`, `hero_shirt_black`, `hero_pendant`. `hero_hair_top` only without a hat, `hero_cap`, `hero_hat`, `hero_glasses`. Dog: `dog_collar`, `dog_ring` or `dog_bow`. Everything else is always there. A new part needs a name that fits these rules.
- **Skin below clothes is not in the model.** `hide.json` lists the points of the body that an outfit covers; `assemble.py` cuts them out. The plain body exists only while the scripts run; a script that has to save it for its work calls `make_player(face=False)`, which leaves the face of MPFB on it. Please keep it that way: no file should hold the body without clothes together with the head of the player.
- **Point numbers.** `hide.json` and `head_shape.npz` count the points of the MPFB body. Another version of MPFB may number them differently, so `fetch.sh` checks its contents.
- **Speeds.** `stride.py` prints 1.49 m/s for walk and 3.56 m/s for run. The same numbers stand in `GAIT` in `game/duo.js`; if a clip changes, change them there too, otherwise the feet slide.
- **The cloth simulation** reacts to the last digits of its input. A repeated run gives the same fabric, but after any small change the folds fall a little differently, and once a tip of the collar rolled under. That is why the three fabrics of the game are kept in `clothes_island/drape`. `SIM=1 ./make.sh` simulates new ones; if the collar looks wrong, change the width a little and run the shirt again, for example `SIM=1 TAKE=.131 ./make.sh shirt.py` (normal is .13).
- **The dog** stands on the skeleton of the earlier dog of the game. `doglib.py` unpacks it from `game/assets/happy.gltf.json` into `src_happy` when it is missing.
- **The coat** is painted by functions of the place in space, only the border between black and white is kept as points (`dog/A/pattern.npz`). A dog made from nothing has the same shape as the one in the game, and its coat differs from it in less than half a percent of the pixels.
- **The hand on the dog.** `poses/stroke.json` is the version in the game. `publish.sh` makes a slightly different one, because the dog got its last touch afterwards; both lie on the coat equally well.

## What is not here

- The scripts that shaped the head and laid its hair, and the numbers they worked with. The finished head is here instead, cut off at the neck: `heads/A/face.blend` to change its shape, `heads/A/head.blend` with eyes, hair and beard, `skin.png` and `skin_normal.png` as the skin of head, forearms and hands.
- The curves from which the border between black and white was first drawn. `pattern.npz` replaces them.
- Programs, packages and the MPFB body, see above.
- What the scripts make on the way (`tmp`, `cache`, `out` and so on). Git ignores it.
- `game/assets/hero_end.webp` has no script. It is a screenshot of the last scene of the game, shown there when the two figures could not be loaded.

## Where things come from

Body, bones and weights: MakeHuman through MPFB, CC0. Movements: the legs of walk and run follow captured steps from the CMU Graphics Lab Motion Capture Database, http://mocap.cs.cmu.edu (free to use, also in products, but the data itself may not be resold, even in converted form; created with funding from NSF EIA-0196217). All other movements, jumping and climbing included, were made for the game. Head, hair, clothes, the print of the shirt, accessories, dog and all textures: own work for the game.
