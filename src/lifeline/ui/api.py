"""JSON answers for the LIFELINE interface (bonus, Section 11).

Every function takes plain arguments and returns a dict that can be sent as JSON, so the
same functions are used by the web server and by the tests. Errors are raised as
ApiError with a message meant for the user.
"""
import csv
import os
import time

from .. import DATASET_VERSION, GROUP_SEED, campaign
from ..data import REPO_ROOT
from ..modules import alarms, cable, inventory, radio, routes, scheduling
from ..validation import InvalidInput

PRESETS = [("65-04", "tier S, landslide corridor (cut off on days 6 and 7)"),
           ("65-47", "tier X, best-looking-crate trap"),
           ("65-48", "tier X, shortest-looks-cheapest trap"),
           ("65-49", "tier X, near-miss radio trap")]
RESULTS = os.path.join(REPO_ROOT, "results")
MAP_LIMIT = 90                      # locations drawn on the route map


class ApiError(Exception):
    pass


def _timed(fn, *a, **kw):
    t = time.perf_counter()
    r = fn(*a, **kw)
    return r, round(time.perf_counter() - t, 4)


def load(data, case_id):
    case_id = (case_id or "").strip()
    if not case_id:
        raise ApiError("Enter a case id such as 65-48.")
    try:
        return data.load_case(case_id)
    except KeyError:
        raise ApiError(f"Case '{case_id}' is not in {DATASET_VERSION}. Case ids look like 65-48 "
                       f"(group-case number).")


def info(data):
    samples = {t: data.sample(t, 3) for t in "SMLX"}
    presets = [{"id": c, "label": lab} for c, lab in PRESETS]
    presets += [{"id": samples[t][0], "label": f"tier {t}, group sample (seed {GROUP_SEED})"}
                for t in "SML"]
    return {"dataset": DATASET_VERSION, "seed": GROUP_SEED, "presets": presets, "samples": samples,
            "experiments": os.path.exists(os.path.join(RESULTS, "fits.csv"))}


def case_summary(data, case_id):
    c = load(data, case_id)
    types = {}
    for t in c.types:
        types[t] = types.get(t, 0) + 1
    return {"case_id": c.case_id, "tier": c.tier, "scenario": c.scenario,
            "scenario_name": campaign_scenario_name(c.scenario),
            "V": c.V, "E": c.E, "location_types": types, "targets": list(c.targets),
            "waves": [len(w) for w in c.waves], "capacity": c.capacity, "crates": len(c.crates),
            "windows": len(c.windows), "alarms": len(c.incidents), "log_length": len(c.log),
            "patterns": len(c.patterns), "claims": c.claims}


def campaign_scenario_name(k):
    return {1: "Delta Flood", 2: "Mountain Earthquake", 3: "Coastal Cyclone", 4: "Urban Flash Flood",
            5: "Landslide Corridor", 6: "Outbreak Camp"}.get(k, f"case study {k}")


# ----------------------------------------------------------------------------- modules
def module(data, case_id, m, target=0, wave=None):
    c = load(data, case_id)
    m = (m or "").upper()
    try:
        fn = {"A": _mod_a, "B": _mod_b, "C": _mod_c, "D": _mod_d, "E": _mod_e, "F": _mod_f}[m]
    except KeyError:
        raise ApiError("Choose a module from A to F.")
    try:
        out = fn(c, target=target, wave=wave)
    except InvalidInput as exc:
        raise ApiError(f"The input of module {exc.module} is invalid: {exc}")
    except IndexError:
        raise ApiError("That case has no data for this module.")
    out.update(case_id=c.case_id, module=m)
    return out


def _ops(o):
    return {k: v for k, v in dict(o).items()}


def _mod_a(c, **_):
    runs = []
    for alg, label in (("dp", "Dynamic programming (primary)"), ("greedy", "Greedy by value per kg (baseline)")):
        r, t = _timed(inventory.solve, c.crates, c.capacity, algorithm=alg)
        runs.append({"algorithm": label, "value": r["value"], "weight": r["weight"],
                     "crates": len(r["chosen"]), "chosen": r["chosen"][:60], "time_s": t, "ops": _ops(r["ops"])})
    return {"title": "Relief inventory", "capacity": c.capacity, "available": len(c.crates), "runs": runs,
            "claim": (c.claims or {}).get("cargo_opt")}


