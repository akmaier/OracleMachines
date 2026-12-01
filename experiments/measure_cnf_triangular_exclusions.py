"""Measure dense exclusion binding, exact column reuse, and nested pair domains."""
from collections import Counter
from dataclasses import replace
from itertools import combinations
from pathlib import Path
from time import perf_counter
from unittest.mock import patch
import gzip
import json
import subprocess
import sys

from experiments import cnf_triangular_exclusions as rule
from experiments import cnf_choice_separator as choice
from experiments import cnf_boolean_separator as boolean
from experiments import measure_cnf_bridge_messages as old
from experiments import measure_cnf_private_columns as private

io, packed, rectangles = old.io, old.packed, old.rectangles
PARENT = Path('experiments/results/cnf-bridge-messages')
FILES = ('experiments/cnf_triangular_exclusions.py','experiments/measure_cnf_triangular_exclusions.py',
         'solver/test_cnf_triangular_exclusions.py','experiments/cnf_choice_separator.py',
         'experiments/cnf_boolean_separator.py')
SEED = 2026120120


def geometry(kind, scale, variant):
    if kind in ('cycles','edge'):
        blocks = 14+scale
        size = 4*blocks-2*int(kind=='edge')
        height = size+7
        exclusions = set()
        start = 0
        for b in range(blocks):
            n = 2 if kind=='edge' and b==0 else 4
            exclusions.update((start+i,start+i+1) for i in range(n-1))
            exclusions.add((start,start+n-1))
            start += n
        if variant=='edit':
            exclusions.remove((0,1))
        holes = [(0,a,b) for a,b in combinations(range(size+1),2) if (a,b) not in exclusions]
        for j in (1,2):
            rows = range(size+1+3*(j-1),size+1+3*j)
            holes.extend((j,a,b) for a,b in combinations(rows,2))
        savings = (size//2+1)-1+4
        width = height-savings-int(variant!='enough')
        sat = variant=='enough' or (kind=='edge' and variant=='edit')
    else:
        p = 30+2*scale
        height,width = 2*p+2,p+2
        k = p//2
        # The tight half of the pairs share k-1 resources in the shortage.
        # A second nested domain, or an incomparable second half, tests routing.
        holes = []
        for i in range(p):
            if i<k:
                columns = list(range(k-int(variant!='enough')))
                if variant=='edit' and i==0:
                    columns.append(k-1)
            elif kind=='nested':
                columns = range(p)
            else:
                columns = range(k,p+1)
            holes.extend((j,2*i,2*i+1) for j in columns)
        sat = variant!='short'
    return width,height,holes,'sat' if sat else 'unsat'


def fresh_panel(seed):
    for kind in ('cycles','edge','nested','incomparable'):
        for scale in range(3):
            seed += 1
            for variant in ('enough','short','edit'):
                width,height,holes,expected = geometry(kind,scale,variant)
                name = f'triangle-index-{kind}-{scale}-{variant}'
                yield kind,name,rectangles.generated(width,height,holes,seed),expected


def cases(spec):
    # The parent's source iterator already validates its entire ancestry.
    protocol,baseline,proofs = (io.bound(spec['parent_'+k]) for k in ('protocol','build','proofs'))
    for group,name,source,expected,_,ancestor in old.cases(protocol):
        before = baseline['cases'][name]
        if rectangles.digest(source)!=before['source']:
            raise ValueError('Inherited source changed')
        stored = before.get('stored')
        payload = proofs[name] if stored=='new' else ancestor
        yield group,name,source,expected,before,payload if stored else None
    panel = spec['generated_sources']
    if io.sha(panel['path'])!=panel['sha256']:
        raise ValueError('Generated source changed')
    with gzip.open(panel['path'],'rt') as stream:
        for group,name,source,expected in json.load(stream):
            yield group,name,source,expected,None,None


def trial(source, expected, *, work_limit=None, **options):
    limits = packed.Limits()
    if work_limit is not None:
        limits = replace(limits,work=work_limit)
    meter, tick = packed.Meter(limits=limits),perf_counter()
    row, proof = dict(verdict='open'),None
    try:
        mode,proof = rule.propose(source,meter,**options)
        row.update(mode=mode,discovery_work=meter.work)
        if proof is not None:
            verdict = rule.check(source,proof,meter)
            if verdict!=expected:
                raise ValueError('Verdict differs from expected')
            row.update(verdict=verdict,check_work=meter.work-row['discovery_work'])
    except packed.LimitReached as stop:
        row.update(stop=stop.resource,required=stop.required,stage='check' if proof is not None else 'discovery')
        proof = None
    row.update(work=meter.work, peak=meter.peak, seconds=perf_counter()-tick,
               templates=meter.counts['constructed_column_template'], hits=meter.counts['reused_column_template'],
               nested_classes=meter.counts['nested_domain_classes'], edge_work=meter.counts['index_triangle_edge'],
               merge_work=meter.counts['merge_column_members'])
    return row,proof


def build(dest,spec):
    start = perf_counter()
    rows,proofs = {},{}
    for group,name,source,expected,before,inherited in cases(spec):
        row,proof = trial(source,expected)
        if before is None:
            before,_ = old.trial(source,expected)
            if row['verdict']=='open':
                extended,diagnostic = trial(source,expected,work_limit=4_000_000)
                row['extended_budget'] = {k:extended[k] for k in ('verdict','mode','discovery_work','check_work','work','peak')}
                row['extended_budget'].update(limit=4_000_000,source_clauses=len(source))
                if diagnostic['format']==rule.pairs.prior.capacity.FORMAT:
                    row['extended_budget']['required_clauses'] = len(diagnostic['demands'])+sum(
                        len(g)*(len(g)-1)//2 for g in diagnostic['groups'])
        if row['templates']:
            plain,_ = trial(source,expected,reuse=False)
            row['without_reuse'] = {k:plain[k] for k in ('work','peak','verdict','templates')}
        if row['nested_classes']:
            matching,_ = trial(source,expected,nested=False)
            row['without_nested'] = {k:matching[k] for k in ('work','peak','verdict')}
        if name in rows or (before['verdict']!='open' and before['verdict']!=row['verdict']):
            raise ValueError(f'Duplicate or lost case {name}: {row}')
        row.update(group=group,expected=expected,source=rectangles.digest(source),
                   previous={k:before[k] for k in ('verdict','work','peak')})
        if proof is not None:
            payload = dict(source=row['source'],evidence=proof)
            row['stored'] = 'parent' if inherited==payload else 'new'
            if row['stored']=='new':
                proofs[name] = payload
        rows[name] = row
    io.write(dest/'proofs.json',proofs)
    io.write(dest/'build.json',dict(cases=rows,new_count=len(proofs),new_bytes=(dest/'proofs.json').stat().st_size,
                                   seconds=perf_counter()-start,rss_bytes=io.rss()))


def reference_matching(matrix,source):
    """Price pair-only controls from actual signed clauses using independent augmenting paths."""
    raw = {tuple(sorted(c)) for c in source}
    if any(tuple(sorted(row)) not in raw for row in matrix):
        raise ValueError('Missing signed demand')
    domains,partner = {},{}
    for j,col in enumerate(zip(*matrix)):
        for a,b in combinations(range(len(col)),2):
            if tuple(sorted((-col[a],-col[b]))) not in raw:
                if partner.setdefault(a,b)!=b or partner.setdefault(b,a)!=a:
                    raise ValueError('Overlapping pair types')
                domains.setdefault((a,b),[]).append(j)
    assigned = {}
    def place(pair,seen):
        for j in domains[pair]:
            if j not in seen:
                seen.add(j)
                if j not in assigned or place(assigned[j],seen):
                    assigned[j] = pair
                    return True
        return False
    for pair in domains:
        place(pair,set())
    return len(matrix[0])+len(assigned)


def replay(dest,spec):
    tick = perf_counter()
    rows = io.load(dest/'build.json')['cases']
    proofs = io.load(dest/'proofs.json')
    checked,capacities,counts = {},{},{}
    for group,name,source,expected,before,inherited in cases(spec):
        row = rows[name]
        counts.setdefault(group,Counter())[row['verdict']]+=1
        if before is None:
            width = max(map(len,source))
            height = sum(len(raw)==width for raw in source)
            matrix = old.old.old.control_matrix(height,width,spec['seed']+1+len(capacities)//3)
            reference = private.reference_capacity if group in ('cycles','edge') else reference_matching
            capacity = reference(matrix,source)
            if (capacity>=height)!=(expected=='sat'):
                raise ValueError('Independent capacity disagrees')
            capacities[name] = dict(capacity=capacity,demands=height)
            if name.endswith('-short'):
                short = {tuple(sorted(c)) for c in source}
            elif name.endswith('-edit'):
                edited = {tuple(sorted(c)) for c in source}
                if len(short-edited)!=1 or edited-short:
                    raise ValueError('Expected exactly one exclusion deletion')
        if row['verdict']=='open':
            if 'stored' in row:
                raise ValueError('Unexpected open evidence')
            continue
        payload = proofs.pop(name) if row['stored']=='new' else inherited
        if payload['source']!=rectangles.digest(source):
            raise ValueError('Certificate source changed')
        start,meter = perf_counter(),packed.Meter()
        proof = payload['evidence']
        meter.reserve(rule.evidence_words(proof))
        if rule.check(source,proof,meter)!=expected or expected!=row['verdict']:
            raise ValueError('Cold replay disagrees')
        checked[name] = rectangles.ledger(meter,start)
        if isinstance(proof,dict) and proof.get('format')==rule.CUBE:
            # Complete the partial assignment independently and invoke the frozen raw checker.
            names = sorted({abs(lit) for raw in source for lit in raw})
            selected = set(proof['literals'])
            model = dict(format=rule.base.prior.cut.witness.FORMAT,names=names,values=[n in selected for n in names])
            audit = packed.Meter()
            audit.reserve(old.rule.evidence_words(model))
            if old.rule.check(source,model,audit)!='sat':
                raise ValueError('Completed cube failed the raw model checker')
            checked[name]['complete_model_check_work'] = audit.work
    if proofs:
        raise ValueError('Unused payloads')
    io.write(dest/'replay.json',dict(cases=checked,reference_capacities=capacities,counts=counts,
                                    seconds=perf_counter()-tick,rss_bytes=io.rss()))


def sparse_diagnostic(dest,spec):
    """Run the two archived separator methods under their original state limits."""
    rows = io.load(dest/'build.json')['cases']
    outcomes = {}
    for _,name,source,expected,_,_ in cases(spec):
        if rows[name]['verdict']!='open' or len(source)>256:
            continue
        arms = {}
        for label,method in (('choice',choice),('boolean',boolean)):
            counts = Counter()
            proof,diag = method.discover(source,counts)
            detail = diag['attempts'][-1] if diag.get('attempts') else diag
            answer = method.check(source,proof,Counter())['answer'] if proof is not None else None
            if answer is not None and answer!=(expected=='sat'):
                raise ValueError(f'Separator disagreement on {name}')
            arms[label] = dict(answer=answer,reason=diag['reason'],width=detail.get('maximum_separator_size'),
                               reserved_states=detail.get('reserved_states'),counters=dict(counts))
        outcomes[name] = dict(source=rectangles.digest(source),clauses=len(source),methods=arms)
    io.write(dest/'separators.json',dict(cases=outcomes,scope='Separate diagnostic using archived state limits.'))


def run(dest):
    dest.mkdir()
    panel = dest/'controls.json.gz'
    panel.write_bytes(gzip.compress(io.encode(list(fresh_panel(SEED))).encode(),mtime=0))
    spec = dict(parent=io.binding(PARENT/'checkpoint.json'),generated_sources=io.binding(panel),seed=SEED,
                limits=vars(packed.Limits()),sources={f:io.sha(f) for f in FILES},
                design='Retain 1,227 signed inputs. Test 36 signed thresholds, shortages and single deletions '
                       'on repeated cycles and pair domains. Compare column reuse and nested matching separately.')
    for k in ('protocol','build','proofs','manifest'):
        spec['parent_'+k] = io.binding(PARENT/(k+'.json'))
    spec['separator_parents'] = [io.binding(Path('experiments/results')/('cnf-'+k+'-separator')/'checkpoint.json')
                                 for k in ('choice','boolean')]
    io.write(dest/'protocol.json',spec)
    for phase in ('build','replay','separators'):
        subprocess.run([sys.executable,'-m',__spec__.name,str(dest),phase],check=True)
    assert all(io.sha(f)==v for f,v in io.bound(spec['parent_manifest'])['artifacts'].items())
    io.write(dest/'checkpoint.json',dict(parent=spec['parent'],source_fingerprints=spec['sources'],
             triangular_exclusions={k:io.binding(dest/(k+'.json')) for k in ('protocol','build','proofs','replay','separators')}))
    io.write(dest/'manifest.json',dict(artifacts={str(p):io.sha(p) for p in sorted(dest.iterdir())}))


if __name__=='__main__':
    dest = Path(sys.argv[1])
    if len(sys.argv)==2:
        run(dest)
    else:
        spec = io.load(dest/'protocol.json')
        assert all(io.sha(f)==v for f,v in spec['sources'].items())
        if sys.argv[2]=='build':
            build(dest,spec)
        elif sys.argv[2]=='replay':
            with patch.object(rule,'layout',side_effect=AssertionError('cold layout')), \
                 patch.object(rule,'nested_matching',side_effect=AssertionError('cold matching')), \
                 patch.object(rule,'propose',side_effect=AssertionError('cold proposal')), \
                 patch.object(rule.matching,'augment',side_effect=AssertionError('cold augment')):
                replay(dest,spec)
        elif sys.argv[2]=='separators':
            for binding in spec['separator_parents']:
                io.bound(binding)
            sparse_diagnostic(dest,spec)
        else:
            raise ValueError('Unknown phase')
