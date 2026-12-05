"""Matched two-row, extended and boundary-only comparisons on hidden block relations."""
from collections import Counter
from hashlib import sha256
from itertools import combinations, product
import json
from time import process_time

from experiments.claude_clause_overlap import baseline
from experiments.claude_nested_refutations import refute
from experiments.cnf_binary_block_join import binary_block_join, partition_blocks, solve_outer
from experiments.cnf_binary_block_projection import fold_to_binary, project_binary, projected_block_join
from experiments.cnf_residual_dag import holds, normalize, propagate
from experiments.cnf_weight_hint_families import append_block, formula
from experiments.measure_cnf_binary_block_join import presentation, three_color
from experiments.verify_cnf_frontier_certificates import REPORT

CPU_BUDGET = 10


def masked_cycle(blocks, width, depth, *, cube=False, mixed=False):
    """Two width-bit banks per block. The core requires at least one full bank."""
    stride = 2*width + depth + 1
    raw = []
    for i in range(blocks):
        start = i*stride
        x = start + 2*width+1
        guards = list(range(x+1, x+depth+1))
        if cube:
            cover = list(product(*[(g, -g) for g in guards]))
        else:
            cover = [tuple(-t for t in guards[:j]) + (g,) for j, g in enumerate(guards)]
            cover.append(tuple(-t for t in guards))
        for k in range(1, 2*width+1):
            base = (x if k <= width else -x, start+k)
            raw.extend(base + tail for tail in cover)
            raw.append((-(start+k), -(((i+1) % blocks)*stride+k)))
    if mixed:
        offset = stride * blocks
        append_block(raw, 6, offset)
        raw.append((-1, -(offset+1)))
    return raw


def trial(raw, seed, expected, *, probe=False):
    import z3
    source, _ = presentation(raw, seed)
    x = {abs(l): z3.Bool(f'x{abs(l)}') for c in source for l in c}
    solver = z3.Solver()
    solver.add(formula(source, x))
    assert solver.check() == (z3.sat if expected else z3.unsat)
    results = {}
    for mode in ('rows', 'fold_only', 'hybrid', 'explicit'):
        work = Counter()
        start = process_time()
        if mode == 'rows':
            sat, model = binary_block_join(source, work)
        else:
            sat, model = projected_block_join(source, work, materialize=mode=='explicit',
                                              allow_rows=mode!='fold_only')
        assert sat is None or sat == expected
        if sat:
            assert model.keys() == x.keys() and holds(source, model)
        results[mode] = dict(answer=sat, work=work,
                             within_cpu_budget=process_time()-start <= CPU_BUDGET)
    row = dict(seed=seed, sat=expected, variables=len(x), clauses=len(source),
               literals=sum(map(len, source)), arms=results, seven_roots=baseline(source)[0])
    if probe:
        cnf, _ = normalize(source)
        work = Counter()
        ok, _ = refute(cnf, 2, work)
        assert not ok
        row.update(nested_refuted=ok, nested_work=work)
    return row


def protected_colors(size, depth):
    """Mask every positive color choice; keep all internal and edge exclusions unchanged."""
    raw = []
    for c in three_color(size, combinations(range(size), 2)):
        if len(c) == 2:
            raw.append(c)
            continue
        vertex = (c[0]-1)//3
        start = 3*size+vertex*depth+1
        guards = range(start, start+depth)
        raw.extend(c+tail for tail in product(*[(g, -g) for g in guards]))
    return raw


def boundary_checks(width, depth, seed):
    source, mapping = presentation(masked_cycle(3, width, depth), seed)
    cnf, labels = normalize(source)
    local_id = {v: i for i,v in enumerate(labels, 1)}
    signed = [local_id[abs(mapping[v])] * (1 if mapping[v] > 0 else -1)
              for v in range(1, 2*width+1)]
    work = Counter()
    owner, _, internal, ports, _ = partition_blocks(cnf, labels, work)
    group = owner[abs(signed[0])]
    core = fold_to_binary(internal[group], work)
    explicit = project_binary(core, ports[group], work)
    assert set(explicit) == {tuple(sorted((a, b))) for a in signed[:width] for b in signed[width:]}
    if width <= 4:
        vectors = product((False, True), repeat=2*width)
    else:
        # Unique falsifier for each mandatory binary clause and all one-bit repairs.
        n = 2*width
        excluded = [{i, j} for i in range(width) for j in range(width, n)]
        vectors = [tuple(k not in off for k in range(n)) for off in [set(), *({i} for i in range(n)), *excluded]]
    accepted = checked = 0
    for bits in vectors:
        pins = tuple((l if bit else -l,) for l, bit in zip(signed, bits))
        model = solve_outer(core + pins, work)
        expected = all(bits[:width]) or all(bits[width:])
        assert (model is not None) == expected
        if expected:
            assert holds(internal[group], model) and holds(pins, model)
            accepted += 1
        checked += 1
    return dict(width=width, depth=depth, seed=seed, checked=checked, extended=accepted)


def horn_projection(seed, n):
    # Two selection bits per SAT variable, and three mandatory flags.
    ports = tuple(range(1, 2*n+4))
    flags = ports[-3:]
    clauses = [(-a, -(a+1)) for a in range(1, 2*n+1, 2)]
    hits = []
    next_id = ports[-1]+1
    for clause in seed:
        hit = next_id
        next_id += 1
        hits.append(hit)
        for lit in clause:
            selection = 2*abs(lit) - int(lit > 0)
            clauses.append((-selection, hit))
    accumulator = flags[0]
    for v in [*flags[1:], *hits]:
        clauses.append((-accumulator, -v, next_id))
        accumulator = next_id
        next_id += 1
    clauses.append((-accumulator,))
    return ports, clauses


