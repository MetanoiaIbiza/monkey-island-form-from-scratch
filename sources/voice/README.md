# The spoken lines

The four people of the island speak English and Spanish: Tomeu, Pepa, Bruno and the Keeper. The voices are made by a computer from the texts of the game, with Kokoro-82M. No actor was recorded and no voice was copied.

348 texts are spoken, in 358 recordings (a text with the dog's name has two). They lie in `game/assets/voice/`: one mp3 for each language and person, with all sentences one after the other, `index.json` and `timing.json`. The index says for every text at which byte its sound begins, how many bytes it has and how many seconds it takes. A text is found by a hash of the words on the screen, so **a text that is changed in the game goes silent until it is spoken again**. `timing.json` says when every single word is spoken and what the mouth does meanwhile. `game/voice.js` plays the recordings and gives the words and the mouth to the conversation.

## What you need

- Node.js 22 (22.15 or newer), Python 3.13, ffmpeg with libmp3lame
- three.js for reading the words of the places inland, they stand in `game/places/*.js`: once `npm install` in the folder `tests`
- the speech model, 354 MB, loaded by `fetch.sh`. A graphics chip is not needed

```
sources/setup.sh                      # once: makes /tmp/vedra point to this repository
cd /tmp/vedra/voice
./fetch.sh                            # the model, into dl/
python3.13 -m venv venv && venv/bin/pip install -r requirements.txt
```

## Speaking new or changed lines

1. Change the text in `game/story.js`, `game/story_quests.js` or a file in `game/places/`, in both languages.
2. If the text is new, add its key to the person in `WHO` in `lines.mjs`. If the text also tells what happens and only the part in quotation marks is spoken, add it to `QUOTED` too.
3. Speak it, pack it, listen, check:

```
node lines.mjs                                  # says which recordings are missing
venv/bin/python make.py                         # speaks them, into tmp/out/
node pack.mjs                                   # packs all voice files into tmp/pack/, the game stays as it is
                                                # the new lines are also in tmp/mp3/, one file each: listen to them
VOICE=/tmp/vedra/voice/tmp/pack node check.mjs  # does every spoken text of the game find its recording?
OUT=/tmp/vedra/game/assets/voice node pack.mjs  # now into the game
venv/bin/python timing.py                       # when is which word spoken? Listens to the new lines, writes timing.json into the game
venv/bin/python timing.py --check               # words, mouth and loudness: do they fit together?
node check.mjs
tests/run.sh job n:n_voices:en n:n_voices:es    # in the main folder: the voices in the running game
node tests/game/n_timing.js                     # has every spoken text its times?
```

Speaking takes about as long as the sentences last, and a few seconds to load the model. `timing.py` speaks the new lines once more and takes as long. The rest is done in seconds.

Two more things hang on the words: `game/cues.js`, the shot list of the conversations, is tied to places in the texts (`node tests/game/check_cues.mjs` finds the ones that are lost), and the app has recordings of its own (`python3 android/voice/make.py`).

`node lines.mjs list` prints every line as it is spoken.

## Changing a voice or a pronunciation

At the top of `make.py`:

- `CAST`: for every person and language the mix of Kokoro's voices, half tones up or down, speed, reading rules and loudness
- `SAY`: words of the island in phonetic letters, because the reading rules would spoil them (English makes “eye-bizza” of Ibiza). What the rules make of a new name is worth a look before you record it: `make.phon()`

A recording that is already in the game is only spoken again when it is asked for: `venv/bin/python make.py es_pepa --all` speaks all of Pepa's Spanish lines, `make.py en_tomeu_D.t1r --all` a single one. Then go on with `pack.mjs`.

## When is which word spoken

The words on the screen light up when they are heard, gestures and views come at a certain word, and the mouth makes the shapes that belong to the sounds. For that there is `timing.json`:

```
{ "en": { "tomeu": { "0": { "w": [6, 28, 51, …], "m": ".uuEEnn…", "n": { "dog": [3] } } } } }
```

- The number is the first byte of the recording, as in `index.json`.
- `w`: when each word begins, in hundredths of a second. The words are counted as they stand on the screen: the text without tags, split at white space. Dashes and quotation marks belong to their word. A word that nobody speaks (the player's name, words told by the storyteller between two quotations) has a time too: that of the next spoken word, or a place in the pause in front of it.
- `m`: the mouth, one letter every 40 ms. `.` closed, `m` lips pressed, `f` teeth on the lip, `a` wide open, `e` half open, `i` wide and narrow, `o` round and open, `u` round and narrow. A capital letter is a stressed vowel. A letter is the shape at that moment, the game blends from one to the next.
- `n`: only in texts with typed names, which of the words are a name. A name of two words has two places on the screen; `voice.js` puts the second one in.

**Where the times come from.** The voice model works out a length for every single sound before it speaks. `timing.py` lets it speak every line once more with the same settings and keeps these lengths. For the recordings that come out the same to the last sample the times are therefore exact. For the 57 older recordings (see below) the new sound is laid on the old one, moment by moment, and the times move along. Behind a pause a word begins where the voice begins; the sound runs about 50 ms ahead of the lengths the model tells (`LEAD`, measured for each person). In the file that is in the game now the numbers of the dog race were measured in a shorter way: their sound lengths come from the model too, but they were not spoken again, and their beginning was found by loudness. `timing.py race --again` does it the long way (about 20 minutes).

What is known stays known: `pack.mjs` takes the times along when a recording moves to another place in its file, and `timing.py` only listens to lines that have none.

## Names

The player types two names. The player's name is never spoken: `lines.mjs` takes `{you}` out, and the sentence has to work without it. `{dog}` is spoken in two ways: "Happy" if the dog has that name, otherwise "your dog" / "tu perro".

The results of the dog race are put together from three recordings: "Time: 47", "point 3 seconds", the medal.

## The files

| File | What it does |
|---|---|
| `lines.mjs` | Reads the texts of the game, knows who says what, and compares with the recordings that are in the game. Writes `lines.json` |
| `make.py` | Speaks what is missing. Can be stopped and started again |
| `lib.py` | Loads the model, also so that it tells the length of every sound (`timed`). Measures loudness (ITU-R BS.1770), pitch and spectrum |
| `pack.mjs` | Cuts the existing recordings out of the game's files, adds the new ones as mp3, writes all files, the index and the times known so far. `--part` packs although recordings are missing |
| `timing.py` | Finds out when which word is spoken and what the mouth does, writes `timing.json`. Can be stopped and started again. `--again` listens to all lines once more (about 30 minutes), `--check` compares the result with the loudness of the recordings |
| `../../tools/words.mjs` | All words of the game and the shot list, for tools without a browser |
| `check.mjs` | Looks up every spoken text the way the game does, with six pairs of names, and decodes the files. Ends with an error if one is missing |
| `quality.py` | Measures all recordings and prints those that fall out of the row: loudness, peak, silence, pitch, speed. Needs a `pack.mjs` run before |
| `asr.py en`, `asr.py es` | Listening test: a small speech recogniser learns from the old recordings and has to recognise the new ones. A line "TAKEN FOR" means: listen to this one. A few minutes |
| `fetch.sh`, `requirements.txt` | The model and the Python packages with their exact versions |

## What is not here

- `dl/`, the model: too large, and `fetch.sh` loads the same files again (it checks their SHA-256).
- `venv/`, `tmp/`: made by the steps above.
- The uncompressed recordings (28 minutes). `make.py --all` makes them again in about 25 to 30 minutes on four processor cores. With the same versions they come out the same to the last sample; that was tested with six recordings, on the kind of computer they were made on. Another processor may give small differences.
- **57 of the 358 recordings come from an earlier version of these scripts.** They exist only inside the mp3 files of the game, and `pack.mjs` takes them from there. So do not delete the files in `game/assets/voice/` before packing: `make.py --all` would speak those lines too, but they would sound slightly different.

## Licences

| Part | Licence |
|---|---|
| Kokoro-82M v1.0 by hexgrad, https://huggingface.co/hexgrad/Kokoro-82M | Apache-2.0 |
| kokoro-onnx 0.6.1 by thewh1teagle, https://github.com/thewh1teagle/kokoro-onnx, also the source of the two model files | MIT |
| ONNX Runtime | MIT |
| phonemizer, and eSpeak NG inside espeakng-loader (they turn text into sounds) | GPL-3.0. Only used as tools here, nothing of them is in the game |
