"""AA17: a cheap cost predictor as the probSAT gate (policy v7k), trained only on AA1 and X137, tested on a fresh split.

v7j (X125's v7i) runs X116's 2 s probSAT slice (w8 1.5 s -> v67 4.5 s -> probSAT 2 s -> CDCL) only behind X125's
random-CNF gate. X116's ungated slice gained 9 SAT sources and lost 29 (28 UNSAT); X128 / X137 found no shape or
local-search-progress gate separating them. Here the gate is a cost predictor: the slice is worth its 2 s where
probSAT is cheap per flip and the source is small, and it costs certifications only where CDCL needs the last 2 s.
  features (frozen)  computed on the worker's clause list in one pass: m (clauses), n, width fractions, max occurrence
  training rows      AA1's v7j result per W6 source (route, CPU; experiments/results/aa1-w6-transfer/run.jsonl, the
                     calibration split: all of AA1) and X137's labelled rows (X116 gain / loss; experiments/results/
                     x137-probe-gate/run.jsonl). Nothing else is read.
  rule (searched)    pass iff X125.random_cnf(cnf) or m <= T; T is chosen over the candidate set TS to maximise
                     gains - 3 * (losses + exposed), where exposed = W6 UNSAT rows v7j certifies by CDCL with CPU > 6 s
                     (the only rows whose route runs after the slice and lacks 2 s of slack); ties go to the smaller T.
                     The chosen T is written to the manifest by `freeze` before any test source is generated.
  fresh test split   generated after freezing (seed 'aa17:test'): V54's shaped-Hall generator (the sat_* family of W6) at
                     a = 100, 200, 400, rates 0.25 .. 4, two each, SAT (planted matching + consistent noise) and UNSAT
                     (Hall deficit 1 + noise): 60 sources; X120 planted 3-CNF n = 200, 250 (3 each; the X125 gate path):
                     6 sources. None of these byte strings is in W6.
  comparison         paired, one cold process per arm per source, RLIMIT_CPU = 10 s, arm order alternating, 3 jobs;
                     v7k vs frozen v7j; failed probes are charged (the slice runs inside the one clock); SAT and UNSAT
                     gains and regressions reported separately; every certificate / model verified by the worker
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_aa17_cost_gate train W6DIR     (rule search; writes train.json)
  python3 -m experiments.claude_aa17_cost_gate freeze
  python3 -m experiments.claude_aa17_cost_gate gen TESTDIR
  python3 -m experiments.claude_aa17_cost_gate run WORKDIR TESTDIR
  python3 -m experiments.claude_aa17_cost_gate one CNF TRUTH OUTDIR NAME   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task AA17.
"""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import random
import sys

OUT = Path('experiments/results/aa17-cost-gate')
MANIFEST = OUT / 'manifest.json'
TS = (1000, 2000, 3000, 4000, 5000, 6000, 8000, 12000, 20000, 50000)
FILES = ['experiments/claude_aa17_cost_gate.py', 'experiments/claude_x125_policy_v7i.py', 'experiments/claude_x125_random_gate.py']


def m_of_file(path):
    m = 0
    for line in open(path):
        if line and line[0] not in 'cp%' and line.split() not in ([], ['0']):
            m += 1
    return m


def train(w6):
    aa1 = [json.loads(l) for l in open('experiments/results/aa1-w6-transfer/run.jsonl')]
    x137 = {json.loads(l)['id']: json.loads(l) for l in open('experiments/results/x137-probe-gate/run.jsonl')}
    rows = []
    for r in aa1:
        v = r['v7j']
        x = x137.get(r['id'], {})
        rows.append(dict(id=r['id'], name=r['name'], truth=r['truth'], m=m_of_file(Path(w6) / 'src' / f"{r['id']}.cnf"),
                         route=v.get('route'), cpu=v.get('cpu'), certified=v['result'] == 'certified',
                         gain=bool(x.get('gain')), loss=bool(x.get('loss'))))
    table = []
    for T in TS:
        a = [r for r in rows if r['m'] <= T]
        gains = sum(r['gain'] for r in a)
        losses = sum(r['loss'] for r in a)
        exposed = sum(1 for r in a if r['truth'] is False and r['certified'] and r['route'] == 'cdcl' and r['cpu'] > 6 and not r['loss'])
        table.append(dict(T=T, admitted=len(a), gains=gains, losses=losses, exposed=exposed, score=gains - 3 * (losses + exposed)))
    best = max(table, key=lambda t: (t['score'], -t['T']))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'train.json').write_text(json.dumps(dict(table=table, chosen_T=best['T']), indent=1))
    print(json.dumps(table, indent=1), '\nchosen T', best['T'])


def threshold():
    return json.loads((OUT / 'train.json').read_text())['chosen_T']


def worker(cnf_path, truth, outdir, name):
    import experiments.claude_x125_random_gate as X125
    T = threshold()
    base = X125.random_cnf
    X125.random_cnf = lambda cnf: base(cnf) or len(cnf) <= T          # v7k: cost gate OR X125's gate
    import experiments.claude_x125_policy_v7i as V7J
    V7J.worker(cnf_path, truth, outdir, name)


