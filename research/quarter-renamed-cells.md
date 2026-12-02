# Recovering a quarter of every shuffled SAT demand

The previous matcher reached the work limit on all 36 archived shuffled inputs when 15 or 16 variables were renamed in each of 70 rows. The new matcher finishes all 36 within the same limits of 2,000,000 logical operations and 200,000 live words per query. In a separate process, the verifier confirms every one of the 38,640 hidden signed replacements, all 24 UNSAT decisions and all 12 SAT models. [Previous baseline](renamed-coordinates.md) · [Per-query work and storage](../experiments/results/cnf-variable-vacancies/build.json).

| Shuffled panel and policy | In-budget decisions | Signed cells correct before full verification | Signed cells correct after verification | Maximum query work | Peak live words |
| --- | ---: | ---: | ---: | ---: | ---: |
| Archived, try the last pair | 36/36 | 38,604/38,640 | 38,640/38,640 | 1,991,956 | 187,052 |
| Fresh renaming and shuffle, try the last pair | 36/36 | 38,592/38,640 | 38,640/38,640 | 1,997,854 | 187,500 |
| Fresh renaming and shuffle, continue sampling | 36/36 | 38,636/38,640 | 38,640/38,640 | 1,987,055 | 186,396 |

The fresh panel chooses new cells, names and signs, and reshuffles both clauses and their literals on the same underlying formulas. Each panel has six distinct maps shared across related controls. The solver receives the template bank at the start of each query and no patches from earlier queries. Independent full-source replay costs at most 1,741,884 operations and 196,679 words, including the bank, stored patch and decoded matrix. [Cell-by-cell replay and model checks](../experiments/results/cnf-variable-vacancies/replay.json) · [Archived patches](../experiments/results/cnf-variable-vacancies/patches.json).

## How the matching works

The solver receives the same twelve learned templates and a raw CNF. It selects a candidate using signed marker pairs from the target demands. In each demand, surviving names identify a donor row and occupied columns. The complement gives the vacancy count independently for that row. The count of distinct fresh signed names must match. This covers unequal counts, including zero and one, for templates at most 64 columns wide and fresh identifiers that fit in a signed word. At least one surviving name per row is required. [Matcher and full-source binding](../experiments/cnf_variable_vacancies.py).

A sampled binary exclusion can nominate a column from a surviving endpoint or from an endpoint placed earlier. If both endpoints are fresh and the two rows have only one possible column in common, the observation nominates that column for both. One vacancy left in a row fixes its last name by bijection. The matcher saves ambiguous two-fresh exclusions from its first sample and revisits them once as the vacancy sets shrink. When just two names remain, both belong to the same row. The primary policy tries one of their two permutations and lets the full verifier check and, where possible, repair it. The comparison policy continues sampling for a witness.

To check the proposed matrix, the solver reads every original binary clause. For each column it stores a byte for each unordered pair of rows in a triangular array. Both clause orientations clear the same byte. Each signed cell has a view into its row's part of that array. The verifier skips blocks of zero words, reconstructs the remaining sharing permissions, and checks all cross-column exclusions. When it repairs a cycle of fresh cells, it applies the cycle to both the stored correspondence and the SAT placement. The independent replay uses the older verifier, decodes the saved patch without running the search, compares every replacement against the hidden signed renaming, and checks SAT models in both labelings. [Measurement protocol](../experiments/results/cnf-variable-vacancies/protocol.json) · [Regression tests](../solver/test_cnf_variable_vacancies.py).

## When an extra observation pays

On the archived panel, surviving endpoints supplied 29,682 assignments, newly placed endpoints supplied 4,962, and intersections of two vacancy sets supplied 1,440. Bijection forced 2,520 assignments. The solver tried the remaining 36 placements provisionally, one per formula. Rechecking 1,991 deferred exclusions fixed 967 cells during that pass, including assignments forced by bijection. Cross-column exclusions can mislead any of these proposals. The full checker applied 17 row permutations across 15 archived inputs.

Continuing to sample for the final pair finished 34/36 archived inputs. It required 25,179 and 28,045 operations above the cap to finish the other two on separate retries. On successful runs across all 36, trying the last pair saved 140,856 operations in total and reduced work on 28 inputs. On the fresh panel, continued sampling saved 185,235 operations in total. With continued sampling on the archived panel, dropping the deferred-edge revisit also finished 34/36 and added 95,588 operations across successful runs. The comparison profiles retain the work spent on every failed first attempt. [Bounded attempts and separate retries](../experiments/results/cnf-variable-vacancies/build.json).

## Cost of reuse and next comparison

With the 64,220-word bank available, the archived panel took 70,821,670 operations. The previous matcher took 76,772,913 on its successful relaxed attempts, plus 71,999,852 on the failed first attempts. Against just the successful attempts, the new matcher saved 7.75%. Charging the one-time acquisition of 22,411,513 operations gives 93,233,183 total, above the 81,736,441 operations for successful standalone solves on this panel. These are repeated-query results on known templates. A follow-up recovered the signed cells even after every name in one demand was replaced. [Whole-row recovery](anonymous-rows.md).

Reproduce the five 36-query profiles and independent replay with `python3 -m experiments.measure_cnf_variable_vacancies /tmp/quarter-row-run`, using a new destination directory. Two complete runs produced byte-identical result files. [Checkpoint and hashes](../experiments/results/cnf-variable-vacancies/checkpoint.json).
