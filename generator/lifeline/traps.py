# traps.py - builds the four trap cases 46 to 49 (written up by Hifsa Khattak).

# 46: crates already sorted (value up, weight down, serial up), bad for sorts that expect random order.

# 47: a 1 kg crate with the best value per kg tricks greedy into 110 when the best load is 200.

# 48: the route with the fewest roads (2, through a slow checkpoint) costs 128, the cheapest (4 roads) costs 6.
# 49: 97% of the log is one repeated letter, so every pattern almost matches at every position.


"""The four trap cases (tier X, cases 46 to 49)."""
from fractions import Fraction

from .common import ALPHABET, bfs, build_adj, count_overlapping, dijkstra, fewest_roads_cost
from .crates import CAT_PROBS, greedy_by_density, knapsack_dp, pick_capacity
from .network import assign_types_penalties, make_waves


# ------------------------------------------------------------- 46 dock order
def dock_order_crates(rng, sc=5):
    """1,500..3,000 crates already sorted: value non-decreasing, weight
    non-increasing (so value per kg non-decreasing), serial increasing.
    Expiry stays random. Four of five fields are monotone."""
    n = rng.randint(1600, 2000)
    vals = sorted(rng.randint(10, 100) for _ in range(n))
    wts = sorted((rng.randint(1, 20) for _ in range(n)), reverse=True)
    serials = sorted(rng.sample(range(10_000_000, 100_000_000), n))
    crates = []
    for i in range(n):
        cat = rng.choices(range(5), weights=CAT_PROBS[sc])[0]
        crates.append(dict(crate_id=i + 1, cat=cat, weight=wts[i], value=vals[i],
                           expiry=rng.randint(0, 999), serial=serials[i]))
    return crates, pick_capacity(rng, crates, 0.3, 0.5)


# ------------------------------------------------------------- 47 best-looking crate
def best_looking_crates(rng, sc=6):
    """One light 'bait' crate (1 kg, value 10, density 10) beats every other
    density. Capacity is two 'good' crates (g kg, value 100 each). Greedy takes
    the bait, then one good crate, and has g - 1 kg left where nothing else
    fits (every other crate weighs at least g). Greedy 110, optimum 200."""
    while True:
        n = rng.randint(12, 18)
        g = rng.randint(16, 20)
        goods = rng.randint(2, 3)
        items = [(1, 10)] + [(g, 100)] * goods
        for _ in range(n - 1 - goods):
            items.append((rng.randint(g, 20), rng.randint(10, 99)))
        rng.shuffle(items)
        serials = rng.sample(range(10_000_000, 100_000_000), n)
        crates = []
        for i, (w, v) in enumerate(items):
            cat = rng.choices(range(5), weights=CAT_PROBS[sc])[0]
            crates.append(dict(crate_id=i + 1, cat=cat, weight=w, value=v,
                               expiry=rng.randint(0, 999), serial=serials[i]))
        cap = 2 * g
        W = sum(w for w, _ in items)
        if not (10 * cap >= W and 10 * cap <= 7 * W):
            continue
        if 10 * greedy_by_density(crates, cap) <= 6 * knapsack_dp(crates, cap):
            return crates, cap


