"""Audit inferred abelian scope laws, labeled responses, and costs on matched workloads."""
from argparse import ArgumentParser
from collections import Counter
from functools import partial
from itertools import combinations, permutations, product
from math import prod
from pathlib import Path
from random import Random

from . import cnf_palette_nae as signed
from .compare_cnf_lazy_separator import write
from . import measure_cnf_palette_generators as prior

abelian = prior.boundary.abelian
METHODS = [('explicit', prior.boundary.ColorExterior.compile_factors),
           ('cyclic', prior.boundary.ColorExterior.compile_generators),
           ('group table', partial(prior.boundary.ColorExterior.compile_generators, arithmetic=abelian.recover_table)),
           ('group coordinates', partial(prior.boundary.ColorExterior.compile_generators, arithmetic=abelian.recover))]


def group_scopes(arity, radices, rng):
    """Fixture generator with lexical tuples, independent of recovered mixed-radix encoding."""
    labels = list(product(*(range(n) for n in radices)))
    index = {x:i for i,x in enumerate(labels)}
    m = len(labels)
    edges = []
    for inputs in product(range(m), repeat=arity-1):
        output = tuple(-sum(labels[x][j] for x in inputs) % n for j,n in enumerate(radices))
        row = (*inputs, index[output])
        edges.append(tuple(i*m+x for i,x in enumerate(row)))
    rng.shuffle(edges)
    return edges


def negative_control(kind, rng):
    if kind == 'corrupted plane':
        rows = group_scopes(4, (2,2), rng)
        # Shift the output at a single nonbaseline input.
        return [(*row[:-1], 12+((row[-1]-12) ^ 1)) if row[:3] == (1,5,9) else row for row in rows]
    if kind == 'noncommutative':
        symbols = list(permutations(range(3)))
        operation = [[symbols.index(tuple(x[y[i]] for i in range(3))) for y in symbols] for x in symbols]
    elif kind == 'Steiner loop':
        # The nine nonidentity points form the affine plane over F_3.
        points = list(product(range(3), repeat=2))
        m = 10
        operation = [[0]*m for _ in range(m)]
        for x in range(m):
            operation[0][x] = operation[x][0] = x
        for i,x in enumerate(points,1):
            for j,y in enumerate(points,1):
                if i != j:
                    third = tuple((-a-b) % 3 for a,b in zip(x,y))
                    operation[i][j] = 1+points.index(third)
    else:
        raise ValueError(kind)
    m = len(operation)
    rows = [(i,m+j,2*m+operation[i][j]) for i,j in product(range(m),repeat=2)]
    rng.shuffle(rows)
    return rows


