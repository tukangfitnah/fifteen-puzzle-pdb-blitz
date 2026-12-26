"""Exact 15-puzzle distance solver.

Method: A* search guided by the maximum of four admissible heuristics.
Each heuristic is an additive disjoint pattern database over a 5-5-5 tile
partition: for each group of five tiles a precomputed table gives, over
the positions of those tiles, the fewest moves of group tiles needed to
bring them home, minimized over the starting cell of the blank in the
abstract problem where sliding a group tile costs 1 and moving the blank
past other tiles costs 0.  Summing the three groups of a partition never
overestimates, because every real slide is charged to exactly one group.
Two complementary partitions are used, each also read on the transposed
board (the one symmetry that fixes the blank's home cell), giving four
lower bounds.  The search expands boards in order of (moves made plus
bound, bound), keeps the best known move count per board, and stops when
the solved board is expanded, so the reported number is proven minimal.

Tables (six groups of five tiles, indexed by the five tile cells packed
in nibbles) are stored deflated with LZMA and base64-encoded in
tables.txt and unpacked once per run.
"""

import base64
import lzma
import os

# Two complementary partitions of the fifteen tiles into groups of five.
PARTITIONS = (
    ((1, 2, 3, 5, 6), (4, 7, 8, 11, 12), (9, 10, 13, 14, 15)),
    ((1, 2, 3, 4, 6), (5, 7, 8, 9, 10), (11, 12, 13, 14, 15)),
)

# Transpose of a cell index: (row, col) -> (col, row).
TRANSPOSE = tuple((c % 4) * 4 + c // 4 for c in range(16))
# Tile whose home cell is the transpose of tile t's home cell.
TRANSPOSED_TILE = (0,) + tuple(TRANSPOSE[t - 1] + 1 for t in range(1, 16))

GOAL = 0
for _cell in range(15):
    GOAL |= (_cell + 1) << (4 * _cell)

# Neighbour cells of each cell (up, down, left, right where they exist).
NEIGHBOURS = []
for _cell in range(16):
    _row, _col = divmod(_cell, 4)
    _ns = []
    if _row > 0:
        _ns.append(_cell - 4)
    if _row < 3:
        _ns.append(_cell + 4)
    if _col > 0:
        _ns.append(_cell - 1)
    if _col < 3:
        _ns.append(_cell + 1)
    NEIGHBOURS.append(tuple(_ns))
NEIGHBOURS = tuple(NEIGHBOURS)


def _tile_shifts():
    """Bit shift of each tile inside each heuristic's packed 60-bit key.

    A heuristic key packs its three group keys (20 bits each: five tile
    cells in nibbles) into one integer.  For every tile we record its
    shift in the four keys: partition A, A transposed, B, B transposed.
    In a transposed key the tile sits in the group of its transposed
    counterpart and its cell is transposed before packing.
    """
    shifts = [None] * 16
    for tile in range(1, 16):
        found = [0, 0, 0, 0]
        for part_index, partition in enumerate(PARTITIONS):
            for group_index, group in enumerate(partition):
                base = 40 - 20 * group_index
                if tile in group:
                    found[part_index * 2] = base + 4 * group.index(tile)
                counterpart = TRANSPOSED_TILE[tile]
                if counterpart in group:
                    found[part_index * 2 + 1] = base + 4 * group.index(counterpart)
        shifts[tile] = tuple(found)
    return tuple(shifts)


SHIFTS = _tile_shifts()


def _load_tables():
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "tables.txt"), "rb") as handle:
        raw = lzma.decompress(base64.b64decode(handle.read()))
    size = 1 << 20
    return tuple(raw[i * size:(i + 1) * size] for i in range(6))


TABLES = _load_tables()
MASK20 = (1 << 20) - 1


def _key_deltas():
    """Packed-key change for every slide, indexed by blank, cell and tile.

    Sliding a tile from a neighbour cell into the blank changes exactly
    one nibble of each heuristic key, so the whole change is a single
    integer addition per key, precomputed here for all 16*16*16 cases.
    """
    deltas = [None] * 4096
    for blank in range(16):
        for cell in NEIGHBOURS[blank]:
            step = blank - cell
            transposed_step = TRANSPOSE[blank] - TRANSPOSE[cell]
            for tile in range(1, 16):
                sa, sat, sb, sbt = SHIFTS[tile]
                deltas[(blank << 8) | (cell << 4) | tile] = (
                    step << sa,
                    transposed_step << sat,
                    step << sb,
                    transposed_step << sbt,
                )
    return tuple(deltas)


