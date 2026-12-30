"""Replay local doubling, local short-width omissions and strict arms.
These are reduced structural examples. The lower bounds are symbolic.
"""
from collections import Counter
from importlib import import_module
from itertools import combinations, permutations, product
from pathlib import Path
import json

from .growth import ceil, plan

noon = import_module("experiments.results.cnf-opus-dec30-noon-review.trees")
chain = noon.chain
support = noon.support
counts = Counter()


class Tree(noon.Check):
    """Use the noon residual and interface checker with variable miniature sizes."""
    L = 1
    D = 2

    def __init__(self, mode, signs, n, u, m, q, clauses=()):
        self.mode = mode
        self.n, self.m, self.u = n, m, u
        self.e = n-u
        self.suffix = list(range(n, self.e, -1))
        self.X = set(range(1, n+1))
        self.fresh = list(range(n+1, n+1+q))
        self.model = {i: i for i in self.X.union(self.fresh)}
        selectors = [n-2, n-1]
        for j, sign in zip(selectors, signs):
            self.model[j] *= sign
        self.core = set()
        for j in range(m+1, n):
            self.core.update((chain(j), chain(j-1)+(n,)))
        for word in product((-1, 1), repeat=2):
            base = {i: i*s for i, s in zip(selectors, word)}
            for z in [None, *sorted(set(self.suffix)-set(selectors))]:
                self.core.add((1,)+tuple(base.get(i, i if i == z else -i)
                                         for i in range(2, n+1)))
        self.anchor = (1,)+tuple(-self.model[j] for j in range(2, n+1))
        assert self.anchor in self.core
        self.extra = set(clauses)
        self.rows = self.core | {(v,) for v in self.model.values()} | self.extra
        assert all(any(self.model[abs(x)] == x for x in c) for c in self.rows)
        self.labels = {}

    def join(self, *children, expose=None):
        if expose is not None and not set(expose) <= set.union(*(E for _, E in children)):
            if self.mode != "local":
                raise ValueError("strict return")
            counts["joins_with_return"] += 1
        return super().join(*children, expose=expose)

    def block(self, xs):
        t = self.unit(xs[0])
        for x in xs[1:]:
            t = self.join(t, self.unit(x))
        return t

    def descend(self, t, end):
        left = {chain(j) for j in range(self.m+1, self.e+1)}
        for c in sorted(self.core-t[0]-left):
            t = self.join(t, self.leaf(c))
        prefix = set(range(1, self.e+1))
        t = self.join(t, self.leaf(chain(self.e)), expose=prefix)
        for j in range(self.e, end, -1):
            prefix.remove(j)
            t = self.join(t, self.unit(j), expose=prefix)
            if j-1 > self.m:
                t = self.join(t, self.leaf(chain(j-1)))
        return t

    def check_root(self, t, key):
        assert t[0] == self.rows and not t[1]
        counts[key] += 1

    def doubling(self):
        opt = plan(self.u, self.m)
        Q, b = opt["Q"], opt["block"]
        first = [x for x in self.suffix if x not in (self.n-1, self.n-2)][:Q]
        rest = [x for x in self.suffix if x not in first]
        arms = []
        for x, v in zip(first, self.fresh):
            donor = tuple(x if a == -x else a for a in self.anchor)
            arms.append(self.join(self.leaf(donor), self.block([x, v])))
        h = 1
        steps = 0
        while len(arms) > 1:
            parents = []
            for a, c in zip(arms[::2], arms[1::2]):
                marks = sorted((a[1] | c[1])-self.X)
                assert len(marks) == 2*h
                t = self.join(a, c, expose=self.X.union(marks[:h+1]))
                for j in range(h+2, 2*h+1-int(2*h == Q)):
                    t = self.join(t, self.block(rest[:b]), expose=self.X.union(marks[:j]))
                    del rest[:b]
                    steps += 1
                parents.append(t)
            h *= 2
            arms = parents
        assert steps == opt["steps"] and len(rest) == opt["remainder"]
        assert len(arms[0][1]) == self.n+Q-1
        t = self.join(arms[0], self.leaf(self.anchor), expose=self.X.union(self.fresh[:Q]))
        for marker in self.fresh[Q:]:
            t = self.join(t, self.block([marker]+rest[:self.m-1]))
            del rest[:self.m-1]
        assert not rest
        t = self.descend(t, self.m+1)
        t = self.join(t, self.block(list(range(2, self.m+2))), expose=[1])
        self.check_root(self.join(t, self.unit(1), expose=[]), "doubling")

    def skip(self, marker, xs, banned, finish=False):
        t = self.unit(marker)
        for j, x in enumerate(xs, 1):
            visible = {marker} if j+1 not in banned and not (finish and j == len(xs)) else set()
            t = self.join(t, self.unit(x), expose=visible.union(xs[:j]))
        return t

    def pad(self):
        banned = set(map(len, self.extra))
        g = self.m - int(self.m in banned)
        assert g not in banned and max(banned) <= self.n
        touched = sorted(support(self.extra)-{1})
        pads = sorted(set(self.fresh)-set(touched))
        reserve = set(pads)
        end = pads.pop()
        t = self.leaf(self.anchor)
        for j in range(0, self.u, g-1):
            xs = self.suffix[j:j+g-1]
            step = g-len(xs)
            t = self.join(t, self.skip(pads[0], xs+pads[1:step], banned))
            del pads[:step]
        t = self.descend(t, g+1)
        t = self.join(t, self.skip(end, list(range(2, g+2)), banned, True), expose=[1])
        t = self.join(t, self.unit(1), expose=[1])
        for x in pads:
            t = self.join(t, self.unit(x), expose=[1])
        t = self.join(t, self.unit(touched[0]), expose=self.X.union(reserve, touched[:1]))
        for x in touched[1:]:
            t = self.join(t, self.unit(x))
        *cs, last = sorted(self.extra)
        for c in cs:
            t = self.join(t, self.leaf(c))
        self.check_root(self.join(t, self.leaf(last), expose=[]), "padded")

    def donors(self, star):
        forcing = {c for c in self.extra if 1 in c and min(c) < 0}
        ordinary = self.extra-forcing
        extra = sorted(support(ordinary)-{1})
        pool = sorted(set(self.fresh)-{-min(c) for c in forcing})
        if not star:
            pool = sorted(set(pool)-set(extra))
        assert len(pool) == 3*(self.u+1)
        full = [self.anchor]+sorted(c for c in self.core if len(c) == self.n
                                    and c != self.anchor)[:self.u]
        arms = []
        for j, c in enumerate(full):
            t = self.leaf(c)
            for x in pool[3*j:3*j+3]:
                t = self.join(t, self.unit(x))
            if star:
                for x in pool[3*j:3*j+3]:
                    t = self.join(t, self.leaf((1, x)))
            elif not j:
                for x in extra:
                    t = self.join(t, self.unit(x))
                for row in sorted(ordinary):
                    t = self.join(t, self.leaf(row))
            arms.append(t)
        t = arms[0]
        for j, x in enumerate(self.suffix):
            t = self.join(t, arms[j+1])
            t = self.join(t, self.unit(x), expose=t[1]-{pool[j]})
        t = self.descend(t, 1)
        t = self.join(t, self.unit(1), expose=[1] if forcing else [])
        for j, c in enumerate(sorted(forcing)):
            a = self.join(self.leaf(c), self.unit(-min(c)), expose=[1])
            t = self.join(t, a, expose=[1] if j+1 < len(forcing) else [])
        self.check_root(t, "stars" if star else "unlinked")


