"""W13: order-invariant hole classes.

W12: V74 proves one capacity per isomorphism class of hole components and
lets the others cite it (`ref`); the class key, V66.canon(vs, local),
numbers auxiliary variables by first occurrence in the local clause list,
which follows the input order -- a shuffle turns 1 class into 8 and costs
5-10x. Here each component's local clauses are put in a canonical order
before V74 sees them:
  colours   hole variables: their position in the hole (fixed); auxiliary
            variables: refined from a common start by the multiset of their
            clauses' signatures (each clause as the sorted (colour, sign,
            is-self) of its literals), ranks assigned by sorting the
            signatures (never by input order), until stable; then the
            smallest non-singleton colour class is individualized (its
            first member in the current order; members of a class are
            interchangeable in the common case of symmetric auxiliaries)
            and refinement repeats, until every auxiliary has its own colour
  order     local clauses sorted by the sorted (colour, sign) of their
            literals
V66.canon on the reordered list is the class key; the hole stores the
reordered list, so the in-run check (V68) and the standalone verifier's
`ref` rule (both number auxiliaries by first occurrence in `local`) see
the same canonical form. Only V74's `find_pass` line that builds `local`
changes (patched from its source); soundness is untouched because every
hole is still checked (proof or `ref` canonical-form equality).
Comparison: V81 (capacity alone) with and without the patch on W12's
original + 10-shuffle presentations, and W5's growth family (original,
renamed, shuffled; UNSAT); emitted certificates of the patched arm on the
shuffles are checked by verifier/verify_certificate.py.

Run from the repository root: python3 -m experiments.claude_w13_invariant_holes
Written by Opus (Claude Opus 5.5) for todo.md task W13.
"""
from collections import Counter, defaultdict
import inspect
import json
from pathlib import Path
import random

import experiments.claude_v74_single_clause_holes as V74

OUT = Path('experiments/results/w13-invariant-holes')


def canonical_local(vs, local):
    if not local:
        return local
    n = len(vs)
    pos = {v: i for i, v in enumerate(vs)}
    aux = sorted({abs(l) for c in local for l in c} - set(pos))
    if not aux:
        return sorted(local, key=lambda c: tuple(sorted((pos[abs(l)], l > 0) for l in c)))
    occ = defaultdict(list)
    for c in local:
        for l in c:
            if abs(l) not in pos:
                occ[abs(l)].append(c)
    col = {v: i for v, i in pos.items()}
    col.update({a: n for a in aux})

    def refine():
        while True:
            sig = {a: (col[a], tuple(sorted(tuple(sorted((col[abs(m)], m > 0, abs(m) == a) for m in c))
                                             for c in occ[a]))) for a in aux}
            ranks = {s: n + i for i, s in enumerate(sorted(set(sig.values())))}
            new = {a: ranks[sig[a]] for a in aux}
            if len(set(new.values())) == len({col[a] for a in aux}):
                col.update(new)
                return
            col.update(new)
    refine()
    while True:
        classes = Counter(col[a] for a in aux)
        multi = sorted(c for c, k in classes.items() if k > 1)
        if not multi:
            break
        pick = next(a for a in aux if col[a] == multi[0])
        col[pick] = max(col.values()) + 1       # individualize; refine() re-ranks by sorted signatures
        refine()
    return sorted(local, key=lambda c: tuple(sorted((col[abs(l)], l > 0) for l in c)))


ORIGINAL_FIND_PASS = V74.find_pass          # captured at import: the patch is always built from V74's own source
_PATCHED = []


def patched_find_pass():
    if _PATCHED:
        return _PATCHED[0]
    src = inspect.getsource(ORIGINAL_FIND_PASS)
    old = "        vs, local = sorted(comp_vars[r]), comp_clauses.get(r)\n"
    assert old in src
    src = src.replace(old, "        vs = sorted(comp_vars[r])\n"
                           "        local = _w13_canonical_local(vs, comp_clauses.get(r))\n")
    ns = dict(V74.__dict__)
    ns['_w13_canonical_local'] = canonical_local
    exec(compile(src, V74.__file__, 'exec'), ns)
    _PATCHED.append(ns['find_pass'])
    return _PATCHED[0]


