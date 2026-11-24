# LIFELINE validator (group 65)

Checks `cases.xlsx` against Section 4 of the Iteration 1 document. It shares no code with the
generator and recomputes everything from the raw rows.

## Install (Windows 11, once)

```
py -m pip install openpyxl
```

## Commands (run from the main project folder)

```
py validator\validate.py cases.xlsx
py validator\make_tests.py cases.xlsx
py validator\report.py cases.xlsx validation_report.txt
py validator\fingerprint.py cases.xlsx
```

1. `validate.py` prints PASS or the broken rules for every case, then a summary for V1 to V8.
   Each problem line shows the rule, the sheet and what is wrong. Exit code 0 means everything passed.
   `--partial` checks a workbook with only some of the cases (used for the tests).
2. `make_tests.py` rebuilds `tests/`: two valid one-case workbooks (cases 65-03 and 65-24),
   8 broken copies of each with one fault per copy, and 1 copy of each with 6 faults at once.
   `tests/manifest.txt` lists the rules each copy must break.
3. `report.py` writes `validation_report.txt`: the validator on `cases.xlsx`, the validator on
   every test copy, and a reproducibility check (it regenerates the workbook and compares fingerprints).
4. `fingerprint.py` prints a SHA-256 of all sheet names and cell values.

## What is checked

| Check | Content |
|---|---|
| V1 | exactly the 20 sheets and headers, rows sorted, 50 case ids `65-00`..`65-49`, tier and scenario |
| V2 | every size and value inside its range, integers and text where required |
| V3 | ids unique and consecutive, every reference exists (road ends, targets, waves, rules, cover) |
| V4 | network connected before closures, waves disjoint and of allowed size |
| V5 | pattern counts (KMP), edit_bound (DP), log parts, tier-S claims |
| V6 | planted tour and its length, sensor cover, safety assignment, ration selection |
| V7 | the signature rules of cases 0 to 45 and the four variety rules |
| V8 | the rules of trap cases 46 to 49 |

## How the claims are re-checked

The generator finds the tier-S optima by brute force; the validator finds them again with
different methods: knapsack DP (cargo), earliest-finish greedy (window count), weighted
interval DP (window value), rod-cut DP (drum), Held-Karp (tour), bitmask search (cover).

## Libraries used

`openpyxl` reads the workbook. From the standard library: `heapq` (Dijkstra's priority queue),
`bisect` (overlap counting and the interval DP), `re` (finding runs of a block in trap 49),
`hashlib` (variety rule 4 and the fingerprint), `collections.Counter` (category and symbol counts).
