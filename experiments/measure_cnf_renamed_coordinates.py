"""Measure checked coordinate transfer after deterministic signed variable bijections."""
from dataclasses import replace
from pathlib import Path
from random import Random
import subprocess
import sys
from unittest.mock import patch

from . import cnf_renamed_coordinates as rule
from . import measure_cnf_pair_options as parent

io, packed, rectangles = parent.io, rule.packed, parent.rectangles
PARENT = parent.PARENT.parent / 'cnf-pair-options'
PROFILES = ('unchanged','single','one-per-row','two-per-row','four-per-row','whole-row',
            'quarter-per-row','polarity','all-fresh')


def rename_map(matrix, profile, seed):
    """Used only by the generator and inverse-map audit, never passed to a candidate search."""
    rng = Random(880000+seed)
    h,w = len(matrix),len(matrix[0])
    if profile=='unchanged':
        chosen = []
    elif profile=='single':
        chosen = [min(matrix[0])]
    elif profile in ('one-per-row','two-per-row'):
        count = 1 if profile=='one-per-row' else 2
        chosen = [v for row in matrix for v in sorted(row)[:count]]
    elif profile in ('four-per-row','quarter-per-row'):
        count = 4 if profile=='four-per-row' else w//4
        chosen = [v for row in matrix for v in rng.sample(row,count)]
    elif profile=='whole-row':
        chosen = list(matrix[0])
    elif profile in ('polarity','all-fresh'):
        chosen = [v for row in matrix for v in row]
    else:
        raise ValueError('Unknown renaming profile')
    if profile=='polarity':
        return {abs(v):-abs(v) for v in chosen}
    # Sample unused IDs independently of column order, including independent sign flips.
    upper = 1+max(abs(v) for row in matrix for v in row)
    labels = rng.sample(range(upper,upper+20*h*w),len(chosen))
    return {abs(v):j if rng.getrandbits(1) else -j for v,j in zip(chosen,labels)}


def renamed(raw, changes):
    signs = {literal:image for v,image in changes.items() for literal,image in ((v,image),(-v,-image))}
    return [[signs.get(v,v) for v in clause] for clause in raw]


def training():
    return sorted({(rec['family'],rec['seed']) for _,rec in parent.transfer_panel()})


def learn(limits):
    bank = parent.bank.CoordinateBank()
    training_rows = {}
    for family,seed in training():
        raw = parent.training_source(family,seed)
        verdict,index,meter = bank.learn(raw,limits)
        if verdict!='unsat' or index is None:
            raise ValueError('Failed template acquisition')
        training_rows[str(index)] = dict(family=family,seed=seed,source=rectangles.digest(raw),work=meter.work,
                                         peak=meter.peak, matrix=rectangles.digest(bank.proofs[index]['matrix']))
    return bank,training_rows


def targets(spec):
    """Regenerate the original controls and bind them to the published source and reference."""
    sources = io.bound(spec['parent_build'])['cases']
    refs = io.bound(spec['parent_replay'])['reference']
    for rec in spec['controls']:
        name = parent.name_of(rec)
        original = parent.control_source(rec)
        ref = refs[name]
        expected = 'sat' if ref['maximum'] >= ref['required'] else 'unsat'
        if rectangles.digest(original) != sources[name]['source'] or sources[name]['expected'] != expected:
            raise ValueError(f'Parent reference differs on {name}')
        width = 70 - (6 if rec['family']=='two-three' else 7)
        matrix = parent.parent.positions.control_matrix(70,width,rec['seed'])
        for profile in spec['profiles']:
            changes = rename_map(matrix,profile,rec['seed'])
            raw = renamed(original,changes) if changes else original
            yield name+'/'+profile,rec,profile,original,raw,matrix,changes,expected


def transport(bank,raw,expected,limits, *, sample=True):
    meter = packed.Meter(history=bank.words,limits=limits)
    details = {}
    row = dict(verdict='open')
    hit = None
    try:
        hit,_ = rule.probe(bank,raw,limits,stats=details,sample=sample,meter=meter)
        if hit is not None:
            if hit.verdict != expected:
                raise ValueError('Incorrect transported verdict')
            if hit.placement is not None:
                parent.verify_model(raw,hit.proof['matrix'],hit.placement)
            row.update(verdict=hit.verdict,template=hit.template,patch_words=rule.patch_words(hit.patch))
    except packed.LimitReached as stop:
        row.update(stop=stop.resource,required=stop.required)
    return dict(row,work=meter.work,peak=meter.peak,**details),hit


