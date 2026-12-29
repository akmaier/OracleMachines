"""Fixed, supplied completion records for the December 29 noon classification.

Run with python3 -B -m experiments.results.cnf-opus-dec29-noon-review.separator
from the repository root. No search for models or refutations.
"""
from collections import Counter
from importlib import import_module
from itertools import combinations, product
import json
from pathlib import Path

morning = import_module("experiments.results.cnf-opus-dec29-morning-review.contexts")

# Positions 1..5 are units. Positions 6..10 are these context records.
# Last two positions are I (11) and either B or P (12).
K = [(3, 5), (3, 4), (1, -4), (1, -5), (1, 3, 4, 5)]


def records(extra):
    rows = [(v,) for v in range(1, 6)] + K + [morning.letters[k] for k in ("I", extra)]
    assert len(set(rows)) == 12 and all(max(c) > 0 for c in rows)
    return rows


def lower(rows):
    """Necessary local condition using only the number of good total inputs.

    States store (arity, count) pairs for 3 and 5. Arity zero is constant,
    and at arities 1, 2 and 4 singleton leaves fix the required count.
    Every position has its unit in the data, shared with a nonunit.
    """
    assert {len(c) for c in rows} == {1, 2, 4}
    assert morning.support(rows[5:]) == set(range(1, 6))
    mandatory = {0: 1, 1: 1, 2: 3, 4: 15}
    whole = (1 << len(rows)) - 1
    subsets = [[c for j, c in enumerate(rows) if mask >> j & 1] for mask in range(whole+1)]
    supports = list(map(morning.support, subsets))
    states = [set() for _ in subsets]
    splits = []
    for mask, part in enumerate(subsets):
        if not part:
            continue
        if len(part) == 1:
            states[mask].add(frozenset())
            continue
        sup = supports[mask]
        shared = sup & supports[whole ^ mask]
        count = sum(all(set(z).intersection(c) for c in part)
                    for z in product(*[(x, -x) for x in sorted(sup)]))
        choices = []
        for k in range(len(shared), len(sup)+1):
            if k not in mandatory:
                choices.append(frozenset([(k, count)]))
            elif mandatory[k] == count:
                choices.append(frozenset())
        if not choices:
            continue
        # The child with the largest record index is on the left.
        left = (mask-1) & mask
        while left > (mask ^ left):
            right = mask ^ left
            for x, y in product(states[left], states[right]):
                if mask == whole:
                    splits.append((left, sorted(x), sorted(y)))
                for choice in choices:
                    labels = x | y | choice
                    if len(labels) == len(dict(labels)):
                        states[mask].add(labels)
            left = (left-1) & mask
    assert not states[whole]
    assert len({s[0] for s in splits}) == len(splits) == 16
    assert all(dict(x)[3] == dict(y)[3] == 3 for _, x, y in splits)
    pairs = Counter(tuple(sorted((dict(x)[5], dict(y)[5]))) for _, x, y in splits)
    assert pairs == {(3, 5): 8, (3, 6): 8}
    stats = dict(subsets=whole, viable=sum(map(bool, states)), root_states=len(states[whole]))
    assert stats == morning.signature_check(rows, False)
    return dict(**stats, root_splits=sorted(splits))


def upper(rows):
    """Explicit strict witness for IP. Leaf numbers index the supplied records."""
    left = ((1, 6, "135"), (4, 11, "124"), "12345")
    left = ((left, 9, "12345"), 8, "12345")
    right = ((5, 7, "345"), (3, 12, "123"), "12345")
    right = (right, 10, "12345")
    return verify_tree(rows, ((left, right, "2"), 2, ""))


