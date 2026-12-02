"""Measure joint conditioning of two exceptions against physical-pair enumeration."""
from functools import partial
from pathlib import Path
import sys
from unittest.mock import patch

from . import measure_cnf_conditioned_columns as parent
from . import measure_cnf_component_choices as binary
from .measure_cnf_weighted_sharing import model_count

rule,stars,io = parent.rule,parent.stars,parent.io
PARENT = Path('experiments/results/cnf-conditioned-columns')
FILES = (*parent.FILES,'experiments/measure_cnf_paired_columns.py','solver/test_cnf_paired_columns.py')
MOTIFS = ('mixed-last','isolated-last','joint-residual','three-wide')


def variants(motif,h,w,seed,small=False):
    a,b = range(4),(4,5)
    if motif == 'mixed-last':
        groups = [(j,a) for j in (0,1,2)] + [(3,b)]
        links = [((3,4),(k,6)) for k in range(4,w)]
        links += [((j,0),(k,6)) for j in (0,1,2) for k in (0,1,2) if j!=k and (j,k)!=(2,0)]
        # A second row of A excludes the same physical pair.
        links.append(((0,1),(1,6)))
        edits = {'critical':((2,0),(0,6)),'neutral':((1,1),(2,6))}
        required = 4
    elif motif == 'isolated-last':
        groups = [(3,a),(2,b)]
        links = [((3,0),(k,r)) for r in (6,7) for k in range(4,w)]
        links.append(((0,6),(1,7)))
        edits = {'critical':((1,6),(0,7)),'neutral':((2,6),(0,7))}
        required = 4
    elif motif == 'joint-residual':
        cols = range(4 if small else 20)
        groups = [(j,g) for j in cols for g in (a,b)]
        groups += [(j,(6,7)) for j in (0,1)] + [(j,(8,9)) for j in (2,3)]
        links = [((1,6),(3,8))]
        links += [((j,0),(0,6)) for j in cols if j!=0]
        links += [((j,4),(2,8)) for j in cols if j not in (0,2)]
        edits = {'critical':((0,4),(2,8)),'neutral':((0,4),(3,8))}
        required = 6
    elif motif == 'three-wide':
        groups = [(j,a) for j in (0,1,2)] + [(j,b) for j in (1,2,3)] + [(j,(6,7)) for j in (0,2,3)]
        links = [((j,0),(k,4)) for j in (0,1,2) for k in (1,2,3) if j!=k and (j,k)!=(2,3)]
        edits = {'critical':((2,0),(0,6)),'neutral':((0,0),(3,6))}
        required = 5
    else:
        raise ValueError('Unknown paired-column motif')
    stop = 4 if small else 47
    groups += [(j,(0,r)) for j in range(4,stop) for r in (1,2,3)]
    groups += [(stop+k,(10+2*k,11+2*k)) for k in range(h-w-required)]
    yield from binary.shuffled_edits(h,w,seed,groups,links,edits)


def panel(spec,small=False):
    for index,motif in enumerate(MOTIFS):
        for w in ([4] if small else spec['widths']):
            savings = {'mixed-last':4,'isolated-last':4,'joint-residual':6,'three-wide':5}[motif]
            height = w+savings if small else 70
            for sample in range(1 if small else spec['seeds']):
                seed = spec['seed']+1000*index+10*w+sample
                for edit,raw,matrix in variants(motif,height,w,seed,small):
                    yield f'{motif}/{height}x{w}/{sample}/{edit}',raw,matrix


def sources(spec):
    recipe = io.bound(spec['recipe'])
    archive = io.bound(spec['build'])['cases']
    outcomes = io.bound(spec['replay'])['cases']
    seen = set()
    for key,raw,matrix,_,_ in parent.sources(recipe):
        before = archive[key]
        if before['source'] != stars.old.rectangles.digest(raw):
            raise ValueError(f'Archived source differs on {key}')
        seen.add(key)
        yield key,raw,matrix,before,outcomes[key]['expected']
    if seen != archive.keys():
        raise ValueError('Missing archived case')
    for key,raw,matrix in panel(spec):
        yield 'joint/'+key,raw,matrix,None,None


def saved_matrices(spec):
    return parent.saved_matrices(io.bound(spec['recipe'])) | io.bound(spec['proofs'])


