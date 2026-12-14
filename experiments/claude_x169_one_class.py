"""X169: one class refutation within one query at n >= 48?

X168: at n >= 48 (S2) and n = 56 (both mixes) no query completes a class inside the clock, so nothing is stored.
measure  per (mix, n) for S1 ('bubble', 'totalizer', 'sinz', 'commander') and S2 ('adder', 'order', 'commander', 'sinz',
         'bubble') at k = 3, n = 48, 56, 64, on one X75 renaming (seed 'x169:<mix>:<n>'): the query's work before any
         class CDCL (X152 pipeline: parse, holes, split, canonical ordering; cold, and against the forms stored from a
         second renaming), then per class: V89 CDCL CPU to the raw refutation (120 s cap), raw proof lines, X54 trim CPU
         and trimmed lines, and the class's local clause count
policy   v7k10one = v7k10 (X168's worker) whose cache route solves at most one missing class per query, the smallest
         (fewest local clauses) first, storing its raw then trimmed proof; a query with more than one missing class then
         declines the route and runs v7k6 on the remaining clock. Paired with v7k10 on a fresh stream (S1 / S2, n = 48 /
         56, base + 9 renamings, seeds 'x169s:<mix>:<n>:<t>'), each arm sequential with its own empty cache.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x169_one_class measure
  python3 -m experiments.claude_x169_one_class policy WORK
  python3 -m experiments.claude_x169_one_class one CNF TRUTH OUTDIR NAME   (v7k10one worker; cache dir from env X158_CACHE)
Written by Opus (Claude Opus 5.5) for todo.md task X169.
"""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import time

OUT = Path('experiments/results/x169-one-class')
MIXES = {'S1': ('bubble', 'totalizer', 'sinz', 'commander'), 'S2': ('adder', 'order', 'commander', 'sinz', 'bubble')}


def mix_cnf(mix, n, seed):
    import experiments.claude_x58_shape_refusal as X58
    import experiments.claude_x75_class_invariance as X75
    pat = MIXES[mix]
    return X75.transform(X58.php(3, n, [pat[j % len(pat)] for j in range(n)]), seed)


def measure():
    sys.path.insert(0, 'verifier')
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_w6_cold_union as W6
    import experiments.claude_x152_class_proof_transport as X152
    import experiments.claude_x54_trimmed_hole_proof as X54
    import verify_certificate as V1
    import verify_certificate_v4 as V4
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = OUT / 'tmp'
    tmp.mkdir(exist_ok=True)
    rows = []
    for mix in MIXES:
        for n in (48, 56, 64):
            pa, pb = tmp / f'{mix}_{n}_a.cnf', tmp / f'{mix}_{n}_b.cnf'
            pa.write_text(W6.dimacs([list(c) for c in mix_cnf(mix, n, f'x169:{mix}:{n}')]))
            pb.write_text(W6.dimacs([list(c) for c in mix_cnf(mix, n, f'x169:{mix}:{n}:other')]))
            _, _, _, _, _, pre_b, _ = X152.pipeline(pb)
            raw, cnf, fam, holes, cls, pre, st_cold = X152.pipeline(pa)
            _, _, _, _, _, _, st_warm = X152.pipeline(pa, known=set(pre_b))
            k = (len(fam) - 1) // len(holes)
            classes = []
            for members in cls.values():
                h0 = holes[members[0]]
                top = max([abs(l) for c in h0['local'] for l in c] + [abs(l) for l in h0['lits']])
                p = [tuple(c) for c in V1.normalize(h0['local'] + V1.tree_at_least(list(h0['lits']), k + 1, top))]
                t = time.process_time()
                try:
                    r = V93.run_slice(lambda: V89.cdcl(p, Counter()), 120)
                except (V93.Slice, TimeoutError):
                    r = None
                cd = time.process_time() - t
                e = dict(members=len(members), local=len(h0['local']), cdcl_cpu=round(cd, 2), result=r[0] if r else 'cap')
                if r and r[0] == 'UNSAT':
                    e['raw_lines'] = len(r[1])
                    t = time.process_time()
                    tp = X54.trim(p, [list(c) for c in r[1]])
                    e.update(trim_cpu=round(time.process_time() - t, 2), trimmed_lines=len(tp))
                classes.append(e)
            pre_cold = round(sum(st_cold.values()), 2)
            pre_warm = round(sum(st_warm.values()), 2)
            smallest = min(classes, key=lambda e: e['local'])
            row = dict(mix=mix, n=n, sha256=hashlib.sha256(pa.read_bytes()).hexdigest(), holes=len(holes), classes=len(classes),
                       pre_cdcl_cold=pre_cold, pre_cdcl_warm=pre_warm, stages_cold={a: round(b, 2) for a, b in st_cold.items()},
                       stages_warm={a: round(b, 2) for a, b in st_warm.items()}, class_rows=classes,
                       smallest_class_fits=pre_warm + smallest['cdcl_cpu'] <= 9.5,
                       one_class_budget=round(9.5 - pre_warm, 2))
            rows.append(row)
            print(json.dumps(row), flush=True)
    (OUT / 'measure.json').write_text(json.dumps(rows, indent=1))


