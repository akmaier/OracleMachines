"""X37: mutated order encodings (negative control for X31's order proof).

X31 claims every lemma L(i, j) = (-t[i][j] v s_i[j]) is RUP from V72's
two-directional order encoding. Mutations of hole 0 (the proof carrier)
of weak PHP(kn + 1, n) under the order encoding, k = 3, n = 16 (seed 37037):
  drop_up      remove one upward clause (-s_{i-1}[j] v s_i[j]) or
               (-x v [-s_{i-1}[j-1] v] s_i[j])
  drop_down    remove one downward clause (-s_i[j] v x v s_{i-1}[j]) or
               (-s_i[j] v s_{i-1}[j] v s_{i-1}[j-1])
  swap_regs    exchange two registers s_i[a], s_i[b] of one position in all of
               hole 0's clauses (a consistent renaming of the hole's own
               auxiliaries -- the encoding's meaning changes)
6 seeded mutations per kind. For each mutant:
  truth     V89 CDCL with a 60 s slice; a SAT model is checked on the bytes
  emit      the X31 emitter on the mutated hole: first lemma it cannot close
            (or 'complete')
  stale     the ORIGINAL X31 certificate checked by the standalone verifier
            against the mutated bytes (correct digest): must be rejected
            unless it is still a valid certificate (only possible if the
            mutant is UNSAT)
  fresh     if the emitter completes, the new certificate on the mutated
            bytes: must be accepted only if the mutant is UNSAT
An accepted certificate for a SAT mutant is a soundness failure.

Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_x37_mutated_order
Written by Opus (Claude Opus 5.5) for todo.md task X37.
"""
from collections import Counter
import copy
import hashlib
import json
from pathlib import Path
import random
import sys

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v93_cdcl_slice as V93
import experiments.claude_w6_cold_union as W6
import experiments.claude_x31_chain_constructions as X31

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402
import verify_model as VM   # noqa: E402

OUT = Path('experiments/results/x37-mutated-order')
K, N = 3, 16


def build():
    m = K * N + 1
    x = lambda i, j: i * N + j + 1
    pigeons = [[x(i, j) for j in range(N)] for i in range(m)]
    fresh = V62.Fresh(m * N)
    holes = []
    for j in range(N):
        vs = [x(i, j) for i in range(m)]
        local, regs = X31.order_with_registers(vs, K, fresh)
        holes.append((vs, [list(c) for c in local], regs))
    return pigeons, holes


def assemble(pigeons, holes):
    return [tuple(p) for p in pigeons] + [tuple(c) for _, local, _ in holes for c in local]


def cert_for(pigeons, holes, proof):
    vs0, local0, _ = holes[0]
    hs = [dict(lits=vs0, c=K, local=local0, counter='sequential', proof=proof)]
    hs += [dict(lits=vs, c=K, local=local, counter='sequential', ref=0) for vs, local, _ in holes[1:]]
    return dict(kind='capacity_hall', pigeons=pigeons, holes=hs)


def check(d, name, raw, cert):
    text = W6.dimacs([list(c) for c in raw]).encode()
    (d / f'{name}.cnf').write_bytes(text)
    p = d / f'{name}.cert.json'
    p.write_text(json.dumps(dict(format='oracle-cert-1', cnf_sha256=hashlib.sha256(text).hexdigest(), **cert)))
    ok, why = VC.verify(p)
    p.unlink()
    (d / f'{name}.cnf').unlink()
    return ok, why


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'tmp'
    d.mkdir(exist_ok=True)
    rng = random.Random(37037)
    pigeons, holes = build()
    vs0, local0, regs0 = holes[0]
    proof0 = X31.order_proof(vs0, local0, regs0, K)
    base = check(d, 'base', assemble(pigeons, holes), cert_for(pigeons, holes, proof0))
    rows = [dict(kind='none', stale=base[0])]
    aux = {v for s in regs0 for v in s}
    up = [c for c in local0 if sum(1 for l in c if l > 0 and abs(l) in aux) == 1 and len(c) >= 2 and c[-1] > 0]
    down = [c for c in local0 if c[0] < 0 and abs(c[0]) in aux and len(c) >= 2 and any(l > 0 for l in c[1:])]
    for kind in ('drop_up', 'drop_down', 'swap_regs'):
        for t in range(6):
            mh = copy.deepcopy(holes)
            local = mh[0][1]
            if kind == 'drop_up':
                c = rng.choice(up)
                local.remove(list(c))
                what = c
            elif kind == 'drop_down':
                c = rng.choice(down)
                local.remove(list(c))
                what = c
            else:
                i = rng.randrange(1, len(regs0))
                a, b = rng.sample(range(K + 1), 2)
                va, vb = regs0[i][a], regs0[i][b]
                sw = {va: vb, vb: va}
                mh[0] = (mh[0][0], [[(1 if l > 0 else -1) * sw.get(abs(l), abs(l)) for l in c] for c in local], mh[0][2])
                what = [i, a, b]
            raw = assemble(pigeons, mh)
            row = dict(kind=kind, mutation=list(what))
            try:
                r = V93.run_slice(lambda: V89.cdcl(raw, Counter()), 60.0)
            except (V93.Slice, TimeoutError):
                r = None
            row['truth'] = r[0] if r else 'budget'
            if r and r[0] == 'SAT':
                text = W6.dimacs([list(c) for c in raw]).encode()
                (d / 'm.cnf').write_bytes(text)
                (d / 'm.model.json').write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=hashlib.sha256(text).hexdigest(),
                                                                true=sorted(v for v, b in r[1].items() if b))))
                row['model_ok'], _ = VM.verify(d / 'm.model.json')
            row['stale'], row['stale_reason'] = check(d, f'{kind}{t}s', raw, cert_for(pigeons, mh, proof0))
            try:
                pr = X31.order_proof(mh[0][0], mh[0][1], regs0, K)
                row['emit'] = 'complete'
                row['fresh'], row['fresh_reason'] = check(d, f'{kind}{t}f', raw, cert_for(pigeons, mh, pr))
            except AssertionError as e:
                row['emit'] = f'failed: {str(e)[:80]}'
            row['unsound'] = row['truth'] == 'SAT' and (row['stale'] or row.get('fresh', False))
            rows.append(row)
            print(json.dumps(row), flush=True)
    s = dict(base_verified=base[0], n=len(rows) - 1,
             by_kind={k: dict(Counter((r['truth'], r['emit'][:8], r['stale'], r.get('fresh')).__str__() for r in rows if r['kind'] == k))
                      for k in ('drop_up', 'drop_down', 'swap_regs')},
             unsound=sum(bool(r.get('unsound')) for r in rows))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
