"""Reconcile the fixed corpus with earlier proofs and solve the open triple-block cells."""
from collections import Counter
from itertools import combinations
from pathlib import Path
from random import Random
import subprocess
import sys
from time import perf_counter
from unittest.mock import patch

from experiments import cnf_signed_proof_transfer as op
from experiments import compare_cnf_choice_witness as archive
from experiments import measure_cnf_cell_continuation as old

io, packed, cut = old.io, old.packed, old.cut
PARENT = Path('experiments/results/cnf-cell-continuation')
ARCHIVE = Path('experiments/results/cnf-choice-witness')
ARMS = ('lookup', 'rectangle', 'fresh', 'source-policy', 'representatives', 'individual')
DEPTH = 16


def inputs(spec):
    parent = io.bound(spec['parent_protocol'])
    neutral = io.bound(parent['controls'])['additions']
    continuation = io.bound(spec['prior_results'])['additions']
    for name, source, incumbent in old.ordinary.corpus(io.bound(parent['panel_protocol'])):
        v = incumbent['verdict']['answer']
        verdict = ('sat' if v else 'unsat') if v is not None else continuation.get(name, neutral.get(name))
        yield name, source, verdict


def payload_words(proof):
    if proof['format'] == op.capacity.FORMAT:
        return 8 + op.source_size(proof['demands']) + op.source_size(proof['groups'])
    return 8 + 2 * len(proof['names'])


def retain(proof, meter):
    size = payload_words(proof) if isinstance(proof, dict) else 2 + len(proof)
    meter.reserve(size)
    meter.visit('retain_evidence', size)


def catalog(dest, spec):
    start = perf_counter()
    records = old.indexed(io.bound(spec['archived_report']))
    files = {r['id']: r['certificate'] for r in io.bound(spec['archived_proofs'])['records']}
    entries, templates, ignored = {}, {}, []
    parsed_words = 8
    work = Counter()
    for sample in io.bound(spec['archive_panel']):
        name = sample['id']
        source = archive.source(sample)
        m = packed.Meter()
        assignment = records[name]['result']['model']
        matrix = None
        if assignment is not None:
            names = sorted(int(n) for n in assignment)
            evidence = dict(format=cut.witness.FORMAT, names=names, values=[assignment[str(n)] for n in names])
        else:
            wrapper = io.bound(files[name])
            while 'proof' in wrapper:
                wrapper = wrapper['proof']
            if wrapper.get('format') != op.capacity.FORMAT:
                ignored.append(name)
                continue
            evidence = wrapper
            matrix = op.rectangle(source, m)
        op.check_evidence(source, evidence, m)
        key = old.ordinary.digest(source)
        entry = dict(origin=name, proof=evidence)
        if key in entries:
            if evidence['format'] != entries[key]['proof']['format']:
                raise ValueError('Contradictory archived decisions')
            continue
        entries[key] = entry
        parsed_words += 16 + payload_words(evidence)
        if matrix is not None:
            shape = shape_key(matrix)
            if shape not in templates:
                templates[shape] = dict(key=key, matrix=matrix)
                parsed_words += 16 + op.source_size(matrix)
        work.update(m.counts)
    path = dest/'catalog.json'
    io.write(path, dict(entries=entries, templates=templates, parsed_words=parsed_words))
    io.write(dest/'catalog-costs.json', dict(archived_cases=len(records), indexed=len(entries),
             skipped=ignored, templates=len(templates), catalog_bytes=path.stat().st_size,
             compile_check_work=sum(work.values()), seconds=perf_counter()-start, rss=io.rss()))


def shape_key(matrix):
    return f'{len(matrix)}x{len(matrix[0])}'


