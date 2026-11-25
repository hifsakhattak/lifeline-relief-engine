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

**After the run (YYYY-MM-DD HH:MM):**
- What we got right:
- What we got wrong, and why:
- Clashes between theory and measurement (if any), and what we chose:

---

## Khadija Bhatti - modules D and E (experiments D_queue, E_search, E_search_nearmiss, E_edit, E_code)

(no rounds yet)
