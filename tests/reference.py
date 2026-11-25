"""Trusted reference methods for verification only (Section 7.2: kept separate
from the submitted implementation). They are simple, slow and obviously correct."""
from itertools import combinations


def knapsack_brute(items, capacity):
    best = 0
    n = len(items)
    for k in range(n + 1):
        for sub in combinations(items, k):
            if sum(w for _c, w, _v in sub) <= capacity:
                best = max(best, sum(v for _c, _w, v in sub))
    return best


def windows_brute(windows):
    """(most windows, best total value) over all pairwise-compatible subsets."""
    best_n = best_v = 0
    n = len(windows)
    for mask in range(1 << n):
        chosen = [windows[i] for i in range(n) if mask >> i & 1]
        iv = sorted((w[1], w[2]) for w in chosen)
        if all(f1 <= s2 for (_a, f1), (s2, _b) in zip(iv, iv[1:])):
            best_n = max(best_n, len(chosen))
            best_v = max(best_v, sum(w[3] for w in chosen))
    return best_n, best_v


def shortest_costs_floyd(V, roads, penalties, blocked=()):
    """All-pairs directed costs (minutes + penalty of the destination)."""
    INF = float("inf")
    d = [[INF] * V for _ in range(V)]
    for i in range(V):
        d[i][i] = 0
    for no, u, v, m, *_ in roads:
        if no in blocked:
            continue
        d[u][v] = min(d[u][v], m + penalties[v])
        d[v][u] = min(d[v][u], m + penalties[u])
    for k in range(V):
        for i in range(V):
            for j in range(V):
                if d[i][k] + d[k][j] < d[i][j]:
                    d[i][j] = d[i][k] + d[k][j]
    return d


def edit_distance_recursive(a, b):
    from functools import lru_cache

    @lru_cache(maxsize=None)
    def go(i, j):
        if i == 0:
            return j
        if j == 0:
            return i
        return min(go(i - 1, j) + 1, go(i, j - 1) + 1, go(i - 1, j - 1) + (a[i - 1] != b[j - 1]))
    return go(len(a), len(b))


def find_all_builtin(text, pat):
    """Library str.find, used only as an independent check."""
    out, i = [], text.find(pat)
    while i != -1:
        out.append(i)
        i = text.find(pat, i + 1)
    return out


def mst_brute(V, roads, nodes):
    """Minimum total cable over all spanning trees of `nodes` (tiny graphs only)."""
    nodes = sorted(nodes)
    edges = [r for r in roads if r[1] in nodes and r[2] in nodes]
    best = None
    for sub in combinations(edges, len(nodes) - 1):
        parent = {v: v for v in nodes}

        def f(x):
            while parent[x] != x:
                x = parent[x]
            return x
        ok = True
        for _no, u, v, _m, _c in sub:
            ru, rv = f(u), f(v)
            if ru == rv:
                ok = False
                break
            parent[ru] = rv
        if ok:
            cost = sum(r[4] for r in sub)
            best = cost if best is None else min(best, cost)
    return best
