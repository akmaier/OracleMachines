"""Z20-23: one quiet-window batch for the low-load rows W20-11, W20-15, W20-16, Y20-16 and W20-21. FROZEN HERE BEFORE
THE RUN. Every call runs alone (no thread pool), with the 1-minute load recorded before it; a call started at load > 8
is flagged. Checker CPU is D21-03's replay_isolated (os.wait4, per child), never the K20-22 timer. Workers via
AE6.call (10 s clock, worker CPU = the worker's own process_time).
  w2011  W20-11: Langford n = 34 UNSAT (V20-20's source b1be92a4..., sha256 from its manifest), v7k23
         (claude_x257_cdcl_first), 3 calls; route, worker CPU, v11 check.
  w2015  W20-15: S19-02's 6 over-budget pairs (02298 v7k25, 02582 v7k25, 02798 v7k23 / v7k23t, 02870 v7k23 / v7k23t),
         S19-02's arm modules (D17-02's ARMS), W6 source; one call each; checker v11, and v4_fast as well for
         oracle-cert-4 (capacity) certificates (no hinted producer exists for these kinds: 'hinted where available' =
         none); fit = worker + fastest accepting checker <= 10 s.
  w2016  W20-16: R19-08's four n = 9 Skyscraper members (sha256 from its manifest), v7k23, 3 calls each (order
         rotated as K20-21); v11 / verify_model check; stable = 3 / 3, margin = worker CPU > 9 s on any success.
  y2016  Y20-16: W6 02401 with W20-10's fixed-seed portfolio (its 'one' worker), 5 calls; models by verify_model.
  w2021  W20-21: verifier v20 (unchanged) on U19-05's Golomb m = 11 tree in V20-02's oracle-cert-20 form (SCRATCH/v2002;
         corrected after the freeze -- the frozen path was u1905's oracle-cert-18 file), once, under
         /usr/bin/time -l: verdict, user / sys / wall, max RSS.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_z20_23_quiet_batch SCRATCH WORK [stages]
Written by Opus (Claude Opus 5.5) for todo.md task Z20-23.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

OUT = Path('experiments/results/z20-23-quiet-batch')
ARMS = {'v7k23': 'experiments.claude_x257_cdcl_first', 'v7k23t': 'experiments.claude_x251_php_table', 'v7k25': 'experiments.claude_af12_v7k25'}
OVER = [('02298', 'v7k25'), ('02582', 'v7k25'), ('02798', 'v7k23'), ('02798', 'v7k23t'), ('02870', 'v7k23'), ('02870', 'v7k23t')]


def load():
    return round(os.getloadavg()[0], 2)


def run_call(mod, src, d, tag):
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_d21_03_child_cpu as D03
    l0 = load()
    r = AE6.call(mod, src, d, tag)
    r.pop('pre_cpu', None)
    r['load'] = l0
    r['load_over_8'] = l0 > 8
    if r['result'] == 'certified':
        r['replay'], r['checker_cpu'], r['checker_out'] = D03.replay_isolated(d, tag)
        c = d / f'{tag}.cert.json'
        if c.exists():
            cert = json.loads(c.read_text())
            r['cert_format'], r['cert_kind'] = cert.get('format'), cert.get('kind')
            if cert.get('format') == 'oracle-cert-4':
                v, cpu, out = D03.replay_isolated(d, tag, verifier='verifier/verify_certificate_v4_fast.py')
                r['v4_fast'] = dict(replay=v, checker_cpu=cpu, out=out)
        ok = [r['checker_cpu']] if r['replay'].endswith('ok') else []
        if r.get('v4_fast', {}).get('replay', '').endswith('ok'):
            ok.append(r['v4_fast']['checker_cpu'])
        r['total_fastest'] = round(r['cpu'] + min(ok), 3) if ok else None
        r['fits_10s'] = r['total_fastest'] is not None and r['total_fastest'] <= 10.0
    print(json.dumps(dict(tag=tag, **r)), flush=True)
    return r


def main(scratch, work, *stages):
    sys.path.insert(0, 'verifier')
    S, work = Path(scratch), Path(work)
    stages = stages or ('w2011', 'w2015', 'w2016', 'y2016', 'w2021')
    OUT.mkdir(parents=True, exist_ok=True)
    res = json.loads((OUT / 'run.json').read_text()) if (OUT / 'run.json').exists() else {}
    res.setdefault('cpus', os.cpu_count())

    def save():
        (OUT / 'run.json').write_text(json.dumps(res, indent=1) + '\n')

    if 'w2011' in stages:
        d = work / 'w2011'
        d.mkdir(parents=True, exist_ok=True)
        m = next(x for x in json.loads(Path('experiments/results/v20-20-langford/manifest.json').read_text()) if x['n'] == 34)
        src = S / 'v2020' / 'src' / f"{m['name']}.cnf"
        assert hashlib.sha256(src.read_bytes()).hexdigest() == m['sha256']
        res['w2011'] = dict(source=m['name'], n=34, truth=m['truth'], calls=[run_call(ARMS['v7k23'], src, d, f'n34_{j}') for j in range(3)])
        save()
    if 'w2015' in stages:
        d = work / 'w2015'
        d.mkdir(parents=True, exist_ok=True)
        rows = []
        for i, a in OVER:
            r = run_call(ARMS[a], S / 'w6' / 'src' / f'{i}.cnf', d, f'{i}__{a}')
            rows.append(dict(id=i, arm=a, **r))
        res['w2015'] = dict(pairs=rows, fit=sum(bool(r.get('fits_10s')) for r in rows))
        save()
    if 'w2016' in stages:
        d = work / 'w2016'
        d.mkdir(parents=True, exist_ok=True)
        man = json.loads(Path('experiments/results/r19-08-skyscrapers9/manifest.json').read_text())
        rows = []
        for j in range(3):
            for m in (man[j % len(man):] + man[:j % len(man)]):
                src = S / 'r1908' / 'src' / f"{m['name']}.cnf"
                assert hashlib.sha256(src.read_bytes()).hexdigest() == m['sha256'], m['name']
                r = run_call(ARMS['v7k23'], src, d, f"{m['name']}_{j}")
                rows.append(dict(name=m['name'], kind=m.get('kind'), truth=m.get('truth'), run=j, **r))
        per = {}
        for m in man:
            rs = [r for r in rows if r['name'] == m['name']]
            ok = [r for r in rs if r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok') and r.get('answer') is m.get('truth')]
            per[m['name']] = dict(decided=len(ok), stable=len(ok) == 3, margin=any(r['cpu'] > 9.0 for r in ok), max_cpu=max((r['cpu'] for r in ok), default=None))
        res['w2016'] = dict(rows=rows, per_member=per)
        save()
    if 'y2016' in stages:
        d = work / 'y2016'
        d.mkdir(parents=True, exist_ok=True)
        rows = [run_call('experiments.claude_w20_10_hallcsp_rng', S / 'w6' / 'src' / '02401.cnf', d, f'y{j}') for j in range(5)]
        res['y2016'] = dict(rows=rows, decided=sum(r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok') for r in rows))
        save()
    if 'w2021' in stages:
        if 'w2021' in res and 'oracle-cert-18' not in str(res.get('w2021_note', '')) and res['w2021'].get('returncode') not in (0, None):
            res['w2021_aborted_wrong_certificate'] = dict(res.pop('w2021'), note='first run pointed at u1905/golomb11.cert.json (oracle-cert-18, '
                                                          'monolithic; v20 hands it to the in-memory v18 path) and was stopped at 11.6 GB RSS; '
                                                          'corrected after the freeze to V20-02\'s oracle-cert-20 copy in v2002')
        l0 = load()
        t = time.time()
        pr = subprocess.run(['/usr/bin/time', '-l', sys.executable, 'verifier/verify_certificate_v20.py', str(S / 'v2002' / 'golomb11.cert.json')],   # path corrected after the freeze (was u1905's oracle-cert-18 file)
                            capture_output=True, text=True)
        wall = round(time.time() - t, 1)
        e = pr.stderr
        num = lambda pat: (lambda m: float(m.group(1).replace(',', '.')) if m else None)(re.search(pat, e))   # macOS time -l prints locale decimals (fixed after the freeze)
        res['w2021'] = dict(load_start=l0, load_end=load(), returncode=pr.returncode, verdict=(pr.stdout.strip().splitlines() or [''])[-1][:300],
                            user=num(r'([\d.,]+)\s+user'), sys=num(r'([\d.,]+)\s+sys'), wall_time=num(r'([\d.,]+)\s+real'), wall_measured=wall,
                            max_rss_mb=round(num(r'(\d+)\s+maximum resident set size') / 2 ** 20) if num(r'(\d+)\s+maximum resident set size') else None)
        print(json.dumps(res['w2021']), flush=True)
        save()


if __name__ == '__main__':
    main(*sys.argv[1:])
