"""Measure partner branching with one unmatched row and learned resource pools."""
from collections import Counter
from contextlib import ExitStack
from pathlib import Path
from time import perf_counter
from unittest.mock import patch
import gzip
import json
import subprocess
import sys

from experiments import cnf_singleton_partner_tree as rule
from experiments import measure_cnf_singleton_chord as old

io, packed, rectangles = old.io, old.packed, old.rectangles
PARENT = Path('experiments/results/cnf-singleton-chord')
FILES = ('experiments/cnf_singleton_partner_tree.py', 'experiments/measure_cnf_singleton_partner_tree.py',
         'solver/test_cnf_singleton_partner_tree.py')


def joint_shape(k, half, kind):
    """Four restricted vertices can only be covered by taking both disjoint chords."""
    width, size = k+half+1, 2*half+1
    offset = 2*k
    if kind.startswith('shared'):
        width, height, holes = old.chord_shape(k,half,'blocked')
        holes.append((0,offset+1,offset+7))
        if kind == 'shared-repair':
            holes.append((k,offset+1,offset+7))
        return width, height, holes
    holes = [(j,2*i,2*i+1) for i in range(k) for j in range(k)]
    restricted = {1,3,6,9}
    for i in range(size):
        a,b = sorted((i,(i+1)%size))
        cols = (0,) if a in restricted or b in restricted else range(k,width)
        holes.extend((j,offset+a,offset+b) for j in cols)
    holes += [(k,offset+1,offset+6),(k,offset+3,offset+9)]
    if kind == 'joint-repair':
        holes.append((k+1,offset+3,offset+9))
    return width, 2*width-1, holes


def squares_shape(n, repair, linked=False):
    """Each independent four-cycle must put one of two edges in the same pool."""
    width = 2*n+1
    holes = []
    for i in range(n):
        a = 4*i
        holes.extend((j,a,a+b) for b in (1,3) for j in range(n-1))
        holes.extend([(n+i,a+1,a+2),(n+i,a+2,a+3)])
    if linked:
        holes.extend((2*n,4*i+2,4*(i+1)+2) for i in range(n-1))
    if repair:
        holes.append((n-1,4*n-4,4*n-3))
    return width, 2*width-1, holes


def fresh_panel(seed):
    for k, half in ((4,5),(12,6),(20,8)):
        for kind in ('joint','joint-repair','shared','shared-repair'):
            width, height, holes = joint_shape(k,half,kind)
            seed += 1
            yield ('partners-'+kind, f'partners-{k}-{half}-{kind}', rectangles.generated(width,height,holes,seed),
                   'sat' if kind.endswith('repair') else 'unsat')
    for n in (4,7,10,12):
        for linked in (False,True):
            for repair in (False,True):
                width, height, holes = squares_shape(n,repair,linked)
                seed += 1
                kind = 'linked' if linked else 'squares'
                if repair:
                    kind += '-repair'
                yield ('partners-'+kind, f'partners-{n}-{kind}', rectangles.generated(width,height,holes,seed),
                       'sat' if repair else 'unsat')


def cases(spec):
    protocol = io.bound(spec['parent_protocol'])
    baseline = io.bound(spec['parent_build'])['cases']
    new = io.bound(spec['parent_proofs'])
    for group, name, source, expected, _, ancestor in old.cases(protocol):
        before = baseline[name]
        if rectangles.digest(source) != before['source']:
            raise ValueError('Inherited source changed')
        stored = before.get('stored')
        payload = new[name] if stored == 'new' else ancestor
        yield group, name, source, expected, before, payload if stored else None
    panel = spec['generated_sources']
    if io.sha(panel['path']) != panel['sha256']:
        raise ValueError('Generated source changed')
    with gzip.open(panel['path'], 'rt') as stream:
        for group, name, source, expected in json.load(stream):
            yield group, name, source, expected, None, None


def trial(source, expected, *, reuse=True, learn=True, parity=True, separate=True):
    meter, tick = packed.Meter(), perf_counter()
    row, proof = dict(verdict='open'), None
    try:
        mode, proof = rule.propose(source, meter, reuse=reuse, learn=learn, parity=parity, separate=separate)
        row.update(mode=mode, discovery_work=meter.work)
        if proof is not None:
            verdict = rule.check(source, proof, meter)
            if verdict != expected:
                raise ValueError('Verdict differs from expected')
            row.update(verdict=verdict, check_work=meter.work-row['discovery_work'])
    except packed.LimitReached as stop:
        row.update(stop=stop.resource, required=stop.required, stage='check' if proof is not None else 'discovery')
        proof = None
    row.update(work=meter.work, peak=meter.peak, seconds=perf_counter()-tick)
    row.update(branches=meter.counts['visit_singleton_branch'], reused_pools=meter.counts['reused_partner_pool'],
               generalized=meter.counts['new_pairs_in_reused_pool'], augmentations=meter.counts['partner_augmentation'])
    if isinstance(proof, dict) and proof.get('format') == rule.FORMAT:
        row.update(pools=len(proof.get('pools', ())), odd_pool_size=len(proof.get('odd_pool', ())),
                   separator_size=len(proof.get('removed', ())))
    return row, proof


