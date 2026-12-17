"""AK10: AD4's frozen rule (recognize + decide + v11 check, AD4's arm without the clock) at s = 16, t = 32, d = 7, 8, 9
-- where does it first exceed 10 s? Prediction (todo.md AK10): at d = 8, since its cost grows as 2^d.
Sources: AD4's generator and siblings with seeds 'ak10:s16:d:k' (k = 0, 1), both siblings, AD4's signed permutation
scheme (seed 'ad4:perm:<seed>:<tag>'). Per source: rule CPU (recognize + decide), check CPU (v11 check_chain / model
evaluation), total; reachable-set size 2^d; verdict correctness.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ak10_rule_cost
Written by Opus (Claude Opus 5.5) for todo.md task AK10.
"""
import json
from multiprocessing import Pool
import os
from pathlib import Path
import time

OUT = Path('experiments/results/ak10-rule-cost')


def one(it):
    import experiments.claude_ad4_affine_chain as AD4
    cnf = AD4.build(it)
    t0 = time.process_time()
    rec, why = AD4.recognize(cnf)
    if rec is None:
        return dict(it, result='declined', reason=why)
    v, ev = AD4.decide(rec)
    t1 = time.process_time()
    ok = AD4.check(cnf, v, ev)
    t2 = time.process_time()
    r = dict(it, clauses=len(cnf), result=v, correct=(v == it['tag'].upper()) and ok, reach=len(rec['S']),
             rule_cpu=round(t1 - t0, 3), check_cpu=round(t2 - t1, 3), total_cpu=round(t2 - t0, 3))
    print(json.dumps(r), flush=True)
    return r


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    items = [dict(s=16, d=d, t=32, seed=f'ak10:s16:{d}:{k}', tag=tag) for d in (6, 7, 8, 9) for k in (0, 1) for tag in ('unsat', 'sat')]
    with Pool(3) as pool:
        rows = pool.map(one, items, chunksize=1)
    by_d = {d: dict(max_total=max(r['total_cpu'] for r in rows if r['d'] == d), min_total=min(r['total_cpu'] for r in rows if r['d'] == d),
                    over_10s=sum(r['total_cpu'] > 10 for r in rows if r['d'] == d), correct=sum(r['correct'] for r in rows if r['d'] == d))
            for d in (6, 7, 8, 9)}
    first = next((d for d in (6, 7, 8, 9) if by_d[d]['over_10s']), None)
    s = dict(load=os.getloadavg(), by_d=by_d, first_d_over_10s=first, rows=rows)
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k != 'rows'}, indent=1))


if __name__ == '__main__':
    main()
