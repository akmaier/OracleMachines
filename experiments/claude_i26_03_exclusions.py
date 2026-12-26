"""I26-03: rebuild the 97 exclusions from the complete records (all 480 positions of I26-01).
Each of the 97 checked originals outside the timed 215 gets one disjoint category from its rows in the eight logs:
  missing                    no row in any section of the eight logs;
  unfinished only            rows, all timeout or deadline (printed 10.0 placeholders, no checker cost);
  completed over budget      at least one certified row, none with clock + checker <= 10 s.
(No original of the 97 has a row within budget; asserted.) The overlapping reasons are kept as separate columns:
no row, over 10 s, did not finish (recomputed over all 480 rows), files only after timeouts (U24-08) and X251 other
evidence (H26-06, from P24-08). Two things H26-06 joined under "timeout" are kept apart:
  observations      what the eight logs show for the input (none, unfinished only, completed over budget);
  archived files    whether the archive's checked files come only from killed (timed-out) calls (U24-08 timeout_only).
The nine K20-22 r1901 calls are traced to their header digest, the checked original and the R19-01 calls they repeat.
The 72 T19-15 rows are shown to lie outside the 312: their only digest source is the AS9 manifest, and no manifest
entry (by digest, canonical digest or name) is a checked original or one of the 22 unresolved X251 cases.
Outputs: experiments/results/i26-03-exclusions/{exclusions.csv, r1901_trace.csv, t19_15.csv, exclusions.json}
Run from the repository root: python3 -B -m experiments.claude_i26_03_exclusions
Written by Opus (Claude Opus 5.5) for todo.md task I26-03.
"""
from collections import Counter
import csv
from hashlib import sha256
import io
import json
from pathlib import Path

R = Path('experiments/results')
OUT = R / 'i26-03-exclusions'
PINS = {'i26-01-log-sections/positions.csv': 'fdb35a9c043ba67e54006d2abbcf119df68e394b09a006280687556a7cd6b9b0',
        'i26-01-log-sections/census.json': 'e3ca39b63b3833855c6a5777a3d3f3490bc0e1965b2b49af882e8af9ba187f3a',
        'h26-06-outside-union/outside.csv': '4a978ecd01168a728c75ed3e0cb5e09ae8a1f9cfaae5ae75050a4c7ffbc46158',
        'h26-08-coverage-table/unresolved.csv': '3e80921e88c7907f68277233875153ff29cd0da308fecbf49d3610afb84ef974',
        'u24-08-archive-table/archive_table.json': 'f3596690daa79fec1e43dad892aa0b20850a860057a3a6ca8f0e7b952a3c7df4',
        'f25-08-companion/companion.csv': '1f4c207368c9c15e6da95316fc72e47182a79d16c8304993a1b8c3a7b3276cb4',
        'as9-futoshiki-large/manifest.json': '8c7fad959daff0cc5cdc9534dc85440375d2e6e3c7935555da7bbf252acb20a7',
        'k20-22-replay-cpu/run.json': '1f15d813ab2eaa727188e4b7a28c6360fe31659811fd903afad96730d4d7d886',
        'r19-01-pebbling-low-load/run.json': 'be6f162e45292c1659409862b04a900876530721300b05da19a47307689aa7d5',
        'q24-08-archive-reconcile/reconcile.json': '2968c6727705dd64caef40d82dddebfcda165235749ccb28db3dc20f1b2aae6c'}
R1901 = 'k20-22-replay-cpu/run.json'


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def table(p):
    return list(csv.DictReader(io.StringIO(pinned(p).decode())))


def split(xs, verdict):
    c = Counter(verdict[x] for x in xs)
    return dict(total=len(xs), SAT=c['SAT'], UNSAT=c['UNSAT'])


