# Merging signed binary twins in the protected selector construction

Written by the Claude assistant at the request of the main session, 2026-12-06.
Reproduce from the repository root (about 2 s):

```sh
python3 -m experiments.claude_signed_twins
```

The saved control includes the original-label witness lost after a flipped implication. [Per-presentation results and witness](../experiments/results/cnf-selector-projection/signed-twin-control.json)

## Rule and proof

Let $y$ occur **only in binary clauses**. Its signed binary neighbourhood is

$$N(y)=\{(a,s) : (a\vee s\,y)\in F\},\qquad s\in\{+1,-1\}.$$

**Signed domination.** $y$ is dominated by $\sigma x$, for a variable
$x\neq y$ and $\sigma\in\{\pm1\}$, if for every $(a,s)\in N(y)$ the clause
$(a\vee s\sigma x)$ is in $F$. Let $F'$ be $F$ with every clause containing
$y$ deleted.

**Theorem.** If $y$ is dominated by $\sigma x$, then for every assignment $A$
to the variables other than $y$:
$A$ extends to a model of $F$ $\iff$ $A\models F'$.

*Proof.* (⇒) $F'\subseteq F$. (⇐) Set $y:=\sigma x$ under $A$. A deleted
clause $(a\vee s y)$ becomes $(a\vee s\sigma x)$, which is a clause of $F'$
and so is satisfied by $A$. ∎

**Consequences.**
* $F$ and $F'$ have the same projection onto all other variables and the
  same verdict.
* Models lift by $y:=\sigma x$.
* **Signed twins** are the symmetric case, where $N(y)$ equals $N(x)$ with
  every sign multiplied by $\sigma$. Deleting the members of a twin class one
  at a time merges the class into a single representative.
* After confirming that the candidate has no other occurrences, the test uses its binary clauses. For equality detection, the key
  of $y$ is the smaller of $N(y)$ and its sign-flipped copy. It needs no
  construction metadata and works under any signed renaming.

## Experiment

`protected_selectors(seed, twins)` from
[`measure_cnf_occurrence_elimination.py`](../experiments/measure_cnf_occurrence_elimination.py)
is run with the SAT seed `[]` and the UNSAT 3-variable cube seed, twins 5
and 7. Each input is tried in four presentations: identity and signed
shuffles 42, 7 and 2026. For every input the script

1. detects signed twin classes and merges each class into one
   representative, asserting domination before every deletion;
2. checks with Z3 that the verdict of the reduced formula equals the
   verdict of the original;
3. checks the projection claim with Z3. Since $F'\subseteq F$, projections
   can differ only if some $A\models F'$ blocks a deleted twin at both
   values, and Z3 searches for such an $A$ over all deleted twins at once;
4. lifts the Z3 model of the reduced formula on SAT inputs and checks it
   against every original clause.

| seed | twins | variables / clauses | twin classes | merged variables | reduced clauses | sign-flipped class members (4 presentations) | verdict kept | projection kept | model lifts |
|---|---:|---|---:|---:|---:|---|---|---|---|
| SAT `[]` | 5 | 160 / 760 | 8 × 5 | 32 | 280 | 0, 18, 13, 14 | 4/4 | 4/4 | 4/4 |
| SAT `[]` | 7 | 176 / 1,000 | 8 × 7 | 48 | 280 | 0, 23, 25, 28 | 4/4 | 4/4 | 4/4 |
| UNSAT cube | 5 | 253 / 1,254 | 11 × 5 | 44 | 462 | 0, 16, 19, 19 | 4/4 | 4/4 | — |
| UNSAT cube | 7 | 275 / 1,650 | 11 × 7 | 66 | 462 | 0, 40, 28, 29 | 4/4 | 4/4 | — |

**The merged formula is exactly the one-twin construction.** For the
identity presentation, renaming each class representative and shifting the
selectors maps the reduced formula onto `protected_selectors(seed, 1)` clause
for clause. This holds for both seeds at 5 and at 7 twins. The twin
multiplicity, which drives the first-pivot growth (`twins - 4` per selector
in `protected_panel`), is removed completely. The shuffled presentations give
the same clause counts and width profile.

### Can the previous router solve one copy?

Yes on both seeds. We ran the one-copy formula directly, then tested the actual result of merging the five- and seven-copy inputs with their original signed labels. The latter experiment ran a single equality batch, independently replayed it, and passed the reduced clauses to the previous elimination router. All arms returned within the original ten-CPU-second allowance per input. Z3 classified every input independently. Every SAT witness satisfied all clauses in the original presentation, including the clauses removed by merging.

| Input to the comparison | Presentations | Previous elimination router | Router with selector decoding |
|---|---:|---:|---:|
| One copy, empty seed, 280 clauses | 4 | 4 SAT | 4 SAT |
| One copy, complete cube, 462 clauses | 4 | 4 UNSAT | 4 UNSAT |
| Five or seven copies, one equality batch before elimination | 16 | 8 SAT and 8 UNSAT | — |

On the one-copy SAT inputs the previous router retained 39,419–39,682 literal occurrences across its greedy elimination trace. On the UNSAT inputs it retained 110,810–111,799. Selector decoding projected 40 and 66 blocks respectively, leaving zero clauses for SAT and the eight cube clauses for UNSAT. It recorded 126 and 204 reconstruction entries respectively. These counters describe different objects and do not measure bytes. For these two seeds, equality merging alone gives the previous router sufficient structure to finish. The additional decoder avoids building the greedy trace.

Reproduce with `python3 -m experiments.measure_cnf_selector_projection --section one_copy`. The `one_copy` section records the verdict, budget outcome and operation counts of every arm. [Measurements](../experiments/results/cnf-selector-projection/summary.json)

## Controls

Both controls use the SAT seed with 5 twins and a twin pair $(x, y)$, where
$y = 37$ and the selector is $159$.

| control | edit | identical-twin detection | domination test | outcome |
|---|---|---|---|---|
| missing implication | delete $(\neg37\vee\neg159)$ | rejects $y$ | **accepts** ($N(y)\subset N(x)$) | deleting $y$ keeps the projection (Z3) and the verdict |
| flipped implication | replace it by $(37\vee\neg159)$ | rejects $y$ | rejects | forced substitution $y:=\sigma x$ **loses a projected assignment** (Z3 witness) |

* A missing implication is harmless. The weakened twin is dominated, so the
  general rule still deletes it soundly, even though exact twin matching
  no longer groups it.
* A flipped implication makes the neighbourhoods incomparable. Merging by
  substitution then removes assignments of the other variables. Z3 finds an
  assignment that extends to the original but violates the merged formula.
  The verdict happens to stay SAT for this seed, so the error is visible in
  the projection, not the answer. The test refuses this merge.

## Scope

* The rule needs $y$ to be **binary-only**. If $y$ also occurs in a longer
  clause, setting $y:=\sigma x$ need not satisfy it, and the theorem does not
  apply. Detection excludes such variables.
* A preindexed neighborhood takes one clause lookup per occurrence to check. The independent experimental implementation scans the current formula for each deletion and sorts the signed neighborhoods to build its keys. The batch router indexes these neighborhoods and checks the full batch in a separate replay.
* The batch router now projects the remaining one-twin selector blocks. The combined comparison includes signed shuffles and cases where proper containment is required. [End-to-end decisions and remainder](selector-projection.md)
