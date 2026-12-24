# Set Cover Blitz: Minimum Subsets in Least CPU

[![make.fun · u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499](https://make.fun/badge/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499.svg)](https://make.fun/bounty/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499?utm_source=github&utm_medium=readme&utm_campaign=entry)
[![rank](https://make.fun/badge/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499/Auuuaa/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499-entry/rank.svg)](https://make.fun/bounty/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=entry)
[![reward](https://make.fun/badge/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499/Auuuaa/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499-entry/reward.svg)](https://make.fun/bounty/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499?utm_source=github&utm_medium=readme&utm_campaign=entry)

Exact minimum set cover in pure Python (stdlib only). Each universe of up to
40 elements is held in integer bitmasks. The solver first removes duplicate
and dominated sets, then repeatedly takes essential sets (an element covered
by a single set forces that set). A greedy cover gives an upper bound and a
packing bound — a maximal collection of elements that pairwise share no
covering set, each of which needs its own set — combined with a
`ceil(uncovered / max set size)` bound gives a lower bound. The optimum is
then found by iterative deepening: for `k` from the lower bound upward, a
depth-limited DFS decides "coverable with at most `k` sets?", branching on
the uncovered element with the fewest covering sets, pruning with the packing
and size bounds, and caching failed `(uncovered_mask, budget)` pairs.
Impossible instances print `-1`.

Input: first line `T`; per case `U M` followed by `M` lines `k idx...`.
Output: the minimum number of subsets covering `{0..U-1}`, or `-1`, one
integer per line.

## Run it

```sh
python3 main.py
```

Example input:

```text
2
5 4
3 0 1 2
2 2 3
2 3 4
3 0 2 4
4 3
2 0 1
2 1 2
1 0
```

Output:

```text
2
-1
```
