"""Audit strict subclause witnesses per cofactor at the first original downstream pivot."""
from collections import Counter, defaultdict
from pathlib import Path
import gzip
import json
import subprocess
import sys
from time import perf_counter

from experiments import measure_cnf_four_branch_projection as bench

four = bench.four
io = bench.io
PARENT = Path('experiments/results/cnf-four-branch-projection')
UNBOUNDED = four.Limits(pairs=10**18, work=10**18, storage=10**18)


def reduce_bank(bank):
    """Retain a clause only in branches with no shorter retained witness."""
    postings = defaultdict(list)
    kept = {}
    counts = Counter()
    for row in sorted(bank, key=lambda c:(len(c),c)):
        membership = bank[row]
        clause = frozenset(row)
        for literal in (0,*row):  # empty-clause witnesses are stored under 0
            for witness, mask in postings.get(literal, ()):
                counts['posting_visits'] += 1
                if membership & mask and len(witness) < len(row):
                    counts['subset_literal_bound'] += len(witness)
                    if witness <= clause:
                        membership &= ~mask
                        if not membership:
                            break
            if not membership:
                break
        if membership:
            key = min(row, key=lambda v:len(postings.get(v, ()))) if row else 0
            postings[key].append((clause, membership))
            kept[row] = membership
    counts['memberships_removed'] = sum(mask.bit_count() for mask in bank.values()) - sum(
        mask.bit_count() for mask in kept.values())
    return kept, dict(counts)


def encode_bank(bank):
    return [[mask,*c] for c,mask in sorted(bank.items())]


def read_bank(rows):
    bank = {}
    for entry in rows:
        if (type(entry) is not list or not entry or type(entry[0]) is not int or not 1 <= entry[0] <= four.ALL
                or any(type(v) is not int or not v for v in entry[1:])):
            raise ValueError('Invalid snapshot')
        bank[tuple(entry[1:])] = entry[0]
    if rows != encode_bank(bank):
        raise ValueError('Noncanonical snapshot')
    return bank


def verify_reduction(original, reduced):
    """Check both implications and minimality independently in each ordinary CNF.

    Bitsets indexed by missing literals exclude every candidate not contained in
    the query clause. Clauses present in both sets need no implication search.
    """
    counts = Counter()
    for i in range(4):
        bit = 1 << i
        supplied = {c for c,m in reduced.items() if m & bit}
        source = {c for c,m in original.items() if m & bit}
        if not supplied <= source:
            raise ValueError('Foreign clause or branch membership')
        indexed = sorted(supplied)
        posting = defaultdict(int)
        for j, row in enumerate(indexed):
            for literal in row:
                posting[literal] |= 1 << j
        universe = (1 << len(indexed))-1
        ids = {row:j for j,row in enumerate(indexed)}
        for row in source:
            literals = set(row)
            candidates = universe
            if row in ids:
                candidates &= ~(1 << ids[row])
            for v, used in posting.items():
                if v not in literals:
                    counts['bitset_word_bound'] += (len(indexed)+63)//64
                    candidates &= ~used
                    if not candidates:
                        break
            if bool(candidates) != (row not in supplied):
                raise ValueError('Missing subsumption witness or redundant submitted clause')
    return counts


def query(spec):
    source, prefix, five = bench.target(io.bound(spec['panel_protocol']))
    extra = prefix['order'][len(prefix['messages'])+5]
    return source, prefix, five, extra


