"""Measure the storage needed to finish the fixed e009 block with all caps lifted."""
from collections import Counter
from hashlib import sha256
from itertools import permutations
from pathlib import Path
import subprocess
import sys
from time import perf_counter

from experiments import measure_cnf_local_order as study

io = study.io
local = study.local
PARENT = Path('experiments/results/cnf-local-order')


def inputs(protocol):
    _, source, record = next(row for row in study.panel(io.bound(protocol['panel_protocol']))
                             if row[0] == 'e009')
    seed = study.load_seed(record)
    assert local.stream.check(source, seed)['answer'] is None
    block = io.bound(protocol['audit'])['report']
    return source, seed['prefix'], block['cut'], block['block']


def digest(rows):
    return sha256(io.encode(rows).encode()).hexdigest()


def acquire(source, prefix, cut, block):
    counts = Counter()
    clauses, graph = local.base.boolean.layout(source, counts)
    shared = prefix['messages'][:cut]
    prior_units = sum(1 + len(row) for msg in shared for row in msg['data'])
    cases = []
    for perm in permutations(block):
        order = prefix['order'][:cut] + list(perm) + prefix['order'][cut+len(block):]
        seps, children, buckets = local.base.boolean.prepare(clauses, graph, order, counts)
        messages = list(shared)
        steps = []
        for i in range(cut, cut + len(block)):
            pivot = order[i]
            active, _ = local.base.mixed.cnf_inputs(i, buckets, children, seps, messages, counts)
            parts, pairs, _, debit = local.base.mixed.estimates(active, pivot, counts)
            rows = local.base.clause.project(parts, counts)
            units = sum(1 + len(row) for row in rows)
            steps.append(dict(pivot=pivot, scope=sorted(seps[i]), pairs=pairs, work=debit,
                              rows=len(rows), units=units, sha256=digest(rows)))
            messages.append(dict(kind='clause', data=rows))
        cases.append(dict(order=list(perm), steps=steps,
                          largest_message=max(row['units'] for row in steps),
                          total_units=prior_units + sum(row['units'] for row in steps)))
    return dict(shared_units=prior_units, cases=cases, counts=dict(counts))


def replay(source, prefix, cut, block, data):
    """Build fresh factor buckets and regenerate each message under its recorded unit count."""
    counts = Counter()
    roots, _, prior_units, _ = local.initial_frontier(source, prefix['order'],
                                                      prefix['messages'][:cut], counts)
    assert data['shared_units'] == prior_units
    for perm, case in zip(permutations(block), data['cases'], strict=True):
        assert list(perm) == case['order']
        factors = roots
        for pivot, step in zip(perm, case['steps'], strict=True):
            factors, scope, parts, pairs, _, debit = local.bucket(factors, pivot, counts)
            assert (pivot, sorted(scope), pairs, debit) == (
                step['pivot'], step['scope'], step['pairs'], step['work'])
            rows, info = local.base.bounded_project(parts, step['units'], counts)
            assert rows is not None and info['held_units'] == step['units']
            assert len(rows) == step['rows'] and digest(rows) == step['sha256']
            if scope:
                factors.append(local.factor(scope, rows, counts))
        assert max(s['units'] for s in case['steps']) == case['largest_message']
        assert prior_units + sum(s['units'] for s in case['steps']) == case['total_units']
    return dict(orders=len(data['cases']), projections=sum(len(c['steps']) for c in data['cases']),
                counts=dict(counts))


def run(out):
    out.mkdir()
    protocol = dict(parent=io.binding(PARENT/'checkpoint.json'), manifest=io.binding(PARENT/'manifest.json'),
                    panel_protocol=io.binding(PARENT/'protocol.json'), audit=io.binding(PARENT/'block.json'),
                    sources={str(Path(__file__).relative_to(Path.cwd())):io.sha(__file__)},
                    design='Follow-up on the 24 stopped permutations. Lift all per-order work and storage limits, materialize all four canonical messages and replay each from raw factors. Record exact minima of largest output and cumulative payload independently.')
    io.write(out/'protocol.json', protocol)
    for phase in ('measure', 'check'):
        subprocess.run([sys.executable, '-m', __spec__.name, str(out), phase], check=True)
    cp = io.bound(protocol['parent'])
    assert all(io.sha(f) == h for f, h in io.bound(protocol['manifest'])['artifacts'].items())
    cp['source_fingerprints'].update(protocol['sources'])
    cp.update(parent_checkpoint=protocol['parent'], local_order_storage={
        k:io.binding(out/(k+'.json')) for k in ('protocol','measure','check')})
    io.write(out/'checkpoint.json', cp)
    io.write(out/'manifest.json', dict(artifacts={str(f):io.sha(f) for f in sorted(out.iterdir())}))


if __name__ == '__main__':
    out = Path(sys.argv[1])
    if len(sys.argv) == 2:
        run(out)
    else:
        start = perf_counter()
        protocol = io.load(out/'protocol.json')
        assert all(io.sha(f) == h for f, h in protocol['sources'].items())
        source, prefix, cut, block = inputs(protocol)
        phase = sys.argv[2]
        if phase == 'measure':
            data = acquire(source, prefix, cut, block)
            for metric in ('largest_message', 'total_units'):
                winner = min(data['cases'], key=lambda case: case[metric])
                data['minimum_'+metric] = dict(units=winner[metric], order=winner['order'])
        elif phase == 'check':
            data = replay(source, prefix, cut, block, io.load(out/'measure.json'))
        else:
            raise ValueError(phase)
        io.write(out/(phase+'.json'), dict(data, seconds=perf_counter()-start, rss=io.rss()))
