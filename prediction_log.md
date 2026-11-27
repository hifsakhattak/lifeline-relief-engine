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

### Round 1 - A_knapsack, C_count, C_value - Adina Ahmad
**Written:** 2026-11-26 22:53, before running. The estimates below were worked out with
the help of an AI assistant (Claude) from the complexity analysis and the input sizes
(crates, capacity, windows); no experiment had been run.

| Experiment | Expected winner (time) | Numerical prediction (with tolerance) |
|---|---|---|
| A_knapsack | greedy_ratio | DP table cells at n = 1600: about 10.8 million (exact formula below), ops and time slope 2.0 +/- 0.15; greedy time slope 1.1 +/- 0.2; greedy 300 to 3,000 times faster at n = 1600; greedy value within 3 % of the DP optimum; DP memory about 11 MB at n = 1600; no DNF |
| C_count | about equal | both slopes 1.1 +/- 0.2, times within a factor of 1.3; earliest-finish count is the optimum, earliest-start gives 50 % to 90 % of it |
| C_value | dp_binary_search | all three slopes 1.1 +/- 0.25 (not 2 for the linear scan, see reasoning); linear scan does 2 to 6 times more search steps than binary search at n = 8000; highest-value greedy gets 75 % to 95 % of the DP value; no DNF |

**Reasoning:**
A: the pool of n crates has capacity W = 40 % of the total weight. The crates weigh about
10.6 kg on average, so W grows in step with n (W = 186 at n = 50, 6,780 at n = 1600).
The DP fills W - w + 1 cells for each crate, i.e. about n x (W + 1) - (total weight)
= 1600 x 6781 - about 17,000 = about 10.8 million cells at n = 1600. Since W grows
like n, the work grows like n^2: doubling n quadruples it (slope 2). In Python each cell
costs roughly 70 to 150 ns, so about 1 to 2 s per run at n = 1600, far from 5 minutes.
The DP keeps one byte per (crate, capacity) to rebuild the load, about 1600 x 6781 bytes
= 11 MB. The greedy only sorts the crates by value per kg, O(n log n), so it is
hundreds to thousands of times faster. With many small crates the greedy usually fills
the truck almost completely, so it loses only a little value.
C_count: both greedies sort the windows (merge sort, O(n log n)) and then scan them
once, so their times are almost the same. Earliest finish is provably optimal;
earliest start can pick a long window that blocks several short ones, so it gets fewer.
C_value: the binary-search DP is O(n log n). The linear-scan DP is O(n^2) in the worst
case, but it only walks back over the windows that end after the current one starts.
Pooled cases are shifted by 1440 minutes each, and a window lasts about 4 hours, so the
walk never leaves the current day: the steps per window stay roughly constant (tens),
and its slope should be close to 1, not 2. It still does several times more steps than
the about log2(n) = 13 steps of binary search. The highest-value greedy is not optimal
because one valuable long window can block several smaller ones.

**After the run (2026-11-26 23:00):** (run commit d376ed8)
- What we got right:
  * A: the DP filled exactly 10,832,650 table cells at n = 1600 (predicted about 10.8
    million from n x (W + 1) - total weight); ops slope 2.05 (predicted 2.0 +/- 0.15),
    because W grows with n. Memory 11.3 MB (predicted about 11 MB). Greedy slope about
    1.18 (predicted 1.1 +/- 0.2). The greedy value was within 0.015 % of the optimum
    (61,248 vs 61,257 at n = 1600; equal at n = 50 and 100). No DNF.
  * C_count: both greedies had slopes of about 1.12 and 1.17 and almost equal times
    (0.0121 s vs 0.0128 s at n = 8000), since both are one merge sort plus one scan.
  * C_value: binary-search DP and value greedy grew with slopes of about 1.19 and 1.20.
