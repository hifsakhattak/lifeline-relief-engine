"""Validation layer: every decision module checks its input here first.

Bad input raises InvalidInput with the module and the reason, so nothing
crashes later or returns a plausible-looking but invalid answer (Section 7.1).
Infeasible-but-valid situations (no route, nothing fits, empty queue) are not
errors: the modules report them in their results.
"""

ALPHABET = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-")


class InvalidInput(ValueError):
    def __init__(self, module, message):
        super().__init__(f"[{module}] {message}")
        self.module = module


def _int(module, what, x, lo=None, hi=None):
    if isinstance(x, bool) or not isinstance(x, int):
        raise InvalidInput(module, f"{what} must be an integer, got {x!r}")
    if lo is not None and x < lo:
        raise InvalidInput(module, f"{what} = {x} is below {lo}")
    if hi is not None and x > hi:
        raise InvalidInput(module, f"{what} = {x} is above {hi}")


def check_crates(crates, capacity, multipliers=None):
    _int("A", "capacity", capacity, lo=0)
    seen = set()
    for c in crates:
        if len(c) < 4:
            raise InvalidInput("A", f"crate {c!r} has too few fields")
        cid, cat, w, v = c[0], c[1], c[2], c[3]
        _int("A", "crate_id", cid)
        if cid in seen:
            raise InvalidInput("A", f"crate_id {cid} appears twice")
        seen.add(cid)
        _int("A", f"crate {cid} category", cat, 0, 4)
        _int("A", f"crate {cid} weight", w, lo=1)
        _int("A", f"crate {cid} value", v, lo=0)
    for cat, m in (multipliers or {}).items():
        if m < 0:
            raise InvalidInput("A", f"multiplier of category {cat} is negative")


def check_network(V, roads, penalties, source=0, blocked=()):
    if V <= 0:
        raise InvalidInput("B", "the network has no locations")
    if len(penalties) != V:
        raise InvalidInput("B", f"{len(penalties)} penalties for {V} locations")
    for p in penalties:
        _int("B", "penalty", p, lo=0)
    _int("B", "source", source, 0, V - 1)
    road_nos = set()
    for r in roads:
        no, u, v, minutes = r[0], r[1], r[2], r[3]
        if not (0 <= u < V and 0 <= v < V) or u == v:
            raise InvalidInput("B", f"road {no} joins {u}-{v}, not two different locations")
        _int("B", f"road {no} minutes", minutes, lo=1)
        if len(r) > 4:
            _int("F", f"road {no} cable", r[4], lo=0)
        road_nos.add(no)
    for b in blocked:
        if b not in road_nos:
            raise InvalidInput("B", f"blocked road {b} does not exist")


def check_windows(windows):
    seen = set()
    for w in windows:
        wid, s, f, v = w[0], w[1], w[2], w[3]
        if wid in seen:
            raise InvalidInput("C", f"window_id {wid} appears twice")
        seen.add(wid)
        _int("C", f"window {wid} start", s, lo=0)
        _int("C", f"window {wid} finish", f)
        if f <= s:
            raise InvalidInput("C", f"window {wid} finishes at {f}, not after its start {s}")
        _int("C", f"window {wid} value", v, lo=0)


def check_incidents(incidents):
    seen = set()
    last = None
    for a in incidents:
        aid, tick, prio = a[0], a[1], a[2]
        if aid in seen:
            raise InvalidInput("D", f"alarm_id {aid} appears twice")
        seen.add(aid)
        _int("D", f"alarm {aid} tick", tick, lo=0)
        _int("D", f"alarm {aid} priority", prio, 1, 10)
        if last is not None and tick < last:
            raise InvalidInput("D", f"alarm {aid}: tick {tick} goes down (previous {last})")
        last = tick


def check_text(module, what, s, allow_empty=False):
    if not isinstance(s, str):
        raise InvalidInput(module, f"{what} must be text")
    if not s and not allow_empty:
        raise InvalidInput(module, f"{what} is empty")
    bad = set(s) - ALPHABET
    if bad:
        raise InvalidInput(module, f"{what} has symbols outside the alphabet: {''.join(sorted(bad))[:10]}")
