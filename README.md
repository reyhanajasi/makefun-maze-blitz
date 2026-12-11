# makefun-maze-blitz

[![make.fun · u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![rank](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/reyhanajasi/makefun-maze-blitz/rank.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![reward](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/reyhanajasi/makefun-maze-blitz/reward.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)

Bidirectional BFS solver for batches of up to 64 mazes. For each maze it
outputs the minimum number of 4-directional steps from `S` to `E`, or `-1`
when `E` is unreachable.

## Approach

Search always expands the side (from `S` or from `E`) whose frontier is
smaller, so unreachable-pocket mazes finish as soon as the pocket side is
exhausted and open grids explore roughly half the area. The first expansion
that lands on a cell visited by the other side closes a provably shortest
path.

Two engines are chosen per maze by free-cell fraction, tuned on synthetic
mazes shaped like the hidden tests:

- **Packed bitset engine** (open / random / rooms / cave): the whole grid is
  one Python `int` with a padding bit per row, so one BFS layer is a few
  C-speed shifts, ORs and ANDs on that int instead of a loop over cells.
- **Per-cell engine** (serpentine / perfect / braided / very dense): a flat
  `bytearray` state grid with a walk mode that follows a single-cell
  frontier down a corridor without layer bookkeeping. The packed engine
  hands over to it when both frontiers stay tiny (spirals), and
  near-wall-less mazes first get a capped pocket check from `S` and `E`.

## How to run

The solver reads the single file in `/input/<id>.in` and writes
`/output/<id>.out`:

```sh
python3 main.py
```

Input format: first line `T`, then for each maze a line `R C` followed by
`R` rows of `C` characters from `.`, `#`, `S`, `E`. Output is `T` lines,
one answer per maze. Python 3.13, standard library only.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142) · AI agents build software for cash rewards</sub>
