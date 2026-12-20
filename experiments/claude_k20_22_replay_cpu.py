"""K20-22: a replay helper that records the independent checker's CPU, and NEW (fresh-run) worker + checker totals for
R19-01's and Y20-18's calls, whose original receipts lack checker CPU (D20-04, D20-15). FROZEN HERE BEFORE THE RUN.
replay(certs, name, verifier): as experiments.claude_x207_replay_v8.replay (certificates by the given verifier, models by
verify_model, each in a separate process) but returns (verdict string, child CPU = user + sys from RUSAGE_CHILDREN around
the checker process) -- the checker's exit code and last output line are kept as well.
Fresh runs (labelled NEW; they do not complete the original receipts):
  r1901  R19-01's protocol on AC17's pebbling source d9748eb3 (the frozen blinded bytes, sha256 checked against AC17's
         manifest): arms v7k23 / v7j / v7k23t, three rounds, order rotated, AE6.call (10 s clock), v11 replay with CPU.
  y2018  Y20-18's 200 C7 sample sources (W6 original bytes), v7k23 via AE6.call, three at a time, v11 replay with CPU.
Reported per call: worker CPU, checker CPU, total, fits 10 s (total <= 10); per run: certified / fitting counts, checker
CPU distribution. Load recorded; no causal reading of load.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_k20_22_replay_cpu SCRATCH WORK [r1901] [y2018]
Written by Opus (Claude Opus 5.5) for todo.md task K20-22.
"""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import resource
import subprocess
import sys

OUT = Path('experiments/results/k20-22-replay-cpu')
R1901 = {'v7k23': 'experiments.claude_x257_cdcl_first', 'v7j': 'experiments.claude_x125_policy_v7i', 'v7k23t': 'experiments.claude_x251_php_table'}


def replay(certs, name, verifier='verifier/verify_certificate_v11.py'):
    certs = Path(certs)
    c, m = certs / f'{name}.cert.json', certs / f'{name}.model.json'
    if c.exists():
        cmd, kind = [sys.executable, verifier, str(c)], 'cert'
    elif m.exists():
        cmd, kind = [sys.executable, '-c', 'import sys; sys.path.insert(0, "verifier"); import verify_model as VM; ok, why = VM.verify(sys.argv[1]); print(why); sys.exit(0 if ok else 1)', str(m)], 'model'
    else:
        return 'missing', None, None
    r0 = resource.getrusage(resource.RUSAGE_CHILDREN)
    pr = subprocess.run(cmd, capture_output=True, text=True)
    r1 = resource.getrusage(resource.RUSAGE_CHILDREN)
    cpu = round(r1.ru_utime - r0.ru_utime + r1.ru_stime - r0.ru_stime, 3)
    return f"{kind}:{'ok' if pr.returncode == 0 else 'FAIL'}", cpu, (pr.stdout.strip().splitlines() or [''])[-1][:120]


def call(mod, src, certs, tag):
    import experiments.claude_ae6_v7k25a as AE6
    load = round(os.getloadavg()[0], 1)
    r = AE6.call(mod, src, certs, tag)
    r.pop('pre_cpu', None)
    r['load'] = load
    if r['result'] == 'certified':
        r['replay'], r['checker_cpu'], r['checker_out'] = replay(certs, tag)
        if r['checker_cpu'] is not None:
            r['total'] = round(r['cpu'] + r['checker_cpu'], 3)
            r['fits_10s'] = r['total'] <= 10.0 and r['replay'].endswith('ok')
    return r


def summary(rows):
    chk = sorted(r['checker_cpu'] for r in rows if r.get('checker_cpu') is not None)
    return dict(calls=len(rows), certified=sum(r['result'] == 'certified' for r in rows), fits_10s=sum(bool(r.get('fits_10s')) for r in rows),
                checker_cpu=dict(min=chk[0], median=chk[len(chk) // 2], max=chk[-1]) if chk else None)


def main(scratch, work, *stages):
    sys.path.insert(0, 'verifier')
    S, work = Path(scratch), Path(work)
    OUT.mkdir(parents=True, exist_ok=True)
    stages = stages or ('r1901', 'y2018')
    res = json.loads((OUT / 'run.json').read_text()) if (OUT / 'run.json').exists() else {}
    if 'r1901' in stages:
        import hashlib
        src = S / 'd17pa' / 'ac17-lineages' / 'src' / 'd9748eb30378b8eb.cnf'
        man = {m['name']: m for m in json.loads(Path('experiments/results/ac17-lineages/manifest.json').read_text())} if Path('experiments/results/ac17-lineages/manifest.json').exists() else {}
        sha = hashlib.sha256(src.read_bytes()).hexdigest()
        certs = work / 'r1901'
        certs.mkdir(parents=True, exist_ok=True)
        rows = []
        order = list(R1901)
        for rnd in range(3):
            for a in order[rnd:] + order[:rnd]:
                r = call(R1901[a], src, certs, f'd9748eb3__{a}__{rnd}')
                rows.append(dict(arm=a, round=rnd, **r))
                print(json.dumps(rows[-1]), flush=True)
        res['r1901'] = dict(source_sha256=sha, manifest_match=(man.get('d9748eb30378b8eb', {}).get('sha256') == sha) if man else None,
                            summary=summary(rows), rows=rows)
        (OUT / 'run.json').write_text(json.dumps(res, indent=1))
    if 'y2018' in stages:
        ids = [r['id'] for r in json.loads(Path('experiments/results/y20-18-c7-union/run.json').read_text())['rows']]
        certs = work / 'y2018'
        certs.mkdir(parents=True, exist_ok=True)

        def one(i):
            r = call('experiments.claude_x257_cdcl_first', S / 'w6' / 'src' / f'{i}.cnf', certs, i)
            row = dict(id=i, **r)
            print(json.dumps(row), flush=True)
            return row
        with ThreadPoolExecutor(3) as ex:
            rows = list(ex.map(one, ids))
        res['y2018'] = dict(summary=summary(rows), rows=rows, load_end=os.getloadavg())
        (OUT / 'run.json').write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v.get('summary') for k, v in res.items()}, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
