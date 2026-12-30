# What the game was made with

The scripts, models, textures and recordings behind the film, the music, the figures, the pictures and the voices. The game runs without this folder. You need it only if you want to change one of these parts.

| Folder | What it makes |
|---|---|
| [film/](film/README.md) | The intro film: island, sea, chart, cliff, the pair, title, sky, and how the pictures become a film |
| [film/parts/score/](film/parts/score/README.md) | The film music |
| [film/parts/page/](film/parts/page/README.md) | Puts a new film into the game |
| [hero/](hero/README.md) | The player and the dog: heads, clothes, coat, movements |
| [hero/islanders/](hero/islanders/README.md) | Tomeu, Pepa and Bruno |
| [engravings/](engravings/README.md) | The copper engravings that show the old stories |
| [models/](models/README.md) | The goat, the Keeper and the cats |
| [scenery/](scenery/README.md) | Clouds, cave, leaves, the ball, and the lighter files for phones |
| [voice/](voice/README.md) | The spoken lines |
| [npmtools/](npmtools/README.md) | The programs that pack models and pictures. The other folders use them |

The sounds of the sea, the wind and the animals are finished recordings in `game/assets`, see [game/CREDITS.txt](../game/CREDITS.txt). The guitar music during play is not a recording: `game/audio.js` makes it up in the browser.

## Before you start

```
sources/setup.sh
```

The scripts use the fixed path `/tmp/vedra`. This makes it point to this folder, wherever the repository lies on your computer. After a restart `/tmp` may be empty, then run it again.

Each folder says at the top of its description which programs it needs. Nothing gets installed by itself. Everything was made on Linux with Python 3.12 or 3.13, Node.js 22 and Blender 5.3.

## How a change gets into the game

Most scripts write into folders called `tmp`, `out` or `work`, which git ignores. Some replace finished parts that are kept here: models (`.blend`), numbers (`.npz`, `.json`) and pictures in `hero` and `film/parts`. `git status` shows them, and `git checkout -- <file>` brings the old one back.

The game changes only when you copy the finished files to `game/assets` or `game/media`; every description says how. One script does it by itself: `film/parts/page/install.py` writes the film, its music and its lettering straight into the game. Afterwards run the tests, see [tests/README.md](../tests/README.md).

## What is not here

- Installed packages and downloads. Every folder has a list or a script that fetches the same versions again.
- The individual frames of the film (more than 7 GB, too large for GitHub). [film/README.md](film/README.md) says how to calculate them again; that takes some hours.
