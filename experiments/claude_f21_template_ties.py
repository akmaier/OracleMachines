"""F21: break template ties so discovery reaches every group (follow-up to F20).

F20 found that the two SAT sources F18 declined never reach the joint-state
search: discovery aborts at a group whose most frequent demand/complement pair
is tied (preferred_template returns None, work['template_ties']), so the later
groups are never captured and no certificate exists. The template is only a
heuristic choice -- the certificate replay re-verifies admissions, exclusions
and bounds for whatever template is chosen -- so a deterministic tie-break is
sound: among the tied pairs take the one with the smallest witness port label.
Variant: F16's group step with the tie-break active for capture, forced repair
and the router (context manager `tie_break`). Panel: F18's 180 inputs (same
generator, seed, order). Compared with F16's group step on identical inputs.

Run from the repository root: python3 -m experiments.claude_f21_template_ties
Written by Opus (Claude Opus 5.5) for todo.md task F21.
"""
from collections import Counter, defaultdict
from contextlib import contextmanager
import json
import random

import experiments.cnf_two_center_router as R
import experiments.claude_f16_union as F16
from experiments.claude_f18_many_groups import base
from experiments.claude_r4_coupled_guards import add_table
from experiments.measure_cnf_one_bit_bounds import oracle, source_hash
from experiments.measure_cnf_one_type_repair import trial

ORIGINAL_PREFERRED = R.preferred_template


def preferred_with_tie_break(classes, full, work, *, supports=None):
    if supports is None:
        supports = {full}
    scores, witness = defaultdict(int), {}
    for (pos, neg), members in classes.items():
        support = pos | neg
        if support in supports:
            pair = (support, min(pos, neg))
            scores[pair] += len(members)
            label = min(members)
            witness[pair] = min(label, witness.get(pair, label))
    work['template_pairs'] += len(scores)
    if not scores:
        work['template_no_full_demand'] += 1
        return None
    best = max(scores.values())
    winners = [pair for pair in scores if scores[pair] == best]
    if len(winners) != 1:
        work['template_ties_broken'] += 1
    return min(witness[p] for p in winners)


@contextmanager
def tie_break():
    R.preferred_template = preferred_with_tie_break
    try:
        yield
    finally:
        R.preferred_template = ORIGINAL_PREFERRED


def tie_break_step(raw, work):
    with tie_break():
        return F16.groups_step(raw, work)


def main():
    rng = random.Random(20261210)
    names = ['a0', 'a1', 'N', 'P']
    stats, changed = Counter(), []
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
            new = trial(raw, truth, tie_break_step, cutoff=True)
            v = 'SAT' if truth else 'UNSAT'
            stats[f'g{g}|{v}|inputs'] += 1
            stats[f'g{g}|{v}|f16_{old["status"]}'] += 1
            stats[f'g{g}|{v}|f21_{new["status"]}'] += 1
            stats['gained'] += old['answer'] is None and new['answer'] is not None
            stats['lost'] += old['answer'] is not None and new['answer'] is None
            stats['ties_broken_inputs'] += new['work']['template_ties_broken'] > 0
            if old['answer'] != new['answer'] or old['status'] != new['status']:
                changed.append(dict(g=g, tables=tset, sha256=source_hash(cnf), truth=truth, f16=old['status'],
                                    f21=new['status'], f21_cpu=round(new['cpu_seconds'], 3),
                                    ties_broken=new['work']['template_ties_broken']))
    print(json.dumps(dict(stats=dict(sorted(stats.items())), changed=changed), indent=1))


if __name__ == '__main__':
    main()
