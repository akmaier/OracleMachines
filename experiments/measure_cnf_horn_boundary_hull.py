"""Measure checked pairwise Horn projections, including relaxations that fail to lift."""
from collections import Counter
from hashlib import sha256
from itertools import combinations, product
import json
from pathlib import Path
from random import Random
from time import process_time

from experiments.claude_clause_overlap import baseline
from experiments.claude_nested_refutations import refute
from experiments.cnf_binary_block_join import partition_blocks, solve_outer
from experiments.cnf_binary_block_projection import projected_block_join
from experiments.cnf_horn_boundary_hull import block_flips, boundary_hull, horn_hull_join
from experiments.cnf_propagated_weights import propagated_weights
from experiments.cnf_repairable_binary_core import recover_binary
from experiments.cnf_residual_dag import holds, normalize
from experiments.cnf_weight_hint_families import formula
from experiments.measure_cnf_binary_block_join import presentation
from experiments.measure_cnf_binary_block_projection import CPU_BUDGET, protected_colors
from experiments.measure_cnf_repairable_binary_core import mask
from experiments.verify_cnf_frontier_certificates import CERTIFICATES, REPORT, rup_check


def bank_network(size, width, depth, seed=None, *, planted=False, charge_degree=None):
    """Two private copies of an AND output, Horn chains, and cross-block binary links."""
    raw, skeleton = [], []
    rng = Random(seed)
    stride = 2*width + depth + 4
    if charge_degree is not None:
        edges = charge_degree * (charge_degree+1) // 2
        stride = max(stride, 2*width + 1 + edges)
    banks = []
    for i in range(size):
        a = list(range(i*stride + 1, i*stride + width + 1))
        b = [v + width for v in a]
        banks.append(a+b)
        start = b[-1] + 1
        if charge_degree is not None and i == size-1:
            guard = mask(list(range(start+1, start+1+edges)), 'charge')
            for v in a+b:
                selector = start if v in a else -start
                raw.extend((selector, -v, *clause) for clause in guard)
            skeleton.extend((-v, -w) for v in a for w in b)
            continue
        switch = start + depth + 1
        for j, v in enumerate(a):
            for k, w in enumerate(b):
                if seed is None or j == k or rng.random() < 0.4:
                    raw.append((-v, -w, start))
                    skeleton.append((-v, -w))
        raw.extend((-j, -switch, j+1) for j in range(start, start+depth))
        raw.extend(((switch,), (-(start+depth),)))
        s, t = switch+1, switch+2
        for z in (s, t):
            raw.extend(((-a[0], -a[1], z), (-z, a[0]), (-z, a[1])))
        raw.extend(((-s, t), (-t, s)))
    witness = {}
    if planted:
        for bank in banks:
            side = rng.randrange(2)
            for j, v in enumerate(bank):
                witness[v] = j//width == side and bool(rng.getrandbits(1))
    for i, bank in enumerate(banks):
        other = banks[(i+1) % size].copy()
        if seed is None:
            links = list(zip(bank, other))
        else:
            rng.shuffle(other)
            pairs = list(zip(bank, other))
            pairs.extend((rng.choice(bank), rng.choice(other)) for _ in bank)
            links = []
            for v, w in pairs:
                options = [(a*v, b*w) for a,b in product((-1,1), repeat=2)]
                if planted:
                    options = [clause for clause in options if holds([clause], witness)]
                links.append(rng.choice(options))
        raw.extend(links)
        skeleton.extend(links)
    return raw, skeleton


def oracle(raw):
    import z3
    x = {abs(l): z3.Bool(f'x{abs(l)}') for c in raw for l in c}
    solver = z3.Solver()
    solver.add(formula(raw, x))
    verdict = solver.check()
    assert verdict in (z3.sat, z3.unsat)
    return verdict == z3.sat


