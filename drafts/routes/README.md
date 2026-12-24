# Routes

Finds a way for walking between any two points of the island, around round and box-shaped obstacles, and tells whether something hides the camera.

## The files

- `nav.js`: `makeNav({ height, inside, x0, x1, z0, z1, maxSlope })`, no imports. It returns
  - `addRound(x, z, r, options)`, `addBox(x, z, halfWidth, halfDepth, turn, options)`: solid things. `options.off()` switches one off, `options.top` and `options.bottom` say up to which height it hides the camera.
  - `route(x0, z0, x1, z1)`: the corners as `[[x, z], ...]`, or `null`. A straight line if nothing is in the way, otherwise A* on cells of 1.25 m that are measured only where they are needed, then shortened to the corners.
  - `push(x, z)` moves a point out of solid things, `blocked(x, z)` asks, `hidesCamera(x, y, z)`, `reset()` forgets the measured cells after something was switched off.
- `walking.js`: how the earlier state used it: the list of solid things, walking along a route until something can be reached.
- `try.mjs`: a comparison with the route finder of the game on the land of the present island. `node drafts/routes/try.mjs` needs no browser and takes some seconds.

## Is it needed?

The game has its own `findWay` in `game/way.js`. It is made for the way around a house. It lays at most about 14 000 cells around start and goal and gives up after 7 000 steps, so far goals are out of its reach: it returns the way to the nearest place it found, and the player looks again from there, up to three times. The dog has a third route finder for long ways (`route` in `game/duo.js`, cells of 4 m, without the houses of the village).

`try.mjs` measured this, without houses and walls:

| | `nav.js` | `way.js` |
|---|---|---|
| 120 ways between random places, arrived | 120 | 51 |
| time for each on a computer | 9 ms | 71 ms |
| bar to cliff path, 188 m | 12 corners | ends 32 m before the goal |
| cove to quarry, 377 m | 15 corners | ends 166 m before the goal |

So `nav.js` is worth taking over for a button that walks to the goal (draft `phone/`), for taps on far places, and as the one route finder for player and dog.

## What has to be adapted

1. **Solid things.** `game/gfx/solid.js` keeps its own list (`solid`, `deck`, `pushOut`, `inSolid`). Do not keep two lists: let `inside` ask it, for example with `standAt(x, z)` of `game/main.js`, which is not a number where nobody can stand. Then `addRound` and `addBox` are not needed at all.
2. **Slopes and edges.** `maxSlope` is one number for everything. The game allows 1.15 and 2 on the cliff path, and nobody steps over the edge of a cliff (`edgeAt`). `try.mjs` uses .95 and closes the edges.
3. **Floors.** `height` must be `groundY`, so that decks and jetties count. Between a deck and the ground beside it there is a step, `okStep` in `updatePlayer` allows half a metre.
4. `route` measures cells on the first call and remembers them. Call `reset()` when something solid appears or disappears.
5. In `updatePlayer` the corners are used by `corner(p, stop)`: only the call of `findWay` there has to be exchanged. `nav.route` returns pairs `[x, z]`, `findWay` objects `{ x, z }`.
