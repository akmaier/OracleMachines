"""Measure whole-row recovery and distinguish historical labels from row symmetry."""
from collections import Counter
from dataclasses import replace
from hashlib import sha256
from itertools import combinations
from pathlib import Path
from random import Random
import subprocess
import sys
from unittest.mock import patch

from . import cnf_anonymous_rows as rule
from . import measure_cnf_variable_vacancies as quarter

old, io, packed = quarter.old, quarter.io, quarter.packed
PARENT = quarter.PARENT
FILES = ('experiments/cnf_anonymous_rows.py', 'experiments/measure_cnf_anonymous_rows.py',
         'solver/test_cnf_anonymous_rows.py')


def signed_image(literal, changes):
    image = changes.get(abs(literal), abs(literal))
    return image if literal > 0 else -image


def row_swap(first, second):
    swap = {}
    for a, b in zip(first, second):
        swap[abs(a)] = b if a > 0 else -b
        swap[abs(b)] = a if b > 0 else -a
    return swap


def row_pair(source, matrix, rng, *, symmetric):
    """Test the requested row-pair symmetry against signed clause multiplicities."""
    owner = {abs(v): r for r, row in enumerate(matrix) for v in row}
    incident = [set() for _ in matrix]
    for index, clause in enumerate(source):
        for r in {owner[abs(v)] for v in clause}:
            incident[r].add(index)
    order = list(range(len(matrix)))
    rng.shuffle(order)
    for r, s in combinations(order, 2):
        if symmetric and len(incident[r]) != len(incident[s]):
            continue
        swap = row_swap(matrix[r], matrix[s])
        touched = [source[i] for i in incident[r] | incident[s]]
        before = Counter(tuple(sorted(c)) for c in touched)
        after = Counter(tuple(sorted(signed_image(v, swap) for v in c)) for c in touched)
        if (before == after) == symmetric:
            return [r, s], swap
    raise ValueError(f'No eligible pair with symmetry={symmetric}')


def recode(source, matrix, owners, rng):
    chosen = [abs(v) for owner in owners for v in matrix[owner]]
    start = max(abs(v) for row in matrix for v in row) + 1
    fresh = rng.sample(range(start, start + 20*len(matrix)*len(matrix[0])), len(chosen))
    changes = {v: label if rng.getrandbits(1) else -label for v, label in zip(chosen, fresh)}
    raw = old.renamed(source, changes)
    for clause in raw:
        rng.shuffle(clause)
    rng.shuffle(raw)
    return raw, changes


def controls(spec):
    recipe = io.bound(spec['protocol'])
    recipe = dict(recipe, controls=[r for r in recipe['controls'] if r['order'] == 'shuffled'],
                  profiles=['whole-row'])
    archived = io.bound(spec['build'])['cases']
    cold = io.bound(spec['comparison'])['relaxed_cold']
    for key, _, _, original, raw, matrix, changes, expected in old.targets(recipe):
        before = archived[key]
        standalone = cold.get(key, before['cold'])
        if (before['source'] != old.rectangles.digest(raw) or before['expected'] != expected
                or before['relaxed']['verdict'] != expected or standalone['verdict'] != expected):
            raise ValueError('Archived whole-row source or baseline changed')
        baseline = dict(verdict=before['verdict'], work=before['work'],
                        relaxed_work=before['relaxed']['work'], cold_work=standalone['work'])
        yield key, original, raw, changes, None, [0], expected, baseline
        # The independent controls vary by complete case, even among related edits.
        seed = int.from_bytes(sha256(key.encode()).digest()[:8], 'big')
        rng = Random(seed)
        owners = [rng.randrange(1, len(matrix))]
        raw, changes = recode(original, matrix, owners, rng)
        yield key.replace('/whole-row', '/independent-row'), original, raw, changes, None, owners, expected, None
        rng = Random(seed + 1)
        owners, swap = row_pair(original, matrix, rng, symmetric=True)
        raw, changes = recode(original, matrix, owners, rng)
        alternate = {v: signed_image(swap[v], changes) for v in changes}
        yield key.replace('/whole-row', '/symmetric-pair'), original, raw, changes, alternate, owners, expected, None
        rng = Random(seed + 2)
        owners, _ = row_pair(original, matrix, rng, symmetric=False)
        raw, changes = recode(original, matrix, owners, rng)
        yield key.replace('/whole-row', '/distinguished-pair'), original, raw, changes, None, owners, expected, None


def attempt(bank, raw, limits, expected, patches):
    stats = {}
    try:
        hit, _ = rule.probe(bank, raw, limits, stats=stats)
    except packed.LimitReached as stop:
        return dict(stats, verdict='open', stop=stop.resource, required=stop.required)
    if hit is None:
        return dict(stats, verdict='open')
    if hit.verdict != expected:
        raise ValueError('Incorrect verdict')
    if hit.placement is not None:
        old.parent.verify_model(raw, hit.proof['matrix'], hit.placement)
    token = old.rectangles.digest(hit.patch)
    patches[token] = hit.patch
    return dict(stats, verdict=hit.verdict, patch=token)


