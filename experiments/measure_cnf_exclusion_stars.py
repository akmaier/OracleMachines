"""Measure checked column recovery from outgoing partners in fully renamed formulas."""
from base64 import b64decode, b64encode
from collections import Counter
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from random import Random
import subprocess
import sys

from . import cnf_exclusion_stars as rule
from . import measure_cnf_degree_retrieval as previous

old, io, packed = previous.old, previous.io, rule.packed
PARENT = previous.PARENT.parent/'cnf-degree-retrieval'
FILES = ('experiments/cnf_exclusion_stars.py','experiments/measure_cnf_exclusion_stars.py',
         'solver/test_cnf_exclusion_stars.py')


def catalog(spec):
    recipe = io.bound(spec['recipe'])
    templates = io.bound(io.bound(recipe['recipe'])['parent_templates'])
    base = io.bound(spec['build'])
    index = rule.Catalog()
    acquisition = []
    for i,proof in enumerate(templates):
        donor = base['training'][str(i)]
        raw = old.parent.training_source(donor['family'],donor['seed'])
        if old.rectangles.digest(raw)!=donor['source']:
            raise ValueError('Training source changed')
        meter = packed.Meter(history=base['original_words']+index.words)
        index.learn_size(raw,proof['matrix'],meter)
        acquisition.append(dict(work=meter.work,peak=meter.peak))
    return index,acquisition


def fresh_source(raw, key, *, audit=False):
    rng = Random(int.from_bytes(sha256(('outgoing-stars:'+key).encode()).digest()[:8],'big'))
    names = sorted({abs(v) for row in raw if len(row)>2 for v in row})
    ids = rng.sample(range(2_000_000,20_000_000),len(names))
    images = {v: i if rng.getrandbits(1) else -i for v,i in zip(names,ids)}
    out = old.renamed(raw,images)
    rng.shuffle(out)
    for clause in out:
        rng.shuffle(clause)
    if audit:
        inv = {abs(v):i if v>0 else -i for i,v in images.items()}
        original = old.renamed(out,inv)
        if Counter(tuple(sorted(c)) for c in original)!=Counter(tuple(sorted(c)) for c in raw):
            raise ValueError('Fresh signed permutation changed the CNF')
    return out,images


def panels(spec, *, audit=False):
    records = io.bound(spec['build'])['cases']
    for key, rec, raw, expected, _ in previous.controls(io.bound(spec['recipe'])):
        if old.rectangles.digest(raw)!=records[key]['source'] or records[key]['expected']!=expected:
            raise ValueError('Archive differs')
        kind = 'matched' if key.endswith('/matched-count') else rec['order']
        reference=None
        if audit:
            width = 64 if rec['family']=='two-three' else 63
            original=old.parent.parent.positions.control_matrix(rec['height'],width,rec['seed'])
            reference=old.renamed(original,old.rename_map(original,'all-fresh',rec['seed']))
        yield key, kind, raw, expected, reference
        if kind!='shuffled':
            continue
        fresh,images = fresh_source(raw,key,audit=audit)
        if audit:
            reference=old.renamed(reference,images)
        yield key+'/fresh', 'fresh', fresh, expected, reference
        pivot = {-v for v in next(c for c in fresh if len(c)>2)}
        # Change only the orientation of exclusions incident to one demand.
        incoming = [c[::-1] if len(c)==2 and c[0] in pivot else c for c in fresh]
        yield key+'/incoming', 'incoming', incoming, expected, reference


def encode(raw, matrix):
    """Archive each matrix as row and cell positions in this exact raw input."""
    demands = [c for c in raw if len(c)>2]
    positions = {v:(r,j) for r,row in enumerate(demands) for j,v in enumerate(row)}
    data = bytearray()
    for row in matrix:
        data.append(positions[row[0]][0])
        data.extend(positions[v][1] for v in row)
    return b64encode(data).decode('ascii')


def decode(raw, payload):
    demands = [c for c in raw if len(c)>2]
    h,w = len(demands),len(demands[0])
    data = b64decode(payload,validate=True)
    if len(data)!=h*(w+1) or set(data[::w+1])!=set(range(h)):
        raise ValueError('Invalid archived demand order')
    result = []
    for start in range(0,len(data),w+1):
        row = demands[data[start]]
        cols = data[start+1:start+w+1]
        if set(cols)!=set(range(w)) or len(row)!=w:
            raise ValueError('Invalid archived cell order')
        result.append([row[c] for c in cols])
    return dict(format=rule.options.FORMAT,matrix=result)


def build(dest,spec):
    index, acquisition = catalog(spec)
    limits = packed.Limits(**spec['limits'])
    cases, proofs = {},{}
    for key,kind,raw,expected,_ in panels(spec):
        result,cert = rule.probe(index,raw,limits,fanout=spec['fanout'])
        result.update(panel=kind,source=old.rectangles.digest(raw),expected=expected)
        if cert:
            proof,placement = cert
            if result['verdict']!=expected:
                raise ValueError('Incorrect verdict')
            if placement is not None:
                old.parent.verify_model(raw,proof['matrix'],placement)
            payload = encode(raw,proof['matrix'])
            token = sha256(payload.encode()).hexdigest()
            proofs[token] = payload
            result.update(payload=token,matrix=old.rectangles.digest(proof),placement=placement)
        else:
            priced,_=rule.probe(index,raw,replace(limits,work=4_000_000),fanout=spec['fanout'])
            if priced['verdict'] not in ('open',expected):
                raise ValueError('Incorrect priced decision')
            result['relaxed']={k:priced[k] for k in ('verdict','work','peak','stage','stop') if k in priced}
        if kind=='shuffled':
            variants = {}
            for n in spec['alternate_fanouts']:
                run,other = rule.probe(index,raw,limits,fanout=n)
                if run['verdict'] not in ('open',expected):
                    raise ValueError('Incorrect fanout comparison')
                if other and other[1] is not None:
                    old.parent.verify_model(raw,other[0]['matrix'],other[1])
                variants[str(n)] = {k:run[k] for k in ('verdict','work','peak','stop','stage') if k in run}
            result['alternate_fanouts']=variants
        cases[key]=result
    if len(cases)!=168:
        raise ValueError('Incorrect panel size')
    io.write(dest/'build.json',dict(bank_words=index.words,acquisition=acquisition,cases=cases))
    io.write(dest/'proofs.json',proofs)


