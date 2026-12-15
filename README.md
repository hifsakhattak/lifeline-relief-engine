# Lifeline Relief Engine

A decision engine for a disaster-relief command. Every day after a flood, earthquake or cyclone the command has to decide what to load on a truck that is too small, which road to take while roads close in waves, which rescue windows to staff, which alarm to answer first, how to read a noisy radio channel, and where to lay communication cable. Each of those decisions is a classical algorithmic problem. This project solves all six with algorithms written from scratch, runs them together over a simulated seven-day crisis, and measures how they behave as the input grows.

Built as the term project for Design and Analysis of Algorithms at FAST-NUCES Islamabad (fall 2026) by Hifsa Khattak, Khadija Bhatti and Adina Ahmad.

![Seven-day campaign on case 65-48](docs/images/campaign.png)

## Contents

- [What it does](#what-it-does)
- [Results](#results)
- [Getting started](#getting-started)
- [Usage](#usage)
- [The web interface](#the-web-interface)
- [How it works](#how-it-works)
- [Testing](#testing)
- [Experiments](#experiments)
- [Project layout](#project-layout)
- [Limitations](#limitations)
- [Team](#team)

## What it does

The engine has six decision modules. Each one has a primary algorithm with a correctness guarantee and a baseline (a common rule of thumb or a slower exact method), so every result can be compared against something.

| Module | Decision | Problem | Primary | Baseline |
|---|---|---|---|---|
| A | What goes on the truck | 0/1 knapsack | Dynamic programming, O(nW) | Greedy by value per kg |
| B | Which route to drive today | Shortest paths with node penalties, reachability | Dijkstra with a binary heap, O((V+E) log V) | Bellman-Ford; fewest-roads route (BFS) |
| C | Which rescue windows to staff | Interval scheduling and weighted interval scheduling | Earliest-finish greedy; DP with binary search, O(n log n) | Earliest-start greedy; DP with linear scan, O(n²) |
| D | Which alarm to answer first | Priority queue over time | Binary heap, O(n log n) | Linear scan, O(n × backlog) |
| E | Search, compare and compress radio logs | Pattern matching, edit distance, prefix-free coding | KMP; edit-distance DP with edit script; Huffman | Naive search; two-row DP; Shannon-Fano |
| F | Where to lay cable | Minimum spanning tree of the reachable network | Prim with a binary heap | Kruskal with union-find |

A campaign coordinator runs five of these modules (A, B, C, D, F) across seven days. Each day changes the world: a storm slows every road, a food shortage raises the value of food crates, a flood closes every wave of roads, and on the last day the truck is not loaded at all. After every decision the coordinator checks the answer independently (open roads only, weight within capacity, compatible windows, correct alarm order, a spanning cable tree), so a wrong answer cannot pass silently.

The binary heap, merge sort and union-find are our own implementations. No library algorithm is used inside any measured code.

## Results

A few numbers from the runs in [`results/`](results):

- **Routing.** On trap case 65-48 the route with the fewest roads costs 128. Dijkstra finds a four-road route that costs 6.
- **Loading.** On trap case 65-47 the value-per-kg greedy loads a value of 110. The DP loads 200 into the same 40 kg.
- **Alarm queue.** At 32,000 alarms the heap takes 0.62 s and the linear scan 32.6 s, a factor of 52. The fitted growth exponents are 1.12 and 2.03.
- **Pattern search.** On a near-miss radio log, naive search makes 9.9 times more comparisons than KMP and runs 8.6 times slower. On ordinary logs the two are equal.
- **Campaign.** Six seven-day campaigns, from small cases to a 1,200-location network: zero violated checks, and the primary algorithms never did worse than the baselines.

Two results went against the textbook. Bellman-Ford beat Dijkstra on random graphs, because early stopping ended it after 5 to 9 passes and heap operations are expensive in Python. Kruskal beat Prim on time, operation count and memory. Both are explained in the [report](report.pdf). We still recommend Dijkstra for its guarantee on every map, and we recommend Kruskal over Prim.

![Alarm queue: binary heap against linear scan](results/plots/D_queue_time.png)

## Getting started

You need Python 3.10 or newer. The engine itself uses only the standard library; matplotlib is used for the plots and pytest for the tests.

```bash
git clone https://github.com/hifsakhattak/lifeline-relief-engine.git
cd lifeline-relief-engine
python3 -m pip install -r requirements.txt
```

The data is not stored in this repository because it is 342 MB. Download the LIFELINE master dataset (release `master_release_v1`) from [Kaggle](https://www.kaggle.com/datasets/memoshine/lifeline-master-dataset) and put its 20 CSV files in `data/master/`. You can check them against the SHA-256 checksums in [`data/DATASET.md`](data/DATASET.md). The first run builds a small index of the files, which takes about ten seconds; later runs start immediately.

On Windows, use `py` wherever these instructions say `python3`.

## Usage

The program runs from the `src` folder.

```bash
cd src
python3 -m lifeline campaign --case 65-48 --compare
```

This plays the seven days on case 65-48 with the primary algorithms, then again with the baselines, and prints both side by side. Day 1 looks like this:

```
Day 1 - Normal: destination 2, 0 roads closed, 1969 locations reachable
  Route : 0 -> 3 -> 4 -> 5 -> 2  cost 6
  Load  : 303 crates, value 19117, weight 2105/2105
  Windows: 29 of 939 available staffed, value 2223
  Alarms: 2140 released (first [2, 3, 4, 8, 9]), max backlog 544, mean wait 264.24 ticks (priority 9-10: 0.07)
  Cable : 1968 roads, total 72629, linking 1969 locations
  [OK] route uses open roads, HQ to destination, cost re-added
  [OK] load weight <= capacity, value re-added
  [OK] windows compatible and available
  [OK] alarms: one per tick, most urgent present
  [OK] cable links every reachable location
```

Other commands:

| Command | What it does |
|---|---|
| `python3 -m lifeline scenario` | The deliberately difficult scenario: two trap cases and a corridor that gets cut off |
| `python3 -m lifeline solve --module A --case 65-47` | One module (A to F) on one case, primary and baseline |
| `python3 -m lifeline campaigns` | The campaign on all six documented cases, written to `results/campaign` |
| `python3 -m lifeline sample --tier L --n 3` | The group's sample of a tier (seed 65) |
| `python3 -m lifeline.ui` | The web interface |
| `python3 -m lifeline.experiments.run --list` | The ten experiments and their sizes |
| `python3 -m lifeline.experiments.analyze` | Rebuild `results.csv`, the fits and the plots from the raw measurements |

If the destination is cut off, the engine says so and skips the trip instead of returning a route that does not exist. Invalid input (a crate with zero weight, a road to a missing location, a window that ends before it starts) is rejected with a message naming the module and the reason.

## The web interface

```bash
cd src
python3 -m lifeline.ui
```

This starts a small local server at http://127.0.0.1:8765 and opens it in the browser. It runs only on your machine. The page calls the same Python functions as the command line through a JSON API; the browser only draws the results.

From the page you can load any case, run each module next to its baseline, replay the seven-day campaign one day at a time, and browse the experiment fits and plots. Module B draws the route on a map: the cheapest route in blue with a truck moving along it, the fewest-roads route dashed in orange, and closed roads in red. The dataset has no coordinates, so the map uses a force-directed layout with a fixed seed.

![Route planning on case 65-48](docs/images/route-map.png)

![Experiment fits in the dark theme](docs/images/experiments-dark.png)

## How it works

```
master dataset (20 CSV files)
        |
   data.py            indexes each file by byte offset, loads one case at a time
        |
   validation.py      rejects malformed input before any module sees it
        |
   modules/           inventory (A), routes (B), scheduling (C), alarms (D), radio (E), cable (F)
        |             all built on structures.py: binary heap, merge sort, union-find
        |
   campaign.py        seven days, five modules, every decision re-checked
   experiments/       timing, memory and growth fits
   ui/                local web interface
```

Some details worth knowing:

- **The loader** never reads a whole file per case. It scans each CSV once, records the byte range of every case's rows, caches that index, and then seeks straight to the case it needs.
- **Costs are directed.** Driving from u to v costs the road's minutes plus the risk penalty of v, the place you arrive at, so the two directions of one road can cost different amounts.
- **Ties are broken by id everywhere**, so every run produces exactly the same output.
- **Ratios are compared exactly** by cross-multiplication, never as floating-point numbers.
- **Infeasible is not invalid.** "No route", "nothing fits" and "no alarm waiting" are normal results; only malformed input raises an error.

[`docs/course-submission.md`](docs/course-submission.md) has the full problem definitions, the operation counted by each experiment, the design decisions, and the recommendation for each module.

## Testing

```bash
python3 -m pytest -q tests      # from the repository root: 281 passed
```

The suite checks each algorithm against a slow but obviously correct reference on small random inputs (brute-force knapsack and scheduling, Floyd-Warshall, a recursive edit distance, a brute-force spanning tree), against the optima published in the dataset for the small cases, against malformed input, on the trap cases, and end to end through the campaign and the web interface. The reference implementations live separately in `tests/reference.py`.

To check that the tests actually catch mistakes, `tests/fault_injection/run_faults.py` plants five realistic bugs one at a time and runs the suite against each:

| Planted bug | Module | Tests that fail |
|---|---|---|
| Knapsack loop stops one cell early, so an exact fit is lost | A | 13 |
| Alarms with equal urgency released in the wrong order | D | 38 |
| A window that finishes before it starts is accepted | C | 3 |
| KMP restarts after a match, so overlapping matches are lost | E | 6 |
| The penalty is charged for the location you leave, not the one you reach | B | 28 |

All five are caught.

## Experiments

Each module was measured at six input sizes, each double the previous, with the primary algorithm and its baseline on identical inputs. Every (algorithm, size) pair runs in its own process. After one discarded warm-up, the median of five timed runs is recorded along with its interquartile range, and one more run under `tracemalloc` gives the peak memory. Growth is estimated with a least-squares fit on log-log axes, reported with a 95% confidence interval, R², and the error of predicting the largest size from the other five.

| Experiment | Largest input | Primary slope | Baseline slope | Time at largest size (primary / baseline) |
|---|---|---|---|---|
| Knapsack | 1,600 crates | 2.17 | 1.18 | 0.69 s / 0.0035 s |
| Routes | 16,000 locations | 1.15 | 1.22 | 0.053 s / 0.038 s |
| Window count | 8,000 windows | 1.13 | 1.17 | 0.012 s / 0.013 s |
| Window value | 8,000 windows | 1.20 | 1.52 | 0.021 s / 0.164 s |
| Alarm queue | 32,000 alarms | 1.12 | 2.03 | 0.62 s / 32.6 s |
| Pattern search | 320,000 symbols | 0.94 | 0.94 | 0.082 s / 0.090 s |
| Near-miss search | 64,000 symbols | 0.98 | 0.98 | 0.033 s / 0.281 s |
| Edit distance | 2,048 symbols | 2.13 | 2.02 | 2.08 s / 2.08 s (150.7 MB / 0.16 MB) |
| Coding | 320,000 symbols | 0.95 | 0.92 | 0.064 s / 0.054 s |
| Cable | 16,000 locations | 1.14 | 1.09 | 0.116 s / 0.082 s |

Before each round of experiments, the member running it committed numerical predictions to [`prediction_log.md`](prediction_log.md), then recorded afterwards what matched, what missed and why. Measurements from three different laptops are compared only within an experiment; see [`results/hardware.md`](results/hardware.md).

## Project layout

```
src/lifeline/
  data.py              dataset loader and index
  validation.py        input checks
  structures.py        binary heap, merge sort, union-find, operation counters
  modules/             the six decision modules
  campaign.py          seven-day campaign coordinator
  __main__.py          command-line interface
  experiments/         input generation, timing, analysis and plots
  ui/                  local web interface (server, JSON API, page)
tests/                 281 tests, reference implementations, fault injection
results/               results.csv, growth fits, comparison tables, plots, campaign outputs
data/                  dataset version and checksums; the first-phase case generator and validator
docs/                  full design notes from the course submission, screenshots
report.pdf             final report
prediction_log.md      predictions written before each experiment
```

In the first phase of the course each group generated 50 disaster cases for a shared dataset. Our generator and validator are in [`data/iteration1`](data/iteration1): the generator builds every case from a fixed seed and plants a known optimum in the small ones, and the validator recomputes each claim with a different method.

## Limitations

- Everything is pure Python, so absolute times are far slower than compiled code. The experiments are about growth and relative speed, not raw performance.
- The knapsack DP needs memory proportional to the number of crates times the capacity. With much finer weight units it would become the bottleneck first.
- The road networks for the routing and cable experiments are synthetic random graphs, because cases cannot be joined into one connected network. Real maps with long corridors could change which algorithm is faster, though not which is correct.
- The campaign uses five of the six modules. Radio-log analysis (E) runs on its own.
- The map in the interface uses a force layout, not real geography.

## Team

| Member | Main work |
|---|---|
| Hifsa Khattak | Route planning (B), cable layout (F), validation layer, campaign coordinator and command line, experiment harness, web interface |
| Khadija Bhatti | Data structures, data loader, alarm queue (D), radio logs (E), combining results and plots |
| Adina Ahmad | Truck loading (A), rescue scheduling (C) and their reference tests, the recommendation |

Every member ran their own experiments and committed their own work, which the commit history shows. The full work division is in the [report](report.pdf).

The LIFELINE problem setting and the master dataset were provided by the course.