def build(dest, spec):
    start = perf_counter()
    rows, new = {}, {}
    for group, name, source, expected, before, inherited in cases(spec):
        if name in rows:
            raise ValueError('Duplicate case name')
        row, proof = trial(source, expected)
        if before is None:
            before, _ = old.trial(source, expected)
        row.update(group=group, expected=expected, source=rectangles.digest(source),
                   previous={k: before[k] for k in ('verdict', 'work', 'peak')})
        if before['verdict'] != 'open' and before['verdict'] != row['verdict']:
            raise ValueError('Previously decided source lost')
        if proof is not None:
            payload = dict(source=row['source'], evidence=proof)
            row['payload_bytes'] = len(io.encode(payload).encode())
            if payload == inherited:
                row['stored'] = 'parent'
            else:
                new[name] = payload
                row['stored'] = 'new'
        if group.startswith(('chord-two-','partners-')):
            row['without_separator'], _ = trial(source, expected, separate=False)
            row['without_parity'], _ = trial(source, expected, parity=False)
            row['without_learning'], _ = trial(source, expected, learn=False, parity=False)
            row['without_matching_reuse'], _ = trial(source, expected, reuse=False)
        rows[name] = row
    io.write(dest/'proofs.json', new)
    io.write(dest/'build.json', dict(cases=rows, seconds=perf_counter()-start, rss_bytes=io.rss(),
                                   new_count=len(new), new_bytes=(dest/'proofs.json').stat().st_size))


def replay(dest, spec):
    start = perf_counter()
    rows, new = io.load(dest/'build.json')['cases'], io.load(dest/'proofs.json')
    counts, checked = {}, {}
    controls = references = 0
    for group, name, source, expected, before, inherited in cases(spec):
        row = rows[name]
        counts.setdefault(group, Counter())[row['verdict']] += 1
        if before is None:
            controls += 1
            width = max(map(len, source))
            matrix = old.old.old.control_matrix(2*width-1, width, spec['seed']+controls)
            feasible = old.old.old.reference_feasible(source,matrix)
            if feasible != (expected == 'sat'):
                raise ValueError('Independent control label disagreement')
        if row['verdict'] == 'open':
            if 'stored' in row or name in new:
                raise ValueError('Unexpected open evidence')
            continue
        tick = perf_counter()
        payload = new.pop(name) if row['stored'] == 'new' else inherited
        if payload['source'] != rectangles.digest(source):
            raise ValueError('Wrong source for proof')
        proof, meter = payload['evidence'], packed.Meter()
        meter.reserve(rule.evidence_words(proof))
        verdict = rule.check(source, proof, meter)
        if verdict != expected or verdict != row['verdict']:
            raise ValueError('Cold replay disagreement')
        checked[name] = rectangles.ledger(meter, tick)
        if isinstance(proof, dict) and proof.get('format') == rule.FORMAT:
            if old.old.old.reference_feasible(source, proof['matrix']):
                raise ValueError('Independent singleton pairing exists')
            references += 1
    if new:
        raise ValueError('Unused new evidence')
    io.write(dest/'replay.json', dict(cases=checked, counts=counts, reference_refutations=references,
                                      reference_controls=controls, seconds=perf_counter()-start, rss_bytes=io.rss()))


def run(dest):
    dest.mkdir()
    seed = 2026120108
    panel = dest/'controls.json.gz'
    panel.write_bytes(gzip.compress(io.encode(list(fresh_panel(seed))).encode(), mtime=0))
    spec = dict(parent=io.binding(PARENT/'checkpoint.json'), parent_manifest=io.binding(PARENT/'manifest.json'),
                parent_protocol=io.binding(PARENT/'protocol.json'), parent_build=io.binding(PARENT/'build.json'),
                parent_proofs=io.binding(PARENT/'proofs.json'), generated_sources=io.binding(panel),
                sources={f: io.sha(f) for f in FILES}, seed=seed, limits=vars(packed.Limits()),
                design='Compare 695 inherited inputs and 28 joint-chord, shared-endpoint and independent cycle controls. '
                       'Independently verify all fresh labels, including open cases. Ablate the matching retained at forks '
                       'and the resource pools reused on different branches, with and without a global odd-component bound and leaf-center separator.')
    io.write(dest/'protocol.json', spec)
    for phase in ('build', 'replay'):
        subprocess.run([sys.executable, '-m', __spec__.name, str(dest), phase], check=True)
    assert all(io.sha(f) == digest for f, digest in io.bound(spec['parent_manifest'])['artifacts'].items())
    io.write(dest/'checkpoint.json', dict(parent=spec['parent'], source_fingerprints=spec['sources'],
             singleton_partner_tree={s: io.binding(dest/(s+'.json')) for s in ('protocol', 'build', 'proofs', 'replay')}))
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
                for module, names in ((rule, ('propose','singleton_evidence','solve_partners','find_separator')),
                                      (rule.tree, ('search','augment','rollback')), (rule.forced, ('peel','sharing_graph')),
                                      (rule.previous, ('propose','solve_chord','chord_partition')),
                                      (rule.previous.previous, ('solve_cycle','pool_shortage','paths_and_cycle')),
                                      (rule.previous.previous.previous, ('solve_paths',)), (rule.components, ('layout','components')),
                                      (rule.pairs, ('match_resources',)), (rule.matching, ('augment',)),
                                      (rule.forced.previous.frontier, ('optimize','evidence'))):
                    for name in names:
                        stack.enter_context(patch.object(module, name, side_effect=AssertionError('cold discovery')))
                replay(dest, spec)
        else:
            raise ValueError('Unknown phase')
