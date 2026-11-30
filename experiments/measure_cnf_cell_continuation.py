"""Continue checked neutral cuts, comparing reuse to fresh source restrictions."""
from collections import Counter
from pathlib import Path
import subprocess
import sys
from time import perf_counter
from unittest.mock import patch

from experiments import cnf_cell_continuation as op
from experiments import measure_cnf_neutral_cut as previous

cut, packed, io = previous.op, previous.packed, previous.io
panel = previous.prior.panel
ordinary = previous.prior.ordinary
PARENT = Path('experiments/results/cnf-neutral-cut')
HISTORY = ('resume', 'rescan', 'resume-raw')
ARMS = (*HISTORY, 'fresh-cut', 'fresh-cut-raw', 'fresh-plain')
DEPTH = 9


def indexed(records):
    return {r['id']:r for r in records['cases']}


def inputs(spec, historical):
    inherited = io.bound(spec['controls'])['additions']
    frozen = {n:(s,inc) for n,s,inc in ordinary.corpus(io.bound(spec['panel_protocol']))}
    unresolved = {n:s for n,(s,inc) in frozen.items() if inc['verdict']['answer'] is None and n not in inherited}
    if not historical:
        for n, source in unresolved.items():
            yield n, source, None
        return
    anchors = io.bound(spec['anchors'])['cases']
    parents = indexed(io.bound(spec['neutral']))
    for n,source,prefix,rec,proof,order in panel.contexts(spec, unresolved.keys()):
        entry = parents[n]
        receipt = io.bound(entry['certificate'])
        identity = panel.identity(source,prefix,rec)
        if receipt['identity'] != identity or identity != anchors[n]['source_prefix_proof']:
            raise ValueError('Mismatched source, prefix or history')
        yield n, source, (entry, receipt, proof, prefix, rec, order)


def cells_for_delta(table, inherited, selectors, meter):
    """Skip archived lanes before ordering/unpacking the survivors."""
    dead = table['dead']
    lane_count = 4 << len(table['cut'])
    for key in inherited:
        meter.visit('skip_archived_lane', 8)
        if type(key) is not str or len(key) > 2 or not key.isascii() or not key.isdecimal():
            raise ValueError('Invalid archived lane')
        lane = int(key)
        if lane >= lane_count or key != str(lane):
            raise ValueError('Invalid archived lane')
        bit = 1 << lane
        if bit & dead:
            raise ValueError('Archived tree overlaps a neutral exclusion')
        dead |= bit
    return cut.cells(dict(table,dead=dead), selectors, meter)


def merged(inherited, delta):
    if inherited.keys() & delta.keys():
        raise ValueError('Overlapping cell certificates')
    return {**inherited, **delta}


def charge_receipt(meter, entry, bundle):
    table = bundle['table']
    words = (entry['bytes']+7)//8
    logical = 8 + len(table['cut']) + 3*len(table['false_literals'])
    logical += sum(4+len(t) for t in bundle.get('closed_trees',{}).values())
    meter.reserve(words+logical)
    meter.visit('read_receipt', words+logical)


def check_assignment(source, answer, assumptions, meter):
    cut.checked_model(source, answer, meter)
    with cut.scratch(meter, 3*len(answer['names'])+4):
        values = dict(zip(answer['names'],answer['values'],strict=True))
        meter.visit('model_cell', len(values)+len(assumptions))
        if not all(values[abs(lit)] == (lit>0) for lit in assumptions):
            raise ValueError('Witness violates its cell')


