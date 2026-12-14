"""X170: X160's adaptive-weight probSAT in the policy's probSAT slot (SAT witness).

X160: breakout weights solve all a = 200 and the first a = 400 shaped-Hall SAT within 60 s, but only 2 / 13 within 2 s.
The row named v7k10; v7k10 was withdrawn by X171 and the baseline is v7k6 (= v7k11 without a class cache, X175), so:
  v7k6a  v7k6 (X153's worker) with the probSAT slot's X109.probsat replaced by X160's adaptive wprobsat (all weights 1,
         every 2,000 flips each violated clause's weight + 1; same c_b, eps), same gate (AA17's m <= T or X125), same 2 s
         slice, same seed string, same model check by the worker
Inputs (all with known truth): AA17's fresh test split (66), X148's 20 fresh shaped-Hall SAT (a = 200 / 400), and 30 new
shaped-Hall sources generated here (seed 'x170:test'; V54's generator, a = 200, 400, 600, rate 1, 2; SAT / UNSAT x
5 per (a) cell split over rates). Paired, one cold process per arm per source, 10 s, arm order alternating, 3 jobs.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x170_adaptive_slice gen NEWDIR
  python3 -m experiments.claude_x170_adaptive_slice run AA17DIR X148WORK NEWDIR WORK
  python3 -m experiments.claude_x170_adaptive_slice replay WORK
  python3 -m experiments.claude_x170_adaptive_slice one CNF TRUTH OUTDIR NAME   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X170.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import random
import sys

OUT = Path('experiments/results/x170-adaptive-slice')


def worker(cnf_path, truth, outdir, name):
    import experiments.claude_x109_local_search as X109
    import experiments.claude_x160_weighted_probsat as X160

    def probsat(cnf, rng, say=None):
        return X160.wprobsat(cnf, [1] * len(cnf), rng, float('inf'), True)
    X109.probsat = probsat
    import experiments.claude_x153_v7k6_portfolio as X153
    X153.worker(cnf_path, truth, outdir, name)


def gen(newdir):
    import experiments.claude_v52_hall_panel as V52
    import experiments.claude_v54_shaped_hall as V54
    d = Path(newdir)
    (d / 'src').mkdir(parents=True, exist_ok=True)
    rng = random.Random('x170:test')
    srcs = []
    for a in (200, 400, 600):
        for i in range(5):
            r = (1, 2)[i % 2]
            L, Rr, E = V52.planted(rng, a, 1)
            raw, var = V52.matching_cnf(L, Rr, E)
            items = [(f'noisy_{a}_{r}_{i}', raw + V54.noise(rng, len(var), round(r * a)), False)]
            raw, var, model = V54.sat_instance(rng, a)
            items.append((f'sat_{a}_{r}_{i}', raw + V54.noise(rng, len(var), round(r * a), model), True))
            for name, cnf, truth in items:
                nv = max(abs(l) for c in cnf for l in c)
                text = f'p cnf {nv} {len(cnf)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in cnf)
                (d / 'src' / f'{name}.cnf').write_text(text)
                srcs.append(dict(id=name, truth=truth, m=len(cnf), sha256=hashlib.sha256(text.encode()).hexdigest()))
    (d / 'sources.json').write_text(json.dumps(srcs, indent=1))
    print(len(srcs), 'sources;', sum(s['truth'] for s in srcs), 'SAT')


def run(aa17dir, x148work, newdir, work):
    import experiments.claude_x125_policy_v7i as V7J
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    (work / 'certs').mkdir(parents=True, exist_ok=True)
    items = [dict(s, set='aa17', path=str(Path(aa17dir) / 'src' / f"{s['id']}.cnf")) for s in json.loads((Path(aa17dir) / 'sources.json').read_text())]
    items += [dict(id=p.stem, truth=True, set='x148', path=str(p)) for p in sorted(Path(x148work).glob('fresh_*.cnf'))]
    items += [dict(s, set='x170', path=str(Path(newdir) / 'src' / f"{s['id']}.cnf")) for s in json.loads((Path(newdir) / 'sources.json').read_text())]
    for it in items:
        it['sha256'] = hashlib.sha256(Path(it['path']).read_bytes()).hexdigest()

    def pair(t):
        i, s = t
        res = {}
        for a in (('v7k6a', 'v7k6') if i % 2 == 0 else ('v7k6', 'v7k6a')):
            mod = 'experiments.claude_x170_adaptive_slice' if a == 'v7k6a' else 'experiments.claude_x153_v7k6_portfolio'
            res[a] = V7J.call_full(mod, Path(s['path']), str(s['truth']), work / 'certs', f"{s['set']}_{s['id']}__{a}")
        return dict(s, **res)
    rows = []
    with ThreadPoolExecutor(3) as ex, (OUT / 'run.jsonl').open('w') as f:
        for row in ex.map(pair, enumerate(items)):
            rows.append(row)
            f.write(json.dumps(row) + '\n')
            f.flush()
            print(json.dumps(dict(id=row['id'], set=row['set'], truth=row['truth'], v7k6a=(row['v7k6a']['result'], row['v7k6a']['route'], row['v7k6a']['cpu']),
                                  v7k6=(row['v7k6']['result'], row['v7k6']['route'], row['v7k6']['cpu']))), flush=True)
    ok = lambda r, a: r[a]['result'] == 'certified'
    s = {}
    for tv in (True, False):
        g = [r for r in rows if r['truth'] is tv]
        s['SAT' if tv else 'UNSAT'] = dict(n=len(g), v7k6a=sum(ok(r, 'v7k6a') for r in g), v7k6=sum(ok(r, 'v7k6') for r in g),
                                          v7k6a_only=[f"{r['set']}:{r['id']}" for r in g if ok(r, 'v7k6a') and not ok(r, 'v7k6')],
                                          v7k6_only=[f"{r['set']}:{r['id']}" for r in g if ok(r, 'v7k6') and not ok(r, 'v7k6a')],
                                          probsat_cpu_v7k6a=sorted(r['v7k6a']['cpu'] for r in g if ok(r, 'v7k6a') and r['v7k6a']['route'] == 'probsat'),
                                          probsat_cpu_v7k6=sorted(r['v7k6']['cpu'] for r in g if ok(r, 'v7k6') and r['v7k6']['route'] == 'probsat'),
                                          wrong=sum(r[a]['result'] == 'wrong' for r in g for a in ('v7k6a', 'v7k6')),
                                          rejected_or_error=sum(r[a]['result'] in ('rejected', 'error') for r in g for a in ('v7k6a', 'v7k6')))
    s['by_set'] = {st: dict(n=sum(r['set'] == st for r in rows), v7k6a=sum(ok(r, 'v7k6a') for r in rows if r['set'] == st),
                            v7k6=sum(ok(r, 'v7k6') for r in rows if r['set'] == st)) for st in ('aa17', 'x148', 'x170')}
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


def replay(work):
    """Every changed SAT verdict of run.jsonl: both arms twice more, sequentially, alternating order."""
    import experiments.claude_x125_policy_v7i as V7J
    rows = [json.loads(l) for l in open(OUT / 'run.jsonl')]
    ok = lambda r, a: r[a]['result'] == 'certified'
    changed = [r for r in rows if ok(r, 'v7k6a') != ok(r, 'v7k6')]
    out = []
    for r in changed:
        rep = {'v7k6a': [], 'v7k6': []}
        for k in range(2):
            for a in (('v7k6a', 'v7k6') if k == 0 else ('v7k6', 'v7k6a')):
                mod = 'experiments.claude_x170_adaptive_slice' if a == 'v7k6a' else 'experiments.claude_x153_v7k6_portfolio'
                x = V7J.call_full(mod, Path(r['path']), str(r['truth']), Path(work) / 'certs', f"{r['set']}_{r['id']}__{a}__rep{k}")
                rep[a].append((x['result'], x['route'], x['cpu']))
        e = dict(id=f"{r['set']}:{r['id']}", first=('v7k6a' if ok(r, 'v7k6a') else 'v7k6'), replays=rep,
                 v7k6a_certified=sum(x[0] == 'certified' for x in rep['v7k6a']), v7k6_certified=sum(x[0] == 'certified' for x in rep['v7k6']))
        out.append(e)
        print(json.dumps(e), flush=True)
    (OUT / 'replay.jsonl').write_text(''.join(json.dumps(e) + '\n' for e in out))


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'gen':
        gen(sys.argv[2])
    elif cmd == 'replay':
        replay(sys.argv[2])
    elif cmd == 'run':
        run(*sys.argv[2:6])
    else:
        worker(*sys.argv[2:6])
