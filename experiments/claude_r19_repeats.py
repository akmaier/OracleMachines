"""R19-05 / R19-06 / R19-07: repeated calls with load recorded.
  R19-05  AN11 order 4 (d304bd01..., AR6's source bytes): three rotated pairs v7k24 / v7k23.
  R19-06  AS8's n = 8 SAT members (971c870f... and d66aecf9..., k = 0 / 1 true clues): four v7k23 calls each.
  R19-07  AK12 C15 (51d837a0...): four rotated pairs v7k27 / v7k23 (D17-01's AB, BA, AB, BA).
Each call is AE6.call (10 s worker clock); certified artifacts replayed by v11 / verify_model; load before each call.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_r19_repeats SCRATCH WORK
Written by Opus (Claude Opus 5.5) for todo.md tasks R19-05, R19-06, R19-07.
"""
import json
import os
from pathlib import Path
import sys

OUT = Path('experiments/results/r19-repeats')
MOD = {'v7k23': 'experiments.claude_x257_cdcl_first', 'v7k24': 'experiments.claude_ar6_v7k24', 'v7k27': 'experiments.claude_at6_v7k27'}


def call(src, arm, certs, tag):
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_x207_replay_v8 as R
    load = round(os.getloadavg()[0], 2)
    r = AE6.call(MOD[arm], src, certs, tag)
    r.pop('pre_cpu', None)
    if r['result'] == 'certified':
        r['replay'] = R.replay(certs, tag, verifier='verifier/verify_certificate_v11.py')
    return dict(arm=arm, load=load, **r)


def main(scratch, work):
    scratch, work = Path(scratch), Path(work)
    certs = work / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    res = {}
    src = scratch / 'ar6' / 'src' / 'd304bd01c7ab5982.cnf'
    res['R19-05'] = [call(src, a, certs, f'd304_{j}_{a}') for j, order in enumerate((('v7k24', 'v7k23'), ('v7k23', 'v7k24'), ('v7k24', 'v7k23'))) for a in order]
    man = {m['name']: m for m in json.loads(Path('experiments/results/as8-skyscrapers-large/manifest.json').read_text())}
    sat8 = sorted(n for n, m in man.items() if m['n'] == 8 and m['truth'])
    res['R19-06'] = [dict(name=n, **call(scratch / 'as8' / 'src' / f'{n}.cnf', 'v7k23', certs, f'{n}_{j}')) for n in sat8 for j in range(4)]
    src = scratch / 'ar6' / 'src' / '51d837a0d99aa649.cnf'
    res['R19-07'] = [call(src, a, certs, f'51d8_{j}_{a}') for j, order in enumerate((('v7k27', 'v7k23'), ('v7k23', 'v7k27')) * 2) for a in order]
    (OUT / 'run.json').write_text(json.dumps(res, indent=1))
    for k, v in res.items():
        print(k, [(x.get('name', '')[:8], x['arm'], x['result'], x['route'], x['cpu'], x.get('replay'), x['load']) for x in v])


if __name__ == '__main__':
    sys.path.insert(0, 'verifier')
    main(sys.argv[1], sys.argv[2])
