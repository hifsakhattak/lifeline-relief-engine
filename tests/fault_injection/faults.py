"""Deliberate faults (Section 7.2). Each one is a small, realistic bug patched
into the real code; the test suite must fail when it is switched on.

    LIFELINE_FAULT=<name> python -m pytest tests        (or run run_faults.py)
"""
from lifeline.modules import alarms, inventory, radio, routes, scheduling
from lifeline.structures import MinHeap, Ops


# 1. Wrong boundary condition: the knapsack loop stops one cell early (c > w
#    instead of c >= w), so an item that fills the remaining capacity exactly
#    can never be taken.
def knapsack_wrong_boundary(items, capacity):
    W = capacity
    best = [0] * (W + 1)
    keep = []
    for cid, w, v in items:
        row = bytearray(W + 1)
        if w <= W and v > 0:
            for c in range(W, w, -1):                     # BUG: should be range(W, w - 1, -1)
                cand = best[c - w] + v
                if cand > best[c]:
                    best[c] = cand
                    row[c] = 1
        keep.append(row)
    chosen, c = [], W
    for i in range(len(items) - 1, -1, -1):
        if keep[i][c]:
            chosen.append(items[i][0])
            c -= items[i][1]
    chosen.sort()
    picked = set(chosen)
    return {"chosen": chosen, "value": best[W], "ops": Ops(),
            "weight": sum(w for cid, w, v in items if cid in picked)}


# 2. Wrong tie rule: among alarms of equal priority and tick, the HIGHER alarm_id
#    is released first (the statement says alarm_id ascending).
def urgency_wrong_tie(a):
    return (-a[2], a[1], -a[0])                            # BUG: should be a[0]


# 3. Missing validation check: windows whose finish is not after their start are
#    accepted instead of rejected.
def check_windows_missing(windows):
    seen = set()
    for w in windows:
        if w[0] in seen:
            from lifeline.validation import InvalidInput
            raise InvalidInput("C", f"window_id {w[0]} appears twice")
        seen.add(w[0])
        # BUG: the check "finish > start" (and the range checks) were forgotten


# 4. Overlaps missed: after a match KMP restarts from 0 instead of following the
#    failure link, so overlapping occurrences are lost.
def kmp_no_overlaps(text, pat):
    fail, _pre = radio.kmp_table(pat)
    m = len(pat)
    out, k = [], 0
    for i, ch in enumerate(text):
        while True:
            if ch == pat[k]:
                k += 1
                break
            if k == 0:
                break
            k = fail[k - 1]
        if k == m:
            out.append(i - m + 1)
            k = 0                                          # BUG: should be k = fail[k - 1]
    return {"positions": out, "ops": Ops()}


# 5. Wrong direction of the penalty: the step u -> v is charged the penalty of u
#    (the source) instead of v (the destination).
def dijkstra_wrong_penalty(adj, penalties, source=0):
    V = len(adj)
    INF = float("inf")
    dist = [INF] * V
    parent = [-1] * V
    done = [False] * V
    dist[source] = 0
    heap = MinHeap()
    heap.push((0, source), source)
    while len(heap):
        (d, u), _ = heap.pop()
        if done[u]:
            continue
        done[u] = True
        for v, m, _no in adj[u]:
            if done[v]:
                continue
            nd = d + m + penalties[u]                      # BUG: should be penalties[v]
            if nd < dist[v]:
                dist[v] = nd
                parent[v] = u
                heap.push((nd, v), v)
    return dist, parent, Ops()


FAULTS = {
    "knapsack_wrong_boundary": "A: knapsack loop stops one cell early (exact fit lost)",
    "alarm_wrong_tie_rule": "D: equal-urgency alarms released by alarm_id descending",
    "windows_missing_validation": "C: window with finish <= start not rejected",
    "kmp_misses_overlaps": "E: KMP restarts at 0 after a match (overlaps lost)",
    "route_penalty_of_source": "B: step u->v charged the penalty of u, not v",
}


def apply(name):
    if name == "knapsack_wrong_boundary":
        inventory.knapsack_dp = knapsack_wrong_boundary
        inventory.ALGORITHMS["dp"] = knapsack_wrong_boundary
    elif name == "alarm_wrong_tie_rule":
        alarms._urgency = urgency_wrong_tie
    elif name == "windows_missing_validation":
        scheduling.check_windows = check_windows_missing
    elif name == "kmp_misses_overlaps":
        radio.kmp_search = kmp_no_overlaps
        radio.ALGORITHMS["kmp"] = kmp_no_overlaps
    elif name == "route_penalty_of_source":
        routes.dijkstra = dijkstra_wrong_penalty
        routes.ALGORITHMS["dijkstra"] = dijkstra_wrong_penalty
    else:
        raise ValueError(f"unknown fault {name!r}; known: {', '.join(FAULTS)}")
