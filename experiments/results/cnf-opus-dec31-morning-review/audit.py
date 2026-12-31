"""Independent replay of S31-02 and P30-27 on completed records.
Run python3 -B -m experiments.results.cnf-opus-dec31-morning-review.audit.
"""
import json
from collections import Counter
from functools import lru_cache
from importlib import import_module
from itertools import combinations, product
from pathlib import Path

from experiments.claude_s31_02_ternary import T, complete, nonunits
from experiments.claude_p30_27_pairs import contexts

dawn = import_module("experiments.results.cnf-opus-dec31-dawn-review.columns")
midnight = import_module("experiments.results.cnf-opus-dec31-midnight-review.fibres")
mid = dawn.mid
support = dawn.support
base = Path(__file__).parent.parent


def strict_tree(rows):
    # Top down, requiring a child's exposure to include every position
    # still visible above it. Shared positions are mandatory independently.
    full = (1 << len(rows))-1
    @lru_cache(None)
    def sub(m):
        return [r for i,r in enumerate(rows) if m>>i&1]
    @lru_cache(None)
    def sup(m):
        return support(sub(m))
    @lru_cache(None)
    def label(m, xs):
        return midnight.tab(sub(m), xs)
    @lru_cache(None)
    def same(m,xs,n,ys):
        a,b = label(m,xs), label(n,ys)
        if a.count(None)!=b.count(None) or len(a[len(a)//2])!=len(b[len(b)//2]):
            return False
        return mid.equiv(a,list(xs),b,list(ys))

    fixed = {len(row):(1 << i,tuple(sorted(map(abs,row)))) for i,row in enumerate(rows)}
    failed = set()
    def visit(m, need, refs):
        if not m & (m-1):
            yield m.bit_length(), refs
            return
        S = sup(m)
        must = S & (need | sup(full ^ m))
        state = m, tuple(sorted(must)), tuple(sorted(refs.items()))
        if state in failed:
            return
        produced = False
        for k in ([0] if m==full else range(len(S),len(must)-1,-1)):
            for extra in combinations(sorted(S-must),k-len(must)):
                xs = tuple(sorted(must.union(extra)))
                if k in fixed and k>1 and any(len(c)==1 and abs(c[0]) in xs for c in sub(m)):
                    continue
                if k in refs and not same(m,xs,*refs[k]):
                    continue
                new = {k:(m,xs),**refs}
                left = (m-1)&m
                while left:
                    right = m ^ left
                    if left>right:
                        for a,ar in visit(left,set(xs),new):
                            for b,br in visit(right,set(xs),ar):
                                produced = True
                                yield [a,b,''.join(map(str,xs))],br
                    left = (left-1)&m
        if not produced:
            failed.add(state)
    return next(visit(full,set(),fixed))[0]


def small():
    claim = json.loads((base/'s31-02-ternary/ternary.json').read_text())
    assert claim['rows']['plus_(-x,z)']['strict']=={'0':1,'1':2,'2':2}
    assert set(claim['rows']['plus_(-v,w)(-x,u,v)']['local'].values())=={1}
    stats = Counter()
    # These are the two additional visibility controls beyond the dawn replay.
    for i in range(3):
        rows = T(i,1)+complete([(-5,6),(-1,4,5)])
        stats['local_control_inputs'] += mid.one(rows,midnight.upper(rows))
    samples = Counter()
    for vs,cap in [([1,4],3),([1,4,5],2),([1,4,5,6],1)]:
        for k in range(cap+1):
            samples.update(combinations(nonunits(vs),k))
    for G in sorted(samples):
        # To refute the proposed (1,1,2) cut it suffices to exclude a
        # unit score at 1, or exhibit a unit score at 2 or exclude it at 0.
        for i in (1,0):
            rows = T(i,1)+complete(G)
            check = mid.morning.signature_check(rows,True)
            if not check['root_states']:
                stats['excluded_at_'+str(i)] += 1
                stats['lower_subsets'] += check['subsets']
                break
        else:
            rows = T(2,1)+complete(G)
            t = strict_tree(rows)
            assert dawn.strict_ok(rows,t)==set()
            stats['inputs'] += mid.one(rows,t)
            stats['tree_at_2'] += 1
    assert sum(samples.values())==claim['minimality']['contexts_checked']==207
    assert not claim['minimality']['giving_the_strict_cut']
    return dict(stats, visits=sum(samples.values()), distinct=len(samples))


def pairs():
    data = json.loads(midnight.source.read_text())
    claim = json.loads((base/'p30-27-pairs/pairs.json').read_text())
    decode = lambda s:tuple(map(tuple,json.loads(s)))
    keys = [frozenset(map(decode,f)) for f in data['fibres']]
    assert set(keys)==midnight.census()
    pos = contexts(1)
    assert set(pos)==set(data['columns'])
    neg = contexts(-1)
    assert list(neg)==claim['beta-1']['column_names']
    columns = [pos[k] for k in data['columns']]
    out = {}
    for beta in (1,-1):
        # Reflect the entire interface, including the boundary unit.
        ids = [columns.index([tuple(-x if abs(x)==1 and beta<0 else x for x in c)
                              for c in g]) for g in contexts(beta).values()]
        values = {decode(k):tuple(row[i] for i in ids) for k,row in data['minima'].items()}
        answers = {k:tuple(frozenset(v) for v in zip(*(values[t] for t in k))) for k in keys}
        disjoint = [(a,b) for a,b in combinations(keys,2) if not a&b]
        residual = [len({values[t] for t in a|b}) for a,b in disjoint if answers[a]==answers[b]]
        d = claim[f'beta{beta:+d}']
        assert len(disjoint)==d['disjoint_pairs'] and len(values)==95
        assert len(residual)==d['unsettled'] and len(disjoint)-len(residual)==d['settled']
        assert max(residual)==2 and d['unsettled_with_four_distinct_profiles']==0
        assert len(set(values.values()))==d['profiles']==5
        out[beta] = dict(columns=len(ids), residual_profiles=Counter(residual),
                         settled=len(disjoint)-len(residual), disjoint=len(disjoint))
    return out


if __name__ == '__main__':
    print(json.dumps(dict(contexts=small(),pairs=pairs()),indent=2,sort_keys=True))
