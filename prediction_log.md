# Prediction log - Group 65

Rules (Section 7.3): before each experiment round, the member who runs it writes an
entry here and **commits it before running anything**. After the run, the same member
adds what was right, what was wrong and why, and commits again. The log is judged on
honesty and reasoning, not on being right.

How to write a prediction:
* Use the complexity of each algorithm (README section 4) and how the input size grows
  in the experiment (`python -m lifeline.experiments.run --list` shows the sizes).
* Give numbers with a tolerance, e.g. "the fitted time slope of X will be 2.0 +/- 0.3",
  "X will be about 30 times faster than Y at the largest size (between 10 and 100 times)",
  "Y will DNF from size N on".
* Say why, in your own words.

Each member writes in **their own section** below (so that three people editing this
file at the same time never clash in git). Copy the template into your section.

---

## Template (copy into your section for each round)

### Round N - <experiment(s)> - <member name>
**Written:** YYYY-MM-DD HH:MM, before running.

| Experiment | Expected winner | Numerical prediction (with tolerance) |
|---|---|---|
| | | |

**Reasoning:**

**After the run (YYYY-MM-DD HH:MM):**
- What we got right:
- What we got wrong, and why:
- Clashes between theory and measurement (if any), and what we chose:

---

## Adina Ahmad - modules A and C (experiments A_knapsack, C_count, C_value)

(no rounds yet)

---
## Hifsa Khattak - modules B and F (experiments B_routes, F_cable)


### Round 1 - B_routes, F_cable - Hifsa Khattak
**Written:** 2026-11-26 02:00, before running.

| Experiment | Expected winner | Numerical prediction (with tolerance) |
|---|---|---|
| B_routes | <Dijkstra or Bellman-Ford> | <e.g. Dijkstra slope X +/- Y; Bellman-Ford slope X +/- Y; winner about N times faster at V=16000 (between A and B); DNF: yes/no> |
| F_cable | <Prim or Kruskal> | <slopes of both, how far apart at V=16000, DNF yes/no> |

**Reasoning:**
<In your own words: the complexity of each algorithm, what happens when V doubles,
why one should win, and anything about Python that might change the picture.>

**After the run (2026-11-26 02:15):**
- **Note on this round:** by mistake the Round 1 entry above was committed with the
  template placeholders still in it (commit 4f7aabc), so no numerical prediction was
  recorded before the run. We leave it unchanged rather than fill it in afterwards.
  Below we only compare the results with what the theory in README section 4 says.
- What matched the theory: both B algorithms and both F algorithms grew close to
  linearly with V (from the terminal medians, V x32 gave time x58 for Dijkstra, x75 for
  Bellman-Ford, x56 for Prim, x46 for Kruskal, i.e. rough slopes of 1.1 to 1.25, as
  expected for V log V work with E = 2.5V). No run came near the 5-minute limit.
- What goes against the textbook picture, and why:
  * Bellman-Ford was faster than Dijkstra at every size (0.037 s vs 0.058 s at
    V = 16000). Its worst case is O(VE), but our version stops after the first pass
    that changes nothing. On these random networks the cheapest routes use few roads,
    so only a few passes are needed, and each pass is a simple loop over the road list,
    while every Dijkstra step pays for Python heap push/pop calls and comparisons.
  * Kruskal was about 1.4 times faster than Prim (0.082 s vs 0.117 s at V = 16000).
    Both are about V log V here; Kruskal sorts the roads once and union-find is almost
    free, while Prim pushes many roads into the heap, including stale entries that are
    popped and skipped later.
- Clash between theory and measurement, and what we chose: on these inputs the
  baselines win on time. We still keep Dijkstra and Prim as primary for the campaign:
  Bellman-Ford's speed depends on the network needing few passes (a long chain of
  roads would need up to V passes, i.e. V x E work), while Dijkstra's O((V+E) log V)
  holds for every network. The fitted slopes and confidence intervals will be added
  once results.csv is combined (Step 26).

---

## Khadija Bhatti - modules D and E (experiments D_queue, E_search, E_search_nearmiss, E_edit, E_code)

(no rounds yet)
