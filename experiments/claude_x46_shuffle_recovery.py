"""X46: recovering signed renamings under clause shuffles (after X36 / X42).

X36's recovery compares clause lists position by position, so a clause
shuffle is refused (X42). Here, from the shuffled renamed clauses only:
  1. recognize  pigeons / holes (X32.structure) -> m, n, k = (m - 1) / n; for
                each family (V72 order, V62 Sinz, V72 adder) regenerate the
                original and compare the multiset of sign-free keys (sorted
                absolute variables of each clause); a family matches iff
                the multisets are equal
  2. recover    for every key that occurs exactly once in the original, the
                signs of that clause in the input against the original give
                the flip of each of its variables (consistently); v2: the
                remaining variables (adder: XOR / majority gates, whose clause
                groups are invariant under some flips) are resolved by
                propagation over each group's allowed flip patterns, with free
                choices where the instance is symmetric
  3. confirm    flipping the recovered set in the input gives exactly the
                original's clause multiset
  4. transport  the family's explicit certificate (X31 order / W42 Sinz /
                W112 adder) un-flipped by the set (W98) and checked by the
                standalone verifier on the shuffled renamed bytes
                (capacity_hall checks clause membership, not order)
Inputs: V88 renamings (key 'x46') of order / Sinz / adder PHP at k = 2, 3, 4
and n = 16, 32, 64, each with its clauses shuffled (seed 46046).
Reported: matched family, variables undetermined by unique keys
(ambiguity), confirmation, verification, CPU.

Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_x46_shuffle_recovery
Written by Opus (Claude Opus 5.5) for todo.md task X46.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v72_heldout_encodings as V72
import experiments.claude_v88_signed_dispatch as V88
import experiments.claude_w6_cold_union as W6
import experiments.claude_w98_unflip as W98
import experiments.claude_x31_chain_constructions as X31
import experiments.claude_x32_family_recognition as X32

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402

OUT = Path('experiments/results/x46-shuffle-recovery')
FAMS = {'order': lambda k, n: V72.wphp(k, n, False, 'order'), 'sinz': lambda k, n: V62.wphp(k, n, False, 'sinz'),
        'adder': lambda k, n: V72.wphp(k, n, False, 'adder')}


def certificate(fam, k, n):
    if fam == 'order':
        return X31.order_certificate(k, n)[1]
    if fam == 'sinz':
        import experiments.claude_w42_sinz_proof as W42
        return W42.certificate(k, n)[1]
    import experiments.claude_w112_adder_linear as W112
    return W112.certificate(n, k)[1]


def key(c):
    return tuple(sorted(abs(l) for l in c))


def resolve(inp, orig, flip):
    """Groups of clauses with the same sign-free key constrain the flips of their variables: a flip pattern f on
    the group's variables is allowed iff flipping f maps the input group's sign vectors onto the original's.
    Propagate (fix a variable whose value is the same in every allowed pattern of some group); when stuck, fix
    one undetermined variable to its value in the first allowed pattern (a free choice -- any flip set that
    passes the final multiset confirmation is valid for transport). No backtracking: a dead end declines."""
    from itertools import product
    gi, go = {}, {}
    for c in inp:
        gi.setdefault(key(c), []).append(c)
    for c in orig:
        go.setdefault(key(c), []).append(c)
    groups = []
    for kk, cs in gi.items():
        if len(cs) > 1 or any(abs(v) not in flip for v in kk):
            sv = lambda c: tuple(l > 0 for l in sorted(c, key=abs))
            target = Counter(sv(c) for c in go[kk])
            have = [sv(c) for c in cs]
            allowed = [f for f in product((False, True), repeat=len(kk))
                       if Counter(tuple(b != x for b, x in zip(h, f)) for h in have) == target]
            groups.append((kk, allowed))
    by_var = {}
    for g, (kk, _) in enumerate(groups):
        for v in kk:
            by_var.setdefault(v, []).append(g)
    choices = 0
    todo = {v for kk, _ in groups for v in kk if v not in flip}
    while todo:
        changed = True
        while changed:
            changed = False
            for kk, allowed in groups:
                live = [f for f in allowed if all(flip.get(v, x) == x for v, x in zip(kk, f))]
                if not live:
                    return False, choices
                for i, v in enumerate(kk):
                    if v in flip:
                        continue
                    vals = {f[i] for f in live}
                    if len(vals) == 1:
                        flip[v] = vals.pop()
                        todo.discard(v)
                        changed = True
        if todo:
            v = min(todo)
            kk, allowed = groups[by_var[v][0]]
            live = [f for f in allowed if all(flip.get(u, x) == x for u, x in zip(kk, f))]
            if not live:
                return False, choices
            flip[v] = live[0][kk.index(v)]
            todo.discard(v)
            choices += 1
    return True, choices


def recover(inp, want_g=False):
    m, n = X32.structure(inp)
    if n < 2 or (m - 1) % n:
        return None, dict(stage='structure', m=m, n=n)
    k = (m - 1) // n
    ikeys = Counter(key(c) for c in inp)
    for fam, gen in FAMS.items():
        orig = [tuple(c) for c in gen(k, n)]
        okeys = Counter(key(c) for c in orig)
        if okeys != ikeys:
            continue
        uniq = {key(c): c for c in orig if okeys[key(c)] == 1}
        flip = {}
        for c in inp:
            o = uniq.get(key(c))
            if o is None:
                continue
            so = {abs(l): l > 0 for l in o}
            for l in c:
                f = (l > 0) != so[abs(l)]
                if flip.setdefault(abs(l), f) != f:
                    return None, dict(stage='recover', family=fam, reason='inconsistent')
        vs = {abs(l) for c in orig for l in c}
        undet = vs - set(flip)
        n_undet = len(undet)
        if undet:                                     # v2: multi-clause groups as constraints on the flips of their variables
            ok, choices = resolve(inp, orig, flip)
            if not ok:
                return None, dict(stage='recover', family=fam, reason='ambiguous', undetermined=n_undet, variables=len(vs))
        G = {v for v, f in flip.items() if f}
        if Counter(tuple(sorted(-l if abs(l) in G else l for l in c)) for c in inp) != \
                Counter(tuple(sorted(c)) for c in orig):
            return None, dict(stage='confirm', family=fam)
        cert = certificate(fam, k, n)
        body = dict(kind=cert['kind'], pigeons=cert['pigeons'], holes=cert['holes'])
        out = W98.unflip(body, G)
        out['holes'] = W98.dedupe(out['holes'])
        if want_g:                                    # X41 / X43: the caller builds a signed (oracle-cert-4) certificate
            return (body, G), dict(family=fam, k=k, n=n, flipped=len(G), undetermined_by_unique_keys=n_undet,
                                   free_choices=choices if n_undet else 0)
        return out, dict(family=fam, k=k, n=n, flipped=len(G), undetermined_by_unique_keys=n_undet,
                         free_choices=choices if n_undet else 0)
    return None, dict(stage='recognize', k=k, n=n)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'tmp'
    d.mkdir(exist_ok=True)
    rng = random.Random(46046)
    rows = []
    for fam, gen in FAMS.items():
        for k in (2, 3, 4):
            for n in (16, 32, 64):
                ren = V88.rename([tuple(c) for c in gen(k, n)], f'x46:{fam}:{k}:{n}')
                rng.shuffle(ren)
                t0 = time.process_time()
                cert, info = recover(ren)
                build = round(time.process_time() - t0, 2)
                row = dict(family=fam, k=k, n=n, clauses=len(ren), build_cpu=build, **{('matched' if a == 'family' else a): v for a, v in info.items() if a not in ('k', 'n')})
                if cert is None:
                    row['result'] = 'declined'
                else:
                    text = W6.dimacs([list(c) for c in ren]).encode()
                    (d / 'r.cnf').write_bytes(text)
                    p = d / 'r.cert.json'
                    p.write_text(json.dumps(dict(format='oracle-cert-1', cnf_sha256=hashlib.sha256(text).hexdigest(), **cert)))
                    t0 = time.process_time()
                    ok, why = VC.verify(p)
                    row.update(result='verified' if ok else 'rejected', reason=why, verify_cpu=round(time.process_time() - t0, 2))
                rows.append(row)
                print(json.dumps(row), flush=True)
    s = dict(n=len(rows), by_family={f: dict(Counter(r['result'] for r in rows if r['family'] == f)) for f in FAMS},
             declined_reasons=dict(Counter(f"{r.get('stage')}:{r.get('reason')}" for r in rows if r['result'] == 'declined')),
             within_10s=sum(r['result'] == 'verified' and r['build_cpu'] + r['verify_cpu'] <= 10 for r in rows))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
