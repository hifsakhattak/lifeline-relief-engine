"""Unit tests for module A (relief inventory): hand-made normal and boundary cases, and random
inputs compared with the trusted reference methods in tests/reference.py."""
import random

import pytest

import reference as ref
from lifeline import structures
from lifeline.modules import inventory


def test_knapsack_small_example():
    items = [(1, 5, 10), (2, 4, 40), (3, 6, 30), (4, 3, 50)]       # (id, weight, value)
    r = inventory.knapsack_dp(items, 10)
    assert r["value"] == 90 and r["chosen"] == [2, 4] and r["weight"] == 7


def test_knapsack_exact_fit_and_boundaries():
    assert inventory.knapsack_dp([(1, 10, 7)], 10)["value"] == 7    # item fills the truck exactly
    assert inventory.knapsack_dp([(1, 11, 7)], 10)["value"] == 0    # too heavy
    assert inventory.knapsack_dp([(1, 1, 7)], 0)["value"] == 0      # capacity 0
    assert inventory.knapsack_dp([], 10)["chosen"] == []


@pytest.mark.parametrize("seed", range(40))
def test_knapsack_matches_brute_force(seed):
    rnd = random.Random(seed)
    items = [(i + 1, rnd.randint(1, 20), rnd.randint(10, 100)) for i in range(rnd.randint(1, 11))]
    cap = rnd.randint(0, sum(w for _c, w, _v in items))
    dp = inventory.knapsack_dp(items, cap)
    gr = inventory.greedy_ratio(items, cap)
    assert dp["value"] == ref.knapsack_brute(items, cap)
    assert dp["weight"] <= cap and gr["weight"] <= cap and gr["value"] <= dp["value"]


def test_ratio_order_is_exact_with_ties_by_id():
    # 2/3 and 4/6 are equal ratios: tie broken by crate_id; 1/3 is lower
    items = [(5, 6, 4), (2, 3, 2), (1, 3, 1)]
    order = structures.merge_sort(items, key=lambda it: inventory._RatioKey(it[0], it[1], it[2]))
    assert [c for c, _w, _v in order] == [2, 5, 1]


def test_day_values_use_floor_of_multiplier():
    crates = [(1, 3, 5, 33, 0, 10000000), (2, 0, 5, 33, 0, 10000001)]
    assert inventory.day_values(crates, {3: 2}) == [(1, 5, 66), (2, 5, 33)]
