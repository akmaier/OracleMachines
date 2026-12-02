"""Price row-component certificates and their boundaries on fully shuffled sources."""
from hashlib import sha256
from itertools import combinations
from pathlib import Path
from random import Random
import subprocess
import sys

from . import cnf_sharing_rank as rule
from . import measure_cnf_anchored_sharing as previous

stars, io, packed = previous.stars, previous.io, rule.packed
PARENT = Path('experiments/results/cnf-anchored-sharing')
FILES = ('experiments/cnf_sharing_rank.py', 'experiments/measure_cnf_sharing_rank.py',
         'solver/test_cnf_sharing_rank.py')
NEED = {'last-pair':4, 'bridge':5, 'column-shortage':5, 'slack':2, 'wide-slack':2, 'linked':4, 'two-domains':4}


def variants(motif, h, w, seed, small):
    # A fixture's reference groups are used only for checking the generator model.
    links, extras = [], {}
    model = None
    if motif == 'last-pair':
        t = 1 if small else 22
        groups = [(j,range(4)) for j in range(t)] + [(t,(4,5))]
        model = [(0,range(4)),(t,(4,5))]
        edit = ((t,4),(t,5))
    elif motif == 'bridge':
        t = 2 if small else 22
        groups = [(j,rows) for j in range(t) for rows in [(0,1,2),(3,4,5)]]
        groups.append((t,(2,3)))
        edit = ((t,2),(t,3))
    elif motif == 'column-shortage':
        t = 1 if small else 22
        groups = [(j,range(4)) for j in range(t)] + [(t,(4,5)),(t,(6,7)),(t+1,(6,7))]
        model = [(0,range(4)),(t,(4,5)),(t+1,(6,7))]
        edit = ((t+1,6),(t+1,7))
    elif motif in ('slack','wide-slack'):
        t = 1 if small or motif == 'slack' else 43
        groups = [(j,(0,r)) for j in range(t) for r in (1,2,3)] + [(t,(1,2))]
        model = [(0,(0,3)),(t,(1,2))]
        edit = ((t,1),(t,2))
    elif motif in ('linked','two-domains'):
        t = 2 if small else 43
        groups = [(0,range(4)),(1,range(4)),(t,(4,5))]
        groups.extend((j,(0,r)) for j in range(2,t) for r in (1,2,3))
        links = [((0,0),(t,4))]
        model = [(1,range(4)),(t,(4,5))]
        edit = ((1,0),(t,4))
        if motif == 'two-domains':
            groups.append((t+1,(4,5)))
            model = [(1,range(4)),(t+1,(4,5))]
            links.extend([((0,0),(t+1,4)),((1,0),(t,4))])
            edit = ((1,0),(t+1,4))
        extras['neutral'] = (((1,0),(t,6)),model)
    else:
        raise ValueError('Unknown motif')
    first = max(j for j,_ in groups) + 1
    padding = [(first+k,(10+2*k,11+2*k)) for k in range(h-w-NEED[motif])]
    allowed = {(j,a,b) for j,rows in groups+padding for a,b in combinations(rows,2)}
    rng = Random(seed)
    names = rng.sample(range(3_000_000,30_000_000),h*w)
    names = [v if rng.getrandbits(1) else -v for v in names]
    matrix = [names[i:i+w] for i in range(0,len(names),w)]
    raw = [r.copy() for r in matrix]
    for j in range(w):
        raw.extend([[-matrix[a][j],-matrix[b][j]] for a,b in combinations(range(h),2)
                    if (j,a,b) not in allowed])
    for (j,a),(k,b) in links:
        raw.append([-matrix[a][j],-matrix[b][k]])
    for c in raw:
        rng.shuffle(c)
    rng.shuffle(raw)
    yield 'base', raw, matrix, None if model is None else model+padding
    for name,(((j,a),(k,b)),witness) in {'critical':(edit,None),**extras}.items():
        clause = [-matrix[a][j],-matrix[b][k]]
        rng.shuffle(clause)
        pos = rng.randrange(len(raw)+1)
        yield name, raw[:pos]+[clause]+raw[pos:], matrix, None if witness is None else witness+padding


