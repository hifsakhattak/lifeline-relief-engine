# Course submission notes

This is the README submitted with the project for Design and Analysis of Algorithms (Project Phase II, November 2026). It keeps the full problem definitions, the operation counted by each experiment, the design decisions and the recommendation for each module. Section numbers refer to the course's project statement. Paths are relative to the repository root.


Hifsa Khattak (24I-2511), Khadija Bhatti (24I-2606), Adina Ahmad (24I-2594), section DS-A.
Repository: https://github.com/hifsakhattak/lifeline-relief-engine. Iteration 1 files are in `data/iteration1/` and `proposal/`.
Final report: `report.pdf`.

The engine implements decision modules **A, B, C, D, E and F** and the seven-day campaign
on the LIFELINE master dataset. All core algorithms are written from first principles
(our own binary heap, merge sort, union-find, KMP, dynamic programs).

## 1. Setup

* Python 3.10 or newer (tested on 3.10 to 3.15).
* Install the dependencies (only for plots and tests; the engine itself uses the standard library):

  ```
  py -m pip install -r requirements.txt          (Windows)
  python3 -m pip install -r requirements.txt     (macOS / Linux)
  ```

* The master dataset is **not** in the repository (342 MB). Download `master_release_v1`
  from Kaggle (memoshine/lifeline-master-dataset), unzip it and put the CSV files in
  `data/master/` (or pass `--data DIR`, or set the environment variable `LIFELINE_DATA`).
  Version and SHA-256 checksums: `data/DATASET.md`. The first run builds a small index
  (`data/master/.lifeline_index.json`, about 10 seconds).

All commands below are run from the repository root. On Windows use `py` instead of
`python3`. The package lives in `src/`, so either `cd src` first or set `PYTHONPATH=src`.

## 2. Run commands

| What | Command |
|---|---|
| **The project (campaign on the documented cases)** | `cd src` then `python3 -m lifeline campaigns` |
| Campaign on one case, with the baseline comparison | `python3 -m lifeline campaign --case 65-48 --compare` |
| The deliberately difficult scenario | `python3 -m lifeline scenario` |
| One module on one case | `python3 -m lifeline solve --module A --case 65-47` |
| The group's sample of a tier (seed 65) | `python3 -m lifeline sample --tier L --n 3` |
| All tests | `python3 -m pytest tests` (from the repository root) |
| Fault-injection tests | `python3 tests/fault_injection/run_faults.py` |
| List the experiments | `python3 -m lifeline.experiments.run --list` |
| Run one experiment | `python3 -m lifeline.experiments.run --experiment A_knapsack` |
| Combine results, fits, plots | `python3 -m lifeline.experiments.analyze` |
| **Interface (bonus, Section 11)** | `cd src` then `python3 -m lifeline.ui` and open http://127.0.0.1:8765 (`--port 8766` if busy) |

Seeds: the only randomness is the synthetic networks of experiments B and F, seeded with
the group seed 65 (`random.Random("LIFELINE-net|65|V")`). Samples use positions
65 mod 7 = 2, 9, 16, ... of each tier in master order (Section 4.3).

## 3. Code structure

| Folder / file | Role |
|---|---|
| `src/lifeline/data.py` | **Data loader**: indexed reading of the master CSVs, one case at a time; samples |
| `src/lifeline/validation.py` | **Validation layer**: every module checks its input and raises `InvalidInput` |
| `src/lifeline/structures.py` | Binary heap, merge sort, union-find, operation counters |
| `src/lifeline/modules/` | **Decision modules**: `inventory` (A), `routes` (B), `scheduling` (C), `alarms` (D), `radio` (E), `cable` (F) |
| `src/lifeline/campaign.py`, `__main__.py` | **Campaign coordinator** and command-line interface |
| `src/lifeline/ui/` | **Interface (bonus)**: local web server (standard library only) and one page: case loader, modules A-F side by side with their baselines, route map, seven-day campaign, experiment fits and plots |
| `src/lifeline/experiments/` | Experiment inputs (samples, pools, synthetic graphs), measurement, analysis, plots |
| `tests/` | Unit, integration, reference, malformed-input, trap and fault-injection tests |
| `results/` | `results.csv`, `fits.csv`, `comparison.md`, `hardware.md`, plots, campaign outputs, fault-injection output |
| `prediction_log.md` | Predictions written and committed before every experiment round |

## 4. Problem definitions

Notation as in Section 4.4: n elements, m pattern length or events, V locations, E roads,
W capacity. The step u -> v costs minutes(u, v) + penalty(v). Ratios are compared exactly by
cross-multiplication. Every ordering breaks ties by id ascending.

