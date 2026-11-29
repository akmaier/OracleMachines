"""Check whether short subclauses explain the measured e009 overflow."""
import sys
from collections import Counter
from itertools import combinations
from pathlib import Path

from experiments import compare_cnf_lazy_separator as parent
from experiments import cnf_storage_separator as method

FIRST = Path('experiments/results/cnf-storage-separator')


def audit(stop_at_fit=True):
    prior = parent.load(FIRST / 'analysis.json')
    case = next(c for c in prior['first_target_outputs'] if c['id'] == 'e009')
    row = next(r for r in parent.load('experiments/results/cnf-lazy-separator/panel.json') if r['id'] == 'e009')
    run = next(c for c in parent.load(FIRST / 'lazy-0.json')['cases'] if c['id'] == 'e009')
    prefix = parent.read_certificate(run['certificate'])
    assert method.mixed.check(row['source'], prefix)['answer'] is None
    counts = Counter()
    clauses, graph = method.boolean.layout(row['source'], counts)
    order = prefix['order']
    seps, children, buckets = method.boolean.prepare(clauses, graph, order, counts)
    i = len(prefix['messages'])
    active, _ = method.mixed.cnf_inputs(i, buckets, children, seps, prefix['messages'], counts)
    parts = method.clause.partition(active, order[i], counts)
    output = method.clause.project(parts, counts)
    units = sum(1 + len(c) for c in output)
    assert units == case['actual'] and order[i] == case['pivot']
    gap = units - case['available']
    assert gap > 0
    retained_short = {}
    deleted = {}
    saved = lookups = 0
    for j in sorted(range(len(output)), key=lambda j: (len(output[j]), output[j])):
        row = output[j]
        witness = None
        for size in range(1, min(3, len(row) - 1) + 1):
            for candidate in combinations(row, size):
                lookups += 1
                if candidate in retained_short:
                    witness = retained_short[candidate]
                    break
            if witness is not None:
                break
        if witness is None:
            if len(row) <= 3:
                retained_short[row] = j
        else:
            deleted[j] = witness
            saved += len(row) + 1
            if stop_at_fit and saved >= gap:
                break
    # Independent verifier indexes the canonical projection and tests literal
    # inclusion directly. Every witness must survive all simultaneous deletions.
    for j, witness in deleted.items():
        assert witness not in deleted and set(output[witness]) < set(output[j])
    retained = sum(1 + len(row) for j, row in enumerate(output) if j not in deleted)
    assert retained + saved == units
    return dict(case='e009', certificate=run['certificate'], parent_analysis=parent.binding(FIRST/'analysis.json'),
                index=i, pivot=order[i], full_units=units, available=case['available'], gap=gap,
                retained_units=retained, saved_units=saved, fits=retained <= case['available'],
                subset_lookups=lookups, witness_max_size=3, deletions=len(deleted),
                deletion_witness_indices=sorted(deleted.items()), full_projection_counts=counts,
                scope='Offline check after full projection. Each pair indexes a removed clause and its retained strict subclause in sorted canonical output. Units exclude witnesses and checking. The old certificate format requires the full canonical output.')


if __name__ == '__main__':
    out = Path(sys.argv[1])
    data = audit()
    out.mkdir()
    parent.write(out / 'e009.json', data)
    parent.write(out / 'e009-all-short.json', audit(stop_at_fit=False))
    checkpoint = parent.load(FIRST / 'checkpoint.json')
    source = str(Path(__file__).relative_to(Path.cwd()))
    checkpoint['parent_checkpoint'] = parent.binding(FIRST / 'checkpoint.json')
    checkpoint['source_fingerprints'][source] = parent.sha(source)
    checkpoint['storage_subsumption'] = dict(audit=parent.binding(out / 'e009.json'),
                                            all_short=parent.binding(out / 'e009-all-short.json'),
                                            parent_manifest=parent.binding(FIRST / 'manifest.json'))
    parent.write(out / 'checkpoint.json', checkpoint)
    parent.write(out / 'manifest.json', dict(artifacts={str(f):parent.sha(f) for f in sorted(out.iterdir())}))
