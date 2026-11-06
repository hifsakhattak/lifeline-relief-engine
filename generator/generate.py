# generate.py - the main program: builds all 50 cases and writes cases.xlsx 
# For each case 00-49 it picks the tier (S, M, L, X) and the case study (case mod 6 + 1),
# then calls every module (crates, network, radio, windows, sites, chains, hard questions, traps).
# Tier-S cases also get the six exhaustive-search claims. Same seed = exactly the same workbook.



"""LIFELINE case generator.

    python generator/generate.py --seed <group number> --out cases.xlsx

All randomness comes from the group seed and the case number.
"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lifeline.common import (DRAW, case_id, draw_size, range_tier, rng_for, scenario_of,
                             tier_of)
from lifeline import chains, claims, crates as crates_mod, geometry, hard, network, radio
from lifeline import schedule, traps
from lifeline.workbook import write_workbook

# Variety rule 1: tier-S cases where value-per-kg greedy must be beaten.
GREEDY_GAP_CASES = {k for k in range(20) if k % 2 == 0}
# Variety rule 2: tier-S cases where every fewest-roads route is dearer than a cheapest one.
FEWEST_GAP_CASES = {k for k in range(20) if k % 6 in (0, 2, 3, 5)}


def safety_bands(seed):
    """Variety rule 3: 26 tier M/L cases get 7 low (<3.5), 12 mid (3.5..4.8)
    and 7 high (>4.8) rule-per-switch ratios, shuffled by the group seed."""
    bands = ["low"] * 7 + ["mid"] * 12 + ["high"] * 7
    rng_for(seed, 99, "safety-bands").shuffle(bands)
    return {k: bands[k - 20] for k in range(20, 46)}


def build_case(seed, k, band):
    cid = case_id(seed, k)
    tier = tier_of(k)
    sc = scenario_of(k)
    rows = {}

    def put(sheet, *vals):
        rows.setdefault(sheet, []).append((k, (cid,) + vals))

    # ---- A. crates
    r = rng_for(seed, k, "crates")
    if k == 46:
        crate_list, cap = traps.dock_order_crates(r)
    elif k == 47:
        crate_list, cap = traps.best_looking_crates(r)
    else:
        n = draw_size(r, k, "crates")
        crate_list, cap = crates_mod.make_crates(r, n, sc, k in GREEDY_GAP_CASES)
    for c in crate_list:
        put("crates", c["crate_id"], c["cat"], c["weight"], c["value"], c["expiry"], c["serial"])

    # ---- B/F. network
    r = rng_for(seed, k, "network")
    if k == 48:
        net = traps.shortest_looks_cheapest(r)
    else:
        V = draw_size(r, k, "V")
        net = network.build_network(r, V, sc, range_tier(k), k in FEWEST_GAP_CASES)
    for v, (t, p) in enumerate(zip(net["types"], net["pens"])):
        put("locations", v, t, p)
    for no, (u, v, m, c) in enumerate(net["roads"]):
        put("roads", no, u, v, m, c)
    # waves are numbered 0, 1, ... so that the campaign's "wave i mod number of waves" works
    for w, wave in enumerate(net["waves"]):
        for no in wave:
            put("waves", w, no)

    # ---- E. radio
    r = rng_for(seed, k, "radio")
    rep_lo, rep_hi = DRAW[range_tier(k)]["report"]
    if k == 49:
        log, pats, counts = traps.near_miss_log(r)
        source = radio.make_log(r, 5000, sc)
    else:
        log = radio.make_log(r, draw_size(r, k, "log"), sc)
        pats, counts = radio.make_patterns(r, log)
        source = log
    for part, text in enumerate(radio.split_parts(log), start=1):
        put("radio_log", part, text)
    for i, (p, c) in enumerate(zip(pats, counts)):
        put("radio_patterns", i, p, c)
    rep_a, rep_b, edit_bound = radio.make_reports(r, source, rep_lo, rep_hi)
    put("radio_reports", rep_a, rep_b)

    # ---- C. windows
    r = rng_for(seed, k, "windows")
    wins = schedule.make_windows(r, draw_size(r, k, "windows"), sc)
    for i, (s, f, v) in enumerate(wins, start=1):
        put("windows", i, s, f, v)

    # ---- D. incidents
    r = rng_for(seed, k, "incidents")
    alarms = schedule.make_incidents(r, draw_size(r, k, "alarms"), sc, tier)
    for i, (t, p) in enumerate(alarms, start=1):
        put("incidents", i, t, p)

    # ---- H/I. sites and tour
    r = rng_for(seed, k, "sites")
    pts = geometry.make_sites(r, draw_size(r, k, "sites"))
    tour, tour_len = geometry.make_tour(pts)
    for i, (x, y) in enumerate(pts):
        put("sites", i, x, y)
    for step, s in enumerate(tour):
        put("tour", step, s)

    # ---- G. pipeline and drum
    r = rng_for(seed, k, "chains")
    dims = chains.make_pipeline(r, draw_size(r, k, "stages"))
    for i, d in enumerate(dims):
        put("pipeline_dims", i, d)
    prices = chains.make_drum(r, draw_size(r, k, "drum"))
    for j, p in enumerate(prices, start=1):
        put("drum_prices", j, p)

    # ---- H. sensors, safety, rations
    r = rng_for(seed, k, "sensors")
    n_sens = draw_size(r, k, "sensors")
    edges, cover = hard.make_sensors(r, n_sens)
    for u, v in edges:
        put("sensor_edges", u, v)
    for node in cover:
        put("sensor_cover", node)

    r = rng_for(seed, k, "safety")
    n_vars = draw_size(r, k, "safety")
    rules, plant = hard.make_safety(r, n_vars, hard.rule_count(r, n_vars, band))
    for i, lits in enumerate(rules, start=1):
        put("safety_rules", i, *lits)
    for j, val in enumerate(plant, start=1):
        put("safety_planted", j, val)

    r = rng_for(seed, k, "rations")
    values, planted, target = hard.make_rations(r, draw_size(r, k, "rations"))
    for i, (v, p) in enumerate(zip(values, planted)):
        put("rations", i, v, p)

    # ---- cases row
    t0, t1, t2 = net["targets"]
    put("cases", seed, k, tier, sc, cap, t0, t1, t2, edit_bound, tour_len, n_sens, len(cover),
        n_vars, target)

    # ---- claims (tier S, exhaustive search)
    if tier == "S":
        wc, wv = claims.windows_exhaustive(wins)
        put("claims", claims.cargo_exhaustive(crate_list, cap), wc, wv,
            claims.drum_exhaustive(prices), claims.tour_exhaustive(pts),
            claims.cover_exhaustive(n_sens, edges))

    stats = dict(case=cid, tier=tier, scenario=sc, crates=len(crate_list),
                 V=len(net["types"]), E=len(net["roads"]), waves=len(net["waves"]),
                 log=len(log), windows=len(wins), alarms=len(alarms), sites=len(pts),
                 stages=len(dims) - 1, drum=len(prices), sensors=n_sens, k=len(cover),
                 vars=n_vars, rules=len(rules), rations=len(values))
    return rows, stats


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seed", type=int, required=True, help="group number")
    ap.add_argument("--out", default="cases.xlsx")
    ap.add_argument("--stats", default=None, help="optional JSON file with case sizes")
    args = ap.parse_args()

    bands = safety_bands(args.seed)
    sheet_rows, all_stats = {}, []
    t0 = time.time()
    for k in range(50):
        rows, stats = build_case(args.seed, k, bands.get(k))
        for sheet, lst in rows.items():
            sheet_rows.setdefault(sheet, []).extend(lst)
        all_stats.append(stats)
        print(f"case {stats['case']} tier {stats['tier']} study {stats['scenario']} "
              f"done ({time.time() - t0:.1f}s)", flush=True)
    write_workbook(args.out, sheet_rows)
    if args.stats:
        with open(args.stats, "w") as fh:
            json.dump(all_stats, fh, indent=1)
    print(f"wrote {args.out} in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