def seeded_query_one(path, cache, outdir, cd):
    """X168.seeded_query with at most one missing class solved (the one with the fewest local clauses)."""
    sys.path.insert(0, 'verifier')
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_x152_class_proof_transport as X152
    import experiments.claude_x54_trimmed_hole_proof as X54
    import verify_certificate as V1
    import verify_certificate_v4 as V4
    info = dict(hits=0, misses=0, raw_stored=0, trimmed=0)
    raw, cnf, fam, holes, cls, pre, st = X152.pipeline(path, known=cache['pre_forms'])
    cache['pre_forms'] |= set(pre)
    (cd / 'pre_forms.json').write_text(json.dumps(sorted(cache['pre_forms'])))
    k = (len(fam) - 1) // len(holes)
    keyed = []
    for members in cls.values():
        h0 = holes[members[0]]
        keyed.append((repr(V4.canon_signed(h0['lits'], h0['local'])), members, h0))
    missing = sorted([x for x in keyed if x[0] not in cache['classes']], key=lambda x: len(x[2]['local']))
    info['missing'] = len(missing)
    if missing:
        f, members, h0 = missing[0]
        top = max([abs(l) for c in h0['local'] for l in c] + [abs(l) for l in h0['lits']])
        p = [tuple(c) for c in V1.normalize(h0['local'] + V1.tree_at_least(list(h0['lits']), k + 1, top))]
        r = V89.cdcl(p, Counter())
        if r[0] != 'UNSAT':
            return 'declined', info
        entry = dict(lits=list(h0['lits']), local=[list(c) for c in h0['local']], top=top, proof=[list(c) for c in r[1]], trimmed=False)
        cache['classes'][f] = entry
        info['raw_stored'] += 1
        cache['classes'][f] = dict(entry, proof=X54.trim(p, entry['proof']), trimmed=True)
        info['trimmed'] += 1
        if len(missing) > 1:
            return 'one_class_stored', info
    out = [None] * len(holes)
    for f, members, h0 in keyed:
        b = cache['classes'][f]
        info['hits'] += 1
        top = max([abs(l) for c in h0['local'] for l in c] + [abs(l) for l in h0['lits']])
        bi, bs = X152.canon_map(b['lits'], b['local'])
        ri, rs = X152.canon_map(h0['lits'], h0['local'])
        inv_r = {i: v for v, i in ri.items()}

        def mp(l, b=b, bi=bi, bs=bs, inv_r=inv_r, rs=rs, top=top):
            v = abs(l)
            if v > b['top']:
                return (top + (v - b['top'])) * (1 if l > 0 else -1)
            w = inv_r[bi[v]]
            return w * rs[w] * bs[v] * (1 if l > 0 else -1)
        out[members[0]] = dict(lits=h0['lits'], c=k, local=h0['local'], counter='tree', proof=[[mp(l) for l in line] for line in b['proof']])
        for i in members[1:]:
            out[i] = dict(lits=holes[i]['lits'], c=k, local=holes[i]['local'], counter='tree', ref=members[0], signed=True)
    name = Path(path).stem
    (Path(outdir) / f'{name}.cnf').write_bytes(raw)
    pth = Path(outdir) / f'{name}.cert.json'
    pth.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=hashlib.sha256(raw).hexdigest(), kind='capacity_hall',
                                   pigeons=[list(c) for c in fam], holes=out)))
    ok, why = V4.verify(pth)
    return ('verified' if ok else 'rejected'), info


def worker(cnf_path, truth, outdir, name):
    import experiments.claude_x168_v7k10_seed as X168
    X168.seeded_query = seeded_query_one
    X168.worker(cnf_path, truth, outdir, name)


def policy(work):
    import experiments.claude_w6_cold_union as W6
    import experiments.claude_x125_policy_v7i as V7J
    work = Path(work)
    (work / 'src').mkdir(parents=True, exist_ok=True)
    items = []
    for mix in MIXES:
        for n in (48, 56):
            for t in range(10):
                p = work / 'src' / f'{mix}_{n}_t{t}.cnf'
                p.write_text(W6.dimacs([list(c) for c in mix_cnf(mix, n, f'x169s:{mix}:{n}:{t}')]))
                items.append(dict(id=p.stem, mix=mix, n=n, position=t, path=str(p), sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
    res = {}
    for arm, mod in (('v7k10', 'experiments.claude_x168_v7k10_seed'), ('v7k10one', 'experiments.claude_x169_one_class')):
        cache = work / f'cache_{arm}'
        if cache.exists():
            shutil.rmtree(cache)
        os.environ['X158_CACHE'] = str(cache)
        (work / f'certs_{arm}').mkdir(exist_ok=True)
        res[arm] = []
        for it in items:
            r = V7J.call_full(mod, Path(it['path']), 'False', work / f'certs_{arm}', f"{it['id']}__{arm}")
            r['class_files'] = len(list(cache.glob('class_*.json'))) if cache.exists() else 0
            res[arm].append(r)
            print(arm, it['id'], json.dumps((r['result'], r['route'], r['cpu'], r['class_files'], r.get('attempts', [])[:1])), flush=True)
    rows = [dict(it, v7k10=a, v7k10one=b) for it, a, b in zip(items, res['v7k10'], res['v7k10one'])]
    (OUT / 'policy.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    ok = lambda r, a: r[a]['result'] == 'certified'
    s = dict(n=len(rows), v7k10=sum(ok(r, 'v7k10') for r in rows), v7k10one=sum(ok(r, 'v7k10one') for r in rows),
             by_group={f'{m}_{n}': dict(v7k10=[int(ok(r, 'v7k10')) for r in rows if r['mix'] == m and r['n'] == n],
                                        v7k10one=[int(ok(r, 'v7k10one')) for r in rows if r['mix'] == m and r['n'] == n]) for m in MIXES for n in (48, 56)},
             class_files_end={a: rows[-1][a]['class_files'] for a in ('v7k10', 'v7k10one')},
             wrong_or_rejected=sum(r[a]['result'] in ('wrong', 'rejected', 'error') for r in rows for a in ('v7k10', 'v7k10one')))
    (OUT / 'policy.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'measure':
        measure()
    elif sys.argv[1] == 'policy':
        policy(sys.argv[2])
    else:
        worker(*sys.argv[2:6])
