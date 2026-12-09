"""W15: negative control for V94's canonical test.

V94's premise: an input is canonical (needs no orientation) iff V77's
pigeon-candidate step flips nothing. A candidate is a clause of length >= 2
whose every literal is the only occurrence of its sign while its negation
occurs. Constructions on V62 / V72 weak PHP (k = 2, 3; n = 8, 16; UNSAT and
SAT; truth by construction, unchanged by every construction):
  original      as generated
  pigeon_neg    every pigeon variable x(i, j) replaced by -x(i, j) in every
                clause (a consistent signed renaming of the pigeon variables
                only): orientation IS needed
  decoy         original + 4 satisfiable decoy pairs over fresh variables,
                (-a v b), (a v -b): each literal occurs once with its
                negation elsewhere, so both clauses are candidates; the
                first-sorted one orients a or b negatively -- orientation is
                NOT needed
Arms (10 CPU s, trial()): V67's dispatch, V94's route. Reported: the
canonical verdict, flips by V77's step 1, decided per arm; and for each
construction, which candidate clauses caused flips (pigeon clauses,
auxiliary-only clauses, mixed).

Run from the repository root: python3 -m experiments.claude_w15_canonical_control
Written by Opus (Claude Opus 5.5) for todo.md task W15.
"""
from collections import Counter
import json
from pathlib import Path

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v67_ordered_certified as V67
import experiments.claude_v72_heldout_encodings as V72
import experiments.claude_v77_orientation as V77
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v94_canonical_orientation as V94

OUT = Path('experiments/results/w15-canonical-control')


def constructions(raw, k, n, sat):
    cnf = [tuple(c) for c in raw]
    m = k * n + (0 if sat else 1)
    pv = m * n                                       # pigeon variables are 1 .. m*n in both generators
    neg = [tuple(-l if abs(l) <= pv else l for l in c) for c in cnf]
    top = max(abs(l) for c in cnf for l in c)
    decoy = list(cnf)
    for i in range(4):
        a, b = top + 2 * i + 1, top + 2 * i + 2
        decoy += [(-a, b), (a, -b)]
    return (('original', cnf, pv), ('pigeon_neg', neg, pv), ('decoy', decoy, pv))


def flip_causes(cnf, pv):
    flips = V77.orientation(cnf, False, False)
    return dict(flips=len(flips), pigeon=sum(v <= pv for v in flips), auxiliary=sum(v > pv for v in flips))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    gens = [('sinz', V62.wphp), ('totalizer', V62.wphp), ('bubble', V72.wphp), ('commander', V72.wphp),
            ('order', V72.wphp), ('adder', V72.wphp)]
    with open(OUT / 'run.jsonl', 'w') as log:
        for e, gen in gens:
            for k in (2, 3):
                for n in (8, 16):
                    for sat in (False, True):
                        raw = gen(k, n, sat, e)
                        for c, cnf, pv in constructions(raw, k, n, sat):
                            row = dict(encoding=e, k=k, n=n, truth=sat, construction=c,
                                       canonical=V94.canonical(cnf), **flip_causes(cnf, pv))
                            for tag, r in (('v67', V67.route), ('v94', V94.route)):
                                t = V89.safe_trial(cnf, sat, r)
                                row[tag] = t['answer'] is not None
                                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
                            rows.append(row)
                            log.write(json.dumps(row) + '\n')
                            log.flush()
                            print(json.dumps(row), flush=True)
    s = {}
    for c in ('original', 'pigeon_neg', 'decoy'):
        for e, _ in gens:
            g = [r for r in rows if r['construction'] == c and r['encoding'] == e]
            s[f'{c}|{e}'] = dict(n=len(g), canonical=sum(r['canonical'] for r in g), v67=sum(r['v67'] for r in g),
                                 v94=sum(r['v94'] for r in g), pigeon_flips=sum(r['pigeon'] for r in g),
                                 auxiliary_flips=sum(r['auxiliary'] for r in g))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
