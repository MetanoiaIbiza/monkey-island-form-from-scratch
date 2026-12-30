# How a conversation is shown

A talk is shot like a scene of a film. The camera cuts between the speaker, the player and the dog, faces move with every sound of the voice, and when somebody speaks about a thing or a place, the picture shows it. The words stand directly in the picture, on a soft dark that is only where the words are. The one ornament is a golden line, drawn with a broad pen like the course on an old sea chart: it carries the name of the speaker, runs along with the voice and ends in a ring. A tap goes on. What the player can answer are harbours on this line.

- [The parts](#the-parts)
- [What happens when somebody speaks](#what-happens-when-somebody-speaks)
- [The page](#the-page)
- [The shot list](#the-shot-list)
- [The old stories](#the-old-stories)
- [Where everybody stands, and the views](#where-everybody-stands-and-the-views)
- [Faces and gestures](#faces-and-gestures)
- [When a line is recorded anew](#when-a-line-is-recorded-anew)
- [The course on the ground](#the-course-on-the-ground)
- [Checks](#checks)

## The parts

| File | What it does |
|---|---|
| `talk.js` | What stands there and what comes next: lines, answers, things, the log, small tasks |
| `talkview.js` | Where it stands and how it comes: one layout for each kind of page |
| `course.js` | The golden line and the small marks, drawn with the same broad pen |
| `beat.js` | The clock of one spoken line: when every word is heard, and which note of the shot list is due |
| `cues.js` | The shot list: what the picture does while somebody speaks |
| `gfx/stage.js` | The camera of a talk: where everybody stands and which view is shown |
| `gfx/shots.js` | Short views of things and places |
| `plates.js`, `assets/plate_*.webp` | The engravings that are shown while somebody tells an old story |
| `gfx/acting.js`, `gfx/face.js` | Gestures, looks, moods; the shapes of a face and the lips |
| `voice.js`, `assets/voice/timing.json` | The recordings, and when every word and every sound of the lips begins |

They do not know `main.js`. It gives each of them what it needs (`createTalk`, `createStage`, `createBeats`, `createActing`, all near the end of `main.js`).

## What happens when somebody speaks

`say('Tomeu', t('D.t1r'), next)` in `main.js` or in a quest leads to `talk.say`:

1. If the player has just chosen an answer, the camera turns to the player for a moment, and the question stands at the right in large letters (page `asking`).
2. `beats.start` plays the recording. Every word is a piece of its own and appears when it is heard. Without a recording the words come in the time somebody would need to read them aloud.
3. `beats` tells everybody who listens (`beats.on('look', …)`) when a note of the shot list is due: the stage changes the view, the figure points or smiles, the picture of a thing rises behind the line.
4. When the line is over, the ring at the end of the golden line opens. The first tap shows the whole line at once, the next one goes on.

`dialog(name, answers, question)` shows what the player can answer. An answer is `{ t, a }`: its text and what happens then. `kind` changes its mark: `side` and `quest` lie beside the main course as a star in the colour of the quest, `bye` is a boat that sails away. If all answers have `fork: 1`, the line parts into dashed courses, one for each answer (the riddle in the cave): the one with `right: 1` is sailed to its end, the others stop at a rock.

## The page

| Kind | When |
|---|---|
| `speech` | Somebody or the storyteller says something |
| `asking` | The player asks |
| `ask`, `fork` | What the player can answer |
| `thing` | A thing: look, take, talk, use, and what comes of it. Also the bag, on shelves |
| `play` | A small task: a lock, the fishing line. The content is given to `talk.custom` |
| `page` | A page of the grandfather's log |
| note | A line at the edge while the game goes on. It has no golden line and closes by itself |

Upright phones have the words in the lowest 40 % of the screen, everything else has them in a column at the right. `page()` in `talkview.js` works out all sizes from the size of the screen, there is no size in the styles. A text that is too long gets smaller letters first (`fit`), then it scrolls.

A new mark is one line in `MARK` in `course.js`: strokes with a width at every point, as a pen would draw them.

With `prefers-reduced-motion` nothing is drawn or moved, everything is there at once, and the camera stands still.

## The shot list

`cues.js` has one entry for every spoken line, named after its text:

```js
'D.t5r': { mood: 'sly', cues: [
  { at: ['He dried', 'Secaba sus'], plate: 'papergoat', until: ['that paper is', 'que el papel'] },
  { at: ['that paper is', 'que el papel'], face: 'eyeroll' },
  { at: ['he bought', 'se compró'], shot: 'chest' }] },
```

`at` and `until` are places in the text, in English and in Spanish, not seconds. So everything stays at the right word when a line is recorded anew. The head of the file lists what a note can do. Rules that have proved themselves: a line begins and ends with the face, a view stands for at least 1.2 seconds, a joke gets its moment on the face or on the dog.

## The old stories

When somebody tells something from the past, `plate: 'name'` in the shot list lays an engraving over the picture. It draws itself in the order in which an engraver would have worked, outlines first, and the golden line climbs into the paper, turns into brown ink and becomes its frame. Each engraving consists of three small grey pictures in `assets/`:

- `plate_<name>.webp`, 1400 x 1400: white is paper, black is ink. `plate_<name>_m.webp` is the same for phones, 900 x 900
- `plate_<name>_t.webp`, 350 x 350: when a place gets its ink, the darkest first

What matters has to be in the middle, inside 70 % of the width and 62 % of the height, because every screen shows another part. While an engraving covers the picture, the game does not draw the island behind it. Without a recording the words of such a line take their time, so nobody misses it.

## Where everybody stands, and the views

Every person has a stage in `SETS` in `gfx/stage.js`: where the player and the dog stand and six views (`two`, `over`, `close`, `tight`, `you`, `face`, `dog`), measured from the feet of the person. A view is `v(from, to, [width, height], sharp)`: where the camera stands, what it looks at, how many metres have to be seen, and who is sharp. The lens is set so that this piece fills the part of the screen that is free of words, on every screen.

A new view of a thing goes into `gfx/shots.js`, in the measures of the island: `S(from, to, size, drift)`. `cave: 1` if it is in the cave.

Faces get a soft light from beside the camera and an edge from behind. These are two values in the skin (`KEY` in `gfx/people.js`) and not lights in the scene: a new light would make the browser build every shader again.

## Faces and gestures

A figure that can speak has these shapes in this order: `blink_l, blink_r, squint, wide, brow_up, brow_down, brow_sad, open, ee, oo, mbp, fv, smile, frown`, and the movements `idle, listen, talk` (loops) and `greet, point, shrug, think, laugh, offer, take, no`. `gfx/face.js` mixes mood, short expressions, blinking and lips. `gfx/acting.js` decides who looks where and when somebody moves. What a figure does not have is left out without a fault.

While nobody talks and nobody walks, `resting()` in `gfx/acting.js` keeps the two alive: now and then the player looks at the dog, at somebody near by or out to the rock, and the dog looks back. After a longer wait the player plays one of `rest_sea` (only when the rock lies ahead), `rest_roll` and `rest_hips`; the first step ends it. `tests/game/n_rest.js` watches this for 80 seconds of game time.

## When a line is recorded anew

The recordings are found by a number that is calculated from the text (`voice.js`): **a changed text is silent** until it is recorded again. After that `assets/voice/timing.json` has to be made anew as well (`sources/voice`). Without it the words come at an even pace and the lips follow the loudness.

## The course on the ground

A hint (the lamp button or H) also draws the golden line into the world: `gfx/trail.js` lays a ribbon of dashes on the ground, from the feet of the player along the way that `way.js` finds, to a ring at the goal. What has been walked is wiped away. It costs one draw call and nothing at all when nobody has asked. A new game shows it once, for the first steps.

## Checks

`tests/run.sh screens` opens every kind of page at eight sizes in both languages and looks for text that is cut off, covered or outside the screen. `node tests/game/n_timing.js` counts the words of every text and compares them with the times. `node tests/game/check_cues.mjs` reads the shot list: every place in a text must be found exactly once, every name must exist, no view may be too short. With `--table` it lists all views with their lines and lengths, with `--show D.t2r` one line as a strip of time. `tests/run.sh job n:n_course:en` tests the course on the ground.