def exact(bank,raw,expected,limits):
    try:
        hit,meter = bank.probe(raw,limits)
    except packed.LimitReached as stop:
        return dict(verdict='open',stop=stop.resource,required=stop.required)
    if hit is not None:
        index,verdict,placement = hit
        if verdict != expected:
            raise ValueError('Incorrect exact-bank verdict')
        if placement is not None:
            parent.verify_model(raw,bank.proofs[index]['matrix'],placement)
    return dict(verdict=hit[1] if hit else 'open',work=meter.work,peak=meter.peak)


def build(dest,spec):
    limits = packed.Limits(**spec['limits'])
    bank,training_rows = learn(limits)
    prior = io.bound(spec['parent_transfer'])
    if (bank.proofs != io.bound(spec['parent_templates']) or bank.words != prior['retained_words']
            or training_rows.keys() != prior['training'].keys()):
        raise ValueError('Changed training bank')
    for index,row in training_rows.items():
        if any(prior['training'][index][k]!=v for k,v in row.items()):
            raise ValueError('Changed acquisition')
    rows,patches = {},{}
    for key,rec,profile,_,raw,_,changes,expected in targets(spec):
        row,hit = transport(bank,raw,expected,limits)
        if hit is not None:
            digest = rectangles.digest(hit.patch)
            patches[digest] = hit.patch
            row['patch'] = digest
        row.update(source=rectangles.digest(raw),expected=expected,changed=len(changes),
                   exact=exact(bank,raw,expected,limits))
        cold,_ = parent.trial(raw,expected,limits)
        row['cold'] = {k:cold[k] for k in ('verdict','work','peak','stop') if k in cold}
        if rec['family']=='staggered' and rec['topology']=='ring' and rec['kind']=='link' and profile in (
                'two-per-row','four-per-row','whole-row','quarter-per-row'):
            row['without_votes'],_ = transport(bank,raw,expected,limits,sample=False)
        if 'stop' in row:
            large,_ = transport(bank,raw,expected,replace(limits,work=4_000_000,storage=400_000))
            row['relaxed'] = {k:large[k] for k in ('verdict','work','peak','stop') if k in large}
        rows[key] = row
    if len(rows) != len(spec['profiles'])*len(spec['controls']):
        raise ValueError('Repeated target')
    io.write(dest/'build.json',dict(training=training_rows,bank_words=bank.words,cases=rows))
    io.write(dest/'patches.json',patches)


def replay(dest,spec):
    ledger = io.load(dest/'build.json')
    patches = io.load(dest/'patches.json')
    proofs = io.bound(spec['parent_templates'])
    limits = packed.Limits(**spec['limits'])
    checked,used,seen = {},set(),set()
    for key,_,profile,original,raw,matrix,changes,expected in targets(spec):
        row = ledger['cases'][key]
        if rectangles.digest(raw)!=row['source'] or row['expected']!=expected:
            raise ValueError('Source or verdict mismatch')
        # Prove a bijection on the whole active scope, including the fixed points.
        variables = {abs(v) for demand in matrix for v in demand}
        images = {abs(changes.get(v,v)) for v in variables}
        inverse = {abs(y):x if y>0 else -x for x,y in changes.items()}
        if (len(images)!=len(variables) or not changes.keys()<=variables
                or (changes and renamed(raw,inverse)!=original)):
            raise ValueError('Renaming is not a signed isomorphism')
        seen.add(key)
        if row['verdict']=='open':
            if 'patch' in row:
                raise ValueError('Open case retained a certificate')
            continue
        token = row['patch']
        used.add(token)
        payload = patches[token]
        if (rectangles.digest(payload)!=token or rule.patch_words(payload)!=row['patch_words']
                or payload['template']!=row['template']):
            raise ValueError('Changed archived patch')
        proof = rule.decode(proofs,payload)
        # Process-cold audit with the frozen full-source checker. Include bank,
        # serialized patch and independently materialized matrix throughout checking.
        meter = packed.Meter(history=ledger['bank_words']+row['patch_words'],limits=replace(limits,storage=400_000,work=4_000_000))
        meter.reserve(parent.rule.evidence_words(proof))
        verdict,placement = parent.rule.classify(raw,proof,meter)
        if verdict!=expected or verdict!=row['verdict']:
            raise ValueError(f'Archived patch fails full-source replay on {key}')
        if placement is not None:
            parent.verify_model(raw,proof['matrix'],placement)
            parent.verify_model(original,renamed(proof['matrix'],inverse),placement)
        checked[key] = dict(verdict=verdict,work=meter.work,peak=meter.peak)
    if seen!=ledger['cases'].keys() or used!=patches.keys():
        raise ValueError('Orphaned target or proof')
    io.write(dest/'replay.json',dict(checked=checked,inverse_verified=len(seen)))


