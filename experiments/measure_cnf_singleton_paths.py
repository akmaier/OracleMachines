"""Measure singletons, odd components and reusable Hall intervals on demand paths."""
from collections import Counter
from contextlib import ExitStack
from itertools import combinations
from pathlib import Path
from random import Random
from time import perf_counter
from unittest.mock import patch
import gzip
import json
import subprocess
import sys

from experiments import cnf_singleton_paths as rule
from experiments import measure_cnf_demand_resource_hall as old

io, packed, rectangles = old.io, old.packed, old.rectangles
PARENT = Path('experiments/results/cnf-demand-resource-hall')
FILES = ('experiments/cnf_singleton_paths.py', 'experiments/measure_cnf_singleton_paths.py',
         'solver/test_cnf_singleton_paths.py')


def path_shape(k, m, kind):
    """Attach an odd path of 2m+1 demands to k disjoint forced pairs."""
    width = k + m + 1
    height = 2*width-1
    offset = 2*k
    edges = [(j,2*i,2*i+1) for i in range(k) for j in range(k)]
    conflict = kind in ('conflict', 'repair', 'odd-cycle', 'triangle')
    for i in range(m):
        a = offset+2*i
        left = k if conflict and i == 1 else k+i
        right = k+m-2 if conflict and i == m-1 else k+i
        if kind == 'interior':
            if i == m//2:
                left = 0
            if i == m//2-1:
                right = 0
        if kind not in ('three-odd', 'joined') or i != 1:
            edges.append((left,a,a+1))
        if kind != 'three-odd' or i != 2:
            edges.append((right,a+1,a+2))
    # A coupling through the shared dense block and an alternative on the spare column.
    edges.extend([(0,height-3,height-2), (width-1,height-3,height-2)])
    if kind == 'repair':
        edges.append((width-1,height-2,height-1))
    if kind == 'odd-cycle':
        edges.append((width-1,offset,height-1))
    if kind == 'triangle':
        edges.append((k,offset,offset+2))
    return width, height, edges


def fresh_panel(seed):
    for k,m in ((4,4),(8,5),(12,6),(16,7),(20,8)):
        for kind in ('conflict','repair','interior','three-odd','joined','odd-cycle','triangle'):
            width,height,holes = path_shape(k,m,kind)
            seed += 1
            yield ('singleton-'+kind, f'singleton-{k}-{m}-{kind}',
                   rectangles.generated(width,height,holes,seed),
                   'unsat' if kind in ('conflict','three-odd') else 'sat')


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


