"""F89: per-kernel cost on family 2's undecided splits.

F83 leaves 5 family-2 UNSAT inputs undecided: 576-3,584 joint covers remain
after pruning and class collapse. For each, 32 surviving representative
covers (seed 20261221) are refuted with F16.strong_unsat under F58's hoisted
replay and F42's rule, with process-time timers on the first discover +
replay (kernel build), the further layers, and the selector; kernel sizes
(clauses, variables) are recorded. For comparison the same on 32 kernels of
each of F76's three slowest g = 10 refutations (F18's family).

Run from the repository root: python3 -m experiments.claude_f89_family2_kernels
Written by Opus (Claude Opus 5.5) for todo.md task F89.
"""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import random
from time import process_time

import experiments.claude_cycle_repair as CR
import experiments.claude_f16_union as F16
import experiments.claude_f42_pinned_anchor as F42
import experiments.claude_f58_replay_prefix as F58
import experiments.claude_f73_collapse_groups as F73
import experiments.cnf_two_center_router as R
from experiments.claude_a4_cover_choice import minimal_covers
from experiments.claude_f7_two_groups import capture_all, group_structure

OUT = Path('experiments/results/claude-f89-family2-kernels')
SAMPLE, SEED = 32, 20261221


def survivors(cnf):
    groups, cert = capture_all(cnf)
    sts = [group_structure(c, a) for c, a, _ in groups]
    pt = {p: (gi, t) for gi, st in enumerate(sts) for t, ps in st['classes'].items() for p in ps}
    covers = [[set(c) for c in minimal_covers(st['adj'])] or [set()] for st in sts]
    tables = [set(en) for act, en in cert['blocks'] if act]
    excl, sig = F73.probe_signatures(cnf, sts, covers, pt, Counter(), tables)
    reps = [[ci for ci in range(len(cs)) if all(sig[(gi, cj)] != sig[(gi, ci)] for cj in range(ci))]
            for gi, cs in enumerate(covers)]
    usable = [sorted(t) for t in tables if all(p in pt for p in t)]
    out = []
    for combo in product(*reps):
        if not any(all(p in excl[(pt[p][0], combo[pt[p][0]])] for p in t) for t in usable):
            out.append({p for gi, ci in enumerate(combo) for t in covers[gi][ci] for p in sts[gi]['classes'][t]})
    return out


def timed_kernel(cnf, ports):
    acc = Counter()
    calls = Counter()
    saved = R.discover, R.replay, R.selector_route, CR.ORIGINAL['discover'], CR.ORIGINAL['replay']

    def wrap(name, fn):
        def w(*a, **k):
            calls[name] += 1
            t0 = process_time()
            try:
                return fn(*a, **k)
            finally:
                acc[f'{name}{"_first" if calls[name] == 1 else "_later"}'] += process_time() - t0
        return w

    CR.ORIGINAL['discover'] = wrap('discover', saved[3])
    CR.ORIGINAL['replay'] = wrap('replay', saved[4])
    R.selector_route = wrap('selector', saved[2])
    t0 = process_time()
    try:
        ok = F16.strong_unsat(cnf, ports, Counter())
    finally:
        R.discover, R.replay, R.selector_route, CR.ORIGINAL['discover'], CR.ORIGINAL['replay'] = saved
    acc['total'] = process_time() - t0
    return ok, acc, calls


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    import experiments.claude_f80_second_family as F80
    import experiments.claude_f76_ten_groups as F76
    und = [r['name'] for r in json.loads(Path('experiments/results/claude-f83-reduced-cap/run.json').read_text())['family2']
           if r['status'] != 'decided']
    xs = [('family2', x) for x in F80.inputs() if x['name'] in und]
    import random as _r
    from experiments.claude_f18_many_groups import base
    from experiments.claude_f30_cover_counts import tables as cross_tables
    from experiments.claude_r4_coupled_guards import add_table
    rng0 = _r.Random(F76.SEED)
    raw0, ports0 = base(F76.G)
    slow = {'g9_17', 'g9_18', 'g9_12'}                 # F76's labels for its slowest g = 10 inputs
    for n in range(F76.N):
        tset = cross_tables(rng0, F76.G)
        raw = list(raw0)
        for i, x, j, y in tset:
            raw = add_table(raw, [ports0[i][x], ports0[j][y], ports0[j][y]])
        if f'g9_{n}' in slow:
            xs.append(('family1_g10', dict(name=f'g10_{n}', raw=[tuple(c) for c in raw])))
    rng = random.Random(SEED)
    rows = []
    for fam, x in xs:
        cnf = R.physical_normalize(x['raw'], Counter())
        with F42.both_sides(), F58.hoisted():
            surv = survivors(cnf)
            sample = rng.sample(surv, min(SAMPLE, len(surv)))
            tot = Counter()
            unsat = 0
            for ports in sample:
                ok, acc, calls = timed_kernel(cnf, ports)
                unsat += ok
                tot.update(acc)
                tot['layers'] += calls['discover']
        k = len(sample)
        rows.append(dict(family=fam, name=x['name'], survivors=len(surv), sampled=k, refuted=unsat,
                         per_kernel={key: round(v / k, 4) for key, v in tot.items()},
                         projected_split_s=round(len(surv) * tot['total'] / k, 1)))
        print(json.dumps(rows[-1]), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows), indent=1))


if __name__ == '__main__':
    main()
