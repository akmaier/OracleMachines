"""Measure label-free donor retrieval, clause-count collisions and checked decisions."""
from collections import Counter
from dataclasses import replace
from itertools import combinations, product
from pathlib import Path
from random import Random
import subprocess
import sys

from . import cnf_degree_retrieval as rule
from . import measure_cnf_renamed_coordinates as old

io, packed = old.io, rule.packed
PARENT = old.PARENT.parent / 'cnf-renamed-coordinates'
METHODS = ('size', 'degrees', 'compact_size')
FILES = ('experiments/cnf_degree_retrieval.py', 'experiments/measure_cnf_degree_retrieval.py',
         'solver/test_cnf_degree_retrieval.py')


def controls(spec):
    recipe = dict(io.bound(spec['recipe']), profiles=['all-fresh'])
    archive = io.bound(spec['archive'])['cases']
    for key, rec, _, _, raw, _, _, expected in old.targets(recipe):
        before = archive[key]
        if old.rectangles.digest(raw) != before['source'] or expected != before['expected']:
            raise ValueError(f'Archived input differs on {key}')
        yield key, rec, raw, expected, before
        if rec['order'] == 'shuffled' and rec['family'] in ('staggered', 'two-four'):
            # Duplicate one existing binary at randomized positions to preserve the exact CNF semantics.
            rng = Random(rec['seed'] + 12345)
            edge = rng.choice([c for c in raw if len(c) == 2])
            padded = raw.copy()
            for _ in range(spec['matched_size'] - len(raw)):
                padded.insert(rng.randrange(len(padded)+1), edge)
            if len(padded) != spec['matched_size']:
                raise ValueError('Matched size below original length')
            yield key + '/matched-count', rec, padded, expected, before


def collision():
    """A degree-preserving switch in the pigeonhole CNF with five demands and four places."""
    rows = [[1+4*i+j for j in range(4)] for i in range(5)]
    edges = [[-a, -b] for column in zip(*rows) for a, b in combinations(column, 2)]
    a, b, c, d = rows[0][0], rows[1][0], rows[2][1], rows[3][1]
    switched = [e for e in edges if e not in ([-a,-b], [-c,-d])] + [[-a,-c], [-b,-d]]
    return rows, rows + edges, rows + switched


def build(dest, spec):
    limits = packed.Limits(**spec['limits'])
    base, donors = old.learn(limits)
    prior = io.bound(spec['archive'])
    if donors != prior['training'] or base.words != prior['bank_words']:
        raise ValueError('Donor bank changed')
    bank, catalog = rule.Index(base.words), rule.Index(0)
    training = {}
    for i, donor in enumerate(base.proofs):
        rec = donors[str(i)]
        src = old.parent.training_source(rec['family'], rec['seed'])
        copy = packed.Meter(history=base.words + catalog.words, limits=limits)
        catalog.learn_size(src, donor['matrix'], copy)
        meter = bank.learn(src, limits)
        p = bank.donors[i]
        if (p.height, p.width) != (len(donor['matrix']), len(donor['matrix'][0])):
            raise ValueError('Training dimensions differ')
        training[str(i)] = dict(rec, size=p.size, sparse_entries=len(p.entries),
                                degree_work=meter.work, degree_peak=meter.peak,
                                catalog_work=copy.work, catalog_peak=copy.peak)
    cases, proofs = {}, {}
    for key, rec, raw, expected, _ in controls(spec):
        row = dict(source=old.rectangles.digest(raw), size=len(raw), expected=expected)
        for method in METHODS:
            resident = catalog if method == 'compact_size' else bank
            attempt, cert = rule.probe(resident, raw, limits, degrees=method=='degrees')
            if cert is not None:
                proof, placement = cert
                if attempt['verdict'] != expected:
                    raise ValueError('Incorrect verdict')
                if placement is not None:
                    old.parent.verify_model(raw, proof['matrix'], placement)
                digest = old.rectangles.digest(proof)
                proofs[digest] = proof
                attempt.update(proof=digest, placement=placement)
            row[method] = attempt
        cases[key] = row
    if len(cases) != 96:
        raise ValueError('Incomplete target panel')
    io.write(dest/'build.json', dict(training=training, original_words=base.words,
             bank_words=bank.words, catalog_words=catalog.words, cases=cases))
    io.write(dest/'proofs.json', proofs)


