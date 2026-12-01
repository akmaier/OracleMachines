"""Measure splitting larger occupancies while retaining residual matching information."""
from collections import Counter
from contextlib import ExitStack
from itertools import combinations
from pathlib import Path
from time import perf_counter
from unittest.mock import patch
import gzip
import json
import subprocess
import sys

from experiments import cnf_triple_occupancy as rule
from experiments import measure_cnf_singleton_partner_tree as old
from experiments.measure_cnf_singleton_paths import control_matrix

io, packed, rectangles = old.io, old.packed, old.rectangles
PARENT = Path('experiments/results/cnf-singleton-partner-tree')
FILES = ('experiments/cnf_triple_occupancy.py', 'experiments/measure_cnf_triple_occupancy.py',
         'solver/test_cnf_triple_occupancy.py')

LABELS = {'blocked':'unsat','repair':'sat','omit':'sat','empty':'sat','persistent':'unsat',
          'persistent-repair':'sat','double':'sat','double-conflict':'unsat','quad':'sat','quad-broken':'unsat'}


def shape(k, kind):
    """Separate k core pairs from a tail where columns can fit up to four rows."""
    capacity = k
    if kind in ('blocked','repair'):
        capacity = k-1
    if kind.startswith('persistent'):
        capacity = k-2
    holes = [(j,2*i,2*i+1) for i in range(k) for j in range(capacity)]
    if kind in ('repair','persistent-repair'):
        holes.append((capacity,0,1))
    tail = 5 if kind in ('blocked','repair') else 3

    def clique(j, rows):
        holes.extend((j,2*k+a,2*k+b) for a,b in combinations(rows,2))

    if kind.startswith('quad'):
        tail = 7
        clique(k,range(4))
        if kind == 'quad-broken':
            holes.remove((k,2*k+2,2*k+3))
    else:
        clique(k,range(3))
        if kind == 'omit':
            tail = 7
            for i in range(3):
                clique(k+1+i,(i,i+3))
        if kind.startswith('double'):
            tail = 9
            clique(k+1 if kind=='double' else k, range(3,6))
    height = 2*k+tail
    return (height+1)//2, height, holes


def fresh_panel(seed):
    for k in (4,10,16):
        for kind, expected in LABELS.items():
            w,h,holes = shape(k,kind)
            seed += 1
            yield 'occupancy-'+kind, f'occupancy-{k}-{kind}', rectangles.generated(w,h,holes,seed), expected


