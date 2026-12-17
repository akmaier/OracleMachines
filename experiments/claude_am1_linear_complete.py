"""AM1: AK2's linear certificate is complete for every affine chain (proof in the doc) -- count check on all 60 UNSAT
certificates of AD4 and AK2.
For each UNSAT source (AD4's 36, AK2's 24; regenerated with their frozen builds): the rule's reachable affine space
p_t + span(D_t), dim D_t (= d, the Krylov dimension, since t >= d), the number of derived equations (= s - dim D_t),
each derived equation's support after summation (must lie inside X = B_t, with the controls cancelled), the total number
of equation indices (sum over derived equations of the per-layer combination popcounts plus the x_0 units), and v14's
verdict.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_am1_linear_complete
Written by Opus (Claude Opus 5.5) for todo.md task AM1.
"""
import json
from multiprocessing import Pool
import os
from pathlib import Path
import sys

sys.path.insert(0, 'verifier')
import verify_certificate_v14 as V14   # noqa: E402

OUT = Path('experiments/results/am1-linear-complete')


def one(item):
    import experiments.claude_ad4_affine_chain as AD4
    import experiments.claude_ak2_linear_chain as AK2
    fam, it = item
    cnf = (AD4 if fam == 'AD4' else AK2).build(it)
    rec, _ = AK2.recognize(cnf)
    p, D = rec['p0'], []
    for L in rec['layers']:
        p = AK2.matvec(L['M'], p) ^ L['r']
        cols = [sum(1 << i for i, g in enumerate(L['G']) if g >> k & 1) for k in range(len(L['ctrl']))]
        D = list(AK2.span_basis([AK2.matvec(L['M'], dd) for dd in D] + cols).values())
    dim = len(D)
    v, cert = AK2.decide(rec)
    X = set(cert['X'])
    supports_ok = True
    for d in cert['derived']:
        acc = set()
        for k in d:
            acc ^= set(cert['eqs'][k][0])
        supports_ok &= acc <= X
    ok, _ = V14.check_cover([tuple(c) for c in cnf], cert)
    return dict(family=fam, s=it['s'], d=it['d'], t=it['t'], seed=it['seed'], dim=dim, derived=len(cert['derived']),
                derived_is_s_minus_dim=len(cert['derived']) == it['s'] - dim, dim_is_d=dim == it['d'],
                terms=sum(map(len, cert['derived'])), supports_in_X=supports_ok, v14=ok, controls_per_layer=sorted({len(L['ctrl']) for L in rec['layers']}))


def main():
    import experiments.claude_ad4_affine_chain as AD4
    import experiments.claude_ak2_linear_chain as AK2
    OUT.mkdir(parents=True, exist_ok=True)
    items = [('AD4', it) for it in AD4.instances() if it['tag'] == 'unsat'] + [('AK2', it) for it in AK2.instances() if it['tag'] == 'unsat']
    with Pool(3) as pool:
        rows = pool.map(one, items, chunksize=1)
    s = dict(load=os.getloadavg(), certificates=len(rows), dim_is_d=sum(r['dim_is_d'] for r in rows),
             derived_is_s_minus_dim=sum(r['derived_is_s_minus_dim'] for r in rows), supports_in_X=sum(r['supports_in_X'] for r in rows),
             v14=sum(r['v14'] for r in rows), controls_per_layer=sorted({c for r in rows for c in r['controls_per_layer']}),
             terms_range=[min(r['terms'] for r in rows), max(r['terms'] for r in rows)])
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
