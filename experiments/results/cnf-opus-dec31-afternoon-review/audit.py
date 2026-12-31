"""Independent score verification for T31-05 and U31-04.
Run python3 -B -m experiments.results.cnf-opus-dec31-afternoon-review.audit.
"""
from collections import Counter
from functools import lru_cache
from importlib import import_module
from itertools import combinations, product
import json
from pathlib import Path

from experiments import claude_t31_05_layout as layout
from experiments import claude_u31_04_detect as detect

morning = import_module("experiments.results.cnf-opus-dec31-morning-review.audit")
mid = morning.mid
here = Path(__file__).parent.parent
stats = Counter()


@lru_cache(None)
def checked(rows, strict):
    # A local exclusion also excludes strict. Use two necessary invariants
    # for the lower bound and exact partial-input checks on the upper tree.
    if strict and checked(rows,False)[0] == 2:
        return 2,None
    lower = mid.morning.signature_check(rows,strict)
    if not lower['root_states']:
        stats['excluded'] += 1
        stats['subsets'] += lower['subsets']
        return 2,None
    tree = (morning.strict_tree if strict else morning.midnight.upper)(rows)
    if strict:
        assert morning.dawn.strict_ok(rows,tree)==set()
    stats['trees'] += 1
    stats['partial_inputs'] += mid.one(rows,tree)
    return 1,tree


def score(rows,strict):
    # Normalize unit signs, including the boundary and any attached rows.
    neg = {-c[0] for c in rows if len(c)==1 and c[0]<0}
    key = tuple(sorted(tuple(-v if abs(v) in neg else v for v in c) for c in rows))
    assert len(key)==len(set(key))
    return checked(key,strict)[0]


def pair():
    saved = json.loads((here/'t31-05-layout/layout.json').read_text())
    out = {}
    for k,beta,strict in product((2,3),(1,-1),(False,True)):
        if k==3 and strict:
            continue
        label = f'k{k}_beta{beta}_' + ('strict' if strict else 'local')
        row = saved['survey'][label]
        dist = Counter()
        for G in layout.contexts(k,beta):
            v = tuple(score(layout.T(k,c,beta)+layout.complete(G,k),strict) for c in range(1,k+1))
            dist[''.join(map(str,v))] += 1
        assert dist == row['vectors'], (dist,row)
        out[label] = dict(dist)
    # Strict certificate for the disconnected separator, on both signs.
    trees = {}
    for beta in (1,-1):
        for name,G in [('strict',[(4,5)]),('local',[(beta,-4)])]:
            for c in (1,2):
                rows = layout.T(2,c,beta)+layout.complete(G,2)
                for strict in (False,True):
                    val = score(rows,strict)
                    claim = saved['separator'][f'{name}_beta{beta}']['T'+str(c)]
                    assert val == claim['strict' if strict else 'local']
                    if val==1 and strict:
                        tree = morning.strict_tree(rows)
                        assert morning.dawn.strict_ok(rows,tree)==set()
                        stats['partial_inputs'] += mid.one(rows,tree)
                        stats['trees'] += 1
                        trees[str(beta)] = dict(rows=rows,tree=tree)
    return dict(survey=out,strict_trees=trees)


def fibres():
    saved = json.loads((here/'u31-04-detect/detect.json').read_text())
    out = {}
    for n,beta,strict in product((1,2),(1,-1),(False,True)):
        priv = tuple(range(2,2+n))
        block = saved['private'+str(n)]
        mode = 'strict' if strict else 'local'
        tag = f'beta{beta}_{mode}'
        claimed = block['results'][tag]
        tests = [g for name,g in detect.suite(n+2).items()
                 if name in block['tests'] and detect.compatible(g,beta)]
        counts = Counter()
        for core in detect.cores(priv):
            st = detect.Struct(core,beta,priv)
            if not st.types:
                continue
            values = [[score(st.records(t)+detect.complete(g),strict) for g in tests]
                      for t in range(len(st.types))]
            minimum = lambda S: tuple(min(col) for col in zip(*(values[t] for t in S)))
            for a,b in combinations(st.fibres(),2):
                if st.C(a)==st.C(b):
                    counts['equal_C_pairs'] += 1
                    assert minimum(a)==minimum(b)
                elif minimum(a)!=minimum(b):
                    counts['resolved'] += 1
                else:
                    counts['unresolved_count'] += 1
        for key in ('equal_C_pairs','resolved','unresolved_count'):
            assert counts[key]==claimed[key], (n,tag,key,counts,claimed[key])
        out[f'{n}_{tag}'] = dict(counts)
    return out


if __name__ == '__main__':
    print(json.dumps(dict(pair=pair(),fibres=fibres(),checks=stats),indent=2,sort_keys=True))
