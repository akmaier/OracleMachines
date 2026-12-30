"""N29-15: deletion of context records and of context variables (one private variable, L = 1, D = 2, local).

  * the noon separator K (units 1, 3, 4, 5; records (3,5), (3,4), (1,-4), (1,-5), (1,3,4,5)): minima of BI and IP on
    every subset of its five nonunits (units kept on the variables still used): K separates (BI 2, IP 1) and no proper
    subset does; the five single deletions give IP 2 for (3,5) or (3,4) and BI 1 for the other three;
  * smallest deletion examples in both directions, on one fresh variable and one nonunit: deleting (1,3) from Z
    raises BI from 1 to 2 and lowers type X from 2 to 1;
  * variables: no context on x and two fresh variables with at most two nonunits separates BI from IP; deleting a
    fresh variable with all its records does not preserve b = 1 (counted over the same contexts, five types).

Writes experiments/results/n29-15-deletions/deletions.json.  About 6 minutes.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_n29_09_biip import one_table, K
from experiments.claude_n29_10_counts import TYPES

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/n29-15-deletions'
MEMO = {}


def b(t, G):
    key = (t, tuple(sorted(G)))
    if key not in MEMO:
        vs = sorted({abs(l) for c in G for l in c} | {1})
        MEMO[key] = 1 if one_table(TYPES[t] + [(v,) for v in vs] + list(G)) else 2
    return MEMO[key]


def nonunits(vs):
    out = []
    for w in range(2, len(vs) + 1):
        for S in itertools.combinations(vs, w):
            for sg in itertools.product((1, -1), repeat=w):
                if 1 in sg:
                    out.append(tuple(s * v for s, v in zip(sg, S)))
    return out


def main():
    subsets = {}
    for k in range(len(K) + 1):
        for G in itertools.combinations(K, k):
            subsets[str(list(G))] = [b('BI', G), b('IP', G)]
    full = subsets[str(list(K))]
    proper_sep = [g for g, v in subsets.items() if v[0] != v[1] and g != str(list(K))]
    singles = {str(c): subsets[str([d for d in K if d != c])] for c in K}
    print('K', full, 'proper separators', len(proper_sep), flush=True)
    small = {'BI': [b('BI', [(1, 3)]), b('BI', [])], 'X': [b('X', [(1, 3)]), b('X', [])]}
    print('Z then X', small, flush=True)
    nu = nonunits([1, 3, 4])
    sep, viol, total = 0, 0, 0
    for k in range(3):
        for G in itertools.combinations(nu, k):
            r = {t: b(t, G) for t in ('U', 'I', 'P', 'BI', 'IP')}
            sep += r['BI'] != r['IP']
            for v in (3, 4):
                Gv = [c for c in G if v not in map(abs, c)]
                for t in r:
                    if r[t] == 1:
                        total += 1
                        viol += b(t, Gv) == 2
    print('three variables', sep, viol, total, flush=True)
    ok = full == [2, 1] and not proper_sep and small == {'BI': [1, 2], 'X': [2, 1]} and sep == 0 and viol > 0
    ok &= all(v == ([2, 2] if c in ('(3, 5)', '(3, 4)') else [1, 1]) for c, v in singles.items())
    data = dict(K=full, K_subsets=subsets, K_single_deletions=singles, proper_separators=len(proper_sep),
                smallest_examples=small, three_variable_contexts=dict(bi_ip_separators=sep,
                                                                      one_lost_on_variable_deletion=viol,
                                                                      one_tested=total))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'deletions.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