def trial(source, expected, *, reuse=True, skip=True):
    meter, tick = packed.Meter(), perf_counter()
    row, proof = dict(verdict='open'), None
    try:
        mode, proof = rule.propose(source, meter, reuse=reuse, skip=skip)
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
    row.update(candidates=meter.counts['singleton_candidate'], retained=meter.counts['retained_singleton_matches'],
               augmentations=meter.counts['partner_augmentation'])
    if isinstance(proof, dict) and proof.get('format') == rule.FORMAT:
        odd = [path for path in proof['paths'] if len(path)%2]
        row.update(odd_paths=len(odd), halls=len(proof['halls']),
                   eligible=(len(odd[0])+1)//2 if len(odd) == 1 else 0)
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
        if group == 'slack' or group.startswith('singleton-') and group not in ('singleton-triangle','singleton-odd-cycle'):
            row['without_reuse'], _ = trial(source, expected, reuse=False)
            row['without_skips'], _ = trial(source, expected, skip=False)
        rows[name] = row
    io.write(dest/'proofs.json', new)
    io.write(dest/'build.json', dict(cases=rows, seconds=perf_counter()-start, rss_bytes=io.rss(),
                                   new_count=len(new), new_bytes=(dest/'proofs.json').stat().st_size))


def control_matrix(height, width, seed):
    rng = Random(seed)
    names = rng.sample(range(10, 1000000), height*width)
    signed = [n if rng.getrandbits(1) else -n for n in names]
    return [signed[i:i+width] for i in range(0,len(signed),width)]


def reference_feasible(source, matrix):
    """Independently enumerate each singleton and perfect pairing, including on odd cycles."""
    clauses = {tuple(sorted(set(r))) for r in source}
    height, width = len(matrix), len(matrix[0])
    if height != 2*width-1 or any(tuple(sorted(row)) not in clauses for row in matrix):
        raise ValueError('Missing reference demands')
    graph = [set() for _ in matrix]
    support = {}
    for j in range(width):
        neighbors = [set() for _ in matrix]
        for a,b in combinations(range(height),2):
            if tuple(sorted((-matrix[a][j],-matrix[b][j]))) in clauses:
                continue
            if neighbors[a] & neighbors[b]:
                raise ValueError('More than two demands can share in the reference')
            neighbors[a].add(b)
            neighbors[b].add(a)
            graph[a].add(b)
            graph[b].add(a)
            support.setdefault((a,b),[]).append(j)

    def can_assign(selected):
        owners = {}
        def place(pair, seen):
            for col in support[pair]:
                if col in seen:
                    continue
                seen.add(col)
                if col not in owners or place(owners[col], seen):
                    owners[col] = pair
                    return True
            return False
        return all(place(pair, set()) for pair in selected)

    def pair_remaining(live, selected):
        if not live:
            return can_assign(selected)
        a = min(live, key=lambda row: len(graph[row] & live))
        return any(pair_remaining(live-{a,b}, selected + [tuple(sorted((a,b)))]) for b in graph[a] & live)

    all_rows = set(range(height))
    return any(pair_remaining(all_rows-{row}, []) for row in range(height))


def check_triangle_control(source, matrix, k, m):
    # The first three path demands share a column, then there are m-2 pairs and two singletons.
    positions = [j for j in range(k) for _ in range(2)] + [k]*3
    positions += [k+j for j in range(1,m-1) for _ in range(2)] + [k+m-1,k+m]
    assignment = {abs(v): (v > 0) == (j == positions[i]) for i,row in enumerate(matrix) for j,v in enumerate(row)}
    return all(any(assignment[abs(v)] == (v > 0) for v in clause) for clause in source)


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
            _, k, m, _ = name.split('-',3)
            width = max(map(len, source))
            matrix = control_matrix(2*width-1, width, spec['seed']+controls)
            feasible = (check_triangle_control(source,matrix,int(k),int(m)) if group == 'singleton-triangle'
                        else reference_feasible(source,matrix))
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
            if reference_feasible(source, proof['matrix']):
                raise ValueError('Independent singleton pairing exists')
            references += 1
    if new:
        raise ValueError('Unused new evidence')
    io.write(dest/'replay.json', dict(cases=checked, counts=counts, reference_refutations=references,
                                      reference_controls=controls, seconds=perf_counter()-start, rss_bytes=io.rss()))


def run(dest):
    dest.mkdir()
    seed = 2026120105
    panel = dest/'controls.json.gz'
    panel.write_bytes(gzip.compress(io.encode(list(fresh_panel(seed))).encode(), mtime=0))
    spec = dict(parent=io.binding(PARENT/'checkpoint.json'), parent_manifest=io.binding(PARENT/'manifest.json'),
                parent_protocol=io.binding(PARENT/'protocol.json'), parent_build=io.binding(PARENT/'build.json'),
                parent_proofs=io.binding(PARENT/'proofs.json'), generated_sources=io.binding(panel),
                sources={f: io.sha(f) for f in FILES}, seed=seed, limits=vars(packed.Limits()),
                design='Compare 603 inherited inputs and 35 fresh one-singleton paths, parity controls, odd cycles and triples. '
                       'Independently verify all fresh labels, including open cases. Compare reuse of matched slots and '
                       'skipping singleton positions covered by one Hall subset against separate ablations.')
    io.write(dest/'protocol.json', spec)
    for phase in ('build', 'replay'):
        subprocess.run([sys.executable, '-m', __spec__.name, str(dest), phase], check=True)
    assert all(io.sha(f) == digest for f, digest in io.bound(spec['parent_manifest'])['artifacts'].items())
    io.write(dest/'checkpoint.json', dict(parent=spec['parent'], source_fingerprints=spec['sources'],
             singleton_paths={s: io.binding(dest/(s+'.json')) for s in ('protocol', 'build', 'proofs', 'replay')}))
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
                for module, names in ((rule, ('propose','solve_paths','singleton_evidence','paths_from_graph')),
                                      (rule.tree, ('search','augment')), (rule.forced, ('peel','sharing_graph')),
                                      (rule.previous, ('propose','projected_rows')), (rule.components, ('layout','components')),
                                      (rule.pairs, ('match_resources',)), (rule.matching, ('augment',)),
                                      (rule.forced.previous.frontier, ('optimize','evidence'))):
                    for name in names:
                        stack.enter_context(patch.object(module, name, side_effect=AssertionError('cold discovery')))
                replay(dest, spec)
        else:
            raise ValueError('Unknown phase')
