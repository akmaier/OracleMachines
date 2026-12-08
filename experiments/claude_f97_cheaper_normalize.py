"""F97: cheaper normalization of assembled kernels.

F95: physical_normalize is about half of F92's split. For every surviving
cover of F95's 27 refutations (F76's 18 g = 10, F83's 9 decided family-2),
with kernels assembled as in F90 (raw clause list in block order):
  * baseline: N0 = physical_normalize(raw), then strong_unsat's tail (further
    discover / replay layers, then the selector) on N0;
  * lever 2 (dedup): N2 = physical_normalize(list(dict.fromkeys(raw)));
    N2 must equal N0, and its normalization time is compared;
  * lever 1 (skip): the tail run directly on the raw list (no first
    normalization); its verdict must equal the baseline's.
Recorded: equality counts, verdicts, CPU per kernel for normalization and
tails, raw vs deduplicated clause counts.

Run from the repository root: python3 -m experiments.claude_f97_cheaper_normalize
Written by Opus (Claude Opus 5.5) for todo.md task F97.
"""
from collections import Counter
import json
from pathlib import Path
from time import process_time

import experiments.claude_f42_pinned_anchor as F42
import experiments.claude_f58_replay_prefix as F58
import experiments.claude_f90_incremental_kernels as F90
import experiments.claude_repair_compose as X
import experiments.cnf_two_center_router as R
from experiments.claude_a1_repair_verdict import FORCE, forced_complete

OUT = Path('experiments/results/claude-f97-cheaper-normalize')


def raw_assemble(prep, combo):
    pt, val = prep['pt'], prep['val']
    look = lambda s: val[(pt[s][0], combo[pt[s][0]]) if s in pt else (None, None)][s]
    out = []
    for active, enabled in prep['blocks']:
        if active:
            vals = [look(s) for s in enabled]
            eligible = [d for d, x in vals if not x]
            if all(eligible):
                out.append(tuple(eligible))
    return out


def tail(strong, ports):
    w = Counter()
    with X.patched():
        R.complete_template = forced_complete
        FORCE['ports'] = ports
        while True:
            c2 = R.discover(strong, w, completion=True)
            if c2 is None:
                break
            strong = R.replay(strong, c2, w, completion=True).strong
        answer, _ = R.selector_route(strong, w, conflicts=True)
    return answer


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    import experiments.claude_f80_second_family as F80
    import experiments.claude_f93_union as F93
    t10 = {f"g10_{r['name'].split('_')[1]}": r['truth']
           for r in json.loads(Path('experiments/results/claude-f76-ten-groups/run.json').read_text())['rows']}
    dec2 = {r['name'] for r in json.loads(Path('experiments/results/claude-f83-reduced-cap/run.json').read_text())['family2']
            if r['status'] == 'decided'}
    cases = [('g10', x) for x in F93.ten_group_inputs() if not t10[x['name']]]
    cases += [('family2', x) for x in F80.inputs() if x['name'] in dec2]
    agg = {}
    for g, x in cases:
        cnf = R.physical_normalize(x['raw'], Counter())
        with F42.both_sides(), F58.hoisted():
            prep = F90.prepare(cnf)
            a = agg.setdefault(g, Counter())
            for combo in prep['live']:
                ports = prep['ports_of'](combo)
                raw = raw_assemble(prep, combo)
                t0 = process_time()
                n0 = R.physical_normalize(raw, Counter())
                t1 = process_time()
                dd = list(dict.fromkeys(raw))
                n2 = R.physical_normalize(dd, Counter())
                t2 = process_time()
                v0 = tail(n0, ports)
                t3 = process_time()
                v1 = tail(tuple(raw), ports)
                t4 = process_time()
                a['kernels'] += 1
                a['raw_clauses'] += len(raw)
                a['dedup_clauses'] += len(dd)
                a['n2_equal'] += n2 == n0
                a['verdict_base_false'] += v0 is False
                a['skip_same_verdict'] += v1 == v0
                a['norm_s'] += t1 - t0
                a['norm_dedup_s'] += t2 - t1
                a['tail_s'] += t3 - t2
                a['tail_raw_s'] += t4 - t3
        a['inputs'] += 1
    summary = {}
    for g, a in agg.items():
        k = a['kernels']
        summary[g] = dict(inputs=a['inputs'], kernels=k, n2_equal=a['n2_equal'], skip_same_verdict=a['skip_same_verdict'],
                          base_refuted=a['verdict_base_false'],
                          mean_raw_clauses=round(a['raw_clauses'] / k, 1), mean_dedup_clauses=round(a['dedup_clauses'] / k, 1),
                          ms_per_kernel={key: round(1000 * a[key] / k, 3) for key in ('norm_s', 'norm_dedup_s', 'tail_s', 'tail_raw_s')})
    (OUT / 'run.json').write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
