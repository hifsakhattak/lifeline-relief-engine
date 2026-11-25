"""Analyse results/results.csv: growth fits, comparison tables and plots (Section 7.3).

    python -m lifeline.experiments.analyze

For every (experiment, algorithm) with at least 5 sizes that finished:
* least-squares fit of log(time) against log(size) (log-log, polynomial growth):
  slope with its 95% confidence interval (t distribution, n - 2 degrees of
  freedom), R^2, and the relative error between prediction and measurement at the
  largest size, predicted from a fit on the other sizes;
* the same fit for the operation count;
* for DNF sizes: the time predicted by the fit.
First all raw files results/raw/*.csv are combined into results/results.csv.
Writes results/results.csv, results/fits.csv, results/comparison.md,
results/hardware.md and results/plots/*.png.
"""
import csv
import math
import os
from collections import defaultdict

from ..data import REPO_ROOT
from .definitions import EXPERIMENTS

RESULTS_DIR = os.path.join(REPO_ROOT, "results")
# two-sided 95% critical values of Student's t, by degrees of freedom
T95 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306,
       9: 2.262, 10: 2.228, 12: 2.179, 15: 2.131, 20: 2.086, 30: 2.042}


def t95(df):
    if df in T95:
        return T95[df]
    keys = sorted(T95)
    return T95[max(k for k in keys if k <= df)] if df < 30 else 1.96


def least_squares(xs, ys):
    """Fit y = a + b x. Returns a, b, standard error of b, R^2."""
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    b = sxy / sxx
    a = my - b * mx
    res = [y - (a + b * x) for x, y in zip(xs, ys)]
    sse = sum(r * r for r in res)
    sst = sum((y - my) ** 2 for y in ys)
    se_b = math.sqrt(sse / (n - 2) / sxx) if n > 2 else float("nan")
    r2 = 1 - sse / sst if sst > 0 else 1.0
    return a, b, se_b, r2


def loglog_fit(sizes, values):
    xs = [math.log(s) for s in sizes]
    ys = [math.log(v) for v in values]
    a, b, se, r2 = least_squares(xs, ys)
    half = t95(len(xs) - 2) * se
    # relative error at the largest size, predicting it from the other sizes
    rel = ""
    if len(xs) >= 4:
        a2, b2, _se2, _r = least_squares(xs[:-1], ys[:-1])
        pred = math.exp(a2 + b2 * xs[-1])
        rel = (pred - values[-1]) / values[-1]
    return {"intercept": a, "slope": b, "ci_low": b - half, "ci_high": b + half, "r2": r2,
            "rel_error_last": rel}


def load_rows(path=None):
    path = path or os.path.join(RESULTS_DIR, "results.csv")
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def analyse(rows):
    groups = defaultdict(list)
    for r in rows:
        groups[(r["experiment"], r["algorithm"])].append(r)
    fits = []
    for (exp, alg), rs in groups.items():
        ok = sorted((r for r in rs if r["status"] == "OK" and float(r["time_s"] or 0) > 0),
                    key=lambda r: int(r["size"]))
        dnf = [int(r["size"]) for r in rs if r["status"] == "DNF"]
        row = {"experiment": exp, "algorithm": alg, "module": rs[0]["module"],
               "sizes_ok": len(ok), "largest_ok": ok[-1]["size"] if ok else "", "dnf_sizes": dnf}
        if len(ok) >= 5:
            sz = [int(r["size"]) for r in ok]
            ft = loglog_fit(sz, [float(r["time_s"]) for r in ok])
            row.update({f"time_{k}": v for k, v in ft.items()})
            opv = [float(r["ops"]) for r in ok if r["ops"] not in ("", "0")]
            if len(opv) == len(ok):
                fo = loglog_fit(sz, opv)
                row.update({f"ops_{k}": v for k, v in fo.items()})
            row["dnf_predicted_s"] = {s: math.exp(ft["intercept"] + ft["slope"] * math.log(s)) for s in dnf}
        else:
            row["note"] = "fewer than 5 finished sizes: no growth claim"
        fits.append(row)
    return fits


