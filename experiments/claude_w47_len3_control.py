"""W47: negative control for W25's length-3 candidate rule.

W25's premise: genuine pigeon clauses have length >= 3. Weak PHP with n = 2
holes has pigeon clauses of length 2. Instances: V62 / V72 weak PHP UNSAT
and SAT, n = 2, k = 2 .. 6, encodings Sinz / totalizer / bubble / commander;
constructions original, pigeon-negated (W15) and signed-renamed (V88).
Arms (10 CPU s, trial()): V67, V94 with the v94 rule, V94 with len3.
Reported: canonical verdicts per rule, decided per arm.

Run from the repository root: python3 -m experiments.claude_w47_len3_control
Written by Opus (Claude Opus 5.5) for todo.md task W47.
"""
import json
from pathlib import Path

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v67_ordered_certified as V67
import experiments.claude_v72_heldout_encodings as V72
import experiments.claude_v77_orientation as V77
import experiments.claude_v88_signed_dispatch as V88
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v94_canonical_orientation as V94
import experiments.claude_w15_canonical_control as W15
import experiments.claude_w25_candidate_rule as W25

OUT = Path('experiments/results/w47-len3-control')
LEN3 = W25.variant(3)


def under(rule, fn, *a):
    V77.orientation = rule
    try:
        return fn(*a)
    finally:
        V77.orientation = W25.ORIG


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for e, gen in (('sinz', V62.wphp), ('totalizer', V62.wphp), ('bubble', V72.wphp), ('commander', V72.wphp)):
        for k in range(2, 7):
            for sat in (False, True):
                raw = gen(k, 2, sat, e)
                cons = [(c, cnf) for c, cnf, _ in W15.constructions(raw, k, 2, sat) if c != 'decoy']
                cons.append(('renamed', V88.rename([tuple(x) for x in raw], f'w47:{e}:{k}:{sat}')))
                for c, cnf in cons:
                    row = dict(encoding=e, k=k, truth=sat, construction=c,
                               canon_v94=V94.canonical(cnf), canon_len3=under(LEN3, V94.canonical, cnf))
                    for tag, r in (('v67', V67.route), ('v94', V94.route),
                                   ('len3', lambda raw, w: under(LEN3, V94.route, raw, w))):
                        t = V89.safe_trial(cnf, sat, r)
                        row[tag] = t['answer'] is not None
                        row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
                    rows.append(row)
                    print(json.dumps(row), flush=True)
    s = {}
    for c in ('original', 'pigeon_neg', 'renamed'):
        g = [r for r in rows if r['construction'] == c]
        s[c] = dict(n=len(g), canon_v94=sum(r['canon_v94'] for r in g), canon_len3=sum(r['canon_len3'] for r in g),
                    v67=sum(r['v67'] for r in g), v94=sum(r['v94'] for r in g), len3=sum(r['len3'] for r in g))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
