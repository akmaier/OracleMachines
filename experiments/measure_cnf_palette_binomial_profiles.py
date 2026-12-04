"""Reproduce the subfield bounds, sparse graph decoders and prior obstruction checks."""
from argparse import ArgumentParser
from collections import Counter
from itertools import combinations
import json
from math import comb
from pathlib import Path
from random import Random

from . import cnf_palette_binomial_profiles as sparse
from . import cnf_palette_cubic_profiles as cubic
from . import measure_cnf_palette_cubic_profiles as prior


def quotient_census():
    rows = []
    for s in list(range(4, 257, 2)) + [320, 384, 512]:
        pairs = sparse.subfield_pairs(s)
        audit = sparse.unit_profile_rank(s, pairs)
        assert audit['codimension'] == 0
        assert len(pairs) == (1 if s == 6 else s//4-1)
        rows.append(dict(width=s, marks=len(pairs), pure_marks=len(cubic.pure_powers(s)), **audit))
    return rows


def larger_subfields():
    rows = []
    for s in range(4, 129):
        for degree in range(3, s+1):
            if s % degree:
                continue
            powers = range(degree, s, degree)
            missing = sum(period for _, _, period, hit in cubic.orbit_partition(s, powers) if not hit)
            assert missing == sparse.subfield_codimension(s, degree)
            assert (missing > 0) == (s >= 6)
            rows.append([s, degree, missing])
    return rows


def make_maps(specs, bases, mul):
    maps = []
    for terms in specs:
        images = [0] * len(bases)
        for d, c in terms:
            for j, v in enumerate(bases[d]):
                images[j] ^= mul(c, v)
        maps.append(tuple(images))
    return tuple(maps)


def storage_words(chart):
    """Logical resident words. Charge each reference and scalar payload, sharing containers once."""
    seen = set()
    def size(obj):
        if callable(obj):
            return 0
        if isinstance(obj, int):
            return max(1, (obj.bit_length()+63)//64)
        if isinstance(obj, str) or obj is None or id(obj) in seen:
            return 0
        seen.add(id(obj))
        if isinstance(obj, range):
            return 4+size(obj.start)+size(obj.stop)+size(obj.step)
        if isinstance(obj, dict):
            return 1+2*len(obj)+sum(size(k)+size(v) for k, v in obj.items())
        if isinstance(obj, (tuple, list, set)):
            return 1+len(obj)+sum(size(x) for x in obj)
        return size(vars(obj))
    return size(chart)


def physical(s):
    modulus, raw = prior.first_field(s)
    mul = prior.CountProducts(raw)
    chart = sparse.subfield_chart(s, mul)
    setup = mul.calls
    rng = Random(98200+s)
    probes = prior.monomials(s)
    target = [m for m in probes if rng.randrange(2)]
    fit = chart.solve(target)
    assert chart.codimension == 0 and fit is not None
    labels = probes + [rng.randrange(1 << s) for _ in range(32)]
    validation = prior.CountProducts(raw)
    checked = prior.verify(s, chart.profiles, target, fit, labels, validation)
    result = dict(width=s, modulus=hex(modulus), marks=len(chart.profiles), rank=chart.rank,
                  setup_products=setup, solve_products=mul.calls-setup, vertices=len(chart.triples),
                  columns=chart.edge_count, tree_edges=len(chart.tree), components=len(chart.components),
                  storage_words=storage_words(chart), checked_labels=checked, check_products=validation.calls,
                  target_sha256=prior.digest(target), witness_sha256=prior.digest(fit))
    if s <= 32:
        baseline_mul = prior.CountProducts(raw)
        baseline = cubic.CubicChart(chart.profiles, s, baseline_mul)
        assert chart.rank == baseline.rank
        other = baseline.solve(target)
        assert other is not None
        prior.verify(s, chart.profiles, target, other, labels, raw)
        result['same_maps_binary'] = dict(setup_products=baseline_mul.calls, row_xors=baseline.row_xors,
                                          solve_pivots=len(baseline.pivots), storage_words=storage_words(baseline))
    if s in (10, 22):
        result['witness'] = fit
    return result


def hidden(s):
    _, raw = prior.first_field(s)
    bases = cubic.frobenius_basis(s, raw)
    rng = Random(98300+s)
    nonzero = lambda: rng.randrange(1, 1 << s)
    powers = sparse.subfield_pairs(s)
    # A path is a different spanning tree on the same directions as the generated star.
    support = [row[0] for row in powers] + [powers[0][-1]]
    rows = list(make_maps([[(a, nonzero()), (b, nonzero())] for a, b in zip(support, support[1:])], bases, raw))
    for _ in range(5*len(rows)):
        i, j = rng.sample(range(len(rows)), 2)
        c = nonzero()
        rows[i] = tuple(a ^ raw(c, b) for a, b in zip(rows[i], rows[j]))
    rows.extend([tuple(a ^ b for a, b in zip(rows[0], rows[-1])), (0,)*s])
    nuisance = make_maps([[(d, nonzero()) for d in (0, 1, s-1)] for _ in rows], bases, raw)
    rows = [tuple(a ^ b for a, b in zip(row, shift)) for row, shift in zip(rows, nuisance)]
    rng.shuffle(rows)
    forward, back = prior.recoding(s, 98400+s)
    def law(a, b):
        return forward(raw(back(a), back(b)))
    left = tuple(tuple(forward(prior.linear(row, back(1 << j))) for j in range(s)) for row in rows)
    meter = prior.CountProducts(law)
    chart = cubic.prepare_chart(left, s, meter)
    assert isinstance(chart, sparse.TransportedChart)
    assert chart.codimension == 0 and len(chart.core.profiles) == len(powers)
    setup = meter.calls
    baseline_meter = prior.CountProducts(law)
    previous = cubic.CubicChart(left, s, baseline_meter)
    assert previous.rank == chart.rank
    probes = prior.monomials(s)
    target = [m for m in probes if rng.randrange(2)]
    labels = probes+[rng.randrange(1 << s) for _ in range(48)]
    for fit in (chart.solve(target), previous.solve(target)):
        assert fit is not None
        prior.verify(s, left, target, fit, labels, law)
    return dict(width=s, physical_unit=forward(1), supplied=len(left), recovered=len(chart.core.profiles),
                rank=chart.rank, checked_labels=len(labels), setup_products=setup, solve_products=meter.calls-setup,
                storage_words=storage_words(chart), baseline_products=baseline_meter.calls,
                baseline_row_xors=previous.row_xors, baseline_words=storage_words(previous))


def gain_sweep():
    s = 10
    modulus, mul = prior.first_field(s)
    _, power = prior.polynomial_field(s, modulus)
    bases = cubic.frobenius_basis(s, mul)
    histogram = Counter()
    for c in range(1, 1 << s):
        maps = make_maps([[(2, 1), (7, c)]], bases, mul)
        chart = sparse.BinomialChart.recognize(maps, s, mul)
        expected = 5 if power(c, 33) == 1 else 0
        assert chart.codimension == expected
        histogram[expected] += 1
    assert histogram == {5: 33, 0: 990}
    blocks = []
    for n in (5, 6, 7, 9, 12, 16, 24):
        width = 2*n
        _, law = prior.first_field(width)
        basis = cubic.frobenius_basis(width, law)
        for weight in (1, 2):
            left = make_maps([[(2, 1), (2+n, weight)]], basis, law)
            graph = sparse.BinomialChart.recognize(left, width, law)
            norm = law(weight, prior.linear(basis[n], weight))
            lost = 0
            for r in range(n):
                points = (r, r+n)
                vertices = [graph.index[tuple(sorted((*points, (r+d) % width)))] for d in (2, n+2)]
                component = graph.owner[vertices[0]]
                assert set(graph.components[component]) == set(vertices)
                lost += graph.anchors[component] is None
            assert lost == (n if norm == 1 else 0)
            blocks.append(dict(width=width, weight=weight, norm=norm, isolated_deficit=lost,
                               total_codimension=graph.codimension))
    return dict(width=s, powers=[2, 7], histogram=histogram, antipodal_blocks=blocks)


def join_trial(s, scalar):
    _, mul = prior.first_field(s)
    bases = cubic.frobenius_basis(s, mul)
    maps = make_maps([[(2, 1), (s//2+2, scalar)]], bases, mul)
    chart = sparse.BinomialChart.recognize(maps, s, mul)
    previous = cubic.CubicChart(maps, s, mul)
    assert chart.codimension == previous.codimension > 0
    probes = prior.monomials(s)
    triples = [v for v in probes if v.bit_count() == 3]
    checks = {}
    basis = {}
    for term in triples:
        word = chart.syndrome([term])
        checks[term] = word
        while word and word.bit_length()-1 in basis:
            word ^= basis[word.bit_length()-1]
        if word:
            basis[word.bit_length()-1] = word
    assert len(basis) == chart.codimension
    rng = Random(98500+s)
    leaves = [set(rng.sample(triples, 4)) for _ in range(63)]
    leaves += [set(leaf) for leaf in leaves]
    leaves.append({0, 3})
    rng.shuffle(leaves)
    def merge(values, balanced):
        current = list(values)
        depth = 0
        while len(current) > 1:
            if balanced:
                current = [current[i]^current[i+1] if i+1 < len(current) else current[i]
                           for i in range(0, len(current), 2)]
            else:
                current[:2] = [current[0]^current[1]]
            depth += 1
        return current[0], depth
    bad = next(t for t, bits in checks.items() if bits)
    for balanced in (True, False):
        root, depth = merge(leaves, balanced)
        message, _ = merge([chart.syndrome(leaf) for leaf in leaves], balanced)
        assert root == {0, 3} and depth == (7 if balanced else 126)
        assert message == chart.syndrome(root) == 0
        prior.verify(s, maps, root, chart.solve(root), probes, mul)
        assert chart.solve(root ^ {bad}) is None and previous.solve(root ^ {bad}) is None
        assert chart.syndrome(root ^ {bad}) == checks[bad]
    return dict(width=s, scalar=scalar, bits=chart.codimension, independent_bits=len(basis),
                leaves=len(leaves), depths=[7, 126], excluded_monomial=bad, syndrome=checks[bad])


def field_rank(rows, s, mul):
    pivots = {}
    for row in rows:
        v = list(row)
        for j in range(s):
            if not v[j]:
                continue
            if j not in pivots:
                inv = cubic.inverse_field(v[j], s, mul, 1)
                pivots[j] = [mul(x, inv) for x in v]
                break
            c = v[j]
            v = [x ^ mul(c, y) for x, y in zip(v, pivots[j])]
    return len(pivots)


def prior_checks():
    old = Path(__file__).parent/'results/cnf-palette-cubic-profiles/build.json'
    result = []
    for row in json.loads(old.read_text())['width_census']:
        s = row['width']
        if len(row['candidates']) == 1:
            continue
        _, raw = prior.first_field(s)
        bases = cubic.frobenius_basis(s, raw)
        for candidate in row['candidates'][:-1]:
            check = int(candidate['parity_checks_hex'][0], 16)
            matrix = cubic.obstruction_matrix(s, check)
            rank = field_rank(matrix, s, raw)
            assert rank > 0 and not rank % 2
            assert all(not any(cubic.obstruction_response(matrix, bases[d], raw)) for d in (0, 1, s-1))
            charts = []
            for other in row['candidates']:
                maps = cubic.reciprocal_profiles(s, row['marks'], other['offset'], raw, 1)
                count = prior.CountProducts(raw)
                preserved = [not any(cubic.obstruction_response(matrix, m, count)) for m in maps]
                charts.append(dict(offset=other['offset'], preserved_by_mark=preserved,
                                   check_products=count.calls))
            assert all(next(c for c in charts if c['offset'] == candidate['offset'])['preserved_by_mark'])
            assert not all(charts[-1]['preserved_by_mark'])
            result.append(dict(width=s, offset=candidate['offset'], field_rank=rank,
                               log2_surviving_maps=s*(s-rank), trials=charts))
    return result


def three_sparse_marks_at_22():
    """Count every support triple after quotienting the three clean powers."""
    s = 22
    unknown = [(a, b) for a, b, _, clean in cubic.orbit_partition(s, ()) if not clean]
    index = {pair: i+1 for i, pair in enumerate(unknown)}
    def endpoint(d, j):
        if not d or not j or d == j:
            return 0
        a, b = sorted((d, j))
        return index.get(min((a, b), (b-a, s-a), (s-b, s+a-b)), 0)
    supports = []
    for d, e in combinations([0]+list(range(2, s-1)), 2):
        edges = [(endpoint(d, j), endpoint(e, j)) for j in range(1, s)]
        edges = [(u, v) for u, v in edges if u or v]
        touched = 1
        for u, v in edges:
            touched |= (1 << u) | (1 << v)
        supports.append((touched, edges, (d, e)))
    full = (1 << (len(unknown)+1))-1
    shortages = Counter()
    best_support = None
    touched_all = 0
    best_gap = len(unknown)+1
    for (a, ea, sa), (b, eb, sb), (c, ec, sc) in combinations(supports, 3):
        if a | b | c != full:
            continue
        touched_all += 1
        parent = list(range(len(unknown)+1))
        gap = [1]*len(parent)
        gap[0] = -3*s  # All anchored components may be combined and omitted from the bound.
        def root(v):
            while parent[v] != v:
                parent[v] = parent[parent[v]]
                v = parent[v]
            return v
        for edges in (ea, eb, ec):
            for u, v in edges:
                u, v = root(u), root(v)
                if u != v:
                    parent[v] = u
                    gap[u] += gap[v]
                gap[u] -= 1
        missing = sum(max(0, gap[i]) for i in range(len(parent)) if parent[i] == i)
        shortages[missing] += 1
        if missing < best_gap:
            best_gap = missing
            best_support = (sa, sb, sc)
    assert touched_all == 15120 and not shortages[0]
    _, law = prior.first_field(s)
    bases = cubic.frobenius_basis(s, law)
    scales = [1546724, 278456, 2791090]
    maps = make_maps([[(d, 1), (e, c)] for (d, e), c in zip(best_support, scales)], bases, law)
    graph = sparse.BinomialChart.recognize(maps, s, law)
    generic = cubic.CubicChart(maps, s, law)
    assert graph.rank == generic.rank and graph.codimension >= s*best_gap
    return dict(width=s, unknown_orbits=len(unknown), supports=len(supports),
                triples=comb(len(supports), 3), touched_all=touched_all,
                shortages=shortages, best_covered_support=best_support, best_covered_shortage=best_gap,
                example_scales=scales, example_codimension=graph.codimension)


def measure():
    return dict(quotient=quotient_census(), larger_subfields=larger_subfields(),
                three_sparse_marks_at_22=three_sparse_marks_at_22(),
                physical=[physical(s) for s in (4, 6, 8, 10, 14, 16, 22, 32, 44, 64, 80)],
                hidden=[hidden(s) for s in (12, 16, 22, 30)], gains=gain_sweep(),
                joins=[join_trial(10, 155), join_trial(14, 1)], reciprocal_checks=prior_checks())


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    result = measure()
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.write_text(json.dumps(result, indent=2)+'\n')
