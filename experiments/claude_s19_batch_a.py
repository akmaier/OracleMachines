"""S19 batch A.
  S19-09  R19-08's two Skyscraper n = 9 SAT sources under v7k26 and v7k23, three rotated pairs each (AE6.call, v11
          replay, load recorded).
  S19-06  the Latin route's own first miss on Futoshiki SAT members n = 13, 14, 15, 16 (AR4's generator, seeds
          'ar4:<n>:<k>', k = 0, 1, blinded 'as2:<n>:<k>'), 10 s slice; nodes, CPU, checked models.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_s19_batch_a SCRATCH WORK
Written by Opus (Claude Opus 5.5) for todo.md tasks S19-09, S19-06.
"""
import json
import os
from pathlib import Path
import random
import sys
import time

OUT = Path('experiments/results/s19-batch-a')


def main(scratch, work):
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_x207_replay_v8 as R
    scratch, work = Path(scratch), Path(work)
    certs = work / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    res = {}
    man = json.loads(Path('experiments/results/r19-08-skyscrapers9/manifest.json').read_text())
    out = []
    mods = {'v7k26': 'experiments.claude_as6_v7k26', 'v7k23': 'experiments.claude_x257_cdcl_first'}
    for m in man:
        if not m['truth']:
            continue
        p = scratch / 'r1908' / 'src' / f"{m['name']}.cnf"
        for j, order in enumerate((('v7k26', 'v7k23'), ('v7k23', 'v7k26'), ('v7k26', 'v7k23'))):
            for a in order:
                load = round(os.getloadavg()[0], 2)
                r = AE6.call(mods[a], p, certs, f"{m['name']}_{j}_{a}")
                r.pop('pre_cpu', None)
                if r['result'] == 'certified':
                    r['replay'] = R.replay(certs, f"{m['name']}_{j}_{a}", verifier='verifier/verify_certificate_v11.py')
                out.append(dict(source=m['name'], k=m['k'], pair=j, arm=a, load=load, **r))
                print(json.dumps(out[-1]), flush=True)
    res['S19-09'] = out
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_aq4_skyscrapers as AQ4
    import experiments.claude_ar4_futoshiki as AR4
    import experiments.claude_as2_latin_route as AS2
    import experiments.claude_v93_cdcl_slice as V93
    out = []
    for n in (13, 14, 15, 16):
        for k in (0, 1):
            rng = random.Random(f'ar4:{n}:{k}')
            g = AQ4.latin(n, rng)
            b = AC17.blind(AR4.encode(n, AR4.clues_of(n, g, rng)), f'as2:{n}:{k}')
            t = time.process_time()
            try:
                r = V93.run_slice(lambda: AS2.route(b), 10.0)
            except V93.Slice:
                r = None
            r = r or ('timeout', None)
            out.append(dict(n=n, k=k, clauses=len(b), result=r[0], nodes=r[1].get('nodes') if isinstance(r[1], dict) else None, cpu=round(time.process_time() - t, 2)))
            print(json.dumps(out[-1]), flush=True)
    res['S19-06'] = out
    (OUT / 'run.json').write_text(json.dumps(res, indent=1))


if __name__ == '__main__':
    sys.path.insert(0, 'verifier')
    main(sys.argv[1], sys.argv[2])
