"""AF9: AE8's open question -- does a RUP-only map from sinz to bubble exist at k = 3, n = 20? Exhaustive backtracking.

Search space: every sinz auxiliary a(i, j) ranges over AD11 / AE8's candidates (bubble auxiliaries with the same
least-model function; impossible counts -> the forced-false variable; a(0, 0) -> v_0). A map is valid iff every sinz
local clause, mapped, is RUP in proof order against the bubble hole + v4's sequential counter + the earlier mapped
lines (exactly the lifted proof's check). Depth-first over the sinz local clauses in order: at each clause, enumerate
the candidate combinations of its not-yet-mapped auxiliaries, recurse on every one that makes the line RUP (the RUP
engine is rebuilt from the accepted prefix on backtrack -- correct, if slow). Any complete map is then checked as AC7
does (mapped local + mapped sinz proof). Budget: 1,200 s CPU; nodes and the deepest clause reached are reported.
Restriction (stated): candidates are limited to equal least-model functions; a map using an auxiliary of a different
function is not searched (AD11's exact necessary condition shows such maps are constrained but not impossible).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_af9_bubble_exhaustive
Written by Opus (Claude Opus 5.5) for todo.md task AF9.
"""
from itertools import product
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate as V1   # noqa: E402

OUT = Path('experiments/results/af9-bubble-exhaustive')
BUDGET = 1200.0


def main():
    import experiments.claude_ac7_encoding_transport as AC7
    import experiments.claude_ae8_bubble_sequential as AE8
    OUT.mkdir(parents=True, exist_ok=True)
    k, n = 3, 20
    P, lits, local, top, la, phi0, cands = AE8.tiebreak_map(k, n)
    key_of = {v: key for key, v in la.items()}
    dst_top = max([abs(l) for c in local for l in c] + [abs(l) for l in lits])
    base = V1.normalize([list(c) for c in local] + V1.at_least(list(lits), k + 1, dst_top))
    clauses = P['local']
    litset = set(lits)
    t0 = time.process_time()
    stats = dict(nodes=0, deepest=0, out_of_budget=False)
    found = [None]

    def rup_ok(prefix_lines, ln):
        eng = V1.RUP(base)
        for x in prefix_lines:
            eng.add(x)
        return any(-l in ln for l in ln) or eng.implied(ln)

    def dfs(t, phi, lines):
        if found[0] is not None or stats['out_of_budget']:
            return
        if time.process_time() - t0 > BUDGET:
            stats['out_of_budget'] = True
            return
        stats['nodes'] += 1
        stats['deepest'] = max(stats['deepest'], t)
        if t == len(clauses):
            found[0] = dict(phi)
            return
        c = clauses[t]
        new = list(dict.fromkeys(abs(l) for l in c if abs(l) not in litset and abs(l) not in phi))
        for combo in product(*[cands.get(v, []) for v in new]):
            trial = dict(phi)
            trial.update(zip(new, combo))
            full = {v: v for v in lits}
            full.update(trial)
            ln = [(1 if l > 0 else -1) * full[abs(l)] for l in c]
            if rup_ok(lines, ln):
                dfs(t + 1, trial, lines + [ln])
                if found[0] is not None or stats['out_of_budget']:
                    return
    sys.setrecursionlimit(100000)
    dfs(0, {}, [])
    row = dict(k=k, n=n, sinz_local=len(clauses), cpu=round(time.process_time() - t0, 1), **stats,
               candidates_per_aux=dict(sorted({str(len(v)): sum(1 for x in cands.values() if len(x) == len(v)) for v in cands.values()}.items())))
    if found[0] is not None:
        full = {v: v for v in lits}
        full.update(found[0])
        src_top = top
        mp = lambda l: (1 if l > 0 else -1) * (full[abs(l)] if abs(l) <= src_top else abs(l) - src_top + dst_top)
        lifted = [[mp(l) for l in c] for c in P['local']] + [[mp(l) for l in c] for c in P['proof']]
        ok, why, cpu = AC7.check_hole(lits, local, k, lifted)
        row.update(result='map found' if ok else 'map found, proof rejected', why=why, lifted_lines=len(lifted), check_cpu=cpu)
    elif stats['out_of_budget']:
        row.update(result='budget exhausted (undecided)', deepest_clause=list(clauses[stats['deepest']]) if stats['deepest'] < len(clauses) else None,
                   deepest_aux=[key_of.get(abs(l)) for l in clauses[stats['deepest']] if abs(l) in key_of] if stats['deepest'] < len(clauses) else None)
    else:
        row.update(result='no map within the equal-function candidates (search exhausted)',
                   deepest_clause=list(clauses[stats['deepest']]), deepest_aux=[key_of.get(abs(l)) for l in clauses[stats['deepest']] if abs(l) in key_of])
    (OUT / 'run.json').write_text(json.dumps(row, indent=1))
    print(json.dumps(row, indent=1))


if __name__ == '__main__':
    main()
