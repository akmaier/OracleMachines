"""Audit R31-03 and R31-04 on the supplied completions. No search for models.
Run python3 -B -m experiments.results.cnf-opus-dec31-dawn-review.columns.
"""
from importlib import import_module
from itertools import product, combinations, combinations_with_replacement
from pathlib import Path
import json

mid = import_module("experiments.results.cnf-opus-dec30-midnight-review.nested")
support = mid.morning.support
BASE = Path(__file__).parent.parent
EMPTY_ZERO = [[[4, 2, '13'], 3, '1'], 1, '']
EMPTY_NEG = [[[4, 1, '23'], 3, '2'], 2, '']
LOCAL = [
    [[[1, [3, [2, 4, '13'], '1'], '1'], 5, '1234'], 6, ''],
    [[1, [2, [[3, 4, '12'], 5, '1234'], '14'], '4'], 6, '']
]
STRICT = [
    [1, [3, [2, [8, [7, [5, [6, [4, 9, '1236'], '123456'], '123456'],
                       '12345'], '1234'], '13'], '1'], ''],
    [[[2, [1, [5, [[3, 6, '1345'], [4, 7, '1234'], '12345'], '123456'],
            '12356'], '56'], 8, '6'], 9, '']
]


def strict_ok(rows, t):
    if isinstance(t, int):
        return support([rows[t-1]])
    x, y = (strict_ok(rows, child) for child in t[:2])
    E = set(map(int, t[2]))
    if x is None or y is None or not E <= x | y:
        return None
    return E


def audit(rows, tree, strict, stats):
    if tree is None:
        lower = mid.morning.signature_check(rows, strict)
        assert lower['root_states'] == 0
        stats['excluded'] += 1
        stats['subsets'] += lower['subsets']
        return 2
    if strict:
        assert strict_ok(rows, tree) == set()
    stats['accepted'] += 1
    stats['partial_inputs'] += mid.one(rows, tree)
    return 1


def single():
    stats = dict(accepted=0, excluded=0, subsets=0, partial_inputs=0)
    # First four leaves: x unit, two positive private units, normalized clause.
    # Extra leaves are the listed context in order. Null is a universal lower test.
    cases = [
        ('negative', -1, [], [EMPTY_NEG, None], True),
        ('positive', 1, [], [EMPTY_ZERO, None, None], False),
        ('positive_local', 1, [(-1,4),(4,)], LOCAL+[None], False),
        ('positive_strict', 1, [(-5,6),(-1,4,5),(4,),(5,),(6,)], STRICT+[None], True)
    ]
    columns = {}
    for key, beta, ctx, trees, strict in cases:
        col = {}
        for i, t in enumerate(trees, int(beta<0)):
            rows = [(beta,), (2,), (3,), (1, 2 if i else -2, 3 if i==2 else -3)]+ctx
            col[i] = audit(rows, t, strict, stats)
            if t and key=='positive':
                assert strict_ok(rows, t)==set()
            if key=='negative' and not t:
                assert mid.morning.signature_check(rows, False)['root_states']==0
            if key=='positive_local' and i:
                assert mid.morning.signature_check(rows, True)['root_states']==0
        columns[key] = col
    assert columns['positive_local']==columns['positive_strict']=={0:1,1:1,2:2}
    assert columns['positive']=={0:1,1:2,2:2} and columns['negative']=={1:1,2:2}
    assert strict_ok([(1,), (2,), (3,), (1,2,-3), (-1,4), (4,)], LOCAL[1]) is None
    arch = json.loads((BASE/'r31-03-counts/counts.json').read_text())
    for name in ('local', 'strict'):
        assert arch['beta-1_empty'][name] == [1,2]
        assert arch['beta+1_(-x,z)'][name] == ([1,2] if name=='local' else [2,2])

    def image(F):
        neg, pos = F
        return tuple(frozenset(C[i] for i in S) for S, C in [
            (neg, columns['negative']), (pos, columns['positive']),
            (pos, columns['positive_strict'])])
    all_pairs = set()
    incidences = 0
    proofs = 0
    for px,a,b in product((0,-1,1), repeat=3):
        F = []
        for beta in (-1,1):
            values = []
            for u,v in product((-1,1), repeat=2):
                if px not in (0,beta) or a not in (0,u) or b not in (0,v):
                    continue
                count = (u>0)+(v>0)
                if beta>0 or count:
                    values.append(count)
            F.append(frozenset(values))
            proofs += len(values)
            incidences += len(F[-1])
        all_pairs.add(tuple(F))
    assert len({image(F) for F in all_pairs}) == len(all_pairs) == 15
    sat = {F for F in all_pairs if any(F)}
    types = lambda F: {(i,v) for i,S in enumerate(F) for v in S}
    return dict(columns=columns, pairs_including_empty=len(all_pairs), sat_pairs=len(sat),
                assignments=proofs, incidences=incidences, union=len(set.union(*map(types,sat))),
                overlapping_pairs=sum(bool(types(a)&types(b)) for a,b in combinations(sat,2)), **stats)


