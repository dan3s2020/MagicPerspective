# V11_one — the V11 organism itself lives the child's worlds (2026-12-04, Claude)

Isolated copy of `v11/` (engine and the 9 worlds unchanged; `v11/` untouched). Start: the saved V11 brain
`results/polymath-s7.npz` — ONE persistent graph + ONE local rule that lived 9 worlds and predicts the shape of the
solution before the first move. Re-evaluated here first: maze2d 0.473 / solved 100 %, maze3d 0.159, SAT 0.228 / 100 %,
text 0.193 — identical to `v11/REPORT.md`.

## What was added (no new network, no table, no rule)
- `worlds/numbers.py` — **numbers as small games in order** (child v4 method; user 2026-12-01 "break it into several
  smaller mazes ... traverse them in order"). a+b / a−b laid into the organism's graph: digits of a and b, the
  operation, and candidate nodes for each small game (units, carry, tens, carry, hundreds). Before moving it lights the
  shape of the WHOLE answer; then plays the small games; a wrong candidate is refused (resistance = wall), stays marked,
  it tries again. Lived pairs = the child's lived sums; exam = the child's 2,967 hidden pairs (never lived).
- `widen.py` — **the body grows without loss** (child v4 method): 16 → 64 places per node, every old weight in place.
  Check: shapes after widening identical (maze2d 0.473, maze3d 0.159, SAT 0.228, text 0.194).
- `grow_one.py` — the same organism lives numbers **mixed half-and-half with its 9 old worlds** (balanced replay),
  20,000 unique worlds; `--ablate` switches off ONE piece at a time from the same start (shape, rounds, max, labels,
  replay, refused).

## Results (hidden exam = 2,967 pairs never lived; 9 old worlds = 16 unseen worlds each)
| Organism | whole answer right BEFORE moving (+ / −) | solved with no wall (+ / −) | walls per exercise (+ / −) |
|---|---|---|---|
| before learning numbers | ~0 % / 0 % | 0 / 0 | 10.2 / 10.7 |
| C=16, with shape organ | 21 / 18 | 82 / 3 | 4.85 / 7.48 |
| C=16, **without** shape organ | 22 / 0 | 1 / 7 | 9.89 / 7.89 |
| **C=64 (widened), with shape organ** | **122 (6.3 %) / 43 (4.2 %)** | **238 (12.3 %) / 28** | **2.97 / 6.12** |
| C=64, **without** shape organ | 18 / 0 | 8 / 9 | 10.01 / 8.01 |

What each piece demonstrably does here:
- **Shape organ** (predict the whole solution before moving): with it, 2.97 walls instead of 10.01 and 238 sums with no
  wall instead of 8 (same body, same worlds). Without it the organism barely learns numbers at all.
- **Growing the body** (16 → 64): whole answers before moving ×6 (21 → 122), walls 4.85 → 2.97; old knowledge kept at
  the moment of widening.
- **Resistance / walls**: every refused candidate is a wall on its path; walls fall from ~10 to ~3 per exercise.

Old worlds after living numbers (C=64, with organ; before → after, shape error at step 0, lower is better):
maze2d 0.473 → 0.744 (solved 100 → 94 %), maze3d 0.159 → 0.187 (100 %), SAT 0.228 → 0.285 (100 %), text 0.193 → 0.192,
graph 0.226 → 0.230 (solved 31 → 81 %), car solved 0 → 25 %, symbols 0.526 → 1.111, voter 0.550 → 0.735.
**Some old shapes got worse** (maze2d, symbols, voter): half-and-half replay is not yet enough protection.

## Honest verdict
The organism learns numbers by its own mechanism, and the shape organ is what makes it learn — that is shown.
But it is **far below** the child (child v4: 99.95 % / 98.8 % of hidden sums). The local rule must discover the digit
tables through messages between nodes, which 20,000 worlds were not enough for. Not done yet: the other ablations
(rounds, max, labels, replay, refused), sounds / dictionary / other child worlds in this organism, the 2-D
transformation games (V42 `Brain`, JS, in Braivour `transform-game-*`).

Reproduce: `python widen.py results/polymath-s7.npz 64 results/polymath-s7-C64.npz` then
`python grow_one.py --episodes 20000 --start results/polymath-s7-C64.npz --ablate none|shape --out ...` (CPU, ~70 min).
