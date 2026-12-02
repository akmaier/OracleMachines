"""Compare certified resource backdoors with prior decisions on the same signed sources."""
from dataclasses import replace
from itertools import combinations
from pathlib import Path
from random import Random
import subprocess
import sys
from unittest.mock import patch

from experiments import cnf_resource_backdoors as rule
from experiments import measure_cnf_sampled_permissions as parent

old = parent.parent
io,packed,rectangles = parent.io,parent.packed,parent.rectangles
PARENT = parent.PARENT.parent/'cnf-sampled-permissions'
FILES = ('experiments/cnf_palette_profiles.py','experiments/cnf_resource_backdoors.py','experiments/measure_cnf_resource_backdoors.py',
         'solver/test_cnf_resource_backdoors.py')
TWISTS = {'adjacent':{(0,1):1,(1,2):1}, 'disjoint':{(0,1):1,(2,3):1},
          'different':{(0,1):1,(2,3):2}, 'triangle':{(0,1):1,(1,2):1,(0,2):1},
          'path':{(0,1):1,(1,2):2,(2,3):1}, 'three-disjoint':{(0,1):1,(2,3):1,(4,5):1},
          'four-disjoint':{(0,1):1,(2,3):1,(4,5):1,(6,7):1}}


def recipes():
    for index,family in enumerate((*TWISTS,'ring')):
        sizes = [(7,36),(8,48),(9,56)]
        if family in ('ring','four-disjoint'):
            sizes.extend([(10,56),(10,64)])
        for n,h in sizes:
            if family=='four-disjoint' and n<8:
                continue
            for seed in range(2):
                for repair in (False,True):
                    yield dict(family=family,owners=n,height=h,seed=2026122100+100*index+2*n+seed,repair=repair)
    for index,family in enumerate(('disjoint','four-disjoint','ring')):
        for palette,height in ((4,48),(5,56)):
            for seed in range(2):
                for repair in (False,True):
                    yield dict(family=family,owners=8,height=height,palette=palette,
                               seed=2026123500+100*index+2*palette+seed,repair=repair)


def name_of(rec):
    palette = f"{rec['palette']}colors-" if 'palette' in rec else ''
    return 'cover-{family}-{owners}-{height}-{seed}-'.format(**rec)+palette+('repair' if rec['repair'] else 'short')


def geometry(rec):
    n,h = rec['owners'],rec['height']
    twists = ({(i,i+1):1 for i in range(n-1)} | {(0,n-1):1} if rec['family']=='ring'
              else TWISTS[rec['family']])
    palette = rec.get('palette',3)
    w = h-palette-(2 if rec['family']=='adjacent' else 3)
    rng = Random(rec['seed'])
    parts,holes,links = [],[],[]
    for i in range(n):
        cols = list(range(palette*i,palette*(i+1)))
        rng.shuffle(cols)
        parts.append(((2*i,2*i+1),cols))
        holes.extend((j,2*i,2*i+1) for j in cols)
    for a,b in combinations(range(n),2):
        swap = twists.get((a,b),0)
        for d in range(palette):
            e = swap-d if swap and d in (0,swap) else d
            links.append(((2*a,parts[a][1][d]),(2*b,parts[b][1][e])))
    if rec['repair']:
        links.pop()
    return w,h,holes,links,parts


def control_source(rec):
    w,h,holes,links,_ = geometry(rec)
    source = rectangles.generated(w,h,holes,rec['seed'])
    matrix = parent.positions.control_matrix(h,w,rec['seed'])
    source.extend([-matrix[a][j],-matrix[b][k]] for (a,j),(b,k) in links)
    Random(rec['seed']+2).shuffle(source)
    return source


def cases(spec):
    protocol,build,proofs = (io.bound(spec['parent_'+k]) for k in ('protocol','build','proofs'))
    for group,name,source,expected,_,ancestor,_ in parent.cases(protocol):
        before = build['cases'][name]
        if rectangles.digest(source)!=before['source']:
            raise ValueError(f'Inherited source changed: {name}')
        inherited = proofs[name] if before.get('stored')=='new' else ancestor
        yield group,name,source,expected,before,inherited if before.get('stored') else None,None
    for rec in spec['controls']:
        yield rec['family'],name_of(rec),control_source(rec),'sat' if rec['repair'] else 'unsat',None,None,rec


def trial(source,expected,limits=None):
    meter,trace = packed.Meter(limits=limits or packed.Limits()),{}
    row,proof = dict(verdict='open'),None
    try:
        mode,answer = rule.decide(source,meter,trace=trace)
        if answer.verdict not in ('open',expected):
            raise ValueError('Incorrect verdict')
        row.update(verdict=answer.verdict,mode=mode)
        proof = answer.evidence
        if proof is not None:
            row['check_work'] = meter.work-trace['discovery_work']
    except packed.LimitReached as stop:
        row.update(stop=stop.resource,required=stop.required,stage='check' if trace else 'discovery')
    row.update(trace,work=meter.work,peak=meter.peak)
    return row,proof


