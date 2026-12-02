"""Measure sampled coordinate proposals, then independently check the full signed sources."""
from dataclasses import replace
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

from experiments import cnf_sampled_permissions as rule
from experiments import measure_cnf_pair_deficits as parent
from experiments import measure_cnf_shared_row_boundary as boundary

positions = boundary.old
io, packed, rectangles = parent.io, parent.packed, parent.rectangles
PARENT = parent.PARENT.parent/'cnf-pair-deficits'
FILES = ('experiments/cnf_sampled_permissions.py','experiments/measure_cnf_sampled_permissions.py',
         'solver/test_cnf_sampled_permissions.py')


def recipes():
    for index,family in enumerate(('incomparable','nested','cycles','edge')):
        for variant in ('enough','short','edit'):
            yield dict(family=family,scale=4,variant=variant,seed=2026121100+index)
    for index,family in enumerate(('crossed','three-blocks')):
        for height in (62,64,66):
            for repair in (False,True):
                for sample in (0,1):
                    yield dict(family=family,height=height,sample=sample,repair=repair,
                               seed=2026121200+100*index+height)


def control(rec):
    if 'scale' in rec:
        w,h,holes,expected = positions.geometry(rec)
        return 'sample-'+positions.name_of(rec),rectangles.generated(w,h,holes,rec['seed']),expected
    return 'sample-'+boundary.name_of(rec),boundary.control_source(rec),'sat' if rec['repair'] else 'unsat'


def cases(spec):
    protocol,build,proofs = (io.bound(spec['parent_'+k]) for k in ('protocol','build','proofs'))
    for group,name,source,expected,_,ancestor in parent.cases(protocol):
        before = build['cases'][name]
        if rectangles.digest(source)!=before['source']:
            raise ValueError(f'Inherited source changed: {name}')
        inherited = proofs[name] if before.get('stored')=='new' else ancestor
        yield group,name,source,expected,before,inherited if before.get('stored') else None,None
    for rec in spec['controls']:
        name,source,expected = control(rec)
        yield rec['family'],name,source,expected,None,None,rec


def trial(source,expected,limits=None):
    meter,trace = packed.Meter(limits=limits or packed.Limits()),{}
    row,proof = dict(verdict='open'),None
    try:
        mode,answer = rule.decide(source,meter,trace=trace)
        if answer.verdict not in ('open',expected):
            raise ValueError('Signed decision disagrees with expected verdict')
        row.update(verdict=answer.verdict,mode=mode)
        proof = answer.evidence
        if proof is not None:
            row['check_work'] = meter.work-trace['discovery_work']
    except packed.LimitReached as stop:
        row.update(stop=stop.resource,required=stop.required,stage='check' if trace else 'discovery')
    row.update(trace,work=meter.work,peak=meter.peak)
    if trace.get('mode')=='sampled-permissions':
        row.update(sampled_clauses=meter.counts['sample_exclusion']//2,
                   grouped_probes=meter.counts['probe_grouped_exclusion']//3,
                   raw_row_visits=meter.counts['collect_sampled_rows'])
    return row,proof


def build(dest,spec):
    rows,proofs = {},{}
    for group,name,source,expected,before,inherited,_ in cases(spec):
        row,proof = trial(source,expected)
        if before is None:
            before,_ = parent.trial(source,expected)
        if name in rows or (before['verdict']!='open' and row['verdict']!=before['verdict']):
            raise ValueError(f'Duplicate or lost case {name}')
        row.update(group=group,expected=expected,source=rectangles.digest(source),
                   previous={k:before[k] for k in ('verdict','work','peak','discovery_work') if k in before})
        if proof is not None:
            payload = dict(source=row['source'],evidence=proof)
            row['stored'] = 'parent' if inherited==payload else 'new'
            if row['stored']=='new':
                proofs[name] = payload
        if row['verdict']=='open':
            larger,_ = trial(source,expected,replace(packed.Limits(),work=4_000_000,storage=400_000))
            row['relaxed'] = {k:larger[k] for k in ('verdict','work','peak','discovery_work','stop') if k in larger}
        rows[name] = row
    io.write(dest/'build.json',dict(cases=rows,new_count=len(proofs)))
    io.write(dest/'proofs.json',proofs)


