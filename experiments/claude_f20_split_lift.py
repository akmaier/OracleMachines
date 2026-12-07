"""F20: when the split finds a satisfiable strong kernel, force that cover and let the router lift.

F16's group step makes no claim when the clash-certified split meets a strong
kernel that is not UNSAT. F18 found 2 SAT sources (g = 3 and g = 5) declined
that way. Variant: on the first joint cover whose strong kernel the router's
terminal does not refute, force that cover and call
layer_route(completion=True) under forced_complete -- the router decides and
lifts a model, which trial() checks on every source clause. UNSAT claims are
unchanged (all kernels refuted).
Panel: F18's 180 inputs (same generator, seed and order). Compared with F16's
group step on identical inputs.

Run from the repository root: python3 -m experiments.claude_f20_split_lift
Written by Opus (Claude Opus 5.5) for todo.md task F20.
"""
from collections import Counter
from itertools import product
import json
import random

import experiments.cnf_two_center_router as R
import experiments.claude_f16_union as F16
import experiments.claude_repair_compose as X
from experiments.claude_a1_repair_verdict import FORCE, forced_complete
from experiments.claude_a4_cover_choice import minimal_covers
from experiments.claude_f7_two_groups import capture_all, group_structure
from experiments.claude_f15_pairwise_clash import clash_certificate
from experiments.claude_f18_many_groups import base
from experiments.claude_r4_coupled_guards import add_table
from experiments.measure_cnf_one_bit_bounds import oracle, source_hash
from experiments.measure_cnf_one_type_repair import trial


def lifting_step(raw, work):
    answer, model = F16.groups_step(raw, work)
    if answer is not None or not work['split_kernels_solved']:
        return answer, model
    # The split stopped at a kernel it could not refute: find it and force it.
    cnf = R.physical_normalize(raw, Counter())
    groups, _ = capture_all(cnf)
    sts = [group_structure(c, a) for c, a, _ in groups]
    if not all(clash_certificate(c, a)[0] for c, a, _ in groups):
        return None, None
    for combo in product(*[[set(c) for c in minimal_covers(st['adj'])] or [set()] for st in sts]):
        ports = {p for X_, st in zip(combo, sts) for t in X_ for p in st['classes'][t]}
        if F16.strong_unsat(cnf, ports, work):
            continue
        FORCE['ports'] = ports
        work['lift_from_split'] += 1
        with X.patched():
            R.complete_template = forced_complete
            return R.layer_route(raw, work, completion=True)
    return None, None


def main():
    rng = random.Random(20261210)
    names = ['a0', 'a1', 'N', 'P']
    stats, rows = Counter(), []
    for g in (3, 4, 5):
        raw0, ports = base(g)
        for _ in range(60):
            k = rng.randint(g - 1, 2 * g)
            tset = []
            for _ in range(k):
                i, j = sorted(rng.sample(range(g), 2))
                tset.append((i, rng.choice(names), j, rng.choice(names)))
            raw = list(raw0)
            for i, x, j, y in tset:
                raw = add_table(raw, [ports[i][x], ports[j][y], ports[j][y]])
            cnf = R.physical_normalize(raw, Counter())
            truth = oracle(cnf)
            old = trial(raw, truth, F16.groups_step, cutoff=True)
            new = trial(raw, truth, lifting_step, cutoff=True)
            v = 'SAT' if truth else 'UNSAT'
            stats[f'g{g}|{v}|inputs'] += 1
            stats[f'g{g}|{v}|f16_{old["status"]}'] += 1
            stats[f'g{g}|{v}|f20_{new["status"]}'] += 1
            stats['gained'] += old['answer'] is None and new['answer'] is not None
            stats['lost'] += old['answer'] is not None and new['answer'] is None
            stats['lift_from_split'] += new['work']['lift_from_split']
            if old['answer'] is None or new['work']['lift_from_split']:
                rows.append(dict(g=g, tables=tset, sha256=source_hash(cnf), truth=truth, f16=old['status'],
                                 f20=new['status'], f20_cpu=round(new['cpu_seconds'], 3)))
    print(json.dumps(dict(stats=dict(sorted(stats.items())), changed=rows), indent=1))


if __name__ == '__main__':
    main()
