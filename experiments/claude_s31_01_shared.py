"""S31-01: independent checks of Sections 1-3 of the December 31 dawn proof (shared private columns).

  * lemma, exhaustive on blocks: x = 1, group P = {2, 3, 4} occurring in exactly two nonunits C1 = (x, 2, 3, 4, 5)
    and C2 = (-x, 2, 3, 4); position 5 also lies in the external clause D = (5, 6) (crossing supports); units on 5, 6,
    the boundary unit at either sign, and positive units on P (c = 3). Lower to d = 2 >= min(c, t) = 2 by reversing
    one unit of P and retaining the other two. For every block and legal exposure, compare the new table with the old
    one after flipping the reversed position when its unit is inside and the position is exposed (hidden reversed
    units are flipped only internally). Legal blocks: every C_k inside together with the reversed unit has a retained
    unit of P inside. All legal comparisons must agree;
  * a clause with two disjoint groups: C = (x, 2, 3, 6, 7) with groups {2, 3} and {6, 7} each occurring only there
    (t = 1), lowering one group at a time: the same block check;
  * Section 2: the fibres of F (P ++**, Q +++-) and G (P ++-*, Q +++*) for the pair x v P, -x v P (and Q), at both
    signs, by enumeration and canonical renaming (group exchange and permutations inside groups; all literals
    positive): F = {23, 33, 34}, G = {23, 24, 33, 34}; every private position occurs in two nonunits, so the midnight
    single-occurrence rule gives no strict comparison and both old extremal sets are the whole fibres;
  * products: r = 1, 2 copies on a hub path with 0 or 1 tail positions give 2^r fibres, union 4^r, intersection 3^r,
    incidences 7^r and pairwise intersections 3^(r-j) 4^j at both signs;
  * sharpness example: block {(x_i v P), (p_i)} with all positions exposed, t = 2, 3: conflicting partial inputs
    3^t before and 3^t + 2 after reversing p_i.

Writes experiments/results/s31-01-shared/shared.json.
"""
import itertools
import json
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/s31-01-shared'


def up(clauses, lits=()):
    lits = set(lits)
    while True:
        ch = False
        for c in clauses:
            if any(l in lits for l in c):
                continue
            rest = [l for l in c if -l not in lits]
            if not rest:
                return None
            if len(rest) == 1:
                lits.add(rest[0]); ch = True
        if not ch:
            return lits


def table(clauses, xs):
    out = {}
    for a in itertools.product((-1, 0, 1), repeat=len(xs)):
        inp = {v * s for v, s in zip(xs, a) if s}
        r = up(clauses, inp)
        out[a] = None if r is None else frozenset(l for l in r if abs(l) in xs and l not in inp)
    return out


def flip(t, xs, F):
    out = {}
    for a, o in t.items():
        b = tuple(-s if v in F else s for v, s in zip(xs, a))
        out[b] = None if o is None else frozenset(-l if abs(l) in F else l for l in o)
    return out


def support(recs):
    return {abs(l) for c in recs for l in c}


def block_check(clauses_with_group, group, others, beta):
    """clauses_with_group: clauses containing the group; others: extra clauses/units. Reverse each unit in turn."""
    res = dict(legal=0, legal_ok=True, other=0, other_bad=0)
    for rev in group:
        keep = [g for g in group if g != rev]
        base = clauses_with_group + others + [(beta,)] + [(g,) for g in group]
        new = clauses_with_group + others + [(beta,)] + [((-g,) if g == rev else (g,)) for g in group]
        ru = base.index((rev,))
        for k in range(1, len(base) + 1):
            for idx in itertools.combinations(range(len(base)), k):
                Bo = [base[i] for i in idx]
                Bn = [new[i] for i in idx]
                outside = [base[i] for i in range(len(base)) if i not in idx]
                sup = support(Bo)
                shared = sup & support(outside)
                extra = sorted(sup - shared)
                rin = ru in idx
                legal = not rin or all((c not in Bo) or any((g,) in Bo for g in keep) for c in clauses_with_group)
                for kk in range(len(extra) + 1):
                    for add in itertools.combinations(extra, kk):
                        xs = sorted(shared | set(add))
                        F = {rev} if (rin and rev in xs) else set()
                        same = flip(table(Bo, xs), xs, F) == table(Bn, xs)
                        if legal:
                            res['legal'] += 1
                            res['legal_ok'] &= same
                        else:
                            res['other'] += 1
                            res['other_bad'] += not same
    return res


