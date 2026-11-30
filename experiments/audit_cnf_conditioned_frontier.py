"""Check whether clause storage alone blocks every single-selector order of five pivots."""
from collections import Counter
from hashlib import sha256
from itertools import permutations, product
from pathlib import Path
import subprocess
import sys
from time import perf_counter

from experiments import measure_cnf_conditioned_projection as panel

io = panel.io
method = panel.method
PARENT = Path('experiments/results/cnf-conditioned-projection')
OFFLINE_LIMIT = 10**18


def inputs(protocol):
    spec = io.bound(protocol['panel_protocol'])
    _, source, incumbent = next(row for row in panel.prior.panel(io.bound(spec['old_protocol']))
                                if row[0] == 'e009')
    prefix, _ = panel.prepare(panel.prior.load_seed(incumbent))
    cut = method.checked_cut(source, prefix)
    return source, prefix, prefix['order'][cut:cut+5]


def digest(proof):
    return sha256(io.encode(proof).encode()).hexdigest()


def measure(source, prefix, target):
    cases = []
    for order in permutations(target):
        plan = list(order)
        proof, limited = method.build(source, prefix, plan)
        relaxed, storage = method.build(source, prefix, plan, work_limit=OFFLINE_LIMIT,
                                       pair_limit=OFFLINE_LIMIT)
        cases.append(dict(plan=plan, limited=limited, storage=storage, limited_hash=digest(proof),
                          storage_hash=digest(relaxed)))
    full, usage = method.build(source, prefix, target, pair_limit=OFFLINE_LIMIT,
                               work_limit=OFFLINE_LIMIT, storage_limit=OFFLINE_LIMIT)
    verdict, branches = method.check(source, prefix, full)
    return dict(cases=cases, natural_uncapped=dict(usage=usage, proof_hash=digest(full),
                answer=verdict['answer'], branch_sizes=list(map(len, branches))))


def independent_step(branches, pivot, capacity, counts):
    """Stream ordinary per-branch resolvents, charging each distinct delta row on first insertion."""
    neutral = [{row for row in branch if pivot not in row and -pivot not in row} for branch in branches]
    masks = {}
    units = 1
    if units > capacity:
        return None, None, units
    for i, branch in enumerate(branches):
        positive = [set(row)-{pivot} for row in sorted(branch) if pivot in row]
        negative = [set(row)-{-pivot} for row in sorted(branch) if -pivot in row]
        for left, right in product(positive, negative):
            counts['branch_pairs_visited'] += 1
            clause = left | right
            if any(-v in clause for v in clause):
                continue
            row = tuple(sorted(clause))
            if row in neutral[i]:
                continue
            if row not in masks:
                units += 2 + len(row)
                if units > capacity:
                    return None, None, units
            masks[row] = masks.get(row, 0) | (1 << i)
    delta = [[masks[row], *row] for row in sorted(masks)]
    for row, mask in masks.items():
        for i in range(2):
            if mask & (1 << i):
                neutral[i].add(row)
    return neutral, delta, units


def verify(source, prefix, target, data):
    counts = Counter()
    rows, _ = method.owned_residual(source, prefix, len(prefix['messages']))
    inherited = sum(1+len(c) for msg in prefix['messages'] for c in msg['data'])
    checks = []
    for plan, case in zip(permutations(target), data['cases'], strict=True):
        assert list(plan) == case['plan']
        branches = [method.branch_residual(rows, plan[0], bit) for bit in (False, True)]
        stored = inherited + 2 + sum(2+len(c) for c in branches[0] | branches[1])
        proof = dict(format=method.FORMAT, selector=plan[0], steps=[])
        for pivot in plan[1:]:
            new, delta, units = independent_step(branches, pivot, method.base.lazy.MESSAGE_LIMIT-stored, counts)
            if new is None:
                assert stored + units > method.base.lazy.MESSAGE_LIMIT
                checks.append(dict(plan=plan, pivot=pivot, retained=stored, delta_lower_bound=units))
                break
            branches = new
            stored += units
            proof['steps'].append(dict(pivot=pivot, adds=delta))
        report = case['storage']
        assert report['stop'] == 'storage' and stored == report['stored']
        assert report['completed'] == 1 + len(proof['steps']) < len(plan)
        assert digest(proof) == case['storage_hash'] == case['limited_hash']
    assert len(checks) == len(data['cases'])
    # Uncapped natural path, independently rebuild its complete delta and cost.
    branches = [method.branch_residual(rows, target[0], bit) for bit in (False, True)]
    total = inherited + 2 + sum(2+len(c) for c in branches[0] | branches[1])
    proof = dict(format=method.FORMAT, selector=target[0], steps=[])
    for pivot in target[1:]:
        branches, delta, units = independent_step(branches, pivot, OFFLINE_LIMIT, counts)
        total += units
        proof['steps'].append(dict(pivot=pivot, adds=delta))
    expected = data['natural_uncapped']
    assert total == expected['usage']['stored'] and digest(proof) == expected['proof_hash']
    return dict(stops=checks, counts=dict(counts), full_natural_units=total)


def run(out):
    out.mkdir()
    protocol = dict(parent=io.binding(PARENT/'checkpoint.json'), panel_protocol=io.binding(PARENT/'protocol.json'),
                    manifest=io.binding(PARENT/'manifest.json'),
                    sources={str(Path(__file__).relative_to(Path.cwd())):io.sha(__file__)},
                    design='Post-panel e009 diagnosis. Enumerate all 120 ordered choices of one selector and four resolution pivots for the same five-variable set. Lift pair and work gates and retain the original 200,000-unit payload cap. Independently recompute exact accepted branch deltas and enough distinct next rows to exceed remaining storage. Finish the natural order without the storage cap.')
    io.write(out/'protocol.json', protocol)
    for phase in ('measure', 'verify'):
        subprocess.run([sys.executable, '-m', __spec__.name, str(out), phase], check=True)
    cp = io.bound(protocol['parent'])
    assert all(io.sha(f) == h for f,h in io.bound(protocol['manifest'])['artifacts'].items())
    cp['source_fingerprints'].update(protocol['sources'])
    cp.update(parent_checkpoint=protocol['parent'], conditioned_frontier={
        k:io.binding(out/(k+'.json')) for k in ('protocol','measure','verify')})
    io.write(out/'checkpoint.json', cp)
    io.write(out/'manifest.json', dict(artifacts={str(f):io.sha(f) for f in sorted(out.iterdir())}))


if __name__ == '__main__':
    out = Path(sys.argv[1])
    if len(sys.argv) == 2:
        run(out)
    else:
        start = perf_counter()
        spec = io.load(out/'protocol.json')
        assert all(io.sha(f) == h for f,h in spec['sources'].items())
        source, prefix, target = inputs(spec)
        phase = sys.argv[2]
        if phase == 'measure':
            result = measure(source, prefix, target)
        elif phase == 'verify':
            result = verify(source, prefix, target, io.load(out/'measure.json'))
        else:
            raise ValueError(phase)
        io.write(out/(phase+'.json'), dict(result, seconds=perf_counter()-start, rss=io.rss()))
