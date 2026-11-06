"""Build proposal.pdf: page 1 = the module table, page 2 = the work division.

    python docs/build_proposal.py

To fill in the work division, edit CONTRIBUTIONS below and run the command again.
"""
import os

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Table, TableStyle

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ---------------------------------------------------------------- page 2: edit here
MEMBERS = [
    ("Adina Ahmad", "24I-2594", "DS-A"),
    ("Hifsa Khattak", "24I-2511", "DS-A"),
    ("Khadija Bhatti", "24I-2606", "DS-A"),
]
PLACEHOLDER = ("[TO BE FILLED IN BY THE GROUP] Data modules generated: ... | Validator checks written: ... | "
               "Claims computed: ... | Approach-note parts written: ... | Decision modules proposed for "
               "Iteration 2: ...")
CONTRIBUTIONS = {
       "24I-2594": "Data modules: crates and capacity (crates.py); rescue windows and alarms (schedule.py); pipeline dimensions and drum prices (chains.py). Validator checks: valid and broken test copies (make_tests.py: 16 single-fault and 2 six-fault copies); marked PDF and Excel files as binary in the repository. Claims: all six tier-S claims (claims.py). Approach note: wrote parts 1 to 4. Proposes for Iteration 2: A (relief inventory), C (rescue scheduling), D (emergency queue), G (chains and cuts).",
    "24I-2511": "Repository setup. Data modules: road network and closure waves (network.py); relief sites and planted tour (geometry.py); trap cases 46 to 49 (traps.py). Validator checks: validate.py with checks V1 to V8, fingerprint.py, report.py and validation_report.txt. Claims: none. Approach note: none. Proposes for Iteration 2: B (route planning), F (network planning), I (nearest sites and checksums).",
    "24I-2606": "Data modules: shared helpers (common.py); radio log, patterns and reports (radio.py); sensor cover, safety rules and rations (hard.py); workbook writer and main generator (workbook.py, generate.py); generated cases.xlsx. Validator checks: none. Claims: none. Approach note: none. Wrote proposal.pdf. Proposes for Iteration 2: E (radio logs), H (hard planning questions).",
}

