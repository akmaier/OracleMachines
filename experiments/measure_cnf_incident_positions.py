"""Measure checked degree-profile proposals and the cost of explicit source locators."""
from dataclasses import replace
from itertools import combinations
from pathlib import Path
from time import perf_counter
from unittest.mock import patch
import subprocess
import sys

from experiments import cnf_incident_positions as rule
from experiments import cnf_located_capacity as located
from experiments import measure_cnf_metered_separators as old
from experiments.measure_cnf_singleton_paths import control_matrix

io, packed, rectangles = old.io, old.packed, old.rectangles
PARENT = old.PARENT.parent/'cnf-metered-separators'
SEED = 2026120122
FILES = ('experiments/cnf_incident_positions.py','experiments/cnf_located_capacity.py',
         'experiments/measure_cnf_incident_positions.py','solver/test_cnf_incident_positions.py')


def recipes():
    seed = SEED
    for family in ('nested','incomparable','cycles','edge','alias'):
        for scale in (2,3):
            seed += 1
            variants = ('aligned','crossed','edit') if family=='alias' else ('enough','short','edit')
            for variant in variants:
                yield dict(family=family,scale=scale,variant=variant,seed=seed)


def geometry(rec):
    kind,scale,variant = (rec[k] for k in ('family','scale','variant'))
    if kind!='alias':
        return old.old.geometry(kind,scale,variant)
    height = 12 if scale==2 else 56
    first = [(0,1),(2,3)]
    second = first if variant=='aligned' else [(0,2),(1,3)]
    holes = [(0,a,b) for a,b in first]+[(1,a,b) for a,b in second]
    if variant=='edit':
        holes.append((1,2,3))
    return height-2,height,holes,'unsat' if variant=='crossed' else 'sat'


def name_of(rec):
    return 'positions-{family}-{scale}-{variant}'.format(**rec)


def cases(spec):
    parent, build, proofs = (io.bound(spec['parent_'+k]) for k in ('protocol','build','proofs'))
    for group,name,source,expected,_,ancestor in old.cases(parent):
        before = build['cases'][name]
        if rectangles.digest(source)!=before['source']:
            raise ValueError('Inherited source changed')
        payload = proofs[name] if before.get('stored')=='new' else ancestor
        yield group,name,source,expected,before,payload if before.get('stored') else None
    for rec in spec['controls']:
        width,height,holes,expected = geometry(rec)
        source = rectangles.generated(width,height,holes,rec['seed'])
        yield rec['family'],name_of(rec),source,expected,None,None


def trial(source,expected,*,reuse=True,peel=True,limits=None):
    tick,meter = perf_counter(),packed.Meter(limits=limits or packed.Limits())
    row,proof = dict(verdict='open'),None
    trace = {}
    try:
        mode,answer = rule.decide(source,meter,reuse=reuse,peel=peel,trace=trace)
        if answer.verdict not in ('open',expected):
            raise ValueError('Wrong verdict')
        row.update(mode=mode,verdict=answer.verdict)
        proof = answer.evidence
        if proof is not None:
            row['check_work'] = meter.work-trace['discovery_work']
    except packed.LimitReached as stop:
        row.update(stop=stop.resource,required=stop.required,stage='check' if trace else 'discovery')
    row.update(trace,**rectangles.ledger(meter,tick),profiles=meter.counts['read_position_profile'],
               hits=meter.counts['reuse_position_profile'],rejected=meter.counts['rejected_position_candidate'],
               peeled=meter.counts['peeled_position_demands'])
    return row,proof


def build(dest,spec):
    rows,proofs = {},{}
    for group,name,source,expected,before,inherited in cases(spec):
        row,proof = trial(source,expected)
        if before is None:
            before,_ = old.trial(source,expected)
        if name in rows or (before['verdict']!='open' and row['verdict']!=before['verdict']):
            raise ValueError(f'Duplicate or lost case {name}')
        if row['profiles']:
            plain,_ = trial(source,expected,reuse=False)
            row['without_profile_reuse'] = {k:plain[k] for k in ('verdict','profiles','work','peak')}
        if row['peeled']:
            plain,_ = trial(source,expected,peel=False)
            row['without_peeling'] = {k:plain[k] for k in ('verdict','work','peak')}
        if inherited is None and row['verdict']=='open':
            extended,_ = trial(source,expected,limits=replace(packed.Limits(),work=4_000_000,storage=400_000))
            row['relaxed'] = {k:extended[k] for k in ('verdict','mode','work','peak','stage','stop') if k in extended}
        row.update(group=group,expected=expected,source=rectangles.digest(source),
                   previous={k:before[k] for k in ('work','peak','verdict')})
        if proof is not None:
            payload = dict(source=row['source'],evidence=proof)
            row['stored'] = 'parent' if inherited==payload else 'new'
            if row['stored']=='new':
                proofs[name] = payload
        rows[name] = row
    io.write(dest/'build.json',dict(cases=rows,new_count=len(proofs)))
    io.write(dest/'proofs.json',proofs)


