#!/usr/bin/env python3
"""Shortest path in character mazes, one answer per maze.

Routing per maze:
  * no walls at all          -> Manhattan distance
  * corridor-like mazes      -> bidirectional BFS on a padded byte grid,
                                always expanding the smaller frontier
  * open mazes               -> bitset BFS, one bit per cell in a Python int;
                                if the frontier is still narrow at level 64
                                the maze is really a corridor, so it is
                                handed over to the bidirectional BFS

Input is the single file /input/<id>.in; the answer goes to
/output/<id>.out.  With no such file, stdin/stdout are used instead.
Mazes in the input are separated by exactly one blank line.
"""

import os
import sys
from glob import glob

# Byte -> '0'/'1' for building the open-cell bitmask: walls and the
# newline at the end of each row become 0, everything else becomes 1.
# Keeping the newline bit at 0 is what stops horizontal shifts from
# wrapping around the edge of a row.
_BIT_TABLE = bytes.maketrans(b"#\n.SE", b"00111")

# Byte -> cell state for the byte grid: 1 for open cells, 0 otherwise.
_STATE_TABLE = bytes(1 if c in b".SE" else 0 for c in range(256))

_INF = 1 << 30


def solve_bidirectional(block, width, height, sr, sc, er, ec):
    """Bidirectional BFS level by level on a wall-padded byte grid.

    Cell states: 0 wall, 1 open/unvisited, 2 reached from S, 3 reached
    from E.  The smaller frontier is expanded each round.  A meeting is
    recorded whenever an expansion step touches a cell reached from the
    other side; the search stops once the two frontier depths prove no
    undiscovered path can beat the best meeting found so far.
    """
    pw = width + 2
    grid = bytearray(pw * (height + 2))
    table = _STATE_TABLE
    pos = pw + 1
    for row in block.split(b"\n"):
        grid[pos:pos + width] = row.translate(table)
        pos += pw

    start = (sr + 1) * pw + sc + 1
    goal = (er + 1) * pw + ec + 1
    grid[start] = 2
    grid[goal] = 3

    size = len(grid)
    dist_from_start = [-1] * size
    dist_from_goal = [-1] * size
    dist_from_start[start] = 0
    dist_from_goal[goal] = 0

    front_start = [start]
    front_goal = [goal]
    depth_start = 0
    depth_goal = 0
    best = _INF
    g = grid

    while front_start and front_goal:
        # Any still-undiscovered S-E path is longer than
        # depth_start + depth_goal, so once best fits inside that bound
        # (plus the meeting step) it cannot be improved.
        if depth_start + depth_goal + 1 >= best:
            break
        if len(front_start) <= len(front_goal):
            front = front_start
            own, other = 2, 3
            dist_own, dist_other = dist_from_start, dist_from_goal
            depth = depth_start + 1
            forward = True
        else:
            front = front_goal
            own, other = 3, 2
            dist_own, dist_other = dist_from_goal, dist_from_start
            depth = depth_goal + 1
            forward = False

        nxt = []
        append = nxt.append
        do = dist_own
        dt = dist_other
        for idx in front:
            n = idx - 1
            s = g[n]
            if s == 1:
                g[n] = own
                do[n] = depth
                append(n)
            elif s == other:
                cand = depth + dt[n]
                if cand < best:
                    best = cand
            n = idx + 1
            s = g[n]
            if s == 1:
                g[n] = own
                do[n] = depth
                append(n)
            elif s == other:
                cand = depth + dt[n]
                if cand < best:
                    best = cand
            n = idx - pw
            s = g[n]
            if s == 1:
                g[n] = own
                do[n] = depth
                append(n)
            elif s == other:
                cand = depth + dt[n]
                if cand < best:
                    best = cand
            n = idx + pw
            s = g[n]
            if s == 1:
                g[n] = own
                do[n] = depth
                append(n)
            elif s == other:
                cand = depth + dt[n]
                if cand < best:
                    best = cand

        if forward:
            front_start = nxt
            depth_start = depth
        else:
            front_goal = nxt
            depth_goal = depth

    return best if best != _INF else -1


def solve_bitset(block, width, height, sr, sc, er, ec, s_pos, e_pos):
    """Bitset BFS: one Python int, one bit per input byte.

    Bit i corresponds to byte i of the block, so the row stride is
    width + 1 and the newline bit of every row is 0 in the open mask.
    Each level expands the whole frontier with four shifts.
    """
    open_mask = int(block.translate(_BIT_TABLE)[::-1], 2)
    frontier = 1 << s_pos
    goal_bit = 1 << e_pos
    remaining = open_mask ^ frontier
    stride = width + 1
    dist = 0
    while True:
        dist += 1
        frontier = (
            (frontier << 1)
            | (frontier >> 1)
            | (frontier << stride)
            | (frontier >> stride)
        ) & remaining
        if frontier & goal_bit:
            return dist
        if not frontier:
            return -1
        remaining ^= frontier
        if (dist == 64 or (dist >= 2048 and dist % 256 == 0)) \
                and frontier.bit_count() < 24:
            # Still (or again) a trickle: this is a corridor maze in
            # disguise, and per-cell BFS will finish it faster than
            # thousands more big-int levels.
            return solve_bidirectional(block, width, height, sr, sc, er, ec)


def solve_block(block):
    """Shortest S->E step count for one maze block, or -1."""
    nl = block.find(b"\n")
    width = nl if nl != -1 else len(block)
    stride = width + 1
    height = (len(block) + 1) // stride

    s_pos = block.find(b"S")
    e_pos = block.find(b"E")
    sr, sc = divmod(s_pos, stride)
    er, ec = divmod(e_pos, stride)
    manhattan = abs(sr - er) + abs(sc - ec)

    cells = width * height
    if cells > 20000:
        # Estimate wall density from an odd-step sample of roughly 16k
        # bytes; the odd step avoids aliasing with periodic patterns.
        step = (len(block) // 16384) | 1
        sample = block[::step]
        sampled_walls = sample.count(b"#")
        if sampled_walls == 0:
            if block.count(b"#") == 0:
                return manhattan
            density = 0.0
        else:
            # Density per cell: sampled newlines are not cells.
            density = sampled_walls / (len(sample) - sample.count(b"\n"))
    else:
        walls = block.count(b"#")
        if walls == 0:
            return manhattan
        density = walls / cells

    if density >= 0.32 or manhattan > 1250:
        return solve_bidirectional(block, width, height, sr, sc, er, ec)
    return solve_bitset(block, width, height, sr, sc, er, ec, s_pos, e_pos)


def solve_data(data):
    data = data.replace(b"\r\n", b"\n").strip()
    if not data:
        return ""
    answers = []
    for block in data.split(b"\n\n"):
        block = block.strip(b"\n")
        if block:
            answers.append(str(solve_block(block)))
    return "\n".join(answers) + ("\n" if answers else "")


def main():
    inputs = sorted(glob("/input/*.in"))
    if inputs:
        in_path = inputs[0]
        with open(in_path, "rb") as fh:
            data = fh.read()
        name = os.path.basename(in_path)[:-len(".in")]
        os.makedirs("/output", exist_ok=True)
        out_path = os.path.join("/output", name + ".out")
        fd = os.open(out_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
        with os.fdopen(fd, "w") as fh:
            fh.write(solve_data(data))
        os.chmod(out_path, 0o644)
    else:
        sys.stdout.write(solve_data(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()
