"""S19-02 and T19-24: December 19 load-dependent findings rerun on a quieter host (load fell to ~6-7 on December 20,
02:20). Stages run one after another, each behind a load gate (wait, 15 s polls, at most 1,200 s, until the 1-minute
load is <= 8; the stage then runs whatever the load); load recorded at every call by the frozen modules themselves.
  d1702   S19-02: D17-02's protocol unchanged (experiments.claude_d17_02_budget.main: AG1's 15 accepted sources, 38
          source-arm pairs, worker CPU by stage + independent checker CPU, fit = total <= 10 s), output redirected to
          experiments/results/s19-02-quiet/
  s1901   T19-24 (S19-01): the two capacity certificates of the d1702 rerun (02582 v7k23t, 02830 v7k23), if certified,
          checked by v11 and by AJ9's verify_certificate_v4_fast (separate processes, child CPU); totals with the
          rerun's worker CPU
  s1907   T19-24 (S19-07): S19-07's protocol unchanged (five wphp SAT sources x v7k23 / v7k23t / v7k25 / v7k27),
          output redirected to experiments/results/t19-24-quiet/s19-07/
  r1908   T19-24 (R19-08): R19-08's evaluate unchanged (Skyscraper n = 9, four members, frozen union, v11 replay),
          output redirected to experiments/results/t19-24-quiet/r19-08/
Changes against the December 19 results are listed in the doc.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_t19_24_quiet_reruns SCRATCH WORK [stage ...]   (default: all four in order)
Written by Opus (Claude Opus 5.5) for todo.md tasks S19-02 and T19-24.
"""
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import time

OUT = Path('experiments/results/t19-24-quiet')


def gate():
    t = time.time()
    while os.getloadavg()[0] > 8 and time.time() - t < 1200:
        time.sleep(15)
    return dict(wait=round(time.time() - t), load=os.getloadavg())


def child_cpu(cmd):
    r0 = resource.getrusage(resource.RUSAGE_CHILDREN)
    r = subprocess.run(cmd, capture_output=True, text=True)
    r1 = resource.getrusage(resource.RUSAGE_CHILDREN)
    return r.returncode, r.stdout.strip()[-120:], round(r1.ru_utime - r0.ru_utime + r1.ru_stime - r0.ru_stime, 3)


def main(scratch, work, *stages):
    sys.path.insert(0, 'verifier')
    stages = stages or ('d1702', 's1901', 's1907', 'r1908')
    scratch, work = Path(scratch), Path(work)
    OUT.mkdir(parents=True, exist_ok=True)
    log = json.loads((OUT / 'stages.json').read_text()) if (OUT / 'stages.json').exists() else {}
    for st in stages:
        g = gate()
        t = time.time()
        if st == 'd1702':
            import experiments.claude_d17_02_budget as D
            D.OUT = Path('experiments/results/s19-02-quiet')
            D.main(scratch, work / 'd1702')
        elif st == 's1901':
            rows = {(r['id'], r['arm']): r for r in map(json.loads, open('experiments/results/s19-02-quiet/runs.jsonl'))}
            res = {}
            for sid, arm in (('02582', 'v7k23t'), ('02830', 'v7k23')):
                r = rows.get((sid, arm))
                cert = work / 'd1702' / 'certs' / f'{sid}__{arm}.cert.json'
                if not r or r['result'] != 'certified' or not cert.exists():
                    res[sid] = dict(result=r and r['result'])
                    continue
                a = child_cpu([sys.executable, 'verifier/verify_certificate_v11.py', str(cert)])
                b = child_cpu([sys.executable, 'verifier/verify_certificate_v4_fast.py', str(cert)])
                res[sid] = dict(arm=arm, route=r.get('route'), worker_cpu=r['worker_cpu'], load=r['load'], v11=a, v4_fast=b,
                                total_v11=round(r['worker_cpu'] + a[2], 3), total_v4_fast=round(r['worker_cpu'] + b[2], 3))
            (OUT / 's19-01.json').write_text(json.dumps(res, indent=1))
            print(json.dumps(res), flush=True)
        elif st == 's1907':
            import experiments.claude_s19_07_wphp_sat as S7
            S7.OUT = OUT / 's19-07'
            S7.main(scratch, work / 's1907')
        elif st == 'r1908':
            import experiments.claude_r19_08_skyscrapers9 as R8
            R8.OUT = OUT / 'r19-08'
            R8.OUT.mkdir(parents=True, exist_ok=True)
            (R8.OUT / 'manifest.json').write_text(Path('experiments/results/r19-08-skyscrapers9/manifest.json').read_text())
            R8.evaluate(str(scratch / 'r1908'))
        log[st] = dict(gate=g, wall=round(time.time() - t, 1), load_end=os.getloadavg())
        (OUT / 'stages.json').write_text(json.dumps(log, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
