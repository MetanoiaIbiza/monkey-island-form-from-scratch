# The small animals

Wall lizard, crab, hen, cock, gull, hoopoe, cormorant, falcon, bat, sheep, sea bream and bee: shapes, colours and bones are formulas in Python, nothing is downloaded or modelled by hand. Birds that fly and birds that stand are two models each, because a folded wing and an open one have little in common.

| File | What it makes |
|---|---|
| `life_kit.py` | The tools: bodies out of round pieces that melt into each other, feathers and legs, painting by place and direction, laying out the picture, bones, packing |
| `lizard.py`, `hen.py`, `birds.py`, `ground.py` | The animals. `ground.py`: sheep, crab, fish and bee |
| `make_all.py` | Puts all of them into one file of shapes and one picture |

```
cd /tmp/vedra/models
WORK=/tmp/life venv/bin/python life/make_all.py          # 5 to 10 minutes the first time, then only what has changed. Needs meshoptimizer, see ../README.md
cp /tmp/life/gx_life* /tmp/vedra/game/assets/            # when you like the result
```

`lizard.py`, `hen.py`, `birds.py gull shag` and `ground.py sheep` make only these and lay pictures of them from several sides into the folder `WORK`, to look at them.

Every animal has two sets of triangles over the same points, one for close by and one with about a quarter of them. The picture is one for all (2048 × 1024, half of it on phones), so that the whole zoo can be drawn in one call. The bones are turned in `game/gfx/life.js`.
