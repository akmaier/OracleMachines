"""Measure one exceptional column choice with hash-bound replay and enumeration."""
from functools import partial
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

from . import measure_cnf_component_choices as previous

rule, stars, io = previous.rule, previous.stars, previous.io
PARENT = Path('experiments/results/cnf-component-choices')
FILES = (*previous.FILES, 'experiments/measure_cnf_conditioned_columns.py',
         'solver/test_cnf_conditioned_columns.py')
MOTIFS = ('wide-repeat','isolated-repeat','two-wide','two-isolated')


def variants(motif,h,w,seed,small=False):
    a,b,c = range(4),(4,5),(6,7)
    large = range(4 if small else 22) if motif=='wide-repeat' else (0,1)
    groups = [(j,a) for j in large]
    if motif in ('wide-repeat','isolated-repeat'):
        if motif=='wide-repeat':
            # Fix the four-row group. The two remaining switches conflict at (1,3).
            groups += [(j,b) for j in (0,1)] + [(j,c) for j in (2,3)]
            pivot,first,second = 0,4,6
            candidates,required = large,5
        else:
            # The same residual arises after fixing an isolated row instead.
            groups += [(j,b) for j in (2,3)]
            pivot,first,second = 6,0,4
            candidates,required = range(w),4
        links = [((1,first),(3,second))]
        links += [((j,pivot),(0,first)) for j in candidates if j!=0]
        links += [((j,pivot),(2,second)) for j in candidates if j not in (0,2)]
        edits = {'critical':((0,pivot),(2,second)), 'neutral':((0,pivot),(3,second))}
    elif motif=='two-wide':
        groups += [(2,a)] + [(j,b) for j in (1,2,3)]
        links = [((j,0),(k,4)) for j in (0,1,2) for k in (1,2,3) if j!=k and (j,k)!=(2,3)]
        edits = {'critical':((2,0),(3,4)), 'neutral':((1,1),(3,5))}
        required = 4
    elif motif=='two-isolated':
        groups += [(j,b) for j in (2,3)]
        # Row 6 needs column 0. Row 7 must use 0 or 2, depending on group B.
        links = [((0,0),(j,6)) for j in range(1,w)] + [((1,0),(j,6)) for j in range(2,w)]
        links += [((2,4),(j,7)) for j in range(w) if j not in (0,2)]
        links += [((3,4),(j,7)) for j in range(w) if j not in (0,2,3)]
        edits = {'critical':((3,4),(2,7)), 'neutral':((2,4),(0,7))}
        required = 4
    else:
        raise ValueError('Unknown exceptional column motif')
    stop = 4 if small else 47
    groups += [(j,(0,r)) for j in range(4,stop) for r in (1,2,3)]
    groups += [(stop+k,(10+2*k,11+2*k)) for k in range(h-w-required)]
    yield from previous.shuffled_edits(h,w,seed,groups,links,edits)


def panel(spec,small=False):
    for i,motif in enumerate(MOTIFS):
        for w in ([4] if small else spec['widths']):
            h = w+(5 if motif=='wide-repeat' else 4) if small else 70
            for s in range(1 if small else spec['seeds']):
                for edit,raw,matrix in variants(motif,h,w,spec['seed']+1000*i+10*w+s,small):
                    yield f'{motif}/{h}x{w}/{s}/{edit}',raw,matrix


def sources(spec):
    recipe = io.bound(spec['recipe'])
    archive = io.bound(spec['build'])['cases']
    outcomes = io.bound(spec['replay'])['cases']
    seen = set()
    for key,raw,matrix,_,_ in previous.sources(recipe):
        before = archive[key]
        if before['source'] != stars.old.rectangles.digest(raw):
            raise ValueError(f'Archived source differs on {key}')
        seen.add(key)
        yield key,raw,matrix,before,outcomes[key]['expected']
    if seen != archive.keys():
        raise ValueError('Incomplete archived panel')
    for key,raw,matrix in panel(spec):
        yield 'trial/'+key,raw,matrix,None,None


def saved_matrices(spec):
    binary = io.bound(spec['recipe'])
    rank = io.bound(binary['recipe'])
    return io.bound(rank['proofs']) | io.bound(binary['proofs']) | io.bound(spec['proofs'])


def compare_query(catalog,raw,limits,verdict,variant,*,paired=False):
    with variant:
        repeated,witness = rule.probe(catalog,raw,limits,conditioned=True,paired=paired)
    if repeated['verdict'] not in (verdict,'open') and verdict != 'open':
        raise ValueError('Changing query policy changed the verdict')
    if witness is not None and witness[1] is not None:
        stars.old.parent.verify_model(raw,witness[0]['matrix'],witness[1])
    fields = ('verdict','work','peak','residual_solves','unit_conflicts','tested_columns','stop')
    if paired:
        fields += ('tested_pairs','physical_mask_checks','reused_conflicts')
    return {field:repeated[field] for field in fields if field in repeated}


