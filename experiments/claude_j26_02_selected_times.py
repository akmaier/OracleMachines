"""J26-02: check the selected time and clock type on every checked original of the I26-07 coverage table.
For each of the 312 originals the expected timing fields are derived from the raw records, never from the table:
  selected call   F25-08's position for the original (the recorded call), which must be a fit row of the eight
                  history-pinned logs on the original's digest (I26-01 census, imported unchanged)
  printed sum     the raw row's printed clock + checker CPU, added as decimals; it must be below 10 and equal
                  F25-08's component sum (and its logged total where one is printed)
  clock type      serial or pooled, from the producing driver at the log's own commit (git show; driver and commit
                  as B25-06 recorded them): a section is pooled when its calls are submitted to an executor. Only
                  K20-22's y2018 section is (ThreadPoolExecutor(3)); every other section is serial
  timing logs     the logs holding a fit position with the selected files (I26-02 relation 'verified, selected
                  files, ...'; H26-04's 'matched'), each confirmed as a raw fit row on the digest
  category        within 10 s for a selected call; otherwise missing / unfinished only / completed over budget from
                  the raw rows (no row; only timeouts or deadlines; completed only over 10 s)
For the 97 exclusions every timing value must be blank (timing_call, timing_clock_plus_checker, timing_logs), timing is
'none within 10 s', and timing_missing must name exactly the raw conditions it can be derived from: 'no timing row'
iff there is no row, 'did not finish' iff an unfinished row exists, 'over 10 s' iff a completed row is over budget.
Other reasons ('X251: other evidence', 'timeout-only files') are passed through and left to J26-05.
Controls on temporary copies of the I26-07 tables: 4.902 changed to 14.902, a false clock type in both directions, a
default timeout value on an exclusion (alone, and with its timeout row given as the selected call), a selected sum on
an exclusion and a blanked selected call.
Outputs: experiments/results/j26-02-selected-times/{originals.csv, drivers.json, controls.json}
Run from the repository root: python3 -B -m experiments.claude_j26_02_selected_times
Written by Opus (Claude Opus 5.5) for todo.md task J26-02.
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
import subprocess
import tempfile

R = Path('experiments/results')
TABLES = R / 'i26-07-corrected-tables'
OUT = R / 'j26-02-selected-times'
PINS = {'u24-08-archive-table/archive_table.json': 'f3596690daa79fec1e43dad892aa0b20850a860057a3a6ca8f0e7b952a3c7df4',
        'as9-futoshiki-large/manifest.json': '8c7fad959daff0cc5cdc9534dc85440375d2e6e3c7935555da7bbf252acb20a7',
        'q24-08-archive-reconcile/reconcile.json': '2968c6727705dd64caef40d82dddebfcda165235749ccb28db3dc20f1b2aae6c',
        'f25-08-companion/companion.csv': '1f4c207368c9c15e6da95316fc72e47182a79d16c8304993a1b8c3a7b3276cb4',
        'i26-02-verified-vs-selected/positions.csv':
        'b64bb4673c5b7431f2a9bea2380734967fc17e20e64689b68cbed4b15645e407',
        'b25-06-clock-scope/clock_scope.json': 'd31c6c919b03cb4d58312fd095efdc02743268b94a723dbfd4155529d5a893b5'}
TABLE_PINS = {'coverage.csv': 'f06bbfccdc6cc972cf0cd9679787674f3122c5bebf4d939cd999b7c54dfddb69'}
MODULES = {'experiments/claude_i26_01_log_sections.py':
           '1c57e3e4c6d2572f65a9a7b6498fb17cdfcaa8394779e85cb3fc085eb58eb9a8'}
EXECUTOR = re.compile(r'\b(ThreadPoolExecutor|ProcessPoolExecutor|Pool)\(')
TEN = Decimal(10)
DERIVED_REASONS = ('no timing row', 'over 10 s', 'did not finish')


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def driver_clock(log, scope):
    """{section: 'pooled' | 'serial'} from the driver source at the log's commit, with the evidence lines."""
    s = scope['logs'][log]
    src = subprocess.run(['git', 'show', f"{s['commit']}:{s['driver']}"], capture_output=True, text=True,
                         check=True).stdout
    lines = src.splitlines()
    hits = [(i + 1, x.strip()) for i, x in enumerate(lines) if EXECUTOR.search(x)]
    sections = {}
    if log == 'k20-22-replay-cpu/run.json':
        # each stage is one `if '<stage>' in stages:` block of main()
        starts = {st: next(i for i, x in enumerate(lines) if x.strip() == f"if '{st}' in stages:")
                  for st in ('r1901', 'y2018')}
        ends = {'r1901': starts['y2018'], 'y2018': next(i for i, x in enumerate(lines) if i > starts['y2018'] and
                                                       x.startswith('    ') and not x.startswith('        ')
                                                       and x.strip() and not x.strip().startswith('if'))}
        for st in starts:
            inside = [h for h in hits if starts[st] < h[0] <= ends[st]]
            sections[f'{st}.rows'] = ('pooled' if inside else 'serial', inside)
    else:
        assert not [h for h in hits if not h[1].startswith(('from ', 'import '))], (log, hits)
        sections['every section'] = ('serial', [])
    return dict(commit=s['commit'], driver=s['driver'], b25_06_pooled=s['pooled'],
                driver_sha256=sha256(src.encode()).hexdigest(),
                sections={k: dict(clock=v[0], executor_lines=[f'{n}: {t}' for n, t in v[1]])
                          for k, v in sections.items()})


