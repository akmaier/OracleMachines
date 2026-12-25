"""E25-06: the exit and witness fields behind the E25-05 timing companion.
Each of the 282 qualifying positions is read again from its original log, one of eight:
  d17-01-ag1-repeats/runs.jsonl, d17-02-budget/runs.jsonl, k20-20-exit-records/runs.jsonl,
  k20-21-r1908-fresh/run.json, k20-22-replay-cpu/run.json, r19-02-low-load/runs.jsonl, s19-02-quiet/runs.jsonl,
  t19-15-23/run.json.
Every log in the working tree must equal the history revision D25-02 recorded for it. Two kinds of field are kept
apart:
  at execution  what the run wrote into its own log row: result, route, in-run replay status, exit record (only
                K20-20 has one), the clock field C25-05 uses (cpu or worker_cpu), total and fits_10s where present, an
                input digest (`sha256`, D17-01 and R19-02) and a witness digest (`witness_sha256`, K20-21);
  retained later  the Dec 23 evening review's verified record with the same run, producer tag and input digest, whose
                role digests come from deposits made after the run, and the E25-05 class.
Reconciliation, all asserted: each position's row exists and names the same original; its clock and exit agree with
C25-05; the class counts equal E25-05 (213 exact, 18 same run other tag, 15 equal bytes in another run, 6 different
set, 30 unsupported); the six different sets, five clean exits and thirty unsupported joins are listed with their
fields; every logged input digest equals the source and every logged witness digest equals the retained record's
witness; the 199 K20-22 positions stay pooled. Each companion match must be a certified row with a successful in-run
replay.
Controls on copies of log rows: a K20-21 row with its witness digest changed, a K20-20 row without its exit record and
a D17-01 row with another input digest are each reported.
No producer, solver or checker is run, and no timing is redone. Nothing outside this task's output directory is written.
Outputs: experiments/results/e25-06-exit-witness/{fields.csv, exit_witness.json}
Run from the repository root: python3 -m experiments.claude_e25_06_exit_witness
Written by Opus (Claude Opus 5.5) for todo.md task E25-06.
"""
from collections import Counter, defaultdict
import copy
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

R = Path('experiments/results')
OUT = R / 'e25-06-exit-witness'
PINS = {'e25-05-timing-companion/positions.csv': '44a78233072e9070d4dc9c698f3a2aa11d68033e8de62d614eb97f08e18988dc',
        'e25-05-timing-companion/timing_companion.csv':
            '00b463cd4ba026a816e16a610001266a1076937b6ce72be66f6c7eae0f227e58',
        'c25-05-timing-inputs/timing_inputs.json': '2a49578c591a7be192d13ea6f1ec26cb8b58deb1aa79d4f8bd77ac12996d563d',
        'cnf-opus-dec23-evening-review/audit.json': 'a39a3f249e68797b4d64ac6bce8d94ec4bf9769b26619a746e10b2b9e2ae87c2',
        'c25-07-portable-manifest/manifest.json': '7675497a234aa9bc3fc7f4daa0e4590a9434314885326b27f53bffd3bc08fd3a',
        'd25-06-timing-overlap/overlap.json': 'df084e4555c289ac6801a66978bf80f7006fc049076b98d3251a4942ebe9d313',
        'd25-02-recovery-export/recovery_export.json':
            '2dd9117769c0ff8985ebcb04762ea13eaf67dbdd35b30098c6db64cbf27ffb44'}
LOGS = ['d17-01-ag1-repeats/runs.jsonl', 'd17-02-budget/runs.jsonl', 'k20-20-exit-records/runs.jsonl',
        'k20-21-r1908-fresh/run.json', 'k20-22-replay-cpu/run.json', 'r19-02-low-load/runs.jsonl',
        's19-02-quiet/runs.jsonl', 't19-15-23/run.json']
SAME_SET = ('exact', 'same_run_tag', 'other_run_bytes')


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def rows_of(p):
    return list(csv.DictReader(pinned(p).decode().splitlines()))


def locate(text, log, where):
    """the row at a C25-05 position: `line N $` in a JSONL log, a `$.a.b[i]` path in a JSON log"""
    if log.endswith('.jsonl'):
        n = int(re.fullmatch(r'line (\d+) \$', where).group(1))
        return json.loads(text.splitlines()[n - 1])
    x = json.loads(text)
    for key, index in re.findall(r'\.([^.\[]+)|\[(\d+)\]', where[1:]):
        x = x[key] if key else x[int(index)]
    return x


def execution(row, log):
    ex = row.get('exit')
    return dict(
        result=row.get('result'), route=row.get('route'), replay=row.get('replay'),
        exit=(f"returncode {ex['returncode']}, {ex.get('cls')}" if isinstance(ex, dict) else 'not logged'),
        clock_field='worker_cpu' if 'worker_cpu' in row else 'cpu',
        clock=str(row.get('worker_cpu', row.get('cpu'))),
        total=str(row.get('total_cpu', row.get('total', ''))), fits_10s=str(row.get('fits_10s', '')),
        input_digest=row.get('sha256'), witness_digest=row.get('witness_sha256'))


