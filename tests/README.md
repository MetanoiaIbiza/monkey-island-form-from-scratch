# Tests

They play the real game in a test browser: the whole story, the side quests, all screens, the ground, old saved games and the intro film, in English and Spanish.

## Set up

They need Linux with `bash`, `flock`, `timeout` and Node.js 22. Some tests also use `python3` with Pillow, and `openssl`.

```
cd tests
npm install                                                 # three.js, so that the tests need no internet
npm install --no-save playwright && npx playwright install chromium   # only if Playwright is not installed yet
cd ..
```

## Run

From the main folder:

```
tests/run.sh                         # everything: 112 jobs, about 40 minutes on 4 cores without a graphics chip
tests/run.sh story-en parts          # single lanes
tests/run.sh job p:en:1 t:names      # single jobs
```

Lanes can run at the same time in several windows. At most three jobs draw at once, whatever is started. A job that takes longer than 150 seconds counts as failed; set `LIMIT=300` on a slow computer.

| Lane | What it checks |
|---|---|
| `story-en`, `story-es` | The story from the first scene to the ending, the side quests, the crossing, the voices, saved games, the light of the day |
| `parts` | Names and outfits, petting the dog, goat, chest, settings, both languages, blocked storage, keyboard, missing files, the cats, the smugglers' cove |
| `screens` | Every screen at five sizes, from 360 x 640 to 1280 x 720: nothing cut off, nothing covered, buttons big enough |
| `ground` | Walls, decks, camera, cliffs, and places one could get stuck in |
| `film` | The intro film: skipping, sound, seeing it again, browsers that refuse to play, slow lines, the seam of the loop |
| `film-sizes` | The film and the title in nine window sizes, in both languages |

Results are written to `tests/out/`, which is not saved in the repository.

## One known failure

The job `n:n_edge` (lane `ground`) finds one real fault. Whoever runs diagonally along the edge of the eastern cliff, near x 138 and z -10, slips down 14 m to the shallow water. From there one can walk on. Every step is checked against the edge, but a plant or a wall may push the player over it afterwards. This line after `hitWalls(...)` in `updatePlayer` in `game/main.js` cures it; it is not in the game yet:

```js
if (speed && overEdge(ox0, oz0, p.x, p.z)) { p.x = ox0; p.z = oz0; }
```

## Files

- `common.js`: folders and the test browser
- `game/g_lib.js`, `game/g_robot.js`: open the game and play it like a person, by touch or with the keyboard
- `game/g_play.js` (story), `g_quests.js` (side quests), `g_tests.js` (parts), `n_*.js` and `cove_*.js` (one subject each)
- `game/g_shot.js`, `game/n_look.js`: take pictures of a scene or of given places, see below
- `game/saves/`: saved games from an earlier version, they must keep loading
- `page/t_*.js`: the tests of the film, one subject each. The first line of each file says which
- `page/lib.js`, `page/server.js`: the game behind a line of a chosen speed, with the security rules of the page it is played on
- `page/stub.js`: a quick stand-in for the island, so the film can be tested without loading the 3D world. `page/pictures/` are its backgrounds, `page/mktexts.mjs` gives it the texts of the game
- `page/film/`: a small film with numbered pictures. Only `make.py`, which made it, needs `ffmpeg` and numpy
- `page/fonts/`: the two fonts of the game (SIL Open Font License, see `OFL.txt` there), so that the tests need no internet

## Pictures and loading times

`g_shot.js` and `n_look.js` need the game from a server. The pictures appear in `tests/out/pictures/`:

```
node tools/serve.js                                                          # in one window
GAME=http://localhost:8080 node tests/game/g_shot.js pet 390 844 en          # in another one
GAME=http://localhost:8080 node tests/game/n_look.js bar 390 844 10,8,0,.18,6.4
```

`node tests/page/t_line.js 10 60 2` measures how long loading takes on a line of 10 Mbit/s with 60 ms delay, twice. It brings its own server. With `OLD=<folder>` it compares with another version of the game.
