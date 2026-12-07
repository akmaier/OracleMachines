"""C2: identical local demand multisets, disjoint sets of successful choice tuples.

Generator: claude_template_choice.build (group per variable, two private bits,
pairs A = {00,11} and B = {01,10}; each required width-3 table has one port
per literal; positive literal -> demand 00, negative -> 01). A two-literal
clause (a v b) is written as the table (a, a, b).

Claim: there are two SATISFIABLE encodings with identical per-group demand
multisets (same multiset of full demands on the same private coordinates)
whose sets of successful choice tuples (pair choices whose strong CNF is
satisfiable) are nonempty and DISJOINT. Hence local demand data determine
neither which choice works nor even one common working choice: coordination
is global.

Minimal example (found by the exhaustive search below; two tables):
  phi1 = (y v z)(-y v -z)   -> y != z
  phi2 = (y v -z)(-y v z)   -> y == z
Per variable, both use the literals {y, -y} and {z, -z} (tables (y,y,z) etc.).
A three-table example: (x v y)(x v -y)(-x v y) [only x = y = 1] versus
(x v y)(x v y)(-x v -y) [x != y].

Checks:
  * exhaustive search over all multisets of at most 3 two-literal clauses on
    {x, y, z} written as tables: group by per-group demand multiset (from the
    CNF), count pairs that are both SAT with disjoint nonempty tuple sets;
  * for the minimal pair, canonical and under ONE common signed renaming
    (presentation 2026; both encodings have the same variable set, so the
    renaming of every common coordinate is identical): Z3 models of both
    sources, both tuple sets enumerated from the CNF (choice_constraint), the
    strong CNF of every tuple checked by Z3, disjointness verified, and the
    per-group demand multisets compared in common (renamed) coordinates.

Run from the repository root: python3 -m experiments.claude_c2_local_global
Written by Opus (Claude Opus 5.5) for todo.md task C2.
"""
from collections import Counter
from itertools import combinations, combinations_with_replacement, product
import json

from experiments.claude_choice_interaction import choice_constraint
from experiments.claude_selector_conflicts import normalize, solve
from experiments.claude_template_choice import build, excluded, recover, truth
from experiments.measure_cnf_binary_block_join import presentation

SHARED = 2026


def tables_of(clauses):
    return [(c[0], c[0], c[1]) for c in clauses]


def local_multisets(cnf):
    info, _ = recover(cnf)
    return sorted(tuple(sorted(Counter(tuple(sorted(d)) for d in g['ports'].values()).items()))
                  for g in info)


def tuple_set(cnf):
    """Successful choice tuples, each checked by Z3 on the strong CNF."""
    info, tables, pairs, clauses = choice_constraint(cnf)
    good = set()
    for t in product(*(range(len(p)) for p in pairs)):
        local = all(any(t[g] == p for g, p in cl) for cl in clauses)
        choice = [pairs[g][t[g]] for g in range(len(pairs))]
        strong = cnf + [(-s,) for s in sorted(excluded(info, choice))]
        z = solve(strong)[0]
        assert z == local, 'strong CNF disagrees with the table clauses'
        if z:
            # Name the tuple by pair content so it is comparable across encodings.
            good.add(tuple(sorted(tuple(sorted(map(tuple, map(sorted, c)))) for c in choice)))
    return good


def search():
    lits = [1, -1, 2, -2, 3, -3]
    two = sorted({tuple(sorted((a, b), key=abs)) for a in lits for b in lits if abs(a) < abs(b)})
    by_signature = {}
    for k in range(1, 4):
        for clauses in combinations_with_replacement(two, k):
            occ = Counter(l for c in clauses for l in c)
            sig = tuple(sorted(occ.items()))
            sols = frozenset(a for a in product((0, 1), repeat=3)
                             if all(any((a[abs(l) - 1] == 1) == (l > 0) for l in c) for c in clauses))
            by_signature.setdefault(sig, []).append((clauses, sols))
    pairs = []
    for sig, group in by_signature.items():
        for (c1, s1), (c2, s2) in combinations(group, 2):
            vars1 = {abs(l) for c in c1 for l in c}
            # Restrict solutions to the occurring variables to compare choice tuples.
            proj = lambda s, vs: frozenset(tuple(a[v - 1] for v in sorted(vs)) for a in s)
            if s1 and s2 and not (proj(s1, vars1) & proj(s2, vars1)):
                pairs.append((c1, c2))
    return pairs


def main():
    pairs = search()
    smallest = min(pairs, key=lambda p: (len(p[0]), p))
    phi1, phi2 = [list(c) for c in smallest]
    report = dict(pairs_found=len(pairs), smallest=dict(phi1=phi1, phi2=phi2))
    for shuffle in (None, SHARED):
        raws = [build(tables_of(f)) for f in (phi1, phi2)]
        assert {abs(l) for c in raws[0] for l in c} == {abs(l) for c in raws[1] for l in c}
        cnfs, maps = [], []
        for raw in raws:
            source, mapping = presentation(raw, shuffle)
            cnfs.append(normalize(source))
            maps.append(mapping)
        assert maps[0] == maps[1], 'the common coordinates must share one signed renaming'
        models = [solve(c) for c in cnfs]
        assert all(m[0] for m in models)
        for (sat, model), cnf in zip(models, cnfs):
            assert all(any(model[abs(l)] == (l > 0) for l in c) for c in cnf)
        local = [local_multisets(c) for c in cnfs]
        tuples = [tuple_set(c) for c in cnfs]
        assert local[0] == local[1], 'local demand multisets differ'
        assert tuples[0] and tuples[1] and not (tuples[0] & tuples[1])
        report[f'presentation_{shuffle}'] = dict(
            both_sat=True, identical_local_multisets=True,
            tuple_counts=[len(t) for t in tuples], disjoint=True,
            truth_tables=[truth(tables_of(f)) for f in (phi1, phi2)])
    print(json.dumps(report, indent=1, default=str))


if __name__ == '__main__':
    main()
