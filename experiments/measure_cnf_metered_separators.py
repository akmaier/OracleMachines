"""Measure and cold-replay sparse separator decisions under the shared portfolio budget."""
import gzip
import json
import random
import subprocess
import sys
from itertools import combinations
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

from experiments import cnf_metered_separators as rule
from experiments import measure_cnf_triangular_exclusions as old

io, packed, rectangles = old.io, old.packed, old.rectangles
PARENT = Path('experiments/results/cnf-triangular-exclusions')
PANEL = PARENT.parent/'cnf-boolean-separator'/'panel.json'
SEED = 2026120121
FILES = ('experiments/cnf_metered_separators.py', 'experiments/measure_cnf_metered_separators.py',
         'solver/test_cnf_metered_separators.py', 'experiments/cnf_choice_separator.py',
         'experiments/cnf_boolean_separator.py', 'experiments/cnf_choice_forest.py')


def relabel(source, seed, omit=None):
    rng = random.Random(seed)
    names = sorted({abs(lit) for c in source for lit in c})
    shuffled = rng.sample(range(1, 8*len(names)+1), len(names))
    image = {v: w*rng.choice((-1, 1)) for v,w in zip(names, shuffled)}
    result = []
    for i,c in enumerate(source):
        row = [image[abs(v)] if v>0 else -image[-v] for v in c]
        rng.shuffle(row)
        result.append((i,row))
    rng.shuffle(result)
    return [c for i,c in result if i!=omit]


def boundary(kind, n):
    if kind=='color':
        domains = [[3*i+k for k in (1, 2, 3)] for i in range(n)]
        edges = [*combinations(range(4), 2), *((i-1,i) for i in range(4,n))]
        exclusions = [[-domains[i][k],-domains[j][k]] for i,j in edges for k in range(3)]
        return domains+exclusions, exclusions[0], exclusions[-1]
    # The first bit forces every successor. Removing the forward implication
    # repairs the conflict. Removing its converse leaves the conflict intact.
    forward = [[-i,i+1] for i in range(1,n)]
    reverse = [[i,-(i+1)] for i in range(1,n)]
    return [[1],[-n],*forward,*reverse], forward[0], reverse[0]


def fresh_panel(seed):
    gaps = io.load(PARENT/'separators.json')['cases']
    labels = io.load(PARENT/'build.json')['cases']
    for rec in io.load(PANEL):
        name = rec['id']
        if name not in gaps:
            continue
        if rectangles.digest(rec['source'])!=gaps[name]['source']:
            raise ValueError('Archived sparse input changed')
        seed += 1
        expected = labels[name]['expected']
        for prefix,offset in [('',0),('held-out-',104729)]:
            src = relabel(rec['source'],seed+offset)
            yield prefix+'renamed', 'separator-'+prefix+'renamed-'+name, src, expected
            if expected=='sat':
                edited = src[1:]
            else:
                units = {c[0] for c in src if len(c)==1}
                added = next(v for c in src for v in c if v not in units)
                edited = [*src,[added]]
            yield prefix+'edited', 'separator-'+prefix+'edited-'+name, edited, expected
    for kind in ('color','implication'):
        for n in (20,32,48):
            seed += 1
            base, repair, irrelevant = boundary(kind,n)
            # Apply the same signed bijection to the three versions before deletion.
            for variant,omit in [('short',None),('repair',repair),('irrelevant',irrelevant)]:
                source = relabel(base,seed,base.index(omit) if omit is not None else None)
                yield kind, f'separator-{kind}-{n}-{variant}', source, 'sat' if variant=='repair' else 'unsat'


def cases(spec):
    parent, build, proofs = (io.bound(spec['parent_'+k]) for k in ('protocol','build','proofs'))
    for group,name,source,expected,_,ancestor in old.cases(parent):
        before = build['cases'][name]
        if rectangles.digest(source)!=before['source']:
            raise ValueError('Inherited source changed')
        payload = proofs[name] if before.get('stored')=='new' else ancestor
        yield group,name,source,expected,before,payload if before.get('stored') else None
    panel = spec['generated_sources']
    if io.sha(panel['path'])!=panel['sha256']:
        raise ValueError('Fresh controls changed')
    with gzip.open(panel['path'],'rt') as stream:
        for group,name,source,expected in json.load(stream):
            yield group,name,source,expected,None,None


def trial(source, expected, **options):
    meter, tick = packed.Meter(), perf_counter()
    row, proof = dict(verdict='open'), None
    try:
        mode, proof = rule.propose(source,meter,**options)
        row.update(mode=mode,discovery_work=meter.work)
        if proof is not None:
            verdict = rule.check(source,proof,meter)
            if verdict!=expected:
                raise ValueError('Wrong verdict')
            row.update(verdict=verdict,check_work=meter.work-row['discovery_work'])
    except packed.LimitReached as stop:
        row.update(stop=stop.resource,required=stop.required,stage='check' if proof is not None else 'discovery')
        proof = None
    row.update(rectangles.ledger(meter,tick), tables=meter.counts['built_sparse_table'],
               hits=meter.counts['reused_sparse_table'])
    return row,proof


