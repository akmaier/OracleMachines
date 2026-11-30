"""Reproduce the neutral-cut experiment on the frozen four-selector-world panel."""
from collections import Counter
from pathlib import Path
import subprocess
import sys
from time import perf_counter
from unittest.mock import patch

from experiments import cnf_neutral_cut as op
from experiments import measure_cnf_parent_history_projection as prior

io, packed = prior.io, prior.packed
PARENT = Path('experiments/results/cnf-parent-history-projection')
ARMS = ('neutral', 'matched', 'source-cut', 'plain', 'plain-nine')


def input_view(source, prefix, rec, proof, order, meter):
    state, _ = prior.ordinary.four.root(source, prefix, proof['selectors'], packed.Limits())
    return prior.history.HistoryView(state.bank, proof['steps'], order, meter)


def solve_cells(source, choices, depth, row, meter, *, keep_partial=False):
    engine = op.SourceCompletion(source, meter)
    row.update(cells_tried=0,source_closed=0,source_open=0)
    trees, retained = {}, 0
    for cell, assumptions in choices:
        row['cells_tried'] += 1
        earlier = meter.counts['open_at_depth']
        trace = [] if trees is not None else None
        with op.scratch(meter, (1 << (depth+1)) - 1 if trace is not None else 0):
            candidate = engine.model(assumptions, depth, trace)
        if candidate is not None:
            if not op.checked_model(source, candidate, meter):
                raise ValueError('Source witness failed')
            assignment = dict(zip(candidate['names'],candidate['values'],strict=True))
            assert all(assignment[abs(l)] == (l>0) for l in assumptions)
            meter.release(retained)
            row['model_cell'] = cell
            return {'model': candidate}
        open_cell = meter.counts['open_at_depth'] != earlier
        row['source_open' if open_cell else 'source_closed'] += 1
        if trees is None:
            continue
        meter.visit('retain_tree', 1 + len(trace))
        if open_cell:
            if not keep_partial:
                meter.release(retained)
                trees, retained = None, 0
        else:
            size = 3 + len(trace)
            meter.reserve(size)
            retained += size
            trees[str(cell)] = trace
    if row['source_open']:
        return {'closed_trees':trees} if keep_partial and trees else {}
    return {'trees': trees}


def build(out, spec, arm):
    start = perf_counter()
    anchors = io.bound(spec['anchors'])['cases']
    records = []
    for name, source, prefix, rec, proof, order in prior.panel.contexts(spec):
        tick = perf_counter()
        row = dict(id=name)
        records.append(row)
        assert prior.panel.identity(source, prefix, rec) == anchors[name]['source_prefix_proof']
        d = rec['diag']
        meter = packed.Meter() if arm in ('plain', 'plain-nine', 'source-cut') else packed.Meter(d['stored'], d['work'])
        bundle = dict(identity=anchors[name]['source_prefix_proof'])
        try:
            axes = []
            if arm in ('plain', 'plain-nine'):
                choices = [(0, ())]
            elif arm == 'source-cut':
                axes = op.source_axes(source, meter)
                choices = op.source_cubes(axes, meter)
            else:
                view = input_view(source, prefix, rec, proof, order, meter)
                bank = op.neutral_kernel(view, order[0])
                cut = op.choose_cut(bank, meter)
                if arm == 'neutral':
                    record = op.table(bank, cut, meter)
                    bundle['table'] = record
                else:
                    record = dict(cut=cut, dead=0, false_literals=[])
                row.update(kernel=len(bank), cut=cut, cells=4 << len(cut),
                           closed=record['dead'].bit_count(), table_work=meter.work, table_peak=meter.peak)
                meter.visit('release_kernel', len(bank))
                meter.release(sum(4 + len(c) for c in bank))
                del bank
                axes = cut + list(reversed(proof['selectors']))
                choices = op.cells(record, proof['selectors'], meter)
            depth = spec['depth'] + 6 if arm == 'plain-nine' else spec['depth']
            result = solve_cells(source, choices, depth, row, meter, keep_partial=arm=='neutral')
            bundle.update(result)
            if 'model' in result:
                row['stop'] = 'sat'
            else:
                row['stop'] = 'unsat' if 'trees' in result else 'open'
                if result:
                    bundle['axes'] = axes
        except packed.LimitReached as exc:
            row.update(stop=exc.resource, required=exc.required)
        if len(bundle) > 1:
            artifact = out/'certificates'/f'{arm}-{name}.json'
            io.write(artifact, bundle)
            row['certificate'] = io.binding(artifact)
            row['bytes'] = artifact.stat().st_size
        row.update(work=meter.work, peak=meter.peak, operations=dict(meter.counts), seconds=perf_counter()-tick)
    io.write(out/(arm+'.json'), dict(cases=records, seconds=perf_counter()-start, rss=io.rss()))


def same_table(expected, received):
    if type(received) is not dict or received.keys()!=expected.keys() or type(received['dead']) is not int:
        return False
    return (type(received['cut']) is list and all(type(n) is int for n in received['cut'])
            and type(received['false_literals']) is list
            and all(type(pair) is list and len(pair)==2 and all(type(v) is int for v in pair)
                    for pair in received['false_literals']) and received==expected)


