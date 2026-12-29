"""Check the supplied completed records and the two-spoke classification.

Run python3 -B -m experiments.results.cnf-opus-dec29-evening-review.spokes
from the repository root. No random samples or solver calls.
"""
from collections import Counter
from importlib import import_module
from itertools import combinations, combinations_with_replacement, product
import json
from pathlib import Path

from verifier.verify_certificate import check_rup

morning = import_module("experiments.results.cnf-opus-dec29-morning-review.contexts")
afternoon = import_module("experiments.results.cnf-opus-dec29-afternoon-review.responses")
support = morning.support
ORDER = "UBIP"
TYPES = ["".join(t) for t in combinations_with_replacement(ORDER, 2)]
SIGNS = {(1, 1): "B", (1, -1): "I", (-1, 1): "P"}

# n includes the shared variable 1 and private variables 2 and 3. Every
# test has units on 1,4,...,n, including coordinates absent from the clauses.
tests = {
    "L0": (3, (), '1111211111'),
    "L1": (6, ((1, 4, 5, 6), (1, 4, 5)), '1211222122'),
    "L2": (6, ((1, -4, -5, -6), (4, 5, 6)), '1111121221'),
    "L3": (5, ((1, 4, 5),), '1111212111'),
    "L4": (6, ((1, 4, 5, 6), (4, 5, 6)), '1222222222'),
    "L5": (6, ((4, 5, 6),), '1111212112'),
    "L6": (6, ((4, 5, 6), (-1, 4, 5, 6)), '1212222122'),
    "S0": (3, (), '1211211111'),
    "S1": (5, ((1, 4, 5), (1, -4, -5)), '1121121221'),
    "S2": (6, ((1, -6), (1, -4, -5, 6)), '2222111211'),
    "S3": (6, ((1, -4, -5, -6), (-1, 4)), '2222111112'),
    "S4": (6, ((1, -4, -5, -6), (4, 5)), '2222121211'),
    "S5": (4, ((1, 4),), '2211211111'),
}


def records(n, context, name):
    extra = [dict(B=(1, i), I=(1, -i), P=(-1, i))[c]
             for i, c in enumerate(name, 2) if c != "U"]
    return [(v,) for v in range(1, n+1)] + extra + list(context)


def profile(rows, exposed):
    """Invariants of a table, including the response to a single free input."""
    up = morning.UP(rows)
    forced = set(up.closure([]))
    assert support(rows) - exposed <= forced
    live = []
    for v in exposed - forced:
        for lit in (v, -v):
            val = up.closure([lit])
            live.append(-1 if val is None else len(val)-len(forced)-1)
    return len(forced & exposed), tuple(sorted(live))


def obstruction(rows, strict):
    """Overapproximate all possible one-table trees. An empty root is decisive.

    State = (exposure size, set of (size,signature) entries). Before testing
    a join, every omitted child coordinate lies outside all siblings. The
    number still available to the parent therefore depends only on sizes.
    """
    full = (1 << len(rows))-1
    inside = [[c for j, c in enumerate(rows) if mask >> j & 1] for mask in range(full+1)]
    sup = list(map(support, inside))
    assignments = [set(p) for p in product(*[(i, -i) for i in sorted(sup[full])])]
    allowed = {c: {i for i, p in enumerate(assignments) if p.intersection(c)} for c in rows}
    states = [set() for _ in inside]
    # At least one nonunit occurs in every lower check, so a unit of
    # arity one and every nonunit width are mandatory, even for isolated units.
    assert any(len(c) > 1 for c in rows)
    mandatory = {len(c): (2**len(c)-1, *profile([c], support([c]))) for c in rows}
    for mask in range(1, full+1):
        block, variables = inside[mask], sup[mask]
        k0 = len(variables & sup[full ^ mask])
        m = len(variables)
        hits = len(set.intersection(*(allowed[c] for c in block))) >> (len(sup[full])-m)
        forced, pins = profile(block, variables)
        options = []
        for k in range(k0, m+1):
            sig = (hits, forced-m+k, pins)
            if mandatory.get(k, sig) == sig:
                options.append((k, sig))
        if not options:
            continue
        if len(block) == 1:
            for item in options:
                states[mask].add((item[0], frozenset([item])))
            continue
        left = (mask-1) & mask
        while left:
            right = mask ^ left
            if left < right:
                common = len(sup[left] & sup[right])
                for i, a in states[left]:
                    for j, b in states[right]:
                        limit = i+j-common if strict else m
                        for item in options:
                            if item[0] <= limit:
                                labels = a | b | {item}
                                if len(dict(labels)) == len(labels):
                                    states[mask].add((item[0], labels))
            left = (left-1) & mask
    assert not states[full]
    return dict(subsets=full, viable=sum(map(bool, states)), root=0)


