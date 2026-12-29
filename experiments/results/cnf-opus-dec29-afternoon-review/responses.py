"""Replay the three fixed context tests and the common-original construction.

The large examples are exact parameter checks, not materialized formulas.
Run python3 -B -m experiments.results.cnf-opus-dec29-afternoon-review.responses
from the repository root.
"""
from importlib import import_module
from itertools import combinations, product
import json

from experiments.claude_n29_04_upper import Tree, chain_clause, check

morning = import_module("experiments.results.cnf-opus-dec29-morning-review.contexts")

# 1 is shared. 2 and 3 belong to the same original in every test.
CORE = [(1, -3), (1, -2, -3), (1, -2, 3)]
CONTEXT = {"A": [(1, 4, 5), (1, -4, 5)], "B": [(1, 4), (-1, -4, 5)], "J": []}
# Unit leaves first, then the three normalized core records, then the context
# in displayed order. Join triples give children and the exposed positions.
TREES = {
    ("A", 0): (1, ((6, ((5, 7, "1235"), (2, 9, "1245"), "12345"), "12345"),
                   ((4, 8, "1234"), (3, 10, "1345"), "12345"), "1"), ""),
    ("A", 1): (1, (2, (4, (7, (8, (9, ((5, 6, "1235"), (3, 10, "1345"), "12345"),
                                        "12345"), "12345"), "12345"), "12"), "1"), ""),
    ("B", 1): (1, ((5, ((4, 6, "1234"), 9, "1234"), "12345"),
                   (7, (2, (8, (3, 10, "1345"), "1345"), "12345"), "12345"), "1"), ""),
    ("B", 3): (5, (1, (((4, 6, "1234"), 9, "1234"),
                       (7, (8, (2, (3, 10, "1345"), "12345"), "12345"), "12345"), "15"), "5"), ""),
    ("J", 1): (1, (2, (6, ((3, (4, 5, "123"), "1234"), 7, "1234"), "1234"), "1"), ""),
    ("J", 2): (1, (3, (6, ((2, (4, 5, "13"), "1234"), 7, "1234"), "1234"), "1"), ""),
}


def normalized(model):
    def image(perm):
        return sorted(tuple(sorted((perm[abs(x)-1] * model[abs(x)-1] * (1 if x > 0 else -1)
                                    for x in c), key=abs)) for c in CORE)
    return min(image((1, 2, 3)), image((1, 3, 2)))


def replay(rows, tree):
    refs, nodes = {}, []
    allrows = set(rows)
    assert len(rows) == len(allrows) and all(max(c) > 0 for c in rows)

    def visit(t):
        hidden_return = set()
        if isinstance(t, int):
            inside = {rows[t-1]}
            exposed = morning.support(inside)
        else:
            left, a = visit(t[0])
            right, b = visit(t[1])
            assert not left & right
            inside = left | right
            exposed = frozenset(map(int, t[2]))
            hidden_return = exposed - (a | b)
        shared = morning.support(inside) & morning.support(allrows - inside)
        assert shared <= exposed <= morning.support(inside)
        xs = sorted(exposed)
        table = morning.tab(sorted(inside), xs)
        assert len(table) == 3**len(xs)
        image = morning.transport(refs.setdefault(len(xs), (xs, table)), xs, table)
        nodes.append(dict(exposed=xs, returned=sorted(hidden_return), image=image, inputs=len(table)))
        return inside, exposed

    assert visit(tree) == (allrows, frozenset())
    assert len(nodes) == 2*len(rows)-1
    return dict(tree=tree, nodes=nodes, strict=not any(n["returned"] for n in nodes),
                partial_inputs=sum(n["inputs"] for n in nodes))


def faces(r):
    # 0 denotes an omitted unit. Bit 0/1 is represented by sign +1/-1.
    vertices = list(product((1, -1), repeat=r))
    for f in product((1, -1, 0), repeat=r):
        indices = [i for i, v in enumerate(vertices) if all(not x or x == y for x, y in zip(f, v))]
        yield "".join({-1: "-", 1: "+", 0: "*"}[x] for x in f), indices


def square():
    marked = [normalized((1, y, z)) for y, z in product((1, -1), repeat=2)]
    assert len(set(map(tuple, marked))) == 4
    evidence = {}
    responses = {"local": {}, "strict": {}}
    for test, extra in CONTEXT.items():
        evidence[test] = []
        n = 4 if test == "J" else 5
        for i, core in enumerate(marked):
            rows = [(x,) for x in range(1, n+1)] + core + extra
            item = dict(rows=rows)
            if (test, i) in TREES:
                item["one"] = replay(rows, TREES[test, i])
                assert item["one"]["strict"] == (test != "J")
            for mode in responses:
                strict = mode == "strict"
                if "one" in item and (not strict or item["one"]["strict"]):
                    b = 1
                else:
                    # Only use the relaxation in the negative direction.
                    item[mode] = morning.signature_check(rows, strict)
                    assert item[mode]["root_states"] == 0
                    b = 2
                responses[mode].setdefault(test, []).append(b)
            evidence[test].append(item)
    profiles = {}
    for mode, cuts in responses.items():
        assert cuts["A"] == [1, 1, 2, 2] and cuts["B"] == [2, 1, 2, 1]
        assert cuts["J"] == ([2, 1, 1, 2] if mode == "local" else [2]*4)
        def signature(indices, tests):
            return tuple(tuple(sorted({cuts[t][i] for i in indices})) for t in tests)
        profiles[mode] = {f: {ts: signature(idx, ts) for ts in ("AB", "AJ")} for f, idx in faces(2)}
        good = {f: d["AB"] for f, d in profiles[mode].items()}
        assert len(set(good.values())) == 9
        if mode == "local":
            bad = {f: d["AJ"] for f, d in profiles[mode].items()}
            assert len({v for f, v in bad.items() if "*" not in f}) == 4
            assert len(set(bad.values())) == 7
            assert bad["*+"] == bad["*-"] == bad["**"] == ((1, 2), (1, 2))
    return dict(contexts=CONTEXT, core=CORE, responses=responses, faces=profiles, evidence=evidence)


