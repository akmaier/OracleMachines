"""Measure selective history reads and single-world bitmap construction at frozen cuts."""
from collections import Counter, defaultdict
from io import BytesIO
from pathlib import Path
import os
import subprocess
import sys
from tempfile import NamedTemporaryFile
from time import perf_counter
from unittest.mock import patch

from experiments import cnf_parent_history_projection as projection
from experiments import measure_cnf_parent_containment as previous

io, ordinary, packed = previous.io, previous.ordinary, previous.packed
history, blocks = previous.history, previous.blocks
panel = previous.prior
PARENT = Path('experiments/results/cnf-parent-containment')
TARGET = 'renamed-e007'
ARMS = ('reader','worlds')


def persist(out, writer, bank, pivot, meter, inherited):
    with NamedTemporaryFile(dir=out,delete=False) as stream:
        path = Path(stream.name)
    try:
        with path.open('wb') as stream:
            pairs = writer(bank,pivot,stream,meter)
        key = io.sha(path)
        if key in inherited:
            ref = inherited[key]
            assert io.sha(ref['path'])==key
        else:
            target = out/'certificates'/(key+'.bin')
            if target.exists():
                assert io.sha(target)==key
            else:
                os.replace(path,target)
            ref = dict(path=str(target),sha256=key)
        return pairs,ref
    finally:
        path.unlink(missing_ok=True)


def trial(out,spec,arm,checking):
    start = perf_counter()
    anchors = io.bound(spec['anchors'])['cases']
    inherited = {r['certificate']['sha256']:r['certificate']
                 for r in io.bound(spec['old_replay'])['cases'] if r['stop']=='complete'}
    built = {r['id']:r for r in io.load(out/(arm+'.json'))['cases']} if checking else {}
    records = []
    for name,source,prefix,rec,proof,order in panel.contexts(spec):
        if checking and built[name]['stop']!='complete':
            continue
        t = perf_counter()
        assert panel.identity(source,prefix,rec)==anchors[name]['source_prefix_proof']
        state,_ = ordinary.four.root(source,prefix,proof['selectors'],packed.Limits())
        d = rec['diag']
        meter = packed.Meter(d['stored'],d['work'])
        row = dict(id=name,pivot=order[0],following=order[1] if len(order)>1 else None,
                   historical_work=d['work'],historical_storage=d['stored'])
        records.append(row)
        suffix = perf_counter()
        try:
            meter.visit('policy_choice')
            how = previous.method('budgeted',d['work'],meter.limits.work)
            view = history.HistoryView(state.bank,proof['steps'],order,meter)
            pivot = view.code[order[0]]
            following = view.code.get(row['following'])
            rows = projection.ProjectionRows(view,pivot,following)
            if checking:
                ref = built[name]['certificate']
                assert io.sha(ref['path'])==ref['sha256']
                with Path(ref['path']).open('rb') as stream:
                    result = projection.replay(rows,stream,method=how)
                n = result.pairs
                assert n==built[name]['pairs']
            else:
                bank = previous.parents(rows,pivot,how,False)
                writer = history.write_blocks if arm=='reader' else projection.write_worlds
                n,ref = persist(out,writer,bank,pivot,meter,inherited)
            row.update(stop='complete',pairs=n,certificate=ref,bytes=Path(ref['path']).stat().st_size,
                       inherited_file=ref['sha256'] in inherited)
        except packed.LimitReached as stop:
            row.update(stop=stop.resource,required=stop.required)
        row.update(work=meter.work,peak=meter.peak,counters=dict(meter.counts),suffix_seconds=perf_counter()-suffix)
        if checking and row['stop']=='complete' and following is not None:
            try:
                counts = projection.cofactor_counts(result)
                row['restriction'] = dict(stop='complete',counts=counts)
            except packed.LimitReached as stop:
                row['restriction'] = dict(stop=stop.resource,required=stop.required)
            row['restriction'].update(work=meter.work,peak=meter.peak)
        row['total_seconds'] = perf_counter()-t
    end = '-replay' if checking else ''
    io.write(out/(arm+end+'.json'),dict(cases=records,stops=Counter(r['stop'] for r in records),
             seconds=perf_counter()-start,rss=io.rss()))