def _blocked(c, wave):
    if wave in (None, "", "none"):
        return set(), "no roads closed"
    if wave == "all":
        return {r for w in c.waves for r in w}, "all waves closed"
    w = int(wave)
    if not c.waves:
        return set(), "no roads closed"
    return set(c.waves[w % len(c.waves)]), f"wave {w % len(c.waves)} closed"


def _mod_b(c, target=0, wave=None):
    target = int(target or 0)
    if not 0 <= target < len(c.targets):
        raise ApiError("Target must be 0, 1 or 2.")
    dest = c.targets[target]
    blocked, label = _blocked(c, wave)
    runs = []
    res = {}
    for alg, lab in (("dijkstra", "Dijkstra with own heap (primary)"), ("bellman_ford", "Bellman-Ford (baseline)")):
        r, t = _timed(routes.solve, c.V, c.roads, c.penalties, dest, blocked, 0, alg)
        res[alg] = r
        runs.append({"algorithm": lab, "cost": r["cost"], "route": r["route"], "time_s": t,
                     "ops": _ops(r["ops"])})
    r = res["dijkstra"]
    out = {"title": "Route planning", "destination": dest, "target": target, "closures": label,
           "blocked": len(blocked), "reachable": len(r["reachable"]), "V": c.V, "reached": r["reached"],
           "runs": runs, "fewest_route": r["fewest_route"], "fewest_cost": r["fewest_cost"]}
    out["map"] = _route_map(c, blocked, [r["route"] or [0], r["fewest_route"] or [dest]], dest)
    return out


def _route_map(c, blocked, paths, dest):
    """A small neighbourhood of the routes, for drawing: route nodes, their neighbours, edges among them."""
    adj = {}
    for no, u, v, minutes, _cab in c.roads:
        adj.setdefault(u, []).append((v, no, minutes))
        adj.setdefault(v, []).append((u, no, minutes))
    keep = []
    for p in paths:
        for v in p:
            if v not in keep:
                keep.append(v)
    for v in (0, dest):
        if v not in keep:
            keep.append(v)
    frontier = list(keep)
    while frontier and len(keep) < MAP_LIMIT:  # grow outwards from the routes, hop by hop
        nxt = []
        for v in frontier:
            for w, _no, _m in sorted(adj.get(v, [])):
                if len(keep) >= MAP_LIMIT:
                    break
                if w not in keep:
                    keep.append(w)
                    nxt.append(w)
        frontier = nxt
    ks = set(keep)
    edges = []
    seen = set()
    for no, u, v, minutes, _cab in c.roads:
        if u in ks and v in ks and no not in seen:
            seen.add(no)
            edges.append({"u": u, "v": v, "no": no, "minutes": minutes, "closed": no in blocked})
    nodes = [{"id": v, "type": c.types[v], "penalty": c.penalties[v]} for v in keep]
    return {"nodes": nodes, "edges": edges, "truncated": len(ks) < c.V}


def _mod_c(c, **_):
    runs = []
    labels = [("count_finish", "Earliest finish (primary, most windows)"),
              ("count_start", "Earliest start (baseline)"),
              ("value_dp", "Weighted DP + binary search (primary, most value)"),
              ("value_dp_linear", "Weighted DP + linear scan (exact baseline)"),
              ("value_greedy", "Highest value first (baseline)")]
    by_id = {w[0]: w for w in c.windows}
    for alg, lab in labels:
        r, t = _timed(scheduling.solve, c.windows, alg)
        value = r.get("value", sum(by_id[i][3] for i in r["chosen"]))
        runs.append({"algorithm": lab, "windows": len(r["chosen"]), "value": value, "time_s": t,
                     "ops": _ops(r["ops"]), "chosen": sorted(r["chosen"])[:40]})
    return {"title": "Rescue scheduling", "available": len(c.windows), "runs": runs,
            "claims": {k: (c.claims or {}).get(k) for k in ("window_count_opt", "window_value_opt")}}


def _mod_d(c, **_):
    runs = []
    for alg, lab in (("heap", "Binary heap (primary)"), ("linear", "Linear scan (baseline)")):
        r, t = _timed(alarms.solve, c.incidents, alg)
        st = alarms.waiting_stats(c.incidents, r["order"])
        runs.append({"algorithm": lab, "max_backlog": r["max_backlog"], "mean_wait": round(st["mean_wait"], 2),
                     "mean_wait_urgent": round(st["mean_wait_urgent"], 2), "time_s": t, "ops": _ops(r["ops"]),
                     "first": [{"tick": tk, "alarm": a} for tk, a in r["order"][:12]]})
    pri = {a[0]: a[2] for a in c.incidents}
    for f in runs[0]["first"]:
        f["priority"] = pri[f["alarm"]]
    return {"title": "Emergency queue", "alarms": len(c.incidents), "runs": runs}