def reference():
    for m, h in MODULES.items():
        assert sha256(Path(m).read_bytes()).hexdigest() == h, m
    from experiments import claude_i26_01_log_sections as i1
    archive = {a['source']: a for a in json.loads(pinned('u24-08-archive-table/archive_table.json'))['rows']}
    manifest = json.loads(pinned('as9-futoshiki-large/manifest.json'))
    census_rows = json.loads(pinned('q24-08-archive-reconcile/reconcile.json'))['rows']
    logs = {log: i1.history(log)[0] for log in i1.LOGS}
    pos, errors = i1.census(logs, census_rows, {a['id']: h for h, a in archive.items()}, manifest)
    assert not errors, errors[0]
    f25 = {r['source']: r for r in csv.DictReader(io.StringIO(pinned('f25-08-companion/companion.csv').decode()))}
    scope = json.loads(pinned('b25-06-clock-scope/clock_scope.json'))
    drivers = {log: driver_clock(log, scope) for log in sorted({pos[r['position']]['log'] for r in f25.values()})}
    for log, d in drivers.items():
        assert (d['b25_06_pooled'] is True) == any(s['clock'] == 'pooled' for s in d['sections'].values()), log

    matched = {}
    for q in csv.DictReader(io.StringIO(pinned('i26-02-verified-vs-selected/positions.csv').decode())):
        assert pos[q['position']]['digest'] == q['source'] and pos[q['position']]['cls'] == 'fit', q['position']
        if q['relation'].startswith('verified, selected files'):
            matched.setdefault(q['source'], set()).add(pos[q['position']]['log'])
    exp = {}
    for h, a in archive.items():
        rows = [p for p in pos.values() if p['digest'] == h]
        c = Counter(p['cls'] for p in rows)
        e = dict(id=a['id'], verdict=a['verdict'])
        s = f25.get(h)
        if s:
            p = pos[s['position']]
            assert p['digest'] == h and p['cls'] == 'fit', (a['id'], s['position'])
            total = Decimal(p['clock']) + Decimal(p['checker_cpu'])
            assert str(total) == p['clock_plus_checker'] == s['component_sum'] and total < TEN, (a['id'], total)
            assert s['total_value'] in ('', s['component_sum']) or Decimal(s['total_value']) == total, a['id']
            assert s['clock_field'] == p['clock_field'] and s['clock_value'] == p['clock'], a['id']
            sec = drivers[p['log']]['sections']
            clock = sec.get(p['section'], sec.get('every section'))['clock']
            e.update(timing=f'within 10 s, {clock}', timing_call=s['position'], timing_clock_plus_checker=str(total),
                     timing_logs=';'.join(sorted(matched[h])),
                     timing_category='within 10 s', timing_missing='', clock_field=p['clock_field'],
                     clock=p['clock'], checker=p['checker_cpu'], f25_08_reading=s['pooled'])
        else:
            assert not c['fit'], a['id']
            done, unfinished = c['over'], c['timeout'] + c['deadline']
            e.update(timing='none within 10 s', timing_call='', timing_clock_plus_checker='', timing_logs='',
                     timing_category='missing' if not rows else 'unfinished only' if not done else
                     'completed over budget',
                     timing_missing=';'.join(x for x, on in zip(DERIVED_REASONS, (not rows, done, unfinished)) if on),
                     clock_field='', clock='', checker='', f25_08_reading='')
        e['rows'] = dict(c)
        exp[h] = e
    return dict(exp=exp, drivers=drivers, archive=archive)


