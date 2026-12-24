# The spoken lines

The four people of the island speak English and Spanish: Tomeu, Pepa, Bruno and the Keeper. The voices are made by a computer from the texts of the game, with Kokoro-82M. No actor was recorded and no voice was copied.

322 texts are spoken, in 330 recordings (a text with the dog's name has two). They lie in `game/assets/voice/`: one mp3 for each language and person, with all sentences one after the other, and `index.json`. The index says for every text at which byte its sound begins, how many bytes it has and how many seconds it takes. A text is found by a hash of the words on the screen, so **a text that is changed in the game goes silent until it is spoken again**. `game/voice.js` plays the recordings and moves the mouth with them.

## What you need

- Node.js 22, Python 3.13, ffmpeg with libmp3lame
- the speech model, 354 MB, loaded by `fetch.sh`. A graphics chip is not needed

```
sources/setup.sh                      # once: makes /tmp/vedra point to this repository
cd /tmp/vedra/voice
./fetch.sh                            # the model, into dl/
python3.13 -m venv venv && venv/bin/pip install -r requirements.txt
```

## Speaking new or changed lines

1. Change the text in `game/story.js` or `game/story_quests.js`, in both languages.
2. If the text is new, add its key to the person in `WHO` in `lines.mjs`. If the text also tells what happens and only the part in quotation marks is spoken, add it to `QUOTED` too.
3. Speak it, pack it, listen, check:

```
node lines.mjs                                  # says which recordings are missing
venv/bin/python make.py                         # speaks them, into tmp/out/
node pack.mjs                                   # packs all voice files into tmp/pack/, the game stays as it is
                                                # the new lines are also in tmp/mp3/, one file each: listen to them
VOICE=/tmp/vedra/voice/tmp/pack node check.mjs  # does every spoken text of the game find its recording?
OUT=/tmp/vedra/game/assets/voice node pack.mjs  # now into the game
node check.mjs
tests/run.sh job n:n_voices:en n:n_voices:es    # in the main folder: the voices in the running game
```

Speaking takes about as long as the sentences last, and a few seconds to load the model. The rest is done in seconds.

`node lines.mjs list` prints every line as it is spoken.

## Changing a voice or a pronunciation

At the top of `make.py`:

- `CAST`: for every person and language the mix of Kokoro's voices, half tones up or down, speed, reading rules and loudness
- `SAY`: words of the island in phonetic letters, because the English reading rules would spoil them

A recording that is already in the game is only spoken again when it is asked for: `venv/bin/python make.py es_pepa --all` speaks all of Pepa's Spanish lines, `make.py en_tomeu_D.t1r --all` a single one. Then go on with `pack.mjs`.

## Names

The player types two names. The player's name is never spoken: `lines.mjs` takes `{you}` out, and the sentence has to work without it. `{dog}` is spoken in two ways: "Happy" if the dog has that name, otherwise "your dog" / "tu perro".

The results of the dog race are put together from three recordings: "Time: 47", "point 3 seconds", the medal.

## The files

| File | What it does |
|---|---|
| `lines.mjs` | Reads the texts of the game, knows who says what, and compares with the recordings that are in the game. Writes `lines.json` |
| `make.py` | Speaks what is missing. Can be stopped and started again |
| `lib.py` | Loads the model, measures loudness (ITU-R BS.1770), pitch and spectrum |
| `pack.mjs` | Cuts the existing recordings out of the game's files, adds the new ones as mp3, writes all files and the index. `--part` packs although recordings are missing |
| `check.mjs` | Looks up every spoken text the way the game does, with six pairs of names, and decodes the files. Ends with an error if one is missing |
| `quality.py` | Measures all recordings and prints those that fall out of the row: loudness, peak, silence, pitch, speed. Needs a `pack.mjs` run before |
| `asr.py en`, `asr.py es` | Listening test: a small speech recogniser learns from the old recordings and has to recognise the new ones. A line "TAKEN FOR" means: listen to this one. A few minutes |
| `fetch.sh`, `requirements.txt` | The model and the Python packages with their exact versions |

## What is not here

- `dl/`, the model: too large, and `fetch.sh` loads the same files again (it checks their SHA-256).
- `venv/`, `tmp/`: made by the steps above.
- The uncompressed recordings (22.6 minutes). `make.py --all` makes them again in about 20 to 25 minutes on four processor cores. With the same versions they come out the same to the last sample; that was tested with six recordings, on the kind of computer they were made on. Another processor may give small differences.
- **57 of the 330 recordings come from an earlier version of these scripts.** They exist only inside the mp3 files of the game, and `pack.mjs` takes them from there. So do not delete the files in `game/assets/voice/` before packing: `make.py --all` would speak those lines too, but they would sound slightly different.

## Licences

| Part | Licence |
|---|---|
| Kokoro-82M v1.0 by hexgrad, https://huggingface.co/hexgrad/Kokoro-82M | Apache-2.0 |
| kokoro-onnx 0.6.1 by thewh1teagle, https://github.com/thewh1teagle/kokoro-onnx, also the source of the two model files | MIT |
| ONNX Runtime | MIT |
| phonemizer, and eSpeak NG inside espeakng-loader (they turn text into sounds) | GPL-3.0. Only used as tools here, nothing of them is in the game |
