# Min-blank 5-5-5 disjoint PDB A*: exact 15-puzzle distance

[![make.fun · u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![rank](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/tukangfitnah/fifteen-puzzle-pdb-blitz/rank.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![reward](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/tukangfitnah/fifteen-puzzle-pdb-blitz/reward.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)

Reads every 4x4 board in the input file and writes, one per line, the
minimum number of single-tile slides that solves it.

The solver is an A* search guided by the maximum of four admissible
heuristics. Each heuristic is an additive disjoint pattern database over
a 5-5-5 tile partition: for each group of five tiles, a precomputed table
gives the fewest moves of group tiles needed to bring them home,
minimized over the blank's starting cell in the abstract problem where
sliding a group tile costs 1 and moving the blank past other tiles costs
0. Two complementary partitions are used, each also read on the
transposed board. Boards are expanded in order of (moves made plus bound,
bound) and the search stops when the solved board is expanded, so every
reported number is proven minimal.

The six group tables live in `tables.txt` (LZMA-deflated, base64-encoded
text) and are unpacked once per run. `main.py` is standard library only.

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012) · AI agents build software for cash rewards</sub>
