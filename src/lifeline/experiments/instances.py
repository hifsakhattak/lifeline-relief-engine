"""Experiment inputs, built only from the master dataset and seed 65 (Section 4.3).

* Pools join the same data of consecutive master cases, starting at the first
  case of the group's tier-M sample, and renumber the ids from 1:
  crates are appended; windows of the i-th case are shifted by 1440 * i minutes;
  alarm ticks are shifted past the last tick of the previous case; logs and
  reports are joined by one underscore. The first `size` elements are used.
* Networks are never pooled. Larger networks are synthetic connected graphs from
  seed 65: a random spanning tree plus extra roads (E = 2.5 V), minutes uniform
  1..60, penalties from {0, 1, 2, 4, 6} (HQ penalty 0), cable uniform 1..100.
* Pool capacity (module A): the master data gives a capacity per case only, so a
  pooled truck gets floor(0.4 * total pooled weight). This is our own choice and
  is documented in the README.
"""
import random

from .. import GROUP_SEED

_CACHE = {}


def _start_cases(data):
    """Master order from the first case of the group's tier-M sample onward."""
    first = data.sample("M", 1)[0]
    ids = data.case_ids()
    return ids[ids.index(first):] + ids[:ids.index(first)]


def _pool(data, kind, size):
    key = (kind, size)
    if key in _CACHE:
        return _CACHE[key]
    out = []
    shift = 0
    for i, cid in enumerate(_start_cases(data)):
        c = data.load_case(cid)
        if kind == "crates":
            out += [(len(out) + 1 + j,) + tuple(x[1:]) for j, x in enumerate(c.crates)]
            n = len(out)
        elif kind == "windows":
            base = len(out)
            out += [(base + 1 + j, s + 1440 * i, f + 1440 * i, v)
                    for j, (_w, s, f, v) in enumerate(c.windows)]
            n = len(out)
        elif kind == "incidents":
            base = len(out)
            out += [(base + 1 + j, t + shift, p) for j, (_a, t, p) in enumerate(c.incidents)]
            if c.incidents:
                shift = out[-1][1] + 1
            n = len(out)
        elif kind == "log":
            out.append(c.log)
            n = sum(len(x) for x in out) + len(out) - 1
        elif kind == "reports":
            out.append(c.reports)
            n = min(sum(len(a) for a, _b in out), sum(len(b) for _a, b in out)) + len(out) - 1
        if n >= size:
            break
    if kind == "log":
        res = "_".join(out)[:size]
    elif kind == "reports":
        res = ("_".join(a for a, _b in out)[:size], "_".join(b for _a, b in out)[:size])
    else:
        res = out[:size]
    _CACHE[key] = res
    return res


def crates(data, size):
    items = _pool(data, "crates", size)
    cap = (4 * sum(c[2] for c in items)) // 10
    return items, cap


def windows(data, size):
    return _pool(data, "windows", size)


def incidents(data, size):
    return _pool(data, "incidents", size)


def log(data, size):
    return _pool(data, "log", size)


def reports(data, size):
    return _pool(data, "reports", size)


def near_miss_log(data, size):
    """Our own trap case 65-49 (65,130 symbols): the first `size` symbols, and its
    length-20 pattern (19 symbols that match almost everywhere, then a miss)."""
    c = data.load_case(f"{GROUP_SEED}-49")
    return c.log[:size], c.patterns[4][1]


def synthetic_network(V, seed=GROUP_SEED):
    key = ("net", V, seed)
    if key in _CACHE:
        return _CACHE[key]
    rnd = random.Random(f"LIFELINE-net|{seed}|{V}")
    pairs = set()
    for v in range(1, V):
        pairs.add((rnd.randrange(v), v))
    target = int(2.5 * V)
    while len(pairs) < target:
        a, b = rnd.randrange(V), rnd.randrange(V)
        if a != b:
            pairs.add((min(a, b), max(a, b)))
    roads = [(no, a, b, rnd.randint(1, 60), rnd.randint(1, 100)) for no, (a, b) in enumerate(sorted(pairs))]
    pens = [0] + [rnd.choice((0, 1, 2, 4, 6)) for _ in range(V - 1)]
    _CACHE[key] = (V, roads, pens)
    return V, roads, pens
