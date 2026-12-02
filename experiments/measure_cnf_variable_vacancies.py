"""Measure variable-size correspondence on archived and independently recoded quarter rows."""
from dataclasses import replace
from pathlib import Path
from random import Random
import subprocess
import sys
from unittest.mock import patch

from . import cnf_variable_vacancies as rule
from . import measure_cnf_vacancy_matching as previous

old, io, packed = previous.old, previous.io, previous.packed
PARENT = previous.PARENT
FILES = ('experiments/cnf_variable_vacancies.py', 'experiments/measure_cnf_variable_vacancies.py',
         'solver/test_cnf_variable_vacancies.py')


def controls(spec):
    recipe = io.bound(spec['protocol'])
    recipe = dict(recipe, controls=[r for r in recipe['controls'] if r['order'] == 'shuffled'],
                  profiles=['quarter-per-row'])
    archived = io.bound(spec['build'])['cases']
    cold = io.bound(spec['comparison'])['relaxed_cold']
    for name, rec, _, source, raw, matrix, change, expected in old.targets(recipe):
        before = archived[name]
        if before['source'] != old.rectangles.digest(raw) or before['expected'] != expected:
            raise ValueError(f'Archived source differs on {name}')
        cold_run = cold.get(name, before['cold'])
        if cold_run['verdict'] != expected or before['relaxed']['verdict'] != expected:
            raise ValueError('Missing successful baseline')
        baseline = dict(verdict=before['verdict'], work=before['work'],
                        relaxed_work=before['relaxed']['work'], cold_work=cold_run['work'])
        yield name, source, raw, change, expected, baseline, True, True
        yield name.replace('/quarter-per-row', '/without-revisit'), source, raw, change, expected, None, False, False
        yield name.replace('/quarter-per-row', '/full-witness'), source, raw, change, expected, None, True, False
        change = old.rename_map(matrix, 'quarter-per-row', rec['seed'] + 751099)
        raw = old.renamed(source, change)
        order = Random(rec['seed'] + 812917)
        for clause in raw:
            order.shuffle(clause)
        order.shuffle(raw)
        yield name.replace('/quarter-per-row', '/independent-quarter'), source, raw, change, expected, None, True, True
        yield name.replace('/quarter-per-row', '/independent-witness'), source, raw, change, expected, None, True, False


def attempt(bank, raw, limits, expected, revisit, last_pair, patches):
    stats = {}
    try:
        hit, _ = rule.probe(bank, raw, limits, stats=stats, revisit=revisit, last_pair=last_pair)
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
    for key, _, raw, _, expected, baseline, revisit, last_pair in controls(spec):
        result = attempt(bank, raw, limits, expected, revisit, last_pair, patches)
        if 'stop' in result:
            relaxed = replace(limits, work=2*limits.work, storage=2*limits.storage)
            result['relaxed'] = attempt(bank, raw, relaxed, expected, revisit, last_pair, patches)
        if baseline:
            result['previous'] = baseline
        rows[key] = dict(result, expected=expected, source=old.rectangles.digest(raw))
    if len(rows) != spec['per_panel'] * 5:
        raise ValueError('Repeated or missing query')
    io.write(dest/'build.json', dict(cases=rows, bank_words=bank.words,
             acquisition=sum(item['work'] for item in training.values())))
    io.write(dest/'patches.json', patches)