def build(dest,spec):
    rows,proofs = {},{}
    for group,name,source,expected,before,inherited,_ in cases(spec):
        row,proof = trial(source,expected)
        if before is None:
            before,_ = parent.trial(source,expected)
        if name in rows or (before['verdict']!='open' and row['verdict']!=before['verdict']):
            raise ValueError(f'Duplicate or lost case {name}: {row}')
        row.update(group=group,expected=expected,source=rectangles.digest(source),
                   previous={k:before[k] for k in ('verdict','work','peak')})
        if proof is not None:
            payload = dict(source=row['source'],evidence=proof)
            row['stored'] = 'parent' if inherited==payload else 'new'
            if row['stored']=='new':
                proofs[name] = payload
        if row['verdict']=='open':
            larger,_ = trial(source,expected,replace(packed.Limits(),work=4_000_000,storage=400_000))
            row['relaxed'] = {k:larger[k] for k in ('verdict','work','peak','stop') if k in larger}
        rows[name] = row
    io.write(dest/'build.json',dict(cases=rows,new_count=len(proofs)))
    io.write(dest/'proofs.json',proofs)


def cold_comparison(source,proof,expected,**options):
    meter = packed.Meter()
    meter.reserve(rule.evidence_words(proof))
    try:
        verdict,_ = rule.classify(source,proof,meter,**options)
        if verdict!=expected:
            raise ValueError('Ablation changed the decision')
    except packed.LimitReached as stop:
        verdict = 'open-'+stop.resource
    return dict(verdict=verdict,work=meter.work,rebuilds=meter.counts['rebuild_cover_layout'],built=meter.counts['build_palette_profile'])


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
            w,h,_,_,parts = geometry(rec)
            matrix = parent.positions.control_matrix(h,w,rec['seed'])
            ref = old.reference(source,matrix,parts)
            if (ref['minimum']<=ref['slack'])!=(expected=='sat') or ('placement' in ref)!=(expected=='sat'):
                raise ValueError(f'Independent enumeration disagrees on {name}')
            independent[name] = ref
            normalized = {tuple(sorted(c)) for c in source}
            if not rec['repair']:
                short = normalized
            elif not normalized<short or len(short-normalized)!=1:
                raise ValueError('Repair must delete one signed exclusion')
        if row['verdict']=='open':
            if rec is not None:
                ref['supplied_matrix'] = cold_comparison(source,dict(format=rule.FORMAT,matrix=matrix),expected)
            if 'stored' in row:
                raise ValueError('Open case retained evidence')
            continue
        payload = proofs.pop(name) if row['stored']=='new' else inherited
        if payload['source']!=row['source']:
            raise ValueError('Stale proof')
        proof = payload['evidence']
        meter,entry = packed.Meter(),{}
        meter.reserve(rule.evidence_words(proof))
        if isinstance(proof,dict) and proof.get('format')==rule.FORMAT:
            verdict,placement = rule.classify(source,proof,meter,stats=entry)
            if rec is not None and sum(entry['costs'])!=ref['minimum']:
                raise ValueError('Minimum differs from independent enumeration')
            if verdict=='sat':
                model = {abs(v):(placement[r]==j)==(v>0) for r,line in enumerate(proof['matrix']) for j,v in enumerate(line)}
                if not all(any(model.get(abs(v),False)==(v>0) for v in clause) for clause in source):
                    raise ValueError(f'Invalid signed assignment on {name}')
                entry['placement'] = placement
            if rec is not None and entry.get('covers'):
                entry['one_pivot'] = cold_comparison(source,proof,expected,max_pivots=1,profiles=False)
                if entry['matchings']>entry['layouts']:
                    entry['without_layout_reuse'] = cold_comparison(source,proof,expected,reuse=False)
            if rec is not None and entry.get('color_packings'):
                entry['without_color_packing'] = cold_comparison(source,proof,expected,profiles=False)
            if rec is not None and entry.get('palette_blocks'):
                entry['without_profiles'] = cold_comparison(source,proof,expected,profiles=False)
                entry['without_profile_reuse'] = cold_comparison(source,proof,expected,reuse=False)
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
                design='Retain all 1,621 sources. Vary permutations within one clique of private pairs, with a single signed exclusion deletion per repair.')
    for k in ('protocol','build','proofs','manifest'):
        spec['parent_'+k] = io.binding(PARENT/(k+'.json'))
    io.write(dest/'protocol.json',spec)
    for phase in ('build','replay'):
        subprocess.run([sys.executable,'-m',__spec__.name,str(dest),phase],check=True)
    if any(io.sha(f)!=v for f,v in io.bound(spec['parent_manifest'])['artifacts'].items()):
        raise ValueError('Parent artifact changed')
    io.write(dest/'checkpoint.json',dict(parent=spec['parent'],source_fingerprints=spec['sources'],
             resource_backdoors={k:io.binding(dest/(k+'.json')) for k in ('protocol','build','proofs','replay')}))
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
            with patch.object(rule.linked,'anchor_coordinates',side_effect=AssertionError), patch.object(rule,'decide',side_effect=AssertionError):
                replay(dest,spec)
        else:
            raise ValueError('Unknown phase')
