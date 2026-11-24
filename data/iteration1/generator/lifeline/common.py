


# It holds the size ranges of each tier (S, M, L), the random-number setup, and graph and text tools.
# All randomness comes from the text "LIFELINE|65|case|module": seed 65 is our group number, so running
# the generator again gives exactly the same cases.xlsx, and each module gets its own random numbers.
# Roads: a step from u to v costs the road's minutes plus the penalty of v (the place you arrive at).


import heapq
import random
from collections import deque

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-"
LETTERS = ALPHABET[:26]
DIGITS = ALPHABET[26:36]

# Ranges the generator draws sizes from. Every range lies inside the official
# range of Section 3; tier L is drawn from the lower part of its range so the
# workbook stays a manageable size.
DRAW = {
    "S": dict(crates=(8, 20), V=(6, 12), log=(200, 500), report=(10, 30),
              windows=(8, 20), alarms=(10, 40), sites=(5, 9), stages=(4, 8),
              drum=(5, 14), sensors=(6, 14), safety=(6, 15), rations=(8, 20)),
    "M": dict(crates=(40, 200), V=(30, 150), log=(2000, 6000), report=(30, 150),
              windows=(50, 300), alarms=(200, 1000), sites=(10, 16), stages=(15, 60),
              drum=(40, 200), sensors=(20, 40), safety=(20, 50), rations=(24, 40)),
    "L": dict(crates=(500, 800), V=(500, 800), log=(20000, 32000), report=(200, 400),
              windows=(1000, 1300), alarms=(2000, 2600), sites=(200, 260),
              stages=(100, 140), drum=(500, 700), sensors=(100, 160), safety=(20, 50),
              rations=(50, 100)),
}


def tier_of(k):
    if k < 20:
        return "S"
    if k < 40:
        return "M"
    if k < 46:
        return "L"
    return "X"


def range_tier(k):
    """Tier X uses the ranges of tier L unless a trap overrides them."""
    t = tier_of(k)
    return "L" if t == "X" else t


def scenario_of(k):
    return k % 6 + 1


def case_id(seed, k):
    return f"{seed}-{k:02d}"


def rng_for(seed, k, module):
    return random.Random(f"LIFELINE|{seed}|{k:02d}|{module}")


def draw_size(rng, k, item):
    lo, hi = DRAW[range_tier(k)][item]
    return rng.randint(lo, hi)


# ---------------------------------------------------------------- graphs

def build_adj(V, roads, skip=frozenset()):
    """roads: list of (u, v, minutes, cable); index = road_no."""
    adj = [[] for _ in range(V)]
    for no, (u, v, mins, _cable) in enumerate(roads):
        if no in skip:
            continue
        adj[u].append((v, mins))
        adj[v].append((u, mins))
    return adj


def bfs(adj, src):
    dist = [-1] * len(adj)
    dist[src] = 0
    q = deque([src])
    order = [src]
    while q:
        u = q.popleft()
        for v, _ in adj[u]:
            if dist[v] < 0:
                dist[v] = dist[u] + 1
                q.append(v)
                order.append(v)
    return dist, order


def dijkstra(adj, pen, src):
    """Cost of the step u -> v is minutes + penalty of v."""
    inf = float("inf")
    d = [inf] * len(adj)
    d[src] = 0
    heap = [(0, src)]
    while heap:
        du, u = heapq.heappop(heap)
        if du > d[u]:
            continue
        for v, m in adj[u]:
            nd = du + m + pen[v]
            if nd < d[v]:
                d[v] = nd
                heapq.heappush(heap, (nd, v))
    return d


def fewest_roads_cost(adj, pen, src):
    """Hop distance, and the cheapest cost among routes with the fewest roads."""
    hop, order = bfs(adj, src)
    inf = float("inf")
    mc = [inf] * len(adj)
    mc[src] = 0
    for u in order:
        for v, m in adj[u]:
            if hop[v] == hop[u] + 1 and mc[u] + m + pen[v] < mc[v]:
                mc[v] = mc[u] + m + pen[v]
    return hop, mc


# ---------------------------------------------------------------- strings

def count_overlapping(text, pat):
    c = 0
    i = text.find(pat)
    while i != -1:
        c += 1
        i = text.find(pat, i + 1)
    return c


def edit_distance(a, b):
    """Levenshtein distance, Myers/Hyyro bit-parallel algorithm (global variant)."""
    if not a:
        return len(b)
    if not b:
        return len(a)
    m = len(a)
    full = (1 << m) - 1
    top = 1 << (m - 1)
    peq = {}
    for i, ch in enumerate(a):
        peq[ch] = peq.get(ch, 0) | (1 << i)
    pv, mv, score = full, 0, m
    for ch in b:
        eq = peq.get(ch, 0)
        xv = eq | mv
        xh = (((eq & pv) + pv) ^ pv) | eq
        ph = mv | (~(xh | pv) & full)
        mh = pv & xh
        if ph & top:
            score += 1
        elif mh & top:
            score -= 1
        ph = ((ph << 1) | 1) & full
        mh = (mh << 1) & full
        pv = mh | (~(xv | ph) & full)
        mv = ph & xv
    return score


def manhattan(p, q):
    return abs(p[0] - q[0]) + abs(p[1] - q[1])
