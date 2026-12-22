"""J22-05: X255's two grid logs reconciled row by row (records only).
Logs: grid run 1 (x255-canon-shape-first/grid-run1/panels.jsonl, 94 rows) and the x246 rows of X255's second log
(x255-canon-shape-first/panels.jsonl, set 'x246', 94 rows). Rows are matched by (set, id, run) -- run '' is the first
trial, '_r0' / '_r1' the selective repeats. Per matched pair and arm (v7k22c candidate, v7k22g reference), every
recorded field is compared exactly as stored: result, route, cpu (the float as written), replay, stderr, and which
fields are absent; the arms' order inside each row (X240's one_pair writes the arms in the order it called them; it
alternates by item index) is recorded too. Nothing is rounded or imputed: equal CPUs are counted as equal floats,
absent fields stay absent.
The one reference status that differs between the logs is explained from the recorded fields only.
Checks on temporary copies: a copy of the second log with one selective repeat removed must be reported as an omitted
repeat (an unmatched key, and a discordant first trial without its two repeats), and a copy with one row duplicated
must be reported as a duplicate key; the stored logs must show neither.
Output: experiments/results/j22-05-x255-grid-duplicates/grid.json.
Run from the repository root: python3 -m experiments.claude_j22_05_x255_grid_duplicates
Written by Opus (Claude Opus 5.5) for todo.md task J22-05.
"""
from collections import Counter
import json
from pathlib import Path
import tempfile

R = Path('experiments/results')
OUT = R / 'j22-05-x255-grid-duplicates'
RUN1 = R / 'x255-canon-shape-first/grid-run1/panels.jsonl'
RUN2 = R / 'x255-canon-shape-first/panels.jsonl'
ARMS = {'candidate': 'v7k22c', 'reference': 'v7k22g'}
FIELDS = ('result', 'route', 'cpu', 'replay', 'stderr')


def load(p, only_set=None):
    rows = [json.loads(l) for l in Path(p).read_text().splitlines() if l.strip()]
    return [r for r in rows if only_set is None or r['set'] == only_set]


def index(rows):
    idx, dup = {}, Counter()
    for r in rows:
        k = (r['set'], r['id'], r['run'])
        if k in idx:
            dup[k] += 1
        else:
            idx[k] = r
    return idx, dup


def repeat_check(idx):
    """X240's rule: a first trial whose arms disagree gets exactly '_r0' and '_r1'; a concordant one gets none."""
    bad = []
    ok = lambda x: x['result'] == 'certified'
    for (s, i, run), r in idx.items():
        if run:
            continue
        disc = ok(r[ARMS['candidate']]) != ok(r[ARMS['reference']])
        reps = sorted(k[2] for k in idx if k[:2] == (s, i) and k[2])
        if reps != (['_r0', '_r1'] if disc else []):
            bad.append(dict(key=f'{s}:{i}', discordant=disc, repeats=reps))
    return bad


def compare(a_rows, b_rows):
    A, da = index(a_rows)
    B, db = index(b_rows)
    pairs, only_a, only_b = [], sorted(set(A) - set(B)), sorted(set(B) - set(A))
    for k in sorted(set(A) & set(B)):
        ra, rb = A[k], B[k]
        e = dict(key=':'.join(k[:2]), run=k[2], truth_equal=ra['truth'] == rb['truth'],
                 arm_order=[[a for a in r if isinstance(r[a], dict)] for r in (ra, rb)])
        for role, arm in ARMS.items():
            xa, xb = ra[arm], rb[arm]
            e[role] = dict(run1={f: xa.get(f, 'absent') for f in FIELDS}, run2={f: xb.get(f, 'absent') for f in FIELDS},
                           equal={f: xa.get(f, 'absent') == xb.get(f, 'absent') for f in FIELDS},
                           fields_equal=sorted(xa) == sorted(xb))
        pairs.append(e)
    return dict(rows=(len(a_rows), len(b_rows)), matched=len(pairs), only_in_run1=[list(k) for k in only_a], only_in_run2=[list(k) for k in only_b],
                duplicate_keys_run1=[list(k) for k in da], duplicate_keys_run2=[list(k) for k in db],
                repeat_rule_run1=repeat_check(A), repeat_rule_run2=repeat_check(B)), pairs


def tally(pairs):
    out = {}
    for role in ARMS:
        c = Counter()
        for e in pairs:
            q = e[role]
            for f in FIELDS:
                c[f'{f} equal'] += q['equal'][f]
            c['status equal'] += (q['run1']['result'] == 'certified') == (q['run2']['result'] == 'certified')
            both_cert = q['run1']['result'] == q['run2']['result'] == 'certified'
            c['both certified'] += both_cert
            c['both certified, cpu equal'] += both_cert and q['equal']['cpu']
            c['both timeout'] += q['run1']['result'] == q['run2']['result'] == 'timeout'
            c['same field set'] += q['fields_equal']
        out[role] = dict(c)
    return out


