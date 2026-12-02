# Four renamed cells per shuffled SAT demand

The four-cell matcher finished all 36 archived shuffled formulas within the existing limit of 2,000,000 logical operations and 200,000 live words per query. The previous general matcher finished three. Each formula has 70 demands. Independent replay recovered the generating signed correspondence for all 280 replacements per formula and checked all 24 UNSAT decisions and 12 SAT models. [Previous four-cell baseline](renamed-coordinates.md) · [Measured queries](../experiments/results/cnf-vacancy-matching/build.json).

## Recovering the matching

Surviving signed variables identify the donor row and occupied columns together. Each stored literal has a column bit and a row tag containing the row number and its bitwise complement in separate fields. A bitwise OR across surviving cells preserves a valid tag only when they all belong to one row. Distinct row numbers differ in at least one position, so their combined tag sets both bits for that position. The checker validates the tag once per demand and requires four fresh names and four vacant columns. The meter charges the number of machine words used by the tag and columns.

There are initially 24 assignments of four names to four columns. A sampled binary exclusion with a known endpoint proposes its column for a fresh endpoint. When both endpoints are fresh and the two rows have only one vacancy in common, the observation proposes that column for both. Each accepted assignment becomes available to anchor later observations. Three assignments in a row force the fourth by bijection. This completed every row on both 36-formula panels. The search did not require a fixed order of the four literals.

An exclusion can connect different columns. The search therefore checks the complete original clause set against the resulting matrix. If the checker repairs a permutation involving only fresh cells, the solver applies that permutation to the archived edits and to the SAT placement. A separate process decodes the saved matrix, checks it with the older full-source verifier, and compares each signed cell against the withheld generating map. Each SAT placement also satisfies the inverse-renamed source. [Matcher](../experiments/cnf_vacancy_matching.py) · [Protocol and generator](../experiments/measure_cnf_vacancy_matching.py) · [Independent replay](../experiments/results/cnf-vacancy-matching/replay.json).

| Shuffled panel | In-budget decisions | Signed cells correct before repair | Signed cells correct after repair | Maximum work | Peak words |
| --- | ---: | ---: | ---: | ---: | ---: |
| Archived four-cell replacements | 36/36 | 10,080/10,080 | 10,080/10,080 | 1,994,371 | 194,957 |
| New cells and signs, new clause and literal order | 36/36 | 10,080/10,080 | 10,080/10,080 | 1,994,785 | 194,957 |
| Misleading first exclusion | 6/6 | 1,668/1,680 | 1,680/1,680 | 1,992,901 | 196,037 |

The second panel re-encodes the same 36 formulas. The last panel uses six of their ring controls, three SAT and three UNSAT. In each, an existing cross-column exclusion is moved to the first sampled position and the names are chosen so it points to a wrong vacant column. Each initial proposal swaps two cells in one row. Applying the transposition already found by the verifier restores both names in every control. The inverse-renaming audit checks that these changes preserve every original clause. Across all 78 queries there were no capped failures and therefore zero work spent on failed attempts in this run.

## Cost of reuse

With the bank already available, the 36 archived queries cost **70,876,211 operations**, down 2.37% from the previous matcher's 72,595,109. The latter total uses the successful relaxed run for each of its 33 capped failures and omits the 65,996,995 operations those failed first attempts consumed. Successful standalone solves use 81,736,441 operations. Acquiring all twelve templates from scratch adds 22,411,513 operations to the new route, giving 93,287,724 for this panel alone. The 64,220-word bank is included in every query peak. The 78 proofs refer to 17 distinct archived patches of 566 words each. [Ledger](../experiments/results/cnf-vacancy-matching/build.json) · [Saved patches](../experiments/results/cnf-vacancy-matching/patches.json).

The measured scope is four fresh variables in each demand with enough surviving names to retrieve the template. At 15 or 16 replacements per demand, the subsequent matcher recovers all 36 shuffled queries. [Quarter-row evidence](quarter-renamed-cells.md). Reproduce this four-cell experiment with `python3 -m experiments.measure_cnf_vacancy_matching /tmp/four-renamed-cells` using a new destination directory. Two complete runs produced byte-identical result files. [Checkpoint](../experiments/results/cnf-vacancy-matching/checkpoint.json) · [Regression tests](../solver/test_cnf_vacancy_matching.py).
