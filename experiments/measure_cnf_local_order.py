"""Run python3 -m experiments.measure_cnf_local_order NEW_OUTPUT_DIRECTORY."""
from collections import Counter
from itertools import permutations
from pathlib import Path
import json
import subprocess
import sys
from time import perf_counter
from unittest.mock import patch

from experiments import cnf_local_order as local
from experiments import measure_cnf_stream_subsumption as historical
from solver.test_cnf_local_order import truth_audit

io = historical.io
PARENT = Path('experiments/results/cnf-stream-interaction')
STREAM = Path('experiments/results/cnf-stream-subsumption')
FILES = ['experiments/cnf_local_order.py', 'experiments/measure_cnf_local_order.py',
         'solver/test_cnf_local_order.py']
ARMS = {'fixed': 1, 'local': local.WINDOW}


def panel(protocol):
    rows = io.bound(protocol['panel'])['cases']
    for r, prior in zip(historical.panel(), rows, strict=True):
        assert r['id'] == prior['id']
        yield r['id'], r['source'], prior


def load_seed(prior):
    prefix = io.read_certificate(prior['prefix'])
    if prefix is None:
        assert prior['suffix'] is None
        return None
    return dict(format=local.stream.FORMAT, prefix=prefix,
                suffix=io.read_certificate(prior['suffix']) if prior['suffix'] else [])


def seed_result(source, seed):
    if seed is None:
        return dict(answer=None, model=None)
    return local.stream.check(source, seed)


def worker(out, arm, repeat, protocol):
    start = perf_counter()
    cases = []
    for name, source, prior in panel(protocol):
        if prior['verdict']['answer'] is not None:
            continue
        t = perf_counter()
        seed = load_seed(prior)
        loaded = perf_counter() - t
        t = perf_counter()
        proof, diag = local.retry(source, seed, window=ARMS[arm])
        discovery = perf_counter() - t
        t = perf_counter()
        ref = None
        if proof is not None:
            cut = diag['shared']['length']
            tail = dict(after=cut, order=proof['order'], messages=proof['messages'][cut:])
            ref = historical.persist(out / (arm+'-'+name+'.json.gz'), tail)
        kept = perf_counter() - t
        cases.append(dict(id=name, tail=ref, diag=diag, load=loaded,
                          discovery=discovery, persistence=kept))
    io.write(out/f'{arm}-{repeat}.json', dict(cases=cases, seconds=perf_counter()-start, rss=io.rss()))


def independent_block(source, seed, report):
    """Replay every full order with source-owned native buckets and full in-memory resolution."""
    base = local.base
    counts = Counter()
    clauses, graph = base.boolean.layout(source, counts)
    prefix = seed['prefix']
    cut = report['cut']
    block = report['block']
    nodes = {tuple(node['path']): node for node in report['nodes']}
    seen = set()
    totals = Counter()
    for perm in permutations(block):
        order = prefix['order'][:cut] + list(perm) + prefix['order'][cut+len(block):]
        seps, children, buckets = base.boolean.prepare(clauses, graph, order, counts)
        msgs = []
        spent = stored = 0
        for i, pivot in enumerate(order[:cut+len(block)]):
            active, _ = base.mixed.cnf_inputs(i, buckets, children, seps, msgs, counts)
            parts, pairs, _, work = base.mixed.estimates(active, pivot, counts)
            if i < cut:
                msg = prefix['messages'][i]
            else:
                path = perm[:i-cut+1]
                node = nodes[path]
                seen.add(path)
                assert (node['pairs'], node['work_bound'], node['work_before'], node['stored_before']) == (
                    pairs, work, spent, stored)
                if pairs > base.lazy.PAIR_LIMIT or spent + work > base.lazy.WORK_LIMIT:
                    assert node['stop'] == 'pair-or-work-limit'
                    totals[node['stop']] += 1
                    break
                rows = base.clause.project(parts, counts)
                units = sum(1+len(row) for row in rows)
                if stored + units > base.lazy.MESSAGE_LIMIT:
                    assert node['stop'] == 'actual-storage-limit'
                    totals[node['stop']] += 1
                    break
                assert 'stop' not in node and node['stored_after'] == stored + units
                msg = dict(kind='clause', data=[list(row) for row in rows])
            msgs.append(msg)
            spent += work
            stored += sum(1 + len(row) for row in msg['data'])
            if i >= cut and ([] in msg['data'] or i == cut+len(block)-1):
                totals['covered_orders'] += 1
                break
    assert seen == nodes.keys()
    assert all(totals[k] == report['totals'].get(k, 0) for k in
               ('covered_orders', 'actual-storage-limit', 'pair-or-work-limit'))
    return dict(outcomes=totals, nodes=len(seen), pairs_recomputed=counts['clause_resolution_pairs'])


