"""Fixed-order panel and prefix-sharing searches on e009's original five and six pivots."""
from collections import Counter
from hashlib import sha256
from itertools import combinations, permutations
from math import factorial
from pathlib import Path
import gzip
import json
import subprocess
import sys
from time import perf_counter
from unittest.mock import patch

from experiments import cnf_four_branch_projection as four
from experiments import audit_cnf_conditioned_frontier as previous
from solver.test_cnf_four_branch_projection import truth_audit

panel = previous.panel
io = panel.io
PARENT = Path('experiments/results/cnf-conditioned-frontier')
FILES = ['experiments/cnf_four_branch_projection.py', 'experiments/measure_cnf_four_branch_projection.py',
         'solver/test_cnf_four_branch_projection.py']


def digest(value):
    return sha256(io.encode(value).encode()).hexdigest()


def persist(out, proof):
    if proof is None:
        return None
    ref = dict(proof, steps=[])
    for step in proof['steps']:
        blob = gzip.compress(io.encode(step).encode(), mtime=0)
        key = sha256(blob).hexdigest()
        path = out/'steps'/(key+'.gz')
        if path.exists():
            assert path.read_bytes() == blob
        else:
            path.write_bytes(blob)
        ref['steps'].append(key)
    return ref


def restore(out, ref):
    return dict(ref, steps=[io.read_certificate(dict(path=str(out/'steps'/(k+'.gz')), sha256=k))
                            for k in ref['steps']])


def corpus(spec):
    return panel.prior.panel(io.bound(spec['panel_protocol']))


def panel_trial(out, spec, arm):
    start = perf_counter()
    cases = []
    excluded = {}
    for name, source, incumbent in corpus(spec):
        if incumbent['verdict']['answer'] is not None:
            continue
        prefix, reason = panel.prepare(panel.prior.load_seed(incumbent))
        if reason:
            excluded[name] = reason
            continue
        cut = len(prefix['messages'])
        plan = prefix['order'][cut:cut+6]
        t = perf_counter()
        proof, diag = (four.build if arm == 'two' else four.prior.build)(source, prefix, plan)
        acquire = perf_counter()-t
        t = perf_counter()
        ref = persist(out, proof)
        cases.append(dict(id=name, plan=plan, proof=ref, diag=diag, acquire=acquire, persist=perf_counter()-t))
    io.write(out/(arm+'.json'), dict(cases=cases, excluded=excluded, rss=io.rss(), seconds=perf_counter()-start))


def target(spec):
    return previous.inputs(io.bound(spec['target_protocol']))


def search(source, prefix, target_set, limits):
    nodes = {}
    totals = Counter()
    costs = Counter()
    for pair in combinations(target_set, 2):
        state, setup = four.root(source, prefix, list(pair), limits)
        assert state is not None
        costs['setup_work'] += state.work
        stack = [(pair, state)]
        while stack:
            path, parent = stack.pop()
            remaining = [v for v in target_set if v not in path]
            for v in remaining:
                child, delta, report = four.advance(parent, v, limits)
                new = path+(v,)
                count = factorial(len(target_set)-len(new))
                record = dict(path=new, report=report)
                nodes[new] = record
                costs['edge_work'] += report['spent']
                costs['independent_path_work'] += count*(parent.work+report['spent']) if child is None else 0
                if child is None:
                    totals['stopped-'+str(len(path))] += count
                else:
                    record.update(digest=digest(delta), stored=child.stored, live=child.live, work=child.work)
                    if len(new) == len(target_set):
                        costs['independent_path_work'] += child.work
                        totals['complete'] += 1
                    else:
                        stack.append((new, child))
    assert sum(totals.values()) == factorial(len(target_set))//2
    return dict(nodes=list(nodes.values()), outcomes=totals, costs=costs)


def target_trial(out, spec):
    source, prefix, five = target(spec)
    cut = len(prefix['messages'])
    later = prefix['order'][cut+5:cut+13]
    runs = {}
    for label, block, limits in (('five', five, four.Limits()),
                                ('six', five+later[:1], four.Limits()),
                                ('six_storage', five+later[:1], four.Limits(pairs=10**18, work=10**18))):
        t = perf_counter()
        runs[label] = dict(search(source, prefix, block, limits), target=block, seconds=perf_counter()-t)
    probes = []
    for v in later:
        proof, diag = four.build(source, prefix, five+[v])
        probes.append(dict(plan=five+[v], proof=persist(out, proof), diag=diag))
    io.write(out/'target.json', dict(searches=runs, downstream=probes, rss=io.rss()))


def branch_masks(branches):
    result = {}
    for i, branch in enumerate(branches):
        for row in branch:
            result[row] = result.get(row, 0) | (1 << i)
    return result