def build(dest,spec):
    start = perf_counter()
    rows,proofs = {},{}
    for group,name,source,expected,before,inherited in cases(spec):
        row,proof = trial(source,expected)
        if before is None:
            before,_ = old.trial(source,expected)
        if name in rows or (before['verdict']!='open' and before['verdict']!=row['verdict']):
            raise ValueError(f'Duplicate or lost case {name}: {row}')
        if row['tables']:
            plain,_ = trial(source,expected,reuse=False)
            row['without_reuse'] = {k:plain[k] for k in ('work','peak','verdict','tables')}
            if row.get('mode','').startswith('choice-'):
                bits,_ = trial(source,expected,boolean_only=True)
                row['boolean_only'] = {k:bits[k] for k in ('work','peak','verdict','mode','stop') if k in bits}
        row.update(group=group,expected=expected,source=rectangles.digest(source),
                   previous={k:before[k] for k in ('work','peak','verdict')})
        if proof is not None:
            payload = dict(source=row['source'],evidence=proof)
            row['stored'] = 'parent' if inherited==payload else 'new'
            if row['stored']=='new':
                proofs[name] = payload
        rows[name] = row
    io.write(dest/'proofs.json',proofs)
    io.write(dest/'build.json',dict(cases=rows,new_count=len(proofs),seconds=perf_counter()-start,rss_bytes=io.rss()))


def replay(dest,spec):
    import z3
    rows = io.load(dest/'build.json')['cases']
    proofs = io.load(dest/'proofs.json')
    checked, reference, seen = {},{},set()
    for _,name,source,expected,before,inherited in cases(spec):
        row = rows[name]
        if name in seen or row['source']!=rectangles.digest(source):
            raise ValueError('Build source changed')
        seen.add(name)
        if before is None or (before['verdict']=='open' and row['verdict']!='open'):
            # Separate engine reads only the raw signed clauses and verifies both labels.
            solver = z3.Solver()
            names = {abs(v):z3.Bool('v'+str(abs(v))) for c in source for v in c}
            solver.add([z3.Or([names[v] if v>0 else z3.Not(names[-v]) for v in c]) for c in source])
            result = str(solver.check())
            if result!=expected:
                raise ValueError(f'Independent solver {result} on {name}, expected {expected}')
            reference[name] = result
        if row['verdict']=='open':
            if 'stored' in row:
                raise ValueError('Unexpected open evidence')
            continue
        payload = proofs.pop(name) if row['stored']=='new' else inherited
        if payload['source']!=row['source']:
            raise ValueError('Certificate source changed')
        meter, tick = packed.Meter(), perf_counter()
        meter.reserve(rule.evidence_words(payload['evidence']))
        if rule.check(source,payload['evidence'],meter)!=expected or expected!=row['verdict']:
            raise ValueError('Cold replay disagrees')
        checked[name] = rectangles.ledger(meter,tick)
    if proofs or set(rows)!=seen:
        raise ValueError('Unused payloads or rows')
    io.write(dest/'replay.json',dict(cases=checked,z3_version=z3.get_version_string(),independent=reference))


def run(dest):
    dest.mkdir()
    panel = dest/'controls.json.gz'
    panel.write_bytes(gzip.compress(io.encode(list(fresh_panel(SEED))).encode(),mtime=0))
    spec = dict(parent=io.binding(PARENT/'checkpoint.json'),generated_sources=io.binding(panel),seed=SEED,
                limits=vars(packed.Limits()),sources={f:io.sha(f) for f in FILES},
                design='Retain 1263 signed sources. Relabel and edit the nine sparse gaps under two seeds, '
                       'using offset 104729 for the held-out transformations. Test a conflict, '
                       'a repair and an irrelevant deletion at three sizes of coloring and implication graphs.')
    for k in ('protocol','build','proofs','manifest'):
        spec['parent_'+k] = io.binding(PARENT/(k+'.json'))
    io.write(dest/'protocol.json',spec)
    for phase in ('build','replay'):
        subprocess.run([sys.executable,'-m',__spec__.name,str(dest),phase],check=True)
    if any(io.sha(f)!=v for f,v in io.bound(spec['parent_manifest'])['artifacts'].items()):
        raise ValueError('Parent artifact changed')
    io.write(dest/'checkpoint.json',dict(parent=spec['parent'],source_fingerprints=spec['sources'],
             metered_separators={k:io.binding(dest/(k+'.json')) for k in ('protocol','build','proofs','replay')}))
    io.write(dest/'manifest.json',dict(artifacts={str(p):io.sha(p) for p in sorted(dest.iterdir())}))


if __name__=='__main__':
    dest = Path(sys.argv[1])
    if len(sys.argv)==2:
        run(dest)
    else:
        spec = io.load(dest/'protocol.json')
        if any(io.sha(f)!=v for f,v in spec['sources'].items()):
            raise ValueError('Implementation changed')
        if sys.argv[2]=='build':
            build(dest,spec)
        elif sys.argv[2]=='replay':
            with patch.object(rule,'eliminate',side_effect=AssertionError), patch.object(rule,'transition',side_effect=AssertionError), \
                 patch.object(rule,'propose',side_effect=AssertionError):
                replay(dest,spec)
        else:
            raise ValueError('Unknown phase')
