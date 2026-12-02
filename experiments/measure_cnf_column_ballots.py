"""Measure cross-column coordinate proposals and replay certificates against the signed source."""
from dataclasses import replace
from pathlib import Path
from random import Random
import subprocess
import sys
from unittest.mock import patch

from experiments import cnf_column_ballots as rule
from experiments import measure_cnf_resource_backdoors as parent

io, packed = parent.io, rule.packed
PARENT = parent.PARENT.parent / 'cnf-resource-backdoors'
FILES = ('experiments/cnf_column_ballots.py', 'experiments/measure_cnf_column_ballots.py',
         'solver/test_cnf_column_ballots.py')


def controls():
    for fi, family in enumerate(('four-disjoint', 'ring')):
        for h in (60, 64, 66):
            for seed in range(3 if h == 64 else 2):
                orders = ('shuffled', 'links-first', 'column-major')
                if seed == 2:
                    orders += ('links-last',)
                for order in orders:
                    for repair in (False, True):
                        yield dict(family=family, owners=10, height=h, seed=26120200 + 1000*fi + 10*h + seed,
                                   order=order, repair=repair)


def name_of(rec):
    suffix = 'repair' if rec['repair'] else 'short'
    return 'ballot-{family}-{height}-{seed}-{order}-'.format(**rec) + suffix


def control_source(rec):
    w, h, holes, links, _ = parent.geometry(rec)
    matrix = parent.parent.positions.control_matrix(h, w, rec['seed'])
    raw = parent.rectangles.generated(w, h, holes, rec['seed'])
    # Either member of a pair is true when it shares. Vary which literal carries each link.
    rng = Random(rec['seed'] + 17)
    extra = [[-matrix[a + rng.randrange(2)][j], -matrix[b + rng.randrange(2)][k]]
             for (a, j), (b, k) in links]
    if rec['order'] == 'links-first':
        return extra + raw
    if rec['order'] == 'links-last':
        return raw + extra
    raw.extend(extra)
    if rec['order'] == 'shuffled':
        rng = Random(rec['seed'] + 2)
        rng.shuffle(raw)
    elif rec['order'] == 'column-major':
        addr = {-v: (j, r) for r, line in enumerate(matrix) for j, v in enumerate(line)}
        def key(c):
            if len(c) != 2:
                return (2, 0)
            (j, a), (k, b) = (addr[x] for x in c)
            return (0, j, min(a, b), max(a, b)) if j == k else (1, min(j, k), max(j, k))
        raw.sort(key=key)
    else:
        raise ValueError('Unknown source order')
    return raw


def cases(spec):
    protocol, build, proofs = (io.bound(spec['parent_' + k]) for k in ('protocol', 'build', 'proofs'))
    for group, name, source, expected, _, ancestor, rec in parent.cases(protocol):
        before = build['cases'][name]
        if parent.rectangles.digest(source) != before['source']:
            raise ValueError(f'Inherited source changed on {name}')
        inherited = proofs[name] if before.get('stored') == 'new' else ancestor
        yield group, name, source, expected, before, inherited, rec if rec and rec['height'] == 64 else None
    for rec in spec['controls']:
        yield rec['order'], name_of(rec), control_source(rec), 'sat' if rec['repair'] else 'unsat', None, None, rec


