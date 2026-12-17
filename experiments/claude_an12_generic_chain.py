"""AN12: layer-varying affine chains with no common invariant subspace (generic invertible A_j, random nonzero b_j per
layer). The reachable affine hull is then all of GF(2)^s (checked: dim D_t = s), so the chain is UNSAT only when the end
clauses exclude all 2^s points. AK2's linear rule decides them (dim D_t = s: no derived equations; v14 enumerates the
2^s solutions against the end clauses), with CPU linear in the input (the 2^s end clauses are part of it).
Generator (frozen here): per layer A_j = a random invertible s x s matrix, b_j = a random nonzero vector (seed
'an12:map:<seed>'); AD4's layer encoding; siblings: UNSAT R = all 2^s points, SAT R = all but one (seeded); signed
permutation. Panel: s in 10, 12, 14, 16; t = 2s; seeds 'an12:panel:s:k', k = 0, 1; both siblings -- 16 sources.
Arm: linear (AK2.arm, 10 s slice; v14 / model check). Reported: outcomes, CPU, dim D_t, end clauses.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_an12_generic_chain
Written by Opus (Claude Opus 5.5) for todo.md task AN12.
"""
from collections import Counter
import json
from multiprocessing import Pool
import os
from pathlib import Path
import random

OUT = Path('experiments/results/an12-generic-chain')


def maps(s, t, seed):
    import experiments.claude_ad4_affine_chain as AD4
    rng = random.Random(f'an12:map:{seed}')
    out = []
    for _ in range(t):
        A = AD4._rand_inv(s, rng)
        b = [0] * s
        while not any(b):
            b = [rng.randint(0, 1) for _ in range(s)]
        out.append((A, b))
    return out


def build(it):
    import experiments.claude_ab3_signed_recovery as AB3
    import experiments.claude_am11_varying_chain as AM11
    s, t = it['s'], it['t']
    layers = maps(s, t, it['seed'])
    full = list(range(2 ** s))
    drop = random.Random(f'an12:drop:{it["seed"]}').randrange(2 ** s)
    R = full if it['tag'] == 'unsat' else [r for r in full if r != drop]
    orig = AM11.maps
    AM11.maps = lambda s_, d_, t_, seed_: layers                 # reuse AM11's encoder with these layers
    try:
        cnf = AM11.chain(s, 0, t, R, it['seed'])
    finally:
        AM11.maps = orig
    return AB3.signed_perm(cnf, f"an12:perm:{it['seed']}:{it['tag']}")


def one(it):
    import experiments.claude_ak2_linear_chain as AK2
    cnf = build(it)
    r, _ = AK2.arm('linear', cnf)
    rec, _ = AK2.recognize(cnf)
    dim = None
    if rec:
        p, D = rec['p0'], []
        for L in rec['layers']:
            cols = [sum(1 << i for i, g in enumerate(L['G']) if g >> k & 1) for k in range(len(L['ctrl']))]
            D = list(AK2.span_basis([AK2.matvec(L['M'], dd) for dd in D] + cols).values())
        dim = len(D)
    row = dict(it, clauses=len(cnf), end_clauses=2 ** it['s'] - (it['tag'] == 'sat'), dim=dim, linear=r)
    print(json.dumps(row), flush=True)
    return row


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    items = [dict(s=s, t=2 * s, seed=f'an12:panel:{s}:{k}', tag=tag) for s in (10, 12, 14, 16) for k in (0, 1) for tag in ('unsat', 'sat')]
    with Pool(3) as pool:
        rows = pool.map(one, items, chunksize=1)
    truth = lambda r: r['tag'].upper()
    s = dict(load=os.getloadavg(), sources=len(rows), dim_full=sum(r['dim'] == r['s'] for r in rows),
             correct=sum(r['linear']['result'] == truth(r) for r in rows), outcomes=dict(Counter(r['linear']['result'] for r in rows)),
             cpu_by_s={s_: [r['linear']['cpu'] for r in rows if r['s'] == s_] for s_ in (10, 12, 14, 16)},
             wrong=sum(r['linear']['result'] in ('SAT', 'UNSAT') and r['linear']['result'] != truth(r) for r in rows))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
