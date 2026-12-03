"""Measure recovering Cartesian and cyclic scope generators with the labels withheld."""
from argparse import ArgumentParser
from itertools import permutations, product
from math import factorial, gcd
from pathlib import Path
from random import Random

from . import measure_cnf_palette_boundary as prior

boundary = prior.boundary
indexed = prior.indexed
COLORS = prior.COLORS


def meter(history=0):
    return indexed.Meter(history=history, limits=prior.LIMIT)


def scope_family(arity, m, family, rng):
    selection = []
    for row in product(range(m), repeat=arity):
        if family == 'full':
            take = True
        elif family == 'one hole':
            take = any(row)
        elif family == 'two overlapping boxes':
            take = max(row) < m - 1 or min(row) > 0
        elif family == 'cyclic':
            take = sum(row) % m == 0
        elif family == 'Klein four':
            take = row[0] ^ row[1] ^ row[2] == 0
        elif family == 'random':
            take = rng.randrange(2) == 1
        else:
            raise ValueError(family)
        if take:
            selection.append(tuple(i*m + x for i, x in enumerate(row)))
    rng.shuffle(selection)
    return selection


def permits(colors, scopes):
    return all(any(colors[v] != colors[edge[0]] for v in edge[1:]) for edge in scopes)


def make_queries(arity, m, rng):
    # Include uniformly random colors, extendible shore colorings, and probes of a single tuple.
    width = arity * m
    for i in range(90):
        if i % 3 == 0:
            colors = [rng.randrange(3) for _ in range(width)]
        else:
            colors = [1] * m + [2] * (width-m)
            if i % 3 == 1:
                for shore in range(arity):
                    colors[shore*m + rng.randrange(m)] = 0
            permutation = rng.sample(COLORS, 3)
            colors = [permutation[c] for c in colors]
        yield colors


