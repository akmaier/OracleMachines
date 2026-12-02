"""Verify mandatory row pairs, compare deletion checks, and partition the measured cases."""
from collections import Counter
from functools import partial
from pathlib import Path
import sys
from unittest.mock import patch

from . import measure_cnf_slack_matching as previous

binary, rule, stars, io = previous.binary, previous.rule, previous.stars, previous.io
PARENT = Path('experiments/results/cnf-slack-matching')
FILES = (*previous.FILES, 'experiments/cnf_mandatory_pairs.py', 'experiments/measure_cnf_mandatory_pairs.py',
         'solver/test_cnf_mandatory_pairs.py')
SCHEMES = {
    'count-or-eliminate': ('component-bound','empty-domain','forced-exclusion'),
    'whole-group-matching': ('component-matching','column-shortage'),
    'binary-column-residual': ('binary-components','conditioned-column','paired-columns'),
    'disjoint-row-matching': ('row-matching-bound','row-matching-placement','mandatory-column-shortage',
                              'mandatory-binary-conflict','mandatory-column-placement'),
    'bounded-packing': ('clique',),
}


def census(cases):
    methods = {method:name for name,group in SCHEMES.items() for method in group}
    cells = {}
    for row in cases.values():
        rank, required = row['rank'], row['required']
        cell = 'deficit' if rank < required else 'tight' if rank == required else 'slack'
        scheme = 'open' if row['verdict']=='open' else methods[row['method']]
        cells.setdefault(cell,{}).setdefault(scheme,Counter())[row['verdict']] += 1
    return cells


def panel(spec,small=False):
    for i, motif in enumerate(('binary-square','alternating-rows','extra-pair')):
        for w in ([4] if small else spec['widths']):
            h = w+2 if small else 70
            other, padding = [], []
            if not small:
                other = [(j,(6,r)) for j in range(4,47) for r in (7,8,9)]
                padding = [(47+k,(10+2*k,11+2*k)) for k in range(h-w-3)]
            a,b = (0,1),(2,3)
            links = []
            if motif == 'binary-square':
                groups = [(j,a) for j in (0,1)] + [(j,b) for j in (2,3)]
                links = [((j,0),(k,2)) for j in (0,1) for k in (2,3) if (j,k)!=(1,3)]
                critical = ((1,0),(3,2))
                model = [(1,a),(3,b)]
            elif motif == 'alternating-rows':
                groups = [(0,a),(0,b),(1,(0,2)),(2,(1,3))]
                critical = ((2,1),(2,3))
                model = [(1,(0,2)),(2,(1,3))]
            else:
                groups = [(0,a),(0,b),(2,(4,5))]
                critical = ((2,4),(2,5))
                model = [(0,a),(2,(4,5))]
            edits = dict(critical=critical,neutral=((0,0),(1,1)))
            witness = model + ([(4,(6,7))] if other else []) + padding
            for sample in range(1 if small else spec['seeds']):
                seed = spec['seed']+1000*i+10*w+sample
                for edit,raw,matrix in binary.shuffled_edits(h,w,seed,groups+other+padding,links,edits):
                    yield f'{motif}/{h}x{w}/{sample}/{edit}',raw,matrix,None if edit=='critical' else witness


def sources(spec):
    archive = io.bound(spec['build'])['cases']
    outcomes = io.bound(spec['replay'])['cases']
    seen = set()
    for key,raw,matrix,_,_,_ in previous.sources(io.bound(spec['recipe'])):
        before = archive[key]
        if before['source'] != stars.old.rectangles.digest(raw):
            raise ValueError(f'Archived source differs on {key}')
        seen.add(key)
        yield key,raw,matrix,None,outcomes[key]['expected'],before
    if seen != archive.keys():
        raise ValueError('Missing archived cases')
    for key,raw,matrix,witness in panel(spec):
        yield 'mandatory/'+key,raw,matrix,witness,'unsat' if witness is None else 'sat',None


def saved_matrices(spec):
    return previous.saved_matrices(io.bound(spec['recipe'])) | io.bound(spec['proofs'])


