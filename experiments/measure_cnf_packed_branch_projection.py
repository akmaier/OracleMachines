"""Build and cold-check packed e009 suffix snapshots against the previous ordinary-CNF audit."""
from collections import Counter, defaultdict
from pathlib import Path
import subprocess
import sys
from time import perf_counter

from experiments import audit_cnf_branch_subsumption as prior
from experiments import cnf_packed_branch_projection as packed

io = prior.io
PARENT = Path('experiments/results/cnf-branch-subsumption')


def frontier(spec, checking):
    old = io.bound(spec['previous_protocol'])
    source, prefix, five, sixth = prior.query(old)
    control = io.bound(old['downstream'])['downstream'][0]
    diag = control['diag'].copy()
    assert diag['completed'] == len(five) and diag['trace'][-1]['pivot'] == sixth
    diag['work'] -= diag['trace'][-1]['spent']  # failed sixth attempt in the historical control
    if checking:
        proof = prior.bench.restore(prior.PARENT, control['proof'])
        assert proof['selectors'] + [s['pivot'] for s in proof['steps']] == five
        verdict, branches = prior.four.check(source, prefix, proof)
        assert verdict['answer'] is None
        raw = prior.bench.branch_masks(branches)
    else:
        limits = prior.four.Limits()
        state, _ = prior.four.root(source, prefix, five[:2], limits)
        for v in five[2:]:
            state, _, _ = prior.four.advance(state, v, limits)
        assert (state.stored, state.work) == (diag['stored'], diag['work'])
        raw = state.bank
    following = prefix['order'][len(prefix['messages'])+6:][:8]
    return raw, diag, sixth, following


def trial(out, spec, checking):
    start = perf_counter()
    raw, diag, pivot, following = frontier(spec, checking)
    prefix_seconds = perf_counter() - start
    meter = packed.Meter(diag['stored'], diag['work'])
    raw_units = prior.four.payload(raw)
    meter.reserve(raw_units)
    meter.visit('input_size', len(raw))
    alphabet = packed.Alphabet(raw, meter)
    file = out/'snapshots.bin'
    if checking:
        assert io.sha(file) == io.load(out/'measure.json')['snapshots']['sha256']
    stages = []
    with file.open('rb' if checking else 'wb', buffering=0) as stream:
        def process(candidates, label):
            t = perf_counter()
            if checking:
                bank = packed.load_snapshot(stream, alphabet, meter)
                packed.verify(candidates, bank, meter)
            else:
                bank = packed.construct(candidates, meter)
                packed.write_snapshot(stream, bank, meter)
            stages.append(dict(stage=label, rows=len(bank), cumulative_work=meter.work,
                               peak=meter.peak, live=meter.live, seconds=perf_counter()-t))
            return bank

        before = process(packed.pack_rows(raw, alphabet, meter), 'minimize-input')
        del raw
        meter.release(raw_units)
        report = {}
        after = process(packed.candidates(before, alphabet.code[pivot], meter, report), 'project-sixth')
        if checking and stream.read(1):
            raise ValueError('Trailing snapshot data')
    retained = meter.live - 512
    totals = dict(meter.counts)
    snapshot_work, snapshot_peak = meter.work, meter.peak
    # Attempt the actual next original pivot from the committed state. A stopped
    # attempt owns its temporary bins and groups; the two snapshots survive it.
    seventh = following[0]
    downstream = {}
    try:
        with meter.attempt():
            for _ in packed.candidates(after, alphabet.code[seventh], meter, downstream):
                raise AssertionError('The original seventh pivot now passes planning')
    except packed.LimitReached as stop:
        downstream.update(pivot=seventh, stop=stop.resource, required=stop.required,
                          work=meter.work, peak=meter.peak)
    else:
        raise AssertionError('The original seventh pivot now completes')
    assert meter.live == retained + 512
    alternative = None
    if not checking:
        # This is a sibling probe from the committed sixth relation. Charge its
        # full inherited work and record the separate exploratory cost.
        sibling = packed.Meter(retained, snapshot_work)
        alternative = {}
        try:
            with sibling.attempt():
                packed.construct(packed.candidates(after, alphabet.code[14], sibling, alternative), sibling)
        except packed.LimitReached as stop:
            alternative.update(pivot=14, stop=stop.resource, required=stop.required,
                               work=sibling.work, peak=max(snapshot_peak, sibling.peak))
        else:
            raise AssertionError('Persist and verify the newly completed sibling')
        assert sibling.live == retained + 512
    result = dict(prefix_seconds=prefix_seconds, live_variables=len(alphabet.names), stages=stages,
                  retained=retained, counters=totals, work=snapshot_work, peak=snapshot_peak,
                  sixth=report, next_original=downstream, alternative=alternative, snapshots=io.binding(file),
                  snapshot_bytes=file.stat().st_size, seconds=perf_counter()-start, rss=io.rss())
    io.write(out/('replay.json' if checking else 'measure.json'), result)


