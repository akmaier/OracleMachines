"""Compare exact history readers on the frozen four-branch panel."""
from collections import Counter
from itertools import combinations
from pathlib import Path
import os
import subprocess
import sys
from tempfile import NamedTemporaryFile
from time import perf_counter
from unittest.mock import patch

from experiments import cnf_streamed_parent_history as history
from experiments import measure_cnf_parent_blocks as previous

ordinary = previous.ordinary
io = previous.io
packed = history.packed
blocks = history.blocks
PARENT = Path('experiments/results/cnf-parent-blocks')
ARMS = ('dictionary','view','writer','short-parent')


def contexts(spec, selected=None):
    recs = {r['id']:r for r in io.bound(spec['panel_cases'])['cases']}
    for name,source,incumbent in ordinary.corpus(io.bound(spec['panel_protocol'])):
        if name not in recs or (selected is not None and name not in selected):
            continue
        rec = recs[name]
        prefix,why = ordinary.panel.prepare(ordinary.panel.prior.load_seed(incumbent))
        assert not why
        proof = ordinary.restore(previous.PANEL,rec['proof'])
        cut = len(prefix['messages']) + rec['diag']['completed']
        yield name,source,prefix,rec,proof,prefix['order'][cut:]


def identity(source,prefix,rec):
    return ordinary.digest([source,prefix,rec['proof']])


def anchors(out,spec):
    start = perf_counter()
    cases = {}
    for name,source,prefix,rec,proof,_ in contexts(spec):
        verdict,branches = ordinary.four.check(source,prefix,proof)
        assert verdict['answer'] is None
        raw = ordinary.branch_masks(branches)
        assert ordinary.four.payload(raw) == rec['diag']['live']
        cases[name] = dict(source_prefix_proof=identity(source,prefix,rec),rows=len(raw),
                           memberships=sum(m.bit_count() for m in raw.values()))
    io.write(out/'anchors.json',dict(cases=cases,seconds=perf_counter()-start,rss=io.rss()))


def acquire(out,bank,pivot,meter,arm):
    # A stopped writer may have produced partial rows. Publish only a complete file.
    with NamedTemporaryFile(dir=out,delete=False) as stream:
        path = Path(stream.name)
    try:
        with path.open('wb') as stream:
            if arm in ('writer','short-parent'):
                pairs = history.write_blocks(bank,pivot,stream,meter)
            else:
                relation = blocks.project(bank,pivot,3,meter)
                relation.write(stream,meter)
                pairs = relation.pairs
        digest = io.sha(path)
        cert = out/'certificates'/(digest+'.bin')
        if cert.exists():
            assert io.sha(cert)==digest
        else:
            os.replace(path,cert)
        return pairs,dict(path=str(cert),sha256=digest)
    finally:
        path.unlink(missing_ok=True)


def trial(out,spec,arm,checking):
    start = perf_counter()
    base = io.bound(spec['panel_control'])
    selected = None if arm in ('writer','short-parent') else {
        r['id'] for r in base['cases'] if r['stop']=='storage'}
    built = {r['id']:r for r in io.load(out/(arm+'.json'))['cases']} if checking else {}
    bound = io.load(out/'anchors.json')['cases']
    rows = []
    for name,source,prefix,rec,proof,order in contexts(spec,selected):
        if checking and built[name]['stop'] != 'complete':
            continue
        t = perf_counter()
        assert identity(source,prefix,rec) == bound[name]['source_prefix_proof']
        state,_ = ordinary.four.root(source,prefix,proof['selectors'],ordinary.four.Limits())
        d = rec['diag']
        m = packed.Meter(d['stored'],d['work'])
        record = dict(id=name,pivot=order[0],prior_depth=d['completed'])
        rows.append(record)
        suffix = perf_counter()
        try:
            view = history.HistoryView(state.bank,proof['steps'],order,m)
            pivot = view.code[order[0]]
            if arm=='dictionary':
                bank = history.packed_dictionary(view,m)
            elif arm=='short-parent':
                bank = history.ParentSubclauses(view,pivot,checking=checking)
            else:
                bank = view
            if checking:
                ref = built[name]['certificate']
                assert io.sha(ref['path']) == ref['sha256']
                with Path(ref['path']).open('rb') as stream:
                    relation = blocks.project(bank,pivot,3,m,certificate=stream)
                pairs = relation.pairs
                assert pairs == built[name]['pairs']
            else:
                pairs,ref = acquire(out,bank,pivot,m,arm)
            record.update(stop='complete',pairs=pairs,certificate=ref,bytes=Path(ref['path']).stat().st_size)
        except packed.LimitReached as stop:
            record.update(stop=stop.resource,required=stop.required)
        record.update(work=m.work,peak=m.peak,suffix_seconds=perf_counter()-suffix,
                      total_seconds=perf_counter()-t,counters=dict(m.counts))
    io.write(out/(arm+('-replay' if checking else '')+'.json'),
             dict(cases=rows,stops=Counter(r['stop'] for r in rows),seconds=perf_counter()-start,rss=io.rss()))


