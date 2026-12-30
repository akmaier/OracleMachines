"""Check explicit trees on reduced signed examples of the upper constructions.
The large examples in the proof are never built. Run from the repository root
with python3 -B -m experiments.results.cnf-opus-dec30-noon-review.trees.
"""
from collections import Counter
from itertools import product
import json

from experiments.claude_g27_01_types import UP

n, m, u = 12, 5, 6
X = set(range(1, n+1))
e = n-u
suffix = list(range(n, e, -1))
P = (n-2, n-1)
stats = Counter()


def support(rows):
    return {abs(x) for row in rows for x in row}


def chain(j):
    return (1,) + tuple(range(-2, -j-1, -1))


def clauses(mark):
    records = set()
    for j in range(m+1, n):
        records.update((chain(j), (1,) + tuple(range(-2, -j, -1)) + (n,)))
    tail = sorted(set(suffix)-set(P))
    for signs in product((-1, 1), repeat=2):
        for changed in [None, *tail]:
            records.add((1,) + tuple(i*signs[P.index(i)] if i in P else
                                      i if i == changed else -i for i in range(2, n+1)))
    anchor = (1,) + tuple(-mark[i] for i in range(2, n+1))
    assert anchor in records
    return records, anchor


class Check:
    """Compare exact tables by sufficient signed residual identities.

    Zero or one residual clause requires only force count, width and arity.
    With several residual clauses require literal identity as well.
    """
    def __init__(self, mode, signs, clause, q):
        self.mode = mode
        self.L = 2 if mode == "pack" else 1
        self.D = 3 if mode == "ternary" else 2
        self.q, self.c = q, clause
        self.fresh = list(range(n+1, n+1+q))
        self.model = {i: i for i in X.union(self.fresh)}
        for i, sign in zip(P, signs):
            self.model[i] *= sign
        self.core, self.anchor = clauses(self.model)
        self.rows = self.core | {(v,) for v in self.model.values()} | {clause}
        assert support([clause]) <= {1, *self.fresh} and max(clause) > 0
        assert all(any(self.model[abs(x)] == x for x in row) for row in self.rows)
        self.labels = {}

    def node(self, rows, E):
        E = set(E)
        V = support(rows)
        if not V & support(self.rows-rows) <= E <= V:
            raise ValueError("unexposed shared position")
        forced = {i if b else -i for i, b in UP(sorted(rows)).closure([]).items()}
        assert V-E <= set(map(abs, forced))
        live = {frozenset(x for x in c if -x not in forced)
                for c in rows if not forced.intersection(c)}
        live = {c for c in live if not any(d < c for d in live)}
        f = {x for x in forced if abs(x) in E}
        tag = (len(f), tuple(map(len, live))) if len(live) <= 1 else (E, f, live)
        assert self.labels.setdefault(len(E), tag) == tag, (self.mode, self.c, len(E), tag)
        stats["nodes"] += 1
        return rows, E

    def leaf(self, *rows, expose=None):
        assert 1 <= len(rows) <= self.L and set(rows) <= self.rows
        return self.node(set(rows), support(rows) if expose is None else expose)

    def unit(self, i):
        return self.leaf((self.model[i],))

    def join(self, *children, expose=None):
        assert 2 <= len(children) <= self.D
        available = set().union(*(E for _, E in children))
        rows = set().union(*(part for part, _ in children))
        assert len(rows) == sum(len(part) for part, _ in children)
        E = available if expose is None else set(expose)
        if self.mode != "local":
            assert E <= available
        return self.node(rows, E)

    def forced(self, xs):
        d = len(self.c)
        pieces = [self.unit(i) for i in xs]
        if self.mode == "local":
            a, h, b, *pieces = pieces
            t = self.join(a, h, expose=a[1])
            t = self.join(t, b, expose=a[1] | h[1] | b[1])
        elif self.mode == "ternary":
            t = self.join(*pieces[:3])
            pieces = pieces[3:]
        else:
            t = pieces.pop(0)
        while pieces:
            if len(t[1])+1 == d and d > 2:
                t = self.join(t, self.join(pieces.pop(0), pieces.pop(0)))
            else:
                t = self.join(t, pieces.pop(0))
        return t

    def finish(self, t, short=False, hold=False, bad=False):
        for c in sorted(self.core-t[0]-{chain(j) for j in range(m+1, e+1)}):
            t = self.join(t, self.leaf(c))
        prefix = set(range(1, e+1))
        t = self.join(t, self.leaf(chain(e)), expose=prefix)
        end = 1 if short else m if len(self.c) == m else m+1
        for j in range(e, end, -1):
            prefix.remove(j)
            t = self.join(t, self.unit(j), expose=prefix)
            if j-1 > m:
                t = self.join(t, self.leaf(chain(j-1)))
        if not short:
            if self.mode == "local":
                h = self.fresh[-1]
                block = self.forced([2, h, 3])
                for j in range(4, m+2):
                    block = self.join(block, self.unit(j), expose=range(2, j+1))
            else:
                block = self.forced(range(2, end+1))
            t = self.join(t, block, expose=[1])
        return self.join(t, self.unit(1), expose=[1] if hold and not bad else [])

    def close(self, t):
        assert t[0] == self.rows and not t[1]
        stats[self.mode] += 1

    def binary(self, bad=False):
        through = 1 in support([self.c])
        force_x = self.c == (1, -13)
        separate = self.mode == "local" or force_x
        extra = len(support([self.c])-{1})
        available = self.fresh[extra:] if separate else self.fresh
        if self.mode == "donors":
            full = [self.anchor]+sorted(c for c in self.core if len(c) == n and c != self.anchor)[:u]
            arms = []
            for j, c in enumerate(full):
                t = self.leaf(c)
                for x in available[3*j:3*j+3]:
                    t = self.join(t, self.unit(x))
                if not j and not separate:
                    t = self.join(t, self.leaf(self.c))
                arms.append(t)
            assert len(available) == 3*(u+1)
            t = arms[0]
            for j, x in enumerate(suffix):
                t = self.join(t, arms[j+1])
                assert len(t[1]) == n+6+2*j
                t = self.join(t, self.unit(x), expose=t[1]-{available[j]})
        else:
            pack = self.mode == "pack" and not separate
            t = self.leaf(self.anchor, self.c) if pack else self.leaf(self.anchor)
            markers = available[extra:] if pack else available
            for j in range(3):
                xs = [suffix[2*j], markers[j], suffix[2*j+1]]
                if pack and not j:
                    xs.extend(self.fresh[:extra])
                t = self.join(t, self.forced(xs))
            if self.mode == "ternary" and not separate:
                t = self.join(t, self.leaf(self.c))
        t = self.finish(t, short=self.mode == "donors", hold=through and separate, bad=bad)
        if self.mode == "local":
            if through:
                t = self.join(t, self.unit(13), expose=[1, 2, 13])
            else:
                t = self.join(t, self.unit(13))
                t = self.join(t, self.unit(14), expose=[1, 13, 14])
            t = self.join(t, self.leaf(self.c), expose=[])
        elif force_x:
            if self.mode == "pack":
                arm = self.leaf(self.c, (13,), expose=[1])
            else:
                arm = self.join(self.leaf(self.c), self.unit(13), expose=[1])
            t = self.join(t, arm, expose=[])
        self.close(t)

    def wider(self):
        d = len(self.c)
        all_core = self.mode == "crest"
        force_x = max(self.c) == 1
        reserved = d-1 if force_x and not all_core else 0
        pool = self.fresh[reserved:]
        free = list(pool)
        t = self.leaf(self.anchor)
        chunks = [suffix[i:i+3] for i in (0, 3)]
        if all_core:
            chunks += [[1, 2, 3], [4, 5, 6]]
        if d == 4:
            chunks = [piece for c in chunks for piece in (c[:2], c[2:])]
        while chunks or free:
            xs = chunks.pop(0) if chunks else []
            step = 2 if len(t[1])+1 == d else 1
            assert len(free) >= step
            t = self.join(t, self.forced(xs+free[:step]))
            del free[:step]
        if not reserved:
            t = self.join(t, self.leaf(self.c))
        if all_core:
            *rest, last = sorted(self.core-t[0])
            for c in rest:
                t = self.join(t, self.leaf(c))
            self.close(self.join(t, self.leaf(last), expose=[]))
        else:
            t = self.finish(t, hold=bool(reserved))
            if reserved:
                arm = self.leaf(self.c)
                remaining = self.fresh[:reserved]
                while len(remaining) > m:
                    v, *remaining = remaining
                    arm = self.join(arm, self.unit(v), expose=[1]+remaining)
                arm = self.join(arm, self.forced(remaining), expose=[1])
                t = self.join(t, arm, expose=[])
            self.close(t)


if __name__ == "__main__":
    binaries = [(a*x, b*y) for x, y in ((1, 13), (13, 14))
                for a, b in ((1, 1), (-1, 1), (1, -1))]
    for signs in product((1, -1), repeat=2):
        for c in binaries:
            extra = len(support([c])-{1})
            for mode, q in [("local", 4+extra), ("donors", 3*(u+1)+(c == (1, -13))),
                            ("pack", 3+extra), ("ternary", 3+(c == (1, -13)))]:
                Check(mode, signs, c, q).binary()
        for d in range(3, n+5):
            for positive in (True, False):
                c = (-1 if positive else 1,) + tuple(
                    i if positive else -i for i in range(n+1, n+d))
                if d <= n:
                    Check("wider", signs, c, max(5, d-1) if positive else 5+d-1).wider()
                Check("crest", signs, c, max(d-1, 9)).wider()
    try:
        Check("local", (1, 1), (1, 13), 5).binary(bad=True)
    except ValueError as exc:
        assert str(exc) == "unexposed shared position"
        stats["empty_boundary_rejected"] += 1
    else:
        raise AssertionError("an exterior use of x must remain visible")
    print(json.dumps(stats, indent=2, sort_keys=True))
