"""V53: a noise-robust Hall search.

V52: random 3-clauses over the edge variables of a matching CNF defeat V46,
because they join the pigeon candidates and break the 2-colouring of the
clause-sharing graph. Here V46's search runs on the STRUCTURAL sub-formula:
  * every exclusion clause (all-negative binary);
  * every other clause all of whose literals have at least one exclusion
    partner (matching-shaped: each literal is an 'edge' that some hole
    constrains).
Clauses with a literal outside every exclusion clique (most noise clauses)
are left out of the search. The certificate refers only to source clauses,
so it is checked by V46's checker against the FULL source (a sub-formula's
contradiction is the source's).
Inputs: V52's frozen panel; V46's families; V38's 2,178 inputs as controls.

Run from the repository root: python3 -m experiments.claude_v53_robust_hall
Written by Opus (Claude Opus 5.5) for todo.md task V53.
"""
from collections import Counter
import json
from pathlib import Path

import experiments.claude_v46_hall_certificates as V46
import experiments.claude_v52_hall_panel as V52
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v53-robust-hall')


def structural(cnf):
    ex = V46.exclusions(cnf)
    out = []
    for c in cnf:
        if len(c) == 2 and c[0] < 0 and c[1] < 0:
            out.append(c)
        elif len(c) >= 2 and all(ex[l] for l in c):
            out.append(c)
    return out


def route(raw, work):
    cnf = [tuple(c) for c in raw]
    sub = structural(cnf)
    cert = V46.find(sub) if sub else None
    if cert is None or not V46.check(cnf, cert):
        return None, None
    work['step_v53_hall'] += 1
    return False, None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    man = json.loads(V52.MANIFEST.read_text())['inputs']
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for (fam, size, raw, _), m in zip(V52.instances(), man):
            truth = m['truth']
            row = dict(set='v52', family=fam, size=size, truth=truth)
            for tag, r in (('v46', V46.route), ('v53', route)):
                t = trial([tuple(c) for c in raw], truth, r, cutoff=True)
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
        import experiments.claude_v38_cdcl_vs_union as V38
        for grp, panel, name, raw, truth, *_ in V38.items():
            t = trial([tuple(c) for c in raw], truth, route, cutoff=True)
            row = dict(set='control', group=grp, panel=panel, name=name, truth=truth,
                       v53=t['answer'] is not None, cpu=round(t['cpu_seconds'], 3))
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
    v = [r for r in rows if r['set'] == 'v52']
    c = [r for r in rows if r['set'] == 'control']
    s = dict(v52={fam: dict(n=sum(r['family'] == fam for r in v),
                            v46=sum(r['v46'] for r in v if r['family'] == fam),
                            v53=sum(r['v53'] for r in v if r['family'] == fam))
                  for fam in dict.fromkeys(r['family'] for r in v)},
             controls=dict(inputs=len(c), decided=sum(r['v53'] for r in c),
                           decided_sat=sum(r['v53'] and r['truth'] for r in c),
                           panels=dict(Counter(f"{r['group']}/{r['panel']}" for r in c if r['v53'])),
                           max_cpu=max(r['cpu'] for r in c)))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