def route(source, arm, bank, meter):
    if arm == 'lookup':
        meter.visit('lookup_source', 5 * op.source_size(source))
        with cut.scratch(meter, 2 * op.source_size(source) + 8):
            key = old.ordinary.digest(source)
        row = bank['entries'].get(key)
        if row is not None:
            return 'exact', row['proof'], row['origin']
    if arm in ('lookup', 'rectangle', 'source-policy'):
        matrix = op.rectangle(source, meter)
        if matrix is None:
            if arm != 'source-policy':
                return 'outside-class', None, None
        else:
            words = op.source_size(matrix)
            meter.reserve(12 * words + 8)
            meter.visit('construct_evidence', (8 + words.bit_length()) * words)
            if arm != 'lookup':
                return 'rectangle', op.rectangle_evidence(matrix), shape_key(matrix)
            template = bank['templates'].get(shape_key(matrix))
            if template is None:
                return 'unseen-shape', None, shape_key(matrix)
            entry = bank['entries'][template['key']]
            mapping = op.rectangle_map(template['matrix'], matrix)
            return 'signed-transfer', op.transport_core(entry['proof'], mapping), entry['origin']
    engine = op.prior.CellSolver(source, meter)
    result = op.solve_cell(engine, [], DEPTH, meter)
    return result.verdict, result.evidence, None


def verify_payload(source, evidence, meter):
    retain(evidence, meter)
    if isinstance(evidence, list):
        cut.RefutationChecker(source, meter).tree(evidence, [], DEPTH)
        return 'unsat'
    return op.check_evidence(source, evidence, meter)


