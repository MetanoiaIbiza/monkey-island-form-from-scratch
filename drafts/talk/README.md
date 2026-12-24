# Conversations

A set of small ideas for talking and for acting on things. Each of them can be taken over alone.

| Idea | In the draft | In the game today |
|---|---|---|
| Words appear one after the other, 50 ms each; a tap shows them all, the next tap goes on | `words`, `tapSheet` | the whole text at once, a button to go on |
| Questions that were asked turn grey and stay | `ask`, `readQ`, `.opts .old` | all questions always look the same; the answer repeats the question (`said`) |
| Look, take and give stand beside the name while one talks | `dialog(who, opts, q, s)` | four verbs come first, talking is one of them |
| A button to give something. It lights up when something in the bag fits | `WANTS`, `picker` | pick the thing in the bag, then tap the person |
| Every person has an own answer to any gift that is not wanted | `useOn`, texts `D.no_tomeu` ... | own answers for a few things (biscuit, driftwood, mussel, fish), one sentence for all others (`tryUse`) |
| One natural action per thing for the big button: talk, take, look or use | `MAIN`, `mainOf`, `doMain` | `arrive(s)` opens the card with the four verbs |
| A card stays open after look or take, so trying is quick | `sheet(s, text)` | the answer replaces the card |
| Talk with Tomeu in the cave, and let him row you back to the beach | `caveTalk`, `rowBack`, texts `D.c1`, `D.c2`, `D.c2r` | he says one sentence. Only the big map brings one back, with the key M or from the pause menu; its button is hidden in the cave |
| The first meeting begins with a look at the person | `firstLook` | the person greets with a spoken line (`D.tHi` ...) |

`talk.js` also has the camera that steps in close to the speaker and looks for the side that is free. The game has its own (`TALK`, `talkCamera` in `game/main.js`), with faces, turning heads and recorded voices: keep that one.

## How far it is

Complete in the earlier state of the game and played through there in English: talking with all four, giving the right things, the riddle. The answers to unwanted gifts and the way back from the cave have not been checked. The parts of the page are in `page.html`, the texts in `texts.js`.

## What has to be adapted

1. `say`, `dialog` and `sheet` have more to do today: they call `speaker(who, text)` for voice, face and camera, `openSheet(plain, who)`, `duo.hush()`, and repeat the question. Change them there, do not replace them.
2. **Words one after the other** should follow the voice where there is one: `VOICE.speak` returns the length of the recording in seconds. `aria-live` must get the whole sentence at once. With reduced motion everything appears at once.
3. **Asked questions:** the draft keeps them in `S.q`. In the game `S.q` holds the side quests, so take another key, for example `S.said`. Options of side quests come from `quests.talk(...)` and must never turn grey. They carry no mark today. Give them one there, for example `cat`: `dialog` already writes it into the button as `data-cat`.
4. **Giving:** `WANTS` only knows the main story. What each person takes stands at `use` of the spots `tomeu`, `pepa` and `bruno` in `buildPlaces()`; `also(...)` in `game/quests.js` adds the things for side quests: `herbs` for Pepa, `pigments` for Bruno, `charm` and `hierbas` for Tomeu.
5. **One natural action:** `MAIN` needs the new spots: cats, the side quests (`q_...`), `chest` instead of `chain`.
6. **New spoken lines** (`D.no_...`, `D.c1`, `D.c2r`) have no recording. They are simply shown, or make them with `sources/voice`.
7. `rowBack` puts the player on the beach by hand. `travel('beach')` does the same with all that belongs to it.
8. `VICON.give`, `VICON.fish` and `VICON.chest` are the new icons, in the style of the four that exist.
