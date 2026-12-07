"""F31: pure-literal elimination on the in-budget declines.

F27 found pure literals in 15 of the 84 inputs every dispatcher step declines
within budget. Route here: delete every clause containing a pure literal
(literal set true) and repeat to a fixpoint, then run F23's frozen dispatcher
on the reduced clauses; a returned model is extended with the pure literals
and checked by trial() on the ORIGINAL clauses. Pure-literal elimination
preserves satisfiability, so an UNSAT verdict on the reduction is UNSAT for
the source. Ten-second CPU budget for the whole route (elimination included).

Run from the repository root: python3 -m experiments.claude_f31_pure_literals
Written by Opus (Claude Opus 5.5) for todo.md task F31.
"""
from collections import Counter
import json
from pathlib import Path

import experiments.claude_f22_union as F22
import experiments.claude_f23_union as F23
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-f31-pure-literals')


def eliminate(raw):
    clauses, fixed = [tuple(c) for c in raw], {}
    while True:
        lits = {l for c in clauses for l in c}
        pure = {l for l in lits if -l not in lits}
        if not pure:
            return clauses, fixed
        for l in pure:
            fixed[abs(l)] = l > 0
        clauses = [c for c in clauses if not pure & set(c)]


def route(raw, work):
    reduced, fixed = eliminate(raw)
    work['pure_fixed'] = len(fixed)
    work['clauses_removed'] = len(raw) - len(reduced)
    if not reduced:
        model = dict(fixed)
    else:
        answer, model = F23.new_route(reduced, work)
        if answer is None:
            return None, None
        if answer is False:
            return False, None
        model = dict(model)
        model.update(fixed)
    for c in raw:
        for l in c:
            model.setdefault(abs(l), False)
    return True, model


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    f27 = json.loads(Path('experiments/results/claude-f27-decline-profile/run.json').read_text())['rows']
    want = {(r['panel'], r['name']): r for r in f27 if r['pure'] > 0}
    assert len(want) == 15
    rows = []
    for x in F22.inputs():
        p = want.get((x['panel'], x['name']))
        if p is None:
            continue
        res = trial(x['raw'], p['truth'], route, cutoff=True)
        row = dict(panel=x['panel'], name=x['name'], truth=p['truth'], status=res['status'],
                   cpu=round(res['cpu_seconds'], 3), pure_fixed=res['work']['pure_fixed'],
                   clauses=len(x['raw']), clauses_removed=res['work']['clauses_removed'])
        rows.append(row)
        print(json.dumps(row), flush=True)
    s = Counter(f'{r["panel"]}|{"SAT" if r["truth"] else "UNSAT"}|{r["status"]}' for r in rows)
    summary = dict(counts=dict(sorted(s.items())), decided=sum(r['status'] == 'decided' for r in rows),
                   clauses_removed=sorted(r['clauses_removed'] for r in rows))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
