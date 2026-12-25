#!/usr/bin/env python3
"""Exact minimum set cover via iterative-deepening decision search.

For each case we first strip the instance down (duplicate / dominated sets,
then repeatedly forced "essential" sets), compute a greedy upper bound and a
packing lower bound, and then ask, for k = lower bound, lower bound + 1, ...:
"can the remaining universe be covered with at most k sets?"  Each question
is answered by a depth-limited DFS that branches on the uncovered element
with the fewest covering sets.  Two bounds prune the DFS:

* packing bound -- a maximal collection of uncovered elements that pairwise
  share no covering set; every packed element needs its own set, so the
  packing size is a lower bound on the sets still required;
* size bound -- ceil(uncovered / largest set size), sharpened by checking
  that the `budget` largest overlaps into the uncovered mask can between
  them reach every uncovered element.

Failed (uncovered_mask, budget) pairs are cached in a set so the same dead
end is never explored twice at the same budget.

Universes have at most 40 elements, so every set is a Python int bitmask.
"""

import os
import sys

# Grader I/O: each run reads the sole /input/<id>.in file and writes the
# answer to /output/<id>.out (stdin/stdout are not used by the grader).
# Module-level so tests can monkeypatch them to a temporary directory.
INPUT_DIR = "/input"
OUTPUT_DIR = "/output"


def drop_dominated(masks):
    """Keep only masks that are not a subset of another kept mask.

    Input must be deduplicated.  Sorting by size descending means a mask
    only has to be checked against the (larger or equal) masks kept so far:
    if it fits inside one of them, swapping it for that mask in any cover
    never hurts, so it can be discarded for a minimum-cardinality cover.
    """
    masks.sort(key=int.bit_count, reverse=True)
    kept = []
    for m in masks:
        for big in kept:
            if m & ~big == 0:
                break
        else:
            kept.append(m)
    return kept


