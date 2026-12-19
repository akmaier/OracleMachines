"""T19-15 / T19-23.
  T19-15  v7k27 vs v7k23 on AS9's 12 Futoshiki n = 9-11 sources, three rotated pairs each (AE6.call, v11 replay, load).
  T19-23  D17-02's five fitting matching-model sources (02583, 02807, 02871, 02895, 02903) under v7k25, five calls each;
          worker CPU and independent checker CPU (replay subprocess) per call.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_t19_15_23 SCRATCH WORK
Written by Opus (Claude Opus 5.5) for todo.md tasks T19-15, T19-23.
"""
import json
import os
from pathlib import Path
import resource
import sys

OUT = Path('experiments/results/t19-15-23')
MOD = {'v7k27': 'experiments.claude_at6_v7k27', 'v7k23': 'experiments.claude_x257_cdcl_first', 'v7k25': 'experiments.claude_af12_v7k25'}


def call(src, arm, certs, tag):
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_x207_replay_v8 as R
    load = round(os.getloadavg()[0], 2)
    r = AE6.call(MOD[arm], src, certs, tag)
    r.pop('pre_cpu', None)
    if r['result'] == 'certified':
        r0 = resource.getrusage(resource.RUSAGE_CHILDREN)
        r['replay'] = R.replay(certs, tag, verifier='verifier/verify_certificate_v11.py')
        r1 = resource.getrusage(resource.RUSAGE_CHILDREN)
        r['checker_cpu'] = round(r1.ru_utime - r0.ru_utime + r1.ru_stime - r0.ru_stime, 3)
    return dict(arm=arm, load=load, **r)


def main(scratch, work):
    scratch, work = Path(scratch), Path(work)
    certs = work / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    res = {}
    out = []
    for m in json.loads(Path('experiments/results/as9-futoshiki-large/manifest.json').read_text()):
        p = scratch / 'as9' / 'src' / f"{m['name']}.cnf"
        for j, order in enumerate((('v7k27', 'v7k23'), ('v7k23', 'v7k27'), ('v7k27', 'v7k23'))):
            for a in order:
                out.append(dict(n=m['n'], k=m['k'], kind=m['kind'], truth=m['truth'], pair=j, **call(p, a, certs, f"{m['name']}_{j}_{a}")))
                print(json.dumps(out[-1]), flush=True)
    res['T19-15'] = out
    out = []
    for i in ('02583', '02807', '02871', '02895', '02903'):
        for j in range(5):
            out.append(dict(id=i, run=j, **call(scratch / 'w6' / 'src' / f'{i}.cnf', 'v7k25', certs, f'{i}_{j}')))
            print(json.dumps(out[-1]), flush=True)
    res['T19-23'] = out
    (OUT / 'run.json').write_text(json.dumps(res, indent=1))


if __name__ == '__main__':
    sys.path.insert(0, 'verifier')
    main(sys.argv[1], sys.argv[2])
