"""Recognition of the frozen repair rule under changes of presentation.

Frozen rule: iterated cycle repair with reverse-delete
(claude_repair_compose.iterated_route), i.e. completed templates where each
contradictory parity walk sets aside one labelled type, followed by
re-admission of every set-aside type the final system tolerates; the router's
strong/weak bounds and its previous portfolio as fallback are unchanged.

Panels (ten CPU seconds per input, trial(..., cutoff=True)):
  A. Guarded inputs under three UNSEEN signed renamings with clause and
     literal shuffles (presentation seeds 20261210, 31337, 4242; none used
     elsewhere in the project for these generators):
       * depth at fixed width 3: optional_layer nesting depth 1, 2, 3;
       * width at fixed depth 1: essential_family(cube seed, 4, width) for
         widths 3, 4, 5;
       * the paired-defect family essential_family(..., r=8, paired_defects=True);
     both verdicts. Each failure is attributed: `recognition` (no layer
     certificate: completion still contradictory after repair, or structure
     not recognised), `solving` (certificate replays but both bounds are
     inconclusive and the fallback declines), or `budget`. Peak state counts
     are recorded: demand types and conflict edges in the largest group,
     parity systems solved, set-asides.
  B. Regression on the archived paired-renaming controls (72 targets: 36
     archived shuffled two-per-row + 36 reshuffled). Their original limits are
     2,000,000 operations and 200,000 live words per query. The frozen rule is
     run on each raw target; recorded: its outcome, the literals it scans before
     declining (charged as one operation each) and the words it holds (one per
     stored literal), against the archived spare budget of the paired-renaming
     probe on that query.

Run from the repository root: python3 -m experiments.claude_presentation_robustness
Written by Opus (Claude Opus 5.5) for todo.md task "Test recognition under changes of presentation".
"""
from collections import Counter
from itertools import product
import json
import time

import experiments.cnf_two_center_router as R
import experiments.claude_repair_compose as X
from experiments.measure_cnf_completed_templates import essential_family, optional_layer
from experiments.measure_cnf_one_bit_bounds import CUBE, oracle, presentation, source_hash
from experiments.measure_cnf_one_type_repair import trial

UNSEEN = (20261210, 31337, 4242)


def attribute(source, sat):
    """Run the frozen rule and attribute any failure."""
    result = trial(source, sat, X.iterated_route, cutoff=True)
    w = result['work']
    cnf = R.physical_normalize(source, Counter())
    rec = Counter()
    with X.patched():
        cert = R.discover(cnf, rec, completion=True)
    if result['status'] == 'decided':
        kind = 'decided'
    elif result['status'] == 'budget':
        kind = 'budget'
    elif cert is None:
        kind = 'recognition'
    else:
        kind = 'solving'
    return dict(status=result['status'], answer=result['answer'], attribution=kind,
                cpu_seconds=result['cpu_seconds'], fallbacks=w['previous_fallbacks'],
                peak_group_types=rec['bound_peak_group_types'], peak_group_edges=rec['bound_peak_group_edges'],
                parity_systems=rec['residual_systems_solved'] + rec['minimize_solves'],
                set_asides=rec['set_asides'], contradictions=rec['completion_contradictions'],
                recognition_failed=rec['repair_failed'])


def guarded_panel():
    rows = []
    for sat in (True, False):
        families = []
        raw = [(1,)] if sat else [(1,), (-1,)]
        for depth in (1, 2, 3):
            raw = optional_layer(raw)
            families.append(('depth', depth, raw))
        for width in (3, 4, 5):
            cube = list(product(*[(i, -i) for i in range(1, width + 1)]))
            base, _ = essential_family(cube[1:] if sat else cube, 4, width)
            families.append(('width', width, base))
        base, _ = essential_family([] if sat else CUBE, 8, paired_defects=True)
        families.append(('paired_defects_r8', 8, base))
        for axis, size, base in families:
            for seed in UNSEEN:
                source, _ = presentation(base, seed)
                cnf = R.physical_normalize(source, Counter())
                assert oracle(cnf) == sat
                row = dict(axis=axis, size=size, sat=sat, shuffle=seed, clauses=len(base),
                           sha256=source_hash(cnf), **attribute(source, sat))
                rows.append(row)
                print(json.dumps({k: row[k] for k in ('axis', 'size', 'sat', 'shuffle', 'status',
                                                      'attribution', 'cpu_seconds', 'peak_group_types',
                                                      'parity_systems', 'set_asides')}), flush=True)
    return rows


def paired_renaming_panel():
    from experiments import measure_cnf_paired_renaming as M
    from experiments.measure_cnf_paired_renaming import io, targets
    spec = io.load(M.Path('experiments/results/cnf-paired-renaming/protocol.json'))
    archived = io.load(M.Path('experiments/results/cnf-paired-renaming/build.json'))['cases']
    limits = spec['limits']
    rows = []
    for key, original, raw, mapping, expected, old in targets(spec):
        rec = archived[key]
        t0 = time.process_time()
        work = Counter()
        cnf = R.physical_normalize(raw, work)
        with X.patched():
            cert = R.discover(cnf, work, completion=True)
        literals = sum(map(len, raw))
        route = trial(raw, expected == 'sat', X.iterated_route, cutoff=True)
        rows.append(dict(target=key, expected=expected, archived_verdict=rec.get('verdict'),
                         archived_work=rec.get('work'), archived_peak=rec.get('peak'),
                         spare_operations=limits['work'] - rec['work'] if 'work' in rec else None,
                         spare_words=limits['storage'] - rec['peak'] if 'peak' in rec else None,
                         recognition=('declined' if cert is None else 'certificate'),
                         recognition_literals=literals, recognition_seconds=round(time.process_time() - t0, 3),
                         frozen_route=route['status'], frozen_answer=route['answer'],
                         frozen_cpu_seconds=route['cpu_seconds']))
    return rows, limits


def main():
    guarded = guarded_panel()
    pr, limits = paired_renaming_panel()
    over_ops = [r for r in pr if r['spare_operations'] is not None and r['recognition_literals'] > r['spare_operations']]
    over_words = [r for r in pr if r['spare_words'] is not None and r['recognition_literals'] > r['spare_words']]
    summary = dict(
        guarded=dict(Counter((r['axis'], r['sat'], r['attribution']) for r in guarded).items()),
        paired_renaming=dict(
            targets=len(pr),
            archived_verified=sum(r['archived_verdict'] in ('sat', 'unsat') for r in pr),
            recognition_declined=sum(r['recognition'] == 'declined' for r in pr),
            frozen_route=dict(Counter(r['frozen_route'] for r in pr)),
            frozen_decisions_wrong=sum(r['frozen_answer'] is not None and r['frozen_answer'] != (r['expected'] == 'sat')
                                       for r in pr),
            recognition_literals_max=max(r['recognition_literals'] for r in pr),
            min_spare_operations=min(r['spare_operations'] for r in pr if r['spare_operations'] is not None),
            min_spare_words=min(r['spare_words'] for r in pr if r['spare_words'] is not None),
            would_exceed_operation_limit_if_charged_first=len(over_ops),
            would_exceed_word_limit_if_charged_first=len(over_words)),
        limits=limits)
    summary['guarded'] = {f'{a}|{"SAT" if s else "UNSAT"}|{k}': v for (a, s, k), v in summary['guarded'].items()}
    print(json.dumps(dict(summary=summary, guarded=guarded, paired_renaming=pr), indent=1, default=str))


if __name__ == '__main__':
    main()