def alias_capacity(matrix,source):
    """Enumerate pairs in the two exceptional columns from the signed source."""
    raw = {tuple(sorted(c)) for c in source}
    if not all(tuple(sorted(row)) in raw for row in matrix):
        raise ValueError('Missing signed demand')
    choices = []
    for col in zip(*matrix):
        allowed = {frozenset((a,b)) for a,b in combinations(range(len(col)),2)
                   if tuple(sorted((-col[a],-col[b]))) not in raw}
        if allowed:
            if (not all(pair<=set(range(4)) for pair in allowed) or
                    any(all(frozenset(p) in allowed for p in combinations(t,2)) for t in combinations(range(4),3))):
                raise ValueError('Unexpected permissions in alias control')
            choices.append([frozenset(),*allowed])
    if len(choices)!=2:
        raise ValueError('Expected two exceptional columns')
    return len(matrix[0])+max(bool(a)+bool(b) for a in choices[0] for b in choices[1] if a.isdisjoint(b))


def locator_diagnostic(source,core,row):
    # This alternative is allowed to finish. Reuse the directory which the primary
    # discovery already paid for; only the additional selection work enters the comparison.
    limits = replace(packed.Limits(),work=12_000_000,storage=500_000)
    meter = packed.Meter(limits=limits)
    meter.reserve(rule.evidence_words(core))
    index = rule.source_index(source,meter)
    start = meter.work
    locs = located.locate(source,core,index,meter)
    meter.visit('retain_locators',len(locs))
    extra = meter.work-start
    cold = packed.Meter(limits=limits)
    cold.reserve(rule.evidence_words(core)+len(locs))
    if located.check(source,core,locs,cold)!='unsat':
        raise ValueError('Located core failed replay')
    return dict(positions=len(locs),locations_sha256=rectangles.digest(locs),source_clauses=len(source),
                extra_selection=extra,selection_peak=meter.peak,located_check=cold.work,
                ordinary_check=row['check_work'],combined_if_located=row['discovery_work']+extra+cold.work)


def replay(dest,spec):
    rows = io.load(dest/'build.json')['cases']
    proofs = io.load(dest/'proofs.json')
    recipe = {name_of(r):r for r in spec['controls']}
    checked,independent,comparisons,seen = {},{},{},set()
    for group,name,source,expected,before,inherited in cases(spec):
        row = rows[name]
        if name in seen or rectangles.digest(source)!=row['source']:
            raise ValueError('Duplicate or mismatched replay source')
        seen.add(name)
        if name in recipe:
            rec = recipe[name]
            w,h,_,_ = geometry(rec)
            matrix = control_matrix(h,w,rec['seed'])
            reference = (alias_capacity if group=='alias' else old.old.reference_matching
                         if group in ('nested','incomparable') else old.old.private.reference_capacity)
            capacity = reference(matrix,source)
            if (capacity>=h)!=(expected=='sat'):
                raise ValueError('Reference capacity disagrees')
            independent[name] = dict(capacity=capacity,demands=h)
            if rec['variant'] in ('short','crossed'):
                previous = {tuple(sorted(c)) for c in source}
            elif rec['variant']=='edit':
                edited = {tuple(sorted(c)) for c in source}
                if len(previous-edited)!=1 or edited-previous:
                    raise ValueError('Expected exactly one exclusion deletion')
        if row['verdict']=='open':
            if 'stored' in row:
                raise ValueError('Open case retained evidence')
            continue
        payload = proofs.pop(name) if row['stored']=='new' else inherited
        if payload['source']!=row['source']:
            raise ValueError('Stale payload')
        meter,tick = packed.Meter(),perf_counter()
        meter.reserve(rule.evidence_words(payload['evidence']))
        if rule.check(source,payload['evidence'],meter)!=expected or expected!=row['verdict']:
            raise ValueError('Cold replay disagrees')
        checked[name] = rectangles.ledger(meter,tick)
        if before and before['verdict']=='open' and payload['evidence'].get('format')==located.FORMAT:
            comparisons[name] = locator_diagnostic(source,payload['evidence'],row)
    if proofs or seen!=rows.keys():
        raise ValueError('Unused payloads or rows')
    io.write(dest/'replay.json',dict(cases=checked,reference_capacities=independent,locator_diagnostics=comparisons))


def run(dest):
    dest.mkdir()
    spec = dict(parent=io.binding(PARENT/'checkpoint.json'),controls=list(recipes()),limits=vars(packed.Limits()),
                sources={f:io.sha(f) for f in FILES},design='Retain 1,317 sources. Test 30 signed controls, '
                'including one-exclusion repairs, shortages at two scales and equal-degree crossed matchings.')
    for k in ('protocol','build','proofs','manifest'):
        spec['parent_'+k] = io.binding(PARENT/(k+'.json'))
    io.write(dest/'protocol.json',spec)
    for phase in ('build','replay'):
        subprocess.run([sys.executable,'-m',__spec__.name,str(dest),phase],check=True)
    if any(io.sha(f)!=v for f,v in io.bound(spec['parent_manifest'])['artifacts'].items()):
        raise ValueError('Parent artifact changed')
    io.write(dest/'checkpoint.json',dict(parent=spec['parent'],source_fingerprints=spec['sources'],
             incident_positions={k:io.binding(dest/(k+'.json')) for k in ('protocol','build','proofs','replay')}))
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
            with patch.object(rule,'candidate',side_effect=AssertionError), patch.object(rule,'profile_layout',side_effect=AssertionError):
                replay(dest,spec)
        else:
            raise ValueError('Unknown phase')
