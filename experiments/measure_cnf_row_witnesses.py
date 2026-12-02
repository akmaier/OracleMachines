"""Measure donor-only row orientation and replay signed correspondences independently."""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from random import Random
import subprocess
import sys
from unittest.mock import patch

from . import cnf_row_witnesses as rule
from . import measure_cnf_anonymous_rows as archive

old, io, packed = archive.old, archive.io, archive.packed
PARENT = archive.PARENT.parent/'cnf-anonymous-rows'
FILES = ('experiments/cnf_row_witnesses.py', 'experiments/measure_cnf_row_witnesses.py',
         'solver/test_cnf_row_witnesses.py')


def controls():
    spec = io.load(PARENT/'protocol.json')
    recipe = io.bound(spec['protocol'])
    recipe = dict(recipe, profiles=['whole-row'], controls=[r for r in recipe['controls'] if r['order']=='shuffled'])
    baseline = io.load(PARENT/'build.json')['cases']
    for key, _, _, original, _, matrix, _, expected in old.targets(recipe):
        seed = int.from_bytes(sha256(key.encode()).digest()[:8], 'big')
        for symmetric, panel, delta in ((True,'symmetric-pair',1), (False,'distinguished-pair',2)):
            rng = Random(seed + delta)
            owners, _ = archive.row_pair(original, matrix, rng, symmetric=symmetric)
            raw, changes = archive.recode(original, matrix, owners, rng)
            name = key.replace('whole-row', panel)
            before = baseline[name]
            if old.rectangles.digest(raw) != before['source'] or before['verdict'] != expected:
                raise ValueError('Archived panel changed')
            yield name, original, matrix, owners, raw, changes, None, before

            # Choose a different pair on this same formula and edit an exclusion
            # touching exactly one of the pair. Both fresh panels are asymmetric
            # after editing, even if the pair could previously be exchanged.
            rng = Random(seed + delta + 1261202)
            fresh = owners
            while set(fresh) == set(owners):
                fresh, _ = archive.row_pair(original, matrix, rng, symmetric=symmetric)
            fixed = rng.choice([r for r in range(len(matrix)) if r not in fresh])
            support = {tuple(sorted(c)) for c in original if len(c)==2}
            while True:
                j, k = rng.sample(range(len(matrix[0])), 2)
                clause = [-matrix[fresh[0]][j], -matrix[fixed][k]]
                opposite = [-matrix[fresh[1]][j], -matrix[fixed][k]]
                if all(tuple(sorted(c)) not in support for c in (clause, opposite)):
                    break
            edited = original + [clause]
            raw, changes = archive.recode(edited, matrix, fresh, rng)
            panel = 'newly-distinguished' if symmetric else 'fresh-distinguished'
            yield key.replace('whole-row', panel), edited, matrix, fresh, raw, changes, clause, None


def build(dest, limits):
    base, donors = old.learn(limits)
    previous = io.bound(io.load(PARENT/'protocol.json')['build'])
    if donors != previous['training'] or base.words != previous['bank_words']:
        raise ValueError('Base acquisition changed')
    bank = rule.WitnessBank(base)
    acquisition = {}
    for key, info in donors.items():
        raw = old.parent.training_source(info['family'], info['seed'])
        if old.rectangles.digest(raw) != info['source']:
            raise ValueError('Changed training source')
        index = int(key)
        meter = bank.acquire(index, raw, limits)
        acquisition[key] = dict(work=meter.work, peak=meter.peak, entries=len(bank.tables[index]),
                                digest=old.rectangles.digest(list(bank.tables[index])))
    bank_words = bank.words
    rows, patches = {}, {}
    for name, _, _, _, raw, _, edit, before in controls():
        stats = {}
        row = dict(source=old.rectangles.digest(raw), edit=edit)
        if before is not None:
            row.update(previous_work=before['work'], previous_peak=before['peak'])
        try:
            hit, _ = rule.probe(bank, raw, limits, stats=stats)
            if hit is None:
                row['verdict'] = 'open'
            else:
                token = old.rectangles.digest(hit.patch)
                patches[token] = hit.patch
                row.update(verdict=hit.verdict, patch=token, placement=hit.placement)
        except packed.LimitReached as stop:
            row.update(verdict='open', stop=stop.resource, required=stop.required)
        rows[name] = dict(row, **stats)
    if len(rows) != 144 or bank.words != bank_words:
        raise ValueError('Panel or bank changed')
    io.write(dest/'build.json', dict(cases=rows, bank_words=bank_words, original_words=base.words,
             original_training=sum(x['work'] for x in donors.values()), acquisition=acquisition))
    io.write(dest/'patches.json', patches)


def raw_votes(training, matrix, proposed, owners, raw):
    """Use complete signed clause sets in replay, without the learned index or its scorer."""
    swap = archive.row_swap(*(matrix[i] for i in owners))
    projection = {abs(v): y if v>0 else -y for i in owners for v,y in zip(matrix[i],proposed[i],strict=True)}
    def image(clause, mapping):
        return tuple(sorted(archive.signed_image(v, mapping) for v in clause))
    pairs = []
    for c in training:
        if any(abs(x) in swap for x in c):
            d = image(c,swap)
            if d not in training:
                pairs.append((c,d))
    support = {tuple(sorted(c)) for c in raw if len(c)==2}
    return [int(image(c,projection) in support) - int(image(d,projection) in support)
            for c,d in sorted(pairs)]


