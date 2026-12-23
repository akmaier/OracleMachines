"""P24-02: reconcile the timing and replay outcomes of the eight producer logs.
Inputs (read only): every row of the eight logs behind N23-09's records (all sections that hold call rows, untouched);
the producers' fit rule and replay labels at their result commits (git show, snippets asserted); N23-09's record()
(imported unchanged); O23-05's control rows (fields.json); the evening audit's ledger, kept as a separate column.
  per row    three signals on the same row:
               reported   the stored fits_10s flag (true / false / absent), and the stored total where present;
               numerical  worker + checker_cpu <= 10 in Decimal (or 'not computable' when a reading is absent);
               outcome    the stored replay label: explicit success (':ok'), explicit failure (':FAIL', 'missing'), or
                          missing outcome (no label);
             and three rules applied to them: the producer's own rule (total <= 10 and replay endswith 'ok'), N23-09's
             fit (result certified and sum <= 10; imported) and a strict rule (sum <= 10 and an explicit success);
  disagree   every untouched row where the stored flag differs from the producer rule or from the strict rule, or where
             N23-09's fit differs from the strict rule;
  summaries  K20-22's stored section summaries against its rows;
  controls   per log, O23-05's control row (a genuine success) and in-memory copies of it: outcome removed, explicit
             failure (the producer's own failure label), checker reading removed, and a failure label whose message ends
             in 'ok'; each classed by the three rules with the stale stored flag kept;
  independent the evening audit's replay of the same (run, call), where one exists; never merged with the log outcome.
No producer, checker or solver is run.
Output: experiments/results/p24-02-fit-outcome/fit_outcome.json
Run from the repository root: python3 -m experiments.claude_p24_02_fit_outcome
Written by Opus (Claude Opus 5.5) for todo.md task P24-02.
"""
from collections import Counter
import copy
from decimal import Decimal
import json
from pathlib import Path
import subprocess

from experiments.claude_m23_07_call_identity import resolve
from experiments import claude_n23_09_timing_records as N9
from experiments.claude_o23_02_bundle_provenance import call_of

R = Path('experiments/results')
OUT = Path('experiments/results/p24-02-fit-outcome')
LIMIT = Decimal('10')
# log: (sections holding rows, worker field, result commit, producer failure label for a copy)
LOGS = {
    'k20-22-replay-cpu/run.json': (['$.r1901.rows', '$.y2018.rows'], 'cpu', 'e990a4ff9', 'cert:FAIL'),
    'k20-21-r1908-fresh/run.json': (['$.rows'], 'cpu', 'da8e5cc9f', 'cert:FAIL'),
    't19-15-23/run.json': (['$.T19-15', '$.T19-23'], 'cpu', 'ad0395385', 'model:FAIL proof check failed'),
    's19-02-quiet/runs.jsonl': (None, 'worker_cpu', 'ce3bc2e98', 'cert:FAIL step 3: clause not RUP'),
    'd17-02-budget/runs.jsonl': (None, 'worker_cpu', 'e98aae10d', 'cert:FAIL step 3: clause not RUP'),
    'k20-20-exit-records/runs.jsonl': (None, 'worker_cpu', '04466ac3d', 'cert:FAIL'),
    'd17-01-ag1-repeats/runs.jsonl': (None, 'cpu', '13f524a01', 'model:FAIL clause 1 unsatisfied'),
    'r19-02-low-load/runs.jsonl': (None, 'cpu', '19d14586c', 'cert:FAIL step 3: clause not RUP'),
}
RULES = [
    ('e990a4ff9', 'experiments/claude_k20_22_replay_cpu.py', "r['fits_10s'] = r['total'] <= 10.0 and r['replay'].endswith('ok')"),
    ('e990a4ff9', 'experiments/claude_k20_22_replay_cpu.py', "return f\"{kind}:{'ok' if pr.returncode == 0 else 'FAIL'}\", cpu"),
    ('e990a4ff9', 'experiments/claude_k20_22_replay_cpu.py', "return 'missing', None, None"),
    ('e98aae10d', 'experiments/claude_d17_02_budget.py', "row['fits_10s'] = row['total_cpu'] <= 10.0 and row['replay'].endswith('ok')"),
    ('04466ac3d', 'experiments/claude_k20_20_exit_records.py', "row['fits_10s'] = row['total_cpu'] <= 10.0 and row['replay'].endswith('ok')"),
    ('e98aae10d', 'experiments/claude_x207_replay_v8.py', "return 'cert:' + ('ok' if pr.returncode == 0 else 'FAIL ' + pr.stdout.strip()[:80])"),
    ('e98aae10d', 'experiments/claude_x207_replay_v8.py', "return 'model:' + ('ok' if pr.returncode == 0 else 'FAIL ' + pr.stdout.strip()[:80])"),
]


