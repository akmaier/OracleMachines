"""X145: v7j6 = v7j with X139's first-leaf class representatives in the shape / tree ordering (test on untouched inputs).

v7j's shape and tree routes order every hole with X103's search (`X87.order_hole(lits, local, st_, kn_)`, one fresh
known-set kn_ per route call). v7j6 replaces that function in the worker process only: per call it keys holes by
(pigeons, local clauses); a hole with a new key is ordered with a leaf budget of 1 and its form stored in kn_; a hole
with a known key is ordered by X103's search with the stored forms as its known set (stops at the first matching leaf;
a completed search stores its canonical best form). Everything else (routes, slices, verifier v4, clock) is v7j's.
X139: identical class partition on 27 / 27 instances, ordering -39 %.
Panel (protocol frozen before generation): X133's 15 residual inputs (renamed K1-K3, k = 3, n = 32 / 40 UNSAT; v7j
timed out on all 15) and a fresh renamed holdout of two mixes used nowhere before, L1 ('order', 'totalizer', 'sinz')
and L2 ('commander', 'order', 'sinz', 'bubble'), k = 3, n = 24, 32, 40, 48, UNSAT and SAT sibling, base + X75
transforms seeds 145145 + 10 b + t (t < 3): 64 inputs; hashes checked against earlier panels.
Paired, one cold process per arm per input, RLIMIT_CPU = 10 s, truth withheld, arm order alternating, 3 jobs.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x145_v7j6 freeze
  python3 -m experiments.claude_x145_v7j6 run PANELDIR X133PANEL
  python3 -m experiments.claude_x145_v7j6 one CNF TRUTH OUTDIR NAME   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X145.
"""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from math import comb
from pathlib import Path
import shutil
import subprocess
import sys

OUT = Path('experiments/results/x145-v7j6')
PROTOCOL = OUT / 'protocol.json'
FAMILIES = {'L1': ('order', 'totalizer', 'sinz'), 'L2': ('commander', 'order', 'sinz', 'bubble')}
NS, T = (24, 32, 40, 48), 3
RULE = ('Adopt v7j6 over v7j iff 0 wrong and 0 rejected in both arms and v7j6-only >= v7j-only; report the sign test, '
        'per-cell counts and ordering-route CPU. Nothing is changed after generation.')
PRIOR = ['experiments/results/x102-untouched-mixes-policy/run.jsonl', 'experiments/results/x96-canon-binary/run.jsonl',
         'experiments/results/x13-locked-holdout/run.jsonl', 'experiments/results/x107-second-holdout/run.jsonl',
         'experiments/results/x127-third-holdout/run.jsonl', 'experiments/results/x133-v5-holdout/run.jsonl']


def install():
    import experiments.claude_x103_target_cells as X103
    sys.path.insert(0, 'verifier')
    import verify_certificate_v4 as V4
    orig = X103.order_hole

    def fast(lits, local, stats, known):
        if known is None:
            return orig(lits, local, stats, known)
        sig = (len(lits), len(local))
        stored = {f for tag, s, f in (x for x in known if isinstance(x, tuple) and len(x) == 3 and x[0] == 'x139') if s == sig}
        if stored:
            kn = set(stored)
            o = orig(lits, local, stats, kn)
            for f in kn - stored:
                known.add(('x139', sig, f))
            return o
        saved = X103.LEAVES
        X103.LEAVES = 1
        try:
            o = orig(lits, local, stats, None)
        finally:
            X103.LEAVES = saved
        known.add(('x139', sig, repr(V4.canon_signed(*o))))
        return o
    X103.order_hole = fast


def worker(cnf_path, truth, outdir, name):
    install()
    import experiments.claude_x125_policy_v7i as V7J
    V7J.worker(cnf_path, truth, outdir, name)


def bases():
    import experiments.claude_x58_shape_refusal as X58
    out = []
    for fam, pat in FAMILIES.items():
        for n in NS:
            cnf = X58.php(3, n, [pat[j % len(pat)] for j in range(n)])
            m = 3 * n + 1
            out.append((f'{fam}_k3_n{n}_unsat', fam, n, False, cnf))
            out.append((f'{fam}_k3_n{n}_sat', fam, n, True, cnf[:m - 1] + cnf[m:]))
    return out


def freeze():
    import experiments.claude_u1_union as U
    import experiments.claude_x125_policy_v7i as V7J
    OUT.mkdir(parents=True, exist_ok=True)
    PROTOCOL.write_text(json.dumps(dict(task='X145', candidate='v7j6 = v7j with X139 first-leaf representatives', comparator='v7j (X125 v7i)',
                                        v7j_manifest_sha256=U.file_hash(str(V7J.MANIFEST)),
                                        files={f: U.file_hash(f) for f in ('experiments/claude_x145_v7j6.py', 'experiments/claude_x103_target_cells.py')},
                                        holdout=dict(families={k: list(v) for k, v in FAMILIES.items()}, k=3, n=list(NS), presentations=f'base + X75.transform seeds 145145 + 10 b + t, t < {T}',
                                                     plus="X133's 15 residual inputs"),
                                        budget='one cold process per arm per input, RLIMIT_CPU = 10 s, truth withheld', acceptance_rule=RULE), indent=1))
    print(PROTOCOL.read_text())


