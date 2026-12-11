"""X36: X31's order proof under signed renamings.

V88.rename is a signed renaming only (it flips the sign of a random half of
the variables; no permutation, clause order kept). Transport:
  1. recognize   pigeons and holes from the clauses (X32.structure) -> m, n;
                 k = (m - 1) / n; regenerate V72's order PHP(k, n)
  2. recover     G = the variables whose sign differs between the renamed
                 clause list and the regenerated one, position by position;
                 the variables must match position by position and every
                 occurrence of a variable must agree on flipped / not flipped
  3. confirm     flipping G in the renamed CNF reproduces the generator's
                 bytes exactly
  4. transport   X31's certificate for the original, un-flipped by G with
                 W98.unflip (hole-own variables only in proof lines; refs
                 re-shared by dedupe) -> a certificate for the renamed bytes,
                 checked by the standalone verifier
Inputs (untouched): fresh signed renamings (seed key 'x36') of V72 order
PHP at k = 2, 3, 4, n = 16, 32, 64, and of X21's four W6 order sources
(order_3_64, order_4_16, order_4_32, order_4_64). (The task named W24's
w22 / w23 `order_renamed` sources; those are mod-q counting instances with
order-encoded exactly-one groups, not weak PHP, so X31's proof does not
apply to them -- noted in the doc.)

Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_x36_order_renamed W6DIR
Written by Opus (Claude Opus 5.5) for todo.md task X36.
"""
import hashlib
import json
from pathlib import Path
import sys
import time

import experiments.claude_v72_heldout_encodings as V72
import experiments.claude_v88_signed_dispatch as V88
import experiments.claude_w6_cold_union as W6
import experiments.claude_w98_unflip as W98
import experiments.claude_x31_chain_constructions as X31
import experiments.claude_x32_family_recognition as X32

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402
import verify_model as VM   # noqa: E402

OUT = Path('experiments/results/x36-order-renamed')


def transport(ren):
    m, n = X32.structure(ren)
    if n < 2 or (m - 1) % n:
        return None, f'structure m = {m}, n = {n}'
    k = (m - 1) // n
    gen = [tuple(c) for c in V72.wphp(k, n, False, 'order')]
    if len(gen) != len(ren):
        return None, 'clause count differs'
    G, keep = set(), set()
    for a, b in zip(ren, gen):
        if len(a) != len(b) or [abs(l) for l in a] != [abs(l) for l in b]:
            return None, 'variables differ position by position'
        for x, y in zip(a, b):
            (G if x != y else keep).add(abs(x))
    if G & keep:
        return None, 'inconsistent sign pattern'
    if [tuple(-l if abs(l) in G else l for l in c) for c in ren] != gen:
        return None, 'flip does not reproduce the generator'
    raw, cert = X31.order_certificate(k, n)
    body = dict(kind=cert['kind'], pigeons=cert['pigeons'], holes=cert['holes'])
    out = W98.unflip(body, G)
    out['holes'] = W98.dedupe(out['holes'])
    return out, dict(k=k, n=n, flipped=len(G))


def main(w6dir):
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'tmp'
    d.mkdir(exist_ok=True)
    cases = []
    for k in (2, 3, 4):
        for n in (16, 32, 64):
            raw = [tuple(c) for c in V72.wphp(k, n, False, 'order')]
            cases.append((f'fresh_order_{k}_{n}', V88.rename(raw, f'x36:{k}:{n}')))
    x21 = json.loads(Path('experiments/results/x21-open-census/run.json').read_text())['rows']
    for r in x21:
        if r['name'].startswith('wphp_order_') and r['truth'] is False:
            text = (Path(w6dir) / 'src' / f'{r["id"]}.cnf').read_bytes()
            raw = [tuple(c) for c in VM.read_dimacs(text)]
            cases.append((f'w6_{r["name"]}_renamed', V88.rename(raw, f'x36:{r["id"]}')))
    rows = []
    for name, ren in cases:
        t0 = time.process_time()
        cert, info = transport(ren)
        build = round(time.process_time() - t0, 2)
        row = dict(name=name, clauses=len(ren), build_cpu=build)
        if cert is None:
            row.update(result='declined', reason=info)
        else:
            text = W6.dimacs([list(c) for c in ren]).encode()
            (d / 'r.cnf').write_bytes(text)
            p = d / 'r.cert.json'
            p.write_text(json.dumps(dict(format='oracle-cert-1', cnf_sha256=hashlib.sha256(text).hexdigest(), **cert)))
            t0 = time.process_time()
            ok, why = VC.verify(p)
            row.update(result='verified' if ok else 'rejected', reason=why, verify_cpu=round(time.process_time() - t0, 2), **info,
                       proof_holes=sum('proof' in h for h in cert['holes']),
                       proof_lines=sum(len(h.get('proof', [])) for h in cert['holes']))
        rows.append(row)
        print(json.dumps(row), flush=True)
    s = dict(n=len(rows), verified=sum(r['result'] == 'verified' for r in rows),
             within_10s=sum(r['result'] == 'verified' and r['build_cpu'] + r['verify_cpu'] <= 10 for r in rows))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
