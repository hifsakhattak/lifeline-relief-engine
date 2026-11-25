"""Module C - rescue scheduling: which windows to staff.

Problem: n windows [start, finish) with a value. Two windows are compatible
when one finishes no later than the other starts (touching is allowed).
(a) the most windows, (b) the most total value.

(a) Primary : earliest-finish greedy (order 'finish'), O(n log n).
    Baseline: earliest-start greedy (rule of thumb, not optimal), O(n log n).
(b) Primary : weighted interval DP with binary search, O(n log n).
    Baselines: the same DP with a linear backward scan, O(n^2) (exact, slower);
               highest-value-first greedy (rule of thumb).
"""
from ..structures import Ops, merge_sort
from ..validation import check_windows


def _by_finish(windows, ops):
    return merge_sort(windows, key=lambda w: (w[2], w[0]), ops=ops)


def count_greedy_finish(windows):
    ops = Ops()
    order = _by_finish(windows, ops)
    chosen, last = [], None
    for wid, s, f, v in order:
        ops.add("items_examined")
        if last is None or s >= last:
            chosen.append(wid)
            last = f
    return {"chosen": sorted(chosen), "count": len(chosen), "ops": ops}


def count_greedy_start(windows):
    ops = Ops()
    order = merge_sort(windows, key=lambda w: (w[1], w[0]), ops=ops)
    chosen, last = [], None
    for wid, s, f, v in order:
        ops.add("items_examined")
        if last is None or s >= last:
            chosen.append(wid)
            last = f
    return {"chosen": sorted(chosen), "count": len(chosen), "ops": ops}


def _dp(order, pred, ops):
    n = len(order)
    best = [0] * (n + 1)
    for j in range(1, n + 1):
        take = best[pred[j]] + order[j - 1][3]
        best[j] = take if take > best[j - 1] else best[j - 1]
    ops.add("table_cells", n)
    chosen, j = [], n
    while j > 0:
        if best[j] != best[j - 1]:
            chosen.append(order[j - 1][0])
            j = pred[j]
        else:
            j -= 1
    return best[n], sorted(chosen)


def value_dp_binary(windows):
    """pred[j] = number of windows (in finish order) that finish <= start of window j."""
    ops = Ops()
    order = _by_finish(windows, ops)
    finishes = [w[2] for w in order]
    n = len(order)
    pred = [0] * (n + 1)
    steps = 0
    for j in range(1, n + 1):
        s = order[j - 1][1]
        lo, hi = 0, j - 1                      # search among windows 0 .. j-2
        while lo < hi:
            mid = (lo + hi) // 2
            steps += 1
            if finishes[mid] <= s:
                lo = mid + 1
            else:
                hi = mid
        pred[j] = lo
    ops.add("search_steps", steps)
    value, chosen = _dp(order, pred, ops)
    return {"chosen": chosen, "value": value, "ops": ops}


def value_dp_linear(windows):
    ops = Ops()
    order = _by_finish(windows, ops)
    n = len(order)
    pred = [0] * (n + 1)
    steps = 0
    for j in range(1, n + 1):
        s = order[j - 1][1]
        i = j - 1
        while i > 0 and order[i - 1][2] > s:
            steps += 1
            i -= 1
        pred[j] = i
    ops.add("search_steps", steps)
    value, chosen = _dp(order, pred, ops)
    return {"chosen": chosen, "value": value, "ops": ops}


def value_greedy(windows):
    """Rule of thumb: highest value first (ties by window_id), keep if compatible."""
    ops = Ops()
    order = merge_sort(windows, key=lambda w: (-w[3], w[0]), ops=ops)
    starts, finishes = [], []                  # chosen windows, kept sorted by start
    chosen, value = [], 0
    for wid, s, f, v in order:
        ops.add("items_examined")
        lo, hi = 0, len(starts)                # first chosen window with start >= s
        while lo < hi:
            mid = (lo + hi) // 2
            ops.add("search_steps")
            if starts[mid] < s:
                lo = mid + 1
            else:
                hi = mid
        ok = (lo == 0 or finishes[lo - 1] <= s) and (lo == len(starts) or starts[lo] >= f)
        if ok:
            starts.insert(lo, s)
            finishes.insert(lo, f)
            chosen.append(wid)
            value += v
    return {"chosen": sorted(chosen), "value": value, "ops": ops}


def compatible(windows_by_id, chosen):
    """Invariant: the chosen windows are pairwise compatible (touching allowed)."""
    iv = sorted((windows_by_id[i][1], windows_by_id[i][2]) for i in chosen)
    return all(f1 <= s2 for (_s1, f1), (s2, _f2) in zip(iv, iv[1:]))


ALGORITHMS = {"count_finish": count_greedy_finish, "count_start": count_greedy_start,
              "value_dp": value_dp_binary, "value_dp_linear": value_dp_linear,
              "value_greedy": value_greedy}


def solve(windows, algorithm="value_dp"):
    check_windows(windows)
    res = ALGORITHMS[algorithm](windows)
    res["algorithm"] = algorithm
    return res
