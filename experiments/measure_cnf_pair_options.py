"""Measure competing row pairs and one-to-many signed exclusions on fresh and archived CNFs."""
from dataclasses import replace
from itertools import combinations
from pathlib import Path
from random import Random
import subprocess
import sys
from unittest.mock import patch

from . import cnf_coordinate_bank as bank
from . import cnf_pair_options as rule
from . import measure_cnf_row_repair as parent

io, packed, rectangles = parent.io, rule.packed, parent.rectangles
PARENT = parent.PARENT.parent / 'cnf-row-repair'
FILES = ('experiments/cnf_pair_options.py', 'experiments/cnf_coordinate_bank.py', 'experiments/measure_cnf_pair_options.py',
         'solver/test_cnf_pair_options.py')


def controls():
    for index,family in enumerate(('two-three','staggered','two-four')):
        for topology in ('ring','blocks'):
            for kind in ('row','link'):
                for h in (64,66,70):
                    for order in ('shuffled','column-major'):
                        for edit in ('short','neutral','repair'):
                            yield dict(family=family, topology=topology, kind=kind, height=h, order=order,
                                       edit=edit, seed=26130000 + 1000*index + 10*h + (kind=='link'))


def name_of(rec):
    return 'options-{kind}-{family}-{topology}-{height}-{seed}-{order}-{edit}'.format(**rec)


def control_source(rec):
    geometry = parent.parent.geometry
    w,h,_,holes,short = geometry(dict(rec,edit='short'))
    repaired = geometry(dict(rec,edit='repair'))[-1]
    (critical,) = set(short) - set(repaired)
    a,j,b,k = critical
    if rec['kind'] == 'link':
        # The critical signed exclusion touches two different row pairs at each end.
        links = geometry(rec)[-1]
        hubs = {j:a, k:b}
        holes.extend([(j,a,20), (k,b,21)])
    else:
        # Either way to share in k occupies a row needed by the critical choice in j.
        links = list(repaired)
        hubs = {k:b}
        holes = [hole for hole in holes if hole[0]!=k]
        holes.extend([(k,b,a), (k,b,a^1)])
        if rec['edit']=='repair':
            holes.append((k,b,b^1))
        if rec['edit']!='neutral':
            links.append((b,k,h-1,w-1))
    matrix = parent.positions.control_matrix(h,w,rec['seed'])
    raw = rectangles.generated(w,h,holes,rec['seed'])
    raw.extend([-matrix[hubs.get(c,r)][c], -matrix[hubs.get(d,s)][d]] for r,c,s,d in links)
    if rec['order']=='shuffled':
        Random(rec['seed']+2).shuffle(raw)
    else:
        address = {-v:(j,r) for r,row in enumerate(matrix) for j,v in enumerate(row)}
        def order(clause):
            if len(clause)!=2:
                return (2,)
            (c,r),(d,s) = (address[v] for v in clause)
            return (0,c,min(r,s),max(r,s)) if c==d else (1,min(c,d),max(c,d))
        raw.sort(key=order)
    return raw


def reference(raw, matrix):
    """Enumerate compatible subsets using direct signed clause membership."""
    h,w = len(matrix),len(matrix[0])
    clauses = {tuple(sorted(c)) for c in raw}
    if any(tuple(sorted(row)) not in clauses for row in matrix):
        raise ValueError('Missing signed demand')
    options, first = [], {}
    for j,col in enumerate(zip(*matrix)):
        edges = {(a,b) for a,b in combinations(range(h),2) if tuple(sorted((-col[a],-col[b]))) not in clauses}
        if any((a,c) in edges and (b,c) in edges for a,b in edges for c in range(b+1,h)):
            raise ValueError('Fresh column admits three rows')
        for a,b in sorted(edges):
            first.setdefault((j,a),len(options))
            first.setdefault((j,b),len(options))
            options.append((j,(a,b)))

    def optimum(enforce_rows, all_links):
        conflict = [set() for _ in options]
        for x,y in combinations(range(len(options)),2):
            c,rs = options[x]
            d,ss = options[y]
            incompatible = c==d or (enforce_rows and not set(rs).isdisjoint(ss))
            if not incompatible:
                incompatible = any(tuple(sorted((-matrix[r][c],-matrix[s][d]))) in clauses
                                   for r in rs for s in ss
                                   if all_links or (first[c,r]==x and first[d,s]==y))
            if incompatible:
                conflict[x].add(y)
                conflict[y].add(x)
        best = ()
        def search(selected, remaining):
            nonlocal best
            if len(selected)>len(best):
                best = selected
            while len(selected)+len(remaining)>len(best):
                x = remaining.pop()
                search(selected+(x,), remaining-conflict[x])
        search((),set(range(len(options))))
        return best

    actual = optimum(True,True)
    result = dict(options=len(options), maximum=len(actual), required=h-w,
                  without_row_capacity=len(optimum(False,True)),
                  single_link_target=len(optimum(True,False)), clause_set=rectangles.digest(sorted(clauses)))
    if len(actual)>=h-w:
        placement = {r:options[i][0] for i in actual for r in options[i][1]}
        free = sorted(set(range(w))-set(placement.values()))
        address = {-v:(r,j) for r,row in enumerate(matrix) for j,v in enumerate(row)}
        avoid = set()
        for clause in raw:
            if len(clause)==2:
                left,right = (address[v] for v in clause)
                if left[1]!=right[1]:
                    avoid.update((left,right))
        occupants = {}
        def place(r,seen):
            for j in free:
                if j not in seen and (r,j) not in avoid:
                    seen.add(j)
                    if j not in occupants or place(occupants[j],seen):
                        occupants[j]=r
                        return True
            return False
        for r in range(h):
            if r not in placement and not place(r,set()):
                raise ValueError('Missing independent singleton extension')
        placement.update((r,j) for j,r in occupants.items())
        result['placement'] = [placement[r] for r in range(h)]
        verify_model(raw,matrix,result['placement'])
    return result


