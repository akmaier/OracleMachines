"""X240: v7k19 = v7k18 (X238's v7k18b) with X235's seed retries in the adder step's recognition.

X239: v7k18's only comparator-only source (csel_13_sat_0) is declined by X198's recognition after 3.2 s; X235: that
decline is a probe-seed coincidence, and retrying recover_local with the seeds 'x235:1' / 'x235:2' on the first two end
candidates recognizes it (model verified), and all 168 X229 grid configurations; on W6 the retries reach 4 sources.
v7k19's worker: X238b's worker with X198.recover_x198 replaced, for the adder step, by recover_x198 followed by those
retries (inside the same clock-sized slice). Everything else is v7k18.
`pair`: v7k19 vs v7k18 on X239's 24 adder sources and the 72 of X225 / X228 / X237 (bytes hash-checked), one paired
run, two more for changed verdicts, v11 replay.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x240_v7k19 pair WORK x225-heldout6=DIR x228-heldout7=DIR x237-heldout8=DIR x239-heldout9=DIR
  python3 -m experiments.claude_x240_v7k19 one CNF TRUTH OUTDIR NAME   (v7k19 worker)
Written by Opus (Claude Opus 5.5) for todo.md task X240.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys

OUT = Path('experiments/results/x240-v7k19')
ARMS = {'v7k19': 'experiments.claude_x240_v7k19', 'v7k18': 'experiments.claude_x238b_v7k18b'}
SEEDS = ('x235:1', 'x235:2')
TRIES = 2


def install():
    import experiments.claude_x190_end_candidates as X190
    import experiments.claude_x198_local_probing as X198
    base = X198.recover_x198
    local = X198.recover_local

    def recover(cnf, *a, **kw):
        r = base(cnf, *a, **kw)
        if r is not None:
            return r
        s = sum(1 for c in cnf if len(c) == 1)
        if s == 0:
            return None
        cs = X190.candidates(cnf, s)
        for seed in SEEDS:
            for E in cs[:TRIES]:
                r = local(cnf, E, seed=seed)
                if r is not None:
                    return r
        return None
    X198.recover_x198 = recover


def worker(cnf_path, truth, outdir, name):
    install()
    import experiments.claude_x238b_v7k18b as X238
    X238.worker(cnf_path, truth, outdir, name)


def pair(work, *pairs):
    import experiments.claude_x125_policy_v7i as V7J
    import experiments.claude_x207_replay_v8 as R
    OUT.mkdir(parents=True, exist_ok=True)
    certs = Path(work) / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    items = []
    for res, d in (x.split('=') for x in pairs):
        for r in map(json.loads, open(f'experiments/results/{res}/run.jsonl')):
            if r['family'] == 'adder_chain':
                p = Path(d) / 'src' / f"{r['id']}.cnf"
                assert hashlib.sha256(p.read_bytes()).hexdigest() == r['sha256'], r['id']
                items.append(dict(set=res.split('-')[0], id=r['id'], truth=r['truth'], path=str(p)))

    def one_pair(it, k, tag):
        row = dict(set=it['set'], id=it['id'], truth=it['truth'], run=tag)
        for a in (('v7k19', 'v7k18') if k % 2 == 0 else ('v7k18', 'v7k19')):
            nm = f"{it['set']}_{it['id']}{tag}__{a}"
            r = V7J.call_full(ARMS[a], Path(it['path']), 'None', certs, nm)
            if r['result'] == 'certified':
                r['replay'] = R.replay(certs, nm, verifier='verifier/verify_certificate_v11.py')
            r.pop('attempts', None)
            row[a] = r
        return row
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(lambda t: one_pair(t[1], t[0], ''), enumerate(items)))
    ok = lambda r, a: r[a]['result'] == 'certified'
    changed = [r for r in rows if ok(r, 'v7k19') != ok(r, 'v7k18')]
    byid = {(it['set'], it['id']): it for it in items}
    with ThreadPoolExecutor(3) as ex:
        rep = list(ex.map(lambda t: one_pair(*t), [(byid[(r['set'], r['id'])], k, f'_r{k}') for r in changed for k in range(2)]))
    (OUT / 'pair.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows + rep))
    stable = {}
    for r in changed:
        w = 'v7k19' if ok(r, 'v7k19') else 'v7k18'
        l_ = 'v7k18' if w == 'v7k19' else 'v7k19'
        reps = [x for x in rep if (x['set'], x['id']) == (r['set'], r['id'])]
        stable[f"{r['set']}:{r['id']}"] = dict(first=w, stable=all(ok(x, w) and not ok(x, l_) for x in reps))
    ans = lambda r, a: {'model': True, 'cert': False}.get(str(r[a].get('replay', '')).split(':')[0])
    s = dict(items=len(items), certified={st: {a: sum(ok(r, a) for r in rows if r['set'] == st) for a in ARMS} for st in sorted({i['set'] for i in items})},
             changed=stable, stable_gains=sorted(k for k, v in stable.items() if v['stable'] and v['first'] == 'v7k19'),
             stable_losses=sorted(k for k, v in stable.items() if v['stable'] and v['first'] == 'v7k18'),
             wrong=sum(ok(r, a) and ans(r, a) is not None and ans(r, a) != r['truth'] for r in rows + rep for a in ARMS),
             replay_failures=[(r['set'], r['id'], r['run'], a) for r in rows + rep for a in ARMS if ok(r, a) and not str(r[a].get('replay', '')).endswith('ok')],
             over_9_5={a: sorted((r['set'], r['id'], r[a]['cpu']) for r in rows if ok(r, a) and r[a]['cpu'] > 9.5) for a in ARMS})
    (OUT / 'pair.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'pair':
        pair(sys.argv[2], *sys.argv[3:])
    else:
        worker(*sys.argv[2:6])
