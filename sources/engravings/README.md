# The old stories as copper engravings

When somebody in the game tells an old story, the picture changes to a plate from a travel book of about 1700, printed in brown on old paper. The plate draws itself: first the outlines, then the shading, last a small Latin line. `game/plates.js` shows it, `game/cues.js` says at which word (see [docs/conversations.md](../../docs/conversations.md)).

| Plate | What is told | The line under it |
|---|---|---|
| `legend` | Tomeu: the door in the sea cave | Porta sub cælo. |
| `sardine` | Tomeu: how he broke his oar | Sardina insolens. |
| `papergoat` | the shed with the charts | Capra chartophaga. |
| `ferrer_table` | old Ferrer in front of his stew | Cena frigescit. |
| `ferrer_boat` | "I always sailed alone" | Solus. |
| `signalfires` | the night Es Vedrà answered | Ignis & responsum. |
| `gullthief` | the stolen carved fish | Larus latro. |
| `oldrace` | flag to tower in under forty seconds | Capra esuriente velocior. |

## The files of the game

All in `game/assets`:

- `plate_<name>.webp` 1400 x 1400, grey: white is paper, black is ink. For computers, below 130 KB.
- `plate_<name>_m.webp` 900 x 900 for phones, below 60 KB. It is engraved once more with wider lines, not just made smaller.
- `plate_<name>_t.webp` 350 x 350: the grey value is the moment at which this place gets its ink.
- `plate_<name>_c.webp` 700 x 700: black where an outline is. Outlines run ahead of the shading, so for a moment the plate is a clean pen drawing.
- `plate_paper.webp`, the sheet, and `plate_words.webp`, the small lines (eight rows of 92 pixels in the order of the table).

## How a plate is made

No plate is a filtered picture. Every line is a stroke with a beginning, a swelling and an end.

1. **The scene** (`plate_<name>.py`) is built in 3D from models of the game (`unpack.mjs` opens them: goat, tower, rock, carved fish, Tomeu) and from own shapes (`geo.py`, `things.py`, `places.py`, `people.py`, `goods.py`, `birds.py`, `clay.py`). The units are pixels of a picture 1400 wide; `cam.back(x, y, z)` puts a thing where it has to stand in the picture.
2. **Light** as an engraver sets it: one strong light from the upper left, a little sky. `engrave.c` finds for every pixel what is seen there and how dark it is.
3. **Direction.** Each thing has a style: rings around an axis, along the grain, across a limb, along a slope. That gives a smooth field of directions.
4. **Even spacing.** A Poisson equation is solved so that the lines of one thing follow the field and keep their distance. The lines are the contours of the solution. Sky and water take their distances directly.
5. **Strokes.** Darkness makes a line swell or thin. In half shadow a second direction is laid over it at about 60 degrees, in deep shadow a third. Towards the light the line breaks into dashes and dots.
6. **Outlines** come from depth and normals, heavier on the shadow side. Things in front get a fine white border.
7. `finish.py` puts the strokes in the order of a hand (main thing first, crossed lines last) and writes the four files. The order stands in `sc.order` of each scene; what stands in `sc.last` is not outlined early (in `signalfires` the answer from Es Vedrà comes last of all).

`paper.py` makes the sheet, `words.py` the small lines (`PLATE_FONT` = the file of the font). Their letters come from the font IM Fell English Italic by Igino Marini (SIL Open Font License 1.1); only the drawn words are here, not the font.

## How to change a plate or make another one

You need Python 3 with numpy, scipy, pillow and scikit-image, gcc, and Node.js with the packages of [npmtools](../npmtools/README.md).

```
export GAME_ASSETS=../../game/assets NPMTOOLS=../npmtools PY=python3
./make.sh look sardine       # a fast grey look at the scene: test/pv_sardine.jpg, 10 to 60 seconds
./make.sh sardine            # engraves it and writes the four files to out, about 5 minutes on four processor cores
```

Then copy the files from `out` to `game/assets`. In the grey look, red is what an upright phone shows, blue a computer, green the part that is never cut. What matters most: a clear dark shape against light or a light one against dark, a lot of untouched paper, few directions, all lines of the sky level. If a file gets too big, set `sc.kd` a little above 1.

A new plate also needs a row in `words.py`, its name in the list `ROWS` of `game/plates.js`, and a place in `game/cues.js`.

The fisherman in `sardine` was drawn from the figure the game had until the end of December 2026. The newer figure has other parts, so `plate_sardine.py` needs a small change before it can be engraved again.