def neutral_pair_audit(bank, pivot):
    """Offline count by negative-parent ID. A neutral D covers A,B iff B contains D minus A."""
    positive = [(set(c)-{pivot},m) for c,m in bank.items() if pivot in c]
    negative = [(set(c)-{-pivot},m) for c,m in bank.items() if -pivot in c]
    neutral = [(set(c),m) for c,m in bank.items() if pivot not in c and -pivot not in c]
    postings = defaultdict(int)
    worlds = [0]*4
    for i,(clause,mask) in enumerate(negative):
        bit = 1 << i
        for v in clause:
            postings[v] |= bit
        for w in range(4):
            if mask & (1 << w):
                worlds[w] |= bit
    counts = Counter()
    for left, mask in positive:
        compatible = [right if mask & (1 << w) else 0 for w,right in enumerate(worlds)]
        conflicts = 0
        for v in left:
            conflicts |= postings[-v]
        all_pairs = compatible[0] | compatible[1] | compatible[2] | compatible[3]
        consistent = all_pairs & ~conflicts
        counts['compatible'] += all_pairs.bit_count()
        counts['tautological'] += (all_pairs & conflicts).bit_count()
        original = [r & consistent for r in compatible]
        needed = original.copy()
        for witness, tag in neutral:
            counts['neutral_records_examined'] += 1
            if not tag & mask:
                continue
            matches = consistent
            for v in witness:
                if v not in left:
                    matches &= postings[v]
                    if not matches:
                        break
            if matches:
                for w in range(4):
                    if tag & (1 << w):
                        needed[w] &= ~matches
        kept = needed[0] | needed[1] | needed[2] | needed[3]
        covered = 0
        for first, last in zip(original,needed):
            covered |= first & ~last
        counts['fully_covered'] += (consistent & ~kept).bit_count()
        counts['partially_covered'] += (kept & covered).bit_count()
        counts['uncovered'] += (kept & ~covered).bit_count()
    return dict(counts)


def offline_seventh(branches, after, v, alphabet, parent_run):
    """Compare two unrestricted projections, then measure a full snapshot and neutral-relative edits."""
    start = perf_counter()
    ordinary, _, _, diagnostics = prior.bench.independent_delta(branches, v, 10**18)
    original = prior.bench.branch_masks(ordinary)
    reduced, _ = prior.reduce_bank(original)
    unlimited = packed.Meter(parent_run['retained'], parent_run['work'], prior.UNBOUNDED)
    packed_parent = {alphabet.pack(c):m for c,m in after.items()}
    report = {}
    emitted = packed.construct(packed.candidates(packed_parent,alphabet.code[v],unlimited,report),unlimited)
    assert emitted == {alphabet.pack(c):m for c,m in reduced.items()}
    assert diagnostics['branch_pair_visits'] == report['branch_pairs']
    # The neutral part of the previous snapshot is implied by the pivot record.
    # A changed row carries its NEW four-bit mask, including zero for deletion.
    neutral = {c:m for c,m in after.items() if v not in c and -v not in c}
    edits = {c:reduced.get(c,0) for c in neutral.keys() | reduced.keys()
             if reduced.get(c,0) != neutral.get(c,0)}
    rebuilt = dict(neutral)
    for c,mask in edits.items():
        if mask:
            rebuilt[c] = mask
        else:
            del rebuilt[c]
    assert rebuilt == reduced
    size = prior.four.payload(reduced)
    delta = prior.four.payload(edits)
    return dict(rows=len(reduced), raw_rows=len(original), full_units=size,
                history_full=parent_run['retained']+1+size, changed_rows=len(edits),
                replacement_units=delta, history_replacements=parent_run['retained']+1+delta,
                packed_trial_peak=unlimited.peak, packed_trial_work=unlimited.work,
                seconds=perf_counter()-start)


