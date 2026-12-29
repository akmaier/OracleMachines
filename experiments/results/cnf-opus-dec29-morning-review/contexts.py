"""Replay fixed completed models for the December 29 morning review.

All new contexts have their positive units and a specified all-true model.
The lower certificate uses only two necessary invariants per interface.
The upper certificates compare whole propagation tables on partial inputs.
"""
from functools import lru_cache
from importlib import import_module
from itertools import combinations, permutations, product
import json

from experiments.claude_g27_01_types import UP, relabel
from experiments.claude_k28_01_single import tab
from experiments.claude_l28_05_glue import b, completed, fragments, models
from experiments.claude_m29_06_sharp import describe, family, orbit

strict_one = import_module("experiments.results.cnf-opus-dec28-context-review.context").strict_one

# 1 is the named boundary, 2 private to a fragment. 3-6 belong to the context.
letters = {"I": (1, -2), "P": (-1, 2), "B": (1, 2)}
contexts = {
    "A": [(1, 3, 4)],
    "M": [(-1, 3, 4)],
    "Q": [(1, 3, 4, 5, 6)],
    "S": [(1, 3, 4, 5), (1, -6)],
    "R": [(1, -3, -4, -5), (-1, 6)],
}


def support(rows):
    return frozenset(abs(x) for c in rows for x in c)


def records(context, name):
    extra = contexts[context]
    variables = support(extra) | ({2} if name != "single" else set())
    clauses = [] if name in ("single", "unit") else [letters[k] for k in name]
    rows = [(x,) for x in sorted(variables)] + clauses + extra
    assert len(set(rows)) == len(rows) and all(max(c) > 0 for c in rows)
    return rows


def signature_check(rows, strict):
    """Necessary condition for b=1. Enumerate subsets, binary splits and legal exposures."""
    all_vars = sorted(support(rows))
    probes = [set(a) for a in product(*[(x, -x) for x in all_vars])]
    good = [{i for i, a in enumerate(probes) if a.intersection(c)} for c in rows]
    whole = (1 << len(rows)) - 1
    # A nonunit singleton must expose every position, and at least one unit
    # singleton must be visible. These signatures are unavoidable.
    mandatory = {len(c): ((1 << len(c))-1, int(len(c) == 1)) for c in rows}
    states = {0: set()}
    supports = [support([c for i, c in enumerate(rows) if mask >> i & 1])
                for mask in range(whole + 1)]
    for mask in range(1, whole+1):
        ids = [i for i in range(len(rows)) if mask >> i & 1]
        sup = supports[mask]
        forced = len(UP([list(rows[i]) for i in ids]).closure([]))
        hits = len(set.intersection(*(good[i] for i in ids))) >> (len(all_vars)-len(sup))
        shared = sup & supports[mask ^ whole]
        options = []
        for k in range(len(shared), len(sup)+1):
            sig = (hits, forced-len(sup)+k)
            if mandatory.get(k, sig) != sig:
                continue
            for extra in combinations(sorted(sup-shared), k-len(shared)):
                options.append((shared.union(extra), (k, sig)))
        out = set()
        states[mask] = out
        if not options:
            continue
        def extend(available, labels):
            for exposed, item in options:
                if strict and not exposed <= available:
                    continue
                new = labels | {item}
                if len(new) == len(dict(new)):
                    out.add((exposed if strict else frozenset(), new))
        if len(ids) == 1:
            extend(sup, frozenset())
        left = (mask-1) & mask
        while left:
            right = mask ^ left
            if left < right:
                for x, u in states[left]:
                    for y, v in states[right]:
                        if len(u | v) == len(dict(u | v)):
                            extend(x | y, u | v)
            left = (left-1) & mask
    return dict(subsets=whole, viable=sum(bool(v) for v in states.values()),
                root_states=len(states[whole]))


def join(a, b, exposure=""):
    return (a, b, exposure)


