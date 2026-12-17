"""AL6: an independently written GF(2) checker (verifier/verify_gf2_independent.py) against v14 on AK2's 24 UNSAT
certificates and 40 tampers (8 kinds x 5 certificates).
Tamper kinds: index_dropped (first index of derived 0), index_duplicated (first index of derived 0 listed twice -> it
cancels), rhs_flipped (the rhs of an equation used by derived 0), foreign_variable (an equation variable replaced by a
variable absent from the source), end_clause_removed (from the source), bound_exceeded (all derived equations removed ->
more than 2^20 solutions over X for s >= 21, or uncovered solutions), derived_removed (derived 0 removed), X_shuffled (X
reversed -- an acceptance-preserving control).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_al6_gf2_independent
Written by Opus (Claude Opus 5.5) for todo.md task AL6.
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

OUT = Path('experiments/results/al6-gf2-independent')


def tampers(cnf, cert):
    cl = [tuple(c) for c in cnf]
    cp = lambda: json.loads(json.dumps(cert))
    top = max(abs(l) for c in cl for l in c)
    out = []
    c = cp(); c['derived'][0] = c['derived'][0][1:]; out.append(('index_dropped', cl, c))
    c = cp(); c['derived'][0] = [c['derived'][0][0]] + c['derived'][0]; out.append(('index_duplicated', cl, c))
    c = cp(); k = c['derived'][0][0]; c['eqs'][k][1] ^= 1; out.append(('rhs_flipped', cl, c))
    c = cp(); k = c['derived'][0][0]; c['eqs'][k][0][0] = top + 7; out.append(('foreign_variable', cl, c))
    end = next(i for i, x in enumerate(cl) if len(x) == len(cert['X']) and {abs(l) for l in x} == set(cert['X']))
    out.append(('end_clause_removed', cl[:end] + cl[end + 1:], cert))
    c = cp(); c['derived'] = []; out.append(('bound_exceeded', cl, c))
    c = cp(); c['derived'] = c['derived'][1:]; out.append(('derived_removed', cl, c))
    c = cp(); c['X'] = c['X'][::-1]; out.append(('X_shuffled', cl, c))
    return out


def one(it):
    import experiments.claude_ak2_linear_chain as AK2
    cnf = AK2.build(it)
    rec, _ = AK2.recognize(cnf)
    v, cert = AK2.decide(rec)
    assert v == 'UNSAT'
    cl = [tuple(c) for c in cnf]
    t = time.process_time(); a = V14.check_cover(cl, cert); ta = time.process_time() - t
    t = time.process_time(); b = IND.check(cl, cert); tb = time.process_time() - t
    rows = [dict(seed=it['seed'], kind='original', v14=bool(a[0]), ind=bool(b[0]), equal=bool(a[0]) == bool(b[0]),
                 v14_cpu=round(ta, 3), ind_cpu=round(tb, 3), reasons=[a[1], b[1]])]
    if it['k'] == 0:                                           # tampers on the five s = 20 / 24 seed-0 certificates
        for kind, c2, cert2 in tampers(cnf, cert):
            a, b = V14.check_cover(c2, cert2), IND.check(c2, cert2)
            rows.append(dict(seed=it['seed'], kind=kind, v14=bool(a[0]), ind=bool(b[0]), equal=bool(a[0]) == bool(b[0]), reasons=[a[1], b[1]]))
    return rows


def main():
    import experiments.claude_ak2_linear_chain as AK2
    OUT.mkdir(parents=True, exist_ok=True)
    items = []
    for it in AK2.instances():
        if it['tag'] != 'unsat':
            continue
        k = int(it['seed'].rsplit(':', 1)[1])
        items.append(dict(it, k=1 if not (k == 0 and it['s'] in (20, 24) and it['d'] in (8, 10, 12)) else 0))
    # five tamper bases: s = 20 d = 8 / 10 / 12, s = 24 d = 8 / 10
    bases = [(20, 8), (20, 10), (20, 12), (24, 8), (24, 10)]
    for it in items:
        it['k'] = 0 if (it['s'], it['d']) in bases and it['seed'].endswith(':0') else 1
    with Pool(3) as pool:
        res = pool.map(one, items, chunksize=1)
    rows = [r for rr in res for r in rr]
    orig = [r for r in rows if r['kind'] == 'original']
    tam = [r for r in rows if r['kind'] != 'original']
    s = dict(load=os.getloadavg(), originals=len(orig), originals_equal=sum(r['equal'] for r in orig), originals_accept=sum(r['v14'] for r in orig),
             tampers=len(tam), tampers_equal=sum(r['equal'] for r in tam),
             by_kind={k: dict(n=sum(r['kind'] == k for r in tam), v14_accept=sum(r['v14'] for r in tam if r['kind'] == k),
                              ind_accept=sum(r['ind'] for r in tam if r['kind'] == k), equal=sum(r['equal'] for r in tam if r['kind'] == k))
                      for k in sorted({r['kind'] for r in tam})},
             disagreements=[r for r in rows if not r['equal']],
             cpu=dict(v14=round(sum(r['v14_cpu'] for r in orig), 2), independent=round(sum(r['ind_cpu'] for r in orig), 2)))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
