"""K20-20: D17-02's budget driver with every call's exit record kept (D20-08: D17-02's worker() discarded the exit code
and stderr, so its 31 'timeouts' were only missing final events). FROZEN HERE BEFORE THE RUN.
Changes to D17-02 (nothing else): worker() also returns the exit code, the last 400 characters of stderr and the number
of events; each row gets exit=dict(returncode, signal (negative return codes), stderr_tail, events, last_event) and a
class: 'final' (a final event was printed), 'deadline' (no final event and the process ended by SIGXCPU / SIGKILL, return
code -24 / -9, or 152 / 137 via a shell), 'error' (no final event, any other exit), with the stage / attempt of the last
event. Replay by K20-22's helper (checker CPU recorded). OUT experiments/results/k20-20-exit-records.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_k20_20_exit_records SCRATCH WORK
Written by Opus (Claude Opus 5.5) for todo.md task K20-20 (from D17-02's module).
"""
import hashlib
import json
import os
from pathlib import Path
import resource
import subprocess
import sys

OUT = Path('experiments/results/k20-20-exit-records')
ARMS = {'v7k23': 'experiments.claude_x257_cdcl_first', 'v7k23t': 'experiments.claude_x251_php_table', 'v7k25': 'experiments.claude_af12_v7k25'}


def worker(mod, src, certs, tag):
    for q in Path(certs).glob(f'{tag}.*'):
        q.unlink()
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', mod, 'one', str(src), 'None', str(certs), tag], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    rc = pr.returncode
    cls = 'final' if fin else ('deadline' if rc in (-24, -9, 152, 137) else 'error')
    ex = dict(returncode=rc, signal=-rc if rc < 0 else None, stderr_tail=pr.stderr[-400:], events=len(ev), last_event=ev[-1] if ev else None, cls=cls)
    return ev, fin, ex


def stages(ev, fin):
    route = fin.get('route') if fin else None
    st = {e['stage']: e['cpu'] for e in ev if 'stage' in e}
    t_route = st.get(f'route_{route}')
    t_emit = st.get(f'emit_{route}')
    t_ver = st.get(f'verify_{route}')
    out = dict(route=route, worker_cpu=fin['cpu'] if fin else 10.0)
    if t_emit is not None and t_ver is not None:
        out.update(solve_cpu=round(t_emit - (t_route or 0), 3), emission_cpu=round(t_ver - t_emit, 3), inprocess_verify_cpu=round(fin['cpu'] - t_ver, 3))
    else:
        out.update(solve_cpu=None, emission_cpu=None, inprocess_verify_cpu=None, note='route without stage events (gate route): only worker CPU')
    return out


def replay(certs, tag):
    import experiments.claude_k20_22_replay_cpu as K22
    v, cpu, _ = K22.replay(certs, tag)
    return v, cpu


def main(scratch, work):
    scratch, work = Path(scratch), Path(work)
    certs = work / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    audit = {u['id'] for u in json.load(open('experiments/results/cnf-opus-dec16-noon/audit.json'))['partition']['w6_unresolved']}
    ag1 = [json.loads(l) for l in open('experiments/results/ag1-complement-ledger/ledger.jsonl')]
    ag1 = [r for r in ag1 if r['id'] in audit]
    ok = lambda v: v['result'] == 'certified' and str(v.get('replay', '')).endswith('ok')
    rows = []
    for r in ag1:
        src = scratch / 'w6' / 'src' / f"{r['id']}.cnf"
        assert hashlib.sha256(src.read_bytes()).hexdigest() == r['sha256']
        for a, v in r['portfolio'].items():
            if not ok(v):
                continue
            tag = f"{r['id']}__{a}"
            load = round(os.getloadavg()[0], 2)
            ev, fin, ex = worker(ARMS[a], src, certs, tag)
            row = dict(id=r['id'], name=r['name'], arm=a, load=load, ag1_route=v['route'], ag1_cpu=v['cpu'],
                       result=fin['final'] if fin else ex['cls'], exit=ex, **stages(ev, fin))
            if row['result'] == 'certified':
                row['replay'], row['checker_cpu'] = replay(certs, tag)
                row['total_cpu'] = round(row['worker_cpu'] + row['checker_cpu'], 3)
                row['fits_10s'] = row['total_cpu'] <= 10.0 and row['replay'].endswith('ok')
            rows.append(row)
            print(json.dumps(row), flush=True)
    now = [r for r in rows if r.get('fits_10s')]
    chk = {}
    for r in rows:
        if 'checker_cpu' in r:
            chk.setdefault(r['id'], r['checker_cpu'])
    maybe = [r for r in rows if r['result'] != 'certified' and r['ag1_cpu'] + chk.get(r['id'], 0.0) <= 10.0]
    s = dict(pairs=len(rows), sources=len({r['id'] for r in rows}), certified_now=sum(r['result'] == 'certified' for r in rows),
             fit_now=len(now), fit_sources_now=len({r['id'] for r in now}),
             upper_pairs=len(now) + len(maybe), upper_sources=len({r['id'] for r in now} | {r['id'] for r in maybe}),
             not_fitting_certified=[(r['id'], r['arm'], r['total_cpu']) for r in rows if r['result'] == 'certified' and not r.get('fits_10s')],
             classes=dict(__import__('collections').Counter(r['exit']['cls'] for r in rows)), load=os.getloadavg())
    (OUT / 'runs.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'summary.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    sys.path.insert(0, 'verifier')
    main(sys.argv[1], sys.argv[2])
