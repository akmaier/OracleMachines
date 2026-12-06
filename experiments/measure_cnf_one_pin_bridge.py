"""Measure one discovered split on guarded occurrence copies and archived raw CNFs."""
from collections import Counter
from hashlib import sha256
from itertools import combinations, product
import json
from pathlib import Path
from time import process_time

from experiments.claude_nested_refutations import refute
from experiments.cnf_affine_boundary_panel import parity
from experiments.cnf_block_forest_join import bridge_message_join, bridge_portfolio
from experiments.cnf_multiblock_equivalence import discover_all
from experiments.cnf_one_pin_bridge import branch, one_pin_bridge, unit_closure
from experiments.cnf_residual_dag import components, holds, normalize
from experiments.measure_cnf_binary_block_join import presentation
from experiments.measure_cnf_binary_block_projection import CPU_BUDGET
from experiments.measure_cnf_horn_boundary_hull import occurrence_copy, oracle, spoil_last_occurrence_clause, spoiled_copy
from experiments.verify_cnf_frontier_certificates import CERTIFICATES, REPORT

PREVIOUS = Path('experiments/results/cnf-block-forest-join/summary.json')


def guarded_network(banks, degree, sat, *, one_way=False):
    # Every pair of centers is private to one bank. All banks share center 1.
    seed = []
    leaves = []
    for i in range(2 * banks):
        a, b = 2 + 2*i, 3 + 2*i
        gate = 1 if i % 2 == 0 else -1
        clause = (gate, -a, -b)
        seed.extend((clause, clause))
        leaves.extend(((a, sat and gate < 0), (b, False)))
    cnf = occurrence_copy(seed, one_way=one_way)
    last = max(abs(l) for c in cnf for l in c)
    for center, charge in leaves:
        y = last + 1
        cnf.append((center, y))
        if degree == 0:
            cnf.append((y if charge else -y,))
            last = y
            continue
        edges = {e: y+j+1 for j,e in enumerate(combinations(range(degree+1),2))}
        last = y + len(edges)
        for v in range(degree+1):
            incident = [var for edge,var in edges.items() if v in edge]
            if v == 0:
                incident.append(y)
            cnf.extend(parity(incident, int(v == 1 and charge)))
    return cnf


def hard_copy(seed, locks):
    names = {abs(l) for c in seed for l in c}
    first = max(names, default=0) + 1
    triples = [tuple(range(first+3*i, first+3*i+3)) for i in range(locks)]
    last = first + 3*locks
    free = tuple(range(last, last+3))
    hub = last+3
    names.update(range(first, hub))
    connectors = [(hub, v, hub+i) for i, v in enumerate(sorted(names), 1)]
    return spoil_last_occurrence_clause([*seed, *triples, *triples, *connectors, free], one_way=True)


def timed(raw, truth, solver, **opts):
    work = Counter()
    start = process_time()
    answer, model = solver(raw, work, **opts)
    within = process_time() - start <= CPU_BUDGET
    assert answer is None or answer == truth
    if answer:
        assert holds(raw, model) and set(model) == {abs(l) for c in raw for l in c}
    return dict(answer=answer, within_budget=within, work=work)


def archive():
    base_bytes = PREVIOUS.read_bytes()
    base = json.loads(base_bytes)['archive']
    data = REPORT.read_bytes()
    cert = json.loads(CERTIFICATES.read_bytes())
    assert sha256(data).hexdigest() == base['archive_sha256'] == cert['archive_sha256']
    cases = json.loads(data)['cases']
    truth = {row['case']: 'true_labels' in row for row in cert['sources']}
    rows = []
    for old in base['records']:
        i = old['case']
        raw = cases[i]['source']
        previous = old['union_answer']
        row = dict(case=i, sat=truth[i], previous=previous,
                   previous_within_budget=old['union_within_budget'])
        for key, split, quotient in (('zero', False, False), ('baseline', False, True),
                                     ('one', True, False), ('union', True, True)):
            row[key] = timed(raw, truth[i], one_pin_bridge, split=split, quotient=quotient)
        assert previous is None or previous == row['zero']['answer'] == row['one']['answer']
        rows.append(row)
    assert len(rows) == len(truth) == 87
    return dict(archive_sha256=base['archive_sha256'], previous_sha256=sha256(base_bytes).hexdigest(),
                records=rows)