def fresh_reference(rec,source):
    if 'scale' in rec:
        width,height,_,_ = positions.geometry(rec)
        evaluate = (positions.old.old.reference_matching if rec['family'] in ('nested','incomparable')
                    else positions.old.old.private.reference_capacity)
    else:
        width,height,_ = boundary.geometry(rec)
        evaluate = lambda matrix,raw: boundary.reference(matrix,raw)['capacity']
    matrix = positions.control_matrix(height,width,rec['seed'])
    return dict(capacity=evaluate(matrix,source),height=height)


def replay(dest,spec):
    rows = io.load(dest/'build.json')['cases']
    proofs = io.load(dest/'proofs.json')
    checked,independent,seen = {},{},set()
    for _,name,source,expected,_,inherited,rec in cases(spec):
        row = rows[name]
        if name in seen or rectangles.digest(source)!=row['source']:
            raise ValueError(f'Invalid replay source {name}')
        seen.add(name)
        if rec is not None:
            ref = fresh_reference(rec,source)
            if (ref['capacity']>=ref['height'])!=(expected=='sat'):
                raise ValueError(f'Independent capacity disagrees on {name}')
            independent[name] = ref
            # Consecutive orders for each boundary control must contain the same signed clauses.
            if 'sample' in rec:
                normalized = {tuple(sorted(c)) for c in source}
                if rec['sample']==0:
                    shuffled = normalized
                    if not rec['repair']:
                        short = normalized
                    elif not normalized<short or len(short-normalized)!=1:
                        raise ValueError('Repair is not one exclusion deletion')
                elif shuffled!=normalized:
                    raise ValueError('Clause ordering changed the signed formula')
        if row['verdict']=='open':
            if 'stored' in row:
                raise ValueError('Open case retained evidence')
            continue
        payload = proofs.pop(name) if row['stored']=='new' else inherited
        if payload['source']!=row['source']:
            raise ValueError('Stale proof')
        proof = payload['evidence']
        meter = packed.Meter()
        meter.reserve(rule.evidence_words(proof))
        entry = {}
        if isinstance(proof,dict) and proof.get('format')==rule.FORMAT:
            verdict,placement = rule.classify(source,proof,meter)
            entry['method'] = ('private' if meter.counts['index_private_support'] else 'pair-matching'
                               if meter.counts['pair_resource_graph'] else 'linked' if meter.counts['collect_link']
                               else 'shared-row')
            if verdict=='sat':
                model = {abs(v):(placement[r]==j)==(v>0) for r,line in enumerate(proof['matrix']) for j,v in enumerate(line)}
                if not all(any(model.get(abs(v),False)==(v>0) for v in clause) for clause in source):
                    raise ValueError(f'Lifted assignment fails {name}')
                entry['placement'] = placement
        else:
            verdict = rule.check(source,proof,meter)
        if verdict!=expected or verdict!=row['verdict'] or meter.work!=row['check_work']:
            raise ValueError(f'Cold checking disagrees on {name}')
        checked[name] = dict(work=meter.work,peak=meter.peak,**entry)
    if proofs or seen!=rows.keys():
        raise ValueError('Unused payloads or rows')
    io.write(dest/'replay.json',dict(cases=checked,reference=independent))


def run(dest):
    dest.mkdir()
    spec = dict(parent=io.binding(PARENT/'checkpoint.json'),sources={f:io.sha(f) for f in FILES},
                controls=list(recipes()),limits=vars(packed.Limits()),
                design='Retain all 1,585 signed inputs. Test larger pair and private domains and isolate clause order at three heights.')
    for k in ('protocol','build','proofs','manifest'):
        spec['parent_'+k] = io.binding(PARENT/(k+'.json'))
    io.write(dest/'protocol.json',spec)
    for phase in ('build','replay'):
        subprocess.run([sys.executable,'-m',__spec__.name,str(dest),phase],check=True)
    if any(io.sha(f)!=v for f,v in io.bound(spec['parent_manifest'])['artifacts'].items()):
        raise ValueError('Parent artifact changed')
    io.write(dest/'checkpoint.json',dict(parent=spec['parent'],source_fingerprints=spec['sources'],
             sampled_permissions={k:io.binding(dest/(k+'.json')) for k in ('protocol','build','proofs','replay')}))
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
            with patch.object(rule,'recover',side_effect=AssertionError), patch.object(rule,'decide',side_effect=AssertionError):
                replay(dest,spec)
        else:
            raise ValueError('Unknown phase')
