"""Measure anchored row sharing on archived formulas, held-out edits and resource boundaries."""
from collections import Counter
from hashlib import sha256
from itertools import combinations
from pathlib import Path
from random import Random
import subprocess
import sys

from . import cnf_anchored_sharing as rule
from . import measure_cnf_weighted_sharing as previous

stars = previous.previous
packed, io = rule.packed, previous.io
PARENT = Path('experiments/results/cnf-weighted-sharing')
FILES = ('experiments/cnf_anchored_sharing.py', 'experiments/measure_cnf_anchored_sharing.py',
         'solver/test_cnf_anchored_sharing.py')
SAVINGS = {'proper-triple': 5, 'proper-pair': 4, 'cross': 6, 'seven': 6, 'singleton': 3}


def variants(motif, h, w, seed):
    links = []
    if motif == 'edge-cap':
        groups = [(j, range(4)) for j in range(21)] + [(j, (0, 1)) for j in (21, 22, 23)]
        edits = {'remove-pair': ((23, 0), (23, 1))}
    else:
        edits = {'break': ((0, 0), (0, 1))}
        if motif == 'proper-triple':
            groups = [(0, range(4)), (1, range(3, 7))]
        elif motif == 'proper-pair':
            groups = [(0, range(4)), (1, range(2, 6))]
            links = [((0, 2), (1, 3)), ((0, 3), (1, 2))]
        elif motif == 'cross':
            groups = [(0, range(4)), (1, range(4, 8))]
            edits = {'critical': ((0, 0), (1, 4)), 'neutral': ((0, 0), (1, 8))}
        elif motif == 'seven':
            groups = [(0, range(7))]
        elif motif == 'singleton':
            groups = [(0, range(4))]
            links = [((j, h-1), (1 + j % (w-1), 0)) for j in range(1, w-1)]
            edits = {'last-link': ((w-1, h-1), (1, 0))}
        else:
            raise ValueError('Unknown motif')
        pad_start = len(groups)
        for k in range(h - w - SAVINGS[motif]):
            groups.append((pad_start + k, (10 + 2*k, 11 + 2*k)))

    allowed = {(j, a, b) for j, rows in groups for a, b in combinations(rows, 2)}
    rng = Random(seed)
    names = rng.sample(range(3_000_000, 30_000_000), h * w)
    labels = [v if rng.getrandbits(1) else -v for v in names]
    matrix = [labels[i:i+w] for i in range(0, len(labels), w)]
    raw = [r.copy() for r in matrix]
    for j in range(w):
        raw.extend([[-matrix[a][j], -matrix[b][j]] for a, b in combinations(range(h), 2)
                    if (j, a, b) not in allowed])
    for (j, a), (k, b) in links:
        raw.append([-matrix[a][j], -matrix[b][k]])
    for clause in raw:
        rng.shuffle(clause)
    rng.shuffle(raw)
    yield 'base', raw, matrix
    for name, ((j, a), (k, b)) in edits.items():
        clause = [-matrix[a][j], -matrix[b][k]]
        rng.shuffle(clause)
        pos = rng.randrange(len(raw) + 1)
        yield name, raw[:pos] + [clause] + raw[pos:], matrix


def panel(spec, small=False):
    for i, motif in enumerate(list(SAVINGS) + ([] if small else ['edge-cap'])):
        for w in ([3] if small else spec['widths']):
            h = w + SAVINGS[motif] if small else 70
            for s in range(1 if small else spec['seeds']):
                seed = spec['seed'] + 1000*i + 10*w + s
                for edit, raw, matrix in variants(motif, h, w, seed):
                    yield f'{motif}/{h}x{w}/{s}/{edit}', raw, matrix


def queries(spec):
    recipe = io.bound(spec['recipe'])
    archive = io.bound(spec['build'])['cases']
    seen = set()
    for key, raw, matrix in previous.panel(recipe):
        seen.add(key)
        before = archive[key]
        if before['source'] != stars.old.rectangles.digest(raw):
            raise ValueError('Archived formula changed')
        yield 'archive/' + key, raw, matrix, before
    if seen != archive.keys():
        raise ValueError('Incomplete weighted sharing archive')
    for key, raw, matrix in panel(spec):
        yield key, raw, matrix, None