def replay(dest,spec):
    ledger,proofs = io.load(dest/'build.json'),io.load(dest/'proofs.json')
    used, cases = set(),{}
    limits = packed.Limits(**spec['limits'])
    for key,kind,raw,expected,reference in panels(spec,audit=True):
        row=ledger['cases'][key]
        if old.rectangles.digest(raw)!=row['source'] or row['expected']!=expected or row['panel']!=kind:
            raise ValueError('Query or reference changed')
        if row['verdict']=='open':
            if 'payload' in row:
                raise ValueError('Open case saved a proof')
            cases[key]=dict(verdict='open')
            continue
        token = row['payload']
        payload = proofs[token]
        if sha256(payload.encode()).hexdigest()!=token:
            raise ValueError('Proof binding changed')
        used.add(token)
        proof = decode(raw,payload)
        if old.rectangles.digest(proof)!=row['matrix']:
            raise ValueError('Decoded matrix differs')
        meter=packed.Meter(history=ledger['bank_words'],limits=limits)
        meter.reserve(rule.options.evidence_words(proof))
        verdict,placement=rule.options.classify(raw,proof,meter)
        if verdict!=expected or verdict!=row['verdict']:
            raise ValueError('Full-source replay disagrees')
        if verdict=='sat':
            for model in (placement,row['placement']):
                old.parent.verify_model(raw,proof['matrix'],model)
        matrix=proof['matrix']
        if {frozenset(r) for r in reference}!={frozenset(r) for r in matrix}:
            raise ValueError('Signed demands differ from generator')
        target_cols={frozenset(col) for col in zip(*reference)}
        exact_cols=sum(frozenset(col) in target_cols for col in zip(*matrix))
        before=[r.copy() for r in matrix]
        for r,cycle in reversed(row.get('repairs',[])):
            cells=[before[r][j] for j in cycle]
            for i,j in enumerate(cycle):
                before[r][j]=cells[(i+1)%len(cycle)]
        proposal_cols=sum(frozenset(col) in target_cols for col in zip(*before))
        cases[key]=dict(verdict=verdict,work=meter.work,peak=meter.peak,exact_columns=exact_cols,
                        proposed_exact_columns=proposal_cols,width=len(target_cols),height=len(reference))
    if used!=proofs.keys() or cases.keys()!=ledger['cases'].keys():
        raise ValueError('Unreplayed evidence')
    # This pair has identical dimensions, clause count and degree profiles. The
    # parent enumerated all placements and gives the independent reference.
    rows,left,right=previous.collision()
    bank=rule.Catalog()
    bank.learn_size(left,rows,packed.Meter())
    collisions=[]
    for raw,ref in zip((left,right),io.bound(spec['replay'])['degree_collision'],strict=True):
        run,cert=rule.probe(bank,raw,limits)
        if cert is None or old.rectangles.digest(raw)!=ref['source']:
            raise ValueError('Missing degree-collision control')
        verdict,placement=rule.options.classify(raw,cert[0],packed.Meter(limits=limits))
        if verdict!=run['verdict'] or (verdict=='sat')!=bool(ref['models']):
            raise ValueError('Degree-collision control disagrees')
        if placement is not None:
            old.parent.verify_model(raw,cert[0]['matrix'],placement)
        collisions.append(dict(run,placements=ref['models'],source=ref['source']))
    io.write(dest/'replay.json',dict(cases=cases,degree_collision=collisions))


def run(dest):
    dest.mkdir()
    spec=dict(limits=vars(packed.Limits()),fanout=4,alternate_fanouts=[2,8],
              sources={f:io.sha(f) for f in FILES})
    for key,file in (('recipe','protocol'),('build','build'),('replay','replay'),('parent','checkpoint')):
        spec[key]=io.binding(PARENT/(file+'.json'))
    io.write(dest/'protocol.json',spec)
    for phase in ('build','replay'):
        subprocess.run([sys.executable,'-m',__spec__.name,str(dest),phase],check=True)
    io.write(dest/'checkpoint.json',dict(sources=spec['sources'],parent=spec['parent'],
             artifacts={p.name:io.sha(p) for p in sorted(dest.iterdir())}))


if __name__=='__main__':
    dest=Path(sys.argv[1])
    if len(sys.argv)==2:
        run(dest)
    else:
        spec=io.load(dest/'protocol.json')
        if any(io.sha(k)!=v for k,v in spec['sources'].items()):
            raise ValueError('Experiment implementation changed')
        io.bound(spec['parent'])
        {'build':build,'replay':replay}[sys.argv[2]](dest,spec)
