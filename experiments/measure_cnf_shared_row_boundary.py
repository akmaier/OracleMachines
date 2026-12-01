"""Measure dense shared-row relations and independently replay their decisions."""
from dataclasses import replace
from itertools import combinations
from pathlib import Path
from time import perf_counter
from unittest.mock import patch
import subprocess
import sys

from experiments import cnf_shared_row_boundary as rule
from experiments import measure_cnf_incident_positions as old

io, packed, rectangles = old.io, old.packed, old.rectangles
PARENT = old.PARENT.parent/'cnf-incident-positions'
FILES = ('experiments/cnf_shared_row_boundary.py', 'experiments/measure_cnf_shared_row_boundary.py',
         'solver/test_cnf_shared_row_boundary.py')


def recipes():
    seed = 2026120140
    for family in ('crossed','three-columns','triple','three-blocks','connected-ten'):
        sizes = (32,56,60,64) if family in ('crossed','three-blocks') else (32,56,60)
        for height in sizes:
            for sample in (0,1):
                seed += 1
                for repair in (False,True):
                    yield dict(family=family,height=height,sample=sample,repair=repair,seed=seed)

    for height in (32,56):
        seed += 1
        for link in ('uncoupled','blocking','neutral'):
            yield dict(family='link',height=height,sample=0,link=link,seed=seed)


def geometry(rec):
    kind,h = rec['family'],rec['height']
    if kind in ('crossed','link'):
        width = h-2
        holes = [(0,0,1),(0,2,3),(1,0,2),(1,1,3)]
        edit = (1,2,3)
    elif kind in ('three-columns','connected-ten'):
        width = h-3
        holes = [(0,0,1),(0,2,3),(1,0,1),(1,2,3),(2,1,4),(2,2,5)]
        if kind=='connected-ten':
            holes.extend([(2,1,6),(2,1,7),(2,2,8),(2,2,9)])
        edit = (2,4,5)
    elif kind=='three-blocks':
        width = h-4
        holes = [(2*k+j,4*k+a,4*k+b) for k in range(3)
                 for j,a,b in ((0,0,1),(0,2,3),(1,0,2),(1,1,3))]
        edit = (1,2,3)
    elif kind=='triple':
        width = h-3
        holes = [(0,0,1),(0,0,2),(0,1,2),(1,2,3)]
        edit = (1,3,4)
    else:
        raise ValueError('Unknown control family')
    return width, h, holes+[edit] if kind=='link' or rec['repair'] else holes


def name_of(rec):
    variant = rec['link'] if rec['family']=='link' else ('repair' if rec['repair'] else 'short')
    return 'boundary-{family}-{height}-{sample}-'.format(**rec)+variant


def control_source(rec):
    width,height,holes = geometry(rec)
    source = rectangles.generated(width,height,holes,rec['seed'])
    if rec['family']=='link' and rec['link']!='uncoupled':
        matrix = old.control_matrix(height,width,rec['seed'])
        a,b = (0,1) if rec['link']=='blocking' else (1,0)
        clause = [-matrix[0][a],-matrix[2][b]]
        source.insert((17*rec['seed'])%(len(source)+1),clause)
    if rec['sample']==1:
        matrix = old.control_matrix(height,width,rec['seed'])
        address = {-v:(j,i) for i,row in enumerate(matrix) for j,v in enumerate(row)}
        def order(clause):
            if len(clause)!=2:
                return width,0,0
            j,r = address[clause[0]]
            _,s = address[clause[1]]
            return j,min(r,s),max(r,s)
        source.sort(key=order)
    return source


def cases(spec):
    parent, build, proofs = (io.bound(spec['parent_'+k]) for k in ('protocol','build','proofs'))
    for group,name,source,expected,_,ancestor in old.cases(parent):
        before = build['cases'][name]
        if rectangles.digest(source)!=before['source']:
            raise ValueError('Inherited source changed')
        payload = proofs[name] if before.get('stored')=='new' else ancestor
        yield group,name,source,expected,before,payload if before.get('stored') else None
    for rec in spec['controls']:
        source = control_source(rec)
        sat = rec['link']!='blocking' if rec['family']=='link' else rec['repair']
        yield rec['family'],name_of(rec),source,'sat' if sat else 'unsat',None,None


