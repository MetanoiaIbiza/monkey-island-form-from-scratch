# The rules of the page

The game is a page on claude.ai, a so-called artifact. That page has strict security rules, it runs on phones and on computers, and people who have started before want to go on. This is what every change has to respect. How the code is organised is in [code.md](code.md), the picture in [picture.md](picture.md).

- [Which files may be loaded how](#which-files-may-be-loaded-how)
- [On an ordinary web server](#on-an-ordinary-web-server)
- [Saved games](#saved-games)
- [Reduced motion](#reduced-motion)
- [Sound, input, languages, screens](#sound-input-languages-screens)
- [The film before the title](#the-film-before-the-title)
- [Before you publish](#before-you-publish)

## Which files may be loaded how

Two things in the code belong to claude.ai only: `window.claude.hot` lets the game go on where it was when a new version appears while somebody plays, and the meta tag `claude:search` describes the game for the search there. On any other web server both are simply ignored.

The page sends a content security policy. What it does not allow simply does not arrive, with an error in the console and nothing else. `node tools/serve.js` sends the same policy, so whatever works there works on the page. `FREE=1 node tools/serve.js` switches it off; use that only to find out whether the policy is the reason for an error.

| What | Allowed from |
|---|---|
| Scripts and modules | The game itself, `blob:`, cdn.jsdelivr.net (under `/npm/`), cdnjs.cloudflare.com, unpkg.com and a few others |
| Styles | The game itself, inside the page, fonts.googleapis.com, cdn.jsdelivr.net (under `/npm/`), cdnjs.cloudflare.com, unpkg.com |
| Fonts | The game itself, `data:`, `blob:`, fonts.gstatic.com, and the same three as for styles |
| Pictures, sound, film | The game itself, `data:`, `blob:` |
| **`fetch`** | **Only the game itself**, `blob:` and the two addresses of Google Fonts. Not `data:`, no other server |
| Forms, frames, workers | The game itself; frames and workers also from `blob:`, frames also from `data:` |

The complete list is `RULES` in `tools/serve.js`.

The page also runs in a sandbox. `alert`, `confirm` and `prompt` do nothing, and a file cannot be offered for download. The tests stop with an error if one of the three is called.

What follows from this:

- **three.js** comes from cdn.jsdelivr.net. Its address and version stand in `lib/three.js`, and every file takes it from there. The version has to stay as it is: `gfx/core.js` changes parts of it. Everything else belongs to the game and lies in `game/`, the four helper files of three.js too (`lib/three/`, made by `tools/helpers.js`).
- **No import map, no short names.** claude.ai asks for a module of its own before it sends the page. After that Chrome up to 132, Firefox up to 161 and Safari up to 18.3 refuse an import map, and `import … from 'three'` stops the whole game there. Every file therefore names what it loads by its place, such as `'../lib/three.js'`. `tools/serve.js` and the tests ask for such a module too, so the fault would be seen here.
- **No outside data.** No scores on a server, no statistics, no models or pictures from other addresses.
- **Figures are `.gltf.json` files**, a glTF whose binary part is written as text inside. The loader of three.js would open that part as a `data:` address with `fetch`, which is not allowed. `openModel()` in `main.js` therefore unpacks it and hands the loader one binary file. New models go the same way.
- **Pictures** can be loaded with `new THREE.TextureLoader()` or an ordinary `<img>`.
- **Sounds** are loaded with `fetch` and unpacked with `decodeAudioData`.
- **The film** is loaded in pieces with `fetch` and played through `MediaSource`. Browsers without it get one whole `.mp4` file, and if that fails too, the still picture.
- **Questions to the player** are screens of the game, never `confirm()`.
- **A changed file may need a new name.** Browsers keep pictures, sounds and models for a while. If a new version of a file does not fit the old code, or the other way round, give it a new name and change the name in the code. The spoken lines are the exception: `voice.js` compares their length with the index and loads a file again if it does not fit.
- **Nothing may stop the start.** If the fonts do not come, the page uses others. If a figure does not come after three tries, the player can choose: load the page again, or play with simple figures.

## On an ordinary web server

The folder `game/` also runs as a plain website, without any build step. `tools/cloudflare.sh <new empty folder>` makes a copy ready for Cloudflare (static assets of a Worker): the game plus a `_headers` file, which makes browsers ask for changed files and keeps the site out of search engines. With `--dry-run` it tries the upload, with `--deploy` it uploads. The sign-in for Cloudflare never belongs in the repository.

Such a server may send films only as whole files. The film before the title copes with that. Saved games belong to the address, so they do not move from one website to the other.

The game can also sit in a frame of another page of the same website: `<iframe src="…/index.html?lang=es" allow="fullscreen; autoplay">`. `lang=en` or `lang=es` hands over the language of the page around it and comes before the language of the saved game.

## Saved games

Everything is kept in the browser of the player (`localStorage`), nothing is sent anywhere. Four entries:

| Entry | What is in it |
|---|---|
| `esvedra-3d-v1` | The game, `S` in the code |
| `esvedra-settings` | The settings, `SET` in the code |
| `esvedra-max` | There only while a phone plays at the quality "Max" or high, see picture.md |
| `esvedra-duo` | Names and clothes of the player and the dog, the name of the cat |

The fields of the game:

| Field | Meaning |
|---|---|
| `v` | Always 1 |
| `lang` | `en` or `es` |
| `scene` | `world` or `cave` |
| `p`, `yaw` | Place `[x, z]` and direction of the camera |
| `inv` | The bag, a list of items |
| `f` | The flags of the story, for example `metTomeu: 1` |
| `seq` | The stones pressed so far in the cave |
| `disc` | Known places |
| `q` | Quests: `{ id: { st: 'active' or 'done', at, step, doneAt } }` |
| `col` | Things found once, for example shells |
| `cats` | How often each cat was stroked |
| `friend` | Bagheera: whether you have met, the lines that were said, the high places found, the number of gifts. An old saved game has none of it, and the cat then simply joins you |
| `xp`, `track`, `lastSide` | Points, the quest shown at the top, the last side quest |
| `necklace`, `paintedMap` | Two rewards |
| `fishN`, `fetchN`, `raceBest`, `raceMedal` | Records |
| `sniff` | What the dog has already smelled |
| `back` | Set when the browser took the graphics chip away (too many tabs, a phone call). The page then loads again and goes straight back into the game if this is less than ten minutes ago |

At the start `tidy()` in `main.js` repairs what was read: missing or damaged parts get their first value, unknown items are taken out of the bag, and what the story still needs is put back. Flags are left alone, with one exception: `gotKey` is taken back when the key is missing from the bag and the chest is still closed, so that the key can be found again.

**Rules for changes.** Somebody is always in the middle of the game when a new version appears.

1. Never rename or remove a flag, an item, a quest or a place that is in use. If something falls away, leave its name alone.
2. `v` stays 1. `tidy()` throws every other number away and starts a new game.
3. A new field needs a value when it is missing. Give it one in `fresh()`, or write `S.x || …` wherever it is read. If its type matters, check it in `tidy()`.
4. The steps of a quest decide from the state (`ok()`), not from counting. Then a player who already has the thing does not get stuck.
5. If the story asks for one more thing, think of those who are already past that point.
6. New houses and walls may stand where somebody has saved. At the start the player is moved out of them (`pushOut`, `openPlace`), this works by itself for everything in `solid.js`.
7. The storage can be blocked or full. Every read and write stands in `try … catch`, and the game has to run without it.
8. Names typed by the player have at most 16 characters. They go into texts only through `t()` and `tRaw()`: `t()` makes them harmless for `innerHTML`.

`tests/game/saves/` holds saved games of an earlier version. Check with them, and with hundreds of made-up states:

```
tests/run.sh job t:saves t:savesLive t:storage n:n_saves:en,story n:n_saves:en,end n:n_saves:es,walls
```

## Reduced motion

Some people get dizzy from moving pictures and say so in their system. The game asks `CALM.matches` (`duo.js`, and the same line in several graphics files) and `prefers-reduced-motion` in the styles. Today this happens then:

- the page has no animated styles
- instead of the film only a still picture of it is shown
- the camera cuts to a person who speaks instead of flying, and does not sway on the title
- no lightning, weaker gusts, fewer drops of rain
- the wet dog shakes himself more gently, the cats not at all
- fire and lantern do not flicker, the goat and the Keeper move more slowly
- the grain of the picture stands still

Whoever adds a movement of the camera, a flash, a shake or something that blinks asks `CALM.matches` too. Walking, waves and wind in the plants stay. Check with `tests/run.sh job t:calm`.

## Sound, input, languages, screens

- **Sound** starts only after the first touch or key, browsers want it so. `AUDIO.unlock()` is called for every touch, because a phone call can put the sound to sleep again.
- **Touch, mouse and keyboard** must each be enough for the whole game. A finger needs at least 44 points.
- **Both languages.** Every text exists in English and Spanish. Spanish is longer, so look at both.
- **Screens** are tested at five sizes, from 360 × 640 to 1280 × 720, upright and lying: `tests/run.sh screens`.
- **Everything that can be pressed** is a real button with a name for screen readers (`data-t-aria` in `index.html`).

## The film before the title

The head of `index.html` decides before anything is painted which way the page starts:

| Way | When |
|---|---|
| `film` | Normally |
| `still`, one picture of it | Reduced motion, a slow line or saved data, or back within ten minutes of playing |
| `quick`, no film at all | `?test=nointro`, `#preview`, automatic browsers of tests (unless `?film` is given), and when the page reloads itself after an update while somebody plays |

For trying it out: `?ext=mp4` or `?ext=webm` picks the kind of file, `?engine=pair` or `?engine=solo` plays the film without `MediaSource`.

The game must never wait for the film. `intro.js` ends it when something goes wrong, and `main.js` runs without it too. While nobody can see the page (`document.hidden`) the film neither begins nor runs, and that time does not count as a standstill. If the island is ready by then, the title comes without the film. How the film is made is in [sources/film](../sources/film/README.md).

## Before you publish

1. Play the part you changed with `node tools/serve.js`, with the console open. There must be no message about a blocked file.
2. Run the tests that belong to it, see [tests](../tests/README.md). All of them take about 40 minutes.
3. Look at it in both languages, upright and lying, and on a real phone.
4. Load an old saved game.

Then give all files of `game/` to the artifact as its new version. The line "Version" at the bottom of the settings (`index.html`) shows players which one they have, so change it every time.

The Android app does not change by itself: build it again, see [android/README.md](../android/README.md).
