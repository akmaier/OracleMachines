"""L28-14: two-record leaves in the evening separation (positive unit contexts, L = D = 2).

Exact signed tables of the possible two-record leaves built from a positive clause S on j variables (all of whose
variables also occur outside, so the clause's support is exposed) and one positive unit, for j = 3, 4, 5:
  * S alone (the single-clause class C_j used by the L = 1 lower bound);
  * S with a unit inside it, the unit variable exposed (P_j: one forced, j - 1 free, conflict only against the unit);
  * S with a unit inside it, the unit variable hidden (arity j - 1: the trivial table, no forcing, no conflict);
  * S with a unit outside it, exposed (arity j + 1) and hidden (arity j, equal to C_j).
Also: the table of any node all of whose clauses are satisfied by its own exposed units depends only on (arity,
number of forced exposed literals), checked on all such nodes with up to three packed leaves on five variables.

Writes experiments/results/l28-14-pairs/pairs.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_k28_01_single import cls

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/l28-14-pairs'


def leaves(j):
    S = tuple(range(1, j + 1))
    xs = set(S)
    C = cls([S], xs)
    return dict(j=j,
                inside_exposed_equals_C=cls([S, (1,)], xs) == C,
                inside_hidden_is_trivial=cls([S, (1,)], xs - {1}) == cls([(99,)], xs - {1}),
                inside_hidden_arity=j - 1,
                outside_exposed_equals_C=cls([S, (j + 1,)], xs | {j + 1}) == C,
                outside_hidden_equals_C=cls([S, (j + 1,)], xs) == C,
                inside_exposed_equals_forced_free=cls([S, (1,)], xs) == cls([(1,)], xs))


def packed_nodes():
    """Nodes of packed leaves {S_k, (x_i)} with x_i in S_k, exposing all their support: table = (arity, forced)."""
    n = 5
    clauses = [tuple(sorted(c)) for k in (3, 4) for c in itertools.combinations(range(1, n + 1), k)]
    seen = {}
    ok = True
    count = 0
    for r in (1, 2, 3):
        for chosen in itertools.combinations(clauses, r):
            for units in itertools.product(*[c for c in chosen]):
                if len(set(units)) < r:
                    continue
                recs = list(chosen) + [(u,) for u in units]
                xs = sorted({abs(l) for c in recs for l in c})
                key = (len(xs), len(set(units)))
                t = cls(recs, set(xs))
                ref = cls([(u,) for u in set(units)], set(xs))
                ok &= t == ref
                seen.setdefault(key, set()).add(t)
                count += 1
    return dict(nodes=count, table_is_forced_plus_free=ok, classes_per_key=max(len(v) for v in seen.values()))


def main():
    a = [leaves(j) for j in (3, 4, 5)]
    b = packed_nodes()
    print(a, b, flush=True)
    out = dict(leaves=a, packed_nodes=b)
    ok = all(not r['inside_exposed_equals_C'] and r['inside_hidden_is_trivial'] and not r['outside_exposed_equals_C']
             and r['outside_hidden_equals_C'] and r['inside_exposed_equals_forced_free'] for r in a)
    ok &= b['table_is_forced_plus_free'] and b['classes_per_key'] == 1
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'pairs.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
