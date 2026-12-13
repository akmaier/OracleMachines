"""X153: portfolio candidate v7k6 = v7k (AA17 size-gated probSAT) + v7j6's ordering (X139 via X145's wrapper), on new
base families, against frozen v7j (test on untouched inputs).

v7k6's worker installs X145's order_hole wrapper and then runs AA17's v7k worker; nothing frozen is edited.
Panel (protocol frozen in protocol.json before generation; every byte hash checked against earlier panels):
  mixes     two X58 mixes used nowhere before: M1 ('sinz', 'bubble', 'totalizer'), M2 ('adder', 'sinz', 'order',
            'commander'); k = 2, 3; n = 16, 24, 32; UNSAT + SAT sibling; base bytes + one X75 renaming (seed 153153 + b)
  hall      V54 shaped-Hall, a = 100, 200, 400, rates 0.25, 1, 4: SAT (planted) and UNSAT (noisy deficit 1), seed
            'x153:hall'
  random    10 random 3-CNF, n = 200, ratio 4.26 (truth unknown; not scored for wrong), seed 'x153:r:<i>'
  tseitin   AA9's Tseitin parity (verbatim), n = 16, 20, 24, 28, two seeds each (UNSAT)
Paired, one cold process per arm per input, RLIMIT_CPU = 10 s, truth withheld, arm order alternating, 3 jobs; every
changed verdict replayed twice more in both arms. Reported: per family / truth certified, v7k6-only / v7j-only with
replays, the complete residual, base-level counts (mixes: a base counts if its base bytes are certified), 0 wrong.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x153_v7k6_portfolio freeze
  python3 -m experiments.claude_x153_v7k6_portfolio run PANELDIR
  python3 -m experiments.claude_x153_v7k6_portfolio one CNF TRUTH OUTDIR NAME   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X153.
"""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from math import comb
from pathlib import Path
import random
import sys

OUT = Path('experiments/results/x153-v7k6-portfolio')
PROTOCOL = OUT / 'protocol.json'
MIXES = {'M1': ('sinz', 'bubble', 'totalizer'), 'M2': ('adder', 'sinz', 'order', 'commander')}
RULE = ('Adopt v7k6 as the portfolio baseline iff 0 wrong and 0 rejected in both arms and, after replays, stable '
        'v7k6-only >= stable v7j-only, reported for SAT and UNSAT separately. Nothing is changed after generation.')
PRIOR = ['experiments/results/x102-untouched-mixes-policy/run.jsonl', 'experiments/results/x96-canon-binary/run.jsonl',
         'experiments/results/x13-locked-holdout/run.jsonl', 'experiments/results/x107-second-holdout/run.jsonl',
         'experiments/results/x127-third-holdout/run.jsonl', 'experiments/results/x133-v5-holdout/run.jsonl',
         'experiments/results/x145-v7j6/run.jsonl']


def worker(cnf_path, truth, outdir, name):
    import experiments.claude_x145_v7j6 as X145
    X145.install()
    import experiments.claude_aa17_cost_gate as AA17
    AA17.worker(cnf_path, truth, outdir, name)


def freeze():
    import experiments.claude_u1_union as U
    import experiments.claude_aa17_cost_gate as AA17
    import experiments.claude_x125_policy_v7i as V7J
    OUT.mkdir(parents=True, exist_ok=True)
    PROTOCOL.write_text(json.dumps(dict(task='X153', candidate='v7k6 = v7k + X139 ordering (X145 wrapper)', comparator='v7j (X125 v7i)',
                                        manifests={str(m): U.file_hash(str(m)) for m in (AA17.MANIFEST, V7J.MANIFEST)},
                                        files={f: U.file_hash(f) for f in ('experiments/claude_x153_v7k6_portfolio.py', 'experiments/claude_x145_v7j6.py',
                                                                            'experiments/claude_x103_target_cells.py')},
                                        families=dict(mixes={k: list(v) for k, v in MIXES.items()}, hall='V54 a = 100/200/400 x rates 0.25/1/4, SAT + UNSAT',
                                                      random='10 x n = 200 ratio 4.26', tseitin='AA9 verbatim n = 16-28 x 2 seeds'),
                                        budget='one cold process per arm per input, RLIMIT_CPU = 10 s, truth withheld', acceptance_rule=RULE), indent=1))
    print(PROTOCOL.read_text())


