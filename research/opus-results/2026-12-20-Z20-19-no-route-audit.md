# Z20-19 — the C7 lesson recurs once: U19-13's "64-hole wphp encodings that no route recognises" is wrong for 6 of its 8. The union decides 02582, 02798, 02830 and 02870 (also in D17-03's recorded union arms, which U19-13 did not consult), 02894 (v7k23, at the clock's edge) and 02630, at 6.2–9.7 s, through the family_shape, construct and tree routes. D17-P15's "undecided by every arm" holds for all but 02535, which today's early-CDCL variants decide; 0 wrong

Task (todo.md Z20-19): can the C7 correction's lesson be checked systematically? Which other December rows assumed "undecided by any route" without running the union? Report an audit of the December 19–20 rows that cite "no route", and a union run on the named sources.

## Step 1 — text audit

**Search.** `research/opus-results/2026-12-19-*.md` and `2026-12-20-*.md` (170 docs) were searched for "no route", "undecided by", "not decided by any", "no existing route", "union cannot / lacks" and "beyond every route". Six docs match.

| Doc | Claim | Rested on a union run? |
|---|---|---|
| V20-11, V20-12, W20 correction | C7 "no route" | already corrected (C7 correction) |
| D17-P15 | "26 sources remain undecided by every arm" | **yes**: AG1's three portfolio arms (v7k23, v7k23t, v7k25) |
| S19-16 / R19-16 | the order-7 Graeco member with k = 1 "remains undecided… the union also misses it (AS4)" | **yes** (AS4) |
| **U19-13** | "8 of them the 64-hole encodings that **no route recognises**" | **no**: AG1's *isolated recognisers* (matching, totalizer, hall…), not the union. T19-17's misses were one timing-sensitive union run. |

## Step 2 — union run (`experiments/claude_z20_19_audit.py`, frozen before the run in `605e725c5`)

**Sources.** D17-P15's undecided sources (ag1 ledger minus D17-03's 15 union decisions) and U19-13's 12, giving **34 sources**.

The selection also caught two of the ledger's **control** rows: 00582 (control SAT) and 02484 (control UNSAT). AG1's arms decide both, and D17-03 excluded them from its 41-source count. Here they are decided by every arm in 0.6–0.7 s, as expected.

**Arms.** v7k47 (Z20-02), v7k46 (Z20-01) and v7k23, one AE6 call each (10 s clock), v13_hints replay. Load about 22–25.

**Results (decided sources, all with replay ok, 0 wrong).**

| id | name | Origin | v7k47 | v7k46 | v7k23 |
|---|---|---|---|---|---|
| 02582 | wphp_sinz_5_64 | U19-13 | family_shape 7.19 s | timeout | family_shape 7.01 s |
| 02630 | wphp_totalizer_5_64 | U19-13 | tree 6.42 s | tree 9.76 s | tree 6.22 s |
| 02774 | a240_k3_n0_1_0 | U19-13 | timeout | timeout | v67 6.28 s |
| 02798 | wphp_bubble_3_64 | U19-13 | construct 8.83 s | timeout | construct 8.42 s |
| 02830 | wphp_commander_3_64 | U19-13 | construct 6.81 s | timeout | construct 6.68 s |
| 02870 | wphp_order_4_64 | U19-13 | family_shape 8.21 s | timeout | family_shape 8.15 s |
| 02894 | wphp_adder_3_64 | D17-P15 + U19-13 | timeout | timeout | **tree_binary 9.74 s** |
| **02535** | wphp_subset_sat_5_4 | D17-P15 | **cdcl 8.17 s** | **cdcl 5.63 s** | timeout |
| 00582 / 02484 | controls | (ledger) | 0.6–0.7 s | 0.6 s | 0.6 s |

Totals: v7k47 8 / 34, v7k46 4 / 34, v7k23 9 / 34.

Still undecided by all three arms (24), with load and the clock as stated:

- random 3-SAT UNSAT: 02186, 02188, 02189, 02235;
- 02403;
- wphp_3_8 / 4_5;
- sched_4_200 / 4_400 / subset_4_400;
- wphp_subset_4_4 / 5_4;
- bubble / commander / adder _4_64;
- exact4_sat_164, exact4_sat_renamed_84 / _164;
- random_sat 120 / 198 (and renamed);
- complete_q5_11 (and renamed).

**Findings.**

- **U19-13 is the same mistake as C7.** Its claim that the 64-hole wphp encodings have no recognising route came from the isolated recognisers. The union's family_shape, construct and tree routes decide 02582, 02630, 02798, 02830, 02870 and 02894 at 6.2–9.7 s.
- **The union records were already available.** D17-03's AG1 arms had already decided 02582, 02798, 02830 and 02870. T19-17's misses on them were clock-edge timings at that load, like 02774, which U19-13 itself labelled a timing miss.
- **D17-P15's statement holds** for its arms at the time, except that 02535 is now decided through the early-CDCL slice of v7k46 / v7k47.
- **New loss signal:** v7k46 loses four of v7k23's wphp decisions (02582, 02798, 02830, 02870). Its gate chain adds about 1–2.5 s before the union, and these sources sit at 6.7–8.4 s. AS5 / AQ6 did not contain them. The same clock competition as Z20-17.

**Answer.** One more row assumed "no route" without the union: U19-13, now corrected for 6 of its 8 "unrecognised" 64-hole sources. Its document gets a correction banner. Today's variants add 02535. The remaining 24 are genuinely undecided by the current union arms within 10 s.

Results: `experiments/results/z20-19-audit/run.json`.
