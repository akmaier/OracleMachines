"""N29-01: is equality of completed families necessary for all-context equivalence at (L, D) = (1, 2)?

Starts from the six M29-06 behaviour classes holding several completion families (x1 = 1 forms A, C, E; the other
three are their x1-flips, and flipping x1 in fragment and context together is a global signed renaming).

  * contexts with ternary clauses: every context original made of the positive units on two fresh variables x3, x4
    and one or two clauses of width 2 or 3 over {x1, x3, x4} satisfied by the all-true assignment and using x3, x4.
    Glued with a class representative of the x1 = 1 classes, the completed record is the representative plus these
    units and clauses (unique glued model). First split per class, and the number of splitting contexts;
  * two named one-clause contexts, (x1 | x3 | x4) and (-x1 | x3 | x4) with the units (x3), (x4), split class A into
    its three families (spectra {1}, {2}, {2} and {1}, {1}, {2});
  * independent proofs for those six glued records: an explicit tree with one table per arity (upper), or a
    backtracking search over every binary tree on the records and every permitted exposure finding none (lower);
    both cross-checked against the K28-03 exact search used by the glue spectra;
  * new lower bound on the behaviour classes of the 68 originals: the 68 census contexts plus the two named contexts
    and their x1-flips.

Writes experiments/results/n29-01-families/families.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_k28_01_single import cls
from experiments.claude_l28_05_glue import b, spectrum, fragments, models, completed

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'experiments/results/n29-01-families'
SHARP = ROOT / 'experiments/results/m29-06-sharp/sharp.json'
CLS = {'A': {'none': [(1,), (-2,)], 'interface': [(1,), (-2,), (1, 2)], 'private': [(1,), (-2,), (-1, -2)]},
       'E': {'both': [(1,), (-2,), (1, -2)], 'both+private': [(1,), (-2,), (1, -2), (-1, -2)]},
       'C': {'both+interface': [(1,), (-2,), (1, -2), (1, 2)], 'interface+private': [(1,), (-2,), (1, 2), (-1, -2)],
             'all three': [(1,), (-2,), (1, -2), (1, 2), (-1, -2)]}}
NAMED = {'G1': [(1, 3, 4)], 'G2': [(-1, 3, 4)]}
UNITS = [(3,), (4,)]


def key(F):
    return tuple(sorted(tuple(sorted(c, key=abs)) for c in F))


def orbit(rows):
    return min(key([tuple(x if abs(x) == 1 else s * x for x in c) for c in rows]) for s in (-1, 1))


def family(F):
    return frozenset((a[1], orbit(completed(F, a))) for a in models(F))


def flip(F):
    return [tuple(-l if abs(l) == 1 else l for l in c) for c in F]


def trees(items):
    if len(items) == 1:
        yield items[0]
        return
    first, rest = items[0], items[1:]
    for k in range(len(rest)):
        for left in itertools.combinations(rest, k):
            right = tuple(x for x in rest if x not in left)
            for a in trees((first,) + left):
                for c in trees(right):
                    yield (a, c)


def leaves(t):
    return [t] if isinstance(t[0], int) else leaves(t[0]) + leaves(t[1])


def nodes(t):
    return [t] if isinstance(t[0], int) else nodes(t[0]) + nodes(t[1]) + [t]


def one_table(R):
    """(tree, [(records, exposure, class)], trees searched) with one class per arity, or (None, None, all trees)."""
    R = tuple(sorted(set(map(tuple, R))))
    var = lambda rs: {abs(l) for c in rs for l in c}
    count = 0
    for t in trees(R):
        count += 1
        opts = []
        for N in nodes(t):
            ins = leaves(N)
            sup, sh = var(ins), var(ins) & var([c for c in R if c not in ins])
            extra = sorted(sup - sh)
            opts.append([(ins, sorted(sh | set(a)), cls(ins, sh | set(a)))
                         for k in range(len(extra) + 1) for a in itertools.combinations(extra, k)])
        opts.sort(key=len)

        def go(i, used, pick):
            if i == len(opts):
                return pick
            for ins, E, c in opts[i]:
                if used.get(c[0], c) == c:
                    r = go(i + 1, {**used, c[0]: c}, pick + [(ins, E, c)])
                    if r:
                        return r
            return None
        r = go(0, {}, [])
        if r:
            return t, r, count
    return None, None, count


def contexts():
    lits = [tuple(s * v for s, v in zip(sg, S)) for w in (2, 3) for S in itertools.combinations((1, 3, 4), w)
            for sg in itertools.product((1, -1), repeat=w) if 1 in sg]
    return [list(G) for k in (1, 2) for G in itertools.combinations(lits, k) if {3, 4} <= {abs(l) for c in G for l in c}]


def main():
    sharp = json.loads(SHARP.read_text())
    reps = [[tuple(c) for c in r] for cl in sharp['multi_family_classes'] for r in cl['representatives']]
    fams = {family(F) for F in reps}
    ours = [F for d in CLS.values() for F in d.values()]
    covered = all(family(F) in fams for F in ours) and all(family(flip(F)) in fams for F in ours)

    search = {}
    for name, d in CLS.items():
        hits = [dict(context=G, b={f: b(R + UNITS + G) for f, R in d.items()}) for G in contexts()]
        hits = [h for h in hits if len(set(h['b'].values())) > 1]
        search[name] = dict(contexts=len(contexts()), splitting=len(hits), first=hits[0] if hits else None)

    named, proofs_ok = {}, True
    for g, G in NAMED.items():
        row = {}
        for f, R in CLS['A'].items():
            rec = sorted(set(R + UNITS + G))
            t, pick, n = one_table(rec)
            exact = b(rec)
            proofs_ok &= exact == (1 if t else 2)
            sp = spectrum(R + UNITS + G)
            proofs_ok &= list(sp) == [exact] and spectrum(flip(R + UNITS + G)) == sp
            row[f] = dict(record=rec, spectrum=list(sp), trees_searched=n,
                          upper_tree=None if t is None else dict(
                              shape=str(t), nodes=[dict(records=ins, exposed=E, arity=c[0]) for ins, E, c in pick]))
        named[g] = row
    three_way = sorted({tuple(named[g][f]['spectrum'][0] for g in NAMED) for f in CLS['A']})

    A, C = fragments(2), fragments(3)
    extra = [UNITS + G for G in NAMED.values()] + [flip(UNITS + G) for G in NAMED.values()]
    old = {key(F): tuple(spectrum(F + H) for H in C) for F in A}
    new = {key(F): old[key(F)] + tuple(spectrum(F + H) for H in extra) for F in A}
    out = dict(families_from_m29_06=len(fams), classes_covered=covered, search=search, named=named,
               class_A_signatures=three_way, behaviour_classes_census=len(set(old.values())),
               behaviour_classes_with_named=len(set(new.values())),
               completion_families=len({family(F) for F in A}))
    print(json.dumps(dict(search=search, signatures=three_way, classes=out['behaviour_classes_with_named'])), flush=True)
    ok = covered and proofs_ok and len(three_way) == 3 and search['A']['splitting'] > 0
    ok &= search['C']['splitting'] == 0 and search['E']['splitting'] == 0
    ok &= out['behaviour_classes_census'] == 16 and out['behaviour_classes_with_named'] == 20
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'families.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
