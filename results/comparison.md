# Primary vs baseline (from results.csv)

Time ratio = baseline median time / primary median time (above 1: the primary is faster).

## A_knapsack (primary: knapsack_dp)

| size | knapsack_dp time s | greedy_ratio time s | greedy_ratio / knapsack_dp time | notes |
|---|---|---|---|---|
| 50 | 0.0003732 | 5.69e-05 | 0.15 | knapsack_dp: value=2141; greedy_ratio: value=2141 |
| 100 | 0.001561 | 0.0001233 | 0.08 | knapsack_dp: value=4137; greedy_ratio: value=4137 |
| 200 | 0.007797 | 0.0002824 | 0.04 | knapsack_dp: value=7932; greedy_ratio: value=7929 |
| 400 | 0.0378 | 0.0006471 | 0.02 | knapsack_dp: value=15725; greedy_ratio: value=15724 |
| 800 | 0.1392 | 0.001431 | 0.01 | knapsack_dp: value=30748; greedy_ratio: value=30747 |
| 1600 | 0.6911 | 0.00345 | 0.00 | knapsack_dp: value=61257; greedy_ratio: value=61248 |

## B_routes (primary: dijkstra_heap)

| size | dijkstra_heap time s | bellman_ford time s | bellman_ford / dijkstra_heap time | notes |
|---|---|---|---|---|
| 500 | 0.000938 | 0.0005541 | 0.59 |  |
| 1000 | 0.002216 | 0.001359 | 0.61 |  |
| 2000 | 0.004839 | 0.003367 | 0.70 |  |
| 4000 | 0.01074 | 0.007063 | 0.66 |  |
| 8000 | 0.0235 | 0.0173 | 0.74 |  |
| 16000 | 0.05256 | 0.03812 | 0.73 |  |

## C_count (primary: greedy_finish)

| size | greedy_finish time s | greedy_start time s | greedy_start / greedy_finish time | notes |
|---|---|---|---|---|
| 250 | 0.0002465 | 0.0002197 | 0.89 | greedy_finish: count=25; greedy_start: count=8 |
| 500 | 0.0005255 | 0.0005057 | 0.96 | greedy_finish: count=50; greedy_start: count=21 |
| 1000 | 0.00113 | 0.001087 | 0.96 | greedy_finish: count=128; greedy_start: count=64 |
| 2000 | 0.002365 | 0.0024 | 1.01 | greedy_finish: count=250; greedy_start: count=127 |
| 4000 | 0.005662 | 0.005694 | 1.01 | greedy_finish: count=385; greedy_start: count=177 |
| 8000 | 0.01212 | 0.01283 | 1.06 | greedy_finish: count=465; greedy_start: count=185 |

## C_value (primary: dp_binary_search)

| size | dp_binary_search time s | dp_linear_scan time s | greedy_value time s | dp_linear_scan / dp_binary_search time | greedy_value / dp_binary_search time | notes |
|---|---|---|---|---|---|---|
| 250 | 0.00034 | 0.0007108 | 0.0003987 | 2.09 | 1.17 | dp_binary_search: value=1392; dp_linear_scan: value=1392; greedy_value: value=838 |
| 500 | 0.0007167 | 0.00127 | 0.0008735 | 1.77 | 1.22 | dp_binary_search: value=2988; dp_linear_scan: value=2988; greedy_value: value=1826 |
| 1000 | 0.001556 | 0.002504 | 0.002165 | 1.61 | 1.39 | dp_binary_search: value=7665; dp_linear_scan: value=7665; greedy_value: value=5257 |
| 2000 | 0.003491 | 0.005558 | 0.005471 | 1.59 | 1.57 | dp_binary_search: value=15646; dp_linear_scan: value=15646; greedy_value: value=11229 |
| 4000 | 0.009144 | 0.02396 | 0.01315 | 2.62 | 1.44 | dp_binary_search: value=24350; dp_linear_scan: value=24350; greedy_value: value=17888 |
| 8000 | 0.02119 | 0.1643 | 0.02517 | 7.76 | 1.19 | dp_binary_search: value=29536; dp_linear_scan: value=29536; greedy_value: value=20112 |

## D_queue (primary: binary_heap)

| size | binary_heap time s | linear_scan time s | linear_scan / binary_heap time | notes |
|---|---|---|---|---|
| 1000 | 0.01352 | 0.02834 | 2.10 | binary_heap: max_backlog=308; linear_scan: max_backlog=308 |
| 2000 | 0.02478 | 0.1168 | 4.71 | binary_heap: max_backlog=645; linear_scan: max_backlog=645 |
| 4000 | 0.07301 | 0.4995 | 6.84 | binary_heap: max_backlog=1296; linear_scan: max_backlog=1296 |
| 8000 | 0.1424 | 1.883 | 13.22 | binary_heap: max_backlog=2403; linear_scan: max_backlog=2403 |
| 16000 | 0.285 | 7.849 | 27.54 | binary_heap: max_backlog=5272; linear_scan: max_backlog=5272 |
| 32000 | 0.6214 | 32.62 | 52.50 | binary_heap: max_backlog=11246; linear_scan: max_backlog=11246 |

