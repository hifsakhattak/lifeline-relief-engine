"""Command-line interface.

    python -m lifeline campaign --case 65-48            seven days, primary algorithms
    python -m lifeline campaign --case 65-48 --compare  also the baseline run and the difference
    python -m lifeline campaigns                        the documented set of cases -> results/campaign/
    python -m lifeline scenario                         the deliberately difficult scenario
    python -m lifeline solve --module A --case 65-47    one module on one case
    python -m lifeline sample --tier L --n 3            the group's sample (seed 65)

Run from the src folder, or with PYTHONPATH=src. Data: --data DIR or LIFELINE_DATA.
"""
import argparse
import json
import os
import sys

from . import DATASET_VERSION, GROUP_SEED
from . import campaign
from .data import REPO_ROOT, MasterData
from .modules import alarms, cable, inventory, radio, routes, scheduling
from .validation import InvalidInput

CAMPAIGN_CASES = ["65-04", "SAMPLE:S", "SAMPLE:M", "SAMPLE:L", "65-47", "65-48"]


def resolve(data, spec):
    if spec.startswith("SAMPLE:"):
        return data.sample(spec.split(":")[1], 1)[0]
    return spec


def cmd_campaign(data, args):
    case = data.load_case(args.case)
    p = campaign.run(case)
    print(campaign.format_run(p))
    if args.compare:
        b = campaign.run(case, baseline=True)
        print()
        print(campaign.format_compare(case.case_id, campaign.compare(p, b)))


def cmd_campaigns(data, args):
    out_dir = args.out or os.path.join(REPO_ROOT, "results", "campaign")
    os.makedirs(out_dir, exist_ok=True)
    summary = []
    for spec in CAMPAIGN_CASES:
        cid = resolve(data, spec)
        case = data.load_case(cid)
        p = campaign.run(case)
        b = campaign.run(case, baseline=True)
        rows = campaign.compare(p, b)
        text = campaign.format_run(p) + "\n\n" + campaign.format_run(b) + "\n\n" + \
            campaign.format_compare(cid, rows)
        with open(os.path.join(out_dir, f"campaign_{cid}.txt"), "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
        violated = sum(1 for run in (p, b) for d in run["days"] for ok in d["checks"].values() if not ok)
        summary.append({"case_id": cid, "tier": case.tier, "scenario": case.scenario,
                        "trips_made": sum(d["trip"] for d in p["days"]),
                        "violated_checks": violated, "days": rows})
        print(f"{cid}: tier {case.tier}, trips {summary[-1]['trips_made']}/7, "
              f"violated checks {violated}")
    with open(os.path.join(out_dir, "campaign_summary.json"), "w", encoding="utf-8") as fh:
        json.dump({"dataset": DATASET_VERSION, "seed": GROUP_SEED, "cases": summary}, fh, indent=1)
    print(f"written to {out_dir}")


def cmd_scenario(data, args):
    """The deliberately difficult scenario (Section 7.4)."""
    print("Difficult scenario: case 65-48 (shortest looks cheapest) and 65-47 (best-looking crate)")
    print("A simple choice (fewest roads, value per kg) performs badly; the primary algorithms do not.\n")
    for cid in ("65-48", "65-47"):
        case = data.load_case(cid)
        p = campaign.run(case)
        b = campaign.run(case, baseline=True)
        print(campaign.format_compare(cid, campaign.compare(p, b)))
        print()
    case = data.load_case("65-04")
    p = campaign.run(case)
    skipped = [d["day"] for d in p["days"] if not d["trip"]]
    print(f"Case 65-04 (landslide corridor): destination cut off on days {skipped}; "
          f"the trip is skipped and no truck is loaded instead of returning a fake route.")


def cmd_solve(data, args):
    case = data.load_case(args.case)
    m = args.module.upper()
    if m == "A":
        for alg in ("dp", "greedy"):
            r = inventory.solve(case.crates, case.capacity, algorithm=alg)
            print(f"A {alg:>7}: value {r['value']}, weight {r['weight']}/{case.capacity}, "
                  f"{len(r['chosen'])} crates, ops {dict(r['ops'])}")
    elif m == "B":
        for t in case.targets:
            r = routes.solve(case.V, case.roads, case.penalties, t)
            print(f"B target {t}: cost {r['cost']} route {r['route']} | fewest roads cost "
                  f"{r['fewest_cost']} route {r['fewest_route']}")
    elif m == "C":
        for alg in ("count_finish", "count_start", "value_dp", "value_dp_linear", "value_greedy"):
            r = scheduling.solve(case.windows, alg)
            print(f"C {alg:>15}: {r.get('count', len(r['chosen']))} windows, value "
                  f"{r.get('value', '-')}")
    elif m == "D":
        for alg in ("heap", "linear"):
            r = alarms.solve(case.incidents, alg)
            print(f"D {alg:>6}: first releases {r['order'][:8]}, max backlog {r['max_backlog']}, "
                  f"ops {dict(r['ops'])}")
    elif m == "E":
        for no, pat, count in case.patterns:
            r = radio.search(case.log, pat)
            print(f"E pattern {no} {pat!r}: {len(r['positions'])} positions (sheet says {count}) "
                  f"{r['positions'][:6]}")
        e = radio.compare(*case.reports)
        print(f"E edit distance {e['distance']} (edit_bound {case.edit_bound}), "
              f"script of {len(e['script'])} steps")
        for alg in ("huffman", "shannon_fano"):
            r = radio.code(case.log, alg)
            print(f"E {alg}: {r['total_bits']} bits for {len(case.log)} symbols")
    elif m == "F":
        for alg in ("prim", "kruskal"):
            r = cable.solve(case.V, case.roads, case.penalties, algorithm=alg)
            print(f"F {alg:>7}: {len(r['roads'])} roads, total cable {r['total_cable']}")
    else:
        raise SystemExit("module must be one of A-F")


def cmd_sample(data, args):
    print(" ".join(data.sample(args.tier, args.n)))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="lifeline", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", help="folder with the master CSVs (default data/master)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("campaign")
    p.add_argument("--case", required=True)
    p.add_argument("--compare", action="store_true")
    p = sub.add_parser("campaigns")
    p.add_argument("--out")
    sub.add_parser("scenario")
    p = sub.add_parser("solve")
    p.add_argument("--module", required=True)
    p.add_argument("--case", required=True)
    p = sub.add_parser("sample")
    p.add_argument("--tier", required=True)
    p.add_argument("--n", type=int, default=5)
    args = ap.parse_args(argv)
    try:
        data = MasterData(args.data)
        {"campaign": cmd_campaign, "campaigns": cmd_campaigns, "scenario": cmd_scenario,
         "solve": cmd_solve, "sample": cmd_sample}[args.cmd](data, args)
    except (InvalidInput, FileNotFoundError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