def build(dest,spec):
    weighted = previous.training_recipe(io.bound(spec['recipe']))
    catalog,_ = stars.catalog(io.bound(weighted['recipe']))
    limits = rule.packed.Limits(**spec['limits'])
    cases,proofs = {},{}
    saved = saved_matrices(spec)
    for key,raw,_,_,expected,before in sources(spec):
        if before is None:
            before,_ = rule.probe(catalog,raw,limits,slack=True)
        run,cert = rule.probe(catalog,raw,limits,mandatory=True)
        if run['verdict'] not in (expected,'open') or before['verdict'] not in (run['verdict'],'open'):
            raise ValueError(f'Decision differs on {key}')
        run.update(baseline=before['verdict'],baseline_work=before['work'],source=stars.old.rectangles.digest(raw))
        if cert is not None:
            binary.retain(raw,cert,run,saved,proofs)
        if 'deletion_work' in run:
            module = rule.mandatory_pairs
            with patch.object(module,'certified_pairs',partial(module.certified_pairs,reuse=False)):
                comparison,alt = rule.probe(catalog,raw,limits,mandatory=True)
            if comparison['verdict'] not in (run['verdict'],'open'):
                raise ValueError(f'Deletion checks disagree on {key}')
            if 'deletion_work' in comparison and comparison['mandatory_pairs'] != run['mandatory_pairs']:
                raise ValueError(f'Mandatory edges disagree on {key}')
            if alt and alt[1] is not None:
                stars.old.parent.verify_model(raw,alt[0]['matrix'],alt[1])
            run['rescan'] = {k:comparison[k] for k in ('verdict','work','peak','deletion_work','stop') if k in comparison}
        cases[key] = run
    controls = binary.triangle_controls(catalog,limits,weighted,io.bound(spec['build'])['controls'],mandatory=True)
    io.write(dest/'build.json',dict(bank_words=catalog.words,cases=cases,controls=controls))
    io.write(dest/'proofs.json',proofs)
    io.write(dest/'partition.json',census(cases))


def replay(dest,spec):
    ledger,new = io.load(dest/'build.json'),io.load(dest/'proofs.json')
    saved = saved_matrices(spec) | new
    cases,small,used = {},{},set()
    for key,raw,matrix,witness,expected,before in sources(spec):
        row = ledger['cases'][key]
        if row['source'] != stars.old.rectangles.digest(raw):
            raise ValueError(f'Changed source on {key}')
        audit = dict(expected=expected)
        if before is None or before.get('boundary') in ('selected-pair-columns','selected-pair-links'):
            maximum = previous.weighted.source_bound(raw,matrix)
            if ('sat' if maximum >= len(matrix)-len(matrix[0]) else 'unsat') != expected:
                raise ValueError(f'Independent column packing differs on {key}')
            audit['reference_maximum'] = maximum
            if witness is not None:
                binary.previous.generator_model(raw,matrix,witness)
        if row['verdict']!='open':
            audit.update(binary.cold_check(raw,matrix,row,expected,saved,ledger['bank_words'],spec,rule.MANDATORY_FORMAT))
            used.add(row['payload'])
        cases[key] = audit
    if cases.keys() != ledger['cases'].keys() or not new.keys() <= used:
        raise ValueError('Incomplete mandatory-pair replay')
    if io.load(dest/'partition.json') != census(ledger['cases']):
        raise ValueError('Routing census differs')
    for key,raw,matrix,witness in panel(spec,small=True):
        count = previous.weighted.model_count(raw,matrix)
        meter,stats = rule.packed.Meter(),{}
        lower,links = rule.options.slots.relations(raw,matrix,meter)
        verdict,placement = rule.slack_placement(lower,links,range(len(lower)),meter,stats,mandatory=True)
        if bool(count) != (witness is not None) or verdict not in ('open','sat' if count else 'unsat'):
            raise ValueError(f'Exhaustive placements differ on {key}')
        if placement is not None:
            stars.old.parent.verify_model(raw,matrix,placement)
        small[key] = dict(placements=count,verdict=verdict,**stats)
    io.write(dest/'replay.json',dict(cases=cases,small=small))


if __name__ == '__main__':
    dest = Path(sys.argv[1])
    if len(sys.argv)==2:
        previous.paired.parent.run(dest,parent=PARENT,files=FILES,seed=878021,module=__spec__.name)
    else:
        spec = io.load(dest/'protocol.json')
        if any(io.sha(k)!=v for k,v in spec['sources'].items()):
            raise ValueError('Experiment source changed')
        io.bound(spec['parent'])
        {'build':build,'replay':replay}[sys.argv[2]](dest,spec)
