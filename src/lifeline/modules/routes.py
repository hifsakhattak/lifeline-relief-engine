"""Module B - route planning on today's map.

Problem: V locations, E roads, source HQ (0), today's blocked roads. The step
u -> v costs minutes(u, v) + penalty(v) (directed). Output: a cheapest route and
its cost or "no route"; the set of reachable locations; the fewest-roads route
(BFS level by level, neighbours in ascending id).

Primary : Dijkstra with our own binary heap, O((V + E) log V).
Baseline: Bellman-Ford, O(VE) (with early stop when a pass changes nothing).
Rule of thumb compared in the campaign: the cost of the fewest-roads route.
"""
from ..structures import MinHeap, Ops
from ..validation import check_network

INF = float("inf")


def build_adjacency(V, roads, blocked=()):
    """adj[u] = [(v, minutes, road_no)] sorted by v then road_no; blocked roads left out."""
    blocked = set(blocked)
    adj = [[] for _ in range(V)]
    for r in roads:
        no, u, v, m = r[0], r[1], r[2], r[3]
        if no in blocked:
            continue
        adj[u].append((v, m, no))
        adj[v].append((u, m, no))
    for lst in adj:
        lst.sort()
    return adj


def dijkstra(adj, penalties, source=0):
    V = len(adj)
    dist = [INF] * V
    parent = [-1] * V
    done = [False] * V
    dist[source] = 0
    heap = MinHeap()
    heap.push((0, source), source)
    visited = edges = relax_try = relax_ok = 0
    while len(heap):
        (d, u), _ = heap.pop()
        if done[u]:
            continue
        done[u] = True
        visited += 1
        for v, m, _no in adj[u]:
            edges += 1
            if done[v]:
                continue
            relax_try += 1
            nd = d + m + penalties[v]
            if nd < dist[v]:
                dist[v] = nd
                parent[v] = u
                relax_ok += 1
                heap.push((nd, v), v)
    ops = Ops(nodes_visited=visited, edges_examined=edges, relaxations_attempted=relax_try,
              relaxations_done=relax_ok)
    ops.update(heap.stats())
    return dist, parent, ops


def bellman_ford(adj, penalties, source=0):
    V = len(adj)
    dist = [INF] * V
    parent = [-1] * V
    dist[source] = 0
    passes = relax_try = relax_ok = 0
    for _ in range(V - 1):
        passes += 1
        changed = False
        for u in range(V):
            du = dist[u]
            if du == INF:
                continue
            for v, m, _no in adj[u]:
                relax_try += 1
                nd = du + m + penalties[v]
                if nd < dist[v]:
                    dist[v] = nd
                    parent[v] = u
                    relax_ok += 1
                    changed = True
        if not changed:
            break
    return dist, parent, Ops(passes=passes, relaxations_attempted=relax_try, relaxations_done=relax_ok)


def bfs(adj, source=0):
    """Fewest roads: explore level by level, neighbours in ascending id."""
    V = len(adj)
    hops = [-1] * V
    parent = [-1] * V
    hops[source] = 0
    queue = [source]
    head = visited = edges = 0
    while head < len(queue):
        u = queue[head]
        head += 1
        visited += 1
        for v, _m, _no in adj[u]:
            edges += 1
            if hops[v] < 0:
                hops[v] = hops[u] + 1
                parent[v] = u
                queue.append(v)
    return hops, parent, Ops(nodes_visited=visited, edges_examined=edges, queue_operations=2 * len(queue))


def path_to(parent, source, target):
    if target == source:
        return [source]
    if parent[target] < 0:
        return None
    path = [target]
    while path[-1] != source:
        path.append(parent[path[-1]])
    return path[::-1]


def route_cost(path, adj, penalties):
    """Cost of a given route: for each step the cheapest open road between the two ends."""
    total = 0
    for a, b in zip(path, path[1:]):
        m = min(m for v, m, _no in adj[a] if v == b)
        total += m + penalties[b]
    return total


ALGORITHMS = {"dijkstra": dijkstra, "bellman_ford": bellman_ford}


def solve(V, roads, penalties, target, blocked=(), source=0, algorithm="dijkstra"):
    check_network(V, roads, penalties, source, blocked)
    adj = build_adjacency(V, roads, blocked)
    dist, parent, ops = ALGORITHMS[algorithm](adj, penalties, source)
    hops, bparent, bops = bfs(adj, source)
    reachable = [v for v in range(V) if hops[v] >= 0]
    res = {"algorithm": algorithm, "reachable": reachable, "ops": ops, "bfs_ops": bops}
    if hops[target] < 0:
        res.update(reached=False, route=None, cost=None, fewest_route=None, fewest_cost=None)
        return res
    route = path_to(parent, source, target)
    fewest = path_to(bparent, source, target)
    res.update(reached=True, route=route, cost=dist[target], fewest_route=fewest,
               fewest_cost=route_cost(fewest, adj, penalties))
    return res
