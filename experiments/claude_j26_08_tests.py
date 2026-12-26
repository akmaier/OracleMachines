"""J26-08: test the integrated command (experiments.claude_j26_07_check_tables) independently.
  replays     the I26-08 controls (its edit functions imported unchanged from experiments.claude_i26_08_controls,
              sha256 pinned) and the ten noon review cases (the edit of cnf-opus-dec26-noon-review/controls.py
              re-implemented line for line here, that script pinned and left unchanged: one data edit per copy, the
              copy's tables.json file digest refreshed), each run as a subprocess on a temporary copy; the earlier
              verdicts (I26-08 controls.json, the review's controls.json) are set beside the new ones
  locations   the canonical I26-07 directory (default invocation) and copies under a path with spaces, with both
              --tables DIR and --tables=DIR; a copy moved (renamed) after its first run
  checkout    the files the command opens and the Git revisions it reads are traced with an audit hook; a shared
              sparse clone at HEAD holding exactly those files runs the command, is moved, and runs it again; then
              with an empty GIT_DIR (missing history)
  unchanged   before and after every run every file of the copy and of the real I26-07 directory is hashed, and the
              clone's `git status --porcelain --untracked-files=all` is empty; no run may print a traceback
Nothing is solved or timed.
Outputs: experiments/results/j26-08-tests/{tests.json, reads.json}
Run from the repository root: python3 -B -m experiments.claude_j26_08_tests
Written by Opus (Claude Opus 5.5) for todo.md task J26-08.
"""
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

R = Path('experiments/results')
SRC = R / 'i26-07-corrected-tables'
OUT = R / 'j26-08-tests'
CMD = 'experiments.claude_j26_07_check_tables'
PINS = {'experiments/claude_j26_07_check_tables.py': '23970de7274502560da4a0b7d23d5f0de392ab4c0cbccaae3c942ae39fba4d80',
        'experiments/claude_i26_08_controls.py': 'd83394609f217d86f04e57b05d6215c384edda2bf10d321a56427e0f43489252',
        'experiments/results/cnf-opus-dec26-noon-review/controls.py':
        '896d213094587c916b8467e57b2ab318e62573e009ff2ed4ae621ae9595bcd28',
        'experiments/results/cnf-opus-dec26-noon-review/controls.json':
        '17350403c95e41b90cb3061b97286583ec15f84bb3fc1644dea8fcf4923d6f40',
        'experiments/results/i26-08-check-tables/controls.json':
        '46441c9e28467d846ff9bc15e22d7f65b15b53ac26dc2430613c256dcaee5fd5'}
VERDICT = {0: 'OK', 1: 'FAILED', 2: 'INCOMPLETE', 3: 'usage error'}
TRACE = r'''
import json, os, runpy, sys
root = os.getcwd()
sys.path.insert(0, root)
opened, commands = set(), []
def hook(event, args):
    if event == 'open' and isinstance(args[0], str):
        p = os.path.abspath(args[0])
        if (p.startswith(root + os.sep) and os.sep + '.git' + os.sep not in p and '__pycache__' not in p
                and os.path.isfile(p)):
            opened.add(os.path.relpath(p, root))
    elif event == 'subprocess.Popen':
        commands.append([str(a) for a in args[1]])
sys.addaudithook(hook)
sys.argv = ['check_tables']
try:
    runpy.run_module('experiments.claude_j26_07_check_tables', run_name='__main__')
    code = 0
except SystemExit as e:
    code = e.code
with open(os.environ['J26_08_TRACE'], 'w') as f:
    json.dump(dict(exit=code, opened=sorted(opened), commands=commands), f)
'''


def digests(d):
    return {str(p.relative_to(d)): sha256(p.read_bytes()).hexdigest() for p in sorted(Path(d).rglob('*'))
            if p.is_file() and '.git' not in p.relative_to(d).parts}


def git(*args, cwd=None):
    return subprocess.run(['git', *args], cwd=cwd, capture_output=True, text=True, check=True).stdout


def noon_edit(directory, filename, field, value):
    """The noon review's edit (cnf-opus-dec26-noon-review/controls.py), line for line."""
    path = directory / filename
    summary = directory / "tables.json"
    data = json.loads(summary.read_bytes())
    if filename == "tables.json":
        assert data["census"][field] != value
        data["census"][field] = value
    else:
        with path.open(newline="") as f:
            names, *rows = csv.reader(f)
        row = next(r for r in rows if r[0] == "02401") if filename == "coverage.csv" else rows[0]
        if field == "duplicate":
            rows.append(row)
        else:
            assert row[names.index(field)] != value
            row[names.index(field)] = value
        with path.open("w", newline="") as f:
            csv.writer(f).writerows([names, *rows])
        data["files"][filename] = sha256(path.read_bytes()).hexdigest()
    summary.write_text(json.dumps(data, sort_keys=True, indent=1) + "\n")