def write_fits(fits, path=None):
    path = path or os.path.join(RESULTS_DIR, "fits.csv")
    cols = ["module", "experiment", "algorithm", "sizes_ok", "largest_ok", "time_slope", "time_ci_low",
            "time_ci_high", "time_r2", "time_rel_error_last", "ops_slope", "ops_ci_low", "ops_ci_high",
            "ops_r2", "dnf_sizes", "dnf_predicted_s", "note"]
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for f in fits:
            w.writerow({k: (round(v, 4) if isinstance(v, float) else v) for k, v in f.items()})


def comparison_table(rows):
    """Markdown: primary vs baseline per experiment and size (time and ops ratios)."""
    out = ["# Primary vs baseline (from results.csv)", "",
           "Time ratio = baseline median time / primary median time (above 1: the primary is faster).", ""]
    by_exp = defaultdict(lambda: defaultdict(dict))
    for r in rows:
        by_exp[r["experiment"]][r["algorithm"]][int(r["size"])] = r
    for exp, algs in by_exp.items():
        names = list(EXPERIMENTS[exp]["algorithms"]) if exp in EXPERIMENTS else list(algs)
        primary = names[0]
        out.append(f"## {exp} (primary: {primary})")
        out.append("")
        head = "| size | " + " | ".join(f"{a} time s" for a in names) + " | " + \
            " | ".join(f"{a} / {primary} time" for a in names[1:]) + " | notes |"
        out.append(head)
        out.append("|" + "---|" * (head.count("|") - 1))
        for size in sorted({s for a in algs.values() for s in a}):
            cells, ratios, notes = [], [], []
            p = algs[primary].get(size)
            for a in names:
                r = algs[a].get(size)
                if r is None:
                    cells.append("-")
                elif r["status"] != "OK":
                    cells.append(r["status"])
                else:
                    cells.append(f"{float(r['time_s']):.4g}")
                    q = r["note"].split(";")[0]
                    if q and not q.startswith("ops"):
                        notes.append(f"{a}: {q}")
            for a in names[1:]:
                r = algs[a].get(size)
                if p and r and p["status"] == r["status"] == "OK" and float(p["time_s"]) > 0:
                    ratios.append(f"{float(r['time_s']) / float(p['time_s']):.2f}")
                else:
                    ratios.append("-")
            out.append(f"| {size} | " + " | ".join(cells) + " | " + " | ".join(ratios) + " | "
                       + "; ".join(notes) + " |")
        out.append("")
    return "\n".join(out)


