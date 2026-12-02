"""Measure symmetric exclusion slots and mixed private palettes against the frozen portfolio."""
from dataclasses import replace
from itertools import combinations
from pathlib import Path
from random import Random
import subprocess
import sys
from unittest.mock import patch

from experiments import cnf_exclusion_slots as rule
from experiments import measure_cnf_column_ballots as parent

io, packed = parent.io, rule.packed
rectangles = parent.parent.rectangles
PARENT = parent.PARENT.parent / 'cnf-column-ballots'
FILES = ('experiments/cnf_exclusion_slots.py', 'experiments/cnf_partial_palettes.py',
         'experiments/measure_cnf_exclusion_slots.py', 'solver/test_cnf_exclusion_slots.py')


def controls():
    for index, family in enumerate(('two-three', 'staggered', 'two-four')):
        for topology in ('ring', 'blocks'):
            for h in (64, 66, 70):
                for seed in range(2 if h == 66 else 1):
                    for order in ('shuffled', 'column-major'):
                        for edit in ('short', 'neutral', 'repair'):
                            yield dict(family=family, topology=topology, height=h, order=order, edit=edit,
                                       seed=26120400 + 1000*index + 10*h + seed)


def name_of(rec):
    return 'slots-{family}-{topology}-{height}-{seed}-{order}-{edit}'.format(**rec)


def geometry(rec):
    family = rec['family']
    if family == 'staggered':
        colors = [(0,1,2), (0,2), (1,2,3), (0,1,3), (2,3)] * 2
    else:
        wide = 3 if family == 'two-three' else 4
        colors = [tuple(range(wide if i % 2 else 2)) for i in range(10)]
    ring = rec['topology'] == 'ring'
    swaps = ({(i,i+1) for i in range(9)} | {(0,9)} if ring else {(0,1),(2,3),(4,5),(6,7)})
    links = []
    for i,j in combinations(range(10), 2):
        for x in colors[i]:
            y = 1-x if (i,j) in swaps and x < 2 else x
            if y in colors[j]:
                links.append((i,x,j,y))
    removed = None
    if rec['edit'] == 'neutral':
        removed = links[0]
    elif rec['edit'] == 'repair':
        if family == 'staggered':
            removed = (0,2,1,2) if ring else (4,2,5,2)
        else:
            removed = (0,0,2,0) if ring else (1,2,3,2)
    h = rec['height']
    w = h - (6 if family == 'two-three' else 7)
    parts, holes, columns = [], [], []
    rng = Random(rec['seed'])
    first = 0
    for i, palette in enumerate(colors):
        cols = list(range(first, first+len(palette)))
        first += len(palette)
        rng.shuffle(cols)
        parts.append(((2*i, 2*i+1), cols))
        holes.extend((j,2*i,2*i+1) for j in cols)
        columns.append(dict(zip(palette, cols)))
    signed_links = []
    for edge in links:
        i,x,j,y = edge
        # Consume both endpoint draws even when this particular exclusion is deleted.
        a, b = 2*i+rng.randrange(2), 2*j+rng.randrange(2)
        if edge != removed:
            signed_links.append((a, columns[i][x], b, columns[j][y]))
    return w, h, parts, holes, signed_links


def control_source(rec):
    w, h, _, holes, links = geometry(rec)
    matrix = parent.parent.parent.positions.control_matrix(h, w, rec['seed'])
    raw = rectangles.generated(w, h, holes, rec['seed'])
    raw.extend([-matrix[a][j], -matrix[b][k]] for a,j,b,k in links)
    if rec['order'] == 'shuffled':
        Random(rec['seed']+2).shuffle(raw)
    else:
        addr = {-v:(j,r) for r,row in enumerate(matrix) for j,v in enumerate(row)}
        def key(c):
            if len(c) != 2:
                return (2,0)
            (j,r),(k,s) = (addr[x] for x in c)
            return (0,j,min(r,s),max(r,s)) if j == k else (1,min(j,k),max(j,k))
        raw.sort(key=key)
    return raw