def check_visible_ports(ports, raw, expected, seed):
    variables = sorted(set(ports) | {abs(l) for c in raw for l in c})
    anchor = variables[-1]+1
    wired = raw + [(anchor,)] + [(-v, -w, anchor) for v,w in zip(variables, variables[1:])]
    wired.extend((p, -(anchor+1+i)) for i,p in enumerate(ports))
    changed, mapping = presentation(wired, seed)
    cnf, labels = normalize(changed)
    _, _, _, boundaries, _ = partition_blocks(cnf, labels, Counter())
    physical = {abs(mapping[v]) for v in ports}
    assert sum({labels[v-1] for v in boundary} == physical for boundary in boundaries) == 1
    for bits in product((False, True), repeat=len(ports)):
        # Horn propagation runs in the original signing.
        pins = [(v if bit else -v,) for v, bit in zip(ports, bits)]
        assert (propagate(wired+pins, Counter())[2] is None) == (bits in expected)


def hardness_controls():
    possible = [(sign*i,) for i in (1, 2) for sign in (-1, 1)]
    possible.extend(product((1, -1), (2, -2)))
    totals = Counter()
    for mask in range(1 << len(possible)):
        seed = [c for i, c in enumerate(possible) if mask & (1 << i)]
        ports, raw = horn_projection(seed, 2)
        assert all(len(c) <= 3 and sum(l > 0 for l in c) <= 1 for c in raw)
        sat = any(holds(seed, dict(enumerate(bits, 1))) for bits in product((False, True), repeat=2))
        actual, consistent = set(), set()
        for bits in product((False, True), repeat=len(ports)):
            pins = [(v if bit else -v,) for v, bit in zip(ports, bits)]
            formula_with_pins = raw + pins
            model, _, conflict = propagate(formula_with_pins, Counter())
            if conflict is None:
                assert holds(formula_with_pins, model)
                actual.add(bits)
            if not ((bits[0] and bits[1]) or (bits[2] and bits[3])):
                consistent.add(bits)
        assert actual <= consistent
        for i, j in combinations(range(len(ports)), 2):
            assert {(r[i], r[j]) for r in actual} == {(r[i], r[j]) for r in consistent}
        assert (actual != consistent) == sat
        if sat:
            bad = next(iter(consistent - actual))
            assert all(bad[-3:])
            for k in range(3):
                witness = list(bad)
                witness[-1-k] = False
                assert tuple(witness) in actual
        if mask in (0, 3, 73, 255):
            check_visible_ports(ports, raw, actual, 917)
            totals['wired_pin_tests'] += 2**len(ports)
        totals['sat_seeds' if sat else 'unsat_seeds'] += 1
        totals['pinned_extension_tests'] += 2**len(ports)
    return totals


def archive():
    data = REPORT.read_bytes()
    report = json.loads(data)
    rows = []
    for r in report['records']:
        if r['mode'] != 'polarity' or r['discovery']['summary']['closed']:
            continue
        cnf = report['cases'][r['case']]['source']
        row = dict(case=r['case'], archived_answer=r['answer'])
        for name, run in (('rows', binary_block_join), ('hybrid', projected_block_join)):
            work = Counter()
            start = process_time()
            answer, model = run(cnf, work)
            assert answer is None or answer is r['answer']
            if answer:
                assert holds(cnf, model)
            row[name] = dict(answer=answer, work=work,
                             within_cpu_budget=process_time()-start <= CPU_BUDGET)
        assert row['rows']['answer'] is None or row['hybrid']['answer'] is row['rows']['answer']
        rows.append(row)
    assert len(rows) == 87
    return dict(sha256=sha256(data).hexdigest(), records=rows)


def measure():
    rows = []
    for blocks, width, depth, cube, mixed in (
            (3, 2, 1, False, False), (4, 2, 1, False, False),
            (3, 8, 1, False, False), (4, 16, 1, False, False),
            (5, 2, 8, False, False), (6, 2, 12, False, False),
            (15, 2, 2, False, False), (16, 2, 2, False, False),
            (3, 2, 5, True, False), (4, 2, 5, True, False),
            (3, 3, 2, False, True), (4, 3, 2, False, True)):
        raw = masked_cycle(blocks, width, depth, cube=cube, mixed=mixed)
        for seed in (None, 42, 917):
            row = trial(raw, seed, blocks % 2 == 0, probe=cube and blocks==3)
            arms = row['arms']
            assert arms['rows']['answer'] is None
            assert (arms['fold_only']['answer'] is None) == mixed
            for name in ('hybrid', 'explicit'):
                work = arms[name]['work']
                assert arms[name]['answer'] == row['sat'] and work['binary_blocks'] == blocks
                assert work.get('row_blocks', 0) == int(mixed)
                assert work['max_fold_rounds'] == depth
                assert work['relation_clauses'] == blocks * (width**2 if name=='explicit' else 2*width)
            rows.append(dict(blocks=blocks, bank_width=width, fold_depth=depth,
                             guards='cube' if cube else 'chain', mixed=mixed, **row))
    controls = []
    for size in (3, 4):
        for depth in (0, 5):
            for seed in (None, 42, 917):
                row = trial(protected_colors(size, depth), seed, size==3, probe=depth>0)
                assert all(r['answer'] is None for r in row['arms'].values())
                controls.append(dict(clique=size, guard_bits=depth, **row))
    return dict(cpu_budget_per_join_arm_seconds=CPU_BUDGET, cycles=rows,
                three_color_controls=controls, horn_controls=hardness_controls(), archive=archive(),
                boundary_checks=[boundary_checks(p, d, seed) for p,d in ((2, 1), (3, 5), (4, 2), (16, 1))
                                 for seed in (None, 42, 917)])


if __name__ == '__main__':
    print(json.dumps(measure(), sort_keys=True, indent=1))
