# validate.py - checks cases.xlsx against Section 4 of the manual (written up by Hifsa Khattak).


# It shares no code with the generator and recomputes everything itself: KMP for pattern counts,

# DP for edit distance, knapsack and windows, Held-Karp for the shortest tour, BFS and Dijkstra

# for the map. It prints PASS or the broken rules (V1-V8) for every case, plus a summary.



"""LIFELINE validator.

    python validator/validate.py cases.xlsx            # full workbook (50 cases)
    python validator/validate.py some.xlsx --partial   # a subset of cases (tests)

Recomputes everything from the raw rows and never trusts a stored field.
Prints PASS or the broken rules (V1..V8) for every case, then the
workbook-level checks. Exit code 0 only if everything passes.

This file is written independently of the generator: it shares no code with it.
"""
import argparse
import bisect
import hashlib
import os
import heapq
import re
import sys
import zipfile
from collections import Counter, deque

from openpyxl import load_workbook

ALPHABET = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-")

SHEETS = [
    ("cases", ["case_id", "group_seed", "case_no", "tier", "scenario", "capacity", "target_0",
               "target_1", "target_2", "edit_bound", "tour_length", "sensor_nodes", "sensor_k",
               "safety_vars", "rations_target"]),
    ("crates", ["case_id", "crate_id", "cat", "weight", "value", "expiry", "serial"]),
    ("locations", ["case_id", "loc_id", "type", "penalty"]),
    ("roads", ["case_id", "road_no", "u", "v", "minutes", "cable"]),
    ("waves", ["case_id", "wave_no", "road_no"]),
    ("radio_log", ["case_id", "part", "text"]),
    ("radio_patterns", ["case_id", "pattern_no", "pattern", "count"]),
    ("radio_reports", ["case_id", "report_a", "report_b"]),
    ("windows", ["case_id", "window_id", "start", "finish", "value"]),
    ("incidents", ["case_id", "alarm_id", "tick", "priority"]),
    ("sites", ["case_id", "site_no", "x", "y"]),
    ("tour", ["case_id", "step", "site_no"]),
    ("pipeline_dims", ["case_id", "idx", "dim"]),
    ("drum_prices", ["case_id", "length", "price"]),
    ("sensor_edges", ["case_id", "u", "v"]),
    ("sensor_cover", ["case_id", "node"]),
    ("safety_rules", ["case_id", "rule_no", "lit_1", "lit_2", "lit_3"]),
    ("safety_planted", ["case_id", "switch", "value"]),
    ("rations", ["case_id", "item", "value", "planted"]),
    ("claims", ["case_id", "cargo_opt", "window_count_opt", "window_value_opt", "drum_opt",
                "tour_opt", "cover_min"]),
]
CATEGORIES = [
    ("V1", "sheets, headers, sort order, case ids, tier and scenario"),
    ("V2", "sizes and values inside their ranges"),
    ("V3", "unique / consecutive ids and valid references"),
    ("V4", "network connected before closures; waves disjoint and sized"),
    ("V5", "pattern counts, edit_bound, log parts, tier-S claims"),
    ("V6", "planted tour, cover, assignment and ration selection"),
    ("V7", "signature rules (cases 0-45) and variety rules"),
    ("V8", "trap rules (cases 46-49)"),
]
TEXT_COLS = {"case_id", "tier", "type", "text", "pattern", "report_a", "report_b"}

# Official ranges of Section 3.
SPEC = {
    "S": dict(crates=(8, 20), V=(6, 12), log=(200, 500), report=(10, 30), windows=(8, 20),
              alarms=(10, 40), sites=(5, 9), stages=(4, 8), drum=(5, 14), sensors=(6, 14),
              safety=(6, 15), rations=(8, 20)),
    "M": dict(crates=(40, 200), V=(30, 150), log=(2000, 10000), report=(30, 150),
              windows=(50, 300), alarms=(200, 1000), sites=(10, 16), stages=(15, 60),
              drum=(40, 200), sensors=(20, 40), safety=(20, 50), rations=(24, 40)),
    "L": dict(crates=(500, 1500), V=(500, 2000), log=(20000, 100000), report=(200, 1000),
              windows=(1000, 3000), alarms=(2000, 5000), sites=(200, 500), stages=(100, 300),
              drum=(500, 2000), sensors=(100, 400), safety=(20, 50), rations=(50, 100)),
}
TRAP_OVERRIDE = {46: {"crates": (1500, 3000)}, 47: {"crates": (12, 60)},
                 48: {"V": (1500, 3000)}, 49: {"log": (50000, 100000)}}


def expected_tier(k):
    return "S" if k < 20 else "M" if k < 40 else "L" if k < 46 else "X"


def ranges(k):
    t = expected_tier(k)
    r = dict(SPEC["L" if t == "X" else t])
    r.update(TRAP_OVERRIDE.get(k, {}))
    return r


class Fail(Exception):
    pass


# ======================================================================= algorithms
def kmp_count(text, pat):
    """Occurrences of pat in text, overlaps included (Knuth-Morris-Pratt)."""
    m = len(pat)
    fail = [0] * m
    j = 0
    for i in range(1, m):
        while j and pat[i] != pat[j]:
            j = fail[j - 1]
        if pat[i] == pat[j]:
            j += 1
        fail[i] = j
    count = j = 0
    for ch in text:
        while j and ch != pat[j]:
            j = fail[j - 1]
        if ch == pat[j]:
            j += 1
        if j == m:
            count += 1
            j = fail[j - 1]
    return count


