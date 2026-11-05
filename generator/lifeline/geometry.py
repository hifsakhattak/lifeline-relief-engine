# geometry.py - makes the relief sites and the planted tour (written up by Hifsa Khattak).

# Sites are points from 0 to 999, all different; most are clustered around a few camps.

# The tour starts with nearest neighbour from site 0 (always go to the closest unvisited site),

# then 2-opt reverses parts of the tour only when that makes it shorter, so the planted tour

# is never longer than the nearest-neighbour tour. tour_length is its Manhattan length.

"""Relief sites and the planted tour (modules H tour and I closest pair data)."""

from .common import manhattan


def make_sites(rng, n):
    """Sites cluster around a few camps; coordinates 0..999, all distinct."""
    centers = [(rng.randint(0, 999), rng.randint(0, 999)) for _ in range(max(1, n // 40 + 2))]
    pts, seen = [], set()
    while len(pts) < n:
        if rng.random() < 0.75:
            cx, cy = rng.choice(centers)
            spread = rng.randint(20, 160)
            p = (min(999, max(0, cx + rng.randint(-spread, spread))),
                 min(999, max(0, cy + rng.randint(-spread, spread))))
        else:
            p = (rng.randint(0, 999), rng.randint(0, 999))
        if p not in seen:
            seen.add(p)
            pts.append(p)
    return pts


def nearest_neighbour_tour(pts):
    """Always visit the nearest unvisited site from site 0 (ties: lowest site_no)."""
    n = len(pts)
    seen = [False] * n
    seen[0] = True
    tour = [0]
    cur = 0
    for _ in range(n - 1):
        best, bd = None, None
        for j in range(n):
            if not seen[j]:
                d = manhattan(pts[cur], pts[j])
                if bd is None or d < bd:
                    best, bd = j, d
        seen[best] = True
        tour.append(best)
        cur = best
    return tour


def tour_length(pts, tour):
    return sum(manhattan(pts[tour[i]], pts[tour[(i + 1) % len(tour)]]) for i in range(len(tour)))


def two_opt(pts, tour, max_passes=60):
    """2-opt improvement that keeps site 0 first. Never lengthens the tour."""
    t = list(tour)
    n = len(t)
    if n < 4:
        return t
    for _ in range(max_passes):
        improved = False
        for i in range(n - 2):
            a, b = pts[t[i]], pts[t[i + 1]]
            dab = manhattan(a, b)
            best_j, best_delta = None, 0
            for j in range(i + 2, n):
                c, d = pts[t[j]], pts[t[(j + 1) % n]]
                if (j + 1) % n == i:
                    continue
                delta = manhattan(a, c) + manhattan(b, d) - dab - manhattan(c, d)
                if delta < best_delta:
                    best_j, best_delta = j, delta
            if best_j is not None:
                t[i + 1:best_j + 1] = reversed(t[i + 1:best_j + 1])
                improved = True
        if not improved:
            break
    return t


def make_tour(pts):
    nn = nearest_neighbour_tour(pts)
    tour = two_opt(pts, nn)
    assert tour_length(pts, tour) <= tour_length(pts, nn)
    return tour, tour_length(pts, tour)
