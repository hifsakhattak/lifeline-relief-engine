"""Module E - radio logs: phrase search, report comparison, compact transmission.

(1) Every start position of a phrase in the log, overlaps included.
    Primary : Knuth-Morris-Pratt, O(n + m).   Baseline: naive scan, O(nm).
(2) The minimum number of insertions, deletions and replacements turning
    report a into report b, with an edit script.
    Primary : full DP table + traceback, O(|a||b|) time and memory.
    Baseline: two-row DP, O(|a||b|) time, O(|b|) memory, distance only.
(3) A prefix-free binary code of minimum total length for the log.
    Primary : Huffman coding with our own heap, O(n + s log s), s = distinct symbols.
    Baseline: Shannon-Fano coding (not always optimal).
"""
from ..structures import MinHeap, Ops, merge_sort
from ..validation import InvalidInput, check_text


# ----------------------------------------------------------------------------- search
def kmp_table(pat):
    m = len(pat)
    fail = [0] * m
    k = 0
    comparisons = 0
    for i in range(1, m):
        while True:
            comparisons += 1
            if pat[i] == pat[k]:
                k += 1
                break
            if k == 0:
                break
            k = fail[k - 1]
        fail[i] = k
    return fail, comparisons


def kmp_search(text, pat):
    fail, pre = kmp_table(pat)
    m = len(pat)
    out = []
    k = 0
    comparisons = 0
    for i, ch in enumerate(text):
        while True:
            comparisons += 1
            if ch == pat[k]:
                k += 1
                break
            if k == 0:
                break
            k = fail[k - 1]
        if k == m:
            out.append(i - m + 1)
            k = fail[k - 1]
    return {"positions": out, "ops": Ops(char_comparisons=comparisons,
                                         preprocessing_comparisons=pre, table_entries=m)}


def naive_search(text, pat):
    n, m = len(text), len(pat)
    out = []
    comparisons = 0
    for i in range(n - m + 1):
        j = 0
        while j < m:
            comparisons += 1
            if text[i + j] != pat[j]:
                break
            j += 1
        if j == m:
            out.append(i)
    return {"positions": out, "ops": Ops(char_comparisons=comparisons)}


# ----------------------------------------------------------------------------- edit distance
def edit_script(a, b):
    n, m = len(a), len(b)
    D = [list(range(m + 1))]
    for i in range(1, n + 1):
        prev = D[-1]
        row = [i] + [0] * m
        ai = a[i - 1]
        for j in range(1, m + 1):
            x = prev[j - 1] + (ai != b[j - 1])
            y = prev[j] + 1
            z = row[j - 1] + 1
            row[j] = x if x <= y and x <= z else (y if y <= z else z)
        D.append(row)
    script = []
    i, j = n, m
    while i > 0 or j > 0:                      # prefer keep/replace, then delete, then insert
        if i > 0 and j > 0 and D[i][j] == D[i - 1][j - 1] + (a[i - 1] != b[j - 1]):
            script.append(("keep", i - 1, a[i - 1]) if a[i - 1] == b[j - 1]
                          else ("replace", i - 1, a[i - 1], b[j - 1]))
            i, j = i - 1, j - 1
        elif i > 0 and D[i][j] == D[i - 1][j] + 1:
            script.append(("delete", i - 1, a[i - 1]))
            i -= 1
        else:
            script.append(("insert", i, b[j - 1]))
            j -= 1
    script.reverse()
    return {"distance": D[n][m], "script": script,
            "ops": Ops(table_cells=(n + 1) * (m + 1)), "table_cells": (n + 1) * (m + 1)}


def edit_two_rows(a, b):
    n, m = len(a), len(b)
    prev = list(range(m + 1))
    for i in range(1, n + 1):
        row = [i] + [0] * m
        ai = a[i - 1]
        for j in range(1, m + 1):
            x = prev[j - 1] + (ai != b[j - 1])
            y = prev[j] + 1
            z = row[j - 1] + 1
            row[j] = x if x <= y and x <= z else (y if y <= z else z)
        prev = row
    return {"distance": prev[m], "script": None, "ops": Ops(table_cells=(n + 1) * (m + 1))}


def apply_script(a, script):
    """Replay an edit script on a; the result must be b (invariant check)."""
    out = []
    for op in script:
        if op[0] == "keep":
            out.append(op[2])
        elif op[0] == "replace":
            out.append(op[3])
        elif op[0] == "insert":
            out.append(op[2])
    return "".join(out)


