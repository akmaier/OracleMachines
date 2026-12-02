"""Reproduce the shuffled two-replacement benchmark and audit the recovered bijections."""
from pathlib import Path
from random import Random
import subprocess
import sys
from unittest.mock import patch

from . import cnf_paired_renaming as rule
from . import measure_cnf_renamed_coordinates as previous

io, packed = previous.io, previous.packed
PARENT = previous.PARENT.parent / 'cnf-renamed-coordinates'
FILES = ('experiments/cnf_paired_renaming.py', 'experiments/measure_cnf_paired_renaming.py',
         'solver/test_cnf_paired_renaming.py')


def random_control(original, matrix, seed):
    chooser = Random(880801 + seed)
    changed = [abs(v) for row in matrix for v in chooser.sample(row, 2)]
    upper = 1 + max(abs(v) for row in matrix for v in row)
    fresh = chooser.sample(range(upper, upper + 20*len(matrix)*len(matrix[0])), len(changed))
    mapping = {v: y if chooser.getrandbits(1) else -y for v, y in zip(changed, fresh)}
    raw = previous.renamed(original, mapping)
    order = Random(990971 + seed)
    for clause in raw:
        order.shuffle(clause)
    order.shuffle(raw)
    return raw, mapping


def targets(spec):
    parent = io.bound(spec['protocol'])
    parent = dict(parent, controls=[r for r in parent['controls'] if r['order']=='shuffled'],
                  profiles=['two-per-row'])
    archived = io.bound(spec['build'])['cases']
    for name, rec, _, original, raw, matrix, mapping, expected in previous.targets(parent):
        old = archived[name]
        if old['source'] != previous.rectangles.digest(raw) or old['expected'] != expected:
            raise ValueError(f'Archived input mismatch on {name}')
        yield name, original, raw, mapping, expected, old
        raw, mapping = random_control(original, matrix, rec['seed'])
        yield name.replace('/two-per-row', '/random-two-reshuffled'), original, raw, mapping, expected, None


def build(dest, spec):
    limits = packed.Limits(**spec['limits'])
    bank, acquisition = previous.learn(limits)
    parent = io.bound(spec['protocol'])
    old = io.bound(spec['build'])
    if (bank.proofs != io.bound(parent['parent_templates']) or acquisition != old['training']
            or bank.words != old['bank_words']):
        raise ValueError('Template bank changed')
    rows, patches = {}, {}
    for key, _, raw, _, expected, before in targets(spec):
        stats = {}
        row = dict(expected=expected, source=previous.rectangles.digest(raw), verdict='open')
        if before is not None:
            row.update(previous_verdict=before['verdict'], previous_success_work=before.get('relaxed',before)['work'])
        try:
            hit, meter = rule.probe(bank, raw, limits, stats=stats)
            row.update(work=meter.work, peak=meter.peak, **stats)
        except packed.LimitReached as stop:
            row.update(stop=stop.resource, required=stop.required, **stats)
        else:
            if hit is not None:
                if hit.verdict != expected:
                    raise ValueError(f'Incorrect verdict on {key}')
                if hit.placement is not None:
                    previous.parent.verify_model(raw, hit.proof['matrix'], hit.placement)
                token = previous.rectangles.digest(hit.patch)
                patches[token] = hit.patch
                row.update(verdict=hit.verdict, patch=token)
        rows[key] = row
    if len(rows) != spec['targets_per_panel']*2:
        raise ValueError('Duplicate or missing control')
    io.write(dest/'build.json', dict(cases=rows, bank_words=bank.words,
             acquisition=sum(row['work'] for row in acquisition.values())))
    io.write(dest/'patches.json', patches)


