"""Malformed inputs must be rejected with a clear InvalidInput error, never crash
or return a plausible-looking answer."""
import pytest

from lifeline.modules import alarms, cable, inventory, radio, routes, scheduling
from lifeline.validation import InvalidInput


@pytest.mark.parametrize("crates,cap", [
    ([(1, 0, 0, 50)], 10),                     # weight 0
    ([(1, 0, -3, 50)], 10),                    # negative weight
    ([(1, 7, 3, 50)], 10),                     # category 7
    ([(1, 0, 3, 50), (1, 0, 4, 20)], 10),      # duplicate crate_id
    ([(1, 0, 3, 50)], -1),                     # negative capacity
    ([(1, 0, 3.5, 50)], 10),                   # not an integer
])
def test_bad_crates(crates, cap):
    with pytest.raises(InvalidInput):
        inventory.solve(crates, cap)


@pytest.mark.parametrize("V,roads,pens,target,blocked", [
    (3, [(0, 0, 5, 10, 1)], [0, 0, 0], 1, ()),        # road to a missing location
    (3, [(0, 0, 1, 0, 1)], [0, 0, 0], 1, ()),         # 0 minutes
    (3, [(0, 1, 1, 5, 1)], [0, 0, 0], 1, ()),         # loop
    (3, [(0, 0, 1, 5, 1)], [0, 0], 1, ()),            # penalties missing
    (3, [(0, 0, 1, 5, 1)], [0, 0, 0], 1, (9,)),       # blocked road that does not exist
    (0, [], [], 0, ()),                               # empty network
])
def test_bad_networks(V, roads, pens, target, blocked):
    with pytest.raises(InvalidInput):
        routes.solve(V, roads, pens, target, blocked)


def test_bad_cable_cost():
    with pytest.raises(InvalidInput):
        cable.solve(2, [(0, 0, 1, 5, -4)], [0, 0])


@pytest.mark.parametrize("windows", [
    [(1, 10, 10, 5)],                          # finish not after start
    [(1, 20, 10, 5)],                          # finish before start
    [(1, -5, 10, 5)],                          # negative start
    [(1, 0, 10, 5), (1, 20, 30, 5)],           # duplicate id
])
def test_bad_windows(windows):
    with pytest.raises(InvalidInput):
        scheduling.solve(windows)


@pytest.mark.parametrize("incidents", [
    [(1, 5, 3), (2, 4, 3)],                    # tick goes down
    [(1, 0, 11)],                              # priority above 10
    [(1, 0, 0)],                               # priority below 1
    [(1, 0, 3), (1, 1, 3)],                    # duplicate id
])
def test_bad_incidents(incidents):
    with pytest.raises(InvalidInput):
        alarms.solve(incidents)


@pytest.mark.parametrize("log,pat", [("ABC", ""), ("", "A"), ("abc", "A"), ("AB C", "A"), ("ABC", "a")])
def test_bad_text(log, pat):
    with pytest.raises(InvalidInput):
        radio.search(log, pat)


def test_pattern_longer_than_log_is_not_an_error():
    assert radio.search("AB", "ABC")["positions"] == []


def test_infeasible_situations_are_reported_not_crashing():
    assert inventory.solve([(1, 0, 20, 50)], 5)["chosen"] == []                    # nothing fits
    r = routes.solve(3, [(0, 0, 1, 5, 1)], [0, 0, 0], 2)                            # unreachable
    assert r["reached"] is False and r["route"] is None
    assert alarms.solve([])["order"] == []                                          # empty queue
