"""Measure minimum lost sharing on signed raw inputs and verify the resulting models."""
from dataclasses import replace
from itertools import combinations
from pathlib import Path
from random import Random
import subprocess
import sys
from unittest.mock import patch

from experiments import cnf_pair_deficits as rule
from experiments import measure_cnf_linked_columns as old

io,packed,rectangles = old.io,old.packed,old.rectangles
PARENT = old.PARENT.parent/'cnf-linked-columns'
FILES = ('experiments/cnf_pair_deficits.py','experiments/measure_cnf_pair_deficits.py',
         'solver/test_cnf_pair_deficits.py')


def recipes():
    sizes = {'separate':(32,56),'bridge':(32,56),'three':(46,56),'overlap':(44,56),
             'mixed':(32,56),'five-clique':(40,56),'six-clique':(48,56),'seven-clique':(50,56),
             'twisted':(50,56),'twice-twisted':(52,56)}
    for index,(kind,heights) in enumerate(sizes.items()):
        for h in heights:
            for seed in range(2):
                for repair in (False,True):
                    yield dict(kind=kind,height=h,seed=2026121000+100*index+h+seed,repair=repair)


def name_of(rec):
    suffix = 'repair' if rec['repair'] else 'short'
    return 'deficit-{kind}-{height}-{seed}-'.format(**rec)+suffix


def geometry(rec):
    kind,h = rec['kind'],rec['height']
    if kind=='mixed':
        palettes = [2]*3+[3]*4
        cliques,slack = [range(3),range(3,7)],1
    elif kind=='overlap':
        palettes = [3]*11
        cliques,slack = [range(4),range(3,7),range(7,11)],1
    elif kind=='three':
        palettes = [3]*12
        cliques,slack = [range(4),range(4,8),range(8,12)],2
    elif kind in ('five-clique','six-clique','seven-clique','twisted','twice-twisted'):
        k = {'five-clique':5,'six-clique':6,'seven-clique':7,'twisted':7,'twice-twisted':7}[kind]
        palettes = [3]*(2*k)
        cliques,slack = [range(k),range(k,2*k)],2*(k-3)-1
        slack -= {'twisted':1,'twice-twisted':2}.get(kind,0)
    elif kind in ('separate','bridge'):
        palettes = [3]*8
        cliques,slack = [range(4),range(4,8)],1
    else:
        raise ValueError('Unknown deficit control')
    edges = [(0,4)] if kind=='bridge' else []
    edges.extend(pair for clique in cliques for pair in combinations(clique,2))
    w = h-len(palettes)+slack
    rng = Random(rec['seed'])
    parts,holes = [],[]
    first = 0
    for i,k in enumerate(palettes):
        cols = list(range(first,first+k))
        first += k
        rng.shuffle(cols)
        parts.append(((2*i,2*i+1),cols))
        holes.extend((j,2*i,2*i+1) for j in cols)
    if first>w:
        raise ValueError('Insufficient private columns')
    links = []
    twisted_edges = {'twisted':{(0,1)},'twice-twisted':{(0,1),(7,8)}}.get(kind,set())
    for a,b in edges:
        for d in range(palettes[a]):
            e = 1-d if (a,b) in twisted_edges and d<2 else d
            links.append(((2*a,parts[a][1][d]),(2*b,parts[b][1][e])))
    if rec['repair']:
        links.pop()
    return w,h,holes,links,parts


def control_source(rec):
    w,h,holes,links,_ = geometry(rec)
    raw = rectangles.generated(w,h,holes,rec['seed'])
    matrix = old.old.old.control_matrix(h,w,rec['seed'])
    raw.extend([-matrix[a][j],-matrix[b][k]] for (a,j),(b,k) in links)
    Random(rec['seed']+2).shuffle(raw)
    return raw


def reference(raw,matrix,parts):
    """Enumerate omitted subsets globally and color the retained pairs by signed compatibility."""
    clauses = {tuple(sorted(c)) for c in raw}
    h,w = len(matrix),len(matrix[0])
    if any(tuple(sorted(row)) not in clauses for row in matrix):
        raise ValueError('Missing reference demand')
    expected = {(j,a,b) for (a,b),cols in parts for j in cols}
    actual = {(j,a,b) for j,col in enumerate(zip(*matrix)) for a,b in combinations(range(h),2)
              if tuple(sorted((-col[a],-col[b]))) not in clauses}
    if expected!=actual:
        raise ValueError('Reference sharing relation changed')
    address = {-v:(r,j) for r,row in enumerate(matrix) for j,v in enumerate(row)}
    endpoints = {(r,j):(i,d) for i,(pair,cols) in enumerate(parts) for d,j in enumerate(cols) for r in pair}
    conflicts = {}
    for c in clauses:
        if len(c)!=2:
            continue
        a,b = (address[v] for v in c)
        if a[1]!=b[1]:
            x,y = endpoints[a],endpoints[b]
            conflicts.setdefault(x,set()).add(y)
            conflicts.setdefault(y,set()).add(x)

    def feasible(vertices,used):
        if not vertices:
            return used
        i,*rest = vertices
        for d in range(len(parts[i][1])):
            if not conflicts.get((i,d),set()).intersection(used):
                result = feasible(rest,used|{(i,d)})
                if result is not None:
                    return result
        return None

    n = len(parts)
    for k in range(n+1):
        for omitted in combinations(range(n),k):
            witness = feasible([i for i in range(n) if i not in omitted],set())
            if witness is not None:
                record = dict(minimum=k,slack=w+n-h)
                if k<=record['slack']:
                    record['placement'] = reference_model(raw,matrix,parts,witness)
                return record
    raise AssertionError('Omitting all pairs is feasible')


