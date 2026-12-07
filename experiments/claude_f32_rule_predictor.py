"""F32: F30's cover rule as a predictor at g = 6.

F30 found, on 1,080 groups: a repaired group has more than two minimal covers
iff some port of it is the y end of at least four cross tables. Here, at
g = 6 with F18's base (seed 20261214):
  * 'clean': 60 inputs from F18's generator, rejection-sampled so that no
    port is the y end of four or more tables;
  * 'hit': 20 inputs with exactly one such port: four tables [x_i, y_j, y_j]
    on one random (j >= 1, y), plus g - 1 .. 2g - 4 random tables, rejected if
    any other port reaches four.
Prediction before running: covers = 2 per clean group and 3 or 4 per hit
group; joint covers = their product. F23's dispatcher at production settings
(split cap 64, ten-second budget) then decides every clean input (SAT by a
joint state, UNSAT by the split with 64 joint covers), and declines every hit
UNSAT input (96 or 128 joint covers > 64). Measured: per-group cover counts
(captured under F21's tie-break, as in F30) and the dispatcher's verdicts,
checked by trial() against Z3.

Run from the repository root: python3 -m experiments.claude_f32_rule_predictor
Written by Opus (Claude Opus 5.5) for todo.md task F32.
"""
from collections import Counter
import json
from pathlib import Path
import random

import experiments.claude_f23_union as F23
import experiments.cnf_two_center_router as R
from experiments.claude_a4_cover_choice import minimal_covers
from experiments.claude_f18_many_groups import base
from experiments.claude_f21_template_ties import tie_break
from experiments.claude_f7_two_groups import capture_all, group_structure
from experiments.claude_r4_coupled_guards import add_table
from experiments.measure_cnf_one_bit_bounds import oracle, source_hash
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-f32-rule-predictor')
G, SEED, NAMES = 6, 20261214, ['a0', 'a1', 'N', 'P']


def hits(tset):
    m = Counter((j, y) for i, x, j, y in tset)
    return {k for k, v in m.items() if v >= 4}


def random_table(rng):
    i, j = sorted(rng.sample(range(G), 2))
    return (i, rng.choice(NAMES), j, rng.choice(NAMES))


def panel():
    rng = random.Random(SEED)
    clean = []
    while len(clean) < 60:
        tset = [random_table(rng) for _ in range(rng.randint(G - 1, 2 * G))]
        if not hits(tset):
            clean.append(tset)
    hit = []
    while len(hit) < 20:
        j, y = rng.randint(1, G - 1), rng.choice(NAMES)
        tset = [(rng.randint(0, j - 1), rng.choice(NAMES), j, y) for _ in range(4)]
        tset += [random_table(rng) for _ in range(rng.randint(G - 1, 2 * G - 4))]
        rng.shuffle(tset)
        if hits(tset) == {(j, y)}:
            hit.append(tset)
    return [('clean', n, t) for n, t in enumerate(clean)] + [('hit', n, t) for n, t in enumerate(hit)]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    raw0, ports = base(G)
    rows = []
    for kind, n, tset in panel():
        raw = list(raw0)
        for i, x, j, y in tset:
            raw = add_table(raw, [ports[i][x], ports[j][y], ports[j][y]])
        raw = [tuple(c) for c in raw]
        cnf = R.physical_normalize(raw, Counter())
        truth = oracle(cnf)
        with tie_break():
            groups, _ = capture_all(cnf)
        hit_groups = {j for j, _ in hits(tset)}
        measured, predicted_ok = [], True
        for classes, anchor, _ in groups:
            vs = {abs(p) for ps in classes.values() for p in ps}
            gi = next(i for i in range(G) if {abs(v) for v in ports[i].values()} & vs)
            c = len(minimal_covers(group_structure(classes, anchor)['adj']))
            measured.append((gi, c))
            predicted_ok &= (c > 2) == (gi in hit_groups)
        joint = 1
        for _, c in measured:
            joint *= c
        res = trial(raw, truth, F23.new_route, cutoff=True)
        expected = 'decided' if truth or joint <= 64 else 'declined'
        row = dict(kind=kind, name=f'{kind}_{n}', sha256=source_hash(cnf), truth=truth, tables=tset,
                   groups=len(groups), covers=[c for _, c in sorted(measured)], joint=joint,
                   rule_ok=predicted_ok and len(groups) == G, status=res['status'], expected=expected,
                   cpu=round(res['cpu_seconds'], 3), over_cap=res['work']['split_over_cap'] > 0)
        rows.append(row)
        print(json.dumps(row), flush=True)
    s = Counter()
    for r in rows:
        v = 'SAT' if r['truth'] else 'UNSAT'
        s[f'{r["kind"]}|{v}|inputs'] += 1
        s[f'{r["kind"]}|{v}|{r["status"]}'] += 1
        s[f'{r["kind"]}|rule_ok'] += r['rule_ok']
        s[f'{r["kind"]}|verdict_as_expected'] += r['status'] == r['expected']
    summary = dict(counts=dict(sorted(s.items())),
                   joint_covers=dict(sorted(Counter(f'{r["kind"]}|{r["joint"]}' for r in rows).items())),
                   max_cpu_decided=max(r['cpu'] for r in rows if r['status'] == 'decided'))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