def latin_census():
    """Generate Latin squares by row completion, without a group classification."""
    m = 4
    candidates = list(permutations(range(m)))
    counts = Counter()
    families = {}
    def extend(rows):
        if len(rows) < m:
            for new in candidates:
                if all(all(a != b for a,b in zip(new,old)) for old in rows):
                    extend((*rows,new))
            return
        edges = [(i,m+j,2*m+rows[i][j]) for i,j in product(range(m),repeat=2)]
        names, law = abelian.recover(edges, 3, prior.meter())
        if not isinstance(law, abelian.AbelianCoordinates):
            raise AssertionError('unclassified four-element Latin square')
        ranks = {v:pos % m for pos,v in enumerate(names)}
        predicted = {row for row in product(range(4),range(4,8),range(8,12))
                     if law.add(law.add(ranks[row[0]], ranks[row[1]]), ranks[row[2]]) == 0}
        if predicted != set(edges):
            raise AssertionError('decoded law does not reproduce the square')
        counts[law.radices] += 1
        families.setdefault(law.radices, []).append(sum(1 << (4*(4*i+j)+rows[i][j])
                                                        for i,j in product(range(4),repeat=2)))
    extend(())
    if counts != {(4,):432, (2,2):144}:
        raise AssertionError(counts)
    # Differences are counted on the 16 function outputs; a changed output swaps two scopes.
    distances = Counter((x^y).bit_count()//2 for x in families[(4,)] for y in families[(2,2)])
    return dict(cyclic=counts[(4,)], klein=counts[(2,2)], between_types_changed_outputs=dict(sorted(distances.items())))


CASES = [(3,(4,)), (3,(2,2)), (4,(2,2)), (5,(2,2)), (3,(8,)), (3,(4,2)), (3,(2,2,2)),
         (3,(3,3)), (3,(2,2,3)), (3,(16,)), (3,(8,2)), (3,(4,4)), (3,(4,2,2)), (3,(2,2,2,2))]
CONTROLS = [('corrupted plane',4,4), ('noncommutative',3,6), ('Steiner loop',3,10)]


def group_panel(b, factors, seed, *, elapsed=None, reverse=False):
    m = prod(factors)
    return prior.benchmark(b, m, ' x '.join(map(str,factors)), seed, elapsed=elapsed, reverse=reverse,
             selection=partial(group_scopes,b,factors), methods=METHODS, verify_graph=b*m <= 12)


def signed_fixture(b, factors, seed):
    rng = Random(seed)
    m = prod(factors)
    scopes = group_scopes(b, factors, rng)
    return encode_signed_scopes(b*m, scopes, rng)


def encode_signed_scopes(width, scopes, rng):
    names = rng.sample(range(1,3*width+1), 3*width)
    names = [name if rng.randrange(2) else -name for name in names]
    choices = [tuple(names[i:i+3]) for i in range(0,len(names),3)]
    clauses = list(choices)
    clauses.extend((-a,-d) for row in choices for a,d in combinations(row,2))
    clauses.extend(tuple(-choices[v][c] for v in edge) for edge in scopes for c in prior.COLORS)
    clauses = [tuple(rng.sample(row,len(row))) for row in clauses]
    rng.shuffle(clauses)
    return tuple(clauses),choices


def signed_queries(b, names, seed):
    rng = Random(seed+1)
    queries = []
    for i, colors in enumerate(prior.make_queries(b,len(names)//b,rng)):
        free = set(rng.sample(range(len(names)), 3)) if i % 2 else set()
        pins = tuple(names[v][c] for v,c in enumerate(colors) if v not in free)
        # Some partial queries exclude one choice without fixing that vertex.
        if free and i % 4 == 1:
            v = min(free)
            pins += (-names[v][rng.randrange(3)],)
        queries.append(pins)
    return queries


def signed_panel(b, factors, seed, *, fixture=signed_fixture, schemes=('explicit','cyclic','abelian-table','abelian')):
    import z3
    raw, names = fixture(b, factors, seed)
    variables = [z3.Bool(f'v{i}') for i in range(3*len(names)+1)]
    def literal(x):
        return variables[x] if x>0 else z3.Not(variables[-x])
    oracle = z3.Solver()
    oracle.add(*[z3.Or(*[literal(x) for x in row]) for row in raw])
    queries = []
    for pins in signed_queries(b, names, seed):
        status = oracle.check(*(literal(x) for x in pins))
        if status not in (z3.sat,z3.unsat):
            raise AssertionError('unresolved independent raw check')
        queries.append((pins,status==z3.sat))
    routes = {}
    for scheme in schemes:
        setup = prior.meter()
        profile = signed.compile_signed_nae(raw,setup,scheme=scheme)
        if profile is None:
            raise AssertionError('clean signed encoding declined')
        work = checked_work = returned = peak = 0
        for units,expected in queries:
            for checking in (False,True):
                run = prior.meter(profile.words)
                ok, model = profile.answer(units,run,witness=checking)
                if ok != expected or (model is not None) != (checking and ok):
                    raise AssertionError('wrong signed result')
                if model is not None:
                    if not set(units) <= model or not all(any(x in model for x in row) for row in raw):
                        raise AssertionError('signed witness does not satisfy the source')
                    returned += 1
                peak = max(peak,run.peak)
                if checking:
                    checked_work += run.work
                else:
                    work += run.work
        routes[scheme] = dict(compile=setup.work,compile_peak=setup.peak,profile_words=profile.words,
             factor_words=profile.table.words,rules=[type(x).__name__ for _,_,x in profile.table.factors if x],
             query_peak=peak,decision_work=work,checked_work=checked_work,models=returned,
             total_decisions=setup.work+work,total_checked=setup.work+checked_work)
    return dict(arity=b, factors=factors, seed=seed, variables=len(names)*3, clauses=len(raw),
                source_literals=sum(map(len,raw)), queries=len(queries),sat=sum(x for _,x in queries),routes=routes)


def measure():
    cases = [group_panel(b,factors,712340+i) for i,(b,factors) in enumerate(CASES)]
    for case in cases:
        for route in ['group table','group coordinates']:
            if len(case['routes'][route]['generators']) != 1:
                raise AssertionError(('missed group', case['family'], route))
    for i,(name,b,m) in enumerate(CONTROLS):
        result = prior.benchmark(b, m, name, 712720+i, selection=partial(negative_control,name), methods=METHODS)
        if any(result['routes'][key]['generators'] for key in ['group table','group coordinates']):
            raise AssertionError(('accepted negative control',name))
        cases.append(result)
    return dict(families=cases, latin_order_four=latin_census(),
                signed=[signed_panel(b,f,713820+i) for i,(b,f) in enumerate([(3,(2,2)),(5,(2,2)),(3,(3,3))])],
                per_request_limits=dict(work=prior.prior.LIMIT.work, storage=prior.prior.LIMIT.storage))


def raw_timings(b, factors, seed, *, fixture=signed_fixture, schemes=('explicit','abelian-table','abelian')):
    from time import perf_counter_ns
    from statistics import median
    import z3
    raw, names = fixture(b, factors, seed)
    queries = signed_queries(b, names, seed)
    def literal(x):
        return variables[x] if x>0 else z3.Not(variables[-x])
    elapsed = {key:[] for key in (*schemes,'Z3 assumptions')}
    expected = None
    for repeat in range(6):
        methods = list(elapsed)
        if repeat%2:
            methods.reverse()
        for key in methods:
            start = perf_counter_ns()
            if key == 'Z3 assumptions':
                variables = [z3.Bool(f'v{i}') for i in range(3*len(names)+1)]
                solver = z3.Solver()
                solver.add(*[z3.Or(*[literal(x) for x in row]) for row in raw])
            else:
                setup = prior.meter()
                profile = signed.compile_signed_nae(raw,setup,scheme=key)
            answers = []
            for units in queries:
                if key == 'Z3 assumptions':
                    result = solver.check(*(literal(x) for x in units))
                    if result not in (z3.sat,z3.unsat):
                        raise AssertionError('unresolved timed Boolean check')
                    ok = result == z3.sat
                    if ok:
                        model = solver.model()
                        truth = {i if z3.is_true(model.eval(v,model_completion=True)) else -i
                                 for i,v in enumerate(variables) if i}
                        if not set(units)<=truth or not all(any(x in truth for x in row) for row in raw):
                            raise AssertionError('invalid Boolean model')
                else:
                    ok,_ = profile.answer(units,prior.meter(profile.words),witness=True)
                answers.append(ok)
            elapsed[key].append(round((perf_counter_ns()-start)/1_000_000,3))
            if expected is not None and answers != expected:
                raise AssertionError('timed checked outcomes differ')
            expected = answers
    return dict(arity=b, factors=factors, seed=seed, checked_queries=len(queries),sat=sum(expected),
                samples_ms=elapsed,median_ms={key:round(median(v),3) for key,v in elapsed.items()})



def timings():
    from platform import machine, python_version, system
    from statistics import median
    cases = []
    for pos in [1,3,11,13]:
        b,factors = CASES[pos]
        elapsed = {key:[] for key,_ in METHODS}
        for turn in range(6):
            group_panel(b,factors,712340+pos,elapsed=elapsed,reverse=bool(turn%2))
        cases.append(dict(arity=b, factors=factors, samples_ms=elapsed,
                          median_ms={key:round(median(values),3) for key,values in elapsed.items()}))
    return dict(system=system(), machine=machine(), python=python_version(), cases=cases,
                checked_raw=[raw_timings(b,f,713820+i) for i,(b,f) in enumerate([(3,(2,2)),(5,(2,2)),(3,(3,3))])])


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--timings', action='store_true')
    args = parser.parse_args()
    args.destination.parent.mkdir(parents=True, exist_ok=True)
    write(args.destination, timings() if args.timings else measure())