def census():
    counts = Counter()
    work = Counter()
    examples = []
    cube = list(product((1, -1), (2, -2), (3, -3)))
    for mask in range(256):
        seed = [c for i, c in enumerate(cube) if mask & (1 << i)]
        sat = any(holds(seed, dict(enumerate(bits, 1))) for bits in product((False, True), repeat=3))
        previous_image = spoiled_copy([*seed, *seed, (4, 5, 6), (4, 5, 6)])
        for label, raw in (('previous_image', previous_image), ('connected_image', hard_copy(seed, 2))):
            assert oracle(raw) == sat
            result = timed(raw, sat, one_pin_bridge)
            answer, meter = result['answer'], result['work']
            assert result['within_budget']
            if label == 'connected_image':
                assert len(components(raw, Counter())) == 1
                assert discover_all(normalize(raw)[0], Counter()) is None
                assert answer is None and meter['tested_pivots'] == meter['eligible_pivots']
                assert meter['core_width_declines'] == 1 + 2 * meter['tested_pivots']
            else:
                plain = timed(raw, sat, one_pin_bridge, quotient=False)
                assert plain['within_budget']
                status = 'open' if plain['answer'] is None else 'decided'
                counts[f'previous_without_quotient_{"sat" if sat else "unsat"}_{status}'] += 1
            counts[f'{label}_{"sat" if sat else "unsat"}_{"open" if answer is None else "decided"}'] += 1
            work[f'{label}_pivots'] += meter['tested_pivots']
            work[f'{label}_branches'] += meter['branch_calls']
            if mask in (0, 255):
                examples.append(dict(mask=mask, image=label, answer=answer, work=meter))
    return dict(counts=counts, work=work, examples=examples)


def panel():
    rows = []
    for banks, degree, decoys in ((1,0,0), (1,3,0), (3,3,0), (8,3,0), (1,4,0),
                                  (1,5,0), (2,3,3), (3,4,5)):
        for truth, one_way in product((False, True), repeat=2):
            raw = guarded_network(banks, degree, truth, one_way=one_way)
            # A true decoy extends any original model along its private spokes.
            # Attach it to an existing center so the withheld graph stays connected.
            last = max(abs(l) for c in raw for l in c)
            for i in range(decoys):
                decoy = last + 1
                raw.append((2+i, decoy))
                for j in range(10*banks):
                    raw.append((decoy, decoy+j+1))
                last = decoy+10*banks
            for seed in (None, 42, 917):
                source, mapping = presentation(raw, seed)
                assert oracle(source) == truth
                direct = timed(source, truth, bridge_portfolio)
                baseline = timed(source, truth, one_pin_bridge, split=False)
                zero = timed(source, truth, one_pin_bridge, split=False, quotient=False)
                one = timed(source, truth, one_pin_bridge, quotient=False)
                combined = timed(source, truth, one_pin_bridge)
                assert one['within_budget'] and one['answer'] == truth
                cnf, labels = normalize(source)
                pivot = labels.index(abs(mapping[1])) + 1
                slices = []
                for value in (False, True):
                    work = Counter()
                    ans, _ = branch(cnf, pivot, value, work)
                    assert ans is not None
                    slices.append(dict(answer=ans, work=work))
                assert any(s['answer'] for s in slices) == truth
                row = dict(banks=banks, degree=degree, decoys=decoys, seed=seed, sat=truth, one_way=one_way,
                           variables=len(labels), clauses=len(source), direct=direct, zero=zero,
                           baseline=baseline, one=one, union=combined, known_pivot=slices)
                if (banks, degree, decoys, truth, seed) == (1,4,0,False,None):
                    work = Counter()
                    start = process_time()
                    ok, _ = refute(cnf, 2, work)
                    assert not ok
                    row['depth_two'] = dict(refuted=ok, work=work, within_budget=process_time()-start<=CPU_BUDGET)
                rows.append(row)
    return rows


def depth_panel():
    """Keep the maximum cyclic port count at three and vary the number of copies."""
    rows = []
    for copies in (1, 2, 4, 6):
        triples = [tuple(range(3*i+1, 3*i+4)) for i in range(copies)]
        raw = occurrence_copy(triples + triples)
        work = Counter()

        def replay(residual, depth):
            answer, _ = bridge_message_join(residual, work)
            if answer is not None:
                assert answer and depth == copies
                work['completed_leaves'] += 1
                return
            work['split_nodes'] += 1
            for value in (False, True):
                fixed, child = unit_closure(residual, {triples[depth][0]: value}, work)
                assert fixed is not None
                replay(child, depth + 1)

        replay(raw, 0)
        assert work['completed_leaves'] == 2**copies and work['peak_core_ports'] == 3
        # In this arm the root components are discovered and no pivot is supplied.
        separate = Counter()
        groups = components(raw, separate)
        for group in groups:
            for pivot in sorted({abs(l) for c in group for l in c}):
                separate['tested_pivots'] += 1
                left, _ = branch(group, pivot, False, separate)
                right, _ = branch(group, pivot, True, separate)
                if left is True and right is True:
                    break
            else:
                raise ValueError('No two-sided pivot in a lock component')
        assert len(groups) == copies
        rows.append(dict(copies=copies, supplied_global_order=work, component_search=separate))
    return rows


if __name__ == '__main__':
    print(json.dumps(dict(cpu_budget_per_arm=CPU_BUDGET, panel=panel(), depth=depth_panel(), archive=archive(),
                          census=census()), indent=1, sort_keys=True))
