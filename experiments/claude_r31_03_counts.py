"""R31-03: one versus two true private literals in the single clause (x, a, b), L = 1, D = 2.

Types (x = 1, a = 2, b = 3, private units normalized positive, boundary unit beta):
    T2 = (x, a, b), (beta), (a), (b)        two true private literals
    T1 = (x, a, -b), (beta), (a), (b)       one true private literal
By the December 31 midnight transport, b(T1 + K) <= b(T2 + K) for every compatible completed context K.

Certified strict inequalities (exact decisions over all binary groupings and exposures; local = N29-09, strict =
N29-10):
  * beta = -1, no context clause (only the boundary unit): T1 gives 1 and T2 gives 2, under both rules;
  * beta = +1, context (-x, z) with the unit (z), z = 4: T1 gives 1 and T2 gives 2 locally (2 and 2 strictly).
For each certified one, a one-table tree for T1 is produced by the N29-09 witness search and replayed here
independently: leaves are the records, every node exposes a legal set (shared positions plus a subset of its
support), and the classes are compared by signed-bijection search at each arity.

Writes experiments/results/r31-03-counts/counts.json.
"""
import json
import sys
from pathlib import Path

from experiments.claude_k28_01_single import tab
from experiments.claude_n29_09_biip import one_table, witness, tree_rows, equiv
from experiments.claude_n29_10_counts import one_table_strict

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/r31-03-counts'


def types(beta):
    return [(1, 2, -3), (beta,), (2,), (3,)], [(1, 2, 3), (beta,), (2,), (3,)]


def replay(R):
    t = witness(R)
    allrec = sorted(set(map(tuple, R)))
    nodes = []

    def walk(node):
        if len(node) == 2:
            recs = [tuple(node[0])]
            nodes.append((recs, list(node[1])))
            return recs
        left, right, ex = node
        recs = walk(left) + walk(right)
        nodes.append((recs, list(ex)))
        return recs

    root = walk(t)
    ok = sorted(root) == allrec
    reps = {}
    for recs, ex in nodes:
        sup = {abs(l) for c in recs for l in c}
        out = {abs(l) for c in allrec if c not in recs for l in c}
        ok &= (sup & out) <= set(ex) <= sup
        tb = tab(recs, sorted(ex))
        k = len(ex)
        if k in reps:
            ok &= equiv(tb, sorted(ex), reps[k][0], reps[k][1])
        else:
            reps[k] = (tb, sorted(ex))
    rows = []
    tree_rows(t, rows)
    return ok, rows


def main():
    cases = {}
    for name, beta, ctx in (('beta-1_empty', -1, []), ('beta+1_(-x,z)', 1, [(4,), (-1, 4)])):
        T1, T2 = types(beta)
        loc = [1 if one_table(T + ctx) else 2 for T in (T1, T2)]
        st = [1 if one_table_strict(T + ctx) else 2 for T in (T1, T2)]
        ok, rows = replay(T1 + ctx)
        cases[name] = dict(local=loc, strict=st, T1_tree_replayed=ok, T1_tree=rows)
        print(name, loc, st, ok, flush=True)
    good = cases['beta-1_empty']['local'] == [1, 2] and cases['beta-1_empty']['strict'] == [1, 2]
    good &= cases['beta+1_(-x,z)']['local'] == [1, 2] and all(c['T1_tree_replayed'] for c in cases.values())
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'counts.json').write_text(json.dumps(cases, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if good else 'a check differs', flush=True)
    return 0 if good else 1


if __name__ == '__main__':
    sys.exit(main())
