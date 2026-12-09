"""W30: presentation fixes combined on the held-out weak-PHP panel.

W24's 90 open held-out sources are mostly W10's renamed / shuffled weak PHP
UNSAT. Arms (one 10 CPU s trial() each) on W10's 216 frozen inputs:
  v67        V67's dispatch
  orient     W10's guarded orientation (V67 2 s slice, then V94's canonical
             test and V77's oriented route) with W25's length-3 candidate rule
  classes    V67's dispatch with W26's guarded W13 refinement active in
             every capacity attempt (V74.find_pass patched)
  both       orient + classes
Reported by truth / presentation / encoding, and which fix accounts for each
gain over V67.

Run from the repository root: python3 -m experiments.claude_w30_combined_fixes
Written by Opus (Claude Opus 5.5) for todo.md task W30.
"""
from collections import Counter
import json
from pathlib import Path

import experiments.claude_v67_ordered_certified as V67
import experiments.claude_v74_single_clause_holes as V74
import experiments.claude_v77_orientation as V77
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_w10_orientation_heldout as W10
import experiments.claude_w13_invariant_holes as W13
import experiments.claude_w25_candidate_rule as W25
import experiments.claude_w26_refine_guard as W26

OUT = Path('experiments/results/w30-combined-fixes')
LEN3 = W25.variant(3)


def with_len3(fn):
    def r(raw, work):
        V77.orientation = LEN3
        try:
            return fn(raw, work)
        finally:
            V77.orientation = W25.ORIG
    return r


def with_classes(fn):
    def r(raw, work):
        cnf = [tuple(c) for c in raw]
        if W26.needs_refinement(cnf):
            work['w30_refined'] += 1
            with W13.installed():
                return fn(raw, work)
        return fn(raw, work)
    return r


ARMS = (('v67', V67.route), ('orient', with_len3(W10.guarded)), ('classes', with_classes(V67.route)),
        ('both', with_classes(with_len3(W10.guarded))))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for e, k, n, sat, p, cnf in W10.items():
            row = dict(encoding=e, k=k, n=n, truth=sat, presentation=p)
            for tag, r in ARMS:
                t = V89.safe_trial(cnf, sat, r)
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
    s = {}
    for sat in (False, True):
        for p in ('original', 'renamed', 'renamed_shuffled'):
            g = [r for r in rows if r['truth'] == sat and r['presentation'] == p]
            s[f'{"SAT" if sat else "UNSAT"}|{p}'] = dict(
                n=len(g), **{a: sum(r[a] for r in g) for a, _ in ARMS},
                by_encoding={e: {a: sum(r[a] for r in g if r['encoding'] == e) for a, _ in ARMS}
                             for e in ('sinz', 'totalizer', 'bubble', 'commander')})
    s['total'] = {a: sum(r[a] for r in rows) for a, _ in ARMS}
    s['gains_over_v67'] = {a: sum(r[a] and not r['v67'] for r in rows) for a, _ in ARMS[1:]}
    s['losses_vs_v67'] = {a: sum(r['v67'] and not r[a] for r in rows) for a, _ in ARMS[1:]}
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