def panel(spec, small=False):
    for i,motif in enumerate(NEED):
        if small and motif == 'wide-slack':
            continue
        for w in ([4 if motif in ('linked','two-domains') else 3] if small else spec['widths']):
            h = w+NEED[motif] if small else 70
            for s in range(1 if small else spec['seeds']):
                seed = spec['seed'] + 1000*i + 10*w + s
                for edit,raw,matrix,groups in variants(motif,h,w,seed,small):
                    yield f'{motif}/{h}x{w}/{s}/{edit}',raw,matrix,groups


def queries(spec):
    recipe, archive = io.bound(spec['recipe']), io.bound(spec['build'])['cases']
    seen = set()
    for key,raw,matrix,_ in previous.queries(recipe):
        before = archive[key]
        if before['source'] != stars.old.rectangles.digest(raw):
            raise ValueError('Archived formula changed')
        seen.add(key)
        yield 'old/'+key,raw,matrix,None,before
    if seen != archive.keys():
        raise ValueError('Missing archived weighted cases')
    for key,raw,matrix,groups in panel(spec):
        yield key,raw,matrix,groups,None


def build(dest, spec):
    weighted = io.bound(io.bound(spec['recipe'])['recipe'])
    catalog, _ = stars.catalog(io.bound(weighted['recipe']))
    limits = packed.Limits(**spec['limits'])
    saved = io.bound(spec['proofs'])
    cases, proofs = {},{}
    for key,raw,_,_,before in queries(spec):
        if before is None:
            before,_ = rule.prior.probe(catalog,raw,limits)
        run,cert = rule.probe(catalog,raw,limits)
        run.update(source=stars.old.rectangles.digest(raw),baseline=before['verdict'],baseline_work=before['work'])
        if cert is not None:
            proof,placement = cert
            if placement is not None:
                stars.old.parent.verify_model(raw,proof['matrix'],placement)
            payload = stars.encode(raw,proof['matrix'])
            token = sha256(payload.encode()).hexdigest()
            if token not in saved:
                proofs[token] = payload
            run.update(payload=token,placement=placement)
        if before['verdict'] not in ('open',run['verdict']):
            raise ValueError(f'Lost decision on {key}: {run}')
        cases[key] = run
    controls = {}
    archived = io.bound(weighted['controls'])['cases']
    payloads = io.bound(weighted['control_proofs'])
    for key,kind,raw,expected,_ in stars.panels(io.bound(weighted['recipe'])):
        run,cert = rule.probe(catalog,raw,limits)
        row = archived[key]
        if (cert is None or run['verdict'] != expected or row['verdict'] != expected
                or stars.old.rectangles.digest(raw) != row['source']):
            raise ValueError(f'Triangle-free outcome differs on {key}: {run}')
        proof,placement = cert
        if stars.encode(raw,proof['matrix']) != payloads[row['payload']]:
            raise ValueError('Changed archive coordinates')
        if placement is not None:
            stars.old.parent.verify_model(raw,proof['matrix'],placement)
        controls[key] = dict(panel=kind,method=run['method'],verdict=expected,work=run['work'],peak=run['peak'])
    if controls.keys() != archived.keys():
        raise ValueError('Missing triangle-free controls')
    io.write(dest/'build.json',dict(bank_words=catalog.words,cases=cases,controls=controls))
    io.write(dest/'proofs.json',proofs)


def raw_rank(raw, matrix):
    """Connect row sets directly from missing source exclusions, independently of the bit masks."""
    h = len(matrix)
    forbidden = {frozenset(c) for c in raw if len(c)==2}
    neighbors = [set() for _ in matrix]
    for col in zip(*matrix):
        for a,b in combinations(range(h),2):
            if frozenset((-col[a],-col[b])) not in forbidden:
                neighbors[a].add(b)
                neighbors[b].add(a)
    unseen = set(range(h))
    components = 0
    while unseen:
        stack = [unseen.pop()]
        components += 1
        while stack:
            fresh = neighbors[stack.pop()] & unseen
            unseen.difference_update(fresh)
            stack.extend(fresh)
    return h-components


def generator_model(raw,matrix,groups):
    fixed = {r:j for j,rows in groups for r in rows}
    used = set(fixed.values())
    free = iter(j for j in range(len(matrix[0])) if j not in used)
    placement = [fixed[r] if r in fixed else next(free) for r in range(len(matrix))]
    stars.old.parent.verify_model(raw,matrix,placement)
    return placement