def replay(out, spec):
    start = perf_counter()
    inputs = {arm:{r['id']:r for r in io.load(out/(arm+'.json'))['cases']} for arm in ARMS}
    anchors = io.bound(spec['anchors'])['cases']
    rows = []
    for name, source, prefix, rec, proof, order in prior.panel.contexts(spec):
        tick = perf_counter()
        identity = prior.panel.identity(source, prefix, rec)
        assert identity == anchors[name]['source_prefix_proof']
        row = dict(id=name, decisions={})
        rows.append(row)
        for arm in ARMS:
            entry = inputs[arm][name]
            if 'certificate' not in entry:
                continue
            verified_at = perf_counter()
            bundle = io.bound(entry['certificate'])
            assert bundle['identity'] == identity
            d = rec['diag']
            meter = packed.Meter(d['stored'], d['work']) if arm=='neutral' else packed.Meter()
            verified = None
            try:
                if arm == 'neutral':
                    supplied = bundle['table']
                    meter.reserve(6 + len(supplied['cut']) + 3*len(supplied['false_literals']))
                    view = input_view(source, prefix, rec, proof, order, meter)
                    bank = op.neutral_kernel(view, order[0])
                    cut = op.choose_cut(bank, meter)
                    verified = op.table(bank, cut, meter, checking=True)
                    meter.visit('compare_table', 6 + len(cut) + 3*len(verified['false_literals']))
                    if not same_table(verified, supplied):
                        raise ValueError('False neutral table')
                    meter.visit('release_kernel', len(bank))
                    meter.release(sum(4 + len(c) for c in bank))
                    del bank
                    row['table_verified'] = True
                if 'model' in bundle:
                    op.checked_model(source, bundle['model'], meter)
                    verdict = 'sat'
                elif 'trees' in bundle or 'closed_trees' in bundle:
                    partial = 'closed_trees' in bundle
                    pending = op.verify_cover(source, bundle['axes'], bundle['closed_trees' if partial else 'trees'],
                                              meter, table_record=verified, selectors=proof['selectors'],
                                              depth=spec['depth'] + (6 if arm=='plain-nine' else 0), partial=partial)
                    if arm == 'neutral':
                        row['remaining_cells'] = pending
                    verdict = 'partial' if pending else 'unsat'
                else:
                    verdict = 'table'
            except packed.LimitReached as exc:
                verdict = exc.resource
            row['decisions'][arm] = dict(verdict=verdict,work=meter.work,peak=meter.peak,
                                         seconds=perf_counter()-verified_at)
        row['seconds'] = perf_counter()-tick
    io.write(out/'replay.json', dict(cases=rows, seconds=perf_counter()-start, rss=io.rss()))


def scalar_cell(clauses, initial):
    """Literal-set unit closure, independent of both word-parallel implementations."""
    facts = set(initial)
    while True:
        size = len(facts)
        for clause in clauses:
            if facts.intersection(clause):
                continue
            left = [l for l in clause if -l not in facts]
            if not left:
                return None
            if len(left) == 1:
                facts.add(left[0])
        if len(facts) == size:
            return facts


def scalar_trees(source, bundle):
    """Replay every stored path in ordinary signed literals without the packed search."""
    table = bundle.get('table')
    trees = bundle.get('trees', bundle.get('closed_trees'))
    axes = bundle['axes']
    live = {i for i in range(1 << len(axes)) if table is None or not table['dead'] & (1 << i)}
    ids = {int(k) for k in trees}
    assert ids <= live and ('trees' not in bundle or ids == live)
    clauses = [frozenset(c) for c in source if not any(-l in c for l in c)]
    leaves = 0
    for lane in sorted(ids):
        path = [n if lane & (1 << j) else -n for j,n in enumerate(axes)]
        if table is not None:
            path.extend(-l for l,mask in table['false_literals'] if mask & (1 << lane))
        stack = [path]
        for token in trees[str(lane)]:
            facts = stack.pop()
            if token:
                stack.extend((facts+[-token],facts+[token]))
            else:
                assert scalar_cell(clauses, facts) is None
                leaves += 1
        assert not stack
    return leaves