def replay(dest, spec):
    ledger = io.load(dest/'build.json')
    patches = io.load(dest/'patches.json')
    prior_spec = io.bound(spec['protocol'])
    templates = io.bound(prior_spec['parent_templates'])
    limits = packed.Limits(**spec['limits'])
    rows, used = {}, set()
    for key, original, raw, mapping, expected, _ in targets(spec):
        recorded = ledger['cases'][key]
        inverse = {abs(v): k if v > 0 else -k for k, v in mapping.items()}
        # Random controls also changed clause and literal order.
        recovered = previous.renamed(raw, inverse)
        if key.endswith('/random-two-reshuffled'):
            recovered = sorted(tuple(sorted(c)) for c in recovered)
            original_clauses = sorted(tuple(sorted(c)) for c in original)
        else:
            original_clauses = original
        if recovered != original_clauses or previous.rectangles.digest(raw) != recorded['source']:
            raise ValueError(f'Failed source reconstruction on {key}')
        if recorded['verdict']=='open':
            if 'patch' in recorded:
                raise ValueError('Open case retained a patch')
            rows[key] = dict(verdict='open')
            continue
        token = recorded['patch']
        used.add(token)
        payload = patches[token]
        if previous.rectangles.digest(payload) != token:
            raise ValueError('Patch hash differs')
        proof = rule.prior.decode(templates, payload)
        template = templates[payload['template']]['matrix']
        planted = previous.renamed(template, mapping)
        changed = [(r,j) for r,row in enumerate(template) for j,v in enumerate(row) if abs(v) in mapping]
        if (len(mapping)!=2*len(template) or len(changed)!=len(mapping)
                or any(sum(abs(v) in mapping for v in row)!=2 for row in template)):
            raise ValueError('Invalid two-cell control')
        matches = sum(planted[r][j]==proof['matrix'][r][j] for r,j in changed)
        if any(a!=b for row,ref,original_row in zip(proof['matrix'],planted,template)
               for a,b,v in zip(row,ref,original_row) if abs(v) not in mapping):
            raise ValueError('A surviving name changed')
        # Independent verifier reads all raw clauses and receives only the decoded proof.
        meter = packed.Meter(history=ledger['bank_words']+rule.prior.patch_words(payload), limits=limits)
        meter.reserve(previous.parent.rule.evidence_words(proof))
        verdict, placement = previous.parent.rule.classify(raw, proof, meter)
        if verdict != expected or verdict != recorded['verdict']:
            raise ValueError(f'Independent verdict differs on {key}')
        if placement is not None:
            previous.parent.verify_model(raw, proof['matrix'], placement)
            previous.parent.verify_model(original, previous.renamed(proof['matrix'], inverse), placement)
        rows[key] = dict(verdict=verdict, changed=len(changed), correctly_placed=matches,
                         check_work=meter.work, check_peak=meter.peak)
    if rows.keys()!=ledger['cases'].keys() or used!=patches.keys():
        raise ValueError('Unreferenced result or certificate')
    io.write(dest/'replay.json', rows)


def run(dest):
    dest.mkdir()
    spec = dict(limits=vars(packed.Limits()), targets_per_panel=36,
                design='All archived shuffled two-per-row targets. Matched stress control with a new random pair in each demand, fresh signed IDs, and independent clause and literal permutations.',
                sources={f:io.sha(f) for f in FILES})
    for key in ('checkpoint','protocol','build'):
        spec[key] = io.binding(PARENT/(key+'.json'))
    io.write(dest/'protocol.json', spec)
    for phase in ('build','replay'):
        subprocess.run([sys.executable,'-m',__spec__.name,str(dest),phase],check=True)
    io.write(dest/'checkpoint.json', dict(parent=spec['checkpoint'], sources=spec['sources'],
             artifacts={p.name:io.sha(p) for p in sorted(dest.iterdir())}))


if __name__=='__main__':
    dest = Path(sys.argv[1])
    if len(sys.argv)==2:
        run(dest)
    else:
        spec = io.load(dest/'protocol.json')
        ancestor = io.bound(spec['checkpoint'])
        if any(io.sha(f)!=h for s in (ancestor['sources'], spec['sources']) for f,h in s.items()):
            raise ValueError('Experiment implementation changed')
        if sys.argv[2]=='build':
            build(dest, spec)
        elif sys.argv[2]=='replay':
            with patch.object(rule, 'probe', side_effect=AssertionError), patch.object(previous.parent.rule, 'propose', side_effect=AssertionError):
                replay(dest, spec)
        else:
            raise ValueError('Unknown phase')
