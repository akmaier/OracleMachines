"""Measure incremental row permutations and physical-column contention on signed CNFs."""
from dataclasses import replace
from itertools import combinations
from pathlib import Path
from random import Random
import subprocess
import sys
from unittest.mock import patch

from experiments import cnf_row_repair as rule
from experiments import measure_cnf_exclusion_slots as parent

io, packed, rectangles = parent.io, rule.packed, parent.rectangles
PARENT = parent.PARENT.parent / 'cnf-exclusion-slots'
FILES = ('experiments/cnf_row_repair.py', 'experiments/measure_cnf_row_repair.py',
         'solver/test_cnf_row_repair.py')
positions = parent.parent.parent.parent.positions
reference_model = parent.parent.parent.old.reference_model


def controls():
    for index,family in enumerate(('two-three','staggered','two-four')):
        for topology in ('ring','blocks'):
            for h in (64,66,70):
                for order in ('shuffled','column-major'):
                    for edit in ('short','neutral','repair'):
                        yield dict(family=family, topology=topology, height=h, order=order, edit=edit,
                                   seed=26126000 + 1000*index + 10*h)


def name_of(rec):
    return 'competing-{family}-{topology}-{height}-{seed}-{order}-{edit}'.format(**rec)


def geometry(rec):
    """Merge the endpoints of a critical sharing conflict into a common column."""
    w,h,parts,holes,links = parent.geometry(dict(rec,edit='repair'))
    original = parent.geometry(dict(rec,edit='short'))[-1]
    (critical,) = set(original)-set(links)
    _, shared, b, spare = critical
    owner = b//2
    merged = [(pair,[shared if j==spare else j for j in cols]) for pair,cols in parts]
    # The spare has the original signed neighborhood even when this owner cannot
    # share there. Enabling that single row pair restores its independent choice.
    inactive = [link for link in links if spare in (link[1],link[3])]
    mapped = [(a,shared if j==spare else j,b,shared if k==spare else k) for a,j,b,k in links]
    edges = [link for link in mapped if link[1]!=link[3]] + inactive
    if rec['edit']=='neutral':
        edges.remove(inactive[0])
    if rec['edit']=='repair':
        merged[owner][1].append(spare)
    holes = [(j,a,b) for (a,b),cols in merged for j in cols]
    return w,h,merged,holes,edges


def control_source(rec):
    w,h,_,holes,edges = geometry(rec)
    matrix = positions.control_matrix(h,w,rec['seed'])
    raw = rectangles.generated(w,h,holes,rec['seed'])
    raw.extend([-matrix[a][j],-matrix[b][k]] for a,j,b,k in edges)
    if rec['order']=='shuffled':
        Random(rec['seed']+2).shuffle(raw)
    else:
        address = {-v:(j,r) for r,row in enumerate(matrix) for j,v in enumerate(row)}
        def order(clause):
            if len(clause)!=2:
                return (2,)
            (j,r),(k,s) = (address[v] for v in clause)
            return (0,j,min(r,s),max(r,s)) if j==k else (1,min(j,k),max(j,k))
        raw.sort(key=order)
    return raw


