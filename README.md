# The Rock of Es Vedrà

A 3D adventure for phones, set on Ibiza in 1712. You, your dog Happy and the black cat Bagheera finish your grandfather's last map, which ends at the rock of Es Vedrà. English and Spanish.

![The end of the intro film: the player and the dog in front of Es Vedrà](pictures/16_intro_final_picture.jpg)

This is an original game in the spirit of the classic point-and-click adventures. Its story, characters, places and puzzles were made for it, and nothing was taken from another game.

![Conversations with Tomeu, Pepa and Bruno, and an engraving](pictures/19_conversations_on_the_phone.jpg)

## Play it on your computer

The game is a plain web page, there is nothing to build. Browsers do not load its parts from a double-clicked file, so it needs a small web server on your computer:

```
node tools/serve.js
```

Then open http://localhost:8080. Without Node.js, `python3 -m http.server 8080 --directory game` is enough for playing. Only the first one sends the security rules of the real page, see [docs/page.md](docs/page.md). You need to be online: the 3D engine (three.js) comes from the web.

## Play it on an Android phone

`python3 android/build.py` makes an app out of the game that runs without internet, see [android/README.md](android/README.md).

## What is where

| Folder | Contents |
|---|---|
| `game/` | The game. `index.html` is the page, `main.js` the game itself, `story.js` and `story_quests.js` its texts, `duo.js` the player and the dog, `friend.js` the cat, `places/` the three places inland, `intro.js` the intro film's player, `gfx/` the sky, sea, land, plants, weather, cave and places, `assets/` figures, sounds and voices, `media/` the intro film |
| `android/` | Makes the Android app out of `game/`, see [android/README.md](android/README.md) |
| `tests/` | Tests that play the whole game in a browser, see [tests/README.md](tests/README.md) |
| `docs/` | [How the code is organised](docs/code.md), [how the picture is made](docs/picture.md), [how conversations are staged](docs/conversations.md), [the display and the menus](docs/display.md) and [the rules the page has to keep](docs/page.md) |
| `sources/` | What the intro film, the music, the figures, the textures and the voices were made with, see [sources/README.md](sources/README.md). The game does not need this folder |
| `drafts/` | Started, but not in the game yet, see [drafts/README.md](drafts/README.md) |
| `tools/` | The small web server |
| `pictures/` | Pictures and videos from the making, see [pictures/README.md](pictures/README.md) |
| `archive/first-2d-version/` | The first version of the game, drawn in 2D |

## Credits and licence

Third-party parts and their licences are listed in [game/CREDITS.txt](game/CREDITS.txt). No licence has been chosen yet for what was made for this game: code, texts, figures, pictures, film, music and voices.