- What we got wrong, and why:
  * The DP was faster than we expected: about 64 ns per cell, 0.69 s at n = 1600, not
    1 to 2 s, so the greedy was "only" 200 times faster (predicted 300 to 3,000). Its
    time slope (about 2.17) is a little above 2: the cost per cell rose from about 42 ns
    at n = 50 to 64 ns at n = 1600, as the arrays stop fitting in the processor's fast
    cache. The n = 1600 time also has a large spread (IQR 0.26 s) because the laptop
    was not completely idle.
  * Earliest-start was much worse than we guessed: only 32 % to 51 % of the optimal
    count (185 vs 465 at n = 8000), not 50 % to 90 %. Windows last about 4 hours, so the
    earliest-starting window is often a long one that blocks several short ones.
  * The linear-scan DP did not stay close to slope 1: its slope was about 1.57, and
    about 2.4 between n = 2000 and 8000; at n = 8000 it took 2,497,121 search steps,
    27 times the binary search's 92,552 (we said 2 to 6 times). Steps per window were
    about 30 to 40 up to n = 2000, then 82 at n = 4000 and 312 at n = 8000. Our
    assumption that the walk stays within one day was right, but the larger pools take
    in later cases that have far more windows per day, so the backward walk inside one
    day gets much longer. Its real cost depends on how many windows overlap, which is
    why the worst case is O(n^2).
  * The highest-value greedy got only 60 % to 73 % of the DP value (20,112 vs 29,536 at
    n = 8000), less than our 75 % to 95 %: with many long, overlapping windows, taking
    the most valuable first blocks many others.
- Clashes between theory and measurement, and what we chose:
  * A: theory says the ratio greedy is not optimal, and on these pooled crates it was
    almost optimal and 200 times faster. We still keep the DP as primary: it is always
    exact, 0.69 s is acceptable for a day's load, and our trap case 65-47 shows the
    greedy can lose badly (load 110 instead of 200; tests/test_dataset.py).
  * C: the binary-search DP was exact and also the fastest of the three value methods
    at n = 8000 (0.021 s vs 0.025 s greedy, 0.164 s linear scan), and earliest-finish
    found 2.5 times more windows than earliest-start in the same time, so both primary
    choices are confirmed.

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


### Round 2 - B_routes, F_cable (operation counts and memory) - Hifsa Khattak
**Written:** 2026-11-26 02:32, before the rerun. I have seen the run times of the first
run in the terminal, but not its CSV files (operation counts, memory, passes), and I
predict only those here, not times. The estimates below were worked out with the help
of an AI assistant (Claude) from the complexity analysis and those run times.

| Experiment | What | Numerical prediction (with tolerance) |
|---|---|---|
| B_routes | Dijkstra ops (edges examined) at V = 16000 | exactly 80,000; ops slope exactly 1.0 |
| B_routes | Bellman-Ford passes at V = 16000 | 7 (between 4 and 15) |
| B_routes | Bellman-Ford ops at V = 16000 | about passes x 80,000; ops slope 1.15 +/- 0.15 |
| F_cable | Kruskal: share of roads examined before the tree is complete | 98 % (between 90 % and 100 %) |
| F_cable | Fewer ops at V = 16000 | Kruskal, by a factor of 1.4 (between 1.1 and 2.0) |
| B and F | More peak memory | B: Dijkstra ; F: Prim |

**Reasoning:**
At V = 16000 there are E = 40,000 roads, and each road appears twice in the adjacency
lists (once from each end), so there are 80,000 entries. The network is connected (it
is built on a spanning tree), so Dijkstra visits every location exactly once and looks
at each of its entries once: exactly 2E = 80,000 edges examined, and since E = 2.5V at
every size, the count doubles exactly when V doubles (slope 1.0).
Bellman-Ford looks at the entries of every reached location in every pass, so its count
is about passes x 80,000. One pass is a plain Python loop over 80,000 entries, roughly
5 ms on this laptop, and the whole run took 0.037 s at V = 16000, which points to about
7 passes. That fits the theory: with about 5 roads per location, the longest cheapest
route has only a handful of roads, and passes grow roughly like log V, so the ops slope
is only a little above 1.
Prim examines all 80,000 entries, pushes about one heap entry per road (about 40,000),
and every pop costs about 2 x log2(heap size), around 25 comparisons: roughly 1.1
million in total. Kruskal's merge sort costs about E x log2 E, roughly 560,000
comparisons, plus about 2 find steps per road examined. Kruskal can only stop when the
last location joins the tree; some locations have just one road, and one of those roads
is almost surely among the most expensive, so nearly all roads (about 98 %) are
examined. Even so, Kruskal should total about 800,000, so Prim does about 1.4 times
more.
Memory: Dijkstra keeps a heap of waiting locations plus dist/parent/done lists, while
Bellman-Ford only keeps dist/parent, so Dijkstra uses more. Prim's heap holds many
road tuples at once, while Kruskal only keeps lists of references for the merge sort
plus the small union-find arrays, so Prim uses more.

