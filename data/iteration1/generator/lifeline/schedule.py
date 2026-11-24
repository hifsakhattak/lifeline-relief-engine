# schedule.py - makes the rescue windows and the alarms of every case (written up by Adina Ahmad).
# Windows are minutes in the day (0-1440), 5 to 480 long; a few start exactly when another ends,
# so at least two pairs touch. Cyclone windows are short and packed together, so they overlap a lot.
# Alarms arrive 1.2 to 1.8 per tick (at least 1.5 in the city), ticks never go down, and after an
# earthquake aftershock a few ticks get many urgent calls (priority 7 to 10).

"""Rescue windows (module C data) and incident alarms (module D data)."""
import bisect


def overlap_total(windows):
    """Sum over windows of the number of other windows that strictly overlap it."""
    starts = sorted(w[0] for w in windows)
    fins = sorted(w[1] for w in windows)
    tot = 0
    for s, f, _ in windows:
        tot += bisect.bisect_left(starts, f) - bisect.bisect_right(fins, s) - 1
    return tot


def touching_pairs(windows):
    starts = {}
    for s, _, _ in windows:
        starts[s] = starts.get(s, 0) + 1
    return sum(starts.get(f, 0) for _, f, _ in windows)


def make_windows(rng, n, sc):
    """Each window is (start, finish, value). A few follow-on windows start
    exactly when another finishes (touching pairs). Cyclone windows are short
    and packed into the hours of the surge, so they overlap heavily."""
    for _ in range(1000):
        follow = min(n - 1, rng.randint(3, 5))
        base = []
        if sc == 3:
            horizon = rng.randint(180, 420) if n <= 300 else 1440
            for _ in range(n - follow):
                d = rng.randint(10, 90)
                s = rng.randint(0, max(0, min(horizon, 1440) - d))
                base.append([s, s + d, rng.randint(1, 100)])
        else:
            for _ in range(n - follow):
                d = rng.randint(15, 300)
                s = rng.randint(0, 1440 - d)
                base.append([s, s + d, rng.randint(1, 100)])
        for _ in range(follow):
            host = rng.choice([w for w in base if w[1] <= 1435])
            s = host[1]
            d = rng.randint(5, min(480, 1440 - s))
            base.append([s, s + d, rng.randint(1, 100)])
        rng.shuffle(base)
        wins = [tuple(w) for w in base]
        if touching_pairs(wins) < 2:
            continue
        if sc == 3 and overlap_total(wins) < 2 * n:
            continue
        return wins
    raise RuntimeError("window generation failed")


PRIO_W = {
    "default": [10, 9, 9, 8, 8, 7, 6, 5, 4, 3],
    2: [2, 2, 2, 3, 4, 7, 9, 10, 9, 7],          # earthquake: urgent calls
}


def make_incidents(rng, n, sc, tier):
    """Alarms (tick, priority), ticks start at 0 and never decrease. Rate n/T
    in [1.2, 1.8] (at least 1.5 for the urban flash flood). Earthquake bursts:
    after each aftershock a few ticks receive many high-priority calls."""
    lo, hi = (1.52, 1.78) if sc == 4 else (1.25, 1.75)
    for _ in range(1000):
        T = max(1, round(n / rng.uniform(lo, hi)))
        if not (5 * n >= 6 * T and 5 * n <= 9 * T):
            continue
        if sc == 4 and 2 * n < 3 * T:
            continue
        weights = [1.0] * T
        shocks = set()
        if sc in (2, 4) and T > 5:
            for _ in range(max(1, T // 20)):
                t0 = rng.randrange(T)
                for t in range(t0, min(T, t0 + 3)):
                    weights[t] = 6.0
                    shocks.add(t)
        counts = [0] * T
        counts[0] += 1
        counts[T - 1] += 1
        for t in rng.choices(range(T), weights=weights, k=n - sum(counts)):
            counts[t] += 1
        pw = PRIO_W.get(sc, PRIO_W["default"])
        urgent = [0, 0, 0, 0, 1, 2, 4, 7, 9, 9]
        alarms = []
        for t in range(T):
            for _ in range(counts[t]):
                w = urgent if (sc == 2 and t in shocks) else pw
                alarms.append((t, rng.choices(range(1, 11), weights=w)[0]))
        prios = [p for _, p in alarms]
        if tier != "S" and (len(set(prios)) < 6 or 1 not in prios):
            continue
        if sc == 2 and sum(prios) < 6 * n:
            continue
        return alarms
    raise RuntimeError("incident generation failed")
