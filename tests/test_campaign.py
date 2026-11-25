"""Integration tests: the seven-day campaign with all modules together."""
import pytest

from lifeline import campaign


@pytest.fixture(scope="module")
def corridor(data):
    return data.load_case("65-04")


def test_seven_days_all_checks_hold(corridor):
    for baseline in (False, True):
        run = campaign.run(corridor, baseline=baseline)
        assert [d["day"] for d in run["days"]] == list(range(1, 8))
        for d in run["days"]:
            assert all(d["checks"].values()), (d["day"], d["checks"])


def test_calendar_rules(corridor):
    run = campaign.run(corridor)
    days = {d["day"]: d for d in run["days"]}
    all_waves = sorted({r for w in corridor.waves for r in w})
    assert days[1]["blocked"] == []
    assert days[6]["blocked"] == all_waves and days[7]["blocked"] == all_waves
    assert days[7]["load"] is None
    for d in run["days"]:
        if not d["trip"]:
            assert d["load"] is None and d["route"] is None
    assert days[2]["alarms"]["count"] == len(corridor.incidents) + 1      # storm alarm added
    assert days[5]["alarms"]["count"] == len(corridor.incidents) + 1      # medical alarm added


def test_day_world_changes(corridor):
    spec = campaign.DAYS[1]                                               # storm
    roads, pens, inc, windows = campaign.day_world(corridor, spec)
    for (_n, _u, _v, m0, _c), (_n2, _u2, _v2, m1, _c2) in zip(corridor.roads, roads):
        assert m1 == -(-3 * m0 // 2)                                       # x 1.5 rounded up
    assert all((w[0] + 2) % 5 != 0 for w in windows)
    new_id = max(x[0] for x in corridor.incidents) + 1
    assert (new_id, 0, 9) in inc                                          # storm alarm at tick 0
    roads, pens, _i, _w = campaign.day_world(corridor, campaign.DAYS[3])  # dangerous area
    assert pens == [2 * p if p >= 2 else p for p in corridor.penalties]


def test_corridor_cut_off_on_flood_days(corridor):
    run = campaign.run(corridor)
    assert not run["days"][5]["trip"] and not run["days"][6]["trip"]


def test_trap_campaign_primary_beats_baseline(data):
    case = data.load_case("65-48")
    p = campaign.run(case)
    b = campaign.run(case, baseline=True)
    assert p["days"][0]["route_cost"] < b["days"][0]["route_cost"]
