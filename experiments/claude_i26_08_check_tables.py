"""I26-08: a read-only command checking the revised (I26-07) tables against the raw records.
  python3 -B -m experiments.claude_i26_08_check_tables [--tables DIR]
DIR defaults to experiments/results/i26-07-corrected-tables and must hold coverage.csv, positions.csv,
outside_312.csv, unresolved.csv and tables.json. Nothing is written. The reference is rebuilt from the raw records,
not from I26-07's outputs: the eight logs at their history-pinned blobs (all sections, I26-01's census), E25-05's
positions, the Dec 23 evening verified records, the C25-07 selected sets, the F25-08 receipts, the U24-08 archive,
the AS9 manifest and P24-08's labels. Checks:
  sections    per original and per AS9 input: rows in all sections, fit, over, unfinished, sections; total 480
  positions   per original: fit, verified, selected files, selected call, other call, different files, no record
  receipts    per timed original: timing call = F25-08 position, check_receipt = F25-08 run + call, and the check
              label agrees with whether the selected position is the receipt's own call
  pairs       per original and AS9 input: explicit pairs, outcomes, two-certified and qualifying pairs; a comparison
              claimed to qualify needs a qualifying pair; a timeout's 10.0 may not be shown as a time
  totals      verdicts, timing categories and their subtotals; tables.json census and subtotals; the 22 labels
Exit status: 0 OK, 1 FAILED (each failure named), 2 UNAVAILABLE (a reference record or its history is missing),
3 usage error.
Written by Opus (Claude Opus 5.5) for todo.md task I26-08.
"""
from collections import Counter
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess
import sys

R = Path('experiments/results')
DEFAULT = R / 'i26-07-corrected-tables'
FILES = ('coverage.csv', 'positions.csv', 'outside_312.csv', 'unresolved.csv', 'tables.json')
PINS = {'e25-05-timing-companion/positions.csv': '44a78233072e9070d4dc9c698f3a2aa11d68033e8de62d614eb97f08e18988dc',
        'cnf-opus-dec23-evening-review/audit.json': 'a39a3f249e68797b4d64ac6bce8d94ec4bf9769b26619a746e10b2b9e2ae87c2',
        'c25-07-portable-manifest/manifest.json': '7675497a234aa9bc3fc7f4daa0e4590a9434314885326b27f53bffd3bc08fd3a',
        'f25-08-companion/companion.csv': '1f4c207368c9c15e6da95316fc72e47182a79d16c8304993a1b8c3a7b3276cb4',
        'u24-08-archive-table/archive_table.json': 'f3596690daa79fec1e43dad892aa0b20850a860057a3a6ca8f0e7b952a3c7df4',
        'as9-futoshiki-large/manifest.json': '8c7fad959daff0cc5cdc9534dc85440375d2e6e3c7935555da7bbf252acb20a7',
        'q24-08-archive-reconcile/reconcile.json': '2968c6727705dd64caef40d82dddebfcda165235749ccb28db3dc20f1b2aae6c',
        'p24-08-unknowns/unknowns.json': '7f7d7722b0721d3b24983d133e752ad1b24fb4b98881f33ae337bdf5e687417b'}
MODULES = {'experiments/claude_i26_01_log_sections.py':
           '1c57e3e4c6d2572f65a9a7b6498fb17cdfcaa8394779e85cb3fc085eb58eb9a8',
           'experiments/claude_i26_04_explicit_pairs.py':
           'd8a3c81f80b965281817c48aa435c8b2241b3ae1d60832908650ac8dfbc9d4da'}
UNAVAILABLE = (OSError, AssertionError, subprocess.CalledProcessError)


class Usage(Exception):
    pass


def parse(argv):
    tables = None
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == '--tables' or a.startswith('--tables='):
            if tables is not None:
                raise Usage('--tables given twice')
            if a == '--tables':
                if i + 1 >= len(argv):
                    raise Usage('--tables needs a directory')
                tables, i = argv[i + 1], i + 2
            else:
                tables, i = a.split('=', 1)[1], i + 1
            if not tables:
                raise Usage('--tables needs a directory')
        else:
            raise Usage(f'unknown argument {a!r}')
    d = Path(tables) if tables is not None else DEFAULT
    if not d.is_dir():
        raise Usage(f'{d} is not a directory')
    missing = [f for f in FILES if not (d / f).is_file()]
    if missing:
        raise Usage(f'{d} lacks ' + ', '.join(missing))
    return d


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], f'{p} differs from its pinned sha256'
    return b


