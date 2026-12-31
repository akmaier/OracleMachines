"""T31-02: the two triangles and the bit bound (December 31 morning review, Sections 2-3), checked independently.

One copy: hub x = 1, private pairs A = (2, 3), B = (4, 5), C = (6, 7), nonunits (x v A v B), (x v B v C), (x v C v A).
A mark of level i has i negative units on distinct pairs; all other private units are positive.
  * types: canonical forms under all 6! * 2^6 signed private renamings fixing x; the support automorphisms of the
    three nonunits, their orbits on displayed marks, level as a complete invariant among displayed marks, both signs;
  * steps, with all alignments (CORE automorphisms suffice, since sources and targets carry the same nonunits): for level 0 -> 1 and 1 -> 2 the family of every unit-reversal set T taking the
    oriented source to the target type; the matching criterion (T31-01, rewritten for any positions) for the family
    and for each single member; the review's branch layout must exclude every single member by successful-total-input
    counts; seeded random strictly legal layouts (singleton leaves, binary joins) must each admit some member
    preserving every node class (N29-09 `cid` of the K28 `tab`);
  * older rule: groups of positions with identical clause occurrences and positions occurring once; no count lowering;
  * Section 2: the originals F and G on two copies at one hub (pins as in the review), their assignments and types
    (sorted level pairs) per sign;
  * Section 3: products over r = 1..4 hubs (originals, models per original, types with k copies of G, union,
    intersection, incidences, pair intersections), transfers between level types, and the count 4^r of mutually
    inequivalent types on the all-G original with the description bound q(2^(s+1) - 1) >= 4^r;
  * scope of the bound when information is given separately: the map type -> per-copy level vector is injective, so
    2r bits of side data alone distinguish all 4^r types; the bound therefore holds only when such side data is
    counted in the description.

Writes experiments/results/t31-02-triangles/triangles.json.
"""
import itertools
import json
import random
import sys
from pathlib import Path

from experiments.claude_k28_01_single import tab
from experiments.claude_n29_09_biip import cid

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/t31-02-triangles'
PRIV = (2, 3, 4, 5, 6, 7)
PAIRS = ((2, 3), (4, 5), (6, 7))
CORE = [(1, 2, 3, 4, 5), (1, 4, 5, 6, 7), (1, 2, 3, 6, 7)]


def ren(recs, sig):
    """sig: dict private -> signed private."""
    out = []
    for c in recs:
        d = [l if abs(l) == 1 else (sig[abs(l)] if l > 0 else -sig[abs(l)]) for l in c]
        out.append(tuple(sorted(d, key=lambda l: (abs(l), l))))
    return tuple(sorted(set(out)))


SIGS = [dict((p, s * q) for p, q, s in zip(PRIV, perm, sg))
        for perm in itertools.permutations(PRIV) for sg in itertools.product((1, -1), repeat=6)]


def canon(recs):
    return min(ren(recs, s) for s in SIGS)


AUTS = None


def same_type(r1, r2):
    """Both record sets carry exactly the nonunits CORE, so a signed renaming between them is a CORE automorphism."""
    global AUTS
    if AUTS is None:
        AUTS = [s for s in SIGS if ren(CORE, s) == tuple(sorted(CORE))]
    t2 = tuple(sorted(set(r2)))
    return any(ren(r1, a) == ren(t2, {p: p for p in PRIV}) for a in AUTS)


def typ(mark, beta):
    return list(CORE) + [(beta,)] + [((-p,) if p in mark else (p,)) for p in PRIV]


def marks(level):
    out = []
    for prs in itertools.combinations(PAIRS, level):
        for pick in itertools.product((0, 1), repeat=level):
            out.append(frozenset(pr[i] for pr, i in zip(prs, pick)))
    return out


