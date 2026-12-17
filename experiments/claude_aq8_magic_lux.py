"""AQ8: AP3's magic route with Conway's LUX construction (orders n = 2 mod 4) on AN11's encoding at order 6 -- decoded and
solved from blinded clauses (seed 'aq8:blind:' + canonical hash) within 10 s, model checked on every clause; the frozen
union (v7k23, one 10 s clock, v11 replay) on the same bytes for comparison.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_aq8_magic_lux WORK
Written by Opus (Claude Opus 5.5) for todo.md task AQ8.
"""
import hashlib
import json
import os
from pathlib import Path
import time

OUT = Path('experiments/results/aq8-magic-lux')


def main(work):
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_an11_magic as AN11
    import experiments.claude_ap3_magic_route as AP3
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x207_replay_v8 as R
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(work)
    (d / 'src').mkdir(parents=True, exist_ok=True)
    (d / 'certs').mkdir(parents=True, exist_ok=True)
    cnf = AN11.magic(6)
    ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
    b = AC17.blind(cnf, f'aq8:blind:{ch}')
    raw = AC17.dimacs(b)
    name = hashlib.sha256(raw).hexdigest()[:16]
    (d / 'src' / f'{name}.cnf').write_bytes(raw)
    t = time.process_time()
    try:
        r = V93.run_slice(lambda: AP3.route(b), 10.0)
    except V93.Slice:
        r = None
    r = r or ('timeout', None)
    route = dict(result=r[0], info=str(r[1]), cpu=round(time.process_time() - t, 2))
    u = AE6.call('experiments.claude_x257_cdcl_first', d / 'src' / f'{name}.cnf', d / 'certs', name)
    u.pop('pre_cpu', None)
    if u['result'] == 'certified':
        u['replay'] = R.replay(d / 'certs', name, verifier='verifier/verify_certificate_v11.py')
    out = dict(order=6, source=name, clauses=len(cnf), route=route, union=u, square=AP3.lux(6), load=os.getloadavg())
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main(os.sys.argv[1])
