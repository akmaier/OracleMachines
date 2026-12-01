"""Measure checked cross-column exclusions, conditional reuse and tight choice reductions."""
from dataclasses import replace
from itertools import combinations, islice, product
from pathlib import Path
from random import Random
from time import perf_counter
from unittest.mock import patch
import subprocess
import sys

from experiments import cnf_linked_columns as rule
from experiments import measure_cnf_shared_row_boundary as old

io, packed, rectangles = old.io, old.packed, old.rectangles
PARENT = old.PARENT.parent/'cnf-shared-row-boundary'
FILES = ('experiments/cnf_linked_columns.py','experiments/measure_cnf_linked_columns.py',
         'experiments/cnf_residual_dag.py','experiments/cnf_metered_separators.py',
         'solver/test_cnf_linked_columns.py')


def recipes():
    seed = 2026120201
    for family,sizes in [('forced',(1,2)),('singletons',(1,)),('switch',(2,4,8)),('color',(4,6,8))]:
        for blocks in sizes:
            for height in (32,56):
                for ordering in ('shuffled','links-first'):
                    seed += 1
                    for repair in (False,True):
                        yield dict(family=family,blocks=blocks,height=height,order=ordering,repair=repair,seed=seed)
    for family,blocks,height in [('switch',12,56),('color',12,56),('switch',16,64),('color',16,64)]:
        seed += 1
        for repair in (False,True):
            yield dict(family=family,blocks=blocks,height=height,order='links-first',repair=repair,seed=seed)
    for n,h in [(8,32),(12,56)]:
        for repair in (False,True):
            yield dict(family='slack',blocks=n,height=h,order='shuffled',repair=repair,seed=2026120900+n)


def name_of(rec):
    suffix = 'repair' if rec['repair'] else 'short'
    return 'linked-{family}-{blocks}-{height}-{order}-'.format(**rec)+suffix


def geometry(rec):
    family,n,h = (rec[k] for k in ('family','blocks','height'))
    holes,links,parts = [],[],[]
    if family in ('color','slack'):
        width = h-n+int(family=='slack')
        for i in range(n):
            rows,cols = (2*i,2*i+1),range(3*i,3*i+3)
            holes.extend((j,*rows) for j in cols)
            parts.append((rows,cols))
        k = n//2 if family=='slack' else n
        edges = list(combinations(range(k),2)) if k==4 else (
            [(0,i) for i in range(1,k)]+[(i,i+1) for i in range(1,k-1)]+[(1,k-1)])
        if family=='slack':
            edges += [(a+k,b+k) for a,b in edges]
        for a,b in edges:
            for color in range(3):
                links.append(((2*a,3*a+color),(2*b,3*b+color)))
    else:
        width = h-2*n
        for i in range(n):
            r,j = 4*i,2*i
            rows,cols = range(r,r+4),range(j,j+2)
            holes.extend([(j,r,r+1),(j,r+2,r+3)])
            if family=='switch':
                holes.extend([(j+1,r,r+1),(j+1,r+2,r+3)])
            else:
                holes.extend([(j+1,r,r+2),(j+1,r+1,r+3),(j+1,r+2,r+3)])
            parts.append((rows,cols))
        if family=='switch':
            for i in range(n-1):
                links.extend([((4*i,2*i),(4*i+4,2*i+3)),((4*i,2*i+1),(4*i+4,2*i+2))])
            links.extend([((0,0),(4*n-4,2*n-2)),((0,1),(4*n-4,2*n-1))])
        elif family=='singletons':
            links.extend(((0,0),(4,j)) for j in range(2,width))
        elif family=='forced':
            # Leave a harmless link in the repaired source. On two blocks the
            # blocking clause joins their unique optimal orientations.
            links = [((0,1),(2,0)),((0,0),(2,1) if n==1 else (6,3))]
        else:
            raise ValueError('Unknown linked control')
    if rec['repair']:
        links.pop()
    return width,h,holes,links,parts


