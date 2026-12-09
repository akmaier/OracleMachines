"""V76: XOR recovery beyond width 12.

V47 detects k-XORs (all 2^(k-1) same-parity clauses on k variables) for
k <= 12. Here the limit is raised to KMAX = 16 (detection is a grouping of
clauses by variable set, linear in the formula); solving and checking are
V40's (the checker recomputes every certified equation's 2^(k-1) clauses).
Direct encodings grow as 2^(d-1) clauses per vertex, so the panel stops at
MAX_CLAUSES; split encodings (V45: chains of 3-XORs through auxiliaries) are
covered by width 3 at any degree.
Inputs: Tseitin on random d-regular graphs (networkx via V45.tseitin_d),
odd total charge (UNSAT), d = 12, 13, 14, 15, 16 direct (v = 20, 40 while
<= MAX_CLAUSES) and d = 16, 20, 24 split (v = 20, 40, 60 where d < v); V38's 2,178
inputs as false-positive controls (KMAX = 16). Comparator: V47 (KMAX = 12).

Run from the repository root: python3 -m experiments.claude_v76_xor_beyond_12
Written by Opus (Claude Opus 5.5) for todo.md task V76.
"""
from collections import Counter
import json
from pathlib import Path
import random

import experiments.claude_v40_xor_reasoning as V40
import experiments.claude_v45_encoding_robustness as V45
import experiments.claude_v47_wide_xor as V47
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v76-xor-beyond-12')
KMAX = 16
MAX_CLAUSES = 1_500_000


def route(raw, work):
    cnf = [tuple(c) for c in raw]
    eqs = V47.detect_wide(cnf, KMAX)
    work['v76_equations'] += len(eqs)
    if not eqs:
        return None, None
    cert = V40.solve(eqs)
    if cert is None or not V40.check(cnf, eqs, cert):
        return None, None
    work['step_v76_xor'] += 1
    return False, None


def instances():
    rng = random.Random(76)
    out = []
    for d in (12, 13, 14, 15, 16):
        for v in (20, 40):
            if (v * d) % 2 or v * (1 << (d - 1)) > MAX_CLAUSES:
                continue
            out.append((f'direct_d{d}', v, V45.tseitin_d(rng, v, d, False)))
    for d in (16, 20, 24):
        for v in (20, 40, 60):
            if d < v and (v * d) % 2 == 0:
                out.append((f'split_d{d}', v, V45.tseitin_d(rng, v, d, True)))
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for fam, v, raw in instances():
            row = dict(set='tseitin', family=fam, v=v, clauses=len(raw))
            for tag, r in (('v47', V47.route), ('v76', route)):
                t = trial([tuple(c) for c in raw], False, r, cutoff=True)
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
        import experiments.claude_v38_cdcl_vs_union as V38
        for grp, panel, name, raw, truth, *_ in V38.items():
            t = trial([tuple(c) for c in raw], truth, route, cutoff=True)
            row = dict(set='control', group=grp, panel=panel, name=name, truth=truth,
                       v76=t['answer'] is not None, cpu=round(t['cpu_seconds'], 3))
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
    tz = [r for r in rows if r['set'] == 'tseitin']
    cz = [r for r in rows if r['set'] == 'control']
    s = dict(tseitin={r['family'] + f"_v{r['v']}": dict(clauses=r['clauses'], v47=r['v47'], v76=r['v76'],
                                                         v76_cpu=r['v76_cpu']) for r in tz},
             controls=dict(inputs=len(cz), decided=sum(r['v76'] for r in cz),
                           decided_sat=sum(r['v76'] and r['truth'] for r in cz),
                           panels=dict(Counter(r['panel'] for r in cz if r['v76'])),
                           max_cpu=max(r['cpu'] for r in cz)))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
