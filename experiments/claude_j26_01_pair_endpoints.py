"""J26-01: verify both endpoints of each selected pair in the I26-07 coverage table against the raw logs.
The reference is rebuilt from the eight history-pinned logs (I26-01 history and census, I26-04 raw_rows and check,
imported unchanged with their sha256 pinned). For every coverage row whose comparison names another position
('paired, same run' or 'other arm, same log (unpaired)'), both endpoints are reconstructed from raw observations:
  timing endpoint      timing_call is a raw position; its digest is the row's source and the archive gives the row's
                       id; it is a fit row; printed clock + checker (decimal) equals timing_clock_plus_checker; its
                       log is listed in timing_logs
  comparator endpoint  the position in comparison_observation is a raw row in the same log, section and digest; its
                       printed arm equals the raw arm and differs from the timing arm; its outcome text is rendered
                       from the raw row (a timeout keeps its placeholder, a certified row prints its clock)
  pair                 'paired, same run' holds exactly when both raw rows print the same pair index under one
                       (log, section, digest); the raw pair then has exactly these two rows. Conversely every
                       selected timing call printing a pair index must be shown paired with its partner.
Pair counts: from the raw rows, 24 explicit pairs on checked originals and 36 on the 12 AS9 inputs outside the 312,
kept separate; each per-input count in coverage.csv and outside_312.csv, and tables.json explicit_pairs_on_312, must
equal the raw count.
The four 'copied into the row (other run)' observations name no position of the eight logs; they are listed, not
checked here (J26-05).
Controls on temporary copies of the I26-07 tables: the line 2 -> 3 partner swap, copied costs, a wrong arm, a
relabelled id, an erased pairing, and pair counts moved between the two populations.
Outputs: experiments/results/j26-01-pair-endpoints/{endpoints.csv, pairs.json, controls.json}
Run from the repository root: python3 -B -m experiments.claude_j26_01_pair_endpoints
Written by Opus (Claude Opus 5.5) for todo.md task J26-01.
"""
from collections import Counter
import csv
from decimal import Decimal
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import shutil
import tempfile

R = Path('experiments/results')
TABLES = R / 'i26-07-corrected-tables'
OUT = R / 'j26-01-pair-endpoints'
PINS = {'u24-08-archive-table/archive_table.json': 'f3596690daa79fec1e43dad892aa0b20850a860057a3a6ca8f0e7b952a3c7df4',
        'as9-futoshiki-large/manifest.json': '8c7fad959daff0cc5cdc9534dc85440375d2e6e3c7935555da7bbf252acb20a7',
        'q24-08-archive-reconcile/reconcile.json': '2968c6727705dd64caef40d82dddebfcda165235749ccb28db3dc20f1b2aae6c'}
TABLE_PINS = {'coverage.csv': 'f06bbfccdc6cc972cf0cd9679787674f3122c5bebf4d939cd999b7c54dfddb69',
              'outside_312.csv': '3eda2806bac0672cc0f2e88016a2d134a4e6af4715c08fc1b697d45237afe7f0'}
MODULES = {'experiments/claude_i26_01_log_sections.py':
           '1c57e3e4c6d2572f65a9a7b6498fb17cdfcaa8394779e85cb3fc085eb58eb9a8',
           'experiments/claude_i26_04_explicit_pairs.py':
           'd8a3c81f80b965281817c48aa435c8b2241b3ae1d60832908650ac8dfbc9d4da'}
NAMED = ('paired, same run', 'other arm, same log (unpaired)')
TIMEOUT_TEXT = 'timeout (printed 10.0 is a placeholder, no time)'
OBS = re.compile(r'^(?P<position>\S+ (?:line \d+ \$|\$\.\S+)) (?P<arm>\S+) (?P<outcome>.+)$')


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def reference():
    for m, h in MODULES.items():
        assert sha256(Path(m).read_bytes()).hexdigest() == h, m
    from experiments import claude_i26_01_log_sections as i1
    from experiments import claude_i26_04_explicit_pairs as i4
    archive = {a['source']: a for a in json.loads(pinned('u24-08-archive-table/archive_table.json'))['rows']}
    manifest = json.loads(pinned('as9-futoshiki-large/manifest.json'))
    census_rows = json.loads(pinned('q24-08-archive-reconcile/reconcile.json'))['rows']
    logs = {log: i1.history(log)[0] for log in i1.LOGS}
    pos, errors = i1.census(logs, census_rows, {a['id']: h for h, a in archive.items()}, manifest)
    assert not errors, errors[0]
    raw = i4.raw_rows(logs)
    assert set(raw) == set(pos) and len(pos) == 480
    pairs, _, problems = i4.check(raw, pos)
    assert not problems, problems[0]
    return dict(archive=archive, as9={m['sha256'] for m in manifest}, pos=pos,
                raw={k: v[0] for k, v in raw.items()}, pairs=pairs)