def build(dest, spec):
    recipe = io.bound(spec['recipe'])
    catalog, _ = stars.catalog(io.bound(recipe['recipe']))
    limits = packed.Limits(**spec['limits'])
    cases, proofs = {}, {}
    for key, raw, _, before in queries(spec):
        if before is None:
            before, _ = previous.rule.probe(catalog, raw, limits)
        run, cert = rule.probe(catalog, raw, limits)
        run.update(source=stars.old.rectangles.digest(raw), baseline=before['verdict'],
                   baseline_work=before['work'])
        if cert:
            proof, placement = cert
            if placement is not None:
                stars.old.parent.verify_model(raw, proof['matrix'], placement)
            payload = stars.encode(raw, proof['matrix'])
            token = sha256(payload.encode()).hexdigest()
            proofs[token] = payload
            run.update(payload=token, placement=placement)
        if before['verdict'] not in ('open', run['verdict']):
            raise ValueError('Lost an earlier decision')
        cases[key] = run

    controls = {}
    archived = io.bound(recipe['controls'])['cases']
    payloads = io.bound(recipe['control_proofs'])
    for key, kind, raw, expected, _ in stars.panels(io.bound(recipe['recipe'])):
        last = archived[key]
        run, cert = rule.probe(catalog, raw, limits)
        if (cert is None or run['verdict'] != expected or expected != last['verdict']
                or stars.old.rectangles.digest(raw) != last['source']):
            raise ValueError('Triangle-free control differs')
        proof, placement = cert
        if stars.encode(raw, proof['matrix']) != payloads[last['payload']]:
            raise ValueError('Different archived coordinates')
        if placement is not None:
            stars.old.parent.verify_model(raw, proof['matrix'], placement)
        controls[key] = dict(panel=kind, verdict=expected, work=run['work'], peak=run['peak'])
    if controls.keys() != archived.keys():
        raise ValueError('Incomplete triangle-free replay')
    io.write(dest/'build.json', dict(bank_words=catalog.words, cases=cases, controls=controls))
    io.write(dest/'proofs.json', proofs)


def expansion_size(raw, matrix):
    """Count all permitted non-singleton groups, weighted by their saving in columns."""
    blocked = {frozenset((-c[0], -c[1])) for c in raw if len(c) == 2}
    counts = Counter()
    for col in zip(*matrix):
        pairs = {frozenset(pair) for pair in combinations(col, 2) if frozenset(pair) not in blocked}
        cells = sorted(set().union(*pairs))
        counts[2] += len(pairs)
        for size in range(3, len(cells) + 1):
            counts[size] += sum(all(frozenset(p) in pairs for p in combinations(group, 2))
                                for group in combinations(cells, size))
    return counts[2], sum((s-1)*n for s,n in counts.items())


def singleton_witness(raw, matrix):
    h, w = len(matrix), len(matrix[0])
    fixed = {r: 0 for r in range(4)}
    for k in range(h-w-3):
        fixed[10 + 2*k] = fixed[11 + 2*k] = 1 + k
    occupied = set(fixed.values())
    spare = iter(j for j in range(w) if j not in occupied)
    placement = [fixed[r] if r in fixed else next(spare) for r in range(h)]
    stars.old.parent.verify_model(raw, matrix, placement)
    return placement


