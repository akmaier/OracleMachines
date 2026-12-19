"""U19-08: which of T19-16's v7k31 gains (6 s CDCL-first slices) are due only to the 6 s slice, i.e. absent from v7k27
(AT6, 4 s slices) at the same load? PROTOCOL FROZEN HERE BEFORE ANY RUN.
Sources: T19-16's 9 stable gains and 1 unstable source (AR6's WORK/src bytes). Arms v7k31
(experiments.claude_t19_16_v7k31) and v7k27 (experiments.claude_at6_v7k27); three calls per arm and source, order
alternating within each pair, v11 replay; per-call load recorded. Attribution per source: 'slice' if v7k31 decides in
at least 2 / 3 and v7k27 in at most 1 / 3; 'v7k27' if both decide in at least 2 / 3 (the gain was v7k27's own);
otherwise 'load-dependent'.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_u19_08_slice_attribution SRC_DIR WORK
Written by Opus (Claude Opus 5.5) for todo.md task U19-08.
"""
import json
import os
from pathlib import Path
import sys

OUT = Path('experiments/results/u19-08-slice-attribution')
ARMS = {'v7k31': 'experiments.claude_t19_16_v7k31', 'v7k27': 'experiments.claude_at6_v7k27'}


def main(src, work):
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_x207_replay_v8 as R
    work = Path(work)
    certs = work / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    t16 = json.loads(Path('experiments/results/t19-16-v7k31/run.json').read_text())
    ids = t16['stable_gains'] + t16['unstable']
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    rows = []
    for k, sid in enumerate(ids):
        fam, nm = sid.split(':')
        p = Path(src) / f'{nm}.cnf'
        calls = {a: [] for a in ARMS}
        for j in range(3):
            for a in (('v7k31', 'v7k27') if (k + j) % 2 == 0 else ('v7k27', 'v7k31')):
                tag = f'{nm}_{j}__{a}'
                load = round(os.getloadavg()[0], 2)
                r = AE6.call(ARMS[a], p, certs, tag)
                r.pop('pre_cpu', None)
                if r['result'] == 'certified':
                    r['replay'] = R.replay(certs, tag, verifier='verifier/verify_certificate_v11.py')
                calls[a].append(dict(load=load, **r))
        n = {a: sum(ok(r) for r in calls[a]) for a in ARMS}
        attr = 'slice' if n['v7k31'] >= 2 and n['v7k27'] <= 1 else 'v7k27' if n['v7k31'] >= 2 and n['v7k27'] >= 2 else 'load-dependent'
        rows.append(dict(id=sid, decided=n, attribution=attr, calls=calls))
        print(json.dumps(dict(id=sid, decided=n, attribution=attr, routes={a: [c['route'] for c in calls[a]] for a in ARMS},
                              cpu={a: [c['cpu'] for c in calls[a]] for a in ARMS})), flush=True)
    s = dict(sources=len(rows), attribution={x: [r['id'] for r in rows if r['attribution'] == x] for x in ('slice', 'v7k27', 'load-dependent')},
             load_end=os.getloadavg())
    (OUT / 'run.json').write_text(json.dumps(dict(s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    sys.path.insert(0, 'verifier')
    main(sys.argv[1], sys.argv[2])
