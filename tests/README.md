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
tests/run.sh                         # everything: 206 jobs, an hour or more on 4 cores without a graphics chip
tests/run.sh story-en parts          # single lanes
tests/run.sh job p:en:1 t:names      # single jobs
```

Lanes can run at the same time in several windows. At most three jobs draw at once, whatever is started. A job that takes longer than 150 seconds counts as failed; set `LIMIT=300` on a slow computer. The lanes `film` and `film-sizes` compare picture and music in real time: run them while the computer has nothing else to do, otherwise the picture stutters, the music starts again in step with it, and tests fail that are fine.

| Lane | What it checks |
|---|---|
| `story-en`, `story-es` | The story from the first scene to the ending, the side quests, the crossing, the voices, saved games, the light of the day |
| `parts` | Names and outfits, petting the dog, goat, chest, settings, both languages, blocked storage, keyboard, missing files, the cats, what the two do while nobody does anything, the smugglers' cove, the golden course of a hint, the times of the spoken words, the shot list, and the engravings that show the old stories |
| `screens` | Every screen at five sizes, from 360 x 640 to 1280 x 720: nothing cut off, nothing covered, buttons big enough |
| `display` | The display over the picture and all menus in twelve sizes, from 320 x 568 to 1920 x 1080, with the longest names and words: nothing cut off, covered or below the stick, letters strong enough over white, keyboard focus, no work while nothing changes, reduced motion |
| `ground` | Jumping, climbing and swimming, walking to tapped places, walls, decks, camera, cliffs, and places one could get stuck in |
| `film` | The intro film: skipping, sound, seeing it again, browsers that refuse to play, slow lines, the seam of the loop, older browsers |
| `film-sizes` | The film and the title in nine window sizes, in both languages |

Results are written to `tests/out/`, which is not saved in the repository.

`CHROME=/path/to/an/older/chrome node tests/page/t_old.js` starts the game in that browser; the other tests in `tests/page` take `CHROME` too. The game was tried in version 89 and later. Older versions to download: from 113 on at `https://storage.googleapis.com/chrome-for-testing-public/132.0.6834.110/linux64/chrome-headless-shell-linux64.zip` (put in the version you want), before that at `https://storage.googleapis.com/chromium-browser-snapshots/Linux_x64/843831/chrome-linux.zip` (this number is version 89).

With `APK=/path/to/es-vedra.apk` the lanes (except the two of the film) play the game out of the finished Android app, see [android/README.md](../android/README.md).

## Files

- `common.js`: folders and the test browser
- `game/g_lib.js`, `game/g_robot.js`: open the game and play it like a person, by touch or with the keyboard
- `game/g_play.js` (story), `g_quests.js` (side quests), `g_tests.js` (parts), `n_*.js` and `cove_*.js` (one subject each)
- `game/n_bagheera.js`: the black cat alone. With names of gaits or actions it draws contact sheets, without it checks that no paw slides or sinks
- `game/n_friend.js [en|es] [walk|random|paws|places|talks|words]`: Bagheera as a companion: comes along over 300 m and to 200 random places without standing in the way, roofs, cave, map, crossing, water, rain, petting, exploring and climbing down again, gifts, names, all texts
- `game/n_pictures.js [lost|app]`: pictures that do not arrive, foam only where something stands in the sea, and the app never asks for a picture it does not hold
- `game/audit.js`: measures a screen the way a picky player looks at it, used by `n_screens.js`, `n_display.js` and `n_break.js`
- `game/g_shot.js`, `game/n_look.js`: take pictures of a scene or of given places, see below
- `game/saves/`: saved games from an earlier version, they must keep loading
- `game/n_company.js [en|es] [lines|lost|wheel|animals|drink|wall]`: cat, dog, animals and small talk together: how often somebody speaks without being asked, nobody lies in the way of the donkey, the cat and the hens, both drink at the spring, walks along walls
- `game/n_safe.js [crash|control|memory]`: a phone that closes the page at "Max" or "High" comes down step by step; the hint that "Max" is too much; what the passes behind the picture take on the graphics chip
- `game/n_app.js`: `android/build.py --check`, does the Android app still fit the game?
- `page/t_*.js`: the tests of the film, one subject each. The first line of each file says which
- `page/lib.js`, `page/server.js`: the game behind a line of a chosen speed, with the security rules of the page it is played on
- `page/stub.js`: a quick stand-in for the island, so the film can be tested without loading the 3D world. `page/pictures/` are its backgrounds, `page/mktexts.mjs` gives it the texts of the game
- `page/film/`: a small film with numbered pictures. Only `make.py`, which made it, needs `ffmpeg` and numpy
- `page/fonts/`: two fonts that older versions of the game took from the web (SIL Open Font License, see `OFL.txt` there), for `t_line.js` with `OLD`. Today's fonts lie in `game/assets/fonts`

## Pictures and loading times

`g_shot.js` and `n_look.js` need the game from a server. The pictures appear in `tests/out/pictures/`:

```
node tools/serve.js                                                          # in one window
GAME=http://localhost:8080 node tests/game/g_shot.js pet 390 844 en          # in another one
GAME=http://localhost:8080 node tests/game/n_look.js bar 390 844 10,8,0,.18,6.4
```

`node tests/page/t_line.js 10 60 2` measures how long loading takes on a line of 10 Mbit/s with 60 ms delay, twice. It brings its own server. With `OLD=<folder>` it compares with another version of the game.
