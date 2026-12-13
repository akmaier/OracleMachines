"""X143: probSAT before v67 on gate-passing sources (v7k' vs AA17's v7k).

v7k (AA17): v7j with X116's 2 s probSAT slice also where m <= 4,000, placed as v7j places it: w8 1.5 s -> v67 4.5 s ->
probSAT 2 s -> CDCL. Two of AA17's fresh gains certified at 6.9-7.0 s and were unstable (1-2 of 3 runs).
v7k' = v7k with the slice moved ahead of v67 wherever it runs: w8 1.5 s -> probSAT 2 s -> v67 4.5 s -> CDCL (same
slices, same gate, same clock; only the order changes). Implemented by wrapping X1's plan table so that the plan v7j's
worker installs is reordered; nothing frozen is edited.
Panel (protocol frozen in protocol.json before the fresh part is generated):
  aa17     AA17's fresh test split (66; seed 'aa17:test')
  w6risk   W6 sources with m <= 4,000 whose v7j CPU in AA1 is >= 4 s or uncertified (107: where 2 s earlier or later matters)
  w6ctrl   40 further gate-passing W6 sources, seeded sample ('x143:ctrl')
  fresh    15 SAT + 15 UNSAT shaped-Hall sources (V54 generator, seed 'x143:fresh'; a = 200 / 300 / 400 x rate 0.25 .. 4)
Paired, one cold process per arm per input, RLIMIT_CPU = 10 s, arm order alternating, 3 jobs; gains are replayed twice
more in both arms.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x143_slice_first freeze
  python3 -m experiments.claude_x143_slice_first run PANELDIR W6DIR AA17DIR
  python3 -m experiments.claude_x143_slice_first one CNF TRUTH OUTDIR NAME   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X143.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from math import comb
from pathlib import Path
import random
import shutil
import sys

OUT = Path('experiments/results/x143-slice-first')
PROTOCOL = OUT / 'protocol.json'
RULE = ("Prefer v7k' over v7k iff 0 wrong / rejected in both arms and v7k'-only >= v7k-only after replays, reported "
        'separately for SAT and UNSAT; nothing is changed after generation.')


class Reorder(dict):
    def __setitem__(self, k, plan):
        if any(r == 'probsat' for r, _ in plan):
            ps = [x for x in plan if x[0] == 'probsat']
            rest = [x for x in plan if x[0] != 'probsat']
            plan = rest[:1] + ps + rest[1:]                   # w8, probSAT, v67, CDCL
        super().__setitem__(k, plan)


def worker(cnf_path, truth, outdir, name):
    import experiments.claude_x1_one_clock as X1
    X1.PLANS = Reorder(X1.PLANS)
    import experiments.claude_aa17_cost_gate as AA17
    AA17.worker(cnf_path, truth, outdir, name)


def freeze():
    import experiments.claude_u1_union as U
    import experiments.claude_aa17_cost_gate as AA17
    import experiments.claude_x125_policy_v7i as V7J
    OUT.mkdir(parents=True, exist_ok=True)
    PROTOCOL.write_text(json.dumps(dict(task='X143', candidate="v7k' (probSAT before v67)", comparator='v7k (AA17)',
                                        manifests={str(m): U.file_hash(str(m)) for m in (AA17.MANIFEST, V7J.MANIFEST)},
                                        module_sha256=U.file_hash('experiments/claude_x143_slice_first.py'), acceptance_rule=RULE), indent=1))
    print(PROTOCOL.read_text())


def fresh(d):
    import experiments.claude_v52_hall_panel as V52
    import experiments.claude_v54_shaped_hall as V54
    import experiments.claude_w6_cold_union as W6
    rng = random.Random('x143:fresh')
    out = []
    for i in range(15):
        a, r = (200, 300, 400)[i % 3], (0.25, 0.5, 1, 2, 4)[i % 5]
        L, Rr, E = V52.planted(rng, a, 1)
        raw, var = V52.matching_cnf(L, Rr, E)
        out.append((f'fresh_noisy_{a}_{r}', raw + V54.noise(rng, len(var), round(r * a)), False))
        raw, var, model = V54.sat_instance(rng, a)
        out.append((f'fresh_sat_{a}_{r}', raw + V54.noise(rng, len(var), round(r * a), model), True))
    items = []
    for sid, cnf, truth in out:
        text = W6.dimacs([list(c) for c in cnf]).encode()
        (d / f'{sid}.cnf').write_bytes(text)
        items.append(dict(id=sid, set='fresh', truth=truth, m=len(cnf), sha256=hashlib.sha256(text).hexdigest()))
    return items


def run(panel, w6, aa17dir):
    import experiments.claude_u1_union as U
    import experiments.claude_x125_policy_v7i as V7J
    proto = json.loads(PROTOCOL.read_text())
    assert proto['module_sha256'] == U.file_hash('experiments/claude_x143_slice_first.py'), 'module changed after freezing'
    for mf, hh in proto['manifests'].items():
        assert U.file_hash(mf) == hh
        for f, h2 in json.loads(Path(mf).read_text())['files'].items():
            assert U.file_hash(f) == h2, f'{f} changed after freezing'
    panel, w6, aa17dir = Path(panel), Path(w6), Path(aa17dir)
    (panel / 'src').mkdir(parents=True, exist_ok=True)
    (panel / 'certs').mkdir(exist_ok=True)
    items = []
    for s in json.loads((aa17dir / 'sources.json').read_text()):
        shutil.copy(aa17dir / 'src' / f"{s['id']}.cnf", panel / 'src' / f"aa17_{s['id']}.cnf")
        items.append(dict(id=f"aa17_{s['id']}", set='aa17', truth=s['truth'], m=s['m'], sha256=s['sha256']))
    aa1 = {}
    for l in open('experiments/results/aa1-w6-transfer/run.jsonl'):
        r = json.loads(l)
        aa1[r['id']] = r
    w6src = {s['id']: s for s in json.loads((w6 / 'sources.json').read_text())}
    gate = []
    for i in sorted(aa1):
        m = sum(1 for line in open(w6 / 'src' / f'{i}.cnf') if line and line[0] not in 'cp%' and line.split() not in ([], ['0']))
        if m <= 4000:
            gate.append((i, m))
    risk = [(i, m) for i, m in gate if aa1[i]['v7j']['result'] != 'certified' or aa1[i]['v7j']['cpu'] >= 4]
    rest = [x for x in gate if x not in risk]
    ctrl = random.Random('x143:ctrl').sample(rest, 40)
    for tag, group in (('w6risk', risk), ('w6ctrl', ctrl)):
        for i, m in group:
            shutil.copy(w6 / 'src' / f'{i}.cnf', panel / 'src' / f'w6_{i}.cnf')
            items.append(dict(id=f'w6_{i}', set=tag, truth=w6src[i].get('truth'), m=m, name=aa1[i]['name'], sha256=w6src[i]['sha256']))
    items += fresh(panel / 'src')
    (panel / 'sources.json').write_text(json.dumps(items, indent=1))

    def pair(t):
        i, s = t
        res = {}
        for a in (("v7k'", 'v7k') if i % 2 == 0 else ('v7k', "v7k'")):
            mod = 'experiments.claude_x143_slice_first' if a == "v7k'" else 'experiments.claude_aa17_cost_gate'
            res[a] = V7J.call_full(mod, panel / 'src' / f"{s['id']}.cnf", str(s['truth']), panel / 'certs', f"{s['id']}__{a.replace(chr(39), 'p')}")
        return dict(s, **res)
    rows = []
    with ThreadPoolExecutor(3) as ex, (OUT / 'run.jsonl').open('w') as f:
        for r in ex.map(pair, enumerate(items)):
            rows.append(r)
            f.write(json.dumps(r) + '\n')
            f.flush()
            print(json.dumps(dict(id=r['id'], set=r['set'], truth=r['truth'], kp=(r["v7k'"]['result'], r["v7k'"]['route'], r["v7k'"]['cpu']),
                                  k=(r['v7k']['result'], r['v7k']['route'], r['v7k']['cpu']))), flush=True)
    ok = lambda r, a: r[a]['result'] == 'certified'
    diff = [r for r in rows if ok(r, "v7k'") != ok(r, 'v7k')]
    rep = []
    for r in diff:                                            # two more cold runs per arm
        for k in (1, 2):
            out = {}
            for a in (("v7k'", 'v7k') if k % 2 else ('v7k', "v7k'")):
                mod = 'experiments.claude_x143_slice_first' if a == "v7k'" else 'experiments.claude_aa17_cost_gate'
                x = V7J.call_full(mod, panel / 'src' / f"{r['id']}.cnf", str(r['truth']), panel / 'certs', f"{r['id']}__{a.replace(chr(39), 'p')}__r{k}")
                out[a] = (x['result'], x['route'], x['cpu'])
            rep.append(dict(id=r['id'], replay=k, **out))
    (OUT / 'replay.jsonl').write_text(''.join(json.dumps(x) + '\n' for x in rep))
    s = {}
    for part in ('aa17', 'w6risk', 'w6ctrl', 'fresh', 'all'):
        g = [r for r in rows if part == 'all' or r['set'] == part]
        both = [r for r in g if ok(r, "v7k'") and ok(r, 'v7k')]
        s[part] = dict(n=len(g), kp=sum(ok(r, "v7k'") for r in g), k=sum(ok(r, 'v7k') for r in g),
                       kp_only=[r['id'] for r in g if ok(r, "v7k'") and not ok(r, 'v7k')], k_only=[r['id'] for r in g if ok(r, 'v7k') and not ok(r, "v7k'")],
                       by_truth={str(t): dict(kp=sum(ok(r, "v7k'") for r in g if r['truth'] is t), k=sum(ok(r, 'v7k') for r in g if r['truth'] is t), n=sum(r['truth'] is t for r in g)) for t in (True, False)},
                       cpu_on_both=dict(kp=round(sum(r["v7k'"]['cpu'] for r in both), 2), k=round(sum(r['v7k']['cpu'] for r in both), 2)),
                       wrong_or_rejected={a: sum(r[a]['result'] in ('wrong', 'rejected', 'error') for r in g) for a in ("v7k'", 'v7k')})
    rs = {}
    for x in rep:
        e = rs.setdefault(x['id'], {"v7k'": 0, 'v7k': 0})
        for a in ("v7k'", 'v7k'):
            e[a] += x[a][0] == 'certified'
    s['replays'] = {i: dict(first={a: ok(next(r for r in rows if r['id'] == i), a) for a in ("v7k'", 'v7k')}, replay_certified=v) for i, v in rs.items()}
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'freeze':
        freeze()
    elif sys.argv[1] == 'run':
        run(*sys.argv[2:5])
    else:
        worker(*sys.argv[2:6])
