# LIFELINE Iteration 1: Approach Note (Group 65)

Adina Ahmad (24I-2594), Hifsa Khattak (24I-2511), Khadija Bhatti (24I-2606), section DS-A. Every number in `cases.xlsx` comes from `python generator/generate.py --seed 65`. Each module of each case gets its own random generator, seeded with the text `LIFELINE|65|<case>|<module>`. Because of this, a retry in one module never changes the numbers of another module, and running the generator again gives the same data.

## 1. From story to numbers

**Delta Flood (1).** "A flat delta of small villages joined by raised roads": we build a random tree in which each village joins a nearby earlier one, then add short extra roads until the average degree is between 2.45 and 3.0 (measured 2.68 to 3.0). "Roads go under water in waves": 3 to 5 waves. Flooded villages are risky, so 66% of the penalty draws are 2, 4 or 6, and we top this up until at least 40% of locations have penalty 2 or more. "Food and water matter most": each crate is food or water with chance 65% (measured 56% to 73% per case; the rule needs 55%). These crates are heavy (6 to 20 kg) and cheap (10 to 60), while medicine is light and valuable.

**Mountain Earthquake (2).** "A few roads and almost no alternatives": degree 2.15 to 2.45 (measured 2.0 to 2.4), with slow roads of 10 to 60 minutes. "The injured need medicine and tools": each crate is medicine or a tool with chance 58% (measured 46% to 70%; the rule needs 45%). "Bursts of urgent calls follow each aftershock": there are T/20 aftershocks, where T is the number of ticks. Each one makes three ticks six times busier, and calls in a burst are mostly priority 7 to 10. The mean priority always ends up at 6.0 or more.

**Coastal Cyclone (3).** "A port city and fishing villages": shelters get 42% of the type draws, and we enforce at least 25%. "Storm surge closes roads in waves": 3 to 5 waves. "Rescue windows are short and overlap": on tiers S and M, most windows last 10 to 90 minutes and fall inside one 3 to 7 hour surge (only the few follow-on windows are longer), so on average a window overlaps far more than 2 others. "The radio is full of noise": 8% of symbols are replaced by a random symbol and 4% get an extra random symbol, so the log uses 37 or 38 of the 38 symbols.

**Urban Flash Flood (4).** "A dense city with many alternative routes": degree 3.8 to 5.0 (measured 4.0 to 4.67), with short city roads of 1 to 25 minutes. "Calls arrive faster than anyone can answer them": 1.52 to 1.78 alarms per tick. "Rare equipment is available": each crate is rare with chance 24% (measured 17% to 28%; the rule needs 10%).

**Landslide Corridor (5).** "A single mountain highway along a gorge": a highway of V/3 to V/2 roads starts at the HQ. Side valleys hang off it, no location has more than 4 roads, and E is at most 1.2V. The farthest location is always at least floor(V/4) roads away. "A collapse cuts off whole communities": wave 0 always contains a bridge on the only route to one target. In all 7 corridor cases, the union of the waves cuts off 2 or 3 targets.

**Outbreak Camp (6).** "Medicine and water count": each crate is medicine or water with chance 64% (measured 57% to 76%; the rule needs 55%). "Supplies spoil": 68% of crates expire by hour 300 (measured 71% to 88%). "Radio beacons repeat the same messages": half of the traffic is one beacon message followed by dead air (`-`), so `-` makes up 25% to 34% of the log.

**Common to all studies.** Each wave closes 1 to max(1, E/10) roads. The road cable cost is about 1.4 × minutes plus noise, and stays between 1 and 100. About 75% of the sites are clustered around a few camps. Pipeline dimensions are a random mix of narrow (2 to 20) and wide (40 to 100). Drum prices roughly follow length, with noise and a few "bargain" lengths, and are capped at 500. In cases 00 to 45 capacity is 22% to 55% of the total crate weight; the trap cases set their own (12% in case 65-47).

## 2. Planted objects and claims

