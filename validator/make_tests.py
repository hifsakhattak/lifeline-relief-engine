# make_tests.py - builds the validator test copies (written up by Adina Ahmad).
# Cases 65-03 and 65-24 are copied unchanged (they must PASS), then broken in 8 different
# ways, one mistake per copy, plus one copy each with 6 mistakes at once.
# manifest.txt says which rule (V1-V8) must catch each broken copy.
"""Build validator/tests/: two valid single-case workbooks cut from cases.xlsx,
eight broken copies of each (one fault per copy) and one copy of each with six
faults at once. manifest.txt lists the rules every broken copy must trip.

    python validator/make_tests.py cases.xlsx
"""
import os
import sys

from openpyxl import Workbook, load_workbook

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from validate import SHEETS, TEXT_COLS  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "tests")


def read(path):
    wb = load_workbook(path, read_only=True)
    tables = {ws.title: [tuple(r) for r in list(ws.iter_rows(values_only=True))[1:]] for ws in wb.worksheets}
    wb.close()
    return tables


def write(path, tables, drop_header=None):
    wb = Workbook()
    wb.remove(wb.active)
    for sheet, header in SHEETS:
        ws = wb.create_sheet(sheet)
        h = list(header)
        if sheet == drop_header:
            h[-1] = h[-1] + "_x"
        ws.append(h)
        for row in tables[sheet]:
            ws.append(list(row))
            for col, name in enumerate(header, start=1):
                if name in TEXT_COLS:
                    ws.cell(ws.max_row, col).number_format = "@"
    wb.save(path)


def subset(tables, cid):
    return {s: [r for r in tables[s] if r[0] == cid] for s, _ in SHEETS}


def setcol(row, i, val):
    r = list(row)
    r[i] = val
    return tuple(r)


# ---------------------------------------------------------------- faults
def f_weight(t):
    t["crates"][0] = setcol(t["crates"][0], 3, 25)


def f_road_end(t):
    V = len(t["locations"])
    t["roads"][0] = setcol(t["roads"][0], 3, V + 3)


def f_pattern_count(t):
    t["radio_patterns"][0] = setcol(t["radio_patterns"][0], 3, t["radio_patterns"][0][3] + 1)


def f_claim(t):
    t["claims"][0] = setcol(t["claims"][0], 1, t["claims"][0][1] + 5)


def f_tour_length(t):
    t["cases"][0] = setcol(t["cases"][0], 10, t["cases"][0][10] + 1)


def f_safety(t):
    lits = t["safety_rules"][0][2:]
    falsify = {abs(l): (0 if l > 0 else 1) for l in lits}
    t["safety_planted"] = [setcol(r, 2, falsify.get(r[1], r[2])) for r in t["safety_planted"]]


def f_rare(t):
    t["crates"] = [setcol(r, 2, 0) if r[2] == 4 else r for r in t["crates"]]


def f_wave_overlap(t):
    first = t["waves"][0]
    other = next(r for r in t["waves"] if r[1] != first[1])
    t["waves"].append((first[0], other[1], first[2]))
    t["waves"].sort(key=lambda r: (r[0], r[1:]))


def f_disconnect(t):
    """Remove the only road of a location of degree 1 (not in any wave)."""
    deg = {}
    for r in t["roads"]:
        deg[r[2]] = deg.get(r[2], 0) + 1
        deg[r[3]] = deg.get(r[3], 0) + 1
    in_wave = {r[2] for r in t["waves"]}
    victim = next(r for r in t["roads"]
                  if r[1] not in in_wave and (deg[r[2]] == 1 or deg[r[3]] == 1) and r[2] != 0 or
                  r[1] not in in_wave and deg[r[3]] == 1)
    gone = victim[1]
    t["roads"] = [setcol(r, 1, r[1] - (r[1] > gone)) for r in t["roads"] if r[1] != gone]
    t["waves"] = [setcol(r, 2, r[2] - (r[2] > gone)) for r in t["waves"]]


def f_edit_bound(t):
    t["cases"][0] = setcol(t["cases"][0], 9, t["cases"][0][9] - 1)


def f_tick(t):
    a, b = t["incidents"][5], t["incidents"][-1]
    t["incidents"][5] = setcol(a, 2, b[2] + 1)


def f_cover(t):
    t["sensor_cover"] = t["sensor_cover"][1:]


def f_food(t):
    t["crates"] = [setcol(r, 2, 2) if r[2] in (0, 1) else r for r in t["crates"]]