def reference():
    """Everything the tables should say, from the raw records. Raises UNAVAILABLE if a record or history is missing."""
    for m, h in MODULES.items():
        assert sha256(Path(m).read_bytes()).hexdigest() == h, f'{m} differs from its pinned sha256'
    from experiments import claude_i26_01_log_sections as i1
    from experiments import claude_i26_04_explicit_pairs as i4
    archive = {a['source']: a for a in json.loads(pinned('u24-08-archive-table/archive_table.json'))['rows']}
    manifest = json.loads(pinned('as9-futoshiki-large/manifest.json'))
    census_rows = json.loads(pinned('q24-08-archive-reconcile/reconcile.json'))['rows']
    logs = {log: i1.history(log)[0] for log in i1.LOGS}
    pos, errors = i1.census(logs, census_rows, {a['id']: h for h, a in archive.items()}, manifest)
    assert not errors, 'the raw logs do not reconcile: ' + errors[0]
    pairs, _, problems = i4.check(i4.raw_rows(logs), pos)
    assert not problems, problems[0]

    ref = {}
    for h in set(archive) | {m['sha256'] for m in manifest}:
        rs = [p for p in pos.values() if p['digest'] == h]
        c = Counter(p['cls'] for p in rs)
        ps = [x for k, x, _ in pairs if k[2] == h]
        ref[h] = dict(rows_all_sections=len(rs), rows_fit=c['fit'], rows_over=c['over'],
                      rows_unfinished=c['timeout'] + c['deadline'], timeout=c['timeout'],
                      sections_with_rows=';'.join(sorted({f"{p['log']} {p['section'] or '(lines)'}" for p in rs})),
                      explicit_pairs=len(ps),
                      explicit_pairs_outcomes=';'.join(f'{k}={n}' for k, n in sorted(Counter(
                          ' / '.join(sorted(r['cls'] for r in x)) for x in ps).items())),
                      explicit_pairs_two_certified=sum(all(r['cls'] in ('fit', 'over') for r in x) for x in ps),
                      explicit_pairs_qualifying=sum(all(r['exit'] for r in x) for x in ps))

    e25 = list(csv.DictReader(io.StringIO(pinned('e25-05-timing-companion/positions.csv').decode())))
    verified = json.loads(pinned('cnf-opus-dec23-evening-review/audit.json'))['verified']
    sets = {e['source']: e['set']['roles'] for e in json.loads(pinned('c25-07-portable-manifest/manifest.json'))[
        'manifest']}
    selected = {r['source']: r for r in csv.DictReader(io.StringIO(pinned('f25-08-companion/companion.csv').decode()))}
    for h in archive:
        ref[h].update(positions_verified=0, positions_selected_files=0, positions_selected_call=0,
                      positions_other_call_identical=0, positions_different_files=0, positions_no_verified_record=0)
    for p in e25:
        h, r = p['source'], ref[p['source']]
        assert pos[p['position']]['digest'] == h and pos[p['position']]['cls'] == 'fit'
        if not p['verified_record']:
            r['positions_no_verified_record'] += 1
            continue
        v = verified[int(p['verified_record'].split('[')[-1].rstrip(']'))]
        assert (v['run'], v['call'], v['hashes']['cnf'], v['label']) == (p['run'], p['tag'], h, archive[h]['verdict'])
        r['positions_verified'] += 1
        if v['hashes'] != {k: x['sha256'] for k, x in sets[h].items()}:
            r['positions_different_files'] += 1
            continue
        r['positions_selected_files'] += 1
        s = selected.get(h)
        if s and (v['run'], v['call']) == (s['receipt_run'], s['receipt_call']):
            r['positions_selected_call'] += 1
        else:
            r['positions_other_call_identical'] += 1
    for h, a in archive.items():
        r, s = ref[h], selected.get(h)
        r.update(id=a['id'], verdict=a['verdict'])
        if s:
            r.update(timing_category='within 10 s', timing_call=s['position'],
                     check_receipt=f"{s['receipt_run']} {s['receipt_call']}",
                     check='receipt from the same call' if s['receipt_is_match'] == 'yes' else
                     'receipt by content (another call, equal bytes)')
        else:
            r.update(timing_category='missing' if not r['rows_all_sections'] else
                     'unfinished only' if not r['rows_fit'] + r['rows_over'] else
                     'completed over budget' if not r['rows_fit'] else 'fit row without a selected call',
                     timing_call='', check_receipt='', check='no timing call to attribute')
    unknowns = json.loads(pinned('p24-08-unknowns/unknowns.json'))
    labels = {m['source']: m['truth'] for m in unknowns['misses'] if m['category'] == 'unavailable (no checked file)'}
    return dict(archive=archive, ref=ref, as9={m['sha256']: m for m in manifest}, labels=labels, total=len(pos),
                classes=Counter(p['cls'] for p in pos.values()))


