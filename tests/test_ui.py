"""Tests of the bonus interface (src/lifeline/ui): the JSON answers agree with the modules,
bad input gives a clear message instead of a crash, and the web server answers over HTTP."""
import json
import threading
import urllib.error
import urllib.request

import pytest

from lifeline import campaign
from lifeline.modules import inventory, routes
from lifeline.ui import api
from lifeline.ui.__main__ import serve


def test_unknown_case_gives_a_clear_message(data):
    with pytest.raises(api.ApiError, match="not in master_release_v1"):
        api.case_summary(data, "99-99")
    with pytest.raises(api.ApiError, match="Enter a case id"):
        api.case_summary(data, "  ")


def test_bad_module_and_target(data):
    with pytest.raises(api.ApiError, match="A to F"):
        api.module(data, "65-48", "Z")
    with pytest.raises(api.ApiError, match="Target must be"):
        api.module(data, "65-48", "B", target=7)


def test_inventory_answer_matches_module(data):
    c = data.load_case("65-47")
    r = api.module(data, "65-47", "A")
    assert r["runs"][0]["value"] == inventory.solve(c.crates, c.capacity, algorithm="dp")["value"]
    assert r["runs"][0]["value"] >= r["runs"][1]["value"]


def test_route_answer_and_map(data):
    c = data.load_case("65-48")
    r = api.module(data, "65-48", "B", target=0, wave="none")
    direct = routes.solve(c.V, c.roads, c.penalties, c.targets[0], set(), 0, "dijkstra")
    assert r["runs"][0]["cost"] == direct["cost"] == r["runs"][1]["cost"]
    assert r["fewest_cost"] >= r["runs"][0]["cost"]
    ids = {n["id"] for n in r["map"]["nodes"]}
    assert set(r["runs"][0]["route"]) <= ids and len(ids) <= api.MAP_LIMIT
    assert all(e["u"] in ids and e["v"] in ids for e in r["map"]["edges"])


def test_every_module_answers_and_is_json(data):
    for m in "ABCDEF":
        json.dumps(api.module(data, "65-04", m, wave="0"))


def test_campaign_answer_matches_coordinator(data):
    c = data.load_case("65-04")
    r = api.run_campaign(data, "65-04")
    assert r["violated"] == 0 and len(r["primary"]["days"]) == 7 == len(r["compare"])
    direct = campaign.run(c)
    assert [d["route_cost"] for d in r["primary"]["days"]] == [d["route_cost"] for d in direct["days"]]
    json.dumps(r)


def test_server_over_http(data):
    srv = serve(data.dir, port=0, open_browser=False)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        page = urllib.request.urlopen(base + "/").read().decode()
        assert "LIFELINE" in page
        info = json.loads(urllib.request.urlopen(base + "/api/info").read())
        assert info["dataset"] == "master_release_v1" and info["seed"] == 65
        with pytest.raises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(base + "/api/case?id=99-99")
        assert e.value.code == 400 and "not in" in json.loads(e.value.read())["error"]
        with pytest.raises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(base + "/plots/../../README.md")
        assert e.value.code == 404
    finally:
        srv.shutdown()
        srv.server_close()