def compare(dest,spec):
    """Price a successful cold answer on the same inputs, including previously capped cases."""
    ledger = io.load(dest/'build.json')
    limits = packed.Limits(**spec['limits'])
    relaxed = replace(limits,work=4_000_000,storage=400_000)
    rows,groups = {},{}
    for key,_,profile,_,raw,_,_,expected in targets(spec):
        result = ledger['cases'][key]
        cold = result['cold']
        if cold['verdict']=='open':
            large,_ = parent.trial(raw,expected,relaxed)
            cold = {k:large[k] for k in ('verdict','work','peak','stop') if k in large}
            rows[key] = cold
        summary = groups.setdefault(profile,dict(inputs=0,transport_hits=0,exact_hits=0,cold_hits=0,
                                                priced_hits=0,transport_work=0,cold_work=0))
        summary['inputs'] += 1
        for field,row in (('transport_hits',result),('exact_hits',result['exact']),('cold_hits',result['cold'])):
            summary[field] += row['verdict']!='open'
        if cold['verdict']==expected and result['verdict']==expected:
            summary['priced_hits'] += 1
            summary['transport_work'] += result['work']
            summary['cold_work'] += cold['work']
    io.write(dest/'comparison.json',dict(profiles=groups,relaxed_cold=rows,
             acquisition=sum(r['work'] for r in ledger['training'].values())))



FILES = ('experiments/cnf_indexed_runs.py','experiments/cnf_renamed_coordinates.py',
         'experiments/measure_cnf_renamed_coordinates.py','solver/test_cnf_renamed_coordinates.py')


def run(dest):
    dest.mkdir()
    spec = dict(limits=vars(packed.Limits()),profiles=list(PROFILES),
                controls=[rec for rec in parent.controls() if rec['height']==70],
                sources={f:io.sha(f) for f in FILES},
                design='Freeze the twelve acquired matrices. Test nine signed bijections of each 70-row pair-option control. Measure a cold solve, exact-template retrieval, and checked coordinate transport on the same input. Disable neighbor voting on the staggered ring link panel.')
    for key in ('checkpoint','build','replay','templates','transfer'):
        spec['parent_'+key]=io.binding(PARENT/(key+'.json'))
    io.write(dest/'protocol.json',spec)
    for phase in ('build','replay','compare'):
        subprocess.run([sys.executable,'-m',__spec__.name,str(dest),phase],check=True)
    io.write(dest/'checkpoint.json',dict(parent=spec['parent_checkpoint'],sources=spec['sources'],
             artifacts={p.name:io.sha(p) for p in sorted(dest.iterdir())}))


if __name__=='__main__':
    dest = Path(sys.argv[1])
    if len(sys.argv)==2:
        run(dest)
    else:
        spec = io.load(dest/'protocol.json')
        if any(io.sha(f)!=v for f,v in spec['sources'].items()):
            raise ValueError('Implementation changed')
        io.bound(spec['parent_checkpoint'])
        if sys.argv[2]=='build':
            build(dest,spec)
        elif sys.argv[2]=='compare':
            compare(dest,spec)
        elif sys.argv[2]=='replay':
            with patch.object(rule,'align',side_effect=AssertionError), patch.object(parent.rule,'propose',side_effect=AssertionError):
                replay(dest,spec)
        else:
            raise ValueError('Unknown phase')