def check(d, ref):
    exp, problems = ref['exp'], []
    cov = list(csv.DictReader(io.StringIO((d / 'coverage.csv').read_text())))
    seen = Counter(r['source'] for r in cov)
    for h, e in exp.items():
        if seen[h] != 1:
            problems.append(f"{e['id']}: {seen[h]} rows in coverage.csv")
    for r in cov:
        e = exp.get(r['source'])
        if e is None or e['id'] != r['id']:
            problems.append(f"{r['id']}: id disagrees with the digest {r['source'][:16]}")
            continue
        for f in ('timing', 'timing_call', 'timing_clock_plus_checker', 'timing_logs', 'timing_category'):
            if r[f] != e[f]:
                problems.append(f"{e['id']} {f}: table {r[f]!r}, records {e[f]!r}")
        if e['timing_call']:
            if r['timing_missing']:
                problems.append(f"{e['id']} timing_missing: table {r['timing_missing']!r} on a selected call")
        else:
            got = r['timing_missing'].split(';') if r['timing_missing'] else []
            derived = [x for x in got if x in DERIVED_REASONS]
            if sorted(derived) != sorted(e['timing_missing'].split(';') if e['timing_missing'] else []):
                problems.append(f"{e['id']} timing_missing: table derivable reasons {derived}, records "
                                f"{e['timing_missing']!r}")
    return problems


