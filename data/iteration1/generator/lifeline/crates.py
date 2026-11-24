# crates.py - makes the crates and the truck capacity of every case (written up by Adina Ahmad).
# The category mix follows each story, e.g. the delta flood is mostly food and water, the outbreak
# camp mostly medicine and water. Capacity is 22% to 55% of the total crate weight (inside 10%-70%).
# Greedy by value per kg is compared with the best load found by knapsack DP; in 10 small cases
# we redraw until greedy is worse than the best, which is variety rule 1.

"""Relief inventory: crates and truck capacity (module A data)."""
from fractions import Fraction
from math import ceil

# Category mix per case study (0 Food, 1 Water, 2 Medicine, 3 Tool, 4 Rare).
CAT_PROBS = {
    1: [0.34, 0.31, 0.13, 0.12, 0.10],   # delta flood: food and water first
    2: [0.14, 0.14, 0.32, 0.26, 0.14],   # earthquake: medicine and tools
    3: [0.24, 0.24, 0.20, 0.20, 0.12],   # cyclone: balanced
    4: [0.18, 0.18, 0.20, 0.20, 0.24],   # urban flash flood: rare equipment
    5: [0.22, 0.20, 0.20, 0.26, 0.12],   # landslide: tools to clear the road
    6: [0.12, 0.30, 0.34, 0.14, 0.10],   # outbreak: medicine and water
}
WEIGHT = {0: (6, 20), 1: (8, 20), 2: (1, 8), 3: (3, 16), 4: (1, 12)}
VALUE = {0: (10, 55), 1: (15, 60), 2: (40, 100), 3: (25, 85), 4: (55, 100)}
EXPIRY = {0: (60, 700), 1: (150, 999), 2: (30, 650), 3: (500, 999), 4: (250, 999)}


def signature_ok(crates, sc):
    n = len(crates)
    c = [0] * 5
    for cr in crates:
        c[cr["cat"]] += 1
    if sc == 1:
        return 100 * (c[0] + c[1]) >= 55 * n
    if sc == 2:
        return 100 * (c[2] + c[3]) >= 45 * n
    if sc == 4:
        return 10 * c[4] >= n
    if sc == 6:
        spoil = sum(1 for cr in crates if cr["expiry"] <= 300)
        return 100 * (c[1] + c[2]) >= 55 * n and 2 * spoil >= n
    return True


def greedy_by_density(crates, cap):
    """Decreasing value per kg (ties by crate_id), skip what does not fit."""
    order = sorted(crates, key=lambda c: (-Fraction(c["value"], c["weight"]), c["crate_id"]))
    left, total = cap, 0
    for c in order:
        if c["weight"] <= left:
            left -= c["weight"]
            total += c["value"]
    return total


def knapsack_dp(crates, cap):
    best = [0] * (cap + 1)
    for c in crates:
        w, v = c["weight"], c["value"]
        for x in range(cap, w - 1, -1):
            if best[x - w] + v > best[x]:
                best[x] = best[x - w] + v
    return best[cap]


def pick_capacity(rng, crates, lo=0.22, hi=0.55):
    W = sum(c["weight"] for c in crates)
    cap = int(W * rng.uniform(lo, hi))
    cap = max(cap, ceil(W / 10), 1)
    cap = min(cap, (7 * W) // 10)
    return cap


def random_crates(rng, n, sc, spoil_bias=None):
    probs = CAT_PROBS[sc]
    serials = rng.sample(range(10_000_000, 100_000_000), n)
    out = []
    for i in range(n):
        cat = rng.choices(range(5), weights=probs)[0]
        w = rng.randint(*WEIGHT[cat])
        v = rng.randint(*VALUE[cat])
        if sc == 6 and rng.random() < 0.68:
            e = rng.randint(0, 300)          # supplies spoil in the camp
        else:
            e = rng.randint(*EXPIRY[cat])
        out.append(dict(crate_id=i + 1, cat=cat, weight=w, value=v, expiry=e, serial=serials[i]))
    return out


def make_crates(rng, n, sc, need_greedy_gap):
    """Retry until the signature rule holds; for variety rule 1 also require that
    value-per-kg greedy is strictly worse than the optimum (with all densities
    distinct, so the greedy order is unambiguous)."""
    while True:
        crates = random_crates(rng, n, sc)
        if not signature_ok(crates, sc):
            continue
        cap = pick_capacity(rng, crates)
        if need_greedy_gap:
            if len({Fraction(c["value"], c["weight"]) for c in crates}) < n:
                continue
            if greedy_by_density(crates, cap) >= knapsack_dp(crates, cap):
                continue
        return crates, cap
