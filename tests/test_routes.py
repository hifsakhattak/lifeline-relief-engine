"""Unit tests for module B (route planning): hand-made normal and boundary cases, and random
inputs compared with the trusted reference methods in tests/reference.py."""
import random

import pytest

import reference as ref
from lifeline.modules import routes


def _graph():
    # 0-1 (10), 1-2 (10), 0-3 (1), 3-4 (1), 4-2 (1); location 1 has penalty 6
    roads = [(0, 0, 1, 10, 5), (1, 1, 2, 10, 5), (2, 0, 3, 1, 9), (3, 3, 4, 1, 9), (4, 2, 4, 1, 9)]
    pens = [0, 6, 0, 0, 0]
    return 5, roads, pens


def test_cheapest_vs_fewest_roads():
    V, roads, pens = _graph()
    r = routes.solve(V, roads, pens, 2)
    assert r["cost"] == 3 and r["route"] == [0, 3, 4, 2]
    assert r["fewest_route"] == [0, 1, 2] and r["fewest_cost"] == 26


def test_costs_are_directed():
    V, roads, pens = _graph()
    adj = routes.build_adjacency(V, roads)
    assert routes.route_cost([0, 1], adj, pens) == 16 and routes.route_cost([1, 0], adj, pens) == 10


def test_blocked_road_and_unreachable():
    V, roads, pens = _graph()
    r = routes.solve(V, roads, pens, 2, blocked={1, 4})
    assert not r["reached"] and r["route"] is None and sorted(r["reachable"]) == [0, 1, 3, 4]


def test_fewest_roads_neighbours_in_ascending_id():
    roads = [(0, 0, 2, 1, 1), (1, 0, 1, 1, 1), (2, 1, 3, 1, 1), (3, 2, 3, 1, 1)]
    r = routes.solve(4, roads, [0, 0, 0, 0], 3)
    assert r["fewest_route"] == [0, 1, 3]


@pytest.mark.parametrize("seed", range(25))
def test_dijkstra_matches_bellman_ford_and_floyd(seed):
    rnd = random.Random(seed)
    V = rnd.randint(2, 12)
    pairs = {(rnd.randrange(i), i) for i in range(1, V)}
    while len(pairs) < min(V * (V - 1) // 2, 2 * V):
        a, b = sorted(rnd.sample(range(V), 2))
        pairs.add((a, b))
    roads = [(no, a, b, rnd.randint(1, 60), rnd.randint(1, 100)) for no, (a, b) in enumerate(sorted(pairs))]
    pens = [0] + [rnd.choice([0, 1, 2, 4, 6]) for _ in range(V - 1)]
    blocked = set(rnd.sample(range(len(roads)), rnd.randint(0, len(roads) // 3)))
    floyd = ref.shortest_costs_floyd(V, roads, pens, blocked)
    adj = routes.build_adjacency(V, roads, blocked)
    d1, p1, _ = routes.dijkstra(adj, pens)
    d2, _p2, _ = routes.bellman_ford(adj, pens)
    assert d1 == d2 == floyd[0]
    for t in range(V):
        path = routes.path_to(p1, 0, t)
        if d1[t] != float("inf"):
            assert routes.route_cost(path, adj, pens) == d1[t]