def independent_cost(branches, pivot):
    """Count the union of four branch pair sets by inclusion-exclusion."""
    bank = branch_masks(branches)
    pos, neg = Counter(), Counter()
    lengths_pos, lengths_neg = Counter(), Counter()
    for row, mask in bank.items():
        if pivot in row:
            pos[mask] += 1
            lengths_pos[mask] += len(row)-1
        elif -pivot in row:
            neg[mask] += 1
            lengths_neg[mask] += len(row)-1
    live = sum(3+len(c) for c in bank)
    planning = live + len(pos)*len(neg)
    pairs = branch_pairs = 0
    work = planning
    for subset in range(1,16):
        left = [m for m in pos if m & subset == subset]
        right = [m for m in neg if m & subset == subset]
        a, b = sum(pos[m] for m in left), sum(neg[m] for m in right)
        sign = 1 if subset.bit_count() % 2 else -1
        pairs += sign*a*b
        work += sign*(3*a*b + b*sum(lengths_pos[m] for m in left) + a*sum(lengths_neg[m] for m in right))
        if subset.bit_count() == 1:
            branch_pairs += a*b
    return live, planning, pairs, branch_pairs, work


def independent_delta(branches, pivot, space):
    costs = Counter()
    neutral = [{c for c in branch if pivot not in c and -pivot not in c} for branch in branches]
    mask = {}
    units = 1
    if units > space:
        return None, None, units, costs
    for i, active in enumerate(branches):
        positive = [set(c)-{pivot} for c in sorted(active) if pivot in c]
        negative = [set(c)-{-pivot} for c in sorted(active) if -pivot in c]
        for left in positive:
            for right in negative:
                costs['branch_pair_visits'] += 1
                merged = left | right
                if any(-v in merged for v in merged):
                    continue
                row = tuple(sorted(merged))
                if row not in neutral[i]:
                    if row not in mask:
                        units += 3+len(row)
                        if units > space:
                            return None, None, units, costs
                    mask[row] = mask.get(row, 0) | (1 << i)
    for row,m in mask.items():
        for i, result in enumerate(neutral):
            if m & (1 << i):
                result.add(row)
    return neutral, dict(pivot=pivot, adds=[[mask[c],*c] for c in sorted(mask)]), units, costs


def verify_search(source, prefix, run, limits):
    cut = four.prior.checked_cut(source, prefix)
    rows, (seps, children, buckets) = four.prior.owned_residual(source, prefix, cut)
    messages = prefix['messages']
    counts = Counter()
    base_work = 0
    for i, pivot in enumerate(prefix['order'][:cut]):
        active,_ = four.prior.base.mixed.cnf_inputs(i, buckets, children, seps, messages[:i], counts)
        _,_,_,work = four.prior.base.mixed.estimates(active, pivot, counts)
        base_work += work
    inherited = sum(1+len(c) for m in messages for c in m['data'])
    raw_occurrences = [c for group in buckets[cut:] for c in group]
    for group in children[cut:]:
        for j in group:
            if j < cut:
                raw_occurrences.extend(messages[j]['data'])
    base_work += sum(1+len(c) for c in raw_occurrences) + sum(1+len(c) for c in rows)
    block = run['target']
    nodes = {tuple(r['path']):r for r in run['nodes']}
    assert len(nodes) == len(run['nodes'])
    outcomes, verification = Counter(), Counter()
    for pair in combinations(block,2):
        branches = [four.prior.branch_residual(four.prior.branch_residual(rows,pair[0],x),pair[1],y)
                    for x,y in four.WORLDS]
        stored = inherited + 7 + sum(3+len(c) for c in branch_masks(branches))
        stack = [(pair, branches, stored, base_work)]
        while stack:
            path, branches, stored, work = stack.pop()
            for v in block:
                if v in path:
                    continue
                new = path+(v,)
                node = nodes.pop(new)
                info = node['report']
                live, planning, pairs, memberships, bound = independent_cost(branches, v)
                expected = None
                if work+live > limits.work:
                    expected = 'scan-budget'
                elif work+planning > limits.work:
                    expected = 'group-budget'
                else:
                    assert (planning,pairs,memberships,bound) == (info['planning'],info['pairs'],
                                                                 info['branch_pairs'],info['work_bound'])
                    if pairs > limits.pairs or work+bound > limits.work:
                        expected = 'pair-or-work'
                    else:
                        new_branches, delta, units, costs = independent_delta(branches, v, limits.storage-stored)
                        verification.update(costs)
                        if delta is None:
                            expected = 'storage'
                        else:
                            assert digest(delta) == node['digest']
                            assert stored+units == node['stored'] and work+bound == node['work']
                            assert sum(3+len(c) for c in branch_masks(new_branches)) == node['live']
                            if len(new) < len(block):
                                stack.append((new,new_branches,stored+units,work+bound))
                            else:
                                outcomes['complete'] += 1
                assert expected == info.get('stop')
                if expected:
                    outcomes['stopped-'+str(len(path))] += factorial(len(block)-len(new))
    assert not nodes and outcomes == run['outcomes']
    return dict(outcomes=outcomes, counts=verification, nodes=len(run['nodes']))