- **Tour.** Start with the nearest-neighbour tour from site 0 (ties go to the lowest site_no). Then apply 2-opt moves that keep site 0 first and are only accepted if they make the tour strictly shorter. So the planted tour is never longer than the nearest-neighbour tour, and `tour_length` is computed from it.
- **Sensor cover.** First choose the k cover nodes (2 ≤ k ≤ n/2). Every edge is then drawn with at least one end in the cover, so the cover touches every edge by construction.
- **Safety assignment.** Fix the switch values first. Each rule uses 3 different switches. If all three of its conditions would be false, one sign is flipped, so the planted assignment satisfies every rule. Duplicate rules are skipped.
- **Rations.** Pick a random subset of n/4 to n/2 items. `rations_target` is defined as their sum.
- **Counts and bounds.** Pattern counts are counted on the final log, overlaps included. `edit_bound` is the exact edit distance (Myers bit-parallel method, checked against the normal DP on 3,000 random pairs).
- **Claims (tier S).** The generator uses brute force: every crate subset, every compatible chain of windows, every way to cut the drum, every tour order and every node subset. The validator recomputes each claim with a different method (knapsack DP, earliest-finish greedy and interval DP, rod-cut DP, Held-Karp, bitmask search), and the two must agree.
- **Variety.** Ten tier-S cases are retried until value-per-kg greedy is beaten (14 hold in total). Thirteen are retried until every fewest-roads route to a target costs more than the cheapest route (13 hold). The 26 tier M and L cases get 7 low, 12 middle and 7 high rule ratios, from 2.68 to 5.89.

## 3. The traps

| Case | What we built | Why it is hostile | Checked by |
|---|---|---|---|
| 65-46 Dock order | 1,756 crates. Values sorted up, weights sorted down, serials sorted up, so value per kg also goes up. 4 of the 5 fields are monotone; expiry is random. | Sorting code that assumes random order (for example quicksort with the first or last element as pivot) gets its worst case. | V8: each field and value per kg checked by cross-multiplication; V2: 1,500 to 3,000 crates |
| 65-47 Best-looking crate | 18 crates, capacity 40. One 1 kg crate worth 10 has the best value per kg. Three "good" crates weigh 20 kg and are worth 100 each. Every other crate also weighs 20 kg, so any two of them fill the truck. | Greedy takes the light crate and one good crate, then 19 kg are left and nothing fits: 110 against the best 200 (55%). | V8: greedy and DP optimum recomputed |
| 65-48 Shortest looks cheapest | 1,969 locations. A backbone of 620 to 700 roads (measured longest distance at least 675 roads). Target 0 is 2 roads away through a 60-minute checkpoint with penalty 6, or 4 roads away on a 1-minute service road. | The fewest-roads route costs 128 and the cheapest costs 6, so BFS gives a route 21 times too expensive. | V8: longest distance by double BFS sweep; fewest-roads cost against Dijkstra |
| 65-49 Near miss | 65,130 symbols. 97% of the log is the letter V repeated, with 33 short bursts of noise that each start with the same symbol. Every pattern is V repeated (length minus 1) times plus one last symbol. | The first m-1 symbols of every pattern match at 95% to 97% of start positions, but whole matches are rare (33, or 0 for length 40). Naive search does about m comparisons per position. | V8: block coverage and prefix share (KMP); V5: counts |

## 4. What will be hard

| Study | Hardest decision 1 | Hardest decision 2 |
|---|---|---|
| 1 Delta | Route (B): 66% of villages have penalty 2 or more, so the cheapest route often uses more roads than the fewest-roads one. | Cargo (A): heavy, cheap food against light, valuable medicine, so value-per-kg greedy loses. |
| 2 Earthquake | Queue (D): aftershock bursts of priority 7 to 10 give long ties, so the tick and alarm_id tie rules decide the order. | Cable (F): degree near 2 leaves almost no spare roads once a wave closes some. |
| 3 Cyclone | Windows (C): many short windows in a few hours, so the best count and the best value pick different windows. | Radio (E): noise makes the two reports far apart, so the edit scripts are long. |
| 4 Urban | Queue (D): 1.5 to 1.8 alarms per tick and only one answered, so the backlog keeps growing. | Route (B): degree up to 5 gives many routes of almost equal cost, so the heap does most of the work. |
| 5 Corridor | Route (B): the union of waves always cuts off a target, so "no route" must be detected and reported. | Cable (F): only the reachable part can be cabled; a tree over all V does not exist. |
| 6 Outbreak | Radio (E): beacons and dead air make the log very repetitive; the symbol counts are very skewed for the code. | Cargo (A): most crates spoil by hour 300, so the day's values change the best load. |