def measure_source(raw, seed, expected=None, *, probe=False):
    source, _ = presentation(raw, seed)
    truth = oracle(source)
    if expected is not None:
        assert truth == expected
    cnf, _ = normalize(source)
    row = dict(seed=seed, sat=truth, variables=len({abs(l) for c in cnf for l in c}),
               clauses=len(cnf), root_family=baseline(source)[0],
               globally_renamable=block_flips(cnf, Counter()) is not None, arms={})
    for mode in ('previous', 'unary', 'pairs', 'mixed', 'weights'):
        work = Counter()
        start = process_time()
        if mode in ('previous', 'mixed'):
            answer, model = projected_block_join(source, work, recovery=recover_binary,
                                                 horn_hulls=mode=='mixed')
        elif mode == 'weights':
            model = propagated_weights(source, work)
            answer = True if model is not None else None
        else:
            answer, model = horn_hull_join(source, work, order=1 if mode == 'unary' else 2)
        within = process_time()-start <= CPU_BUDGET
        assert answer is None or answer == truth
        if answer:
            assert holds(source, model) and model.keys() == {abs(l) for c in source for l in c}
        row['arms'][mode] = dict(answer=answer, within_budget=within, work=work)
    if probe:
        work = Counter()
        start = process_time()
        ok, proof = refute(cnf, 2, work)
        if ok:
            assert not truth and rup_check(cnf, proof)
        row['depth_two'] = dict(refuted=ok, within_budget=process_time()-start <= CPU_BUDGET,
                                proof_length=len(proof) if ok else 0, work=work)
    return row


def occurrence_copy(seed, *, one_way=False):
    """Link each copied literal to its center by equality or just its forward implication."""
    n = max((abs(l) for c in seed for l in c), default=0)
    raw = []
    for c in seed:
        wide = []
        for l in c:
            n += 1
            literal = n if l > 0 else -n
            if one_way:
                raw.append((-literal, l))
            else:
                raw.extend(((-n, abs(l)), (n, -abs(l))))
            wide.append(literal)
        raw.append(tuple(wide))
    return raw


def spoiled_copy(seed):
    """Append a satisfiable disjoint clause falsified by the bridge-only assignment."""
    first = 1 + max((abs(l) for c in seed for l in c), default=0)
    extra = tuple(range(first, first+3))
    return spoil_last_occurrence_clause([*seed, extra])


def spoil_last_occurrence_clause(seed, *, one_way=False):
    """Choose the last copied clause's signs against the relaxed assignment."""
    raw = occurrence_copy(seed, one_way=one_way)
    cnf, labels = normalize(raw)
    bridges = partition_blocks(cnf, labels, Counter())[-1]
    chosen = solve_outer(bridges, Counter())
    physical = {v: chosen.get(i, False) for i,v in enumerate(labels,1)}
    raw[-1] = tuple(-v if physical[v] else v for v in raw[-1])
    return raw


def binary_graphs():
    edges = list(combinations(range(1,6), 2))
    work = Counter()
    for mask in range(1 << len(edges)):
        graph = tuple((-a,-b) for i,(a,b) in enumerate(edges) if mask & (1 << i))
        hull = boundary_hull(graph, range(1,6), frozenset(), work)
        assert set(hull) == set(graph)
    return dict(graphs=1 << len(edges), ports=5, work=work)


def copy_census():
    clauses = list(product((1,-1), (2,-2), (3,-3)))
    counts = Counter()
    for mask in range(1 << len(clauses)):
        seed = [c for i,c in enumerate(clauses) if mask & (1 << i)]
        sat = any(holds(seed, dict(enumerate(bits,1))) for bits in product((False,True),repeat=3))
        for shuffle in (None, 42):
            source, _ = presentation(occurrence_copy(seed), shuffle) if seed else ([], {})
            work = Counter()
            answer, model = horn_hull_join(source, work)
            assert answer is None or (sat and answer and holds(source,model))
            assert work['hull_clauses'] == 0
            counts[f'{"sat" if sat else "unsat"}_{"unknown" if answer is None else "decided"}'] += 1
        spoiled = spoiled_copy(seed)
        assert oracle(spoiled) == sat
        for answer in (horn_hull_join(spoiled, Counter())[0],
                       projected_block_join(spoiled, Counter(), recovery=recover_binary,
                                            horn_hulls=True)[0]):
            assert answer is None
        counts['spoiled_sat_unknown' if sat else 'spoiled_unsat_unknown'] += 1
    return counts


