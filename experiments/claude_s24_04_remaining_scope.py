"""S24-04: the scope of the 219 R24-08 originals identified by neither digest.
Inputs (read only): R24-08's reconcile.json and I22-05's index (pinned); R24-05's run -> record map (imported
unchanged); each producing record and its producer at the record's first commit (snippets asserted); the W6 table, AG1's
ledger and V20-20's manifest (pre-run tables, first commits compared with each run); H22-02's crosswalk, D20-01's
inventory and I22-05's index as the later references.
  locate     per invocation: the producing row from the call's own identity, and the identity fields it holds;
  classes    per invocation, by what ties the row to the full digest:
               table + check   the row's id or name resolves in a table committed before the run, and the producer
                               asserted the file's sha256 against that table before the call;
               table only      the row's id resolves in a pre-run table, but the producer opened the file by name
                               without hashing it;
               short label     only a name built at run time, with no table and no logged digest;
               later only      no producing row found; only a later reference;
  conflicts  table digest != I22-05 source, table name != row name, recorded truth != label; missing rows;
  later      a later inventory is not an execution log: its producer launches no worker, it was first committed after
             every run it covers, and its call fields are copies of the log's; a field-shape test alone would accept it.
No producer, solver or checker is run.
Output: experiments/results/s24-04-remaining-scope/scope.json
Run from the repository root: python3 -m experiments.claude_s24_04_remaining_scope
Written by Opus (Claude Opus 5.5) for todo.md task S24-04.
"""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

from experiments.claude_r24_05_witness_logs import EIGHT, PRODUCER

R = Path('experiments/results')
OUT = Path('experiments/results/s24-04-remaining-scope')
PINS = {'r24-08-portable-reconcile/reconcile.json': 'f0ddabbe91c2642e6e8bd1946c7d1671d0e9a5c4af1102e98a3a9d3f373695a3',
        'i22-05-aggregate-index/index.json': '62615a6394e2df4879540297e8781f6759fc8d55d43e7bf2ed48759efd0a1bba'}
RECORD = {**EIGHT, **PRODUCER}
W6 = 'x251-php-table/w6/run.jsonl'
AG1 = 'ag1-complement-ledger/ledger.jsonl'
V2020 = 'v20-20-langford/manifest.json'
# run -> (producer module, what the producer checks before the call, snippets at the record's first commit)
CODE = {
    'Y20-18': ('claude_y20_18_c7_union', 'W6 id by name, no hash', (
        "r = AE6.call('experiments.claude_x257_cdcl_first', Path(scratch) / 'w6' / 'src' / f'{i}.cnf', work, i)",)),
    'K20-22': ('claude_k20_22_replay_cpu', 'W6 id by name, no hash', (
        "r = call('experiments.claude_x257_cdcl_first', S / 'w6' / 'src' / f'{i}.cnf', certs, i)",)),
    'D17-02': ('claude_d17_02_budget', 'AG1 ledger sha256 asserted', (
        "ag1 = [json.loads(l) for l in open('experiments/results/ag1-complement-ledger/ledger.jsonl')]",
        "src = scratch / 'w6' / 'src' / f\"{r['id']}.cnf\"",
        "assert hashlib.sha256(src.read_bytes()).hexdigest() == r['sha256']")),
    'S19-02': ('claude_t19_24_quiet_reruns', 'AG1 ledger sha256 asserted (D17-02 module)', (
        'import experiments.claude_d17_02_budget as D', "D.main(scratch, work / 'd1702')")),
    'S19-07': ('claude_s19_07_wphp_sat', 'AG1 ledger sha256 asserted', (
        "led = {json.loads(l)['id']: json.loads(l) for l in open('experiments/results/ag1-complement-ledger/ledger.jsonl')}",
        "p = scratch / 'w6' / 'src' / f'{i}.cnf'",
        "assert hashlib.sha256(p.read_bytes()).hexdigest() == led[i]['sha256']")),
    'T19-24-S19-07': ('claude_t19_24_quiet_reruns', 'AG1 ledger sha256 asserted (S19-07 module)', (
        'import experiments.claude_s19_07_wphp_sat as S7', "S7.main(scratch, work / 's1907')")),
    'AJ11': ('claude_aj11_quiet_remainder', 'AG1 ledger sha256 asserted', (
        "L = [json.loads(l) for l in open('experiments/results/ag1-complement-ledger/ledger.jsonl')]",
        "src = S / 'w6' / 'src' / f\"{r['id']}.cnf\"",
        "assert hashlib.sha256(src.read_bytes()).hexdigest() == r['sha256'], r['id']")),
    'K20-13': ('claude_k20_13_base_gate', 'generated in the run, no table', (
        'for ci, src in enumerate(AK6.sources()):',
        "name = f\"{src['kind']}_{src['graph']}_{src['colours']}_{ci}\"",
        "ctl.append(dict(name=name, truth=meta.get('truth'), certified=ok, info=ev[0] if ev else None))",
        "print(json.dumps(dict(final='certified', route='mycielski_base', answer=False, sha256=h, cpu=round(time.process_time(), 3))), flush=True)")),
    'Z20-23/W20-11': ('claude_z20_23_quiet_batch', 'V20-20 manifest sha256 asserted', (
        "m = next(x for x in json.loads(Path('experiments/results/v20-20-langford/manifest.json').read_text()) if x['n'] == 34)",
        "assert hashlib.sha256(src.read_bytes()).hexdigest() == m['sha256']",
        "res['w2011'] = dict(source=m['name'], n=34, truth=m['truth'], calls=[run_call(ARMS['v7k23'], src, d, f'n34_{j}') for j in range(3)])")),
}
TABLE = {'Y20-18': 'W6', 'K20-22': 'W6', 'D17-02': 'AG1 ledger', 'S19-02': 'AG1 ledger', 'S19-07': 'AG1 ledger',
         'T19-24-S19-07': 'AG1 ledger', 'AJ11': 'AG1 ledger', 'Z20-23/W20-11': 'V20-20 manifest', 'K20-13': None}
