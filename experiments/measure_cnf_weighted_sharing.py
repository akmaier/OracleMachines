"""Measure weighted occupancy on one-clause edits of fully shuffled signed formulas."""
from hashlib import sha256
from itertools import combinations, product
from pathlib import Path
from random import Random
import subprocess
import sys

from . import cnf_weighted_sharing as rule
from . import measure_cnf_exclusion_stars as previous

io, packed = previous.io, rule.packed
PARENT = Path('experiments/results/cnf-exclusion-stars')
FILES = ('experiments/cnf_weighted_sharing.py', 'experiments/measure_cnf_weighted_sharing.py',
         'solver/test_cnf_weighted_sharing.py')
# Base groups, required savings in the unpadded motif, and each single added exclusion.
MOTIFS = {
    'triangle': ([(0, (0, 1, 2))], 2, {'break': ((0, 0), (0, 1))}),
    'overlap': ([(0, (0, 1, 2)), (1, (2, 3, 4))], 3, {'break': ((0, 0), (0, 1))}),
    'cross': ([(0, (0, 1, 2)), (1, (3, 4, 5))], 4,
              {'critical': ((0, 0), (1, 3)), 'neutral': ((0, 0), (1, 6))}),
    'four': ([(0, (0, 1, 2, 3))], 3, {'break': ((0, 0), (0, 1))}),
}


def variants(motif, h, w, seed):
    groups, need, edits = MOTIFS[motif]
    rng = Random(seed)
    names = rng.sample(range(3_000_000, 30_000_000), h * w)
    labels = [v if rng.getrandbits(1) else -v for v in names]
    matrix = [labels[i:i+w] for i in range(0, len(labels), w)]
    holes = {(j, a, b) for j, rows in groups for a, b in combinations(rows, 2)}
    for k in range(h - w - need):
        holes.add((2 + k, 8 + 2*k, 9 + 2*k))
    raw = [row.copy() for row in matrix]
    for j in range(w):
        raw.extend([[-matrix[a][j], -matrix[b][j]] for a, b in combinations(range(h), 2)
                    if (j, a, b) not in holes])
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
    for i, (motif, (_, need, _)) in enumerate(MOTIFS.items()):
        for width in ([4] if small else spec['widths']):
            height = width + need if small else 70
            for s in ([0] if small else range(spec['seeds'])):
                seed = spec['seed'] + 1000*i + 10*width + s
                for edit, raw, matrix in variants(motif, height, width, seed):
                    yield f'{motif}/{height}x{width}/{s}/{edit}', raw, matrix


def source_bound(raw, matrix):
    """Independently enumerate row subsets in each column, then pack column by column."""
    address = {v: (j, r) for r, row in enumerate(matrix) for j, v in enumerate(row)}
    demands = {frozenset(c) for c in raw if len(c) > 2}
    h = len(matrix)
    if (len({abs(v) for row in matrix for v in row}) != sum(map(len, matrix))
            or demands != {frozenset(r) for r in matrix}):
        raise ValueError('Replay demands differ')
    blocked, links = set(), set()
    for c in raw:
        if len(c) == 2:
            x, y = address[-c[0]], address[-c[1]]
            if x[0] == y[0]:
                blocked.add((x[0], min(x[1], y[1]), max(x[1], y[1])))
            else:
                links.add(frozenset((x, y)))
    active = []
    for j in range(len(matrix[0])):
        allowed = {pair for pair in combinations(range(h), 2) if (j, *pair) not in blocked}
        involved = sorted({r for pair in allowed for r in pair})
        if len(involved) > 12:
            raise ValueError('Reference enumeration too large')
        choices = []
        for size in range(2, len(involved) + 1):
            for rows in combinations(involved, size):
                if all(pair in allowed for pair in combinations(rows, 2)):
                    choices.append((set(rows), {(j, r) for r in rows}))
        if choices:
            active.append(choices)

    def visit(i, used, cells):
        if i == len(active):
            return 0
        best = visit(i + 1, used, cells)
        for rows, selected in active[i]:
            if used.isdisjoint(rows):
                together = cells | selected
                if not any(link <= together for link in links):
                    best = max(best, len(rows) - 1 + visit(i + 1, used | rows, together))
        return best
    return visit(0, set(), set())


def model_count(raw, matrix):
    # Every demand uses its own variables. Turn off all unselected demand literals.
    forbidden = [(-a, -b) for a, b in (c for c in raw if len(c) == 2)]
    count = 0
    for assignment in product(*matrix):
        picks = set(assignment)
        count += not any(a in picks and b in picks for a, b in forbidden)
    return count


def four_row_witness(raw, matrix):
    # The unedited four-row control has one group of four and disjoint padding pairs.
    h, w = len(matrix), len(matrix[0])
    fixed = {r: 0 for r in range(4)}
    for k in range(h - w - 3):
        fixed[8 + 2*k] = fixed[9 + 2*k] = 2 + k
    occupied = set(fixed.values())
    spare = iter(j for j in range(w) if j not in occupied)
    placement = [fixed[r] if r in fixed else next(spare) for r in range(h)]
    previous.old.parent.verify_model(raw, matrix, placement)
    return placement


