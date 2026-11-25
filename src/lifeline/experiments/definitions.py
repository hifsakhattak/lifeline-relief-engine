"""The experiments: for every module, a primary algorithm and its baseline on at
least five geometrically spaced sizes (Section 7.3).

Each experiment defines:
  sizes      - the input sizes (each double the previous one)
  build      - (data, size) -> (args, size2, instance description), not timed
  algorithms - name -> function(*args) -> result with an "ops" counter
  op         - the one meaningful operation reported in the ops column
  quality    - optional: a number describing the answer (for the note column)
"""
from ..modules import alarms, cable, inventory, radio, routes, scheduling
from . import instances as I


def _ops(*names):
    def f(ops):
        return sum(ops.get(n, 0) for n in names)
    return f


def _either(first, *rest):
    """The primary algorithm's own counter if it has one, otherwise the sum of the
    baseline's counters (so each algorithm reports one count, as in README section 5)."""
    def f(ops):
        return ops[first] if first in ops else sum(ops.get(n, 0) for n in rest)
    return f


def _knap(data, n):
    items, cap = I.crates(data, n)
    return (inventory.day_values([(c[0], c[1], c[2], c[3]) for c in items]), cap), cap, \
        f"pool of {n} crates from master, capacity 40% of weight"


def _net(data, V):
    V, roads, pens = I.synthetic_network(V)
    adj = routes.build_adjacency(V, roads)
    return (adj, pens), len(roads), f"synthetic connected graph V={V}, E={len(roads)}, seed 65"


def _net_cable(data, V):
    V, roads, pens = I.synthetic_network(V)
    return (V, roads), len(roads), f"synthetic connected graph V={V}, E={len(roads)}, seed 65"


def _win(data, n):
    w = I.windows(data, n)
    return (w,), "", f"pool of {n} windows from master (shifted 1440 min per case)"


def _inc(data, n):
    inc = I.incidents(data, n)
    return (inc,), inc[-1][1] + 1 if inc else 0, f"pool of {n} alarms from master (ticks shifted)"


def _search(data, n):
    text = I.log(data, n)
    pat = text[n // 2: n // 2 + 12]
    return (text, pat), len(pat), f"pooled master log of {n} symbols, pattern of 12 taken from the middle"


def _nearmiss(data, n):
    text, pat = I.near_miss_log(data, n)
    return (text, pat), len(pat), f"first {n} symbols of trap case 65-49, its 20-symbol near-miss pattern"


def _edit(data, n):
    a, b = I.reports(data, n)
    return (a, b), len(b), f"pooled master reports, |a|={len(a)}, |b|={len(b)}"


def _code(data, n):
    return (I.log(data, n),), "", f"pooled master log of {n} symbols"


EXPERIMENTS = {
    "A_knapsack": dict(
        module="A", sizes=[50, 100, 200, 400, 800, 1600], build=_knap,
        algorithms={"knapsack_dp": inventory.knapsack_dp, "greedy_ratio": inventory.greedy_ratio},
        op=_either("table_cells", "items_examined", "sort_comparisons"),
        op_name="table cells computed (DP); items examined + sort key comparisons (greedy)",
        quality=lambda r: f"value={r['value']}"),
    "B_routes": dict(
        module="B", sizes=[500, 1000, 2000, 4000, 8000, 16000], build=_net,
        algorithms={"dijkstra_heap": routes.dijkstra, "bellman_ford": routes.bellman_ford},
        op=_either("edges_examined", "relaxations_attempted"),
        op_name="edges examined (Dijkstra) / relaxations attempted = edges examined per pass (Bellman-Ford)",
        quality=None, result_ops=lambda r: r[2]),
    "C_count": dict(
        module="C", sizes=[250, 500, 1000, 2000, 4000, 8000], build=_win,
        algorithms={"greedy_finish": scheduling.count_greedy_finish,
                    "greedy_start": scheduling.count_greedy_start},
        op=_ops("sort_comparisons", "items_examined"),
        op_name="sort key comparisons + windows examined",
        quality=lambda r: f"count={r['count']}"),
    "C_value": dict(
        module="C", sizes=[250, 500, 1000, 2000, 4000, 8000], build=_win,
        algorithms={"dp_binary_search": scheduling.value_dp_binary,
                    "dp_linear_scan": scheduling.value_dp_linear,
                    "greedy_value": scheduling.value_greedy},
        op=_ops("sort_comparisons", "search_steps", "table_cells", "items_examined"),
        op_name="sort key comparisons + search steps + table cells (+ windows examined)",
        quality=lambda r: f"value={r['value']}"),
    "D_queue": dict(
        module="D", sizes=[1000, 2000, 4000, 8000, 16000, 32000], build=_inc,
        algorithms={"binary_heap": alarms.release_heap, "linear_scan": alarms.release_linear},
        op=_ops("heap_comparisons", "comparisons"),
        op_name="key comparisons",
        quality=lambda r: f"max_backlog={r['max_backlog']}"),
    "E_search": dict(
        module="E", sizes=[10000, 20000, 40000, 80000, 160000, 320000], build=_search,
        algorithms={"kmp": radio.kmp_search, "naive": radio.naive_search},
        op=_ops("char_comparisons"), op_name="character comparisons (KMP table built separately)",
        quality=lambda r: f"matches={len(r['positions'])}"),
    "E_search_nearmiss": dict(
        module="E", sizes=[2000, 4000, 8000, 16000, 32000, 64000], build=_nearmiss,
        algorithms={"kmp": radio.kmp_search, "naive": radio.naive_search},
        op=_ops("char_comparisons"), op_name="character comparisons",
        quality=lambda r: f"matches={len(r['positions'])}"),
    "E_edit": dict(
        module="E", sizes=[64, 128, 256, 512, 1024, 2048], build=_edit,
        algorithms={"dp_traceback": radio.edit_script, "dp_two_rows": radio.edit_two_rows},
        op=_ops("table_cells"), op_name="table cells computed",
        quality=lambda r: f"distance={r['distance']}"),
    "E_code": dict(
        module="E", sizes=[10000, 20000, 40000, 80000, 160000, 320000], build=_code,
        algorithms={"huffman": radio.huffman, "shannon_fano": radio.shannon_fano},
        op=_ops("symbols_counted", "heap_comparisons", "sort_comparisons", "split_evaluations"),
        op_name="symbols counted + heap/sort key comparisons (+ split evaluations)",
        quality=lambda r: f"bits={r['total_bits']}"),
    "F_cable": dict(
        module="F", sizes=[500, 1000, 2000, 4000, 8000, 16000], build=_net_cable,
        algorithms={"prim_heap": cable.prim, "kruskal_union_find": cable.kruskal},
        op=_ops("edges_examined", "heap_comparisons", "sort_comparisons", "find_steps"),
        op_name="edges examined + heap/sort key comparisons + find steps",
        quality=lambda r: f"cable={r['total_cable']}"),
}

QUICK_SIZES = {k: v["sizes"][:3] if k != "B_routes" else [100, 200, 400] for k, v in EXPERIMENTS.items()}
