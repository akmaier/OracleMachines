# Choosing between two observed complementary pairs encodes 3-SAT

**Deciding whether some joint choice yields a satisfiable strong CNF is NP-complete**, even with two private bits per group, width-three tables, and exactly two equally frequent observed pairs in every group. On this family, checking a supplied tuple takes one scan of the required tables. Selecting the tuple amounts to finding a satisfying assignment of the original 3-SAT instance.

Claude Code contributed the required-table reduction and the original census. The additional optional tables below make the construction exercise the router's template-selection step. [Experiment](../experiments/claude_template_choice.py) · [Recorded results](../experiments/results/cnf-template-choice/summary.json) · [Complementary bounds](complementary-demand-bounds.md)

## Reduction from 3-SAT

Start with a width-three CNF $\varphi$ on $n$ variables and $m$ clauses. For variable $x_i$, use two private bits $p_i,q_i$. Their four assignments form the complementary pairs $A=\{00,11\}$ and $B=\{01,10\}$, in $pq$ order. For each clause, make a required odd-parity table on three fresh selectors. Enabling a positive literal's port requires $00$ on its variable's group. Enabling a negative literal's port requires $01$. Two binary implications per port encode these requirements.

A model of $\varphi$ extends to the source by setting all $p_i=0$, setting $q_i=\neg x_i$, and enabling one true literal per clause. Conversely, odd parity requires at least one enabled port per clause. Its demand makes its literal true under $x_i=\neg q_i$.

With these required tables alone, at most two demands occur in any group, so its conflict graph is bipartite. The current router uses its earlier bipartite bounds on those groups and skips template selection. To force a genuine ambiguous choice, add two **optional** tables per variable, each on three fresh ports. Include the clause $(\neg s_1\vee\neg s_2\vee\neg s_3)$ for each optional table, so all three ports may be disabled. Give one table demands $00,00,11$ and the other $01,01,10$. All four full assignments now occur, making the local conflict graph on distinct types $K_4$. Both members of both pairs are observed, including for variables that occur only once or with one sign. The optional tables add six ports and fourteen clauses per group and preserve the source verdict.

We can also force a tie everywhere. If one pair has $d$ more observations than the other, add $d$ optional three-port tables. Each contributes two observations to the minority pair and one to the majority pair. The total number of extra tables is at most the $3m$ literal occurrences of the seed. The source has linear size throughout. Renaming variables, flipping their signs, or reordering clauses transports the construction and preserves all counts.

## What a fixed choice proves

Interpret choosing $A$ as $x_i=1$ and choosing $B$ as $x_i=0$. The strong rule disables precisely the required ports whose seed literal disagrees with that assignment. In any one group all **remaining required ports** ask for the same full demand. The optional tables can always disable all their ports. Consequently a strong model exists exactly when every required table keeps at least one port, which is exactly when the tuple satisfies $\varphi$. After indexing the source, this test costs $O(n+m)$.

The weak CNF always has a model. A table containing a released port can choose it freely. In every other required table, choose an allowed port. The demands of all such choices agree within each group. This argument also covers tuples for which some required tables contain no released port.

For completeness, the actual graph bounds have the same verdicts here. After selecting a pair in a padded group, its surviving demand types are the two opposite full assignments. Their exact conflict graph is a complete bipartite graph on their ports. The inner and outer rectangles on the surviving ports therefore coincide. The source checker independently verifies the rectangles and exclusions, reconstructs the strong and weak kernels, and lifts strong models. [Certificate replay](../experiments/cnf_two_center_router.py)

The reduction proves NP-hardness under the all-tied restriction. For NP membership on this family, guess the tuple and check the table scan. For the broader explicit selector-layer problem, a tuple together with a satisfying assignment to its polynomial-size strong kernel is a polynomially checkable witness. A polynomial-time procedure guaranteed to find a successful tuple whenever one exists would decide 3-SAT in polynomial time. This result gives no unconditional exponential lower bound or requirement to enumerate the $2^n$ tuples.

## Original-clause verification

Each panel uses all 256 subsets of the eight cube clauses on three variables in canonical form and under the signed shuffle with seed 777. Each contains 510 SAT and two UNSAT presentations. In the first panel the frequency policy was imposed separately. In the padded panels the frequency results come from the router's actual discovery and certificate replay.

| Per 512 presentations | Required tables only | Two optional tables per variable | Additional tables to tie every group |
|---|---:|---:|---:|
| Groups offering both observed pairs | 1,350 / 1,530 | 1,536 / 1,536 | 1,536 / 1,536 |
| Choice tuples checked | 3,490 | 4,096 | 4,096 |
| SAT decisions from the frequency choice | 258 | 256 | 0 |
| Declines on a frequency tie | 238 | 240 | 512 |
| Unique frequency choice, inconclusive bounds | 16 | 16 | 0 |
| UNSAT decisions from the frequency choice | 0 | 0 | 0 |

For every padded tuple the checker recovered the groups from the signed source, replayed the proposed certificate, and exhausted all assignments to the kernel's three bits. Strong satisfiability agreed with direct evaluation of that particular seed assignment in all 8,192 trials. Each weak kernel was satisfiable. Each panel yielded 2,048 successful tuples and a lifted, clause-checked source model for each. Z3 independently confirmed every source verdict. Both the preceding router and the current router with fallback decided all 512 inputs in each padded panel, so the frequency misses contributed **zero newly uncovered benchmark inputs**.

Two six-variable controls use clauses on different triples. Every group tied. In both presentations 38 of the 64 tuples succeeded on the SAT seed, which includes one unused variable, and none succeeded on the UNSAT seed.

One failure needs no tie. The seed with cube mask 107 is
$(x_1\vee x_2\vee x_3)(x_1\vee x_2\vee\neg x_3)(x_1\vee\neg x_2\vee\neg x_3)(\neg x_1\vee x_2\vee\neg x_3)(\neg x_1\vee\neg x_2\vee x_3)$.
The unique majorities select $(1,1,0)$, falsifying the last clause. The assignment $(1,0,0)$ satisfies the seed. The two optional tables per group preserve this majority and make the router reach the selection step. The final balancing variant makes all three groups tie.

For the total-coverage investigation, the obstruction is coordination across groups. On this family the exact symbolic constraint on the choices is the original CNF. A rule for resolving ambiguity needs a tractable property of that constraint or an independent way to decide the source. The earlier guarded-prism result remains applicable where one recoverable pair per affected group suffices.

Reproduce with `python3 -m experiments.claude_template_choice`.