def inputs():
    import experiments.claude_aa9_row_transcript as AA9
    import experiments.claude_v52_hall_panel as V52
    import experiments.claude_v54_shaped_hall as V54
    import experiments.claude_x58_shape_refusal as X58
    import experiments.claude_x75_class_invariance as X75
    items = []
    b = 0
    for fam, pat in MIXES.items():
        for k in (2, 3):
            for n in (16, 24, 32):
                cnf = X58.php(k, n, [pat[j % len(pat)] for j in range(n)])
                m = k * n + 1
                for truth, c in ((False, cnf), (True, cnf[:m - 1] + cnf[m:])):
                    base = f'{fam}_k{k}_n{n}_{"sat" if truth else "unsat"}'
                    items.append((f'{base}_base', 'mixes', base, truth, c))
                    items.append((f'{base}_t0', 'mixes', base, truth, X75.transform(c, 153153 + b)))
                    b += 1
    rng = random.Random('x153:hall')
    for a in (100, 200, 400):
        for r in (0.25, 1, 4):
            L, Rr, E = V52.planted(rng, a, 1)
            raw, var = V52.matching_cnf(L, Rr, E)
            items.append((f'hall_noisy_{a}_{r}', 'hall', None, False, raw + V54.noise(rng, len(var), round(r * a))))
            raw, var, model = V54.sat_instance(rng, a)
            items.append((f'hall_sat_{a}_{r}', 'hall', None, True, raw + V54.noise(rng, len(var), round(r * a), model)))
    for i in range(10):
        rng = random.Random(f'x153:r:{i}')
        cnf = [tuple(v if rng.random() < 0.5 else -v for v in rng.sample(range(1, 201), 3)) for _ in range(852)]
        items.append((f'random_{i}', 'random', None, None, cnf))
    for n in (16, 20, 24, 28):
        for s in range(2):
            cnf, _ = AA9.instance(n, f'x153:ts:{n}:{s}', 'verbatim')
            items.append((f'tseitin_{n}_{s}', 'tseitin', None, False, cnf))
    return items