def compact(number):
    return number if number.bit_length() <= 60 else {"bits": number.bit_length()}


def parameters(L, D, r, m):
    """Exact sizes without constructing the large record sets."""
    k = 2**r
    pad, lengths = [0], []
    for _ in range(k):
        q = pad[-1]
        digit = D**q
        high = D*digit*m + (q+1)*D*((digit-1)//(D-1))
        if q <= 1000:
            end = D*m
            for _ in range(q):
                end = D*(end+q+1)
            assert end == high
        u = high + r + L
        lengths.append(u)
        pad.append((u+m-2)//(m-1))
        assert pad[-1] > q and (pad[-1]-1)*(m-1) < u <= pad[-1]*(m-1)
        assert 1 + u - r - high > L
    n = 2*lengths[-1]
    ell = (n-1).bit_length()
    C, B = 4*L*n, 8*L*L*n*n
    assert m >= max(L, 3, 2*ell, r+2) and n >= 3*ell+1 and m+2 < n
    assert n-lengths[-1] >= m+1 and pad[-1] < n
    assert C <= 1 << (m-1)
    assert C-1 > (L-1)*(2*n+pad[-1]-1-m)
    assert B > (L-1)*(n+pad[-1]+(n-1-m)*C)
    fill = B - sum(1+u-r for u in lengths)
    available = lengths[0]-r
    assert 0 <= fill <= (1 << available) - 1 - available
    return dict(L=L, D=D, r=r, m=m, n=compact(n), full=compact(B), intermediate=compact(C),
                suffix=list(map(compact, lengths)), padding=list(map(compact, pad)), fill=compact(fill))


def face_profiles(r):
    """Test the exact projection of the proved threshold matrix."""
    k = 2**r
    signatures = set()
    for word, idx in faces(r):
        response = [tuple(sorted({1 if i < j else 2 for i in idx})) for j in range(1, k)]
        first = sum(col == (2,) for col in response)
        last = sum(col != (1,) for col in response)
        assert (first, last) == (min(idx), max(idx))
        recovered = "".join("*" if a != b else "+" if a == "0" else "-"
                            for a, b in zip(format(first, f"0{r}b"), format(last, f"0{r}b")))
        assert recovered == word
        signatures.add(tuple(response))
    assert len(signatures) == 3**r
    return dict(r=r, models=k, tests=k-1, distinct_fibres=len(signatures))


def miniature(signs):
    """A two-block strict upper witness with two selectors in different blocks.

    This small example tests the tree and conflicting inputs. The large-size
    occupancy and heavy-path assumptions are checked separately.
    """
    n, m, e = 7, 3, 4
    selectors = (5, 6)
    units = {i: i for i in range(1, n+1)}
    units.update({i: i*s for i, s in zip(selectors, signs)})
    ordinary = [(1, 2, 3, 7), (1, 2, -4, 5, 7), (1, 3, 4, -5, 6, 7)]
    full = [(1, -2, -3, -4, -5*a, -6*b, -7*t)
            for a, b, t in product((1, -1), repeat=3)]
    anchor = (1,) + tuple(-units[i] for i in range(2, n+1))
    pending = set(full)-{anchor}
    T = Tree()
    cur = T.leaf(anchor)
    expected = ordinary + full + [chain_clause(j) for j in range(m+1, n)]
    expected += [(v,) for v in units.values()] + [(8,), (9,)]
    for j, block in enumerate(((7, 6), (5,)), 1):
        fresh = n+j
        part = [(units[x],) for x in block] + [(fresh,)]
        assert len(part) <= m
        cur = T.join([cur, T.chain(part)], set(range(1, fresh+1)), "suffix")
        if j == 1:
            for c in ordinary:
                cur = T.attach(cur, c)
        for c in sorted(pending):
            if any(units[x] in c for x in block):
                cur = T.attach(cur, c)
                pending.remove(c)
    assert not pending
    for j in range(n-1, e, -1):
        cur = T.attach(cur, chain_clause(j))
    cur = T.join([cur, T.leaf(chain_clause(e))], set(range(1, e+1)), "drop suffix")
    T.claims.append(("chain", cur, None))
    cur = T.join([cur, T.chain([(j,) for j in range(2, m+2)])], {1}, "force x")
    root = T.join([cur, T.leaf((1,))], set(), "root")
    rows = T.nodes[root][0]
    assert sorted(rows) == sorted(expected) and len(rows) == len(set(rows))
    result = check(T, root)
    assert result["legal"] and result["strict"] and result["claims_hold"] and result["b"] == 1
    return dict(selectors=signs, **result)


if __name__ == "__main__":
    result = dict(square=square(),
                  profiles=[face_profiles(r) for r in range(1, 9)],
                  sizes=[parameters(3, 2, 1, 32), parameters(3, 2, 2, 2**23)],
                  miniature=[miniature(s) for s in product((1, -1), repeat=2)])
    print(json.dumps(result, indent=2, sort_keys=True))