def lemma_checks():
    out = {}
    for beta in (1, -1):
        r = block_check([(1, 2, 3, 4, 5), (-1, 2, 3, 4)], [2, 3, 4], [(5, 6), (5,), (6,)], beta)
        out[f'crossing_beta{beta}'] = r
        r2 = block_check([(1, 2, 3, 6, 7)], [2, 3], [(6,), (7,)], beta)
        out[f'two_groups_beta{beta}'] = r2
    return out


def fibre_types(pins_P, pins_Q, beta):
    """Sorted true counts (P, Q) over models of the pair x v P, -x v P (and the same for Q); groups of four."""
    types = set()
    frees = [i for i, c in enumerate(pins_P + pins_Q) if c == '*']
    for bits in itertools.product((1, -1), repeat=len(frees)):
        vals = [1 if c == '+' else -1 if c == '-' else 0 for c in pins_P + pins_Q]
        for i, b in zip(frees, bits):
            vals[i] = b
        cp = sum(v > 0 for v in vals[:4]); cq = sum(v > 0 for v in vals[4:])
        if cp == 0 or cq == 0:
            continue          # x v P and -x v P need a true P literal at either sign
        types.add(''.join(map(str, sorted((cp, cq)))))
    return sorted(types)


def section2():
    out = {}
    for beta in (1, -1):
        out[f'beta{beta}'] = dict(F=fibre_types('++**', '+++-', beta), G=fibre_types('++-*', '+++*', beta))
    return out


def products():
    F, G = set(fibre_types('++**', '+++-', 1)), set(fibre_types('++-*', '+++*', 1))
    out, ok = {}, True
    for r in (1, 2):
        fib = {ch: set(itertools.product(*[(F if c == 'F' else G) for c in ch]))
               for ch in itertools.product('FG', repeat=r)}
        ok &= len({frozenset(v) for v in fib.values()}) == 2 ** r
        union = set().union(*fib.values()); inter = set.intersection(*fib.values())
        ok &= len(union) == 4 ** r and len(inter) == 3 ** r and sum(len(v) for v in fib.values()) == 7 ** r
        for a, b in itertools.combinations(fib, 2):
            j = sum(x == y == 'G' for x, y in zip(a, b))
            ok &= len(fib[a] & fib[b]) == 3 ** (r - j) * 4 ** j
        out[f'r{r}'] = dict(fibres=2 ** r, union=len(union), intersection=len(inter))
    return ok, out


def sharpness():
    out = {}
    for t in (2, 3):
        P = list(range(2, 2 + t))
        xi = 10
        clause = tuple([xi] + P)
        xs = sorted([xi] + P)
        before = sum(o is None for o in table([clause, (P[0],)], xs).values())
        after = sum(o is None for o in table([clause, (-P[0],)], xs).values())
        out[f't{t}'] = [before, after, 3 ** t, 3 ** t + 2]
    return out


def main():
    lem = lemma_checks()
    s2 = section2()
    pok, prod = products()
    sh = sharpness()
    ok = all(v['legal_ok'] for v in lem.values())
    ok &= all(v['F'] == ['23', '33', '34'] and v['G'] == ['23', '24', '33', '34'] for v in s2.values())
    ok &= pok
    sharp_ok = all(v[0] == v[2] and v[1] == v[3] for v in sh.values())
    data = dict(lemma=lem, section2=s2, products=prod, sharpness=sh, sharpness_matches_text=sharp_ok)
    print(json.dumps(data, sort_keys=True), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'shared.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