def build(dest, spec):
    limits = packed.Limits(**spec['limits'])
    bank, training = old.learn(limits)
    prior = io.bound(spec['build'])
    if (training != prior['training'] or bank.words != prior['bank_words']
            or bank.proofs != io.bound(io.bound(spec['protocol'])['parent_templates'])):
        raise ValueError('Template bank changed')
    rows, patches = {}, {}
    for key, _, raw, _, _, _, expected, baseline in controls(spec):
        result = attempt(bank, raw, limits, expected, patches)
        if 'stop' in result:
            relaxed = replace(limits, work=2*limits.work, storage=2*limits.storage)
            result['relaxed'] = attempt(bank, raw, relaxed, expected, patches)
        if baseline:
            result['previous'] = baseline
        rows[key] = dict(result, expected=expected, source=old.rectangles.digest(raw))
    if len(rows) != spec['per_panel'] * 4:
        raise ValueError('Repeated or missing query')
    io.write(dest/'build.json', dict(cases=rows, bank_words=bank.words,
             acquisition=sum(item['work'] for item in training.values())))
    io.write(dest/'patches.json', patches)


def clause_multiset(source):
    return Counter(tuple(sorted(clause)) for clause in source)


def resolve_reference_rows(signature, raw, template, matrix):
    """Compare the two recovered orders with one multiplicity from the original CNF.

    This diagnostic receives the pre-renaming source only in independent replay.
    The choice of witness uses no target labels or generating map.
    """
    moved = [(donor, found) for donor, found in zip(template, matrix, strict=True) if donor != found]
    if len(moved) != 2:
        raise ValueError('Expected two changed template rows')
    flip = row_swap(moved[0][0], moved[1][0])
    direct = {abs(v): y if v > 0 else -y for donor, found in moved
              for v, y in zip(donor, found, strict=True)}
    flipped = {v: signed_image(flip[v], direct) for v in direct}
    for clause, copies in signature.items():
        if not any(abs(v) in flip for v in clause):
            continue
        opposite = tuple(sorted(signed_image(v, flip) for v in clause))
        if signature[opposite] != copies:
            images = [tuple(sorted(signed_image(v, trial) for v in clause)) for trial in (direct, flipped)]
            # Count both images during one complete raw-source scan. Retain
            # multiplicities, including the case where both images are present.
            observed = [0, 0]
            for record in raw:
                if len(record) == len(clause):
                    key = tuple(sorted(record))
                    observed[0] += key == images[0]
                    observed[1] += key == images[1]
            candidates = [i for i in range(2) if observed[i] == copies and observed[1-i] == signature[opposite]]
            orientation = candidates[0] if len(candidates) == 1 else None
            chosen = (direct, flipped)[orientation] if orientation is not None else None
            return chosen, dict(clause=list(clause), opposite=list(opposite), copies=copies,
                                opposite_copies=signature[opposite], target_counts=observed, orientation=orientation)
    # Checking every affected source clause suffices since the swap is an involution.
    return None, None


def correspondence(template, matrix, changes, count):
    correct = total = anonymous = 0
    for donor, found in zip(template, matrix, strict=True):
        changed = sum(abs(v) in changes for v in donor)
        if changed:
            if changed != len(donor):
                raise ValueError('Only part of a demand was renamed')
            anonymous += 1
        for literal, actual in zip(donor, found, strict=True):
            if abs(literal) in changes:
                total += 1
                correct += actual == signed_image(literal, changes)
            elif actual != literal:
                raise ValueError('Changed a surviving coordinate')
    if total != len(changes) or anonymous != count:
        raise ValueError('Wrong number of changed variables or rows')
    return correct


