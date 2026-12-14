"""AB7: does a class proof verified earlier in a mixed-counter stream have value on an independently drawn next source?

Workload: X58 pigeonhole instances with mixed at-most-one encodings (k = 3, n = 32, UNSAT), each renamed and sign-flipped
by X75 with its own seed. AA2 / AB6: v7k6 cold needs ~10-11 s of route CPU on such renamed mixes (above the clock);
X152's class-proof transport certifies them in ~4 s once the class proofs exist.
Arms (each query a cold process, RLIMIT_CPU = 10 s including verification; the same query order for both arms):
  warm   class-cache route first, on split inputs (X152's pipeline: holes, split, X103 canonical ordering, classes):
         for each class, a cached proof (keyed by the class's canonical form) is transported to this query's variables
         and checked on its own (check_rup on the class problem: local clauses + verifier tree counter); a failing entry
         is invalidated (file deleted, counted) and the class is solved by V89 CDCL + X54 trim and stored; then the
         whole certificate is verified by v4. Slice end or rejection -> v7k6 (X153) on the remaining clock.
  cold   v7k6 (X153) alone.
Streams (three seeds each, every seed reported):
  repeated   one fixed mix ('bubble', 'totalizer', 'sinz', 'commander' cycled), 12 renamings
  novel      12 independently drawn mixes, each hole's encoding uniform from six (sinz, totalizer, commander, order,
             bubble, adder), each renamed: classes can repeat only through shared hole encodings
  poisoned   the repeated stream with the cache pre-seeded by one mismatching entry: the first class's form key holding
             the proof of a different class (from an 'adder' hole)
Counted per stream and seed: distinct original sources certified per arm, class-proof replays (cached proofs used in a
verified certificate), cache invalidations, misses (classes solved in-query), cache bytes, total CPU per arm (each
arm's budget is the same 12 x 10 s), and the break-even query (first index from which warm's cumulative certified count
stays >= cold's and strictly above it at the end).
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_ab7_stream_value run WORK
  python3 -m experiments.claude_ab7_stream_value one CNF TRUTH OUTDIR NAME   (warm worker; cache dir from env AB7_CACHE)
Written by Opus (Claude Opus 5.5) for todo.md task AB7.
"""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import random
import shutil
import sys
import time

OUT = Path('experiments/results/ab7-stream-value')
ENCS = ('sinz', 'totalizer', 'commander', 'order', 'bubble', 'adder')
K, N, Q = 3, 32, 12


def cache_load(cd):
    out = {}
    for p in cd.glob('class_*.json'):
        e = json.loads(p.read_text())
        out[e['form']] = (p, e['entry'])
    return out


def cache_store(cd, form, entry):
    p = cd / f"class_{hashlib.sha256(form.encode()).hexdigest()[:24]}.json"
    tmp = cd / f'.{p.name}.tmp'
    tmp.write_text(json.dumps(dict(form=form, entry=entry)))
    tmp.rename(p)


def warm_query(path, outdir, name, cd, info):
    sys.path.insert(0, 'verifier')
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_x152_class_proof_transport as X152
    import experiments.claude_x54_trimmed_hole_proof as X54
    import verify_certificate as V1
    import verify_certificate_v4 as V4
    cache = cache_load(cd)
    raw, cnf, fam, holes, cls, pre, st = X152.pipeline(path)
    k = (len(fam) - 1) // len(holes)
    out = [None] * len(holes)
    for members in cls.values():
        h0 = holes[members[0]]
        f = repr(V4.canon_signed(h0['lits'], h0['local']))
        top = max([abs(l) for c in h0['local'] for l in c] + [abs(l) for l in h0['lits']])
        prob = [tuple(c) for c in V1.normalize(h0['local'] + V1.tree_at_least(list(h0['lits']), k + 1, top))]
        proof = None
        if f in cache:
            p, b = cache[f]
            try:
                bi, bs = X152.canon_map(b['lits'], b['local'])
                ri, rs = X152.canon_map(h0['lits'], h0['local'])
                inv_r = {i: v for v, i in ri.items()}

                def mp(l):
                    v = abs(l)
                    if v > b['top']:
                        return (top + (v - b['top'])) * (1 if l > 0 else -1)
                    w = inv_r[bi[v]]
                    return w * rs[w] * bs[v] * (1 if l > 0 else -1)
                cand = [[mp(l) for l in line] for line in b['proof']]
                ok, _ = V1.check_rup(prob, cand)
            except (KeyError, IndexError, TypeError):
                ok = False
            if ok:
                proof = cand
                info['replays'] += 1
            else:
                info['invalidations'] += 1
                try:
                    p.unlink()
                except FileNotFoundError:
                    pass
        if proof is None:
            info['misses'] += 1
            r = V89.cdcl(prob, Counter())
            if r[0] != 'UNSAT':
                return 'declined'
            proof = X54.trim(prob, [list(c) for c in r[1]])
            cache_store(cd, f, dict(lits=list(h0['lits']), local=[list(c) for c in h0['local']], top=top, proof=proof))
        out[members[0]] = dict(lits=h0['lits'], c=k, local=h0['local'], counter='tree', proof=proof)
        for i in members[1:]:
            out[i] = dict(lits=holes[i]['lits'], c=k, local=holes[i]['local'], counter='tree', ref=members[0], signed=True)
    (Path(outdir) / f'{name}.cnf').write_bytes(raw)
    pth = Path(outdir) / f'{name}.cert.json'
    pth.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=hashlib.sha256(raw).hexdigest(), kind='capacity_hall',
                                   pigeons=[list(c) for c in fam], holes=out)))
    ok, why = V4.verify(pth)
    return 'verified' if ok else 'rejected'