def types_section():
    auts = [s for s in SIGS if ren(CORE, s) == tuple(sorted(CORE))]
    res, ok = {}, len(auts) == 48
    for beta in (1, -1):
        cls = {}
        for lv in (0, 1, 2):
            cls[lv] = {canon(typ(m, beta)) for m in marks(lv)}
        ok &= all(len(cls[lv]) == 1 for lv in cls) and len(set().union(*cls.values())) == 3
        res[f'beta{beta}'] = {str(lv): len(cls[lv]) for lv in cls}
    orbits = []
    for lv in (0, 1, 2):
        seen = set()
        for m in sorted(marks(lv), key=sorted):
            if m not in seen:
                orb = {frozenset(s[p] for p in m) for s in auts}
                seen |= orb
                orbits.append(len(orb))
    res['automorphisms'] = len(auts)
    res['orbit_sizes'] = orbits
    ok &= sorted(orbits) == [1, 6, 12]
    return ok, res


def orient(mark):
    """Source with units positive: rename every marked position to its negation."""
    sig = {p: (-p if p in mark else p) for p in PRIV}
    return [r for r in ren(CORE, sig)]


def P_of(core):
    return frozenset(p for p in PRIV if all(l > 0 for c in core for l in c if abs(l) == p))


def matchings(core, P):
    edges = [[abs(l) for l in c if abs(l) in P] for c in core]
    out = set()

    def go(i, used):
        if i == len(core):
            out.add(frozenset(used))
            return
        go(i + 1, used)
        for p in edges[i]:
            if p not in used:
                go(i + 1, used | {p})
    go(0, frozenset())
    return out


def criterion(core, F):
    P = P_of(core)
    return all(any(T <= P and not (T & M) for T in F) for M in matchings(core, P))


def propagate(clauses, lits):
    lits = set(lits)
    while True:
        ch = False
        for c in clauses:
            if any(l in lits for l in c):
                continue
            rest = [l for l in c if -l not in lits]
            if not rest:
                return False
            if len(rest) == 1:
                lits.add(rest[0])
                ch = True
        if not ch:
            return True


def successes(block, xs):
    return sum(propagate(block, [s * v for s, v in zip(a, xs)]) for a in itertools.product((1, -1), repeat=len(xs)))


def flip(recs, T):
    return [((-c[0],) if len(c) == 1 and c[0] in T else c) for c in recs]


def branch_excludes(core, beta, T):
    """The review's branch layout for a matching covering T (T within P here): T changes a success count."""
    P = P_of(core)
    nus = list(core)
    M = {}
    todo = set(T)
    for i, c in enumerate(nus):
        for l in c:
            if abs(l) in todo:
                M[i] = abs(l)
                todo.discard(abs(l))
                break
    if todo:
        return False
    assigned = {i: [] for i in range(len(nus))}
    for p in PRIV:
        if p not in P:
            assigned[min(i for i, c in enumerate(nus) if -p in c)].append(p)
    nodes = []
    for i, c in enumerate(nus):
        blk = [c]
        nodes.append(list(blk))
        for p in assigned[i]:
            blk = blk + [(p,)]
            nodes.append(list(blk))
        if i in M:
            blk = blk + [(M[i],)]
            nodes.append(list(blk))
    for blk in nodes:
        xs = sorted({abs(l) for c in blk for l in c})
        if successes(blk, xs) != successes(flip(blk, T), xs):
            return True
    return False


def random_layout(R, rng):
    """A strictly legal tree over record indices: list of (block indices, exposure)."""
    n = len(R)
    V = [frozenset(abs(l) for l in c) for c in R]
    full = frozenset(range(n))

    def shared(blk):
        sup = frozenset().union(*(V[i] for i in blk))
        out = frozenset().union(*(V[i] for i in full - blk)) if blk != full else frozenset()
        return sup, sup & out

    def build(blk):
        sup, sh = shared(blk)
        if len(blk) == 1:
            extra = sorted(sup - sh)
            xs = sh | {v for v in extra if rng.random() < 0.5}
            return [(blk, frozenset(xs))], frozenset(xs)
        items = sorted(blk)
        rng.shuffle(items)
        k = rng.randint(1, len(items) - 1)
        left, right = frozenset(items[:k]), frozenset(items[k:])
        nl, el = build(left)
        nr, er = build(right)
        avail = sorted((el | er) - sh)
        xs = sh | {v for v in avail if rng.random() < 0.5}
        return nl + nr + [(blk, frozenset(xs))], frozenset(xs)

    return build(full)[0]


