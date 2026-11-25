"""The seven-day campaign (Section 7.4).

Each day: apply the day's changes, check whether the destination is reachable
(if not, the trip is skipped), choose the route (B), load the truck (A, days
1-6, only if the trip is made), choose the rescue windows (C; windows whose
window_id + day is divisible by 5 are unavailable), process the alarm stream one
alarm per tick (D), and plan the cable over the day's reachable network (F).
Every decision is checked against its constraint, and the same days can be
played with the baseline algorithms for comparison.
"""
import time

from .modules import alarms, cable, inventory, routes, scheduling

DAYS = [
    dict(day=1, event="Normal", waves=None, dest=0, minutes=False, penalties=False,
         mult={}, alarm=None, load=True),
    dict(day=2, event="Storm", waves=0, dest=1, minutes=True, penalties=False,
         mult={3: 2}, alarm=9, load=True),
    dict(day=3, event="Food shortage", waves=1, dest=2, minutes=False, penalties=False,
         mult={0: 2}, alarm=None, load=True),
    dict(day=4, event="Dangerous area", waves=2, dest=0, minutes=False, penalties=True,
         mult={}, alarm=None, load=True),
    dict(day=5, event="Medical emergency", waves=3, dest=1, minutes=False, penalties=False,
         mult={2: 3}, alarm=10, load=True),
    dict(day=6, event="Flood", waves="all", dest=2, minutes=False, penalties=False,
         mult={}, alarm=None, load=True),
    dict(day=7, event="Evacuation", waves="all", dest=0, minutes=False, penalties=False,
         mult={}, alarm=None, load=False),
]

PRIMARY = {"route": "dijkstra", "load": "dp", "windows": "value_dp", "alarms": "heap", "cable": "prim"}
BASELINE = {"route": "fewest_roads", "load": "greedy", "windows": "value_greedy",
            "alarms": "linear", "cable": "kruskal"}


def blocked_roads(case, spec):
    if spec["waves"] is None or not case.waves:
        return set()
    if spec["waves"] == "all":
        return {r for w in case.waves for r in w}
    return set(case.waves[spec["waves"] % len(case.waves)])     # wave i = wave (i mod #waves)


