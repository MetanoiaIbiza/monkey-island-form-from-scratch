# Dog

The dog runs ahead to the nearest missing page of the journal, waits when the player falls behind, sits down at the page and barks. A button with a paw starts it. In the same piece the goat walks away along a route instead of a straight line.

## Most of it is in the game by now

`game/duo.js` has a better version: `search()` leads to pages, to things of side quests and to the next goal, with the nose at the ground first, waiting (`searching`), and lines like `duo.searchGo`. The paw button opens a small menu (pet, search, throw). `chase()` lets the dog chase the goat away with his ball.

What this draft still has to offer:

- **Barking.** The dog of the game makes no sound at all. Here he barks when he starts and every 3.5 to 6 s while he sits at the page. The music draft has a made-up `bark` (`../music/music.js`), a recorded one would be better.
- **The goat on her own way.** `updateGoat` here follows a route at 3.4 m/s. In the game she trots in a straight line to the place beside the tower (`goatWay` in `game/main.js`), also through things that stand there.
- **Calling him back.** A second press on the button ends the search, with a whistle and a text (`S.seekBack`). The menu in the game has no such command.

## The files

- `dog.js`: following, leading (`updateDog`, `seekPages`), the goat (`sendGoat`, `updateGoat`).
- `page.html`, `texts.js`: the button and the texts.

The goat was seen walking away in the earlier state. The leading was built in there, too, but not checked. To use a part of it, replace `nav.route` by the `route` of `game/duo.js` or by `../routes/nav.js`, `snd.play` by `AUDIO.play` (the sounds have to be added to `SFX`), and leave out all conditions with `F.free`: the dog is always there now.