def dense(source):
    """Independent, unmetered reference with a fully materialized vector of ranks."""
    rows = [c for c in source if len(c)>2]
    endpoint = Counter(x for c in source if len(c)==2 for x in c)
    ranks = zip(*(sorted(endpoint[-x] for x in row) for row in rows))
    return len(rows), len(rows[0]), [d for rank in ranks for d in sorted(rank)]


def replay(dest, spec):
    limits = packed.Limits(**spec['limits'])
    ledger, proofs = io.load(dest/'build.json'), io.load(dest/'proofs.json')
    refs, catalog = [], rule.Index(0)
    templates = io.bound(io.bound(spec['recipe'])['parent_templates'])
    for i in range(len(ledger['training'])):
        rec = ledger['training'][str(i)]
        raw = old.parent.training_source(rec['family'], rec['seed'])
        if old.rectangles.digest(raw) != rec['source']:
            raise ValueError('Unbound training source')
        refs.append((*dense(raw), len(raw), rec))
        catalog.learn_size(raw, templates[i]['matrix'], packed.Meter(history=catalog.words))
    if catalog.words != ledger['catalog_words']:
        raise ValueError('Catalog footprint changed')
    used, results = set(), {}
    for key, rec, raw, expected, before in controls(spec):
        row = ledger['cases'][key]
        if row['source'] != old.rectangles.digest(raw) or row['expected'] != expected:
            raise ValueError('Changed target')
        if key.endswith('/matched-count'):
            # Compare the entire original multiset. The only permitted new records are
            # extra occurrences of one clause already present in the archived CNF.
            original = old.parent.control_source(rec)
            matrix = old.parent.parent.positions.control_matrix(70, 63, rec['seed'])
            original = old.renamed(original, old.rename_map(matrix, 'all-fresh', rec['seed']))
            orig, now = Counter(map(tuple, original)), Counter(map(tuple, raw))
            extra = now-orig
            if orig-now or len(extra)!=1 or not extra.keys()<=orig.keys() or len(raw)!=spec['matched_size']:
                raise ValueError('Padding changed the formula')
        h, w, vector = dense(raw)
        compatible = [i for i, ref in enumerate(refs) if (h,w) == ref[:2]]
        audit = dict(family=rec['family'], seed=rec['seed'], order=rec['order'],
                     previous_cold=before['cold']['verdict'], previous_bank=before['verdict'],
                     dimension_candidates=len(compatible))
        for method in METHODS:
            attempt = row[method]
            eligible = compatible if method=='degrees' else [i for i, ref in enumerate(refs) if w==ref[1]]
            scores = {i: (sum(abs(x-y) for x,y in zip(vector,refs[i][2],strict=True))
                          if method=='degrees' else abs(len(raw)-refs[i][3])) for i in eligible}
            best = min(scores.values())
            ids = [i for i in eligible if scores[i]==best]
            if (best,ids) != (attempt['score'],attempt['nominees']):
                raise ValueError(f'Independent ranking differs on {key} {method}')
            families = sorted({refs[i][4]['family'] for i in ids})
            entry = dict(families=families, donors=len(ids), correct_family=rec['family'] in families,
                         generating_donor=any((refs[i][4]['family'],refs[i][4]['seed']) ==
                                              (rec['family'],rec['seed']) for i in ids))
            if attempt['verdict'] != 'open':
                token = attempt['proof']
                proof = proofs[token]
                if old.rectangles.digest(proof) != token:
                    raise ValueError('Archived certificate changed')
                used.add(token)
                resident = ledger['catalog_words'] if method=='compact_size' else ledger['bank_words']
                meter = packed.Meter(history=resident, limits=limits)
                meter.reserve(rule.options.evidence_words(proof))
                answer, placement = rule.options.classify(raw, proof, meter)
                if answer != expected or answer != attempt['verdict']:
                    raise ValueError('Independent full-source replay disagrees')
                if answer == 'sat':
                    for model in (placement,attempt['placement']):
                        old.parent.verify_model(raw, proof['matrix'], model)
                entry.update(checked=answer, replay_work=meter.work, replay_peak=meter.peak)
            elif 'proof' in attempt:
                raise ValueError('Open case saved a proof')
            audit[method] = entry
        bounded = row['compact_size']
        if bounded.get('stop')=='work' and bounded['stage']=='verification':
            # Price the same candidate path at the original storage ceiling.
            relaxed = replace(limits, work=spec['pricing_work'])
            priced, cert = rule.probe(catalog,raw,relaxed,degrees=False)
            if any(priced.get(field)!=bounded[field] for field in ('nominees','score','verification_start')):
                raise ValueError('Pricing followed a different discovery path')
            cost = {k:priced[k] for k in ('verdict','stage','work','peak','stop') if k in priced}
            if cert is not None:
                proof, placement = cert
                if priced['verdict']!=expected:
                    raise ValueError('Incorrect priced decision')
                meter = packed.Meter(history=catalog.words, limits=limits)
                meter.reserve(rule.options.evidence_words(proof))
                answer, check_placement = rule.options.classify(raw,proof,meter)
                if answer != expected:
                    raise ValueError('Priced matrix failed independent verification')
                if answer == 'sat':
                    for model in (placement, check_placement):
                        old.parent.verify_model(raw,proof['matrix'],model)
                cost.update(proof=old.rectangles.digest(proof), verification_work=meter.work,
                            excess_work=priced['work']-limits.work)
            audit['compact_pricing'] = cost

        # Offline ablation: forget the demand containing each degree and sort one list.
        flat = sorted(vector)
        scores = {i:sum(abs(x-y) for x,y in zip(flat,sorted(refs[i][2]),strict=True)) for i in compatible}
        best = min(scores.values())
        audit['pooled'] = dict(score=best, nominees=[i for i in compatible if scores[i]==best])
        results[key] = audit
    if used!=proofs.keys() or results.keys()!=ledger['cases'].keys():
        raise ValueError('Orphaned or missing evidence')
    rows, left, right = collision()
    check = []
    for raw in (left,right):
        # Choosing one satisfied literal per disjoint demand preserves negative exclusions.
        count = 0
        for selected in product(*rows):
            values = set(selected)
            count += all(any((x in values if x>0 else -x not in values) for x in c) for c in raw)
        check.append(dict(source=old.rectangles.digest(raw), size=len(raw),
                          placements=4**5, models=count, vector=old.rectangles.digest(dense(raw))))
    if check[0]['models'] or not check[1]['models'] or check[0]['vector']!=check[1]['vector']:
        raise ValueError('Collision controls failed')
    io.write(dest/'replay.json', dict(cases=results, degree_collision=check))


def run(dest):
    dest.mkdir()
    recipe = io.load(PARENT/'protocol.json')
    spec = dict(limits=recipe['limits'], recipe=io.binding(PARENT/'protocol.json'),
                archive=io.binding(PARENT/'build.json'), parent=io.binding(PARENT/'checkpoint.json'),
                matched_size=152300, pricing_work=4_000_000, sources={f:io.sha(f) for f in FILES})
    io.write(dest/'protocol.json',spec)
    for phase in ('build','replay'):
        subprocess.run([sys.executable,'-m',__spec__.name,str(dest),phase],check=True)
    io.write(dest/'checkpoint.json',dict(parent=spec['parent'], sources=spec['sources'],
             artifacts={p.name:io.sha(p) for p in sorted(dest.iterdir())}))


if __name__ == '__main__':
    dest = Path(sys.argv[1])
    if len(sys.argv)==2:
        run(dest)
    else:
        spec = io.load(dest/'protocol.json')
        if any(io.sha(k)!=v for k,v in spec['sources'].items()):
            raise ValueError('Experiment implementation changed')
        io.bound(spec['parent'])
        {'build':build,'replay':replay}[sys.argv[2]](dest,spec)