def one_tree(context, name):
    # Integers are unit leaves. T and U denote the context clauses in order.
    if context == "A" or (context == "M" and name == "unit"):
        return join(join(join(1, 2, "12"), join(3, 4, "34"), "1234"), "T")
    if context == "M":
        p = join(join(2, "I", "1"), 1, "1")
        return join(join(join(p, "T", "34"), 3, "1234"), 4)
    if context == "Q":
        a, c = name
        left = join(join(a, 4, "124"), 3, "1234")
        right = join(join(c, 6, "126"), 5, "1256")
        pair = join(join(left, right, "123456"), "T", "123456")
        first, last = (2, 1) if name == "BI" else (1, 2)
        return join(join(pair, first, str(last)), last)
    if (context, name) == ("S", "I"):
        p = join(join(join(6, "U", "1"), 5, "156"), 4, "145")
        p = join(join(p, 3, "13456"), "T", "13456")
        return join(join(join(p, 2, "12456"), 1, "12456"), "I")
    if context == "S":
        p = join(join(4, "U", "146"), join(5, "P", "125"), "12456")
        p = join(join(p, 3, "123456"), "T", "123456")
        return join(join(join(p, 2, "156"), 6, "1"), 1)
    if context == "R" and name == "BI":
        p = join(join(3, "U", "136"), join(4, "B", "124"), "12346")
        p = join(join(join(p, "T", "123456"), 2, "12456"), 6, "125")
        return join(join(p, join(5, "I", "125"), "1"), 1)
    assert (context, name) == ("R", "IP")
    p = join(join(join("T", 5, "134"), 4, "13"), 3, "1")
    p = join(join(p, 2, "12345"), "I", "12345")
    p = join(join(join(p, "U", "12456"), 6, "12456"), 1, "12456")
    return join(p, "P")


def transport(ref, xs, table):
    """Find one signed bijection to the first actual table at this arity."""
    target, expected = ref
    if xs == target and table == expected:
        return xs
    for perm in permutations(target):
        for signs in product((1, -1), repeat=len(xs)):
            sigma = {x: s*y for x, s, y in zip(xs, signs, perm)}
            sigma.update({-x: -sigma[x] for x in xs})
            if relabel(table, xs, sigma)[0] == expected:
                return [sigma[x] for x in xs]
    raise AssertionError(("different tables", target, xs))


def verify(context, name, tree, strict):
    allrows = set(records(context, name))
    lookup = dict(letters, **dict(zip("TU", contexts[context])))
    refs, checked = {}, []
    def visit(t):
        if isinstance(t, tuple):
            left, right, interface = t
            a, x = visit(left)
            b, y = visit(right)
            assert not a & b
            rows = a | b
            exposed = frozenset(map(int, interface))
            returned = exposed - (x | y)
        else:
            rows = {(t,)} if isinstance(t, int) else {lookup[t]}
            exposed = support(rows)
            returned = frozenset()
        assert rows <= allrows
        assert support(rows) & support(allrows-rows) <= exposed <= support(rows)
        assert not strict or not returned
        xs = sorted(exposed)
        table = tab(sorted(rows), xs)
        ref = refs.setdefault(len(xs), (xs, table))
        image = transport(ref, xs, table)
        checked.append(dict(exposed=xs, reintroduced=sorted(returned), image=image,
                            inputs=len(table)))
        return rows, exposed
    assert visit(tree) == (allrows, frozenset())
    assert len(checked) == 2*len(allrows)-1
    return dict(tree=tree, postorder=checked, partial_inputs=sum(c["inputs"] for c in checked))


@lru_cache(None)
def original_counts(rows):
    local = b(rows)
    strict = 1 if strict_one(rows) else 2
    assert local <= strict
    return local, strict


def identify(f):
    if len(f) != 1:
        return None
    sign, rows = next(iter(f))
    lut = {"both": "B", "interface": "I", "private": "P"}
    name = "".join(sorted(lut[s] for s in describe(rows)))
    return (sign, name or ("single" if len(rows) == 1 else "unit"))


def baseline():
    fs, cs = fragments(2), fragments(3)
    assert len(fs) == len(cs) == 68
    groups = [{}, {}]
    for f in fs:
        signatures = [[], []]
        for c in cs:
            values = [original_counts(tuple(completed(f+c, a))) for a in models(f+c)]
            for i in range(2):
                signatures[i].append(tuple(sorted({v[i] for v in values})))
        for i in range(2):
            groups[i].setdefault(tuple(signatures[i]), set()).add(family(f))
    result = {}
    for mode, g in zip(("local", "strict"), groups):
        assert len(g) == 16 and len(set.union(*g.values())) == sum(map(len, g.values())) == 26
        ties = [sorted(identify(f) for f in vs) for vs in g.values() if len(vs)>1]
        assert all(len({sign for sign, k in t}) == 1 for t in ties)
        result[mode] = sorted(ties)
    return result

