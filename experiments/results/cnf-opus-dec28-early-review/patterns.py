"""Read-only checks on finished H28 records and small hand-specified examples.

Run python3 -B -m experiments.results.cnf-opus-dec28-early-review.patterns
"""
from collections import Counter
from hashlib import sha256
from itertools import combinations, product
from pathlib import Path
import json

from experiments.claude_g27_01_types import UP, load, norm, relabel, table
from experiments.claude_h28_03_quantifiers import check_pattern, clauses_of, join, leaf, nodes
from verifier.verify_certificate import check_rup, normalize


if not __debug__:
    raise RuntimeError("Run with assertions enabled")


def clause_tables():
    # Transport the positive clause to every signed presentation.
    clauses = entries = 0
    for d in range(7):
        xs = list(range(1, d + 1))
        positive = table(UP([xs]), xs)
        assert sum(v is None for v in positive) == 1
        for signs in product((-1, 1), repeat=d):
            c = [x * s for x, s in zip(xs, signs)]
            sigma = {s * x: s * y for x, y in zip(xs, c) for s in (-1, 1)}
            actual = norm(table(UP([c]), xs))
            renamed, order = relabel(positive, xs, sigma)
            assert actual == renamed and order == xs
            assert all(v is None for v in table(UP([[], c]), xs))
            clauses += 1
            entries += len(actual)
    return dict(signed_clauses=clauses, entries_per_comparison=entries, arities=[0, 6])


def small_trees():
    rows = []
    for d in range(2, 6):
        xs = list(range(1, d + 1))
        full = [tuple(x * s for x, s in zip(xs, signs))
                for signs in product((-1, 1), repeat=d)]
        premises = [(1,), (-1,)] + full
        proof = [()]
        assert check_rup(premises, proof)[0]
        leaves = [leaf([c], {abs(y) for y in c}) for c in proof + premises]
        flat = join(leaves, [])
        chain = leaves[0]
        seen = set()
        for other in leaves[1:]:
            seen.update(other['Y'])
            chain = join([chain, other], seen)
        chain['Y'] = []
        for root in [flat, chain]:
            assert check_pattern(root, premises, proof, 1) == d
            assert norm(table(UP([[]]), [])) == [None]
            for t in nodes(root):
                if 'children' in t:
                    assert all(v is None for v in table(UP(clauses_of(t)), t['Y']))
        rows.append(dict(width=d, leaves=len(leaves), binary_joins=len(leaves)-1))
    return rows


def count_obstruction():
    # A pure full-width leaf and the first node with > L full clauses
    # cannot agree. Enumerate the possible blocks, independent of tree shape.
    rows = []
    for bound, fan_in, d in [(1, 2, 2), (1, 4, 3), (2, 2, 3), (2, 3, 3)]:
        xs = list(range(1, d + 1))
        full = [tuple(x * s for x, s in zip(xs, signs))
                for signs in product((-1, 1), repeat=d)]
        assert len(full) > max(3, fan_in) * bound
        tests = 0
        for q in range(1, fan_in * bound + 1):
            for block in combinations(full, q):
                extra = [[], [(1,)], [(-1,)], [(1,), (-1,)], [()]]
                for other in (extra if q > bound else [[]]):
                    tab = table(UP(list(block) + other), xs)
                    conflicts = sum(t is None for t, a in
                                    zip(tab, product((-1, 0, 1), repeat=d)) if 0 not in a)
                    assert conflicts >= q if other else conflicts == q
                    tests += 1
        rows.append(dict(leaf_limit=bound, fan_in=fan_in, width=d, checks=tests))
    return rows


def controls():
    square = [[x, y] for x in (-1, 1) for y in (-2, 2)]
    good, bad = [[1], []], [[], [1]]
    assert normalize(square + good) == normalize(square + bad)
    same_set = [check_rup(square, p)[0] for p in (good, bad)]
    assert same_set == [True, False]
    # The invalid prefix [x] can become valid if the context supplies x.
    contextual = [check_rup(e, [[1], []])[0] for e in ([], [(-1,)], [(1,), (-1,)])]
    assert contextual == [False, False, True]
    assert check_rup([(1,), (-1,)], [[]])[0]
    # The same unit premises may also have an extra block before the empty line.
    units = [[s * x] for x in range(1, 5) for s in (-1, 1)]
    block = [[1, 2], [-3, 4], [3, -4]]
    assert check_rup(units, block + [[]])[0]
    assert check_rup(units, [[]])[0]
    return dict(same_set_different_order=same_set, invalid_prefix_with_context=contextual,
                unit_proofs_with_and_without_block=True)


def invariant_trees():
    """Track only the p positive premises in the first nontrivial split."""
    rows = []
    for p in (3, 5, 7, 11):
        cycle = range(p)
        lengths = Counter()
        for k in range(1, p):
            for subset in combinations(cycle, k):
                orbit = {frozenset((i + t) % p for i in subset) for t in cycle}
                lengths[len(orbit)] += 1
        assert lengths == {p: 2**p - 2}
        pairs = [join([leaf([(x,)], [x]), leaf([(-x,)], [x])], [])
                 for x in range(1, p + 1)]
        tree = join([leaf([()], []), join(pairs, [])], [])
        units = [(s * i,) for i in range(1, p + 1) for s in (-1, 1)]
        assert check_rup(units, [()])[0]
        assert check_pattern(tree, units, [()], 1) == 1
        assert max(len(t.get('children', [])) for t in nodes(tree)) == p
        rows.append(dict(prime=p, proper_nonempty_subsets=lengths[p], max_children=p))
    return rows


def archived():
    f, p, row = load('random3__164_15')
    assert check_rup(f, p)[0] and not check_rup(f, p[:-1])[0]
    clauses = normalize(f + p)
    widths = Counter(map(len, clauses))
    assert widths[0] == 1 and len(clauses) == len(f) + len(p) == 9722
    assert all(len(set(map(abs, c))) == len(c) for c in clauses)
    return dict(id=row['id'], proof_sha256=row['proof_sha256'], premises=len(f),
                lines=len(p), normalized_records=len(clauses), max_arity=max(widths),
                literal_slots=sum(map(len, clauses)), arities=len(widths))


def pairs():
    path = Path('experiments/results/cnf-opus-dec28-midnight-review/projection.json')
    data = json.loads(path.read_bytes())['model_pairs']
    sizes = Counter(v['distinct_clauses'] for v in data.values())
    assert len(data) == 6 and sizes[8173] == 2 and len(sizes) == 5
    keys = [(v['distinct_clauses'], v['clause_width'], v['true_literals'], count)
            for v in data.values() for count in v['counts']]
    assert len(keys) == len(set(keys)) == 12
    return dict(source_sha256=sha256(path.read_bytes()).hexdigest(),
                distinct_joint_keys=len(keys), possible_original_orbits=[5, 6])


if __name__ == '__main__':
    print(json.dumps(dict(tables=clause_tables(), trees=small_trees(),
                          counts=count_obstruction(), controls=controls(),
                          symmetry=invariant_trees(), archived=archived(), pairs=pairs()),
                     sort_keys=True, indent=2))
