"""W71: capacity step from UP-k-exclusivity (no proof search when it applies).

Profile (V81.route on W37b's wphp_sinz_5_32 original, 9.1 s under
cProfile): V68.direct_proof's lemma-by-lemma RUP search 5.3 s, find_pass
itself 1.1 s, the in-run check 1.3 s. Alternative for a hole class: take
V81's greedy capacity m; if the class representative is UP-m-exclusive
(W69; checked on all C(|vs|, m) subsets, at most 5,000) and W69's proof
has at most 20,000 lines, use W69's explicit proof (no search); otherwise
V81's fast_capacity as before. The in-run check (V68.check) verifies every
proof either way.
Arms, interleaved in one process (same load): v81 (V81.route), w71
(V81.route with this capacity function) and w71k1 (only for greedy
capacity 1, where the exclusivity check is linear), 10 CPU s, trial(). Inputs:
W37b's 1,083 (W36, W12's 825 presentations, W27's 234) and the weak-PHP
originals of W66 / W68 (at-most-one encodings, n = 8..128).

Run from the repository root: python3 -m experiments.claude_w71_explicit_capacity
Written by Opus (Claude Opus 5.5) for todo.md task W71.
"""
from collections import Counter
from math import comb
import json
from pathlib import Path

import experiments.claude_v74_single_clause_holes as V74
import experiments.claude_v81_fast_capacity as V81
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_w37_tighter_guard as W37
import experiments.claude_w69_up_k_exclusive as W69

OUT = Path('experiments/results/w71-explicit-capacity')
MAX_SUBSETS, MAX_LINES = 5000, 20000
ARMS = ('v81', 'w71', 'w71k1')


def capacity(local, vs, work, max_k=None):
    m = V81.greedy(local, vs)
    if 1 <= m < len(vs) and (max_k is None or m <= max_k) and comb(len(vs), m) <= MAX_SUBSETS and W69.predicted(m, len(vs)) <= MAX_LINES \
            and max(vs) <= max(abs(l) for c in local for l in c):
        if W69.k_exclusive(list(vs), [list(c) for c in local], m):
            work['w71_explicit'] += 1
            return m, 'sequential', W69.proof(list(vs), [list(c) for c in local], m)
        work['w71_not_exclusive'] += 1
    return V81.fast_capacity(local, vs, work)


def route(raw, work, max_k=None):
    saved = V74.capacity
    V74.capacity = lambda local, vs, w: capacity(local, vs, w, max_k)
    try:
        a, m = V74.route(raw, work)
    finally:
        V74.capacity = saved
    if a is None:
        work['v81_fallback'] += 1
        return V74.route(raw, work)
    return a, m


def items():
    out = [(s, n, p, [tuple(c) for c in c_]) for s, n, p, c_ in W37.inputs()]
    import experiments.claude_w66_up_amo_php as W66
    import experiments.claude_w68_up_amo_heldout as W68
    for enc in W66.ENCODERS:
        for n in (8, 16, 32, 64, 128):
            out.append(('w66', f'{enc}_{n}', 'original', W66.php(n, enc)[0]))
    for enc in W68.ENCODERS:
        for n in (8, 16, 32, 64, 128):
            out.append(('w68', f'{enc}_{n}', 'original', W68.certificate(n, enc)[0]))
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for s, n, p, cnf in items():
            row = dict(set=s, name=n, presentation=p)
            for tag, r in (('v81', V81.route), ('w71', route), ('w71k1', lambda raw, w: route(raw, w, 1))):
                t = V89.safe_trial(cnf, False, r)
                row[tag], row[f'{tag}_cpu'], row[f'{tag}_wrong'] = t['answer'] is not None, round(t['cpu_seconds'], 3), \
                    t['answer'] is True
                if tag != 'v81':
                    row[f'{tag}_explicit'] = t['work'].get('w71_explicit', 0)
                    row[f'{tag}_not_exclusive'] = t['work'].get('w71_not_exclusive', 0)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
    s = {}
    for st in dict.fromkeys(r['set'] for r in rows):
        g = [r for r in rows if r['set'] == st]
        s[st] = dict(n=len(g))
        for a in ARMS:
            s[st][a] = dict(decided=sum(r[a] for r in g), cpu=round(sum(r[f'{a}_cpu'] for r in g), 1),
                            over5=sum(r[f'{a}_cpu'] > 5 for r in g))
            if a != 'v81':
                e = [r for r in g if r[f'{a}_explicit']]
                s[st][a].update(explicit_rows=len(e), cpu_explicit_rows=round(sum(r[f'{a}_cpu'] for r in e), 1),
                                v81_cpu_explicit_rows=round(sum(r['v81_cpu'] for r in e), 1),
                                gained=sum(r[a] and not r['v81'] for r in g), lost=sum(r['v81'] and not r[a] for r in g))
    s['wrong'] = sum(r[f'{a}_wrong'] for r in rows for a in ARMS)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