def all_declared():
    # Allow either variable to be unused. Generate all normalized subsets of
    # the two or eight possible nonempty clauses. Supply every assignment.
    for size in (1, 2):
        vs = range(1, size+1)
        universe = [tuple(s*v for v, s in zip(vs, signs) if s)
                    for signs in product((-1, 0, 1), repeat=size) if any(signs)]
        for mask in range(1 << len(universe)):
            rows = [c for i, c in enumerate(universe) if mask >> i & 1]
            yield frozenset((vals[0], orbit(completed(rows, dict(zip(vs, vals)))))
                            for vals in product((1, -1), repeat=size)
                            if all(any(vals[abs(x)-1]*x > 0 for x in c) for c in rows))


def fibre(f, sign):
    # describe() uses satisfaction by the given units, invariant under either flip.
    return tuple(sorted(identify({(v, rows)})[1] for v, rows in f if v == sign))


def pinned_baseline():
    profiles = {}
    for name in ("single", "unit", "I", "P", "B", "BP", "BI", "IP", "BIP"):
        rows = [(1,)] if name == "single" else [(1,), (2,)]
        if name not in ("single", "unit"):
            rows.extend(letters[c] for c in name)
        profiles[name] = [original_counts(tuple(sorted(rows+ctx)))
                          for ctx in ([], [(3,), (1, 3)])]
    return profiles


def declared_check(tests):
    census = {family(f) for f in fragments(2)}
    all_rows = list(all_declared())
    families = set(all_rows) - {frozenset()}
    assert len(all_rows) == 260 and sum(bool(f) for f in all_rows) == 98
    assert len(census) == 26 and census < families and len(families) == 28
    fibres = {fibre(f, v) for f in families for v in (-1, 1)}
    profiles = pinned_baseline()
    assert fibres == {(), ("B", "I")} | {(k,) for k in profiles}
    result = {}
    for i, mode in enumerate(("local", "strict")):
        def separated(x, y):
            if not x or not y:
                return bool(x or y)
            for column in range(2):
                if {profiles[n][column][i] for n in x} != {profiles[n][column][i] for n in y}:
                    return True
            return any(all(n in t for n in x+y)
                       and {t[n][i] for n in x} != {t[n][i] for n in y}
                       for t in tests.values())
        ties = [(x, y) for x, y in combinations(sorted(fibres), 2) if not separated(x, y)]
        assert ties == ([] if i else [(("BI",), ("IP",))])
        def key(f):
            return tuple(("BI",) if not i and fibre(f, v) == ("IP",) else fibre(f, v)
                         for v in (-1, 1))
        assert len({key(f) for f in families}) == (28 if i else 26)
        assert len({key(f) for f in census}) == (26 if i else 24)
        result[mode] = dict(lower=len({key(f) for f in families}), upper=len(families),
                            unresolved_fibres=ties)
    return dict(pinned=profiles, bounds=result, normalized=len(all_rows),
                satisfiable=sum(bool(f) for f in all_rows), families=len(families),
                fibres=sorted(fibres))


def main():
    ties = baseline()
    # Values 1 require the exact positive certificates, values 2 the signature obstruction.
    tests = {
        "A": {"single": (2, 2), "unit": (1, 1), "I": (2, 2), "P": (2, 2)},
        "M": {"unit": (1, 1), "I": (1, 2), "P": (2, 2)},
        "Q": {"B": (2, 2), "BP": (1, 1), "BI": (1, 1), "IP": (1, 1), "BIP": (2, 2)},
        "S": {"I": (1, 2), "P": (1, 1)},
        "R": {"BI": (1, 1), "IP": (1, 2)}
    }
    details = {}
    for context, cases in tests.items():
        details[context] = {}
        for name, pair in cases.items():
            entry = {"counts": pair}
            for strict, (mode, count) in enumerate(zip(("local", "strict"), pair)):
                stats = signature_check(records(context, name), strict)
                assert bool(stats['root_states']) == (count == 1), (context, name, mode, stats)
                entry[mode] = stats
            if 1 in pair:
                entry["certificate"] = verify(context, name, one_tree(context, name), pair[1] == 1)
            details[context][name] = entry
    bounds = {}
    for i, mode in enumerate(("local", "strict")):
        remaining = []
        for tie in ties[mode]:
            for (sign, a), (_, bname) in combinations(tie, 2):
                if not any(a in t and bname in t and t[a][i] != t[bname][i] for t in tests.values()):
                    remaining.append((sign, a, bname))
        assert not remaining if i else sorted(remaining) == [(-1, "BI", "IP"), (1, "BI", "IP")]
        bounds[mode] = dict(lower=26-len(remaining), upper=26, unresolved=remaining)
    print(json.dumps(dict(baseline=ties, declared=declared_check(tests), contexts=contexts,
                          details=details, bounds=bounds),
                     sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
