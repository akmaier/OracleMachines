"""Y20-08: how many repairs does W20-04 / W20-05's driver need on the other z3-UNSAT sources of S19-13's C7 sample, and
is the result always v21-checked?
Sources: the 76 'UNSAT (z3, unchecked)' rows of experiments/results/s19-13-c7-z3/run.json, minus 03161 (repaired in
W20-05) and 03117 (W20-04, still running) -- 74 sources. W20-04's main() unchanged (z3 + DRAT log, iso() mapping to
the deduplicated source, v21 check_drup with the repair hook, tail closure, a fresh v21 check of the repaired
certificate), with its OUT redirected to experiments/results/y20-08-z3-repairs. Summary: mapped / repaired / v21-accepted
counts and the distribution of repairs per source.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_y20_08_z3_repairs W6DIR WORK
Written by Opus (Claude Opus 5.5) for todo.md task Y20-08.
"""
from collections import Counter
import json
from pathlib import Path
import sys


def main(w6, work):
    import experiments.claude_w20_04_z3_repair as W04
    W04.OUT = Path('experiments/results/y20-08-z3-repairs')
    ids = [r['id'].split(':')[1] for r in json.loads(Path('experiments/results/s19-13-c7-z3/run.json').read_text())['rows']
           if r['result'].startswith('UNSAT')]
    ids = [i for i in ids if i not in ('03161', '03117')]
    W04.main(w6, work, *ids)
    res = json.loads((W04.OUT / 'run.json').read_text())
    s = dict(sources=len(ids), z3_unsat=sum(1 for r in res.values() if r.get('z3') == 'unsat'), mapped=sum(1 for r in res.values() if r.get('iso')),
             drive_ok=sum(1 for r in res.values() if r.get('drive_ok')), v21_accepted=sum(1 for r in res.values() if (r.get('v21') or {}).get('verified')),
             repairs=dict(Counter(r.get('repairs') for r in res.values() if r.get('drive_ok'))),
             not_mapped=[k for k, r in res.items() if r.get('z3') == 'unsat' and not r.get('iso')],
             failed=[k for k, r in res.items() if r.get('iso') and not (r.get('v21') or {}).get('verified')])
    (W04.OUT / 'summary.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    sys.path.insert(0, 'verifier')
    main(sys.argv[1], sys.argv[2])
