"""Independent score witnesses and all-split exclusions for S31-03 and T31-04.
Run python3 -B -m experiments.results.cnf-opus-dec31-noon-review.audit.
"""
from collections import Counter
from importlib import import_module
from itertools import combinations, product
import json
from pathlib import Path

from experiments.claude_s31_03_three import tests, T, complete

morning = import_module("experiments.results.cnf-opus-dec31-morning-review.audit")
mid = morning.mid
stats = Counter()
base = Path(__file__).parent.parent


def score(rows, strict, claim):
    if claim == 2:
        check = mid.morning.signature_check(rows,strict)
        assert not check['root_states'], (rows, strict)
        stats['excluded'] += 1
        stats['subsets'] += check['subsets']
        return 2
    assert claim == 1
    tree = (morning.strict_tree if strict else morning.midnight.upper)(rows)
    if strict:
        assert morning.dawn.strict_ok(rows,tree)==set()
    stats['witnesses'] += 1
    stats['partial_inputs'] += mid.one(rows,tree)
    return 1


def columns():
    data = json.loads((base/'s31-03-three/three.json').read_text())
    out = {}
    for beta in (1,-1):
        cs = range(int(beta<0),4)
        block = data['plus' if beta>0 else 'minus']
        for strict in (False,True):
            mode = 'strict' if strict else 'local'
            responses = []
            for name,G,do_strict in tests(beta):
                if strict and not do_strict:
                    continue
                claims = block['rows'][name][mode]
                responses.append({i:score(T(i,beta)+complete(G),strict,claims[str(i)]) for i in cs})
            intervals = [(i,j) for i in cs for j in cs if i<=j]
            images = {I:tuple(frozenset(r[k] for k in range(I[0],I[1]+1)) for r in responses)
                      for I in intervals}
            missed = [[list(I),list(J)] for I,J in combinations(intervals,2) if images[I]==images[J]]
            assert missed==block['recovery'][mode]['unresolved_interval_pairs']
            out[f'{mode}_{beta}'] = dict(tests=len(responses), unresolved=len(missed))
    # With one optional pin per position of a single clause of width four.
    pairs = set()
    for px,*pins in product((-1,0,1), repeat=4):
        lo,hi = pins.count(1),3-pins.count(-1)
        pair = tuple(frozenset(range(max(int(b<0),lo),hi+1)) if px in (0,b) else frozenset()
                     for b in (-1,1))
        if any(pair):
            pairs.add(pair)
    types = [{(b,c) for b,S in zip((-1,1),pair) for c in S} for pair in pairs]
    out['local_classes'] = len(pairs)
    out['marked_union'] = len(set.union(*types))
    out['overlap'] = sum(bool(t&u) for t,u in combinations(types,2))
    return out


def separation():
    out = {}
    for g,claims in [(None,[1,1]),(1,[2,2]),(-1,[1,2])]:
        ctx = [] if g is None else [(g,6),(6,)]
        out[str(g)] = [score([(1,2,b,-4,-5)]+[(i,) for i in range(1,6)]+ctx,False,val)
                       for b,val in zip((-3,3),claims)]
    return out


if __name__ == '__main__':
    print(json.dumps(dict(ternary_private=columns(), layout_union=separation(), checks=stats),
                     indent=2,sort_keys=True))