## E_search (primary: kmp)

| size | kmp time s | naive time s | naive / kmp time | notes |
|---|---|---|---|---|
| 10000 | 0.002907 | 0.00305 | 1.05 | kmp: matches=1; naive: matches=1 |
| 20000 | 0.006244 | 0.007514 | 1.20 | kmp: matches=3; naive: matches=3 |
| 40000 | 0.01181 | 0.01284 | 1.09 | kmp: matches=1; naive: matches=1 |
| 80000 | 0.02369 | 0.02339 | 0.99 | kmp: matches=1; naive: matches=1 |
| 160000 | 0.03807 | 0.04233 | 1.11 | kmp: matches=1; naive: matches=1 |
| 320000 | 0.08235 | 0.08967 | 1.09 | kmp: matches=1; naive: matches=1 |

## E_search_nearmiss (primary: kmp)

| size | kmp time s | naive time s | naive / kmp time | notes |
|---|---|---|---|---|
| 2000 | 0.001049 | 0.009419 | 8.98 | kmp: matches=0; naive: matches=0 |
| 4000 | 0.002077 | 0.01579 | 7.60 | kmp: matches=1; naive: matches=1 |
| 8000 | 0.004153 | 0.03633 | 8.75 | kmp: matches=1; naive: matches=1 |
| 16000 | 0.00824 | 0.06168 | 7.49 | kmp: matches=6; naive: matches=6 |
| 32000 | 0.01463 | 0.1306 | 8.93 | kmp: matches=19; naive: matches=19 |
| 64000 | 0.03277 | 0.2805 | 8.56 | kmp: matches=33; naive: matches=33 |

## E_edit (primary: dp_traceback)

| size | dp_traceback time s | dp_two_rows time s | dp_two_rows / dp_traceback time | notes |
|---|---|---|---|---|
| 64 | 0.001943 | 0.001878 | 0.97 | dp_traceback: distance=9; dp_two_rows: distance=9 |
| 128 | 0.002906 | 0.007383 | 2.54 | dp_traceback: distance=25; dp_two_rows: distance=25 |
| 256 | 0.03046 | 0.02331 | 0.77 | dp_traceback: distance=42; dp_two_rows: distance=42 |
| 512 | 0.119 | 0.107 | 0.90 | dp_traceback: distance=79; dp_two_rows: distance=79 |
| 1024 | 0.4823 | 0.4728 | 0.98 | dp_traceback: distance=120; dp_two_rows: distance=120 |
| 2048 | 2.084 | 2.077 | 1.00 | dp_traceback: distance=276; dp_two_rows: distance=276 |

## E_code (primary: huffman)

| size | huffman time s | shannon_fano time s | shannon_fano / huffman time | notes |
|---|---|---|---|---|
| 10000 | 0.002207 | 0.002311 | 1.05 | huffman: bits=48100; shannon_fano: bits=48174 |
| 20000 | 0.004094 | 0.004003 | 0.98 | huffman: bits=97615; shannon_fano: bits=97836 |
| 40000 | 0.009023 | 0.007877 | 0.87 | huffman: bits=196790; shannon_fano: bits=197262 |
| 80000 | 0.01609 | 0.01523 | 0.95 | huffman: bits=392645; shannon_fano: bits=393419 |
| 160000 | 0.02677 | 0.02918 | 1.09 | huffman: bits=784535; shannon_fano: bits=786073 |
| 320000 | 0.06358 | 0.05357 | 0.84 | huffman: bits=1535449; shannon_fano: bits=1537193 |

## F_cable (primary: prim_heap)

| size | prim_heap time s | kruskal_union_find time s | kruskal_union_find / prim_heap time | notes |
|---|---|---|---|---|
| 500 | 0.002158 | 0.001804 | 0.84 | prim_heap: cable=11686; kruskal_union_find: cable=11686 |
| 1000 | 0.004892 | 0.00396 | 0.81 | prim_heap: cable=23917; kruskal_union_find: cable=23917 |
| 2000 | 0.01086 | 0.008316 | 0.77 | prim_heap: cable=48296; kruskal_union_find: cable=48296 |
| 4000 | 0.02324 | 0.01761 | 0.76 | prim_heap: cable=94565; kruskal_union_find: cable=94565 |
| 8000 | 0.05181 | 0.0367 | 0.71 | prim_heap: cable=192411; kruskal_union_find: cable=192411 |
| 16000 | 0.1163 | 0.08214 | 0.71 | prim_heap: cable=380027; kruskal_union_find: cable=380027 |

