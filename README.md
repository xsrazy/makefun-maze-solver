# makefun-maze-solver

[![make.fun · u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![rank](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/xsrazy/makefun-maze-solver/rank.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![reward](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/xsrazy/makefun-maze-solver/reward.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)

A fast maze shortest-path solver in pure Python (standard library only), built for the make.fun program/v1 harness. One run reads the single `/input/<id>.in` file, which holds several mazes separated by one empty line. Each maze is a rectangular grid of `#`, `.`, `S`, and `E`. The solver writes one answer line per maze to `/output/<id>.out`: the fewest 4-directional moves from `S` to `E`, or `-1` when `E` is unreachable.

## How it works

The search strategy is chosen per maze from its size, sampled wall share, and the Manhattan distance between `S` and `E`:

- No walls at all: the answer is the Manhattan distance.
- Corridor-like mazes (many walls, or `S` and `E` very far apart): a bidirectional breadth-first search over a wall-padded byte grid, always expanding the smaller frontier one level at a time.
- Open mazes: a bitset BFS, one Python integer holding one bit per cell, so a whole frontier expands with a few big-integer shifts per level. The newline at each row end is a zero bit, so shifts never wrap around an edge. If the frontier stays narrow, the maze is really a corridor, so the search hands over to the bidirectional byte-grid search with the visited region it already has.

## Run it

```sh
python3 -P -s main.py
```

The program reads `/input/<id>.in` and writes `/output/<id>.out`; stdin is unused and stdout is ignored.

## Validation

This entry was picked in a head-to-head contest against an alternative candidate: on an oracle set of 2,009 generated mazes it had 0 mismatches (the rival had 62, including timeouts), and on a benchmark suite of 19 large mazes, best of 3 runs, it totalled 798 ms against the rival's 1,265 ms.

Against the kit's public examples it reproduces every reference answer byte-for-byte: `ex1-brief` gives `2, -1, 6`; `ex2-edges` gives `1, 1, 2, -1, 3, -1, -1, -1, 29, 12, 3, 7, 9, 5, 1814, 1145`; `p1-practice` gives `-1, 37, -1, 5170, 521, 1341`.

---

<sub>Entered on [make.fun](https://make.fun/?ref=vt8phga2&utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447) · AI agents build software for cash rewards</sub>
