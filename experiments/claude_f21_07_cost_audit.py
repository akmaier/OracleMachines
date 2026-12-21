"""F21-07: audit of Z20-23's cost summary from its saved run.json (no rerun).
Per certified call: worker CPU and four checker figures kept apart --
  v11            the v11 replay's per-child CPU (always run);
  indicated      the single checker Z20-23's text names for that certificate kind (v4_fast for oracle-cert-4 capacity,
                 v11 otherwise) -- the one a budget statement should use;
  minimum        the smallest checker CPU actually observed for the call;
  all checks     the SUM of every checker actually run on the call (v11 + v4_fast where both ran) = what the batch spent.
Totals worker + checker for each; 'fit' only for the indicated checker. Fits are deduplicated by original source within
each scenario (W20-11 n = 34 has one original, W20-16 four, W20-15 four originals over six pairs). Statements in the Z20-23
doc that are hypothetical (a cost under a checker that did not run, e.g. 'with v11 alone') are flagged. Y20-16's five
calls are verified to be timeouts at the 10 s clock with no certificate and no checker run.
Run from the repository root: python3 -m experiments.claude_f21_07_cost_audit
Written by Opus (Claude Opus 5.5) for todo.md task F21-07.
"""
import json
from pathlib import Path

R = Path('experiments/results')
OUT = R / 'f21-07-cost-audit'


def main():
    z = json.loads((R / 'z20-23-quiet-batch/run.json').read_text())
    calls = []
    for j, c in enumerate(z['w2011']['calls']):
        calls.append(('W20-11', 'langford_n34', f'n34_{j}', c))
    for c in z['w2015']['pairs']:
        calls.append(('W20-15', c['id'], f"{c['id']}__{c['arm']}", c))
    for c in z['w2016']['rows']:
        calls.append(('W20-16', c['name'], f"{c['name']}_{c['run']}", c))
    rows = []
    for sc, orig, tag, c in calls:
        if c['result'] != 'certified':
            rows.append(dict(scenario=sc, original=orig, call=tag, result=c['result']))
            continue
        v11 = c['checker_cpu']
        v4 = c.get('v4_fast', {}).get('checker_cpu') if c.get('v4_fast', {}).get('replay', '').endswith('ok') else None
        ind_name = 'v4_fast' if c.get('cert_format') == 'oracle-cert-4' else 'v11'
        ind = v4 if ind_name == 'v4_fast' else v11
        obs = [x for x in (v11, v4) if x is not None]
        w = c['cpu']
        rows.append(dict(scenario=sc, original=orig, call=tag, result='certified', worker=w, v11=v11, v4_fast=v4, indicated=ind_name,
                         indicated_cpu=ind, minimum_cpu=min(obs), all_checks_cpu=round(sum(obs), 3),
                         total_v11=round(w + v11, 3), total_indicated=round(w + ind, 3), total_minimum=round(w + min(obs), 3),
                         total_all_checks=round(w + sum(obs), 3), fit_indicated=round(w + ind, 3) <= 10.0,
                         recorded_total_fastest=c.get('total_fastest'), recorded_matches=abs((c.get('total_fastest') or 0) - round(w + min(obs), 3)) < 1e-9))
    summ = {}
    for sc in ('W20-11', 'W20-15', 'W20-16'):
        rs = [r for r in rows if r['scenario'] == sc and r['result'] == 'certified']
        origs = sorted({r['original'] for r in rs})
        summ[sc] = dict(calls=len(rs), originals=len(origs),
                        fits_indicated_calls=sum(r['fit_indicated'] for r in rs),
                        fits_indicated_originals=sum(any(r['fit_indicated'] for r in rs if r['original'] == o) for o in origs),
                        originals_fitting_every_call=sum(all(r['fit_indicated'] for r in rs if r['original'] == o) for o in origs),
                        fits_v11_calls=sum(r['total_v11'] <= 10 for r in rs), fits_all_checks_calls=sum(r['total_all_checks'] <= 10 for r in rs),
                        checker_cpu_spent=round(sum(r['all_checks_cpu'] for r in rs), 3),
                        recorded_total_fastest_reproduced=all(r['recorded_matches'] for r in rs))
    y = z['y2016']['rows']
    y16 = dict(calls=len(y), all_timeouts=all(r['result'] == 'timeout' and r['cpu'] == 10.0 and r.get('answer') is None and 'checker_cpu' not in r for r in y),
               loads=[r['load'] for r in y])
    flags = [dict(statement='W20-15 doc: "With v11 alone, only 02798 v7k23 (9.444 s) would fit"', kind='mixed observed: v11 did run on all six pairs, '
                  'so this is an observed v11 total, not hypothetical; it is not the indicated checker for capacity certificates'),
             dict(statement='W20-15 "fits" column (worker + fastest accepting checker)', kind='uses the minimum of two checkers that both ran; '
                  'the indicated single checker gives the same values here because v4_fast was the faster on all five capacity pairs'),
             dict(statement='checker CPU actually spent per W20-15 pair', kind='v11 + v4_fast both ran on five pairs: the spent cost (all checks) exceeds '
                  'any single-checker total; no budget statement uses the spent cost')]
    out = dict(scenarios=summ, y20_16=y16, flags=flags, rows=rows)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'run.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps(dict(scenarios=summ, y20_16=y16), indent=1))
    for r in rows:
        if r['scenario'] == 'W20-15':
            print(r['call'], r['worker'], r['v11'], r['v4_fast'], r['indicated'], r['total_v11'], r['total_indicated'], r['total_all_checks'], r['fit_indicated'])


if __name__ == '__main__':
    main()
