# Phone screen

The screen while playing, made for thumbs. Like the conversations a set of ideas that can be taken over one by one.

| Idea | In the draft | In the game today |
|---|---|---|
| The stick starts where the thumb lands, anywhere in the lower left part of the screen. A short tap there still reaches the 3D view | `controls.js`, block "thumb stick" | a fixed stick (`#joy`) |
| Running by pushing the stick to its edge | `J.classList.toggle('run', ...)` | the same speed control (`stickPace`), without a sign for it |
| A near miss counts: 34 points around small things on a phone, 16 with the mouse, up to 26 m away | `pick(e)` | the finger has to hit the model |
| A button beside the goal that walks there | `goThere`, `#objgo`, `#sidego` | the goal opens the journal, one walks oneself |
| One large action button (78 points) with a picture of what will happen | `updateHUD`, `#prompt` | a button that opens the card of the thing |
| The bag is one button, the things open above it | `#bag`, `body.bagopen` | a row of things along the lower edge |
| Two goals under each other: story and dog | `#obj`, `#side` | two lines as well, with side quests of all kinds (`#trk`, `#trk2`) |
| The nearest thing is chosen with the direction one looks and the present goal | `best` in `updateHUD` | only the distance counts |
| Names use the same few elements again instead of new ones for every picture | `lblPool` | `innerHTML` every third picture |
| The number keys choose an answer while a card is open | `keydown` in `controls.js` | 1 to 9 always take something out of the bag |

## The files

- `controls.js`: fingers, mouse and keys on the 3D view, the stick, what a tap means.
- `screen.js`: goals, arrow to the goal, action button, names. `objective()` and `sideQuest()` are those of the earlier story and only here because the rest reads their result.
- `page.html`: styles for computers, upright and lying phones, with special rules below 375 points of width and 480 points of height, and the elements.
- `texts.js`: texts, also a new "How to play" (`U.how`).

## How far it is

Complete in the earlier state and played through there with an upright phone screen of 390 x 844 points. The styles also cover smaller and lying phones and computers, these were not checked. `CASTPOS` and `castSpot` stand here and in `../fishing/fishing.js`; one of them is enough.

## What has to be adapted

1. The game has more on the screen now: rank, journal button, two tracked goals, the run button, the paw menu, the rings of the race, banners. Take the ideas over one after the other and look at every size after each.
2. **The stick:** the present block in `game/main.js` ("virtual joystick") sets the same `joy.x`, `joy.y`, `joy.on`. The block below it makes taps of the other thumb work while the first one is on the stick; it must stay.
3. **Near miss:** goes into `pick(e)` between the test of the models and the ground. `s.lift` does not exist any more, the heights of names are in `updateLabels`.
4. **Walk to the goal:** needs ways over long distances, see `../routes/`. The target comes from `quests.goal()`, not only from `objective()`. Stop it at any touch of the stick, and not in the race.
5. **Action button:** needs `mainOf` from `../talk/talk.js`.
6. `wpMarker` (a floating sign over the goal) is `game/gfx/signs.js` now.
7. Everything that moves needs a version for reduced motion.