def layout_ok(R, F, lay):
    for T in F:
        RT = flip(R, T)
        if all(cid(tab([R[i] for i in blk], sorted(xs)), sorted(xs)) ==
               cid(tab([RT[i] for i in blk], sorted(xs)), sorted(xs)) for blk, xs in lay):
            return True
    return False


def steps_section(layouts):
    res, ok = {}, True
    rng = random.Random(31)
    for beta in (1, -1):
        target = {lv: typ(marks(lv)[0], beta) for lv in (0, 1, 2)}
        for src, dst in ((0, 1), (1, 2)):
            mark = marks(src)[0]
            core = orient(mark)
            R = sorted(set(core + [(beta,)] + [(p,) for p in PRIV]))
            # all alignments: every T whose reversal of the oriented source is the target type
            F = []
            for k in range(1, 7):
                for T in itertools.combinations(PRIV, k):
                    RT = flip(R, set(T))
                    # undo the orientation to compare with the marked target
                    sig = {p: (-p if p in mark else p) for p in PRIV}
                    if same_type(list(ren(RT, sig)), target[dst]):
                        F.append(frozenset(T))
            fam = criterion(core, F)
            singles = [criterion(core, [T]) for T in F]
            excl = [branch_excludes(core, beta, T) for T in F]
            good = sum(layout_ok(R, F, random_layout(R, rng)) for _ in range(layouts))
            res[f'beta{beta}_{src}to{dst}'] = dict(family=sorted(sorted(T) for T in F), P=sorted(P_of(core)),
                                                   family_transfers=fam, single_transfers=sum(singles),
                                                   singles_excluded_by_branch_layout=sum(excl),
                                                   random_strict_layouts=layouts, layouts_with_a_member=good)
            ok &= fam and not any(singles) and all(excl) and good == layouts
            # 0 -> 1: the six single reversals; 1 -> 2: the four untouched-pair reversals plus eight alignments that also
            # move the negative unit inside its pair (reverse it back and reverse its partner and one more position)
            ok &= sum(len(T) == 1 for T in F) == (6 if src == 0 else 4) and len(F) == (6 if src == 0 else 12)
    return ok, res


def older_rule():
    """Dawn shared-column rule: a group with identical occurrences and constant signs lowers only if t < |group|."""
    out = {}
    for lv in (0, 1, 2):
        core = orient(marks(lv)[0])
        key = {}
        for p in PRIV:
            occ = tuple((i, next(1 if l > 0 else -1 for l in c if abs(l) == p))
                        for i, c in enumerate(core) if any(abs(l) == p for l in c))
            key.setdefault(occ, []).append(p)
        lower = [sorted(g) for occ, g in key.items() if len(occ) < len(g)]
        once = [p for p in PRIV if sum(1 for c in core if any(abs(l) == p for l in c)) == 1]
        out[str(lv)] = dict(groups=sorted(sorted(g) for g in key.values()), lowerable=lower, single_occurrence=once)
    ok = all(not v['lowerable'] and not v['single_occurrence'] for v in out.values())
    return ok, out


def originals():
    """Copies I (positions 2..7) and J (8..13) at hub 1; pins as in the review; levels of every model per sign."""
    shiftJ = {p: p + 6 for p in PRIV}
    clauses = list(CORE) + [tuple(l if abs(l) == 1 else shiftJ[l] for l in c) for c in CORE]
    pos = list(range(2, 14))
    spec = {'F': dict(free=[2, 4], neg=[8]), 'G': dict(free=[2, 10], neg=[8])}
    res, ok = {}, True
    for name, sp in spec.items():
        for beta in (1, -1):
            types, n = set(), 0
            for bits in itertools.product((1, -1), repeat=len(sp['free'])):
                val = {p: 1 for p in pos}
                val[1] = beta
                for p in sp['neg']:
                    val[p] = -1
                for p, b in zip(sp['free'], bits):
                    val[p] = b
                if not all(any(val[abs(l)] * (1 if l > 0 else -1) > 0 for l in c) for c in clauses):
                    continue
                n += 1
                lv = []
                for off in (0, 6):
                    m = frozenset(p - off for p in pos if val[p] < 0 and 2 <= p - off <= 7)
                    ok &= m in set(marks(len(m))) if len(m) <= 2 else False
                    lv.append(len(m))
                types.add(''.join(map(str, sorted(lv))))
            res[f'{name}_beta{beta}'] = dict(assignments=n, types=sorted(types))
    ok &= all(v['assignments'] == 4 for v in res.values())
    ok &= all(v['types'] == (['01', '11', '12'] if k[0] == 'F' else ['01', '02', '11', '12']) for k, v in res.items())
    for lv in (0, 1, 2):
        for m in marks(lv):
            ok &= all(sum(1 for l in c if abs(l) > 1 and abs(l) not in m) >= 2 for c in CORE)
    return ok, res