def build(out, spec, arm):
    start = perf_counter()
    records = []
    for name,source,parent in inputs(spec,arm in HISTORY):
        tick = perf_counter()
        evidence = dict(source=ordinary.digest(source), axes=[], delta={})
        row = dict(id=name, cells_tried=0, completed_open={}, diagnostics=Counter())
        records.append(row)
        if parent:
            entry, receipt, proof, _, rec, _ = parent
            meter = packed.Meter(rec['diag']['stored'],entry['work'])
            meter.peak = max(meter.peak,entry['peak'])
            evidence['parent'] = entry['certificate']
        else:
            meter = packed.Meter()
        try:
            if parent:
                charge_receipt(meter,entry,receipt)
                table = receipt['table']
                evidence['axes'] = table['cut'] + list(reversed(proof['selectors']))
                inherited = {} if arm=='rescan' else receipt.get('closed_trees',{})
                choices = cells_for_delta(table,inherited,proof['selectors'],meter)
            else:
                evidence['axes'] = [] if arm=='fresh-plain' else op.source_axes(source,meter)
                choices = cut.source_cubes(evidence['axes'],meter)
            meter.reserve(8+len(evidence['axes']))
            raw = arm in ('resume-raw','fresh-cut-raw')
            solver = cut.SourceCompletion(source,meter) if raw else op.CellSolver(source,meter)
            for lane, assumptions in choices:
                row['cells_tried'] += 1
                diagnostics = Counter()
                if raw:
                    trace = []
                    with cut.scratch(meter,(1 << (DEPTH+1))-1):
                        model = solver.model(assumptions,DEPTH,trace)
                    if model is not None:
                        answer = op.Answer('sat',model)
                    elif None in trace:
                        answer = op.Answer('open')
                    else:
                        answer = op.Answer('unsat',trace)
                else:
                    answer = solver.complete(assumptions,DEPTH,diagnostics)
                    support = diagnostics.get('max_component_variables',0)
                    totals = row['diagnostics']
                    totals.update({k:v for k,v in diagnostics.items() if k!='max_component_variables'})
                    totals['max_component_variables'] = max(totals['max_component_variables'],support)
                if answer.verdict=='sat':
                    if not raw:
                        meter.reserve(4+2*len(answer.evidence['names']))
                    check_assignment(source,answer.evidence,assumptions,meter)
                    evidence.update(model=answer.evidence,model_cell=lane)
                    row['stop'] = 'sat'
                    break
                if answer.verdict=='open':
                    row['completed_open'][lane] = diagnostics
                else:
                    size = 4+len(answer.evidence)
                    meter.reserve(size)
                    meter.visit('retain_tree',size)
                    evidence['delta'][str(lane)] = answer.evidence
            else:
                row['stop'] = 'open' if row['completed_open'] else 'unsat'
        except packed.LimitReached as exc:
            row.update(stop=exc.resource,required=exc.required)
        if evidence['delta'] or 'model' in evidence or row['stop']=='unsat':
            dest = out/'certificates'/f'{arm}-{name}.json'
            io.write(dest,evidence)
            row.update(certificate=io.binding(dest),bytes=dest.stat().st_size)
        row.update(work=meter.work,peak=meter.peak,operations=dict(meter.counts),
                   new_trees=len(evidence['delta']),seconds=perf_counter()-tick)
    io.write(out/(arm+'.json'), dict(cases=records,seconds=perf_counter()-start,rss=io.rss()))


def checked_table(source, parent, meter):
    entry,receipt,proof,prefix,rec,order = parent
    charge_receipt(meter,entry,receipt)
    view = previous.input_view(source,prefix,rec,proof,order,meter)
    bank = cut.neutral_kernel(view,order[0])
    axes = cut.choose_cut(bank,meter)
    checked = cut.table(bank,axes,meter,checking=True)
    meter.visit('compare_table',6+len(axes)+3*len(checked['false_literals']))
    if not previous.same_table(checked,receipt['table']):
        raise ValueError('Unverified saved table')
    meter.visit('release_kernel',len(bank))
    meter.release(sum(4+len(c) for c in bank))
    return checked