def reference(raw,matrix):
    """Read permitted pairs from raw clauses and enumerate subsets of omitted owners."""
    clauses = {tuple(sorted(c)) for c in raw}
    if any(tuple(sorted(row)) not in clauses for row in matrix):
        raise ValueError('Missing reference demand')
    h,w = len(matrix),len(matrix[0])
    allowed = {}
    for j,col in enumerate(zip(*matrix)):
        for a,b in combinations(range(h),2):
            if tuple(sorted((-col[a],-col[b]))) not in clauses:
                allowed.setdefault((a,b),[]).append(j)
    parts = sorted(allowed.items())
    if len({r for pair,_ in parts for r in pair}) != 2*len(parts):
        raise ValueError('Reference requires disjoint pairs')
    options = [(i,d) for i,(_,cols) in enumerate(parts) for d in range(len(cols))]
    forbidden = {x:set() for x in options}
    physical = {x:set() for x in options}
    for x,y in combinations(options,2):
        i,d = x
        k,e = y
        rows,cols = parts[i]
        other,choices = parts[k]
        j,l = cols[d],choices[e]
        if i==k:
            continue
        if j==l:
            physical[x].add(y)
            physical[y].add(x)
        elif any(tuple(sorted((-matrix[a][j],-matrix[b][l]))) in clauses for a in rows for b in other):
            forbidden[x].add(y)
            forbidden[y].add(x)

    def best(conflicts):
        def place(rest, used):
            if not rest:
                return used
            i,*tail = rest
            for d in range(len(parts[i][1])):
                x = (i,d)
                if not conflicts[x].intersection(used):
                    result = place(tail,used|{x})
                    if result is not None:
                        return result
            return None
        for omitted in range(len(parts)+1):
            for subset in combinations(range(len(parts)),len(parts)-omitted):
                assignment = place(subset,set())
                if assignment is not None:
                    return omitted,assignment

    minimum,assignment = best({x:forbidden[x]|physical[x] for x in options})
    relaxed,_ = best(forbidden)
    slack = w+len(parts)-h
    result = dict(minimum=minimum, without_column_capacity=relaxed, slack=slack,
                  collisions=sum(map(len,physical.values()))//2, clause_set=rectangles.digest(sorted(clauses)))
    if minimum<=slack:
        result['placement'] = reference_model(raw,matrix,parts,assignment)
    return result


def cases(spec):
    protocol,build,proofs = (io.bound(spec['parent_'+k]) for k in ('protocol','build','proofs'))
    for group,name,source,expected,_,ancestor,_ in parent.cases(protocol):
        before = build['cases'][name]
        if rectangles.digest(source)!=before['source']:
            raise ValueError(f'Inherited source changed on {name}')
        inherited = proofs[name] if before.get('stored')=='new' else ancestor
        yield group,name,source,expected,before,inherited,None
    for rec in spec['controls']:
        expected = 'sat' if rec['edit']=='repair' else 'unsat'
        yield rec['family'],name_of(rec),control_source(rec),expected,None,None,rec


def trial(source,expected,limits):
    meter,trace = packed.Meter(limits=limits),{}
    row,proof = dict(verdict='open'),None
    try:
        mode,answer = rule.decide(source,meter,trace=trace)
        if answer.verdict not in ('open',expected):
            raise ValueError('Incorrect verdict')
        row.update(mode=mode,verdict=answer.verdict)
        proof = answer.evidence
        if proof is not None:
            row['check_work'] = meter.work-trace['discovery_work']
    except packed.LimitReached as stop:
        row.update(stop=stop.resource, required=stop.required, stage='check' if trace else 'discovery')
    return dict(row,**trace,work=meter.work,peak=meter.peak),proof


def build(dest,spec):
    rows,proofs = {},{}
    limits = packed.Limits(**spec['limits'])
    for group,name,raw,expected,before,inherited,rec in cases(spec):
        row,proof = trial(raw,expected,limits)
        if before is None:
            before,_ = parent.trial(raw,expected,limits)
        if name in rows or (before['verdict']!='open' and row['verdict']!=before['verdict']):
            raise ValueError(f'Duplicate or lost decision on {name}: {row}')
        row.update(group=group,expected=expected,source=rectangles.digest(raw),
                   previous={k:before[k] for k in ('verdict','work','peak','discovery_work') if k in before})
        if proof is not None:
            payload = dict(source=row['source'],evidence=proof)
            if inherited==payload:
                row['stored']='parent'
            elif (inherited and inherited['source']==row['source'] and isinstance(proof,dict)
                  and proof.get('format')==rule.FORMAT and isinstance(inherited['evidence'],dict)
                  and inherited['evidence'].get('matrix')==proof['matrix']):
                row['stored']='parent-matrix'
            else:
                row['stored']='new'
                proofs[name]=payload
        if row['verdict']=='open':
            large,_ = trial(raw,expected,replace(limits,work=4_000_000,storage=400_000))
            row['relaxed']={k:large[k] for k in ('verdict','work','peak','stop') if k in large}
        rows[name]=row
    io.write(dest/'build.json',dict(cases=rows,new_count=len(proofs)))
    io.write(dest/'proofs.json',proofs)


def permuted(matrix,moves):
    result = [row.copy() for row in matrix]
    for r,cycle in moves:
        row = result[r]
        saved = [row[j] for j in cycle]
        for j,value in zip(cycle[1:]+cycle[:1],saved):
            row[j]=value
    return result


def replay(dest,spec):
    rows = io.load(dest/'build.json')['cases']
    proofs = io.load(dest/'proofs.json')
    checked,refs,seen = {},{},set()
    for _,name,raw,expected,before,inherited,rec in cases(spec):
        row = rows[name]
        if name in seen or rectangles.digest(raw)!=row['source']:
            raise ValueError(f'Invalid replay source {name}')
        seen.add(name)
        if rec is not None:
            w,h,*_ = geometry(rec)
            truth = positions.control_matrix(h,w,rec['seed'])
            ref = reference(raw,truth)
            if (ref['minimum']<=ref['slack'])!=(expected=='sat') or ref['collisions']!=1:
                raise ValueError(f'Independent enumeration differs on {name}')
            if ref['without_column_capacity']>ref['slack']:
                raise ValueError(f'Column competition is immaterial on {name}')
            clauses = {tuple(sorted(c)) for c in raw}
            if rec['edit']=='short':
                short=clauses
            elif not clauses<short or len(short-clauses)!=1:
                raise ValueError(f'Expected a one-clause deletion on {name}')
            if rec['order']!='shuffled' and ref['clause_set']!=refs[name_of(dict(rec,order='shuffled'))]['clause_set']:
                raise ValueError('Order changed clauses')
            refs[name]=ref
        if row['verdict']=='open':
            if 'stored' in row:
                raise ValueError('Open case retained evidence')
            if rec is not None:
                supplied=dict(format=rule.FORMAT,matrix=truth)
                cold=packed.Meter()
                cold.reserve(rule.evidence_words(supplied))
                verdict,_=rule.classify(raw,supplied,cold)
                if verdict!=expected:
                    raise ValueError('Supplied matrix differs from reference')
                ref['supplied_matrix']=dict(verdict=verdict,work=cold.work,peak=cold.peak)
            continue
        payload=proofs.pop(name) if row['stored']=='new' else inherited
        if payload['source']!=row['source']:
            raise ValueError('Stale evidence')
        proof=payload['evidence']
        if row['stored']=='parent-matrix':
            proof=dict(format=rule.FORMAT,matrix=proof['matrix'])
        meter,stats=packed.Meter(),{}
        meter.reserve(rule.evidence_words(proof))
        if isinstance(proof,dict) and proof.get('format')==rule.FORMAT:
            matrix=proof['matrix']
            def audit(lower,links,moves):
                if not moves and rec is None:
                    return
                corrected=permuted(matrix,moves)
                fresh=packed.Meter(limits=replace(packed.Limits(),work=4_000_000,storage=400_000))
                if rule.slots.linked.relations(raw,corrected,fresh)!=(lower,links):
                    raise ValueError(f'Incremental binding differs from full triangular rebuild on {name}')
                stats.update(permissions=sum(m.bit_count() for col in lower for m in col),
                             rebuild_work=fresh.work, rebuild_peak=fresh.peak,
                             remap_work=sum(meter.counts[k] for k in ('remap_implicit_exclusion',
                                'remap_explicit_exclusion','clear_relocated_permission','order_relocated_links')))
                if rec is not None and parent.parent.columns(corrected)!=parent.parent.columns(truth):
                    raise ValueError(f'Repaired columns differ on {name}')
            verdict,placement=rule.classify(raw,proof,meter,stats=stats,audit=audit)
            if verdict=='sat':
                model={v if placement[r]==j else -v for r,line in enumerate(matrix) for j,v in enumerate(line)}
                if not all(any(v in model for v in clause) for clause in raw):
                    raise ValueError(f'Incorrect signed assignment on {name}')
            if rec is not None and (stats['minimum'],stats['slack'],stats['column_conflicts'])!=(
                    ref['minimum'],ref['slack'],ref['collisions']):
                raise ValueError(f'Projected optimum differs on {name}')
        else:
            verdict=rule.check(raw,proof,meter)
        if verdict!=expected or verdict!=row['verdict'] or meter.work!=row['check_work']:
            raise ValueError(f'Cold checking disagrees on {name}')
        checked[name]=dict(work=meter.work,peak=meter.peak,**stats)
    if proofs or seen!=rows.keys():
        raise ValueError('Unused payloads or rows')
    io.write(dest/'replay.json',dict(cases=checked,reference=refs))


def run(dest):
    dest.mkdir()
    spec=dict(parent=io.binding(PARENT/'checkpoint.json'),sources={f:io.sha(f) for f in FILES},
              controls=list(controls()),limits=vars(packed.Limits()),
              design='Retain all 1985 prior inputs. Merge two private columns across a critical conflict. Vary family, topology, height, order, and neutral versus critical one-clause deletion.')
    for k in ('protocol','build','proofs','manifest'):
        spec['parent_'+k]=io.binding(PARENT/(k+'.json'))
    io.write(dest/'protocol.json',spec)
    for phase in ('build','replay'):
        subprocess.run([sys.executable,'-m',__spec__.name,str(dest),phase],check=True)
    if any(io.sha(f)!=v for f,v in io.bound(spec['parent_manifest'])['artifacts'].items()):
        raise ValueError('Parent artifact changed')
    io.write(dest/'checkpoint.json',dict(parent=spec['parent'],source_fingerprints=spec['sources'],
             row_repair={k:io.binding(dest/(k+'.json')) for k in ('protocol','build','proofs','replay')}))
    io.write(dest/'manifest.json',dict(artifacts={str(p):io.sha(p) for p in sorted(dest.iterdir())}))


if __name__=='__main__':
    dest=Path(sys.argv[1])
    if len(sys.argv)==2:
        run(dest)
    else:
        spec=io.load(dest/'protocol.json')
        if any(io.sha(f)!=v for f,v in spec['sources'].items()):
            raise ValueError('Implementation changed')
        if sys.argv[2]=='build':
            build(dest,spec)
        elif sys.argv[2]=='replay':
            with patch.object(rule.slots,'propose',side_effect=AssertionError), patch.object(rule,'decide',side_effect=AssertionError):
                replay(dest,spec)
        else:
            raise ValueError('Unknown phase')
