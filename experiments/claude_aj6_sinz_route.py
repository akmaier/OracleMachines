"""AJ6: AI1's structured Sinz proof inside a route -- registers recovered from the bytes of W6 02582 (wphp_sinz_5_64, a
frozen-run timeout), certified by v4 within one 10 s clock.

Recovery (per hole, from its local clauses; literals of the hole = its pigeon literals):
  s(i,1)   for each hole literal x: the auxiliary y with the binary clause (-x v y)
  order    the s(i,1) form a chain by binaries (-s(i-1,1) v s(i,1)); x_0 is the literal whose s(.,1) has no predecessor
  s(i,j)   j >= 2, i >= 1: the positive literal of the ternary (-x_i v -s(i-1,j-1) v s(i,j))
  s(0,j)   j >= 2: the auxiliary u with the unit (-u) and the binary (-u v s(1,j))
  last     standard Sinz has no registers for the last literal x_(P-1) (only (-x_(P-1) v -s(P-2,k))); it is placed last
  k        the largest j recovered
Certificate: every hole carries AI1's proof (L(i,j) = (-t[i][j-1] v s(i,j)), M(i) = (-t[i][k]), then the empty clause)
against v4's sequential counter over its literals in recovered order, unless its canon_signed key equals an earlier
hole's -- then a signed reference. One oracle-cert-4 capacity_hall over all pigeons and holes, verified by v4 in the same
process (reference checker) inside the 10 s clock (RLIMIT before reading).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_aj6_sinz_route W6DIR WORK
Written by Opus (Claude Opus 5.5) for todo.md task AJ6.
"""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import resource
import sys
import time


def recover(lits, local):
    L = set(lits)
    bins = [c for c in local if len(c) == 2]
    ters = [c for c in local if len(c) == 3]
    units = {-c[0] for c in local if len(c) == 1 and c[0] < 0}
    s1 = {}
    for a, b in bins:
        for x, y in ((a, b), (b, a)):
            if -x in L and y > 0 and y not in L:
                s1.setdefault(-x, y)
    missing = L - set(s1)
    if len(missing) > 1:
        return None, 's1 incomplete'                  # Sinz omits the register of the last literal only
    inv = {v: x for x, v in s1.items()}
    nxt = {}
    for a, b in bins:
        for p, q in ((a, b), (b, a)):
            if p < 0 and -p in inv and q in inv:
                nxt[-p] = q
    starts = set(inv) - set(nxt.values())
    if len(starts) != 1:
        return None, 'no unique chain start'
    order, v = [], starts.pop()
    while v is not None:
        order.append(inv[v])
        v = nxt.get(v)
    order += sorted(missing)                          # the register-less last literal x_(P-1)
    if len(order) != len(lits):
        return None, 'chain incomplete'
    s = {(i, 1): s1[x] for i, x in enumerate(order) if x in s1}
    tern = defaultdict(list)
    for c in ters:
        neg = frozenset(-l for l in c if l < 0)
        pos = [l for l in c if l > 0]
        if len(neg) == 2 and len(pos) == 1:
            tern[neg].append(pos[0])
    def s0(jj):
        tgt = s[(1, jj)]
        return next((-p for p, q in bins if p < 0 and q == tgt and -p in units), None) or \
            next((-q for p, q in bins if q < 0 and p == tgt and -q in units), None)
    last = len(order) - (1 if missing else 0)
    j = 1
    while j < len(lits):
        col = {}
        for i in range(1, last):
            cand = tern.get(frozenset((order[i], s[(i - 1, j)])))
            if not cand:
                break
            col[(i, j + 1)] = cand[0]
        if len(col) != last - 1:
            break
        s.update(col)
        u = s0(j + 1)                                   # s(0, j+1): forced-false unit chained into s(1, j+1)
        if u is None:
            return None, f's(0,{j + 1}) not found'
        s[(0, j + 1)] = u
        j += 1
    k = j
    return (order, s, k, bool(missing)), None


def proof(order, s, k, top, last_bare):
    """AI1's lemmas; when the last literal has no registers (standard Sinz), row P-1 contributes only M(P-1), which is RUP
    from M(P-2), L(P-2, k) and the clause (-x_(P-1) v -s(P-2, k))."""
    c = k + 1
    t = lambda i, j: top + i * c + j + 1
    lines = []
    P = len(order)
    for i in range(P):
        if not (last_bare and i == P - 1):
            for j in range(1, k + 1):
                lines.append([-t(i, j - 1), s[(i, j)]])
        lines.append([-t(i, k)])
    lines.append([])
    return lines


def worker(path, work, name):
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import experiments.claude_af6_hall_fixes as AF6
    import experiments.claude_ai1_sinz_proof as AI1
    import verify_certificate_v4 as V4
    import verify_model as VM
    T = time.process_time
    raw = Path(path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    fam, holes, rule = AF6.structure(cnf)
    t_struct = T()
    out, keys, refs, proofs = [], {}, 0, 0
    for h in holes:
        rec, why = recover(list(h['lits']), [tuple(c) for c in h['local']])
        if rec is None:
            print(json.dumps(dict(result=f'recovery failed: {why}', cpu=round(T(), 3))))
            return
        order, s, k, last_bare = rec
        local = [list(c) for c in h['local']]
        key = V4.canon_signed(order, [tuple(c) for c in local])
        if key in keys:
            out.append(dict(lits=order, c=k, local=local, counter='sequential', ref=keys[key], signed=True))
            refs += 1
        else:
            top = max([abs(l) for c in local for l in c] + [abs(l) for l in order])
            keys[key] = len(out)
            out.append(dict(lits=order, c=k, local=local, counter='sequential', proof=proof(order, s, k, top, last_bare)))
            proofs += 1
    d = Path(work)
    d.mkdir(parents=True, exist_ok=True)
    (d / f'{name}.cnf').write_bytes(raw)
    p = d / f'{name}.cert.json'
    p.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=hashlib.sha256(raw).hexdigest(), kind='capacity_hall',
                                 pigeons=[list(x) for x in fam], holes=out)))
    t_build = T()
    ok, why = V4.verify(p)
    print(json.dumps(dict(result='certified' if ok else f'rejected {why}', k=out[0]['c'], holes=len(out), proofs=proofs, refs=refs,
                          proof_lines=len(out[0]['proof']), structure_cpu=round(t_struct, 3), build_cpu=round(t_build - t_struct, 3),
                          verify_cpu=round(T() - t_build, 3), cpu=round(T(), 3))), flush=True)


def main(w6, work):
    import subprocess
    out = Path('experiments/results/aj6-sinz-route')
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for sid in ('02582', '02580'):
        pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_aj6_sinz_route', 'one', str(Path(w6) / 'src' / f'{sid}.cnf'), work, sid],
                            capture_output=True, text=True)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        r = dict(id=sid, **(ev[-1] if ev else dict(result='timeout (10 s)' if pr.returncode in (-24, -9, 152, 137) else f'error {pr.stderr[-200:]}')))
        rows.append(r)
        print(json.dumps(r))
    (out / 'run.json').write_text(json.dumps(rows, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(*sys.argv[2:5])
    else:
        main(*sys.argv[1:3])
