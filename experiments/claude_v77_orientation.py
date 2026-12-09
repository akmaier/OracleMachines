"""V77: sign-agnostic certificate search by structural orientation.

V88: under a random signed renaming V67's dispatch loses 116 decisions --
capacity 165 -> 1, positive counting 82 -> 1, Hall (colouring / shaped)
62 -> 1 -- because those searches recognize pigeons and exclusions by sign.
A majority-polarity pre-pass over ALL variables was rejected earlier: it
flips auxiliary registers arbitrarily and breaks V68's supports.
Orientation here (a bijective signed renaming chosen from structure only):
  1. pigeon candidates -- clauses of length >= 2 in which every literal is the
     only occurrence of its sign (and the opposite sign occurs): orient those
     literals positive (a register whose single negative occurrence sits in a
     clause with other literals, as in Sinz's closing clause, is not touched);
  2. auxiliary variables by definitional propagation, in rounds: every clause
     with exactly one not-yet-oriented variable whose other literals are all
     negative under the current orientation votes for that variable's sign in
     the clause; each voted variable takes the majority sign (ties: keep);
     pure variables are oriented negative first (constant registers such as
     Sinz's dead s[0][j] occur only negatively in every encoding here);
  3. remaining variables keep their input sign.
Variants: B = votes only, C = votes after orienting pure variables negative
(V77 pilot: B suits totalizer / bubble, C suits Sinz). The dispatch (V67's
steps) runs on the B-oriented copy, and its capacity step tries B then C; satisfiability is
unchanged, every certificate is checked on the oriented copy by the step's
own checker, and maps back to the source by the same renaming (V64's
verifier accepts signed hole literals). Soundness is the checkers'; the
orientation only steers the search.
Inputs: V88's renamed panels (same seeds) for groups v46, v52, v61, v62,
v69, v72; and the same inputs unrenamed (no regression). Comparators: V67 on
the originals (V67's run) and on the renamed copies (V88's run).

Run from the repository root: python3 -m experiments.claude_v77_orientation
Written by Opus (Claude Opus 5.5) for todo.md task V77.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path

import experiments.claude_v67_ordered_certified as V67
import experiments.claude_v88_signed_dispatch as V88
import experiments.claude_v89_fast_cdcl as V89

OUT = Path('experiments/results/claude-v77-orientation')
GROUPS = ('v46', 'v52', 'v61', 'v62', 'v69', 'v72')


def orientation(cnf, votes_on=True, pure_negative=True):
    """Return the set of variables to flip."""
    occ = Counter(l for c in cnf for l in c)
    flip, oriented = set(), set()
    for c in sorted(cnf, key=len, reverse=True):  # pigeon candidates, longest first (V94: Sinz's binary (-x v s)
        if len(c) >= 2 and all(occ[l] == 1 and occ[-l] >= 1 for l in c):   # also qualifies; the ALO clause wins)
            if any(abs(l) in oriented and (l < 0) != (abs(l) in flip) for l in c):
                continue                         # contradicts a longer candidate's orientation: not a pigeon clause
            for l in c:
                if abs(l) not in oriented:
                    oriented.add(abs(l))
                    if l < 0:
                        flip.add(-l)

    def lit(l):
        return -l if abs(l) in flip else l
    for v in ({abs(l) for l in occ} - oriented) if pure_negative else ():   # pure variables: orient negative
        if occ[-v] == 0:
            flip.add(v)
            oriented.add(v)
        elif occ[v] == 0:
            oriented.add(v)
    while votes_on:
        votes = defaultdict(Counter)             # one round: every clause with one free variable votes
        for c in cnf:
            if len(c) < 2:
                continue
            free = [l for l in c if abs(l) not in oriented]
            if len(free) == 1 and all(lit(l) < 0 for l in c if abs(l) in oriented):
                votes[abs(free[0])][free[0] > 0] += 1
        if not votes:
            break
        for v, cnt in votes.items():
            oriented.add(v)
            if cnt[False] > cnt[True]:
                flip.add(v)                      # defined in negative polarity by the majority of its clauses
    return flip


def oriented_route(raw, work):
    """V67's dispatch on the B-oriented copy (votes, pure variables kept); the capacity step tries the
    B- and then the C-oriented copy (votes, pure variables negative) -- V77's pilot: B suits totalizer /
    bubble, C suits Sinz, both suit subsets."""
    import experiments.claude_v67_step_costs as C
    cnf = [tuple(c) for c in raw]
    copies = []
    for votes_on, pure_negative in ((True, False), (True, True)):
        flip = orientation(cnf, votes_on, pure_negative)
        copies.append((flip, [tuple(-l if abs(l) in flip else l for l in c) for c in cnf]))
    flip, ren = copies[0]
    work['v77_flipped'] += len(flip)
    V67.V41.SEEDS = V67.SEEDS
    for t, r in V67.STEPS:
        if t == 'capacity':
            for f2, ren2 in copies:
                a, m = C.capacity_route(ren2, work)
                if a is not None:
                    return a, m
            continue
        a, m = r(ren, work)
        if a is not None:
            if a is True and m is not None:            # map a model back to the input's signs
                m = {v: (not b) if v in flip else b for v, b in m.items()}
            return a, m
    return None, None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    v67 = json.loads((V67.OUT / 'run.json').read_text())['rows']
    v88 = {(r['group'], r['name']): r for r in json.loads((V88.OUT / 'run.json').read_text())['rows']}
    xs = V67.items()
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for i, ((g, p, n, raw, truth), r0) in enumerate(zip(xs, v67)):
            if g not in GROUPS:
                continue
            renamed = V88.rename([tuple(c) for c in raw], f'{i}:{g}:{n}')
            row = dict(group=g, name=n, truth=truth, v67_original=r0['decided'],
                       v67_renamed=v88[(g, n)]['after'] if (g, n) in v88 else None)
            for tag, inp in (('oriented_renamed', renamed), ('oriented_original', [tuple(c) for c in raw])):
                t = V89.safe_trial(inp, truth, oriented_route)
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
                row[f'{tag}_step'] = next((k[5:] for k in t['work'] if k.startswith('step_')), None)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = {g: {k: sum(bool(r[k]) for r in rows if r['group'] == g)
             for k in ('v67_original', 'v67_renamed', 'oriented_renamed', 'oriented_original')} | dict(
        n=sum(r['group'] == g for r in rows)) for g in GROUPS}
    s['total'] = {k: sum(bool(r[k]) for r in rows) for k in ('v67_original', 'v67_renamed', 'oriented_renamed',
                                                             'oriented_original')}
    s['steps_oriented_renamed'] = dict(Counter(r['oriented_renamed_step'] for r in rows if r['oriented_renamed']))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
