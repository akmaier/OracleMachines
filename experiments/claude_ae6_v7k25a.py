"""AE6: v7k25a = v7k23 with AD2's selective drop_pred route as a pre-route; paired with v7k23 on X253 and all of W6.

Pre-route (inside the worker's one 10 s process clock: RLIMIT set first, as v7k23 does):
  gate       a C-speed regex probe for any line of >= 300 bytes (drop_pred orderings have predecessor clauses of n - 1
             literals); if none, the pre-route ends at once
  structure  AD2.selective: binary lines and long lines by regex, X204.direct on them
  answer     if a model comes back it is written as an oracle-model-1 artifact and reported 'certified'; it is verified
             only by verifier v11's replay (route-only convention as in AE11 -- an in-process full check re-parses the
             bytes, ~10 s at 80 MB; a wrong model would show as a replay failure, never as a decision); otherwise
             v7k23 runs unchanged in the same process (the pre-route's CPU is charged to the source)
Panel: X253's 208 sources (hashes from the ledger) and W6's 3,500, arms alternating per source, every artifact replayed
by verifier v11. Reported: changed decisions (gains / losses) with routes, pre-route CPU on non-members, host load.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_ae6_v7k25a run X253WORK W6DIR WORK
  python3 -m experiments.claude_ae6_v7k25a one CNF TRUTH OUTDIR NAME   (v7k25a worker)
Written by Opus (Claude Opus 5.5) for todo.md task AE6.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

OUT = Path('experiments/results/ae6-v7k25a')
ARMS = {'v7k25a': 'experiments.claude_ae6_v7k25a', 'v7k23': 'experiments.claude_x257_cdcl_first'}


def worker(cnf_path, truth, outdir, name):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    t0 = time.process_time()
    raw = Path(cnf_path).read_bytes()
    say = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)
    fired = re.search(rb'^[^\n]{300,}$', raw, re.M) is not None
    if fired:
        import experiments.claude_ad2_dropped_pred_model as AD2
        model, st = AD2.selective(raw)
        say(attempt='drop_pred_selective', result='model' if model else 'none', route_cpu=round(time.process_time() - t0, 3))
        if model:                                   # verified by v11's replay only (route-only convention, AE11):
            if True:                                # an in-process full check would re-parse the bytes (~10 s at 80 MB)
                h = hashlib.sha256(raw).hexdigest()
                out = Path(outdir)
                (out / f'{name}.cnf').write_bytes(raw)
                (out / f'{name}.model.json').write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h,
                                                                        true=sorted(v for v, b in model.items() if b))))
                say(final='certified', route='drop_pred_selective', answer=True, sha256=h)
                return
    else:
        say(attempt='drop_pred_gate', result='none', route_cpu=round(time.process_time() - t0, 3))
    import experiments.claude_x257_cdcl_first as X257
    X257.worker(cnf_path, truth, outdir, name)


def call(mod, cnf, d, name):
    for q in Path(d).glob(f'{name}.*'):
        q.unlink()
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', mod, 'one', str(cnf), 'None', str(d), name], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    pre = next((e.get('route_cpu') for e in ev if e.get('attempt', '').startswith('drop_pred')), None)
    if fin:
        return dict(result=fin['final'], route=fin.get('route'), cpu=fin['cpu'], answer=fin.get('answer'), pre_cpu=pre)
    to = pr.returncode in (-24, -9, 152, 137)
    return dict(result='timeout' if to else 'error', route=None, cpu=10.0 if to else None, answer=None, pre_cpu=pre,
                stderr=None if to else pr.stderr[-200:])


def run(x253work, w6, work):
    import experiments.claude_x207_replay_v8 as R
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    certs = work / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    items = []
    for r in map(json.loads, open('experiments/results/x253-heldout13/j3/run.jsonl')):
        items.append(dict(set='x253', id=r['id'], truth=r['truth'], path=str(Path(x253work) / 'src' / f"{r['id']}.cnf")))
    for s in json.loads((Path(w6) / 'sources.json').read_text()):
        items.append(dict(set='w6', id=s['id'], truth=s['truth'], path=str(Path(w6) / 'src' / f"{s['id']}.cnf")))
    log = OUT / 'run.jsonl'
    done = {(json.loads(l)['set'], json.loads(l)['id']) for l in log.open()} if log.exists() else set()
    todo = [it for it in items if (it['set'], it['id']) not in done]
    load0 = os.getloadavg()

    def one(k_it):
        k, it = k_it
        row = dict(it)
        for a in (list(ARMS) if k % 2 == 0 else list(ARMS)[::-1]):
            nm = f"{it['set']}_{it['id']}__{a}"
            r = call(ARMS[a], it['path'], certs, nm)
            if r['result'] == 'certified':
                r['replay'] = R.replay(certs, nm, verifier='verifier/verify_certificate_v11.py')
            row[a] = r
        return row
    with ThreadPoolExecutor(3) as ex, log.open('a') as f:
        for row in ex.map(one, enumerate(todo)):
            f.write(json.dumps(row) + '\n')
            f.flush()
    summarize(load0)


def summarize(load0=None):
    rows = [json.loads(l) for l in open(OUT / 'run.jsonl')]
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    s = {}
    for st in ('x253', 'w6'):
        rs = [r for r in rows if r['set'] == st]
        s[st] = dict(n=len(rs), v7k25a=sum(ok(r['v7k25a']) for r in rs), v7k23=sum(ok(r['v7k23']) for r in rs),
                     gains=[(r['id'], r['v7k25a']['route']) for r in rs if ok(r['v7k25a']) and not ok(r['v7k23'])],
                     losses=[(r['id'], r['v7k23']['route'], r['v7k25a']['result']) for r in rs if ok(r['v7k23']) and not ok(r['v7k25a'])],
                     pre_route_hits=sum(1 for r in rs if r['v7k25a'].get('route') == 'drop_pred_selective'),
                     wrong=[(r['id'], a) for r in rs for a in ARMS if ok(r[a]) and r['truth'] is not None and r[a].get('answer') is not None and r[a]['answer'] != r['truth']])
    pre = sorted(r['v7k25a']['pre_cpu'] for r in rows if r['v7k25a'].get('pre_cpu') is not None and r['v7k25a'].get('route') != 'drop_pred_selective')
    s['pre_route_cpu_on_non_members'] = dict(n=len(pre), median=pre[len(pre) // 2] if pre else None, max=pre[-1] if pre else None)
    s['load'] = [load0, os.getloadavg()]
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(*sys.argv[2:5])
    elif sys.argv[1] == 'one':
        worker(*sys.argv[2:6])
    elif sys.argv[1] == 'summarize':
        summarize()
