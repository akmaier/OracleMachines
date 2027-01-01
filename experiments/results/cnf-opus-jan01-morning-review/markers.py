"""Check the first and last marked blocks with arbitrary unit placements.
Run python3 -B -m experiments.results.cnf-opus-jan01-morning-review.markers.
"""
from collections import Counter
from itertools import permutations, product
import json

from experiments.claude_g27_01_types import UP


def check():
    # Three core leaves, two core units. Each has two probes.
    # Five duplicate observations add one more short probe each.
    # The anchor outside contains x and every tag.
    M=3
    r=2
    short=[]
    large=[]
    for i in range(8):
        short.append(tuple(range(r+1,r+M+1)))
        r+=M
    for i in range(3):
        large.append(tuple(range(r+1,r+2*M+1)))
        r+=2*M
    assert r-2==42
    tags=set(range(3,r+1))
    counts=Counter()
    for beta,private in product((1,-1),(2,-2)):
        # Core clause (beta,2), so position 2 is shared from either unit slot.
        units=(beta,private,*sorted(tags))
        probes=[(-beta,*ys) for ys in short]+[(beta,*ys) for ys in large]
        root=[(beta,2),*probes]
        for xslot,other in permutations(units,2):
            counts['ordered_pairs']+=1
            if abs(xslot) not in {1,*short[0]}:
                # A nonincident variable increases the first arity.
                continue
            counts['first_arity']+=1
            # The incident unit leaves either a shortened row or no row.
            if all((-beta in assignment or set(short[0]).intersection(assignment))
                   for assignment in product(*[(i,-i) for i in (1,*short[0])])
                   if xslot in assignment):
                continue
            assert xslot==beta
            counts['first_table']+=1
            vals=UP(root+[(xslot,),(other,)]).closure([])
            if set(vals)&tags:
                continue
            counts['top_table']+=1
            assert other==private
    assert counts['top_table']==4
    return counts


if __name__=='__main__':
    print(json.dumps(check(),sort_keys=True,indent=2))