def reference_model(raw,matrix,parts,choices):
    """Extend and directly check the independent enumerator's best partial assignment."""
    w = len(matrix[0])
    selected = {r:parts[i][1][d] for i,d in choices for r in parts[i][0]}
    free = sorted(set(range(w))-set(selected.values()))
    owner = {}
    # Singleton rows can safely use any free column outside their own choice cells.
    avoid = {r:set(cols) for pair,cols in parts for r in pair}
    def place(r,seen):
        for j in free:
            if j in seen or j in avoid.get(r,()):
                continue
            seen.add(j)
            if j not in owner or place(owner[j],seen):
                owner[j] = r
                return True
        return False
    for r in range(len(matrix)):
        if r not in selected and not place(r,set()):
            raise ValueError('Independent coloring has no singleton extension')
    selected.update((r,j) for j,r in owner.items())
    placement = [selected[r] for r in range(len(matrix))]
    true = {v if placement[r]==j else -v for r,row in enumerate(matrix) for j,v in enumerate(row)}
    if not all(any(v in true for v in clause) for clause in raw):
        raise ValueError('Independent assignment fails its signed source')
    return placement


def cases(spec):
    parent = io.bound(spec['parent_protocol'])
    rows = io.bound(spec['parent_build'])['cases']
    proofs = io.bound(spec['parent_proofs'])
    for group,name,source,expected,_,ancestor in old.cases(parent):
        before = rows[name]
        if rectangles.digest(source)!=before['source']:
            raise ValueError('Inherited source changed')
        payload = proofs[name] if before.get('stored')=='new' else ancestor
        yield group,name,source,expected,before,payload if before.get('stored') else None
    for rec in spec['controls']:
        yield rec['kind'],name_of(rec),control_source(rec),'sat' if rec['repair'] else 'unsat',None,None


def trial(source,expected,limits=None):
    meter,trace = packed.Meter(limits=limits or packed.Limits()),{}
    row,proof = dict(verdict='open'),None
    try:
        mode,answer = rule.decide(source,meter,trace=trace)
        if answer.verdict not in ('open',expected):
            raise ValueError('Unexpected deficit verdict')
        row.update(verdict=answer.verdict,mode=mode)
        proof = answer.evidence
        if proof is not None:
            row['check_work'] = meter.work-trace['discovery_work']
    except packed.LimitReached as stop:
        row.update(stop=stop.resource,required=stop.required,stage='check' if trace else 'discovery')
    row.update(trace,work=meter.work,peak=meter.peak)
    if meter.counts['retain_deficit_matrix']:
        row.update(built=meter.counts['build_deficit_table'],hits=meter.counts['reuse_deficit_table'],
                   conditions=meter.counts['linked_condition'],resources=meter.counts['exclusive_resources'],
                   resource_matching=bool(meter.counts['bind_resource_matching']))
    return row,proof


def build(dest,spec):
    rows,proofs = {},{}
    for group,name,source,expected,before,inherited in cases(spec):
        row,proof = trial(source,expected)
        if before is None:
            before,_ = old.trial(source,expected)
        if name in rows or (before['verdict']!='open' and row['verdict']!=before['verdict']):
            raise ValueError(f'Duplicate or lost case {name}')
        row.update(group=group,expected=expected,source=rectangles.digest(source),
                   previous={k:before[k] for k in ('verdict','work','peak')})
        if proof is not None:
            payload = dict(source=row['source'],evidence=proof)
            row['stored'] = 'parent' if inherited==payload else 'new'
            if row['stored']=='new':
                proofs[name] = payload
        else:
            larger,_ = trial(source,expected,replace(packed.Limits(),work=4_000_000,storage=400_000))
            row['relaxed'] = {k:larger[k] for k in ('verdict','work','peak','stop') if k in larger}
        rows[name] = row
    io.write(dest/'build.json',dict(cases=rows,new_count=len(proofs)))
    io.write(dest/'proofs.json',proofs)


