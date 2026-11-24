# network.py - makes the map of every case: locations, roads, closure waves and targets (written #up by Hifsa Khattak).
# The map starts as a tree so it is always connected, then extra roads are added until the
# average degree (2E/V) fits the story, e.g. at least 3.5 in the city, at most 2.4 in the corridor.
# In the landslide corridor wave 0 always closes a bridge,

# so one target is cut off from the HQ.
# Waves never share a road, and each wave closes 1 to max(1, E/4) roads.


"""Road network: locations, roads, closure waves and targets (modules B and F data)."""

from .common import build_adj, bfs, dijkstra, fewest_roads_cost



TYPE_W = {
    "default": {"S": 0.28, "H": 0.12, "J": 0.50, "D": 0.10},
    3: {"S": 0.42, "H": 0.12, "J": 0.38, "D": 0.08},      # cyclone: many shelters
}
PEN_W = {
    "default": [0.34, 0.26, 0.20, 0.12, 0.08],
    1: [0.14, 0.20, 0.30, 0.21, 0.15],                     # delta: flooded villages
}
PENALTIES = [0, 1, 2, 4, 6]


# Average degree (2E/V) the generator aims for, inside each signature band.

DEGREE = {1: (2.45, 3.0), 2: (2.15, 2.45), 3: (2.4, 3.4), 4: (3.8, 5.0), 6: (2.3, 3.2)}

# Minutes per road: short city blocks, long mountain roads.

MINUTES = {1: (5, 40), 2: (10, 60), 3: (3, 45), 4: (1, 25), 5: (10, 60), 6: (2, 30)}


def degree_ok(V, E, sc):
    two_e = 2 * E
    if sc == 1:
        return 22 * V <= 10 * two_e <= 32 * V
    if sc == 2:
        return 20 * V <= 10 * two_e <= 26 * V
    if sc == 4:
        return 10 * two_e >= 35 * V
    if sc == 5:
        return 10 * two_e <= 24 * V
    return True


