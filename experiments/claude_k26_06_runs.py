"""K26-06 runs: the reader (experiments.claude_k26_06_reader) on I26-07, the complete companion and copies.
Each run is a subprocess; every file of the copy and of the real I26-07 directory is hashed before and after, and no
run may print a traceback. Copies are temporary; after an edit to a table file its digest in the copy's tables.json
is refreshed, so a stale digest cannot be what rejects it (except where the case is the digest itself).
Outputs: experiments/results/k26-06-reader/runs.json
Run from the repository root: python3 -B -m experiments.claude_k26_06_runs
Written by Opus (Claude Opus 5.5) for todo.md task K26-06.
"""
from collections import Counter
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
K1 = R / 'k26-01-complete-changes'
OUT = R / 'k26-06-reader'
CMD = 'experiments.claude_k26_06_reader'
STAGES = ('file list', 'identity', 'summary', 'answers', 'timing', 'pairs', 'exclusions', 'per-original',
          'change log', 'eligibility')


def digests(d):
    return {p.name: sha256(p.read_bytes()).hexdigest() for p in sorted(Path(d).iterdir()) if p.is_file()}


def rows(d, f):
    return list(csv.reader(io.StringIO((d / f).read_text())))


def write(d, f, data, summary=False):
    with (d / f).open('w', newline='') as fh:
        csv.writer(fh, lineterminator='\n').writerows(data)
    t = json.loads((d / 'tables.json').read_text())
    t['files'][f] = sha256((d / f).read_bytes()).hexdigest()
    if summary:
        h, *rs = data
        i = {c: h.index(c) for c in h}
        t['changes'] = dict(total=len(rs), by_source=dict(Counter(r[i['source']] for r in rs)),
                            by_field=dict(Counter(f"{r[i['table']]} {r[i['field']]}" for r in rs)))
    (d / 'tables.json').write_text(json.dumps(t, indent=1, sort_keys=True) + '\n')


def edit_json(d, fn):
    t = json.loads((d / 'tables.json').read_text())
    fn(t)
    (d / 'tables.json').write_text(json.dumps(t, indent=1, sort_keys=True) + '\n')


def companion(d):
    for f in ('changes.csv', 'tables.json'):
        shutil.copyfile(K1 / f, d / f)


