"""Z20-10: why do 57 of 75 C7 z3 logs (Y20-08) not map to the deduplicated source? Classification of the logged input
('i' lines of the DRAT file) against the source, per source, with no solver run.
Read from the logs Y20-08 left in its work directory (unmapped logs are not deleted) and the w6 source bytes:
  * sizes: input clauses / variables vs deduplicated source clauses / variables;
  * identity overlap: input clauses present verbatim (as sorted literal tuples) in the source, and source clauses present
    in the input -- high overlap means z3 kept the numbering;
  * the source's top-level units and their unit-propagation closure U (by plain BCP on the source);
  * each source clause missing from the input is classified: 'satisfied' (contains a literal of U), 'shortened' (its
    literals not false under U form an input clause), 'subsumed' (a proper subset of it is a source or input clause),
    'other';
  * each input clause absent from the source: 'shortened source clause', 'other' (new / renumbered).
Category per source: renumbered (identity overlap < 50 %), simplified-by-units, simplified-by-subsumption, mixed, other.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_z20_10_z3_inputs W6DIR Y2008_WORK
Written by Opus (Claude Opus 5.5) for todo.md task Z20-10.
"""
from collections import Counter
import json
from pathlib import Path
import sys

OUT = Path('experiments/results/z20-10-z3-inputs')


def bcp(cnf):
    val, changed = {}, True
    while changed:
        changed = False
        for c in cnf:
            free, sat = [], False
            for l in c:
                a = val.get(abs(l))
                if a is None:
                    free.append(l)
                elif a == (l > 0):
                    sat = True
                    break
            if sat:
                continue
            if not free:
                return None
            if len(free) == 1:
                val[abs(free[0])] = free[0] > 0
                changed = True
    return {v if a else -v for v, a in val.items()}


def classify(src, inputs):
    S = set(src)
    I = set(inputs)
    U = bcp(src)
    if U is None:
        U = set()
    missing = [c for c in S if c not in I]
    extra = [c for c in I if c not in S]
    subs_pool = S | I
    sm = Counter()
    for c in missing:
        if any(l in U for l in c):
            sm['satisfied'] += 1
            continue
        red = tuple(sorted(l for l in c if -l not in U))
        if red != c and red in I:
            sm['shortened'] += 1
            continue
        if len(c) <= 6 and any(tuple(sorted(set(c) - {l})) in subs_pool for l in c):
            sm['subsumed'] += 1
            continue
        sm['other'] += 1
    se = Counter()
    for c in extra:
        se['shortened source clause' if any(set(c) < set(s) for s in missing[:2000] if len(s) == len(c) + 1) else 'other'] += 1
    return dict(units=len(U), missing=len(missing), missing_by=dict(sm), extra=len(extra), extra_by=dict(se),
                overlap_input=round(1 - len(extra) / max(1, len(I)), 3), overlap_source=round(1 - len(missing) / max(1, len(S)), 3))


def main(w6, work):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for d in sorted(Path(work).glob('*.drat')):
        sid = d.stem
        src = list(dict.fromkeys(tuple(sorted(set(c))) for c in VM.read_dimacs((Path(w6) / 'src' / f'{sid}.cnf').read_bytes())))
        inputs = []
        for ln in open(d):
            if ln.startswith('i '):
                inputs.append(tuple(sorted(set(int(x) for x in ln.split()[1:-1]))))
        r = dict(id=sid, source_clauses=len(src), source_vars=len({abs(l) for c in src for l in c}), input_clauses=len(inputs),
                 input_vars=len({abs(l) for c in inputs for l in c}), **classify(src, inputs))
        m = r['missing_by']
        if not inputs:
            cat = 'empty input (solved before logging)'
        elif r['overlap_input'] < 0.5:
            cat = 'renumbered'
        elif r['missing'] and (m.get('satisfied', 0) + m.get('shortened', 0)) >= 0.9 * r['missing']:
            cat = 'simplified by units'
        elif r['missing'] and m.get('subsumed', 0) >= 0.9 * r['missing']:
            cat = 'simplified by subsumption'
        elif r['missing'] and m.get('other', 0) <= 0.1 * r['missing']:
            cat = 'units + subsumption'
        else:
            cat = 'other'
        r['category'] = cat
        rows.append(r)
        print(json.dumps(r), flush=True)
    summ = dict(sources=len(rows), categories=dict(Counter(r['category'] for r in rows)))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summ, rows=rows), indent=1))
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