def literal_census(bank,v,following,code,width,expand=False):
    """Independent ordinary literals, signed conflict checks and right-parent intersections."""
    def encode(tail):
        return sum(code[abs(l)] << (l<0) for l in tail)
    def side(sign):
        return sorted(((frozenset(c)-{sign},m) for c,m in bank.items() if sign in c),
                      key=lambda row:encode(row[0]))
    left,right = side(v),side(-v)
    neutral = [(frozenset(c),m) for c,m in bank.items() if v not in c and -v not in c]
    short = [(c,m) for c,m in neutral if len(c)<=width]
    worlds = [0]*4
    postings = defaultdict(int)
    for i,(tail,tag) in enumerate(right):
        for literal in tail:
            postings[literal] |= 1<<i
        for w in blocks.WORLDS:
            if tag & (1<<w):
                worlds[w] |= 1<<i
    counts = [dict(distinct_pairs=0,branch_pairs=[0]*4,neutral_memberships=[0]*4) for _ in range(2)]
    signs = (-following,following)
    expanded = [set() for _ in blocks.WORLDS]
    for tail,tag in neutral:
        for w in blocks.WORLDS:
            if tag & (1<<w):
                if expand:
                    expanded[w].add(encode(tail))
                for record,satisfied in zip(counts,signs):
                    record['neutral_memberships'][w] += satisfied not in tail
    total = body = nonzero = changes = flags = 0
    limbs = (len(right)+63)//64
    for tail,tag in left:
        conflicts = 0
        for literal in tail:
            conflicts |= postings[-literal]
        needed = [wm & ~conflicts if tag & (1<<w) else 0 for w,wm in enumerate(worlds)]
        for clause,support in short:
            if not support & tag:
                continue
            hits = (1<<len(right))-1
            for lit in clause-tail:
                hits &= postings[lit]
                if not hits:
                    break
            for w in blocks.WORLDS:
                if support & (1<<w):
                    needed[w] &= ~hits
        union = last_world = 0
        for w,mask in enumerate(needed):
            if tag & (1<<w):
                body += limbs
                flags += (limbs+63)//64
                difference = mask ^ last_world
                for j in range(limbs):
                    limb = ((1<<64)-1) << (64*j)
                    nonzero += bool(mask & limb)
                    changes += bool(difference & limb)
                last_world = mask
            union |= mask
            if expand:
                for bit in blocks.bits(mask):
                    expanded[w].add(encode(tail | right[bit.bit_length()-1][0]))
        total += union.bit_count()
        for record,satisfied in zip(counts,signs):
            if satisfied not in tail:
                keep = ~postings[satisfied]
                record['distinct_pairs'] += (union & keep).bit_count()
                for w in blocks.WORLDS:
                    record['branch_pairs'][w] += (needed[w] & keep).bit_count()
    return dict(pairs=total,restrictions=counts,shared_pairs=sum(r['distinct_pairs'] for r in counts)-total,
                body_words=body,nonzero_words=nonzero,changed_words=changes,occupancy_words=flags),expanded


