"""X183: split probSAT slot, plain then adaptive (or the reverse).

X170: in v7k6's 2 s probSAT slot, X160's adaptive probSAT (v7k6a) and X109's plain probSAT (v7k6) certify different
shaped-Hall SAT sources (stable +4 -2; union 32 of 71). Split slots, same gate, same total 2 s, same seed strings:
  v7k6pa  plain probSAT for 1.0 s CPU (nested V93 slice), then adaptive for the rest of the 2 s slot
  v7k6ap  adaptive for 1.0 s, then plain for the rest
Both runs use their own RNG seeded with the slot's seed string ('x116:<hash>'), so each half replays the first 1 s
of the corresponding single-variant run. The worker picks the order from the run name's suffix ('__pa' / '__ap').
Inputs: X170's 116 sources (AA17 test 66, X148 fresh 20, X170 new 30) and 30 more fresh shaped-Hall sources (seed
'x183:test', the X170 generator). Four arms per source (v7k6, v7k6a, v7k6pa, v7k6ap), one cold process each, 10 s,
arm order rotated per source, 3 jobs; changed SAT verdicts (any arm vs v7k6) replayed twice.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x183_split_slot gen NEWDIR
  python3 -m experiments.claude_x183_split_slot run AA17DIR X148WORK X170NEW NEWDIR WORK
  python3 -m experiments.claude_x183_split_slot one CNF TRUTH OUTDIR NAME   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X183.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import random
import sys

OUT = Path('experiments/results/x183-split-slot')
ARMS = {'v7k6': 'experiments.claude_x153_v7k6_portfolio', 'v7k6a': 'experiments.claude_x170_adaptive_slice',
        'v7k6pa': 'experiments.claude_x183_split_slot', 'v7k6ap': 'experiments.claude_x183_split_slot'}


def worker(cnf_path, truth, outdir, name):
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x109_local_search as X109
    import experiments.claude_x160_weighted_probsat as X160
    plain = X109.probsat
    adaptive = lambda cnf, rng: X160.wprobsat(cnf, [1] * len(cnf), rng, float('inf'), True)
    first, second = (plain, adaptive) if name.endswith('__pa') else (adaptive, plain)

    def probsat(cnf, rng, say=None):
        seed = rng.getstate()
        r = V93.run_slice(lambda: first(cnf, _rng(seed)), 1.0)
        if r is not None and r[0] is not None:
            return r
        return second(cnf, _rng(seed))
    X109.probsat = probsat
    import experiments.claude_x153_v7k6_portfolio as X153
    X153.worker(cnf_path, truth, outdir, name)


def _rng(state):
    r = random.Random()
    r.setstate(state)
    return r


def gen(newdir):
    import experiments.claude_v52_hall_panel as V52
    import experiments.claude_v54_shaped_hall as V54
    d = Path(newdir)
    (d / 'src').mkdir(parents=True, exist_ok=True)
    rng = random.Random('x183:test')
    srcs = []
    for a in (200, 400, 600):
        for i in range(5):
            r = (1, 2)[i % 2]
            L, Rr, E = V52.planted(rng, a, 1)
            raw, var = V52.matching_cnf(L, Rr, E)
            items = [(f'noisy_{a}_{r}_{i}', raw + V54.noise(rng, len(var), round(r * a)), False)]
            raw, var, model = V54.sat_instance(rng, a)
            items.append((f'sat_{a}_{r}_{i}', raw + V54.noise(rng, len(var), round(r * a), model), True))
            for nm, cnf, truth in items:
                nv = max(abs(l) for c in cnf for l in c)
                text = f'p cnf {nv} {len(cnf)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in cnf)
                (d / 'src' / f'{nm}.cnf').write_text(text)
                srcs.append(dict(id=nm, truth=truth, m=len(cnf), sha256=hashlib.sha256(text.encode()).hexdigest()))
    (d / 'sources.json').write_text(json.dumps(srcs, indent=1))
    print(len(srcs), 'sources;', sum(s['truth'] for s in srcs), 'SAT')


def run(aa17dir, x148work, x170new, newdir, work):
    import experiments.claude_x125_policy_v7i as V7J
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    (work / 'certs').mkdir(parents=True, exist_ok=True)
    items = [dict(s, set='aa17', path=str(Path(aa17dir) / 'src' / f"{s['id']}.cnf")) for s in json.loads((Path(aa17dir) / 'sources.json').read_text())]
    items += [dict(id=p.stem, truth=True, set='x148', path=str(p)) for p in sorted(Path(x148work).glob('fresh_*.cnf'))]
    items += [dict(s, set='x170', path=str(Path(x170new) / 'src' / f"{s['id']}.cnf")) for s in json.loads((Path(x170new) / 'sources.json').read_text())]
    items += [dict(s, set='x183', path=str(Path(newdir) / 'src' / f"{s['id']}.cnf")) for s in json.loads((Path(newdir) / 'sources.json').read_text())]
    for it in items:
        it['sha256'] = hashlib.sha256(Path(it['path']).read_bytes()).hexdigest()
    names = list(ARMS)

    def call(s, a, tag=''):
        return V7J.call_full(ARMS[a], Path(s['path']), str(s['truth']), work / 'certs', f"{s['set']}_{s['id']}{tag}__{a[4:] if a in ('v7k6pa', 'v7k6ap') else a}")

    def quad(t):
        i, s = t
        order = names[i % 4:] + names[:i % 4]
        return dict(s, **{a: call(s, a) for a in order})
    rows = []
    with ThreadPoolExecutor(3) as ex, (OUT / 'run.jsonl').open('w') as f:
        for row in ex.map(quad, enumerate(items)):
            rows.append(row)
            f.write(json.dumps(row) + '\n')
            f.flush()
            print(json.dumps(dict(id=row['id'], set=row['set'], truth=row['truth'], **{a: (row[a]['result'], row[a]['route'], row[a]['cpu']) for a in names})), flush=True)
    ok = lambda r, a: r[a]['result'] == 'certified'
    rep = []
    for r in rows:
        if r['truth'] and len({ok(r, a) for a in names}) > 1:
            e = dict(id=f"{r['set']}:{r['id']}", first={a: ok(r, a) for a in names}, replays={a: [call(r, a, f'__rep{k}')['result'] == 'certified' for k in range(2)] for a in names})
            e['stable'] = {a: e['replays'][a] == [e['first'][a]] * 2 for a in names}
            rep.append(e)
            print(json.dumps(e), flush=True)
    (OUT / 'replay.jsonl').write_text(''.join(json.dumps(e) + '\n' for e in rep))
    s = {}
    for tv in (True, False):
        g = [r for r in rows if r['truth'] is tv]
        s['SAT' if tv else 'UNSAT'] = dict(n=len(g), **{a: sum(ok(r, a) for r in g) for a in names},
                                          only_vs_v7k6={a: dict(gains=[f"{r['set']}:{r['id']}" for r in g if ok(r, a) and not ok(r, 'v7k6')],
                                                                losses=[f"{r['set']}:{r['id']}" for r in g if ok(r, 'v7k6') and not ok(r, a)]) for a in names[1:]},
                                          union_v7k6_v7k6a=sum(ok(r, 'v7k6') or ok(r, 'v7k6a') for r in g),
                                          wrong=sum(r[a]['result'] == 'wrong' for r in g for a in names),
                                          rejected_or_error=sum(r[a]['result'] in ('rejected', 'error') for r in g for a in names))
    s['by_set'] = {st: {a: sum(ok(r, a) for r in rows if r['set'] == st) for a in names} | dict(n=sum(r['set'] == st for r in rows))
                   for st in ('aa17', 'x148', 'x170', 'x183')}
    s['replay_unstable'] = [e['id'] for e in rep if not all(e['stable'].values())]
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'gen':
        gen(sys.argv[2])
    elif cmd == 'run':
        run(*sys.argv[2:7])
    else:
        worker(*sys.argv[2:6])