def certificates():
    trees = json.loads(Path(__file__).with_name("trees.json").read_text())
    details = {}
    weak = []
    for tag, (n, context, digits) in tests.items():
        assert len(digits) == len(TYPES) and 2 not in support(context) and 3 not in support(context)
        for t, digit in zip(TYPES, digits):
            key = tag + " " + t
            strict = tag.startswith("S")
            rows = records(n, context, t)
            assert all(max(c) > 0 for c in rows) and len(rows) == len(set(rows))
            if digit == "1":
                proof = afternoon.replay(rows, trees.pop(key))
                assert not strict or proof["strict"]
                details[key] = dict(nodes=len(proof["nodes"]), strict=proof["strict"],
                                    partial_inputs=proof["partial_inputs"])
            else:
                assert digit == "2"
                details[key] = obstruction(rows, strict)
                if morning.signature_check(rows, strict)["root_states"]:
                    weak.append(key)
    assert not trees
    return dict(cells=details, stronger_check_needed=weak,
                trees=sum("nodes" in r for r in details.values()),
                partial_inputs=sum(r.get("partial_inputs", 0) for r in details.values()),
                lower_checks=sum("subsets" in r for r in details.values()))


def ordered(pair):
    return "".join(sorted(pair, key=ORDER.index))


def fibres():
    return {"".join(f): tuple(sorted({ordered(pair) for pair in product(
                *["BI" if c == "T" else c for c in f])}))
            for f in combinations_with_replacement(ORDER + "T", 2)}


def words(rule):
    def word(types):
        result = ""
        for tag, (_, _, row) in tests.items():
            if tag.startswith(rule):
                values = {row[TYPES.index(t)] for t in types}
                result += "*" if len(values) == 2 else next(iter(values))
        return result
    return {f: word(types) for f, types in fibres().items()}


def census():
    """Enumerate the complete declared syntax, including unused private positions."""
    factors = fibres()
    names = {f: name for name, f in factors.items()}
    assert len(names) == 15
    s, l = words("S"), words("L")
    assert len(set(s.values())) == 15
    assert [(a, b) for a, b in combinations(l, 2) if l[a] == l[b]] == [("BI", "IP")]
    hist, projections = Counter(), Counter()
    models = 0
    incidences = Counter()
    choices = (None, *product((-1, 1), repeat=2))
    for units in product((-1, 0, 1), repeat=3):
        for edges in product(choices, repeat=2):
            by_sign = {-1: set(), 1: set()}
            for m in product((-1, 1), repeat=3):
                if any(v and v != bit for v, bit in zip(units, m)):
                    continue
                types = []
                for i, edge in enumerate(edges, 1):
                    if edge is None:
                        types.append("U")
                    else:
                        t = SIGNS.get((edge[0]*m[0], edge[1]*m[i]))
                        if t is None:
                            break
                        types.append(t)
                else:
                    by_sign[m[0]].add(ordered(types))
                    models += 1
            pair = tuple(names[tuple(sorted(f))] if f else "-" for f in by_sign.values())
            hist["/".join(pair)] += 1
            projections[sum(map(len, by_sign.values()))] += 1
            for sign, types in by_sign.items():
                for t in types:
                    incidences[f"{sign}/{t}"] += 1
    assert sum(hist.values()) == 675 and len(incidences) == 20
    assert sum(incidences.values()) == sum(k*v for k, v in projections.items())
    assert all(f"-/{f}" in hist and f"{f}/-" in hist for f in factors)
    encodings = {}
    for mode, w in (("local", l), ("strict", s)):
        groups = {}
        for pair in sorted(set(hist) - {"-/-"}):
            code = "/".join(w.get(f, "-") for f in pair.split("/"))
            groups.setdefault(code, []).append(pair)
        encodings[mode] = dict(classes=len(groups), ties=[p for p in groups.values() if len(p)>1])
    assert encodings["strict"]["classes"] == len(hist)-1
    return dict(fibres=factors, local=l, strict=s, hist=hist, words=encodings,
                model_records=models, signed_types_per_original=projections, incidences=incidences,
                satisfiable=675-hist["-/-"], incompatible=hist["-/-"])


