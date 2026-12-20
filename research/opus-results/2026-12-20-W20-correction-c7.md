# Correction (December 20): the C7 sources that z3 and V89 could not decide are not union misses. v7k23 certifies all 7 of V20-11's "undecided" sources in 1.1–2.7 s

While building W20-01's smoke test, I found that the frozen union v7k23 certifies w6:02814 (`sched_bubble_4_400`) by its `v67` route in 2.6 s. V20-11 had called that source undecided by any existing route. A direct check of all seven sources: v7k23 through `AE6.call` (10 s clock), certificates replayed by verifier v11, load about 24.

| Source | Lineage | v7k23 | Route | CPU | Replay |
|---|---|---|---|---|---|
| 02814 | sched_bubble_4_400 | certified UNSAT | v67 | 2.67 s | cert:ok |
| 02638 | sched_totalizer_4_400 | certified UNSAT | v67 | 2.35 s | cert:ok |
| 03281 | tseitin3_d4_renamed_80 | certified UNSAT | transcript_onehot3 | 1.06 s | cert:ok |
| 03107 | match_commander_renamed_17 | certified UNSAT | w8 | 1.13 s | cert:ok |
| 02284 | v47_d8_40_0 | certified UNSAT | v67 | 1.23 s | cert:ok |
| 03141 | ec_d6_renamed_41 | certified UNSAT | w8 | 1.06 s | cert:ok |
| 03121 | ec_d6_21 | certified UNSAT | w8 | 1.12 s | cert:ok |

**What C7 is.** S19-13's "C7" (3,243 sources, a seeded 200-source sample) is the set U19-21, T19-13, V20-03, V20-04, V20-11 and V20-12 worked from. Those tasks asked whether **z3 and V89** decide these sources. Which panel or partition C7 was drawn from was not re-derived here. These seven are not misses of the frozen union: v7k23's structural routes (v67, w8, transcript_onehot3) certify each within 3 s.

**What this corrects.**

| Where | Wrong statement | Corrected |
|---|---|---|
| V20-11 | "02284 is in the C7 complement only because the union does not run the wide-XOR route"; "6 / 7 remain undecided by any existing route" | The union decides all 7. The lineages, structures and AG1-recogniser declines in V20-11 stand. |
| V20-12 | "2 of V20-11's 6 remaining C7 sources now have checked certificates" | The union already certified both (w8). V20-12's contribution is a direct parity certificate (693 lines, 0.14 s) for sources that z3 and V89 cannot refute, not a new decision. |
| W20-01 | premise "the union lacks it" | The union decides 02284 in 1.2 s, so an XOR gate gains nothing there. |
| W20-03, W20-19, W20-20, W20-23, W20-24 | premises built on "no route decides these" | Their structure questions remain, but none of them can add a union decision for these sources. |

**Addendum (06:00): U19-21's three z3-only refutations are union-certified too.** Same check, same load:

| Source | Lineage | v7k23 | Route | CPU | Replay |
|---|---|---|---|---|---|
| 03161 | complete_13 | certified UNSAT | w8 | 1.73 s | cert:ok |
| 03117 | exact4_renamed_161 | certified UNSAT | w8 | 0.96 s | cert:ok |
| 02780 | a240_k3_n2_0_0 | certified UNSAT | v67 | 7.96 s | cert:ok |

So "z3's verdicts on these sources stay unchecked claims" (U19-21, V20-03) is true of **z3's own proofs** only. The sources have checked certificates from the union. The z3-log work (V20-03, V20-04, W20-04 / W20-05) is about making z3's proofs checkable, not about deciding these sources.

The rows are updated in todo.md. U19-21, V20-03 and V20-04 concern z3 / V89 and their proofs, so they are unaffected.

Data: `experiments/results/w20-correction-c7/run.json`.
