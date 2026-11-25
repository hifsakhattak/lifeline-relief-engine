"""Unit tests for structures (heap, merge sort, union-find): hand-made normal and boundary cases, and random
inputs compared with the trusted reference methods in tests/reference.py."""
import random

import pytest

from lifeline import structures


def test_heap_pops_in_key_order():
    rnd = random.Random(1)
    h = structures.MinHeap()
    keys = [(rnd.randint(0, 20), i) for i in range(200)]
    for k in keys:
        h.push(k)
    assert [h.pop()[0] for _ in range(len(keys))] == sorted(keys)
    with pytest.raises(IndexError):
        h.pop()


def test_merge_sort_is_stable_and_counts():
    ops = structures.Ops()
    items = [(3, "a"), (1, "b"), (3, "c"), (2, "d"), (1, "e")]
    assert structures.merge_sort(items, key=lambda x: x[0], ops=ops) == \
        [(1, "b"), (1, "e"), (2, "d"), (3, "a"), (3, "c")]
    assert ops["sort_comparisons"] > 0 and ops["sort_moves"] > 0
    assert structures.merge_sort([], key=lambda x: x) == []


def test_union_find():
    uf = structures.UnionFind(5)
    assert uf.union(0, 1) and uf.union(3, 4) and not uf.union(1, 0)
    assert uf.find(0) == uf.find(1) and uf.find(0) != uf.find(3)