def measure(out, spec):
    start = perf_counter()
    source, prefix, five, v = query(spec)
    proof, base_diag = four.build(source, prefix, five)
    assert base_diag['completed'] == 5
    _, residual = four.check(source, prefix, proof)
    bank = bench.branch_masks(residual)
    reduced, before_counts = reduce_bank(bank)
    before = four.payload(reduced)
    # Charge independent full snapshots on top of all previously retained messages.
    retained = base_diag['stored'] + before + 1
    state = four.State(reduced, base_diag['work'], retained, before)
    projected, delta, projection = four.advance(state, v, UNBOUNDED)
    assert projected is not None
    result, after_counts = reduce_bank(projected.bank)
    stored = retained + four.payload(result) + 1
    ref = out/'snapshots.json.gz'
    ref.write_bytes(gzip.compress(io.encode([encode_bank(reduced),encode_bank(result)]).encode(),mtime=0))
    io.write(out/'measure.json', dict(pivot=v, base=base_diag, input_rows=len(bank), reduced_rows=len(reduced),
             reduced_units=before, input_reduction=before_counts, projection=projection,
             raw_output_rows=len(projected.bank), raw_output_units=projected.live,
             raw_delta_units=projected.stored-retained, reduced_output_rows=len(result),
             reduced_output_units=four.payload(result), output_reduction=after_counts,
             retained_with_both_snapshots=stored, offline_history_with_delta=projected.stored,
             snapshots=io.binding(ref), gzip_bytes=ref.stat().st_size, seconds=perf_counter()-start,rss=io.rss()))


def replay(out, spec):
    start = perf_counter()
    source, prefix, five, v = query(spec)
    prior = io.bound(spec['downstream'])
    example = prior['downstream'][0]
    proof = bench.restore(PARENT,example['proof'])
    assert proof['selectors']+[s['pivot'] for s in proof['steps']] == five
    verdict, branches = four.check(source,prefix,proof)
    assert verdict['answer'] is None
    data = io.load(out/'measure.json')
    before, after = map(read_bank, io.read_certificate(data['snapshots']))
    counts = verify_reduction(bench.branch_masks(branches), before)
    branch_sets = [{c for c,m in before.items() if m & (1 << i)} for i in range(4)]
    live, planning, pairs, memberships, bound = bench.independent_cost(branch_sets, v)
    assert (live, pairs, memberships, bound) == (data['reduced_units'],data['projection']['pairs'],
           data['projection']['branch_pairs'],data['projection']['work_bound'])
    projected, _, delta_units, resolution = bench.independent_delta(branch_sets, v, 10**18)
    assert delta_units == data['raw_delta_units']
    counts.update(verify_reduction(bench.branch_masks(projected), after))
    assert example['diag']['stored']+live+four.payload(after)+2 == data['retained_with_both_snapshots']
    io.write(out/'replay.json',dict(verified=True, branches=4, counts=counts, resolution=resolution,
                                    seconds=perf_counter()-start,rss=io.rss()))


def run(out):
    out.mkdir()
    spec = dict(parent=io.binding(PARENT/'checkpoint.json'), parent_manifest=io.binding(PARENT/'manifest.json'),
                panel_protocol=io.binding(PARENT/'protocol.json'), downstream=io.binding(PARENT/'target.json'),
                sources={f:io.sha(f) for f in ('experiments/audit_cnf_branch_subsumption.py',
                                               'solver/test_cnf_branch_subsumption.py')},
                design='Offline natural sixth-pivot diagnosis. Delete branch memberships entailed by strict retained subclauses before and after projection. Account for both full reduced snapshots and retain the previous history. Independently verify implication, per-branch minimality and exact resolution from the source. This diagnostic lifts acquisition caps.')
    io.write(out/'protocol.json',spec)
    for phase in ('measure','replay'):
        subprocess.run([sys.executable,'-m',__spec__.name,str(out),phase],check=True)
    cp = io.bound(spec['parent'])
    assert all(io.sha(f)==h for f,h in io.bound(spec['parent_manifest'])['artifacts'].items())
    cp['source_fingerprints'].update(spec['sources'])
    cp.update(parent_checkpoint=spec['parent'], branch_subsumption={
        k:io.binding(out/(k+'.json')) for k in ('protocol','measure','replay')})
    io.write(out/'checkpoint.json',cp)
    io.write(out/'manifest.json',dict(artifacts={str(f):io.sha(f) for f in sorted(out.iterdir())}))


if __name__ == '__main__':
    out = Path(sys.argv[1])
    if len(sys.argv) == 2:
        run(out)
    else:
        spec = io.load(out/'protocol.json')
        assert all(io.sha(f)==h for f,h in spec['sources'].items())
        if sys.argv[2] == 'measure':
            measure(out,spec)
        elif sys.argv[2] == 'replay':
            replay(out,spec)
        else:
            raise ValueError(sys.argv[2])
