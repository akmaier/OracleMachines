"""D17-02: which AG1 certificates fit a ten-second budget that includes independent checking? For each of AG1's 15
accepted sources and every arm that accepted it in AG1 (38 source-arm pairs; arms v7k23 = claude_x257_cdcl_first,
v7k23t = claude_x251_php_table, v7k25 = claude_af12_v7k25), the arm's worker is run on the regenerated original bytes
(SCRATCH/w6/src, sha256 checked against AG1's ledger) with its event stream kept: solver CPU = CPU at the route's emit
stage minus the route stage start (or the final CPU when no stage events exist), emission = verify-stage CPU minus emit
stage CPU, in-process verification = final CPU minus verify-stage CPU; worker CPU = the final event's CPU (the worker's
whole process). The returned artifact is then replayed in a separate process (v11 / verify_model) and its CPU measured.
Fit: worker CPU + independent checker CPU <= 10 s. Lower count = pairs certified now that fit; upper count = lower +
pairs not certified now whose AG1 worker CPU plus the checker CPU measured here (or, if missing, 0) would fit.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_d17_02_budget SCRATCH WORK
Written by Opus (Claude Opus 5.5) for todo.md task D17-02.
"""
import hashlib
import json
import os
from pathlib import Path
import resource
import subprocess
import sys

OUT = Path('experiments/results/d17-02-budget')
ARMS = {'v7k23': 'experiments.claude_x257_cdcl_first', 'v7k23t': 'experiments.claude_x251_php_table', 'v7k25': 'experiments.claude_af12_v7k25'}


def worker(mod, src, certs, tag):
    for q in Path(certs).glob(f'{tag}.*'):
        q.unlink()
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', mod, 'one', str(src), 'None', str(certs), tag], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    return ev, fin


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
    import experiments.claude_x207_replay_v8 as R
    r0 = resource.getrusage(resource.RUSAGE_CHILDREN)
    out = R.replay(certs, tag, verifier='verifier/verify_certificate_v11.py')
    r1 = resource.getrusage(resource.RUSAGE_CHILDREN)
    return out, round(r1.ru_utime - r0.ru_utime + r1.ru_stime - r0.ru_stime, 3)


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
            ev, fin = worker(ARMS[a], src, certs, tag)
            row = dict(id=r['id'], name=r['name'], arm=a, load=load, ag1_route=v['route'], ag1_cpu=v['cpu'],
                       result=fin['final'] if fin else 'timeout', **stages(ev, fin))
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
             load=os.getloadavg())
    (OUT / 'runs.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'summary.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    sys.path.insert(0, 'verifier')
    main(sys.argv[1], sys.argv[2])