def run(panel):
    import experiments.claude_u1_union as U
    import experiments.claude_w6_cold_union as W6
    import experiments.claude_x125_policy_v7i as V7J
    proto = json.loads(PROTOCOL.read_text())
    for f, hh in proto['files'].items():
        assert U.file_hash(f) == hh, f'{f} changed after freezing'
    for mf, hh in proto['manifests'].items():
        assert U.file_hash(mf) == hh
        for f, h2 in json.loads(Path(mf).read_text())['files'].items():
            assert U.file_hash(f) == h2, f'{f} changed after freezing'
    prior = {json.loads(l).get('sha256') for p in PRIOR for l in open(p)}
    panel = Path(panel)
    (panel / 'src').mkdir(parents=True, exist_ok=True)
    (panel / 'certs').mkdir(exist_ok=True)
    srcs = []
    for sid, fam, base, truth, cnf in inputs():
        text = W6.dimacs([list(c) for c in cnf]).encode()
        h = hashlib.sha256(text).hexdigest()
        assert h not in prior, f'{sid} already used'
        (panel / 'src' / f'{sid}.cnf').write_bytes(text)
        srcs.append(dict(id=sid, family=fam, base=base, truth=truth, sha256=h))
    (panel / 'sources.json').write_text(json.dumps(srcs, indent=1))
    MOD = {'v7k6': 'experiments.claude_x153_v7k6_portfolio', 'v7j': 'experiments.claude_x125_policy_v7i'}

    def pair(t):
        i, s = t
        res = {}
        for a in (('v7k6', 'v7j') if i % 2 == 0 else ('v7j', 'v7k6')):
            res[a] = V7J.call_full(MOD[a], panel / 'src' / f"{s['id']}.cnf", 'None', panel / 'certs', f"{s['id']}__{a}")
        return dict(s, **res)
    rows = []
    with ThreadPoolExecutor(3) as ex, (OUT / 'run.jsonl').open('w') as f:
        for r in ex.map(pair, enumerate(srcs)):
            rows.append(r)
            f.write(json.dumps(r) + '\n')
            f.flush()
            print(json.dumps(dict(id=r['id'], v7k6=(r['v7k6']['result'], r['v7k6']['route'], r['v7k6']['cpu']), v7j=(r['v7j']['result'], r['v7j']['route'], r['v7j']['cpu']))), flush=True)
    ok = lambda r, a: r[a]['result'] == 'certified'
    changed = [r for r in rows if ok(r, 'v7k6') != ok(r, 'v7j')]
    rep = []
    with (OUT / 'replay.jsonl').open('w') as f:
        for r in changed:
            for k in (1, 2):
                x = dict(id=r['id'], rep=k)
                for a in (('v7k6', 'v7j') if k % 2 else ('v7j', 'v7k6')):
                    y = V7J.call_full(MOD[a], panel / 'src' / f"{r['id']}.cnf", 'None', panel / 'certs', f"{r['id']}__{a}__r{k}")
                    x[a] = (y['result'], y['route'], y['cpu'])
                rep.append(x)
                f.write(json.dumps(x) + '\n')
    stable = {}
    for r in changed:
        w = 'v7k6' if ok(r, 'v7k6') else 'v7j'
        l = 'v7j' if w == 'v7k6' else 'v7k6'
        reps = [x for x in rep if x['id'] == r['id']]
        stable[r['id']] = dict(first_winner=w, winner_replays=sum(x[w][0] == 'certified' for x in reps), loser_replays=sum(x[l][0] == 'certified' for x in reps),
                               stable=all(x[w][0] == 'certified' and x[l][0] != 'certified' for x in reps), truth=r['truth'])
    fams = {}
    for fam in ('mixes', 'hall', 'random', 'tseitin'):
        g = [r for r in rows if r['family'] == fam]
        fams[fam] = dict(n=len(g), v7k6=sum(ok(r, 'v7k6') for r in g), v7j=sum(ok(r, 'v7j') for r in g),
                         by_truth={str(t): dict(n=sum(r['truth'] is t for r in g), v7k6=sum(ok(r, 'v7k6') for r in g if r['truth'] is t),
                                                v7j=sum(ok(r, 'v7j') for r in g if r['truth'] is t)) for t in (True, False, None)},
                         residual=[r['id'] for r in g if not ok(r, 'v7k6') and not ok(r, 'v7j')])
    bases = defaultdict(dict)
    for r in rows:
        if r['family'] == 'mixes' and r['id'].endswith('_base'):
            bases[r['base']] = {a: ok(r, a) for a in ('v7k6', 'v7j')}
    wrong = lambda r, a: ok(r, a) and r['truth'] is not None and r[a].get('answer') is not None and bool(r[a]['answer']) != r['truth']
    plus = [i for i, v in stable.items() if v['first_winner'] == 'v7k6']
    minus = [i for i, v in stable.items() if v['first_winner'] == 'v7j']
    nn = len(plus) + len(minus)
    s = dict(n=len(rows), v7k6=sum(ok(r, 'v7k6') for r in rows), v7j=sum(ok(r, 'v7j') for r in rows), families=fams,
             v7k6_only=plus, v7j_only=minus, sign_test_p=min(1.0, 2 * sum(comb(nn, i) for i in range(min(len(plus), len(minus)) + 1)) / 2 ** nn) if nn else 1.0,
             stable_v7k6=sum(v['stable'] for i, v in stable.items() if v['first_winner'] == 'v7k6'),
             stable_v7j=sum(v['stable'] for i, v in stable.items() if v['first_winner'] == 'v7j'), per_changed=stable,
             mix_bases=dict(n=len(bases), v7k6=sum(v['v7k6'] for v in bases.values()), v7j=sum(v['v7j'] for v in bases.values())),
             wrong={a: sum(wrong(r, a) for r in rows) for a in ('v7k6', 'v7j')},
             rejected_or_error={a: sum(r[a]['result'] in ('rejected', 'error', 'wrong') for r in rows) for a in ('v7k6', 'v7j')},
             routes={a: dict(Counter(r[a]['route'] for r in rows if ok(r, a))) for a in ('v7k6', 'v7j')})
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'freeze':
        freeze()
    elif sys.argv[1] == 'run':
        run(sys.argv[2])
    else:
        worker(*sys.argv[2:6])