def controls():
    # A model completion with mixed signs. Check every nonempty block
    # and every exposure, including pieces whose closure adds new forces.
    rows = [(1,), (-2,), (3,), (-4,), (1, 2), (-1, 3), (2, 3, 4), (1, -4)]
    checks = inputs = blocks = 0
    for size in range(1, len(rows)+1):
        for block in combinations(rows, size):
            blocks += 1
            v = support(block)
            shared = v & support(set(rows)-set(block))
            forced = set(morning.UP(block).closure([]))
            assert v - shared <= forced
            for k in range(len(shared), len(v)+1):
                ref = None
                for extra in combinations(sorted(v-shared), k-len(shared)):
                    xs = sorted(shared.union(extra))
                    table = morning.tab(block, xs)
                    if ref is None:
                        ref = xs, table
                    else:
                        morning.transport(ref, xs, table)
                        checks += 1
                        inputs += len(table)
    # Same good total inputs and empty closure. A single input separates.
    p = [(1, 2), (1, 2, 3)]
    q = [(1, 2, 3), (1, 2, -3)]
    for m in product(*[(i, -i) for i in range(1, 4)]):
        assert all(set(m).intersection(c) for c in p) == all(set(m).intersection(c) for c in q)
    assert profile(p, support(p))[0] == profile(q, support(q))[0] == 0
    assert profile(p, support(p))[1] != profile(q, support(q))[1]
    # A supplied addition-only proof can lack unit records for optional variables.
    premises = [[1], [2, 3], [4], [-4]]
    assert check_rup(premises, [[]])[0]
    u, v = (morning.tab(premises[:2], [x]) for x in (1, 2))
    assert u[1] == (1,) and v[1] == ()
    # K from noon, with one extra private position and the two edges on
    # different spokes. The first six leaves are units, then the two edges.
    context = ((4, 6), (4, 5), (1, -5), (1, -6), (1, 4, 5, 6))
    transferred = {}
    for name, start in [
        ("BI", (7, (6, (5, (4, (2, (1, (3, 8, "1"), "1"), "123"), "124"),
                        "12345"), "12456"), "12456")),
        ("IP", ((6, (5, (4, (3, (1, (2, 7, "1"), "1"), "123"), "134"),
                      "12345"), "13456"), 8, "12456")),
    ]:
        tree = start
        for index in range(9, 14):
            tree = (tree, index, "12456" if index < 13 else "")
        replay = afternoon.replay(records(6, context, name), tree)
        assert not replay["strict"]
        transferred[name] = replay["partial_inputs"]
    return dict(transferred_K=transferred, blocks=blocks, equal_size_comparisons=checks,
                partial_inputs=inputs,
                pin_control=[profile(r, support(r)) for r in (p, q)],
                refutation_empty_input=[u[1], v[1]])


if __name__ == "__main__":
    result = dict(controls=controls(), certificates=certificates(), census=census())
    print(json.dumps(result, indent=2, sort_keys=True))
