"""Charge acquisition and independent cold replay of parent-containment policies."""
from collections import Counter
from io import BytesIO
from pathlib import Path
import subprocess
import sys
from time import perf_counter
from unittest.mock import patch

from experiments import cnf_parent_containment as containment
from experiments import measure_cnf_streamed_parent_history as prior

io, ordinary = prior.io, prior.ordinary
history, blocks, packed = prior.history, prior.blocks, prior.packed
PARENT = Path('experiments/results/cnf-streamed-parent-history')
POLICIES = ('two','minimal','budgeted')


def method(policy, spent, limit):
    if policy=='budgeted':
        return 'one' if 2*spent >= limit else 'minimal'
    if policy in ('two','minimal'):
        return policy
    raise ValueError('Unknown containment policy')


def parents(view, pivot, how, checking):
    if how=='one':
        return history.ParentSubclauses(view,pivot,checking=checking)
    return containment.ContainedParents(view,pivot,2 if how=='two' else None,checking=checking)


def trial(out,spec,policy,checking):
    start = perf_counter()
    anchors = io.bound(spec['anchors'])['cases']
    built = {r['id']:r for r in io.load(out/(policy+'.json'))['cases']} if checking else {}
    records = []
    for name,source,prefix,rec,proof,order in prior.contexts(spec):
        if checking and built[name]['stop']!='complete':
            continue
        t = perf_counter()
        assert prior.identity(source,prefix,rec)==anchors[name]['source_prefix_proof']
        state,_ = ordinary.four.root(source,prefix,proof['selectors'],packed.Limits())
        d = rec['diag']
        meter = packed.Meter(d['stored'],d['work'])
        row = dict(id=name,pivot=order[0],prior_work=d['work'],prior_storage=d['stored'])
        records.append(row)
        suffix = perf_counter()
        try:
            if policy=='budgeted':
                meter.visit('policy_choice')
            how = method(policy,d['work'],meter.limits.work)
            row['method'] = how
            view = history.HistoryView(state.bank,proof['steps'],order,meter)
            pivot = view.code[order[0]]
            bank = parents(view,pivot,how,checking)
            if checking:
                ref = built[name]['certificate']
                assert io.sha(ref['path'])==ref['sha256'] and built[name]['method']==how
                with Path(ref['path']).open('rb') as stream:
                    n = blocks.project(bank,pivot,3,meter,certificate=stream).pairs
                assert n==built[name]['pairs']
            else:
                n,ref = prior.acquire(out,bank,pivot,meter,'writer')
            row.update(stop='complete',pairs=n,certificate=ref,bytes=Path(ref['path']).stat().st_size)
        except packed.LimitReached as stop:
            row.update(stop=stop.resource,required=stop.required)
        row.update(peak=meter.peak,work=meter.work,counters=dict(meter.counts),
                   suffix_seconds=perf_counter()-suffix,total_seconds=perf_counter()-t)
    suffix = '-replay' if checking else ''
    io.write(out/(policy+suffix+'.json'),dict(cases=records,stops=Counter(r['stop'] for r in records),
             seconds=perf_counter()-start,rss=io.rss()))


def unbounded_costs(state,proof,order,diag):
    """Measure the existing layout with relaxed limits on the three remaining cases."""
    stream = BytesIO()
    result = {}
    for checking in (False,True):
        meter = packed.Meter(diag['stored'],diag['work'],packed.Limits(10**9,10**9,10**9))
        view = history.HistoryView(state.bank,proof['steps'],order,meter)
        pivot = view.code[order[0]]
        bank = parents(view,pivot,'minimal',checking)
        if checking:
            stream.seek(0)
            count = blocks.project(bank,pivot,3,meter,certificate=stream).pairs
        else:
            count = history.write_blocks(bank,pivot,stream,meter)
        result['replay' if checking else 'build'] = dict(pairs=count,peak=meter.peak,work=meter.work)
    meter = packed.Meter(diag['stored'],diag['work'],packed.Limits(10**9,10**9,10**9))
    view = history.HistoryView(state.bank,proof['steps'],order,meter)
    base = meter.live
    n = sum(1 for _ in view.items())
    read_peak = meter.peak
    pivot = view.code[order[0]]
    layout = blocks.layout(parents(view,pivot,'minimal',False),pivot,3,meter)
    result['layout'] = dict(history_rows=n,view_base=base,view_peak=read_peak,
                            layout_peak=meter.peak,layout_resident=meter.live,
                            body_words=layout.body_words,left=len(layout.left),right=len(layout.right),
                            witnesses=len(layout.witnesses),bare_history_and_wire=diag['stored']+512+1+layout.body_words,
                            resident_with_wire=meter.live+1+layout.body_words)
    return result


