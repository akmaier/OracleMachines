"""AM11: layer-varying affine chains x_j = A_j x_(j-1) + c_j b_j (a different invertible A_j and b_j per layer) -- AK2's
linear rule still decides every source within 10 s with v14 certificates; AD4's reachability rule's cost unchanged.
Generator (frozen here): a common invertible P (s x s); per layer A_j = P diag(C_j, D_j) P^-1 with C_j a random
invertible d x d and D_j a random invertible (s - d) x (s - d) matrix, b_j = P (u_j, 0) with u_j a random nonzero
d-vector -- so every layer maps V = P (GF(2)^d x 0) into itself and the reachable set lies in V (all of V for the drawn
seeds once t >= d, checked by the reachable-set computation). Layer encoding exactly AD4's (Tseitin XOR chains, c_j
first, bits in a seeded order). Siblings: UNSAT R = reachable set, SAT R = reachable set minus one point. Signed
permutation as AD4.
Panel: s in 12, 16, 20, 24; d in 6, 8; t = 2s; seeds 'am11:panel:s:d:k', k = 0, 1; both siblings -- 32 sources.
Arms: linear (AK2.arm, 10 s slice, v14 / model check), reach (AD4's recognize + decide + v11 / model check, 60 s slice).
Compare reach's CPU with AK10's fixed-A measurements (s = 16: d = 6 3.9 - 5.6 s, d = 8 14.2 - 19.1 s).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_am11_varying_chain
Written by Opus (Claude Opus 5.5) for todo.md task AM11.
"""
from collections import Counter
import json
from multiprocessing import Pool
import os
from pathlib import Path
import random
import time

OUT = Path('experiments/results/am11-varying-chain')


def maps(s, d, t, seed):
    import experiments.claude_ad4_affine_chain as AD4
    rng = random.Random(f'am11:map:{seed}')
    P = AD4._rand_inv(s, rng)
    Pi = AD4._inv(P)
    layers = []
    for _ in range(t):
        C = AD4._rand_inv(d, rng)
        D = AD4._rand_inv(s - d, rng)
        Ap = [[0] * s for _ in range(s)]
        for i in range(d):
            for j in range(d):
                Ap[i][j] = C[i][j]
        for i in range(s - d):
            for j in range(s - d):
                Ap[d + i][d + j] = D[i][j]
        A = AD4._matmul(AD4._matmul(P, Ap), Pi)
        u = [0] * d
        while not any(u):
            u = [rng.randint(0, 1) for _ in range(d)]
        b = [sum(P[i][k] & u[k] for k in range(d)) & 1 for i in range(s)]
        layers.append((A, b))
    return layers


def reach(s, layers):
    import experiments.claude_ad4_affine_chain as AD4
    S = {0}
    for A, b in layers:
        S = {AD4.apply(A, b, v, e) for v in S for e in (0, 1)}
    return S


def chain(s, d, t, R, seed):
    layers = maps(s, d, t, seed)
    rng = random.Random(f'am11:order:{seed}')
    x = lambda j, i: j * s + i + 1
    c = lambda j: (t + 1) * s + j
    nxt = [(t + 1) * s + t + 1]
    cnf = [(-x(0, i),) for i in range(s)]

    def xor3(p, q, r):
        return [(-p, -q, -r), (p, q, -r), (p, -q, r), (-p, q, r)]
    for j in range(1, t + 1):
        A, b = layers[j - 1]
        for i in range(s):
            terms = [x(j - 1, k) for k in range(s) if A[i][k]]
            rng.shuffle(terms)
            if b[i]:
                terms = [c(j)] + terms
            out = x(j, i)
            if len(terms) == 1:
                cnf += [(-terms[0], out), (terms[0], -out)]
                continue
            acc = terms[0]
            for k, term in enumerate(terms[1:]):
                if k == len(terms) - 2:
                    r = out
                else:
                    r = nxt[0]
                    nxt[0] += 1
                cnf += xor3(acc, term, r)
                acc = r
    for r in sorted(R):
        cnf.append(tuple((-x(t, i) if (r >> i) & 1 else x(t, i)) for i in range(s)))
    return cnf


def build(it):
    import experiments.claude_ab3_signed_recovery as AB3
    layers = maps(it['s'], it['d'], it['t'], it['seed'])
    S = reach(it['s'], layers)
    drop = random.Random(f'am11:drop:{it["seed"]}').choice(sorted(S))
    R = sorted(S) if it['tag'] == 'unsat' else sorted(S - {drop})
    return AB3.signed_perm(chain(it['s'], it['d'], it['t'], R, it['seed']), f"am11:perm:{it['seed']}:{it['tag']}"), len(S)


def reach_arm(cnf):
    import experiments.claude_ad4_affine_chain as AD4
    import experiments.claude_v93_cdcl_slice as V93

    def go():
        rec, why = AD4.recognize(cnf)
        if rec is None:
            return 'declined', why
        v, ev = AD4.decide(rec)
        return v, AD4.check(cnf, v, ev)
    t0 = time.process_time()
    try:
        r = V93.run_slice(go, 60.0)
    except V93.Slice:
        r = None
    cpu = round(time.process_time() - t0, 3)
    if r is None:
        return dict(result='timeout', cpu=cpu)
    v, ok = r
    return dict(result=v if ok is True else (v if v == 'declined' else f'{v}_unchecked'), cpu=cpu)


def one(it):
    import experiments.claude_ak2_linear_chain as AK2
    cnf, size = build(it)
    row = dict(it, clauses=len(cnf), reach_size=size)
    r, _ = AK2.arm('linear', cnf)
    row['linear'] = r
    row['reach'] = reach_arm(cnf)
    print(json.dumps(row), flush=True)
    return row


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    items = [dict(s=s, d=d, t=2 * s, seed=f'am11:panel:{s}:{d}:{k}', tag=tag) for s in (12, 16, 20, 24) for d in (6, 8) for k in (0, 1) for tag in ('unsat', 'sat')]
    with Pool(3) as pool:
        rows = pool.map(one, items, chunksize=1)
    truth = lambda r: r['tag'].upper()
    s = dict(load=os.getloadavg(), sources=len(rows), reach_size_is_2d=sum(r['reach_size'] == 2 ** r['d'] for r in rows),
             linear=dict(correct=sum(r['linear']['result'] == truth(r) for r in rows), outcomes=dict(Counter(r['linear']['result'] for r in rows)),
                         max_cpu=max(r['linear']['cpu'] for r in rows)),
             reach=dict(correct=sum(r['reach']['result'] == truth(r) for r in rows), outcomes=dict(Counter(r['reach']['result'] for r in rows)),
                        cpu_by_sd={f"s{s_}_d{d}": [r['reach']['cpu'] for r in rows if (r['s'], r['d']) == (s_, d)] for s_ in (12, 16, 20, 24) for d in (6, 8)}),
             wrong=sum(r[a]['result'] in ('SAT', 'UNSAT') and r[a]['result'] != truth(r) for r in rows for a in ('linear', 'reach')))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
