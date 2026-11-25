"""Module D - emergency queue: which alarm to answer first.

Problem: n alarms (alarm_id, tick, priority 1..10). At every tick one alarm is
released: the most urgent of the alarms that have arrived and are still
waiting. Urgency: priority descending, then tick ascending, then alarm_id
ascending. Output: the release order with the release tick of each alarm.

Primary : binary min-heap (our own) keyed (-priority, tick, alarm_id), O(n log n).
Baseline: linear scan of the pending list every tick, O(n * p) with p pending.
"""
from ..structures import MinHeap, Ops
from ..validation import check_incidents


def _urgency(a):
    return (-a[2], a[1], a[0])


def release_heap(incidents):
    heap = MinHeap()
    out = []
    n = len(incidents)
    i = 0
    t = incidents[0][1] if n else 0
    backlog = 0
    while i < n or len(heap):
        while i < n and incidents[i][1] <= t:
            heap.push(_urgency(incidents[i]))
            i += 1
        backlog = max(backlog, len(heap))
        if len(heap):
            key, _ = heap.pop()
            out.append((t, key[2]))
            t += 1
        else:
            t = incidents[i][1]                # nothing waiting: jump to the next arrival
    ops = Ops(heap.stats())
    return {"order": out, "max_backlog": backlog, "ops": ops}


def release_linear(incidents):
    pending = []
    out = []
    n = len(incidents)
    i = 0
    t = incidents[0][1] if n else 0
    comparisons = moves = backlog = 0
    while i < n or pending:
        while i < n and incidents[i][1] <= t:
            pending.append(_urgency(incidents[i]))
            moves += 1
            i += 1
        backlog = max(backlog, len(pending))
        if pending:
            b = 0
            for k in range(1, len(pending)):
                comparisons += 1
                if pending[k] < pending[b]:
                    b = k
            key = pending[b]
            pending[b] = pending[-1]           # remove by moving the last element into the gap
            pending.pop()
            moves += 1
            out.append((t, key[2]))
            t += 1
        else:
            t = incidents[i][1]
    return {"order": out, "max_backlog": backlog,
            "ops": Ops(comparisons=comparisons, moves=moves)}


def waiting_stats(incidents, order):
    arrival = {a[0]: a[1] for a in incidents}
    prio = {a[0]: a[2] for a in incidents}
    waits = [t - arrival[aid] for t, aid in order]
    urgent = [t - arrival[aid] for t, aid in order if prio[aid] >= 9]
    return {"mean_wait": sum(waits) / len(waits) if waits else 0.0,
            "max_wait": max(waits) if waits else 0,
            "mean_wait_urgent": sum(urgent) / len(urgent) if urgent else 0.0}


def valid_order(incidents, order):
    """Invariant: every alarm released once, never before it arrives, at most one
    per tick, and each release is the most urgent alarm present at that tick."""
    by_id = {a[0]: a for a in incidents}
    if sorted(aid for _t, aid in order) != sorted(by_id):
        return False
    ticks = [t for t, _ in order]
    if any(b <= a for a, b in zip(ticks, ticks[1:])):
        return False
    released = set()
    for t, aid in order:
        a = by_id[aid]
        if a[1] > t:
            return False
        waiting = [x for x in incidents if x[1] <= t and x[0] not in released]
        if min(waiting, key=_urgency)[0] != aid:
            return False
        released.add(aid)
    return True


ALGORITHMS = {"heap": release_heap, "linear": release_linear}


def solve(incidents, algorithm="heap"):
    check_incidents(incidents)
    res = ALGORITHMS[algorithm](incidents)
    res["algorithm"] = algorithm
    return res