def literal_subclauses(raw, pivot, max_deleted=1):
    """Independent literal-tuple lookup of shorter same-sign parents."""
    result = {}
    for row,mask in raw.items():
        if pivot in row or -pivot in row:
            for i,lit in enumerate(row):
                if abs(lit) != pivot:
                    mask &= ~raw.get(row[:i]+row[i+1:],0)
            if mask and max_deleted==2:
                for i,j in combinations((i for i,l in enumerate(row) if abs(l)!=pivot),2):
                    mask &= ~raw.get(row[:i]+row[i+1:j]+row[j+1:],0)
                    if not mask:
                        break
        if mask:
            result[row] = mask
    return result


def unpack(bank,code):
    literal = {bit << (s<0):s for v,bit in code.items() for s in (v,-v)}
    rows = {}
    for clause,mask in bank.items():
        key = tuple(sorted(literal[b] for b in blocks.bits(clause)))
        assert key not in rows
        rows[key] = mask
    return rows


def pair_census(bank,pivot):
    narrow = {c:m for c,m in bank.items() if pivot in c or -pivot in c or len(c)<=3}
    result = previous.previous.neutral_pair_audit(narrow,pivot)
    return result.get('partially_covered',0)+result.get('uncovered',0)


def controls(out,spec):
    start = perf_counter()
    base = io.bound(spec['panel_control'])['cases']
    completed = {}
    for arm in ARMS:
        built = {r['id']:r for r in io.load(out/(arm+'.json'))['cases'] if r['stop']=='complete'}
        checked = {r['id']:r for r in io.load(out/(arm+'-replay.json'))['cases'] if r['stop']=='complete'}
        assert set(checked) <= set(built)
        completed[arm] = checked
    results = {}
    for name,source,prefix,rec,proof,order in contexts(spec):
        v = order[0]
        _,branches = ordinary.four.check(source,prefix,proof)
        raw = ordinary.branch_masks(branches)
        state,_ = ordinary.four.root(source,prefix,proof['selectors'],ordinary.four.Limits())
        limits = ordinary.four.Limits(pairs=10**12,storage=10**12,work=10**12)
        m = packed.Meter(limits=limits)
        view = history.HistoryView(state.bank,proof['steps'],order,m)
        assert unpack(view,view.code)==raw
        smaller = literal_subclauses(raw,v)
        for checking in (False,True):
            bank = history.ParentSubclauses(view,view.code[v],checking=checking)
            assert unpack(bank,view.code)==smaller
        direct,thin = pair_census(raw,v),pair_census(smaller,v)
        r = dict(raw_rows=len(raw),filtered_rows=len(smaller),original_pairs=direct,filtered_pairs=thin)
        results[name] = r
        for arm,finished in completed.items():
            if name in finished:
                assert finished[name]['pairs']==(thin if arm=='short-parent' else direct)
        # Remaining interaction after unrestricted same-sign parent minimization.
        if name not in completed['short-parent']:
            reduced = {c:t for c,t in raw.items() if v not in c and -v not in c and len(c)<=3}
            counts = Counter()
            for sign in (v,-v):
                parents = {c:t for c,t in raw.items() if sign in c}
                minimal, visits = previous.previous.prior.reduce_bank(parents)
                previous.previous.prior.verify_reduction(parents,minimal)
                reduced.update(minimal)
                counts.update(visits)
            two_deleted = pair_census(literal_subclauses(raw,v,2),v)
            r.update(two_deletion_pairs=two_deleted,minimal_parent_pairs=pair_census(reduced,v),
                     minimization=dict(counts))
            assert r['minimal_parent_pairs'] <= two_deleted <= thin
    old = {r['id'] for r in base if r['stop']=='complete'}
    improved = set(completed['short-parent'])
    assert set(results)=={r['id'] for r in base}
    io.write(out/'controls.json',dict(cases=results,completed={k:sorted(v) for k,v in completed.items()},
             added=sorted(improved-old),lost=sorted(old-improved),seconds=perf_counter()-start,rss=io.rss()))


