# Music and sounds of the intro film

The scripts play the notes in `src/score.py` with recordings of real instruments, add the quiet sounds of the film (quill, gull, sea, the dog's breath) and write the two files the game plays: `game/media/score.mp3` (film and loop, 21.25 s) and `game/media/score_end.mp3` (ending, 5 s). `score.flac` and `score_end.flac` are the same music without loss, 48 kHz and 24 bit.

A build from freshly fetched recordings gives exactly the files of the game, byte for byte.

## Build

`sources/setup.sh` must have been run once. Needs ffmpeg and the environment `fit/venv` of the film (Python 3.12 with numpy, scipy, soundfile, numba and matplotlib), made by `../../src/envs.sh`.

```
P=/tmp/vedra/fit/venv/bin/python
python3 -I fetch_samples.py        # 121 recordings, 186 MB, checked by sha256
$P -I src/mix.py                   # about half a minute; writes score.wav, score.mp3, score_end.*, stems/ and tmp/parts.npz
cp score.mp3 score_end.mp3 /tmp/vedra/game/media/
for f in score score_end; do ffmpeg -y -i $f.wav $f.flac; done      # the versions without loss that are kept here
```

## Files

| File | What |
|---|---|
| `src/score.py` | the notes |
| `src/band.py` | the players: guitar, strings, flute, horn, harp, bells, drums |
| `src/sounds.py` | the sounds of the film |
| `src/engine.py` | sampler, room, loudness |
| `src/mix.py` | puts everything together |
| `src/used.py` | after changing notes: lists the recordings they need in `samples_used.txt`, then fetch again |
| `src/analyse.py`, `src/merge.py`, `src/trim.py` | measured the pitch of all 690 recordings: `samples.json`, and the last cents: `trim.json`. Only needed for new recordings: `fetch_samples.py all`, `analyse.py 0 2`, `analyse.py 1 2`, `merge.py`, `trim.py` |
| `src/verify.py`, `src/tune.py`, `src/look.py overview` | check the finished files: seam of the loop, loudness, beat, pitch, picture of the spectrum |

## How the music is built

6/8, one bar is 2.000 s. The film runs from 0 to 12 s, the loop from 12 to 20 s. From 12 s on everything repeats exactly, so a loop from 12.5 to 20.5 s sounds the same and is safer in browsers that leave the delay of the mp3 coder in the file. A minor (0 to 4 s), F and G, A major from 6 s; the ending goes from E7 to A minor, the first chord of the guitar in the game. The tune is shared with the unfinished game music in `drafts/`.

| Time (s) | Music | Sounds |
|---|---|---|
| 0 | high harmonic e, low drone of cellos and bass | one breath of the sea |
| 0.67 to 4 | guitar alone with the tune | the quill, in the rhythm of the bar |
| 4 to 6 | strings rise a, b, c sharp; harp | the gull at 4.42, 4.94 and 5.52 |
| 6 | A major: drum, strings, flute with the tune, horn | the handle of the lantern at 7.67 |
| 8 to 9.8 | violins climb, castanets far away | the shirt in the wind |
| 9.8 to 10 | a short breath of the orchestra | the dog breathes out |
| 10 | title, the highest point: bells and harp | |
| 12 to 20 | loop: guitar, strings, single harp notes | sea, wind, cloth |

The page lets the ending start on the next bar line and fades the loop out within 0.25 s. The music of the game starts 0.84 s after the ending, so that its first A minor falls on the last chord.

Measured: -17.2 LUFS, true peak -2.1 dBTP; the title is the loudest moment.

Sources and licences: [SOURCES.md](SOURCES.md)