def replay(out, protocol):
    start = perf_counter()
    retry_time = Counter()
    results = Counter()
    cases = {arm: {c['id']: c for c in io.load(out/(arm+'-0.json'))['cases']} for arm in ARMS}
    with patch.object(local, 'retry', side_effect=AssertionError), \
         patch.object(local, 'block_audit', side_effect=AssertionError), \
         patch.object(local, 'bucket', side_effect=AssertionError), \
         patch.object(local, 'score', side_effect=AssertionError):
        for name, source, prior in panel(protocol):
            seed = load_seed(prior)
            verdict = seed_result(source, seed)
            assert json.loads(io.encode(verdict)) == prior['verdict']
            answer = verdict['answer']
            if answer is None:
                for arm in ARMS:
                    case = cases[arm][name]
                    if not case['tail']:
                        continue
                    t = perf_counter()
                    delta = io.read_certificate(case['tail'])
                    prefix = seed['prefix']
                    cut = delta['after']
                    assert cut == case['diag']['shared']['length']
                    assert delta['order'][:cut] == prefix['order'][:cut]
                    proof = dict(format=local.base.mixed.FORMAT, empty=False, order=delta['order'],
                                 messages=prefix['messages'][:cut] + delta['messages'])
                    assert len(proof['messages']) == case['diag']['completed']
                    val = local.base.mixed.check(source, proof)['answer']
                    assert val is case['diag']['answer']
                    if val is not None:
                        assert answer is None or answer is val
                        answer = val
                    retry_time[arm] += perf_counter() - t
            results[str(answer)] += 1
    io.write(out/'replay.json', dict(answers=results, retry_seconds=retry_time,
                                     total_seconds=perf_counter()-start, rss=io.rss()))


def audit(out, protocol):
    for name, source, prior in panel(protocol):
        if name == 'e009':
            seed = load_seed(prior)
            t = perf_counter()
            report, leaves = local.block_audit(source, seed)
            construction = perf_counter() - t
            # Every accepted edge was checked by the native checker inside block_audit.
            t = perf_counter()
            independent = independent_block(source, seed, report)
            io.write(out/'block.json', dict(id=name, report=report, leaf_paths=[p for p,_ in leaves],
                     construction_seconds=construction, independent=independent,
                     independent_seconds=perf_counter()-t, rss=io.rss()))
            return
    raise ValueError('Missing e009')


