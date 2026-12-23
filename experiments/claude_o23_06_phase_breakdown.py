"""O23-06: the recorded phase breakdown (solve / emission / in-process verify) against the worker total.
Inputs (read only): the three logs that carry phase fields (s19-02-quiet, d17-02-budget, k20-20-exit-records), the
producer formula at S19-02's result commit (D17-02's module, asserted with git show), N23-09's records (which rows
qualify), L22-04's verdict labels, K20-21's run rows (witness digests taken at execution) and the D20-05 per-call units.
  readings   every phase field of every row in the three logs classed as positive, zero (a recorded 0.0), null (gate
             route, no stage events) or absent (no field);
  sums       for each row with all three phases: stored sum, worker total, residual = worker - sum; the producer formula
             makes the residual the worker CPU before the route's start stage (startup, parsing, earlier routes), which
             the row does not store. Each phase is rounded to 3 decimals separately, so the residual carries up to
             +-0.0015 of rounding;
  overlap    the inputs (full source digests) of the qualifying phase rows against the inputs whose own run row carries
             a witness digest taken at execution (K20-21), with verdicts; per-call witness digests hashed after the call
             (D20-05 units) listed separately.
No producer, checker or solver is run.
Output: experiments/results/o23-06-phase-breakdown/phases.json
Run from the repository root: python3 -m experiments.claude_o23_06_phase_breakdown
Written by Opus (Claude Opus 5.5) for todo.md task O23-06.
"""
from collections import Counter
from decimal import Decimal
import json
from pathlib import Path
import subprocess

R = Path('experiments/results')
OUT = Path('experiments/results/o23-06-phase-breakdown')
LOGS = ['s19-02-quiet/runs.jsonl', 'd17-02-budget/runs.jsonl', 'k20-20-exit-records/runs.jsonl']
PHASES = ('solve_cpu', 'emission_cpu', 'inprocess_verify_cpu')
FORMULA = ["st = {e['stage']: e['cpu'] for e in ev if 'stage' in e}",
           "t_route = st.get(f'route_{route}')",
           "out = dict(route=route, worker_cpu=fin['cpu'] if fin else 10.0)",
           "solve_cpu=round(t_emit - (t_route or 0), 3), emission_cpu=round(t_ver - t_emit, 3), inprocess_verify_cpu=round(fin['cpu'] - t_ver, 3)",
           "note='route without stage events (gate route): only worker CPU'"]


def D(x):
    return Decimal(str(x))


def kind(row, p):
    if p not in row:
        return 'absent'
    v = row[p]
    return 'null' if v is None else 'zero' if v == 0 else 'positive' if v > 0 else 'negative'


def main():
    text = subprocess.run(['git', 'show', 'ce3bc2e98:experiments/claude_d17_02_budget.py'], capture_output=True, text=True, check=True).stdout
    assert all(s in text for s in FORMULA)
    labels = {r['source']: r['verdict'] for r in json.loads((R / 'l22-04-selection-reconcile/selection.json').read_bytes())['rows']}
    w6 = {r['id']: r['bytes_sha256'] for r in map(json.loads, (R / 'x251-php-table/w6/run.jsonl').read_text().splitlines())}
    qual = {e['at'] for e in json.loads((R / 'n23-09-timing-records/records.json').read_bytes())['records'] if e['fit']}
    readings, rows = {}, []
    for log in LOGS:
        c = Counter()
        for i, line in enumerate((R / log).read_text().splitlines(), 1):
            r = json.loads(line)
            ks = tuple(kind(r, p) for p in PHASES)
            for p, k in zip(PHASES, ks):
                c[f'{p}: {k}'] += 1
            if all(k in ('positive', 'zero') for k in ks):
                at = f'{log} line {i} $'
                s = sum(D(r[p]) for p in PHASES)
                res = D(r['worker_cpu']) - s
                rows.append(dict(at=at, id=r['id'], arm=r['arm'], route=r['route'], source=w6[r['id']],
                                 verdict=labels.get(w6[r['id']]), qualifying=at in qual,
                                 phases={p: str(r[p]) for p in PHASES}, zero_phases=[p for p, k in zip(PHASES, ks) if k == 'zero'],
                                 stored_sum=str(s), worker=str(r['worker_cpu']), residual=str(res),
                                 residual_reading='worker CPU before the route start stage (not stored), +-0.0015 rounding',
                                 checker_cpu=str(r['checker_cpu']), total_cpu=str(r['total_cpu']), fits_10s=r['fits_10s']))
            elif any(k in ('positive', 'zero') for k in ks):
                rows.append(dict(at=f'{log} line {i} $', id=r['id'], arm=r['arm'], partial=dict(zip(PHASES, ks))))
        readings[log] = dict(rows=i, fields=dict(sorted(c.items())))
    full = [r for r in rows if 'partial' not in r]
    assert not [r for r in rows if 'partial' in r]
    assert all(D(r['residual']) >= D('-0.0015') for r in full)
    assert all(D(r['stored_sum']) <= D(r['worker']) + D('0.0015') for r in full)
    q = [r for r in full if r['qualifying']]
    assert len(q) == 12
    phase_src = sorted({r['source'] for r in q})
    k21 = json.loads((R / 'k20-21-r1908-fresh/run.json').read_bytes())['rows']
    prefixes = {r['name']: r['sha256'] for r in json.loads((R / 'r19-08-skyscrapers9/manifest.json').read_bytes())}
    exec_src = sorted({prefixes[r['name']] for r in k21 if r.get('witness_sha256') and r['result'] == 'certified'})
    after = {}
    for u in json.loads((R / 'd20-05-replay-index/index.json').read_bytes())['units']:
        after[(u['run'], u['tag'])] = u['files']
    per_call = Counter()
    for r in q:
        f = after.get(('S19-02', f"{r['id']}__{r['arm']}"))
        r['per_call_witness'] = ({k: v['sha256'] for k, v in f.items() if k != 'cnf'} if f else None)
        per_call['per-call witness file hashed after the call (D20-01 via D20-05)' if f else 'none'] += 1
    resid = sorted((D(r['residual']), r['id'], r['arm']) for r in q)
    summary = dict(
        readings=readings,
        rows_with_all_three=len(full), qualifying=len(q), not_qualifying=[dict(id=r['id'], arm=r['arm'], total_cpu=r['total_cpu'])
                                                                      for r in full if not r['qualifying']],
        qualifying_inputs={s[:12]: labels[s] for s in phase_src},
        qualifying_by_verdict=dict(Counter(labels[s] for s in phase_src)),
        zero_readings=[dict(id=r['id'], arm=r['arm'], phases=r['zero_phases']) for r in full if r['zero_phases']],
        residual=dict(min=str(resid[0][0]), max=str(resid[-1][0]),
                      by_input={i: sorted({str(D(r['residual'])) for r in q if r['id'] == i}) for i in sorted({r['id'] for r in q})}),
        sum_equals_worker=sum(abs(D(r['residual'])) <= D('0.0015') for r in q),
        execution_witness_inputs={s[:12]: labels[s] for s in exec_src},
        execution_witness_by_verdict=dict(Counter(labels[s] for s in exec_src)),
        overlap=sorted(set(phase_src) & set(exec_src)),
        per_call_witness=dict(per_call))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'phases.json').write_text(json.dumps(dict(summary=summary, formula=FORMULA, rows=full), indent=1, sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