def cases(spec):
    protocol, build, proofs = (io.bound(spec['parent_'+k]) for k in ('protocol','build','proofs'))
    for group,name,source,expected,_,ancestor,_ in parent.cases(protocol):
        before = build['cases'][name]
        if rectangles.digest(source) != before['source']:
            raise ValueError(f'Inherited source changed on {name}')
        inherited = proofs[name] if before.get('stored') == 'new' else ancestor
        yield group,name,source,expected,before,inherited,None
    for rec in spec['controls']:
        expected = 'sat' if rec['edit'] == 'repair' else 'unsat'
        yield rec['family'],name_of(rec),control_source(rec),expected,None,None,rec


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
            row['check_work'] = meter.work-trace['discovery_work']
    except packed.LimitReached as stop:
        row.update(stop=stop.resource, required=stop.required, stage='check' if trace else 'discovery')
    return dict(row, **trace, work=meter.work, peak=meter.peak), proof


def build(dest, spec):
    rows, proofs = {}, {}
    limits = packed.Limits(**spec['limits'])
    for group,name,source,expected,before,inherited,_ in cases(spec):
        row,proof = trial(source, expected, limits)
        if before is None:
            before,_ = parent.trial(source, expected, limits)
        if name in rows or (before['verdict'] != 'open' and row['verdict'] != before['verdict']):
            raise ValueError(f'Duplicate or lost decision on {name}: {row}')
        row.update(group=group, expected=expected, source=rectangles.digest(source),
                   previous={k:before[k] for k in ('verdict','work','peak','discovery_work') if k in before})
        if proof is not None:
            payload = dict(source=row['source'], evidence=proof)
            row['stored'] = 'parent' if inherited == payload else 'new'
            if row['stored'] == 'new':
                proofs[name] = payload
        if row['verdict'] == 'open':
            large,_ = trial(source, expected, replace(limits, work=4_000_000, storage=400_000))
            row['relaxed'] = {k:large[k] for k in ('verdict','work','peak','stop') if k in large}
        rows[name] = row
    io.write(dest/'build.json', dict(cases=rows, new_count=len(proofs)))
    io.write(dest/'proofs.json', proofs)


def compare_bindings(source, matrix):
    metrics = {}
    for key, binder in (('slots', rule.relations), ('triangular_masks', rule.linked.relations)):
        meter = packed.Meter(limits=replace(packed.Limits(), work=4_000_000, storage=400_000))
        relations = binder(source, matrix, meter)
        if key == 'slots':
            reference = relations
        elif relations != reference:
            raise ValueError('Signed permission or link difference between binders')
        metrics[key] = dict(work=meter.work, peak=meter.peak)
    metrics.update(permissions=sum(mask.bit_count() for col in reference[0] for mask in col),
                   links=len(reference[1]))
    return metrics