def trial(source, expected, limits):
    meter, trace = packed.Meter(limits=limits), {}
    row, proof = dict(verdict='open'), None
    try:
        mode, answer = rule.decide(source, meter, trace=trace)
        if answer.verdict not in ('open', expected):
            raise ValueError('Incorrect verdict')
        row.update(verdict=answer.verdict, mode=mode)
        proof = answer.evidence
        if proof is not None:
            row['check_work'] = meter.work - trace['discovery_work']
    except packed.LimitReached as stop:
        row.update(stop=stop.resource, required=stop.required, stage='check' if trace else 'discovery')
    if meter.counts['sample_ballot_clause'] or meter.counts['allocate_grouped_columns']:
        row['samples'] = dict(clauses=meter.counts['sample_ballot_clause']//2,
                              collisions=meter.counts['reject_overlapping_rows'],
                              revisions=meter.counts['revise_provisional_column'],
                              grouped_pairs=meter.counts['read_grouped_pair']//3)
    return dict(row, **trace, work=meter.work, peak=meter.peak), proof


def build(dest, spec):
    rows, proofs = {}, {}
    limits = packed.Limits(**spec['limits'])
    for group, name, source, expected, before, inherited, _ in cases(spec):
        row, proof = trial(source, expected, limits)
        if before is None:
            before, _ = parent.trial(source, expected)
        if name in rows or (before['verdict'] != 'open' and row['verdict'] != before['verdict']):
            raise ValueError(f'Duplicate or lost decision on {name}: {row}')
        row.update(group=group, expected=expected, source=parent.rectangles.digest(source),
                   previous={k:before[k] for k in ('verdict', 'work', 'peak', 'discovery_work') if k in before})
        if proof is not None:
            payload = dict(source=row['source'], evidence=proof)
            row['stored'] = 'parent' if inherited == payload else 'new'
            if row['stored'] == 'new':
                proofs[name] = payload
        if row['verdict'] == 'open':
            larger, _ = trial(source, expected, replace(limits, work=4_000_000, storage=400_000))
            row['relaxed'] = {k:larger[k] for k in ('verdict', 'work', 'peak', 'stop') if k in larger}
        rows[name] = row
    io.write(dest/'build.json', dict(cases=rows, new_count=len(proofs)))
    io.write(dest/'proofs.json', proofs)


def columns(matrix):
    return {frozenset(col) for col in zip(*matrix)}


def replay(dest, spec):
    rows = io.load(dest/'build.json')['cases']
    proofs = io.load(dest/'proofs.json')
    checked, reference, seen = {}, {}, set()
    for _, name, source, expected, _, inherited, rec in cases(spec):
        row = rows[name]
        if name in seen or parent.rectangles.digest(source) != row['source']:
            raise ValueError(f'Invalid replay source on {name}')
        seen.add(name)
        if rec is not None:
            w, h, _, _, parts = parent.geometry(rec)
            truth = parent.parent.positions.control_matrix(h, w, rec['seed'])
            ref = parent.old.reference(source, truth, parts)
            if (ref['minimum'] <= ref['slack']) != (expected == 'sat') or ('placement' in ref) != (expected == 'sat'):
                raise ValueError('Independent coloring differs')
            clauses = {tuple(sorted(c)) for c in source}
            if not rec['repair']:
                short = clauses
            elif not clauses < short or len(short - clauses) != 1:
                raise ValueError('Repair changed more than one exclusion')
            reference[name] = ref
            # The digest also tests that all three orders have identical signed clauses.
            ref['clause_set'] = parent.rectangles.digest(sorted(clauses))
            if 'order' in rec and rec['order'] != 'shuffled':
                shuffled = name_of(dict(rec, order='shuffled'))
                if ref['clause_set'] != reference[shuffled]['clause_set']:
                    raise ValueError('Source contents changed across orders')
        if row['verdict'] == 'open':
            if rec is not None:
                supplied = dict(format=rule.prior.FORMAT, matrix=truth)
                ref['supplied_matrix'] = parent.cold_comparison(source, supplied, expected)
            if 'stored' in row:
                raise ValueError('Open case retained evidence')
            continue
        payload = proofs.pop(name) if row['stored'] == 'new' else inherited
        if payload['source'] != row['source']:
            raise ValueError('Unbound certificate')
        proof = payload['evidence']
        meter = packed.Meter(limits=packed.Limits(**spec['limits']))
        meter.reserve(rule.evidence_words(proof))
        entry = {}
        if rec is not None and proof.get('format') == rule.prior.FORMAT:
            if columns(proof['matrix']) != columns(truth):
                raise ValueError(f'Wrong recovered column on {name}')
            verdict, placement = rule.prior.classify(source, proof, meter, stats=entry)
            if sum(entry['costs']) != ref['minimum']:
                raise ValueError('Certified minimum differs from independent enumeration')
            if verdict == 'sat':
                model = {v if placement[r] == j else -v for r, line in enumerate(proof['matrix']) for j, v in enumerate(line)}
                if not all(any(v in model for v in c) for c in source):
                    raise ValueError('Invalid lifted assignment')
                entry['placement'] = placement
        else:
            verdict = rule.check(source, proof, meter)
        if verdict != expected or verdict != row['verdict'] or meter.work != row['check_work']:
            raise ValueError(f'Cold checking disagrees on {name}')
        checked[name] = dict(work=meter.work, peak=meter.peak, **entry)
    if proofs or seen != rows.keys():
        raise ValueError('Unused payloads or rows')
    io.write(dest/'replay.json', dict(cases=checked, reference=reference))


def run(dest):
    dest.mkdir()
    spec = dict(parent=io.binding(PARENT/'checkpoint.json'), sources={f:io.sha(f) for f in FILES},
                controls=list(controls()), limits=vars(packed.Limits()),
                design='Retain all 1,753 preceding sources. Move link endpoints within private pairs and compare identical signed formulas in shuffled, links-first, and column-major order. A third, held-out 64-row seed also places links last.')
    for k in ('protocol', 'build', 'proofs', 'manifest'):
        spec['parent_' + k] = io.binding(PARENT/(k + '.json'))
    io.write(dest/'protocol.json', spec)
    for phase in ('build', 'replay'):
        subprocess.run([sys.executable, '-m', __spec__.name, str(dest), phase], check=True)
    if any(io.sha(f) != v for f, v in io.bound(spec['parent_manifest'])['artifacts'].items()):
        raise ValueError('Parent artifact changed')
    io.write(dest/'checkpoint.json', dict(parent=spec['parent'], source_fingerprints=spec['sources'],
             column_ballots={k:io.binding(dest/(k+'.json')) for k in ('protocol', 'build', 'proofs', 'replay')}))
    io.write(dest/'manifest.json', dict(artifacts={str(p):io.sha(p) for p in sorted(dest.iterdir())}))


if __name__ == '__main__':
    dest = Path(sys.argv[1])
    if len(sys.argv) == 2:
        run(dest)
    else:
        spec = io.load(dest/'protocol.json')
        if any(io.sha(f) != v for f, v in spec['sources'].items()):
            raise ValueError('Implementation changed')
        if sys.argv[2] == 'build':
            build(dest, spec)
        elif sys.argv[2] == 'replay':
            with patch.object(rule, 'recover', side_effect=AssertionError), patch.object(rule, 'decide', side_effect=AssertionError):
                replay(dest, spec)
        else:
            raise ValueError('Unknown phase')