def control_source(rec):
    w,h,holes,links,_ = geometry(rec)
    source = rectangles.generated(w,h,holes,rec['seed'])
    matrix = old.old.control_matrix(h,w,rec['seed'])
    added = [[-matrix[a][j],-matrix[b][k]] for (a,j),(b,k) in links]
    if rec['order']=='links-first':
        size = len(source)+len(added)
        pos = islice(rule.prior.sample_positions(size,packed.Meter()),len(added))
        selected = dict(zip(pos,added))
        original = iter(source)
        return [selected[i] if i in selected else next(original) for i in range(size)]
    source.extend(added)
    Random(rec['seed']+1).shuffle(source)
    return source


def cases(spec):
    parent,build,proofs = (io.bound(spec['parent_'+k]) for k in ('protocol','build','proofs'))
    for group,name,source,expected,_,ancestor in old.cases(parent):
        before = build['cases'][name]
        if rectangles.digest(source)!=before['source']:
            raise ValueError('Inherited source changed')
        payload = proofs[name] if before.get('stored')=='new' else ancestor
        yield group,name,source,expected,before,payload if before.get('stored') else None
    for rec in spec['controls']:
        yield rec['family'],name_of(rec),control_source(rec),'sat' if rec['repair'] else 'unsat',None,None


def trial(source,expected,limits=None):
    meter,tick = packed.Meter(limits=limits or packed.Limits()),perf_counter()
    trace,proof = {},None
    row = dict(verdict='open')
    try:
        mode,answer = rule.decide(source,meter,trace=trace)
        if answer.verdict not in ('open',expected):
            raise ValueError('Unexpected linked verdict')
        row.update(mode=mode,verdict=answer.verdict)
        proof = answer.evidence
        if proof is not None:
            row['check_work'] = meter.work-trace['discovery_work']
    except packed.LimitReached as stop:
        row.update(stop=stop.resource,required=stop.required,stage='check' if trace else 'discovery')
    row.update(trace,**rectangles.ledger(meter,tick))
    if meter.counts['retain_linked_matrix']:
        row.update(links=meter.counts['distinct_link'],conditions=meter.counts['linked_condition'],
                   component_solves=meter.counts['solve_conditional_component'],
                   component_hits=meter.counts['reuse_conditional_component'],
                   variables=meter.counts['quotient_variables'],clauses=meter.counts['quotient_clauses'],
                   choice_variables=meter.counts['choice_variables'],choice_conflicts=meter.counts['choice_conflicts'],
                   anchor=bool(meter.counts['prepare_anchor_cells']))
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
                   previous={k:before[k] for k in ('work','peak','verdict')})
        if proof is not None:
            payload = dict(source=row['source'],evidence=proof)
            row['stored'] = 'parent' if inherited==payload else 'new'
            if row['stored']=='new':
                proofs[name] = payload
        else:
            larger,_ = trial(source,expected,replace(packed.Limits(),work=4_000_000,storage=400_000))
            row['relaxed'] = {k:larger[k] for k in ('verdict','mode','work','peak','stage','stop') if k in larger}
        rows[name] = row
    io.write(dest/'build.json',dict(cases=rows,new_count=len(proofs)))
    io.write(dest/'proofs.json',proofs)


