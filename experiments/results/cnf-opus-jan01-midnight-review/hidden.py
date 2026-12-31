"""One original and two accepted addition-only scripts with a hidden variable.
Run python3 -B -m experiments.results.cnf-opus-jan01-midnight-review.hidden.
"""
from itertools import product
import json

from experiments.claude_k28_01_single import tab, relabel
from verifier.verify_certificate import check_rup


def audit():
    # a,b,c,d,z,y = 1,...,6. The proof root combines the two halves.
    base = [(1,2),(1,3),(2,3),(4,),(2,),(3,)] + list(product((5,-5),(6,-6)))
    scripts = [[(i,4),(5,),()] for i in (1,2)]
    assert not check_rup(base,[()])[0]
    assert all(check_rup(base,p)[0] for p in scripts)
    # Index first addition by 10 and second by 11, never include the final line.
    recs = [base+p[:-1] for p in scripts]
    lower = ((0,10),(1,2))
    tree = ((((lower,3),4),5),(((6,7),(8,9)),11))
    def support(rows):
        return {abs(l) for c in rows for l in c}
    sizes = []
    def visit(t):
        if isinstance(t,int):
            slots = {t}
        else:
            left,right = map(visit,t)
            assert not left&right
            slots = left|right
        shapes,classes = [],[]
        for rows in recs:
            block = [rows[j] for j in slots]
            V = support(block)
            shared = V&support([c for j,c in enumerate(rows) if j not in slots])
            shapes.append((len(V),len(shared),4 in V,4 in shared))
            xs = sorted(V)
            table = tab(block,xs)
            # Exchange a,b where the differing added edge is visible
            # before the retained positive d unit satisfies it.
            if rows is recs[0] and 10 in slots and 3 not in slots:
                sigma = {s*j:s*({1:2,2:1}.get(j,j)) for s in (-1,1) for j in xs}
                table,xs = relabel(table,xs,sigma)
            classes.append((table,xs))
        assert shapes[0]==shapes[1] and classes[0][0]==classes[1][0]
        sizes.append(len(classes[0][0]))
        return slots
    assert visit(tree)==set(range(12))
    exposed = [2,3,4]
    blocks = [rows[:3]+[rows[10]] for rows in recs]
    for rows in recs:
        assert support([r for j,r in enumerate(rows) if j not in (0,1,2,10)])&set(range(1,5))==set(exposed)
    ok = [sum(o is not None for args,o in zip(product((-1,0,1),repeat=3),tab(block,exposed))
              if 0 not in args) for block in blocks]
    assert ok==[6,5]
    return dict(premises=base,scripts=scripts,tree=tree,full_nodes=len(sizes),
                full_input_pairs=sum(sizes),exposed=exposed,successful_totals=ok)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2))
