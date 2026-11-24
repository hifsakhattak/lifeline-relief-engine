# radio.py - makes the radio log, the six search patterns and the two reports 
# The log uses the 38 symbols A-Z, 0-9, _ and -. In the cyclone, noise swaps and adds random symbols
# in the outbreak camp, a beacon repeats one message with dead air, so one symbol is over 25% of the log.
# Pattern counts include overlaps; the 40-symbol pattern never occurs. Report B is report A with
# random edits, and edit_bound is the exact edit distance between them.





"""Radio traffic: log, six search patterns and two reports (module E data)."""
from collections import Counter

from .common import ALPHABET, LETTERS, count_overlapping, edit_distance

PATTERN_LENGTHS = (2, 4, 8, 12, 20, 40)


def _word(rng, lo, hi):
    return "".join(rng.choice(LETTERS) for _ in range(rng.randint(lo, hi)))


def _message(rng, vocab, calls):
    words = "_".join(rng.choice(vocab) for _ in range(rng.randint(2, 5)))
    return f"{rng.choice(calls)}_{words}_{rng.randint(0, 999)}"


def make_log(rng, n, sc):
    """Messages of call sign, words and a number. Cyclone (3): random static
    replaces and inserts symbols. Outbreak (6): beacons repeat one message
    followed by dead air ('-')."""
    for attempt in range(200):
        vocab = [_word(rng, 3, 7) for _ in range(rng.randint(15, 30))]
        calls = [rng.choice(LETTERS) + rng.choice(LETTERS) + str(rng.randint(10, 99))
                 for _ in range(rng.randint(4, 9))]
        beacon = f"BCN-{rng.choice(vocab)}-{rng.randint(1, 9)}-"
        air = 8 + attempt                     # more dead air on each retry
        pieces, total = [], 0
        while total < n:
            if sc == 6 and rng.random() < 0.5:
                piece = beacon + "-" * rng.randint(air // 2, air)
            else:
                piece = _message(rng, vocab, calls) + rng.choice("-_")
                if sc == 3:
                    chars = []
                    for ch in piece:
                        r = rng.random()
                        if r < 0.08:
                            chars.append(rng.choice(ALPHABET))
                        elif r < 0.12:
                            chars.append(ch + rng.choice(ALPHABET))
                        else:
                            chars.append(ch)
                    piece = "".join(chars)
            pieces.append(piece)
            total += len(piece)
        log = "".join(pieces)[:n]
        if sc == 3 and len(set(log)) < 30:
            continue
        if sc == 6 and 4 * Counter(log).most_common(1)[0][1] < n:
            continue
        return log
    raise RuntimeError("log generation failed")


def _rand(rng, L):
    return "".join(rng.choice(ALPHABET) for _ in range(L))


def make_patterns(rng, log):
    """2, 4 and 8 are cut from the log (they occur); 12 is a near miss of a log
    phrase; 20 and 40 are random (the 40 never occurs)."""
    while True:
        pats = []
        for L in (2, 4, 8):
            i = rng.randrange(len(log) - L + 1)
            pats.append(log[i:i + L])
        i = rng.randrange(len(log) - 12 + 1)
        last = rng.choice([c for c in ALPHABET if c != log[i + 11]])
        pats.append(log[i:i + 11] + last)
        pats.append(_rand(rng, 20))
        pats.append(_rand(rng, 40))
        counts = [count_overlapping(log, p) for p in pats]
        if counts[-1] == 0 and sum(1 for c in counts if c > 0) >= 2:
            return pats, counts


def mutate(rng, s, edits):
    s = list(s)
    for _ in range(edits):
        op = rng.random()
        pos = rng.randrange(len(s) + 1)
        if op < 0.4 and pos < len(s):
            s[pos] = rng.choice(ALPHABET)
        elif op < 0.7 and len(s) > 1 and pos < len(s):
            del s[pos]
        else:
            s.insert(pos, rng.choice(ALPHABET))
    return "".join(s)


def make_reports(rng, source, lo, hi):
    """report_a is a stretch of traffic; report_b is the same report re-sent
    through noise (random replacements, drops and insertions)."""
    while True:
        la = rng.randint(lo, hi)
        i = rng.randrange(len(source) - la + 1)
        a = source[i:i + la]
        b = mutate(rng, a, rng.randint(max(1, la // 10), max(2, la // 3)))
        if lo <= len(b) <= hi:
            return a, b, edit_distance(a, b)


def split_parts(log, size=10000):
    return [log[i:i + size] for i in range(0, len(log), size)]