def plots(rows, fits, out_dir=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    out_dir = out_dir or os.path.join(RESULTS_DIR, "plots")
    os.makedirs(out_dir, exist_ok=True)
    captions = []
    by_exp = defaultdict(lambda: defaultdict(list))
    for r in rows:
        if r["status"] == "OK" and r["time_s"]:
            by_exp[r["experiment"]][r["algorithm"]].append(r)
    fit_of = {(f["experiment"], f["algorithm"]): f for f in fits}
    for exp, algs in by_exp.items():
        size_label = EXPERIMENTS.get(exp, {}).get("size_label", "input size n")
        for metric, ylabel in (("time_s", "median time (s)"), ("ops", "operations (count)")):
            fig, ax = plt.subplots(figsize=(6.4, 4.4))
            for alg, rs in algs.items():
                rs = sorted(rs, key=lambda r: int(r["size"]))
                xs = [int(r["size"]) for r in rs]
                ys = [float(r[metric]) for r in rs if r[metric] not in ("",)]
                if len(ys) != len(xs) or not ys or min(ys) <= 0:
                    continue
                f = fit_of.get((exp, alg), {})
                slope = f.get("time_slope" if metric == "time_s" else "ops_slope")
                label = alg + (f" (slope {slope:.2f})" if isinstance(slope, float) else "")
                if metric == "time_s":
                    err = [float(r["time_iqr_s"] or 0) / 2 for r in rs]
                    ax.errorbar(xs, ys, yerr=err, marker="o", capsize=3, label=label)
                else:
                    ax.plot(xs, ys, marker="o", label=label)
            ax.set_xscale("log")
            ax.set_yscale("log")
            ax.set_xlabel(size_label)
            ax.set_ylabel(ylabel)
            ax.set_title(f"{exp}: {ylabel.split(' (')[0]} against input size (log-log)")
            ax.grid(True, which="both", alpha=0.3)
            ax.legend()
            name = f"{exp}_{'time' if metric == 'time_s' else 'ops'}.png"
            fig.tight_layout()
            fig.savefig(os.path.join(out_dir, name), dpi=130)
            plt.close(fig)
            captions.append(f"- `{name}`: {exp}, {ylabel} of each algorithm against input size, log-log axes; "
                            f"error bars are the interquartile range; the legend gives the fitted slope.")
    with open(os.path.join(out_dir, "CAPTIONS.md"), "w", encoding="utf-8") as fh:
        fh.write("# Plot captions\n\n" + "\n".join(captions) + "\n")


def combine(raw_dir, out_path):
    """Merge results/raw/<experiment>.csv into one results.csv (experiment order)."""
    import glob
    import json
    from .run import COLUMNS
    order = {name: i for i, name in enumerate(EXPERIMENTS)}
    files = sorted(glob.glob(os.path.join(raw_dir, "*.csv")),
                   key=lambda f: order.get(os.path.basename(f)[:-4], 99))
    rows, hw = [], []
    for f in files:
        with open(f, newline="", encoding="utf-8") as fh:
            rows += list(csv.DictReader(fh))
        env_file = f[:-4] + ".environment.json"
        if os.path.exists(env_file):
            with open(env_file, encoding="utf-8") as fh:
                e = json.load(fh)
            hw.append(f"| {os.path.basename(f)[:-4]} | {e.get('system')} | {e.get('processor')} | "
                      f"{e.get('cpu_count')} | Python {e.get('python')} | {e.get('time')} |"
                      + (" QUICK (smoke test, not a result) |" if e.get("quick") else " |"))
    with open(out_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in COLUMNS})
    with open(os.path.join(os.path.dirname(out_path), "hardware.md"), "w", encoding="utf-8") as fh:
        fh.write("# Where each experiment ran\n\nTiming: time.perf_counter, single-threaded, one "
                 "discarded warm-up then the median of 5 runs (IQR reported), input building and data "
                 "loading excluded. Memory: tracemalloc peak of one extra run.\n\n"
                 "| experiment | system | processor | CPUs | software | run at | |\n|---|---|---|---|---|---|---|\n"
                 + "\n".join(hw) + "\n")
    return rows


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--results-dir", default=RESULTS_DIR,
                    help="folder with raw/ inside; all outputs are written to this folder")
    args = ap.parse_args(argv)
    out = os.path.abspath(args.results_dir)
    rows = combine(os.path.join(out, "raw"), os.path.join(out, "results.csv"))
    if not rows:
        raise SystemExit(f"no raw results in {os.path.join(out, 'raw')}: run the experiments first")
    fits = analyse(rows)
    write_fits(fits, os.path.join(out, "fits.csv"))
    with open(os.path.join(out, "comparison.md"), "w", encoding="utf-8") as fh:
        fh.write(comparison_table(rows) + "\n")
    plots(rows, fits, os.path.join(out, "plots"))
    for f in fits:
        if "time_slope" in f:
            print(f"{f['experiment']:<18} {f['algorithm']:<20} time slope {f['time_slope']:.2f} "
                  f"[{f['time_ci_low']:.2f}, {f['time_ci_high']:.2f}] R2 {f['time_r2']:.3f}"
                  + (f"  DNF {f['dnf_sizes']}" if f["dnf_sizes"] else ""))
        else:
            print(f"{f['experiment']:<18} {f['algorithm']:<20} {f.get('note', '')}")
    print(f"written: results.csv, fits.csv, comparison.md, hardware.md and plots/ in {out}")


if __name__ == "__main__":
    main()
