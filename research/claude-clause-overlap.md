# Pairwise clause-overlap counting versus the seven root recognizers

Written by the Claude assistant at the request of the main session, 2026-12-05.
Code: [`experiments/claude_clause_overlap.py`](../experiments/claude_clause_overlap.py),
run with `python3 -m experiments.claude_clause_overlap` from the repository root
to reproduce the census and per-input checks.

## Rule

Normalize the CNF with `normalize`. Let $B_C$ be the set of assignments that
falsify clause $C$, so $|B_C| = 2^{n-|C|}$ over an $n$-variable universe. Join
$C$ and $D$ when $B_C\cap B_D\neq\emptyset$, i.e. when neither contains the
complement of a literal of the other; then $|B_C\cap B_D| = 2^{n-|C\cup D|}$.

**Lemma.** A set of clauses is falsified by a common assignment iff it is a
clique of this graph. *Proof.* A set of literals is simultaneously false iff
it contains no complementary pair, and complementarity is a property of pairs.
Hence the graph is triangle-free iff every assignment falsifies at most two
clauses. In that case no point of the cube lies in three sets $B_C$, so
inclusion–exclusion truncated after pairs is exact:

$$\#\text{models} = 2^n-\sum_C 2^{n-|C|}+\sum_{\{C,D\}\in E}2^{n-|C\cup D|}.$$

The formula is SAT iff this integer is positive. If the graph has a triangle,
the rule declines and returns that triangle as evidence.

**Cost.** With $m$ clauses of maximum width $w$ on $n$ variables:
first normalize the input (polynomial in the raw literal encoding). On the
normalized formula, perform $\binom m2$ compatibility
tests with hash sets, $O(m^2w)$; triangle test $O(\sum_{e}\min\deg)\le
O(m\,|E|)\le O(m^3)$; $m+|E|$ additions of $(n{+}1)$-bit integers,
$O(m^2 n)$ bit operations, plus $O(|E|w)$ for union sizes. Total
$O(m^2(w+n)+m^3)$ after normalization, counting compact variable labels as
words. On accepted inputs each assignment contributes at most twice to the
single-clause sum and at most once to the pair sum, so the signed running
count has magnitude at most $2^n$. Absent universe variables multiply the
count by a power of two. Writing a dense count for a separately declared
universe also costs up to one bit per declared variable. For SAT decision,
only variables occurring in the normalized input are needed.

## Exhaustive corpora (oracle: all 8 assignments of $x_1,x_2,x_3$)

For every input the script asserts: rule recognizes ⇔ max simultaneously
falsified clauses ≤ 2, and every accepted count equals the brute-force count.
"Baseline" means at least one of the seven `classify(cnf, 8, Counter())`
outcomes is `recognized` on the normalized formula, before branching or
decomposition.

| corpus | inputs | SAT/UNSAT | baseline | rule | both | newly covered | rule misses, baseline has | still uncovered |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| ≤3 distinct nonempty non-tautological clauses | 2,952 | 2,853 / 99 | 2,666 | 2,684 | 2,398 | **286** (all SAT) | 268 | **0** |
| subsets of the 8 full-width clauses | 256 | 255 / 1 | 192 | 256 | 192 | **64** (63 SAT, 1 UNSAT) | 0 | **0** |
| exactly 4 distinct nonempty non-tautological clauses | 14,950 | 13,388 / 1,562 | 11,199 | 10,202 | 7,046 | **3,156** (2,916 SAT, 240 UNSAT) | 4,153 | **595** (583 SAT, 12 UNSAT) |

The enlarged union covers the first two corpora completely. It still misses
595 inputs in the four-clause census on the same variables. I independently
checked that census by representing each clause's falsifying assignments as
an eight-bit mask and intersecting the masks for every triple. Rows are
separate experiments because the full-width corpus overlaps the others.

## Growing families missed by all seven and decided by the rule

All three are checked by brute force up to 14 variables and by the rule up
to 515 variables. Above 8 variables `classify` reports `single_parity` as
`unresolved` (width cap); the arguments below show it is excluded at every
size, since a single-parity encoding needs all clauses of full width.

**SAT, $S_n$ ($n\ge3$), variables $x_1..x_n,y$:**
$P=(x_1\vee\dots\vee x_n)$, $N=(\bar x_1\vee\dots\vee\bar x_n)$,
$E=(x_1\vee x_2\vee y)$, $F=(\bar x_1\vee\bar x_2\vee\bar y)$.
Every pair except $P$–$E$ and $N$–$F$ clashes on $x_1$, so the graph is a
matching of two edges. Count
$2^{n+1}-(2+2+2^{n-2}+2^{n-2})+(1+1)=3\cdot2^{n-1}-2>0$.
Both edges are genuine overlaps: neither clause of a pair subsumes the other.
Seven excluded: $P$ has ≥2 positive literals (Horn) and no negative literal
(zero-valid); $N$ has ≥2 negatives (dual Horn), no positive literal
(one-valid), and is an all-negative clause of width ≥3 (matching); width ≥3
(2-CNF); widths are not all $n+1$ (parity).

