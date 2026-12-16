"""AI1: a structured capacity proof for Sinz's sequential-counter hole against v4's sequential counter, at every size.

Sinz hole over x_0 .. x_(P-1) with capacity k (registers s(i, j) = 'at least j of x_0 .. x_i', j = 1 .. k):
  (-x_i v s(i,1)); for i >= 1: (-s(i-1,j) v s(i,j)), (-x_i v -s(i-1,j-1) v s(i,j)) for j >= 2, and (-x_i v -s(i-1,k)).
v4 adds at_least(lits, k + 1) on fresh t[i][j] ('at least j + 1 of x_0 .. x_i' implies-direction):
  (t[P-1][k]); (-t[0][0] v x_0); (-t[0][j]) for j >= 1; (-t[i][0] v t[i-1][0] v x_i);
  (-t[i][j] v t[i-1][j] v x_i), (-t[i][j] v t[i-1][j] v t[i-1][j-1]) for j >= 1.
Proof (all lines RUP, in this order), for i = 0 .. P-1:
  for j = 1 .. k:  L(i, j) = (-t[i][j-1] v s(i, j))           [t says >= j  =>  s says >= j]
  then             M(i)    = (-t[i][k])                        [never >= k + 1]
and finally the empty clause (t[P-1][k] is a unit of the counter).
RUP of L(i, j): assume t[i][j-1], -s(i,j). Source (-s(i-1,j) v s(i,j)) gives -s(i-1,j); L(i-1,j) gives -t[i-1][j-1];
counter clauses give x_i and (j >= 2) t[i-1][j-2]; L(i-1,j-1) gives s(i-1,j-1); source (-x_i v -s(i-1,j-1) v s(i,j))
conflicts (j = 1: (-x_i v s(i,1)) conflicts). i = 0: (-t[0][0] v x_0) and (-x_0 v s(0,1)); t[0][j] for j >= 1 are false
units. RUP of M(i): t[i][k] gives (with M(i-1)) x_i and t[i-1][k-1], L(i-1,k) gives s(i-1,k), and (-x_i v -s(i-1,k))
conflicts. Lines: P k + P + 1 = O(P k).
Check: for k = 1 .. 6 and P = k + 1 .. 400 (step 1 to 60, then stride 17), the hole alone (local + v4's counter) with
the proof is checked by verify_certificate.check_rup and its length compared with the formula; then a full source
(AH1's wphp with every hole Sinz-encoded, n = P // k - ... chosen so P = k n + 1) is certified by v4 with one proof and
signed references, and timed against 10 s for n = 64.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ai1_sinz_proof WORK
Written by Opus (Claude Opus 5.5) for todo.md task AI1.
"""
import hashlib
import json
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/ai1-sinz-proof')


def sinz(lits, k, first):
    s = {}
    v = first
    for i in range(len(lits)):
        for j in range(1, k + 1):
            v += 1
            s[(i, j)] = v
    cl = []
    for i, x in enumerate(lits):
        cl.append([-x, s[(i, 1)]])
        if i > 0:
            for j in range(1, k + 1):
                cl.append([-s[(i - 1, j)], s[(i, j)]])
                if j > 1:
                    cl.append([-x, -s[(i - 1, j - 1)], s[(i, j)]])
            cl.append([-x, -s[(i - 1, k)]])
    return cl, s, v


def proof(lits, s, k, top):
    c = k + 1
    t = lambda i, j: top + i * c + j + 1
    lines = []
    for i in range(len(lits)):
        for j in range(1, k + 1):
            lines.append([-t(i, j - 1), s[(i, j)]])
        lines.append([-t(i, k)])
    lines.append([])
    return lines


def check_hole(k, P):
    sys.path.insert(0, 'verifier')
    import verify_certificate as V1
    lits = list(range(1, P + 1))
    local, s, top = sinz(lits, k, P)
    pf = proof(lits, s, k, top)
    prob = V1.normalize(local + V1.at_least(lits, k + 1, top))
    t0 = time.process_time()
    ok, why = V1.check_rup(prob, pf)
    return dict(k=k, P=P, lines=len(pf), formula=P * k + P + 1, ok=ok, why=why, cpu=round(time.process_time() - t0, 3))


def full_source(k, n, work):
    """wphp(k, n) with every hole Sinz-encoded; certificate: hole 0 with the structured proof, the others signed refs."""
    sys.path.insert(0, 'verifier')
    import verify_certificate_v4 as V4
    P = k * n + 1
    x = lambda p, h: p * n + h + 1
    cnf = [[x(p, h) for h in range(n)] for p in range(P)]
    top = P * n
    holes = []
    for h in range(n):
        lits = [x(p, h) for p in range(P)]
        local, s, top2 = sinz(lits, k, top)
        top = top2
        cnf += local
        holes.append((lits, local, s))
    raw = (f'p cnf {top} {len(cnf)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in cnf)).encode()
    t0 = time.process_time()
    l0, loc0, s0 = holes[0]
    t0top = max([abs(l) for c in loc0 for l in c] + [abs(l) for l in l0])
    out = [dict(lits=l0, c=k, local=loc0, counter='sequential', proof=proof(l0, s0, k, t0top))]
    out += [dict(lits=l, c=k, local=loc, counter='sequential', ref=0, signed=True) for l, loc, _ in holes[1:]]
    d = Path(work)
    d.mkdir(parents=True, exist_ok=True)
    (d / f's{k}_{n}.cnf').write_bytes(raw)
    p = d / f's{k}_{n}.cert.json'
    p.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=hashlib.sha256(raw).hexdigest(), kind='capacity_hall',
                                 pigeons=cnf[:P], holes=out)))
    build = round(time.process_time() - t0, 3)
    t1 = time.process_time()
    ok, why = V4.verify(p)
    return dict(k=k, n=n, pigeons=P, clauses=len(cnf), accepted=ok, why=why, build_cpu=build, verify_cpu=round(time.process_time() - t1, 3))


def main(work):
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for k in range(1, 7):
        Ps = list(range(k + 1, 61)) + list(range(61, 401, 17))
        for P in Ps:
            rows.append(check_hole(k, P))
    full = [full_source(k, n, work) for k in (2, 3, 4, 5) for n in (8, 32, 64)]
    s = dict(hole_checks=len(rows), valid=sum(r['ok'] for r in rows), formula_exact=sum(r['lines'] == r['formula'] for r in rows),
             max_lines=max(r['lines'] for r in rows), max_check_cpu=max(r['cpu'] for r in rows), full_sources=full)
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
