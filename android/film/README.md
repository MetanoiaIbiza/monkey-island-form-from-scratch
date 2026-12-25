# The intro film inside the app

The app carries the film of `game/media` in a smaller form of its own: only VP9, which every Android phone has to be able to play, and only upright (`p`, 1080 x 1920) and wide (`l`, 1920 x 1080). Nearly square screens, such as tablets and unfolded phones, show the middle of one of the two; `build.py` moves the title there so that it does not cover the player.

| | Size | Picture quality (VMAF, 100 is perfect: average, weakest 5 %) |
|---|---|---|
| H.264 in `game/media`, one shape | 5.9 MB | upright 92.2, 88.4; wide 87.7, 82.7 |
| VP9 in `game/media`, one shape | 5.6 MB | upright 93.9, 87.6; wide 89.8, 80.3 |
| VP9 here, one shape | 5.1 MB | upright 93.9, 87.8; wide 89.8, 80.6 |

Each shape lies here in four pieces that begin at 0, 4, 8 and 12 seconds, as in the game: the page starts after the first piece and repeats the last one while the island is loading.

## Make it again

Needed when the film in `game/media` changes:

```
android/film/make.sh <folder with intro_p.* and intro_l.*>
```

Take the films without loss (`.mkv`) from step 4 in [sources/film/README.md](../../sources/film/README.md). `game/media` works as well, but the picture then loses a little a second time. It takes about 20 minutes on 4 cores. A second number is the rate in kbit per second (2050): less makes the app smaller and the picture weaker, most of all in the first seconds.
