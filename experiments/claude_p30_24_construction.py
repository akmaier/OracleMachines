"""P30-24: independent checks of Sections 3-4 of the December 30 evening proof (grouping construction).

  * W: explicit double sum versus the closed form d(N/B)[s(c(c+1)/2-1) + z'a] - z'(N-1)/(B-1), c = min(B, floor((a-1)/s)),
    z' = B - c, for B = 2..7, d = 1..4, s = 1..6, a = s+1..s+14;
  * offsets: for the same parameter ranges the level intervals [jha, jha + w_j(h)] start above a+s, are disjoint and
    increasing in (h, j), end below (B+1)ha <= 2Bha, and each return uses at most the jhs isolates present;
  * sizes at (L, D, r) = (1, 2, 2), n = 2^180, p = floor(q_0/8) (morning q_0, u_1 from the P30-09 scaling):
      - obstruction: the largest f with min over j of M(q = f + p) <= n - m - 1 (Section 2 bound, t = ceil(log2 q));
      - construction: the Section 4 recipe (R, B, d, N, a, s) at the archived f and the sufficient conditions
        b_0 = floor((n-N)/W) in [1, A], ceil((n-N-b_0 W)/(m-1)) <= f - Na, Na <= f, Ns <= p, N <= u_1 - r, a > s >= 1;
  * counterexample family f = floor(c n log2(l) / (m l)) with c = 1 and c = 6 at n = 2^180, 2^512, 2^2048:
    c = 1 excluded locally (M <= n-m-1), c = 6 excluded strictly (M_s <= n-m-1) and constructible locally.

Writes experiments/results/p30-24-construction/construction.json.
"""
import itertools
import json
import math
import sys
from pathlib import Path

from experiments.claude_p30_09_paths import B as Bpath, scaling

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/p30-24-construction'


