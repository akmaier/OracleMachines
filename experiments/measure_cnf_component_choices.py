"""Measure the binary projection, replaying signed sources and archived controls."""
from hashlib import sha256
from itertools import combinations, product
from pathlib import Path
from random import Random
import subprocess
import sys

from . import measure_cnf_sharing_rank as previous

rule, stars, io = previous.rule, previous.stars, previous.io
PARENT = Path('experiments/results/cnf-sharing-rank')
FILES = ('experiments/cnf_component_choices.py', 'experiments/cnf_sharing_rank.py',
         'experiments/cnf_linked_columns.py', 'experiments/cnf_residual_dag.py',
         'experiments/measure_cnf_component_choices.py', 'solver/test_cnf_component_choices.py')
MOTIFS = ('collision-chain', 'third-column', 'linked-singleton')


def variants(motif, h, w, seed, small=False):
    """The base and critical edit share their entire shuffled clause sequence."""
    groups = [(j, range(4)) for j in (0,1)]
    if motif == 'collision-chain':
        groups += [(j, (4,5)) for j in (1,2)] + [(j,(6,7)) for j in (2,3)]
        links = [((0,0),(j,4)) for j in (1,2)]
        edits = {'critical': ((1,0),(3,6)), 'neutral': ((0,0),(3,6))}
        required = 5
    elif motif == 'third-column':
        groups += [(2,range(4)), (1,(4,5)), (3,(4,5))]
        links = [((0,0),(1,4)), ((0,0),(3,4)), ((1,0),(3,4)), ((2,0),(1,4))]
        edits = {'critical': ((2,0),(3,4)), 'neutral': ((1,1),(3,5))}
        required = 4
    elif motif == 'linked-singleton':
        groups += [(j,(4,5)) for j in (2,3)]
        # The isolated row 6 can extend only the second choice of the large group,
        # and then it must take column 0. One more exclusion removes that column.
        links = [((0,0),(j,6)) for j in range(1,w)]
        links += [((1,0),(j,6)) for j in range(2,w)]
        edits = {'critical': ((1,0),(0,6))}
        required = 4
    else:
        raise ValueError('Unknown component motif')
    stop = 4 if small else 47
    groups += [(j,(0,r)) for j in range(4,stop) for r in (1,2,3)]
    groups += [(stop+k,(10+2*k,11+2*k)) for k in range(h-w-required)]
    yield from shuffled_edits(h,w,seed,groups,links,edits)


def shuffled_edits(h,w,seed,groups,links,edits):
    """Build fresh signed rows and insert each edit into the same shuffled base."""
    allowed = {(j,a,b) for j,members in groups for a,b in combinations(members,2)}
    rng = Random(seed)
    names = [v if rng.getrandbits(1) else -v for v in rng.sample(range(3_000_000,30_000_000),h*w)]
    matrix = [names[i:i+w] for i in range(0,len(names),w)]
    raw = [row.copy() for row in matrix]
    for j in range(w):
        raw.extend([[-matrix[a][j],-matrix[b][j]] for a,b in combinations(range(h),2)
                    if (j,a,b) not in allowed])
    raw.extend([[-matrix[a][j],-matrix[b][k]] for (j,a),(k,b) in links])
    for clause in raw:
        rng.shuffle(clause)
    rng.shuffle(raw)
    yield 'base',raw,matrix
    for name,((j,a),(k,b)) in edits.items():
        clause = [-matrix[a][j],-matrix[b][k]]
        rng.shuffle(clause)
        pos = rng.randrange(len(raw)+1)
        yield name,raw[:pos]+[clause]+raw[pos:],matrix


def fresh_panel(spec, small=False):
    for i,motif in enumerate(MOTIFS):
        for w in ([4] if small else spec['widths']):
            h = w+(5 if motif=='collision-chain' else 4) if small else 70
            for s in range(1 if small else spec['seeds']):
                for edit,raw,matrix in variants(motif,h,w,spec['seed']+1000*i+10*w+s,small):
                    yield f'{motif}/{h}x{w}/{s}/{edit}',raw,matrix


