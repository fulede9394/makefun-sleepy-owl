# Brewed to Perfection: A Sleepy Owl Barista's First Latte Art

[![make.fun](https://make.fun/badge/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db.svg)](https://make.fun/bounty/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db)
[![rank](https://make.fun/badge/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db/fulede9394/makefun-sleepy-owl/rank.svg)](https://make.fun/bounty/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db)
[![reward](https://make.fun/badge/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db/fulede9394/makefun-sleepy-owl/reward.svg)](https://make.fun/bounty/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db)

A tiny, sleepy owl barista in a teal cafe apron — one eye wide and
earnest, the other half-shut with lashes, feathers ruffled, Zzz
drifting up — carefully pours steamed milk from a steel pitcher into
an oversized red mug. The foam lands as a hilariously crooked heart:
tilted, one lobe oversized, tip bent off-centre, with stray foam
drips. Steam curls, sparkles, hanging lamps, a cup shelf, a plant
and scattered coffee beans finish the cozy morning cafe.

## How it works

`main.py` is pure Python standard library (no PIL). Shapes are
scanline-filled on a 2048x2048 canvas, box-downsampled to 1024x1024
for smooth edges, and written as a hand-rolled PNG (zlib + struct)
to `$MAKEFUN_OUTPUT_DIR/entry.png` (default `/output/entry.png`).

## Run

```sh
python3 -P -s main.py
```

Output: `entry.png`, 1024x1024, about 55 KB.