def main():
    real = digests(SRC)
    tmp = Path(tempfile.mkdtemp(prefix='k26-06-')).resolve()
    runs = []
    try:
        def run(name, expect, base=None, edits=(), args=None, env=None):
            d = None
            if base is not None:
                d = tmp / f'case{len(runs)}'
                shutil.copytree(SRC, d)
                if base == 'companion':
                    companion(d)
                for e in edits:
                    e(d)
            argv = args if args is not None else (['--tables', str(d)] if d else [])
            before = digests(d) if d else None
            p = subprocess.run([sys.executable, '-B', '-m', CMD, *argv], capture_output=True, text=True,
                               env=dict(os.environ, **(env or {})))
            out = [x.replace(str(tmp), '<tmp>') for x in p.stdout.splitlines()]
            assert 'Traceback' not in p.stdout + p.stderr, (name, p.stderr[-800:])
            assert p.returncode == expect, (name, p.returncode, out[-16:], p.stderr[-400:])
            if d:
                assert digests(d) == before, f'{name}: the reader changed its input'
            assert digests(SRC) == real, f'{name}: the I26-07 tables changed'
            stages = {x.split(':')[0]: x.split(': ', 1)[1] for x in out if x.split(':')[0] in STAGES}
            runs.append(dict(case=name, exit=p.returncode, verdict=out[-1] if out else '',
                             failing=sorted(k for k, v in stages.items()
                                            if not v.startswith(('OK', 'NOT CHECKED', 'LEGACY'))),
                             stages=stages, stdout=out, stderr=[x.replace(str(tmp), '<tmp>')
                                                                for x in p.stderr.splitlines()]))

        cov = 'coverage.csv'
        run('I26-07, default invocation (legacy 17-entry log)', 4)
        run('I26-07 copy, --tables DIR', 4, base='i26-07')
        run('complete companion (I26-07 data CSVs + K26-01 changes.csv and tables.json)', 0, base='companion')

        def drop_k26(d):
            h, *rs = rows(d, 'changes.csv')
            write(d, 'changes.csv', [h] + [r for r in rs if r[2] != 'log_originals.pairs'], summary=True)
        run('companion with one of the six added entries dropped (22 entries)', 1, base='companion',
            edits=[drop_k26])

        def drop_first(d):
            h, *rs = rows(d, 'changes.csv')
            write(d, 'changes.csv', [h] + rs[1:], summary=True)
        run('I26-07 with one of its 17 entries dropped (16 entries)', 1, base='i26-07', edits=[drop_first])

        def reverse_log(d):
            h, *rs = rows(d, 'changes.csv')
            write(d, 'changes.csv', [h] + rs[::-1])
        run('companion with its 23 entries in reverse order', 0, base='companion', edits=[reverse_log])
        run('I26-07 log with its 17 entries in reverse order (not the reviewed bytes)', 1, base='i26-07',
            edits=[reverse_log])

        def sum14(d):
            h, *rs = rows(d, cov)
            r = next(r for r in rs if r[0] == '02401')
            i = h.index('timing_clock_plus_checker')
            assert r[i] == '4.902'
            r[i] = '14.902'
            write(d, cov, [h, *rs])
        run('legacy log plus a wrong selected sum (14.902): FAILED, not LEGACY', 1, base='i26-07', edits=[sum14])
        run('companion plus a wrong selected sum (14.902)', 1, base='companion', edits=[sum14])

        # the five afternoon edits that J26-07 accepted, on the I26-07 directory
        run('afternoon: remove input digest', 1, base='i26-07',
            edits=[lambda d: edit_json(d, lambda t: t['inputs'].pop('h26-04-union-by-log/union.json'))])
        run('afternoon: remove output digest', 1, base='i26-07',
            edits=[lambda d: edit_json(d, lambda t: t['files'].pop('changes.csv'))])
        run('afternoon: change task label', 1, base='i26-07',
            edits=[lambda d: edit_json(d, lambda t: t.update(task='H26-08'))])

        def shift(t):
            b = t['changes']['by_field']
            b['h26-08-coverage-table/coverage.csv comparison_observation'] -= 1
            b['h26-08-coverage-table/coverage.csv timing_missing'] += 1
        run('afternoon: shift one count between fields', 1, base='i26-07', edits=[lambda d: edit_json(d, shift)])

        def swap(d):
            h, *rs = rows(d, 'changes.csv')
            rs[0][-1], rs[-1][-1] = rs[-1][-1], rs[0][-1]
            write(d, 'changes.csv', [h, *rs])
        run('afternoon: swap two source explanations', 1, base='i26-07', edits=[swap])

        def flag(d):
            h, *rs = rows(d, cov)
            next(r for r in rs if r[0] == '02401')[h.index('comparison_qualifies')] = 'True'
            write(d, cov, [h, *rs])
        run('companion with 02401 comparison_qualifies True', 1, base='companion', edits=[flag])
        run('companion with a surplus file in the directory', 1, base='companion',
            edits=[lambda d: (d / 'notes.txt').write_text('x\n')])

        empty = tmp / 'empty-git-dir'
        empty.mkdir()
        run('no Git history (GIT_DIR empty)', 2, env={'GIT_DIR': str(empty)})
        run('unknown option', 3, args=['--table', str(SRC)])
        run('repeated option', 3, args=['--tables', str(SRC), '--tables', str(SRC)])
        run('empty value', 3, args=['--tables='])
        run('no such directory', 3, args=['--tables', str(tmp / 'none')])
    finally:
        shutil.rmtree(tmp)
    assert digests(SRC) == real
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'runs.json').write_text(json.dumps(dict(
        task='K26-06', command='python3 -B -m experiments.claude_k26_06_reader [--tables DIR]',
        command_sha256=sha256(Path('experiments/claude_k26_06_reader.py').read_bytes()).hexdigest(),
        i26_07_digests=real, i26_07_unchanged=True, runs=runs), indent=1, sort_keys=True) + '\n')
    for r in runs:
        print(r['exit'], r['case'], '|', r['failing'])


if __name__ == '__main__':
    main()
