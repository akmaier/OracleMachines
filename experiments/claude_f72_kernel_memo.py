"""F72: kernel-hash memo in the split's strong_unsat.

F71: in g9_39 only 256 of 512 strong kernels are distinct (one group's cover
never changes the kernel); the other g = 9 refutations have 13-113 distinct
kernels after F66's pruning. memo_strong_unsat is F16.strong_unsat with one
change: after the first strong layer is built, its (already normalized)
clause list is looked up in a per-split table keyed by the CNF object and
the clause tuple; on a hit the stored verdict is returned and the further
discover/replay layers and the selector are skipped. Equal kernels have
equal verdicts (the remaining computation is a deterministic function of
the kernel), so the split's verdict is unchanged.
Measured on F62's 10 g = 9 refutations: F70's group step (F66 pruning +
backtracking state search, F58's hoisted replay, cap 512) with and without
the memo; and F62's 40 g = 9 inputs through the production route with
F66 + F70 + F72 at 10 s.

Run from the repository root: python3 -m experiments.claude_f72_kernel_memo
Written by Opus (Claude Opus 5.5) for todo.md task F72.
"""
from collections import Counter
from contextlib import contextmanager
import json
from pathlib import Path

import experiments.claude_f16_union as F16
import experiments.claude_f70_state_search as F70
import experiments.claude_repair_compose as X
import experiments.cnf_two_center_router as R
from experiments.claude_a1_repair_verdict import FORCE, forced_complete

OUT = Path('experiments/results/claude-f72-kernel-memo')
ORIGINAL_STRONG_UNSAT = F16.strong_unsat
MEMO = {}


def memo_strong_unsat(cnf, cover_ports, work):
    FORCE['ports'] = cover_ports
    with X.patched():
        R.complete_template = forced_complete
        cert = R.discover(cnf, work, completion=True)
        if cert is None:
            return False
        layer = R.replay(cnf, cert, work, completion=True)
        strong = layer.strong
        key = (id(cnf), tuple(map(tuple, strong)))
        hit = MEMO.get(key)
        if hit is not None and hit[0] is cnf:
            work['f72_kernels_reused'] += 1
            work['split_kernels_solved'] += 1
            return hit[1]
        while True:
            c2 = R.discover(strong, work, completion=True)
            if c2 is None:
                break
            strong = R.replay(strong, c2, work, completion=True).strong
        answer, _ = R.selector_route(strong, work, conflicts=True)
    work['split_kernels_solved'] += 1
    MEMO[key] = (cnf, answer is False)
    return answer is False


@contextmanager
def kernel_memo():
    F16.strong_unsat = memo_strong_unsat
    MEMO.clear()
    try:
        yield
    finally:
        F16.strong_unsat = ORIGINAL_STRONG_UNSAT
        MEMO.clear()


def with_memo(fn):
    def run(raw, work):
        with kernel_memo():
            return fn(raw, work)
    return run


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    import experiments.claude_f66_partial_pruning as F66
    import experiments.claude_f69_state_enumeration as F69
    from experiments.measure_cnf_one_type_repair import trial
    rows = []
    step = F66.capped(F70.state_step, 512)
    for x in F69.nine_group_unsat():
        a0, c0, w0 = F66.timed(step, x['raw'])
        a1, c1, w1 = F66.timed(with_memo(step), x['raw'])
        rows.append(dict(name=x['name'], verdicts=[a0, a1], cpu_f70=c0, cpu_f72=c1,
                         kernels=w1['split_kernels_solved'], reused=w1['f72_kernels_reused'], pruned=w1['split_pruned']))
        print(json.dumps(rows[-1]), flush=True)
    import experiments.claude_f62_nine_groups as F62
    import random
    from experiments.claude_f18_many_groups import base
    from experiments.claude_f30_cover_counts import tables as cross_tables
    from experiments.claude_r4_coupled_guards import add_table
    truth = {r['name']: r['truth'] for r in json.loads((F62.OUT / 'run.json').read_text())['rows']}
    rng = random.Random(F62.SEED)
    raw0, ports = base(F62.G)
    prod = []
    route = with_memo(F70.route_with(F70.state_step, 512))
    for n in range(F62.N):
        tset = cross_tables(rng, F62.G)
        raw = list(raw0)
        for i, x, j, y in tset:
            raw = add_table(raw, [ports[i][x], ports[j][y], ports[j][y]])
        raw = [tuple(c) for c in raw]
        t = trial(raw, truth[f'g9_{n}'], route, cutoff=True)
        prod.append(dict(name=f'g9_{n}', truth=truth[f'g9_{n}'], status=t['status'], cpu=round(t['cpu_seconds'], 3)))
        print(json.dumps(prod[-1]), flush=True)
    summary = dict(
        step=dict(inputs=len(rows), verdicts_identical=sum(len(set(r['verdicts'])) == 1 for r in rows),
                  cpu_f70=round(sum(r['cpu_f70'] for r in rows), 2), cpu_f72=round(sum(r['cpu_f72'] for r in rows), 2),
                  reused=sum(r['reused'] for r in rows), kernels=sum(r['kernels'] for r in rows),
                  g9_39=next(r for r in rows if r['name'] == 'g9_39')),
        production={k: dict(decided=sum(r['status'] == 'decided' for r in prod if r['truth'] is v),
                            inputs=sum(r['truth'] is v for r in prod),
                            max_cpu=max(r['cpu'] for r in prod if r['truth'] is v))
                    for k, v in (('SAT', True), ('UNSAT', False))})
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows, production=prod), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
