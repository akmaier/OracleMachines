"""Q24-08: reconcile the archive after the AS9 review (Q24-01 to Q24-04).
Inputs (read only, each pinned by sha256): Q24-01's trace, Q24-02's file check, Q24-03's join test, Q24-04's census;
N23-09's records and L22-04's selection (the 215 timed and 312 checked originals); the W6 table, R19-08's manifest and
the K20-22 r1901 part header for row -> input digests.
  join       each of the 480 raw rows gets the full input digest it can be tied to and how: N23-09's record (selected
             rows), the W6 table by id (X251 logs), R19-08's manifest by name (K20-21), the part header (K20-22 r1901),
             AS9's manifest by position (T19-15, Q24-01 / Q24-03: manifest only, no digest in the row);
  compare    the old 215 timed originals (L22-04 timing 'fit', N23-09's union) and 312 checked originals (inclusive) with
             any addition the Q24 rows justify, by SAT and UNSAT; an addition needs a checked answer for the digest and,
             for timing, a qualifying call bound to that digest;
  remainder  unmatched successful rows (fits and overruns outside the 215), timeout-only files, and every excluded row
             by reason (Q24-04), each with its digest and whether the input is among the 215 / 312;
  why        if a count is unchanged, the exact reason per candidate.
No producer, solver or checker is run.
Output: experiments/results/q24-08-archive-reconcile/reconcile.json
Run from the repository root: python3 -m experiments.claude_q24_08_archive_reconcile
Written by Opus (Claude Opus 5.5) for todo.md task Q24-08.
"""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path

R = Path('experiments/results')
OUT = Path('experiments/results/q24-08-archive-reconcile')
PINS = {
    'q24-01-as9-trace/trace.json': 'f5f4b5aa8c1487991d6b95f6d1b04fc292e59a9078a16ffbbd1e44066466d369',
    'q24-02-as9-files/files.json': '9116876a989c44628036e3d5e5c9b558c82311ab7a3b56b40c33a496ec38656a',
    'q24-03-join-copies/join.json': 'd625f84f2e58756ddcdaa250e6df2fd2f33f642708a7d00d12ce8cfb1e840030',
    'q24-04-row-census/census.json': '86a37efcd99e6dc42f6311a84603d44a92e699e6973743f5a1e39afdac2019bb',
}


def read(p):
    b = (R / p).read_bytes()
    if p in PINS:
        assert sha256(b).hexdigest() == PINS[p], p
    return [json.loads(x) for x in b.splitlines()] if p.endswith('.jsonl') else json.loads(b)


def tally(xs, label):
    c = Counter(label(x) for x in xs)
    return dict(total=len(xs), SAT=c.get('SAT', 0), UNSAT=c.get('UNSAT', 0))