def reference(raw,matrix,*,profile_two_exceptions=False):
    """Enumerate intact group placements and the isolated rows touched by raw links."""
    h,w = len(matrix),len(matrix[0])
    address = {v:(r,j) for r,row in enumerate(matrix) for j,v in enumerate(row)}
    excluded, links = set(), []
    for clause in raw:
        if len(clause) == 2:
            (a,j),(b,k) = (address[-v] for v in clause)
            if j == k:
                excluded.add((min(a,b),max(a,b),j))
            elif a != b:
                links.append(((a,j),(b,k)))
    # Merge row sets using any surviving pair. The checker uses ordinary sets
    # and direct enumeration independently of the bit-mask and SCC procedures.
    components = [{r} for r in range(h)]
    for a,b in combinations(range(h),2):
        if any((a,b,j) not in excluded for j in range(w)):
            left = next(p for p in components if a in p)
            right = next(p for p in components if b in p)
            if left is not right:
                left.update(right)
                components.remove(right)
    if len(components) != w:
        raise ValueError('Reference requires tight capacity')
    touched = {r for link in links for r,_ in link}
    parts = [sorted(p) for p in components if len(p)>1 or touched.intersection(p)]
    domains = [[j for j in range(w) if all((a,b,j) not in excluded for a,b in combinations(part,2))]
               for part in parts]
    valid, tried = 0,0
    for cols in product(*domains):
        tried += 1
        if len(set(cols)) != len(cols):
            continue
        placement = {r:j for part,j in zip(parts,cols) for r in part}
        if any(placement[a]==j and placement[b]==k for (a,j),(b,k) in links):
            continue
        if valid == 0:
            spare = iter(sorted(set(range(w))-set(cols)))
            witness = [placement[r] if r in placement else next(spare) for r in range(h)]
            stars.old.parent.verify_model(raw,matrix,witness)
        valid += 1
    audit = dict(expected='sat' if valid else 'unsat', assignments=tried, valid=valid)
    if profile_two_exceptions:
        # Post-hoc only. Equal effects on other groups can still differ in
        # occupancy or signed exclusions between the two exceptional groups.
        exceptional = [i for i,domain in enumerate(domains) if len(domain)>2]
        if len(exceptional) != 2:
            raise ValueError('Two exceptional domains required for the profile')
        conflicts = {frozenset(link) for link in links}
        counts = []
        for i in exceptional:
            signatures = set()
            for j in domains[i]:
                denied = {(t,k) for t,domain in enumerate(domains) if t not in exceptional for k in domain
                          if j==k or any(frozenset(((a,j),(b,k))) in conflicts for a in parts[i] for b in parts[t])}
                signatures.add(frozenset(denied))
            counts.append(len(signatures))
        left,right = exceptional
        audit.update(column_pairs=len(domains[left])*len(domains[right]), signatures_per_exception=counts)
    return audit


def sources(spec):
    recipe = io.bound(spec['recipe'])
    archive = io.bound(spec['build'])['cases']
    expected = io.bound(spec['replay'])['cases']
    seen = set()
    for key,raw,matrix,_,_ in previous.queries(recipe):
        before = archive[key]
        if before['source'] != stars.old.rectangles.digest(raw):
            raise ValueError('Archived source differs')
        seen.add(key)
        yield key,raw,matrix,before,expected[key]['expected']
    if seen != archive.keys():
        raise ValueError('Incomplete archived panel')
    for key,raw,matrix in fresh_panel(spec):
        yield 'new/'+key,raw,matrix,None,None


def ancestors(spec):
    rank_recipe = io.bound(spec['recipe'])
    anchored_recipe = io.bound(rank_recipe['recipe'])
    return rank_recipe, io.bound(anchored_recipe['recipe'])


def build(dest,spec):
    _,weighted = ancestors(spec)
    catalog,_ = stars.catalog(io.bound(weighted['recipe']))
    limits = rule.packed.Limits(**spec['limits'])
    saved = io.bound(spec['proofs']) | io.bound(io.bound(spec['recipe'])['proofs'])
    cases, proofs = {},{}
    for key,raw,_,before,_ in sources(spec):
        if before is None:
            before,_ = rule.probe(catalog,raw,limits)
        run,cert = rule.probe(catalog,raw,limits,binary=True)
        if before['verdict'] not in ('open',run['verdict']):
            raise ValueError(f'Lost archived decision on {key}')
        run.update(baseline=before['verdict'],baseline_work=before['work'],source=stars.old.rectangles.digest(raw))
        if cert is not None:
            retain(raw,cert,run,saved,proofs)
        cases[key] = run
    archived = io.bound(spec['build'])['controls']
    controls = triangle_controls(catalog,limits,weighted,archived)
    io.write(dest/'build.json',dict(bank_words=catalog.words,cases=cases,controls=controls))
    io.write(dest/'proofs.json',proofs)


def retain(raw,cert,run,saved,proofs):
    proof,placement = cert
    if placement is not None:
        stars.old.parent.verify_model(raw,proof['matrix'],placement)
    payload = stars.encode(raw,proof['matrix'])
    token = sha256(payload.encode()).hexdigest()
    if token not in saved:
        proofs[token] = payload
    run.update(payload=token,placement=placement)