def replay(out,spec):
    start = perf_counter()
    records = {}
    for arm in ARMS:
        entries = indexed(io.load(out/(arm+'.json')))
        for name,source,parent in inputs(spec,arm in HISTORY):
            row = entries[name]
            if 'certificate' not in row:
                continue
            tick = perf_counter()
            bundle = io.bound(row['certificate'])
            if bundle['source'] != ordinary.digest(source):
                raise ValueError('Wrong source')
            if parent and bundle['parent'] != parent[0]['certificate']:
                raise ValueError('Wrong cut reference')
            m = packed.Meter(parent[4]['diag']['stored'],parent[4]['diag']['work']) if parent else packed.Meter()
            result = {}
            try:
                size = (row['bytes']+7)//8
                m.reserve(size)
                m.visit('read_delta',size)
                table = checked_table(source,parent,m) if parent else None
                selectors = parent[2]['selectors'] if parent else []
                inherited = parent[1].get('closed_trees',{}) if parent and arm!='rescan' else {}
                combined = merged(inherited,bundle['delta'])
                m.visit('join_trees',len(combined))
                m.reserve(3*len(combined))
                pending = cut.verify_cover(source,bundle['axes'],combined,m,table_record=table,
                                           selectors=selectors,depth=DEPTH,partial=True)
                result.update(remaining=pending,
                              verdict='unsat' if not pending else 'partial')
                if 'model' in bundle:
                    lane = bundle['model_cell']
                    if lane not in pending:
                        raise ValueError('Witness outside the remaining cover')
                    choices = cut.cells(table,selectors,m) if table else cut.source_cubes(bundle['axes'],m)
                    facts = next(a for i,a in choices if i==lane)
                    check_assignment(source,bundle['model'],facts,m)
                    result['verdict'] = 'sat'
            except packed.LimitReached as exc:
                result = dict(verdict=exc.resource, required=exc.required)
            result.update(work=m.work,peak=m.peak,seconds=perf_counter()-tick)
            if 'model' in bundle:
                # A full source model also has a cheaper, history-independent replay.
                direct = packed.Meter()
                with cut.scratch(direct,4+2*len(bundle['model']['names'])):
                    cut.checked_model(source,bundle['model'],direct)
                result['direct_model'] = dict(work=direct.work,peak=direct.peak)
            records.setdefault(name,{})[arm] = result
    io.write(out/'replay.json',dict(cases=records,seconds=perf_counter()-start,rss=io.rss()))


def audit(out,spec):
    start = perf_counter()
    decisions = io.load(out/'replay.json')['cases']
    parents = {}
    for n,source,parent in inputs(spec,True):
        entry,receipt,proof,prefix,rec,order = parent
        _, branches = ordinary.four.check(source,prefix,proof)
        table = receipt['table']
        exclusions, implied = 0, Counter()
        for w,branch in enumerate(branches):
            rows = [c for c in branch if len(c)<=4 and all(abs(l)!=order[0] for l in c)]
            for j,assumptions in cut.source_cubes(table['cut'],packed.Meter()):
                lane = (w << len(table['cut']))+j
                facts = previous.scalar_cell(rows,assumptions)
                if facts is None:
                    exclusions |= 1 << lane
                else:
                    for lit in facts:
                        implied[-lit] |= 1 << lane
        if exclusions!=table['dead'] or dict(implied)!=dict(table['false_literals']):
            raise ValueError('Scalar history reconstruction differs')
        parents[n] = parent
    additions, leaves, remaining, symmetry = {}, Counter(), [], {}
    entries = {arm:indexed(io.load(out/(arm+'.json'))) for arm in ARMS}
    for n,source,_ in inputs(spec,False):
        checked = set()
        for arm in ARMS:
            row = entries[arm].get(n,{})
            if 'certificate' not in row:
                continue
            bundle = io.bound(row['certificate'])
            parent = parents.get(n) if arm in HISTORY else None
            table = parent[1]['table'] if parent else None
            inherited = parent[1].get('closed_trees',{}) if parent and arm!='rescan' else {}
            trees = merged(inherited,bundle['delta'])
            leaves[arm] += previous.scalar_trees(source,dict(axes=bundle['axes'],closed_trees=trees,table=table))
            answer = decisions[n][arm]['verdict']
            if 'model' in bundle:
                assert cut.witness.check(source,bundle['model'])['answer']
            if answer in ('sat','unsat'):
                assert answer==row['stop']
                checked.add(answer)
        if len(checked)>1:
            raise ValueError('Contradictory route verdicts')
        if checked:
            additions[n] = checked.pop()
        else:
            remaining.append(n)
            result = decisions.get(n,{}).get('fresh-cut',{})
            if result.get('verdict')=='partial':
                certificate = entries['fresh-cut'][n]['certificate']
                axes = io.bound(certificate)['axes']
                tick = perf_counter()
                action = op.column_orbits(source,axes,result['remaining'])
                if action is not None:
                    symmetry[n] = dict(**action,certificate=certificate,seconds=perf_counter()-tick)
    prior = io.bound(spec['controls'])['portfolio']
    counts = Counter(additions.values())
    io.write(out/'controls.json',dict(additions=additions,remaining=remaining,checked_conflict_leaves=leaves,
             open_cut_symmetries=symmetry,
             portfolio=dict(sat=prior['sat']+counts['sat'],unsat=prior['unsat']+counts['unsat'],
                            open=prior['open']-len(additions)),seconds=perf_counter()-start,rss=io.rss()))


