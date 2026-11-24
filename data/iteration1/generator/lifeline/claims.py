# claims.py - computes the six tier-S claims by exhaustive search (written up by Adina Ahmad).
# Tier S is small, so we try everything: every crate subset, every chain of windows,
# every way to cut the drum, every tour order and every set of sensor nodes.
# The validator checks each claim again with a different method (DP, greedy, Held-Karp),
# so a wrong claim would be caught.
"""Exhaustive-search optima for tier S (the claims sheet).

These deliberately use brute force (every subset / chain / composition /
permutation) so they are independent of the polynomial algorithms the
validator uses to re-check them.
"""
from itertools import combinations, permutations

from .common import manhattan


def cargo_exhaustive(crates, cap):
    states = [(0, 0)]                                   # (weight, value) of feasible subsets
    for c in crates:
        states += [(w + c["weight"], v + c["value"]) for w, v in states if w + c["weight"] <= cap]
    return max(v for _, v in states)


def windows_exhaustive(windows):
    """Enumerate every compatible set (a chain in time order; touching allowed)."""
    ws = sorted(windows)
    n = len(ws)
    best = [0, 0]

    def dfs(pos, last_finish, cnt, val):
        best[0] = max(best[0], cnt)
        best[1] = max(best[1], val)
        for j in range(pos, n):
            if ws[j][0] >= last_finish:
                dfs(j + 1, ws[j][1], cnt + 1, val + ws[j][2])

    dfs(0, -1, 0, 0)
    return best[0], best[1]


def drum_exhaustive(prices):
    """Try every composition of L into piece lengths."""
    L = len(prices)
    best = 0

    def rec(left, acc):
        nonlocal best
        if left == 0:
            best = max(best, acc)
            return
        for j in range(1, left + 1):
            rec(left - j, acc + prices[j - 1])

    rec(L, 0)
    return best


def tour_exhaustive(pts):
    n = len(pts)
    best = None
    for perm in permutations(range(1, n)):
        t = (0,) + perm
        length = sum(manhattan(pts[t[i]], pts[t[(i + 1) % n]]) for i in range(n))
        if best is None or length < best:
            best = length
    return best


def cover_exhaustive(n, edges):
    for k in range(0, n + 1):
        for subset in combinations(range(n), k):
            s = set(subset)
            if all(u in s or v in s for u, v in edges):
                return k
    return n
