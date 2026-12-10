"""X31: linear constructions for encoded weak PHP at k >= 3 (X21's constructive gap).

X21 left 10 encoded weak-PHP UNSAT sources open because W78's generic proof
is too large (0.6 - 175 M lines): V72 bubble / commander / order at k = 3, 4.
  bubble     W44's construction (lemma family L(i, l) on the structural wire
             map; asserts V72's bytes) -- already existed, X21 did not use it
  commander  W70's decision-list construction (solver-free; asserts V72's
             bytes) -- already existed, X21 did not use it
  order      NEW. V72's order encoding is a two-directional unary prefix
             counter: s_i[j] <-> (at least j + 1 of x_0 .. x_i true), the same
             semantics and indexing as the verifier's sequential counter
             t[i][j] (verify_certificate.at_least). Lemmas, in order of i:
               L(i, j) = (-t[i][j] v s_i[j]),  j = 0 .. k
             each emitted by W92's emitter (RUP, branching on x_i and the
             previous registers t[i-1][*], s_{i-1}[*] only if unit
             propagation does not close it), then the empty clause (the
             verifier's unit t[m-1][k], L(m-1, k) and the encoding's unit
             (-s_{m-1}[k]) conflict). (k + 1) m lemmas.
Every certificate is written for the source's exact bytes (the X21
residual sources from W6's prepared directory) or for the generator's bytes
(scaling series k = 2 .. 4, n = 16 .. 64 for order), and checked by the
standalone verifier.

Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_x31_chain_constructions W6DIR
Written by Opus (Claude Opus 5.5) for todo.md task X31.
"""
import hashlib
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v72_heldout_encodings as V72
import experiments.claude_w6_cold_union as W6
import experiments.claude_w92_adder_up_tree as W92

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402

OUT = Path('experiments/results/x31-chain-constructions')


def order_with_registers(vs, k, fresh):
    n = len(vs)
    s_prev, out, regs = None, [], []
    for i, x in enumerate(vs):
        s = [fresh() for _ in range(k + 1)]
        for j in range(k + 1):
            up_a = s_prev[j] if s_prev else None
            up_b = (s_prev[j - 1] if j > 0 else True) if s_prev else (True if j == 0 else None)
            if up_a is not None:
                out.append((-up_a, s[j]))
            if up_b is True:
                out.append((-x, s[j]))
            elif up_b is not None:
                out.append((-x, -up_b, s[j]))
            cl1 = [-s[j], x] + ([up_a] if up_a is not None else [])
            out.append(tuple(cl1))
            if up_b is not True:
                cl2 = [-s[j]] + ([up_a] if up_a is not None else []) + ([up_b] if up_b is not None else [])
                out.append(tuple(cl2))
        regs.append(s)
        s_prev = s
    out.append((-s_prev[k],))
    return out, regs


def order_proof(vs, local, regs, k):
    top = max([abs(l) for c in local for l in c] + [abs(l) for l in vs])
    em = W92.Emitter(VC.normalize([tuple(c) for c in local] + [tuple(c) for c in VC.at_least(list(vs), k + 1, top)]))
    m = len(vs)
    t = [[top + i * (k + 1) + j + 1 for j in range(k + 1)] for i in range(m)]
    for i in range(m):
        bits = [vs[i]] + (t[i - 1] + regs[i - 1] if i else [])
        for j in range(k + 1):
            em.tree([-t[i][j], regs[i][j]], bits)
    em.tree([], [])
    return em.lines


def order_certificate(k, n):
    m = k * n + 1
    x = lambda i, j: i * n + j + 1
    pigeons = [[x(i, j) for j in range(n)] for i in range(m)]
    fresh = V62.Fresh(m * n)
    holes = []
    for j in range(n):
        vs = [x(i, j) for i in range(m)]
        local, regs = order_with_registers(vs, k, fresh)
        holes.append((vs, [list(c) for c in local], regs))
    raw = [tuple(p) for p in pigeons] + [tuple(c) for _, local, _ in holes for c in local]
    assert raw == [tuple(c) for c in V72.wphp(k, n, False, 'order')]
    vs0, local0, regs0 = holes[0]
    pr = order_proof(vs0, local0, regs0, k)
    hs = [dict(lits=vs0, c=k, local=local0, counter='sequential', proof=pr)]
    hs += [dict(lits=vs, c=k, local=local, counter='sequential', ref=0) for vs, local, _ in holes[1:]]
    return raw, dict(kind='capacity_hall', pigeons=pigeons, holes=hs)


def construct(enc, k, n):
    if enc == 'order':
        return order_certificate(k, n)
    if enc == 'bubble':
        import experiments.claude_w44_bubble_proof as W44
        raw, cert, _, _ = W44.certificate(k, n, random.Random(31031))
        return raw, cert
    import experiments.claude_w70_commander_small as W70
    out = W70.certificate(k, n)
    return out[0], out[1]


def check(d, name, text, cert):
    (d / f'{name}.cnf').write_bytes(text)
    p = d / f'{name}.cert.json'
    p.write_text(json.dumps(dict(format='oracle-cert-1', cnf_sha256=hashlib.sha256(text).hexdigest(), **cert)))
    t0 = time.process_time()
    ok, why = VC.verify(p)
    cpu = round(time.process_time() - t0, 2)
    p.unlink()
    (d / f'{name}.cnf').unlink()
    return ok, why, cpu


def main(w6dir):
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'tmp'
    d.mkdir(exist_ok=True)
    x21 = json.loads(Path('experiments/results/x21-open-census/run.json').read_text())['rows']
    resid = [r for r in x21 if r['explicit'].startswith('W78 too large')]
    rows = []
    for r in resid:
        _, enc, k, n = r['name'].split('_')
        k, n = int(k), int(n)
        text = (Path(w6dir) / 'src' / f'{r["id"]}.cnf').read_bytes()
        t0 = time.process_time()
        raw, cert = construct(enc, k, n)
        build = round(time.process_time() - t0, 2)
        same = W6.dimacs([list(c) for c in raw]).encode() == text
        row = dict(set='x21_residual', id=r['id'], name=r['name'], encoding=enc, k=k, n=n, m=k * n + 1, same_bytes=same,
                   proof_lines=len(cert['holes'][0]['proof']), build_cpu=build)
        if same:
            row['verified'], row['reason'], row['verify_cpu'] = check(d, r['id'], text, cert)
        rows.append(row)
        print(json.dumps(row), flush=True)
    for k in (2, 3, 4):
        for n in (16, 32, 64):
            t0 = time.process_time()
            raw, cert = order_certificate(k, n)
            build = round(time.process_time() - t0, 2)
            text = W6.dimacs([list(c) for c in raw]).encode()
            ok, why, cpu = check(d, f'order_{k}_{n}', text, cert)
            rows.append(dict(set='order_scaling', encoding='order', k=k, n=n, m=k * n + 1, proof_lines=len(cert['holes'][0]['proof']),
                             lines_per_leaf=round(len(cert['holes'][0]['proof']) / (k * n + 1), 2), build_cpu=build,
                             verified=ok, reason=why, verify_cpu=cpu))
            print(json.dumps(rows[-1]), flush=True)
    s = dict(residual=len(resid), residual_verified=sum(bool(r.get('verified')) for r in rows if r['set'] == 'x21_residual'),
             residual_within_10s=sum(bool(r.get('verified')) and r['build_cpu'] + r['verify_cpu'] <= 10 for r in rows if r['set'] == 'x21_residual'),
             order_scaling_verified=sum(r['verified'] for r in rows if r['set'] == 'order_scaling'))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
