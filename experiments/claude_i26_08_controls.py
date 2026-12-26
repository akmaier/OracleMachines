"""I26-08 controls: the table checker (experiments.claude_i26_08_check_tables) on copies of the I26-07 tables.
Each case copies the five table files to a temporary directory, changes them, runs the checker as a subprocess with
--tables, and records the exit status and output. Every file of the copy and of the real I26-07 directory is hashed
before and after each run: the checker must not change them. Cases:
  positive              an unchanged copy (and the default invocation on the real tables)
  399-row census        a self-consistent table claiming H26's census: d9748eb3's nine r1901 rows removed (category
                        'missing'), the 12 AS9 inputs dropped from outside_312.csv, tables.json census total 399 and
                        failed 100
  252/246 label swap    positions_verified and positions_selected_files exchanged in coverage.csv and positions.csv
  omitted timeout-only  (a) the two AS9 inputs whose rows are all timeouts dropped from outside_312.csv;
  source                (b) d9748eb3 shown with no rows (its r1901 section omitted)
  unsupported           (a) comparison_qualifies true for 02401 (paired, same run, no exits);
  comparison claim      (b) a comparator timeout shown as 'timeout 10.0' again
  unavailable           no Git history (GIT_DIR set to an empty directory): exit 2, nothing checked
  usage                 unknown option, repeated option, a directory without the table files
Outputs: experiments/results/i26-08-check-tables/controls.json
Run from the repository root: python3 -B -m experiments.claude_i26_08_controls
Written by Opus (Claude Opus 5.5) for todo.md task I26-08.
"""
import csv
from hashlib import sha256
import io
import os
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

R = Path('experiments/results')
SRC = R / 'i26-07-corrected-tables'
OUT = R / 'i26-08-check-tables'
CHECKER = 'experiments.claude_i26_08_check_tables'
FILES = ('coverage.csv', 'positions.csv', 'outside_312.csv', 'unresolved.csv', 'tables.json')
D9748 = 'd9748eb30378b8eb'


def digests(d):
    return {p.name: sha256(p.read_bytes()).hexdigest() for p in sorted(Path(d).iterdir()) if p.is_file()}


def rows(d, f):
    return list(csv.DictReader(io.StringIO((d / f).read_text())))