# ---------------------------------------------------------------- page 1
HEADER = ["Module", "Problem", "Candidates", "Selection", "Justification"]
ROWS = [
    ["<b>A. Relief inventory</b>",
     "In: n crates with integer weight w<sub>i</sub> and value v<sub>i</sub> (after the day's multiplier), capacity W. "
     "Out: a set S with sum of w<sub>i</sub> &lt;= W and the largest sum of v<sub>i</sub> (0/1 knapsack).",
     "1) Try all subsets: O(2<super>n</super> n).<br/>2) DP over capacity 0..W: O(nW) time, O(nW) table to rebuild S.<br/>"
     "3) Greedy by value/weight (exact fractions): O(n log n), no guarantee.",
     "<b>Primary:</b> DP over capacity.<br/><b>Baseline:</b> value/weight greedy; all-subsets search on tier S (checked against the claims).",
     "<b>Data:</b> weights are integers 1-20 and W &lt;= 70% of total weight, so nW stays small (largest: case 65-46, nW = 1.5 x 10<super>7</super>). "
     "<b>Assumption:</b> integer weights; the day's multipliers change values only. "
     "<b>Fails when:</b> W or the weights are huge or not integers; the table no longer fits. Greedy is beaten in 65-47 (110 vs 200) and in 14 of 20 tier-S cases."],
    ["<b>B. Route planning</b>",
     "In: V locations, E roads, source HQ, today's blocked roads; step u to v costs minutes + penalty of v. "
     "Out: a cheapest route and its cost, or no route; the reachable set; a fewest-roads route.",
     "1) Dijkstra, binary heap: O((V+E) log V).<br/>2) Bellman-Ford: O(VE).<br/>3) BFS: O(V+E), reachable set and fewest roads only.",
     "<b>Primary:</b> Dijkstra for cost, BFS (neighbours in ascending id) for reachability and fewest roads.<br/><b>Baseline:</b> Bellman-Ford; BFS route cost as the rule of thumb.",
     "<b>Data:</b> every step costs at least 1 (minutes 1-60, penalty &gt;= 0; the storm and danger days only raise costs); E &lt;= 3V, so the graph is sparse. "
     "<b>Assumption:</b> no negative step costs. "
     "<b>Fails when:</b> a negative cost appears (needs Bellman-Ford). Fewest roads is not cheapest: in 65-48 the 2-road route costs 128 and the cheapest 6."],
    ["<b>C. Rescue scheduling</b>",
     "In: n windows [start, finish) with a value. Out: pairwise compatible windows (touching allowed) with (a) the most windows, (b) the most total value.",
     "1) Earliest finish first: O(n log n).<br/>2) Weighted DP + binary search: O(n log n).<br/>3) DP without search: O(n<super>2</super>).<br/>4) All subsets: O(2<super>n</super> n).",
     "<b>Primary:</b> earliest-finish greedy for (a); weighted DP + binary search for (b).<br/><b>Baseline:</b> all subsets on tier S; highest-value-first greedy for (b).",
     "<b>Data:</b> up to 1,293 windows in 1,440 minutes; on average a cyclone window overlaps far more than 2 others. "
     "<b>Assumption:</b> compatible means start &gt;= finish of the previous one; ties by window_id. "
     "<b>Fails when:</b> the count greedy is used for (b), since it ignores value; or if windows needed travel time between them (the sort by finish no longer works)."],
    ["<b>D. Emergency queue</b>",
     "In: n alarms (tick, priority 1-10), one alarm released per tick. Out: the release order, each time the most urgent present alarm "
     "(priority desc, tick asc, alarm_id asc).",
     "1) Binary heap: O(n log n).<br/>2) Linear scan of pending alarms: O(n p), p = pending, up to O(n<super>2</super>).<br/>"
     "3) Sorted list insertion: O(n<super>2</super>).<br/>4) Bucket queue, 10 FIFO lists: O(n + T).",
     "<b>Primary:</b> binary heap keyed (-priority, tick, alarm_id).<br/><b>Baseline:</b> linear scan of the pending list.",
     "<b>Data:</b> 1.2-1.8 alarms arrive per tick but one leaves, so a backlog builds (up to 946 pending in 65-44). "
     "<b>Assumption:</b> an alarm's key never changes after it arrives. A bucket queue also works because there are only 10 priorities; the heap does not depend on that. "
     "<b>Fails when:</b> priorities change while waiting (ageing); then a decrease-key operation is needed."],
    ["<b>E. Radio logs</b>",
     "In: a log of n symbols (38-symbol alphabet), a phrase of length m, reports a and b. Out: every start of the phrase (overlaps included); "
     "fewest edits a to b with an edit script; a prefix-free code of minimum total bits.",
     "1) Naive search: O(nm). 2) KMP: O(n+m). 3) Horspool: O(nm) worst.<br/>4) Edit DP: O(|a||b|); Hirschberg: same time, O(|b|) space.<br/>"
     "5) Huffman: O(n + 38 log 38). 6) Shannon-Fano: same time, not always optimal.",
     "<b>Primary:</b> KMP; edit DP with traceback; Huffman with a min-heap.<br/><b>Baseline:</b> naive search; Shannon-Fano code.",
     "<b>Data:</b> in 65-49, 97% of 65,130 symbols are one letter and every phrase's first m-1 symbols match at 95%+ of positions, so naive search costs about m per position while KMP stays linear. "
     "Reports are at most 1,000 long (table &lt;= 10<super>6</super> cells). <b>Assumption:</b> the log and table fit in memory. "
     "<b>Fails when:</b> reports are much longer (memory; switch to Hirschberg)."],
    ["<b>F. Network planning</b>",
     "In: V, E with cable cost, today's blocked roads. Out: roads joining every location reachable from HQ with the smallest total cable "
     "(minimum spanning tree of the reachable part).",
     "1) Prim, binary heap: O(E log V).<br/>2) Kruskal + union-find: O(E log E).<br/>3) Boruvka: O(E log V).",
     "<b>Primary:</b> Prim started at the HQ.<br/><b>Baseline:</b> Kruskal on the BFS-reachable part.",
     "<b>Data:</b> closures can split the map; in all 7 corridor cases the union of the waves cuts off targets, so a tree over all V may not exist. Prim from the HQ only grows over reachable locations. "
     "<b>Assumption:</b> cable costs are the same in both directions. "
     "<b>Fails when:</b> every component must be cabled (a forest is needed; Kruskal gives it directly)."],
    ["<b>G. Chains and cuts</b>",
     "In: n matrices with dims p<sub>0</sub>..p<sub>n</sub>; a drum of length L with prices for lengths 1..L. "
     "Out: a bracketing with the fewest scalar multiplications; a cut of L with the largest total price.",
     "Chain: 1) All bracketings (Catalan, exponential). 2) Interval DP: O(n<super>3</super>). 3) Left to right: O(n).<br/>"
     "Drum: 4) All cuts: O(2<super>L-1</super>). 5) DP: O(L<super>2</super>). 6) Best price per metre greedy: O(L log L).",
     "<b>Primary:</b> interval DP with a split table; drum DP.<br/><b>Baseline:</b> left-to-right product; price-per-metre greedy; all cuts on tier S (claims).",
     "<b>Data:</b> n &lt;= 300 gives about n<super>3</super>/6 = 4.5 x 10<super>6</super> steps; L &lt;= 2,000 gives 2 x 10<super>6</super>. Dims are a random mix of narrow (2-20) and wide (40-100), so the order matters; "
     "some lengths are bargains, so greedy can lose. <b>Assumption:</b> p x q times q x r costs pqr. "
     "<b>Fails when:</b> n reaches tens of thousands (n<super>3</super> too slow)."],
    ["<b>H. Hard planning questions</b>",
     "SAT: n switches, m rules of 3 conditions; an assignment or none. Subset sum: n values, target T; a subset or none. "
     "Tour: n sites (Manhattan); shortest closed tour. Cover: graph (n nodes, m edges), k; at most k nodes touching all edges, or none.",
     "SAT: brute force O(2<super>n</super> m); DPLL with unit propagation (exponential worst case).<br/>Subset: DP O(nT); meet in the middle O(2<super>n/2</super> n).<br/>"
     "Tour: Held-Karp O(n<super>2</super> 2<super>n</super>); nearest neighbour O(n<super>2</super>) + 2-opt.<br/>Cover: bounded search tree O(2<super>k</super>(n+m)); all subsets O(2<super>n</super> m).",
     "<b>Primary:</b> DPLL; subset DP; Held-Karp for n &lt;= 16, else nearest neighbour + 2-opt; bounded search tree.<br/><b>Baseline:</b> brute force for all four on tier S (claims for tour and cover).",
     "<b>Data:</b> at most 50 switches; on tiers M/L the rule ratio runs 2.68-5.89, around the hard point (about 4.26); every instance has a planted answer. T &lt;= 100 x 1,000, so nT &lt;= 10<super>7</super>. "
     "Tier S/M have 5-16 sites (exact is possible); tier L/X have 202-255 (exact is not). "
     "<b>Fails when:</b> the tour heuristic is not guaranteed shortest; cover with k up to 71 (tier L) is too large for 2<super>k</super>, so we expect DNF there and will report it."],
    ["<b>I. Nearest sites and checksums</b>",
     "In: n points in [0, 999]<super>2</super>; two decimal numbers of d digits built from the serials. "
     "Out: the closest pair by squared Euclidean distance; their exact product.",
     "Pair: 1) All pairs: O(n<super>2</super>). 2) Divide and conquer: O(n log n). 3) Grid hashing: O(n) expected.<br/>"
     "Product: 4) Schoolbook: O(d<super>2</super>). 5) Karatsuba: O(d<super>1.585</super>).",
     "<b>Primary:</b> divide and conquer; Karatsuba.<br/><b>Baseline:</b> all pairs; schoolbook multiplication. Python's own big-integer product is used only to check answers.",
     "<b>Data:</b> sites are clustered (about 75% near camps), up to 255 per case and more after pooling; coordinates are integers, so squared distances are exact. "
     "Serials have 8 digits, so d = 8 x (serials used), up to about 14,000 in 65-46. <b>Assumption:</b> all points distinct. "
     "<b>Fails when:</b> inputs are small; below a cut-off both fast methods are slower than the simple ones."],
]