def replay(out, spec):
    start = perf_counter()
    cases = {arm:{r['id']:r for r in io.load(out/(arm+'.json'))['cases']} for arm in ('one','two')}
    target_run = io.load(out/'target.json')
    checked = []
    results = Counter()
    with patch.object(four,'advance',side_effect=AssertionError), patch.object(four,'root',side_effect=AssertionError), \
         patch.object(four.prior,'build',side_effect=AssertionError):
        for name, source, incumbent in corpus(spec):
            seed = panel.prior.load_seed(incumbent)
            verdict = panel.prior.seed_result(source, seed)
            assert json.loads(io.encode(verdict)) == incumbent['verdict']
            answer = verdict['answer']
            rows = [(arm, cases[arm].pop(name)) for arm in cases if name in cases[arm]]
            if name == 'e009':
                rows.extend(('downstream',r) for r in target_run['downstream'])
            for arm, row in rows:
                t = perf_counter()
                prefix, reason = panel.prepare(seed)
                assert reason is None
                if row['proof'] is None:
                    assert row['diag']['completed'] == 0
                    continue
                proof = restore(out, row['proof'])
                if arm == 'one':
                    outcome, residual = four.prior.check(source, prefix, proof)
                    plan = [proof['selector']]
                    overhead = 2
                else:
                    outcome, residual = four.check(source, prefix, proof)
                    plan = list(proof['selectors'])
                    overhead = 3
                plan.extend(s['pivot'] for s in proof['steps'])
                assert plan == row['plan'][:row['diag']['completed']]
                bank = branch_masks(residual)
                units = sum(overhead+len(c) for c in bank)
                assert units == row['diag'].get('live', row['diag'].get('residual_units'))
                if outcome['answer'] is not None:
                    assert answer is None or answer is outcome['answer']
                    answer = outcome['answer']
                checked.append(dict(id=name, arm=arm, plan=plan, answer=outcome['answer'],
                           rows=len(bank), branch_rows=list(map(len,residual)), live=units, seconds=perf_counter()-t))
            results[str(answer)] += 1
    assert all(not entries for entries in cases.values())
    io.write(out/'replay.json', dict(rows=checked, outcomes=results, seconds=perf_counter()-start,rss=io.rss()))


def run(out):
    out.mkdir()
    (out/'steps').mkdir()
    earlier = io.load(PARENT/'protocol.json')
    spec = dict(parent=io.binding(PARENT/'checkpoint.json'), manifest=io.binding(PARENT/'manifest.json'),
                target_protocol=io.binding(PARENT/'protocol.json'),
                panel_protocol=io.bound(earlier['panel_protocol'])['old_protocol'],
                sources={f:io.sha(f) for f in FILES}, limits=vars(four.Limits()),
                design='Matched next six pivots on all eligible unresolved inputs. Two selectors occupy four explicitly charged branch descriptors and two mask units per row. Enumerate unordered selector pairs and resolution orders on the exposed e009 five- and six-variable targets, sharing successful paths. Retry six with work and pair gates lifted. Test the next eight candidate pivots after the natural five. Cold replay source-bound branches and independent cap checks.')
    io.write(out/'protocol.json', spec)
    for phase in ('one','two','target','replay','verify'):
        subprocess.run([sys.executable,'-m',__spec__.name,str(out),phase],check=True)
    cp = io.bound(spec['parent'])
    assert all(io.sha(f)==h for f,h in io.bound(spec['manifest'])['artifacts'].items())
    cp['source_fingerprints'].update(spec['sources'])
    assert all(io.sha(f)==h for f,h in cp['source_fingerprints'].items())
    cp.update(parent_checkpoint=spec['parent'], four_branch_projection={
        k:io.binding(out/(k+'.json')) for k in ('protocol','one','two','target','replay','verify')})
    io.write(out/'checkpoint.json',cp)
    io.write(out/'manifest.json',dict(artifacts={str(f):io.sha(f) for f in sorted(out.rglob('*')) if f.is_file()}))


if __name__ == '__main__':
    out = Path(sys.argv[1])
    if len(sys.argv) == 2:
        run(out)
    else:
        spec = io.load(out/'protocol.json')
        assert all(io.sha(f)==h for f,h in spec['sources'].items())
        phase = sys.argv[2]
        if phase in ('one','two'):
            panel_trial(out,spec,phase)
        elif phase == 'target':
            target_trial(out,spec)
        elif phase == 'replay':
            replay(out,spec)
        elif phase == 'verify':
            t = perf_counter()
            source,prefix,_ = target(spec)
            studies = io.load(out/'target.json')['searches']
            checks = {k:verify_search(source,prefix,r,four.Limits(pairs=10**18,work=10**18)
                                      if k=='six_storage' else four.Limits()) for k,r in studies.items()}
            io.write(out/'verify.json',dict(studies=checks, truth=truth_audit(), seconds=perf_counter()-t,rss=io.rss()))
        else:
            raise ValueError(phase)