def clock(call):
    return call.get('worker_cpu', call.get('cpu'))


def rendered(call, cls):
    """The outcome text the table should print for a comparator row."""
    if cls in ('timeout', 'deadline'):
        return f'{cls} (printed 10.0 is a placeholder, no time)'
    return f"{call['result']} {clock(call)}"


def pair_key(ref, at):
    p, call = ref['pos'][at], ref['raw'][at]
    return None if 'pair' not in call else (p['log'], p['section'], p['digest'], call['pair'])


def check(d, ref):
    """Check the copy of the tables in directory d; return (endpoint records, counts, problems)."""
    pos, raw, archive = ref['pos'], ref['raw'], ref['archive']
    cov = list(csv.DictReader(io.StringIO((d / 'coverage.csv').read_text())))
    out = list(csv.DictReader(io.StringIO((d / 'outside_312.csv').read_text())))
    tables = json.loads((d / 'tables.json').read_text())
    problems, records = [], []
    members = {}
    for k, rs, _ in ref['pairs']:
        members[k] = sorted(r['position'] for r in rs)

    for r in cov:
        rid, src, comp = r['id'], r['source'], r['comparison']
        a = archive.get(src)
        if a is None or a['id'] != rid:
            problems.append(f"{rid}: id disagrees with the digest {src[:16]} (archive id {a and a['id']})")
            continue
        at = r['timing_call']
        if at and at not in pos:
            problems.append(f'{rid}: timing_call {at!r} is not a position of the eight logs')
            continue
        if at:
            p, call = pos[at], raw[at]
            if p['digest'] != src:
                problems.append(f"{rid}: timing_call {at} is on digest {p['digest'][:16]}, not {src[:16]}")
            if p['cls'] != 'fit':
                problems.append(f"{rid}: timing_call {at} is a {p['cls']} row")
            total = Decimal(str(clock(call))) + Decimal(str(call.get('checker_cpu')))
            if r['timing_clock_plus_checker'] != str(total):
                problems.append(f"{rid}: timing_clock_plus_checker {r['timing_clock_plus_checker']!r}; raw "
                                f"{clock(call)} + {call.get('checker_cpu')} = {total} at {at}")
            if p['log'] not in r['timing_logs'].split(';'):
                problems.append(f"{rid}: timing_logs omits {p['log']}")
            k = pair_key(ref, at)
            if k is not None and comp != 'paired, same run':
                problems.append(f"{rid}: timing_call {at} prints pair {k[3]} with "
                                f"{[m for m in members[k] if m != at][0]}, but the comparison is {comp!r}")
        if comp not in NAMED:
            continue
        m = OBS.match(r['comparison_observation'])
        if not m or m['position'] not in pos:
            problems.append(f"{rid}: comparison_observation names no position: {r['comparison_observation']!r}")
            continue
        bt = m['position']
        q, other = pos[bt], raw[bt]
        p, call = pos[at], raw[at]
        rec = dict(id=rid, verdict=a['verdict'], digest=src, comparison=comp, log=p['log'], section=p['section'],
                   timing=at, timing_arm=call.get('arm'), timing_pair=call.get('pair', ''),
                   timing_slot=call.get('position', ''), timing_clock=clock(call),
                   timing_checker=call.get('checker_cpu'), timing_sum=r['timing_clock_plus_checker'],
                   comparator=bt, comparator_arm=other.get('arm'), comparator_pair=other.get('pair', ''),
                   comparator_slot=other.get('position', ''), comparator_class=q['cls'],
                   comparator_outcome=rendered(other, q['cls']))
        bad = []
        if (q['log'], q['section'], q['digest']) != (p['log'], p['section'], p['digest']):
            bad.append(f"comparator {bt} is on ({q['log']}, {q['section']}, {q['digest'][:16]}), "
                       f"not the timing call's ({p['log']}, {p['section']}, {p['digest'][:16]})")
        if m['arm'] != other.get('arm'):
            bad.append(f"comparator arm {m['arm']!r}; raw row {bt} has arm {other.get('arm')!r}")
        if other.get('arm') == call.get('arm'):
            bad.append(f"comparator {bt} has the timing call's own arm {call.get('arm')!r}")
        if m['outcome'] != rec['comparator_outcome']:
            bad.append(f"comparator outcome {m['outcome']!r}; raw row {bt} gives {rec['comparator_outcome']!r}")
        k1, k2 = pair_key(ref, at), pair_key(ref, bt)
        paired = k1 is not None and k1 == k2
        if paired and members[k1] != sorted([at, bt]):
            bad.append(f'raw pair {k1} has rows {members[k1]}')
        if comp == 'paired, same run' and not paired:
            bad.append(f"labelled paired, but raw pair indices differ: {at} pair {call.get('pair')}, "
                       f"{bt} pair {other.get('pair')}")
        if comp != 'paired, same run' and paired:
            bad.append(f'labelled unpaired, but {at} and {bt} are raw pair {k1[3]}')
        problems += [f'{rid}: {b}' for b in bad]
        rec['pair_reconstructed'] = paired
        rec['verified'] = not bad
        records.append(rec)

    on = [k for k, _, _ in ref['pairs'] if k[2] in archive]
    off = [k for k, _, _ in ref['pairs'] if k[2] in ref['as9']]
    counts = dict(on_312=len(on), outside_312=len(off), total=len(ref['pairs']))
    per = Counter(k[2] for k, _, _ in ref['pairs'])
    for r in cov:
        if r['source'] in archive and r['explicit_pairs'] != str(per[r['source']]):
            problems.append(f"{r['id']}: explicit_pairs {r['explicit_pairs']!r}; raw {per[r['source']]}")
    for r in out:
        if r['explicit_pairs'] != str(per[r['digest']]):
            problems.append(f"outside {r['digest'][:16]}: explicit_pairs {r['explicit_pairs']!r}; raw {per[r['digest']]}")
    shown_on = sum(int(r['explicit_pairs'] or 0) for r in cov)
    shown_off = sum(int(r['explicit_pairs'] or 0) for r in out)
    if (shown_on, shown_off) != (counts['on_312'], counts['outside_312']):
        problems.append(f"pair counts: tables {shown_on} on the 312 / {shown_off} outside; raw "
                        f"{counts['on_312']} / {counts['outside_312']}")
    if tables['subtotals'].get('explicit_pairs_on_312') != counts['on_312']:
        problems.append(f"tables.json explicit_pairs_on_312 {tables['subtotals'].get('explicit_pairs_on_312')}; "
                        f"raw {counts['on_312']}")
    return records, counts, problems