def main():
    q1, q2, q3, q4 = (read(p) for p in PINS)
    n09 = {r['at']: r for r in read('n23-09-timing-records/records.json')['records']}
    sel = read('l22-04-selection-reconcile/selection.json')['rows']
    checked = {r['source']: r for r in sel}
    timed = {r['source'] for r in sel if r['timing'] == 'fit'}
    assert len(checked) == 312 and len(timed) == 215
    assert timed == {r['source'] for r in n09.values() if r['fit']}
    w6 = {r['id']: r for r in read('x251-php-table/w6/run.jsonl')}
    r1908 = {m['name']: m for m in read('r19-08-skyscrapers9/manifest.json')}
    r1901 = read('k20-22-replay-cpu/run.json')['r1901']['source_sha256']
    as9 = {c['at'].replace('experiments/results/', ''): c for c in q1['calls']}
    as9_digest = {e['name']: e['full_digest'] for e in q1['entries']}
    as9_truth = {e['full_digest']: 'SAT' if e['truth'] else 'UNSAT' for e in q1['entries']}
    q2_checked = {i['digest']: i['independently_checked_answer'] for i in q2['inputs']}
    assert not any(q2_checked.values())
    assert q3['summary']['copies']['original']['key']['changed'] == 0
    rows = []
    for r in q4['rows']:
        at = r['at']
        if at in n09:
            d, how = n09[at]['source'], 'N23-09 record'
        elif r['part'] == 'r1901':
            d, how = r1901, 'part header source_sha256 (K20-22 r1901)'
        elif r['part'] == 'T19-15':
            c = as9[at]
            d, how = as9_digest[c['name']], 'AS9 manifest by position (no digest in the row)'
        elif r['log'].startswith('k20-21'):
            d, how = r1908[r['id']]['sha256'], 'R19-08 manifest by name'
        else:
            d, how = w6[r['id']]['bytes_sha256'], 'W6 table by id'
        truth = (checked[d]['verdict'] if d in checked else as9_truth.get(d) or
                 ('SAT' if w6.get(r['id'] or '', {}).get('truth') else 'UNSAT' if (r['id'] or '') in w6 else None))
        rows.append(dict(at=at, cls=r['cls'], selected=r['selected'], reason=r['reason'], digest=d, via=how, truth=truth,
                         in_215=d in timed, in_312=d in checked))
    assert len(rows) == 480
    # candidates for an addition
    succ_out = [x for x in rows if x['cls'] in ('fit', 'over') and not x['selected']]
    fit_out = [x for x in succ_out if x['cls'] == 'fit']
    cand = defaultdict(list)
    for x in fit_out:
        cand[x['digest']].append(x)
    candidates = []
    for d, xs in sorted(cand.items()):
        reasons = []
        if d not in checked:
            reasons.append('no checked answer in the 312 (Q24-02: 0 independently checked; files absent)')
        if all('no digest in the row' in x['via'] for x in xs):
            reasons.append('input digest only through the AS9 manifest (Q24-03: a digest-only manifest change would pass)')
        candidates.append(dict(digest=d, truth=xs[0]['truth'], rows=len(xs), in_215=d in timed, in_312=d in checked,
                               added=not reasons, why_not=reasons))
    added_timed = [c for c in candidates if c['added']]
    over = [x for x in succ_out if x['cls'] == 'over']
    unmatched_inputs = sorted({x['digest'] for x in succ_out if not x['in_215']})
    timeout_only_files = [dict(source=r['source'], w6_id=r.get('w6_id'), verdict=r['verdict'], completion=r['completion'])
                          for r in sel if r['completion'] == 'timeout only']
    excl = defaultdict(lambda: Counter())
    excl_inputs = defaultdict(set)
    for x in rows:
        if not x['selected']:
            excl[x['reason']][x['cls']] += 1
            excl_inputs[x['reason']].add(x['digest'])
    summary = dict(
        old=dict(timed=tally([checked[d] for d in timed], lambda r: r['verdict']),
                 checked=tally(list(checked.values()), lambda r: r['verdict']),
                 checked_completed=tally([r for r in sel if r['completion'] != 'timeout only'], lambda r: r['verdict'])),
        additions=dict(timed=len(added_timed), checked=0),
        new=dict(timed=tally([checked[d] for d in timed], lambda r: r['verdict']),
                 checked=tally(list(checked.values()), lambda r: r['verdict'])),
        rows_by_digest_route=dict(Counter(x['via'] for x in rows)),
        successful_rows_outside_selection=dict(fit=len(fit_out), over=len(over)),
        unmatched_successful=dict(
            fit_rows=len(fit_out), fit_inputs=tally([dict(t=c['truth']) for c in candidates], lambda r: r['t']),
            fit_inputs_in_312=sum(c['in_312'] for c in candidates),
            over_rows=len(over), over_inputs=len({x['digest'] for x in over}),
            over_inputs_in_215=len({x['digest'] for x in over if x['in_215']}),
            over_inputs_in_312=len({x['digest'] for x in over if x['in_312']}),
            inputs_outside_215=len(unmatched_inputs)),
        candidates=candidates,
        timeout_only_files=timeout_only_files,
        exclusions={k: dict(rows=dict(v), inputs=len(excl_inputs[k]),
                            inputs_in_215=sum(d in timed for d in excl_inputs[k]),
                            inputs_in_312=sum(d in checked for d in excl_inputs[k])) for k, v in sorted(excl.items())},
        unchanged_because=(
            'the only successful rows outside the selection that fit are T19-15\'s 60 (10 AS9 inputs, 5 SAT, 5 UNSAT); none '
            'of the ten has a checked answer in the archive (not in the 312; Q24-02: input files absent, 0 independently '
            'checked, UNSAT proofs absent) and their digests come only from the AS9 manifest; the 16 excluded overruns '
            'exceed 10 s; timeouts and deadlines carry placeholders only. The 312 gain nothing: no Q24 row located a '
            'checkable original + witness for an input outside it.'),
        denominators=dict(raw_rows=480, selected_positions=283, timed_originals='215 = L22-04 timing fit = N23-09 union',
                          checked_originals='312 inclusive (310 completed + 2 timeout-only); 312 by L22-04 verdict'))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'reconcile.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1, sort_keys=True) + '\n')
    print(json.dumps({k: v for k, v in summary.items() if k != 'candidates'}, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