def write(d, f, data, fields=None):
    with (d / f).open('w', newline='') as fh:
        w = csv.DictWriter(fh, fields or list(data[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(data)


def census_399(d):
    cov = rows(d, 'coverage.csv')
    for r in cov:
        if r['id'] == D9748:
            r.update(rows_all_sections='0', rows_unfinished='0', sections_with_rows='', timing_category='missing',
                     timing_missing='no timing row',
                     comparison_observation='missing: no row in the eight timing logs')
    write(d, 'coverage.csv', cov)
    out = rows(d, 'outside_312.csv')
    write(d, 'outside_312.csv', [], list(out[0]))
    t = json.loads((d / 'tables.json').read_text())
    t['census'].update(total=399, timeout=71)
    t['subtotals']['missing'] = dict(total=93, SAT=45, UNSAT=48)
    t['subtotals']['unfinished only'] = dict(total=0, SAT=0, UNSAT=0)
    (d / 'tables.json').write_text(json.dumps(t, indent=1, sort_keys=True) + '\n')


def swap(d):
    for f in ('coverage.csv', 'positions.csv'):
        rs = rows(d, f)
        for r in rs:
            r['positions_verified'], r['positions_selected_files'] = r['positions_selected_files'], r['positions_verified']
        write(d, f, rs)
    t = json.loads((d / 'tables.json').read_text())
    s = t['subtotals']
    s['positions_verified'], s['positions_selected_files'] = s['positions_selected_files'], s['positions_verified']
    (d / 'tables.json').write_text(json.dumps(t, indent=1, sort_keys=True) + '\n')


def drop_timeout_only_as9(d):
    out = rows(d, 'outside_312.csv')
    write(d, 'outside_312.csv', [r for r in out if r['fit'] != '0'])


def drop_r1901(d):
    cov = rows(d, 'coverage.csv')
    for r in cov:
        if r['id'] == D9748:
            r.update(rows_all_sections='0', rows_unfinished='0', sections_with_rows='')
    write(d, 'coverage.csv', cov)


def qualifies(d):
    cov = rows(d, 'coverage.csv')
    for r in cov:
        if r['id'] == '02401':
            r['comparison_qualifies'] = 'True'
    write(d, 'coverage.csv', cov)


def placeholder_time(d):
    cov = rows(d, 'coverage.csv')
    for r in cov:
        if r['id'] == '02807':
            r['comparison_observation'] = r['comparison_observation'].replace(
                'timeout (printed 10.0 is a placeholder, no time)', 'timeout 10.0')
    write(d, 'coverage.csv', cov)


def main():
    real = digests(SRC)
    tmp = Path(tempfile.mkdtemp(prefix='i26-08-')).resolve()
    cases = []
    try:
        def run(name, kind, args, expect, edit=None, must=(), env=None):
            d = None
            if edit is not None:
                d = tmp / name.replace(' ', '_').replace('/', '-')
                d.mkdir()
                for f in FILES:
                    shutil.copyfile(SRC / f, d / f)
                edit(d)
            argv = [a.replace('{d}', str(d)) for a in args]
            before = digests(d) if d else None
            p = subprocess.run([sys.executable, '-B', '-m', CHECKER, *argv], capture_output=True, text=True,
                               env=dict(os.environ, **(env or {})))
            out = [x.replace(str(tmp), '<tmp>') for x in p.stdout.splitlines()]
            err = [x.replace(str(tmp), '<tmp>') for x in p.stderr.splitlines()]
            assert p.returncode == expect, (name, p.returncode, out, err)
            assert 'Traceback' not in p.stderr, (name, p.stderr)
            if d:
                assert digests(d) == before, f'{name}: the checker changed its input copy'
            assert digests(SRC) == real, f'{name}: the I26-07 tables changed'
            for m in must:
                assert any(m in x for x in out + err), (name, m, out, err)
            cases.append(dict(case=name, kind=kind, args=[a.replace(str(tmp), '<tmp>') for a in argv], rc=p.returncode,
                              env=sorted(env or {}), stdout=out, stderr=err))

        run('positive: default invocation on the I26-07 tables', 'positive', [], 0, must=['OK'])
        run('positive: unchanged copy', 'positive', ['--tables', '{d}'], 0, edit=lambda d: None, must=['OK'])
        run('positive: unchanged copy, equals syntax', 'positive', ['--tables={d}'], 0, edit=lambda d: None)
        run('purported complete 399-row census', 'reject', ['--tables', '{d}'], 1, edit=census_399,
            must=['the tables account for 399 rows; the logs have 480', 'tables.json census.total 399',
                  f'{D9748} rows_all_sections', 'outside_312.csv omits'])
        run('252/246 label swap', 'reject', ['--tables', '{d}'], 1, edit=swap,
            must=['positions_verified', 'positions_selected_files', 'tables.json subtotals.positions_verified 246'])
        run('omitted timeout-only source: the two all-timeout AS9 inputs', 'reject', ['--tables', '{d}'], 1,
            edit=drop_timeout_only_as9, must=['outside_312.csv omits', '6 timeouts'])
        run('omitted timeout-only source: d9748eb3 without its r1901 rows', 'reject', ['--tables', '{d}'], 1,
            edit=drop_r1901, must=[f'{D9748} rows_all_sections', 'r1901.rows'])
        run('unsupported comparison claim: 02401 marked qualifying', 'reject', ['--tables', '{d}'], 1,
            edit=qualifies, must=['02401 comparison_qualifies'])
        run('unsupported comparison claim: a timeout placeholder shown as a time', 'reject', ['--tables', '{d}'], 1,
            edit=placeholder_time, must=['02807 comparison_observation shows a timeout placeholder'])
        empty = tmp / 'empty-git-dir'
        empty.mkdir()
        run('unavailable: no Git history (GIT_DIR empty)', 'unavailable', [], 2, env={'GIT_DIR': str(empty)},
            must=['reference: UNAVAILABLE', 'INCOMPLETE'])
        run('usage: unknown option', 'usage', ['--table', '{d}'], 3, edit=lambda d: None, must=['usage error'])
        run('usage: repeated option', 'usage', ['--tables', '{d}', '--tables', '{d}'], 3, edit=lambda d: None)
        run('usage: directory without the table files', 'usage', ['--tables', str(tmp)], 3, must=['lacks'])
    finally:
        shutil.rmtree(tmp)
    assert digests(SRC) == real
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'controls.json').write_text(json.dumps(dict(
        task='I26-08', command='python3 -B -m experiments.claude_i26_08_check_tables [--tables DIR]',
        checker_sha256=sha256(Path('experiments/claude_i26_08_check_tables.py').read_bytes()).hexdigest(),
        tables=str(SRC), tables_digests=real, tables_unchanged=True,
        exit_codes={'0': 'OK', '1': 'FAILED', '2': 'INCOMPLETE: reference unavailable', '3': 'usage error'},
        cases=cases), indent=1, sort_keys=True) + '\n')
    for c in cases:
        print(c['rc'], c['case'], '|', (c['stderr'] or c['stdout'])[-1][:60])


if __name__ == '__main__':
    main()
