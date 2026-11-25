"""Data structures written from first principles and shared by the modules.

Every structure keeps its own operation counts so that the modules can report
them (Section 7.3): comparisons and moves for the heap and the sort, find steps
and unions for the union-find.
"""


class Ops(dict):
    """Operation counter: a dict of name -> count that adds up with +=."""

    def add(self, name, k=1):
        self[name] = self.get(name, 0) + k

    def merge(self, other, prefix=""):
        for k, v in other.items():
            self.add(prefix + k, v)
        return self


# ----------------------------------------------------------------------------- binary heap
class MinHeap:
    """Binary min-heap of (key, item) pairs. Keys are tuples, so a total order
    (with an id as the last key part) gives deterministic results.
    Counts key comparisons and element moves (a swap counts as 2 moves)."""

    __slots__ = ("a", "comparisons", "moves", "pushes", "pops")

    def __init__(self):
        self.a = []
        self.comparisons = 0
        self.moves = 0
        self.pushes = 0
        self.pops = 0

    def __len__(self):
        return len(self.a)

    def push(self, key, item=None):
        a = self.a
        a.append((key, item))
        self.pushes += 1
        i = len(a) - 1
        while i > 0:
            p = (i - 1) >> 1
            self.comparisons += 1
            if a[i][0] < a[p][0]:
                a[i], a[p] = a[p], a[i]
                self.moves += 2
                i = p
            else:
                break

    def peek(self):
        return self.a[0]

    def pop(self):
        a = self.a
        if not a:
            raise IndexError("pop from empty heap")
        self.pops += 1
        top = a[0]
        last = a.pop()
        if a:
            a[0] = last
            self.moves += 1
            n = len(a)
            i = 0
            while True:
                left = 2 * i + 1
                if left >= n:
                    break
                child = left
                right = left + 1
                if right < n:
                    self.comparisons += 1
                    if a[right][0] < a[left][0]:
                        child = right
                self.comparisons += 1
                if a[child][0] < a[i][0]:
                    a[i], a[child] = a[child], a[i]
                    self.moves += 2
                    i = child
                else:
                    break
        return top

    def stats(self):
        return {"heap_comparisons": self.comparisons, "heap_moves": self.moves,
                "heap_pushes": self.pushes, "heap_pops": self.pops}


# ----------------------------------------------------------------------------- merge sort
def merge_sort(items, key, ops=None):
    """Stable merge sort by key(item) ascending. Counts key comparisons and
    element moves (every write into the output counts as one move)."""
    keys = [key(x) for x in items]
    order = list(range(len(items)))
    buf = order[:]
    comparisons = moves = 0
    width = 1
    n = len(order)
    src, dst = order, buf
    while width < n:
        for lo in range(0, n, 2 * width):
            mid = min(lo + width, n)
            hi = min(lo + 2 * width, n)
            i, j, k = lo, mid, lo
            while i < mid and j < hi:
                comparisons += 1
                if keys[src[j]] < keys[src[i]]:
                    dst[k] = src[j]
                    j += 1
                else:
                    dst[k] = src[i]
                    i += 1
                k += 1
            while i < mid:
                dst[k] = src[i]
                i += 1
                k += 1
            while j < hi:
                dst[k] = src[j]
                j += 1
                k += 1
            moves += hi - lo
        src, dst = dst, src
        width *= 2
    if ops is not None:
        ops.add("sort_comparisons", comparisons)
        ops.add("sort_moves", moves)
    return [items[i] for i in src]


# ----------------------------------------------------------------------------- union-find
class UnionFind:
    """Disjoint sets with union by rank and path compression."""

    def __init__(self, n):
        self.parent = list(range(n))
        self.rank = [0] * n
        self.find_steps = 0
        self.unions = 0

    def find(self, x):
        root = x
        while self.parent[root] != root:
            root = self.parent[root]
            self.find_steps += 1
        while self.parent[x] != root:
            self.parent[x], x = root, self.parent[x]
        return root

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self.rank[ra] < self.rank[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra
        if self.rank[ra] == self.rank[rb]:
            self.rank[ra] += 1
        self.unions += 1
        return True
