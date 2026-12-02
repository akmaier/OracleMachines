"""Measure four-cell correspondence independently of full-source verdicts."""
from dataclasses import replace
from pathlib import Path
from random import Random
import subprocess
import sys
from unittest.mock import patch

from . import cnf_vacancy_matching as rule
from . import measure_cnf_paired_renaming as paired

old, io, packed = paired.previous, paired.io, rule.packed
PARENT = paired.PARENT
FILES = ('experiments/cnf_vacancy_matching.py', 'experiments/measure_cnf_vacancy_matching.py',
         'solver/test_cnf_vacancy_matching.py')


def misleading_first(source, matrix, seed):
    """Make an existing cross-column exclusion the first sampled observation."""
    height, width = len(matrix), len(matrix[0])
    addr = {-v:(r,j) for r,row in enumerate(matrix) for j,v in enumerate(row)}
    for index,clause in enumerate(source):
        if len(clause)==2:
            (r,j),(s,k) = (addr[v] for v in clause)
            if r!=s and j!=k:
                break
    else:
        raise ValueError('Missing cross-column control')
    rng = Random(788431+seed)
    names = []
    for row in range(height):
        if row==r:
            columns = [j,k]+rng.sample([c for c in range(width) if c not in (j,k)],2)
        else:
            columns = rng.sample([c for c in range(width) if row!=s or c!=k],4)
        names.extend(abs(matrix[row][c]) for c in columns)
    upper = 1+max(abs(v) for row in matrix for v in row)
    fresh = rng.sample(range(upper,upper+20*width*height),len(names))
    change = {v: f if rng.getrandbits(1) else -f for v,f in zip(names,fresh)}
    raw = old.renamed(source,change)
    first = max(1,len(raw)//(4*height*width))//2
    raw[first],raw[index] = raw[index],raw[first]
    return raw,change


def controls(spec):
    recipe = io.bound(spec['protocol'])
    recipe = dict(recipe, controls=[r for r in recipe['controls'] if r['order']=='shuffled'],
                  profiles=['four-per-row'])
    archived = io.bound(spec['build'])['cases']
    cold = io.bound(spec['comparison'])['relaxed_cold']
    for name, rec, _, source, raw, matrix, change, expected in old.targets(recipe):
        before = archived[name]
        if before['source'] != old.rectangles.digest(raw) or before['expected'] != expected:
            raise ValueError(f'Archived source differs on {name}')
        successful_cold = cold.get(name, before['cold'])
        if successful_cold['verdict'] != expected:
            raise ValueError('Missing successful cold comparator')
        baseline = dict(verdict=before['verdict'], bounded_work=before['work'],
                        success_work=before.get('relaxed',before)['work'], cold_work=successful_cold['work'])
        yield name, source, raw, change, expected, baseline
        # Both selected cells and fresh signed names use a separate generator seed.
        change = old.rename_map(matrix,'four-per-row',rec['seed']+130003)
        raw = old.renamed(source,change)
        rng = Random(rec['seed']+404099)
        for clause in raw:
            rng.shuffle(clause)
        rng.shuffle(raw)
        yield name.replace('/four-per-row','/independent-four'), source, raw, change, expected, None
        if rec['topology']=='ring' and rec['kind']=='link' and rec['edit'] in ('short','repair'):
            raw,change = misleading_first(source,matrix,rec['seed'])
            yield name.replace('/four-per-row','/misleading-first'), source, raw, change, expected, None


def build(dest,spec):
    limits = packed.Limits(**spec['limits'])
    bank, acquisition = old.learn(limits)
    parent = io.bound(spec['build'])
    templates = io.bound(io.bound(spec['protocol'])['parent_templates'])
    if (acquisition!=parent['training'] or bank.words!=parent['bank_words'] or bank.proofs!=templates):
        raise ValueError('Changed bank acquisition')
    rows, patches = {}, {}
    for key, _, raw, _, expected, baseline in controls(spec):
        row = dict(source=old.rectangles.digest(raw), expected=expected, verdict='open')
        if baseline is not None:
            row['previous'] = baseline
        def attempt(cap):
            details = {}
            try:
                hit,_ = rule.probe(bank,raw,cap,stats=details)
            except packed.LimitReached as stop:
                return dict(details, verdict='open', stop=stop.resource, required=stop.required)
            if hit is None:
                return dict(details, verdict='open')
            if hit.verdict != expected:
                raise ValueError(f'Wrong verdict on {key}')
            if hit.placement is not None:
                old.parent.verify_model(raw, hit.proof['matrix'], hit.placement)
            token = old.rectangles.digest(hit.patch)
            patches[token] = hit.patch
            return dict(details, verdict=hit.verdict, patch=token)

        row.update(attempt(limits))
        if 'stop' in row:
            row['relaxed'] = attempt(replace(limits,work=4_000_000,storage=400_000))
        rows[key] = row
    if len(rows) != 2*spec['per_panel'] + spec['misleading_controls']:
        raise ValueError('Repeated or missing query')
    io.write(dest/'build.json', dict(cases=rows, bank_words=bank.words,
             acquisition=sum(r['work'] for r in acquisition.values())))
    io.write(dest/'patches.json',patches)


def replay(dest,spec):
    build = io.load(dest/'build.json')
    patches = io.load(dest/'patches.json')
    templates = io.bound(io.bound(spec['protocol'])['parent_templates'])
    limits = packed.Limits(**spec['limits'])
    used, results = set(), {}
    for key, original, raw, change, expected, _ in controls(spec):
        row = build['cases'][key]
        inverse = {abs(v): k if v>0 else -k for k,v in change.items()}
        restored = old.renamed(raw,inverse)
        if not key.endswith('/four-per-row'):
            restored = sorted(tuple(sorted(c)) for c in restored)
            original_clauses = sorted(tuple(sorted(c)) for c in original)
        else:
            original_clauses = original
        if original_clauses!=restored or row['source']!=old.rectangles.digest(raw):
            raise ValueError('Changed raw input')
        capped = row['verdict']
        if capped=='open' and 'patch' in row:
            raise ValueError('Unverified patch on open case')
        row = row.get('relaxed',row)
        if row['verdict']=='open':
            if 'patch' in row:
                raise ValueError('Unverified patch on open case')
            results[key] = dict(verdict='open')
            continue
        token = row['patch']
        used.add(token)
        payload = patches[token]
        if old.rectangles.digest(payload)!=token:
            raise ValueError('Changed patch')
        proof = rule.prior.decode(templates,payload)
        template = templates[payload['template']]['matrix']
        planted = old.renamed(template,change)
        proposed = [r.copy() for r in proof['matrix']]
        for owner,cycle in reversed(row['applied_repairs']):
            columns = proposed[owner]
            values = [columns[j] for j in cycle]
            if any(abs(template[owner][j]) not in change for j in cycle):
                raise ValueError('Repair changed a surviving literal')
            for i,j in enumerate(cycle):
                columns[j] = values[(i+1)%len(cycle)]
        proposal_correct = sum(a==b for trained,initial,target in zip(template,proposed,planted)
                               for v,a,b in zip(trained,initial,target) if abs(v) in change)
        correct = total = 0
        for trained, actual, generated in zip(template,proof['matrix'],planted):
            if sum(abs(v) in change for v in trained)!=4:
                raise ValueError('Unexpected correspondence shape')
            for v,found,truth in zip(trained,actual,generated):
                if abs(v) in change:
                    total += 1
                    correct += found==truth
                elif found!=truth:
                    raise ValueError('Surviving coordinate changed')
        if total!=len(change):
            raise ValueError('Renaming outside template')
        # Replay the decoded proof at the ordinary limits, including for a
        # correspondence originally discovered only on a relaxed retry.
        meter = packed.Meter(history=build['bank_words']+rule.prior.patch_words(payload),limits=limits)
        meter.reserve(old.parent.rule.evidence_words(proof))
        verdict,placement = old.parent.rule.classify(raw,proof,meter)
        if verdict!=expected or verdict!=row['verdict']:
            raise ValueError('Independent full-source replay disagrees')
        if placement is not None:
            old.parent.verify_model(raw,proof['matrix'],placement)
            old.parent.verify_model(original,old.renamed(proof['matrix'],inverse),placement)
        results[key] = dict(verdict=verdict,bounded_verdict=capped,changed=total,correctly_placed=correct, proposal_correct=proposal_correct,
                            work=meter.work,peak=meter.peak)
    if used!=patches.keys() or results.keys()!=build['cases'].keys():
        raise ValueError('Orphaned result or patch')
    io.write(dest/'replay.json',results)


def run(dest):
    dest.mkdir()
    spec = dict(limits=vars(packed.Limits()), per_panel=36, misleading_controls=6,
                design='All archived four-per-row shuffled queries and matched controls with new choices, signed names and clause/literal orders. On six ring link controls place a misleading original exclusion at the first sampled position. Compare decisions, hidden coordinate identities and failed work.',
                sources={f:io.sha(f) for f in FILES})
    for key in ('protocol','build','comparison','checkpoint'):
        spec[key] = io.binding(PARENT/(key+'.json'))
    spec['paired'] = io.binding(PARENT.parent/'cnf-paired-renaming'/'checkpoint.json')
    io.write(dest/'protocol.json',spec)
    for phase in ('build','replay'):
        subprocess.run([sys.executable,'-m',__spec__.name,str(dest),phase],check=True)
    io.write(dest/'checkpoint.json',dict(parent=spec['paired'],sources=spec['sources'],
             artifacts={p.name:io.sha(p) for p in sorted(dest.iterdir())}))


if __name__=='__main__':
    dest = Path(sys.argv[1])
    if len(sys.argv)==2:
        run(dest)
    else:
        spec = io.load(dest/'protocol.json')
        for record in (spec,io.bound(spec['paired']),io.bound(spec['checkpoint'])):
            if any(io.sha(f)!=h for f,h in record['sources'].items()):
                raise ValueError('Implementation changed')
        if sys.argv[2]=='build':
            build(dest,spec)
        elif sys.argv[2]=='replay':
            with patch.object(rule,'probe',side_effect=AssertionError), patch.object(old.parent.rule,'propose',side_effect=AssertionError):
                replay(dest,spec)
        else:
            raise ValueError('Unknown phase')
