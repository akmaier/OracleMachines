"""T31-04: when do unions of layouts identify original families?

For a fixed core (signed structure) and one boundary sign, every choice of optional pins on the private positions gives
a fibre O (set of completed types). Its layout union is the set of layouts (with node table classes) realised by some
type of O. By the matching theorem applied to each source, union(O1) is contained in union(O2) iff every A in O1
transfers collectively to O2 (the family of all placements of all types of O2; A in O2 is immediate).

  * inclusion and equality of unions for every pair of fibres on every core of the T31-03 domains (structures of at
    most three nonunits with positive private literals up to permutation; at most two mixed-sign nonunits up to
    signed renaming), both signs;
  * minimal single types: t in O is minimal when it transfers singly to no other type of O; for every pair with equal
    unions, compare the minimal sets, and record checked pairs where they differ;
  * structural class: collective-free cores, where every collective transfer to a family has a member reached singly
    (tested on the largest family avoiding single members, by monotonicity); there union inclusion is per-type
    single transfer, and the doc proves that equal unions force equal minimal sets; the single relation is checked to
    be transitive on every core;
  * sets of minima: equal unions give equal least minimum (b_A >= min over the other fibre both ways); a pair also
    has equal greatest minimum when each type outside the other fibre is reached by a single transfer from it.
    A checked pair with equal unions but different sets of minima: see separation().

Writes experiments/results/t31-04-unions/unions.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_n29_09_biip import one_table
from experiments.claude_t31_03_collective import Structure, structures, EXAMPLE, PRIV

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/t31-04-unions'


def minimal(st, O):
    return frozenset(t for t in O if not any(st.single[t][u] for u in O if u != t))


def included(st, A, B):
    return all(st.transfers(a, set(B)) for a in A)


def upper_ok(st, A, B):
    return all(any(st.down[u][t] for u in B) for t in A - B)


def analyse(core, beta):
    st = Structure(core, beta)
    fib = st.fibres()
    keys = sorted(fib, key=lambda f: (len(f), sorted(f)))
    n = len(st.types)
    # collective-free: no type transfers to a family none of whose members it reaches singly; by monotonicity in the
    # family it suffices to test the largest such family for each type
    has_collective = any(st.transfers(i, {j for j in range(n) if j != i and not st.single[i][j]})
                         for i in range(n))
    transitive = all(not (st.single[i][k] and st.single[k][j]) or i == j or st.single[i][j]
                     for i in range(n) for k in range(n) for j in range(n))
    inc = {(A, B): included(st, A, B) for A in keys for B in keys if A != B}
    res = dict(fibres=len(keys), inclusions=sum(inc.values()), equal_unions=0, equal_unions_nested=0,
               minimal_sets_differ=0, examples=[], greatest_minimum_certified=0, has_collective=has_collective,
               transitive=transitive)
    for A, B in itertools.combinations(keys, 2):
        if inc[(A, B)] and inc[(B, A)]:
            res['equal_unions'] += 1
            res['equal_unions_nested'] += A <= B or B <= A
            ma, mb = minimal(st, A), minimal(st, B)
            res['greatest_minimum_certified'] += upper_ok(st, A, B) and upper_ok(st, B, A)
            if ma != mb:
                res['minimal_sets_differ'] += 1
                if len(res['examples']) < 3:
                    res['examples'].append(dict(pins1=list(fib[A]), pins2=list(fib[B]),
                                                types1=[list(st.types[t]) for t in sorted(A)],
                                                types2=[list(st.types[t]) for t in sorted(B)],
                                                minimal1=[list(st.types[t]) for t in sorted(ma)],
                                                minimal2=[list(st.types[t]) for t in sorted(mb)]))
    return res


def separation():
    """Core (x v a v b v c v d) at beta = +1: pins a+, b-, c-, d- (fibre {T1}) and a+, b-, c-, d free (fibre {T1, T2},
    T_c with c true private literals). T2 transfers singly to T1, so the unions are equal. Exact local minima
    (N29-09) under the attachments none, (x v z), (z) and (-x v z), (z)."""
    core, beta = [(1, 2, 3, 4, 5)], 1
    st = Structure(core, beta)
    fib = st.fibres()
    O1, O2 = (next(f for f, p in fib.items() if p == pins) for pins in ((1, -1, -1, -1), (1, -1, -1, 0)))
    out = dict(fibre1=[list(st.types[t]) for t in sorted(O1)], fibre2=[list(st.types[t]) for t in sorted(O2)],
               equal_unions=included(st, O1, O2) and included(st, O2, O1))
    for name, K in (('none', []), ('(x v z),(z)', [(1, 6), (6,)]), ('(-x v z),(z)', [(-1, 6), (6,)])):
        vals = {}
        for t in sorted(O2):
            v = dict(zip(PRIV, st.types[t]))
            R = list(core) + [(beta,)] + [((p,) if v[p] > 0 else (-p,)) for p in PRIV] + K
            vals[t] = 1 if one_table(R) else 2
        out[name] = dict(minima1=sorted({vals[t] for t in O1}), minima2=sorted({vals[t] for t in O2}))
    return out


def main():
    data = {'separation': separation()}
    print('separation', data['separation'], flush=True)
    for beta in (1, -1):
        data[f'example_beta{beta}'] = analyse(EXAMPLE, beta)
        print('example', beta, data[f'example_beta{beta}'], flush=True)
    keys = ('fibres', 'inclusions', 'equal_unions', 'equal_unions_nested', 'minimal_sets_differ',
            'greatest_minimum_certified')
    for label, mixed in (('positive_private_structures', False), ('mixed_sign_two_nonunit_structures', True)):
        allst = structures(mixed)
        tot = dict(structures=len(allst), examples=[], **{k: 0 for k in keys},
                   equal_unions_without_collective=0, differ_without_collective=0, collective_free_cores=0,
                   intransitive_cores=0)
        for beta in (1, -1):
            for core in allst:
                r = analyse(core, beta)
                for k in keys:
                    tot[k] += r[k]
                tot['intransitive_cores'] += not r['transitive']
                tot['collective_free_cores'] += not r['has_collective']
                if not r['has_collective']:
                    tot['equal_unions_without_collective'] += r['equal_unions']
                    tot['differ_without_collective'] += r['minimal_sets_differ']
                for e in r['examples']:
                    if len(tot['examples']) < 5:
                        tot['examples'].append(dict(core=core, beta=beta, **e))
        data[label] = tot
        print(label, {k: (v if k != 'examples' else len(v)) for k, v in tot.items()}, flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'unions.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