def levenshtein(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def knapsack(items, cap):
    best = [0] * (cap + 1)
    for w, v in items:
        for x in range(cap, w - 1, -1):
            if best[x - w] + v > best[x]:
                best[x] = best[x - w] + v
    return best[cap]


def greedy_density(items, cap):
    """items: (crate_id, weight, value). Decreasing value/kg, ties by crate_id."""
    import functools

    def cmp(a, b):
        l, r = a[2] * b[1], b[2] * a[1]
        if l != r:
            return -1 if l > r else 1
        return -1 if a[0] < b[0] else 1

    left = cap
    tot = 0
    for cid, w, v in sorted(items, key=functools.cmp_to_key(cmp)):
        if w <= left:
            left -= w
            tot += v
    return tot


def interval_count(wins):
    tot, last = 0, -1
    for s, f, _ in sorted(wins, key=lambda x: x[1]):
        if s >= last:
            tot += 1
            last = f
    return tot


def interval_value(wins):
    ws = sorted(wins, key=lambda x: x[1])
    fins = [w[1] for w in ws]
    best = [0] * (len(ws) + 1)
    for i, (s, f, v) in enumerate(ws, 1):
        p = bisect.bisect_right(fins, s, 0, i - 1)
        best[i] = max(best[i - 1], best[p] + v)
    return best[-1]


def rod_cut(prices):
    L = len(prices)
    best = [0] * (L + 1)
    for x in range(1, L + 1):
        best[x] = max(prices[j - 1] + best[x - j] for j in range(1, x + 1))
    return best[L]


def manh(p, q):
    return abs(p[0] - q[0]) + abs(p[1] - q[1])


def held_karp(pts):
    n = len(pts)
    if n == 1:
        return 0
    INF = float("inf")
    full = 1 << (n - 1)
    dp = [[INF] * n for _ in range(full)]
    for j in range(1, n):
        dp[1 << (j - 1)][j] = manh(pts[0], pts[j])
    for mask in range(1, full):
        for j in range(1, n):
            cur = dp[mask][j]
            if cur == INF or not mask & (1 << (j - 1)):
                continue
            for t in range(1, n):
                if mask & (1 << (t - 1)):
                    continue
                nm = mask | (1 << (t - 1))
                c = cur + manh(pts[j], pts[t])
                if c < dp[nm][t]:
                    dp[nm][t] = c
    return min(dp[full - 1][j] + manh(pts[j], pts[0]) for j in range(1, n))


def min_cover(n, edges):
    best = n
    masks = [(1 << u) | (1 << v) for u, v in edges]
    for s in range(1 << n):
        pc = bin(s).count("1")
        if pc < best and all(s & m for m in masks):
            best = pc
    return best


def nn_tour_length(pts):
    n = len(pts)
    seen = [False] * n
    seen[0] = True
    cur, tot = 0, 0
    for _ in range(n - 1):
        best, bd = None, None
        for j in range(n):
            if not seen[j]:
                d = manh(pts[cur], pts[j])
                if bd is None or d < bd:
                    best, bd = j, d
        seen[best] = True
        tot += bd
        cur = best
    return tot + manh(pts[cur], pts[0])


def adjacency(V, roads, skip=frozenset()):
    adj = [[] for _ in range(V)]
    for no, u, v, m in roads:
        if no in skip:
            continue
        adj[u].append((v, m))
        adj[v].append((u, m))
    return adj


def bfs(adj, src):
    d = [-1] * len(adj)
    d[src] = 0
    q = deque([src])
    order = [src]
    while q:
        u = q.popleft()
        for v, _ in adj[u]:
            if d[v] < 0:
                d[v] = d[u] + 1
                q.append(v)
                order.append(v)
    return d, order


def dijkstra(adj, pen, src):
    INF = float("inf")
    d = [INF] * len(adj)
    d[src] = 0
    h = [(0, src)]
    while h:
        du, u = heapq.heappop(h)
        if du > d[u]:
            continue
        for v, m in adj[u]:
            nd = du + m + pen[v]
            if nd < d[v]:
                d[v] = nd
                heapq.heappush(h, (nd, v))
    return d


def fewest_cost(adj, pen, src):
    hop, order = bfs(adj, src)
    INF = float("inf")
    mc = [INF] * len(adj)
    mc[src] = 0
    for u in order:
        for v, m in adj[u]:
            if hop[v] == hop[u] + 1:
                mc[v] = min(mc[v], mc[u] + m + pen[v])
    return mc


def strict_overlaps(wins):
    starts = sorted(w[0] for w in wins)
    fins = sorted(w[1] for w in wins)
    return sum(bisect.bisect_left(starts, f) - bisect.bisect_right(fins, s) - 1
               for s, f, _ in wins)


def block_coverage(log):
    """Largest share of the log covered by runs (2+ copies) of one block of
    length 1..8. Candidate block for each length: its most frequent substring."""
    best = 0
    for p in range(1, 9):
        if len(log) < p:
            break
        cnt = Counter(log[i:i + p] for i in range(0, len(log) - p + 1))
        blk = cnt.most_common(1)[0][0]
        covered = sum(len(m.group(0)) for m in re.finditer("(?:" + re.escape(blk) + "){2,}", log))
        best = max(best, covered)
    return best


# ======================================================================= loading
def load(path):
    wb = load_workbook(path, read_only=True, data_only=False)
    data = {}
    for ws in wb.worksheets:
        rows = list(ws.iter_rows(values_only=True))
        data[ws.title] = rows
    names = wb.sheetnames
    wb.close()
    return names, data


def check_structure(names, data, problems):
    want = [s for s, _ in SHEETS]
    if names != want:
        problems.append(f"[V1] sheets are {names}, expected exactly {want}")
    tables = {}
    for sheet, header in SHEETS:
        rows = data.get(sheet)
        if rows is None:
            tables[sheet] = []
            continue
        if not rows or list(rows[0]) != header:
            problems.append(f"[V1] sheet {sheet}: header {list(rows[0]) if rows else None} != {header}")
            tables[sheet] = []
            continue
        body = []
        for i, r in enumerate(rows[1:], start=2):
            r = tuple(r)
            if all(x is None for x in r):
                problems.append(f"[V1] sheet {sheet}: empty row {i}")
                continue
            if len(r) != len(header):
                problems.append(f"[V1] sheet {sheet}: row {i} has {len(r)} cells")
                continue
            for name, val in zip(header, r):
                if name in TEXT_COLS:
                    if not isinstance(val, str):
                        problems.append(f"[V2] sheet {sheet} row {i}: {name} is not text")
                    elif not val.isascii():
                        problems.append(f"[V2] sheet {sheet} row {i}: {name} is not plain ASCII")
                elif type(val) is not int:
                    problems.append(f"[V2] sheet {sheet} row {i}: {name}={val!r} is not an integer")
            if any(isinstance(x, str) and x.startswith("=") for x in r):
                problems.append(f"[V1] sheet {sheet} row {i}: formula")
            body.append(r)
        tables[sheet] = body
    return tables


# ======================================================================= per case
def check_case(cid, k, T, problems):
    """T: sheet -> list of rows (case_id first) of this case. Appends '[Vx] msg'."""
    cur = ["cases"]                      # sheet currently being checked (for messages)

    def bad(tag, msg):
        problems.append(f"[{tag}] sheet {cur[0]}: {msg}")

    tier = expected_tier(k)
    R = ranges(k)
    (_, gseed, case_no, tier_f, sc_f, cap, t0, t1, t2, edit_bound, tour_len, n_sens, sens_k,
     n_vars, rat_target) = T["cases"][0]
    sc = k % 6 + 1

    def in_range(tag, what, val, lo_hi):
        lo, hi = lo_hi
        if not (lo <= val <= hi):
            bad(tag, f"{what} = {val} outside {lo}..{hi}")

    def consecutive(tag, what, ids, start):
        if ids != list(range(start, start + len(ids))):
            bad(tag, f"{what} not consecutive from {start}")

    # ---------------- crates
    cur[0] = "crates"
    crates = [r[1:] for r in T["crates"]]
    n = len(crates)
    in_range("V2", "number of crates", n, R["crates"])
    consecutive("V3", "crate_id", [c[0] for c in crates], 1)
    for cid_, cat, w, v, e, ser in crates:
        if not (0 <= cat <= 4): bad("V2", f"crate {cid_}: cat {cat}")
        if not (1 <= w <= 20): bad("V2", f"crate {cid_}: weight {w} outside 1..20")
        if not (10 <= v <= 100): bad("V2", f"crate {cid_}: value {v} outside 10..100")
        if not (0 <= e <= 999): bad("V2", f"crate {cid_}: expiry {e} outside 0..999")
        if not (10_000_000 <= ser <= 99_999_999): bad("V2", f"crate {cid_}: serial {ser} not 8 digits")
    if len({c[5] for c in crates}) != n:
        bad("V3", "serials are not distinct")
    W = sum(c[2] for c in crates)
    if not (cap >= 1 and 10 * cap >= W and 10 * cap <= 7 * W):
        bad("V2", f"capacity {cap} not 10%..70% of total weight {W}")
    cats = Counter(c[1] for c in crates)

    # ---------------- network
    cur[0] = "locations"
    locs = [r[1:] for r in T["locations"]]
    V = len(locs)
    in_range("V2", "number of locations V", V, R["V"])
    consecutive("V3", "loc_id", [l[0] for l in locs], 0)
    types = [l[1] for l in locs]
    pens = [l[2] for l in locs]
    for lid, ty, p in locs:
        if ty not in ("D", "S", "H", "J"): bad("V2", f"location {lid}: type {ty!r}")
        if p not in (0, 1, 2, 4, 6): bad("V2", f"location {lid}: penalty {p}")
    if not locs or types[0] != "D" or pens[0] != 0:
        bad("V2", "location 0 (HQ) must be type D with penalty 0")
    if "S" not in types or "H" not in types:
        bad("V2", "needs at least one shelter and one hospital")
    roads = [r[1:] for r in T["roads"]]
    cur[0] = "roads"
    E = len(roads)
    if not (V - 1 <= E <= 3 * V):
        bad("V2", f"E = {E} outside V-1..3V")
    consecutive("V3", "road_no", [r[0] for r in roads], 0)
    pairs = set()
    clean_roads = []
    for no, u, v, m, cab in roads:
        if not (0 <= u < V and 0 <= v < V):
            bad("V3", f"road {no}: end {u}-{v} is not a location")
            continue
        if not u < v: bad("V3", f"road {no}: u={u} not < v={v}")
        if (u, v) in pairs: bad("V3", f"road {no}: repeated pair {u}-{v}")
        pairs.add((u, v))
        if not (1 <= m <= 60): bad("V2", f"road {no}: minutes {m} outside 1..60")
        if not (1 <= cab <= 100): bad("V2", f"road {no}: cable {cab} outside 1..100")
        clean_roads.append((no, u, v, m))
    targets = [t0, t1, t2]
    cur[0] = "cases"
    if len(set(targets)) != 3:
        bad("V3", f"targets {targets} not distinct")
    for t in targets:
        if not (0 < t < V) or types[t] not in ("S", "H"):
            bad("V3", f"target {t} is not an existing shelter/hospital other than the HQ")
    adj = adjacency(V, clean_roads) if V else []
    cur[0] = "roads"
    if V:
        dist, _ = bfs(adj, 0)
        if min(dist) < 0:
            bad("V4", "network is not connected before closures")
    waves = {}
    cur[0] = "waves"
    for _, wno, rno in T["waves"]:
        waves.setdefault(wno, []).append(rno)
    consecutive("V3", "wave_no", sorted(waves), 0)
    if not (2 <= len(waves) <= 5):
        bad("V2", f"{len(waves)} closure waves, expected 2..5")
    seen_w = set()
    limit = max(1, E // 4)
    for wno, lst in waves.items():
        if not (1 <= len(lst) <= limit):
            bad("V4", f"wave {wno} has {len(lst)} roads, limit 1..{limit}")
        for rno in lst:
            if not (0 <= rno < E): bad("V3", f"wave {wno}: road {rno} does not exist")
            if rno in seen_w: bad("V4", f"road {rno} is in more than one wave")
            seen_w.add(rno)

    # ---------------- radio
    cur[0] = "radio_log"
    parts = [r[1:] for r in T["radio_log"]]
    consecutive("V5", "radio_log part", [p[0] for p in parts], 1)
    for no, text in parts:
        if not text or len(text) > 10000:
            bad("V5", f"log part {no} has {len(text) if text else 0} symbols (1..10000)")
    log = "".join(p[1] or "" for p in parts)
    in_range("V2", "log length", len(log), R["log"])
    if set(log) - ALPHABET:
        bad("V2", f"log has symbols outside the alphabet: {sorted(set(log) - ALPHABET)[:5]}")
    pats = [r[1:] for r in T["radio_patterns"]]
    cur[0] = "radio_patterns"
    if [p[0] for p in pats] != list(range(6)):
        bad("V3", "pattern_no must be 0..5")
    occurring = 0
    for (pno, pat, cnt), L in zip(pats, (2, 4, 8, 12, 20, 40)):
        if len(pat) != L:
            bad("V2", f"pattern {pno} has length {len(pat)}, expected {L}")
            continue
        if set(pat) - ALPHABET:
            bad("V2", f"pattern {pno} has symbols outside the alphabet")
        true = kmp_count(log, pat)
        if true != cnt:
            bad("V5", f"pattern {pno} count {cnt} but log has {true}")
        occurring += true > 0
    if len(pats) == 6 and not (occurring >= 2 and occurring <= 5):
        bad("V5", f"{occurring} patterns occur; need at least two that occur and one that does not")
    cur[0] = "radio_reports"
    if len(T["radio_reports"]) != 1:
        bad("V3", "radio_reports needs exactly one row")
    else:
        _, ra, rb = T["radio_reports"][0]
        in_range("V2", "report_a length", len(ra), R["report"])
        in_range("V2", "report_b length", len(rb), R["report"])
        if (set(ra) | set(rb)) - ALPHABET:
            bad("V2", "report has symbols outside the alphabet")
        ed = levenshtein(ra, rb)
        if not (ed <= edit_bound <= len(ra) + len(rb)):
            bad("V5", f"edit_bound {edit_bound} not in [true distance {ed}, {len(ra) + len(rb)}]")

    # ---------------- windows
    cur[0] = "windows"
    wins_rows = [r[1:] for r in T["windows"]]
    in_range("V2", "number of windows", len(wins_rows), R["windows"])
    consecutive("V3", "window_id", [w[0] for w in wins_rows], 1)
    wins = []
    for wid, s, f, v in wins_rows:
        if not (0 <= s < f <= 1440): bad("V2", f"window {wid}: start {s}, finish {f}")
        if not (5 <= f - s <= 480): bad("V2", f"window {wid}: duration {f - s} outside 5..480")
        if not (1 <= v <= 100): bad("V2", f"window {wid}: value {v} outside 1..100")
        wins.append((s, f, v))
    if len(wins) >= 8:
        starts = Counter(w[0] for w in wins)
        touching = sum(starts[w[1]] for w in wins)
        if touching < 2:
            bad("V2", f"only {touching} touching pairs of windows (need 2)")

    # ---------------- incidents
    cur[0] = "incidents"
    al = [r[1:] for r in T["incidents"]]
    in_range("V2", "number of alarms", len(al), R["alarms"])
    consecutive("V3", "alarm_id", [a[0] for a in al], 1)
    if al and al[0][1] != 0:
        bad("V2", "first alarm tick must be 0")
    for i in range(1, len(al)):
        if al[i][1] < al[i - 1][1]:
            bad("V2", f"alarm {al[i][0]}: tick decreases")
            break
    prios = [a[2] for a in al]
    for aid, tk, p in al:
        if not (1 <= p <= 10): bad("V2", f"alarm {aid}: priority {p} outside 1..10")
        if tk < 0: bad("V2", f"alarm {aid}: negative tick")
    last_tick = al[-1][1] if al else 0
    if tier in ("M", "L", "X") and al:
        if not (5 * len(al) >= 6 * (last_tick + 1) and 5 * len(al) <= 9 * (last_tick + 1)):
            bad("V2", f"alarms per tick {len(al) / (last_tick + 1):.3f} outside 1.2..1.8")
        if len(set(prios)) < 6 or 1 not in prios:
            bad("V2", "need at least 6 distinct priorities including 1")

    # ---------------- sites and tour
    cur[0] = "sites"
    sites = [r[1:] for r in T["sites"]]
    in_range("V2", "number of sites", len(sites), R["sites"])
    consecutive("V3", "site_no", [s[0] for s in sites], 0)
    pts = [(s[1], s[2]) for s in sites]
    for no, x, y in sites:
        if not (0 <= x <= 999 and 0 <= y <= 999): bad("V2", f"site {no}: ({x},{y}) outside 0..999")
    if len(set(pts)) != len(pts):
        bad("V2", "two sites are equal")
    tour = [r[1:] for r in T["tour"]]
    cur[0] = "tour"
    consecutive("V3", "tour step", [t[0] for t in tour], 0)
    order = [t[1] for t in tour]
    if sorted(order) != list(range(len(pts))) or not order or order[0] != 0:
        bad("V6", "tour is not a permutation of all sites starting at site 0")
    else:
        length = sum(manh(pts[order[i]], pts[order[(i + 1) % len(order)]]) for i in range(len(order)))
        if length != tour_len:
            bad("V6", f"tour_length {tour_len} but planted tour has length {length}")
        if tier in ("L", "X") and length > nn_tour_length(pts):
            bad("V6", "planted tour is longer than the nearest-neighbour tour")

    # ---------------- pipeline and drum
    cur[0] = "pipeline_dims"
    dims = [r[1:] for r in T["pipeline_dims"]]
    consecutive("V3", "pipeline idx", [d[0] for d in dims], 0)
    in_range("V2", "pipeline stages", len(dims) - 1, R["stages"])
    for idx, d in dims:
        if not (2 <= d <= 100): bad("V2", f"pipeline dim {idx} = {d} outside 2..100")
    drum = [r[1:] for r in T["drum_prices"]]
    cur[0] = "drum_prices"
    consecutive("V3", "drum length", [d[0] for d in drum], 1)
    in_range("V2", "drum length L", len(drum), R["drum"])
    prices = [d[1] for d in drum]
    for j, p in drum:
        if not (1 <= p <= 500): bad("V2", f"drum price of length {j} = {p} outside 1..500")
    if prices and all(prices[j - 1] == prices[0] * j for j in range(1, len(prices) + 1)):
        bad("V2", "drum prices are all proportional to length")

    # ---------------- sensors
    cur[0] = "sensor_edges"
    in_range("V2", "sensor_nodes", n_sens, R["sensors"])
    sedges = [r[1:] for r in T["sensor_edges"]]
    seen_e = set()
    for u, v in sedges:
        if not (0 <= u < v < n_sens): bad("V3", f"sensor edge {u}-{v} invalid")
        if (u, v) in seen_e: bad("V3", f"sensor edge {u}-{v} repeated")
        seen_e.add((u, v))
    if len(sedges) < n_sens - 1:
        bad("V2", f"{len(sedges)} sensor edges, need at least n-1 = {n_sens - 1}")
    cover = [r[1] for r in T["sensor_cover"]]
    cur[0] = "sensor_cover"
    if len(cover) != sens_k or len(set(cover)) != len(cover):
        bad("V6", f"sensor_cover has {len(cover)} nodes, sensor_k = {sens_k}")
    if not (2 <= sens_k and 2 * sens_k <= n_sens):
        bad("V2", f"sensor_k {sens_k} outside 2..n/2")
    if any(not (0 <= c < n_sens) for c in cover):
        bad("V3", "cover node does not exist")
    cs = set(cover)
    missed = [(u, v) for u, v in sedges if u not in cs and v not in cs]
    if missed:
        bad("V6", f"planted cover misses edge {missed[0][0]}-{missed[0][1]}")

    # ---------------- safety
    cur[0] = "safety_rules"
    in_range("V2", "safety_vars", n_vars, R["safety"])
    rules = [r[1:] for r in T["safety_rules"]]
    consecutive("V3", "rule_no", [r[0] for r in rules], 1)
    m_rules = len(rules)
    if not (2 * n_vars <= m_rules <= 6 * n_vars):
        bad("V2", f"rules per switch {m_rules}/{n_vars} outside 2.0..6.0")
    planted = [r[1:] for r in T["safety_planted"]]
    cur[0] = "safety_planted"
    if [p[0] for p in planted] != list(range(1, n_vars + 1)):
        bad("V3", "safety_planted must list switches 1..safety_vars")
    assign = {sw: val for sw, val in planted}
    if any(val not in (0, 1) for val in assign.values()):
        bad("V2", "safety_planted value not 0/1")
    for rno, *lits in rules:
        if any(l == 0 or abs(l) > n_vars for l in lits) or len({abs(l) for l in lits}) != 3:
            bad("V3", f"rule {rno}: literals {lits} invalid")
            continue
        if not any((l > 0) == (assign.get(abs(l)) == 1) for l in lits):
            bad("V6", f"planted assignment breaks rule {rno}")

    # ---------------- rations
    cur[0] = "rations"
    rat = [r[1:] for r in T["rations"]]
    in_range("V2", "ration quantities", len(rat), R["rations"])
    consecutive("V3", "ration item", [r[0] for r in rat], 0)
    for item, v, p in rat:
        if not (1 <= v <= 1000): bad("V2", f"ration {item}: value {v} outside 1..1000")
        if p not in (0, 1): bad("V2", f"ration {item}: planted {p} not 0/1")
    psum = sum(v for _, v, p in rat if p == 1)
    if rat_target <= 0 or psum != rat_target:
        bad("V6", f"planted rations sum to {psum}, rations_target is {rat_target}")

    # ---------------- claims (tier S)
    cur[0] = "claims"
    cl = T["claims"]
    if tier == "S":
        if len(cl) != 1:
            bad("V5", "tier-S case needs exactly one claims row")
        else:
            _, c_cargo, c_wc, c_wv, c_drum, c_tour, c_cover = cl[0]
            truth = dict(cargo_opt=(c_cargo, knapsack([(c[2], c[3]) for c in crates], cap)),
                         window_count_opt=(c_wc, interval_count(wins)),
                         window_value_opt=(c_wv, interval_value(wins)),
                         drum_opt=(c_drum, rod_cut(prices)),
                         tour_opt=(c_tour, held_karp(pts)),
                         cover_min=(c_cover, min_cover(n_sens, sedges)))
            for name, (claimed, real) in truth.items():
                if claimed != real:
                    bad("V5", f"claim {name} = {claimed} but the optimum is {real}")
    elif cl:
        bad("V5", "claims rows are for tier S only")

    # ---------------- V7 signature rules (cases 0..45)
    cur[0] = "signature rules (all sheets of the case)"
    sig = {}
    if k <= 45:
        two_e = 2 * E
        n_waves = len(waves)
        if sc == 1:
            if not (22 * V <= 10 * two_e <= 32 * V): bad("V7", f"study 1: average degree {two_e / V:.2f} not in 2.2..3.2")
            if 10 * sum(1 for p in pens if p >= 2) < 4 * V: bad("V7", "study 1: fewer than 40% locations with penalty >= 2")
            if n_waves < 3: bad("V7", "study 1: fewer than 3 waves")
            if 100 * (cats[0] + cats[1]) < 55 * n: bad("V7", "study 1: food+water crates below 55%")
        elif sc == 2:
            if not (20 * V <= 10 * two_e <= 26 * V): bad("V7", f"study 2: average degree {two_e / V:.2f} not in 2.0..2.6")
            if 100 * (cats[2] + cats[3]) < 45 * n: bad("V7", "study 2: medicine+tool crates below 45%")
            if sum(prios) < 6 * len(prios): bad("V7", "study 2: mean alarm priority below 6.0")
        elif sc == 3:
            if 4 * types.count("S") < V: bad("V7", "study 3: fewer than 25% shelters")
            if n_waves < 3: bad("V7", "study 3: fewer than 3 waves")
            if strict_overlaps(wins) < 2 * len(wins): bad("V7", "study 3: windows overlap fewer than 2 others on average")
            if len(set(log)) < 30: bad("V7", f"study 3: log uses {len(set(log))} symbols (< 30)")
        elif sc == 4:
            if 10 * two_e < 35 * V: bad("V7", f"study 4: average degree {two_e / V:.2f} below 3.5")
            if tier in ("M", "L") and 2 * len(al) < 3 * (last_tick + 1): bad("V7", "study 4: fewer than 1.5 alarms per tick")
            if 10 * cats[4] < n: bad("V7", "study 4: rare crates below 10%")
        elif sc == 5:
            deg = [0] * V
            for _, u, v, _ in clean_roads:
                deg[u] += 1
                deg[v] += 1
            if 10 * two_e > 24 * V: bad("V7", f"study 5: average degree {two_e / V:.2f} above 2.4")
            if max(deg) > 4: bad("V7", "study 5: a location has more than 4 roads")
            if max(bfs(adj, 0)[0]) < V // 4: bad("V7", "study 5: farthest location closer than floor(V/4) roads")
            if n_waves < 3: bad("V7", "study 5: fewer than 3 waves")
            d2, _ = bfs(adjacency(V, clean_roads, skip=seen_w), 0)
            if all(d2[t] >= 0 for t in targets if 0 <= t < V): bad("V7", "study 5: all waves together leave every target reachable")
        elif sc == 6:
            if 100 * (cats[2] + cats[1]) < 55 * n: bad("V7", "study 6: medicine+water crates below 55%")
            if 2 * sum(1 for c in crates if c[4] <= 300) < n: bad("V7", "study 6: fewer than half the crates expire by hour 300")
            if log and 4 * Counter(log).most_common(1)[0][1] < len(log): bad("V7", "study 6: no symbol is 25% of the log")

    # ---------------- V8 traps
    cur[0] = "trap rules (all sheets of the case)"
    if k == 46:
        fields = {
            "value": [c[3] for c in crates], "weight": [c[2] for c in crates],
            "expiry": [c[4] for c in crates], "serial": [c[5] for c in crates]}
        mono = 0
        for seq in fields.values():
            if all(a <= b for a, b in zip(seq, seq[1:])) or all(a >= b for a, b in zip(seq, seq[1:])):
                mono += 1
        up = all(crates[i][3] * crates[i + 1][2] <= crates[i + 1][3] * crates[i][2] for i in range(n - 1))
        down = all(crates[i][3] * crates[i + 1][2] >= crates[i + 1][3] * crates[i][2] for i in range(n - 1))
        mono += up or down
        if mono < 3: bad("V8", f"trap 46: only {mono} of 5 fields are monotone")
    if k == 47:
        items = [(c[0], c[2], c[3]) for c in crates]
        g, o = greedy_density(items, cap), knapsack([(c[2], c[3]) for c in crates], cap)
        if 10 * g > 6 * o: bad("V8", f"trap 47: greedy reaches {g} of optimum {o} (> 60%)")
    if k == 48:
        d0, _ = bfs(adj, 0)
        far = d0.index(max(d0))
        d1, _ = bfs(adj, far)
        diam = max(d1)
        if diam < 500:
            diam = max(max(bfs(adj, s)[0]) for s in range(V))
        if diam < 500: bad("V8", f"trap 48: longest distance {diam} roads (< 500)")
        mc = fewest_cost(adj, pens, 0)
        dc = dijkstra(adj, pens, 0)
        if not any(2 * mc[t] >= 3 * dc[t] for t in targets if 0 <= t < V):
            bad("V8", "trap 48: no target whose fewest-roads routes cost >= 1.5x the cheapest")
    if k == 49:
        cov = block_coverage(log)
        if 10 * cov < 9 * len(log): bad("V8", f"trap 49: one block covers only {cov}/{len(log)} symbols")
        near = 0
        for _, pat, _ in pats:
            L = len(pat)
            starts = len(log) - L + 1
            # a prefix match at start i <= len(log) - L lies inside log[:-1]
            if starts > 0 and 2 * kmp_count(log[:-1], pat[:-1]) >= starts:
                near += 1
        if near < 4: bad("V8", f"trap 49: only {near} near-miss patterns")

    # numbers used by the variety rules
    sig["greedy_gap"] = tier == "S" and greedy_density([(c[0], c[2], c[3]) for c in crates], cap) \
        < knapsack([(c[2], c[3]) for c in crates], cap)
    if tier == "S" and V and min(bfs(adj, 0)[0]) >= 0:
        mc = fewest_cost(adj, pens, 0)
        dc = dijkstra(adj, pens, 0)
        sig["fewest_gap"] = any(mc[t] > dc[t] for t in targets if 0 < t < V)
    else:
        sig["fewest_gap"] = False
    sig["ratio"] = (m_rules, n_vars)
    sig["modules"] = {
        "crates": (n, crates), "network": (V, (locs, roads)), "waves": (len(T["waves"]), T["waves"]),
        "radio_log": (len(log), log), "reports": (sum(len(x) for x in T["radio_reports"][0][1:]) if T["radio_reports"] else 0,
                                                  T["radio_reports"][0][1:] if T["radio_reports"] else ()),
        "windows": (len(wins), wins), "incidents": (len(al), al), "sites": (len(pts), pts),
        "pipeline": (len(dims), dims), "drum": (len(prices), prices),
        "sensors": (n_sens, sedges), "safety": (m_rules, rules), "rations": (len(rat), rat)}
    return sig


# ======================================================================= main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("workbook")
    ap.add_argument("--partial", action="store_true",
                    help="workbook holds a subset of cases: skip the 50-case and variety checks")
    args = ap.parse_args()

    print(f"Validating {os.path.basename(args.workbook)}{' (partial)' if args.partial else ''}")
    names, data = load(args.workbook)
    book = []
    # merged cells and stored formulas, read straight from the sheet XML inside the .xlsx
    with zipfile.ZipFile(args.workbook) as zf:
        for member in zf.namelist():
            if member.startswith("xl/worksheets/") and member.endswith(".xml"):
                xml = zf.read(member)
                if b"<mergeCell" in xml:
                    book.append(f"[V1] {member}: merged cells")
                if b"<f>" in xml or b"<f " in xml:
                    book.append(f"[V1] {member}: formula cells")
    tables = check_structure(names, data, book)

    cases = tables["cases"]
    by_case = {}
    for sheet, _ in SHEETS:
        for r in tables[sheet]:
            by_case.setdefault(r[0], {}).setdefault(sheet, []).append(r)

    ids = [r[0] for r in cases]
    if len(set(ids)) != len(ids):
        book.append("[V1] case_ids are not distinct")
    if not args.partial and len(ids) != 50:
        book.append(f"[V1] {len(ids)} cases, expected 50")
    seeds = {r[1] for r in cases}
    if len(seeds) > 1:
        book.append("[V1] group_seed differs between cases")
    for cid in by_case:
        if cid not in ids:
            book.append(f"[V3] case_id {cid} used in a sheet but missing from cases")
    if not args.partial:
        want = {f"{cases[0][1]}-{k:02d}" for k in range(50)} if cases else set()
        if set(ids) != want:
            book.append("[V1] case_ids are not group_seed-00 .. group_seed-49")

    # sort order: by case_id, then by the second column
    for sheet, _ in SHEETS:
        rows = tables[sheet]
        keys = [(r[0], r[1:]) for r in rows]
        try:
            if keys != sorted(keys):
                book.append(f"[V1] sheet {sheet}: rows not sorted by case_id then second column")
        except TypeError:
            book.append(f"[V1] sheet {sheet}: mixed types prevent sorting check")

    results, sigs = {}, {}
    for row in cases:
        cid, gseed, k = row[0], row[1], row[2]
        probs = []
        if not (isinstance(cid, str) and re.fullmatch(r"\d+-\d{2}", cid) and type(k) is int
                and cid == f"{gseed}-{k:02d}" and 0 <= k <= 49):
            probs.append(f"[V1] case_id {cid!r} does not match group_seed {gseed} and case_no {k}")
        else:
            if row[3] != expected_tier(k):
                probs.append(f"[V1] tier {row[3]} but case_no {k} is tier {expected_tier(k)}")
            if row[4] != k % 6 + 1:
                probs.append(f"[V1] scenario {row[4]} but case_no {k} is study {k % 6 + 1}")
            T = {s: by_case.get(cid, {}).get(s, []) for s, _ in SHEETS}
            try:
                sigs[cid] = (k, check_case(cid, k, T, probs))
            except Exception as exc:                      # malformed data must not crash us
                probs.append(f"[V2] case could not be checked: {type(exc).__name__}: {exc}")
        results[cid] = probs

    if not args.partial:
        s_cases = [(cid, s) for cid, (k, s) in sigs.items() if k < 20]
        g = sum(1 for _, s in s_cases if s["greedy_gap"])
        f = sum(1 for _, s in s_cases if s["fewest_gap"])
        if g < 5: book.append(f"[V7] variety 1: greedy by value/kg is suboptimal in {g} tier-S cases (< 5)")
        if f < 5: book.append(f"[V7] variety 2: fewest-roads dearer than cheapest in {f} tier-S cases (< 5)")
        ml = [s["ratio"] for _, (k, s) in sigs.items() if 20 <= k <= 45]
        low = sum(1 for m, nv in ml if 10 * m < 35 * nv)
        mid = sum(1 for m, nv in ml if 35 * nv <= 10 * m <= 48 * nv)
        high = sum(1 for m, nv in ml if 10 * m > 48 * nv)
        out = sum(1 for m, nv in ml if not (25 * nv <= 10 * m <= 60 * nv))
        if len(ml) != 26 or out or low < 5 or mid < 8 or high < 5:
            book.append(f"[V7] variety 3: M/L rule ratios low={low} mid={mid} high={high} outside={out}")
        seen = {}
        for cid, (k, s) in sigs.items():
            for mod, (size, content) in s["modules"].items():
                if size < 8:
                    continue
                h = hashlib.sha256(repr(content).encode()).hexdigest()
                if (mod, h) in seen:
                    book.append(f"[V7] variety 4: module {mod} of {cid} equals that of {seen[(mod, h)]}")
                seen[(mod, h)] = cid
        print(f"variety: greedy-gap S cases {g}, fewest-roads-gap S cases {f}, "
              f"M/L rule ratios low/mid/high {low}/{mid}/{high}")

    n_pass = 0
    for cid in ids:
        probs = results.get(cid, [])
        k = sigs.get(cid, (None,))[0]
        label = f"case {cid}" + (f" (tier {expected_tier(k)}, study {k % 6 + 1})" if k is not None else "")
        if probs:
            print(f"{label}: FAIL")
            for p in probs:
                print(f"    {p}")
        else:
            n_pass += 1
            print(f"{label}: PASS")
    if book:
        print("workbook: FAIL")
        for p in book:
            print(f"    {p}")
    else:
        print("workbook: PASS")
    # one line per validation category: how many problems of that kind were found
    print("Summary by check category:")
    all_probs = [p for cid in ids for p in results.get(cid, [])] + book
    for tag, what in CATEGORIES:
        hits = [p for p in all_probs if p.startswith(f"[{tag}]")]
        n_cases = sum(1 for cid in ids if any(p.startswith(f"[{tag}]") for p in results.get(cid, [])))
        state = "PASS" if not hits else f"FAIL ({len(hits)} problems in {n_cases} cases" + \
            (", plus workbook-level" if any(p.startswith(f"[{tag}]") for p in book) else "") + ")"
        print(f"  {tag} {what:<62} {state}")
    ok = n_pass == len(ids) and not book
    print(f"RESULT: {'PASS' if ok else 'FAIL'} ({n_pass}/{len(ids)} cases pass, "
          f"{len(book)} workbook problems)")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
