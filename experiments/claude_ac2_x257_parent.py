"""AC2: does X257 itself add decisions on X253? v7k23 against its immediate parent v7k22 on X253's 50 random rows.

v7k23 = v7k22 + X257's CDCL-first plan on threshold random 3-CNF. X253 compared v7k23 with v7j, so its random column
(38 decided by both, 0 by one arm only) says nothing about X257's own contribution.
Protocol (as the review asks):
  * identical source bytes: each of X253's 50 random3 sources is copied (SHA-256 checked against the frozen ledger) to a
    neutral name s00.cnf ... s49.cnf in this run's work directory;
  * the CPU limit is installed before the input is read: a launcher sets RLIMIT_CPU = 10 s first and only then imports
    and calls the arm's worker (v7k23's worker reads the input once before its inner workers set their own limit);
  * one paired run per source, arms alternating; every changed decision is repeated three more times in alternating
    order, and every certified run's artifact is replayed (verify_certificate_v11 for certificates, verify_model for
    models).
Reported: the 2 x 2 cross-table over the 50, the changed sources with their repeats, and the signed difference from
X253's v7k23-vs-v7j random column.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_ac2_x257_parent run X253WORK WORK
  python3 -m experiments.claude_ac2_x257_parent launch MODULE CNF OUTDIR NAME   (limit first, then the worker)
Written by Opus (Claude Opus 5.5) for todo.md task AC2.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

OUT = Path('experiments/results/ac2-x257-parent')
ARMS = {'v7k23': 'experiments.claude_x257_cdcl_first', 'v7k22': 'experiments.claude_x248_gate_slice'}


def launch(mod, cnf, outdir, name):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    import importlib
    importlib.import_module(mod).worker(cnf, 'None', outdir, name)


def call(arm, cnf, d, name):
    for q in Path(d).glob(f'{name}.*'):
        q.unlink()
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_ac2_x257_parent', 'launch', ARMS[arm], str(cnf), str(d), name],
                        capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    if fin and fin['final'] == 'certified':
        return dict(result='certified', route=fin.get('route'), cpu=fin['cpu'], answer=fin.get('answer'))
    if fin:
        return dict(result=fin['final'], route=fin.get('route'), cpu=fin.get('cpu'))
    return dict(result='timeout' if pr.returncode in (-24, -9, 152, 137) else 'error', route=None, cpu=10.0)


def run(x253work, work):
    import experiments.claude_x207_replay_v8 as R
    OUT.mkdir(parents=True, exist_ok=True)
    src = Path(work) / 'src'
    certs = Path(work) / 'certs'
    src.mkdir(parents=True, exist_ok=True)
    certs.mkdir(parents=True, exist_ok=True)
    ledger = [json.loads(l) for l in open('experiments/results/x253-heldout13/j3/run.jsonl')]
    rnd = [r for r in ledger if r['family'] == 'random3']
    items = []
    for i, r in enumerate(rnd):
        p = Path(x253work) / 'src' / f"{r['id']}.cnf"
        q = src / f's{i:02d}.cnf'
        shutil.copyfile(p, q)
        assert hashlib.sha256(q.read_bytes()).hexdigest() == r['sha256'], r['id']
        items.append(dict(neutral=q.stem, id=r['id'], sha256=r['sha256'], path=str(q), v7j=r['v7j']['result'], v7k23_x253=r['v7k23']['result']))

    def one_pair(it, k, tag):
        row = dict(neutral=it['neutral'], run=tag)
        for a in (('v7k23', 'v7k22') if k % 2 == 0 else ('v7k22', 'v7k23')):
            nm = f"{it['neutral']}{tag}__{a}"
            r = call(a, Path(it['path']), certs, nm)
            if r['result'] == 'certified':
                r['replay'] = R.replay(certs, nm, verifier='verifier/verify_certificate_v11.py')
            row[a] = r
        return row
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(lambda t: one_pair(t[1], t[0], ''), enumerate(items)))
    ok = lambda r, a: r[a]['result'] == 'certified'
    changed = [r for r in rows if ok(r, 'v7k23') != ok(r, 'v7k22')]
    byn = {it['neutral']: it for it in items}
    with ThreadPoolExecutor(3) as ex:
        rep = list(ex.map(lambda t: one_pair(*t), [(byn[r['neutral']], k, f'_r{k}') for r in changed for k in range(3)]))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(dict(r, **{kk: byn[r['neutral']][kk] for kk in ('id', 'sha256')})) + '\n' for r in rows + rep))
    cross = {f'{a}/{b}': sum(ok(r, 'v7k23') == a and ok(r, 'v7k22') == b for r in rows) for a in (True, False) for b in (True, False)}
    ch = {}
    for r in changed:
        reps = [x for x in rep if x['neutral'] == r['neutral']]
        ch[f"{r['neutral']} ({byn[r['neutral']]['id']})"] = dict(first={a: r[a]['result'] for a in ARMS},
                                                                   repeats=[{a: x[a]['result'] for a in ARMS} for x in reps])
    s = dict(sources=len(rows), cross_v7k23_v7k22=cross, v7k23=sum(ok(r, 'v7k23') for r in rows), v7k22=sum(ok(r, 'v7k22') for r in rows),
             changed=ch, replay_failures=[(r['neutral'], r['run'], a) for r in rows + rep for a in ARMS if ok(r, a) and not str(r[a].get('replay', '')).endswith('ok')],
             x253_v7k23_vs_v7j=dict(v7k23=sum(it['v7k23_x253'] == 'certified' for it in items), v7j=sum(it['v7j'] == 'certified' for it in items)))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == 'launch':
        launch(*sys.argv[2:6])