DELTAS = _key_deltas()


def solve(board):
    """Minimum number of single-tile slides that solves one board."""
    state = 0
    blank = -1
    ka = kat = kb = kbt = 0
    for cell, tile in enumerate(board):
        if tile == 0:
            blank = cell
        else:
            state |= tile << (4 * cell)
            sa, sat, sb, sbt = SHIFTS[tile]
            ka |= cell << sa
            kat |= TRANSPOSE[cell] << sat
            kb |= cell << sb
            kbt |= TRANSPOSE[cell] << sbt
    if state == GOAL:
        return 0
    a0, a1, a2, b0, b1, b2 = TABLES
    mask = MASK20
    # Largest of the four heuristic values for the packed keys.
    bound = a0[ka >> 40] + a1[(ka >> 20) & mask] + a2[ka & mask]
    value = a0[kat >> 40] + a1[(kat >> 20) & mask] + a2[kat & mask]
    if value > bound:
        bound = value
    value = b0[kb >> 40] + b1[(kb >> 20) & mask] + b2[kb & mask]
    if value > bound:
        bound = value
    value = b0[kbt >> 40] + b1[(kbt >> 20) & mask] + b2[kbt & mask]
    if value > bound:
        bound = value
    # Buckets ordered by (f, h) packed as (f << 7) | h; f <= 80, h < 128.
    buckets = [[] for _ in range(128 * 128)]
    current = (bound << 7) | bound
    buckets[current].append((0, blank, -1, state, ka, kat, kb, kbt))
    best_moves = {state: 0}
    neighbours = NEIGHBOURS
    deltas = DELTAS
    goal = GOAL
    while True:
        while not buckets[current]:
            current += 1
        moves, blank, came_from, state, ka, kat, kb, kbt = buckets[current].pop()
        if moves > best_moves[state]:
            continue
        if state == goal:
            return moves
        next_moves = moves + 1
        blank_shift = 4 * blank
        blank_index = blank << 8
        for cell in neighbours[blank]:
            if cell == came_from:
                continue
            tile = (state >> (4 * cell)) & 15
            next_state = state + (tile << blank_shift) - (tile << (4 * cell))
            seen = best_moves.get(next_state)
            if seen is not None and seen <= next_moves:
                continue
            da, dat, db, dbt = deltas[blank_index | (cell << 4) | tile]
            nka = ka + da
            nkat = kat + dat
            nkb = kb + db
            nkbt = kbt + dbt
            bound = a0[nka >> 40] + a1[(nka >> 20) & mask] + a2[nka & mask]
            value = a0[nkat >> 40] + a1[(nkat >> 20) & mask] + a2[nkat & mask]
            if value > bound:
                bound = value
            value = b0[nkb >> 40] + b1[(nkb >> 20) & mask] + b2[nkb & mask]
            if value > bound:
                bound = value
            value = b0[nkbt >> 40] + b1[(nkbt >> 20) & mask] + b2[nkbt & mask]
            if value > bound:
                bound = value
            best_moves[next_state] = next_moves
            priority = ((next_moves + bound) << 7) | bound
            buckets[priority].append(
                (next_moves, cell, blank, next_state, nka, nkat, nkb, nkbt)
            )
            if priority < current:
                current = priority


def main():
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    names = sorted(name for name in os.listdir(input_dir) if name.endswith(".in"))
    name = names[0]
    with open(os.path.join(input_dir, name), "r", encoding="utf-8") as handle:
        numbers = [int(word) for word in handle.read().split()]
    answers = []
    for start in range(0, len(numbers), 16):
        answers.append(str(solve(numbers[start:start + 16])))
    os.makedirs(output_dir, exist_ok=True)
    with open(os.path.join(output_dir, name[:-3] + ".out"), "w", encoding="utf-8") as handle:
        handle.write("\n".join(answers) + "\n")


if __name__ == "__main__":
    main()
