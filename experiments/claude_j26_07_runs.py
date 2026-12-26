"""J26-07 runs: the integrated command (experiments.claude_j26_07_check_tables) on the I26-07 tables and on copies.
Each copy has one edit aimed at one stage; that stage must fail (others that legitimately see the same edit, such as
the change log for any changed coverage value, may fail too, and all failing stages are recorded). After an edit to a table file, its digest in the copy's tables.json is
refreshed, so a stale digest cannot be what rejects it. Every run is a subprocess; every file of the copy and of the
real I26-07 directory is hashed before and after, and no run may print a traceback.
Outputs: experiments/results/j26-07-check-tables/runs.json
Run from the repository root: python3 -B -m experiments.claude_j26_07_runs
Written by Opus (Claude Opus 5.5) for todo.md task J26-07.
"""
import csv
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

R = Path('experiments/results')
SRC = R / 'i26-07-corrected-tables'
OUT = R / 'j26-07-check-tables'
CMD = 'experiments.claude_j26_07_check_tables'


def digests(d):
    return {p.name: sha256(p.read_bytes()).hexdigest() for p in sorted(Path(d).iterdir()) if p.is_file()}


def set_cell(d, f, key_col, key, col, old, new):
    p = d / f
    header, *rows = list(csv.reader(io.StringIO(p.read_text())))
    r = next(r for r in rows if r[header.index(key_col)] == key)
    assert old in r[header.index(col)], (f, key, col, r[header.index(col)])
    r[header.index(col)] = r[header.index(col)].replace(old, new, 1) if old else new
    write(d, f, header, rows)


def write(d, f, header, rows):
    with (d / f).open('w', newline='') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)
    refresh(d, f)


def refresh(d, f):
    t = json.loads((d / 'tables.json').read_text())
    if f in t['files']:
        t['files'][f] = sha256((d / f).read_bytes()).hexdigest()
        (d / 'tables.json').write_text(json.dumps(t, indent=1, sort_keys=True) + '\n')


def edit_json(d, fn):
    t = json.loads((d / 'tables.json').read_text())
    fn(t)
    (d / 'tables.json').write_text(json.dumps(t, indent=1, sort_keys=True) + '\n')