def num(x):
    return Decimal(str(x)) if isinstance(x, (int, float)) and not isinstance(x, bool) else None


def rows_of(name, sections):
    if sections is None:
        lines = (R / name).read_text().splitlines()
        return [(f'line {i + 1} $', json.loads(l)) for i, l in enumerate(lines) if l.strip()]
    d = json.loads((R / name).read_bytes())
    out = []
    for sec in sections:
        o = d
        for k in sec[2:].split('.'):
            o = o[k]
        out += [(f'{sec}[{i}]', r) for i, r in enumerate(o)]
    return out


def outcome(label):
    if label is None:
        return 'missing outcome'
    if label.endswith(':ok'):
        return 'explicit success'
    if ':FAIL' in label or label == 'missing':
        return 'explicit failure'
    return 'other label'


def signals(row, worker):
    w, c = num(row.get(worker)), num(row.get('checker_cpu'))
    s = w + c if w is not None and c is not None else None
    total_key = 'total' if 'total' in row else 'total_cpu' if 'total_cpu' in row else None
    total = num(row[total_key]) if total_key else None
    label = row.get('replay')
    oc = outcome(label)
    producer = (total if total is not None else s) is not None and (total if total is not None else s) <= LIMIT \
        and isinstance(label, str) and label.endswith('ok')
    strict = s is not None and s <= LIMIT and oc == 'explicit success'
    n9 = N9.record('G', 'x', row, worker, None, 'copy', None)['fit']
    reported = row.get('fits_10s', 'absent')
    return dict(result=row.get('result'), reported=reported, total=str(total) if total is not None else None,
                sum=str(s) if s is not None else None,
                numerical='not computable' if s is None else 'sum <= 10' if s <= LIMIT else 'sum > 10',
                outcome=oc, label=label, producer_rule=producer, n23_09_fit=n9, strict=strict)


def disagreements(sg):
    out = []
    if sg['reported'] != 'absent' and sg['reported'] != sg['producer_rule']:
        out.append('stored flag differs from the producer rule')
    if sg['reported'] != 'absent' and sg['reported'] != sg['strict']:
        out.append('stored flag differs from the strict rule')
    if sg['n23_09_fit'] != sg['strict']:
        out.append('N23-09 fit differs from the strict rule')
    if sg['total'] is not None and sg['sum'] is not None and Decimal(sg['total']) != Decimal(sg['sum']):
        out.append('stored total differs from worker + checker')
    return out