def trial(source, expected, limits=None):
    meter,tick = packed.Meter(limits=limits or packed.Limits()),perf_counter()
    trace,proof = {},None
    row = dict(verdict='open')
    try:
        mode,answer = rule.decide(source,meter,trace=trace)
        if answer.verdict not in ('open',expected):
            raise ValueError('Source decision disagrees with expected truth')
        row.update(mode=mode,verdict=answer.verdict)
        proof = answer.evidence
        if proof is not None:
            row['check_work'] = meter.work-trace['discovery_work']
    except packed.LimitReached as stop:
        row.update(stop=stop.resource,required=stop.required,stage='check' if trace else 'discovery')
    row.update(trace,**rectangles.ledger(meter,tick))
    if meter.counts['retain_boundary_certificate']:
        row.update(components=meter.counts['boundary_component'],tables=meter.counts['boundary_table'],
                   hits=meter.counts['reuse_boundary_relation'],
                   complement_work=meter.counts['inferred_boundary_cell'],
                   sampled_clauses=meter.counts['sample_boundary_clause']//2,source_clauses=len(source))
    return row,proof


def build(dest,spec):
    rows,proofs = {},{}
    for group,name,source,expected,before,inherited in cases(spec):
        row,proof = trial(source,expected)
        if before is None:
            before,_ = old.trial(source,expected)
        if name in rows or (before['verdict']!='open' and row['verdict']!=before['verdict']):
            raise ValueError(f'Duplicate or lost case {name}')
        row.update(expected=expected,group=group,source=rectangles.digest(source),
                   previous={k:before[k] for k in ('work','peak','verdict')})
        if proof is not None:
            payload = dict(source=row['source'],evidence=proof)
            row['stored'] = 'parent' if inherited==payload else 'new'
            if row['stored']=='new':
                proofs[name] = payload
        elif row.get('mode')=='shared-row-boundary' or group=='link':
            larger,_ = trial(source,expected,replace(packed.Limits(),work=4_000_000,storage=400_000))
            row['relaxed'] = {k:larger[k] for k in ('verdict','mode','work','peak','stage','stop') if k in larger}
        rows[name] = row
    io.write(dest/'build.json',dict(cases=rows,new_count=len(proofs)))
    io.write(dest/'proofs.json',proofs)


def reference(matrix,source):
    """Enumerate assignments of exceptional rows to columns or to a private place."""
    raw = {tuple(sorted(c)) for c in source}
    if any(tuple(sorted(row)) not in raw for row in matrix):
        raise ValueError('Missing signed control demand')
    choices = []
    active = set()
    special = {}
    for j,col in enumerate(zip(*matrix)):
        permitted = {(i,j) for i,j in combinations(range(len(col)),2)
                     if tuple(sorted((-col[i],-col[j]))) not in raw}
        if permitted:
            special[j] = len(choices)
            choices.append(permitted)
            active.update(v for edge in permitted for v in edge)
    address = {-v:(r,j) for r,row in enumerate(matrix) for j,v in enumerate(row)}
    links = {}
    for clause in raw:
        if len(clause)!=2:
            continue
        (a,j),(b,k) = (address[v] for v in clause)
        if j!=k:
            if j not in special or k not in special or a not in active or b not in active:
                raise ValueError('Reference control links a nonexceptional cell')
            links.setdefault((a,special[j]),[]).append((b,special[k]))
            links.setdefault((b,special[k]),[]).append((a,special[j]))
    if len(matrix[0])-len(special)<len(active):
        raise ValueError('Too few ordinary columns for the reference assignment')
    vertices = sorted(active)
    domains = [[j for j,edges in enumerate(choices) if any(v in edge for edge in edges)] for v in vertices]
    occupied = [[] for _ in choices]

    def assign(i):
        if i==len(vertices):
            return sum(max(0,len(group)-1) for group in occupied)
        best = assign(i+1)
        v = vertices[i]
        for j in domains[i]:
            if any(other in occupied[k] for other,k in links.get((v,j),())):
                continue
            if all((other,v) in choices[j] for other in occupied[j]):
                occupied[j].append(v)
                best = max(best,assign(i+1))
                occupied[j].pop()
        return best

    best = assign(0)
    return dict(rows=len(vertices),columns=len(choices),capacity=len(matrix[0])+best,
                cross_clauses=sum(map(len,links.values()))//2)


def forest_comparison(rec,source):
    width,height,_ = geometry(rec)
    canonical = old.control_matrix(height,width,rec['seed'])
    columns = {frozenset(col) for col in zip(*canonical)}
    by_mode = {}
    for mode,mixed,complete in [('mixed',True,True),('full-trees',True,False),('file-order',False,True)]:
        meter = packed.Meter()
        proof = rule.coordinates(source,width,meter,mixed=mixed,complete=complete)
        if proof is None or columns!={frozenset(col) for col in zip(*proof['matrix'])}:
            raise ValueError('Different discovery orders recovered different signed columns')
        by_mode[mode] = dict(sampled=meter.counts['sample_boundary_clause']//2,
                             inferred=meter.counts['inferred_boundary_cell']//width,work=meter.work)
    return by_mode


def replay(dest,spec):
    rows = io.load(dest/'build.json')['cases']
    proofs = io.load(dest/'proofs.json')
    controls = {name_of(rec):rec for rec in spec['controls']}
    checked,independent,forests,seen = {},{},{},set()
    for group,name,source,expected,_,inherited in cases(spec):
        row = rows[name]
        if name in seen or rectangles.digest(source)!=row['source']:
            raise ValueError('Duplicate or mismatched replay source')
        seen.add(name)
        if name in controls:
            rec = controls[name]
            w,h,_ = geometry(rec)
            result = reference(old.control_matrix(h,w,rec['seed']),source)
            if (result['capacity']>=h)!=(expected=='sat'):
                raise ValueError('Independent assignment enumeration disagrees')
            independent[name] = result
            if rec['family']=='crossed' and h==60 and not rec['repair']:
                forests[name] = forest_comparison(rec,source)
            normalized = {tuple(sorted(c)) for c in source}
            if rec['family']=='link':
                if rec['link']=='uncoupled':
                    unlinked = normalized
                elif unlinked-normalized or len(normalized-unlinked)!=1:
                    raise ValueError('Link control must add exactly one signed exclusion')
            elif rec['repair']:
                if normalized-previous or len(previous-normalized)!=1:
                    raise ValueError('Repair must delete exactly one signed exclusion')
            else:
                previous = normalized
        if row['verdict']=='open':
            if 'stored' in row:
                raise ValueError('Open case retained evidence')
            continue
        payload = proofs.pop(name) if row['stored']=='new' else inherited
        if payload['source']!=row['source']:
            raise ValueError('Stale payload')
        proof = payload['evidence']
        meter,tick = packed.Meter(),perf_counter()
        meter.reserve(rule.evidence_words(proof))
        with patch.object(rule,'coordinates',side_effect=AssertionError):
            if isinstance(proof,dict) and proof.get('format')==rule.FORMAT:
                verdict,placement = rule.classify(source,proof,meter)
            else:
                verdict,placement = rule.check(source,proof,meter),None
        if verdict!=row['verdict'] or verdict!=expected or meter.work!=row['check_work']:
            raise ValueError('Cold replay disagrees')
        checked[name] = rectangles.ledger(meter,tick)
        if group=='three-blocks' and isinstance(proof,dict) and proof.get('format')==rule.FORMAT:
            joined = packed.Meter()
            joined.reserve(rule.evidence_words(proof))
            try:
                joint_verdict,_ = rule.classify(source,proof,joined,factor=False)
                if joint_verdict!=verdict:
                    raise ValueError('Unfactored result disagrees')
            except packed.LimitReached as stop:
                joint_verdict = 'open-'+stop.resource
            checked[name]['without_factoring'] = dict(verdict=joint_verdict,work=joined.work,peak=joined.peak,
                                                      combination_work=joined.counts['combine_boundary_option'])
            checked[name]['factored_combination_work'] = meter.counts['combine_boundary_option']
        if placement is not None:
            # Independently evaluate the decoded assignment on every original signed clause.
            matrix = proof['matrix']
            true = {v if j==placement[r] else -v for r,line in enumerate(matrix) for j,v in enumerate(line)}
            cube = dict(format=rule.prior.dense.CUBE,literals=sorted(true,key=abs))
            independent_meter = packed.Meter()
            independent_meter.reserve(rule.prior.evidence_words(cube))
            if rule.prior.check(source,cube,independent_meter)!='sat':
                raise ValueError('Decoded assignment fails the signed source')
            checked[name].update(placement=placement,cube_check_work=independent_meter.work)
    if proofs or seen!=rows.keys():
        raise ValueError('Unused payloads or rows')
    io.write(dest/'replay.json',dict(cases=checked,reference_capacities=independent,forest_comparisons=forests))


def run(dest):
    dest.mkdir()
    spec = dict(parent=io.binding(PARENT/'checkpoint.json'),controls=list(recipes()),limits=vars(packed.Limits()),
                sources={f:io.sha(f) for f in FILES},design='Retain 1,347 sources. Compare exact overlapping '
                'row permissions on crossed pairs, three columns, triple sharing, independent blocks and a '
                'connected ten-row boundary, with one-exclusion repairs. Contrast an uncoupled formula '
                'with one blocking or harmless intercolumn exclusion.')
    for k in ('protocol','build','proofs','manifest'):
        spec['parent_'+k] = io.binding(PARENT/(k+'.json'))
    io.write(dest/'protocol.json',spec)
    for phase in ('build','replay'):
        subprocess.run([sys.executable,'-m',__spec__.name,str(dest),phase],check=True)
    if any(io.sha(f)!=v for f,v in io.bound(spec['parent_manifest'])['artifacts'].items()):
        raise ValueError('Parent artifact changed')
    io.write(dest/'checkpoint.json',dict(parent=spec['parent'],source_fingerprints=spec['sources'],
             shared_row_boundary={k:io.binding(dest/(k+'.json')) for k in ('protocol','build','proofs','replay')}))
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
            with patch.object(rule,'decide',side_effect=AssertionError):
                replay(dest,spec)
        else:
            raise ValueError('Unknown phase')