def run(out):
    out.mkdir()
    (out/'certificates').mkdir()
    old = io.load(PARENT/'protocol.json')
    paths = ('experiments/cnf_cell_continuation.py','experiments/measure_cnf_cell_continuation.py',
             'solver/test_cnf_cell_continuation.py')
    spec = {k:old[k] for k in ('panel_protocol','panel_cases','anchors','limits')}
    spec.update(parent=io.binding(PARENT/'checkpoint.json'),parent_manifest=io.binding(PARENT/'manifest.json'),
                controls=io.binding(PARENT/'controls.json'),neutral=io.binding(PARENT/'neutral.json'),
                sources={f:io.sha(f) for f in paths}, depth=DEPTH,
                design='Resume missing live cells at depth nine, peeling and splitting by residual variable incidence. '
                'Compare replaying all live cells, continuing with the raw searcher and fresh source starts with '
                'and without a six-variable cut. The raw fresh-cut control has the same axes and branch depth. '
                'Carry old discovery and high water forward. Retain checked disjoint refutations even on budget stops. '
                'Pilot cases were edit-e029 and renamed-e009. Discovery and replay have separate work budgets. '
                'A post hoc audit tests global column permutations of disjoint positive triples on unresolved '
                'fresh cuts with verified partial covers. This diagnostic contributes no verdicts.')
    io.write(out/'protocol.json',spec)
    for phase in (*ARMS,'replay','audit'):
        subprocess.run([sys.executable,'-m',__spec__.name,str(out),phase],check=True)
    cp = io.bound(spec['parent'])
    assert all(io.sha(f)==h for f,h in io.bound(spec['parent_manifest'])['artifacts'].items())
    cp['source_fingerprints'].update(spec['sources'])
    cp.update(parent_checkpoint=spec['parent'],cell_continuation={f.stem:io.binding(f) for f in sorted(out.glob('*.json'))})
    io.write(out/'checkpoint.json',cp)
    io.write(out/'manifest.json',dict(artifacts={str(f):io.sha(f) for f in sorted(out.rglob('*')) if f.is_file()}))


if __name__=='__main__':
    dest = Path(sys.argv[1])
    if len(sys.argv)==2:
        run(dest)
    else:
        spec = io.load(dest/'protocol.json')
        assert all(io.sha(f)==h for f,h in spec['sources'].items())
        phase = sys.argv[2]
        if phase in ARMS:
            build(dest,spec,phase)
        elif phase=='replay':
            with patch.object(cut,'propagate',side_effect=AssertionError('cold discovery')), \
                 patch.object(op.CellSolver,'complete',side_effect=AssertionError('cold solve')), \
                 patch.object(cut.SourceCompletion,'model',side_effect=AssertionError('cold search')):
                replay(dest,spec)
        elif phase=='audit':
            audit(dest,spec)
        else:
            raise ValueError(phase)