def replay(dest, spec):
    ledger, proofs = io.load(dest/'build.json'), io.load(dest/'proofs.json')
    used, cases, small = set(), {}, {}
    for key, raw, reference, _ in queries(spec):
        row = ledger['cases'][key]
        if row['source'] != stars.old.rectangles.digest(raw):
            raise ValueError('Query changed')
        optimum = previous.source_bound(raw, reference)
        vertices, expanded = expansion_size(raw, reference)
        result = dict(reference_maximum=optimum, pair_vertices=vertices, expanded_vertices=expanded)
        if optimum < len(reference) - len(reference[0]):
            result['reference_verdict'] = 'unsat'
        if vertices < row.get('minimum_vertices', 0):
            raise ValueError('Incorrect vertex-limit stop')
        if 'vertices' in row and row['vertices'] != vertices:
            raise ValueError('Wrong number of permitted pairs')
        if 'maximum' in row and row['maximum'] != optimum:
            raise ValueError('Sharing bounds differ')
        if row['verdict'] == 'open':
            if 'payload' in row:
                raise ValueError('Missing verdict for proof')
            if key.startswith('singleton/'):
                result['generator_witness'] = singleton_witness(raw, reference)
                result['reference_verdict'] = 'sat'
        else:
            token = row['payload']
            payload = proofs[token]
            if token != sha256(payload.encode()).hexdigest():
                raise ValueError('Certificate hash differs')
            used.add(token)
            matrix = stars.decode(raw, payload)['matrix']
            if ({frozenset(r) for r in matrix} != {frozenset(r) for r in reference}
                    or {frozenset(c) for c in zip(*matrix)} != {frozenset(c) for c in zip(*reference)}):
                raise ValueError('Signed coordinates differ')
            proof = dict(format=rule.FORMAT, matrix=matrix)
            meter = packed.Meter(history=ledger['bank_words'], limits=packed.Limits(**spec['limits']))
            meter.reserve(6 + sum(3 + len(r) for r in matrix))
            verdict, placement = rule.classify(raw, proof, meter)
            if verdict != row['verdict']:
                raise ValueError('Cold source checker disagrees')
            if verdict == 'sat':
                for witness in (placement, row['placement']):
                    stars.old.parent.verify_model(raw, matrix, witness)
                picks = {r[j] for r,j in zip(matrix,row['placement'],strict=True)}
                counts = [sum(v in picks for v in c) for c in zip(*reference)]
                result.update(occupancies=counts[:2], reference_verdict='sat')
            elif optimum >= len(matrix) - len(matrix[0]):
                raise ValueError('Insufficient independent contradiction')
            result.update(verified=verdict, check_work=meter.work, check_peak=meter.peak)
        cases[key] = result
    if used != proofs.keys() or cases.keys() != ledger['cases'].keys():
        raise ValueError('Incomplete replay')
    for key, raw, matrix in panel(spec, small=True):
        count = previous.model_count(raw, matrix)
        optimum = previous.source_bound(raw, matrix)
        stats = {}
        verdict, placement = rule.classify(raw, dict(format=rule.FORMAT, matrix=matrix), packed.Meter(), stats)
        if stats['maximum'] != optimum or (verdict != 'open' and (verdict == 'sat') != bool(count)):
            raise ValueError('Small truth table disagrees')
        if placement is not None:
            stars.old.parent.verify_model(raw, matrix, placement)
        small[key] = dict(verdict=verdict, models=count, assignments=len(matrix[0])**len(matrix),
                          reference_maximum=optimum, **stats)
    io.write(dest/'replay.json', dict(cases=cases, small=small))


def run(dest):
    dest.mkdir()
    spec = dict(limits=vars(packed.Limits()), seed=220771, seeds=3, widths=[63, 64],
                sources={f:io.sha(f) for f in FILES})
    for key, name in [('parent','checkpoint'), ('recipe','protocol'), ('build','build')]:
        spec[key] = io.binding(PARENT/(name + '.json'))
    io.write(dest/'protocol.json', spec)
    for phase in ('build','replay'):
        subprocess.run([sys.executable,'-m',__spec__.name,str(dest),phase],check=True)
    io.write(dest/'checkpoint.json', dict(sources=spec['sources'], parent=spec['parent'],
             artifacts={p.name:io.sha(p) for p in sorted(dest.iterdir())}))


if __name__ == '__main__':
    dest = Path(sys.argv[1])
    if len(sys.argv) == 2:
        run(dest)
    else:
        spec = io.load(dest/'protocol.json')
        if any(io.sha(k) != v for k,v in spec['sources'].items()):
            raise ValueError('Changed experiment source')
        io.bound(spec['parent'])
        {'build':build, 'replay':replay}[sys.argv[2]](dest,spec)
