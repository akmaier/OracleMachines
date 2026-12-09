"""W25: pigeon-candidate rule fix.

W15: V77's step-1 rule (a clause whose every literal is the only occurrence
of its sign) accepts binary implication clauses between auxiliaries --
commander's (-37 v 44), decoy pairs -- so canonical inputs look
non-canonical and orientation breaks them. Rules compared (step 1 only;
votes and the rest of V77 / V94 unchanged):
  v94     V94 part 2 (length >= 2, longest first, contradicting candidates skipped)
  len3    the same with candidates of length >= 3
  len4    the same with candidates of length >= 4
Inputs: W15's 144 constructions (6 encodings x k = 2, 3 x n = 8, 16 x
UNSAT / SAT x original / pigeon_neg / decoy) and V62 / V72 instances with
<= 60,000 clauses, original and signed-renamed (V94's seeds).
Arms (10 CPU s, trial()): V67, V94's route under each rule.

Run from the repository root: python3 -m experiments.claude_w25_candidate_rule
Written by Opus (Claude Opus 5.5) for todo.md task W25.
"""
from collections import Counter, defaultdict
import inspect
import json
from pathlib import Path

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v67_ordered_certified as V67
import experiments.claude_v72_heldout_encodings as V72
import experiments.claude_v77_orientation as V77
import experiments.claude_v88_signed_dispatch as V88
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v94_canonical_orientation as V94
import experiments.claude_w15_canonical_control as W15

OUT = Path('experiments/results/w25-candidate-rule')
ORIG = V77.orientation


def variant(minlen):
    if minlen == 2:
        return ORIG
    src = inspect.getsource(ORIG)
    old = "        if len(c) >= 2 and all(occ[l] == 1 and occ[-l] >= 1 for l in c):"
    assert old in src
    src = src.replace(old, f"        if len(c) >= {minlen} and all(occ[l] == 1 and occ[-l] >= 1 for l in c):")
    ns = dict(V77.__dict__)
    exec(compile(src, V77.__file__, 'exec'), ns)
    return ns['orientation']


RULES = (('v94', 2), ('len3', 3), ('len4', 4))


def inputs():
    out = []
    gens = [('sinz', V62.wphp), ('totalizer', V62.wphp), ('bubble', V72.wphp), ('commander', V72.wphp),
            ('order', V72.wphp), ('adder', V72.wphp)]
    for e, gen in gens:
        for k in (2, 3):
            for n in (8, 16):
                for sat in (False, True):
                    for c, cnf, pv in W15.constructions(gen(k, n, sat, e), k, n, sat):
                        out.append(('w15', f'{e}_{k}_{n}_{int(sat)}_{c}', cnf, sat))
    for grp, insts in (('v62', V62.instances()), ('v72', V72.instances())):
        for f, k, n, raw, t in insts:
            if len(raw) > 60_000:
                continue
            name = f'{f}_{k}_{n}'
            orig = [tuple(c) for c in raw]
            out.append((grp, name + '_orig', orig, t))
            out.append((grp, name + '_ren', V88.rename(orig, f'94:{grp}:{name}'), t))
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for grp, name, cnf, t in inputs():
            row = dict(group=grp, name=name, truth=t)
            tr = V89.safe_trial(cnf, t, V67.route)
            row['v67'] = tr['answer'] is not None
            for tag, minlen in RULES:
                V77.orientation = variant(minlen)
                try:
                    row[f'{tag}_canonical'] = V94.canonical(cnf)
                    tr = V89.safe_trial(cnf, t, V94.route)
                finally:
                    V77.orientation = ORIG
                row[tag] = tr['answer'] is not None
                row[f'{tag}_cpu'] = round(tr['cpu_seconds'], 3)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
    s = {}
    def key(r):
        if r['group'] == 'w15':
            e, _, _, _, c = r['name'].split('_', 4)
            return f'w15|{c}|{e}'
        return f'{r["group"]}|{r["name"].rsplit("_", 1)[1]}'
    groups = defaultdict(list)
    for r in rows:
        groups[key(r)].append(r)
    for k, g in sorted(groups.items()):
        s[k] = dict(n=len(g), v67=sum(r['v67'] for r in g),
                    **{t: sum(r[t] for r in g) for t, _ in RULES},
                    canonical={t: sum(r[f'{t}_canonical'] for r in g) for t, _ in RULES})
    s['total'] = dict(n=len(rows), v67=sum(r['v67'] for r in rows), **{t: sum(r[t] for r in rows) for t, _ in RULES})
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