def build(dest, spec):
    catalog, _ = previous.catalog(io.bound(spec['recipe']))
    limits = packed.Limits(**spec['limits'])
    cases, proofs = {}, {}
    for key, raw, _ in panel(spec):
        trial, cert = rule.probe(catalog, raw, limits)
        baseline, _ = rule.stars.probe(catalog, raw, limits)
        trial.update(source=previous.old.rectangles.digest(raw), baseline=baseline['verdict'])
        if cert:
            proof, placement = cert
            if placement is not None:
                previous.old.parent.verify_model(raw, proof['matrix'], placement)
            payload = previous.encode(raw, proof['matrix'])
            token = sha256(payload.encode()).hexdigest()
            proofs[token] = payload
            trial.update(payload=token, placement=placement)
        cases[key] = trial
    # Compare against every archived source and independently checked verdict.
    controls = {}
    archived = io.bound(spec['controls'])['cases']
    archived_proofs = io.bound(spec['control_proofs'])
    for key, kind, raw, expected, _ in previous.panels(io.bound(spec['recipe'])):
        last = archived[key]
        if last['source'] != previous.old.rectangles.digest(raw) or last['verdict'] != expected:
            raise ValueError('Changed archived control')
        trial, cert = rule.probe(catalog, raw, limits)
        if trial['verdict'] not in (expected, 'open'):
            raise ValueError('Wrong control verdict')
        if cert is not None:
            proof, placement = cert
            if previous.encode(raw, proof['matrix']) != archived_proofs[last['payload']]:
                raise ValueError('Control coordinates differ from the cold-checked archive')
            if placement is not None:
                previous.old.parent.verify_model(raw, proof['matrix'], placement)
        controls[key] = dict(panel=kind, **{k:trial[k] for k in ('verdict','work','peak','stop') if k in trial})
    if controls.keys() != archived.keys():
        raise ValueError('Missing archived controls')
    io.write(dest/'build.json', dict(bank_words=catalog.words, cases=cases, controls=controls))
    io.write(dest/'proofs.json', proofs)


def replay(dest, spec):
    ledger, proofs = io.load(dest/'build.json'), io.load(dest/'proofs.json')
    used, cases, small = set(), {}, {}
    for key, raw, reference in panel(spec):
        row = ledger['cases'][key]
        if row['source'] != previous.old.rectangles.digest(raw):
            raise ValueError('Source changed')
        bound = source_bound(raw, reference)
        result = dict(reference_maximum=bound)
        if 'payload' in row:
            token = row['payload']
            payload = proofs[token]
            if sha256(payload.encode()).hexdigest() != token:
                raise ValueError('Damaged proof')
            used.add(token)
            matrix = previous.decode(raw, payload)['matrix']
            if ({frozenset(r) for r in matrix} != {frozenset(r) for r in reference}
                    or {frozenset(c) for c in zip(*matrix)} != {frozenset(c) for c in zip(*reference)}):
                raise ValueError('Different signed partition')
            meter = packed.Meter(history=ledger['bank_words'], limits=packed.Limits(**spec['limits']))
            meter.reserve(6 + sum(3 + len(r) for r in matrix))
            cold, placement = rule.classify(raw, dict(format=rule.FORMAT, matrix=matrix), meter)
            if cold != row['verdict']:
                raise ValueError('Raw-source checker disagrees')
            if placement is not None:
                previous.old.parent.verify_model(raw, matrix, placement)
            result.update(check_work=meter.work, check_peak=meter.peak)
            if bound != row['maximum']:
                raise ValueError('Independent column-packing bound differs')
            if row['verdict'] == 'sat':
                previous.old.parent.verify_model(raw, matrix, row['placement'])
            elif row['verdict'] != 'unsat' or bound >= len(matrix) - len(matrix[0]):
                raise ValueError('Invalid capacity certificate')
            if row['baseline'] not in ('open', cold):
                raise ValueError('Previous source solver disagrees')
            result['verified'] = cold
        elif row['verdict'] != 'open':
            raise ValueError('Missing proof')
        if key.startswith('four/') and key.endswith('/base'):
            result['generator_witness'] = four_row_witness(raw, reference)
        cases[key] = result
    if used != proofs.keys() or cases.keys() != ledger['cases'].keys():
        raise ValueError('Unreplayed record')
    for key, raw, matrix in panel(spec, small=True):
        count = model_count(raw, matrix)
        lower, links = rule.options.slots.relations(raw, matrix, packed.Meter())
        stats = {}
        verdict, placement = rule.decide_matrix(lower, links, matrix, packed.Meter(), stats)
        if verdict != 'open' and (verdict == 'sat') != bool(count):
            raise ValueError('Exhaustive placement verdict differs')
        if placement is not None:
            previous.old.parent.verify_model(raw, matrix, placement)
        small[key] = dict(verdict=verdict, models=count, assignments=len(matrix[0])**len(matrix),
                          reference_maximum=source_bound(raw, matrix), **stats)
    io.write(dest/'replay.json', dict(cases=cases, small=small))


def run(dest):
    dest.mkdir()
    spec = dict(limits=vars(packed.Limits()), seed=220091, seeds=3, widths=[63, 64],
                sources={f:io.sha(f) for f in FILES})
    for key, filename in [('parent','checkpoint'), ('recipe','protocol'), ('controls','build'),
                          ('control_proofs','proofs')]:
        spec[key] = io.binding(PARENT/(filename + '.json'))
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
            raise ValueError('Experiment implementation changed')
        io.bound(spec['parent'])
        if sys.argv[2] == 'build':
            build(dest, spec)
        elif sys.argv[2] == 'replay':
            replay(dest, spec)
        else:
            raise ValueError('Unknown phase')
