"""Fastest maze shortest-path solver (make.fun program/v1).

Input file holds several mazes separated by one empty line; each maze is a
rectangular grid of '#', '.', 'S', 'E'.  One answer line per maze: the
fewest 4-directional moves from S to E, or -1.

Strategy, chosen per maze from its size, sampled wall share and the
Manhattan distance between S and E:
  * no walls at all: the answer is the Manhattan distance;
  * corridor-like mazes (many walls, or S and E very far apart): a
    bidirectional breadth-first search over a wall-padded byte grid,
    always expanding the smaller frontier one level at a time;
  * open mazes: a bitset BFS, one Python integer holding one bit per
    cell (the newline at each row end is a zero bit, so shifts never
    wrap around an edge).  If the frontier stays narrow, the maze is
    really a corridor, so the search hands over to the bidirectional
    byte-grid search with the visited region it already has.
"""

import os

# Translate grid bytes to '0'/'1' characters for int(..., 2):
# '#' and '\n' become 0 (blocked), '.', 'S' and 'E' become 1 (open).
_BITS = bytes.maketrans(b"#\n.SE", b"00111")
# Translate a bin() string of visited bits to bytes 0x00 / 0xff.
_VISITED = bytes.maketrans(b"01", b"\x00\xff")


def _bidir(state, width, front_f, front_b, dist_f, dist_b, mark_f, mark_b):
    """Bidirectional level BFS on a padded byte grid.

    state cells: 46 '.' open, 35 '#' / 10 '\n' blocked, mark_f visited
    from S, mark_b visited from E.  front_f / front_b are the current
    frontiers at distances dist_f / dist_b.  Expanding the smaller
    frontier first is safe: both visited regions are exact balls, so
    the first time an expansion touches the other region, the touching
    cell is on that region's frontier and df + db is the shortest path.
    Returns the distance, or -1 when a frontier dies out.
    """
    while front_f and front_b:
        if len(front_f) <= len(front_b):
            dist_f += 1
            nxt = []
            append = nxt.append
            for x in front_f:
                n = x - 1
                b = state[n]
                if b == 46:
                    state[n] = mark_f
                    append(n)
                elif b == mark_b:
                    return dist_f + dist_b
                n = x + 1
                b = state[n]
                if b == 46:
                    state[n] = mark_f
                    append(n)
                elif b == mark_b:
                    return dist_f + dist_b
                n = x - width
                b = state[n]
                if b == 46:
                    state[n] = mark_f
                    append(n)
                elif b == mark_b:
                    return dist_f + dist_b
                n = x + width
                b = state[n]
                if b == 46:
                    state[n] = mark_f
                    append(n)
                elif b == mark_b:
                    return dist_f + dist_b
            front_f = nxt
        else:
            dist_b += 1
            nxt = []
            append = nxt.append
            for x in front_b:
                n = x - 1
                b = state[n]
                if b == 46:
                    state[n] = mark_b
                    append(n)
                elif b == mark_f:
                    return dist_f + dist_b
                n = x + 1
                b = state[n]
                if b == 46:
                    state[n] = mark_b
                    append(n)
                elif b == mark_f:
                    return dist_f + dist_b
                n = x - width
                b = state[n]
                if b == 46:
                    state[n] = mark_b
                    append(n)
                elif b == mark_f:
                    return dist_f + dist_b
                n = x + width
                b = state[n]
                if b == 46:
                    state[n] = mark_b
                    append(n)
                elif b == mark_f:
                    return dist_f + dist_b
            front_b = nxt
    return -1


def _solve_bidir(data, width, start, exit_):
    pad = b"#" * width
    state = bytearray(pad + data + pad)
    start += width
    exit_ += width
    state[start] = 1
    state[exit_] = 2
    return _bidir(state, width, [start], [exit_], 0, 0, 1, 2)


def _solve_bitset(data, width, start, exit_, manhattan):
    size = len(data)
    open_mask = int(data.translate(_BITS), 2)
    avail = open_mask
    frontier = 1 << (size - 1 - start)
    target = 1 << (size - 1 - exit_)
    avail ^= frontier
    dist = 0
    # Frontier-width checkpoints: a narrow frontier means a corridor,
    # where one big-integer shift per step is wasted work.
    check_at = 64
    check_width = 24
    limit = max(1200, 2 * manhattan + 200)
    while frontier:
        dist += 1
        frontier = ((frontier << 1) | (frontier >> 1)
                    | (frontier << width) | (frontier >> width)) & avail
        if frontier & target:
            return dist
        avail ^= frontier
        if dist == check_at:
            if frontier.bit_count() < check_width:
                break
            if check_at == 64:
                check_at = 256
                check_width = 64
            else:
                check_at = limit
        elif dist >= limit:
            break
    else:
        return -1
    if not frontier:
        return -1
    # Hand over to the byte-grid search: mark every cell the bitset
    # search visited (open_mask ^ avail) as 0xff in a padded grid.
    visited = open_mask ^ avail
    visited_bytes = bin(visited)[2:].zfill(size).encode().translate(_VISITED)
    pad = b"#" * width
    grid = pad + data + pad
    state = bytearray(
        (int.from_bytes(grid, "big")
         | int.from_bytes(b"\x00" * width + visited_bytes + b"\x00" * width,
                          "big")).to_bytes(len(grid), "big"))
    frontier_bits = bin(frontier)[2:].zfill(size)
    front_f = []
    i = frontier_bits.find("1")
    while i >= 0:
        front_f.append(i + width)
        i = frontier_bits.find("1", i + 1)
    exit_padded = exit_ + width
    state[exit_padded] = 2
    return _bidir(state, width, front_f, [exit_padded], dist, 0, 255, 2)


def solve_maze(data):
    """Shortest S->E path length in one maze (bytes, no trailing LF)."""
    cols = data.find(10)
    if cols < 0:
        cols = len(data)
    width = cols + 1
    start = data.find(83)   # 'S'
    exit_ = data.find(69)   # 'E'
    manhattan = (abs(start // width - exit_ // width)
                 + abs(start % width - exit_ % width))
    if b"#" not in data:
        return manhattan
    size = len(data)
    if size >= 8000:
        # Sampled wall share (odd step avoids aliasing with periodic
        # wall patterns); exact enough to pick the search.
        step = size // 16384
        if step % 2 == 0:
            step += 1
        sample = data[::step]
        walls = sample.count(35)
        cells = len(sample) - sample.count(10)
        if walls * 100 >= 32 * cells or manhattan > 1250:
            return _solve_bidir(data, width, start, exit_)
    return _solve_bitset(data, width, start, exit_, manhattan)


def main():
    os.umask(0o022)
    name = [n for n in os.listdir("/input") if n.endswith(".in")][0]
    with open("/input/" + name, "rb") as fh:
        data = fh.read()
    answers = [str(solve_maze(chunk))
               for chunk in data.rstrip(b"\n").split(b"\n\n")]
    os.makedirs("/output", exist_ok=True)
    with open("/output/" + name[:-3] + ".out", "w") as fh:
        fh.write("\n".join(answers) + "\n")


if __name__ == "__main__":
    main()
