# Putting the film into the game

`install.py` takes the six finished files of the film (`intro_p`, `intro_o` and `intro_l`, each as .mp4 and .webm: upright, square, wide) and puts them into the game:

```
python3 -I install.py <folder with the six files> [game folder]        # the game folder is /tmp/vedra/game if none is given
```

- cuts each file at its key pictures into four pieces (0, 4, 8 and 12 s) without computing anything anew, so the page can start after the first piece
- makes the title pictures `intro_*.webp` and the two tiny pictures inside `index.html`
- writes the list of the pieces with their sizes into `intro.js` (mark `FILM`)
- sets two more marks: `PREF` in `index.html` (the smaller kind of file comes first) and `WIDE` in `intro.js` (whether there is a lettering lit from the left for wide screens)
- copies the lettering from `../title` and the music from `../score`, if they have just been built there
- says what is wrong with the files, for example a missing key picture

Needs ffmpeg and Python with Pillow.

`join.py <folder>` makes the six files again from what the game already holds, without a loss: the whole .mp4 files are in `game/media`, the .webm files are put together from their four pieces. Use it to change only one of the six, or to try `install.py`.

Checked with the files of the game: the result is the same, except for 16 random bytes that ffmpeg writes into every .webm.

`suntable.py` prints where the sun stands in the picture at every half second, read from the camera in `../../src/shot.py`. The page lets its light grow from there (table `SUN` in `intro.js`). Needs numpy.

The tests of the page are in `tests/page`, among them a small film with numbered pictures that shows whether a piece starts a picture too early or too late.