WORKER = re.compile(r"AE6\.call\(|\.main\(scratch|'-m', mod, 'one'|X257\.worker\(")
LATER = {'H22-02 crosswalk': ('h22-02-crosswalk/crosswalk.json', 'claude_h22_02_crosswalk'),
         'D20-01 inventory': ('d20-01-inventory/inventory.json', 'claude_d20_01_inventory'),
         'I22-05 index': ('i22-05-aggregate-index/index.json', 'claude_i22_05_aggregate_index')}


def git(*a):
    return subprocess.run(['git', *a], capture_output=True, text=True, check=True).stdout


def first(path):
    h, t = git('log', '--diff-filter=A', '--format=%h|%cI', '--', str(path)).strip().splitlines()[-1].split('|')
    return h, t


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return json.loads(b)


def load(p):
    b = (R / p).read_bytes()
    return [json.loads(x) for x in b.splitlines() if x.strip()] if p.endswith('.jsonl') else json.loads(b)


def rows_for(run, rec):
    if run == 'Y20-18':
        return [(f'$.rows[{i}]', r) for i, r in enumerate(rec['rows'])]
    if run == 'K20-22':
        return [(f'$.y2018.rows[{i}]', r) for i, r in enumerate(rec['y2018']['rows'])]
    if run in ('D17-02', 'S19-02'):
        return [(f'line {i + 1} $', r) for i, r in enumerate(rec)]
    if run in ('S19-07', 'T19-24-S19-07'):
        return [(f'$[{i}]', r) for i, r in enumerate(rec)]
    if run == 'AJ11':
        return [(f'$.rows[{i}]', r) for i, r in enumerate(rec['rows'])]
    if run == 'K20-13':
        return [(f'$.controls[{i}]', r) for i, r in enumerate(rec['controls'])]
    if run == 'Z20-23/W20-11':
        return [(f'$.w2011.calls[{j}]', dict(c, _call=f'n34_{j}', _source=rec['w2011']['source'], _truth=rec['w2011']['truth']))
                for j, c in enumerate(rec['w2011']['calls'])]
    raise ValueError(run)


def match(run, call, rows):
    if run in ('Y20-18', 'K20-22'):
        return [(at, r, '') for at, r in rows if r['id'] == call]
    if run in ('D17-02', 'S19-02', 'S19-07', 'T19-24-S19-07'):
        i, arm = call.split('__')
        return [(at, r, '') for at, r in rows if (r['id'], r['arm']) == (i, arm)]
    if run == 'AJ11':
        i, arm = call.split('__')
        return [(at, r, f'.{arm}') for at, r in rows if r['id'] == i and arm in r]
    if run == 'K20-13':
        return [(at, r, '') for at, r in rows if f"ak6_{r['name']}" == call]
    if run == 'Z20-23/W20-11':
        return [(at, r, '') for at, r in rows if r['_call'] == call]
    raise ValueError(run)


