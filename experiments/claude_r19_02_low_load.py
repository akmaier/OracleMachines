"""R19-02: AG1's v7k23-only decisions 02401 (sat_400_2_1, hall_csp) and 02870 (wphp_order_4_64, family_shape) at low
load -- D17-01 found 0 / 4 at load 22-29.
D17-01's protocol unchanged (experiments.claude_d17_01_ag1_repeats.main: original bytes from the December 17 evidence
archive with sha256 checks, arms v7k23 / v7k25, four pairs AB BA AB BA, AE6.call with the 10 s CPU clock, v11 /
verify_model replay with checker CPU, load before / after every call), restricted to the two sources, results under
experiments/results/r19-02-low-load. Load gate added before every call: wait (polling every 15 s, at most 600 s) until
the 1-minute load average is <= 8; the call then runs whatever the load, and the load is recorded as before.
Classification per source and arm: stable (decided in 4 / 4 calls), load-dependent (some), not reproduced (none), with
the per-call loads.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_r19_02_low_load WORK
Written by Opus (Claude Opus 5.5) for todo.md task R19-02.
"""
import json
import os
from pathlib import Path
import sys
import time


def main(work):
    sys.path.insert(0, 'verifier')
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_d17_01_ag1_repeats as D
    D.OUT = Path('experiments/results/r19-02-low-load')
    D.IDS = ('02401', '02870')
    orig = AE6.call
    waits = []

    def gated(*a, **k):
        t = time.time()
        while os.getloadavg()[0] > 8 and time.time() - t < 600:
            time.sleep(15)
        waits.append(round(time.time() - t))
        return orig(*a, **k)
    AE6.call = gated
    D.main(work)
    s = json.loads((D.OUT / 'summary.json').read_text())
    rows = [json.loads(l) for l in open(D.OUT / 'runs.jsonl')]
    for sid, v in s['summary'].items():
        v['classification'] = {a: ('stable' if all(x) else 'not reproduced' if not any(x) else 'load-dependent') for a, x in v['decided'].items()}
        v['loads_v7k23'] = [r['load'][0] for r in rows if r['id'] == sid and r['arm'] == 'v7k23']
    s['gate_waits_s'] = waits
    (D.OUT / 'summary.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
