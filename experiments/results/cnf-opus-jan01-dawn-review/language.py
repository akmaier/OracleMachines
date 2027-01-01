"""One placement per whole binary tree, without a common variable alignment.
Run python3 -B -m experiments.results.cnf-opus-jan01-dawn-review.language.
"""
from functools import lru_cache
from itertools import permutations, product
from collections import Counter
import json
from pathlib import Path
from importlib import import_module
from tempfile import TemporaryDirectory
import contextlib
import io

from experiments import claude_j01_05_coarse as sample
from experiments.claude_t31_01_matching import cores
from experiments.claude_w31_04_projection import models,recs
from experiments.claude_k28_01_single import tab,relabel


@lru_cache(None)
def rooted(rows):
    # Relabel active private coordinates to a common range even when
    # their original names differ between two blocks.
    xs = sorted({abs(l) for c in rows for l in c})
    private = sorted(set(xs)-{1})
    table = tab(rows,xs)
    best = None
    for p in permutations(range(2,2+len(private))):
        for signs in product((-1,1),repeat=len(private)):
            sigma = {1:1,-1:-1}
            for a,b,s in zip(private,p,signs):
                sigma[a],sigma[-a] = b*s,-b*s
            vals,_ = relabel(table,xs,sigma)
            code = tuple((0,) if v is None else tuple(v) for v in vals)
            if best is None or code<best:
                best = code
    return (len(xs),1 in xs,best)


@lru_cache(None)
def blocks(rows):
    subsets = [()]
    support = [frozenset()]
    for row in rows:
        subsets += [s+(row,) for s in subsets]
        support += [s.union(map(abs,row)) for s in support]
    return tuple((rooted(tuple(sorted(b))),1 in support[~i],len(support[~i]-{1}))
                 for i,b in enumerate(subsets))


@lru_cache(None)
def splits(mask):
    pairs = []
    a = (mask-1)&mask
    while a:
        if a<(a^mask):
            pairs.append((a,a^mask))
        a = (a-1)&mask
    return pairs


def language(source, targets, mode):
    """For each source subtree keep the minimal possible target-block sets.
    A target block is (target index, record bit mask). Children must belong
    to one target and use disjoint slots, so their placements combine.
    """
    assert mode in ('full','capacity','exact')
    n=len(source)
    assert all(len(t)==n for t in targets)
    by_label={}
    for j,t in enumerate(targets):
        for b,(lab,x,c) in enumerate(t):
            by_label.setdefault((b.bit_count(),lab,x),[]).append((j,b,c))
    states={}
    for b,(lab,x,c) in enumerate(source):
        if not b:
            continue
        possible = frozenset((j,r) for j,r,d in by_label.get((b.bit_count(),lab,x),())
                             if mode=='full' or d==c or (mode=='capacity' and d<c))
        if not possible:
            return False
        if not splits(b):
            states[b]=[possible]
            continue
        candidates=set()
        for u,v in splits(b):
            for left in states[u]:
                for right in states[v]:
                    feasible=frozenset((j,s|t) for j,s in left for k,t in right
                                       if j==k and not s&t and (j,s|t) in possible)
                    if not feasible:
                        return False
                    candidates.add(feasible)
        minimal=[]
        for sets in sorted(candidates,key=len):
            if not any(prev<=sets for prev in minimal):
                minimal.append(sets)
        states[b]=minimal
    return True


def compare():
    counts = Counter()
    for core in [c for c in cores(1) if len(c)==2][::20]:
        counts['cores'] += 1
        base = {i:1 for i in (2,3,4)}
        for v in models(core):
            if v==base:
                continue
            src,dst = [blocks(tuple(recs(core,q))) for q in (base,v)]
            counts['pairs'] += 1
            v = tuple(language(src,[dst],mode) for mode in ('full','capacity','exact'))
            assert v[0]>=v[1]>=v[2]
            counts[''.join(str(int(x)) for x in v)]+=1
    return counts


def audit():
    prior = import_module("experiments.results.cnf-opus-dec31-afternoon-review.audit")
    empirical=Counter()
    seen=set()
    def exact(st,t,E):
        key = (tuple(st.core),st.beta,len(st.priv),t,tuple(sorted(E)))
        val = language(blocks(tuple(st.records(t))),
                       [blocks(tuple(st.records(s))) for s in E],'exact')
        if key not in seen:
            seen.add(key)
            empirical['transfers_checked']+=1
            empirical['different_from_matching']+=int(val!=st.transfers(t,E))
        return val
    old = sample.OUT,sample.coarse,sample.score
    try:
        sample.coarse=exact
        sample.score=lambda rows,vis:prior.score(rows,vis=='strict')
        with TemporaryDirectory() as d:
            sample.OUT=Path(d)
            with contextlib.redirect_stdout(io.StringIO()):
                assert sample.main()==0
            test = sample.OUT/'coarse.json'
            empirical['same_output'] = test.read_bytes()==(old[0]/test.name).read_bytes()
            assert empirical['same_output']
    finally:
        sample.OUT,sample.coarse,sample.score=old
    return dict(capacity=compare(),coarse=empirical,checks=prior.stats)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2))