def replay(dest, spec):
    build = io.load(dest/'build.json')
    patches = io.load(dest/'patches.json')
    templates = io.bound(io.bound(spec['protocol'])['parent_templates'])
    limits = packed.Limits(**spec['limits'])
    used, results = set(), {}
    for key, original, raw, changes, expected, _, _, _ in controls(spec):
        bounded = build['cases'][key]
        inverse = {abs(v): k if v > 0 else -k for k, v in changes.items()}
        restored = old.renamed(raw, inverse)
        if key.endswith(('/independent-quarter', '/independent-witness')):
            restored = sorted(tuple(sorted(clause)) for clause in restored)
            original_order = sorted(tuple(sorted(clause)) for clause in original)
        else:
            original_order = original
        if original_order != restored or old.rectangles.digest(raw) != bounded['source']:
            raise ValueError('Source reconstruction failed')
        if bounded['verdict'] == 'open' and 'patch' in bounded:
            raise ValueError('Open case retained a certificate')
        row = bounded.get('relaxed', bounded)
        if row['verdict'] == 'open':
            if 'patch' in row:
                raise ValueError('Open retry retained a certificate')
            results[key] = dict(verdict='open', bounded_verdict=bounded['verdict'])
            continue
        token = row['patch']
        used.add(token)
        payload = patches[token]
        if old.rectangles.digest(payload) != token:
            raise ValueError('Patch hash differs')
        proof = rule.prior.decode(templates, payload)
        template = templates[payload['template']]['matrix']
        planted = old.renamed(template, changes)
        proposed = [r.copy() for r in proof['matrix']]
        for owner, cycle in reversed(row['applied_repairs']):
            values = [proposed[owner][col] for col in cycle]
            for i, col in enumerate(cycle):
                if abs(template[owner][col]) not in changes:
                    raise ValueError('Repaired surviving cell')
                proposed[owner][col] = values[(i+1) % len(cycle)]
        correct = initial = total = 0
        for donor, found, guessed, truth in zip(template, proof['matrix'], proposed, planted):
            if sum(abs(v) in changes for v in donor) != len(donor)//4:
                raise ValueError('Wrong number of replacements per row')
            for literal, actual, guess, hidden in zip(donor, found, guessed, truth):
                if abs(literal) in changes:
                    correct += actual == hidden
                    initial += guess == hidden
                    total += 1
                elif actual != hidden:
                    raise ValueError('Changed a surviving signed literal')
        if total != len(changes) or total != sum(row['assigned_by'].values()):
            raise ValueError('Incorrect correspondence accounting')
        # The independent checker receives only the decoded matrix and raw target.
        meter = packed.Meter(history=build['bank_words']+rule.prior.patch_words(payload), limits=limits)
        meter.reserve(old.parent.rule.evidence_words(proof))
        verdict, placement = old.parent.rule.classify(raw, proof, meter)
        if verdict != expected or verdict != row['verdict']:
            raise ValueError('Independent verifier disagrees')
        if placement is not None:
            old.parent.verify_model(raw, proof['matrix'], placement)
            old.parent.verify_model(original, old.renamed(proof['matrix'], inverse), placement)
        results[key] = dict(verdict=verdict, bounded_verdict=bounded['verdict'], changed=total,
                            correctly_placed=correct, proposal_correct=initial, work=meter.work, peak=meter.peak)
    if results.keys() != build['cases'].keys() or used != patches.keys():
        raise ValueError('Orphaned result or certificate')
    io.write(dest/'replay.json', results)


def run(dest):
    dest.mkdir()
    spec = dict(limits=vars(packed.Limits()), per_panel=36,
                design='All archived shuffled quarter-per-row inputs and independent renamings/reshuffles. Compare provisional completion of the last pair with continued witness sampling on both panels. Also run the fully sampled archived panel without revisiting deferred exclusions. Cold replay checks raw clauses and all signed coordinates. Doubled-budget retries are recorded separately.',
                sources={f: io.sha(f) for f in FILES})
    for key in ('protocol', 'build', 'comparison', 'checkpoint'):
        spec[key] = io.binding(PARENT/(key+'.json'))
    spec['four_cell'] = io.binding(PARENT.parent/'cnf-vacancy-matching'/'checkpoint.json')
    io.write(dest/'protocol.json', spec)
    for phase in ('build', 'replay'):
        subprocess.run([sys.executable, '-m', __spec__.name, str(dest), phase], check=True)
    io.write(dest/'checkpoint.json', dict(parent=spec['four_cell'], sources=spec['sources'],
             artifacts={p.name: io.sha(p) for p in sorted(dest.iterdir())}))


if __name__ == '__main__':
    dest = Path(sys.argv[1])
    if len(sys.argv) == 2:
        run(dest)
    else:
        spec = io.load(dest/'protocol.json')
        for record in (spec, io.bound(spec['four_cell']), io.bound(spec['checkpoint'])):
            if any(io.sha(f) != h for f, h in record['sources'].items()):
                raise ValueError('Experiment implementation changed')
        if sys.argv[2] == 'build':
            build(dest, spec)
        elif sys.argv[2] == 'replay':
            with patch.object(rule, 'probe', side_effect=AssertionError), patch.object(old.parent.rule, 'propose', side_effect=AssertionError):
                replay(dest, spec)
        else:
            raise ValueError('Unknown phase')