def compare(e, h, later):
    """what the execution fields say against the source and the retained record"""
    notes = []
    if e['input_digest'] is not None and e['input_digest'] != h:
        notes.append('logged input digest differs from the source')
    if e['witness_digest'] is not None:
        if later is None:
            notes.append('logged witness digest, no retained record')
        elif e['witness_digest'] not in later['hashes'].values():
            notes.append('logged witness digest differs from the retained record')
    return notes


def main():
    positions = rows_of('e25-05-timing-companion/positions.csv')
    companion = rows_of('e25-05-timing-companion/timing_companion.csv')
    c05 = {p['position']: p for p in json.loads(pinned('c25-05-timing-inputs/timing_inputs.json'))['positions']}
    verified = json.loads(pinned('cnf-opus-dec23-evening-review/audit.json'))['verified']
    manifest = {e['source']: e for e in json.loads(pinned('c25-07-portable-manifest/manifest.json'))['manifest']}
    d06 = {r['position']: r for r in json.loads(pinned('d25-06-timing-overlap/overlap.json'))['records']}
    hist = {r['path']: r for r in json.loads(pinned('d25-02-recovery-export/recovery_export.json'))['history_references']}
    assert len(positions) == len(c05) == 282 and len(companion) == 215

    texts, history = {}, {}
    for log in LOGS:
        path = str(R / log)
        texts[log] = Path(path).read_text()
        old = subprocess.run(['git', 'show', f"{hist[path]['commit']}:{path}"], capture_output=True, text=True,
                             check=True).stdout
        assert old == texts[log]
        history[log] = dict(rev=hist[path]['rev'], blob=hist[path]['blob'], identical_to_working_tree=True,
                            sha256=sha256(texts[log].encode()).hexdigest())
    assert {p['log'] for p in positions} == set(LOGS)

    out, reports = [], defaultdict(list)
    for p in positions:
        log, where = p['position'].split(' ', 1)
        assert log == p['log']
        row = locate(texts[log], log, where)
        c = c05[p['position']]
        assert row.get('id', row.get('name')) == p['id'] == c['id']
        e = execution(row, log)
        assert e['clock'] == p['final_cpu'] == c['final_cpu']
        assert (e['exit'] == 'not logged') == (c['exit'] == 'not recorded')
        if e['exit'] != 'not logged':
            assert c['exit'] == 'return code 0' and e['exit'].startswith('returncode 0')
        later = verified[int(re.search(r'\[(\d+)\]', p['verified_record']).group(1))] if p['verified_record'] else None
        if later:
            assert (later['run'], later['call'], later['hashes']['cnf']) == (p['run'], p['tag'], p['source'])
        notes = compare(e, p['source'], later)
        assert not notes, (p['position'], notes)
        sel = dict((k, x['sha256']) for k, x in manifest[p['source']]['set']['roles'].items())
        witness_role = next((k for k in ('model.json', 'cert.json') if later and k in later['hashes']), '')
        out.append(dict(
            position=p['position'], id=p['id'], log=log, run=p['run'], tag=p['tag'], cls=p['cls'], clock_class=p['clock'],
            **{f'exec_{k}': ('' if v is None else v) for k, v in e.items()},
            exec_input_digest_vs_source=('equals' if e['input_digest'] == p['source'] else 'not logged')
            if e['input_digest'] is None or e['input_digest'] == p['source'] else 'differs',
            exec_witness_vs_retained=('not logged' if e['witness_digest'] is None else
                                      'equals' if later and e['witness_digest'] == later['hashes'].get(witness_role)
                                      else 'differs'),
            exec_witness_vs_selected=('not logged' if e['witness_digest'] is None else
                                      'equals' if e['witness_digest'] == sel.get(witness_role) else 'differs'),
            later_record=p['verified_record'], later_witness_role=witness_role,
            later_witness_sha256=later['hashes'].get(witness_role, '') if later else ''))
        if p['cls'] == 'different_set':
            reports['different_set'].append(out[-1])
        if e['exit'] != 'not logged':
            reports['clean_exit'].append(out[-1])
        if p['cls'] == 'unsupported':
            reports['unsupported'].append(out[-1])

    counts = Counter(r['cls'] for r in out)
    assert counts == {'exact': 213, 'same_run_tag': 18, 'other_run_bytes': 15, 'different_set': 6, 'unsupported': 30}
    # the six different sets
    ds = reports['different_set']
    assert Counter(r['log'] for r in ds) == {'k20-21-r1908-fresh/run.json': 4, 's19-02-quiet/runs.jsonl': 2}
    assert all(r['exec_witness_vs_retained'] == 'equals' and r['exec_witness_vs_selected'] == 'differs'
               for r in ds if r['log'].startswith('k20-21'))
    assert all(r['exec_witness_vs_retained'] == 'not logged' for r in ds if r['log'].startswith('s19-02'))
    assert all(d06[r['position']]['relation'] == 'different set' for r in ds)
    # the five clean exits
    ce = reports['clean_exit']
    assert len(ce) == 5 and all(r['log'].startswith('k20-20') and r['cls'] == 'unsupported' for r in ce)
    assert all(r['exec_exit'] == 'returncode 0, clean' or r['exec_exit'].startswith('returncode 0') for r in ce)
    # the thirty unsupported joins
    un = reports['unsupported']
    assert Counter(r['log'] for r in un) == {'t19-15-23/run.json': 25, 'k20-20-exit-records/runs.jsonl': 5}
    assert all(not r['later_record'] for r in un)
    # pooled readings
    pooled = [r for r in out if r['clock_class'].startswith('pooled')]
    assert len(pooled) == 199 and all(r['log'].startswith('k20-22') for r in pooled)
    # the companion's matches
    by_pos = {r['position']: r for r in out}
    for c in companion:
        r = by_pos[c['match_position']]
        assert r['cls'] == c['match'] in SAME_SET and r['exec_result'] == 'certified'
        assert r['exec_replay'] in ('model:ok', 'cert:ok'), r
    fields = Counter((r['log'], r['exec_result'], r['exec_replay'], r['exec_exit'] != 'not logged',
                      r['exec_input_digest_vs_source'], r['exec_witness_vs_retained']) for r in out)

    # controls on copies of log rows
    controls = {}
    k21 = next(r for r in out if r['log'].startswith('k20-21') and r['exec_witness_digest'])
    p = next(x for x in positions if x['position'] == k21['position'])
    row = copy.deepcopy(locate(texts[k21['log']], k21['log'], k21['position'].split(' ', 1)[1]))
    row['witness_sha256'] = sha256(b'other witness').hexdigest()
    later = verified[int(re.search(r'\[(\d+)\]', p['verified_record']).group(1))]
    controls[f"{k21['position']}: witness digest changed"] = compare(execution(row, k21['log']), p['source'], later)
    k20 = ce[0]
    row = copy.deepcopy(locate(texts[k20['log']], k20['log'], k20['position'].split(' ', 1)[1]))
    del row['exit']
    got = execution(row, k20['log'])['exit']
    controls[f"{k20['position']}: exit record removed"] = [
        f"exit {got}, C25-05 records {c05[k20['position']]['exit']}"] if got == 'not logged' else []
    d17 = next(r for r in out if r['log'].startswith('d17-01') and r['exec_input_digest'])
    p = next(x for x in positions if x['position'] == d17['position'])
    row = copy.deepcopy(locate(texts[d17['log']], d17['log'], d17['position'].split(' ', 1)[1]))
    row['sha256'] = sha256(b'other input').hexdigest()
    controls[f"{d17['position']}: input digest changed"] = compare(execution(row, d17['log']), p['source'], None)
    assert all(controls.values())

    head = list(out[0])
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / 'fields.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, head, lineterminator='\n')
        w.writeheader()
        w.writerows(out)

    def brief(rs):
        return [{k: r[k] for k in ('position', 'id', 'run', 'tag', 'cls', 'exec_result', 'exec_replay', 'exec_exit',
                                   'exec_clock_field', 'exec_clock', 'exec_witness_vs_retained',
                                   'exec_witness_vs_selected', 'later_record')} for r in rs]

    result = dict(
        task='E25-06', inputs=PINS, logs=history,
        fields_csv=sha256((OUT / 'fields.csv').read_bytes()).hexdigest(), positions=len(out), classes=dict(counts),
        execution_fields_by_log={log: dict(
            positions=sum(1 for r in out if r['log'] == log),
            results=dict(Counter(r['exec_result'] for r in out if r['log'] == log)),
            replay=dict(Counter(r['exec_replay'] or 'not logged' for r in out if r['log'] == log)),
            exit=dict(Counter(r['exec_exit'] for r in out if r['log'] == log)),
            clock_field=sorted({r['exec_clock_field'] for r in out if r['log'] == log}),
            input_digest=dict(Counter(r['exec_input_digest_vs_source'] for r in out if r['log'] == log)),
            witness_digest=dict(Counter(r['exec_witness_vs_retained'] for r in out if r['log'] == log)),
            retained_record=dict(Counter('yes' if r['later_record'] else 'no' for r in out if r['log'] == log)),
            clock_class=dict(Counter(r['clock_class'] for r in out if r['log'] == log))) for log in LOGS},
        evidence=dict(
            at_execution_identity=dict(input_digest=sum(1 for r in out if r['exec_input_digest']),
                                       witness_digest=sum(1 for r in out if r['exec_witness_digest'])),
            retained_later_only=sum(1 for r in out if r['later_record'] and not r['exec_witness_digest']),
            neither=sum(1 for r in out if not r['later_record'] and not r['exec_witness_digest'])),
        different_set=brief(ds), clean_exit=brief(ce), unsupported=brief(un),
        pooled=dict(positions=len(pooled), log='k20-22-replay-cpu/run.json', clock_class='pooled, no exit',
                    kept_as_recorded=True),
        companion_matches=dict(rows=len(companion), certified_with_in_run_replay=len(companion)),
        controls=controls)
    (OUT / 'exit_witness.json').write_text(json.dumps(result, indent=1, sort_keys=True) + '\n')
    print(json.dumps(result, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
