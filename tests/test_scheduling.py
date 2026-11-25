"""Unit tests for module C (rescue scheduling): hand-made normal and boundary cases, and random
inputs compared with the trusted reference methods in tests/reference.py."""
import random

import pytest

import reference as ref
from lifeline.modules import scheduling


def test_touching_windows_are_compatible():
    w = [(1, 0, 10, 5), (2, 10, 20, 5), (3, 5, 15, 9)]
    assert scheduling.count_greedy_finish(w)["count"] == 2
    assert scheduling.value_dp_binary(w)["value"] == 10


@pytest.mark.parametrize("seed", range(40))
def test_windows_match_brute_force(seed):
    rnd = random.Random(seed)
    w = []
    for i in range(rnd.randint(1, 12)):
        s = rnd.randint(0, 100)
        w.append((i + 1, s, s + rnd.randint(5, 40), rnd.randint(1, 100)))
    n_opt, v_opt = ref.windows_brute(w)
    by_id = {x[0]: x for x in w}
    for alg in ("count_finish", "value_dp", "value_dp_linear", "value_greedy", "count_start"):
        r = scheduling.solve(w, alg)
        assert scheduling.compatible(by_id, r["chosen"])
    assert scheduling.count_greedy_finish(w)["count"] == n_opt
    assert scheduling.value_dp_binary(w)["value"] == v_opt == scheduling.value_dp_linear(w)["value"]
    assert scheduling.value_greedy(w)["value"] <= v_opt


def test_no_windows():
    assert scheduling.solve([], "value_dp")["value"] == 0
