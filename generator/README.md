# LIFELINE generator (group 65)

Writes `cases.xlsx` (50 cases, 20 sheets) from the group seed.

## Install (Windows 11, once)

```
py -m pip install openpyxl
```

## Make the workbook (run from the main project folder)

```
py generator\generate.py --seed 65 --out cases.xlsx
```

It takes a few seconds and prints one line per case. Running it again with seed 65 gives
exactly the same data (check with `py validator\fingerprint.py cases.xlsx`).

## How the randomness works

Every random number comes from `random.Random("LIFELINE|65|<case>|<module>")`, so each
module of each case has its own generator. A retry in one module never changes another.

## Files

| File | What it makes |
|---|---|
| `generate.py` | main program: builds the 50 cases and writes the workbook |
| `lifeline/common.py` | tier sizes, seeding, BFS, Dijkstra, fewest-roads cost, edit distance |
| `lifeline/crates.py` | crates and truck capacity |
| `lifeline/network.py` | locations, roads, closure waves, targets |
| `lifeline/radio.py` | radio log, six patterns with counts, two reports |
| `lifeline/schedule.py` | rescue windows and alarms |
| `lifeline/geometry.py` | relief sites and the planted tour |
| `lifeline/chains.py` | pipeline dimensions and drum prices |
| `lifeline/hard.py` | sensor graph and cover, safety rules and assignment, rations |
| `lifeline/claims.py` | tier-S optima by exhaustive search |
| `lifeline/traps.py` | trap cases 46 to 49 |
| `lifeline/workbook.py` | sheet order, headers, sorting, text cells |

## Libraries used

- `openpyxl`: writing the Excel file only.
- Python standard library: `random` (seeded random numbers), `heapq` (priority queue inside
  Dijkstra), `fractions` (exact value-per-kg comparison), `itertools` (exhaustive search for
  the claims), `str.find` (counting pattern occurrences while generating). The validator
  recomputes every count and optimum with its own code (KMP, DP, Held-Karp), so no library
  result is trusted.
