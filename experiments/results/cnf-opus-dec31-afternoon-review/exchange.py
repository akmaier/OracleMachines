"""Check the seven affected slots and the actual pin fibres.
Run python3 -B -m experiments.results.cnf-opus-dec31-afternoon-review.exchange.
"""
from collections import Counter
from functools import lru_cache
from itertools import combinations_with_replacement, permutations, product
import json


from experiments.claude_k28_01_single import tab, relabel


def moves():
    # A,B,J followed by the units for the three p's and r. The marker is 5.
    rows = [(1, 2, 3, 4), (1, 2, 3, -4), (1, 2, 3, 4, 5),
            (1,), (2,), (3,), (4,)]
    choices, inputs = {}, 0
    for m in range(1, 128):
        present = lambda i: (m >> i) & 1
        take = lambda data: [row for i, row in enumerate(data) if present(i)]
        ps = {i for i in range(3) if present(3+i)}
        # A retained p covers all three clauses. With no other p, r can
        # cover J and A, but never B.
        valid = [ps != {i} or not m & 7 or (present(6) and not present(1))
                 for i in range(3)]
        valid.append(bool(ps) or not present(2) or not m & (1 | 2 | 64))
        choices[m] = sum(1 << i for i, ok in enumerate(valid) if ok)
        xs = sorted({abs(l) for c in take(rows) for l in c})
        old = tab(take(rows), xs)
        for i, ok in enumerate(valid):
            if not ok:
                continue
            new = rows.copy()
            new[3+i] = (-i-1,)
            if i == 3:
                new[:2] = new[1::-1]
            # For the swap, flip r unless J is the only affected slot.
            flip = present(3+i) if i < 3 else bool(m & (1 | 2 | 64))
            sigma = {s*x: (-s if flip and x == i+1 else s)*x for x in xs for s in (-1, 1)}
            assert relabel(old, xs, sigma)[0] == tab(take(new), xs), (m, i)
            inputs += len(old)

    @lru_cache(None)
    def trees(m):
        if m & (m-1) == 0:
            return Counter({choices[m]: 1})
        out = Counter()
        a = (m-1) & m
        while a:
            b = m ^ a
            if a < b:
                for x, u in trees(a).items():
                    for y, v in trees(b).items():
                        out[x & y & choices[m]] += u*v
            a = (a-1) & m
        return out

    counts = trees(127)
    assert sum(counts.values()) == 10395 and not counts[0]
    assert counts[8] and not counts[8] == sum(counts.values())
    # Negative control. Without exchanging A and B, flipping r changes
    # the number of successful total inputs on the block B,r.
    def successes(r):
        return sum(any(s*l > 0 for s, l in zip((*bits, r), rows[1]))
                   for bits in product((-1, 1), repeat=3))
    assert [successes(1), successes(-1)] == [7, 8]
    return dict(blocks=len(choices), partial_inputs=inputs, trees=sum(counts.values()),
                masks=dict(sorted(counts.items())), swap_only=counts[8])


# The seven coordinates of each arm are p1,p2,p3,r,h1,h2,w.
arms = [tuple(range(2+7*i, 9+7*i)) for i in range(4)]
markers = [arm[-1] for arm in arms]
core = [tuple(markers)] + [(-x, -y) for x in markers for y in markers if x < y]
for a, b, c, r, h, k, w in arms:
    core.extend([(a,b,c,r), (a,b,c,-r), (a,b,c,r,w), (1,h,k,w)])
assert len(set(core)) == 23 and set(map(abs, sum(core, ()))) == set(range(1,30))


def marked(sign):
    # Enumerate assignments with the common positive p1,p2,h1 units.
    fibres = [Counter(), Counter()]
    pins = [-arms[0][2], -arms[1][3], arms[2][5]]
    for m in range(4):
        for bits in product((-1, 1), repeat=9):
            lits = {sign, *pins}
            for i,(a,b,c,r,h,k,w) in enumerate(arms):
                lits.update((a,b,h,w if m == i else -w))
            free = sorted(set(range(1,30)) - set(map(abs, lits)))
            lits.update(s*x for x,s in zip(free,bits))
            assert len(lits) == 29 and all(lits.intersection(row) for row in core)
            labels = [(sum(p in lits for p in (a,b,c)), int(r in lits), 1+int(k in lits))
                      for a,b,c,r,h,k,w in arms]
            mark = labels.pop(m)
            key = mark, tuple(sorted(labels))
            fibres[1][key] += 1
            if -markers[3] in lits:
                fibres[0][key] += 1
    return fibres


def families():
    f,g = marked(1)
    assert [f,g] == marked(-1)
    F,G = set(f),set(g)
    assert F < G and (sum(f.values()),sum(g.values())) == (1536,2048)
    # Independent membership by checking all role placements.
    states = list(product((2,3),(0,1),(1,2)))
    all_keys = list(product(states, combinations_with_replacement(states,3)))
    for mark,rest in all_keys:
        row = (mark, *rest)
        slots = {p.index(0) for p in permutations(range(4)) if row[p[0]][0] == 2
                 and row[p[1]][1] == 0 and row[p[2]][2] == 2}
        assert bool(slots) == ((mark,rest) in G)
        assert bool(slots - {3}) == ((mark,rest) in F)

    # A matching can protect all true p's in all arms at once. The only
    # variable in a reduced state is the h count. Both true h's cannot
    # be protected on the same unique clause. Use every eligible subset.
    def down(t):
        ms, blanks = t
        for counts in product(*(range(1,k+1) for _,_,k in (ms,*blanks))):
            a,*bs = [(p,r,h) for (p,r,_),h in zip((ms,*blanks),counts)]
            yield a,tuple(sorted(bs))

    def closures(S):
        return ({t for t in all_keys if not set(down(t)).isdisjoint(S)},
                {v for t in S for v in down(t)})

    cf,df = closures(F)
    cg,dg = closures(G)
    assert df == dg and cf < cg
    for mark,rest in G-F:
        assert mark == (3,1,1) and (mark,rest) not in cf
        assert all((alt,rest) in F for alt in [(2,1,1),(3,0,1),(3,1,2)])
        assert (mark,rest) in set(down(((3,1,2),rest)))
    assert cg-cf == G-F and cf == F and cg == G
    for k in (1,2):
        groups = [set(product(*row)) for row in product((F,G),repeat=k)]
        assert len(set.union(*groups)) == len(G)**k
        assert len(set.intersection(*groups)) == len(F)**k
        assert sum(map(len,groups)) == (len(F)+len(G))**k
        for i,s in enumerate(groups):
            for j,t in enumerate(groups):
                h = (i&j).bit_count()
                assert len(s&t) == len(G)**h*len(F)**(k-h)
    return dict(ambient=len(all_keys), models=[sum(f.values()),sum(g.values())],
                types=[len(F),len(G)], extra=len(G-F),
                restricted_C=[len(cf),len(cg)], restricted_D=[len(df),len(dg)])


if __name__ == "__main__":
    print(json.dumps(dict(exchange=moves(), per_sign=families()), indent=2, sort_keys=True))