def controls(out,spec):
    start = perf_counter()
    previous = io.bound(spec['old_controls'])
    old = set(previous['completed']['short-parent'])
    checked = {arm:{r['id']:r for r in io.load(out/(arm+'-replay.json'))['cases']
                    if r['stop']=='complete'} for arm in POLICIES}
    cases = {}
    anchors = io.bound(spec['anchors'])['cases']
    for name,source,prefix,rec,proof,order in prior.contexts(spec):
        verdict,branches = ordinary.four.check(source,prefix,proof)
        assert verdict['answer'] is None
        raw = ordinary.branch_masks(branches)
        assert anchors[name]==dict(source_prefix_proof=prior.identity(source,prefix,rec),rows=len(raw),
                                   memberships=sum(m.bit_count() for m in raw.values()))
        v = order[0]
        neutral = {c:m for c,m in raw.items() if v not in c and -v not in c}
        minimal = dict(neutral)
        for sign in (v,-v):
            original = {c:m for c,m in raw.items() if sign in c}
            kept,_ = prior.previous.previous.prior.reduce_bank(original)
            prior.previous.previous.prior.verify_reduction(original,kept)
            minimal.update(kept)
        two = prior.literal_subclauses(raw,v,2)
        state,_ = ordinary.four.root(source,prefix,proof['selectors'],packed.Limits())
        result = {}
        for how,expected in [('two',two),('minimal',minimal)]:
            meter = packed.Meter(limits=packed.Limits(10**9,10**9,10**9))
            view = history.HistoryView(state.bank,proof['steps'],order,meter)
            for checking in (False,True):
                bank = parents(view,view.code[v],how,checking)
                assert prior.unpack(bank,view.code)==expected
            result[how] = dict(rows=len(expected),memberships=sum(m.bit_count() for m in expected.values()),
                               pairs=prior.pair_census(expected,v))
        inherited = previous['cases'][name]
        if 'minimal_parent_pairs' in inherited:
            assert result['minimal']['pairs']==inherited['minimal_parent_pairs']
            assert result['two']['pairs']==inherited['two_deletion_pairs']
        for arm in POLICIES:
            if name in checked[arm]:
                row = checked[arm][name]
                expected = (inherited['filtered_pairs'] if row['method']=='one'
                            else result[row['method']]['pairs'])
                assert expected==row['pairs']
        if name not in checked['budgeted']:
            costs = unbounded_costs(state,proof,order,rec['diag'])
            assert all(costs[k]['pairs']==result['minimal']['pairs'] for k in ('build','replay'))
            result['relaxed_limits'] = costs
            if result['minimal']['pairs']>packed.Limits().pairs:
                four = {c:m for c,m in minimal.items() if c not in neutral or len(c)<=4}
                counts = prior.previous.previous.neutral_pair_audit(four,v)
                result['four_literal_neutrals'] = dict(
                    pairs=counts.get('uncovered',0)+counts.get('partially_covered',0),
                    witnesses=sum(len(c)<=4 for c in neutral),neutral_visits=counts['neutral_records_examined'])
        cases[name] = result
    improved = set(checked['budgeted'])
    assert set(cases)==set(previous['cases'])
    io.write(out/'controls.json',dict(cases=cases,checked={k:sorted(v) for k,v in checked.items()},
             added=sorted(improved-old),lost=sorted(old-improved),seconds=perf_counter()-start,rss=io.rss()))


def run(out):
    out.mkdir()
    (out/'certificates').mkdir()
    old = io.load(PARENT/'protocol.json')
    sources = ('experiments/cnf_parent_containment.py','experiments/measure_cnf_parent_containment.py',
               'solver/test_cnf_parent_containment.py')
    spec = dict(parent=io.binding(PARENT/'checkpoint.json'),parent_manifest=io.binding(PARENT/'manifest.json'),
                old_controls=io.binding(PARENT/'controls.json'),anchors=io.binding(PARENT/'anchors.json'),
                panel_protocol=old['panel_protocol'],panel_cases=old['panel_cases'],
                sources={f:io.sha(f) for f in sources},limits=vars(packed.Limits()),
                design='Compare two deleted tail literals with unrestricted same-sign parent containment. '
                'An exploratory budget policy uses one deletion when at least half the work limit was spent '
                'at the historical cut. Each policy starts once from the identical frozen source-bound cut. '
                'Cold-check covered parent worlds by intersecting literal columns over strictly larger parents. '
                'Rebuild all four literal CNFs and compare both parent filters to ordinary subset controls.')
    io.write(out/'protocol.json',spec)
    for args in [*((a,) for a in POLICIES),*((a,'replay') for a in POLICIES),('controls',)]:
        subprocess.run([sys.executable,'-m',__spec__.name,str(out),*args],check=True)
    cp = io.bound(spec['parent'])
    assert all(io.sha(f)==h for f,h in io.bound(spec['parent_manifest'])['artifacts'].items())
    cp['source_fingerprints'].update(spec['sources'])
    cp.update(parent_checkpoint=spec['parent'],parent_containment={f.stem:io.binding(f)
              for f in sorted(out.glob('*.json'))})
    io.write(out/'checkpoint.json',cp)
    io.write(out/'manifest.json',dict(artifacts={str(f):io.sha(f) for f in sorted(out.rglob('*')) if f.is_file()}))


if __name__=='__main__':
    out = Path(sys.argv[1])
    if len(sys.argv)==2:
        run(out)
    else:
        spec = io.load(out/'protocol.json')
        assert all(io.sha(f)==h for f,h in spec['sources'].items())
        arm = sys.argv[2]
        if arm=='controls':
            controls(out,spec)
        elif arm in POLICIES:
            checking = len(sys.argv)==4 and sys.argv[3]=='replay'
            with patch.object(ordinary.four,'check',side_effect=AssertionError('Full endpoint')):
                if checking:
                    with patch.object(containment,'minimal_parents',side_effect=AssertionError('Cold discovery')), \
                         patch.object(containment,'two_deletions',side_effect=AssertionError('Cold discovery')), \
                         patch.object(blocks,'discovery_rows',side_effect=AssertionError('Cold discovery')):
                        trial(out,spec,arm,True)
                else:
                    trial(out,spec,arm,False)
        else:
            raise ValueError(arm)
