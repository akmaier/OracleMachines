"""Independent early-conflict and tree replay of the N29-08 mixed witness."""
from itertools import product
import json

from verifier.verify_certificate import RUP, check_rup


def clauses(n):
    return [(v,) for v in range(3, n+3)] + [(x, z, -3) for x in (1, -1) for z in (2, -2)]


def record(n):
    F = clauses(n)
    cube = [tuple(i*s for i, s in enumerate(bits, 1))
            for bits in product((1, -1), repeat=n+2)]
    prefix = F + cube
    for extra in ([], cube):
        assert check_rup(F, extra+[(1,), ()]) == (True, None)
        assert not RUP(F+extra).implied(())
        assert RUP(F+extra+[(1,)]).implied(())
    # The old conflicting premises may pass ordinary RUP but fail the stopping rule.
    early = F+[(1,), (-1,)]
    assert RUP(early).implied(()) and check_rup(early, cube+[()])[0]
    assert len(set(prefix)) == len(prefix)
    units, four = F[:n], F[n:]
    records = set(F+[(1,)])
    nodes = []
    def support(rows):
        return {abs(l) for c in rows for l in c}
    def join(children, ex):
        assert 2 <= len(children) <= 3
        assert ex <= set.union(*(E for _, E in children))
        rows = set.union(*(p for p, _ in children))
        assert len(rows) == sum(len(p) for p, _ in children)
        assert support(rows) & support(records-rows) <= ex
        nodes.append((rows, ex))
        return rows, ex
    def leaf(c):
        return {c}, support([c])
    a, b, c, d = map(leaf, four)
    ys = list(map(leaf, units))
    t = join([a, b, ys[1]], {1, 2, 3, 4})
    t = join([t, c, ys[2]], {1, 2, 3, 4, 5})
    t = join([t, d, ys[0]], {1, 4})
    assert not RUP(sorted(t[0])).implied(())
    t = join([t, leaf((1,))], set())
    for y in ys[3:]:
        t = join([t, y], set())
    assert t == (records, set())
    assert [len(E) for _, E in nodes[:3]] == [4, 5, 2]
    assert all(not E and RUP(sorted(rows)).implied(()) for rows, E in nodes[3:])
    return dict(y_units=n, full_lines=len(cube), join_count=len(nodes),
                short_and_long_checked=True, early_control_rejected=True)


if __name__ == "__main__":
    print(json.dumps([record(n) for n in range(3, 9)], indent=2, sort_keys=True))