def run(out):
    out.mkdir()
    (out/'certificates').mkdir()
    prior_spec = io.load(PARENT/'protocol.json')
    sources = ('experiments/cnf_streamed_parent_history.py','experiments/measure_cnf_streamed_parent_history.py',
               'solver/test_cnf_streamed_parent_history.py')
    spec = dict(parent=io.binding(PARENT/'checkpoint.json'),parent_manifest=io.binding(PARENT/'manifest.json'),
                panel_control=io.binding(PARENT/'panel.json'),panel_cases=prior_spec['panel_cases'],
                panel_protocol=prior_spec['panel_protocol'],sources={f:io.sha(f) for f in sources},
                limits=vars(ordinary.four.Limits()),design='Read source-certified roots and hashed additive deltas. '
                'Compare a joined packed dictionary and a reusable history view on eleven storage stops. '
                'Test direct bitmap emission with and without same-sign one-literal subclause suppression '
                'on all 29 cuts. Each arm inherits the full historical charge. Check suppressed masks '
                'by reverse additions, block masks by missing literals and every panel census with ordinary CNFs.')
    io.write(out/'protocol.json',spec)
    for args in [('anchors',),*((a,) for a in ARMS),*((a,'replay') for a in ARMS),('controls',)]:
        subprocess.run([sys.executable,'-m',__spec__.name,str(out),*args],check=True)
    cp = io.bound(spec['parent'])
    assert all(io.sha(f)==h for f,h in io.bound(spec['parent_manifest'])['artifacts'].items())
    cp['source_fingerprints'].update(spec['sources'])
    cp.update(parent_checkpoint=spec['parent'],streamed_parent_history={
        f.stem:io.binding(f) for f in sorted(out.glob('*.json'))})
    io.write(out/'checkpoint.json',cp)
    io.write(out/'manifest.json',dict(artifacts={str(f):io.sha(f) for f in sorted(out.rglob('*')) if f.is_file()}))


if __name__ == '__main__':
    directory = Path(sys.argv[1])
    if len(sys.argv)==2:
        run(directory)
    else:
        spec = io.load(directory/'protocol.json')
        assert all(io.sha(f)==h for f,h in spec['sources'].items())
        phase = sys.argv[2]
        if phase=='anchors':
            anchors(directory,spec)
        elif phase=='controls':
            controls(directory,spec)
        elif phase in ARMS:
            checking = len(sys.argv)==4 and sys.argv[3]=='replay'
            # Neither measured path may acquire the materialized ordinary endpoint.
            with patch.object(ordinary.four,'check',side_effect=AssertionError('Full endpoint replay')):
                if checking:
                    with patch.object(blocks,'discovery_rows',side_effect=AssertionError('Cold discovery')):
                        trial(directory,spec,phase,True)
                else:
                    trial(directory,spec,phase,False)
        else:
            raise ValueError(phase)