def worker(cnf_path, truth, outdir, name):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    t0 = time.process_time()
    sys.path.insert(0, 'verifier')
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x60_shape_classes as X60
    import experiments.claude_y2_policy_v7b as Y2
    import verify_certificate_v4 as V4
    import verify_model as VM
    cd = Path(os.environ['AB7_CACHE'])
    cd.mkdir(parents=True, exist_ok=True)
    cnf = [tuple(c) for c in VM.read_dimacs(Path(cnf_path).read_bytes())]
    try:
        fam, holes = X60.holes_of(cnf)
        split = bool(holes) and Y2.artificial_split(holes, V4)
    except Exception:
        split = False
    info = Counter()
    if split:
        try:
            res = V93.run_slice(lambda: warm_query(cnf_path, outdir, name, cd, info), max(0.5, 9.5 - (time.process_time() - t0)))
        except (V93.Slice, TimeoutError):
            res = None
        print(json.dumps(dict(attempt='class_cache', result=res or 'slice', route_cpu=round(time.process_time() - t0, 3), **info)), flush=True)
        (Path(outdir) / f'{name}.info.json').write_text(json.dumps(dict(result=res or 'slice', **info)))
        if res == 'verified':
            print(json.dumps(dict(final='certified', route='class_cache', answer=False, cpu=round(time.process_time() - t0, 3), **info)), flush=True)
            return
    import experiments.claude_x153_v7k6_portfolio as X153
    X153.worker(cnf_path, truth, outdir, name)


def streams(seed):
    import experiments.claude_x58_shape_refusal as X58
    import experiments.claude_x75_class_invariance as X75
    rng = random.Random(f'ab7:{seed}')
    fixed = ('bubble', 'totalizer', 'sinz', 'commander')
    rep = [X75.transform(X58.php(K, N, [fixed[j % 4] for j in range(N)]), rng.randrange(10 ** 9)) for _ in range(Q)]
    nov = []
    for _ in range(Q):
        pat = [rng.choice(ENCS) for _ in range(N)]
        nov.append(X75.transform(X58.php(K, N, pat), rng.randrange(10 ** 9)))
    return dict(repeated=rep, novel=nov, poisoned=rep)


def poison(cd, work):
    """Seed the cache with the first repeated-stream class's form key holding an 'adder' hole's class proof."""
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_x152_class_proof_transport as X152
    import experiments.claude_x54_trimmed_hole_proof as X54
    import experiments.claude_x58_shape_refusal as X58
    sys.path.insert(0, 'verifier')
    import verify_certificate as V1
    import verify_certificate_v4 as V4
    import experiments.claude_w6_cold_union as W6

    def first_class(cnf, tag):
        p = work / f'poison_{tag}.cnf'
        p.write_text(W6.dimacs([list(c) for c in cnf]))
        raw, c, fam, holes, cls, pre, st = X152.pipeline(p)
        m = next(iter(cls.values()))
        return holes[m[0]], (len(fam) - 1) // len(holes)
    target, _ = first_class(X58.php(K, N, ['bubble'] * N), 'target')
    donor, k = first_class(X58.php(K, N, ['adder'] * N), 'donor')
    top = max([abs(l) for c in donor['local'] for l in c] + [abs(l) for l in donor['lits']])
    prob = [tuple(c) for c in V1.normalize(donor['local'] + V1.tree_at_least(list(donor['lits']), k + 1, top))]
    r = V89.cdcl(prob, Counter())
    proof = X54.trim(prob, [list(c) for c in r[1]])
    form = repr(V4.canon_signed(target['lits'], target['local']))
    cache_store(cd, form, dict(lits=list(donor['lits']), local=[list(c) for c in donor['local']], top=top, proof=proof))
    return form


