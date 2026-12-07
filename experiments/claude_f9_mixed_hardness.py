"""F9: mixed two-group tables with many groups are NP-hard -- a reduction from 3-SAT.

Setting (C3): two-bit groups, required width-3 tables of full-demand ports,
every table spanning at most TWO groups. C3 showed the class is 2-SAT when no
table side is a complementary pair; R6/F3 handled parity sides as far as forced
literals resolve them. Reduction from 3-SAT (phi over variables 1..n):
  * variable group X_v: unary table [X_v = T, X_v = F, X_v = F]   (T = 11, F = 00);
  * clause group C_j: unary table [C_j = c1, C_j = c2, C_j = c3]  (c1 = 00, c2 = 01, c3 = 10)
    -- "literal k of clause j is the one that is satisfied";
  * for each literal k of clause j on variable v: link table
        [C_j = c_a, C_j = c_b, X_v = (T if positive else F)]   ({a, b} = {1,2,3} - {k}),
    i.e. (C_j != c_k) or (literal k true).
Every table has width 3 and spans at most two groups. phi SAT <=> source SAT:
given a model, pick C_j = c_k for a true literal k; conversely C_j = c_k forces
literal k true. Size: n + 4m tables, 2(n + m) bits.
Why it escapes C3/R6/F3: any three of the four values {00,01,10,11} contain a
complementary pair, so each clause group's side {c2, c3} = {01, 10} is a
parity side while its other sides are bit literals -- every clause group is
MIXED. This is exactly where F3's forced-literal resolution can fail.

Clauses of width 1 (forced directly by a unary table) and width 2 (clause group
with two values, one-port-repeated tables) are handled the same way.
Checks: every CNF over variables {1,2,3} with at most 3 clauses of width 1-3 on
distinct variables (26 possible clauses -> 2,952 formulas, both verdicts): verdict of
the source = truth of phi = Z3; every table spans <= 2 groups; and how the
polynomial routes (C3, R6, F3 exact) fare on them.

Run from the repository root: python3 -m experiments.claude_f9_mixed_hardness
Written by Opus (Claude Opus 5.5) for todo.md task F9.
"""
from collections import Counter
from itertools import combinations, product
import json

from experiments.claude_c1_direct_lift import two_bit_source
from experiments.claude_f3_mixed_groups import mixed_route
from experiments.claude_r2_safe_entry import c3_route
from experiments.claude_r6_parity_bits import parity_route
from experiments.claude_selector_conflicts import normalize, solve

T, F = (1, 1), (0, 0)
CVAL = [(0, 0), (0, 1), (1, 0)]


def reduce(phi, n=3):
    tables = []
    for v in range(1, n + 1):
        tables.append([(v, T), (v, F), (v, F)])
    for j, clause in enumerate(phi):
        val = lambda lit: (abs(lit), T if lit > 0 else F)
        if len(clause) == 1:                         # unit clause: force the literal directly
            tables.append([val(clause[0])] * 3)
            continue
        cg = n + 1 + j
        vals = CVAL[:len(clause)]
        tables.append([(cg, vals[a % len(vals)]) for a in range(3)])
        for k, lit in enumerate(clause):
            others = [vals[a] for a in range(len(vals)) if a != k]
            tables.append([(cg, others[0]), (cg, others[-1]), val(lit)])
    return tables


def truth(phi, n=3):
    return any(all(any(a[abs(l) - 1] == (l > 0) for l in c) for c in phi) for a in product((False, True), repeat=n))


def main():
    clauses = [tuple(s * v for s, v in zip(signs, vs)) for w in (1, 2, 3) for vs in combinations((1, 2, 3), w)
               for signs in product((1, -1), repeat=w)]
    assert len(clauses) == 26
    stats = Counter()
    for m in range(0, 4):
        for phi in combinations(clauses, m):
            tables = reduce(list(phi))
            assert all(len({g for g, _ in t}) <= 2 for t in tables)
            cnf = normalize(two_bit_source(tables))
            phi_t = truth(phi)
            z = solve(cnf)[0]
            assert z == phi_t
            stats['formulas'] += 1
            stats[f'phi_{"sat" if phi_t else "unsat"}'] += 1
            c3 = c3_route(cnf, Counter())
            r6 = parity_route(cnf, Counter())
            f3 = mixed_route(cnf, Counter())
            for name, (v, reason, _) in (('c3', c3), ('r6', r6), ('f3_exact', f3)):
                assert v == 'declined' or (v == 'SAT') == phi_t
                stats[f'{name}|{v}:{reason}'] += 1
    print(json.dumps(dict(sorted(stats.items())), indent=1))


if __name__ == '__main__':
    main()
