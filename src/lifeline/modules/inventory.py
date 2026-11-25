"""Module A - relief inventory: which crates to load on the truck.

Problem: n crates with integer weight w_i and value v_i (after the day's
multipliers), capacity W. Choose a set with total weight <= W and the largest
total value (0/1 knapsack).

Primary : dynamic programming over capacity 0..W, O(nW) time, O(nW) bits to
          rebuild the chosen set.
Baseline: greedy by value/weight (exact ratio, cross-multiplication, ties by
          crate_id), O(n log n), no optimality guarantee.
"""
from ..structures import Ops, merge_sort
from ..validation import check_crates

CATEGORY_NAMES = {0: "food", 1: "water", 2: "medicine", 3: "tool", 4: "rare"}


def day_values(crates, multipliers=None):
    """(crate_id, weight, value_of_the_day). Values are floor(base * multiplier)."""
    mult = multipliers or {}
    out = []
    for c in crates:
        cid, cat, w, v = c[0], c[1], c[2], c[3]
        m = mult.get(cat, 1)
        out.append((cid, w, int(v * m) if isinstance(m, int) else int((v * m.numerator) // m.denominator)))
    return out


def knapsack_dp(items, capacity):
    """items: (crate_id, weight, value). Returns the optimal load."""
    W = capacity
    best = [0] * (W + 1)
    keep = []
    cells = 0
    for cid, w, v in items:
        row = bytearray(W + 1)
        if w <= W and v > 0:
            for c in range(W, w - 1, -1):
                cand = best[c - w] + v
                if cand > best[c]:
                    best[c] = cand
                    row[c] = 1
            cells += W - w + 1
        keep.append(row)
    chosen, c = [], W
    for i in range(len(items) - 1, -1, -1):
        if keep[i][c]:
            chosen.append(items[i][0])
            c -= items[i][1]
    chosen.sort()
    picked = set(chosen)
    weight = sum(w for cid, w, v in items if cid in picked)
    ops = Ops(items_examined=len(items), table_cells=cells)
    return {"chosen": chosen, "value": best[W], "weight": weight, "ops": ops,
            "table_bytes": len(items) * (W + 1)}


class _RatioKey:
    """Order 'ratio': value/weight descending, exact by cross-multiplication,
    ties by crate_id ascending."""
    __slots__ = ("v", "w", "cid")

    def __init__(self, cid, w, v):
        self.v, self.w, self.cid = v, w, cid

    def __lt__(self, other):
        a = self.v * other.w
        b = other.v * self.w
        if a != b:
            return a > b
        return self.cid < other.cid


def greedy_ratio(items, capacity):
    ops = Ops()
    order = merge_sort(items, key=lambda it: _RatioKey(it[0], it[1], it[2]), ops=ops)
    left = capacity
    chosen, value = [], 0
    for cid, w, v in order:
        ops.add("items_examined")
        if w <= left:
            left -= w
            value += v
            chosen.append(cid)
    chosen.sort()
    return {"chosen": chosen, "value": value, "weight": capacity - left, "ops": ops}


ALGORITHMS = {"dp": knapsack_dp, "greedy": greedy_ratio}


def solve(crates, capacity, multipliers=None, algorithm="dp"):
    """Validate, apply the day's values, and load the truck."""
    check_crates(crates, capacity, multipliers)
    items = day_values(crates, multipliers)
    res = ALGORITHMS[algorithm](items, capacity)
    res["algorithm"] = algorithm
    return res