def read_tables(d):
    out = {}
    for f in FILES:
        b = (d / f).read_bytes()
        out[f] = json.loads(b) if f.endswith('.json') else list(csv.DictReader(io.StringIO(b.decode())))
    return out


def check(t, ref):
    fail = {k: [] for k in ('sections', 'positions', 'receipts', 'pairs', 'totals')}
    archive, rr = ref['archive'], ref['ref']
    cov = {r['source']: r for r in t['coverage.csv']}
    cnt = {r['source']: r for r in t['positions.csv']}
    out = {r['digest']: r for r in t['outside_312.csv']}
    if len(cov) != len(t['coverage.csv']) or set(cov) != set(archive):
        fail['totals'].append(f'coverage.csv has {len(t["coverage.csv"])} rows for {len(set(cov) & set(archive))} '
                              f'of the {len(archive)} checked originals')
    if set(cnt) != set(archive):
        fail['positions'].append(f'positions.csv covers {len(set(cnt) & set(archive))} of {len(archive)} originals')
    if set(out) != set(ref['as9']):
        miss = sorted(set(ref['as9']) - set(out))
        fail['sections'].append('outside_312.csv omits ' + ', '.join(
            f"{ref['as9'][h]['name']} ({rr[h]['rows_all_sections']} rows, {rr[h]['timeout']} timeouts)" for h in miss)
            if miss else 'outside_312.csv lists inputs that have no rows')
    sec = ('rows_all_sections', 'rows_fit', 'rows_over', 'rows_unfinished', 'sections_with_rows')
    posk = ('positions_verified', 'positions_selected_files', 'positions_selected_call',
            'positions_other_call_identical', 'positions_different_files', 'positions_no_verified_record')
    pairk = ('explicit_pairs', 'explicit_pairs_outcomes', 'explicit_pairs_two_certified', 'explicit_pairs_qualifying')
    for h in sorted(set(cov) & set(archive), key=lambda h: archive[h]['id']):
        c, r, i = cov[h], rr[h], archive[h]['id']
        for k in sec:
            if str(c.get(k)) != str(r[k]):
                fail['sections'].append(f'{i} {k}: table {c.get(k)!r}, logs {r[k]!r}')
        for k in posk:
            for name, row in (('coverage.csv', c), ('positions.csv', cnt.get(h, {}))):
                if str(row.get(k)) != str(r[k]):
                    fail['positions'].append(f'{i} {name} {k}: table {row.get(k)!r}, records {r[k]!r}')
        if h in cnt and str(cnt[h].get('positions_fit')) != str(r['rows_fit']):
            fail['positions'].append(f"{i} positions.csv positions_fit: table {cnt[h].get('positions_fit')!r}, "
                                     f"logs {r['rows_fit']!r}")
        for k in ('timing_call', 'check_receipt', 'check'):
            if c.get(k) != r[k]:
                fail['receipts'].append(f'{i} {k}: table {c.get(k)!r}, F25-08 {r[k]!r}')
        for k in pairk:
            if str(c.get(k)) != str(r[k]):
                fail['pairs'].append(f'{i} {k}: table {c.get(k)!r}, logs {r[k]!r}')
        if c.get('comparison_qualifies') != 'False' and not r['explicit_pairs_qualifying']:
            fail['pairs'].append(f"{i} comparison_qualifies {c.get('comparison_qualifies')!r} without a qualifying "
                                 'pair (no explicit pair with exits on both sides)')
        obs = c.get('comparison_observation', '')
        if ' timeout 10.0' in obs or '"cpu": "10.0"}' in obs:
            fail['pairs'].append(f'{i} comparison_observation shows a timeout placeholder as a time: {obs[:80]!r}')
        if c.get('verdict') != r['verdict']:
            fail['totals'].append(f"{i} verdict {c.get('verdict')!r}, archive {r['verdict']!r}")
        if c.get('timing_category') != r['timing_category']:
            fail['totals'].append(f"{i} timing_category {c.get('timing_category')!r}, logs and F25-08 "
                                  f"{r['timing_category']!r}")
    for h in sorted(set(out) & set(ref['as9'])):
        o, r = out[h], rr[h]
        for k, rk in (('rows', 'rows_all_sections'), ('fit', 'rows_fit'), ('timeout', 'timeout'),
                      ('explicit_pairs', 'explicit_pairs')):
            if str(o.get(k)) != str(r[rk]):
                fail['sections'].append(f"{o.get('name')} outside_312.csv {k}: table {o.get(k)!r}, logs {r[rk]!r}")
        if o.get('in_312') != 'False' or h in archive:
            fail['sections'].append(f"{o.get('name')} is marked or found in the 312")
    rows = sum(int(c.get('rows_all_sections') or 0) for c in cov.values()) + sum(
        int(o.get('rows') or 0) for o in out.values())
    if rows != ref['total']:
        fail['totals'].append(f'the tables account for {rows} rows; the logs have {ref["total"]}')
    census = t['tables.json'].get('census', {})
    want = dict(total=ref['total'], over=ref['classes']['over'], timeout=ref['classes']['timeout'],
                deadline=ref['classes']['deadline'])
    for k, v in want.items():
        if census.get(k) != v:
            fail['totals'].append(f'tables.json census.{k} {census.get(k)!r}, logs {v}')

    def split(xs):
        c = Counter(rr[h]['verdict'] for h in xs)
        return dict(total=len(xs), SAT=c['SAT'], UNSAT=c['UNSAT'])

    sub = t['tables.json'].get('subtotals', {})
    expect = dict(checked=split(list(archive)), timed=split([h for h in archive if rr[h]['timing_category'] ==
                                                             'within 10 s']),
                  **{k: split([h for h in archive if rr[h]['timing_category'] == k])
                     for k in ('missing', 'unfinished only', 'completed over budget')},
                  positions_fit=sum(rr[h]['rows_fit'] for h in archive),
                  positions_verified=sum(rr[h]['positions_verified'] for h in archive),
                  positions_selected_files=sum(rr[h]['positions_selected_files'] for h in archive),
                  positions_selected_call=sum(rr[h]['positions_selected_call'] for h in archive),
                  explicit_pairs_on_312=sum(rr[h]['explicit_pairs'] for h in archive),
                  explicit_pairs_qualifying=sum(rr[h]['explicit_pairs_qualifying'] for h in archive))
    for k, v in expect.items():
        if sub.get(k) != v:
            fail['totals'].append(f'tables.json subtotals.{k} {sub.get(k)!r}, records {v!r}')
    un = {u['source']: u for u in t['unresolved.csv']}
    if {h: u.get('label') for h, u in un.items()} != ref['labels']:
        fail['totals'].append('unresolved.csv labels differ from P24-08 (22: 8 SAT, 14 UNSAT)')
    if set(un) & set(archive):
        fail['totals'].append('an unresolved case is among the 312')
    return fail


def main(argv):
    try:
        d = parse(argv)
    except Usage as e:
        print(f'usage error: {e}', file=sys.stderr)
        print('usage: python3 -B -m experiments.claude_i26_08_check_tables [--tables DIR]', file=sys.stderr)
        return 3
    print(f'tables: {d.resolve() if d != DEFAULT else DEFAULT}')
    try:
        ref = reference()
    except UNAVAILABLE as e:
        print(f'reference: UNAVAILABLE ({e})')
        print('INCOMPLETE: nothing was checked')
        return 2
    try:
        t = read_tables(d)
    except (ValueError, UnicodeDecodeError) as e:
        print(f'tables: FAILED (not readable: {e})')
        print('FAILED')
        return 1
    fail = check(t, ref)
    for k, v in fail.items():
        print(f'{k}: ' + ('OK' if not v else f'{len(v)} failure(s)'))
        for x in v[:12]:
            print(f'  {x}')
        if len(v) > 12:
            print(f'  ... and {len(v) - 12} more')
    bad = any(fail.values())
    print('FAILED' if bad else 'OK')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