def verify_model(raw, matrix, placement):
    values = {v if placement[r]==j else -v for r,row in enumerate(matrix) for j,v in enumerate(row)}
    if not all(any(v in values for v in clause) for clause in raw):
        raise ValueError('Invalid signed assignment')


def cases(spec):
    protocol, build, proofs = (io.bound(spec['parent_'+k]) for k in ('protocol','build','proofs'))
    for group,name,source,expected,_,ancestor,_ in parent.cases(protocol):
        before = build['cases'][name]
        if rectangles.digest(source)!=before['source']:
            raise ValueError(f'Inherited source changed on {name}')
        storage = before.get('stored')
        if storage=='new':
            ancestor = proofs[name]
        elif storage=='parent-matrix':
            ancestor = dict(source=ancestor['source'],
                            evidence=dict(format=parent.rule.FORMAT,matrix=ancestor['evidence']['matrix']))
        yield group,name,source,expected,before,ancestor,None
    for rec in spec['controls']:
        expected = 'sat' if rec['edit']=='repair' else 'unsat'
        yield rec['kind'],name_of(rec),control_source(rec),expected,None,None,rec


def trial(source, expected, limits):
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
            h=rec['height']
            truth=parent.positions.control_matrix(h,h-(6 if rec['family']=='two-three' else 7),rec['seed'])
            ref=reference(raw,truth)
            if (ref['maximum']>=ref['required'])!=(expected=='sat'):
                raise ValueError(f'Independent enumeration differs on {name}')
            ablation='without_row_capacity' if rec['kind']=='row' else 'single_link_target'
            if ref[ablation]<ref['required']:
                raise ValueError(f'Competition ablation immaterial on {name}')
            clauses={tuple(sorted(c)) for c in raw}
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
                stats={}
                verdict,placement=rule.classify(raw,supplied,cold,stats=stats)
                if verdict!=expected or stats['maximum']!=ref['maximum']:
                    raise ValueError('Supplied matrix differs from reference')
                if placement is not None:
                    verify_model(raw,truth,placement)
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
            verdict,placement=rule.classify(raw,proof,meter,stats=stats)
            if verdict=='sat':
                verify_model(raw,proof['matrix'],placement)
            if rec is not None and (stats['maximum'],stats['required'],stats['options'])!=(
                    ref['maximum'],ref['required'],ref['options']):
                raise ValueError(f'Option maximum differs on {name}')
        else:
            verdict=rule.check(raw,proof,meter)
        if verdict!=expected or verdict!=row['verdict'] or meter.work!=row['check_work']:
            raise ValueError(f'Cold checking disagrees on {name}')
        checked[name]=dict(work=meter.work,peak=meter.peak,**stats)
    if proofs or seen!=rows.keys():
        raise ValueError('Unused payloads or rows')
    io.write(dest/'replay.json',dict(cases=checked,reference=refs))


def transfer_panel():
    for suite in (parent.parent,parent,sys.modules[__name__]):
        for rec in suite.controls():
            if rec['height']==70:
                yield suite,rec


def training_source(family, seed):
    # A private-palette source with one extra exclusion between singleton rows.
    rec = dict(family=family,seed=seed,height=70,order='column-major',topology='ring',edit='short')
    raw = parent.parent.control_source(rec)
    width = 70-(6 if family=='two-three' else 7)
    matrix = parent.positions.control_matrix(70,width,seed)
    raw.insert(next(i for i,c in enumerate(raw) if len(c)>2),[-matrix[-1][-1],-matrix[-2][-2]])
    return raw


