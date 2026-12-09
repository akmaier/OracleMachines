"""W22: negative control -- at-most-one encodings without propagating exclusions.

W21's weakest premise: every encoded pair exclusion is derivable by unit
propagation (the RUP pre-pass needs it). Measured before the run on group
sizes 6 and 12: V72's adder encoding (k = 1) derives 0 of the pair
exclusions by unit propagation; V72's order, bubble and commander encodings
derive all of them. Instances: W21's Count_q generator (q = 3, 5; n = 41 /
61 UNSAT, SAT siblings; noise 0) with the adder (negative control) and the
order encoding (positive control), renamed copies. Arms (10 CPU s, trial()):
W8b's frozen route, V109's step with q given, V89's CDCL.
Reported also: the number of RUP pre-pass groups found per input.

Run from the repository root: python3 -m experiments.claude_w22_nonpropagating_amo
Written by Opus (Claude Opus 5.5) for todo.md task W22.
"""
import json
from pathlib import Path
import random

import experiments.claude_v72_heldout_encodings as V72
import experiments.claude_v88_signed_dispatch as V88
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v100_emit_parity as V100
import experiments.claude_v109_modq_heldout as V109
import experiments.claude_w8b_blind_modular as W8b
import experiments.claude_w21_heldout_amo as W21

OUT = Path('experiments/results/w22-nonpropagating-amo')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    W21.ENC.clear()
    W21.ENC.update(adder=lambda vs, fresh: V72.enc_adder(vs, 1, fresh), order=lambda vs, fresh: V72.enc_order(vs, 1, fresh))
    rng = random.Random(20261222)
    xs = []
    for q, n in ((3, 41), (5, 61)):
        for enc in ('adder', 'order'):
            for sat in (False, True):
                m = n if not sat else n - n % q
                raw = W21.instance(rng, m, q, enc, 0, sat)
                xs.append((enc, q, m, sat, raw))
                xs.append((enc + '_renamed', q, m, sat, V88.rename([tuple(c) for c in raw], f'w22:{enc}:{q}:{sat}')))
    rows = []
    for enc, q, n, sat, raw in xs:
        cnf = [tuple(c) for c in raw]
        row = dict(encoding=enc, q=q, n=n, truth=sat, clauses=len(cnf), prepass_groups=len(V100.prepass_groups(cnf)))
        for tag, r in (('w8b', W8b.route), ('given_q', V109.make_route(q)), ('cdcl', V89.route)):
            t = V89.safe_trial(cnf, sat, r)
            row[tag] = t['answer'] is not None
            row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
        rows.append(row)
        print(json.dumps(row), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows), indent=1))


if __name__ == '__main__':
    main()