def archive():
    base = Path('experiments/results/cnf-repairable-binary-core/summary.json')
    reference = json.loads(base.read_bytes())['archive']
    data = REPORT.read_bytes()
    assert reference['archive_sha256'] == sha256(data).hexdigest()
    cases = json.loads(data)['cases']
    certificates = json.loads(CERTIFICATES.read_bytes())
    assert certificates['archive_sha256'] == reference['archive_sha256']
    truth = {r['case']: 'true_labels' in r for r in certificates['sources']}
    records = []
    for last in reference['records']:
        i = last['case']
        source = cases[i]['source']
        record = dict(case=i, previous=last['answer'])
        for mode in ('pairs', 'mixed'):
            work = Counter()
            start = process_time()
            if mode == 'pairs':
                answer, model = horn_hull_join(source, work)
            else:
                answer, model = projected_block_join(source, work, recovery=recover_binary,
                                                     horn_hulls=True)
            within = process_time()-start <= CPU_BUDGET
            if answer is not None:
                assert answer == truth[i]
                if answer:
                    assert holds(source, model)
            if mode == 'mixed' and last['answer'] is not None:
                assert answer == last['answer']
            record[mode] = dict(answer=answer, within_budget=within, work=work)
        records.append(record)
    assert len(records) == 87
    return dict(archive_sha256=reference['archive_sha256'],
                previous_sha256=sha256(base.read_bytes()).hexdigest(), records=records)


def run():
    cycles, irregular, mixed, colors = [], [], [], []
    for size, width, depth in ((3,2,1),(4,2,1),(5,4,2),(6,4,2),(3,8,2),(4,8,2),
                               (3,2,16),(4,2,16)):
        raw, _ = bank_network(size,width,depth)
        for seed in (None,42,917):
            row = measure_source(raw, seed, size%2 == 0, probe=width==2 and depth==1)
            assert row['arms']['previous']['answer'] is None and not row['globally_renamable']
            assert row['arms']['pairs']['answer'] == row['sat']
            assert row['arms']['pairs']['work']['hull_clauses'] == size*width*width
            cycles.append(dict(size=size, width=width, depth=depth, **row))
    for i in range(12):
        for planted in (False, True):
            raw, binary = bank_network(3+i%3, 2+i%4, 1+i%5, i, planted=planted)
            for seed in (None,917):
                row = measure_source(raw, seed, solve_outer(binary, Counter()) is not None)
                assert row['arms']['pairs']['answer'] == row['sat']
                irregular.append(dict(generator=i, planted=planted, **row))
    for size, width, depth, degree in ((3,2,1,3),(4,2,1,3),(5,3,4,3),(6,3,4,3),
                                       (3,2,1,5),(4,2,1,5)):
        raw, _ = bank_network(size,width,depth,charge_degree=degree)
        for seed in (None,42,917):
            probe = size == 3 and degree == 5 and seed is None
            row = measure_source(raw, seed, size%2 == 0, probe=probe)
            assert row['arms']['mixed']['answer'] == row['sat']
            assert all(row['arms'][mode]['answer'] is None for mode in ('previous','pairs'))
            if probe:
                assert not row['depth_two']['refuted']
            mixed.append(dict(size=size, width=width, depth=depth, degree=degree, **row))
    for size, depth in ((3,0),(4,0),(3,5),(4,5)):
        for seed in (None,42,917):
            row = measure_source(protected_colors(size, depth), seed, size==3)
            colors.append(dict(size=size, depth=depth, **row))
    return dict(cpu_budget_per_arm=CPU_BUDGET, cycles=cycles, irregular=irregular, mixed=mixed, colors=colors,
                occurrence_copy=copy_census(), graph_queries=binary_graphs(), archive=archive())


if __name__ == '__main__':
    print(json.dumps(run(), indent=1, sort_keys=True))