# ------------------------------------------------------------- 48 shortest looks cheapest
def shortest_looks_cheapest(rng, sc=1):
    """1,500..3,000 locations. A backbone path of 620..700 roads leaves the HQ,
    so two locations are at least 620 roads apart; side valleys hang off it
    and extra roads only join a valley to the backbone stop next to its
    anchor, so no extra road shortens the backbone.

    Gadget at the HQ: target T (node 2) is 2 roads away through checkpoint X
    (node 1, 60 minutes each way, penalty 6) and 4 roads away along a cheap
    service road 0-3-4-5-2 (1 minute per road, penalty 0). The fewest-roads
    route costs 126 + p(T); the cheapest costs 4 + p(T)."""
    V = rng.randint(1600, 2000)
    P = rng.randint(620, 700)
    edges = {}

    def add(a, b, m):
        edges[(min(a, b), max(a, b))] = m

    add(0, 1, 60)
    add(1, 2, 60)
    add(0, 3, 1)
    add(3, 4, 1)
    add(4, 5, 1)
    add(2, 5, 1)
    gadget = set(edges)
    first = 6
    add(0, first, rng.randint(5, 40))
    for i in range(first, first + P - 1):
        add(i, i + 1, rng.randint(5, 40))
    anchor = {}
    branch = []
    for v in range(first + P, V):
        if not branch or rng.random() < 0.55:
            a = rng.randrange(P)
            add(first + a, v, rng.randint(5, 40))
        else:
            b = rng.choice(branch)
            a = anchor[b]
            add(b, v, rng.randint(5, 40))
        anchor[v] = a
        branch.append(v)
    extra = int(V * rng.uniform(0.15, 0.3))
    tries = 0
    while extra > 0 and tries < 50 * V:
        tries += 1
        b = rng.choice(branch)
        a = anchor[b] + rng.choice((-1, 1))
        if 0 <= a < P and (min(b, first + a), max(b, first + a)) not in edges:
            add(b, first + a, rng.randint(5, 40))
            extra -= 1
    types, pens = assign_types_penalties(rng, V, sc)
    for v in (1, 3, 4, 5):
        types[v] = "J"
    types[2] = "H"
    pens[1], pens[3], pens[4], pens[5] = 6, 0, 0, 0
    pens[2] = rng.choice([0, 1, 2])
    items = list(edges.items())
    rng.shuffle(items)
    roads, gadget_nos = [], set()
    for no, ((u, v), m) in enumerate(items):
        cable = max(1, min(100, round(m * 1.4 + rng.randint(-10, 30))))
        roads.append((u, v, m, cable))
        if (u, v) in gadget:
            gadget_nos.add(no)
    cands = [v for v in range(6, V) if types[v] in "SH"]
    adj = build_adj(V, roads)
    dist, _ = bfs(adj, 0)
    far = max(cands, key=lambda v: dist[v])
    targets = [2, far, rng.choice([c for c in cands if c != far])]
    waves = make_waves(rng, len(roads), rng.randint(3, 5), exclude=gadget_nos)
    _, mc = fewest_roads_cost(adj, pens, 0)
    d = dijkstra(adj, pens, 0)
    assert 2 * mc[2] >= 3 * d[2]
    return dict(types=types, pens=pens, roads=roads, waves=waves, targets=targets)


# ------------------------------------------------------------- 49 near miss
def near_miss_log(rng):
    """50,000..100,000 symbols. About 95% is one block (a single symbol b)
    repeated; the rest is static in clumps that always begin with symbol c1.
    Every pattern is b*(L-1) + last symbol: the prefix matches almost every
    start position. Patterns 2..20 end in c1 (they occur once per clump);
    pattern 40 ends in c2, which never follows a run, so it never occurs."""
    n = rng.randint(60000, 80000)
    b, c1, c2 = rng.sample(ALPHABET, 3)
    noise_alpha = [c for c in ALPHABET if c not in (b, c2)]
    clumps = rng.randint(25, 60)
    noise_total = int(n * rng.uniform(0.02, 0.05))
    lens = [max(2, noise_total // clumps + rng.randint(-5, 5)) for _ in range(clumps)]
    runs_total = n - sum(lens)
    cuts = sorted(rng.sample(range(200, runs_total - 200), clumps))
    run_lens = [cuts[0]] + [cuts[i] - cuts[i - 1] for i in range(1, clumps)] + [runs_total - cuts[-1]]
    while min(run_lens) < 60:
        cuts = sorted(rng.sample(range(200, runs_total - 200), clumps))
        run_lens = [cuts[0]] + [cuts[i] - cuts[i - 1] for i in range(1, clumps)] + [runs_total - cuts[-1]]
    parts = []
    for i in range(clumps):
        parts.append(b * run_lens[i])
        parts.append(c1 + "".join(rng.choice(noise_alpha) for _ in range(lens[i] - 1)))
    parts.append(b * run_lens[-1])
    log = "".join(parts)
    pats = [b * (L - 1) + c1 for L in (2, 4, 8, 12, 20)] + [b * 39 + c2]
    counts = [count_overlapping(log, p) for p in pats]
    assert counts[-1] == 0 and counts[0] > 0
    return log, pats, counts
