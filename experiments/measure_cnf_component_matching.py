"""Measure exact component optima and independently certify them from the original clauses."""
from collections import Counter
from itertools import combinations
from contextlib import ExitStack
from pathlib import Path
from time import perf_counter
from unittest.mock import patch
import gzip
import json
import subprocess
import sys

from experiments import cnf_component_matching as rule
from experiments import measure_cnf_pair_resource_split as old

io, packed = old.io, old.packed
rectangles = old.rectangles
PARENT = Path('experiments/results/cnf-pair-resource-split')
FILES = ('experiments/cnf_component_matching.py', 'experiments/measure_cnf_component_matching.py',
         'solver/test_cnf_component_matching.py')


def fresh_panel(seed):
    for k in (4, 8, 12, 16, 20, 24):
        for kind in ('separate', 'contended', 'repaired', 'bridge-conflict', 'bridge-repaired'):
            holes = [(j, 2*i, 2*i+1) for i in range(k) for j in range(k)]
            for block in (0, 1):
                a, c = 2*k+4*block, k+block
                holes.extend(((c, a, a+1), (c, a+2, a+3), (c if block == 0 else k+3, a+1, a+2)))
                alt = k+3 if block and kind == 'separate' else k+2
                holes.append((alt, a+2, a+3))
                if block and kind in ('repaired', 'bridge-repaired'):
                    holes.append((k+3, a+2, a+3))
            bridge = kind.startswith('bridge')
            if bridge:
                holes.append((0, 2*k+1, 2*k+2))
            expected = 'unsat' if kind in ('contended', 'bridge-conflict') else 'sat'
            seed += 1
            yield 'dense-bridge' if bridge else 'shared-slot', f'local-{k}-{kind}', rectangles.generated(
                k+4, 2*k+8, holes, seed), expected
    for k, blocks in ((4, 2), (8, 4), (12, 6), (14, 3)):
        for deficit in (False, True):
            holes = [(j, 2*i, 2*i+1) for i in range(k) for j in range(k)]
            for i in range(blocks):
                a, c = 2*k+4*i, k+2*i
                holes.extend(((c, a, a+1), (c, a+2, a+3), (c+1, a+1, a+2)))
                if i or not deficit:
                    holes.append((c+1, a+2, a+3))
            t, j = 2*k+4*blocks, k+2*blocks
            holes.extend((j, a, b) for a, b in combinations(range(t, t+3), 2))
            seed += 1
            kind = 'deficit' if deficit else 'enough'
            yield 'mixed-methods', f'methods-{k}-{blocks}-{kind}', rectangles.generated(
                j+2, t+4, holes, seed), ('unsat' if deficit else 'sat')


def cases(spec):
    protocol = io.bound(spec['parent_protocol'])
    baseline = io.bound(spec['parent_build'])['cases']
    new = io.bound(spec['parent_proofs'])
    for group, name, source, expected, _, ancestor_payload in old.cases(protocol):
        row = baseline[name]
        if rectangles.digest(source) != row['source']:
            raise ValueError('Parent source mismatch')
        evidence = None
        if row.get('stored') == 'new':
            evidence = new[name]
        elif row.get('stored') == 'parent':
            evidence = ancestor_payload
        yield group, name, source, expected, row, evidence
    panel = spec['generated_sources']
    if io.sha(panel['path']) != panel['sha256']:
        raise ValueError('Frozen fresh panel changed')
    with gzip.open(panel['path'], 'rt') as stream:
        for group, name, source, expected in json.load(stream):
            yield group, name, source, expected, None, None


def trial(source, expected, *, reuse=True):
    meter = packed.Meter()
    start = perf_counter()
    row = dict(verdict='open')
    proof = None
    try:
        mode, proof = rule.propose(source, meter, reuse=reuse)
        row.update(mode=mode, discovery_work=meter.work, discovery_seconds=perf_counter()-start)
        if proof is not None:
            tick = perf_counter()
            verdict = rule.check(source, proof, meter)
            if verdict != expected:
                raise ValueError('Wrong construction verdict')
            row.update(verdict=verdict, check_work=meter.work-row['discovery_work'], check_seconds=perf_counter()-tick)
    except packed.LimitReached as stop:
        row.update(stop=stop.resource, required=stop.required, stage='check' if proof is not None else 'discovery')
        proof = None
    row.update(work=meter.work, peak=meter.peak, seconds=perf_counter()-start,
               methods={kind:meter.counts['local_'+kind] for kind in ('matching', 'split', 'frontier', 'reuse')},
               frontier_transitions=meter.counts['frontier_transition'])
    return row, proof