**UNSAT, $U_n$ ($n\ge4$), variables $x_1..x_n,y$:** let $\ell_i=x_i$ for odd
$i$ and $\bar x_i$ for even $i$. $T_k=(\bar\ell_1\vee\dots\vee\bar\ell_{k-1}\vee\ell_k)$
for $k\le n$, $T_{n+1}=(\bar\ell_1\vee\dots\vee\bar\ell_n)$, and
$E=(\bar x_1\vee x_2\vee y)$. The $B_{T_k}$ are the leaves of a decision path,
pairwise disjoint and covering the cube, so $U_n$ is UNSAT. $E$ clashes with
$T_1=(x_1)$ and $T_2=(\bar x_1\vee\bar x_2)$ and meets every $T_k$, $k\ge3$
(they all contain $\bar x_1,x_2$ and no $y$): a star with $n-1$ genuine
overlaps ($E$ has $y$, the $T_k$ do not, so no subsumption either way). The
$T_k$, $k\ge3$, tile the quarter $x_1\bar x_2$, so the pair terms sum to
$2^{n-2}=|B_E|$ and the count is $2^{n+1}-2^{n+1}-2^{n-2}+2^{n-2}=0$.
Seven excluded: $T_1$ all-positive, $T_2$ all-negative, $T_{n+1}$ contains
$x_2,x_4$ and $\bar x_1,\bar x_3$, width ≥3, mixed clauses, unequal widths.

**Caveat and unit-free variant $W_n$.** $U_n$ is refuted by unit propagation
from $T_1$, so it shows strict expansion of the seven *root recognizers*
only. $W_n$ takes two variable-disjoint copies of $U_n$ and adds $z$ to every
clause of the first and $\bar z$ to every clause of the second. All clauses
have width ≥2, so propagation is inert at the root; cross-copy pairs clash on
$z$, so the graph is two disjoint stars, and the count is $0$ by the same
calculation. $(z\vee x_1)$ is all-positive and $(\bar z\vee\bar x'_1\vee\bar x'_2)$
all-negative, so the seven stay excluded. (Failed-literal probing on $z$ would
still refute it; the rule needs no search.)

Measured at the largest sizes: $U_{512}$ has 514 clauses, 131,841 pair tests,
511 triangle visits, 0.59 s; $W_{256}$ has 516 clauses, 0.39 s. Pair testing
dominates, as the quadratic bound predicts.

## Controls outside the enlarged union

**SAT control** (5 variables): $S_4$ plus $G=(x_1\vee x_3\vee y)$.
$P,E,G$ are all positive and pairwise compatible, so the rule declines with
that triangle; baseline cell `EEEEEEE`; brute force gives 20 models, maximum 3
simultaneously falsified clauses. No clause subsumes another, so subsumption
removal does not bring it back into the rule.

**UNSAT control** (5 variables): $U_4$ plus $G=(\bar x_1\vee x_2\vee x_4\vee y)$,
triangle $\{E,G,T_3\}$, 0 models. Here $T_3=(\bar x_1\vee x_2\vee x_3)$,
so all three clauses can be false at once. $E$ subsumes $G$, so
subsumption elimination returns it to $U_4$. A subsumption-free UNSAT control
needs a genuine triple overlap; none exists on three variables with ≤3
clauses, because the union already covers that corpus.

## What is not established

* The comparison is only against the seven root recognizers. Unit propagation
  refutes $U_n$ and has no initial unit on $S_n$ or $W_n$. Trying both values
  of the guard refutes $W_n$ by propagation in each branch.
  Strict expansion over the full portfolio (branching, decomposition,
  matching, Hall certificates) is not tested here.
* Truncated inclusion–exclusion for counting is classical (e.g. Iwama's 1989
  counting-based SAT test). The natural generalization — clique number
  $\le k$ gives an exact count from cliques of size $\le k$, polynomial for
  fixed $k$ with $O(m^k)$ terms — is stated, not implemented.
* The rule is sensitive to redundant clauses: adding a subsumed clause can
  create a triangle (UNSAT control). Running subsumption removal first is an
  obvious, polynomial preprocessing step that was not part of the claim.