class installed:
    """Timer-safe (claude_safe_patch): a timeout inside the block cannot leave V74.find_pass patched."""
    def __enter__(self):
        from experiments.claude_safe_patch import patched
        self.cm = patched(V74, 'find_pass', patched_find_pass())
        self.cm.__enter__()

    def __exit__(self, *a):
        return self.cm.__exit__(*a)


def main():
    import experiments.claude_v62_encoded_capacity as V62
    import experiments.claude_v64_emit_capacity as V64
    import experiments.claude_v71_emit_tree as V71
    import experiments.claude_v72_heldout_encodings as V72
    import experiments.claude_v81_fast_capacity as V81
    import experiments.claude_v88_signed_dispatch as V88
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v100_emit_parity as V100
    OUT.mkdir(parents=True, exist_ok=True)
    certs = OUT / 'certs'
    certs.mkdir(exist_ok=True)
    pres = []
    for src, insts in (('v62', V62.instances()), ('v72', V72.instances())):
        for f, k, n, raw, t in insts:
            if t or n > 32:
                continue
            base = [tuple(c) for c in raw]
            for seed in [None] + list(range(10)):
                cnf = list(base)
                if seed is not None:
                    random.Random(seed).shuffle(cnf)
                pres.append(dict(set='w12', family=f, k=k, n=n, presentation='original' if seed is None else f'shuffle{seed}',
                                 cnf=cnf))
    rng = random.Random(5005)
    for e, gen in (('sinz', V62.wphp), ('totalizer', V62.wphp), ('bubble', V72.wphp)):
        for k in (2, 3):
            for n in (8, 16, 32, 64):
                base = [tuple(c) for c in gen(k, n, False, e)]
                sh = list(base)
                rng.shuffle(sh)
                for p, cnf in (('original', base), ('renamed', V88.rename(base, f'w5:{e}:{k}:{n}:False')), ('shuffled', sh)):
                    pres.append(dict(set='w5', family=e, k=k, n=n, presentation=p, cnf=cnf))
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for i, x in enumerate(pres):
            row = {k: x[k] for k in ('set', 'family', 'k', 'n', 'presentation')}
            for arm in ('v81', 'w13'):
                if arm == 'w13':
                    with installed():
                        t = V89.safe_trial(x['cnf'], False, V81.route)
                        if t['answer'] is not None and x['presentation'] != 'original' and x['set'] == 'w12' \
                                and x['presentation'] == 'shuffle0':
                            cert = V74.find(x['cnf'])
                            name = f'{x["family"]}_{x["k"]}_{x["n"]}_{x["presentation"]}'
                            if cert:
                                V64.write(certs, name, x['cnf'], V71.holes_out(cert), cert['pigeons'])
                                row['cert'] = name
                else:
                    t = V89.safe_trial(x['cnf'], False, V81.route)
                row[arm] = t['answer'] is not None
                row[f'{arm}_cpu'] = round(t['cpu_seconds'], 3)
                row[f'{arm}_status'] = t['status']
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    ver = V100.verify(certs)
    for r in rows:
        if 'cert' in r:
            v = ver.get(r['cert'])
            r['cert_verified'] = bool(v and v['verified'])
            r['cert_reason'] = v and v['reason']
    s = {}
    for st in ('w12', 'w5'):
        for p in ('original', 'shuffle', 'renamed', 'shuffled'):
            g = [r for r in rows if r['set'] == st and r['presentation'].startswith(p)]
            if g:
                s[f'{st}|{p}'] = dict(n=len(g), v81=sum(r['v81'] for r in g), w13=sum(r['w13'] for r in g),
                                      gained=sum(r['w13'] and not r['v81'] for r in g),
                                      lost=sum(r['v81'] and not r['w13'] for r in g),
                                      cpu_v81=round(sum(r['v81_cpu'] for r in g), 1),
                                      cpu_w13=round(sum(r['w13_cpu'] for r in g), 1))
    s['certificates'] = dict(emitted=sum('cert' in r for r in rows), verified=sum(r.get('cert_verified', False) for r in rows),
                             failed=[(r['cert'], r['cert_reason']) for r in rows if 'cert' in r and not r['cert_verified']])
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