def triangle_controls(catalog,limits,weighted,archived,*,conditioned=False,paired=False,slack=False,mandatory=False):
    controls = {}
    original = io.bound(weighted['controls'])['cases']
    matrices = io.bound(weighted['control_proofs'])
    for key,_,raw,expected,_ in stars.panels(io.bound(weighted['recipe'])):
        run,cert = rule.probe(catalog,raw,limits,binary=True,conditioned=conditioned,paired=paired,
                             slack=slack,mandatory=mandatory)
        if (cert is None or run['verdict'] != archived[key]['verdict'] or run['verdict'] != expected
                or stars.old.rectangles.digest(raw) != original[key]['source']):
            raise ValueError(f'Lost control {key}')
        proof,placement = cert
        if stars.encode(raw,proof['matrix']) != matrices[original[key]['payload']]:
            raise ValueError('Changed control partition')
        if placement is not None:
            stars.old.parent.verify_model(raw,proof['matrix'],placement)
        controls[key] = dict(verdict=expected,work=run['work'],peak=run['peak'],delta=run['work']-archived[key]['work'])
    if controls.keys() != archived.keys():
        raise ValueError('Missing control')
    return controls


def cold_check(raw,matrix,rec,expected,saved,bank_words,spec,format_id):
    token = rec['payload']
    payload = saved[token]
    if token != sha256(payload.encode()).hexdigest():
        raise ValueError('Damaged matrix')
    restored = stars.decode(raw,payload)['matrix']
    if ({frozenset(r) for r in restored} != {frozenset(r) for r in matrix} or
            {frozenset(c) for c in zip(*restored)} != {frozenset(c) for c in zip(*matrix)}):
        raise ValueError('Different signed partition')
    meter = rule.packed.Meter(history=bank_words,limits=rule.packed.Limits(**spec['limits']))
    meter.reserve(6+sum(3+len(r) for r in restored))
    verdict,placement = rule.classify(raw,dict(format=format_id,matrix=restored),meter)
    if verdict != expected or verdict != rec['verdict']:
        raise ValueError('Cold decision differs from reference')
    if verdict == 'sat':
        for witness in (placement,rec['placement']):
            stars.old.parent.verify_model(raw,restored,witness)
    return dict(verified=verdict,check_work=meter.work,check_peak=meter.peak)


def replay(dest,spec):
    ledger = io.load(dest/'build.json')
    new = io.load(dest/'proofs.json')
    saved = io.bound(spec['proofs']) | io.bound(io.bound(spec['recipe'])['proofs']) | new
    cases, small, used = {},{},set()
    for key,raw,matrix,_,expected in sources(spec):
        rec = ledger['cases'][key]
        if rec['source'] != stars.old.rectangles.digest(raw):
            raise ValueError('Changed raw source')
        audit = {}
        if key.startswith(('new/','two-domains/')):
            audit = reference(raw,matrix)
            if expected is not None and audit['expected'] != expected:
                raise ValueError('Changed independent reference')
            expected = audit['expected']
        audit['expected'] = expected
        if rec['verdict'] != 'open':
            audit.update(cold_check(raw,matrix,rec,expected,saved,ledger['bank_words'],spec,rule.choices.FORMAT))
            used.add(rec['payload'])
        cases[key] = audit
    if cases.keys() != ledger['cases'].keys() or not new.keys() <= used:
        raise ValueError('Unreplayed record')
    for key,raw,matrix in fresh_panel(spec,small=True):
        audit = reference(raw,matrix)
        count = previous.previous.previous.model_count(raw,matrix)
        stats = {}
        verdict,placement = rule.classify(raw,dict(format=rule.choices.FORMAT,matrix=matrix),rule.packed.Meter(),stats)
        if audit['expected'] != ('sat' if count else 'unsat') or verdict not in ('open',audit['expected']):
            raise ValueError('Exhaustive placements disagree')
        if placement is not None:
            stars.old.parent.verify_model(raw,matrix,placement)
        small[key] = dict(verdict=verdict,placements=count,**stats,**audit)
    io.write(dest/'replay.json',dict(cases=cases,small=small))


def run(dest):
    dest.mkdir()
    spec = dict(limits=vars(rule.packed.Limits()),widths=[63,64],seeds=2,seed=911332,
                sources={f:io.sha(f) for f in FILES})
    for key,name in [('parent','checkpoint'),('recipe','protocol'),('build','build'),('proofs','proofs'),('replay','replay')]:
        spec[key] = io.binding(PARENT/(name+'.json'))
    io.write(dest/'protocol.json',spec)
    for phase in ('build','replay'):
        subprocess.run([sys.executable,'-m',__spec__.name,str(dest),phase],check=True)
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