def benchmark(arity, m, family, seed, *, elapsed=None, reverse=False, selection=None,
              methods=None, verify_graph=None):
    rng = Random(seed)
    width = arity * m
    scopes = scope_family(arity, m, family, rng) if selection is None else selection(rng)
    size, edges = prior.hypergraph(arity, m, scopes)
    # Both the graph and its exposed order hide the planting. Only the harness sees the inverse.
    label = rng.sample(range(size), size)
    order = rng.sample(range(width), width)
    graph_edges = [(label[u], label[v]) for u, v in edges]
    rng.shuffle(graph_edges)
    boundary_names = [label[v] for v in order]
    if verify_graph is None:
        verify_graph = width <= 9
    graphs = prior.GraphOracle(size, graph_edges) if verify_graph else None
    points = []
    mixed = []
    for q, colors in enumerate(make_queries(arity, m, rng)):
        expected = permits(colors, scopes)
        if graphs and graphs.pinned([(label[v], c) for v, c in enumerate(colors)]) != expected:
            raise AssertionError('source graph disagrees with tuple predicate')
        word = [colors[v] for v in order]
        points.append((word, expected))
        if q % 3:
            continue
        free = rng.sample(range(width), 3)
        mask = rng.randrange(512)
        u, v = rng.sample(range(width), 2)
        def allowed(candidate):
            return (not mask & (1 << (3*candidate[u] + candidate[v])) and
                    permits(candidate, scopes))
        domains = [7 if v in free else 1 << c for v, c in enumerate(colors)]
        trial = list(colors)
        possible = False
        for assignment in product(COLORS, repeat=len(free)):
            for name, c in zip(free, assignment):
                trial[name] = c
            if allowed(trial):
                possible = True
                break
        mixed.append(([domains[v] for v in order], [(order.index(u), order.index(v), mask)], possible))

    routes = {}
    if methods is None:
        methods = [('explicit', boundary.ColorExterior.compile_factors),
                   ('generators', boundary.ColorExterior.compile_generators)]
    if reverse:
        methods = list(reversed(methods))
    for key, compile_table in methods:
        if elapsed is not None:
            from time import perf_counter_ns
            start = perf_counter_ns()
        acquisition = meter()
        graph = boundary.ColorExterior(size, graph_edges, boundary_names, acquisition)
        setup = meter(graph.words)
        table = compile_table(graph, setup)
        point_work = mixed_work = branches = query_peak = 0
        for word, expected in points:
            run = meter(table.words)
            if table.point(word, run) != expected:
                raise AssertionError('wrong generated point response')
            point_work += run.work
            query_peak = max(query_peak, run.peak)
        for domains, relations, expected in mixed:
            run = meter(table.words)
            if table.with_relations(domains, relations, run) != expected:
                raise AssertionError('wrong generated mixed response')
            mixed_work += run.work
            branches += run.counts['boundary_search_candidates']
            query_peak = max(query_peak, run.peak)
        if elapsed is not None:
            elapsed[key].append(round((perf_counter_ns() - start) / 1_000_000, 3))
        generators = []
        for _, _, item in table.factors:
            if isinstance(item, boundary.generators.ScopeProducts):
                generators.append(dict(kind='products', cells=len(item.ends), boxes=len(item.boxes)))
            elif isinstance(item, boundary.generators.CyclicScopes):
                generators.append(dict(kind='cyclic', modulus=item.modulus))
            elif isinstance(item, boundary.abelian.AbelianCoordinates):
                generators.append(dict(kind='abelian coordinates', radices=item.radices))
            elif isinstance(item, boundary.abelian.AbelianTable):
                generators.append(dict(kind='abelian table', entries=item.order**2))
            elif isinstance(item, boundary.abelian.GroupTable):
                generators.append(dict(kind='ordered group table', entries=item.order**2))
            elif isinstance(item, boundary.latin_tree.LatinTree):
                generators.append(dict(kind='binary Latin tree', gates=len(item.gates), tables=len(item.tables)))
            elif isinstance(item, boundary.count_layer.CountLayer):
                generators.append(dict(kind='count layer', radius=item.radius, inputs=item.inputs))
            elif isinstance(item, boundary.weight_set.WeightSet):
                generators.append(dict(kind='weight set', weights=item.weights, inputs=item.inputs))
            elif isinstance(item, boundary.block_counts.TwoCounts):
                generators.append(dict(kind='two counts', first=item.first, weights=item.weights, inputs=item.inputs))
            elif isinstance(item, boundary.cubic_core.CubicCore):
                generators.append(dict(kind='cubic core', rank=len(item.forms), monomials=len(item.triples)))
            elif isinstance(item, boundary.polynomial.Polynomial):
                generators.append(dict(kind='polynomial', monomials=len(item.terms)))
            elif isinstance(item, boundary.quadratic_edits.EditedQuadratic):
                generators.append(dict(kind='edited quadratic', exceptions=len(item.exceptions),
                                       edges=sum(row.bit_count() for row in item.neighbors)//2))
            elif isinstance(item, boundary.quadratic.Quadratic):
                generators.append(dict(kind='quadratic', edges=sum(row.bit_count() for row in item.neighbors)//2))
        routes[key] = dict(generators=generators, factors=len(table.factors), words=table.words,
                           compile=setup.work, compile_peak=setup.peak, point=point_work,
                           mixed=mixed_work, branches=branches, query_peak=query_peak,
                           total=acquisition.work+setup.work+point_work+mixed_work)
    return dict(arity=arity, m=m, family=family, seed=seed, exterior_vertices=size, scopes=len(scopes),
                acquisition=acquisition.work, independent_graph_points=len(points) if graphs else 0,
                points=len(points), point_sat=sum(ok for _, ok in points), mixed=len(mixed),
                mixed_sat=sum(ok for _, _, ok in mixed), routes=routes)


def law_census(arity, m, anonymous=False):
    base = scope_family(arity, m, 'cyclic', Random(41))
    if anonymous:
        maps = permutations(range(arity*m))
    else:
        def fixed_maps():
            for roles in product(permutations(range(m)), repeat=arity):
                yield tuple(i*m + value for i, role in enumerate(roles) for value in role)
        maps = fixed_maps()
    signatures = {frozenset(tuple(sorted(mapping[v] for v in row)) for row in base) for mapping in maps}
    phi = sum(gcd(i, m) == 1 for i in range(1, m))
    denominator = m**(arity-1) * phi
    expected = (factorial(arity*m) // (factorial(arity) * denominator) if anonymous else
                factorial(m)**arity // denominator)
    if len(signatures) != expected:
        raise AssertionError('wrong number of distinguishable laws')
    return dict(arity=arity, m=m, anonymous_shores=anonymous, signatures=expected)


def signed_workload():
    edges = list(product(range(2), range(2, 4)))
    assignments = list(product(COLORS, repeat=4))
    valid = [w for w in assignments if permits(w, edges)]
    rng = Random(485081)
    words = rng.sample(assignments, 27) + [tuple(0 if i in pins else None for i in range(4))
                                          for pins in [(0,), (0,1), (0,2), (1,3), (), (2,3), (0,1,3), (2,)]]
    answers = [(w, any(all(c is None or c==d for c, d in zip(w, v)) for v in valid)) for w in words]
    fixture = prior.signed_pin_source(4, edges, 4, answers, 485090)
    result = prior.signed_cycle_workload(fixture, ('batched','factors','generators'))
    if result['routes']['generators']['generators'] != ['ScopeProducts']:
        raise AssertionError('signed path missed the product')
    return result


def measure():
    rows = []
    for arity, m in [(2,4), (3,2), (3,3), (3,6), (3,12), (4,4), (6,2)]:
        for i, family in enumerate(['full', 'one hole', 'two overlapping boxes', 'random', 'cyclic']):
            if family == 'cyclic' and arity < 3:
                continue
            rows.append(benchmark(arity, m, family, 485100+100*arity+10*m+i))
    rows.append(benchmark(3, 4, 'Klein four', 485561))
    census = [law_census(b, m) for b, m in [(3,2),(4,2),(6,2),(3,3),(4,3),(3,4)]]
    census.append(law_census(3, 2, anonymous=True))
    return dict(families=rows, census=census, signed=signed_workload(),
                per_request_limits=dict(work=prior.LIMIT.work, storage=prior.LIMIT.storage))


def timings():
    from platform import machine, python_version, system
    from statistics import median
    cases = []
    for b, m, family, seed in [(3,12,'full',485520), (3,12,'cyclic',485524),
                               (6,2,'cyclic',485724), (3,6,'random',485463)]:
        elapsed = {'explicit': [], 'generators': []}
        for i in range(6):
            benchmark(b, m, family, seed, elapsed=elapsed, reverse=bool(i % 2))
        cases.append(dict(arity=b, m=m, family=family, seed=seed, samples_ms=elapsed,
                          median_ms={key:median(values) for key,values in elapsed.items()}))
    return dict(system=system(), machine=machine(), python=python_version(), cases=cases)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--timings', action='store_true')
    args = parser.parse_args()
    args.destination.parent.mkdir(parents=True, exist_ok=True)
    prior.prior.generator.prior.io.write(args.destination, timings() if args.timings else measure())