def verify_tree(rows, tree, omit=None):
    required = {r for i, r in enumerate(rows, 1) if i != omit}
    refs, checks = {}, []

    def visit(t):
        if isinstance(t, int):
            inside = {rows[t-1]}
            exposed = morning.support(inside)
        else:
            a, x = visit(t[0])
            b, y = visit(t[1])
            assert not a & b
            inside = a | b
            exposed = frozenset(map(int, t[2]))
            assert exposed <= x | y
        assert (morning.support(inside) & morning.support(required-inside)
                <= exposed <= morning.support(inside))
        xs = sorted(exposed)
        table = morning.tab(sorted(inside), xs)
        first = refs.setdefault(len(xs), (xs, table))
        image = morning.transport(first, xs, table)
        assert len(table) == 3**len(xs)
        checks.append(dict(exposed=xs, image=image, inputs=len(table)))
        return inside, exposed

    assert visit(tree) == (required, frozenset())
    assert len(checks) == 2*len(required)-1
    return dict(tree=tree, postorder=checks, partial_inputs=sum(c["inputs"] for c in checks))


def deletions(bi, ip):
    """Check all single nonunit deletions. Swapping 4 and 5 pairs two of them."""
    def swap(c):
        return tuple(sorted(({4: 5, 5: 4, -4: -5, -5: -4}.get(v, v) for v in c), key=abs))

    for rows in (bi, ip):
        assert {swap(c) for c in rows} == set(rows)
        assert swap(rows[5]) == rows[6] and swap(rows[7]) == rows[8]
    no6 = [morning.signature_check(rows[:5]+rows[6:], False) for rows in (bi, ip)]
    assert all(x["root_states"] == 0 for x in no6)

    # Without (1,-4), BI and IP have different one-table trees.
    left = ((2, 9, "125"), 12, "125")
    pair = ((5, 7, "345"), (4, 11, "124"), "12345")
    right = (3, (6, (10, pair, "12345"), "12345"), "125")
    tree_bi = (1, (left, right, "1"), "")
    left = (9, ((1, 6, "135"), (4, 11, "124"), "12345"), "12345")
    right = (10, ((5, 7, "345"), (3, 12, "123"), "12345"), "12345")
    tree_ip = (2, (left, right, "2"), "")
    no8 = [verify_tree(bi, tree_bi, 8), verify_tree(ip, tree_ip, 8)]

    # Without the width-four record, both can use the same schedule.
    no10 = []
    for rows, first, last in [(bi, 12, 11), (ip, 11, 12)]:
        left = (2, (3, 9, "135"), "1235")
        right = (4, (5, first, "125"), "1245")
        tree = (left, right, "12345")
        for j in (8, 7, 6, 1):
            tree = (j, tree, "12345")
        no10.append(verify_tree(rows, (tree, last, ""), 10))
    return dict(omit_6_or_7=no6, omit_8_or_9=no8, omit_10=no10)


def coverage():
    """Replay the morning observations, then close the last local tie."""
    prior = json.loads(Path(morning.__file__).with_name("counts.json").read_text())
    tests = {}
    for key, cases in prior["details"].items():
        tests[key] = {}
        for name, result in cases.items():
            pair = result["counts"]
            for i, mode in enumerate(("local", "strict")):
                stats = morning.signature_check(morning.records(key, name), bool(i))
                assert result[mode] == stats and bool(stats["root_states"]) == (pair[i] == 1)
            if 1 in pair:
                morning.verify(key, name, morning.one_tree(key, name), pair[1] == 1)
            tests[key][name] = pair
    baseline = morning.declared_check(tests)
    assert baseline["bounds"]["local"]["unresolved_fibres"] == [(("BI",), ("IP",))]
    tests["K"] = {"BI": (2, 2), "IP": (1, 1)}
    declared = list(morning.all_declared())
    families = set(declared) - {frozenset()}
    earlier = {morning.family(f) for f in morning.fragments(2)}
    fibres = sorted({morning.fibre(f, sign) for f in families for sign in (-1, 1)})
    assert len(fibres) == 11 and len(earlier) == 26 and len(families) == 28
    profiles = baseline["pinned"]
    witnesses = {}
    for i, mode in enumerate(("local", "strict")):
        columns = {test: {name: pair[j][i] for name, pair in profiles.items()}
                   for j, test in enumerate(("X", "Z"))}
        columns.update({k: {name: p[i] for name, p in t.items()} for k, t in tests.items()})
        pairs = []
        for x, y in combinations(fibres, 2):
            for key, col in columns.items():
                if not set(x+y) <= col.keys():
                    continue
                a, b = (sorted({col[v] for v in f}) for f in (x, y))
                if a != b:
                    pairs.append((x, y, key, a, b))
                    break
            else:
                raise AssertionError((mode, x, y))
        assert len(pairs) == 55
        witnesses[mode] = pairs
    return dict(fibre_pair_tests=witnesses, declared=len(declared),
                satisfiable=sum(map(bool, declared)), classes=len(families), earlier=len(earlier))


