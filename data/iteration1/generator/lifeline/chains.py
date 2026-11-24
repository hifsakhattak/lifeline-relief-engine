# chains.py - makes the pipeline dimensions and the drum prices (written up by Adina Ahmad).
# Pipeline: n+1 dims from 2 to 100, alternating narrow (2-20) and wide (40-100), so the order of
# multiplication matters a lot (p x q times q x r costs p*q*r).
# Drum: prices of lengths 1..L roughly follow length with noise; some "bargain" lengths are priced
# higher, so prices are not proportional to length and cutting in the right way earns more.

"""Signal-processing pipeline dims and cable-drum prices (module G data)."""


def make_pipeline(rng, n):
    """n stages -> n + 1 dims in 2..100. Alternating wide/narrow stages make
    the bracketing matter."""
    dims = []
    for i in range(n + 1):
        if rng.random() < 0.5:
            dims.append(rng.randint(2, 20))
        else:
            dims.append(rng.randint(40, 100))
    return dims


def make_drum(rng, L):
    """Price of a piece of length j: roughly linear with noise, a few bargain
    lengths priced above trend, capped at 500."""
    while True:
        slope = rng.uniform(0.6, 1.5) * min(28.0, 380.0 / L)
        bargains = set(rng.sample(range(1, L + 1), max(1, L // 12)))
        prices = []
        for j in range(1, L + 1):
            p = slope * j * (1 + 0.25 * rng.gauss(0, 1))
            if j in bargains:
                p *= rng.uniform(1.2, 1.6)
            prices.append(max(1, min(500, round(p))))
        if any(prices[j - 1] * 1 != prices[0] * j for j in range(1, L + 1)):
            return prices