def cdiv(a, b):
    return -(-a // b)


def W_sum(B, d, s, a):
    N = B ** d
    tot = 0
    for i in range(d):
        h = B ** i
        for j in range(2, B + 1):
            tot += (N // (B * h)) * min(j * h * s, h * a - 1)
    return tot


def W_closed(B, d, s, a):
    N = B ** d
    c = min(B, (a - 1) // s)
    z = B - c
    num = d * (N // B) * (s * (c * (c + 1) // 2 - 1) + z * a) * (B - 1) - z * (N - 1)
    assert num % (B - 1) == 0
    return num // (B - 1)


def formulas():
    ok, cases, off_ok = True, 0, True
    for B, d, s in itertools.product(range(2, 8), range(1, 5), range(1, 7)):
        for a in range(s + 1, s + 15):
            ok &= W_sum(B, d, s, a) == W_closed(B, d, s, a)
            cases += 1
            prev_end = a + s
            for i in range(d):
                h = B ** i
                for j in range(2, B + 1):
                    w = min(j * h * s, h * a - 1)
                    lo, hi = j * h * a, j * h * a + w
                    off_ok &= lo > prev_end and w <= j * h * s and hi < (B + 1) * h * a <= 2 * B * h * a
                    prev_end = hi
    return dict(cases=cases, closed_form=ok, offsets=off_ok)


def M_local(q, p, D, m):
    A = (D - 1) * m
    t = max(1, (q - 1).bit_length())
    best = None
    for j in range(1, 64):
        K = 2 ** j
        V = 4 * q + (p * (1 + t + K * t) + cdiv(q * t, j) if p else 0)
        M = (2 * q + 2) * D * m + 2 * A + 2 * (A + 3) * q + (A + 1) * V + q
        best = M if best is None or M < best else best
        if p == 0:
            break
    return best


def M_strict(q, f, D, m):
    A = (D - 1) * m
    return (2 * q + 2) * D * m + A * (4 * q + 2 * f + 1) + 1


def params(n, L=1, D=2, r=2):
    sc = scaling(L, D, r, n)
    m, q0 = sc['m'], sc['q'][0]
    u1 = D * Bpath(q0, D, m) + r + L
    return m, q0, u1, (n - 1).bit_length()


def construct(n, f, p, m, u1, D=2, r=2):
    A = (D - 1) * m
    l = (n - 1).bit_length()
    k = 2 ** r
    R = cdiv(f, p)
    logR = math.log2(R)
    Bf = R * math.ceil(logR)
    x = f // (Bf * Bf * l ** (k + 2))
    d = 0
    while Bf ** (d + 1) <= x:
        d += 1
    N = Bf ** d
    frac = int((1 - 1 / math.sqrt(logR)) * 10 ** 12)
    a = f * frac // (10 ** 12 * N)
    s = a // R
    if d < 1 or s < 1 or not a > s:
        return dict(ok=False, reason='degenerate', d=d, s=s)
    W = W_closed(Bf, d, s, a)
    b0 = (n - N) // W
    rem = cdiv(max(0, n - N - b0 * W), m - 1)
    conds = dict(b0_range=1 <= b0 <= A, remainder=rem <= f - N * a, Na=N * a <= f, Ns=N * s <= p,
                 N_supply=N <= u1 - r, a_gt_s=a > s >= 1, width=m < f + 1 <= n)
    return dict(ok=all(conds.values()), conditions=conds, d=d, B_bits=Bf.bit_length(), b0=b0)


def closable(n, f, p, m, u1, B, d, a, s, D=2, r=2):
    A = (D - 1) * m
    N = B ** d
    if not (a > s >= 1 and N * a <= f and N * s <= p and N <= u1 - r and m < f + 1 <= n):
        return False, None
    W = W_closed(B, d, s, a)
    if W <= 0:
        return False, None
    b0 = (n - N) // W
    rem = cdiv(max(0, n - N - b0 * W), m - 1)
    return 1 <= b0 <= A and rem <= f - N * a, b0


def search(n, f, p, m, u1):
    """Independent parameter search: binary joins, d levels, B a power of two, s = floor(p/N) capped below a."""
    for d in range(1, 10):
        for kb in range(1, 200):
            B = 2 ** kb
            N = B ** d
            if N > min(u1 - 2, f, p):
                break
            s = p // N
            lo, hi = s + 1, f // N
            if lo > hi:
                continue
            # the remainder condition is monotone enough in a to scan a geometric grid from the top
            a = hi
            while a >= lo:
                ok, b0 = closable(n, f, p, m, u1, B, d, a, min(s, a - 1))
                if ok:
                    return dict(B_bits=kb, d=d, a=a, s=min(s, a - 1), b0=b0)
                a = a - max(1, a // 64)
    return None


def sizes():
    out = {}
    n = 2 ** 180
    m, q0, u1, l = params(n)
    p = q0 // 8
    lo, hi = m, n
    while lo + 1 < hi:
        f = (lo + hi) // 2
        if M_local(f + p, p, 2, m) <= n - m - 1:
            lo = f
        else:
            hi = f
    f_con = 628770771287116840261202777465662606401014289097168
    out['n2^180'] = dict(p=p, obstruction_max_f=lo, archived_obstruction=72648057101041998613273182480442343268582199037474,
                         construction_recipe=construct(n, f_con, p, m, u1),
                         archived_parameters=closable(n, f_con, p, m, u1, 20811123654838304, 2,
                                                      1270308893820448469, 1116)[0],
                         search=search(n, f_con, p, m, u1))
    fam = {}
    for e in (180, 512, 2048):
        n = 2 ** e
        m, q0, u1, l = params(n)
        p = q0 // 8
        row = {}
        for c in (1, 6):
            f = c * n * int(math.log2(l) * 10 ** 9) // (10 ** 9 * m * l)
            q = f + p
            row[str(c)] = dict(local_excluded=M_local(q, p, 2, m) <= n - m - 1,
                               strict_excluded=M_strict(q, f, 2, m) <= n - m - 1,
                               constructible=search(n, f, p, m, u1) is not None)
        fam[str(e)] = row
    out['family'] = fam
    return out


def main():
    fo = formulas()
    sz = sizes()
    print(json.dumps(dict(formulas=fo, sizes=sz), sort_keys=True), flush=True)
    s180 = sz['n2^180']
    ok = fo['closed_form'] and fo['offsets']
    ok &= s180['obstruction_max_f'] == s180['archived_obstruction'] and s180['archived_parameters']
    data = dict(formulas=fo, sizes=sz)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'construction.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
