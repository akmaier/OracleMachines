"""N29-03: audit of the selected heavy-path nodes in sections 3-5 of the dawn review.

Arithmetic (exact integers):
  * windows a_1 = m + 1, h_i = D(a_i - 1), a_{i+1} = h_i + q + 2: the forced-count ranges [a_i + 1, h_i + q + 1] are
    pairwise disjoint, the closed form h_i = D^i m + (q + 1) D (D^(i-1) - 1)/(D - 1) and the section 5 bound
    h_{q+1} <= D^(q+1)(m + (q+1)/(D-1)) <= 2 D^(q+1) m (for m >= q + 1) hold; section 4 endpoints [m+1, Dm],
    [Dm+3, D^2 m + 2D] and n/2 - 1 > L on the 30 cap pairs; the L = D = 3 example [19, 54], [57, 168];
  * section 5 with L = 3, D = 2, s = 1 (d = 2), m = 256, R_1 = 4, R_2 = 2048: q = 2 R_1 gives h_{q+1} <= u_2/d, and
    the lower count 1 + u_1 + (u_i - u_1)/d - w >= 1 + u_1(1 - 1/d) > L at w = h_{q+1}.

Unit propagation on a miniature of the construction (n = 8, t = x8, intermediate widths 4..7 with chain clauses,
full variants including the c = x7 changes, q = 2 private units; both the all-positive model and the model with the
negative unit on c), over random node record sets with n - w >= 2:
  * on empty input only variables with a unit inside, and x1, are forced; once x1 is true or its unit is inside,
    every nonunit is satisfied;
  * visibility: a full record outside makes every unit variable inside shared; all full records inside make every
    core variable without its unit inside shared;
  * for every exposure above n (shared plus random extras) the number of exposed literals forced on empty input
    lies in [w + 1, w + q + 1];
  * negative-c model, all full records inside, x1 without its unit inside: the section 4 inputs (x1 = c = 0, the other
    visible core variables true, optionally one visible z false) each conflict, so there are at least n - w - 1.

Writes experiments/results/n29-03-heavy/heavy.json.
"""
import itertools
import json
import random
import sys
from pathlib import Path

from experiments.claude_g27_01_types import UP

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/n29-03-heavy'


def windows(m, D, q):
    a, out = m + 1, []
    for _ in range(q + 1):
        h = D * (a - 1)
        out.append((a, h))
        a = h + q + 2
    return out


def arithmetic():
    ok, rows = True, 0
    for L in range(1, 7):
        for D in range(2, 7):
            for q in range(0, 6):
                m = max(32, q + 1, L)
                w = windows(m, D, q)
                ranges = [(a + 1, h + q + 1) for a, h in w]
                ok &= all(ranges[i][1] < ranges[i + 1][0] for i in range(q))
                for i, (a, h) in enumerate(w, 1):
                    ok &= (D - 1) * h == (D - 1) * D ** i * m + (q + 1) * D * (D ** (i - 1) - 1)
                hq = w[-1][1]
                ok &= (D - 1) * hq <= D ** (q + 1) * ((D - 1) * m + q + 1) and hq <= 2 * D ** (q + 1) * m
                rows += 1
            n = 2 * (D * D * 32 + 2 * D)
            w = windows(32, D, 1)
            ok &= w == [(33, 32 * D), (32 * D + 3, D * D * 32 + 2 * D)] and n // 2 - 1 > L and 2 * w[-1][1] <= n
    example = windows(18, 3, 1)
    ok &= example == [(19, 54), (57, 168)]
    L, D, d, m = 3, 2, 2, 256
    R1 = d * D
    R2 = 2 * d * D ** (2 * R1 + 1)
    u1, u2 = R1 * m, R2 * m
    q = 2 * R1
    hq = windows(m, D, q)[-1][1]
    s5 = dict(R=[R1, R2], q=q, h_q1=hq, u=[u1, u2], fits=d * hq <= u2,
              lower=1 + u1 + (u2 - u1) // d - hq, bound=1 + u1 - u1 // d)
    s5['ok'] = s5['fits'] and s5['lower'] >= s5['bound'] > L and m >= q + 1
    s5['self_window'] = windows(m, D, 0)[-1][1]
    s5['ok'] &= d * s5['self_window'] <= u1
    return dict(rows=rows, ok=ok and s5['ok'], example=example, section5=s5)


def miniature(neg_c, seed, count=1500):
    n, q, c = 8, 2, 7
    X = list(range(1, n + 1))
    priv = [9, 10]
    units = [(v,) for v in X if not (neg_c and v == c)] + ([(-c,)] if neg_c else []) + [(v,) for v in priv]
    chain = [(1,) + tuple(-i for i in range(2, j + 1)) for j in range(4, n)]
    ordinary = [(1, -2, 3, 8), (1, 2, -4, 5, 8), (1, -3, 4, 6, -7, 8), (1, 2, -3, -5, 6, 7, 8)]
    A = (1,) + tuple(-i for i in range(2, n + 1))
    flip = lambda S: tuple(-l if abs(l) in S else l for l in A)
    full = [A, flip({c})] + [flip({c, z}) for z in X if z not in (1, c)]
    recs = units + chain + ordinary + full
    var = lambda rs: {abs(l) for r in rs for l in r}
    rng = random.Random(seed)
    stats = dict(nodes=0, above_n=0, s4_nodes=0, s4_inputs=0)
    ok = True
    for _ in range(count):
        N = [r for r in recs if rng.random() < (0.7 if len(r) == 1 else 0.5)]
        if rng.random() < 0.3:
            N = [r for r in recs if r in full or (r != (1,) and r in N)]
        W = {abs(r[0]) for r in N if len(r) == 1 and abs(r[0]) in X}
        if not N or n - len(W) < 2:
            continue
        stats['nodes'] += 1
        rest = [r for r in recs if r not in N]
        val = UP([list(r) for r in N]).closure([])
        ok &= val is not None
        unitvars = {abs(r[0]) for r in N if len(r) == 1}
        forced = set(val)
        ok &= forced <= unitvars | {1}
        if val.get(1):
            ok &= all(any(val.get(abs(l)) == (l > 0) for l in r) for r in N if len(r) > 1)
        shared = var(N) & var(rest)
        if any(r in rest for r in full):
            ok &= W <= shared
        else:
            ok &= set(X) - W <= shared
        extra = sorted(var(N) - shared)
        for k in range(len(extra) + 1):
            E = shared | set(rng.sample(extra, k))
            if len(E) > n:
                stats['above_n'] += 1
                f = len(forced & E)
                ok &= len(W) + 1 <= f <= len(W) + q + 1
        if neg_c and all(r in N for r in full) and 1 not in W:
            stats['s4_nodes'] += 1
            vis = [v for v in X if v not in W]
            base = {v: (v not in (1, c)) for v in vis}
            inputs = [base] + [{**base, z: False} for z in vis if z not in (1, c)]
            up = UP([list(r) for r in N])
            hits = sum(up.closure([v if s else -v for v, s in a.items()]) is None for a in inputs)
            ok &= hits == len(inputs) >= n - len(W) - 1
            stats['s4_inputs'] += hits
    return dict(stats, ok=ok)


def main():
    ar = arithmetic()
    mini = {'positive': miniature(False, 0), 'negative_c': miniature(True, 1)}
    out = dict(arithmetic=ar, miniature=mini)
    print(json.dumps(out), flush=True)
    ok = ar['ok'] and all(v['ok'] and v['nodes'] > 0 and v['above_n'] > 0 for v in mini.values())
    ok &= mini['negative_c']['s4_nodes'] > 0
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'heavy.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
