"""Unit tests for module D (emergency queue): hand-made normal and boundary cases, and random
inputs compared with the trusted reference methods in tests/reference.py."""
import random

import pytest

from lifeline.modules import alarms


def test_urgency_order_with_ties():
    inc = [(1, 0, 5), (2, 0, 9), (3, 0, 9), (4, 1, 10), (5, 1, 9)]
    r = alarms.release_heap(inc)
    assert r["order"] == [(0, 2), (1, 4), (2, 3), (3, 5), (4, 1)]


def test_queue_jumps_over_idle_ticks():
    inc = [(1, 0, 1), (2, 5, 3)]
    assert alarms.release_heap(inc)["order"] == [(0, 1), (5, 2)]
    assert alarms.release_heap([])["order"] == []


@pytest.mark.parametrize("seed", range(30))
def test_heap_matches_linear_scan(seed):
    rnd = random.Random(seed)
    inc, t = [], 0
    for i in range(rnd.randint(1, 60)):
        t += rnd.choice([0, 0, 1, 2])
        inc.append((i + 1, t, rnd.randint(1, 10)))
    h = alarms.release_heap(inc)["order"]
    assert h == alarms.release_linear(inc)["order"]
    assert alarms.valid_order(inc, h)