def call(mod, pdir, sid):
    d = Path(pdir) / 'certs'
    name = f"{sid}__{mod.split('_')[-1]}"
    for q in d.glob(f'{name}.*'):
        q.unlink()
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', mod, 'one', str(Path(pdir) / 'src' / f'{sid}.cnf'), 'None', str(d), name], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    att = [(e['attempt'], e.get('result'), e.get('route_cpu')) for e in ev if 'attempt' in e]
    if fin:
        return dict(result=fin['final'], route=fin.get('route'), cpu=fin['cpu'], answer=fin.get('answer'), attempts=att)
    to = pr.returncode in (-24, -9, 152, 137)
    return dict(result='timeout' if to else 'error', route=None, cpu=10.0 if to else None, answer=None, attempts=att, stderr=None if to else pr.stderr[-300:])


def run(panel, x133panel):
    import experiments.claude_u1_union as U
    import experiments.claude_w6_cold_union as W6
    import experiments.claude_x75_class_invariance as X75
    import experiments.claude_x125_policy_v7i as V7J
    proto = json.loads(PROTOCOL.read_text())
    for f, hh in proto['files'].items():
        assert U.file_hash(f) == hh, f'{f} changed after freezing'
    assert proto['v7j_manifest_sha256'] == U.file_hash(str(V7J.MANIFEST))
    for f, hh in json.loads(V7J.MANIFEST.read_text())['files'].items():
        assert U.file_hash(f) == hh, f'{f} changed after freezing'
    prior = {json.loads(l).get('sha256') for p in PRIOR for l in open(p)}
    panel = Path(panel)
    (panel / 'src').mkdir(parents=True, exist_ok=True)
    (panel / 'certs').mkdir(exist_ok=True)
    srcs = []
    x133 = {json.loads(l)['id']: json.loads(l) for l in open('experiments/results/x133-v5-holdout/run.jsonl')}
    for sid in json.loads(Path('experiments/results/x133-v5-holdout/run.json').read_text())['summary']['residual']:
        shutil.copy(Path(x133panel) / 'src' / f'{sid}.cnf', panel / 'src' / f'x133_{sid}.cnf')
        r = x133[sid]
        srcs.append(dict(id=f'x133_{sid}', set='x133_residual', family=r['family'], n=r['n'], truth=r['truth'], presentation=r['presentation'], sha256=r['sha256']))
    for b, (bid, fam, n, sat, cnf) in enumerate(bases()):
        for t in [None] + list(range(T)):
            c = cnf if t is None else X75.transform(cnf, 145145 + 10 * b + t)
            text = W6.dimacs([list(x) for x in c]).encode()
            h = hashlib.sha256(text).hexdigest()
            assert h not in prior, f'{bid} {t} already used'
            sid = f'{bid}_{"base" if t is None else t}'
            (panel / 'src' / f'{sid}.cnf').write_bytes(text)
            srcs.append(dict(id=sid, set='holdout', family=fam, n=n, truth=sat, presentation='base' if t is None else f't{t}', sha256=h))
    (panel / 'sources.json').write_text(json.dumps(srcs, indent=1))

    def pair(t):
        i, s = t
        res = {}
        for a in (('v7j6', 'v7j') if i % 2 == 0 else ('v7j', 'v7j6')):
            res[a] = call('experiments.claude_x145_v7j6' if a == 'v7j6' else 'experiments.claude_x125_policy_v7i', panel, s['id'])
        return dict(s, **res)
    rows = []
    with ThreadPoolExecutor(3) as ex, (OUT / 'run.jsonl').open('w') as f:
        for r in ex.map(pair, enumerate(srcs)):
            rows.append(r)
            f.write(json.dumps(r) + '\n')
            f.flush()
            print(json.dumps(dict(id=r['id'], v7j6=(r['v7j6']['result'], r['v7j6']['route'], r['v7j6']['cpu']), v7j=(r['v7j']['result'], r['v7j']['route'], r['v7j']['cpu']))), flush=True)
    A, B = 'v7j6', 'v7j'
    ok = lambda r, a: r[a]['result'] == 'certified'
    wrong = lambda r, a: ok(r, a) and r[a].get('answer') is not None and bool(r[a]['answer']) != r['truth']
    s = {}
    for part in ('x133_residual', 'holdout', 'all'):
        g = [r for r in rows if part == 'all' or r['set'] == part]
        plus = [r['id'] for r in g if ok(r, A) and not ok(r, B)]
        minus = [r['id'] for r in g if ok(r, B) and not ok(r, A)]
        nn = len(plus) + len(minus)
        cell = defaultdict(Counter)
        for r in g:
            k = f"{r['family']} n{r['n']} {'sat' if r['truth'] else 'unsat'}"
            cell[k]['inputs'] += 1
            for a in (A, B):
                cell[k][a] += ok(r, a)
        s[part] = dict(n=len(g), v7j6=sum(ok(r, A) for r in g), v7j=sum(ok(r, B) for r in g), v7j6_only=plus, v7j_only=minus,
                       sign_test_p=min(1.0, 2 * sum(comb(nn, i) for i in range(min(len(plus), len(minus)) + 1)) / 2 ** nn) if nn else 1.0,
                       wrong={a: sum(wrong(r, a) for r in g) for a in (A, B)}, rejected_or_error={a: sum(r[a]['result'] in ('rejected', 'error', 'wrong') for r in g) for a in (A, B)},
                       routes={a: dict(Counter(r[a]['route'] for r in g if ok(r, a))) for a in (A, B)},
                       cpu_on_both={a: round(sum(r[a]['cpu'] for r in g if ok(r, A) and ok(r, B)), 2) for a in (A, B)},
                       per_cell={k: dict(v) for k, v in sorted(cell.items())})
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != 'per_cell'} for k, v in s.items()}, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'freeze':
        freeze()
    elif sys.argv[1] == 'run':
        run(sys.argv[2], sys.argv[3])
    else:
        worker(*sys.argv[2:6])