**After the rerun (2026-11-26 02:34):** (rerun commit 623d11d)
- What we got right:
  * Dijkstra examined exactly 80,000 entries at V = 16000, and exactly 2E at every
    size (2,500 / 5,000 / ... / 80,000): ops slope exactly 1.0, as predicted.
  * Bellman-Ford needed 9 passes at V = 16000 (predicted 7, range 4 to 15); passes
    grew only slowly, 5 -> 6 -> 7 -> 7 -> 8 -> 9, so its ops grew 12,500 -> 720,000
    over a 32x size increase, a slope of about 1.17 (predicted 1.15 +/- 0.15).
  * Kruskal examined 39,962 of 40,000 roads (99.9 %, predicted 98 %, range 90-100 %):
    the tree is only complete when the last location joins, and that one needs an
    expensive road.
  * Kruskal did fewer operations than Prim, and Dijkstra and Prim used more peak memory
    than their baselines (Dijkstra 1.59 MB vs 0.51 MB; Prim 10.1 MB vs 7.3 MB).
- What we got wrong, and why:
  * Bellman-Ford ops were exactly passes x 80,000, not "a little less". Our networks
    link every location to a smaller-numbered one, and Bellman-Ford visits locations
    in number order, so the very first pass already reaches every location.
  * The gap between Prim and Kruskal was 1.85x (1,267,987 vs 684,856), larger than our
    1.4x: Prim pushed exactly one heap entry per road (40,000) and each push and pop
    cost about 30 heap comparisons in total, not 25, because the lazy heap keeps
    stale entries and stays large. Kruskal's sort (573,367 comparisons) and find steps
    (about 1.8 per road) were close to our estimate.
  * Kruskal's memory was not small: it builds the full adjacency lists for the BFS
    that finds the reachable locations, so it used 7.3 MB, only 1.4x less than Prim.
  * Bellman-Ford needed more passes than we guessed from the run time: one pass is
    faster than our 5 ms estimate (about 4 ms), so 0.038 s holds 9 passes.

---

## Khadija Bhatti - modules D and E (experiments D_queue, E_search, E_search_nearmiss, E_edit, E_code)

### Round 1 - D_queue, E_search, E_search_nearmiss, E_edit, E_code - Khadija Bhatti
**Written:** 2026-11-27 10:55, before running. The estimates below were worked out with
the help of an AI assistant (Claude) from the complexity analysis and the input data
(arrival rate of the alarms, symbol frequencies of the log, the near-miss pattern,
report lengths); no D or E experiment had been run.

| Experiment | Expected winner (time) | Numerical prediction (with tolerance) |
|---|---|---|
| D_queue | binary_heap | max backlog about 11,200 at n = 32000 (between 10,000 and 12,000), same for both; heap comparisons about 1.0 million (0.6 to 1.5 million), slope 1.1 +/- 0.15; linear-scan comparisons about 180 million (120 to 250 million), slope 2.0 +/- 0.2; heap 50 to 300 times faster at n = 32000; linear scan 10 to 40 s per run, no DNF |
| E_search | about equal | both about 1.05 x n character comparisons (within 3 % of each other), slopes 1.0 +/- 0.1, times within a factor of 1.5 |
| E_search_nearmiss | kmp | KMP about 2 x n comparisons, naive about 19 to 20 x n (9 to 11 times more), naive 4 to 12 times slower, slopes 1.0 +/- 0.1 |
| E_edit | dp_two_rows | both fill exactly (n + 1)^2 cells (4,198,401 at n = 2048), ops slope 2.0, time slope 2.0 +/- 0.2; two rows 1.2 to 3 times faster; memory: traceback 30 to 120 MB at n = 2048, two rows under 0.5 MB |
| E_code | about equal | both about n + a few hundred operations, slopes 1.0 +/- 0.1, times within a factor of 1.2; Huffman 4.75 to 4.9 bits per symbol (about 1.54 million bits at n = 320,000); Shannon-Fano 0 % to 5 % more bits than Huffman |

