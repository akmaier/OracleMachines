"""F42: keep two covers per group by preferring templates observed on both sides.

F40/F41: a group's anchor is preferred_template's most frequent
demand/complement pair; cross-table y ends inflate one class (1 + 2k
members) until it overtakes the base pair, the anchor flips, and the group
gets 3 or 4 minimal covers. The inflated pair has only ONE observed class
(the y port's), while the base pair has both the demand and its complement
observed. Variant rule (preferred_both_sides): rank pairs by the number of
observed classes in the pair first, then by members, then F21's
smallest-witness tie-break. The template is only a heuristic choice; replay
re-verifies admissions, exclusions and bounds for any template, so the rule
is sound.
Arms on F25's 60 and F32's 80 g = 6 inputs (140): F23's dispatcher as frozen,
and F23's dispatcher with the variant inside the group step. Recorded per
input: per-group minimal covers under the variant, verdict, CPU; verdicts
checked against Z3 by trial().

Run from the repository root: python3 -m experiments.claude_f42_pinned_anchor
Written by Opus (Claude Opus 5.5) for todo.md task F42.
"""
from collections import Counter, defaultdict
from contextlib import contextmanager
import json
from pathlib import Path

import experiments.claude_f16_union as F16
import experiments.claude_f22_union as F22
import experiments.claude_f23_union as F23
import experiments.cnf_two_center_router as R
from experiments.claude_a4_cover_choice import minimal_covers
from experiments.claude_f33_cost_cap import panel
from experiments.claude_f7_two_groups import capture_all, group_structure
from experiments.measure_cnf_one_bit_bounds import oracle
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-f42-pinned-anchor')
ORIGINAL_PREFERRED = R.preferred_template


def preferred_both_sides(classes, full, work, *, supports=None):
    if supports is None:
        supports = {full}
    members, types, witness = defaultdict(int), defaultdict(int), {}
    for (pos, neg), m in classes.items():
        support = pos | neg
        if support in supports:
            pair = (support, min(pos, neg))
            members[pair] += len(m)
            types[pair] += 1
            label = min(m)
            witness[pair] = min(label, witness.get(pair, label))
    work['template_pairs'] += len(members)
    if not members:
        work['template_no_full_demand'] += 1
        return None
    best = max((types[p], members[p]) for p in members)
    winners = [p for p in members if (types[p], members[p]) == best]
    if len(winners) != 1:
        work['template_ties_broken'] += 1
    return min(witness[p] for p in winners)


@contextmanager
def both_sides():
    saved = R.preferred_template
    R.preferred_template = preferred_both_sides
    try:
        yield
    finally:
        R.preferred_template = saved


def groups_step(raw, work):
    with both_sides():
        return F16.groups_step(raw, work)


def variant_route(raw, work):
    saved = F22.ORIGINAL_GROUPS_STEP
    F22.ORIGINAL_GROUPS_STEP = groups_step
    try:
        return F23.new_route(raw, work)
    finally:
        F22.ORIGINAL_GROUPS_STEP = saved


def covers(cnf):
    with both_sides():
        groups, _ = capture_all(cnf)
    return [len(minimal_covers(group_structure(c, a)['adj'])) for c, a, _ in groups]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, raw in panel():
        cnf = R.physical_normalize(raw, Counter())
        truth = oracle(cnf)
        base = trial(raw, truth, F23.new_route, cutoff=True)
        var = trial(raw, truth, variant_route, cutoff=True)
        cs = covers(cnf)
        joint = 1
        for c in cs:
            joint *= c
        row = dict(name=name, truth=truth, variant_covers=cs, variant_joint=joint,
                   f23=base['status'], f23_cpu=round(base['cpu_seconds'], 3),
                   variant=var['status'], variant_cpu=round(var['cpu_seconds'], 3),
                   variant_split=var['work']['split_refuted'] > 0)
        rows.append(row)
        print(json.dumps(row), flush=True)
    s = Counter()
    for r in rows:
        v = 'SAT' if r['truth'] else 'UNSAT'
        s[f'{v}|inputs'] += 1
        s[f'{v}|f23_decided'] += r['f23'] == 'decided'
        s[f'{v}|variant_decided'] += r['variant'] == 'decided'
        s['gained'] += r['f23'] != 'decided' and r['variant'] == 'decided'
        s['lost'] += r['f23'] == 'decided' and r['variant'] != 'decided'
        s['all_groups_two_covers'] += all(c == 2 for c in r['variant_covers'])
    summary = dict(counts=dict(sorted(s.items())),
                   variant_joint=dict(sorted(Counter(r['variant_joint'] for r in rows).items())),
                   max_variant_cpu_decided=max(r['variant_cpu'] for r in rows if r['variant'] == 'decided'),
                   changed=[dict(name=r['name'], truth=r['truth'], f23=r['f23'], variant=r['variant'])
                            for r in rows if r['f23'] != r['variant']])
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
