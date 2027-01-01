"""Audit the two probe widths, boundary recovery and signed swaps.
Run python3 -B -m experiments.results.cnf-opus-jan01-morning-review.probes.
"""
from collections import Counter
from itertools import combinations, product
import json

from experiments.claude_g27_01_types import UP


def subsets(s):
    for k in range(len(s)+1):
        yield from combinations(s,k)


def inputs(xs):
    return [frozenset(s*v for s,v in zip(signs,xs) if s)
            for signs in product((-1,0,1), repeat=len(xs))]


def close(up, assignment):
    val,_,err = up.run(assignment)
    if err is not None:
        return None
    return frozenset(i if flag else -i for i,flag in val.items())


def check():
    # The named coordinate is 1, the other core position is 2. Use M=3.
    # Modulo permutations within each tag group, a partial assignment is
    # specified exactly by the counts of positive and negative inputs.
    small, large = (3,4,5), (6,7,8,9,10,11)
    def choices(g):
        for i in range(len(g)+1):
            for j in range(len(g)+1-i):
                yield frozenset(g[:i]+tuple(-t for t in g[i:i+j]))
    probes = [a|b for a,b in product(choices(small),choices(large))]
    assert len(probes)==280
    counts=Counter()
    for x,y in product((1,-1),(2,-2)):
        beta=x
        bundle=[(-beta,*small),(beta,*large)]
        # Supplied compatible rows and model units, including proper subblocks.
        for rows in subsets([(x,),(y,),(x,y),(-x,y),(x,-y)]):
            base, decorated = UP(rows), UP([*rows,*bundle])
            counts['blocks']+=1
            pure={}
            for inp in inputs([1,2]):
                ref = pure[inp] = close(base,inp)
                assert close(decorated,inp)==ref
                if ref is None:
                    counts['conflicts']+=1
                    continue
                need=2 if beta in ref else 5 if -beta in ref else None
                hits=[]
                for p in probes:
                    counts['tag_input_orbits']+=1
                    val=close(decorated,inp|p)
                    if val is not None and any(abs(z)>2 for z in val-p):
                        hits.append(len(p))
                assert min(hits,default=99)==(need if need is not None else 8)
                counts[{2:'same',5:'opposite',None:'unset'}[need]]+=1
            # Agreement of both signed membership predicates implies
            # an automorphism of the entire table for the corresponding swap.
            for s in (-1,1):
                if not all((i in v)==(i*s*2 in v) for i in (-1,1)
                           for v in pure.values() if v is not None):
                    continue
                def swap(V):
                    if V is None:
                        return None
                    return frozenset(s*(2*i if abs(i)==1 else i//2) for i in V)
                assert all(pure[swap(u)]==swap(v) for u,v in pure.items())
                counts['signed_swaps']+=1
    assert counts['signed_swaps']>0
    return counts


if __name__=='__main__':
    print(json.dumps(check(),sort_keys=True,indent=2))
