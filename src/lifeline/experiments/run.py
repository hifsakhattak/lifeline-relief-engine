"""Run experiments and write results/results.csv (Section 7.3).

    python -m lifeline.experiments.run --experiment A_knapsack
    python -m lifeline.experiments.run --module E
    python -m lifeline.experiments.run --all
    python -m lifeline.experiments.run --list
    python -m lifeline.experiments.run --experiment A_knapsack --quick   (tiny sizes, smoke test)

Method: every (algorithm, size) runs in its own child process. The input is
built first and not timed. Then one warm-up run (discarded), 5 timed runs with
time.perf_counter (single-threaded); the median and the interquartile range
are reported. One more run under tracemalloc gives the peak memory allocated
beyond the input. A run that takes more than 5 minutes is stopped and
recorded as DNF; larger sizes of that algorithm are then also DNF.
Each experiment writes its own file results/raw/<experiment>.csv (and the
machine it ran on to results/raw/<experiment>.environment.json), so the three
members never edit the same file. `python -m lifeline.experiments.analyze`
combines all raw files into results/results.csv.
"""
import argparse
import csv
import json
import multiprocessing as mp
import os
import platform
import statistics
import sys
import time
import tracemalloc

from ..data import REPO_ROOT, MasterData
from .definitions import EXPERIMENTS, QUICK_SIZES

COLUMNS = ["module", "experiment", "algorithm", "instance", "size", "size2", "time_s",
           "time_iqr_s", "ops", "mem_bytes", "status", "note"]
TIME_LIMIT_S = 300
REPEATS = 5
RAW_DIR = os.path.join(REPO_ROOT, "results", "raw")


def _quartiles(xs):
    xs = sorted(xs)
    q = statistics.quantiles(xs, n=4, method="inclusive")
    return q[0], q[1], q[2]


def measure(exp_name, algorithm, size, data_dir, queue):
    """Child process: build the input, warm up, time, measure memory, count ops."""
    try:
        exp = EXPERIMENTS[exp_name]
        data = MasterData(data_dir)
        args, size2, instance = exp["build"](data, size)
        fn = exp["algorithms"][algorithm]
        res = fn(*args)                                   # warm-up, discarded
        times = []
        for _ in range(REPEATS):
            t0 = time.perf_counter()
            fn(*args)
            times.append(time.perf_counter() - t0)
        tracemalloc.start()
        tracemalloc.reset_peak()
        fn(*args)
        _cur, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        ops = exp.get("result_ops", lambda r: r["ops"])(res)
        q1, med, q3 = _quartiles(times)
        note = exp["quality"](res) + "; " if exp.get("quality") else ""
        note += "ops: " + json.dumps(dict(ops), sort_keys=True)
        queue.put(dict(instance=instance, size2=size2, time_s=med, time_iqr_s=q3 - q1,
                       ops=exp["op"](ops), mem_bytes=peak, status="OK", note=note))
    except Exception as exc:                              # report, never hide
        queue.put(dict(instance="", size2="", time_s="", time_iqr_s="", ops="", mem_bytes="",
                       status="FAIL", note=f"{type(exc).__name__}: {exc}"))


def run_experiment(name, data_dir, quick=False, limit=TIME_LIMIT_S):
    exp = EXPERIMENTS[name]
    sizes = QUICK_SIZES[name] if quick else exp["sizes"]
    rows = []
    ctx = mp.get_context("spawn")
    for alg in exp["algorithms"]:
        dnf = False
        for size in sizes:
            base = dict(module=exp["module"], experiment=name, algorithm=alg, size=size)
            if dnf:
                rows.append({**base, "instance": "", "size2": "", "time_s": "", "time_iqr_s": "",
                             "ops": "", "mem_bytes": "", "status": "DNF",
                             "note": "not run: a smaller size already exceeded 5 minutes"})
                continue
            q = ctx.Queue()
            p = ctx.Process(target=measure, args=(name, alg, size, data_dir, q))
            t0 = time.time()
            p.start()
            p.join(limit * (REPEATS + 2))                 # 7 runs, each allowed 5 minutes
            if p.is_alive():
                p.terminate()
                p.join()
                dnf = True
                rows.append({**base, "instance": "", "size2": "", "time_s": "", "time_iqr_s": "",
                             "ops": "", "mem_bytes": "", "status": "DNF",
                             "note": f"stopped after {time.time() - t0:.0f} s"})
            else:
                r = q.get()
                if r["status"] == "OK" and r["time_s"] > limit:
                    r["status"] = "DNF"
                    dnf = True
                rows.append({**base, **r})
            last = rows[-1]
            t = last["time_s"]
            print(f"  {name:<18} {alg:<20} size {size:>7}: {last['status']}"
                  + (f"  median {t:.4f} s" if isinstance(t, float) else ""), flush=True)
    return rows


def write_rows(rows, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in COLUMNS})


def environment():
    return {"python": platform.python_version(), "machine": platform.machine(),
            "processor": platform.processor() or "unknown", "system": platform.platform(),
            "cpu_count": os.cpu_count(), "time": time.strftime("%Y-%m-%d %H:%M:%S")}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--experiment", action="append", default=[])
    ap.add_argument("--module", action="append", default=[])
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--quick", action="store_true", help="tiny sizes, for checking that it works")
    ap.add_argument("--data", help="master dataset folder")
    ap.add_argument("--out", default=RAW_DIR, help="folder for the raw result files")
    args = ap.parse_args(argv)
    if args.list:
        for k, v in EXPERIMENTS.items():
            print(f"{k:<18} module {v['module']}  sizes {v['sizes']}  algorithms {list(v['algorithms'])}")
        return 0
    names = list(args.experiment)
    names += [k for k, v in EXPERIMENTS.items() if v["module"] in [m.upper() for m in args.module]]
    if args.all:
        names = list(EXPERIMENTS)
    if not names:
        ap.error("choose --experiment, --module or --all")
    data_dir = MasterData(args.data).dir                  # fail early if the data is missing
    env = environment()
    print("environment:", json.dumps(env))
    for name in dict.fromkeys(names):
        print(f"experiment {name}")
        rows = run_experiment(name, data_dir, quick=args.quick)
        write_rows(rows, os.path.join(args.out, f"{name}.csv"))
        with open(os.path.join(args.out, f"{name}.environment.json"), "w", encoding="utf-8") as fh:
            json.dump({**env, "quick": args.quick}, fh, indent=1)
    print(f"raw results written to {args.out}; combine them with: python -m lifeline.experiments.analyze")
    return 0


if __name__ == "__main__":
    sys.exit(main())