def reference(matrix,source,parts):
    """Independently enumerate raw allowed placements per block, then assign singleton rows."""
    h,w = len(matrix),len(matrix[0])
    raw = {tuple(sorted(c)) for c in source}
    if any(tuple(sorted(row)) not in raw for row in matrix):
        raise ValueError('Missing signed reference demand')
    address = {-v:(r,j) for r,row in enumerate(matrix) for j,v in enumerate(row)}
    permitted = {(j,a,b) for j,col in enumerate(zip(*matrix)) for a,b in combinations(range(h),2)
                 if tuple(sorted((-col[a],-col[b]))) not in raw}
    domains,used_rows,used_cols = [],set(),set()
    total = w
    for rows,cols in parts:
        if not used_rows.isdisjoint(rows) or not used_cols.isdisjoint(cols):
            raise ValueError('Overlapping reference blocks')
        used_rows.update(rows)
        used_cols.update(cols)
        edges = {(j,a,b) for j in cols for a,b in combinations(rows,2)} & permitted
        permitted -= edges
        best = -1
        solutions = []
        for pattern in product((-1,*cols),repeat=len(rows)):
            if any(j>=0 and j==k and (j,a,b) not in edges
                   for (a,j),(b,k) in combinations(zip(rows,pattern),2)):
                continue
            gain = sum(max(0,pattern.count(j)-1) for j in cols)
            if gain>best:
                best,solutions = gain,[]
            if gain==best:
                solutions.append(tuple(zip(rows,pattern)))
        if any(j<0 or sum(k==j for _,k in sol)<2 for sol in solutions for _,j in sol):
            raise ValueError('Reference controls require saturated sharing blocks')
        domains.append(solutions)
        total += best
    slack = total-h
    if permitted or slack not in (0,1) or (slack and any(len(rows)!=2 for rows,_ in parts)):
        raise ValueError('Invalid reference capacity bound')
    conflicts = {}
    link_count = 0
    for c in raw:
        if len(c)!=2:
            continue
        a,b = (address[v] for v in c)
        if a[1]!=b[1]:
            conflicts.setdefault(a,set()).add(b)
            conflicts.setdefault(b,set()).add(a)
            link_count += 1

    def assign_blocks(i,cells,remaining_slack):
        if i<len(domains):
            for pattern in domains[i]:
                union = cells.union(pattern)
                if all(not conflicts.get(cell,set()).intersection(union) for cell in pattern):
                    if assign_blocks(i+1,union,remaining_slack):
                        return True
            # A private pair that forgoes its sole saving becomes two singleton rows.
            return bool(remaining_slack and assign_blocks(i+1,cells,remaining_slack-1))
        spare = set(range(w))-{j for _,j in cells}
        # Only private rows appearing in links restrict the otherwise free matching.
        placed = {r for r,_ in cells}
        restricted = sorted({r for r,_ in conflicts if r not in placed})
        def fill(i,chosen):
            if i==len(restricted):
                return True
            r = restricted[i]
            return any(fill(i+1,chosen|{(r,j)}) for j in spare-{k for _,k in chosen}
                       if not conflicts.get((r,j),set()).intersection(cells|chosen))
        return fill(0,set())
    return dict(verdict='sat' if assign_blocks(0,set(),slack) else 'unsat',links=link_count,
                choices=[len(options) for options in domains],slack=slack)


def audit_mode(source,proof,expected,**options):
    meter = packed.Meter()
    meter.reserve(rule.evidence_words(proof))
    try:
        verdict,_ = rule.classify(source,proof,meter,**options)
        if verdict!=expected:
            raise ValueError('Ablation disagrees')
    except packed.LimitReached as stop:
        verdict = 'open-'+stop.resource
    return dict(verdict=verdict,work=meter.work,peak=meter.peak,conditions=meter.counts['linked_condition'],
                component_solves=meter.counts['solve_conditional_component'])


def five_vertex_graphs():
    """Compare the signed packing and direct color assignments on every labeled graph of order five."""
    n,seed = 5,38104
    w,h = 3*n,4*n
    pairs = list(combinations(range(n),2))
    holes = [(3*i+d,2*i,2*i+1) for i in range(n) for d in range(3)]
    base = rectangles.generated(w,h,holes,seed)
    matrix = old.old.control_matrix(h,w,seed)
    proof = dict(format=rule.FORMAT,matrix=matrix)
    links = [[[-matrix[2*a][3*a+d],-matrix[2*b][3*b+d]] for d in range(3)] for a,b in pairs]
    totals = dict(sat=0,unsat=0)
    for mask in range(1<<len(pairs)):
        chosen = [k for k in range(len(pairs)) if mask & (1<<k)]
        raw = base+[c for k in chosen for c in links[k]]
        colorable = any(all(colors[pairs[k][0]]!=colors[pairs[k][1]] for k in chosen)
                        for colors in product(range(3),repeat=n))
        meter = packed.Meter()
        meter.reserve(rule.evidence_words(proof))
        verdict,p = rule.classify(raw,proof,meter)
        if (verdict=='sat')!=colorable:
            raise ValueError('Private-pair construction disagrees with direct graph coloring')
        if p is not None:
            true = {v if p[r]==j else -v for r,row in enumerate(matrix) for j,v in enumerate(row)}
            if not all(any(v in true for v in clause) for clause in raw):
                raise ValueError('Graph coloring fails its signed formula')
        totals[verdict] += 1
    return dict(vertices=n,seed=seed,**totals)


