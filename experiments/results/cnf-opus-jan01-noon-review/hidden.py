"""J01-07 witness trees and a failure of strict transport on another fixed placement."""
from importlib import import_module
from itertools import product
import json

from experiments import claude_j01_07_hidden as j
from verifier.verify_certificate import check_rup

audit = import_module("experiments.results.cnf-opus-dec31-afternoon-review.audit")


def old():
    assert not check_rup(j.PREM, [()])[0]
    tree = [[[12, 1, "236"], 9, "2367"], [6, 10, "467"], "23467"]
    for i in [2, 3, 5, 7, 8, 4, 11]:
        tree = [tree, i, "" if i == 11 else "234567" if i == 4 else "23467"]
    for k in (1, 2):
        assert check_rup(j.PREM, j.script(k))[0]
        rows = j.recordset(k)
        assert audit.morning.dawn.strict_ok(rows, tree) == set()
        audit.mid.one(rows, tree)
    nodes, B = j.tree_nodes()
    fails = []
    for S in nodes:
        left, right = [[j.recordset(k)[i] for i in sorted(S)] for k in (1, 2)]
        I, J = [j.internal(j.recordset(k), S) for k in (1, 2)]
        assert len(I) == len(J) and j.hypothesis_H(left, right, (), ())
        if not j.hypothesis_H(left, right, I, J):
            fails.append(S)
            assert [j.successes(c, sorted(j.supp(c)-I)) for c in (left, right)] == [6, 5]
    assert fails == [B]
    return dict(strict_tree_both=tree, failure=sorted(B), successes=[6, 5])


def counterexample():
    a, b, p, q, r, z, y = range(1, 8)
    base = [(a, p), (b, q), (b, r)]
    rest = [(u, t) for u in (p, q, r) for t in (z, -z)] + list(product((z, -z), (y, -y)))
    assert not check_rup(base+rest, [()])[0]
    scripts = [[(r,), (u,), (z,), ()] for u in (q, p)]
    for script in scripts:
        assert check_rup(base+rest, script)[0]
    rows = [base+rest+s[:-1] for s in scripts]
    # Slots are zero based. Join all remaining slots in order on the other branch.
    C = (0, (1, 2))
    P = (C, (13, 14))
    other = 3
    for i in [*range(4, 13), 15]:
        other = (other, i)
    hits = {}

    def visit(t):
        if isinstance(t, int):
            S = {t}
        else:
            S = visit(t[0]) | visit(t[1])
        left, right = [[side[i] for i in sorted(S)] for side in rows]
        I, J = [j.internal(side, S) for side in rows]
        assert j.hypothesis_H(left, right, I, J)
        if t in (C, P):
            assert I == J == {a, b}
            hits["child" if t == C else "parent"] = [
                [j.successes(block, sorted(j.supp(block)-{u})) for u in (a, b)]
                for block in (left, right)]
        return S

    assert visit((P, other)) == set(range(16))
    assert hits == {"child": [[10, 12], [10, 12]], "parent": [[4, 3], [3, 4]]}
    for hide in (0, 1):
        assert any(row[0][0] != row[1][hide] for row in hits.values())
    return dict(premises=base+rest, additions=scripts, tree=(P, other), hide_a_or_b=hits)


if __name__ == "__main__":
    print(json.dumps(dict(J01_07=old(), correction=counterexample()), indent=2))
