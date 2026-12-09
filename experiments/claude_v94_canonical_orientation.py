"""V94 (part 1): orient only non-canonical inputs.

V77's structural orientation recovered 44 of the 113 decisions lost under
random signed renaming, but cost 34 decisions on unrenamed inputs (the
orientation pass and a second capacity attempt inside the 10 s budget). An
input is *canonical* if every pigeon candidate (a clause of length >= 2 whose
literals are each the only occurrence of their sign) is already all-positive;
canonical inputs go straight to V67's dispatch, others to V77's oriented
route. Inputs: V62's and V72's frozen panels, original and renamed with
V88's seeds (keys 'v62:' / 'v72:' + name). Comparators: V67 (original and
renamed), V77's oriented route.

Run from the repository root: python3 -m experiments.claude_v94_canonical_orientation
Written by Opus (Claude Opus 5.5) for todo.md task V94.
"""
from collections import Counter
import json
from pathlib import Path

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v67_ordered_certified as V67
import experiments.claude_v72_heldout_encodings as V72
import experiments.claude_v77_orientation as V77
import experiments.claude_v88_signed_dispatch as V88
import experiments.claude_v89_fast_cdcl as V89

OUT = Path('experiments/results/claude-v94-canonical-orientation')


def canonical(cnf):
    """Part 2: canonical iff V77's length-ordered pigeon-candidate step (no votes) flips nothing. Part 1 required every pigeon
    candidate to be all-positive, which Sinz's first-column clauses (-x v s) violate (run_part1.json)."""
    return not V77.orientation(cnf, False, False)       # step 1 only: do the pigeon candidates need a flip?


def route(raw, work):
    cnf = [tuple(c) for c in raw]
    if canonical(cnf):
        work['v94_canonical'] += 1
        return V67.route(cnf, work)
    return V77.oriented_route(cnf, work)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    items = [('v62', f'{f}_{k}_{n}', raw, t) for f, k, n, raw, t in V62.instances()]
    items += [('v72', f'{f}_{k}_{n}', raw, t) for f, k, n, raw, t in V72.instances()]
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for grp, name, raw, truth in items:
            orig = [tuple(c) for c in raw]
            ren = V88.rename(orig, f'94:{grp}:{name}')
            row = dict(group=grp, name=name, truth=truth, canonical_orig=canonical(orig), canonical_ren=canonical(ren))
            for tag, inp, r in (('v67_orig', orig, V67.route), ('v94_orig', orig, route),
                                ('v67_ren', ren, V67.route), ('v94_ren', ren, route)):
                t = V89.safe_trial(inp, truth, r)
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = {g: {k: sum(r[k] for r in rows if r['group'] == g) for k in ('v67_orig', 'v94_orig', 'v67_ren', 'v94_ren')}
         | dict(n=sum(r['group'] == g for r in rows)) for g in ('v62', 'v72')}
    s['canonical'] = dict(orig=sum(r['canonical_orig'] for r in rows), renamed=sum(r['canonical_ren'] for r in rows), n=len(rows))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
