"""AO12: AN12's v14 certificates (s = 10 - 16, full-rank hulls, no derived equations -- pure enumeration of 2^s points)
replayed by AL6's independent GF(2) checker (verifier/verify_gf2_independent.py) and by v14, plus 4 tampers each:
end_clause_removed (one end clause deleted from the source), x_var_replaced (X[0] replaced by a variable outside the
end clauses), x_truncated (X without its last variable), x_reversed (X reversed -- acceptance-preserving control).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ao12_independent_replay
Written by Opus (Claude Opus 5.5) for todo.md task AO12.
"""
import json
from multiprocessing import Pool
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate_v14 as V14       # noqa: E402
import verify_gf2_independent as IND       # noqa: E402

OUT = Path('experiments/results/ao12-independent-replay')


def one(it):
    import experiments.claude_ak2_linear_chain as AK2
    import experiments.claude_an12_generic_chain as AN12
    cnf = AN12.build(it)
    rec, _ = AK2.recognize(cnf)
    v, cert = AK2.decide(rec)
    assert v == 'UNSAT'
    cl = [tuple(c) for c in cnf]
    X = cert['X']
    other = next(abs(l) for c in cl for l in c if abs(l) not in set(X))
    end = next(i for i, c in enumerate(cl) if len(c) == len(X) and {abs(l) for l in c} == set(X))
    cases = [('original', cl, cert),
             ('end_clause_removed', cl[:end] + cl[end + 1:], cert),
             ('x_var_replaced', cl, dict(cert, X=[other] + X[1:])),
             ('x_truncated', cl, dict(cert, X=X[:-1])),
             ('x_reversed', cl, dict(cert, X=X[::-1]))]
    rows = []
    for kind, c2, cert2 in cases:
        t = time.process_time(); a = V14.check_cover(c2, cert2); ta = time.process_time() - t
        t = time.process_time(); b = IND.check(c2, cert2); tb = time.process_time() - t
        rows.append(dict(s=it['s'], seed=it['seed'], kind=kind, v14=[bool(a[0]), a[1]], independent=[bool(b[0]), b[1]],
                         equal=bool(a[0]) == bool(b[0]), v14_cpu=round(ta, 3), ind_cpu=round(tb, 3)))
    return rows


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    items = [dict(s=s, t=2 * s, seed=f'an12:panel:{s}:{k}', tag='unsat') for s in (10, 12, 14, 16) for k in (0, 1)]
    with Pool(3) as pool:
        rows = [r for rr in pool.map(one, items, chunksize=1) for r in rr]
    s = dict(load=os.getloadavg(), cases=len(rows), equal=sum(r['equal'] for r in rows),
             by_kind={k: dict(n=sum(r['kind'] == k for r in rows), v14_accept=sum(r['v14'][0] for r in rows if r['kind'] == k),
                              ind_accept=sum(r['independent'][0] for r in rows if r['kind'] == k)) for k in sorted({r['kind'] for r in rows})},
             cpu_original={r['s']: [r['v14_cpu'], r['ind_cpu']] for r in rows if r['kind'] == 'original'})
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
