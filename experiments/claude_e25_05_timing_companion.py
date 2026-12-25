"""E25-05: explicit timing receipts for the 215 timed originals.
For every timed original of the C25-07 manifest this script writes the selected receipt (file, path, run, call) and its
qualifying historical positions (the 282 of C25-05 / P24-08), each classified as in the afternoon review:
  exact            same run and producer tag as the selected receipt, and the receipt's set of role digests;
  same_run_tag     same run, another producer tag, the same set of role digests;
  other_run_bytes  another run, the same set of role digests (equal bytes in another call);
  different_set    a verified record with another set of role digests;
  unsupported      no verified record with the same run, producer tag and input digest.
A position's support is the Dec 23 evening review's verified record with the same (run, producer tag, input digest);
producer tags come from the unchanged Dec 25 noon review module (its stdout must equal its audit.json).
Outputs
  timing_companion.csv  one row per timed original: the receipt, the best matched qualifying position (exact first,
                        then same_run_tag, then other_run_bytes; within a class the receipt's own tag first, then the
                        first position) with its run, tag, log position and recorded clock,
                        and the count of positions per class;
  positions.csv         the 282 positions with class, run, tag, log, clock class, recorded final CPU and, where the log
                        has them, checker CPU, total CPU and fits_10s;
  companion.json        input pins, counts, the 02582 / 02830 clock check, validation and controls.
The 02582 and 02830 rows are checked against the original D17-02 and S19-02 logs, read from the working tree and from
the history revisions D25-02 recorded (both must agree). A validator re-derives every companion row from the logs and
records; controls on copies of the rows must be rejected:
  transfer        02582's S19-02 clock claimed for its D17-02 receipt call;
  relabel         an other_run_bytes position claimed as exact;
  different set   a different_set position offered as the match.
No producer, solver or checker is run, and no timing is redone. Nothing outside this task's output directory is written.
Outputs: experiments/results/e25-05-timing-companion/{timing_companion.csv, positions.csv, companion.json}
Run from the repository root: python3 -m experiments.claude_e25_05_timing_companion
Written by Opus (Claude Opus 5.5) for todo.md task E25-05.
"""
from collections import Counter, defaultdict
from contextlib import redirect_stdout
import copy
import csv
from decimal import Decimal
from hashlib import sha256
import io
import json
from pathlib import Path
import runpy
import subprocess

R = Path('experiments/results')
OUT = R / 'e25-05-timing-companion'
PINS = {'cnf-opus-dec25-noon-review/audit.json': '3c69b56987d6d06e09f78f964cf07d5df451bce4a6eb7ca17a836db920ac2e88',
        'c25-07-portable-manifest/manifest.json': '7675497a234aa9bc3fc7f4daa0e4590a9434314885326b27f53bffd3bc08fd3a',
        'c25-05-timing-inputs/timing_inputs.json': '2a49578c591a7be192d13ea6f1ec26cb8b58deb1aa79d4f8bd77ac12996d563d',
        'p24-08-unknowns/unknowns.json': '7f7d7722b0721d3b24983d133e752ad1b24fb4b98881f33ae337bdf5e687417b',
        'cnf-opus-dec23-evening-review/audit.json': 'a39a3f249e68797b4d64ac6bce8d94ec4bf9769b26619a746e10b2b9e2ae87c2',
        'd25-06-timing-overlap/overlap.json': 'df084e4555c289ac6801a66978bf80f7006fc049076b98d3251a4942ebe9d313',
        'cnf-opus-dec25-afternoon-review/audit.json':
            '03e152615a90db92f6a9176d17f4b9a652a1a5f265359df189d110381e7061ca',
        'd25-02-recovery-export/recovery_export.json':
            '2dd9117769c0ff8985ebcb04762ea13eaf67dbdd35b30098c6db64cbf27ffb44'}
ORDER = ['exact', 'same_run_tag', 'other_run_bytes']
CLASSES = ORDER + ['different_set', 'unsupported']


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def js(p):
    return json.loads(pinned(p))


def write_csv(path, header, rows):
    with path.open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


def jsonl_line(text, n):
    return json.loads(text.splitlines()[n - 1], parse_float=Decimal)


