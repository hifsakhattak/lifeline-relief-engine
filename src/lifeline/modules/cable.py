"""Module F - network planning: how to lay communication cable.

Problem: V locations, E roads with a cable cost, today's blocked roads. Choose
open roads linking every location reachable from the HQ with the smallest total
cable cost (a minimum spanning tree of the HQ's component).

Primary : Prim from the HQ with our own binary heap, O(E log V). It only ever
          grows over locations that are reachable, so closures need no special case.
Baseline: Kruskal with our own merge sort and union-find, O(E log E), run on the
          roads between reachable locations.
"""
from ..structures import MinHeap, Ops, UnionFind, merge_sort
from ..validation import check_network
from .routes import bfs, build_adjacency


def _cable_adjacency(V, roads, blocked):
    blocked = set(blocked)
    adj = [[] for _ in range(V)]
    for no, u, v, _m, cable in roads:
        if no in blocked:
            continue
        adj[u].append((v, cable, no))
        adj[v].append((u, cable, no))
    return adj


def prim(V, roads, blocked=(), source=0):
    adj = _cable_adjacency(V, roads, blocked)
    in_tree = [False] * V
    in_tree[source] = True
    heap = MinHeap()
    edges = 0
    for v, c, no in adj[source]:
        edges += 1
        heap.push((c, no, v), source)
    chosen, total, reached = [], 0, 1
    while len(heap):
        (c, no, v), _u = heap.pop()
        if in_tree[v]:
            continue
        in_tree[v] = True
        reached += 1
        chosen.append(no)
        total += c
        for w, c2, no2 in adj[v]:
            edges += 1
            if not in_tree[w]:
                heap.push((c2, no2, w), v)
    ops = Ops(edges_examined=edges)
    ops.update(heap.stats())
    return {"roads": sorted(chosen), "total_cable": total,
            "reached": [v for v in range(V) if in_tree[v]], "ops": ops}


def kruskal(V, roads, blocked=(), source=0):
    ops = Ops()
    hops, _p, _o = bfs(build_adjacency(V, roads, blocked), source)
    blocked = set(blocked)
    candidates = [r for r in roads if r[0] not in blocked and hops[r[1]] >= 0]
    order = merge_sort(candidates, key=lambda r: (r[4], r[0]), ops=ops)
    uf = UnionFind(V)
    chosen, total = [], 0
    need = sum(1 for h in hops if h >= 0) - 1
    for no, u, v, _m, cable in order:
        ops.add("edges_examined")
        if uf.union(u, v):
            chosen.append(no)
            total += cable
            if len(chosen) == need:
                break
    ops.add("find_steps", uf.find_steps)
    ops.add("unions", uf.unions)
    return {"roads": sorted(chosen), "total_cable": total,
            "reached": [v for v in range(V) if hops[v] >= 0], "ops": ops}


def spans_reachable(V, roads, chosen, reached, source=0):
    """Invariant: the chosen roads form a tree that connects exactly the reached set."""
    by_no = {r[0]: r for r in roads}
    if len(chosen) != len(reached) - 1:
        return False
    uf = UnionFind(V)
    for no in chosen:
        r = by_no[no]
        if r[1] not in reached or r[2] not in reached or not uf.union(r[1], r[2]):
            return False
    root = uf.find(source)
    return all(uf.find(v) == root for v in reached)


ALGORITHMS = {"prim": prim, "kruskal": kruskal}


def solve(V, roads, penalties, blocked=(), source=0, algorithm="prim"):
    check_network(V, roads, penalties, source, blocked)
    res = ALGORITHMS[algorithm](V, roads, blocked, source)
    res["algorithm"] = algorithm
    return res