def _mod_e(c, **_):
    pats = []
    for no, pat, count in c.patterns:
        k, tk = _timed(radio.search, c.log, pat, "kmp")
        n, tn = _timed(radio.search, c.log, pat, "naive")
        pats.append({"no": no, "pattern": pat, "expected": count, "found": len(k["positions"]),
                     "positions": k["positions"][:10], "agree": k["positions"] == n["positions"],
                     "kmp_comparisons": dict(k["ops"]).get("char_comparisons"),
                     "naive_comparisons": dict(n["ops"]).get("char_comparisons")})
    e, te = _timed(radio.compare, *c.reports)
    codes = []
    for alg, lab in (("huffman", "Huffman (primary)"), ("shannon_fano", "Shannon-Fano (baseline)")):
        r, t = _timed(radio.code, c.log, alg)
        codes.append({"algorithm": lab, "total_bits": r["total_bits"], "time_s": t,
                      "codes": sorted(r["codes"].items(), key=lambda kv: (len(kv[1]), kv[0]))[:12]})
    return {"title": "Radio logs", "log_length": len(c.log), "log_preview": c.log[:240],
            "patterns": pats,
            "edit": {"a": c.reports[0], "b": c.reports[1], "distance": e["distance"],
                     "bound": c.edit_bound, "script": [list(s) for s in e["script"][:1500]],
                     "time_s": te},
            "codes": codes, "alphabet": len(set(c.log)),
            "fixed_bits": len(c.log) * max(1, (len(set(c.log)) - 1).bit_length())}


def _mod_f(c, wave=None, **_):
    blocked, label = _blocked(c, wave)
    runs = []
    for alg, lab in (("prim", "Prim with own heap (primary)"), ("kruskal", "Kruskal with union-find (baseline)")):
        r, t = _timed(cable.solve, c.V, c.roads, c.penalties, blocked, 0, alg)
        runs.append({"algorithm": lab, "roads": len(r["roads"]), "total_cable": r["total_cable"],
                     "linked": len(r["reached"]), "time_s": t, "ops": _ops(r["ops"])})
    return {"title": "Network planning", "closures": label, "V": c.V, "runs": runs}


# ----------------------------------------------------------------------------- campaign
def run_campaign(data, case_id, compare=True):
    c = load(data, case_id)
    p = campaign.run(c)
    out = {"case_id": c.case_id, "tier": c.tier, "scenario": c.scenario,
           "scenario_name": campaign_scenario_name(c.scenario), "primary": _days(p)}
    if compare:
        b = campaign.run(c, baseline=True)
        out["baseline"] = _days(b)
        out["compare"] = campaign.compare(p, b)
    out["violated"] = sum(1 for d in p["days"] for ok in d["checks"].values() if not ok)
    out["trips"] = sum(1 for d in p["days"] if d["trip"])
    return out


def _days(run):
    days = []
    for d in run["days"]:
        x = {k: d[k] for k in ("day", "event", "destination", "reachable", "trip", "route_cost",
                               "load", "windows", "alarms", "cable")}
        x["blocked"] = len(d["blocked"])
        x["route"] = d["route"]
        x["load_note"] = d.get("load_note")
        x["checks"] = [{"name": k, "ok": bool(v)} for k, v in d["checks"].items()]
        x["time_s"] = round(sum(d["time_s"].values()), 4)
        days.append(x)
    return {"algorithms": run["algorithms"], "days": days}


# ----------------------------------------------------------------------------- experiments
def experiments():
    path = os.path.join(RESULTS, "fits.csv")
    if not os.path.exists(path):
        raise ApiError("No experiment results yet: run python -m lifeline.experiments.analyze first.")
    with open(path, encoding="utf-8") as fh:
        fits = list(csv.DictReader(fh))
    rows = [{"experiment": f["experiment"], "algorithm": f["algorithm"],
             "slope": float(f["time_slope"]), "ci": [float(f["time_ci_low"]), float(f["time_ci_high"])],
             "r2": float(f["time_r2"]), "ops_slope": float(f["ops_slope"]) if f["ops_slope"] else None}
            for f in fits]
    plots = sorted(p for p in os.listdir(os.path.join(RESULTS, "plots")) if p.endswith(".png"))
    return {"fits": rows, "plots": plots}