def products():
    Fs, Gs = {'01', '11', '12'}, {'01', '02', '11', '12'}
    res, ok = {}, True
    for r in (1, 2, 3, 4):
        fib = {ch: set(itertools.product(*[(Fs if c == 'F' else Gs) for c in ch])) for ch in itertools.product('FG', repeat=r)}
        union = set().union(*fib.values())
        inter = set.intersection(*fib.values())
        inc = sum(len(v) for v in fib.values())
        ok &= len({frozenset(v) for v in fib.values()}) == 2 ** r and len(union) == 4 ** r
        ok &= len(inter) == 3 ** r and inc == 7 ** r
        ok &= all(len(v) == 3 ** (r - ch.count('G')) * 4 ** ch.count('G') for ch, v in fib.items())
        for a, b in itertools.combinations(fib, 2):
            j = sum(x == y == 'G' for x, y in zip(a, b))
            ok &= len(fib[a] & fib[b]) == 3 ** (r - j) * 4 ** j
        allG = fib[('G',) * r]
        side = len({tuple(t) for t in allG})          # per-copy level vectors (side data) on the all-G original
        ok &= side == len(allG) == 4 ** r
        res[f'r{r}'] = dict(originals=2 ** r, models_per_original=4 ** r, union=len(union), intersection=len(inter),
                            incidences=inc, all_G_types=len(allG), distinct_level_vectors=side,
                            min_q={str(sb): -(-(4 ** r) // (2 ** (sb + 1) - 1)) for sb in range(5)})
    return ok, res


def level_transfers():
    """Criterion between single-copy level types at sign +1 (all alignments)."""
    out = {}
    for a in (0, 1, 2):
        mark = marks(a)[0]
        core = orient(mark)
        R = sorted(set(core + [(1,)] + [(p,) for p in PRIV]))
        sig = {p: (-p if p in mark else p) for p in PRIV}
        for b in (0, 1, 2):
            if a == b:
                continue
            tgt = typ(marks(b)[0], 1)
            F = [frozenset(T) for k in range(1, 7) for T in itertools.combinations(PRIV, k)
                 if same_type(list(ren(flip(R, set(T)), sig)), tgt)]
            out[f'{a}to{b}'] = bool(F) and criterion(core, F)
    ok = out == {'0to1': True, '0to2': True, '1to2': True, '1to0': False, '2to0': False, '2to1': False}
    return ok, out


def main():
    ok1, ty = types_section()
    print('types', ty, flush=True)
    ok2, st = steps_section(200)
    print('steps', st, flush=True)
    ok3, old = older_rule()
    ok4, orig = originals()
    ok5, prod = products()
    ok6, lt = level_transfers()
    data = dict(types=ty, steps=st, older_rule=old, originals=orig, products=prod, level_transfers=lt,
                side_data_bits_per_copy=2)
    print(json.dumps(dict(older_rule=old, originals=orig, level_transfers=lt), sort_keys=True), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'triangles.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    flags = [ok1, ok2, ok3, ok4, ok5, ok6]
    print('all checks as stated' if all(flags) else f'a check differs {flags}', flush=True)
    return 0 if all(flags) else 1


if __name__ == '__main__':
    sys.exit(main())
