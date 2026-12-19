"""U19-12: T19-17's 11 C6 sources that the union misses and z3 leaves unknown at 120 s, V89 in a 3,600 s slice each
(three at a time, separate processes; T19-13's child code: SAT models checked on every clause, UNSAT proofs by
verify_rup_array).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_u19_12_c6_long SCRATCH
Written by Opus (Claude Opus 5.5) for todo.md task U19-12.
"""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys

OUT = Path('experiments/results/u19-12-c6-long')


def main(scratch):
    import experiments.claude_t19_13_long as T13
    OUT.mkdir(parents=True, exist_ok=True)
    rows = json.loads(Path('experiments/results/t19-17-c6/run.json').read_text())['rows']
    sel = [r for r in rows if r.get('offline', {}).get('result') == 'unknown (120 s)']
    items = [(r['id'], r['offline']['result'], str(Path(scratch) / 'w6' / 'src' / f"{r['id'].split(':')[1]}.cnf")) for r in sel]
    with ThreadPoolExecutor(3) as ex:
        out = list(ex.map(T13.one, items))
    for r in out:
        r['t19_17'] = r.pop('s19_13')
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
