# hard.py - makes the three hard planning questions with a planted answer 
# Sensor cover: the k cover nodes are chosen first and every edge touches one of them.
# Safety rules: switch values are chosen first; a rule that would be false gets one sign flipped,
# so the planted switches satisfy every rule. Rules per switch stay between 2.0 and 6.0.
# Rations: a random set of items is chosen and the target is defined as their sum.



"""Hard planning questions: sensors, safety rules, rations (module H data).
Each planted object is correct by construction."""
from math import ceil, floor


def make_sensors(rng, n):
    """Pick the cover C first (k nodes, 2 <= k <= n/2); every edge is built
    with at least one end in C, so C touches every edge."""
    k = rng.randint(2, max(2, n // 2))
    k = min(k, n // 2)
    cover = rng.sample(range(n), k)
    cset = set(cover)
    rest = [v for v in range(n) if v not in cset]
    edges = set()
    for v in rest:
        for c in rng.sample(cover, rng.randint(1, min(3, k))):
            edges.add((min(v, c), max(v, c)))
    for i in range(k):
        for j in range(i + 1, k):
            if rng.random() < 0.3:
                a, b = cover[i], cover[j]
                edges.add((min(a, b), max(a, b)))
    while len(edges) < n - 1:
        v, c = rng.choice(rest), rng.choice(cover)
        edges.add((min(v, c), max(v, c)))
    return sorted(edges), sorted(cover)


def rule_count(rng, n, band):
    if band == "low":
        lo, hi = ceil(2.5 * n), ceil(3.5 * n) - 1
    elif band == "mid":
        lo, hi = ceil(3.5 * n), floor(4.8 * n)
    elif band == "high":
        lo, hi = floor(4.8 * n) + 1, floor(6.0 * n)
    else:
        lo, hi = ceil(2.0 * n), floor(6.0 * n)
    return rng.randint(lo, hi)


def make_safety(rng, n, m):
    """Plant an assignment, then draw distinct 3-literal rules; a rule the plant
    would break gets one literal flipped so the plant satisfies it."""
    plant = [rng.randint(0, 1) for _ in range(n)]          # plant[j-1] = switch j
    rules, seen = [], set()
    while len(rules) < m:
        vars_ = rng.sample(range(1, n + 1), 3)
        lits = [v if rng.random() < 0.5 else -v for v in vars_]
        if not any((l > 0) == (plant[abs(l) - 1] == 1) for l in lits):
            i = rng.randrange(3)
            lits[i] = -lits[i]
        key = frozenset(lits)
        if key in seen:
            continue
        seen.add(key)
        rules.append(lits)
    return rules, plant


def make_rations(rng, n):
    values = [rng.randint(1, 1000) for _ in range(n)]
    size = rng.randint(max(1, n // 4), max(1, n // 2))
    chosen = set(rng.sample(range(n), size))
    planted = [1 if i in chosen else 0 for i in range(n)]
    target = sum(v for v, p in zip(values, planted) if p)
    return values, planted, target