def reference_feasible(source, matrix, k):
    """Compute maximum sharing savings on the raw, deliberately disconnected controls."""
    clauses = {tuple(sorted(set(r))) for r in source}
    height, width = len(matrix), len(matrix[0])
    if any(tuple(sorted(row)) not in clauses for row in matrix):
        raise ValueError('Missing reference demand')
    domains = [[] for _ in range(k)]
    dp = {0:0}
    for j in range(width):
        tail, core = set(), []
        for a,b in combinations(range(height),2):
            if tuple(sorted((-matrix[a][j],-matrix[b][j]))) in clauses:
                continue
            if a >= 2*k:
                tail.add((a-2*k,b-2*k))
            elif a < 2*k and a%2==0 and b==a+1:
                core.append(a//2)
            else:
                raise ValueError('Unexpected reference edge')
        if core and tail:
            raise ValueError('Reference components share a column')
        for pair in core:
            domains[pair].append(j)
        if tail:
            after = dp.copy()
            for size in range(2,height-2*k+1):
                for rows in combinations(range(height-2*k),size):
                    if all(edge in tail for edge in combinations(rows,2)):
                        mask = sum(1 << i for i in rows)
                        for used,savings in dp.items():
                            if not used & mask:
                                merged = used | mask
                                after[merged] = max(after.get(merged,0),savings+size-1)
            dp = after
    return height-maximum_pairs(domains)-max(dp.values()) <= width


def maximum_pairs(domains):
    """Compute a fresh bipartite matching for a fixed set of demand pairs."""
    owner = {}
    def place(i, seen):
        for j in domains[i]:
            if j not in seen:
                seen.add(j)
                if j not in owner or place(owner[j],seen):
                    owner[j] = i
                    return True
        return False
    for i in range(len(domains)):
        place(i,set())
    return len(owner)


def reference_pair_only(source, matrix):
    """Enumerate all residual pairings from scratch under a cap of two per column."""
    clauses = {tuple(sorted(set(r))) for r in source}
    height, width = len(matrix), len(matrix[0])
    if height not in (2*width-1,2*width) or any(tuple(sorted(row)) not in clauses for row in matrix):
        raise ValueError('Missing reference rectangle')
    neighbors = [set() for row in matrix]
    support = {}
    for a,b in combinations(range(height),2):
        cols = [j for j in range(width) if tuple(sorted((-matrix[a][j],-matrix[b][j]))) not in clauses]
        if cols:
            support[a,b] = cols
            neighbors[a].add(b)
            neighbors[b].add(a)

    def visit(live, selected):
        if not live:
            return maximum_pairs([support[pair] for pair in selected]) == len(selected)
        a = min(live,key=lambda r: len(neighbors[r] & live))
        return any(visit(live-{a,b},selected+[tuple(sorted((a,b)))]) for b in neighbors[a] & live)

    all_rows = set(range(height))
    return any(visit(all_rows-set(singles),[]) for singles in combinations(all_rows,2*width-height))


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


def trial(source, expected, **options):
    meter, tick = packed.Meter(), perf_counter()
    row, proof = dict(verdict='open'), None
    try:
        mode, proof = rule.propose(source, meter, **options)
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
    row.update(branches=meter.counts['occupancy_branch'], transfers=meter.counts['transfer_column_assignment'],
               transferred_cuts=meter.counts['transferred_occupancy_cut'], augmentations=meter.counts['partner_augmentation'],
               large_groups=meter.counts['model_large_groups'], empty_columns=meter.counts['model_empty_columns'])
    if isinstance(proof, dict) and proof.get('format') == rule.FORMAT:
        row.update(cuts=len(proof['cuts']), pools=len(proof['pools']))
    return row, proof


def build(dest, spec):
    start = perf_counter()
    rows, new = {}, {}
    for group, name, source, expected, before, inherited in cases(spec):
        if name in rows:
            raise ValueError('Duplicate case name')
        row, proof = trial(source, expected)
        if before and before['verdict']=='open' and row['verdict']=='sat' and row['branches']:
            matrix, _ = rule.components.layout(source,packed.Meter())
            row['pair_only_feasible'] = reference_pair_only(source,matrix)
            if row['pair_only_feasible'] != (row['large_groups']==0):
                raise ValueError('Independent pair-only classification disagrees with pair-first search')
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
        if group.startswith('occupancy-') or row['branches']:
            for key, option in [('without_transfer',dict(transfer=False)), ('without_pool_reuse',dict(pool_reuse=False)),
                                ('large_first',dict(first=True))]:
                row[key], _ = trial(source, expected, **option)
        rows[name] = row
    io.write(dest/'proofs.json', new)
    io.write(dest/'build.json', dict(cases=rows, seconds=perf_counter()-start, rss_bytes=io.rss(),
                                   new_count=len(new), new_bytes=(dest/'proofs.json').stat().st_size))


def replay(dest, spec):
    start = perf_counter()
    rows, new = io.load(dest/'build.json')['cases'], io.load(dest/'proofs.json')
    counts, checked = {}, {}
    controls = 0
    for group, name, source, expected, before, inherited in cases(spec):
        row = rows[name]
        counts.setdefault(group, Counter())[row['verdict']] += 1
        if before is None:
            controls += 1
            width = max(map(len, source))
            matrix = control_matrix(2*width-1, width, spec['seed']+controls)
            feasible = reference_feasible(source,matrix,int(name.split('-')[1]))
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
    if new:
        raise ValueError('Unused new evidence')
    io.write(dest/'replay.json', dict(cases=checked, counts=counts,
                                      reference_controls=controls, seconds=perf_counter()-start, rss_bytes=io.rss()))


def run(dest):
    dest.mkdir()
    seed = 2026120109
    panel = dest/'controls.json.gz'
    panel.write_bytes(gzip.compress(io.encode(list(fresh_panel(seed))).encode(), mtime=0))
    spec = dict(parent=io.binding(PARENT/'checkpoint.json'), parent_manifest=io.binding(PARENT/'manifest.json'),
                parent_protocol=io.binding(PARENT/'protocol.json'), parent_build=io.binding(PARENT/'build.json'),
                parent_proofs=io.binding(PARENT/'proofs.json'), generated_sources=io.binding(panel),
                sources={f: io.sha(f) for f in FILES}, seed=seed, limits=vars(packed.Limits()),
                design='Compare the 723 inherited sources and 30 signed controls spanning single and multiple large '
                       'occupancies, empty columns, simultaneous sharing and four-row cliques. Check every fresh label '
                       'by independent raw-source savings optimization. Ablate previous column assignments and Hall '
                       'pools independently, and reverse the order of the occupancy choices.')
    io.write(dest/'protocol.json', spec)
    for phase in ('build', 'replay'):
        subprocess.run([sys.executable, '-m', __spec__.name, str(dest), phase], check=True)
    assert all(io.sha(f) == digest for f, digest in io.bound(spec['parent_manifest'])['artifacts'].items())
    io.write(dest/'checkpoint.json', dict(parent=spec['parent'], source_fingerprints=spec['sources'],
             higher_occupancy={s: io.binding(dest/(s+'.json')) for s in ('protocol', 'build', 'proofs', 'replay')}))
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
                for module, names in ((rule, ('propose','occupancy_evidence','search_case','index_groups')),
                                      (rule.previous, ('propose','singleton_evidence','solve_partners','find_separator')),
                                      (rule.tree, ('search','augment','rollback')), (rule.forced, ('peel','sharing_graph')),
                                      (rule.components, ('options','layout','components')), (rule.pairs, ('match_resources',)),
                                      (rule.matching, ('augment',)), (rule.forced.previous.frontier, ('optimize','evidence'))):
                    for name in names:
                        stack.enter_context(patch.object(module, name, side_effect=AssertionError('cold discovery')))
                replay(dest, spec)
        else:
            raise ValueError('Unknown phase')
