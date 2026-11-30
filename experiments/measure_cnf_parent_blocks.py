"""Source-bound measurement of neutral-witness parent blocks on the target and fixed panel."""
from collections import Counter
from pathlib import Path
import subprocess
import sys
from time import perf_counter
from unittest.mock import patch

from experiments import cnf_parent_blocks as blocks
from experiments import measure_cnf_packed_branch_projection as previous

packed = blocks.packed
ordinary = previous.prior.bench
io = ordinary.io
PARENT = Path('experiments/results/cnf-packed-branch-projection')
PANEL = previous.prior.PARENT


def resume(spec):
    """Start both trials cold and carry every work and storage charge of the sixth replay."""
    raw, diag, sixth, following = previous.frontier(io.bound(spec['parent_protocol']), True)
    meter = packed.Meter(diag['stored'],diag['work'])
    raw_units = previous.prior.four.payload(raw)
    meter.reserve(raw_units)
    meter.visit('input_size',len(raw))
    alpha = packed.Alphabet(raw,meter)
    replay = io.bound(spec['sixth_replay'])
    ref = replay['snapshots']
    assert io.sha(ref['path']) == ref['sha256']
    with Path(ref['path']).open('rb',buffering=0) as stream:
        before = packed.load_snapshot(stream,alpha,meter)
        packed.verify(packed.pack_rows(raw,alpha,meter),before,meter)
        del raw
        meter.release(raw_units)
        after = packed.load_snapshot(stream,alpha,meter)
        packed.verify(packed.candidates(before,alpha.code[sixth],meter,{}),after,meter)
        assert not stream.read(1)
    assert (meter.work,meter.peak,meter.live-512) == (replay['work'],replay['peak'],replay['retained'])
    return after, alpha, following, meter


def acquire_or_check(bank, bit, meter, path, checking, width=3):
    start = perf_counter()
    if checking:
        with path.open('rb',buffering=0) as stream:
            relation = blocks.project(bank,bit,width,meter,certificate=stream)
        persistence = None
    else:
        relation = blocks.project(bank,bit,width,meter)
        t = perf_counter()
        with path.open('wb',buffering=0) as stream:
            relation.write(stream,meter)
        persistence = perf_counter()-t
    d = relation.data
    stats = dict(pairs=relation.pairs,left=len(d.left),right=len(d.right),witnesses=len(d.witnesses),
                 bitmap_words=d.words,parent_words=d.limbs,body_words=d.body_words,work=meter.work,peak=meter.peak,
                 resident=meter.live,certificate=io.binding(path),bytes=path.stat().st_size,
                 seconds=perf_counter()-start,persistence_seconds=persistence)
    return relation, stats


def target(out,spec,checking):
    start = perf_counter()
    bank,alpha,following,meter = resume(spec)
    prefix_seconds = perf_counter()-start
    v,y = following[:2]
    rel,stats = acquire_or_check(bank,alpha.code[v],meter,out/'target.bin',checking)
    stats.update(pivot=v,next_variable=y,cofactors=blocks.cofactor_counts(rel,alpha.code[y],meter),
                 prefix_seconds=prefix_seconds)
    stats.update(consumed_work=meter.work,consumed_peak=meter.peak,counters=dict(meter.counts),
                 total_seconds=perf_counter()-start,rss=io.rss())
    io.write(out/('target-replay.json' if checking else 'target.json'),stats)