def triples():
    # R31-04. Positive counts only. Exhaust all monotone Boolean tests separately.
    arch = json.loads((BASE/'r31-04-extrema/extrema.json').read_text())
    P = list(combinations_with_replacement(range(1,4),2))
    order = [(a,b) for a,b in product(P,repeat=2) if a[0]<=b[0] and a[1]<=b[1]]
    cuts = [dict(zip(P,w)) for w in product((1,2), repeat=6)]
    cuts = [C for C in cuts if all(C[a]<=C[b] for a,b in order)]
    intervals = [range(i,j+1) for i,j in P]
    fibres = {frozenset(tuple(sorted(p)) for p in product(I,J))
              for I,J in product(intervals, repeat=2)}
    resp = lambda S: tuple(frozenset(C[x] for x in S) for C in cuts)
    merges = [(A,B) for A,B in combinations(fibres,2) if resp(A)==resp(B)]
    assert len(cuts)==arch['poset_upsets']==8 and len(fibres)==arch['fibres']==21
    assert len(merges)==1 and len({resp(A) for A in fibres})==arch['abstract_classes']==20
    assert set(merges[0])=={frozenset([(1,2),(2,2),(2,3)]),
                            frozenset([(1,2),(1,3),(2,2),(2,3)])}
    # The first tree joins units in blocks of 3 and 2, skipping width 4.
    base = [[[[[[[3,4,'12'],5,'123'], [6,7,'45'],'12345'],8,'123456'],
              9,'1234567'],1,'1234567'],2,'']
    extra = [[[[[[[[[11,[9,2,'156'],'15678'],10,'15678'],6,'14567'],8,'145678'],
                 5,'134567'],7,'1345678'],4,'1234567'],3,'12345678'],1,'']
    stats = dict(accepted=0, excluded=0, subsets=0, partial_inputs=0)
    out = {}
    for beta, more in product((-1,1),(False, True)):
        name = f'beta{beta:+d}'+(('_(x,z)' if beta<0 else '_(-x,z)') if more else '')
        out[name]={}
        for i,j in P:
            # Arrange a true private literal on 7 for the extra tree.
            c1=(1,2,3 if i>=2 else -3,4 if i==3 else -4)
            c2=(1,5 if j==3 else -5,6 if j>=2 else -6,7)
            rows=[c1,c2,(beta,)]+[(k,) for k in range(2,8)]
            if more: rows += [(-beta,8),(8,)]
            out[name][str(i)+str(j)]=audit(rows,extra if more else base,not more,stats)
    assert out==arch['columns']
    return dict(fibres=len(fibres), abstract_classes=len(fibres)-len(merges),
                actual_columns=len(out), **stats)


if __name__ == '__main__':
    print(json.dumps(dict(single=single(), triples=triples()),indent=2,sort_keys=True))