def build(dest,spec):
    _,weighted = previous.ancestors(io.bound(spec['recipe']))
    catalog,_ = stars.catalog(io.bound(weighted['recipe']))
    limits = rule.packed.Limits(**spec['limits'])
    saved = saved_matrices(spec)
    cases,proofs = {},{}
    for key,raw,_,before,_ in sources(spec):
        if before is None:
            before,_ = rule.probe(catalog,raw,limits,binary=True)
        run,cert = rule.probe(catalog,raw,limits,conditioned=True)
        if before['verdict'] not in ('open',run['verdict']):
            raise ValueError(f'Lost decision on {key}')
        run.update(baseline=before['verdict'],baseline_work=before['work'],source=stars.old.rectangles.digest(raw))
        if cert is not None:
            previous.retain(raw,cert,run,saved,proofs)
        if 'pivot_columns' in run:
            no_cache = partial(rule.choices.condition_column,reuse=False)
            run['uncached'] = compare_query(catalog,raw,limits,run['verdict'],
                                            patch.object(rule.choices,'condition_column',no_cache))
        if run.get('early_conditioning'):
            deferred = partial(rule.tight_placement,early=False)
            run['after_matching'] = compare_query(catalog,raw,limits,run['verdict'],
                                                  patch.object(rule,'tight_placement',deferred))
        cases[key] = run
    controls = previous.triangle_controls(catalog,limits,weighted,io.bound(spec['build'])['controls'],conditioned=True)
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
        if key.startswith(('trial/','new/')):
            audit = previous.reference(raw,matrix,profile_two_exceptions=key.startswith('trial/two-'))
            if expected is not None and audit['expected'] != expected:
                raise ValueError(f'Changed reference for {key}')
            expected = audit['expected']
        audit['expected'] = expected
        for policy in ('uncached','after_matching'):
            if policy in rec and rec[policy]['verdict'] not in (expected,'open'):
                raise ValueError(f'{policy} disagrees with the reference on {key}')
        if rec['verdict'] != 'open':
            audit.update(previous.cold_check(raw,matrix,rec,expected,saved,ledger['bank_words'],spec,
                                             rule.choices.CONDITIONED_FORMAT))
            used.add(rec['payload'])
        cases[key] = audit
    if cases.keys() != ledger['cases'].keys() or not new.keys() <= used:
        raise ValueError('Unreplayed record')
    for key,raw,matrix in panel(spec,small=True):
        audit = previous.reference(raw,matrix)
        count = previous.previous.previous.previous.model_count(raw,matrix)
        stats = {}
        verdict,placement = rule.classify(raw,dict(format=rule.choices.CONDITIONED_FORMAT,matrix=matrix),
                                         rule.packed.Meter(),stats)
        if ('sat' if count else 'unsat') != audit['expected'] or verdict not in ('open',audit['expected']):
            raise ValueError(f'Exhaustive placements disagree on {key}')
        if placement is not None:
            stars.old.parent.verify_model(raw,matrix,placement)
        small[key] = dict(verdict=verdict,placements=count,**stats,**audit)
    io.write(dest/'replay.json',dict(cases=cases,small=small))


def run(dest,*,parent=PARENT,files=FILES,seed=128041,module=None):
    dest.mkdir()
    spec = dict(limits=vars(rule.packed.Limits()),widths=[63,64],seeds=2,seed=seed,
                sources={f:io.sha(f) for f in files})
    for key,name in [('parent','checkpoint'),('recipe','protocol'),('build','build'),('proofs','proofs'),('replay','replay')]:
        spec[key] = io.binding(parent/(name+'.json'))
    io.write(dest/'protocol.json',spec)
    for phase in ('build','replay'):
        subprocess.run([sys.executable,'-m',module or __spec__.name,str(dest),phase],check=True)
    io.write(dest/'checkpoint.json',dict(sources=spec['sources'],parent=spec['parent'],
             artifacts={p.name:io.sha(p) for p in sorted(dest.iterdir())}))


if __name__ == '__main__':
    dest = Path(sys.argv[1])
    if len(sys.argv)==2:
        run(dest)
    else:
        spec = io.load(dest/'protocol.json')
        if any(io.sha(k)!=v for k,v in spec['sources'].items()):
            raise ValueError('Experiment source changed')
        io.bound(spec['parent'])
        {'build':build,'replay':replay}[sys.argv[2]](dest,spec)