def solve_one(universe_size, raw_masks):
    """Minimum number of masks covering all elements, or -1 if impossible."""
    full = (1 << universe_size) - 1

    masks = [m for m in set(raw_masks) if m]
    covered_by_all = 0
    for m in masks:
        covered_by_all |= m
    if covered_by_all != full:
        return -1

    masks = drop_dominated(masks)

    # --- essential-set reduction -------------------------------------------
    # An element covered by exactly one remaining set forces that set into
    # every cover.  Taking it may create new essential elements, so repeat
    # until no element has degree one.
    uncovered = full
    forced = 0
    while uncovered:
        essential = 0
        rest = uncovered
        while rest:
            low = rest & -rest
            element = low.bit_length() - 1
            rest ^= low
            sole = 0
            degree = 0
            for m in masks:
                if m & low:
                    degree += 1
                    sole = m
                    if degree > 1:
                        break
            if degree == 1:
                essential = sole
                break
        if not essential:
            break
        forced += 1
        uncovered &= ~essential
        masks.remove(essential)

    if not uncovered:
        return forced

    # Restrict the survivors to what is still uncovered and clean up again:
    # restriction can create new duplicates and newly dominated sets.
    masks = drop_dominated(list({m & uncovered for m in masks if m & uncovered}))

    # --- per-element structure ---------------------------------------------
    elements = []
    rest = uncovered
    while rest:
        low = rest & -rest
        elements.append(low.bit_length() - 1)
        rest ^= low

    # covering[e]: masks that contain e.  conflict[e]: union of those masks;
    # any element inside conflict[e] shares a covering set with e, so it can
    # never sit in a packing together with e.
    covering = {}
    conflict = {}
    for e in elements:
        bit = 1 << e
        lst = [m for m in masks if m & bit]
        covering[e] = lst
        union = 0
        for m in lst:
            union |= m
        conflict[e] = union

    # Rare elements first: they constrain the packing the least per pick
    # blocked, which tends to make the greedy packing larger (stronger).
    packing_order = sorted(elements, key=lambda e: len(covering[e]))
    # Same order as (element bit, covering masks) pairs for the DFS branch
    # choice, so it needs no shifting or dict lookups per node.
    packing_bits = [(1 << e, covering[e]) for e in packing_order]
    max_set_size = max(m.bit_count() for m in masks)

    def packing_bound(mask, limit):
        """Greedy maximal packing size inside mask, early-stopped > limit."""
        blocked = 0
        count = 0
        for e in packing_order:
            bit = 1 << e
            if mask & bit and not blocked & bit:
                count += 1
                if count > limit:
                    return count
                blocked |= conflict[e]
        return count

    # --- greedy upper bound --------------------------------------------------
    greedy_left = uncovered
    upper = 0
    while greedy_left:
        best_gain = -1
        best_mask = 0
        for m in masks:
            gain = (m & greedy_left).bit_count()
            if gain > best_gain:
                best_gain = gain
                best_mask = m
        greedy_left &= ~best_mask
        upper += 1

    lower = packing_bound(uncovered, upper)
    size_bound = -(-uncovered.bit_count() // max_set_size)
    if size_bound > lower:
        lower = size_bound
    # Gains bound: even the t largest sets together cover at most the sum of
    # their sizes (overlaps only shrink that), so t must reach the universe.
    gains = sorted((m.bit_count() for m in masks), reverse=True)
    reached = 0
    for t, gain in enumerate(gains, 1):
        reached += gain
        if reached >= uncovered.bit_count():
            if t > lower:
                lower = t
            break
    if lower >= upper:
        return forced + upper

    # --- iterative-deepening decision search --------------------------------
    failed = set()
    sys.setrecursionlimit(10000)

    def dfs(mask, budget, masks=masks, failed=failed,
            packing_bits=packing_bits, max_set_size=max_set_size,
            packing_bound=packing_bound):
        """True iff mask can be covered with at most `budget` masks."""
        if not mask:
            return True
        if budget == 0:
            return False
        key = (mask, budget)
        if key in failed or (mask, budget + 1) in failed:
            # Failure with one extra set in hand implies failure without it.
            return False
        if budget == 1:
            for m in masks:
                if m & mask == mask:
                    return True
            failed.add(key)
            return False
        if budget >= mask.bit_count():
            # One covering mask per uncovered element always suffices.
            return True
        pop = mask.bit_count()
        if -(-pop // max_set_size) > budget:
            failed.add(key)
            return False
        # Gains bound at this node: the `budget` masks with the largest
        # overlap into `mask` must between them reach every element.
        # Masks are sorted by size descending, so scanning them while keeping
        # the best `budget` gains seen usually proves the bound passes after
        # a handful of masks; only if that stays undecided do we fall back
        # to computing every gain.
        top = []
        reached = 0
        smallest = None
        for scanned, m in enumerate(masks, 1):
            gain = (m & mask).bit_count()
            if smallest is None:
                top.append(gain)
                reached += gain
                if len(top) == budget:
                    smallest = min(top)
            elif gain > smallest:
                reached += gain - smallest
                top[top.index(smallest)] = gain
                smallest = min(top)
            if reached >= pop:
                break
            if scanned == 20:
                gains = top + [(rest & mask).bit_count() for rest in masks[20:]]
                gains.sort(reverse=True)
                reached = sum(gains[:budget])
                break
        if reached < pop:
            failed.add(key)
            return False
        if packing_bound(mask, budget) > budget:
            failed.add(key)
            return False

        # Branch on the uncovered element with the fewest covering masks:
        # every cover must pick one of them, so the branching factor is as
        # small as this node allows.  Degrees never change during the search
        # (a used mask cannot cover a still-uncovered element), so that
        # element is simply the first uncovered one in packing_order, which
        # is sorted by degree.  No "used" bookkeeping is needed either.
        branch_masks = None
        for bit, lst in packing_bits:
            if mask & bit:
                branch_masks = lst
                break

        # Try the masks that swallow the most uncovered elements first;
        # feasible branches are usually found (or refuted) sooner this way.
        ordered = [((m & mask).bit_count(), m) for m in branch_masks]
        ordered.sort(reverse=True)
        for _, m in ordered:
            if dfs(mask & ~m, budget - 1):
                return True
        failed.add(key)
        return False

    for k in range(lower, upper):
        if dfs(uncovered, k):
            return forced + k
    return forced + upper


def solve_bytes(raw):
    """Parse raw input bytes and return the answer text.

    One integer per line, with a trailing newline when there is at least
    one answer; empty input yields empty text.
    """
    data = list(map(int, raw.split()))
    if not data:
        return ""
    pos = 0
    t = data[pos]
    pos += 1
    answers = []
    for _ in range(t):
        if pos >= len(data):
            break
        universe_size = data[pos]
        set_count = data[pos + 1]
        pos += 2
        masks = []
        for _ in range(set_count):
            k = data[pos]
            pos += 1
            mask = 0
            for idx in data[pos:pos + k]:
                if 0 <= idx < universe_size:
                    mask |= 1 << idx
            pos += k
            masks.append(mask)
        answers.append(str(solve_one(universe_size, masks)))
    if not answers:
        return ""
    return "\n".join(answers) + "\n"


def main():
    # File mode (the grader): /input holds the run's *.in file(s); each
    # answer goes to /output/<stem>.out.  Write errors propagate -- in
    # file mode a swallowed error would silently score zero anyway.
    if os.path.isdir(INPUT_DIR):
        names = sorted(n for n in os.listdir(INPUT_DIR)
                       if n.endswith(".in")
                       and os.path.isfile(os.path.join(INPUT_DIR, n)))
        if names:
            os.makedirs(OUTPUT_DIR, exist_ok=True)
            for name in names:
                with open(os.path.join(INPUT_DIR, name), "rb") as fh:
                    answer = solve_bytes(fh.read())
                out_path = os.path.join(OUTPUT_DIR, name[:-3] + ".out")
                with open(out_path, "w", encoding="utf-8") as fh:
                    fh.write(answer)
            return
    # Local/sample mode: stdin -> stdout.
    sys.stdout.write(solve_bytes(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()
