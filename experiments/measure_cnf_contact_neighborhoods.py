"""Measure checked covers of permitted contact neighborhoods on signed private columns."""
from collections import Counter
from functools import lru_cache
from itertools import combinations, product
from pathlib import Path
from time import perf_counter
from unittest.mock import patch
import gzip
import json
import subprocess
import sys

from experiments import cnf_contact_neighborhoods as rule
from experiments import measure_cnf_contact_side_sat as old

io, packed, rectangles = old.io, old.packed, old.rectangles
PARENT = Path('experiments/results/cnf-contact-side-sat')
FILES = ('experiments/cnf_contact_neighborhoods.py','experiments/measure_cnf_contact_neighborhoods.py',
         'solver/test_cnf_contact_neighborhoods.py')
SEED = 2026120118


def permissions(kind,n):
    if kind in ('cliques','chain'):
        return 4,{(i*n+a,j*n+b) for i,j in combinations(range(4),2) for a,b in product(range(7),repeat=2)}
    if kind=='four':
        return 4,{(0,n),(n+4,2*n),(2*n+4,3*n),(4,3*n+4)}
    if kind=='fork':
        return 3,{(0,n),(0,n+2),(n+4,2*n),(4,2*n+4)}
    if kind=='triangle':
        return 3,{(0,n),(n,2*n)}
    if kind=='six':
        return 3,{(i*n+a,j*n+b) for i,j in combinations(range(3),2) for a,b in product((0,2),repeat=2)}
    if kind in ('separate','joined'):
        edges = {(a,j*n+b) for a in (0,2) for j in (1,2) for b in range(4)}
        if kind=='joined':
            edges.add((n,2*n))
        return 3,edges
    raise ValueError('Unknown contact geometry')