def audit(out, spec):
    start = perf_counter()
    arms = {arm:{r['id']:r for r in io.load(out/(arm+'.json'))['cases']} for arm in ARMS}
    checked = {r['id']:r for r in io.load(out/'replay.json')['cases']}
    summaries = {}
    for name, source, prefix, rec, proof, order in prior.panel.contexts(spec):
        # Full historical replay and literal-level controls are timed separately.
        _, branches = prior.ordinary.four.check(source, prefix, proof)
        leaves = {}
        for arm in ARMS:
            entry = arms[arm][name]
            if entry['stop'] == 'sat':
                candidate = io.bound(entry['certificate'])['model']
                assert op.witness.check(source, candidate)['answer']
            if 'certificate' in entry:
                bundle = io.bound(entry['certificate'])
                if 'trees' in bundle or 'closed_trees' in bundle:
                    leaves[arm] = scalar_trees(source, bundle)
        entry = arms['neutral'][name]
        if 'certificate' not in entry:
            continue
        record = io.bound(entry['certificate'])['table']
        cut = record['cut']
        split = 1 << len(cut)
        closed, forces, per_world = 0, Counter(), []
        for w, branch in enumerate(branches):
            clauses = [c for c in branch if len(c) <= 4 and all(abs(l)!=order[0] for l in c)]
            cell_stats = []
            for lane in range(split):
                given = [n if lane & (1 << j) else -n for j,n in enumerate(cut)]
                facts = scalar_cell(clauses, given)
                bit = 1 << (w*split + lane)
                if facts is None:
                    closed |= bit
                    continue
                for lit in facts:
                    forces[-lit] |= bit
                # Unguarded same-sign parent tails after applying all proved literals,
                # deduplicated and reduced by literal-set containment in this cell.
                sides = [set(), set()]
                for c in branch:
                    if facts.intersection(c):
                        continue
                    for side, sign in zip(sides, (order[0], -order[0]), strict=True):
                        if sign in c:
                            side.add(frozenset(l for l in c if l!=sign and -l not in facts))
                sizes = []
                for side in sides:
                    minima = []
                    for tail in sorted(side, key=len):
                        if not any(smaller <= tail for smaller in minima):
                            minima.append(tail)
                    sizes.append(len(minima))
                cell_stats.append(dict(lane=lane, fixed=len(facts), parents=sizes, product=sizes[0]*sizes[1]))
            per_world.append(cell_stats)
        assert closed == record['dead'] and dict(record['false_literals']) == forces
        summaries[name] = dict(cells=4*split, closed=closed.bit_count(), worlds=per_world, checked_conflict_leaves=leaves,
                               sum_products=sum(c['product'] for world in per_world for c in world))
    corpus = list(prior.ordinary.corpus(io.bound(spec['panel_protocol'])))
    before = Counter(inc['verdict']['answer'] for _,_,inc in corpus)
    additions = {}
    for name, row in checked.items():
        decisions = {d['verdict'] for d in row['decisions'].values()} & {'sat','unsat'}
        if decisions:
            assert len(decisions)==1
            additions[name] = decisions.pop()
    assert all(inc['verdict']['answer'] is None for n,_,inc in corpus if n in additions)
    counts = Counter(additions.values())
    io.write(out/'controls.json', dict(cases=summaries, additions=additions,
             portfolio=dict(sat=before[True]+counts['sat'], unsat=before[False]+counts['unsat'],
                            open=before[None]-len(additions)),
             seconds=perf_counter()-start, rss=io.rss()))


def run(out):
    out.mkdir()
    (out/'certificates').mkdir()
    old = io.load(PARENT/'protocol.json')
    paths = ('experiments/cnf_neutral_cut.py', 'experiments/measure_cnf_neutral_cut.py',
             'solver/test_cnf_neutral_cut.py')
    spec = {k:old[k] for k in ('anchors','panel_protocol','panel_cases')}
    spec.update(parent=io.binding(PARENT/'checkpoint.json'), parent_manifest=io.binding(PARENT/'manifest.json'),
                sources={f:io.sha(f) for f in paths}, limits=vars(packed.Limits()), depth=3,
                design='Use up to four boundary variables ranked on width-four pivot-neutral clauses. '
                'Compare three additional source decisions per search path with and without the neutral '
                'table on matched cuts, on six independently ranked source variables, and from the unconditioned source at depths three and nine. Width and depth were piloted '
                'on e005 and e027. Evaluate all 29 frozen cuts. Check models on the raw input and verify a complete conflict tree for every surviving cell before accepting UNSAT.')
    io.write(out/'protocol.json', spec)
    for phase in (*ARMS, 'replay', 'audit'):
        subprocess.run([sys.executable,'-m',__spec__.name,str(out),phase],check=True)
    cp = io.bound(spec['parent'])
    assert all(io.sha(f)==h for f,h in io.bound(spec['parent_manifest'])['artifacts'].items())
    cp['source_fingerprints'].update(spec['sources'])
    cp.update(parent_checkpoint=spec['parent'], neutral_cut={f.stem:io.binding(f) for f in sorted(out.glob('*.json'))})
    io.write(out/'checkpoint.json',cp)
    io.write(out/'manifest.json',dict(artifacts={str(f):io.sha(f) for f in sorted(out.rglob('*')) if f.is_file()}))


if __name__ == '__main__':
    path = Path(sys.argv[1])
    if len(sys.argv) == 2:
        run(path)
    else:
        spec = io.load(path/'protocol.json')
        assert all(io.sha(f)==h for f,h in spec['sources'].items())
        phase = sys.argv[2]
        if phase in ARMS:
            build(path,spec,phase)
        elif phase == 'replay':
            with patch.object(op,'propagate',side_effect=AssertionError('cold discovery')), \
                 patch.object(op.SourceCompletion,'model',side_effect=AssertionError('cold search')):
                replay(path,spec)
        elif phase == 'audit':
            audit(path,spec)
        else:
            raise ValueError(phase)
