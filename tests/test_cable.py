"""Unit tests for module F (network planning): hand-made normal and boundary cases, and random
inputs compared with the trusted reference methods in tests/reference.py."""
import random

import pytest

import reference as ref
from lifeline.modules import cable


@pytest.mark.parametrize("seed", range(20))
def test_prim_matches_kruskal_and_brute(seed):
    rnd = random.Random(seed)
    V = rnd.randint(2, 7)
    pairs = {(rnd.randrange(i), i) for i in range(1, V)}
    for _ in range(V):
        a, b = sorted(rnd.sample(range(V), 2))
        pairs.add((a, b))
    roads = [(no, a, b, 1, rnd.randint(1, 20)) for no, (a, b) in enumerate(sorted(pairs))]
    blocked = set(rnd.sample(range(len(roads)), rnd.randint(0, len(roads) // 3)))
    p = cable.prim(V, roads, blocked)
    k = cable.kruskal(V, roads, blocked)
    assert p["total_cable"] == k["total_cable"] and sorted(p["reached"]) == sorted(k["reached"])
    open_roads = [r for r in roads if r[0] not in blocked]
    if len(p["reached"]) > 1:
        assert p["total_cable"] == ref.mst_brute(V, open_roads, p["reached"])
    assert cable.spans_reachable(V, roads, p["roads"], set(p["reached"]))


def test_cable_only_hq_reachable():
    roads = [(0, 0, 1, 1, 5), (1, 2, 3, 1, 5)]
    p = cable.solve(4, roads, [0, 0, 0, 0])
    assert p["reached"] == [0, 1] and p["total_cable"] == 5