def fibre_census(n):
    """Enumerate families of already completed records at a fixed true boundary."""
    # With one model marked all true, exactly these nonunits can occur.
    cs = [c for c in product((-1, 0, 1), repeat=n) if 1 in c and c.count(0) <= n-2]
    all_free = (1 << (n-1))-1
    assert n in (1, 2, 3)
    idx = {c: 1 << j for j, c in enumerate(cs)}
    def images(flip, swap):
        for c in cs:
            t = tuple(-s if i and flip >> (i-1) & 1 else s for i, s in enumerate(c))
            if swap:
                t = (t[0],) + t[:0:-1]
            yield idx.get(t, -1)

    def transfer(bits):
        translated = [0]
        for b in bits:
            translated += [x | b for x in translated]
        return translated

    orbits = []
    # A missing image is -1. Bitwise OR then discards every containing subset.
    for flip in range(all_free+1):
        a, b = (transfer(images(flip, swap)) for swap in (False, True))
        orbits.append([min(x,y) for x,y in zip(a, b)])
    families = set()
    for vals in zip(*orbits):
        assert vals[0] >= 0
        # A subset of the supplied private units stays compulsory in the original.
        for units in range(all_free+1):
            families.add(tuple(sorted({v for d, v in enumerate(vals) if v >= 0 and not (d & units)})))
    sizes = Counter(map(len, families))
    assert sizes[1] == len(set(orbits[0]))
    assert sizes[1] == (len(orbits[0]) + sum(i == j for i, j in enumerate(transfer(images(0, True)))))//2
    if n == 3:
        assert sizes == {1: 33280, 2: 4483, 3: 348, 4: 18}
        assert direct_multiples(idx) == {x for x in families if len(x) > 1}
    return dict(variables=n, eligible=len(cs), completions=len(orbits[0]), singleton_types=sizes[1],
                nonempty_fibres=len(families), by_size=dict(sorted(sizes.items())))


def direct_multiples(idx):
    """Second census using pairs of supplied distinct assignments.

    In a normalized presentation one member is all true. Every multiple
    fibre has a second model, so only common nonunits need be considered.
    """
    true = (1, 1, 1)
    assignments = [(1, x, y) for x, y in product((-1, 1), repeat=2)]
    out = set()

    def flip(c, model):
        return tuple(x*y for x, y in zip(c, model))

    for other in assignments[:-1]:
        eligible = [c for c in idx if 1 in flip(c, other)]
        for size in range(len(eligible)+1):
            for rows in combinations(eligible, size):
                types = {}
                for model in assignments:
                    norm = [flip(c, model) for c in rows]
                    if any(1 not in c for c in norm):
                        continue
                    types[model] = min(sum(idx[c] for c in norm),
                                       sum(idx[(x, z, y)] for x, y, z in norm))
                assert true in types and other in types
                # With two distinct models at most one private unit is compulsory.
                for j in [0] + [k for k in (1, 2) if other[k] == 1]:
                    fibre = {v for model, v in types.items() if model[j] == 1}
                    if len(fibre) > 1:
                        out.add(tuple(sorted(fibre)))
    return out


if __name__ == "__main__":
    bi, ip = records("B"), records("P")
    obstruction = lower(bi)
    certificate = upper(ip)
    result = dict(BI=dict(rows=bi, lower=obstruction), IP=dict(rows=ip, upper=certificate),
                  coverage=coverage(), deletions=deletions(bi, ip),
                  census=[fibre_census(n) for n in (1, 2, 3)])
    print(json.dumps(result, indent=2, sort_keys=True))
