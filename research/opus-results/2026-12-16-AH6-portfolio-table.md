# AH6 / AG12: One reconstructible all-source table for X253 (208) and W6 (3,500), built only from committed ledgers by `experiments/claude_ah6_portfolio_table.py`, with one column per measured budget. Best single one-clock portfolio: X253 185 / 208 (v7k25), W6 3,474 / 3,500 (v7k23r). Counting any column (one-clock arms, isolated checked routes, offline checked decisions): X253 197 / 208, W6 3,492 / 3,500. Remainder: 11 X253 and 8 W6 sources that no committed ledger decides with a checked artifact. The growing-size obligation that remains is listed per family

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md tasks AH6 / AG12.

## Columns (`experiments/claude_ah6_portfolio_table.py`, no solver runs)

Each column comes from its own committed ledger. **Columns are never merged into one "decision":** different runs had different clocks and loads.

| column | budget | source ledgers |
|---|---|---|
| frozen | v7k23, one 10 s clock, v11 replay | X253 `x253-heldout13/j3`, W6 `x251-php-table/w6` (arm label v7k17 = v7k23) |
| v7k25 | AF12's pre-route arm, one 10 s clock, v11 replay | `af12-v7k25` |
| v7k23r | AH5's single-check arm, one 10 s clock, v11 replay | `ah5-v7k23r` |
| ag1 | AG1's portfolio column on the 41-source complement (any of v7k23 / v7k23t / v7k25, one run) | `ag1-complement-ledger` |
| iso | isolated route with a checked certificate, ≤ 10 s CPU including the check | AG1 isolated column; AF6 Hall certificates (v4); AG9 certificates < 10 s; AH7 class certificates < 10 s; AH2 as-parsed CDCL; AH3 refutations fitting 10 s |
| offline | checked decision without a clock | AC1's RUP refutations (X253 random3); AG1's checked z3 models; AH3's double-checked refutations; AG9 / AH7 certificates over 10 s |
| cell | AC16's first matching cell for W6 | AG2's correction changes no W6 cell |

**Results files:** `table.jsonl` `f649a0a0…` (one row per source with every column), `summary.json` `dea7f2d7…`.

## Totals

| set | n | frozen | v7k25 | v7k23r | ag1 | iso | offline | **best single clock** | **any column** | remainder |
|---|---|---|---|---|---|---|---|---|---|---|
| X253 | 208 | 180 | **185** | 180 | — | 0 | 12 | **185** | **197** | **11** |
| W6 | 3,500 | 3,459 | 3,471 | **3,474** | 15 | 23 | 15 | **3,474** | **3,492** | **8** |

**W6 by AC16 cell (frozen / any column):**

| cell | n | frozen | any column |
|---|---|---|---|
| C3 ordering | 15 | 15 | 15 |
| C6 capacity | 250 | 239 | **249** |
| C7 remainder | 3,235 | 3,205 | 3,228 |

## Remainder (no committed ledger decides with a checked artifact)

**X253 (11).**

| family | sources |
|---|---|
| php_mix | php_mix__3_35_0 … _4 (5) |
| shaped_hall | shaped_hall__sat_345_2_2 |
| wphp_116 | wphp__adder_3_116, wphp__bubble_2_116, wphp__commander_2_116, wphp__order_3_116, wphp__sinz_3_116 |

wphp__sinz_3_116 was decided by v7k23 in AE6's run at 9.83 s, but AE6 is not one of these columns. It sits at the clock's edge.

**W6 (8).**

| family | sources |
|---|---|
| random UNSAT (z3 says UNSAT in 2–10 s; V89 > 600 s, unchecked) | 02188 random_250_1, 02189 random_250_2, 02235 rand5_50 |
| wphp with bubble holes, k = 4 (one CDCL hole proof > 60 s, AH7) | 02806 wphp_bubble_4_64 |
| large SAT (no route in 10 s; z3 > 120 s) | 03080 exact4_sat_164, 03118 exact4_sat_renamed_164, 03172 random_sat_198, 03190 random_sat_renamed_198 |

## The obligation for growing size

Every success above is finite: checked decisions on fixed inputs. A coverage claim for growing size needs, per family, a uniform procedure plus a certificate whose construction and check are polynomial in the input for every member.

**Proved this week:**
* subset-encoded wphp: AH1, linear certificate;
* totalizer holes: AE1;
* commander holes: AF1;
* table-containing mixed chains: AG13, s < log₂ m, so AC4's probes are polynomial after the guard;
* F2u interface rigidity: AF10.

**Still open:**
* the encoded-hole families whose per-class proof is CDCL (sinz, order, adder, bubble; AH7). They need a structural proof per encoding, as AE1 / AF1 did.
* random and planted k-SAT, and large exact4 SAT. No polynomial procedure is expected unless P = NP, and none is claimed here.
* php_mix and shaped_hall at larger sizes.

The table makes each family's position explicit. A family moves out of the obligation only with an all-size proof, never with a larger finite panel.

## Files

* Script: `experiments/claude_ah6_portfolio_table.py` (rebuilds every total from the committed ledgers)
* Results: `experiments/results/ah6-portfolio-table/table.jsonl`, `summary.json`
