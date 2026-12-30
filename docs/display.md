# The display and the menus

There are two worlds and one line. Over the picture words stand in cream on a soft dark that is only where the words are, and one golden line, drawn with a broad pen like the course on an old sea chart, carries them. Everything the player can do is a harbour on this line: a ring. Everything that is a menu is a leaf of the grandfather's log: old paper, brown ink, and on it the same line and the same rings. There are no boxes, no bars and no filled buttons.

- [The parts](#the-parts)
- [Over the picture](#over-the-picture)
- [The leaves](#the-leaves)
- [Sizes and colours](#sizes-and-colours)
- [A new mark](#a-new-mark)
- [A new button in the display](#a-new-button-in-the-display)
- [A new leaf](#a-new-leaf)
- [Rules that keep it fast and readable](#rules-that-keep-it-fast-and-readable)
- [Checks](#checks)

## The parts

| File | What it does |
|---|---|
| `course.js` | The line itself (`plotter`) and the pen for small marks (`pen`). Conversations use the same file |
| `marks.js` | Rings (`hoop`), all small marks (`ICON`), a line on a small canvas (`line`), and `SIZE`: how much larger everything is on a large monitor |
| `display.js` | The display over the picture: quest, rank, harbours, bag, prompt, names, way point, messages, race |
| `leaf.js` | The ink on the leaves: courses, the ring around a chosen word, sliders, the places on the chart |
| `index.html` | The styles in three blocks: display and conversation, film and loading picture, menus. And all screens |
| `assets/soft.webp` | The soft dark behind words |
| `assets/leaf.webp`, `book.webp`, `book_s.webp`, `slip.webp` | The paper: one leaf (upright), the open book (wide), the same smaller for phones held sideways, a scrap for a question. Calculated, no photograph |

`main.js` and `quests.js` say what is to be shown, these files say how it looks.

## Over the picture

| Part | Where | What it says |
|---|---|---|
| Quest | top left | The place, below it the course: sailed up to the mark, planned from there to the ring. Then what is to be done. News opens it for eight seconds and shows the name of the quest as well; on a computer it stays open |
| Chart, harbours | top right | A torn strip of the chart, below it hint, log and menu on one line that comes in from the edge |
| Rank | below the chart | A short course to the next rank. On phones only when there are new points |
| Bag | bottom middle | The things stand on the line as on a shelf. The chosen one is lifted and lit |
| Prompt | above the bag | A word on the line and a ring with what is done: talk, take, look, use, or the letter E. All of it is the button |
| Stick, jump, run, let go, paw | bottom corners | Touch only. Run, let go and paw lie on a circle around jump |
| Names, way point | in the picture | Names have no dark patch, only a tight dark glow around their letters (`--glow`). The name in reach is lit. The ring with the arrow points to the goal while nothing of it can be seen, the distance stands below it |
| Message, new quest, race | top middle | `toast`, `banner`, `racing` |
| Crossing | top and bottom | A boat on the course from the harbour to the rock, below it what the boatman says and how to steer. Its styles are in `gfx/crossing.js` |

Every function in `display.js` draws only when its value has changed. `display.again()` draws all lines once more; it runs by itself when the size of the window changes. Call `display.harbours()` when a button on the circle comes or goes.

While a new quest is shown the page has the class `news`: names step back, and on small screens the display at the top as well. A name that would stand in the dark of a message is not shown. Messages wait while somebody talks and while a menu is open. On phones lower than 600 px the name of the place makes room as long as there is news about a quest.

## The leaves

`leaves.again()` in `main.js` runs whenever a screen opens or something on it changes. It looks for these classes on the open screen and draws what belongs to them:

| Class | What is drawn |
|---|---|
| `mbtns` with `mb` | A list of entries: the course through all rings `rb` |
| `ch` | Words to choose from: a ring drawn by hand around the one with the class `on`, or with a checked radio button |
| `sea` | A slider: sailed up to the boat, dashed behind it |
| `rule` | The line below a heading |
| `part` with `data-v="0.4"` | The way from one rank to the next |
| `down` | A course down the page through the marks `mk`: quests, steps |

The arrow keys go from entry to entry, Escape goes back, the tab key goes through everything. In the list of quests the one that is followed stands first; the order stays as it is while the list is open, so that nothing jumps away under the finger.

Upright a leaf is one page, wide it is the open book (`leaf book`) with two pages, and a small question is a scrap (`leaf slip`). The title is no leaf: its entries are harbours over the picture, at the side where nobody stands.

The signs on the chart are drawn in `drawMarks` (`main.js`) and `mapMarks` (`quests.js`), for the small chart (`s` below 1.5) and for the large one. Use the function `toMap` that is handed over, not the one from `map.js`: on the large chart it puts a sign beside the ring of a place instead of below it. Its fourth argument is half the size of the sign in pixels; with it the names of the places keep clear of the sign.

## Sizes and colours

| | Over the picture | On paper |
|---|---|---|
| Text | cream `#f7ecd4` on night `#05141e` at 62 % and more | ink `#2a190f` |
| Second text | `#dcd3bc` | `#5a3a22`, pencil `#554e45` |
| The line | gold `#f2c46d` | `#3a2111` |
| Marks | main story gold, villagers `#ff9a78`, explore `#7fd3c4`, mystery `#c3abff`, challenge `#a6dd6a` | the same as inks: `#7a4a12`, `#93291a`, `#1d5c57`, `#553788`, `#466416` |
| Chosen, focus | lighter gold, light behind it | blue `#0b2a41` |
| Titles | Pirata One 25 px | Pirata One 41 px, 28 px for a quest |
| Text sizes | 17 to 21 px, nothing below 15 | 20 to 24 px, captions 17.5 px |
| Rings | 44 to 66 px, the stick 124 px | 40 and 48 px |

Gold and the colours of the quests are for marks and large letters, not for small text. The letters are Grenze and Pirata One, both in `assets/fonts/`. Nothing comes from another server.

On monitors above 1280 × 720 the display grows with `--k` and the menus with `--z` (`SIZE` in `marks.js`). On phones and tablets both are 1.

## A new mark

One line in `ICON` in `marks.js`. A mark is drawn into a square of 26 units with the middle at 0 0: `P('M…')` is a stroke of the broad pen, `F('M…')` a filled shape. It takes the colour of the text around it, so the same mark is cream over the picture and brown on paper.

In the page it stands as `<i data-ic="wheel" data-ring="40" data-size="24"></i>`: the mark, the ring around it, the size. In a script it is `hoop(40) + icon('wheel', 24)`.

## A new button in the display

Put it into the row at the top right, everything else happens by itself:

```html
<button class="ib rb" id="flagbtn" data-t-aria="U.flag" aria-label="Flag"><i data-ic="anchor" data-ring="44"></i></button>
```

The line at the top right goes through all buttons in `.ibtns`. A button needs at least 44 × 44 px, a name for screen readers and a place that is not below the thumb on the stick. Three rings are what an upright phone has room for: with a fourth one the quest at the top left (`.tl`) has to become narrower there, otherwise its name runs into the first ring.

## A new leaf

```html
<div class="screen log" id="letters" role="dialog" aria-modal="true" data-t-aria="U.letters" tabindex="-1" hidden>
 <div class="leaf book">
  <header><h2 data-t="U.letters">Letters</h2><i class="rule"></i></header>
  <button class="x rb" type="button" data-back data-t-aria="U.close" aria-label="Close"><i data-ic="close" data-ring="44" data-size="21"></i></button>
  <div class="panel one mbtns">
   <button class="mb" data-open="settings"><i class="rb" data-ic="wheel" data-ring="40" data-size="24"></i><span data-t="U.settings">Settings</span></button>
  </div><i class="dn" data-ic="down"></i>
 </div>
</div>
```

Then add `'letters'` to `SCREENS` in `main.js`. A button with `data-open="letters"` opens it. The way back is always the cross at the top right.

- `panel` is the part that scrolls when there is more than fits. The small arrow `dn` behind it shows that there is more.
- The words keep clear of the torn edge by themselves: `--l`, `--r`, `--t` and `--u` are the edges of the leaf, `--gap` is the fold between two pages.
- A choice is a `<div class="ch" role="group" aria-labelledby="…">` with buttons in it; give the chosen one the class `on` and call `leaves.again()`.

## Rules that keep it fast and readable

- Lines are drawn once. Nothing in the display is laid out or painted while nothing changes. The small chart is painted again only when the player has moved.
- No `backdrop-filter`: it is slow on phones. The dark behind words is a gradient or `soft.webp`; a single name in the picture gets `text-shadow: var(--glow)` and nothing else.
- Text has a contrast of at least 4.5 : 1, over a white beach as well. This is why the dark behind words has at least 62 %.
- One message at a time: small messages and the name of a quest wait for each other, for a conversation and for an open menu. A conversation that begins sends the news away; what could not be read yet comes again.
- Everything works with the keys: the arrows go from ring to ring, arrow and page keys move a long page, and the way back leads to the entry one came from.
- With `prefers-reduced-motion` everything is there at once.
- Longest names have 16 letters, and Spanish is longer than English. Look at both.
- The oldest browsers are Chrome 89, Firefox 108 and Safari 15.4: no `translate:` as a property of its own, and `mask-image` with `-webkit-` in front as well.

## Checks

`tests/game/n_display.js` opens every state of the display and every leaf in all sizes and both languages, with long names. It looks for text that is cut off, lies on other text or below the stick, for letters that are too weak over white, for a keyboard focus that cannot be seen, and for work that is done while nothing changes. `tests/game/n_screens.js` goes through all screens the way a player does. `tests/game/n_break.js` tries to break it (turning the phone, news in a race and at sea, the other language in every menu, old saves, wrong settings), and `tests/game/n_quiet.js` counts layouts and painting in a trace of the browser.

```sh
cd tests
./run.sh display                                   # everything, both languages
node game/n_display.js phones es 1                 # one group, with pictures in out/pictures
```
