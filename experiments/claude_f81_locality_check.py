"""F81: direct check of the locality assumption behind F66, F67, F73 and F74.

Assumption: under the split's forced repair, a group's excluded ports and
its ports' strong-lane diagonals (terms[s][0]) depend only on that group's
own forced cover. Here, for each of F75's 153 split refutations: the probes
(cover index k for every group) give the reference values per (group,
cover); then 16 random joint covers (seed 20261220) are forced and replayed,
and every group's excluded ports and diagonals are compared with the
reference for that group's choice. Also compared: excluded ports and
diagonals of ports in no group against probe 0 (F73's context assumption).
Runs with the router's plain discover / replay (no F52 / F58 memo, which
would presuppose locality), under F42's rule.

Run from the repository root: python3 -m experiments.claude_f81_locality_check
Written by Opus (Claude Opus 5.5) for todo.md task F81.
"""
from collections import Counter
import json
from pathlib import Path
import random

import experiments.claude_f42_pinned_anchor as F42
import experiments.claude_f75_union as F75
import experiments.claude_repair_compose as X
import experiments.cnf_two_center_router as R
from experiments.claude_a1_repair_verdict import FORCE, forced_complete
from experiments.claude_a4_cover_choice import minimal_covers
from experiments.claude_f7_two_groups import capture_all, group_structure

OUT = Path('experiments/results/claude-f81-locality-check')
SAMPLES, SEED = 16, 20261220


def state(cnf, ports):
    FORCE['ports'] = set(ports)
    with X.patched():
        R.complete_template = forced_complete
        cert = R.discover(cnf, Counter(), completion=True)
        if cert is None:
            return None
        layer = R.replay(cnf, cert, Counter(), completion=True)
    diag = {s: (v[0] if v else 0) for s, v in layer.terms.items()}
    return set(cert['excluded_ports']), diag


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEED)
    want = set()
    for line in (F75.OUT / 'run.jsonl').read_text().splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            if r['new_step'] == 'f16_split':
                want.add((r['panel'], r['name']))
    assert len(want) == 153
    totals, rows = Counter(), []
    for x in F75.inputs():
        if (x['panel'], x['name']) not in want:
            continue
        cnf = R.physical_normalize(x['raw'], Counter())
        with F42.both_sides():
            groups, _ = capture_all(cnf)
            sts = [group_structure(c, a) for c, a, _ in groups]
            covers = [[set(c) for c in minimal_covers(st['adj'])] or [set()] for st in sts]
            group_of = {p: gi for gi, st in enumerate(sts) for ps in st['classes'].values() for p in ps}
            ports_of = lambda combo: [p for gi, ci in enumerate(combo) for t in covers[gi][ci]
                                      for p in sts[gi]['classes'][t]]
            ref = {}
            for k in range(max(len(c) for c in covers)):
                choice = tuple(min(k, len(c) - 1) for c in covers)
                ex, diag = state(cnf, ports_of(choice))
                for gi, ci in enumerate(choice):
                    ref[(gi, ci)] = ({p for p in ex if group_of.get(p) == gi},
                                     {s: v for s, v in diag.items() if group_of.get(s) == gi})
                if k == 0:
                    outside = ({p for p in ex if p not in group_of},
                               {s: v for s, v in diag.items() if s not in group_of})
            row = Counter()
            for _ in range(SAMPLES):
                combo = tuple(rng.randrange(len(c)) for c in covers)
                got = state(cnf, ports_of(combo))
                if got is None:
                    row['declined'] += 1
                    continue
                ex, diag = got
                for gi, ci in enumerate(combo):
                    e_ref, d_ref = ref[(gi, ci)]
                    row['group_checks'] += 1
                    row['excl_mismatch'] += {p for p in ex if group_of.get(p) == gi} != e_ref
                    row['diag_mismatch'] += {s: v for s, v in diag.items() if group_of.get(s) == gi} != d_ref
                row['outside_checks'] += 1
                row['outside_mismatch'] += (({p for p in ex if p not in group_of},
                                             {s: v for s, v in diag.items() if s not in group_of}) != outside)
        totals.update(row)
        rows.append(dict(panel=x['panel'], name=x['name'], groups=len(sts), **row))
        if row['excl_mismatch'] or row['diag_mismatch'] or row['outside_mismatch']:
            print('MISMATCH', json.dumps(rows[-1]), flush=True)
    summary = dict(inputs=len(rows), samples=len(rows) * SAMPLES, **totals)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
