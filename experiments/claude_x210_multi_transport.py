"""X210: mixed-encoding PHP at k = 3, n >= 26: hole-order transport with one representative per class (v7jm).

X205 / X202 / X211: php_mix k = 3 is certified by v7k6's shape_first+canon route at n = 28 in 8.4-9.9 s and not at
n = 26 / 30 in several panels. Its holes use a mix of encodings (X58.php, one encoding per hole), so the holes fall into
several classes; X206's fast_order transports from the first hole only, and every hole of another class falls back to
X87's canonical ordering.
fast_order_multi(holes, fam): representatives = []; for each hole, try X206.transport from each representative in turn
(pigeon identity + clause matching + exact multiset check); the first success gives its order; if none succeeds, the
hole is ordered canonically by X87.order_hole and becomes a new representative. Each class is ordered canonically once.
v7jm = v7jf (v7j + X191's memoizations) with X87.order_hole calls on the current hole list served from fast_order_multi
(as X206's v7jt, which uses fast_order).
Measured: per source the number of classes, transports, canonical orderings and the ordering CPU (X87 on every hole vs
fast_order_multi), and v7jm vs v7jt vs v7jf (10 s, certificates replayed by X207's v8 replay) on fresh php_mix k = 3,
n = 24, 26, 28, 30, 32 (5 seeds each: X58.php with a random encoding per hole, X75-transformed, seeds 'x210:...').
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x210_multi_transport run WORK
  python3 -m experiments.claude_x210_multi_transport one CNF TRUTH OUTDIR NAME   (v7jm worker)
Written by Opus (Claude Opus 5.5) for todo.md task X210.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import random
import sys
import time

OUT = Path('experiments/results/x210-multi-transport')
STATS = Counter()
ENCS = ('sinz', 'totalizer', 'commander', 'order', 'bubble', 'adder')


def fast_order_multi(holes, fam, order_hole, st, kn):
    import experiments.claude_x206_hole_transport as X206
    pig_of = {l: i for i, c in enumerate(fam) for l in c}
    reps, out = [], []
    for h in holes:
        r = None
        for lits0, local0 in reps:
            if len(local0) != len(h['local']) or len(lits0) != len(h['lits']):
                continue
            r = X206.transport(lits0, local0, h, pig_of)
            if r is not None:
                break
        if r is None:
            STATS['canonical'] += 1
            a, b = order_hole(h['lits'], h['local'], st, kn)
            reps.append((list(a), [list(c) for c in b]))
            out.append(dict(lits=list(a), local=[list(c) for c in b]))
        else:
            STATS['transported'] += 1
            out.append(dict(lits=r[0], local=r[1]))
    return out


def install():
    import experiments.claude_x191_tree_decline as X191
    import experiments.claude_x60_shape_classes as X60
    import experiments.claude_x103_target_cells as X87
    X191.install()
    memo_holes = X60.holes_of
    last = {}

    def holes_of(cnf):
        fam, holes = memo_holes(cnf)
        last['fam'], last['holes'] = fam, holes
        return fam, holes
    X60.holes_of = holes_of
    base = X87.order_hole
    served = {}

    def order_hole(lits, local, stats, known=None):
        holes = last.get('holes')
        if holes:
            idx = next((i for i, h in enumerate(holes) if h['local'] is local), None)
            if idx is not None:
                key = id(holes)
                if key not in served:
                    served.clear()
                    served[key] = fast_order_multi(holes, last['fam'], base, stats, known)
                h = served[key][idx]
                return h['lits'], h['local']
        return base(lits, local, stats, known)
    X87.order_hole = order_hole


def worker(cnf_path, truth, outdir, name):
    install()
    import experiments.claude_x125_policy_v7i as P
    P.worker(cnf_path, truth, outdir, name)


def run(work):
    import experiments.claude_x103_target_cells as X87
    import experiments.claude_x125_policy_v7i as V7J
    import experiments.claude_x172_transcript_kind as K
    import experiments.claude_x207_replay_v8 as R
    import experiments.claude_x58_shape_refusal as X58
    import experiments.claude_x60_shape_classes as X60
    import experiments.claude_x75_class_invariance as X75
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    X87.RULE[0] = 'first_largest'
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    (work / 'src').mkdir(parents=True, exist_ok=True)
    items = []
    for n in (24, 26, 28, 30, 32):
        for i in range(5):
            rr = random.Random(f'x210:php:3:{n}:{i}')
            cnf = X75.transform(X58.php(3, n, [rr.choice(ENCS) for _ in range(n)]), rr.randrange(10 ** 9))
            p = work / 'src' / f'php_mix_3_{n}_{i}.cnf'
            p.write_bytes(K.dimacs([tuple(c) for c in cnf]))
            items.append(dict(id=p.stem, n=n, path=str(p), sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
    for it in items:                                   # ordering cost, in process
        cnf = [tuple(c) for c in VM.read_dimacs(Path(it['path']).read_bytes())]
        fam, holes = X60.holes_of(cnf)
        t = time.process_time()
        st, kn = Counter(), set()
        for h in holes:
            X87.order_hole(h['lits'], h['local'], st, kn)
        a = time.process_time() - t
        STATS.clear()
        t = time.process_time()
        fast_order_multi(holes, fam, X87.order_hole, Counter(), set())
        b = time.process_time() - t
        it['ordering'] = dict(holes=len(holes), x87_all=round(a, 3), multi=round(b, 3), **dict(STATS))
    certs = work / 'certs'
    certs.mkdir(exist_ok=True)
    arms = {'v7jm': 'experiments.claude_x210_multi_transport', 'v7jt': 'experiments.claude_x206_hole_transport', 'v7jf': 'experiments.claude_x191_tree_decline'}

    def go(t):
        i, it = t
        row = dict(it)
        order = list(arms)[i % 3:] + list(arms)[:i % 3]
        for a in order:
            r = V7J.call_full(arms[a], Path(it['path']), 'None', certs, f"{it['id']}__{a}")
            if r['result'] == 'certified':
                r['replay'] = R.replay(certs, f"{it['id']}__{a}")
            r['stages'] = r.pop('attempts')
            row[a] = r
        return row
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(go, enumerate(items)))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    ok = lambda r, a: r[a]['result'] == 'certified'
    s = dict(n=len(rows), certified={a: sum(ok(r, a) for r in rows) for a in arms},
             by_n={n: {a: sum(ok(r, a) for r in rows if r['n'] == n) for a in arms} for n in (24, 26, 28, 30, 32)},
             cpu_by_n={n: {a: sorted(r[a]['cpu'] for r in rows if r['n'] == n and ok(r, a)) for a in arms} for n in (24, 26, 28, 30, 32)},
             ordering={r['id']: r['ordering'] for r in rows},
             v7jm_only_vs_v7jf=[r['id'] for r in rows if ok(r, 'v7jm') and not ok(r, 'v7jf')],
             v7jf_only_vs_v7jm=[r['id'] for r in rows if ok(r, 'v7jf') and not ok(r, 'v7jm')],
             replay_failures=[(r['id'], a) for r in rows for a in arms if ok(r, a) and not str(r[a].get('replay', '')).endswith('ok')],
             wrong=sum(ok(r, a) and str(r[a].get('replay', '')).startswith('model') for r in rows for a in arms))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k != 'ordering'}, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2])
    else:
        worker(*sys.argv[2:6])