def build(dest, spec):
    start = perf_counter()
    rows, new = {}, {}
    for group, name, source, expected, before, inherited in cases(spec):
        row, proof = trial(source, expected)
        if before is None:
            before, _ = old.trial(source, expected)
        row.update(group=group, expected=expected, source=rectangles.digest(source),
                   previous={k: before[k] for k in ('verdict', 'work', 'peak', 'seconds')})
        if proof is not None:
            payload = dict(source=row['source'], evidence=proof)
            row['payload_bytes'] = len(io.encode(payload).encode())
            if payload == inherited:
                row['stored'] = 'parent'
            else:
                row['stored'] = 'new'
                new[name] = payload
        if group in ('two-pivots', 'shared-slot', 'dense-bridge', 'mixed-methods'):
            row['without_template_reuse'], _ = trial(source, expected, reuse=False)
        rows[name] = row
    io.write(dest/'proofs.json', new)
    io.write(dest/'build.json', dict(cases=rows, seconds=perf_counter()-start, rss_bytes=io.rss(),
                                   new_count=len(new), new_bytes=(dest/'proofs.json').stat().st_size))


def reference_optimum(columns, n, packing):
    """Check a local witness and exhaust every packing that could beat it."""
    options = []
    used = score = 0
    for edges, mask in zip(columns, packing, strict=True):
        members = [i for i in range(n) if mask & (1 << i)]
        if (mask >> n or used & mask or len(members) == 1
                or any(pair not in edges for pair in combinations(members, 2))):
            raise ValueError('Reference packing disagrees with source')
        used |= mask
        score += max(0, len(members)-1)
        neighbors = [0]*n
        for a, b in edges:
            neighbors[a] |= 1 << b
        groups = []

        def cliques(prefix, candidates):
            while candidates:
                bit = candidates & -candidates
                candidates ^= bit
                group = prefix | bit
                if prefix:
                    groups.append((group.bit_count()-1, group))
                cliques(group, candidates & neighbors[bit.bit_length()-1])

        cliques(0, (1 << n)-1)
        options.append(sorted(groups, reverse=True) + [(0, 0)])
    options.sort(key=len)
    count = len(columns)
    suffix, max_size = [0]*(count+1), [1]*(count+1)
    for j in reversed(range(count)):
        largest = options[j][0][0]
        suffix[j] = suffix[j+1] + largest
        max_size[j] = max(max_size[j+1], largest+1)
    seen = {}

    def visit(j, occupied, gain):
        if gain > score:
            raise ValueError('Reference found a better local packing')
        remaining = n-occupied.bit_count()
        ceiling = min(suffix[j], remaining*(max_size[j]-1)//max_size[j])
        if gain+ceiling <= score or seen.get((j, occupied), -1) >= gain:
            return
        seen[j, occupied] = gain
        for improvement, group in options[j]:
            if not occupied & group:
                visit(j+1, occupied | group, gain+improvement)

    visit(0, 0, 0)
    return score


def reference_check(source, proof):
    matrix = proof['matrix']
    height, width = len(matrix), len(matrix[0])
    canonical = set(rule.prior.capacity.canonical(source, Counter()))
    if (any(tuple(sorted(row)) not in canonical for row in matrix)
            or len({abs(v) for row in matrix for v in row}) != height*width):
        raise ValueError('Reference demand binding failed')
    actual = [{(a,b) for a,b in combinations(range(height), 2)
               if tuple(sorted((-matrix[a][j], -matrix[b][j]))) not in canonical} for j in range(width)]
    claimed = [set() for _ in range(width)]
    total = 0
    for block in proof['blocks']:
        template = proof['templates'][block['template']]
        rows, cols = block['rows'], block['columns']
        local = []
        for j, submitted in zip(cols, template['upper']['pairs'], strict=True):
            recovered = {(u,v) for u,v in combinations(range(len(rows)), 2)
                         if tuple(sorted((rows[u], rows[v]))) in actual[j]}
            if recovered != {tuple(e) for e in submitted}:
                raise ValueError('Measured template differs from its unmodified source')
            claimed[j].update(tuple(sorted((rows[u], rows[v]))) for u,v in recovered)
            local.append(recovered)
        total += reference_optimum(local, len(rows), template['packing'])
    if actual != claimed or width + total >= height:
        raise ValueError('Reference composition failed')
    return len(proof['blocks'])


def replay(dest, spec):
    start = perf_counter()
    rows = io.load(dest/'build.json')['cases']
    new = io.load(dest/'proofs.json')
    counts, checked = {}, {}
    reference_optima = 0
    for group, name, source, expected, _, inherited in cases(spec):
        row = rows[name]
        counts.setdefault(group, Counter())[row['verdict']] += 1
        if row['verdict'] == 'open':
            if 'stored' in row or name in new:
                raise ValueError('Unexpected evidence for open input')
            continue
        tick = perf_counter()
        payload = new.pop(name) if row['stored'] == 'new' else inherited
        if payload['source'] != rectangles.digest(source):
            raise ValueError('Wrong evidence binding')
        meter = packed.Meter()
        meter.reserve(rule.evidence_words(payload['evidence']))
        verdict = rule.check(source, payload['evidence'], meter)
        if verdict != row['verdict'] or verdict != expected:
            raise ValueError('Cold replay disagreement')
        checked[name] = rectangles.ledger(meter, tick)
        if row.get('mode') == 'component-deficit':
            reference_optima += reference_check(source, payload['evidence'])
    if new:
        raise ValueError('Unused retained evidence')
    io.write(dest/'replay.json', dict(cases=checked, counts=counts, reference_optima=reference_optima, seconds=perf_counter()-start, rss_bytes=io.rss()))


def run(dest):
    dest.mkdir()
    seed = 2026113023
    panel = dest/'controls.json.gz'
    panel.write_bytes(gzip.compress(io.encode(list(fresh_panel(seed))).encode(), mtime=0))
    spec = dict(parent=io.binding(PARENT/'checkpoint.json'), parent_manifest=io.binding(PARENT/'manifest.json'),
                parent_protocol=io.binding(PARENT/'protocol.json'), parent_build=io.binding(PARENT/'build.json'),
                parent_proofs=io.binding(PARENT/'proofs.json'), generated_sources=io.binding(panel),
                sources={f: io.sha(f) for f in FILES}, seed=seed, limits=vars(packed.Limits()),
                design='Compare on 420 inherited signed inputs and 38 fresh controls. Couple two components '
                       'through one resource, repair the collision, then bridge to a dense matching block. '
                       'Mix all three local methods and compare template reuse against rebuilding. Independently '
                       'verify local optima on every new deficit from raw source clauses.')
    io.write(dest/'protocol.json', spec)
    for phase in ('build', 'replay'):
        subprocess.run([sys.executable, '-m', __spec__.name, str(dest), phase], check=True)
    assert all(io.sha(f) == digest for f, digest in io.bound(spec['parent_manifest'])['artifacts'].items())
    io.write(dest/'checkpoint.json', dict(parent=spec['parent'], source_fingerprints=spec['sources'],
             component_matching={s: io.binding(dest/(s+'.json')) for s in ('protocol', 'build', 'proofs', 'replay')}))
    io.write(dest/'manifest.json', dict(artifacts={str(p): io.sha(p) for p in sorted(dest.iterdir())}))


if __name__ == '__main__':
    dest = Path(sys.argv[1])
    if len(sys.argv) == 2:
        run(dest)
    else:
        spec = io.load(dest/'protocol.json')
        assert all(io.sha(f) == digest for f, digest in spec['sources'].items())
        if sys.argv[2] == 'build':
            build(dest, spec)
        elif sys.argv[2] == 'replay':
            with ExitStack() as stack:
                for module, names in ((rule, ('propose', 'local_evidence', 'matching_optimum', 'compile_local')),
                                      (rule.components, ('layout', 'describe', 'components')),
                                      (rule.split, ('find_split', 'solve_split', 'cover')),
                                      (rule.pairs, ('match_resources', 'pair_domains')),
                                      (rule.frontier, ('optimize', 'evidence')),
                                      (rule.matching, ('augment',)), (rule.prior, ('solve_cell',))):
                    for name in names:
                        stack.enter_context(patch.object(module, name, side_effect=AssertionError('cold discovery')))
                replay(dest, spec)
        else:
            raise ValueError('Unknown phase')
