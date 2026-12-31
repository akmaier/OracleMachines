"""Resolve U31-04 at one private variable using two pinned contexts and X.
Run python3 -B -m experiments.results.cnf-opus-dec31-afternoon-review.binary.
"""
from importlib import import_module
from itertools import product
import json

morning = import_module("experiments.results.cnf-opus-dec31-morning-review.audit")
mid = morning.mid
# The last two records are the context clauses. Index the units first.
cases = [
    (False, [(1,3,4),(1,-3,-4,-5,-6)],
     [[[[[9, [[[8,2,'1234'],7,'1234'],6,'1346'],'123456'],4,'1235'],5,'13'],3,'1'],1,'']),
    (True, [(1,3,4,5),(1,-6)],
     [[[[[[[9,5,'156'],[7,4,'124'],'12456'],3,'123456'],8,'123456'],2,'126'],6,'1'],1,''])
]


def replay(beta, strict, ctx, tree):
    flip = lambda row: tuple(v*beta if abs(v)==1 else v for v in row)
    def rows(p):
        return [flip((v,)) for v in range(1,7)] + [flip((1,p))] + list(map(flip,ctx))
    good = rows(2)
    if strict:
        assert morning.dawn.strict_ok(good,tree)==set()
    inputs = mid.one(good,tree)
    bad = mid.morning.signature_check(rows(-2), strict)
    assert bad['root_states']==0
    # X gives the other cut. B alone has no local upper tree.
    assert not mid.morning.signature_check([(beta,),(2,),(beta,2)],False)['root_states']
    imp = [(beta,),(2,),(beta,-2)]
    base_tree = [[2,3,'1'],1,'']
    assert morning.dawn.strict_ok(imp,base_tree)==set()
    inputs += mid.one(imp,base_tree)
    fibres = [(0,), (1,), (0,1)]
    columns = [(2,1),(1,2)]
    def signature(S,extreme):
        return tuple(extreme(c[i] for i in S) for c in columns)
    for endpoint in (min,max):
        assert len({signature(s,endpoint) for s in fibres})==3
    return dict(boundary=beta, strict=strict, tree=tree, rows=good,
                partial_inputs=inputs, excluded=bad)


if __name__ == '__main__':
    print(json.dumps([replay(beta,*case) for beta,case in product((1,-1),cases)],
                     indent=2,sort_keys=True))