def edit(d, f, rid, field, old, new):
    p = d / f
    rows = list(csv.DictReader(io.StringIO(p.read_text())))
    key = 'id' if f == 'coverage.csv' else 'digest'
    hit = [r for r in rows if r[key] == rid or rid is None]
    r = hit[0]
    assert old in r[field], (rid, field, r[field])
    r[field] = r[field].replace(old, new, 1)
    with p.open('w', newline='') as fh:
        w = csv.DictWriter(fh, list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def main():
    for f, h in TABLE_PINS.items():
        assert sha256((TABLES / f).read_bytes()).hexdigest() == h, f
    real = {p.name: sha256(p.read_bytes()).hexdigest() for p in sorted(TABLES.iterdir())}
    ref = reference()
    records, counts, problems = check(TABLES, ref)
    assert not problems, problems
    assert counts == dict(on_312=24, outside_312=36, total=60), counts
    paired = [r for r in records if r['comparison'] == 'paired, same run']
    assert sorted(r['id'] for r in paired) == ['02401', '02807', '02903']
    assert all(r['verified'] and r['pair_reconstructed'] for r in paired)
    assert len(records) == 12 and all(r['verified'] for r in records)
    copied = sorted(r['id'] for r in csv.DictReader(io.StringIO((TABLES / 'coverage.csv').read_text()))
                    if r['comparison'] == 'copied into the row (other run)')

    cases = []
    tmp = Path(tempfile.mkdtemp(prefix='j26-01-'))
    try:
        def ctrl(name, edits, must):
            d = tmp / f'case{len(cases)}'
            shutil.copytree(TABLES, d)
            for e in edits:
                if e[0] == 'tables.json':
                    t = json.loads((d / 'tables.json').read_text())
                    t['subtotals'][e[1]] = e[2]
                    (d / 'tables.json').write_text(json.dumps(t, indent=1, sort_keys=True) + '\n')
                else:
                    edit(d, *e)
            _, _, probs = check(d, ref)
            assert bool(probs) == bool(must), (name, probs)
            for m in must:
                assert any(m in x for x in probs), (name, m, probs)
            cases.append(dict(case=name, rejected=bool(probs), problems=probs))

        L = 'r19-02-low-load/runs.jsonl'
        ctrl('positive: unchanged copy', [], [])
        ctrl('02401 partner moved from R19-02 line 2 to line 3 (same input, arm and timeout; pair 1, not 0)',
             [('coverage.csv', '02401', 'comparison_observation', f'{L} line 2 $', f'{L} line 3 $')],
             ['labelled paired, but raw pair indices differ', 'raw pair'])
        ctrl('02401 selected cost 4.902 changed to 14.902',
             [('coverage.csv', '02401', 'timing_clock_plus_checker', '4.902', '14.902')],
             ['timing_clock_plus_checker', '4.845 + 0.057 = 4.902'])
        ctrl("02401 comparator timeout given the selected call's cost (copied cost)",
             [('coverage.csv', '02401', 'comparison_observation', TIMEOUT_TEXT, 'certified 4.845')],
             ["raw row r19-02-low-load/runs.jsonl line 2 $ gives 'timeout"])
        ctrl("02582 comparator (unpaired, certified) given the selected call's clock (copied cost)",
             [('coverage.csv', '02582', 'comparison_observation', 'certified 6.972', 'certified 5.947')],
             ["gives 'certified 6.972'"])
        ctrl('02807 comparator printed with the wrong arm (v7k25 for v7k23)',
             [('coverage.csv', '02807', 'comparison_observation', ' v7k23 ', ' v7k25 ')],
             ["comparator arm 'v7k25'"])
        ctrl('02903 comparator replaced by its own timing call (wrong arm, same row)',
             [('coverage.csv', '02903', 'comparison_observation', 'line 25 $ v7k23 ' + TIMEOUT_TEXT,
               'line 26 $ v7k25 certified 5.542')],
             ["has the timing call's own arm"])
        ctrl('02401 relabelled 02807', [('coverage.csv', '02401', 'id', '02401', '02807')],
             ['02807: id disagrees with the digest'])
        ctrl('02807 pairing erased (labelled unpaired)',
             [('coverage.csv', '02807', 'comparison', 'paired, same run', 'other arm, same log (unpaired)')],
             ['labelled unpaired, but'])
        ctrl('one pair moved from the 36 outside to the 24 on the 312',
             [('coverage.csv', '02401', 'explicit_pairs', '8', '9'),
              ('outside_312.csv', None, 'explicit_pairs', '3', '2'),
              ('tables.json', 'explicit_pairs_on_312', 25)],
             ['explicit_pairs', 'pair counts: tables 25 on the 312 / 35 outside', 'explicit_pairs_on_312 25'])
    finally:
        shutil.rmtree(tmp)
    after = {p.name: sha256(p.read_bytes()).hexdigest() for p in sorted(TABLES.iterdir())}
    assert after == real

    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / 'endpoints.csv').open('w', newline='') as fh:
        w = csv.DictWriter(fh, list(records[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(sorted(records, key=lambda r: (r['comparison'] != 'paired, same run', r['id'])))
    raw_pairs = []
    for k, rs, _ in sorted(ref['pairs'], key=lambda x: (x[0][2] not in ref['archive'], x[0][0], x[0][1],
                                                          x[0][2], x[0][3])):
        raw_pairs.append(dict(log=k[0], section=k[1], digest=k[2], pair=k[3],
                              population='checked (312)' if k[2] in ref['archive'] else 'AS9 outside the 312',
                              original=ref['archive'][k[2]]['id'] if k[2] in ref['archive'] else '',
                              rows=[dict(position=r['position'], arm=r['arm'], slot=r['slot'], cls=r['cls'],
                                         clock=r['clock'], checker=r['checker_cpu']) for r in rs]))
    (OUT / 'pairs.json').write_text(json.dumps(dict(
        task='J26-01', modules=MODULES, inputs=PINS, tables=TABLE_PINS, counts=counts,
        selected_paired=sorted(r['id'] for r in paired),
        selected_unpaired=sorted(r['id'] for r in records if r['comparison'] != 'paired, same run'),
        copied_not_checked_here=copied, raw_pairs=raw_pairs), indent=1, sort_keys=True) + '\n')
    (OUT / 'controls.json').write_text(json.dumps(dict(task='J26-01', tables_digests=real, tables_unchanged=True,
                                                       cases=cases), indent=1, sort_keys=True) + '\n')
    for r in paired:
        print(r['id'], r['timing'], r['timing_arm'], r['timing_sum'], '<->', r['comparator'], r['comparator_arm'],
              r['comparator_outcome'], 'pair', r['timing_pair'])
    print(counts, len(records), 'endpoint records;', len(cases), 'controls')
    for c in cases:
        print(' ', 'REJECT' if c['rejected'] else 'pass  ', c['case'], '|', (c['problems'] or [''])[0][:90])


if __name__ == '__main__':
    main()
