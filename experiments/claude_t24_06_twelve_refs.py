"""T24-06: the twelve references left out of S24-03's input-only trace.
Inputs (read only): R24-08's reconcile (pinned) for the twelve 'neither' invocations on the 67 input-only originals;
S24-03's output (pinned) for the invocations that gave those originals their label and for the two copied references
(d1711, G22-11); the four producing logs; AG1's complement ledger; the drivers at their log commits (snippets
asserted); T24-02's table (pinned) for timing positions; L22-04's selection for the originals' timing label.
Per reference:
  row         the producing row found by the call's identity (id, arm) in its own log; the row's fields; any 64-hex
              value in the row;
  table       the pre-call table (AG1 ledger entry for the id), its commit against the log's commit, and the driver's
              assertion of the file's sha256 against it before the call;
  timing      whether the row is one of the 282 timed positions, with its total, or why not;
  label       the class this evidence supports at call level, against the class R24-08 gave ('neither') and the
              original's own class, with the invocation that supplied it.
Comparison: S24-03's two references with no record of their own (d1711, G22-11).
No producer, solver or checker is run.
Output: experiments/results/t24-06-twelve-refs/twelve.json
Run from the repository root: python3 -m experiments.claude_t24_06_twelve_refs
Written by Opus (Claude Opus 5.5) for todo.md task T24-06.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

R = Path('experiments/results')
OUT = R / 't24-06-twelve-refs'
PINS = {'r24-08-portable-reconcile/reconcile.json':
        'f0ddabbe91c2642e6e8bd1946c7d1671d0e9a5c4af1102e98a3a9d3f373695a3', 's24-03-input-rows/input_rows.json':
        '02bc69f8cd19cd3e2ba3a7b0b14955b7f83ea04a69a721fca5fc55b8db555727',
        't24-02-positions-table/positions.json': '110867f3cc8350914b0c4c37b3d0f21c4e31a81c7266bf17bab32c37beaf3c41',
        'l22-04-selection-reconcile/selection.json': '5dd74dba9accf00ee75edc732d60d22f2dae38dc68f52dbd89bd18c89e12ca50'}
LEDGER = 'ag1-complement-ledger/ledger.jsonl'
# run -> (log, driver module whose code runs the call, how the run reaches it, snippets at the log commit)
RUNS = {
    'D17-02': ('d17-02-budget/runs.jsonl', 'experiments/claude_d17_02_budget.py', 'own driver',
               ["src = scratch / 'w6' / 'src' / f\"{r['id']}.cnf\"",
                "assert hashlib.sha256(src.read_bytes()).hexdigest() == r['sha256']"]),
    'S19-02': ('s19-02-quiet/runs.jsonl', 'experiments/claude_d17_02_budget.py',
               "T19-24 stage d1702: D.main(scratch, work / 'd1702')",
               ["assert hashlib.sha256(src.read_bytes()).hexdigest() == r['sha256']"]),
    'S19-07': ('s19-07-wphp-sat/run.json', 'experiments/claude_s19_07_wphp_sat.py', 'own driver',
               ["p = scratch / 'w6' / 'src' / f'{i}.cnf'",
                "assert hashlib.sha256(p.read_bytes()).hexdigest() == led[i]['sha256']"]),
    'T19-24-S19-07': ('t19-24-quiet/s19-07/run.json', 'experiments/claude_s19_07_wphp_sat.py',
                      "T19-24 stage s1907: S7.main(scratch, work / 's1907')",
                      ["assert hashlib.sha256(p.read_bytes()).hexdigest() == led[i]['sha256']"]),
}
T1924 = ('experiments/claude_t19_24_quiet_reruns.py', ["D.main(scratch, work / 'd1702')", "S7.main(scratch, work / 's1907')"])
HEX = re.compile(r'\b[0-9a-f]{64}\b')


def git(*a):
    return subprocess.run(['git', *a], capture_output=True, text=True, check=True).stdout


def commit(path):
    return git('log', '--diff-filter=A', '--format=%h %ad', '--date=format:%Y-%m-%d %H:%M', '--', str(path)).split('\n')[-2]


def read(p):
    b = (R / p).read_bytes()
    if PINS.get(p):
        assert sha256(b).hexdigest() == PINS[p], p
    return [json.loads(l) for l in b.decode().splitlines()] if p.endswith('.jsonl') else json.loads(b)


def main():
    rec = read('r24-08-portable-reconcile/reconcile.json')
    originals = rec['originals']
    inputs = {s for s, v in originals.items() if v['identified'] == 'input digest'}
    assert len(inputs) == 67
    twelve = [i for i in rec['invocations'] if i['source'] in inputs and i['identified'] != 'input digest']
    assert len(twelve) == 12 and {i['identified'] for i in twelve} == {'neither'}
    s03 = read('s24-03-input-rows/input_rows.json')['invocations']
    table = read('t24-02-positions-table/positions.json')['table']
    timed = {(r['batch'], r['producer_tag']): r for r in table}
    sel = {o['source']: o for o in read('l22-04-selection-reconcile/selection.json')['rows']}
    ledger = {r['id']: r for r in read(LEDGER)}
    ledger_commit = commit(R / LEDGER)
    w6 = {r['id']: r['bytes_sha256'] for r in map(json.loads, (R / 'x251-php-table/w6/run.jsonl').read_text().splitlines())}
    t1924_commit = commit(R / 't19-24-quiet/s19-07/run.json').split()[0]
    assert all(s in git('show', f'{t1924_commit}:{T1924[0]}') for s in T1924[1])

    refs = []
    for inv in sorted(twelve, key=lambda i: (i['source'], i['run'], i['call'])):
        log, driver, via, snippets = RUNS[inv['run']]
        lc = commit(R / log)
        code = git('show', f"{lc.split()[0]}:{driver}")
        assert all(s in code for s in snippets), inv['run']
        rows = read(log)
        wid, arm = inv['call'].split('__')
        hits = [(n, r) for n, r in enumerate(rows) if r.get('id') == wid and r.get('arm') == arm]
        assert len(hits) == 1, inv
        n, row = hits[0]
        at = f'line {n + 1} $' if log.endswith('.jsonl') else f'$[{n}]'
        entry = ledger[wid]
        assert entry['sha256'] == inv['source'] == w6[wid]
        assert ledger_commit.split(' ', 1)[1] < lc.split(' ', 1)[1]
        t = timed.get((inv['run'], inv['call']))
        if t:
            assert t['position'] == f'{log} {at}'
        total = (row.get('worker_cpu', row.get('cpu')) or 0) + (row.get('checker_cpu') or 0)
        refs.append(dict(
            run=inv['run'], call=inv['call'], source=inv['source'], verdict=originals[inv['source']]['verdict'],
            row=dict(log=log, position=at, log_commit=lc, fields=sorted(row), hex_values=sorted(set(HEX.findall(json.dumps(row)))),
                     result=row['result'], worker_cpu=row.get('worker_cpu', row.get('cpu')),
                     checker_cpu=row.get('checker_cpu'), replay=row.get('replay')),
            table=dict(ledger=f'{LEDGER} id={wid}', ledger_commit=ledger_commit, sha256_matches_source=True,
                       driver=driver, reached_by=via, assertion=snippets[-1]),
            timing=dict(timed_position=bool(t), total=str(round(total, 3)) if row.get('checker_cpu') is not None else None,
                        why_not=None if t else ('checker CPU not recorded (x207 replay); not among the eight timing logs'
                                                if row.get('checker_cpu') is None else 'worker + checker over 10 s')),
            r24_08_class='neither', call_level_class='pre-run table and sha256 asserted before the call'))
    assert all(not r['row']['hex_values'] for r in refs)

    by_source = {}
    for src in sorted({r['source'] for r in refs}):
        supplied = [dict(run=i['run'], call=i['call'], field=i['field'], record=i['record'].split('experiments/results/')[1])
                    for i in s03 if i['source'] == src]
        by_source[src] = dict(
            w6_id=next(r['call'].split('__')[0] for r in refs if r['source'] == src),
            verdict=originals[src]['verdict'], r24_08_class=originals[src]['identified'],
            l22_04_timing=sel[src]['timing'], invocations=originals[src]['invocations'],
            class_supplied_by=supplied, twelve_on_it=[f"{r['run']} {r['call']}" for r in refs if r['source'] == src])
        assert supplied and all(s['run'] not in RUNS for s in supplied)

    copied = [dict(run=i['run'], call=i['call'], cls=i['cls'], field=i['field'],
                   record=i['record'].split('experiments/results/')[1]) for i in s03 if i['cls'] == "only in a different execution's record"]
    assert len(copied) == 2
    summary = dict(
        references=len(refs), originals=len(by_source),
        by_run=dict(Counter(r['run'] for r in refs)),
        row_hex_values=sum(len(r['row']['hex_values']) for r in refs),
        timed_positions=sum(r['timing']['timed_position'] for r in refs),
        not_timed=dict(Counter(r['timing']['why_not'] for r in refs if not r['timing']['timed_position'])),
        call_level=dict(Counter(r['call_level_class'] for r in refs)),
        original_class_from_other_calls={v['w6_id']: sorted({s['run'] for s in v['class_supplied_by']}) for v in by_source.values()},
        original_class_changes=0,
        copied_references=[f"{c['run']} {c['call']}: {c['cls']} ({c['record']} {c['field']})" for c in copied])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'twelve.json').write_text(json.dumps(dict(summary=summary, references=refs, originals=by_source,
                                                     copied=copied), indent=1, sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
