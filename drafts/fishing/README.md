# Fishing

Fishing at the real sea instead of in a card. The player turns to the water and casts, a red and white float lands and bobs, after a while it is pulled under. Then a needle runs over a bar: three hits in the gold zone land the fish, three slips lose the bait. Every hit pulls the float closer, every slip lets it out again, and the fish flies through the air into the hand.

The present game has only the needle, in a card, with the same numbers (`fishing()` in `game/main.js`). It starts when the line is used on the sea.

## The files

- `fishing.js`: float, fish, line and ring on the water (`buildTackle`), start (`fishing`), the card (`fishCard`, `fishShow`), a hit or a slip (`reelIn`), every picture (`updateFish`), the camera over the shoulder (`fishShot`), and the lines that let the action button offer "Fish here" anywhere at the water.
- `page.html`, `texts.js`: styles and texts. New wording for texts the game has already: `S.fishText`, `H.cast`. Bar, needle and gold zone exist in the game already, under the same names.

## The course of one catch

| Phase | Time | What happens |
|---|---|---|
| `cast` | 0.28 s, then 0.75 s flight | the arm swings, the float flies to a point 7 m away with water deeper than 0.35 m. Directions with the rock in view and deep water are preferred, the boat is avoided |
| `wait` | 1.3 to 3.2 s | the float bobs, the card says to wait |
| `bite` | until 3 hits or 3 slips | the needle swings as a sine. The gold zone is 28 % wide and shrinks by 4 points per hit, not below 18 %; the needle gets faster by 0.3 per hit |
| `land` | 0.95 s | the fish flies into the hand: mussel away, fish into the bag, `F.caught = 1` |

`stopFish()` ends it early, for example when the player walks on. The bait stays then.

## How far it is

Complete in the earlier state of the game, played through there up to the landed fish. It has not been tried in the present game.

## What has to be adapted

1. `player.bones`, `turnBone` and `sideAxis` become `duo.actor('hero')`: `reach(point, k)` moves the right arm to a point, `hand(v)` gives the place of the hand, where the line starts.
2. The sea moves now. Put the float at `SEA.heightAt(x, z)` (from `game/gfx/core.js`) instead of 0, and the ring with it. `fx.bit(...)` makes splashes, see `burst()` in `game/gfx/crossing.js`.
3. Call `quests.onFish()` after the catch, as the present `fishing()` does; the side quest of Bruno counts the fish.
4. The camera: the game has no `close` and no `fishShot`. Add a branch in `updateCamera`, for example beside `if (STATE === 'cine' ...)`.
5. `updateFish(dt, tt)` belongs into `loop()` after `duo.update`, otherwise the movement of the arm is overwritten. `buildTackle()` belongs into `boot()`.
6. `nearWater()` is in the game already, word for word. `castSpot` does what the spot `sea` does in `updateHUD` (`if (!best && active === world && (sel || !MOBILE) && nearWater()) ...`): offer it on phones too, as soon as the line is in the bag.
7. Sounds: there is no `cast`, `reel`, `plop`, `splash`, `slip`. The present function uses `ding` with a rising pitch, `bubble`, `win` and `fail`. The music draft has made-up effects for all five.
8. The button `#reel` also has to work with Enter and the space bar, see `onkeydown` in the present function.
9. `stopRoute()`, `pace`, `onTap` belong to other drafts: `moveTarget = pendingSpot = null` does the same.