def script_cost(script):
    return sum(1 for op in script if op[0] != "keep")


# ----------------------------------------------------------------------------- codes
def frequencies(text):
    freq = {}
    for ch in text:
        freq[ch] = freq.get(ch, 0) + 1
    return freq


def huffman(text):
    freq = frequencies(text)
    if not freq:
        return {"codes": {}, "total_bits": 0, "ops": Ops()}
    symbols = sorted(freq)                      # tie rule: leaves in symbol order
    if len(symbols) == 1:
        return {"codes": {symbols[0]: "0"}, "total_bits": freq[symbols[0]], "ops": Ops(nodes=1)}
    heap = MinHeap()
    nodes = []                                   # node id -> (left, right) or symbol
    for s in symbols:
        nodes.append(s)
        heap.push((freq[s], len(nodes) - 1), len(nodes) - 1)
    while len(heap) > 1:
        (w1, a), _ = heap.pop()
        (w2, b), _ = heap.pop()
        nodes.append((a, b))
        heap.push((w1 + w2, len(nodes) - 1), len(nodes) - 1)
    codes = {}
    stack = [(len(nodes) - 1, "")]
    while stack:
        node, code = stack.pop()
        x = nodes[node]
        if isinstance(x, str):
            codes[x] = code
        else:
            stack.append((x[0], code + "0"))
            stack.append((x[1], code + "1"))
    total = sum(freq[s] * len(codes[s]) for s in codes)
    ops = Ops(heap.stats())
    ops.add("symbols_counted", len(text))
    ops.add("nodes", len(nodes))
    return {"codes": codes, "total_bits": total, "ops": ops}


def shannon_fano(text):
    freq = frequencies(text)
    ops = Ops()
    ops.add("symbols_counted", len(text))
    if not freq:
        return {"codes": {}, "total_bits": 0, "ops": ops}
    order = merge_sort(list(freq), key=lambda s: (-freq[s], s), ops=ops)
    codes = {s: "" for s in order}
    if len(order) == 1:
        codes[order[0]] = "0"
    stack = [(0, len(order))]
    while stack:
        lo, hi = stack.pop()
        if hi - lo < 2:
            continue
        total = sum(freq[s] for s in order[lo:hi])
        best_k, best_diff, left = lo + 1, None, 0
        for k in range(lo + 1, hi):              # split point with the most even halves
            left += freq[order[k - 1]]
            ops.add("split_evaluations")
            diff = abs(total - 2 * left)
            if best_diff is None or diff < best_diff:
                best_k, best_diff = k, diff
        for s in order[lo:best_k]:
            codes[s] += "0"
        for s in order[best_k:hi]:
            codes[s] += "1"
        stack.append((lo, best_k))
        stack.append((best_k, hi))
    total = sum(freq[s] * len(codes[s]) for s in codes)
    return {"codes": codes, "total_bits": total, "ops": ops}


def is_prefix_free(codes):
    words = sorted(codes.values())
    return all(w and not b.startswith(a) for a, b in zip(words, words[1:]) for w in (a,)) \
        and all(words)


def encode(text, codes):
    return "".join(codes[ch] for ch in text)


ALGORITHMS = {"kmp": kmp_search, "naive": naive_search, "edit_dp": edit_script,
              "edit_two_rows": edit_two_rows, "huffman": huffman, "shannon_fano": shannon_fano}


def search(log, pattern, algorithm="kmp"):
    check_text("E", "log", log)
    check_text("E", "pattern", pattern)
    if len(pattern) > len(log):
        return {"positions": [], "ops": Ops(), "algorithm": algorithm}
    res = ALGORITHMS[algorithm](log, pattern)
    res["algorithm"] = algorithm
    return res


def compare(report_a, report_b, algorithm="edit_dp"):
    check_text("E", "report_a", report_a, allow_empty=True)
    check_text("E", "report_b", report_b, allow_empty=True)
    res = ALGORITHMS[algorithm](report_a, report_b)
    res["algorithm"] = algorithm
    return res


def code(log, algorithm="huffman"):
    check_text("E", "log", log)
    if algorithm not in ("huffman", "shannon_fano"):
        raise InvalidInput("E", f"unknown code algorithm {algorithm}")
    res = ALGORITHMS[algorithm](log)
    res["algorithm"] = algorithm
    return res