def main():
    stream = io.StringIO()
    with redirect_stdout(stream):
        noon = runpy.run_path(str(R / 'cnf-opus-dec25-noon-review/audit.py'))
    assert stream.getvalue().encode() == pinned('cnf-opus-dec25-noon-review/audit.json')
    rows, producer = noon['rows'], noon['afternoon']['producer']
    manifest = {e['source']: e for e in js('c25-07-portable-manifest/manifest.json')['manifest']}
    timed = {h for h, e in manifest.items() if e['timed']}
    assert len(timed) == 215
    c05 = {p['position']: p for p in js('c25-05-timing-inputs/timing_inputs.json')['positions']}
    calls = js('p24-08-unknowns/unknowns.json')['calls']
    by_call = {(v['run'], v['call'], v['hashes']['cnf']): (i, v)
               for i, v in enumerate(js('cnf-opus-dec23-evening-review/audit.json')['verified'])}
    d06 = {r['position']: r for r in js('d25-06-timing-overlap/overlap.json')['records']}
    afternoon = js('cnf-opus-dec25-afternoon-review/audit.json')
    assert len(calls) == len(c05) == len(d06) == 282

    def selected(h):
        return tuple(sorted((k, x['sha256']) for k, x in manifest[h]['set']['roles'].items()))

    positions = []
    for c in calls:
        h, run, pos = c['source'], c['run'], c['at']
        row = rows[pos]
        tag = producer(row, run)
        assert d06[pos]['producer_tag'] == tag and d06[pos]['run'] == run and c05[pos]['source'] == h
        rec = by_call.get((run, tag, h))
        receipt = manifest[h]['set']['receipt']
        if rec is None:
            cls = 'unsupported'
        elif tuple(sorted(rec[1]['hashes'].items())) != selected(h):
            cls = 'different_set'
        elif (run, tag) == (receipt['run'], receipt['call']):
            cls = 'exact'
        elif run == receipt['run']:
            cls = 'same_run_tag'
        else:
            cls = 'other_run_bytes'
        assert (cls == 'unsupported') == (not d06[pos]['supported'])
        p = c05[pos]
        positions.append(dict(position=pos, id=manifest[h]['id'], source=h, run=run, tag=tag, cls=cls,
                              log=p['log'], clock=p['cls'], exit=p['exit'], final_cpu=p['final_cpu'],
                              checker_cpu=str(row.get('checker_cpu', '')), total_cpu=str(row.get('total_cpu', '')),
                              fits_10s=str(row.get('fits_10s', '')),
                              verified_record=f'cnf-opus-dec23-evening-review/audit.json $.verified[{rec[0]}]'
                              if rec else ''))
    counts = Counter(p['cls'] for p in positions)
    assert counts == {'exact': 213, 'same_run_tag': 18, 'other_run_bytes': 15, 'different_set': 6,
                      'unsupported': 30}
    t = afternoon['timing']
    assert (t['receipt_call'], t['other_tag_same_run'], t['same_set_other_run'], t['different_set'],
            t['unsupported']) == tuple(counts[k] for k in CLASSES)

    by_source = defaultdict(list)
    for p in positions:
        by_source[p['source']].append(p)
    assert set(by_source) == timed
    companion = []
    for h in sorted(timed, key=lambda x: manifest[x]['id']):
        e = manifest[h]
        r = e['set']['receipt']
        mine = by_source[h]
        best = min((p for p in mine if p['cls'] in ORDER), key=lambda p: (ORDER.index(p['cls']), p['tag'] != r['call'], p['position']))
        n = Counter(p['cls'] for p in mine)
        companion.append([e['id'], h, e['verdict'], r['file'], r['path'], r['run'], r['call'],
                          best['cls'], best['run'], best['tag'], best['position'], best['clock'], best['final_cpu'],
                          best['total_cpu'], best['verified_record']] + [n[k] for k in CLASSES])
    head = ['id', 'source', 'verdict', 'receipt_file', 'receipt_path', 'receipt_run', 'receipt_call',
            'match', 'match_run', 'match_tag', 'match_position', 'match_clock', 'match_final_cpu',
            'match_total_cpu', 'match_verified_record'] + [f'positions_{k}' for k in CLASSES]
    best_counts = Counter(r[7] for r in companion)
    assert best_counts == {'exact': 213, 'other_run_bytes': 2}
    exceptions = sorted(r[0] for r in companion if r[7] != 'exact')
    assert exceptions == afternoon['missing_receipt_calls'] == ['02582', '02830']

    # 02582 and 02830 against the original logs, working tree and recorded history revision
    hist = {r['path']: r for r in js('d25-02-recovery-export/recovery_export.json')['history_references']}
    clocks = {}
    for ident in exceptions:
        row = next(r for r in companion if r[0] == ident)
        tag = row[6]
        got = {}
        for log in ('experiments/results/d17-02-budget/runs.jsonl', 'experiments/results/s19-02-quiet/runs.jsonl'):
            text = Path(log).read_text()
            old = subprocess.run(['git', 'show', f"{hist[log]['commit']}:{log}"], capture_output=True, text=True,
                                 check=True).stdout
            assert old == text
            lines = [i for i, s in enumerate(text.splitlines(), 1) if s.strip()
                     and json.loads(s)['id'] == ident and f"{ident}__{json.loads(s)['arm']}" == tag]
            assert len(lines) == 1
            x = jsonl_line(text, lines[0])
            got[log.split('/')[2]] = dict(line=lines[0], result=x['result'], replay=x['replay'],
                                          worker_cpu=str(x['worker_cpu']), checker_cpu=str(x['checker_cpu']),
                                          total_cpu=str(x['total_cpu']), fits_10s=x['fits_10s'])
        d, s = got['d17-02-budget'], got['s19-02-quiet']
        assert row[5] == 'D17-02' and row[8] == 'S19-02' and row[9] == tag
        assert d['line'] == s['line'] and d['replay'] == s['replay'] == 'cert:ok'
        assert Decimal(d['total_cpu']) > 10 and d['fits_10s'] is False
        assert Decimal(s['total_cpu']) <= 10 and s['fits_10s'] is True
        assert row[13] == s['total_cpu'] and row[12] == s['worker_cpu']
        assert not any(p['run'] == 'D17-02' for p in by_source[row[1]])
        ref = afternoon['same_tag_different_run'][ident]
        assert (ref['D17_02_seconds'], ref['S19_02_seconds']) == (d['total_cpu'], s['total_cpu'])
        clocks[ident] = dict(tag=tag, D17_02_receipt=d, S19_02_qualifying=s,
                             d17_02_positions_among_the_282=0)

    # validator: re-derive a companion row from the positions and records
    pos_by = {p['position']: p for p in positions}

    def validate(r):
        ident, h, receipt_run, receipt_call = r[0], r[1], r[5], r[6]
        match, run, tag, pos, final_cpu = r[7], r[8], r[9], r[10], r[12]
        p = pos_by.get(pos)
        if p is None or p['source'] != h:
            return 'position is not a qualifying position of this original'
        if (p['run'], p['tag']) != (run, tag):
            return f"position belongs to {p['run']} {p['tag']}, not {run} {tag}"
        if p['final_cpu'] != final_cpu or p['total_cpu'] != r[13]:
            return 'clock differs from the clock recorded at that position'
        if p['cls'] not in ORDER:
            return f"position is {p['cls']}"
        if match == 'exact' and (run, tag) != (receipt_run, receipt_call):
            return 'exact match claimed for another run or tag'
        if match != p['cls']:
            return f"class {match} claimed, position is {p['cls']}"
        return 'ok'

    assert all(validate(r) == 'ok' for r in companion)
    controls = {}
    r = copy.deepcopy(next(x for x in companion if x[0] == '02582'))
    r[8], r[7] = 'D17-02', 'exact'
    controls['transfer: 02582 S19-02 clock claimed for its D17-02 receipt call'] = validate(r)
    other = next(p for p in positions if p['cls'] == 'other_run_bytes' and
                 not any(x[0] == p['id'] and x[10] == p['position'] for x in companion))
    host = copy.deepcopy(next(x for x in companion if x[1] == other['source']))
    host[7:15] = ['exact', other['run'], other['tag'], other['position'], other['clock'], other['final_cpu'],
                  other['total_cpu'], other['verified_record']]
    controls[f"relabel: {other['id']} {other['run']} {other['tag']} claimed as exact"] = validate(host)
    diff = next(p for p in positions if p['cls'] == 'different_set')
    host = copy.deepcopy(next(x for x in companion if x[1] == diff['source']))
    host[7:15] = ['other_run_bytes' if diff['run'] != host[5] else 'same_run_tag', diff['run'], diff['tag'],
                  diff['position'], diff['clock'], diff['final_cpu'], diff['total_cpu'], diff['verified_record']]
    controls[f"different set: {diff['id']} {diff['run']} {diff['tag']} offered as the match"] = validate(host)
    assert all(v != 'ok' for v in controls.values())

    OUT.mkdir(parents=True, exist_ok=True)
    write_csv(OUT / 'timing_companion.csv', head, companion)
    pos_head = ['position', 'id', 'source', 'run', 'tag', 'cls', 'log', 'clock', 'exit', 'final_cpu', 'checker_cpu',
                'total_cpu', 'fits_10s', 'verified_record']
    write_csv(OUT / 'positions.csv', pos_head,
              [[p[k] for k in pos_head] for p in sorted(positions, key=lambda p: (p['id'], p['position']))])
    result = dict(
        task='E25-05', inputs=PINS,
        files={f: sha256((OUT / f).read_bytes()).hexdigest() for f in ('timing_companion.csv', 'positions.csv')},
        timed_originals=len(companion), positions=dict(counts), best_match=dict(best_counts),
        best_match_by_clock=dict(Counter((r[7], r[11]) for r in companion).most_common()),
        originals_with_class={k: sum(1 for h in timed if any(p['cls'] == k for p in by_source[h])) for k in CLASSES},
        receipt_not_qualifying=clocks, validation=dict(rows=len(companion), ok=len(companion)), controls=controls)
    result['best_match_by_clock'] = {f'{a} / {b}': n for (a, b), n in sorted(result['best_match_by_clock'].items())}
    (OUT / 'companion.json').write_text(json.dumps(result, indent=1, sort_keys=True) + '\n')
    print(json.dumps(result, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
