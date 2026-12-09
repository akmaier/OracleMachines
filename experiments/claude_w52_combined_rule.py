"""W52: combined pigeon-candidate rule.

W25: candidates of length >= 3 (len3) fix W15's false verdicts; W47: len3
judges length-2 pigeon families canonical. Combined rule: use length >= 3
candidates if any clause qualifies at that length, otherwise length >= 2
(V94's rule). Run: V94's route and canonical test under the combined rule on
W25's 540 and W47's 120 inputs; compared with their recorded v67 / v94 /
len3 arms.

Run from the repository root: python3 -m experiments.claude_w52_combined_rule
Written by Opus (Claude Opus 5.5) for todo.md task W52.
"""
from collections import Counter
import json
from pathlib import Path

import experiments.claude_v77_orientation as V77
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v94_canonical_orientation as V94
import experiments.claude_w25_candidate_rule as W25

OUT = Path('experiments/results/w52-combined-rule')
LEN3 = W25.variant(3)


def combined(cnf, votes_on=True, pure_negative=True):
    occ = Counter(l for c in cnf for l in c)
    has3 = any(len(c) >= 3 and all(occ[l] == 1 and occ[-l] >= 1 for l in c) for c in cnf)
    return (LEN3 if has3 else W25.ORIG)(cnf, votes_on, pure_negative)


def under(fn, *a):
    V77.orientation = combined
    try:
        return fn(*a)
    finally:
        V77.orientation = W25.ORIG


def w47_inputs():
    import experiments.claude_v62_encoded_capacity as V62
    import experiments.claude_v72_heldout_encodings as V72
    import experiments.claude_v88_signed_dispatch as V88
    import experiments.claude_w15_canonical_control as W15
    out = []
    for e, gen in (('sinz', V62.wphp), ('totalizer', V62.wphp), ('bubble', V72.wphp), ('commander', V72.wphp)):
        for k in range(2, 7):
            for sat in (False, True):
                raw = gen(k, 2, sat, e)
                cons = [(c, cnf) for c, cnf, _ in W15.constructions(raw, k, 2, sat) if c != 'decoy']
                cons.append(('renamed', V88.rename([tuple(x) for x in raw], f'w47:{e}:{k}:{sat}')))
                for c, cnf in cons:
                    out.append(('w47', f'{e}_{k}_{int(sat)}_{c}', cnf, sat))
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    prev = {}
    for r in json.loads(Path('experiments/results/w25-candidate-rule/run.json').read_text())['rows']:
        prev[(r['group'], r['name'])] = r
    w47 = json.loads(Path('experiments/results/w47-len3-control/run.json').read_text())['rows']
    for r in w47:
        prev[('w47', f'{r["encoding"]}_{r["k"]}_{int(r["truth"])}_{r["construction"]}')] = dict(
            v67=r['v67'], v94=r['v94'], len3=r['len3'], len3_canonical=r['canon_len3'], v94_canonical=r['canon_v94'])
    xs = [(g, n, cnf, t) for g, n, cnf, t in W25.inputs()] + w47_inputs()
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for g, n, cnf, t in xs:
            p = prev[(g, n)]
            tr = V89.safe_trial(cnf, t, lambda raw, w: under(V94.route, raw, w))
            row = dict(group=g, name=n, truth=t, v67=p['v67'], v94=p['v94'], len3=p['len3'],
                       combined=tr['answer'] is not None, combined_cpu=round(tr['cpu_seconds'], 3),
                       combined_canonical=under(V94.canonical, cnf))
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
    s = {}
    for g in dict.fromkeys(r['group'] for r in rows):
        x = [r for r in rows if r['group'] == g]
        s[g] = dict(n=len(x), **{a: sum(r[a] for r in x) for a in ('v67', 'v94', 'len3', 'combined')},
                    combined_canonical=sum(r['combined_canonical'] for r in x))
    s['total'] = {a: sum(r[a] for r in rows) for a in ('v67', 'v94', 'len3', 'combined')}
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
