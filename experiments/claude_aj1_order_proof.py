"""AJ1: a structured capacity proof for the order-encoded hole (W6's wphp_order family) against v4's sequential counter,
at every size -- and the W6 order sources certified through it.

Order hole over x_0 .. x_(P-1), capacity k, registers s(i, j) for j = 1 .. k + 1 ('exactly the order bit: at least j of
x_0 .. x_i', both directions), as W6's generator writes it:
  row 0: (-x_0 v s(0,1)), (-s(0,1) v x_0), units (-s(0,j)) for j >= 2
  row i >= 1, j = 1 .. k+1: forward (-s(i-1,j) v s(i,j)), (-x_i v -s(i-1,j-1) v s(i,j)) [j = 1: (-x_i v s(i,1))];
                           backward (-s(i,j) v x_i v s(i-1,j)), (-s(i,j) v s(i-1,j) v s(i-1,j-1)) [j = 1: (-s(i,1) v x_i v s(i-1,1))]
  the unit (-s(P-1, k+1))
Proof against v4's at_least(lits, k + 1) (t[i][j] => at least j + 1 of x_0 .. x_i): for i = 0 .. P-1 and j = 1 .. k+1 the
lemma L(i, j) = (-t[i][j-1] v s(i, j)), then the empty clause. L(i, j) is RUP exactly as in AI1 (only the forward clauses
are used); the empty clause: the counter's unit t[P-1][k] and L(P-1, k+1) give s(P-1, k+1), against the unit. Lines:
P (k + 1) + 1.
Checks: (a) every k = 1 .. 6, P = k + 1 .. 60 and stride 17 to 400: the hole alone with check_rup; (b) whole order-encoded
wphp sources (k = 2 .. 5, n = 8 / 32 / 64) through v4 with one proof + signed references; (c) the route on W6's order
sources (02862 wphp_order_3_64, 02870 wphp_order_4_64, and their 32-hole siblings): AJ6's register recovery, this proof,
v4 in one 10 s clock.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_aj1_order_proof W6DIR WORK
Written by Opus (Claude Opus 5.5) for todo.md task AJ1.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/aj1-order-proof')


def order_hole(lits, k, first):
    v = first
    s = {}
    for i in range(len(lits)):
        for j in range(1, k + 2):
            v += 1
            s[(i, j)] = v
    cl = [[-lits[0], s[(0, 1)]], [-s[(0, 1)], lits[0]]] + [[-s[(0, j)]] for j in range(2, k + 2)]
    for i in range(1, len(lits)):
        x = lits[i]
        for j in range(1, k + 2):
            cl.append([-s[(i - 1, j)], s[(i, j)]])
            cl.append([-x, s[(i, j)]] if j == 1 else [-x, -s[(i - 1, j - 1)], s[(i, j)]])
            cl.append([-s[(i, j)], x, s[(i - 1, j)]])
            if j > 1:
                cl.append([-s[(i, j)], s[(i - 1, j)], s[(i - 1, j - 1)]])
    cl.append([-s[(len(lits) - 1, k + 1)]])
    return cl, s, v


def proof(order, s, k, top):
    c = k + 1
    t = lambda i, j: top + i * c + j + 1
    return [[-t(i, j - 1), s[(i, j)]] for i in range(len(order)) for j in range(1, k + 2)] + [[]]


def check_hole(k, P):
    sys.path.insert(0, 'verifier')
    import verify_certificate as V1
    lits = list(range(1, P + 1))
    local, s, top = order_hole(lits, k, P)
    pf = proof(lits, s, k, top)
    t0 = time.process_time()
    ok, why = V1.check_rup(V1.normalize(local + V1.at_least(lits, k + 1, top)), pf)
    return dict(k=k, P=P, lines=len(pf), formula=P * (k + 1) + 1, ok=ok, why=why, cpu=round(time.process_time() - t0, 3))


def full_source(k, n, work):
    sys.path.insert(0, 'verifier')
    import verify_certificate_v4 as V4
    P = k * n + 1
    x = lambda p, h: p * n + h + 1
    cnf = [[x(p, h) for h in range(n)] for p in range(P)]
    top, holes = P * n, []
    for h in range(n):
        lits = [x(p, h) for p in range(P)]
        local, s, top = order_hole(lits, k, top)
        cnf += local
        holes.append((lits, local, s))
    raw = (f'p cnf {top} {len(cnf)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in cnf)).encode()
    l0, loc0, s0 = holes[0]
    top0 = max([abs(l) for c in loc0 for l in c] + [abs(l) for l in l0])
    out = [dict(lits=l0, c=k, local=loc0, counter='sequential', proof=proof(l0, s0, k, top0))]
    out += [dict(lits=l, c=k, local=loc, counter='sequential', ref=0, signed=True) for l, loc, _ in holes[1:]]
    d = Path(work)
    d.mkdir(parents=True, exist_ok=True)
    (d / f'o{k}_{n}.cnf').write_bytes(raw)
    p = d / f'o{k}_{n}.cert.json'
    p.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=hashlib.sha256(raw).hexdigest(), kind='capacity_hall', pigeons=cnf[:P], holes=out)))
    t = time.process_time()
    ok, why = V4.verify(p)
    for q in d.glob(f'o{k}_{n}.*'):
        q.unlink()
    return dict(k=k, n=n, clauses=len(cnf), accepted=ok, why=why, verify_cpu=round(time.process_time() - t, 3))


def route(path, work, name):
    """AJ6's recovery + this proof, one 10 s clock."""
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import experiments.claude_af6_hall_fixes as AF6
    import experiments.claude_aj6_sinz_route as AJ6
    import verify_certificate_v4 as V4
    import verify_model as VM
    T = time.process_time
    raw = Path(path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    fam, holes, _ = AF6.structure(cnf)
    out, keys = [], {}
    for h in holes:
        rec, why = AJ6.recover(list(h['lits']), [tuple(c) for c in h['local']])
        if rec is None:
            print(json.dumps(dict(result=f'recovery failed: {why}', cpu=round(T(), 3))))
            return
        order, s, kk, bare = rec
        k = kk - 1                                      # k + 1 register columns
        local = [list(c) for c in h['local']]
        key = V4.canon_signed(order, [tuple(c) for c in local])
        if key in keys:
            out.append(dict(lits=order, c=k, local=local, counter='sequential', ref=keys[key], signed=True))
        else:
            top = max([abs(l) for c in local for l in c] + [abs(l) for l in order])
            keys[key] = len(out)
            out.append(dict(lits=order, c=k, local=local, counter='sequential', proof=proof(order, s, k, top)))
    d = Path(work)
    d.mkdir(parents=True, exist_ok=True)
    (d / f'{name}.cnf').write_bytes(raw)
    p = d / f'{name}.cert.json'
    p.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=hashlib.sha256(raw).hexdigest(), kind='capacity_hall',
                                 pigeons=[list(x) for x in fam], holes=out)))
    tb = T()
    ok, why = V4.verify(p)
    print(json.dumps(dict(result='certified' if ok else f'rejected {why}', k=out[0]['c'], holes=len(out), proofs=len(keys),
                          proof_lines=len(out[0]['proof']), build_cpu=round(tb, 3), verify_cpu=round(T() - tb, 3), cpu=round(T(), 3))), flush=True)


def main(w6, work):
    OUT.mkdir(parents=True, exist_ok=True)
    holes = [check_hole(k, P) for k in range(1, 7) for P in list(range(k + 1, 61)) + list(range(61, 401, 17))]
    full = [full_source(k, n, work) for k in (2, 3, 4, 5) for n in (8, 32, 64)]
    w6rows = []
    for sid in ('02862', '02870', '02860', '02868'):
        pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_aj1_order_proof', 'route', str(Path(w6) / 'src' / f'{sid}.cnf'), work, sid],
                            capture_output=True, text=True)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        w6rows.append(dict(id=sid, **(ev[-1] if ev else dict(result='timeout (10 s)' if pr.returncode in (-24, -9, 152, 137) else f'error {pr.stderr[-200:]}'))))
    s = dict(hole_checks=len(holes), valid=sum(r['ok'] for r in holes), formula_exact=sum(r['lines'] == r['formula'] for r in holes),
             max_lines=max(r['lines'] for r in holes), full_sources=full, w6=w6rows)
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in holes))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k != 'full_sources'}, indent=1))
    for f in full:
        print(f)


if __name__ == '__main__':
    if sys.argv[1] == 'route':
        route(*sys.argv[2:5])
    else:
        main(*sys.argv[1:3])