def replay(dest,spec):
    ledger, new = io.load(dest/'build.json'), io.load(dest/'proofs.json')
    proofs = io.bound(spec['proofs']) | new
    prior_ref = io.bound(spec['replay'])['cases']
    used, cases, small = set(),{},{}
    for key,raw,reference,groups,before in queries(spec):
        row = ledger['cases'][key]
        if row['source'] != stars.old.rectangles.digest(raw):
            raise ValueError('Source digest differs')
        rank = raw_rank(raw,reference)
        if before is None:
            optimum = previous.previous.source_bound(raw,reference)
            expected = 'sat' if groups is not None else 'unsat'
        else:
            earlier = prior_ref[key.removeprefix('old/')]
            optimum, expected = earlier['reference_maximum'],earlier['reference_verdict']
        if rank != row['rank'] or optimum > rank or row.get('maximum',optimum) != optimum:
            raise ValueError('Component or clique bound disagrees with reference')
        result = dict(rank=rank,maximum=optimum,expected=expected)
        if expected=='unsat' and optimum >= len(reference)-len(reference[0]):
            raise ValueError('Missing independent UNSAT certificate')
        if groups is not None:
            model = generator_model(raw,reference,groups)
            if row['verdict']=='open':
                result['generator_placement'] = model
        if row['verdict']!='open':
            token = row['payload']
            payload = proofs[token]
            if token != sha256(payload.encode()).hexdigest():
                raise ValueError('Damaged archived matrix')
            used.add(token)
            matrix = stars.decode(raw,payload)['matrix']
            if ({frozenset(r) for r in matrix} != {frozenset(r) for r in reference}
                    or {frozenset(c) for c in zip(*matrix)} != {frozenset(c) for c in zip(*reference)}):
                raise ValueError('Different row or column partition')
            meter = packed.Meter(history=ledger['bank_words'],limits=packed.Limits(**spec['limits']))
            meter.reserve(6+sum(3+len(r) for r in matrix))
            cold,placement = rule.classify(raw,dict(format=rule.FORMAT,matrix=matrix),meter)
            if cold != expected or cold != row['verdict']:
                raise ValueError('Raw checker disagrees')
            if cold=='sat':
                for witness in (row['placement'],placement):
                    stars.old.parent.verify_model(raw,matrix,witness)
            result.update(verified=cold,check_work=meter.work,check_peak=meter.peak)
        elif 'payload' in row:
            raise ValueError('Unexpected proof for an open case')
        cases[key] = result
    if not new.keys() <= used or cases.keys() != ledger['cases'].keys():
        raise ValueError('Unreplayed record')
    for key,raw,matrix,_ in panel(spec,small=True):
        count = previous.previous.model_count(raw,matrix)
        stats = {}
        verdict,placement = rule.classify(raw,dict(format=rule.FORMAT,matrix=matrix),packed.Meter(),stats)
        if verdict != ('sat' if count else 'unsat') or stats['rank'] != raw_rank(raw,matrix):
            raise ValueError('Exhaustive placements disagree')
        if placement is not None:
            stars.old.parent.verify_model(raw,matrix,placement)
        small[key] = dict(placements=count,tried=len(matrix[0])**len(matrix),verdict=verdict,**stats)
    io.write(dest/'replay.json',dict(cases=cases,small=small))


def run(dest):
    dest.mkdir()
    spec = dict(limits=vars(packed.Limits()),seed=220981,seeds=3,widths=[63,64],
                sources={f:io.sha(f) for f in FILES})
    for key,file in [('parent','checkpoint'),('recipe','protocol'),('build','build'),('proofs','proofs'),('replay','replay')]:
        spec[key] = io.binding(PARENT/(file+'.json'))
    io.write(dest/'protocol.json',spec)
    for phase in ('build','replay'):
        subprocess.run([sys.executable,'-m',__spec__.name,str(dest),phase],check=True)
    io.write(dest/'checkpoint.json',dict(sources=spec['sources'],parent=spec['parent'],
             artifacts={p.name:io.sha(p) for p in sorted(dest.iterdir())}))


if __name__=='__main__':
    dest = Path(sys.argv[1])
    if len(sys.argv)==2:
        run(dest)
    else:
        spec = io.load(dest/'protocol.json')
        if any(io.sha(k)!=v for k,v in spec['sources'].items()):
            raise ValueError('Experiment source changed')
        io.bound(spec['parent'])
        {'build':build,'replay':replay}[sys.argv[2]](dest,spec)