def replay(dest, spec):
    ledger, patches = io.load(dest/'build.json'), io.load(dest/'patches.json')
    templates = io.bound(io.bound(spec['protocol'])['parent_templates'])
    limits = packed.Limits(**spec['limits'])
    used, results = set(), {}
    for key, original, raw, changes, alternate, owners, expected, _ in controls(spec):
        bounded = ledger['cases'][key]
        if old.rectangles.digest(raw) != bounded['source']:
            raise ValueError('Changed raw input')
        inverses = []
        signature = clause_multiset(original)
        for mapping in (changes, alternate) if alternate else (changes,):
            inverse = {abs(v): k if v > 0 else -k for k, v in mapping.items()}
            if len(inverse) != len(mapping) or clause_multiset(old.renamed(raw, inverse)) != signature:
                raise ValueError('Inverse map fails on original clause multiplicities')
            inverses.append(inverse)
        if alternate and (alternate.keys() != changes.keys() or any(alternate[v] == y for v, y in changes.items())):
            raise ValueError('The two maps must differ on every renamed name')
        record = dict(bounded_verdict=bounded['verdict'], renamed_source_rows=owners, changed=len(changes),
                      generating_maps=[old.rectangles.digest(sorted(m.items())) for m in
                                       ((changes, alternate) if alternate else (changes,))])
        row = bounded.get('relaxed', bounded)
        for run in (bounded, row):
            if run['verdict'] == 'open' and 'patch' in run:
                raise ValueError('Open case retained a certificate')
        if row['verdict'] == 'open':
            results[key] = dict(record, verdict='open')
            continue
        token = row['patch']
        used.add(token)
        payload = patches[token]
        if old.rectangles.digest(payload) != token:
            raise ValueError('Invalid patch hash')
        proof = rule.prior.decode(templates, payload)
        template = templates[payload['template']]['matrix']
        proposed = [r.copy() for r in proof['matrix']]
        for owner, cycle in reversed(row['applied_repairs']):
            if any(abs(template[owner][j]) not in changes for j in cycle):
                raise ValueError('Correction touches a surviving name')
            values = [proposed[owner][j] for j in cycle]
            for i, j in enumerate(cycle):
                proposed[owner][j] = values[(i+1) % len(cycle)]
        maps = (changes, alternate) if alternate else (changes,)
        initial = [correspondence(template, proposed, m, len(owners)) for m in maps]
        correct = [correspondence(template, proof['matrix'], m, len(owners)) for m in maps]
        if row['anonymous_rows'] != len(owners) or sum(row['assigned_by'].values()) != len(changes):
            raise ValueError('Incorrect solver accounting')
        if len(owners) == 2:
            chosen, witness = resolve_reference_rows(signature, raw, template, proof['matrix'])
            record['reference_witness'] = witness
            if (witness is None) != (alternate is not None):
                raise ValueError('Learned row swap disagrees with source symmetry')
            if chosen is not None:
                record['oriented_matches'] = sum(chosen.get(v) == y for v, y in changes.items())
                record['oriented_source_equal'] = clause_multiset(old.renamed(original, chosen)) == clause_multiset(raw)
        meter = packed.Meter(history=ledger['bank_words']+rule.prior.patch_words(payload), limits=limits)
        meter.reserve(old.parent.rule.evidence_words(proof))
        verdict, placement = old.parent.rule.classify(raw, proof, meter)
        if verdict != expected or verdict != row['verdict']:
            raise ValueError('Independent full-source verifier disagrees')
        if placement is not None:
            old.parent.verify_model(raw, proof['matrix'], placement)
            for inverse in inverses:
                old.parent.verify_model(original, old.renamed(proof['matrix'], inverse), placement)
        results[key] = dict(record, verdict=verdict, proposal_matches=initial, signed_matches=correct,
                            work=meter.work, peak=meter.peak)
    if results.keys() != ledger['cases'].keys() or used != patches.keys():
        raise ValueError('Orphaned result or certificate')
    io.write(dest/'replay.json', results)


def run(dest):
    dest.mkdir()
    spec = dict(limits=vars(packed.Limits()), per_panel=36,
                design='All archived shuffled whole-row inputs. Independently rename a different row per case and reorder clauses/literals. Rename two rows with a checked signed transposition and audit two generating maps on one identical input. Contrast pairs with a distinguishing old-source clause multiplicity; only replay sees this source.',
                sources={f: io.sha(f) for f in FILES})
    for key in ('protocol', 'build', 'comparison', 'checkpoint'):
        spec[key] = io.binding(PARENT/(key+'.json'))
    spec['quarter_row'] = io.binding(PARENT.parent/'cnf-variable-vacancies'/'checkpoint.json')
    io.write(dest/'protocol.json', spec)
    for phase in ('build', 'replay'):
        subprocess.run([sys.executable, '-m', __spec__.name, str(dest), phase], check=True)
    io.write(dest/'checkpoint.json', dict(parent=spec['quarter_row'], sources=spec['sources'],
             artifacts={p.name: io.sha(p) for p in sorted(dest.iterdir())}))


if __name__ == '__main__':
    dest = Path(sys.argv[1])
    if len(sys.argv) == 2:
        run(dest)
    else:
        spec = io.load(dest/'protocol.json')
        for record in (spec, io.bound(spec['quarter_row']), io.bound(spec['checkpoint'])):
            if any(io.sha(f) != h for f, h in record['sources'].items()):
                raise ValueError('Experiment implementation changed')
        if sys.argv[2] == 'build':
            build(dest, spec)
        elif sys.argv[2] == 'replay':
            with patch.object(rule, 'probe', side_effect=AssertionError), patch.object(old.parent.rule, 'propose', side_effect=AssertionError):
                replay(dest, spec)
        else:
            raise ValueError('Unknown phase')