def build(dest,spec):
    old = io.bound(spec['recipe'])
    _,weighted = binary.ancestors(io.bound(old['recipe']))
    catalog,_ = stars.catalog(io.bound(weighted['recipe']))
    limits = rule.packed.Limits(**spec['limits'])
    saved = saved_matrices(spec)
    cases,proofs = {},{}
    for key,raw,_,before,_ in sources(spec):
        if before is None:
            before,_ = rule.probe(catalog,raw,limits,conditioned=True)
        run,cert = rule.probe(catalog,raw,limits,paired=True)
        if before['verdict'] not in (run['verdict'],'open'):
            raise ValueError(f'Lost decision on {key}')
        run.update(baseline=before['verdict'],baseline_work=before['work'],source=stars.old.rectangles.digest(raw))
        if cert is not None:
            binary.retain(raw,cert,run,saved,proofs)
        if 'physical_pairs' in run:
            direct = partial(rule.choices.paired_placement,grouped=False)
            run['physical'] = parent.compare_query(catalog,raw,limits,run['verdict'],
                                                   patch.object(rule.choices,'paired_placement',direct),paired=True)
        cases[key] = run
    controls = binary.triangle_controls(catalog,limits,weighted,io.bound(spec['build'])['controls'],paired=True)
    io.write(dest/'build.json',dict(bank_words=catalog.words,cases=cases,controls=controls))
    io.write(dest/'proofs.json',proofs)


def replay(dest,spec):
    ledger = io.load(dest/'build.json')
    new = io.load(dest/'proofs.json')
    saved = saved_matrices(spec) | new
    cases,small,used = {},{},set()
    for key,raw,matrix,_,expected in sources(spec):
        rec = ledger['cases'][key]
        if rec['source'] != stars.old.rectangles.digest(raw):
            raise ValueError(f'Changed source for {key}')
        audit = {}
        if key.startswith(('joint/','trial/two-')):
            has_pair = not key.startswith('joint/three-wide/')
            audit = binary.reference(raw,matrix,profile_two_exceptions=has_pair)
            if expected is None:
                expected = 'unsat' if key.endswith('/critical') else 'sat'
            if expected != audit['expected']:
                raise ValueError(f'Independent enumeration differs on {key}')
            if has_pair and 'signature_pairs' in rec and not rec.get('pruned_columns'):
                left,right = audit['signatures_per_exception']
                if (rec['physical_pairs'],rec['signature_pairs']) != (audit['column_pairs'],left*right):
                    raise ValueError(f'Independent signature counts differ on {key}')
            if 'physical' in rec and rec['physical']['verdict'] not in (expected,'open'):
                raise ValueError(f'Physical enumeration differs on {key}')
        audit['expected'] = expected
        if rec['verdict'] != 'open':
            audit.update(binary.cold_check(raw,matrix,rec,expected,saved,ledger['bank_words'],spec,
                                           rule.choices.PAIRED_FORMAT))
            used.add(rec['payload'])
        cases[key] = audit
    if cases.keys() != ledger['cases'].keys() or not new.keys() <= used:
        raise ValueError('Incomplete paired-column replay')
    for key,raw,matrix in panel(spec,small=True):
        audit = binary.reference(raw,matrix)
        count = model_count(raw,matrix)
        stats = {}
        verdict,placement = rule.classify(raw,dict(format=rule.choices.PAIRED_FORMAT,matrix=matrix),
                                         rule.packed.Meter(),stats)
        if ('sat' if count else 'unsat') != audit['expected'] or verdict not in ('open',audit['expected']):
            raise ValueError(f'Exhaustive placements differ on {key}')
        if placement is not None:
            stars.old.parent.verify_model(raw,matrix,placement)
        small[key] = dict(verdict=verdict,placements=count,**stats,**audit)
    io.write(dest/'replay.json',dict(cases=cases,small=small))


if __name__ == '__main__':
    dest = Path(sys.argv[1])
    if len(sys.argv)==2:
        parent.run(dest,parent=PARENT,files=FILES,seed=835912,module=__spec__.name)
    else:
        spec = io.load(dest/'protocol.json')
        if any(io.sha(k)!=v for k,v in spec['sources'].items()):
            raise ValueError('Experiment source changed')
        io.bound(spec['parent'])
        {'build':build,'replay':replay}[sys.argv[2]](dest,spec)
