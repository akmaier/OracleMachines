"""Abstract response criterion and independent counts for T31-01/02.
Run python3 -B -m experiments.results.cnf-opus-dec31-noon-review.closure.
"""
from importlib import import_module
from itertools import combinations, permutations, product
from pathlib import Path
import json

from experiments.claude_t31_01_matching import cores
from experiments.claude_t31_03_collective import Structure, EXAMPLE

morning = import_module("experiments.results.cnf-opus-dec31-morning-review.matching")
subsets = morning.subsets
base = Path(__file__).parent.parent


def estimates():
    archive = json.loads((base/'t31-01-matching/matching.json').read_text())
    rows = archive['layouts_vs_criterion']
    total = 0
    priv = {2,3,4}
    families = list(subsets(list(subsets(priv))[1:]))[1:]
    for beta in (-1,1):
        for short in (False,True):
            domain = [G for G in cores(beta) if not short or len(G)<=1]
            count = 0
            for G in domain:
                pure = priv-{-v for c in G for v in c if v<0}
                # First meetings choose one incident endpoint apiece.
                # Any matching can be extended to such choices, and each
                # image is itself the image of a matching after de-duplication.
                images = morning.meets(G,pure)
                count += sum(all(any(t<=pure and not t&M for t in family) for M in images)
                             for family in families)
            for k,row in rows.items():
                if k.startswith(f'beta{beta}_') and ('_none_' not in k)==short:
                    assert row['cores']==len(domain) and row['transfers']==count
                    assert row['agree']==row['comparisons']==len(domain)*len(families)
                    assert row['obstructions']==row['agree']-count
                    total += row['agree']
    assert total==434848
    return total


def alignments():
    # Pre-existing false position 2. Level 2 permits two false units
    # on distinct pairs. A true-only flip must leave 2 untouched.
    edges = [(2,3),(4,5),(6,7)]
    rows = [(1,*a,*b) for a,b in combinations(edges,2)]
    local = set(range(2,8))
    levels = [{frozenset(T) for T in combinations(local,k)
               if len({(i-2)//2 for i in T})==k} for k in range(3)]
    result = {}
    archived = json.loads((base/'t31-02-triangles/triangles.json').read_text())
    for i,j in permutations(range(3),2):
        bad = min(levels[i],key=sorted)
        masks = morning.meets(rows, local-bad)
        placements = {T^bad for T in levels[j]}
        eligible = {F for F in placements if not F&bad}
        success = all(any(not F&M for F in eligible) for M in masks)
        assert not any(all(not F&M for M in masks) for F in eligible)
        assert archived['level_transfers'][f'{i}to{j}']==success==(i<j)
        result[f'{i}to{j}'] = [len(placements),len(eligible),success]
    return result


def abstract():
    out = {}
    for beta in (-1,1):
        st = Structure(EXAMPLE,beta)
        sets = list(subsets(range(len(st.types))))
        C = {F:frozenset(i for i in range(len(st.types)) if st.transfers(i,F))
             for F in sets}
        D = {F:frozenset(i for i in range(len(st.types)) if any(st.down[j][i] for j in F))
             for F in sets}
        # Test all binary score functions directly against every implication.
        tests = [E for E in sets if all(not F<=E or C[F]<=E for F in sets)]
        assert set(tests)=={E for E in sets if E==C[E]}
        response = {F:tuple(frozenset((i in E) for i in F) for E in tests) for F in sets}
        for F in sets:
            H = C[F]&D[F]
            assert F<=H and C[H]==C[F] and D[H]==D[F]
        for F,G in combinations(sets,2):
            assert (response[F]==response[G])==((C[F],D[F])==(C[G],D[G]))
            assert (response[F]==response[G])==((C[F]&D[F])==(C[G]&D[G]))
        out[beta] = dict(types=len(st.types),families=len(sets),tests=len(tests),
                         pairs=len(list(combinations(sets,2))),classes=len(set(response.values())))
    return out


if __name__ == '__main__':
    print(json.dumps(dict(criterion_entries=estimates(), alignments=alignments(),
                          abstract=abstract()),indent=2,sort_keys=True))