def replay(dest,spec):
    rows = io.load(dest/'build.json')['cases']
    proofs = io.load(dest/'proofs.json')
    controls = {name_of(rec):rec for rec in spec['controls']}
    checked,independent,seen = {},{},set()
    for _,name,source,expected,_,inherited in cases(spec):
        row = rows[name]
        if name in seen or rectangles.digest(source)!=row['source']:
            raise ValueError('Duplicate or mismatched replay source')
        seen.add(name)
        rec = controls.get(name)
        if rec is not None:
            w,h,_,_,parts = geometry(rec)
            matrix = old.old.old.control_matrix(h,w,rec['seed'])
            ref = reference(source,matrix,parts)
            cost = ref['minimum']
            if ('placement' in ref)!=(expected=='sat'):
                raise ValueError('Independent deficit disagrees')
            normalized = {tuple(sorted(c)) for c in source}
            if rec['repair']:
                if normalized-short or len(short-normalized)!=1:
                    raise ValueError('Repair must delete one signed clause')
            else:
                short = normalized
            independent[name] = ref
        if row['verdict']=='open':
            if 'stored' in row:
                raise ValueError('Open case retained evidence')
            continue
        payload = proofs.pop(name) if row['stored']=='new' else inherited
        if payload['source']!=row['source']:
            raise ValueError('Stale payload')
        proof = payload['evidence']
        meter,stats = packed.Meter(),{}
        meter.reserve(rule.evidence_words(proof))
        placement = None
        if isinstance(proof,dict) and proof.get('format')==rule.FORMAT:
            verdict,placement = rule.classify(source,proof,meter,stats=stats)
            if 'root_costs' in stats and rec and sum(stats['root_costs'])!=cost:
                raise ValueError('Minimum differs from independent enumeration')
            if 'root_costs' in stats:
                fresh = packed.Meter()
                fresh.reserve(rule.evidence_words(proof))
                try:
                    options = {'resources':False} if 'resources' in stats else {'reuse':False}
                    other,_ = rule.classify(source,proof,fresh,**options)
                except packed.LimitReached as stop:
                    other = 'open-'+stop.resource
                if other not in (expected,'open-work','open-storage'):
                    raise ValueError('Table reuse changed a decision')
                key = 'without_resource_matching' if 'resources' in stats else 'without_table_reuse'
                stats[key] = dict(verdict=other,work=fresh.work,built=fresh.counts['build_deficit_table'])
        else:
            verdict = rule.check(source,proof,meter)
        if verdict!=expected or verdict!=row['verdict'] or meter.work!=row['check_work']:
            raise ValueError('Cold checking disagrees')
        if placement is not None:
            true = {v if j==placement[r] else -v for r,line in enumerate(proof['matrix']) for j,v in enumerate(line)}
            cube = dict(format=rule.prior.prior.prior.dense.CUBE,literals=sorted(true,key=abs))
            independent_meter = packed.Meter()
            independent_meter.reserve(rule.evidence_words(cube))
            if rule.prior.check(source,cube,independent_meter)!='sat':
                raise ValueError('Lifted model fails its signed source')
            stats.update(placement=placement,cube_work=independent_meter.work)
        checked[name] = dict(work=meter.work,peak=meter.peak,**stats)
    if proofs or seen!=rows.keys():
        raise ValueError('Unused payloads or rows')
    io.write(dest/'replay.json',dict(cases=checked,reference=independent))


def run(dest):
    dest.mkdir()
    spec = dict(parent=io.binding(PARENT/'checkpoint.json'),sources={f:io.sha(f) for f in FILES},
                controls=list(recipes()),limits=vars(packed.Limits()),
                design='Retain all 1,505 sources and test private pairs with omitted groups and signed one-clause repairs.')
    for k in ('protocol','build','proofs','manifest'):
        spec['parent_'+k] = io.binding(PARENT/(k+'.json'))
    io.write(dest/'protocol.json',spec)
    for phase in ('build','replay'):
        subprocess.run([sys.executable,'-m',__spec__.name,str(dest),phase],check=True)
    if any(io.sha(f)!=v for f,v in io.bound(spec['parent_manifest'])['artifacts'].items()):
        raise ValueError('Parent artifact changed')
    io.write(dest/'checkpoint.json',dict(parent=spec['parent'],source_fingerprints=spec['sources'],
             pair_deficits={k:io.binding(dest/(k+'.json')) for k in ('protocol','build','proofs','replay')}))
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
            with patch.object(rule.prior.prior,'coordinates',side_effect=AssertionError), patch.object(rule.prior,'anchor_coordinates',side_effect=AssertionError):
                replay(dest,spec)
        else:
            raise ValueError('Unknown phase')
