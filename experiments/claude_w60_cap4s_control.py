"""W60: negative control for cap4s (W54).

cap4s's premise: the refuting component is among the 4 smallest components
that have a candidate modulus. Construction: a real UNSAT Count_q (V109's
generator, Sinz at-most-one, q = 5, n = 51; q = 7, n = 50; seed 2060) plus
s satisfiable Count_3 decoys (W51's generator) small enough to sort before
it (n' = 15 .. 45), s = 3 .. 7, and 0 or 2 large decoys (n' = 300) after
it; so the real component's rank is s + 1 (checked, recorded). Expected:
cap4s's blind step declines from rank 5 on, W53's uncapped step decides;
s = 3 (rank 4) is the positive check. Original and renamed.
Arms (W8b's route, 4 s blind step slice, 10 CPU s, trial()): component
(W53), cap4s (W54). Reported: decided, deciding step, CPU.

Run from the repository root: python3 -m experiments.claude_w60_cap4s_control
Written by Opus (Claude Opus 5.5) for todo.md task W60.
"""
import json
from pathlib import Path
import random

import experiments.claude_v88_signed_dispatch as V88
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v109_modq_heldout as V109
import experiments.claude_w45_sequential_heldout as W45
import experiments.claude_w51_sequential_control as W51
import experiments.claude_w59_cap4s_heldout as W59

OUT = Path('experiments/results/w60-cap4s-control')
ARMS = ('component', 'cap4s')


def items():
    rng = random.Random(2060)
    out = []
    for q, n in ((5, 51), (7, 50)):
        real = [tuple(c) for c in W45.covered(lambda: V109.instance(rng, n, q, 'sinz', 0, False))]
        for s in (3, 4, 5, 6, 7):
            for large in (0, 2):
                top = max(abs(l) for c in real for l in c)
                raw = list(real)
                for nd in [3 * rng.randint(5, 15) for _ in range(s)] + [300] * large:
                    d = W51.decoy(rng, nd, top)
                    top = max(abs(l) for c in d for l in c)
                    raw += d
                comps, ncand = W59.real_rank(raw)
                rtop = max(abs(l) for c in real for l in c)
                rank = next((i + 1 for i, c in enumerate(comps) if all(abs(l) <= rtop for g in c for l in g)), None)
                name = f'q{q}_s{s}_l{large}'
                out.append((name, q, s, large, rank, ncand, 'original', raw))
                out.append((name, q, s, large, rank, ncand, 'renamed', V88.rename(raw, f'w60:{name}')))
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for name, q, s, large, rank, ncand, p, raw in items():
            cnf = [tuple(c) for c in raw]
            row = dict(name=name, q=q, small_decoys=s, large_decoys=large, real_rank=rank, candidate_components=ncand,
                       presentation=p, expected_cap4s=rank is not None and rank <= 4)
            for a in ARMS:
                t = V89.safe_trial(cnf, False, W59.route(a))
                row[a] = t['answer'] is not None
                row[f'{a}_cpu'] = round(t['cpu_seconds'], 3)
                row[f'{a}_step'] = next((x[8:] for x in t['work'] if x.startswith('step_w8_')), None)
                row[f'{a}_wrong'] = t['answer'] is True
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = {}
    for rk in sorted({r['real_rank'] for r in rows}, key=lambda x: (x is None, x)):
        g = [r for r in rows if r['real_rank'] == rk]
        s[f'rank_{rk}'] = dict(n=len(g), **{a: dict(decided=sum(r[a] for r in g),
                                                     modq=sum(r[f'{a}_step'] == 'eo_modq_blind' for r in g),
                                                     cpu=round(sum(r[f'{a}_cpu'] for r in g), 1)) for a in ARMS})
    s['cap4s_matches_expectation'] = sum((r['cap4s_step'] == 'eo_modq_blind') == r['expected_cap4s'] for r in rows)
    s['n'] = len(rows)
    s['wrong'] = sum(r[f'{a}_wrong'] for r in rows for a in ARMS)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