def replay(dest, limits):
    ledger, patches = io.load(dest/'build.json'), io.load(dest/'patches.json')
    spec = io.load(PARENT/'protocol.json')
    templates = io.bound(io.bound(spec['protocol'])['parent_templates'])
    donors = io.bound(spec['build'])['training']
    @lru_cache(maxsize=1)
    def training_support(index):
        info = donors[str(index)]
        raw = old.parent.training_source(info['family'], info['seed'])
        return {tuple(sorted(c)) for c in raw if len(c)==2}

    results, used = {}, set()
    for name, original, matrix, generated_owners, raw, changes, edit, before in controls():
        row = ledger['cases'][name]
        if old.rectangles.digest(raw) != row['source'] or row['edit'] != edit:
            raise ValueError('Changed target')
        expected, _ = old.parent.rule.classify(original, dict(format=rule.options.FORMAT, matrix=matrix),
                                               packed.Meter(limits=limits))
        if before is not None and before['expected'] != expected:
            raise ValueError('Changed source verdict')
        rec = dict(expected=expected, generating_rows=generated_owners, changed=len(changes))
        if row['verdict'] == 'open':
            results[name] = dict(rec, verdict='open')
            continue
        token = row['patch']
        payload = patches[token]
        if old.rectangles.digest(payload) != token:
            raise ValueError('Invalid patch')
        used.add(token)
        index = payload['template']
        proof = rule.parent.prior.decode(templates, payload)
        template = templates[index]['matrix']
        meter = packed.Meter(history=ledger['bank_words']+rule.parent.prior.patch_words(payload), limits=limits)
        meter.reserve(old.parent.rule.evidence_words(proof))
        verdict, placement = old.parent.rule.classify(raw, proof, meter)
        if verdict != expected or verdict != row['verdict']:
            raise ValueError('Independent SAT decision disagrees')
        if verdict == 'sat':
            inverse = {abs(y): v if y>0 else -v for v,y in changes.items()}
            for model in (row['placement'], placement):
                old.parent.verify_model(raw, proof['matrix'], model)
                old.parent.verify_model(original, old.renamed(proof['matrix'], inverse), model)
        first, second = row['owners']
        proposed = proof['matrix'].copy()
        if row['exchanged']:
            proposed[first], proposed[second] = proposed[second], proposed[first]
        votes = raw_votes(training_support(index), template, proposed, row['owners'], raw)
        if votes[:8] != row['votes'] or (sum(votes[:8])<0) != row['exchanged']:
            raise ValueError('Raw-clause scores disagree with in-budget witness lookup')
        swap = archive.row_swap(template[first], template[second])
        alternate = {v: archive.signed_image(swap[v], changes) for v in changes}
        matches = [archive.correspondence(template, proposed, m, 2) for m in (changes, alternate)]
        exact = archive.correspondence(template, proof['matrix'], changes, 2)
        results[name] = dict(rec, verdict=verdict, direct_matches=matches, signed_matches=exact,
                             training_pairs=len(votes), full_vote=sum(votes),
                             replay_work=meter.work, replay_peak=meter.peak)
    if used != patches.keys() or results.keys() != ledger['cases'].keys():
        raise ValueError('Unreplayed evidence')
    io.write(dest/'replay.json', results)


def run(dest):
    dest.mkdir()
    io.write(dest/'protocol.json', dict(parent=io.binding(PARENT/'checkpoint.json'),
             watch=io.binding(Path('research/external-watch/2026-12-02-training-row-witnesses.json')),
             limits=vars(packed.Limits()), sources={f:io.sha(f) for f in FILES},
             policy='Signed binary exclusion presence, sorted by training literals; at most eight clause pairs. A tie keeps the proposed row order. Fresh panels insert one cross-column exclusion on one of two independently chosen rows.'))
    for phase in ('build','replay'):
        subprocess.run([sys.executable,'-m',__spec__.name,str(dest),phase],check=True)
    spec = io.load(dest/'protocol.json')
    io.write(dest/'checkpoint.json', dict(parent=spec['parent'], sources=spec['sources'],
             artifacts={p.name:io.sha(p) for p in sorted(dest.iterdir())}))


if __name__ == '__main__':
    dest = Path(sys.argv[1])
    if len(sys.argv)==2:
        run(dest)
    else:
        spec = io.load(dest/'protocol.json')
        parent = io.bound(spec['parent'])
        if any(io.sha(PARENT/k)!=v for k,v in parent['artifacts'].items()):
            raise ValueError('Parent evidence changed')
        for record in (spec, parent):
            if any(io.sha(k)!=v for k,v in record['sources'].items()):
                raise ValueError('Experiment implementation changed')
        io.bound(spec['watch'])
        limits = packed.Limits(**spec['limits'])
        if sys.argv[2]=='build':
            build(dest,limits)
        elif sys.argv[2]=='replay':
            with patch.object(rule,'probe',side_effect=AssertionError), patch.object(rule,'score',side_effect=AssertionError):
                replay(dest,limits)
        else:
            raise ValueError('Unknown phase')
