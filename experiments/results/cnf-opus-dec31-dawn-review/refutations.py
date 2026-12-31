"""Audit R31-07 on every extension over x,z, with and without an empty row.
Run python3 -B -m experiments.results.cnf-opus-dec31-dawn-review.refutations.
"""
import json
from itertools import product
from experiments.claude_r31_07_refutations import refute, pool
from verifier.verify_certificate import check_rup


def subsets(rows):
    for bits in product((False,True),repeat=len(rows)):
        yield [c for c,b in zip(rows,bits) if b]


def audit():
    contexts = list(subsets(pool((1,3))+[()]))
    marks = [{i,2*j} for i,j in product((-1,1), repeat=2)]
    unsat = proofs = gluings = 0
    for original in subsets(pool((1,2))):
        if any(all(m.intersection(c) for c in original) for m in marks):
            continue
        unsat += 1
        lines = refute(original)
        assert lines is not None
        script = lines+[()]
        assert check_rup(original,script)[0]
        for K in contexts:
            assert check_rup(sorted(set(original+K)),script)[0]
            gluings += 1
        # The four signed-binary premises on x,y have no units.
        # Test all distinct scripts in the eight cyclic orders even
        # if a particular starting clause was already present.
        for record in {tuple(refute(original,i)) for i in range(8)}:
            for c,d in product(range(2,5), repeat=2):
                R = original.copy()
                for k, count in [(4,c),(8,d)]:
                    group = list(range(k,k+4))
                    R.extend([(s,*group) for s in (-1,1)])
                    R.extend((p if j<count else -p,) for j,p in enumerate(group))
                assert check_rup(R,list(record)+[()])[0]
                proofs += 1
    assert (unsat,gluings)==(161,161*512)
    # A private conclusion can depend on the exact premise pins.
    H = [(i,2*j) for i,j in product((-1,1), repeat=2)]
    assert check_rup(H+[(4,)], [(4,),(1,),()])[0]
    assert not check_rup(H+[(-4,)], [(4,),(1,),()])[0]
    return dict(originals=unsat, contexts=len(contexts), gluings=gluings,
                private_free_scripts_with_pins=proofs, private_line_control=True)


if __name__ == '__main__':
    print(json.dumps(audit(),indent=2,sort_keys=True))
