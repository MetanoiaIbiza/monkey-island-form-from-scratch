# Tests

They play the real game in a test browser: the whole story, the side quests, all screens, the ground, old saved games and the intro film, in English and Spanish.

## Set up

```
cd tests
npm install                                             # three.js, so that the tests need no internet
npm install playwright && npx playwright install chromium   # only if Playwright is not installed yet
```

Some tests also use `python3` with Pillow, `openssl` and `ffmpeg`.

## Run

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
| `screens` | Every screen at eight sizes: nothing cut off, nothing covered, buttons big enough |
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
- `game/g_shot.js`, `game/n_look.js`: take pictures of a scene or of given places
- `game/saves/`: saved games from an earlier version, they must keep loading
- `page/lib.js`, `page/server.js`: the game behind a line of a chosen speed, with the security rules of the page it is played on
- `page/stub.js`: a quick stand-in for the island, so the film can be tested without loading the 3D world
- `page/film/`: a small film with numbered pictures, made by `make.py`
- `page/fonts/`: the two fonts of the game (SIL Open Font License, see `OFL.txt` there), so that the tests need no internet

`node page/t_line.js 10 60 2` measures how long loading takes on a line of 10 Mbit/s. With `OLD=<folder>` it compares with another version of the game.