NOON = [
    ("unchanged", None, None, None),
    ("false qualification", "coverage.csv", "comparison_qualifies", "True"),
    ("false receipt", "coverage.csv", "check_receipt", "R19-02 02401_p1_v7k23"),
    ("wrong partner", "coverage.csv", "comparison_observation",
     "r19-02-low-load/runs.jsonl line 3 $ v7k25 timeout (printed 10.0 is a placeholder, no time)"),
    ("wrong sum", "coverage.csv", "timing_clock_plus_checker", "14.902"),
    ("wrong source ID", "coverage.csv", "id", "02807"),
    ("duplicate position", "positions.csv", "duplicate", None),
    ("duplicate outside", "outside_312.csv", "duplicate", None),
    ("duplicate unresolved", "unresolved.csv", "duplicate", None),
    ("swapped population count", "tables.json", "fit_on_checked", 342),
]


def main():
    for p, h in PINS.items():
        assert sha256(Path(p).read_bytes()).hexdigest() == h, p
    from experiments import claude_i26_08_controls as c8
    real = digests(SRC)
    head = git('rev-parse', 'HEAD').strip()
    noon_before = {k: v['exit'] for k, v in json.loads(Path(
        'experiments/results/cnf-opus-dec26-noon-review/controls.json').read_text())['controls'].items()}
    i8_before = {c['case']: c['rc'] for c in json.loads(Path(
        'experiments/results/i26-08-check-tables/controls.json').read_text())['cases']}
    tmp = Path(tempfile.mkdtemp(prefix='j26-08-')).resolve()
    spaced = tmp / 'copies with spaces'
    spaced.mkdir()
    results = []
    try:
        def run(group, name, args, expect, d=None, cwd=None, env=None, before=None):
            cwd = Path(cwd) if cwd else Path.cwd()
            argv = [a.replace('{d}', str(d)) for a in args]
            mine = digests(d) if d else None
            src_dir = cwd / SRC
            src_before = digests(src_dir)
            p = subprocess.run([sys.executable, '-B', '-m', CMD, *argv], capture_output=True, text=True, cwd=cwd,
                               env=dict(os.environ, **(env or {})))
            out = [x.replace(str(tmp), '<tmp>') for x in p.stdout.splitlines()]
            err = [x.replace(str(tmp), '<tmp>') for x in p.stderr.splitlines()]
            assert 'Traceback' not in p.stdout + p.stderr, (name, p.stderr[-600:])
            assert p.returncode == expect, (name, p.returncode, out[-12:], err)
            if d:
                assert digests(d) == mine, f'{name}: the command changed its input copy'
            assert digests(src_dir) == src_before == real, f'{name}: the tables at {src_dir} changed'
            if cwd != Path.cwd():
                assert git('status', '--porcelain', '--untracked-files=all', cwd=cwd) == '', name
            failing = sorted(x.split(':')[0] for x in out if ': ' in x and x.split(':')[0] in (
                'identity', 'summary', 'answers', 'timing', 'pairs', 'exclusions', 'per-original', 'change log')
                and not x.endswith(': OK') and 'NOT CHECKED' not in x)
            results.append(dict(group=group, case=name, args=[a.replace(str(tmp), '<tmp>') for a in argv],
                                cwd='<repository>' if cwd == Path.cwd() else str(cwd).replace(str(tmp), '<tmp>'),
                                env=sorted(env or {}), exit=p.returncode, verdict=VERDICT[p.returncode],
                                earlier=before, failing_stages=failing, stdout=out, stderr=err))
            return out

        def copy(name):
            d = spaced / name
            shutil.copytree(SRC, d)
            return d

        # locations: canonical, copies under a path with spaces, both argument forms, a moved copy
        base = run('locations', 'canonical directory, default invocation', [], 0)
        d = copy('canonical copy')
        assert run('locations', 'copy under a path with spaces, --tables DIR', ['--tables', '{d}'], 0, d)[1:] == \
            base[1:]
        run('locations', 'the same copy, --tables=DIR', ['--tables={d}'], 0, d)
        moved = spaced / 'moved copy'
        d.rename(moved)
        run('locations', 'the copy after a move, --tables DIR', ['--tables', '{d}'], 0, moved)
        run('locations', 'the moved copy, --tables=DIR', ['--tables={d}'], 0, moved)

        # I26-08 controls replayed
        for case, edit, before in (
                ('purported complete 399-row census', c8.census_399, i8_before['purported complete 399-row census']),
                ('252/246 label swap', c8.swap, i8_before['252/246 label swap']),
                ('omitted timeout-only source: the two all-timeout AS9 inputs', c8.drop_timeout_only_as9,
                 i8_before['omitted timeout-only source: the two all-timeout AS9 inputs']),
                ('omitted timeout-only source: d9748eb3 without its r1901 rows', c8.drop_r1901,
                 i8_before['omitted timeout-only source: d9748eb3 without its r1901 rows']),
                ('unsupported comparison claim: 02401 marked qualifying', c8.qualifies,
                 i8_before['unsupported comparison claim: 02401 marked qualifying']),
                ('unsupported comparison claim: a timeout placeholder shown as a time', c8.placeholder_time,
                 i8_before['unsupported comparison claim: a timeout placeholder shown as a time'])):
            d = copy(f'i26-08 {len(results)}')
            edit(d)
            run('I26-08 controls', case, ['--tables', '{d}'], 1, d, before=before)
        d = copy('i26-08 positive')
        run('I26-08 controls', 'positive: unchanged copy', ['--tables', '{d}'], 0, d,
            before=i8_before['positive: unchanged copy'])

        # the ten noon cases
        for name, filename, field, value in NOON:
            d = copy(f'noon {name}')
            if filename:
                noon_edit(d, filename, field, value)
            run('noon review cases', name, ['--tables', '{d}'], 0 if name == 'unchanged' else 1, d,
                before=noon_before[name])

        # usage
        run('usage', 'unknown option', ['--table', str(SRC)], 3, before=i8_before['usage: unknown option'])
        run('usage', 'repeated option', ['--tables', str(SRC), '--tables', str(SRC)], 3,
            before=i8_before['usage: repeated option'])
        run('usage', 'empty value', ['--tables='], 3)
        run('usage', 'directory without the table files', ['--tables', str(spaced)], 3,
            before=i8_before['usage: directory without the table files'])
        run('usage', 'a directory holding only the five I26-08 files (no changes.csv)', ['--tables', '{d}'], 3,
            (lambda x: (x / 'changes.csv').unlink() or x)(copy('five files')))

        # missing history in this checkout
        empty = tmp / 'empty-git-dir'
        empty.mkdir()
        run('missing history', 'no Git history (GIT_DIR empty), default invocation', [], 2, env={'GIT_DIR': str(empty)},
            before=i8_before['unavailable: no Git history (GIT_DIR empty)'])

        # checkout: trace the reads, then a sparse clone with exactly those files, moved
        trace = tmp / 'trace.json'
        w = tmp / 'trace_wrapper.py'
        w.write_text(TRACE)
        subprocess.run([sys.executable, '-B', str(w)], check=True, capture_output=True,
                       env=dict(os.environ, J26_08_TRACE=str(trace)))
        tr = json.loads(trace.read_text())
        assert tr['exit'] == 0
        files = sorted(set(git('ls-files', '--', *tr['opened']).splitlines()))
        assert files == tr['opened'], sorted(set(tr['opened']) - set(files))
        revisions = sorted({a for c in tr['commands'] for a in c[1:] if ':' in a and not a.startswith('-')})
        clone = tmp / 'clone one'
        git('clone', '-q', '--shared', '--no-checkout', str(Path.cwd()), str(clone))
        git('sparse-checkout', 'set', '--no-cone', *['/' + f for f in files], cwd=clone)
        git('checkout', '-q', '--detach', head, cwd=clone)
        present = sorted(str(p.relative_to(clone)) for p in clone.rglob('*') if p.is_file()
                         and '.git' not in p.relative_to(clone).parts)
        assert present == sorted(files), sorted(set(present) ^ set(files))
        out1 = run('checkout', 'sparse clone at HEAD with exactly the traced files', [], 0, cwd=clone)
        clone2 = tmp / 'clone moved'
        clone.rename(clone2)
        out2 = run('checkout', 'the same clone after a move', [], 0, cwd=clone2)
        assert out1 == out2 == base, 'output depends on the checkout location'
        d = copy('for the clone')
        run('checkout', 'the moved clone checking a copy, --tables=DIR', ['--tables={d}'], 0, d, cwd=clone2)
        run('checkout', 'the moved clone without history (GIT_DIR empty)', [], 2, cwd=clone2,
            env={'GIT_DIR': str(empty)})
    finally:
        shutil.rmtree(tmp)
    assert digests(SRC) == real

    split = {}
    for r in results:
        split.setdefault(r['group'], {}).setdefault(r['verdict'], 0)
        split[r['group']][r['verdict']] += 1
    false_acceptances = [r['case'] for r in results if r['group'] == 'noon review cases' and r['earlier'] == 0
                         and r['case'] != 'unchanged']
    assert len(false_acceptances) == 7 and all(
        r['exit'] == 1 for r in results if r['case'] in false_acceptances and r['group'] == 'noon review cases')
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'reads.json').write_text(json.dumps(dict(
        task='J26-08', head_when_traced='HEAD at the run (recorded in tests.json)', files=files,
        git_commands=sorted({' '.join(c[:2]) for c in tr['commands']}), revisions=revisions,
        counts=dict(files=len(files), revisions=len(revisions))), indent=1, sort_keys=True) + '\n')
    (OUT / 'tests.json').write_text(json.dumps(dict(
        task='J26-08', command=CMD, pins=PINS, head=head, tables_digests=real, tables_unchanged=True,
        verdict_split=split, noon_false_acceptances_now_rejected=false_acceptances, runs=results),
        indent=1, sort_keys=True) + '\n')
    for r in results:
        print(r['exit'], f"[{r['group']}]", r['case'], '| earlier', r['earlier'], '|', r['failing_stages'])
    print(json.dumps(split), len(files), 'files', len(revisions), 'revisions')


if __name__ == '__main__':
    main()
