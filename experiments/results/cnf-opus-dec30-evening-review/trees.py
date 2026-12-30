"""Replay the evening construction on reduced marked records with the same interfaces.
Only supplied trees and assignments are used. The lower bound is in the note.
"""
from collections import Counter
from importlib import import_module
from itertools import product
import json

from .bands import ceil, closable, steps

prior = import_module("experiments.results.cnf-opus-dec30-afternoon-review.trees")
support = prior.support


class Replay(prior.Tree):
    def node(self, rows, E):
        # Independent of the arity schedule, check exact residual forms.
        E = set(E)
        V = support(rows)
        if not V & support(self.rows-rows) <= E <= V:
            raise ValueError("unexposed shared position")
        units = {c[0] for c in rows if len(c) == 1}
        assert all(self.model[abs(x)] == x for x in units)
        long = [c for c in rows if len(c) > 1]
        if len(rows) == 1 and long:
            assert V == E
            label = "single-clause"
        else:
            assert all(units.intersection(c) for c in long)
            assert V-E <= set(map(abs, units))
            label = ("forced", len(E & set(map(abs, units))))
        assert self.labels.setdefault(len(E), label) == label
        self.seen[len(E)] += 1
        self.hidden = max(self.hidden, len(V-E))
        return rows, E

    def execute(self, B, d, a, s, D, corrupt=False):
        self.seen = Counter()
        self.hidden = 0
        self.D = D
        self.c, = self.extra
        f = len(self.c)-1
        p = len(self.fresh)-f
        plan = closable(self.n, self.m, D, self.u, p, f, B, d, a, s)
        assert plan
        fixed = self.fresh[:f]
        free = self.fresh[f:]
        N = plan['donors']
        special = [x for x in self.suffix if x not in (self.n-1, self.n-2)][:N]
        payload = sorted(self.X-set(special))
        assert len(special) == N
        arms = []
        for j, x in enumerate(special):
            full = tuple(x if v == -x else v for v in self.anchor)
            tied = fixed[j*a:(j+1)*a]
            iso = free[j*s:(j+1)*s]
            t = self.join(self.leaf(full), self.block([x, tied[0]]))
            for z in tied[1:]+iso:
                t = self.join(t, self.unit(z))
            arms.append((t, tied, iso))
        count = 0
        for level in range(d):
            h = B**level
            groups = []
            for g in range(0, len(arms), B):
                t, lock, spare = arms[g]
                for j, (other, add, hide) in enumerate(arms[g+1:g+B], 2):
                    lock = lock+add
                    spare = spare+hide
                    assert len(lock) == h*a*j and len(spare) == h*s*j
                    E = self.X.union(lock)
                    if corrupt:
                        # Keep the right arity while illegally swapping out a tied unit.
                        E = E.difference([lock[0]]).union(spare[:1])
                    t = self.join(t, other, expose=E)
                    room = min(len(spare), h*a-1)
                    for v in spare[:room]:
                        assert v not in t[1]
                        count += 1
                        b = plan['units_per_return']
                        part = payload[:b]
                        assert len(part) == b
                        del payload[:b]
                        blocks = [self.block(part[i:i+self.m]) for i in range(0, b, self.m)]
                        t = self.join(t, *blocks, expose=t[1] | {v})
                groups.append((t, lock, spare))
            arms = groups
        (t, lock, spare), = arms
        assert count == plan['returns'] and len(payload) == plan['remainder']
        assert lock == fixed[:N*a] and spare == free[:N*s]
        for z in fixed[N*a:]+free[N*s:]:
            t = self.join(t, self.block([z]+payload[:self.m-1]))
            del payload[:self.m-1]
        assert not payload and set(self.c[1:]) == {-v for v in lock+fixed[N*a:]}
        t = self.join(t, self.leaf(self.c))
        *left, last = sorted(self.core-t[0])
        for c in left:
            t = self.join(t, self.leaf(c))
        root = self.join(t, self.leaf(last), expose=[])
        assert root == (self.rows, set())
        assert sum(self.seen.values()) == 2*len(self.rows)-1-count*(ceil(plan['units_per_return'], self.m)-1)
        return dict(n=self.n, m=self.m, B=B, d=d, L=1, D=D, f=f, p=p, q=f+p,
                    nodes=sum(self.seen.values()), returns=count, max_hidden=self.hidden,
                    records=len(self.rows), block=plan['units_per_return'])


def test(B, d, a, s, m, per, rem):
    N = B**d
    u = N+3
    f = N*a+ceil(rem, m-1)+1
    p = N*s+1
    n = N+per*steps(B, d, a, s)+rem
    D = 1+ceil(per, m)
    assert n-u > m and 0 <= rem < steps(B, d, a, s)
    clause = (1,)+tuple(-i for i in range(n+1, n+1+f))
    rows = []
    for mark in product((-1, 1), repeat=2):
        def run(mode, bad=False):
            return Replay(mode, mark, n, u, m, f+p, [clause]).execute(B, d, a, s, D, bad)
        rows.append(run('local'))
        for mode, bad, error in [('local', True, 'unexposed shared position'),
                                 ('strict', False, 'strict return')]:
            try:
                run(mode, bad)
            except ValueError as exc:
                assert str(exc) == error
            else:
                raise AssertionError('invalid exposure accepted')
    assert all(r == rows[0] for r in rows)
    return rows[0]


if __name__ == "__main__":
    configs = [(3, 2, 3, 1, 5, 1, 8), (4, 2, 2, 1, 5, 1, 6),
               (2, 3, 4, 1, 5, 2, 7), (3, 2, 5, 2, 5, 1, 12),
               (3, 1, 4, 1, 4, 7, 3), (4, 1, 3, 1, 4, 10, 4)]
    results = [test(*row) for row in configs]
    print(json.dumps(dict(per_mark=results, marks=4, trees=4*len(results),
                          rejected_strict=4*len(results), rejected_lost_boundary=4*len(results),
                          nodes=4*sum(r['nodes'] for r in results),
                          returns=4*sum(r['returns'] for r in results)), sort_keys=True, indent=2))