def run(work):
    import experiments.claude_w6_cold_union as W6
    import experiments.claude_x125_policy_v7i as V7J
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    rows = []
    for seed in range(3):
        S = streams(seed)
        for sname, cnfs in S.items():
            d = work / f's{seed}_{sname}'
            if d.exists():
                shutil.rmtree(d)
            (d / 'src').mkdir(parents=True)
            cd = d / 'cache'
            cd.mkdir()
            if sname == 'poisoned':
                poison(cd, d)
            os.environ['AB7_CACHE'] = str(cd)
            for i, cnf in enumerate(cnfs):
                p = d / 'src' / f'q{i:02d}.cnf'
                raw = W6.dimacs([list(c) for c in cnf]).encode()
                p.write_bytes(raw)
                row = dict(seed=seed, stream=sname, q=i, sha256=hashlib.sha256(raw).hexdigest())
                for arm, mod in (('warm', 'experiments.claude_ab7_stream_value'), ('cold', 'experiments.claude_x153_v7k6_portfolio')):
                    r = V7J.call_full(mod, p, 'False', d, f'q{i:02d}__{arm}')
                    row[arm] = r
                inf = d / f'q{i:02d}__warm.info.json'
                row['warm_info'] = json.loads(inf.read_text()) if inf.exists() else None
                row['cache_bytes'] = sum(f.stat().st_size for f in cd.glob('class_*.json'))
                row['cache_files'] = len(list(cd.glob('class_*.json')))
                rows.append(row)
                print(json.dumps(dict(seed=seed, stream=sname, q=i, warm=(row['warm']['result'], row['warm']['route'], row['warm']['cpu']),
                                      cold=(row['cold']['result'], row['cold']['route'], row['cold']['cpu']), cache_files=row['cache_files'])), flush=True)
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    summarize(rows)


def summarize(rows):
    ok = lambda r, a: r[a]['result'] == 'certified'
    out = {}
    for sname in ('repeated', 'novel', 'poisoned'):
        per = []
        for seed in range(3):
            rs = sorted([r for r in rows if r['stream'] == sname and r['seed'] == seed], key=lambda r: r['q'])
            if not rs:
                continue
            cw = cc = 0
            curve = []
            for r in rs:
                cw += ok(r, 'warm')
                cc += ok(r, 'cold')
                curve.append((cw, cc))
            be = next((i for i in range(len(curve)) if all(w >= c for w, c in curve[i:]) and curve[-1][0] > curve[-1][1]), None)
            per.append(dict(seed=seed, warm=cw, cold=cc, warm_only=sum(ok(r, 'warm') and not ok(r, 'cold') for r in rs),
                            cold_only=sum(ok(r, 'cold') and not ok(r, 'warm') for r in rs),
                            warm_by_cache=sum(r['warm']['route'] == 'class_cache' for r in rs),
                            cpu_warm=round(sum(r['warm']['cpu'] or 10 for r in rs), 1), cpu_cold=round(sum(r['cold']['cpu'] or 10 for r in rs), 1),
                            cache_bytes_end=rs[-1]['cache_bytes'], cache_files_end=rs[-1]['cache_files'], break_even_query=be,
                            replays=sum((r.get('warm_info') or {}).get('replays', 0) for r in rs),
                            invalidations=sum((r.get('warm_info') or {}).get('invalidations', 0) for r in rs),
                            misses=sum((r.get('warm_info') or {}).get('misses', 0) for r in rs),
                            rejected=sum(r[a]['result'] in ('rejected', 'wrong', 'error') for r in rs for a in ('warm', 'cold'))))
        out[sname] = per
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2])
    elif sys.argv[1] == 'summary':
        summarize([json.loads(l) for l in open(OUT / 'run.jsonl')])
    else:
        worker(*sys.argv[2:6])