def ring_optimum(n,copies,allowed,repair_ring,cliques,chain):
    """Enumerate the contact bits per ring, filling the remaining path analytically."""
    contacts = 7 if cliques else 5
    options = []
    for group in range(copies):
        valid = []
        for mask in range(1 << contacts):
            if cliques and mask.bit_count()>1 and not (repair_ring and group==0 and mask==3):
                continue
            adjacent = mask & (mask >> 1)
            if adjacent & ~(1 if repair_ring and group==0 else 0):
                continue
            free = n-contacts-(mask & 1)-((mask >> (contacts-1)) & 1)
            if cliques and mask & ~4:
                # The two first path vertices conflict with every contact except number two.
                free = max(0,n-contacts-2-(mask & 1))
            valid.append((mask,mask.bit_count()+(free+1)//2))
        options.append(valid)
    compatible = {}
    for i,j in combinations(range(copies),2):
        pairs = set()
        for a,_ in options[i]:
            for b,_ in options[j]:
                if chain and j==i+1 and a & 4 and b & 4:
                    continue
                if all((i*n+x,j*n+y) in allowed for x in range(contacts) if a & (1 << x)
                       for y in range(contacts) if b & (1 << y)):
                    pairs.add((a,b))
        compatible[i,j] = pairs
    return max(sum(v for _,v in choice) for choice in product(*options)
               if all((choice[i][0],choice[j][0]) in pairs for (i,j),pairs in compatible.items()))


def shape(kind,n,variant):
    copies,allowed = permissions(kind,n)
    size = copies*n
    cliques = kind in ('cliques','chain')
    contacts = 7 if cliques else 5
    best = ring_optimum(n,copies,allowed,False,cliques,kind=='chain')
    repair_ring = variant=='edit' and kind!='triangle'
    if variant=='edit' and kind=='triangle':
        allowed.add((0,2*n))
    after = ring_optimum(n,copies,allowed,repair_ring,cliques,kind=='chain') if variant=='edit' else best
    forbidden = {(start+i,start+i+1) for start in range(0,size,n) for i in range(n-1)}
    forbidden.update((start,start+n-1) for start in range(0,size,n))
    forbidden.update((i*n+a,j*n+b) for i,j in combinations(range(copies),2)
                     for a,b in product(range(contacts),repeat=2) if (i*n+a,j*n+b) not in allowed)
    if cliques:
        forbidden.update((i*n+a,i*n+b) for i in range(copies) for a,b in combinations(range(contacts),2))
        forbidden.update((i*n+a,i*n+b) for i in range(copies) for a in range(contacts)
                         if a!=2 for b in (contacts,contacts+1))
    if kind=='chain':
        forbidden.update((i*n+2,(i+1)*n+2) for i in range(copies-1))
    if repair_ring:
        forbidden.remove((0,1))
    height = size+6
    width = height-(best-1)-4-int(variant!='enough')
    holes = [(0,a,b) for a,b in combinations(range(size),2) if (a,b) not in forbidden]
    for j in (1,2):
        start = size+3*(j-1)
        holes.extend((j,a,b) for a,b in combinations(range(start,start+3),2))
    expected = 'sat' if width+after-1+4>=height else 'unsat'
    return width,height,holes,expected


def fresh_panel(seed):
    for kind in ('fork','triangle','six','separate','joined','four','cliques','chain'):
        lengths = (9,10,11) if kind in ('cliques','chain') else ((7,9,11) if kind=='four' else (7,9,13))
        for n in lengths:
            seed += 1
            for variant in ('enough','short','edit'):
                w,h,holes,expected = shape(kind,n,variant)
                name = f'neighborhood-{kind}-{n}-{variant}'
                yield 'neighborhood-'+kind,name,rectangles.generated(w,h,holes,seed),expected


def cases(spec):
    protocol, baseline, proofs = (io.bound(spec['parent_'+k]) for k in ('protocol','build','proofs'))
    for group,name,source,expected,_,ancestor in old.cases(protocol):
        before = baseline['cases'][name]
        if rectangles.digest(source) != before['source']:
            raise ValueError('Inherited source changed')
        stored = before.get('stored')
        payload = proofs[name] if stored == 'new' else ancestor
        yield group,name,source,expected,before,payload if stored else None
    panel = spec['generated_sources']
    if io.sha(panel['path']) != panel['sha256']:
        raise ValueError('Generated source changed')
    with gzip.open(panel['path'],'rt') as stream:
        for group,name,source,expected in json.load(stream):
            yield group,name,source,expected,None,None


def trial(source, expected, *, merge=True, factor=True):
    meter, tick = packed.Meter(), perf_counter()
    row, proof = dict(verdict='open'), None
    try:
        mode, proof = rule.propose(source,meter,merge=merge,factor=factor)
        row.update(mode=mode, discovery_work=meter.work)
        if proof is not None:
            verdict = rule.check(source,proof,meter)
            if verdict != expected:
                raise ValueError('Verdict differs from expected')
            row.update(verdict=verdict, check_work=meter.work-row['discovery_work'])
    except packed.LimitReached as stop:
        row.update(stop=stop.resource, required=stop.required, stage='check' if proof is not None else 'discovery')
        proof = None
    row.update(work=meter.work, peak=meter.peak, seconds=perf_counter()-tick,
               pairs=meter.counts['permitted_contact_pair'], distinct=meter.counts['distinct_pair_domains'],
               packed=meter.counts['packed_contact_domains'], merged=meter.counts['merged_contact_domains'],
               extra_factors=meter.counts['extra_exclusion_factors'], split_pairs=meter.counts['split_pair_neighborhood'], rounds=meter.counts['contact_pair_round'],
               deferred=meter.counts['deferred_contact_pair'], stalled=meter.counts['stalled_contact_cover'])
    return row,proof


def build(dest,spec):
    start = perf_counter()
    rows, proofs = {}, {}
    for group,name,source,expected,before,inherited in cases(spec):
        row,proof = trial(source,expected)
        if row.get('mode') in ('contact-neighborhood-model','contact-neighborhood-deficit'):
            separate,_ = trial(source,expected,merge=False)
            row['unmerged'] = {k:separate[k] for k in ('verdict','work','peak','packed')}
            if row['extra_factors']:
                whole,_ = trial(source,expected,factor=False)
                row['unfactored'] = {k:whole[k] for k in ('verdict','work','peak','packed','stalled')}
        if before is None:
            before,_ = old.trial(source,expected)
        if name in rows or (before['verdict'] != 'open' and before['verdict'] != row['verdict']):
            raise ValueError(f'Duplicate or lost case {name}: {row}')
        row.update(group=group, expected=expected, source=rectangles.digest(source),
                   previous={k:before[k] for k in ('verdict','work','peak')})
        if proof is not None:
            payload = dict(source=row['source'],evidence=proof)
            row['stored'] = 'parent' if inherited == payload else 'new'
            if row['stored'] == 'new':
                proofs[name] = payload
        rows[name] = row
    io.write(dest/'proofs.json',proofs)
    io.write(dest/'build.json', dict(cases=rows, seconds=perf_counter()-start, rss_bytes=io.rss(),
             new_count=len(proofs), new_bytes=(dest/'proofs.json').stat().st_size))


def supplied_chain(source,matrix):
    """Price the connector states given the generating row order, separately from discovery."""
    height = len(matrix)
    n = (height-6)//4
    local = [[0]*n for _ in range(4)]
    bridges = set()
    clauses = {tuple(sorted(raw)) for raw in source}
    for a,b in combinations(range(height),2):
        excluded = tuple(sorted((-matrix[a][0],-matrix[b][0]))) in clauses
        if b>=4*n:
            if not excluded:
                raise ValueError('Unexpected sharing outside the supplied chain')
        elif excluded:
            i,x = divmod(a,n)
            j,y = divmod(b,n)
            if i==j:
                local[i][x] |= 1 << y
                local[i][y] |= 1 << x
            else:
                bridges.add((a,b))
    if bridges!={(i*n+2,(i+1)*n+2) for i in range(3)}:
        raise ValueError('Supplied chain does not match the signed exclusions')

    @lru_cache(None)
    def optimum(graph,live):
        if not live:
            return 0
        bit = live & -live
        rest = live ^ bit
        return max(optimum(graph,rest),1+optimum(graph,rest & ~graph[bit.bit_length()-1]))

    connector = 1 << 2
    others = ((1 << n)-1) ^ connector
    states = []
    absent,present = 0,0
    for part in local:
        graph = tuple(part)
        off,on = optimum(graph,others),1+optimum(graph,others & ~graph[2])
        states.append([off,on])
        absent,present = max(absent,present)+off,absent+on
    result = dict(bridges=sorted(bridges), connector_states=states, independent=sum(max(s) for s in states),
                  coupled=max(absent,present), distinct_modules=len({tuple(part) for part in local}),
                  memo_states=optimum.cache_info().currsize)
    optimum.cache_clear()
    return result


def replay(dest,spec):
    start = perf_counter()
    rows = io.load(dest/'build.json')['cases']
    proofs = io.load(dest/'proofs.json')
    counts, checked, capacities, chains = {}, {}, {}, {}
    for group,name,source,expected,before,inherited in cases(spec):
        row = rows[name]
        counts.setdefault(group,Counter())[row['verdict']] += 1
        if before is None:
            width = max(map(len,source))
            height = sum(len(raw)==width for raw in source)
            seed = spec['seed']+1+len(capacities)//3
            matrix = old.control_matrix(height,width,seed)
            capacity = old.reference_capacity(matrix,source)
            capacities[name] = capacity
            if (capacity >= height) != (expected == 'sat'):
                raise ValueError(f'Independent capacity disagrees on {name}')
            if group=='neighborhood-chain':
                bound = supplied_chain(source,matrix)
                if width+bound['coupled']-1+4!=capacity:
                    raise ValueError('Supplied connector states disagree with signed reference')
                chains[name] = dict(source=row['source'],matrix_seed=seed,**bound)
            if name.endswith('-short'):
                short = {tuple(sorted(c)) for c in source}
            elif name.endswith('-edit'):
                repair = {tuple(sorted(c)) for c in source}
                if len(short-repair) != 1 or repair-short:
                    raise ValueError('Edit must delete one exclusion')
        if row['verdict'] == 'open':
            if 'stored' in row:
                raise ValueError('Evidence saved for open case')
            continue
        tick = perf_counter()
        payload = proofs.pop(name) if row['stored'] == 'new' else inherited
        if payload['source'] != rectangles.digest(source):
            raise ValueError('Certificate source changed')
        proof, meter = payload['evidence'], packed.Meter()
        meter.reserve(rule.evidence_words(proof))
        if rule.check(source,proof,meter) != expected or row['verdict'] != expected:
            raise ValueError('Cold replay disagreement')
        checked[name] = rectangles.ledger(meter,tick)
    if proofs:
        raise ValueError('Unused saved evidence')
    io.write(dest/'replay.json', dict(cases=checked, counts=counts, reference_capacities=capacities, supplied_chains=chains,
                                      seconds=perf_counter()-start, rss_bytes=io.rss()))


def run(dest):
    dest.mkdir()
    panel = dest/'controls.json.gz'
    panel.write_bytes(gzip.compress(io.encode(list(fresh_panel(SEED))).encode(),mtime=0))
    spec = dict(parent=io.binding(PARENT/'checkpoint.json'), generated_sources=io.binding(panel),
                sources={f:io.sha(f) for f in FILES}, seed=SEED, limits=vars(packed.Limits()),
                design='Retain 1,065 signed sources. Measure discovery, domain merging and independent replay '
                       'on 72 fresh inputs with three or four linked groups. Compare single-exclusion edits.')
    for key in ('manifest','protocol','build','proofs'):
        spec['parent_'+key] = io.binding(PARENT/(key+'.json'))
    io.write(dest/'protocol.json',spec)
    for phase in ('build','replay'):
        subprocess.run([sys.executable,'-m',__spec__.name,str(dest),phase],check=True)
    assert all(io.sha(f)==digest for f,digest in io.bound(spec['parent_manifest'])['artifacts'].items())
    io.write(dest/'checkpoint.json',dict(parent=spec['parent'], source_fingerprints=spec['sources'],
             contact_neighborhoods={s:io.binding(dest/(s+'.json')) for s in ('protocol','build','proofs','replay')}))
    io.write(dest/'manifest.json',dict(artifacts={str(p):io.sha(p) for p in sorted(dest.iterdir())}))


if __name__ == '__main__':
    dest = Path(sys.argv[1])
    if len(sys.argv)==2:
        run(dest)
    else:
        spec = io.load(dest/'protocol.json')
        assert all(io.sha(f)==digest for f,digest in spec['sources'].items())
        if sys.argv[2]=='build':
            build(dest,spec)
        elif sys.argv[2]=='replay':
            with patch.object(rule.base,'layout',side_effect=AssertionError('cold layout')), \
                 patch.object(rule,'pair_domains',side_effect=AssertionError('cold pair domains')), \
                 patch.object(rule,'consolidate',side_effect=AssertionError('cold domain packing')), \
                 patch.object(rule,'propose',side_effect=AssertionError('cold proposal')), \
                 patch.object(rule.matching,'augment',side_effect=AssertionError('cold matching')):
                replay(dest,spec)
        else:
            raise ValueError('Unknown phase')