| Module | Input | Output and objective | Primary (time) | Baseline (time) |
|---|---|---|---|---|
| **A** Relief inventory | n crates (weight, value after the day's multipliers), capacity W | a set of crates, total weight <= W, maximum total value | DP over capacity, O(nW) | greedy by value/weight, O(n log n) |
| **B** Route planning | V, E, source HQ, today's blocked roads | cheapest route and cost, or no route; reachable set; fewest-roads route | Dijkstra with binary heap, O((V+E) log V); BFS O(V+E) | Bellman-Ford, O(VE); fewest-roads route as rule of thumb |
| **C** Rescue scheduling | n windows [start, finish), value | (a) most compatible windows; (b) most total value (touching = compatible) | (a) earliest-finish greedy O(n log n); (b) weighted DP + binary search O(n log n) | (a) earliest-start greedy; (b) DP with linear scan O(n^2), highest-value greedy |
| **D** Emergency queue | n alarms (tick, priority) | release order, one per tick, most urgent present first | binary heap, O(n log n) | linear scan of pending alarms, O(n * pending) |
| **E** Radio logs | log of n symbols, phrase of m; reports a, b | all start positions (overlaps); edit distance + script; minimum prefix-free code | KMP O(n+m); full DP + traceback O(\|a\|\|b\|); Huffman O(n + s log s) | naive O(nm); two-row DP (distance only); Shannon-Fano |
| **F** Network planning | V, E, cable cost, today's blocked roads | roads linking every location reachable from the HQ, minimum total cable | Prim from the HQ with binary heap, O(E log V) | Kruskal with merge sort and union-find, O(E log E) |

Infeasible situations are reported, never hidden: an unreachable destination gives
"no route" and the trip is skipped; crates heavier than the remaining capacity are not
loaded; an empty queue releases nothing; invalid input raises `InvalidInput` with the
module and the reason.

## 5. Operation counts (Section 7.3)

The `ops` column of `results.csv` holds one count per family; the `note` column holds all
counters of the run. Preprocessing is counted separately (KMP table, sorting).

| Experiment | Family | What `ops` counts |
|---|---|---|
| A_knapsack | Selection and tabulation | DP: table cells computed. Greedy: items examined + sort key comparisons |
| B_routes | Map exploration | Dijkstra: edges examined. Bellman-Ford: relaxations attempted (edges examined per pass) |
| C_count, C_value | Ordering + tabulation | sort key comparisons + binary/linear search steps + DP table cells (+ windows examined) |
| D_queue | Queues | key comparisons (heap sift comparisons, or scan comparisons) |
| E_search, E_search_nearmiss | String matching | character comparisons (KMP table entries and its own comparisons in the note) |
| E_edit | Tabulation | table cells computed |
| E_code | Ordering / queues | symbols counted + heap or sort key comparisons (+ Shannon-Fano split evaluations) |
| F_cable | Cable layout | edges examined + heap / sort key comparisons + union-find find steps |

Element moves (a swap counts as 2), heap pushes and pops, unions and nodes visited are in the note.

## 6. Choices of the proposal: retained or changed

| Proposal choice | Status | Reason |
|---|---|---|
| Modules A to I | **Changed: A to F implemented**; G, H, I dropped | One week for Iteration 2; the statement requires at least four modules. A-D are the modules the campaign needs every day, E and F give each member two modules |
| A: DP primary, ratio greedy baseline | Retained | Exhaustive search kept as the tier-S reference test only |
| B: Dijkstra (heap) + BFS, Bellman-Ford baseline | Retained | Our own heap instead of a library one (first principles) |
| C: earliest-finish greedy; weighted DP + binary search; value greedy | Retained, **baseline added** | Earliest-start greedy added as a baseline for (a) that scales; exhaustive search kept as the tier-S reference test; the O(n^2) DP (a proposal candidate) added as exact baseline for (b) |
| D: heap vs linear scan | Retained | |
| E: KMP vs naive; edit DP with traceback; Huffman vs Shannon-Fano | Retained, **baseline added** | The proposal named no baseline for the edit distance: the two-row DP (distance only, O(\|b\|) memory) is used; Hirschberg not implemented |
| F: Prim vs Kruskal | Retained | |

Other documented decisions: a pooled crate instance gets capacity floor(0.4 x total weight)
(the master data defines capacity per case only); "wave i" is the i-th wave in wave_no order,
so cases that number waves from 0 or from 1 behave the same; synthetic networks have
E = 2.5 V and cable costs uniform 1..100 (not defined in Section 4.3).

## 7. Experiments (Section 7.3)

Each module is measured on six sizes, each double the previous, primary against
baseline on identical inputs. Inputs come from the master dataset (samples and pools of
consecutive cases, Section 4.3) or from synthetic connected graphs for B and F. One
discarded warm-up, then the median of 5 runs with the interquartile range,
single-threaded, input building excluded; memory is the tracemalloc peak of one extra run.
A run over 5 minutes is DNF (`run.py`), and `analyze.py` predicts the missing points from
the fit. Growth: least-squares fit on log-log axes with the slope, its 95% confidence
interval, R^2 and the relative error of predicting the largest size from the others.
Where each experiment ran: `results/hardware.md`.

## 8. Recommendation for the lead designer (Section 7.5)

Evidence: `results/raw/*.csv` (one file per experiment, with the machine in the matching
`.environment.json`), the prediction log, and the tests. Times are medians of 5 runs.

| Module | We would ship | Evidence (our measurements) | Assumption it depends on | When it would be wrong, and the measurement that would show it |
|---|---|---|---|---|
| **A** Inventory | Knapsack DP | Always exact; 0.69 s and 11.3 MB at n = 1600 crates (W = 6,780). The ratio greedy was 200x faster and within 0.015 % here, but on our trap case 65-47 it loads 110 instead of 200 (`tests/test_dataset.py`) | n x W stays moderate: work and memory grow with n x W (measured slope 2.05) | If weights were recorded in finer units (e.g. grams), W and the table grow 1000x: time and memory of `knapsack_dp` against W would show it; then use the greedy for very large days |
| **B** Routes | Dijkstra (own heap) | Correct on every test (equal to Bellman-Ford and Floyd); 0.053 s at V = 16000. Bellman-Ford was faster here (0.038 s) only because it stopped after 9 passes | Costs are never negative (minutes + penalty >= 0, enforced by validation) | Bellman-Ford's advantage disappears on long chains of roads (up to V passes, V x E work): the `passes` count in `B_routes.csv` on such maps would show it. Dijkstra would be wrong only if negative costs were allowed |
| **C** Scheduling | Earliest-finish greedy (count) and binary-search DP (value) | Earliest finish found 465 windows at n = 8000, earliest start only 185, in the same time. The DP gave the optimum (29,536) and was the fastest value method (0.021 s vs 0.025 s greedy, 0.164 s linear scan); the value greedy got only 60-73 % | Windows are known for the whole day in advance | If windows arrived during the day (online), neither applies as is; the linear-scan steps in `C_value.csv` (27x binary search at n = 8000) show how overlap density drives the cost |
| **F** Cable | Kruskal (merge sort + union-find) | Same total cable as Prim at every size; 1.4x faster (0.082 s vs 0.116 s at V = 16000), 1.85x fewer operations, less memory (7.3 MB vs 10.1 MB). The campaign still runs Prim, chosen before these measurements | Most locations are reachable, so building the reachable set first costs little | On days when blocked roads cut the network into small pieces, Prim only touches the HQ's piece while Kruskal still scans all roads: compare both on campaign days with many closures |
| **D** Queue | Binary heap (own) | 0.62 s vs 32.6 s for the linear scan at 32,000 alarms (52x faster); 914,667 vs 172,480,802 comparisons; fitted slopes 1.12 vs 2.03 (`D_queue`) | Alarms arrive faster than one per tick on busy days, so a backlog builds up (peak 11,246 waiting alarms here) | On quiet days with only a few waiting alarms the simple scan is just as fast: the `max_backlog` value in `D_queue.csv` shows it; below a few dozen waiting alarms the choice no longer matters |
| **E** Radio logs | KMP for search, full DP with edit script for reports, Huffman for the compact code | Ordinary logs: KMP and naive equal (0.082 s vs 0.090 s at 320,000 symbols); near-miss case 65-49: KMP 8.6x faster (0.033 s vs 0.281 s, 125,444 vs 1,237,687 comparisons, `E_search_nearmiss`). Edit: both 2.08 s at 2,048 symbols, but 150.7 MB vs 0.16 MB (`E_edit`). Huffman 1,535,449 bits vs Shannon-Fano 1,537,193 at 320,000 symbols (`E_code`) | Reports stay a few thousand symbols long; phrases are short compared with the log | Much longer reports: the full table needs about 36 bytes per cell, so 20,000-symbol reports would need about 14 GB. `mem_bytes` in `E_edit.csv` (4x per doubling) shows it coming; then use the two-row version (distance only) |

**The three failure modes of the whole engine that worry us most (ranked):**
1. **Knapsack cost on heavy days.** Module A is the only part whose work grows with the
   capacity value itself (n x W), not just the number of items. A large capacity or a
   finer weight unit would make the daily load slow and memory-hungry long before any
   other module struggles.
2. **Blocked roads that cut off destinations.** When the day's closures disconnect the HQ
   from a destination (case 65-04, days 6 and 7), the engine correctly reports "no route"
   and skips the trip, but relief does not arrive. The engine detects this; it cannot fix
   it.
3. **Our test inputs may not look like real operations.** The B and F results come from
   synthetic random networks (E = 2.5V) and pooled master cases; the measured advantage
   of Bellman-Ford and Kruskal depends on that structure. Real maps with long corridors or
   much denser days could change which algorithm is faster, though not which is correct.

## 9. Known limitations

* Pure Python: absolute times are much slower than compiled code; comparisons between
  algorithms on the same machine are what the experiments are for.
* Module A keeps one byte per (crate, capacity) to rebuild the chosen set: memory O(nW).
* The full "most urgent alarm present" check in the campaign is O(n^2) and only runs for
  up to 1,500 alarms; larger days use a structural check (one per tick, never before arrival).
* Memory is measured with tracemalloc (Python allocations only).
* The campaign uses modules A, B, C, D and F; module E is evaluated on its own.
* Modules G, H and I of the proposal are not implemented.
* The interface runs on this computer only (127.0.0.1). Its route map draws the two routes and their
  neighbourhood with a force layout: the dataset has no coordinates, so positions are not geography.
