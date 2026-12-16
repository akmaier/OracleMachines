"""AF3: AD5's two undecided shaped-Hall SAT sources (W6 02401 sat_400_2_1, 02403 sat_400_4_0) under X241's Hall CSP with
and without AC6's kept partial matching, 10 seeds each, one 10 s CPU cap per run (AC6.one unchanged: X151 recognition,
solve_pm, models checked by verify_model). Reported: seeds solved per source and arm, CPU of each, failure records.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_af3_hall_seeds W6DIR WORK
Written by Opus (Claude Opus 5.5) for todo.md task AF3.
"""
import hashlib
import json
from multiprocessing import Pool
import os
from pathlib import Path
import sys

OUT = Path('experiments/results/af3-hall-seeds')
SOURCES = {'02401': 'sat_400_2_1', '02403': 'sat_400_4_0'}


def main(w6, work):
    import experiments.claude_ac6_partial_matching as AC6
    OUT.mkdir(parents=True, exist_ok=True)
    Path(work).mkdir(parents=True, exist_ok=True)
    meta = {s['id']: s for s in json.loads((Path(w6) / 'sources.json').read_text())}
    hashes = {}
    cfgs = []
    for sid, name in SOURCES.items():
        p = Path(w6) / 'src' / f'{sid}.cnf'
        assert meta[sid]['truth'] is True
        hashes[sid] = hashlib.sha256(p.read_bytes()).hexdigest()
        cfgs += [(f'w6:{sid}', str(p), '', s, arm, work, True) for s in range(10) for arm in ('wdeg', 'pm')]
    load0 = os.getloadavg()
    with Pool(3, maxtasksperchild=1) as pool:
        rows = sorted(pool.imap_unordered(AC6.one, cfgs), key=lambda r: (r['id'], r['arm'], r['seed']))
    s = dict(sources={sid: dict(name=SOURCES[sid], sha256=hashes[sid]) for sid in SOURCES}, load=[load0, os.getloadavg()], per={})
    for sid in SOURCES:
        for arm in ('wdeg', 'pm'):
            rs = [r for r in rows if r['id'] == f'w6:{sid}' and r['arm'] == arm]
            s['per'][f'{sid}:{arm}'] = dict(recognized=all(r['recognized'] for r in rs), solved=sum(r.get('result') == 'model' for r in rs),
                                            cpu_solved=sorted(r['cpu'] for r in rs if r.get('result') == 'model'),
                                            other=sorted({str(r.get('result')) for r in rs} - {'model'}))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:3])