def main():
    for f, h in TABLE_PINS.items():
        assert sha256((TABLES / f).read_bytes()).hexdigest() == h, f
    real = {p.name: sha256(p.read_bytes()).hexdigest() for p in sorted(TABLES.iterdir())}
    ref = reference()
    problems = check(TABLES, ref)
    assert not problems, problems
    exp = ref['exp']
    cats = Counter((e['timing_category'], e['verdict']) for e in exp.values())
    clocks = Counter(e['timing'] for e in exp.values())
    assert clocks == {'within 10 s, pooled': 199, 'within 10 s, serial': 16, 'none within 10 s': 97}, clocks
    assert all(e['timing'].split(', ')[-1] + ', no exit' == e['f25_08_reading'] for e in exp.values() if e['timing_call'])
    sums = sorted((Decimal(e['timing_clock_plus_checker']), e['id']) for e in exp.values() if e['timing_call'])

    cases = []
    tmp = Path(tempfile.mkdtemp(prefix='j26-02-'))
    try:
        def ctrl(name, edits, must):
            d = tmp / f'case{len(cases)}'
            shutil.copytree(TABLES, d)
            rows = list(csv.DictReader(io.StringIO((d / 'coverage.csv').read_text())))
            for rid, field, old, new in edits:
                r = next(x for x in rows if x['id'] == rid)
                assert r[field] == old, (rid, field, r[field])
                r[field] = new
            with (d / 'coverage.csv').open('w', newline='') as fh:
                w = csv.DictWriter(fh, list(rows[0]), lineterminator='\n')
                w.writeheader()
                w.writerows(rows)
            probs = check(d, ref)
            assert bool(probs) == bool(must), (name, probs)
            for m in must:
                assert any(m in x for x in probs), (name, m, probs)
            cases.append(dict(case=name, rejected=bool(probs), problems=probs))

        d97 = exp['d9748eb30378b8ebb61a912262b3252acc641022257e3841afd38cf01fd62380']['id']
        pooled = next(e for e in exp.values() if e['timing'].endswith('pooled'))
        ctrl('positive: unchanged copy', [], [])
        ctrl('02401 sum 4.902 changed to 14.902', [('02401', 'timing_clock_plus_checker', '4.902', '14.902')],
             ["02401 timing_clock_plus_checker: table '14.902', records '4.902'"])
        ctrl('false clock type: 02401 (R19-02, serial driver) labelled pooled',
             [('02401', 'timing', 'within 10 s, serial', 'within 10 s, pooled')],
             ["02401 timing: table 'within 10 s, pooled', records 'within 10 s, serial'"])
        ctrl(f"false clock type: {pooled['id']} (K20-22 y2018, ThreadPoolExecutor(3)) labelled serial",
             [(pooled['id'], 'timing', 'within 10 s, pooled', 'within 10 s, serial')],
             [f"{pooled['id']} timing: table 'within 10 s, serial'"])
        ctrl(f'default timeout value: {d97} (only r1901 timeouts) given the placeholder 10.0 as its sum',
             [(d97, 'timing_clock_plus_checker', '', '10.0')],
             [f"{d97} timing_clock_plus_checker: table '10.0', records ''"])
        ctrl(f'default timeout value: {d97} given its first r1901 timeout as the selected call, 10.0, within 10 s',
             [(d97, 'timing_call', '', 'k20-22-replay-cpu/run.json $.r1901.rows[0]'),
              (d97, 'timing_clock_plus_checker', '', '10.0'), (d97, 'timing', 'none within 10 s',
                                                                'within 10 s, pooled'),
              (d97, 'timing_logs', '', 'k20-22-replay-cpu/run.json')],
             [f'{d97} timing_call', f'{d97} timing:', f'{d97} timing_logs'])
        over = next(e for e in exp.values() if e['timing_category'] == 'completed over budget')
        ctrl(f"exclusion {over['id']} (completed over budget) given a sum", [
            (over['id'], 'timing_clock_plus_checker', '', '9.999')], [f"{over['id']} timing_clock_plus_checker"])
        ctrl(f"exclusion {over['id']}: 'over 10 s' replaced by 'did not finish' in timing_missing",
             [(over['id'], 'timing_missing', next(r['timing_missing'] for r in csv.DictReader(io.StringIO(
                 (TABLES / 'coverage.csv').read_text())) if r['id'] == over['id']), 'did not finish')],
             [f"{over['id']} timing_missing"])
        ctrl('02401 selected call blanked', [('02401', 'timing_call', 'r19-02-low-load/runs.jsonl line 1 $', '')],
             ["02401 timing_call: table ''"])
    finally:
        shutil.rmtree(tmp)
    assert {p.name: sha256(p.read_bytes()).hexdigest() for p in sorted(TABLES.iterdir())} == real

    OUT.mkdir(parents=True, exist_ok=True)
    fields = ['id', 'verdict', 'timing_category', 'timing', 'timing_call', 'clock_field', 'clock', 'checker',
              'timing_clock_plus_checker', 'timing_logs', 'timing_missing', 'f25_08_reading', 'rows']
    with (OUT / 'originals.csv').open('w', newline='') as fh:
        w = csv.DictWriter(fh, ['source'] + fields, lineterminator='\n')
        w.writeheader()
        for h, e in sorted(exp.items(), key=lambda x: x[1]['id']):
            w.writerow(dict(source=h, **{k: (json.dumps(e[k], sort_keys=True) if k == 'rows' else e[k])
                                         for k in fields}))
    (OUT / 'drivers.json').write_text(json.dumps(dict(
        task='J26-02', modules=MODULES, inputs=PINS,
        tables=TABLE_PINS, drivers=ref['drivers'],
        summary=dict(timing=dict(clocks), categories={f'{k} {v}': n for (k, v), n in sorted(cats.items())},
                     closest_below_10=[f'{i} {s}' for s, i in sums[-3:]], smallest=[f'{i} {s}' for s, i in sums[:1]],
                     exclusions_blank=sum(1 for e in exp.values() if not e['timing_call']))),
        indent=1, sort_keys=True) + '\n')
    (OUT / 'controls.json').write_text(json.dumps(dict(task='J26-02', tables_digests=real, tables_unchanged=True,
                                                       cases=cases), indent=1, sort_keys=True) + '\n')
    print(dict(clocks), {f'{k} {v}': n for (k, v), n in sorted(cats.items())})
    print('closest below 10:', sums[-3:])
    for log, dr in ref['drivers'].items():
        print(log, dr['commit'], {k: (v['clock'], v['executor_lines']) for k, v in dr['sections'].items()})
    for c in cases:
        print(' ', 'REJECT' if c['rejected'] else 'pass  ', c['case'], '|', (c['problems'] or [''])[0][:90])


if __name__ == '__main__':
    main()