def controls(out,spec):
    start = perf_counter()
    old = io.bound(spec['old_controls'])
    runs = {arm:{r['id']:r for r in io.load(out/(arm+'-replay.json'))['cases'] if r['stop']=='complete'}
            for arm in ARMS}
    results = {}
    for name,source,prefix,rec,proof,order in panel.contexts(spec):
        v,next_var = order[:2]
        verdict,branches = ordinary.four.check(source,prefix,proof)
        assert verdict['answer'] is None
        raw = ordinary.branch_masks(branches)
        how = previous.method('budgeted',rec['diag']['work'],packed.Limits().work)
        neutral = {c:m for c,m in raw.items() if v not in c and -v not in c}
        if how=='one':
            reduced = panel.literal_subclauses(raw,v)
        else:
            reduced = dict(neutral)
            for sign in (v,-v):
                originals = {c:m for c,m in raw.items() if sign in c}
                kept,_ = panel.previous.previous.prior.reduce_bank(originals)
                panel.previous.previous.prior.verify_reduction(originals,kept)
                reduced.update(kept)
        state,_ = ordinary.four.root(source,prefix,proof['selectors'],packed.Limits())
        unlimited = packed.Limits(10**9,10**9,10**9)
        meter = packed.Meter(rec['diag']['stored'],rec['diag']['work'],unlimited)
        view = history.HistoryView(state.bank,proof['steps'],order,meter)
        def encode(clause):
            return sum(view.code[abs(l)] << (l<0) for l in clause)
        pivot,following = view.code[v],view.code[next_var]
        active = projection.ProjectionRows(view,pivot,following)
        seen = {}
        for c,m in active.items():
            previous_mask = seen.get(c,0)
            assert not previous_mask & m and (not c & active.signs or not previous_mask)
            seen[c] = previous_mask | m
        assert seen=={encode(c):m for c,m in raw.items() if c not in neutral or len(c)<=3}
        peak = meter.peak
        seen = {}
        occurrences = 0
        for c,m in projection.NeutralRows(active).items():
            assert not seen.get(c,0) & m
            seen[c] = seen.get(c,0) | m
            occurrences += 1
        assert seen=={encode(c):m for c,m in neutral.items()}
        census,expanded = literal_census(reduced,v,next_var,view.code,3,expand=name==TARGET)
        assert active.neutral_counts==[r['neutral_memberships'] for r in census['restrictions']]
        row = dict(neutral_rows=len(neutral),neutral_records=occurrences,reader_peak=peak,census=census)
        results[name] = row
        for arm in ARMS:
            if name in runs[arm]:
                run = runs[arm][name]
                assert run['pairs']==census['pairs']
                if run['restriction']['stop']=='complete':
                    assert run['restriction']['counts']==census['restrictions']
        if name==TARGET:
            # Reproduce the entire old unrestricted certificate and every expanded
            # clause in all four worlds, including both following restrictions.
            buf = BytesIO()
            n = history.write_blocks(previous.parents(view,pivot,how,False),pivot,buf,meter)
            ref = runs['worlds'][name]['certificate']
            assert buf.getvalue()==Path(ref['path']).read_bytes() and n==census['pairs']
            buf.seek(0)
            relation = projection.replay(active,buf,method=how)
            counts = blocks.cofactor_counts(relation,following,meter)
            assert counts==census['restrictions']
            sizes = []
            for w,expected in enumerate(expanded):
                assert set(blocks.clauses(relation,w))==expected
                restrictions = []
                for bit in (following<<1,following):
                    ordinary_rows = {c & ~blocks.opposite(bit) for c in expected if not c & bit}
                    assert set(blocks.clauses(relation,w,bit))==ordinary_rows
                    restrictions.append(len(ordinary_rows))
                sizes.append(dict(rows=len(expected),restrictions=restrictions))
            row['expanded_worlds'] = sizes
        if 'four_literal_neutrals' in old['cases'][name]:
            wire,_ = literal_census(reduced,v,next_var,view.code,4)
            assert wire['pairs']==old['cases'][name]['four_literal_neutrals']['pairs']
            base_words = rec['diag']['stored']+512+1+wire['occupancy_words']
            row['width_four'] = dict(wire,history_frame_and_indexed_wire=base_words+wire['nonzero_words'],
                                     history_frame_and_delta_wire=base_words+wire['changed_words'])
    base = set(old['checked']['budgeted'])
    complete = set(runs['worlds'])
    assert set(results)==set(old['cases'])
    io.write(out/'controls.json',dict(cases=results,checked={k:sorted(v) for k,v in runs.items()},
             added=sorted(complete-base),lost=sorted(base-complete),seconds=perf_counter()-start,rss=io.rss()))


def run(out):
    out.mkdir()
    (out/'certificates').mkdir()
    parent_spec = io.load(PARENT/'protocol.json')
    sources = ('experiments/cnf_parent_history_projection.py','experiments/measure_cnf_parent_history_projection.py',
               'solver/test_cnf_parent_history_projection.py')
    spec = dict(parent=io.binding(PARENT/'checkpoint.json'),parent_manifest=io.binding(PARENT/'manifest.json'),
                old_controls=io.binding(PARENT/'controls.json'),old_replay=io.binding(PARENT/'budgeted-replay.json'),
                anchors=parent_spec['anchors'],panel_protocol=parent_spec['panel_protocol'],
                panel_cases=parent_spec['panel_cases'],sources={f:io.sha(f) for f in sources},
                limits=vars(packed.Limits()),design='Charge the inherited work policy and compare the same '
                'parent-only history merge with the original and one-world constructors on all 29 cuts. '
                'Keep all neutral rows source-backed. Summarize their memberships at the following pivot, '
                'cold-check each file, and compare the two restrictions against ordinary literal-set calculations.')
    io.write(out/'protocol.json',spec)
    for args in [*((a,) for a in ARMS),*((a,'replay') for a in ARMS),('controls',)]:
        subprocess.run([sys.executable,'-m',__spec__.name,str(out),*args],check=True)
    cp = io.bound(spec['parent'])
    assert all(io.sha(f)==h for f,h in io.bound(spec['parent_manifest'])['artifacts'].items())
    cp['source_fingerprints'].update(spec['sources'])
    cp.update(parent_checkpoint=spec['parent'],parent_history_projection={f.stem:io.binding(f)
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
        elif arm in ARMS:
            with patch.object(ordinary.four,'check',side_effect=AssertionError('Full endpoint replay')):
                if sys.argv[3:]==['replay']:
                    with patch.object(blocks,'discovery_rows',side_effect=AssertionError('Cold discovery')), \
                         patch.object(projection,'write_worlds',side_effect=AssertionError('Cold construction')):
                        trial(out,spec,arm,True)
                else:
                    trial(out,spec,arm,False)
        else:
            raise ValueError(arm)