def generic_edges(rng, V, d_lo, d_hi, window):

    """Random tree with local structure (node i joins one of the `window`
    previous nodes) plus local extra roads up to the target average degree."""

    edges = set()
    for i in range(1, V):
        j = rng.randint(max(0, i - window), i - 1)
        edges.add((j, i))
    E = round(rng.uniform(d_lo, d_hi) * V / 2)
    E = max(V - 1, min(E, 3 * V, V * (V - 1) // 2))
    tries = 0

    while len(edges) < E:
        tries += 1
        if tries < 60 * E:
            u = rng.randrange(V)
            v = u + rng.choice((-1, 1)) * rng.randint(2, max(2, 2 * window))
            if v < 0 or v >= V:
                continue
        else:
            u, v = rng.sample(range(V), 2)
        edges.add((min(u, v), max(u, v)))
    return sorted(edges)


def corridor_edges(rng, V):

    """Landslide corridor: a long highway from the HQ, side valleys hanging off
    it, max degree 4, average degree at most 2.4."""

    while True:
        h = rng.randint(max(1, V // 3), max(1, V // 2))
        deg = [0] * V
        edges = set()

        def add(a, b):
            edges.add((min(a, b), max(a, b)))
            deg[a] += 1
            deg[b] += 1

        for i in range(h):
            add(i, i + 1)
        for v in range(h + 1, V):
            while True:
                p = rng.randint(0, v - 1)
                if deg[p] < 3:
                    break
            add(p, v)
        e_max = (6 * V) // 5
        extra = rng.randint(0, max(0, (e_max - (V - 1)) // 2))
        tries = 0
        while extra > 0 and tries < 2000:
            tries += 1
            u = rng.randrange(V)
            v = u + rng.randint(2, 4)
            if v < V and deg[u] < 4 and deg[v] < 4 and (u, v) not in edges:
                add(u, v)
                extra -= 1
        adj = [[] for _ in range(V)]
        for a, b in edges:
            adj[a].append((b, 0))
            adj[b].append((a, 0))
        dist, _ = bfs(adj, 0)
        if max(deg) <= 4 and degree_ok(V, len(edges), 5) and max(dist) >= V // 4:
            return sorted(edges)


def assign_types_penalties(rng, V, sc):

    tw = TYPE_W.get(sc, TYPE_W["default"])
    pw = PEN_W.get(sc, PEN_W["default"])
    kinds = list(tw)
    types = ["D"] + [rng.choices(kinds, weights=[tw[x] for x in kinds])[0] for _ in range(1, V)]
    pens = [0] + [rng.choices(PENALTIES, weights=pw)[0] for _ in range(1, V)]

    def convert(to, allowed):
        cands = [v for v in range(1, V) if types[v] in allowed]
        types[rng.choice(cands)] = to

    if "S" not in types:
        convert("S", "JD" if any(t in "JD" for t in types[1:]) else "H")
    if "H" not in types:
        convert("H", "JD" if any(t in "JD" for t in types[1:]) else "S")
    while sum(1 for t in types if t in "SH") < 3:
        convert(rng.choice("SH"), "JD")
    if sc == 3:
        while 4 * types.count("S") < V:
            convert("S", "JD")
    if sc == 1:
        while 10 * sum(1 for p in pens if p >= 2) < 4 * V:
            low = [v for v in range(1, V) if pens[v] < 2]
            pens[rng.choice(low)] = rng.choice([2, 4, 6])
    return types, pens


def make_roads(rng, edges, sc):
    lo, hi = MINUTES[sc]
    edges = list(edges)
    rng.shuffle(edges)
    roads = []
    for u, v in edges:
        m = rng.randint(lo, hi)
        cable = max(1, min(100, round(m * 1.4 + rng.randint(-10, 30))))
        roads.append((u, v, m, cable))
    return roads


def make_waves(rng, E, nw, forced=(), exclude=frozenset()):
    cap = max(1, E // 4)
    soft = max(1, min(cap, E // 10))
    sizes = [rng.randint(1, soft) for _ in range(nw)]
    sizes[0] = max(sizes[0], len(forced))
    pool = [r for r in range(E) if r not in forced and r not in exclude]
    while sum(sizes) - len(forced) > len(pool):
        i = max(range(nw), key=lambda j: sizes[j])
        sizes[i] -= 1
    picked = rng.sample(pool, sum(sizes) - len(forced))
    waves, pos = [], 0
    for i, s in enumerate(sizes):
        wave = list(forced) if i == 0 else []
        need = s - len(wave)
        wave += picked[pos:pos + need]
        pos += need
        waves.append(sorted(wave))
    return waves


def gap_targets(adj, pens, cands):
    """Targets where every fewest-roads route costs more than a cheapest route."""
    _, mc = fewest_roads_cost(adj, pens, 0)
    d = dijkstra(adj, pens, 0)
    return [t for t in cands if mc[t] > d[t]]


def cut_target(rng, V, roads, types):
    """Corridor: find a shelter/hospital whose route from the HQ crosses a
    bridge; return (target, road_no of that bridge)."""
    adj = build_adj(V, roads)
    dist, order = bfs(adj, 0)
    parent = [None] * V
    for u in order:
        for v, _ in adj[u]:
            if dist[v] == dist[u] + 1 and parent[v] is None:
                parent[v] = u
    index = {(min(u, v), max(u, v)): no for no, (u, v, _, _) in enumerate(roads)}
    cands = sorted((v for v in range(1, V) if types[v] in "SH"), key=lambda v: -dist[v])
    for t in cands[:6]:
        path, x = [], t
        while x != 0:
            path.append(index[(min(x, parent[x]), max(x, parent[x]))])
            x = parent[x]
        rng.shuffle(path)
        for no in path:
            d2, _ = bfs(build_adj(V, roads, skip={no}), 0)
            if d2[t] < 0:
                return t, no
    return None


def build_network(rng, V, sc, tier, need_gap):
    for _ in range(5000):
        if sc == 5:
            edges = corridor_edges(rng, V)
        else:
            window = V if tier == "S" else rng.randint(3, 8)
            lo, hi = DEGREE[sc]
            edges = generic_edges(rng, V, lo, hi, window)
            if not degree_ok(V, len(edges), sc):
                continue
        types, pens = assign_types_penalties(rng, V, sc)
        roads = make_roads(rng, edges, sc)
        adj = build_adj(V, roads)
        cands = [v for v in range(1, V) if types[v] in "SH"]
        nw = rng.randint(3, 5) if sc in (1, 3, 5) else rng.randint(2, 5)
        forced, first = (), None
        if sc == 5:
            found = cut_target(rng, V, roads, types)
            if found is None:
                continue
            first, bridge = found
            forced = (bridge,)
        elif need_gap:
            gaps = gap_targets(adj, pens, cands)
            if not gaps:
                continue
            first = rng.choice(gaps)
        else:
            first = rng.choice(cands)
        others = rng.sample([c for c in cands if c != first], 2)
        waves = make_waves(rng, len(roads), nw, forced)
        return dict(types=types, pens=pens, roads=roads, waves=waves, targets=[first] + others)
    raise RuntimeError("network generation failed")