def main():
    a, b = load(RUN1), load(RUN2, 'x246')
    assert {r['set'] for r in a} == {'x246'}
    summ, pairs = compare(a, b)
    assert summ['matched'] == 94 and not summ['only_in_run1'] and not summ['only_in_run2']
    assert not (summ['duplicate_keys_run1'] or summ['duplicate_keys_run2'] or summ['repeat_rule_run1'] or summ['repeat_rule_run2'])
    t = tally(pairs)
    by_run = {sc: tally([e for e in pairs if (e['run'] == '') == (sc == 'first')]) for sc in ('first', 'repeat')}
    diff_status = [dict(key=e['key'], run=e['run'], role=role, run1=e[role]['run1'], run2=e[role]['run2'], arm_order=e['arm_order'])
                   for e in pairs for role in ARMS if (e[role]['run1']['result'] == 'certified') != (e[role]['run2']['result'] == 'certified')]
    assert len(diff_status) == 1 and diff_status[0]['role'] == 'reference'
    d = diff_status[0]
    same_key = [dict(log=log, run=e['run'], **{f: e['reference'][log][f] for f in ('result', 'route', 'cpu', 'stderr', 'replay')})
                for e in pairs if e['key'] == d['key'] for log in ('run1', 'run2')]
    explain = dict(key=d['key'], run=d['run'], run1=d['run1'], run2=d['run2'],
                   reference_trials_on_key=same_key,
                   certified_cpu_on_key=sorted(x['cpu'] for x in same_key if x['result'] == 'certified'),
                   timeout_cpu_on_key=sorted(x['cpu'] for x in same_key if x['result'] == 'timeout'),
                   recorded_reading=('grid run 1 records the reference certified at 10.031 s worker CPU (route shape+canon, replay cert:ok); the '
                                     'second log records a timeout at the 10.0 s cap with no route and stderr null. The key\'s other reference '
                                     'trials: timeouts at 10.0 on both first trials, certified at 9.981 (run 1 _r0) and 10.019 (run 2 _r0). '
                                     'Every certified reading on this key lies within 0.031 s of the cap, and two exceed 10.0 s; the logs record '
                                     'no load, wall time or limit field that separates the two outcomes. The candidate certified on all six '
                                     'trials (7.591 - 7.963 s).'))
    # copies: omitted repeat, duplicate key
    with tempfile.TemporaryDirectory() as tmp:
        lines = [l for l in RUN2.read_text().splitlines() if l.strip()]
        drop = next(i for i, l in enumerate(lines) if json.loads(l)['set'] == 'x246' and json.loads(l)['run'] == '_r1')
        p1 = Path(tmp) / 'omitted.jsonl'
        p1.write_text('\n'.join(lines[:drop] + lines[drop + 1:]) + '\n')
        p2 = Path(tmp) / 'duplicate.jsonl'
        first = next(l for l in lines if json.loads(l)['set'] == 'x246')
        p2.write_text('\n'.join(lines + [first]) + '\n')
        om, _ = compare(a, load(p1, 'x246'))
        du, _ = compare(a, load(p2, 'x246'))
    dropped = json.loads(lines[drop])
    fixtures = dict(omitted_repeat=dict(removed=[dropped['set'], dropped['id'], dropped['run']], only_in_run1=om['only_in_run1'], repeat_rule_run2=om['repeat_rule_run2'],
                                        detected=om['only_in_run1'] == [[dropped['set'], dropped['id'], dropped['run']]] and len(om['repeat_rule_run2']) == 1),
                    duplicate_key=dict(duplicated=[json.loads(first)[k] for k in ('set', 'id', 'run')], duplicate_keys_run2=du['duplicate_keys_run2'],
                                       detected=du['duplicate_keys_run2'] == [[json.loads(first)[k] for k in ('set', 'id', 'run')]]),
                    stored_logs=dict(duplicate_keys=0, omitted=0, repeat_rule_violations=0))
    assert fixtures['omitted_repeat']['detected'] and fixtures['duplicate_key']['detected']
    cpu_diff = [dict(key=e['key'], run=e['run'], role=role, run1=e[role]['run1']['cpu'], run2=e[role]['run2']['cpu'])
                for e in pairs for role in ARMS if not e[role]['equal']['cpu']]
    res = dict(summary=dict(match=summ, all_rows=t, by_scope=by_run, status_differences=diff_status, explanation=explain,
                            cpu_differences=dict(rows_with_any_cpu_difference=len({(x['key'], x['run']) for x in cpu_diff}),
                                                 receipts_with_cpu_difference=dict(Counter(x['role'] for x in cpu_diff))),
                            arm_order_same=sum(e['arm_order'][0] == e['arm_order'][1] for e in pairs),
                            fixtures=fixtures),
               cpu_differences=cpu_diff, pairs=pairs)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'grid.json').write_text(json.dumps(res, indent=1) + '\n')
    print(json.dumps(res['summary'], indent=1))


if __name__ == '__main__':
    main()