def write(name, data):
    with (OUT / name).open('w', newline='') as f:
        w = csv.DictWriter(f, list(data[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(data)


def main():
    positions = table('i26-01-log-sections/positions.csv')
    census = json.loads(pinned('i26-01-log-sections/census.json'))
    outside = {r['source']: r for r in table('h26-06-outside-union/outside.csv')}
    unresolved = table('h26-08-coverage-table/unresolved.csv')
    archive = {a['source']: a for a in json.loads(pinned('u24-08-archive-table/archive_table.json'))['rows']}
    timed = {r['source'] for r in table('f25-08-companion/companion.csv')}
    manifest = json.loads(pinned('as9-futoshiki-large/manifest.json'))
    k22 = json.loads(pinned(R1901))
    r1901_src = json.loads(pinned('r19-01-pebbling-low-load/run.json'))
    q24 = {r['at']: r for r in json.loads(pinned('q24-08-archive-reconcile/reconcile.json'))['rows']}
    verdict = {h: a['verdict'] for h, a in archive.items()}
    assert len(positions) == census['totals']['positions'] == 480 and len(archive) == 312 and len(timed) == 215
    assert set(outside) == set(archive) - timed and len(outside) == 97

    rows = {}
    for p in positions:
        rows.setdefault(p['digest'], []).append(p)

    table97 = []
    for h in sorted(outside, key=lambda h: archive[h]['id']):
        a, o, rs = archive[h], outside[h], rows.get(h, [])
        c = Counter(r['cls'] for r in rs)
        assert c['fit'] == 0, h
        if not rs:
            category = 'missing'
        elif c['over'] == 0:
            category = 'unfinished only'
        else:
            category = 'completed over budget'
        reasons = dict(no_row=not rs, over_10_s=c['over'] > 0, did_not_finish=c['timeout'] + c['deadline'] > 0,
                       files_only_after_timeouts=a['timeout_only'], x251_other_evidence=o['X251_other_evidence'] ==
                       'True')
        assert reasons['x251_other_evidence'] == (a['x251_miss'] is not None and not a['timeout_only'])
        old = dict(no_row=o['no_timing_row'] == 'True', over_10_s=o['over_10_s'] == 'True',
                   did_not_finish=o['did_not_finish'] == 'True')
        changed = sorted(k for k in old if old[k] != reasons[k])
        observations = {'missing': 'none in the eight logs', 'unfinished only': 'unfinished only (timeout/deadline)',
                        'completed over budget': 'completed, over 10 s' + (
                            ' (and unfinished calls)' if reasons['did_not_finish'] else '')}[category]
        table97.append(dict(
            id=a['id'], source=h, verdict=a['verdict'], category=category,
            rows=len(rs), over=c['over'], timeout=c['timeout'], deadline=c['deadline'],
            sections=';'.join(sorted({f"{r['log']} {r['section']}" for r in rs})),
            **{'reason_' + k: v for k, v in reasons.items()},
            reasons=';'.join(k for k, v in reasons.items() if v),
            observations=observations,
            archived_files='only from killed (timed-out) calls' if a['timeout_only'] else 'from a completed call',
            evidence_class=a['strongest_class'], evidence_record=a['strongest_records'][0],
            x251_category=o['x251_category'], h26_06_reasons=o['reasons'],
            changed_from_h26_06=';'.join(changed)))

    by = {k: [r['source'] for r in table97 if r['category'] == k]
          for k in ('missing', 'unfinished only', 'completed over budget')}
    assert sum(map(len, by.values())) == 97
    assert split(by['missing'], verdict) == dict(total=92, SAT=45, UNSAT=47)
    assert split(by['unfinished only'], verdict) == dict(total=1, SAT=0, UNSAT=1)
    assert split(by['completed over budget'], verdict) == dict(total=4, SAT=1, UNSAT=3)
    changed = [r for r in table97 if r['changed_from_h26_06']]
    assert [(r['id'], r['changed_from_h26_06']) for r in changed] == [('d9748eb30378b8eb', 'did_not_finish;no_row')]

    # Observations in these logs vs files from killed calls: two different things.
    cross = Counter((r['observations'], r['archived_files']) for r in table97)
    killed = [r for r in table97 if r['archived_files'].startswith('only')]
    assert [r['id'] for r in killed] == ['02498', '02902'] and all(r['category'] == 'missing' for r in killed)
    unfinished = [r for r in table97 if r['category'] == 'unfinished only']
    assert all(r['archived_files'] == 'from a completed call' for r in unfinished)

    # Trace the nine r1901 calls.
    head = k22['r1901']
    d = head['source_sha256']
    assert d == r1901_src['sha256'] and d in archive and d in outside and head['manifest_match'] is True
    assert head['summary'] == dict(calls=9, certified=0, fits_10s=0, checker_cpu=None)
    src_calls = {(r['arm'], r['round']): r for r in r1901_src['rows']}
    assert same_order(head['rows'], r1901_src['rows'])
    trace = []
    for p in sorted((p for p in positions if p['section'] == 'r1901.rows'), key=lambda p: int(p['index'])):
        raw = head['rows'][int(p['index'])]
        old = src_calls[raw['arm'], raw['round']]
        call = f"{archive[d]['id']}__{raw['arm']}__{raw['round']}"
        record = [s for s in archive[d]['strongest_records'] if f'R19-01 {call},' in s]
        assert len(record) == 1 and p['cls'] == 'timeout' and p['digest'] == d and q24[p['position']]['digest'] == d
        trace.append(dict(position=p['position'], arm=raw['arm'], round=raw['round'], result=raw['result'],
                          printed_cpu=p['clock'], checker_cpu=p['checker_cpu'] or 'none', load=str(raw['load']),
                          digest_source=p['digest_source'], header_digest=d, original=archive[d]['id'],
                          verdict=archive[d]['verdict'], in_312=True,
                          r19_01_call=call, r19_01_result=old['result'], r19_01_cpu=str(old['cpu']),
                          r19_01_checker_cpu='not recorded', r19_01_load=str(old['load']),
                          r19_01_record=record[0], q24_08_via=q24[p['position']]['via']))
    assert len(trace) == 9 and {(t['arm'], t['round']) for t in trace} == set(src_calls)

    # The 72 T19-15 rows: outside the 312 by every manifest identifier.
    t19 = [p for p in positions if p['section'] == 'T19-15']
    ids = {a['id'] for a in archive.values()}
    unres = {u['source'] for u in unresolved}
    unres_ids = {u['id'] for u in unresolved}
    entries = []
    for m in manifest:
        mine = [p for p in t19 if p['digest'] == m['sha256']]
        entries.append(dict(name=m['name'], sha256=m['sha256'], canonical_sha256=m['canonical_sha256'],
                            n=m['n'], k=m['k'], kind=m['kind'], truth=m['truth'], rows=len(mine),
                            fit=sum(p['cls'] == 'fit' for p in mine), timeout=sum(p['cls'] == 'timeout' for p in mine),
                            sha256_in_312=m['sha256'] in archive, canonical_in_312=m['canonical_sha256'] in archive,
                            name_is_312_id=m['name'] in ids or any(i.startswith(m['name']) for i in ids),
                            in_22_unresolved=m['sha256'] in unres or m['canonical_sha256'] in unres
                            or m['name'] in unres_ids,
                            q24_08_every_row_outside_312=sorted({q24[p['position']]['in_312'] for p in mine}) == [False]))
    assert len(t19) == 72 and sum(e['rows'] for e in entries) == 72 and all(e['rows'] == 6 for e in entries)
    assert not any(e['sha256_in_312'] or e['canonical_in_312'] or e['name_is_312_id'] or e['in_22_unresolved']
                   for e in entries)
    assert all(e['q24_08_every_row_outside_312'] for e in entries)
    assert all(p['as9_entries_with_equal_fields'] == '1' and p['in_312'] == 'False' for p in t19)

    OUT.mkdir(parents=True, exist_ok=True)
    write('exclusions.csv', table97)
    write('r1901_trace.csv', trace)
    write('t19_15.csv', entries)
    files = {n: sha256((OUT / n).read_bytes()).hexdigest() for n in ('exclusions.csv', 'r1901_trace.csv',
                                                                       't19_15.csv')}
    totals = dict(
        outside=split(list(outside), verdict), categories={k: split(v, verdict) for k, v in by.items()},
        reasons={k: split([r['source'] for r in table97 if r['reason_' + k]], verdict)
                 for k in ('no_row', 'over_10_s', 'did_not_finish', 'files_only_after_timeouts',
                           'x251_other_evidence')},
        combinations=dict(Counter(r['reasons'] for r in table97)),
        observations_vs_archived_files={f'{a} | {b}': n for (a, b), n in sorted(cross.items())},
        changed_from_h26_06=[dict(id=r['id'], changed=r['changed_from_h26_06'], category=r['category'])
                             for r in changed],
        r1901=dict(header_digest=d, original=archive[d]['id'], verdict=archive[d]['verdict'], calls=9,
                   classes=dict(Counter(t['result'] for t in trace)), r19_01_results=dict(
                       Counter(t['r19_01_result'] for t in trace))),
        t19_15=dict(rows=72, entries=12, fit=sum(e['fit'] for e in entries),
                    timeout=sum(e['timeout'] for e in entries), in_312=0, in_22_unresolved=0))
    (OUT / 'exclusions.json').write_text(json.dumps(dict(task='I26-03', inputs=PINS, totals=totals, files=files),
                                                    indent=1, sort_keys=True) + '\n')
    print(json.dumps(totals, indent=1))


def same_order(replay, source):
    """The r1901 rows repeat R19-01's nine calls in the same (round, arm) order."""
    return [(r['round'], r['arm']) for r in replay] == [(r['round'], r['arm']) for r in source]


if __name__ == '__main__':
    main()