def main():
    for commit, path, snippet in RULES:
        text = subprocess.run(['git', 'show', f'{commit}:{path}'], capture_output=True, text=True, check=True).stdout
        assert snippet in text, (commit, path, snippet)
    recs = {e['at']: e for e in json.loads((R / 'n23-09-timing-records/records.json').read_bytes())['records']}
    w6 = {r['id']: r['bytes_sha256'] for r in map(json.loads, (R / 'x251-php-table/w6/run.jsonl').read_text().splitlines())}
    prefixes = {r['name']: r['sha256'] for r in json.loads((R / 'r19-08-skyscrapers9/manifest.json').read_bytes())}
    ledger = {(e['run'], e['call']): e for e in json.loads((R / 'cnf-opus-dec23-evening-review/audit.json').read_bytes())['verified']}
    o5 = json.loads((R / 'o23-05-timing-fields/fields.json').read_bytes())['logs']
    rows, logs = [], {}
    for name, (sections, worker, commit, fail) in LOGS.items():
        rs = rows_of(name, sections)
        mine = []
        for pos, row in rs:
            at = f'{name} {pos}'
            sg = signals(row, worker)
            ind = None
            if at in recs:
                run, call, src, _ = call_of(recs[at], w6, prefixes)
                e = ledger.get((run, call))
                ind = (dict(run=run, call=call, evening_replay=f"checked ({e['verifier']}, {e['label']})") if e else
                       dict(run=run, call=call, evening_replay='no independent replay of this call'))
            x = dict(at=at, n23_09_record=at in recs, independent=ind, disagreements=disagreements(sg), **sg)
            mine.append(x)
        rows += mine
        # controls on in-memory copies of O23-05's control row
        base_at = o5[name]['control_base']['at']
        base = resolve(str(R / name), base_at.split(' ', 1)[1])
        variants = {'unchanged (genuine success)': base}
        v = copy.deepcopy(base); v.pop('replay'); variants['outcome removed'] = v
        v = copy.deepcopy(base); v['replay'] = fail; variants['explicit failure (producer label)'] = v
        v = copy.deepcopy(base); v.pop('checker_cpu'); variants['checker reading removed'] = v
        v = copy.deepcopy(base); v['replay'] = 'cert:FAIL lemma 7: ok'; variants["failure label whose message ends in 'ok'"] = v
        controls = []
        for k, v in variants.items():
            sg = signals(v, worker)
            controls.append(dict(copy=k, reported_stale=sg['reported'], outcome=sg['outcome'], numerical=sg['numerical'],
                                 producer_rule=sg['producer_rule'], n23_09_fit=sg['n23_09_fit'], strict=sg['strict']))
        o5c = {c['copy']: c['n23_09']['fit'] for c in o5[name]['controls']}
        assert o5c == {'checker_cpu removed': controls[3]['n23_09_fit'], 'replay label removed': controls[1]['n23_09_fit']}, name
        logs[name] = dict(
            result_commit=commit, rows=len(mine), n23_09_records=sum(x['n23_09_record'] for x in mine),
            signals=dict(Counter(f"reported {x['reported']} / {x['numerical']} / {x['outcome']}" for x in mine)),
            rules=dict(Counter(f"producer {x['producer_rule']} / N23-09 {x['n23_09_fit']} / strict {x['strict']}" for x in mine)),
            disagreements=[dict(at=x['at'], disagreements=x['disagreements'], reported=x['reported'], sum=x['sum'],
                                total=x['total'], label=x['label'], result=x['result']) for x in mine if x['disagreements']],
            control_base=base_at, controls=controls)
    assert sum(x['n23_09_record'] for x in rows) == len(recs) == 283
    k22 = json.loads((R / 'k20-22-replay-cpu/run.json').read_bytes())
    k22_summary = {}
    for sec in ('r1901', 'y2018'):
        mine = [x for x in rows if x['at'].startswith(f'k20-22-replay-cpu/run.json $.{sec}.')]
        st = k22[sec]['summary']
        k22_summary[sec] = dict(stored={k: st[k] for k in ('calls', 'certified', 'fits_10s')},
                                rows=dict(calls=len(mine), certified=sum(x['result'] == 'certified' for x in mine),
                                          fits_10s=sum(x['reported'] is True for x in mine)))
    sel = [x for x in rows if x['n23_09_record']]
    summary = dict(
        rows=len(rows), n23_09_records=len(sel),
        outcome=dict(Counter(x['outcome'] for x in rows)),
        reported=dict(Counter(str(x['reported']) for x in rows)),
        untouched_disagreements=dict(Counter(d for x in rows for d in x['disagreements'])),
        untouched_disagreement_rows=sum(bool(x['disagreements']) for x in rows),
        stored_false_with_success=dict(Counter(f"{x['at'].split(' ')[0]}: {x['numerical']}" for x in rows
                                               if x['reported'] is False and x['outcome'] == 'explicit success')),
        selection=dict(strict=sum(x['strict'] for x in sel), n23_09_fit=sum(x['n23_09_fit'] for x in sel),
                       producer_rule=sum(x['producer_rule'] for x in sel),
                       reported=dict(Counter(str(x['reported']) for x in sel))),
        independent=dict(Counter(f"{x['outcome']} / {x['independent']['evening_replay'].split(' (')[0]}"
                                 for x in sel)),
        k20_22_summaries=k22_summary,
        controls=dict(Counter(f"{c['copy']}: producer {c['producer_rule']} / N23-09 {c['n23_09_fit']} / strict {c['strict']} / stale flag {c['reported_stale']}"
                              for v in logs.values() for c in v['controls'])))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'fit_outcome.json').write_text(json.dumps(dict(summary=summary, rule_code=RULES, logs=logs, rows=rows),
                                                     indent=1, sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