def freeze():
    import experiments.claude_u1_union as U
    MANIFEST.write_text(json.dumps(dict(limit=10, T=threshold(), policy='v7k: v7j with the probSAT slice also where m <= T',
                                        files={f: U.file_hash(f) for f in FILES + ['experiments/results/aa17-cost-gate/train.json']}), indent=1))
    print(MANIFEST.read_text())


def gen(testdir):
    import hashlib
    import experiments.claude_v52_hall_panel as V52
    import experiments.claude_v54_shaped_hall as V54
    import experiments.claude_x120_planted_nearmiss as X120
    d = Path(testdir)
    (d / 'src').mkdir(parents=True, exist_ok=True)
    rng = random.Random('aa17:test')
    items = []
    for a in (100, 200, 400):
        for r in (0.25, 0.5, 1, 2, 4):
            for s in range(2):
                L, Rr, E = V52.planted(rng, a, 1)
                raw, var = V52.matching_cnf(L, Rr, E)
                items.append((f'noisy_{a}_{r}_{s}', raw + V54.noise(rng, len(var), round(r * a)), False))
                raw, var, model = V54.sat_instance(rng, a)
                items.append((f'sat_{a}_{r}_{s}', raw + V54.noise(rng, len(var), round(r * a), model), True))
    for n in (200, 250):
        for s in range(3):
            items.append((f'planted_{n}_{s}', X120.planted(n, f'aa17:test:planted:{n}:{s}'), True))
    srcs = []
    for name, cnf, truth in items:
        nv = max(abs(l) for c in cnf for l in c)
        text = f'p cnf {nv} {len(cnf)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in cnf)
        (d / 'src' / f'{name}.cnf').write_text(text)
        srcs.append(dict(id=name, truth=truth, m=len(cnf), sha256=hashlib.sha256(text.encode()).hexdigest()))
    (d / 'sources.json').write_text(json.dumps(srcs, indent=1))
    print(len(srcs), 'sources;', sum(s['truth'] for s in srcs), 'SAT')


def run(work, testdir):
    import experiments.claude_u1_union as U
    import experiments.claude_x125_policy_v7i as V7J
    for m in (MANIFEST, V7J.MANIFEST):
        for f, hh in json.loads(m.read_text())['files'].items():
            assert U.file_hash(f) == hh, f'{f} changed after freezing'
    work = Path(work)
    (work / 'certs').mkdir(parents=True, exist_ok=True)
    srcs = json.loads((Path(testdir) / 'sources.json').read_text())

    def pair(t):
        i, s = t
        res = {}
        for a in (('v7k', 'v7j') if i % 2 == 0 else ('v7j', 'v7k')):
            mod = 'experiments.claude_aa17_cost_gate' if a == 'v7k' else 'experiments.claude_x125_policy_v7i'
            res[a] = V7J.call_full(mod, Path(testdir) / 'src' / f"{s['id']}.cnf", str(s['truth']), work / 'certs', f"{s['id']}__{a}")
        return dict(s, **res)
    rows = []
    with ThreadPoolExecutor(3) as ex, (OUT / 'run.jsonl').open('w') as f:
        for row in ex.map(pair, enumerate(srcs)):
            rows.append(row)
            f.write(json.dumps(row) + '\n')
            f.flush()
            print(json.dumps(dict(id=row['id'], truth=row['truth'], m=row['m'], v7k=(row['v7k']['result'], row['v7k']['route'], row['v7k']['cpu']),
                                  v7j=(row['v7j']['result'], row['v7j']['route'], row['v7j']['cpu']))), flush=True)
    ok = lambda r, a: r[a]['result'] == 'certified'
    s = {}
    for tv in (True, False):
        g = [r for r in rows if r['truth'] is tv]
        both = [r for r in g if ok(r, 'v7k') and ok(r, 'v7j')]
        s['SAT' if tv else 'UNSAT'] = dict(n=len(g), v7k=sum(ok(r, 'v7k') for r in g), v7j=sum(ok(r, 'v7j') for r in g),
                                          v7k_only=[r['id'] for r in g if ok(r, 'v7k') and not ok(r, 'v7j')],
                                          v7j_only=[r['id'] for r in g if ok(r, 'v7j') and not ok(r, 'v7k')],
                                          cpu_v7k_minus_v7j_on_both=round(sum(r['v7k']['cpu'] - r['v7j']['cpu'] for r in both), 3),
                                          cpu_total_v7k=round(sum(r['v7k']['cpu'] or 10 for r in g), 3), cpu_total_v7j=round(sum(r['v7j']['cpu'] or 10 for r in g), 3),
                                          wrong=sum(r[a]['result'] == 'wrong' for r in g for a in ('v7k', 'v7j')),
                                          rejected_or_error=sum(r[a]['result'] in ('rejected', 'error') for r in g for a in ('v7k', 'v7j')))
    s['T'] = threshold()
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'train':
        train(sys.argv[2])
    elif cmd == 'freeze':
        freeze()
    elif cmd == 'gen':
        gen(sys.argv[2])
    elif cmd == 'run':
        run(*sys.argv[2:4])
    else:
        worker(*sys.argv[2:6])