def panel_trials(out,spec,checking,max_words=2):
    start = perf_counter()
    baseline = io.bound(spec['panel_cases'])
    controls = {r['id']:r for r in baseline['cases']}
    arm = 'panel' if max_words==2 else 'panel-one-word'
    certificates = out/arm
    certificates.mkdir(exist_ok=True)
    previously = {r['id']:r for r in io.load(out/(arm+'.json'))['cases']} if checking else {}
    cases = []
    for name,source,incumbent in ordinary.corpus(io.bound(spec['panel_protocol'])):
        if name not in controls:
            continue
        r = controls[name]
        prefix, why = ordinary.panel.prepare(ordinary.panel.prior.load_seed(incumbent))
        assert not why
        diag = r['diag']
        assert r['proof'] is not None
        proof = ordinary.restore(PANEL,r['proof'])
        verdict,branches = ordinary.four.check(source,prefix,proof)
        assert verdict['answer'] is None
        raw = ordinary.branch_masks(branches)
        del branches
        v = prefix['order'][len(prefix['messages'])+diag['completed']]
        case = dict(id=name,pivot=v,previous_depth=diag['completed'])
        cases.append(case)
        # Preserve the recorded acquisition charge, including the baseline's failed attempt.
        meter = packed.Meter(diag['stored'],diag['work'])
        try:
            meter.reserve(diag['live'])
            bank,code = blocks.encode_frontier(raw,meter,max_words)
            case['live_variables'] = len(code)
            del raw
            meter.release(diag['live'])
            if checking and previously[name]['stop'] != 'complete':
                # No certificate is claimed for failed discovery. Its trace is in panel.json.
                case['stop'] = 'no-certificate'
                continue
            rel,stats = acquire_or_check(bank,code[v],meter,certificates/(name+'.bin'),checking)
            case.update(stop='complete',depth=diag['completed']+1,**stats)
        except packed.LimitReached as stop:
            case.update(stop=stop.resource,required=stop.required,work=meter.work,peak=meter.peak)
        if checking and previously[name]['stop'] == 'complete':
            assert case['stop'] == 'complete' and rel.pairs == previously[name]['pairs']
    assert len(cases) == len(controls)
    io.write(out/(arm+('-replay.json' if checking else '.json')),
             dict(cases=cases,stops=Counter(r['stop'] for r in cases),seconds=perf_counter()-start,rss=io.rss()))


def control(out,spec):
    start = perf_counter()
    bank,alpha,following,meter = resume(spec)
    v,y = following[:2]
    with (out/'target.bin').open('rb',buffering=0) as stream:
        rel = blocks.project(bank,alpha.code[v],3,meter,certificate=stream)
    # Ordinary per-world resolution and minimization use the literal-set baseline and lifted caps.
    _, after = map(previous.prior.read_bank,io.read_certificate(
        io.bound(io.bound(spec['parent_protocol'])['offline_measure'])['snapshots']))
    assert {alpha.pack(c):m for c,m in after.items()} == bank
    branches = [{c for c,m in after.items() if m & (1 << w)} for w in range(4)]
    projected,_,_,counts = ordinary.independent_delta(branches,v,10**18)
    expected,_ = previous.prior.reduce_bank(ordinary.branch_masks(projected))
    def expand(bit):
        result = {}
        for w in blocks.WORLDS:
            for code in blocks.clauses(rel,w,bit):
                result[code] = result.get(code,0) | (1 << w)
        return result
    # Convert back to ordinary signed tuples for the independent minimizer.
    literal = {alpha.code[n] << (s<0):s for n in alpha.names for s in (n,-n)}
    def reduced(bit):
        decoded = {tuple(sorted(literal[b] for b in blocks.bits(c))):m for c,m in expand(bit).items()}
        bank,_ = previous.prior.reduce_bank(decoded)
        return bank,len(decoded)
    actual, raw_count = reduced(None)
    assert actual == expected
    full = [{c for c,m in expected.items() if m & (1 << w)} for w in blocks.WORLDS]
    _,_,pairs,copies,work = ordinary.independent_cost(full,y)
    next_control = dict(pivot=y,compatible_pairs=pairs,branch_pairs=copies,literal_work=work)
    folded = []
    for sign in (-y,y):
        bit = alpha.code[y] << (sign < 0)
        restricted = [{tuple(l for l in c if l != -sign) for c in world if sign not in c}
                      for world in projected]
        wanted,_ = previous.prior.reduce_bank(ordinary.branch_masks(restricted))
        got,raw = reduced(bit)
        assert got == wanted
        folded.append(dict(true_literal=sign,minimal_rows=len(got),raw_rows=raw))
    evidence = {}
    for width in (2,3):
        narrow = {c:m for c,m in after.items() if v in c or -v in c or len(c)<=width}
        tally = previous.neutral_pair_audit(narrow,v)
        evidence[str(width)] = tally
    assert evidence['3']['partially_covered']+evidence['3']['uncovered'] == rel.pairs
    io.write(out/'controls.json',dict(branch_pairs=counts['branch_pair_visits'],minimal_rows=len(actual),
             raw_block_rows=raw_count,cofactors=folded,width_controls=evidence,next_ordinary=next_control,
             seconds=perf_counter()-start,rss=io.rss()))