def controls(out, spec):
    raw, _, pivot, following = frontier(spec, True)
    meter = packed.Meter()
    alphabet = packed.Alphabet(raw, meter)
    ref = io.bound(spec['offline_measure'])['snapshots']
    before, after = map(prior.read_bank, io.read_certificate(ref))
    with (out/'snapshots.bin').open('rb') as stream:
        for expected in (before, after):
            actual = packed.load_snapshot(stream, alphabet, meter)
            assert actual == {alphabet.pack(c): m for c, m in expected.items()}
        assert not stream.read(1)
    branches = [{c for c,m in after.items() if m & (1 << i)} for i in range(4)]
    probes = []
    for v in following:
        _, _, pairs, copies, work = prior.bench.independent_cost(branches, v)
        probes.append(dict(pivot=v, pairs=pairs, branch_pairs=copies, legacy_projection_work=work))
    audit = {str(v):neutral_pair_audit(after,v) for v in (following[0],14)}
    for probe in probes:
        tally = audit.get(str(probe['pivot']))
        if tally:
            assert probe['pairs'] == tally['compatible'] == sum(tally[k] for k in
                ('tautological','fully_covered','partially_covered','uncovered'))
    parent_run = io.load(out/'measure.json')
    suffix = {str(v):offline_seventh(branches,after,v,alphabet,parent_run) for v in (following[0],14)}
    alt = parent_run['alternative']
    assert all(alt[k] == next(p[k] for p in probes if p['pivot'] == 14) for k in probes[0])
    for phase in ('measure', 'replay'):
        run = io.load(out/(phase+'.json'))
        assert all(run['next_original'][k] == probes[0][k] for k in probes[0])
        assert run['retained'] == io.bound(spec['offline_measure'])['retained_with_both_snapshots']
        assert run['sixth']['pairs'] == io.bound(spec['offline_measure'])['projection']['pairs']
    io.write(out/'controls.json', dict(equal_to_both_ordinary_snapshots=True, pivot=pivot,
                                       offline_snapshots=ref, next_eight=probes, neutral_parent_audit=audit,
                                       unrestricted_seventh=suffix))


def run(out):
    out.mkdir()
    sources = ('experiments/cnf_packed_branch_projection.py',
               'experiments/measure_cnf_packed_branch_projection.py',
               'solver/test_cnf_packed_branch_projection.py')
    spec = dict(parent=io.binding(PARENT/'checkpoint.json'), parent_manifest=io.binding(PARENT/'manifest.json'),
                previous_protocol=io.binding(PARENT/'protocol.json'), offline_measure=io.binding(PARENT/'measure.json'),
                sources={f:io.sha(f) for f in sources}, limits=vars(prior.four.Limits()),
                design='Width-ordered one-word arrivals, three signed anchors, cumulative legacy projection '
                       'and suffix work, logical storage including indexes and staging. Cold-check both '
                       'snapshots and consume the second at the next original pivot. Independent uncapped '
                       'controls compare against ordinary CNFs, audit the next eight group counts, and '
                       'measure minimal seventh snapshots and edits at pivots 10 and 14.')
    io.write(out/'protocol.json', spec)
    for phase in ('measure', 'replay', 'controls'):
        subprocess.run([sys.executable, '-m', __spec__.name, str(out), phase], check=True)
    cp = io.bound(spec['parent'])
    assert all(io.sha(f)==h for f,h in io.bound(spec['parent_manifest'])['artifacts'].items())
    cp['source_fingerprints'].update(spec['sources'])
    cp.update(parent_checkpoint=spec['parent'], packed_branch_projection={
        k:io.binding(out/(k+'.json')) for k in ('protocol','measure','replay','controls')})
    io.write(out/'checkpoint.json',cp)
    io.write(out/'manifest.json',dict(artifacts={str(f):io.sha(f) for f in sorted(out.iterdir())}))


if __name__ == '__main__':
    out = Path(sys.argv[1])
    if len(sys.argv) == 2:
        run(out)
    else:
        spec = io.load(out/'protocol.json')
        assert all(io.sha(f)==h for f,h in spec['sources'].items())
        phase = sys.argv[2]
        if phase == 'controls':
            controls(out,spec)
        elif phase in ('measure','replay'):
            trial(out,spec,phase=='replay')
        else:
            raise ValueError(phase)