def build(dest, spec, arm):
    start = perf_counter()
    bank_path = dest/'catalog.json'
    bank = io.load(bank_path) if arm == 'lookup' else None
    records = {}
    for name, source, before in inputs(spec):
        if before is not None and arm not in ('lookup','source-policy'):
            continue
        tick = perf_counter()
        m = packed.Meter()
        row = dict(before=before)
        records[name] = row
        try:
            if bank:
                m.reserve(bank['parsed_words'] + (bank_path.stat().st_size + 7)//8)
            mode, result, origin = route(source, arm, bank, m)
            row.update(route=mode, origin=origin)
            if result is not None:
                verdict = verify_payload(source, result, m)
                if before is not None and before != verdict:
                    raise ValueError('Inconsistent previous decision')
                proof_path = dest/'certificates'/f'{arm}-{name}.json'
                io.write(proof_path, dict(source=old.ordinary.digest(source), evidence=result))
                row.update(verdict=verdict, certificate=io.binding(proof_path), bytes=proof_path.stat().st_size)
        except packed.LimitReached as exc:
            row.update(stop=exc.resource, required=exc.required)
        row.update(work=m.work, peak=m.peak, operations=dict(m.counts), seconds=perf_counter()-tick)
    io.write(dest/(arm+'.json'), dict(cases=records, seconds=perf_counter()-start, rss=io.rss()))


def check_conditional(source, answer, facts, meter):
    if answer.verdict == 'sat':
        old.check_assignment(source, answer.evidence, facts, meter)
    elif answer.verdict == 'unsat':
        cut.RefutationChecker(source, meter).tree(answer.evidence, facts, DEPTH)
    else:
        raise ValueError('Unproved conditional claim')


def restored_cells(source, reference, meter):
    bundle = io.bound(reference)
    if old.ordinary.digest(source) != bundle['source']:
        raise ValueError('Mismatched conditional source')
    meter.reserve((Path(reference['path']).stat().st_size+7)//8)
    return bundle['axes'], cut.verify_cover(source, bundle['axes'], bundle['delta'], meter,
                                           depth=old.DEPTH, partial=True)


def orbit_inputs(spec):
    previous = io.bound(spec['prior_results'])['open_cut_symmetries']
    entries = old.indexed(io.bound(spec['prior_discovery']))
    for name, source, _ in inputs(spec):
        if name in previous:
            reference = previous[name]['certificate']
            if reference != entries[name]['certificate']:
                raise ValueError('Wrong parent cut')
            yield name, source, reference, entries[name]


def groups_for(source, axes, lanes, arm, meter):
    if arm == 'individual':
        return [[lane] for lane in lanes], []
    return op.column_maps(source, axes, lanes, meter)


def expand(source, answer, group, actions, axes, meter):
    """Infer each image and check it directly on the original source in that lane."""
    for lane in group:
        with op.prior.workspace(meter):
            mapped = answer
            if lane != group[0]:
                transform = next(mapping for images, mapping in actions if images[group[0]] == lane)
                count = len(transform) + (len(answer.evidence) if answer.verdict == 'unsat' else len(transform))
                meter.reserve(8 * count + 8)
                meter.visit('transport', (4 + count.bit_length()) * count)
                mapped = op.prior.Answer(answer.verdict, op.move_answer(answer, transform))
            check_conditional(source, mapped, op.cell_facts(axes, lane), meter)


def conditional(dest, spec, arm):
    start = perf_counter()
    rows = {}
    for name, source, ref, previous in orbit_inputs(spec):
        m = packed.Meter(previous_work=previous['work'])
        m.peak = max(m.peak, previous['peak'])
        tick = perf_counter()
        axes, lanes = restored_cells(source, ref, m)
        groups, actions = groups_for(source, axes, lanes, arm, m)
        engine = op.prior.CellSolver(source, m)
        evidence, probes = {}, []
        stop = None
        for group in groups:
            try:
                answer = op.solve_cell(engine, op.cell_facts(axes, group[0]), DEPTH, m)
                if answer.verdict != 'open':
                    retain(answer.evidence, m)
                    expand(source, answer, group, actions, axes, m)
                    evidence[str(group[0])] = dict(verdict=answer.verdict, evidence=answer.evidence)
            except packed.LimitReached as exc:
                stop = dict(resource=exc.resource, required=exc.required, lane=group[0])
                break
            probes.append(dict(lanes=group, verdict=answer.verdict, cumulative_work=m.work))
        path = dest/'certificates'/f'{arm}-{name}.json'
        io.write(path, dict(source=old.ordinary.digest(source), parent=ref, representatives=evidence))
        rows[name] = dict(probes=probes, stop=stop, work=m.work, prior_work=previous['work'], peak=m.peak,
                          operations=dict(m.counts), bytes=path.stat().st_size, certificate=io.binding(path),
                          seconds=perf_counter()-tick)
    io.write(dest/(arm+'.json'), dict(cases=rows, seconds=perf_counter()-start, rss=io.rss()))


def replay(dest, spec):
    start = perf_counter()
    records = {a: io.load(dest/(a+'.json'))['cases'] for a in ARMS}
    cuts = {n:ref for n,_,ref,_ in orbit_inputs(spec)}
    rows, counts, additions = {}, Counter(), {}
    for name, source, before in inputs(spec):
        verdicts = set()
        rows[name] = {}
        for arm, entries in records.items():
            row = entries.get(name, {})
            if 'certificate' not in row:
                continue
            m = packed.Meter()
            tick = perf_counter()
            data = io.bound(row['certificate'])
            if old.ordinary.digest(source) != data['source']:
                raise ValueError('Wrong target')
            m.reserve((row['bytes']+7)//8)
            if arm in ('representatives','individual'):
                if data['parent'] != cuts[name]:
                    raise ValueError('Unbound prior cover')
                axes, lanes = restored_cells(source, data['parent'], m)
                groups, actions = groups_for(source, axes, lanes, arm, m)
                reps = data['representatives']
                if set(reps) - {str(g[0]) for g in groups}:
                    raise ValueError('Unexpected representative')
                accepted = []
                for group in groups:
                    if str(group[0]) in reps:
                        answer = op.prior.Answer(**reps[str(group[0])])
                        retain(answer.evidence, m)
                        expand(source, answer, group, actions, axes, m)
                        accepted.extend([answer.verdict] * len(group))
                verdict = ('sat' if 'sat' in accepted else
                           'unsat' if len(accepted) == len(lanes) else 'open')
            else:
                evidence = data['evidence']
                verdict = verify_payload(source, evidence, m)
                if verdict != row['verdict']:
                    raise ValueError('Build and replay disagree')
            rows[name][arm] = dict(verdict=verdict, work=m.work, peak=m.peak, seconds=perf_counter()-tick)
            if verdict != 'open':
                verdicts.add(verdict)
        if before is not None:
            verdicts.add(before)
        if len(verdicts) > 1:
            raise ValueError('Conflicting portfolio decisions')
        final = next(iter(verdicts), 'open')
        counts[final] += 1
        if before is None and final != 'open':
            additions[name] = final
    io.write(dest/'replay.json', dict(cases=rows, portfolio={v: counts[v] for v in ('sat','unsat','open')}, additions=additions,
                                     seconds=perf_counter()-start, rss=io.rss()))


def generated_control(height, width, seed):
    """Encode a fresh signed rectangle, then remove one cross-demand exclusion."""
    rng = Random(seed)
    names = rng.sample(range(211, 1_000_000), height * width)
    signed = [n if rng.getrandbits(1) else -n for n in names]
    matrix = [signed[i:i+width] for i in range(0,len(signed),width)]
    deleted = frozenset((-matrix[0][0], -matrix[1][0]))
    clauses = [row.copy() for row in matrix]
    clauses.extend([-a,-b] for column in zip(*matrix) for a,b in combinations(column,2))
    for row in clauses:
        rng.shuffle(row)
    rng.shuffle(clauses)
    edited = [c for c in clauses if frozenset(c) != deleted]
    if height == width + 1:
        chosen = {matrix[0][0], matrix[1][0], *(matrix[i][i-1] for i in range(2,height))}
        values = {abs(l): ((l>0) == (l in chosen)) for row in matrix for l in row}
        ns = sorted(values)
        edit_proof = dict(format=cut.witness.FORMAT,names=ns,values=[values[n] for n in ns])
    elif height > width + 1:
        edit_proof = op.rectangle_evidence(matrix[1:])
    else:
        edit_proof = op.rectangle_evidence(matrix)
    return clauses, edited, edit_proof


def controls(dest):
    start = perf_counter()
    bank = io.load(dest/'catalog.json')
    rows = []
    for width in (3, 6, 11):
        for height in (width-1, width+1, width+2):
            seed = 41311 * height + width
            source, edit, edit_proof = generated_control(height,width,seed)
            for edited, cnf in ((False,source),(True,edit)):
                row = dict(height=height,width=width,seed=seed,edited=edited,source=old.ordinary.digest(cnf))
                expected = op.check_evidence(cnf,edit_proof,packed.Meter()) if edited else (
                    'sat' if height<=width else 'unsat')
                row['expected'] = expected
                for arm in ('lookup','source-policy'):
                    m = packed.Meter()
                    if arm == 'lookup':
                        m.reserve(bank['parsed_words'] + ((dest/'catalog.json').stat().st_size+7)//8)
                    try:
                        mode, evidence, _ = route(cnf,arm,bank,m)
                        verdict = 'open'
                        if evidence is not None:
                            verdict = verify_payload(cnf,evidence,m)
                            if verdict != expected:
                                raise ValueError('Wrong generated-control decision')
                    except packed.LimitReached as exc:
                        mode, verdict = exc.resource, 'open'
                    row[arm] = dict(route=mode,verdict=verdict,work=m.work,peak=m.peak)
                if (op.rectangle(cnf,packed.Meter()) is None) != edited:
                    raise ValueError('Incorrect completeness check on the generated matrix')
                if row['source-policy']['verdict'] == 'open':
                    # Screen the remaining controls against the older CNF-derived
                    # gates. Their historical probe allowance is a separate ledger.
                    tick = perf_counter()
                    core, first = op.capacity.discover(cnf)
                    model, second = cut.witness.discover(cnf)
                    verified = [op.check_evidence(cnf, p, packed.Meter())
                                for p in (core, model) if p is not None]
                    if any(v != expected for v in verified):
                        raise ValueError('Incorrect archived-gate proposal')
                    row['older_gates'] = dict(verdict=next(iter(verified), 'open'),
                                              capacity=first['reason'], choice=second['reason'],
                                              seconds=perf_counter()-tick)
                rows.append(row)
    io.write(dest/'controls.json', dict(cases=rows, seconds=perf_counter()-start, rss=io.rss()))


def run(dest):
    dest.mkdir()
    (dest/'certificates').mkdir()
    sources = ('experiments/cnf_signed_proof_transfer.py', 'experiments/measure_cnf_signed_proof_transfer.py',
               'solver/test_cnf_signed_proof_transfer.py')
    spec = dict(parent=io.binding(PARENT/'checkpoint.json'), parent_manifest=io.binding(PARENT/'manifest.json'),
                parent_protocol=io.binding(PARENT/'protocol.json'), prior_results=io.binding(PARENT/'controls.json'),
                prior_discovery=io.binding(PARENT/'fresh-cut.json'), archived_report=io.binding(ARCHIVE/'choice-0/report.json'),
                archived_proofs=io.binding(ARCHIVE/'coverage-union.json'),
                archive_panel=io.binding(ARCHIVE.parent/'cnf-external-cutsets/panel.json'),
                sources={s:io.sha(s) for s in sources}, limits=vars(packed.Limits()), depth=DEPTH,
                design='Retrieve checked assignments and capacity proofs by raw input or complete signed rectangle. '
                'Check all 171 for overlaps. Compare direct rectangle construction and fresh depth-16 binary search '
                'on all 13 prior misses. Test the fixed rectangle-then-search policy from scratch on all 171 with '
                'one shared budget. On e013/e015 characterize every live cell using representatives versus '
                'individual searches. These targets and the overlapping external archive were exposed during design. '
                'Generate paired signed rectangles and single-exclusion deletions at widths 3, 6 and 11 with '
                'heights width-1, width+1 and width+2. Validate the edited decisions using explicit independent '
                'models or a capacity core that omits one endpoint demand. Screen remaining controls with the '
                'older capacity and choice gates under their original allowances. These are constructed stress controls.')
    io.write(dest/'protocol.json', spec)
    for phase in ('catalog', *ARMS, 'replay', 'controls'):
        subprocess.run([sys.executable, '-m', __spec__.name, str(dest), phase], check=True)
    cp = io.bound(spec['parent'])
    assert all(io.sha(f)==h for f,h in io.bound(spec['parent_manifest'])['artifacts'].items())
    cp['source_fingerprints'].update(spec['sources'])
    cp.update(parent_checkpoint=spec['parent'], signed_proof_transfer={f.stem: io.binding(f) for f in sorted(dest.glob('*.json'))})
    io.write(dest/'checkpoint.json', cp)
    io.write(dest/'manifest.json', dict(artifacts={str(f):io.sha(f) for f in sorted(dest.rglob('*.json'))}))


if __name__ == '__main__':
    dest = Path(sys.argv[1])
    if len(sys.argv) == 2:
        run(dest)
    else:
        spec = io.load(dest/'protocol.json')
        assert all(io.sha(f)==h for f,h in spec['sources'].items())
        phase = sys.argv[2]
        if phase == 'catalog':
            catalog(dest, spec)
        elif phase == 'controls':
            controls(dest)
        elif phase in ('individual','representatives'):
            conditional(dest, spec, phase)
        elif phase in ARMS:
            build(dest, spec, phase)
        elif phase == 'replay':
            with patch.object(op, 'solve_cell', side_effect=AssertionError('cold search')), \
                 patch.object(op, 'rectangle', side_effect=AssertionError('cold recognition')), \
                 patch.object(op.capacity, 'discover', side_effect=AssertionError('cold matching')):
                replay(dest, spec)
        else:
            raise ValueError(phase)