**Reasoning:**
D: the pooled alarms arrive at about 1.54 per tick (32,000 alarms over ticks 0 to
20,755), but only one is released per tick, so the waiting list grows by about 0.54 per
tick and peaks when the arrivals stop: about 32,000 - 20,756 = 11,200 alarms. The linear
scan compares every waiting alarm at every release, so its comparisons are the sum of the
backlog over all releases: about 0.27 x 20,755^2 while it grows plus 11,200^2 / 2 while
it drains, about 180 million, which grows like n^2. The heap pays about 2 x log2(11,200),
around 25 to 30 comparisons, per alarm: about 1 million, growing like n log n.
E_search: the log uses 38 symbols, and two random symbols are equal with probability
about 0.053 (sum of p^2), so both methods almost always stop after one comparison per
position: about 1.05 x n each. KMP has no advantage on ordinary text.
E_search_nearmiss: the text of case 65-49 is 97 % 'V' and the pattern is 19 'V's then a
'K'. Naive compares 19 'V's and then fails at almost every position (about 20
comparisons per position); KMP never goes back in the text, and after the mismatch on 'K'
its table falls back by one, so it makes about 2 comparisons per symbol.
E_edit: both versions fill the whole (|a| + 1) x (|b| + 1) table with |a| = |b| = n, so
the cell counts are equal and grow like n^2. The traceback version keeps every row (about
4.2 million entries at n = 2048) to rebuild the edit script; the two-row version keeps
only two rows, so it needs far less memory and is somewhat faster.
E_code: both methods first count all n symbols, which dominates; building the code for
only 38 symbols costs a few hundred operations. The measured entropy of the log is about
4.75 bits per symbol, and Huffman is optimal (within 1 bit of the entropy, usually much
closer), while Shannon-Fano splits by halves and is usually a few percent worse.

**After the run (2026-11-27 11:19):** (run commit 5818c6f)
- What we got right:
  * D: the waiting list peaked at 11,246 alarms (predicted about 11,200), the same for
    both methods. The linear scan made 172,480,802 comparisons at n = 32000 (predicted
    about 180 million) with a slope of about 2.06, and took 32.6 s per run (predicted 10
    to 40 s). The heap made 914,667 comparisons (predicted about 1 million) with a slope
    of about 1.18, and was 52 times faster (0.62 s), at the low end of our 50 to 300.
  * E_search_nearmiss: KMP made 125,444 comparisons at n = 64000 (1.96 per symbol) and
    the naive method 1,237,687 (19.3 per symbol), 9.9 times more, and was 8.6 times
    slower; both grew linearly (slopes about 0.99 and 0.98). Both found the same 33
    matches.
  * E_edit: both versions filled exactly 4,198,401 cells at n = 2048 with a slope of
    2.0, gave the same distance (276), and the two-row version needed only 0.16 MB.
  * E_code: Huffman used 4.80 bits per symbol (1,535,449 bits at n = 320,000, predicted
    about 1.54 million) and Shannon-Fano only 0.11 % more; both did n plus a few hundred
    operations and grew linearly.
- What we got wrong, and why:
  * E_search: both methods made about 1.021 comparisons per symbol, not 1.05. The extra
    comparisons depend on how often the pattern's first symbol appears, not on the
    average over all symbols, and the pattern taken from the middle starts with a
    less common symbol.
  * E_edit: the two-row version was not faster (2.077 s vs 2.084 s at n = 2048). Both
    compute every cell with the same inner loop and both create a new row for every
    symbol of a; rebuilding the edit script only adds O(n) work.
  * E_edit memory: the traceback version used 150.7 MB, above our 30 to 120 MB. Each
    cell holds a Python integer, and distances above 256 are separate objects (about 28
    bytes each plus an 8-byte reference), about 36 bytes x 4.2 million cells.
  * E_code: Shannon-Fano was even closer to Huffman than we expected (0.11 %, not a few
    percent), and slightly faster at n = 320,000 (0.054 s vs 0.064 s).
- Clashes between theory and measurement, and what we chose:
  * D: the heap is the clear choice; the linear scan's cost grows with the backlog, and
    on busy days (more alarms than one per tick) that grows without limit.
  * E search: on ordinary logs KMP and naive are equal, but on the near-miss case naive
    is 8.6 times slower; we keep KMP because its worst case is guaranteed linear.
  * E edit: the two-row version is no faster but uses 900 times less memory; we keep the
    full table because the campaign needs the edit script, and would switch to two rows
    (distance only) for very long reports.
  * E code: Shannon-Fano is almost as good here, but Huffman is always optimal, so we
    keep it.
