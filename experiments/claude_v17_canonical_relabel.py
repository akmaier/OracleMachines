"""V17: presentation invariance by canonical relabelling in front of F114's route.

V3's 7 and V13's 13 one-presentation sources are decided by the cycle-repair
router, whose many layers follow variable labels. Rather than patch each
order, the source is relabelled canonically before routing:
  * colour refinement on the literal / clause incidence graph (a literal is
    linked to its clauses and to its complement), 6 rounds or until stable;
  * per variable, the polarity whose literal colour is smaller becomes
    positive (equal colours: original sign kept -- a residual tie);
  * variables are numbered by (colour of the positive literal, colour of the
    negative literal), ties by original label (counted as residual ties);
  * the relabelled source goes to F114's frozen route; a model is mapped back
    and checked on the ORIGINAL clauses by trial().
All relabelling CPU is charged inside the 10 s budget.
Measured: one-presentation sources on V3 and V13, old against new; residual
ties per source; gains / losses / step changes on F114's 1,489 inputs; CPU.

Run from the repository root: python3 -m experiments.claude_v17_canonical_relabel
Written by Opus (Claude Opus 5.5) for todo.md task V17.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path

import experiments.claude_f114_union as F114
import experiments.claude_v13_tuned_panel as V13
import experiments.claude_v3_transfer_panel as V3
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v17-canonical-relabel')
ROUNDS = 6


def canonical_map(raw):
    """Signed map original var -> new literal, and the number of residual ties."""
    cls = [tuple(c) for c in raw]
    lits = sorted({l for c in cls for l in c} | {-l for c in cls for l in c})
    occ = defaultdict(list)
    for i, c in enumerate(cls):
        for l in c:
            occ[l].append(i)
    col = {l: 0 for l in lits}
    ccol = [len(c) for c in cls]
    n_classes = 1
    for _ in range(ROUNDS):
        ccol = [hash((ccol[i], tuple(sorted(col[l] for l in c)))) for i, c in enumerate(cls)]
        col = {l: hash((col[l], col[-l], tuple(sorted(ccol[i] for i in occ[l])))) for l in lits}
        k = len(set(col.values()))
        if k == n_classes:
            break
        n_classes = k
    vs = sorted({abs(l) for l in lits})
    sign, key = {}, {}
    ties = 0
    for v in vs:
        a, b = col[v], col[-v]
        if a == b:
            ties += 1
            sign[v] = 1
        else:
            sign[v] = 1 if a < b else -1
        key[v] = (min(a, b), max(a, b))
    groups = Counter(key.values())
    ties += sum(n - 1 for n in groups.values() if n > 1)
    order = sorted(vs, key=lambda v: (key[v], v))
    return {v: (i + 1) * sign[v] for i, v in enumerate(order)}, ties


def canon_route(raw, work):
    m, ties = canonical_map(raw)
    work['v17_residual_ties'] += ties
    rel = [tuple(m[abs(l)] if l > 0 else -m[abs(l)] for l in c) for c in raw]
    answer, model = F114.route(rel, work)
    if answer:
        model = {v: (model[abs(m[v])] if m[v] > 0 else not model[abs(m[v])]) for v in m}
    return answer, model


def step_of(t):
    return next((k[5:] for k in t['work'] if k.startswith('step_') and not k.startswith('step_detail')), None)


def panel(xs, truth, old_decided):
    rows = []
    for x in xs:
        t = trial([tuple(c) for c in x['raw']], truth[x['name']], canon_route, cutoff=True)
        rows.append(dict(name=x['name'], base=x['base'], new=t['answer'] is not None, step=step_of(t),
                         cpu=round(t['cpu_seconds'], 3), ties=t['work']['v17_residual_ties'],
                         old=old_decided[x['name']]))
    by = defaultdict(list)
    for r in rows:
        by[r['base']].append(r)
    return rows, dict(presentations=len(rows), gained=sum(r['new'] and not r['old'] for r in rows),
                      lost=sum(r['old'] and not r['new'] for r in rows),
                      one_presentation_old=sum(len({r['old'] for r in rs}) > 1 for rs in by.values()),
                      one_presentation_new=sum(len({r['new'] for r in rs}) > 1 for rs in by.values()),
                      sources_with_ties=sum(any(r['ties'] for r in rs) for rs in by.values()))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    out = {}
    v3rows = json.loads((V3.OUT / 'run.json').read_text())['rows']
    rows, out['v3'] = panel(V3.inputs()[0], {r['name']: r['truth'] for r in v3rows},
                            {r['name']: r['f114'] for r in v3rows})
    (OUT / 'v3_rows.json').write_text(json.dumps(rows))
    print(json.dumps(dict(v3=out['v3'])), flush=True)
    v13rows = json.loads((V13.OUT / 'run.json').read_text())['rows']
    rows, out['v13'] = panel(V13.inputs()[0], {r['name']: r['truth'] for r in v13rows},
                             {r['name']: r['decided'] for r in v13rows})
    (OUT / 'v13_rows.json').write_text(json.dumps(rows))
    print(json.dumps(dict(v13=out['v13'])), flush=True)
    f114 = {}
    for line in (F114.OUT / 'run.jsonl').read_text().splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            f114[(r['panel'], r['name'])] = r
    s, changed = Counter(), []
    with open(OUT / 'f114_rows.jsonl', 'w') as log:
        for x in F114.inputs():
            old = f114[(x['panel'], x['name'])]
            t = trial(x['raw'], old['truth'], canon_route, cutoff=True)
            new, step = t['answer'] is not None, step_of(t)
            s['inputs'] += 1
            s['gained'] += new and not old['new']
            s['lost'] += old['new'] and not new
            s['step_changed'] += new and old['new'] and step != old['new_step']
            s['budget'] += t['status'] == 'budget'
            s['inputs_with_ties'] += t['work']['v17_residual_ties'] > 0
            if new != old['new'] or (new and step != old['new_step']):
                changed.append(dict(panel=x['panel'], name=x['name'], old=old['new'], new=new,
                                    old_step=old['new_step'], new_step=step, cpu=round(t['cpu_seconds'], 3)))
            log.write(json.dumps(dict(panel=x['panel'], name=x['name'], new=new, step=step,
                                      cpu=round(t['cpu_seconds'], 3), status=t['status'],
                                      ties=t['work']['v17_residual_ties'])) + '\n')
    out['f114'] = dict(s)
    out['f114_changed'] = changed
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != 'f114_changed'}, indent=1))


if __name__ == '__main__':
    main()