def transfer(dest,spec):
    archive = io.load(dest/'build.json')['cases']
    limits = packed.Limits(**spec['limits'])
    saved = bank.CoordinateBank()
    training,queries,sets = {},{},set()
    for family,seed in sorted({(rec['family'],rec['seed']) for _,rec in transfer_panel()}):
        raw = training_source(family,seed)
        verdict,index,meter = saved.learn(raw,limits)
        if verdict!='unsat' or index is None:
            raise ValueError('Template acquisition failed')
        clause_set = rectangles.digest(sorted(tuple(sorted(c)) for c in raw))
        sets.add(clause_set)
        training[str(index)] = dict(family=family,seed=seed,source=rectangles.digest(raw),clause_set=clause_set,
                                    matrix=rectangles.digest(saved.proofs[index]['matrix']),
                                    work=meter.work, peak=meter.peak, retained_words=saved.words)
    with patch.object(rule,'propose',side_effect=AssertionError), patch.object(rule,'decide',side_effect=AssertionError):
        for suite,rec in transfer_panel():
            raw = suite.control_source(rec)
            name = suite.name_of(rec)
            row = archive[name]
            clause_set = rectangles.digest(sorted(tuple(sorted(c)) for c in raw))
            if name in queries or clause_set in sets or rectangles.digest(raw)!=row['source']:
                raise ValueError('Held-out source overlaps training or differs from build')
            answer,meter = saved.probe(raw,limits)
            if answer is None:
                raise ValueError(f'No learned coordinates for {name}')
            index,verdict,placement = answer
            if verdict!=row['expected']:
                raise ValueError('Incorrect transfer verdict')
            if verdict=='sat':
                verify_model(raw,saved.proofs[index]['matrix'],placement)
            queries[name] = dict(template=index,verdict=verdict,work=meter.work,peak=meter.peak,source=row['source'],
                                 clause_set=clause_set,lookup_work=sum(meter.counts[k] for k in
                                 ('locate_template_demand','index_signed_row','retrieve_signed_templates')))
        # A fresh variable labeling has no stored coordinates. A miss remains open.
        unrelated=training_source('staggered',26139999)
        miss,meter=saved.probe(unrelated,limits)
        if miss is not None:
            raise ValueError('Unexpected hit on unrelated signed scope')
    io.write(dest/'templates.json',saved.proofs)
    io.write(dest/'transfer.json',dict(training=training,queries=queries,retained_words=saved.words,
             unrelated=dict(source=rectangles.digest(unrelated),verdict='open',work=meter.work,peak=meter.peak)))


def replay_transfer(dest,spec):
    record = io.load(dest/'transfer.json')
    proofs = io.load(dest/'templates.json')
    limits = packed.Limits(**spec['limits'])
    if len(proofs)!=len(record['training']):
        raise ValueError('Template count differs')
    for index,proof in enumerate(proofs):
        row = record['training'][str(index)]
        raw = training_source(row['family'],row['seed'])
        meter = packed.Meter(limits=limits)
        meter.reserve(rule.evidence_words(proof))
        if (rectangles.digest(proof['matrix'])!=row['matrix'] or rectangles.digest(raw)!=row['source']
                or rule.check(raw,proof,meter)!='unsat'):
            raise ValueError('Stored template failed acquisition-source replay')
    seen=set()
    for suite,rec in transfer_panel():
        name=suite.name_of(rec)
        row=record['queries'][name]
        proof=proofs[row['template']]
        raw=suite.control_source(rec)
        meter=packed.Meter(history=record['retained_words'],limits=limits)
        verdict,placement=rule.classify(raw,proof,meter)
        if (name in seen or rectangles.digest(raw)!=row['source'] or verdict!=row['verdict']
                or meter.work+row['lookup_work']!=row['work'] or meter.peak!=row['peak']):
            raise ValueError(f'Stored template failed query replay on {name}')
        seen.add(name)
        if placement is not None:
            verify_model(raw,proof['matrix'],placement)
    if seen!=record['queries'].keys():
        raise ValueError('Orphaned transfer results')


def run(dest):
    dest.mkdir()
    spec=dict(parent=io.binding(PARENT/'checkpoint.json'),sources={f:io.sha(f) for f in FILES},
              controls=list(controls()),limits=vars(packed.Limits()),
              transfer_design='Train on twelve private-palette contradictions at 70 rows with an extra singleton exclusion. Keep one resident template bank, index two signed literals per demand, and check all 144 held-out sources at 70 rows, including acquisition, lookup, and memory.',
              design='Retain all 2093 prior inputs. Compare shared rows and signed links touching several options at both endpoints, with identical-order controls and neutral versus critical one-clause deletions.')
    for k in ('protocol','build','proofs','manifest'):
        spec['parent_'+k]=io.binding(PARENT/(k+'.json'))
    io.write(dest/'protocol.json',spec)
    for phase in ('build','replay','transfer','replay-transfer'):
        subprocess.run([sys.executable,'-m',__spec__.name,str(dest),phase],check=True)
    if any(io.sha(f)!=v for f,v in io.bound(spec['parent_manifest'])['artifacts'].items()):
        raise ValueError('Parent artifact changed')
    io.write(dest/'checkpoint.json',dict(parent=spec['parent'],source_fingerprints=spec['sources'],
             pair_options={k:io.binding(dest/(k+'.json')) for k in ('protocol','build','proofs','replay','templates','transfer')}))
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
            with patch.object(rule,'propose',side_effect=AssertionError), patch.object(rule,'decide',side_effect=AssertionError):
                replay(dest,spec)
        elif sys.argv[2]=='transfer':
            transfer(dest,spec)
        elif sys.argv[2]=='replay-transfer':
            with patch.object(rule,'propose',side_effect=AssertionError), patch.object(rule,'decide',side_effect=AssertionError):
                replay_transfer(dest,spec)
        else:
            raise ValueError('Unknown phase')