def orbit(cs):
    def image(p):
        d = dict(zip(range(13, 17), p))
        return tuple(sorted(tuple(sorted((1 if x > 0 else -1)*d.get(abs(x), 1)
                                          for x in c)) for c in cs))
    return min(map(image, permutations(range(13, 17))))


def pairs():
    possible = [(sa*a, sb*b) for a, b in combinations([1, 13, 14, 15, 16], 2)
                for sa, sb in [(1, 1), (1, -1), (-1, 1)]]
    all_pairs = {orbit(cs): cs for cs in combinations(possible, 2)}
    path = Path(__file__).parents[1]/"p30-15-pairs/pairs.json"
    old = {orbit([tuple(x//abs(x)*(abs(x)+8) if abs(x) > 1 else x for x in c)
                  for c in row["pair"]]) for row in json.loads(path.read_text())["rows"]}
    assert old <= all_pairs.keys()
    missed = sorted(all_pairs.keys()-old)
    assert all(len(support(cs)-{1}) == 4 for cs in missed)
    return list(all_pairs.values()), missed


if __name__ == "__main__":
    pairs_list, missing = pairs()
    for signs in product((-1, 1), repeat=2):
        for n, u, m in [(28, 19, 5), (79, 69, 5)]:
            q = plan(u, m)["local"]
            Tree("local", signs, n, u, m, q).doubling()
            try:
                Tree("strict", signs, n, u, m, q).doubling()
            except ValueError as exc:
                assert str(exc) == "strict return"
                counts["strict_rejections"] += 1
            else:
                raise AssertionError("return was missed")
        star = [(1, y) for y in range(13, 34)]
        Tree("strict", signs, 12, 6, 5, len(star), star).donors(True)
        for cs in pairs_list:
            s = len(support(cs)-{1})
            Tree("local", signs, 12, 6, 5, 7+s, cs).pad()
            if not any(1 in c and min(c) < 0 and -min(c) in support([d])
                       for c, d in permutations(cs)):
                Tree("strict", signs, 12, 6, 5, 21+s, cs).donors(False)
        for mask in range(1, 16):
            if mask & (mask >> 1):
                continue
            widths = [j+2 for j in range(4) if mask >> j & 1]+[6, 10, 12]
            cs = [(1,)+tuple(range(-13, -12-j, -1)) for j in widths]
            Tree("local", signs, 12, 6, 5, 18, cs).pad()
    counts["nodes_including_negative_controls"] = noon.stats["nodes"]
    print(json.dumps(dict(counts=counts, orbits=len(pairs_list), missed=missing),
                     indent=2, sort_keys=True))