def panel_controls(out,spec):
    """Unbounded literal-set controls and the cost of an encoded input without a live literal copy."""
    start = perf_counter()
    runs = {r['id']:r for r in io.load(out/'panel.json')['cases']}
    baseline = {r['id']:r for r in io.bound(spec['panel_cases'])['cases']}
    matches, admission = {}, {}
    for name,source,incumbent in ordinary.corpus(io.bound(spec['panel_protocol'])):
        if name not in runs or runs[name]['stop'] not in ('complete','storage'):
            continue
        r = baseline[name]
        prefix,_ = ordinary.panel.prepare(ordinary.panel.prior.load_seed(incumbent))
        _,branches = ordinary.four.check(source,prefix,ordinary.restore(PANEL,r['proof']))
        raw = ordinary.branch_masks(branches)
        if runs[name]['stop'] == 'storage':
            d = r['diag']
            assert runs[name]['required'] == d['stored']+512+d['live']
            n = len({abs(v) for c in raw for v in c})
            words = max(1,(2*n+4+63)//64)
            admission[name] = dict(variables=n, rows=len(raw), retained=d['stored'],
                                   encoded_input_only=d['stored']+512+(words+1)*len(raw))
        else:
            v = runs[name]['pivot']
            narrow = {c:m for c,m in raw.items() if v in c or -v in c or len(c)<=3}
            tally = previous.neutral_pair_audit(narrow,v)
            kept = tally.get('partially_covered',0)+tally.get('uncovered',0)
            assert kept == runs[name]['pairs']
            matches[name] = dict(input_pairs=tally['compatible'],retained_pairs=kept)
    one = {r['id'] for r in io.load(out/'panel-one-word-replay.json')['cases'] if r['stop']=='complete'}
    two = {r['id'] for r in io.load(out/'panel-replay.json')['cases'] if r['stop']=='complete'}
    assert one <= two == set(matches)
    io.write(out/'panel-controls.json',dict(checked=matches,one_word=sorted(one),added=sorted(two-one),
                                          storage_stops=admission,seconds=perf_counter()-start,rss=io.rss()))


def run(out):
    out.mkdir()
    sources = ['experiments/cnf_parent_blocks.py','experiments/measure_cnf_parent_blocks.py',
               'solver/test_cnf_parent_blocks.py']
    spec = dict(parent=io.binding(PARENT/'checkpoint.json'),parent_manifest=io.binding(PARENT/'manifest.json'),
                parent_protocol=io.binding(PARENT/'protocol.json'),sixth_replay=io.binding(PARENT/'replay.json'),
                panel_protocol=io.binding(PANEL/'protocol.json'),panel_cases=io.binding(PANEL/'two.json'),
                sources={f:io.sha(f) for f in sources},limits=vars(ordinary.four.Limits()),
                design='Use all neutral clauses of width at most three, all four worlds and canonical parent IDs. '
                       'Charge each full bitmap operation in 64-bit words. Cap distinct retained pairs per pivot. '
                       'Cold-check by residual literal lookup. Compare with unrestricted ordinary resolution, '
                       'both next-variable restrictions, width two, and one- versus two-word parents on all 29 panel cuts.')
    io.write(out/'protocol.json',spec)
    for phase in ('target','target-replay','panel-one-word','panel-one-word-replay','panel','panel-replay','controls','panel-controls'):
        subprocess.run([sys.executable,'-m',__spec__.name,str(out),phase],check=True)
    cp = io.bound(spec['parent'])
    assert all(io.sha(f)==h for f,h in io.bound(spec['parent_manifest'])['artifacts'].items())
    cp['source_fingerprints'].update(spec['sources'])
    cp.update(parent_checkpoint=spec['parent'],parent_block_projection={
        k:io.binding(out/(k+'.json')) for k in ('protocol','target','target-replay','panel-one-word','panel-one-word-replay','panel','panel-replay','controls','panel-controls')})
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
        if phase in ('target-replay','panel-replay','panel-one-word-replay'):
            with patch.object(blocks,'discovery_rows',side_effect=AssertionError('Cold discovery call')):
                if phase=='target-replay':
                    target(directory,spec,True)
                else:
                    panel_trials(directory,spec,True,1 if 'one-word' in phase else 2)
        elif phase=='target':
            target(directory,spec,False)
        elif phase in ('panel','panel-one-word'):
            panel_trials(directory,spec,False,1 if 'one-word' in phase else 2)
        elif phase in ('controls','panel-controls'):
            (control if phase=='controls' else panel_controls)(directory,spec)
        else:
            raise ValueError(phase)
