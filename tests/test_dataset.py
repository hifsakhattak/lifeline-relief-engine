"""Reference, invariant and trap tests on the master dataset (skipped if it is missing).

Reference: the tier-S claims (exhaustive-search optima computed by the case
authors) for A (cargo_opt) and C (window_count_opt, window_value_opt).
Invariants: every output on sample cases meets its contract.
Traps: cases 46 to 49 of our own group and of the sample.
"""
import pytest

from lifeline.modules import alarms, cable, inventory, radio, routes, scheduling

N_REFERENCE = 60


@pytest.fixture(scope="module")
def tier_s(data):
    ids = data.sample("S", N_REFERENCE) + [f"65-{k:02d}" for k in range(20)]
    return [data.load_case(c) for c in ids]


def test_claims_cargo(tier_s):
    for c in tier_s:
        assert inventory.solve(c.crates, c.capacity)["value"] == c.claims["cargo_opt"], c.case_id


def test_claims_windows(tier_s):
    for c in tier_s:
        assert scheduling.solve(c.windows, "count_finish")["count"] == c.claims["window_count_opt"], c.case_id
        assert scheduling.solve(c.windows, "value_dp")["value"] == c.claims["window_value_opt"], c.case_id


@pytest.fixture(scope="module")
def mixed(data):
    ids = data.sample("S", 5) + data.sample("M", 5) + data.sample("L", 1)
    return [data.load_case(c) for c in ids]


def test_invariants_on_sample_cases(mixed):
    for c in mixed:
        a = inventory.solve(c.crates, c.capacity)
        w = {x[0]: x[2] for x in c.crates}
        assert sum(w[i] for i in a["chosen"]) <= c.capacity
        g = inventory.solve(c.crates, c.capacity, algorithm="greedy")
        assert g["value"] <= a["value"]
        for t in c.targets:
            r = routes.solve(c.V, c.roads, c.penalties, t)
            if r["reached"]:
                adj = routes.build_adjacency(c.V, c.roads)
                assert routes.route_cost(r["route"], adj, c.penalties) == r["cost"] <= r["fewest_cost"]
        by_id = {x[0]: x for x in c.windows}
        for alg in ("count_finish", "value_dp", "value_greedy"):
            assert scheduling.compatible(by_id, scheduling.solve(c.windows, alg)["chosen"])
        h = alarms.solve(c.incidents)
        assert h["order"] == alarms.solve(c.incidents, "linear")["order"]
        assert len(h["order"]) == len(c.incidents)
        for _no, pat, count in c.patterns:
            assert len(radio.search(c.log, pat)["positions"]) == count
        e = radio.compare(*c.reports)
        assert radio.apply_script(c.reports[0], e["script"]) == c.reports[1]
        assert e["distance"] <= c.edit_bound
        hu = radio.code(c.log)
        assert radio.is_prefix_free(hu["codes"]) and hu["total_bits"] <= radio.code(c.log, "shannon_fano")["total_bits"]
        for blocked in (set(), {r for wv in c.waves for r in wv}):
            p = cable.solve(c.V, c.roads, c.penalties, blocked)
            assert cable.spans_reachable(c.V, c.roads, p["roads"], set(p["reached"]))
            assert p["total_cable"] == cable.solve(c.V, c.roads, c.penalties, blocked, algorithm="kruskal")["total_cable"]


def test_trap_47_greedy_loses(data):
    c = data.load_case("65-47")
    dp = inventory.solve(c.crates, c.capacity)["value"]
    gr = inventory.solve(c.crates, c.capacity, algorithm="greedy")["value"]
    assert 10 * gr <= 6 * dp


def test_trap_48_fewest_roads_is_expensive(data):
    c = data.load_case("65-48")
    r = routes.solve(c.V, c.roads, c.penalties, c.targets[0])
    assert 2 * r["fewest_cost"] >= 3 * r["cost"]


def test_trap_49_near_miss_counts(data):
    c = data.load_case("65-49")
    for _no, pat, count in c.patterns:
        k = radio.search(c.log, pat)
        assert len(k["positions"]) == count
    k = radio.search(c.log, c.patterns[-1][1])
    n = radio.search(c.log, c.patterns[-1][1], "naive")
    assert n["ops"]["char_comparisons"] > 10 * k["ops"]["char_comparisons"]


def test_trap_46_dock_order(data):
    c = data.load_case("65-46")
    assert inventory.solve(c.crates, c.capacity, algorithm="greedy")["value"] <= \
        inventory.solve(c.crates, c.capacity)["value"]


def test_sample_trap_cases_run(data):
    for cid in data.sample("X", 4):
        c = data.load_case(cid)
        inventory.solve(c.crates, c.capacity, algorithm="greedy")
        routes.solve(c.V, c.roads, c.penalties, c.targets[0])
        alarms.solve(c.incidents)