def f_serial(t):
    t["crates"][1] = setcol(t["crates"][1], 6, t["crates"][0][6])


def f_symbol(t):
    text = t["radio_log"][0][2]
    t["radio_log"][0] = setcol(t["radio_log"][0], 2, "x" + text[1:])


def f_header(t):
    pass   # handled by write(drop_header=...)


# (file name part, fault function, rule that must reject it, what the fault does)
PLANS = {
    "03": [("weight_out_of_range", f_weight, "V2", "crate 1 weighs 25 kg (allowed 1..20)"),
           ("road_to_missing_location", f_road_end, "V3", "road 0 ends at a location that does not exist"),
           ("wrong_pattern_count", f_pattern_count, "V5", "pattern 0 count is one more than the real count"),
           ("wrong_cargo_claim", f_claim, "V5", "claimed best cargo value is 5 too high"),
           ("wrong_tour_length", f_tour_length, "V6", "tour_length is 1 more than the planted tour"),
           ("assignment_breaks_rule", f_safety, "V6", "planted switches make safety rule 1 false"),
           ("rare_crates_removed", f_rare, "V7", "all rare crates turned into food (study 4 needs 10% rare)"),
           ("renamed_header", f_header, "V1", "header road_no of sheet waves renamed")],
    "24": [("road_in_two_waves", f_wave_overlap, "V4", "one road is closed in two different waves"),
           ("network_disconnected", f_disconnect, "V4", "the only road of a dead-end location removed"),
           ("edit_bound_too_small", f_edit_bound, "V5", "edit_bound is 1 below the true edit distance"),
           ("tick_decreases", f_tick, "V2", "alarm 6 gets a tick later than every other alarm, so ticks go down at alarm 7"),
           ("cover_misses_edges", f_cover, "V6", "one node removed from the planted sensor cover"),
           ("food_water_below_55pct", f_food, "V7", "food and water crates turned into medicine (study 1)"),
           ("duplicate_serial", f_serial, "V3", "crate 2 gets the same serial as crate 1"),
           ("bad_log_symbol", f_symbol, "V2", "a lower-case x put into the radio log")],
}

# One copy per valid case with several faults at once (each a different rule).
MULTI = {
    "03": [f_weight, f_road_end, f_pattern_count, f_claim, f_tour_length, f_rare],
    "24": [f_wave_overlap, f_edit_bound, f_tick, f_cover, f_food, f_serial],
}
MULTI_TAGS = {"03": "V2,V3,V5,V6,V7", "24": "V2,V3,V4,V5,V6,V7"}


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else "cases.xlsx"
    tables = read(src)
    seed = tables["cases"][0][1]
    os.makedirs(OUT, exist_ok=True)
    for old in os.listdir(OUT):
        if old.endswith(".xlsx"):
            os.remove(os.path.join(OUT, old))
    manifest = []
    for no, plan in PLANS.items():
        cid = f"{seed}-{no}"
        base = subset(tables, cid)
        write(os.path.join(OUT, f"valid_case_{no}.xlsx"), base)
        manifest.append(f"valid_case_{no}.xlsx|PASS|unchanged copy of case {cid}")
        for i, (name, fault, tag, why) in enumerate(plan, start=1):
            t = {s: list(rows) for s, rows in base.items()}
            fault(t)
            fname = f"case_{no}_broken_{i}_{name}.xlsx"
            write(os.path.join(OUT, fname), t, drop_header="waves" if name == "renamed_header" else None)
            manifest.append(f"{fname}|{tag}|{why}")
        t = {s: list(rows) for s, rows in base.items()}
        names = []
        for fault in MULTI[no]:
            fault(t)
            names.append(next(n for n, f, _, _ in plan + PLANS["03"] + PLANS["24"] if f is fault))
        fname = f"case_{no}_broken_multi_{len(names)}_faults.xlsx"
        write(os.path.join(OUT, fname), t)
        manifest.append(f"{fname}|{MULTI_TAGS[no]}|{len(names)} faults together: " + ", ".join(names))
    with open(os.path.join(OUT, "manifest.txt"), "w", encoding="utf-8") as fh:
        fh.write("# file|rules that must reject it (PASS = must be accepted)|what was changed\n")
        fh.write("\n".join(manifest) + "\n")
    print(f"wrote {len(manifest)} test workbooks to {OUT}")


if __name__ == "__main__":
    main()