def summarize(out):
    arms = {}
    cases = {}
    for arm in ARMS:
        runs = [io.load(out/f'{arm}-{r}.json') for r in (0, 1)]
        for a, b in zip(*(r['cases'] for r in runs), strict=True):
            assert all(a[k] == b[k] for k in ('id', 'tail', 'diag'))
        cases[arm] = runs[0]['cases']
        arms[arm] = dict(seconds=[r['seconds'] for r in runs], rss=max(r['rss'] for r in runs),
                    stop=Counter(c['diag']['reason'] for c in cases[arm]),
                    phase_means={k:sum(sum(c[k] for c in r['cases']) for r in runs)/2
                                 for k in ('load', 'discovery', 'persistence')},
                    gzip_bytes=sum(Path(c['tail']['path']).stat().st_size for c in cases[arm] if c['tail']))
    changes = []
    for a, b in zip(cases['fixed'], cases['local'], strict=True):
        assert a['id'] == b['id']
        if not a['tail']:
            assert not b['tail'] and a['diag'] == b['diag']
            continue
        x, y = a['diag'], b['diag']
        assert x['shared'] == y['shared']
        changes.append(dict(id=a['id'], depth=[x['completed'], y['completed']],
                original_prefix=y['original_prefix_completed'], fixed_ranks=x['newly_eliminated_ranks'],
                local_ranks=y['newly_eliminated_ranks'],
                factor_units=[x['remaining_factor_units'], y['remaining_factor_units']]))
    deeper = [r for r in changes if r['depth'][1] > r['depth'][0]]
    comparison = dict(eligible=len(changes), deeper=len(deeper),
                      equal_depth=sum(r['depth'][0] == r['depth'][1] for r in changes),
                      smaller_frontier=sum(r['factor_units'][1] < r['factor_units'][0] for r in changes),
                      deeper_and_smaller=sum(r['factor_units'][1] < r['factor_units'][0] for r in deeper),
                      deeper_containing_fixed=sum(r['original_prefix'] >= r['depth'][0] for r in deeper))
    return dict(arms=arms, changes=changes, comparison=comparison, truth=truth_audit())


def run(out):
    out.mkdir()
    protocol = dict(sources={f:io.sha(f) for f in FILES}, parent=io.binding(PARENT/'checkpoint.json'),
                    manifests=[io.binding(folder/'manifest.json') for folder in (PARENT, STREAM)],
                    panel=io.binding(STREAM/'stream-0.json'), windows=ARMS, rewind=local.REWIND,
                    pair_limit=local.base.lazy.PAIR_LIMIT, work_limit=local.base.lazy.WORK_LIMIT,
                    storage_limit=local.base.lazy.MESSAGE_LIMIT, selection_limit=local.SELECTION_LIMIT,
                    design='All unresolved inputs in the frozen stream panel. Two counterbalanced clause-only retries from the same checked prefix. Audit all permutations of the first four original remaining variables on e009.')
    io.write(out/'protocol.json', protocol)
    for r, arms in enumerate((list(ARMS), list(reversed(ARMS)))):
        for arm in arms:
            subprocess.run([sys.executable, '-m', __spec__.name, str(out), 'worker', arm, str(r)], check=True)
    for phase in ('replay', 'audit'):
        subprocess.run([sys.executable, '-m', __spec__.name, str(out), phase], check=True)
    io.write(out/'analysis.json', summarize(out))
    cp = io.bound(protocol['parent'])
    for ref in protocol['manifests']:
        assert all(io.sha(f)==h for f,h in io.bound(ref)['artifacts'].items())
    cp['source_fingerprints'].update(protocol['sources'])
    assert all(io.sha(f)==h for f,h in cp['source_fingerprints'].items())
    cp.update(parent_checkpoint=protocol['parent'], local_order={
        k:io.binding(out/(k+'.json')) for k in ('protocol','analysis','replay','block')})
    io.write(out/'checkpoint.json', cp)
    io.write(out/'manifest.json', dict(artifacts={str(f):io.sha(f) for f in sorted(out.iterdir())}))


if __name__ == '__main__':
    target = Path(sys.argv[1])
    if len(sys.argv) == 2:
        run(target)
    else:
        spec = io.load(target/'protocol.json')
        assert all(io.sha(f) == h for f, h in spec['sources'].items())
        phase = sys.argv[2]
        if phase == 'worker':
            worker(target, sys.argv[3], int(sys.argv[4]), spec)
        elif phase == 'replay':
            replay(target, spec)
        elif phase == 'audit':
            audit(target, spec)
        else:
            raise ValueError(phase)
