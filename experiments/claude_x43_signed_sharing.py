"""X43: proof sharing under signs (verifier/verify_certificate_v4.py).

X36 / X46 un-flipped certificates carry one proof per hole, because the
verifier's canonical form keeps auxiliary signs. v4 adds `ref` with
`"signed": true`: equality of canonical forms modulo the signs of auxiliary
variables (soundness argument in the verifier's docstring).
Instances: V88 renamings (key 'x43') of V72 order (k = 2, 3, 4), V62 Sinz and
V72 adder PHP at n = 16, 32, 64 (and 128 for k = 2). The flip set G is the
renaming's (V88 is a pure sign flip; X36 / X46 recover it from the clauses).
Certificates, both checked on the renamed bytes:
  v1   the X36 transport: every hole carries its own un-flipped proof
  v4   hole 0 carries the un-flipped proof; every other hole is
       {lits, c, local (flipped), ref: 0, signed: true}
Reported: proof lines and verify CPU of both. Tamper controls on one
instance (order k = 3, n = 16): (a) a signed ref whose hole literals are
listed in a different order, (b) the `signed` flag removed (plain canon),
(c) a ref to a hole of a different capacity -- each must be rejected.

Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_x43_signed_sharing
Written by Opus (Claude Opus 5.5) for todo.md task X43.
"""
import copy
import hashlib
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v72_heldout_encodings as V72
import experiments.claude_w6_cold_union as W6
import experiments.claude_w98_unflip as W98
import experiments.claude_x46_shuffle_recovery as X46

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402
import verify_certificate_v4 as V4   # noqa: E402

OUT = Path('experiments/results/x43-signed-sharing')
GEN = {'order': lambda k, n: V72.wphp(k, n, False, 'order'), 'sinz': lambda k, n: V62.wphp(k, n, False, 'sinz'),
       'adder': lambda k, n: V72.wphp(k, n, False, 'adder')}


def flip_set(orig, key):
    import random as R
    rng = R.Random(f'88:{key}')
    vs = sorted({abs(l) for c in orig for l in c})
    return {v for v in vs if rng.random() < 0.5}


def signed_cert(cert, G):
    f = lambda l: -l if abs(l) in G else l
    holes = []
    for i, h in enumerate(cert['holes']):
        e = dict(lits=[f(l) for l in h['lits']], c=h['c'], local=[[f(l) for l in c] for c in h['local']],
                 counter=h.get('counter', 'sequential'))
        if 'proof' in h:
            own = {abs(l) for c in h['local'] for l in c} | {abs(l) for l in h['lits']}
            e['proof'] = [[-l if abs(l) in G and abs(l) in own else l for l in c] for c in h['proof']]
        else:
            e.update(ref=h['ref'], signed=True)
        holes.append(e)
    return dict(kind='capacity_hall', pigeons=[[f(l) for l in p] for p in cert['pigeons']], holes=holes)


def check(d, name, text, cert, fmt, ver):
    (d / f'{name}.cnf').write_bytes(text)
    p = d / f'{name}.cert.json'
    p.write_text(json.dumps(dict(format=fmt, cnf_sha256=hashlib.sha256(text).hexdigest(), **cert)))
    t0 = time.process_time()
    ok, why = ver(p)
    cpu = round(time.process_time() - t0, 2)
    p.unlink()
    (d / f'{name}.cnf').unlink()
    return ok, why, cpu


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'tmp'
    d.mkdir(exist_ok=True)
    rows, tamper = [], {}
    cases = [(f, k, n) for f in ('order', 'sinz', 'adder') for k in (2, 3, 4) for n in (16, 32, 64)] + [('order', 2, 128), ('sinz', 2, 128)]
    for fam, k, n in cases:
        orig = [tuple(c) for c in GEN[fam](k, n)]
        G = flip_set(orig, f'x43:{fam}:{k}:{n}')
        ren = [tuple(-l if abs(l) in G else l for l in c) for c in orig]
        text = W6.dimacs([list(c) for c in ren]).encode()
        cert = X46.certificate(fam, k, n)
        body = dict(kind=cert['kind'], pigeons=cert['pigeons'], holes=cert['holes'])
        v1 = W98.unflip(body, G)
        v1['holes'] = W98.dedupe(v1['holes'])
        v4 = signed_cert(body, G)
        ok1, why1, cpu1 = check(d, 'a', text, v1, 'oracle-cert-1', VC.verify)
        ok4, why4, cpu4 = check(d, 'b', text, v4, 'oracle-cert-4', V4.verify)
        row = dict(family=fam, k=k, n=n, clauses=len(ren),
                   v1_verified=ok1, v1_reason=why1, v1_lines=sum(len(h.get('proof', [])) for h in v1['holes']), v1_cpu=cpu1,
                   v4_verified=ok4, v4_reason=why4, v4_lines=sum(len(h.get('proof', [])) for h in v4['holes']), v4_cpu=cpu4)
        rows.append(row)
        print(json.dumps(row), flush=True)
        if (fam, k, n) == ('order', 3, 16):
            t = copy.deepcopy(v4)
            h = t['holes'][1]
            h['lits'][0], h['lits'][1] = h['lits'][1], h['lits'][0]
            tamper['permuted_lits'] = check(d, 't1', text, t, 'oracle-cert-4', V4.verify)[:2]
            t = copy.deepcopy(v4)
            for h in t['holes']:
                h.pop('signed', None)
            tamper['signed_flag_removed'] = check(d, 't2', text, t, 'oracle-cert-4', V4.verify)[:2]
            t = copy.deepcopy(v4)
            t['holes'][1]['c'] = k + 1
            tamper['capacity_mismatch'] = check(d, 't3', text, t, 'oracle-cert-4', V4.verify)[:2]
            t = copy.deepcopy(v4)
            t['holes'][2]['local'][0] = [-x for x in t['holes'][2]['local'][0]]
            tamper['local_not_in_source'] = check(d, 't4', text, t, 'oracle-cert-4', V4.verify)[:2]
    s = dict(n=len(rows), v1_verified=sum(r['v1_verified'] for r in rows), v4_verified=sum(r['v4_verified'] for r in rows),
             tamper={k: dict(accepted=v[0], reason=v[1]) for k, v in tamper.items()},
             cpu_ratio_median=sorted(r['v1_cpu'] / max(r['v4_cpu'], 0.01) for r in rows)[len(rows) // 2])
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
