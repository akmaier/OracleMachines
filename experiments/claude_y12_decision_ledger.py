"""Y12: decision ledger for the next review: X4 and X13 joined to raw bytes (Y3's digests), one frozen portfolio vs
one baseline, compiled state and independent budgets marked (December 12 review).

Panels (held-out raw sources):
  X4    54 renamed W111 inputs (9 bases x UNSAT / SAT x 3 transforms); arms: map (supplied-map control: uses compiled
        state, the generator's map), blind, v7 (X105 frozen), w114 (W114's union of independent 10 s attempts)
  X13   96 inputs (24 fresh bases x base bytes + 3 transforms); arms: v7 (X105 frozen), v6 (X99 frozen), each one clock
Portfolio vs baseline (one each): v7 against v6 on X13 (both single-budget frozen portfolios) and v7 against W114's
union on X4 (the baseline there is a union of independent budgets, so its successes are marked as such).
Per row: stable id, byte sha256 (recomputed from the panel file), declared normalized hash (Y3's
source_hash(physical_normalize)), base, presentation, truth, per-arm result, and flags: single_budget (one cold clock)
and compiled_state (state prepared outside the query, e.g. X4's supplied map). Denominators by base and by
presentation, SAT / UNSAT intersections, the checked complement (no single-budget arm certifies), and evidence links
(ledger file and line).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_y12_decision_ledger SCRATCH
Written by Opus (Claude Opus 5.5) for todo.md task Y12.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

OUT = Path('experiments/results/y12-decision-ledger')


def main(scratch):
    import experiments.claude_y3_identity_join as Y3
    scratch = Path(scratch)
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    x4 = [json.loads(l) for l in open('experiments/results/x4-role-correspondence/run.jsonl')]
    for i, r in enumerate(x4):
        b, n, _ = Y3.digest(scratch / 'x4' / 'src' / f"{r['id']}.cnf")
        base = r['id'].rsplit('_', 1)[0]
        rows.append(dict(panel='x4', stable_id=f"x4:{r['id']}", byte_sha256=b, norm_sha256=n, ledger_sha256=r['sha256'],
                         base=base, presentation=f"t{r['id'].rsplit('_', 1)[1]}", truth=r['truth'],
                         arms={a: r[a]['result'] for a in ('map', 'blind', 'v7', 'w114')},
                         single_budget={'map': True, 'blind': True, 'v7': True, 'w114': False},
                         compiled_state={'map': True, 'blind': False, 'v7': False, 'w114': False},
                         evidence=f'experiments/results/x4-role-correspondence/run.jsonl:{i + 1}'))
    x13 = [json.loads(l) for l in open('experiments/results/x13-locked-holdout/run.jsonl')]
    for i, r in enumerate(x13):
        b, n, _ = Y3.digest(scratch / 'x13p' / 'src' / f"{r['id']}.cnf")
        rows.append(dict(panel='x13', stable_id=f"x13:{r['id']}", byte_sha256=b, norm_sha256=n, ledger_sha256=r['sha256'],
                         base=r['base'], presentation=r['presentation'], truth=r['truth'],
                         arms={a: r[a]['result'] for a in ('v7', 'v6')},
                         single_budget={'v7': True, 'v6': True}, compiled_state={'v7': False, 'v6': False},
                         evidence=f'experiments/results/x13-locked-holdout/run.jsonl:{i + 1}'))
    ok = lambda r, a: r['arms'].get(a) == 'certified'
    s = dict(rows=len(rows), byte_hash_matches_ledger=sum(r['byte_sha256'] == r['ledger_sha256'] for r in rows))
    for panel, port, base_arm in (('x4', 'v7', 'w114'), ('x13', 'v7', 'v6')):
        g = [r for r in rows if r['panel'] == panel]
        bases = defaultdict(list)
        for r in g:
            bases[r['base']].append(r)
        first = lambda rs: next((r for r in rs if r['presentation'] in ('base', 't0')), rs[0])
        s[panel] = dict(
            portfolio=port, baseline=base_arm, baseline_single_budget=all(r['single_budget'][base_arm] for r in g),
            presentations=dict(n=len(g), **{a: sum(ok(r, a) for r in g) for a in (port, base_arm)},
                               portfolio_only=sum(ok(r, port) and not ok(r, base_arm) for r in g), baseline_only=sum(ok(r, base_arm) and not ok(r, port) for r in g)),
            distinct_inputs=len({r['norm_sha256'] for r in g}),
            bases=dict(n=len(bases), **{f'{a}_{lvl}': sum(f(rs) for rs in bases.values()) for a in (port, base_arm)
                                        for lvl, f in (('first', lambda rs, a=a: ok(first(rs), a)), ('any', lambda rs, a=a: any(ok(r, a) for r in rs)),
                                                       ('all', lambda rs, a=a: all(ok(r, a) for r in rs)))}),
            by_truth={str(t): dict(n=sum(r['truth'] is t for r in g), **{a: sum(ok(r, a) for r in g if r['truth'] is t) for a in (port, base_arm)},
                                   both=sum(ok(r, port) and ok(r, base_arm) for r in g if r['truth'] is t)) for t in (True, False)},
            complement_single_budget=[r['stable_id'] for r in g if not any(ok(r, a) for a, sb in r['single_budget'].items() if sb and not r['compiled_state'][a])],
            only_with_independent_budgets=[r['stable_id'] for r in g if any(ok(r, a) for a, sb in r['single_budget'].items() if not sb)
                                           and not any(ok(r, a) for a, sb in r['single_budget'].items() if sb)],
            only_with_compiled_state=[r['stable_id'] for r in g if any(ok(r, a) for a in r['arms'] if r['compiled_state'][a])
                                      and not any(ok(r, a) for a in r['arms'] if not r['compiled_state'][a])])
    with (OUT / 'ledger.jsonl').open('w') as f:
        for r in rows:
            f.write(json.dumps(r) + '\n')
    (OUT / 'summary.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