CELL = ParagraphStyle("c", fontName="Helvetica", fontSize=7.05, leading=8.4)
HEAD = ParagraphStyle("h", parent=CELL, fontName="Helvetica-Bold", fontSize=7.5, textColor=colors.white)
CELL2 = ParagraphStyle("c2", fontName="Helvetica", fontSize=10, leading=13)
HEAD2 = ParagraphStyle("h2", parent=CELL2, fontName="Helvetica-Bold", textColor=colors.white)


def styled(data, widths):
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E79")),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#8A9BB0")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#EEF3F8")]),
        ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
    return t


def main():
    path = os.path.join(ROOT, "proposal.pdf")
    doc = SimpleDocTemplate(path, pagesize=landscape(A4), leftMargin=8 * mm, rightMargin=8 * mm,
                            topMargin=7 * mm, bottomMargin=7 * mm,
                            title="Algorithm-selection report (proposal), group 65")
    w = doc.width
    page1 = [[Paragraph(h, HEAD) for h in HEADER]] + [[Paragraph(c, CELL) for c in r] for r in ROWS]
    page2 = [[Paragraph("Member", HEAD2), Paragraph("Contribution", HEAD2)]]
    for name, roll, sec in MEMBERS:
        page2.append([Paragraph(f"<b>{name}</b><br/>Roll no. {roll}<br/>Section {sec}", CELL2),
                      Paragraph(CONTRIBUTIONS[roll], CELL2)])
    doc.build([styled(page1, [w * x for x in (0.08, 0.19, 0.235, 0.175, 0.32)]), PageBreak(),
               styled(page2, [w * 0.2, w * 0.8])])
    print("wrote", path)


if __name__ == "__main__":
    main()