def replay(dest,spec):
    rows = io.load(dest/'build.json')['cases']
    proofs = io.load(dest/'proofs.json')
    controls = {name_of(rec):rec for rec in spec['controls']}
    checked,independent,seen = {},{},set()
    for group,name,source,expected,_,inherited in cases(spec):
        row = rows[name]
        if name in seen or rectangles.digest(source)!=row['source']:
            raise ValueError('Duplicate or mismatched replay source')
        seen.add(name)
        rec = controls.get(name)
        if rec is not None:
            w,h,_,_,parts = geometry(rec)
            matrix = old.old.control_matrix(h,w,rec['seed'])
            ref = reference(matrix,source,parts)
            if ref['verdict']!=expected:
                raise ValueError('Independent link enumeration disagrees')
            independent[name] = ref
            normalized = {tuple(sorted(c)) for c in source}
            if rec['repair']:
                if normalized-short or len(short-normalized)!=1:
                    raise ValueError('Repair must delete one signed exclusion')
            else:
                short = normalized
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
        if isinstance(proof,dict) and proof.get('format')==rule.FORMAT:
            verdict,placement = rule.classify(source,proof,meter)
        else:
            verdict,placement = rule.check(source,proof,meter),None
        if verdict!=row['verdict'] or verdict!=expected or meter.work!=row['check_work']:
            raise ValueError('Cold replay disagrees')
        checked[name] = rectangles.ledger(meter,tick)
        if placement is not None:
            true = {v if j==placement[r] else -v for r,line in enumerate(proof['matrix']) for j,v in enumerate(line)}
            cube = dict(format=rule.prior.prior.dense.CUBE,literals=sorted(true,key=abs))
            independent_meter = packed.Meter()
            independent_meter.reserve(rule.evidence_words(cube))
            if rule.prior.check(source,cube,independent_meter)!='sat':
                raise ValueError('Lifted model fails its signed source')
            checked[name].update(placement=placement,cube_check_work=independent_meter.work)
        if rec and (row.get('variables') or row.get('choice_variables')):
            checked[name]['without_quotient'] = audit_mode(source,proof,expected,quotient=False)
        elif rec and row.get('component_hits'):
            checked[name]['without_reuse'] = audit_mode(source,proof,expected,reuse=False)
    if proofs or seen!=rows.keys():
        raise ValueError('Unused payloads or rows')
    io.write(dest/'replay.json',dict(cases=checked,reference=independent,five_vertex_graphs=five_vertex_graphs()))


def run(dest):
    dest.mkdir()
    spec = dict(parent=io.binding(PARENT/'checkpoint.json'),controls=list(recipes()),limits=vars(packed.Limits()),
                sources={f:io.sha(f) for f in FILES},design='Retain all 1,421 inputs; delete one cross-column '
                'clause in forced placements, blocked singletons, orientation cycles and color controls, '
                'including two obstructions sharing one spare place.')
    for k in ('protocol','build','proofs','manifest'):
        spec['parent_'+k] = io.binding(PARENT/(k+'.json'))
    io.write(dest/'protocol.json',spec)
    for phase in ('build','replay'):
        subprocess.run([sys.executable,'-m',__spec__.name,str(dest),phase],check=True)
    if any(io.sha(f)!=v for f,v in io.bound(spec['parent_manifest'])['artifacts'].items()):
        raise ValueError('Parent artifact changed')
    io.write(dest/'checkpoint.json',dict(parent=spec['parent'],source_fingerprints=spec['sources'],
             linked_columns={k:io.binding(dest/(k+'.json')) for k in ('protocol','build','proofs','replay')}))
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
            with patch.object(rule.prior,'coordinates',side_effect=AssertionError), patch.object(rule,'anchor_coordinates',side_effect=AssertionError):
                replay(dest,spec)
        else:
            raise ValueError('Unknown phase')