def hexes(o):
    return re.findall(r'[0-9a-f]{64}', json.dumps(o))


def main():
    r8 = pinned('r24-08-portable-reconcile/reconcile.json')
    ix = pinned('i22-05-aggregate-index/index.json')
    nei = {s for s, v in r8['originals'].items() if v['identified'] == 'neither'}
    assert len(nei) == 219
    invs = [i for i in r8['invocations'] if i['source'] in nei]
    assert all(i['identified'] == 'neither' for i in invs)
    refs = {(x['run'], x['call']): (r['source'], r['label'], x) for r in ix['rows'] for x in r['refs']}
    w6 = {r['id']: r for r in load(W6)}
    ag1 = {r['id']: r for r in load(AG1)}
    v2020 = {m['name']: m for m in load(V2020)}
    tables = {n: dict(zip(('commit', 'date'), first(R / p))) for n, p in (('W6', W6), ('AG1 ledger', AG1), ('V20-20 manifest', V2020))}

    producers, recs = {}, {}
    for run, (mod, check, snips) in sorted(CODE.items()):
        p = RECORD[run]
        rc, rt = first(R / p)
        code = git('show', f'{rc}:experiments/{mod}.py')
        assert all(s in code for s in snips), run
        hashes = [n + 1 for n, l in enumerate(code.splitlines()) if 'hashlib.sha256(' in l]
        if check.startswith('W6 id by name'):
            # the only input hash in the module belongs to another stage (K20-22: r1901) or there is none (Y20-18)
            call_line = next(n + 1 for n, l in enumerate(code.splitlines()) if snips[0] in l)
            assert run == 'Y20-18' and not hashes or run == 'K20-22' and all(h < call_line - 10 for h in hashes), run
        producers[run] = dict(record=f'{R}/{p}', record_first_commit=rc, record_date=rt, module=f'experiments/{mod}.py',
                              pre_call_check=check, snippets=list(snips), hashlib_lines=hashes,
                              launches_worker=bool(WORKER.search(code)),
                              table=TABLE[run], table_committed_before_run=None if TABLE[run] is None else
                              tables[TABLE[run]]['date'] < rt)
        recs[run] = load(p)
    assert all(v['launches_worker'] and v['table_committed_before_run'] is not False for v in producers.values())

    out_rows, conflicts, missing = [], [], []
    for i in sorted(invs, key=lambda i: (i['run'], i['call'])):
        run, call, src = i['run'], i['call'], i['source']
        s, label, ref = refs[(run, call)]
        assert s == src
        cand = match(run, call, rows_for(run, recs[run]))
        row = dict(run=run, call=call, source=src, label=label, status=ref['status'], timeout=ref['timeout'],
                   later_reference=ref['ref'].split('#')[0], candidates=len(cand))
        if len(cand) != 1:
            row.update(cls='later only', position=None)
            missing.append(dict(run=run, call=call, why=f'{len(cand)} candidate rows'))
            out_rows.append(row)
            continue
        at, r, sub = cand[0]
        entry = r[sub[1:]] if sub else r
        row.update(position=f'{at}{sub}', digests_in_row=len(hexes(r)),
                   result=entry.get('result', 'certified' if entry.get('certified') else None))
        check = producers[run]['pre_call_check']
        if run == 'K20-13':
            row.update(cls='short label', identity=dict(name=r['name']),
                       note='generator name; the gate printed sha256 in its final event, the log kept only the first event')
            assert not hexes(r)
        elif run == 'Z20-23/W20-11':
            m = v2020.get(r['_source'])
            row.update(cls='table + check', identity=dict(source_label=r['_source'], table='V20-20 manifest'))
            if m is None or m['sha256'] != src:
                conflicts.append(dict(run=run, call=call, kind='manifest digest != source'))
            if (r['_truth'] is False) != (label == 'UNSAT'):
                conflicts.append(dict(run=run, call=call, kind='truth != label'))
        else:
            w = w6.get(r['id'])
            row.update(cls='table + check' if 'asserted' in check else 'table only',
                       identity=dict(id=r['id'], name=r.get('name'), table='AG1 ledger' if 'asserted' in check else 'W6'))
            if w is None or w['bytes_sha256'] != src:
                conflicts.append(dict(run=run, call=call, kind='W6 digest != source'))
            if r.get('name') is not None and w is not None and w.get('name') not in (None, r['name']):
                conflicts.append(dict(run=run, call=call, kind='W6 name != row name', row=r['name'], w6=w.get('name')))
            if 'asserted' in check:
                a = ag1.get(r['id'])
                if a is None or a['sha256'] != src:
                    conflicts.append(dict(run=run, call=call, kind='AG1 ledger digest != source'))
            t = r.get('truth', w6.get(r['id'], {}).get('truth'))
            if isinstance(t, bool) and t != (label == 'SAT'):
                conflicts.append(dict(run=run, call=call, kind='truth != label'))
        if ref['timeout'] or row['result'] != 'certified':
            missing.append(dict(run=run, call=call, why=f"call result {row['result']}; I22-05 status {ref['status']}"))
        out_rows.append(row)

    rank = ('table + check', 'table only', 'short label', 'later only')
    per = defaultdict(list)
    for r in out_rows:
        per[r['source']].append(r)
    originals = {s: dict(best=min((r['cls'] for r in rs), key=rank.index), invocations=len(rs), label=rs[0]['label'],
                         runs=sorted({r['run'] for r in rs}))
                 for s, rs in sorted(per.items())}
    assert set(originals) == nei

    # later references: not execution logs
    later = {}
    runs_covered = {'H22-02 crosswalk': sorted(CODE), 'D20-01 inventory': ['D17-02', 'S19-02'], 'I22-05 index': sorted(CODE)}
    for name, (p, mod) in LATER.items():
        c, t = first(R / p)
        code = git('show', f'{c}:experiments/{mod}.py')
        later[name] = dict(record=f'{R}/{p}', first_commit=c, date=t, module=f'experiments/{mod}.py',
                           launches_worker=bool(WORKER.search(code)),
                           after_every_run=all(producers[r]['record_date'] < t for r in runs_covered[name]),
                           covers=runs_covered[name])
        assert not later[name]['launches_worker'] and later[name]['after_every_run']
    # field-shape test on D20-01's rows: they look like call records; their call fields are copies of the logs'
    inv = load(LATER['D20-01 inventory'][0])['rows']
    logs = {run: {(r['id'], r['arm']): r for r in load(RECORD[run])} for run in ('D17-02', 'S19-02')}
    shape = lambda r: {'id', 'arm', 'worker_cpu', 'load'} <= set(r) and ('recorded_result' in r or 'result' in r)
    copied = [all(x[k] == logs[x['run']][(x['id'], x['arm'])][k] for k in ('worker_cpu', 'load', 'route'))
              and x['recorded_result'] == logs[x['run']][(x['id'], x['arm'])]['result'] for x in inv]
    later['D20-01 inventory'].update(
        rows=len(inv), rows_passing_field_shape_test=sum(map(shape, inv)), rows_whose_call_fields_equal_the_log=sum(copied),
        reading='every row has the shape of a call record and every call field equals the log row it was copied from; '
                'what it adds (file digests) was measured on the host after the run, by a module that runs no worker')
    assert all(copied) and all(map(shape, inv))

    summary = dict(
        originals=len(originals), invocations=len(out_rows),
        invocations_by_class=dict(Counter(r['cls'] for r in out_rows)),
        invocations_by_run={run: dict(Counter(r['cls'] for r in out_rows if r['run'] == run)) for run in sorted(CODE)},
        originals_by_best_class={k: dict(n=sum(v['best'] == k for v in originals.values()),
                                         SAT=sum(v['best'] == k and v['label'] == 'SAT' for v in originals.values()),
                                         UNSAT=sum(v['best'] == k and v['label'] == 'UNSAT' for v in originals.values()))
                                 for k in rank if any(v['best'] == k for v in originals.values())},
        later_reference_of_every_invocation=dict(Counter(r['later_reference'] for r in out_rows)),
        conflicts=len(conflicts), missing=len(missing), tables=tables)
    out = dict(summary=summary, producers=producers, conflicts=conflicts, missing=missing, later=later,
               originals=originals, invocations=out_rows)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'scope.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps(dict(summary=summary, conflicts=conflicts, missing=missing,
                          later={k: {x: v[x] for x in v if x not in ('covers', 'reading')} for k, v in later.items()},
                          producers={k: (v['pre_call_check'], v['record_date'][:16], v['table_committed_before_run'])
                                     for k, v in producers.items()}), indent=1))


if __name__ == '__main__':
    main()