def replay(dest, spec):
    rows = io.load(dest/'build.json')['cases']
    proofs = io.load(dest/'proofs.json')
    checked, refs, seen = {}, {}, set()
    for _,name,source,expected,before,inherited,rec in cases(spec):
        row = rows[name]
        if name in seen or rectangles.digest(source) != row['source']:
            raise ValueError(f'Invalid replay source {name}')
        seen.add(name)
        if rec is not None:
            w,h,parts,_,_ = geometry(rec)
            truth = parent.parent.parent.positions.control_matrix(h, w, rec['seed'])
            ref = parent.parent.old.reference(source, truth, parts)
            if (ref['minimum'] <= ref['slack']) != (expected == 'sat') or ('placement' in ref) != (expected == 'sat'):
                raise ValueError(f'Independent enumeration differs on {name}')
            clauses = {tuple(sorted(c)) for c in source}
            if rec['edit'] == 'short':
                short = clauses
            elif not clauses < short or len(short-clauses) != 1:
                raise ValueError('Edit must delete exactly one signed exclusion')
            ref['clause_set'] = rectangles.digest(sorted(clauses))
            if rec['order'] != 'shuffled' and ref['clause_set'] != refs[name_of(dict(rec, order='shuffled'))]['clause_set']:
                raise ValueError('Clause set differs between orders')
            refs[name] = ref
        if row['verdict'] == 'open':
            if 'stored' in row:
                raise ValueError('Open case retained evidence')
            if rec is not None:
                ref['binding'] = compare_bindings(source, truth)
                supplied = dict(format=rule.FORMAT, matrix=truth)
                cold = packed.Meter()
                cold.reserve(rule.evidence_words(supplied))
                try:
                    verdict,_ = rule.classify(source, supplied, cold)
                    if verdict != expected:
                        raise ValueError('Incorrect supplied-coordinate decision')
                except packed.LimitReached as stop:
                    verdict = 'open-'+stop.resource
                ref['supplied_matrix'] = dict(verdict=verdict, work=cold.work, peak=cold.peak)
            continue
        payload = proofs.pop(name) if row['stored'] == 'new' else inherited
        if payload['source'] != row['source']:
            raise ValueError('Stale certificate')
        proof = payload['evidence']
        meter, metrics = packed.Meter(), {}
        meter.reserve(rule.evidence_words(proof))
        if isinstance(proof, dict) and proof.get('format') == rule.FORMAT:
            verdict, placement = rule.classify(source, proof, meter, stats=metrics)
            matrix = proof['matrix']
            if verdict == 'sat':
                model = {v if placement[r] == j else -v for r,line in enumerate(matrix) for j,v in enumerate(line)}
                if not all(any(v in model for v in clause) for clause in source):
                    raise ValueError(f'Invalid lifted assignment on {name}')
            if rec is not None or before['verdict'] == 'open':
                metrics['binding'] = compare_bindings(source, matrix)
            if rec is not None:
                if parent.columns(matrix) != parent.columns(truth):
                    raise ValueError('Recovered columns differ from construction')
                if metrics.get('minimum') != ref['minimum'] or metrics['slack'] != ref['slack']:
                    raise ValueError(f'Projected optimum differs on {name}')
                metrics['used_partial_groups'] = bool(meter.counts['optimized_partial_palette'])
                plain = packed.Meter()
                plain.reserve(rule.evidence_words(proof))
                try:
                    other,_ = rule.classify(source, proof, plain, partial_groups=False)
                    if other != expected:
                        raise ValueError('Disagreement without partial-palette groups')
                except packed.LimitReached as stop:
                    other = 'open-'+stop.resource
                metrics['without_partial_groups'] = dict(verdict=other, work=plain.work, peak=plain.peak)
        else:
            verdict = rule.check(source, proof, meter)
        if verdict != expected or verdict != row['verdict'] or meter.work != row['check_work']:
            raise ValueError(f'Cold checking disagrees on {name}')
        checked[name] = dict(work=meter.work, peak=meter.peak, **metrics)
    if proofs or seen != rows.keys():
        raise ValueError('Unused payloads or rows')
    io.write(dest/'replay.json', dict(cases=checked, reference=refs))


def run(dest):
    dest.mkdir()
    spec = dict(parent=io.binding(PARENT/'checkpoint.json'), sources={f:io.sha(f) for f in FILES},
                controls=list(controls()), limits=vars(packed.Limits()),
                design='Retain all 1,841 inherited inputs. Vary private palette sizes within one choice component, mismatch topology, signed endpoint, source order, and neutral versus critical single-clause deletion.')
    for k in ('protocol','build','proofs','manifest'):
        spec['parent_'+k] = io.binding(PARENT/(k+'.json'))
    io.write(dest/'protocol.json', spec)
    for phase in ('build','replay'):
        subprocess.run([sys.executable,'-m',__spec__.name,str(dest),phase], check=True)
    if any(io.sha(f) != v for f,v in io.bound(spec['parent_manifest'])['artifacts'].items()):
        raise ValueError('Parent artifact changed')
    io.write(dest/'checkpoint.json', dict(parent=spec['parent'], source_fingerprints=spec['sources'],
             exclusion_slots={k:io.binding(dest/(k+'.json')) for k in ('protocol','build','proofs','replay')}))
    io.write(dest/'manifest.json', dict(artifacts={str(p):io.sha(p) for p in sorted(dest.iterdir())}))


if __name__ == '__main__':
    dest = Path(sys.argv[1])
    if len(sys.argv) == 2:
        run(dest)
    else:
        spec = io.load(dest/'protocol.json')
        if any(io.sha(f) != v for f,v in spec['sources'].items()):
            raise ValueError('Implementation changed')
        if sys.argv[2] == 'build':
            build(dest, spec)
        elif sys.argv[2] == 'replay':
            with patch.object(rule, 'propose', side_effect=AssertionError), patch.object(rule, 'decide', side_effect=AssertionError):
                replay(dest, spec)
        else:
            raise ValueError('Unknown phase')