def main():
    real = digests(SRC)
    tmp = Path(tempfile.mkdtemp(prefix='j26-07-')).resolve()
    runs = []
    try:
        def run(name, args, expect, edit=None, failing=(), env=None):
            d = None
            if edit is not None:
                d = tmp / f'case{len(runs)}'
                shutil.copytree(SRC, d)
                edit(d)
            argv = [a.replace('{d}', str(d)) for a in args]
            before = digests(d) if d else None
            p = subprocess.run([sys.executable, '-B', '-m', CMD, *argv], capture_output=True, text=True,
                               env=dict(os.environ, **(env or {})))
            out = [x.replace(str(tmp), '<tmp>') for x in p.stdout.splitlines()]
            err = [x.replace(str(tmp), '<tmp>') for x in p.stderr.splitlines()]
            assert 'Traceback' not in p.stdout + p.stderr, (name, p.stderr[-800:])
            assert p.returncode == expect, (name, p.returncode, out[-14:], err)
            if d:
                assert digests(d) == before, f'{name}: the command changed its input copy'
            assert digests(SRC) == real, f'{name}: the I26-07 tables changed'
            stages = {x.split(':')[0]: x.split(': ', 1)[1] for x in out
                      if x.split(':')[0] in ('identity', 'summary', 'answers', 'timing', 'pairs', 'exclusions',
                                             'per-original', 'change log')}
            bad = sorted(k for k, v in stages.items() if v != 'OK' and not v.startswith('NOT CHECKED'))
            assert set(failing) <= set(bad) and bool(bad) == (expect == 1), (name, bad, out[-20:])
            runs.append(dict(case=name, args=[a.replace(str(tmp), '<tmp>') for a in argv], env=sorted(env or {}),
                             exit=p.returncode, failing_stages=bad,
                             not_checked=sorted(k for k, v in stages.items() if v.startswith('NOT CHECKED')),
                             stdout=out, stderr=err))

        cov = 'coverage.csv'
        run('original: default invocation', [], 0)
        run('copy: --tables DIR', ['--tables', '{d}'], 0, edit=lambda d: None)
        run('copy: --tables=DIR', ['--tables={d}'], 0, edit=lambda d: None)
        def repeat_first(d):
            header, *rows = list(csv.reader(io.StringIO((d / cov).read_text())))
            write(d, cov, header, rows + [rows[0]])

        run('identity: first coverage.csv row repeated (later stages not checked)', ['--tables', '{d}'], 1,
            edit=repeat_first, failing=['identity'])
        run('identity: a column no stage derives changed (unresolved.csv checked_answer)', ['--tables', '{d}'], 1,
            edit=lambda d: set_cell(d, 'unresolved.csv', 'id', '02186', 'checked_answer', 'none', 'SAT'),
            failing=['identity'])
        run('summary: fit_on_checked 342 (later stages not checked)', ['--tables', '{d}'], 1,
            edit=lambda d: edit_json(d, lambda t: t['census'].update(fit_on_checked=342)), failing=['summary'])
        run('answers: 02401 answer_evidence changed', ['--tables', '{d}'], 1,
            edit=lambda d: set_cell(d, cov, 'id', '02401', 'answer_evidence', '', 'model checked'),
            failing=['answers'])
        run('timing: 02401 sum 4.902 -> 14.902', ['--tables', '{d}'], 1,
            edit=lambda d: set_cell(d, cov, 'id', '02401', 'timing_clock_plus_checker', '4.902', '14.902'),
            failing=['timing', 'pairs'])
        run('pairs: 02401 partner line 2 -> line 3', ['--tables', '{d}'], 1,
            edit=lambda d: set_cell(d, cov, 'id', '02401', 'comparison_observation', 'line 2 $', 'line 3 $'),
            failing=['pairs', 'exclusions', 'change log'])
        run('exclusions: d9748eb3 timeouts erased (reason no timing row)', ['--tables', '{d}'], 1,
            edit=lambda d: set_cell(d, cov, 'id', 'd9748eb30378b8eb', 'timing_missing', 'did not finish',
                                    'no timing row'),
            failing=['timing', 'exclusions', 'change log'])
        run('per-original: 02583 positions_verified 4 -> 2 in both tables', ['--tables', '{d}'], 1,
            edit=lambda d: (set_cell(d, cov, 'id', '02583', 'positions_verified', '4', '2'),
                            set_cell(d, 'positions.csv', 'id', '02583', 'positions_verified', '4', '2')),
            failing=['per-original'])
        run('change log: a stale input digest in tables.json', ['--tables', '{d}'], 1,
            edit=lambda d: edit_json(d, lambda t: t['inputs'].update(
                {'h26-08-coverage-table/coverage.csv': '0' * 64})), failing=['change log'])
        run('malformed value: 02401 explicit_pairs "eight" (reported, no traceback)', ['--tables', '{d}'], 1,
            edit=lambda d: set_cell(d, cov, 'id', '02401', 'explicit_pairs', '8', 'eight'),
            failing=['pairs', 'per-original'])
        run('unreadable tables.json (truncated)', ['--tables', '{d}'], 1,
            edit=lambda d: (d / 'tables.json').write_text((d / 'tables.json').read_text()[:200]),
            failing=['summary'])
        empty = tmp / 'empty-git-dir'
        empty.mkdir()
        run('missing dependency: no Git history (GIT_DIR empty)', [], 2, env={'GIT_DIR': str(empty)})
        run('bad argument: unknown option', ['--table', str(SRC)], 3)
        run('bad argument: repeated option', ['--tables', str(SRC), '--tables', str(SRC)], 3)
        run('bad argument: empty value', ['--tables='], 3)
        run('bad argument: directory without the six files', ['--tables', str(tmp)], 3)
    finally:
        shutil.rmtree(tmp)
    assert digests(SRC) == real
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'runs.json').write_text(json.dumps(dict(
        task='J26-07', command='python3 -B -m experiments.claude_j26_07_check_tables [--tables DIR]',
        command_sha256=sha256(Path('experiments/claude_j26_07_check_tables.py').read_bytes()).hexdigest(),
        tables_digests=real, tables_unchanged=True, runs=runs), indent=1, sort_keys=True) + '\n')
    for r in runs:
        print(r['exit'], r['case'], '|', r['failing_stages'], '| not checked:', r['not_checked'])


if __name__ == '__main__':
    main()