def day_world(case, spec):
    """Roads and penalties after the day's changes."""
    roads = case.roads
    if spec["minutes"]:                                          # minutes x 1.5, rounded up
        roads = [(no, u, v, (3 * m + 1) // 2, c) for no, u, v, m, c in roads]
    pens = case.penalties
    if spec["penalties"]:                                        # penalties >= 2 doubled
        pens = [2 * p if p >= 2 else p for p in pens]
    incidents = list(case.incidents)
    if spec["alarm"]:
        new_id = max((a[0] for a in incidents), default=0) + 1
        incidents = sorted(incidents + [(new_id, 0, spec["alarm"])], key=lambda a: (a[1], a[0]))
    windows = [w for w in case.windows if (w[0] + spec["day"]) % 5 != 0]
    return roads, pens, incidents, windows


def _timed(fn, *args, **kw):
    t = time.perf_counter()
    res = fn(*args, **kw)
    return res, time.perf_counter() - t


def play_day(case, spec, algos):
    blocked = blocked_roads(case, spec)
    roads, pens, incidents, windows = day_world(case, spec)
    dest = case.targets[spec["dest"]]
    out = {"day": spec["day"], "event": spec["event"], "destination": dest,
           "blocked": sorted(blocked), "checks": {}, "time_s": {}}

    # B - route
    alg = "dijkstra" if algos["route"] == "fewest_roads" else algos["route"]
    r, out["time_s"]["route"] = _timed(routes.solve, case.V, roads, pens, dest, blocked, 0, alg)
    out["reachable"] = len(r["reachable"])
    out["trip"] = r["reached"]
    if r["reached"]:
        if algos["route"] == "fewest_roads":
            out["route"], out["route_cost"] = r["fewest_route"], r["fewest_cost"]
        else:
            out["route"], out["route_cost"] = r["route"], r["cost"]
        adj = routes.build_adjacency(case.V, roads, blocked)
        out["checks"]["route uses open roads, HQ to destination, cost re-added"] = (
            out["route"][0] == 0 and out["route"][-1] == dest
            and all(any(v == b for v, _m, _n in adj[a]) for a, b in zip(out["route"], out["route"][1:]))
            and routes.route_cost(out["route"], adj, pens) == out["route_cost"])
        out["optimal_route_cost"] = r["cost"]
    else:
        out["route"], out["route_cost"] = None, None

    # A - load
    if spec["load"] and r["reached"]:
        a, out["time_s"]["load"] = _timed(inventory.solve, case.crates, case.capacity, spec["mult"],
                                          algos["load"])
        out["load"] = {"crates": len(a["chosen"]), "value": a["value"], "weight": a["weight"],
                       "capacity": case.capacity}
        vals = {cid: v for cid, _w, v in inventory.day_values(case.crates, spec["mult"])}
        wts = {c[0]: c[2] for c in case.crates}
        out["checks"]["load weight <= capacity, value re-added"] = (
            sum(wts[i] for i in a["chosen"]) <= case.capacity
            and sum(vals[i] for i in a["chosen"]) == a["value"])
    else:
        out["load"] = None
        out["load_note"] = "no loading on day 7" if not spec["load"] else "trip skipped: destination unreachable"

    # C - windows
    c, out["time_s"]["windows"] = _timed(scheduling.solve, windows, algos["windows"])
    by_id = {w[0]: w for w in windows}
    out["windows"] = {"available": len(windows), "chosen": len(c["chosen"]), "value": c["value"]}
    out["checks"]["windows compatible and available"] = (
        scheduling.compatible(by_id, c["chosen"])
        and all((i + spec["day"]) % 5 != 0 for i in c["chosen"]))

    # D - alarms
    d, out["time_s"]["alarms"] = _timed(alarms.solve, incidents, algos["alarms"])
    st = alarms.waiting_stats(incidents, d["order"])
    out["alarms"] = {"count": len(incidents), "released": len(d["order"]),
                     "first": [aid for _t, aid in d["order"][:5]], "max_backlog": d["max_backlog"],
                     "mean_wait": round(st["mean_wait"], 2),
                     "mean_wait_urgent": round(st["mean_wait_urgent"], 2)}
    if len(incidents) <= 1500:
        ok = alarms.valid_order(incidents, d["order"])
    else:                                                        # large: structural check only
        ticks = [t for t, _ in d["order"]]
        arr = {a[0]: a[1] for a in incidents}
        ok = (len(set(aid for _t, aid in d["order"])) == len(incidents)
              and all(b > a for a, b in zip(ticks, ticks[1:]))
              and all(arr[aid] <= t for t, aid in d["order"]))
    out["checks"]["alarms: one per tick, most urgent present"] = ok

    # F - cable
    f, out["time_s"]["cable"] = _timed(cable.solve, case.V, roads, pens, blocked, 0, algos["cable"])
    out["cable"] = {"roads": len(f["roads"]), "total_cable": f["total_cable"],
                    "locations_linked": len(f["reached"])}
    out["checks"]["cable links every reachable location"] = cable.spans_reachable(
        case.V, roads, f["roads"], set(f["reached"]))
    return out


def run(case, baseline=False):
    algos = BASELINE if baseline else PRIMARY
    return {"case_id": case.case_id, "tier": case.tier, "scenario": case.scenario,
            "algorithms": algos, "days": [play_day(case, s, algos) for s in DAYS]}


# ----------------------------------------------------------------------------- printing
def format_run(result):
    L = []
    L.append(f"=== Campaign on case {result['case_id']} (tier {result['tier']}, "
             f"case study {result['scenario']}) ===")
    L.append("Algorithms: " + ", ".join(f"{k}={v}" for k, v in result["algorithms"].items()))
    for d in result["days"]:
        L.append("")
        L.append(f"Day {d['day']} - {d['event']}: destination {d['destination']}, "
                 f"{len(d['blocked'])} roads closed, {d['reachable']} locations reachable")
        if d["trip"]:
            route = d["route"]
            shown = " -> ".join(map(str, route)) if len(route) <= 12 else \
                " -> ".join(map(str, route[:5])) + f" ... ({len(route) - 1} roads) ... " + \
                " -> ".join(map(str, route[-3:]))
            L.append(f"  Route : {shown}  cost {d['route_cost']}"
                     + (f" (cheapest possible {d['optimal_route_cost']})"
                        if d['optimal_route_cost'] != d['route_cost'] else ""))
        else:
            L.append("  Route : NO ROUTE - destination cut off, trip skipped")
        if d["load"]:
            L.append(f"  Load  : {d['load']['crates']} crates, value {d['load']['value']}, "
                     f"weight {d['load']['weight']}/{d['load']['capacity']}")
        else:
            L.append(f"  Load  : none ({d['load_note']})")
        w = d["windows"]
        L.append(f"  Windows: {w['chosen']} of {w['available']} available staffed, value {w['value']}")
        a = d["alarms"]
        L.append(f"  Alarms: {a['released']} released (first {a['first']}), max backlog "
                 f"{a['max_backlog']}, mean wait {a['mean_wait']} ticks "
                 f"(priority 9-10: {a['mean_wait_urgent']})")
        cb = d["cable"]
        L.append(f"  Cable : {cb['roads']} roads, total {cb['total_cable']}, "
                 f"linking {cb['locations_linked']} locations")
        for name, ok in d["checks"].items():
            L.append(f"  [{'OK' if ok else 'VIOLATED'}] {name}")
    return "\n".join(L)


def compare(primary, base):
    """Day-by-day difference between the primary and the baseline run."""
    rows = []
    for p, b in zip(primary["days"], base["days"]):
        rows.append({
            "day": p["day"],
            "route_cost": (p["route_cost"], b["route_cost"]),
            "load_value": ((p["load"] or {}).get("value"), (b["load"] or {}).get("value")),
            "window_value": (p["windows"]["value"], b["windows"]["value"]),
            "alarm_mean_wait": (p["alarms"]["mean_wait"], b["alarms"]["mean_wait"]),
            "cable_total": (p["cable"]["total_cable"], b["cable"]["total_cable"]),
            "time_s": (round(sum(p["time_s"].values()), 4), round(sum(b["time_s"].values()), 4)),
        })
    return rows


def format_compare(case_id, rows):
    L = [f"=== Primary vs baseline on case {case_id} (primary / baseline) ==="]
    L.append(f"{'day':>3} | {'route cost':>14} | {'load value':>14} | {'window value':>14} | "
             f"{'alarm wait':>13} | {'cable':>13} | {'time s':>15}")
    for r in rows:
        f = lambda t: f"{'-' if t[0] is None else t[0]} / {'-' if t[1] is None else t[1]}"
        L.append(f"{r['day']:>3} | {f(r['route_cost']):>14} | {f(r['load_value']):>14} | "
                 f"{f(r['window_value']):>14} | {f(r['alarm_mean_wait']):>13} | "
                 f"{f(r['cable_total']):>13} | {f(r['time_s']):>15}")
    return "\n".join(L)
