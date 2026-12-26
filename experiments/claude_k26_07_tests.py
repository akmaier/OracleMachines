"""K26-07: independent tests of the K26-06 reader (python3 -B -m experiments.claude_k26_06_reader), as a subprocess.
Two table sets are tested separately: the original (the I26-07 directory, legacy 17-entry log, expected exit 4) and
the complete companion (the four I26-07 data CSVs with the K26-01 changes.csv and tables.json, expected exit 0).
  noon       the ten noon cases (cnf-opus-dec26-noon-review/controls.py; edit and case list imported unchanged from
             J26-08, which re-implements them line for line) on copies of both sets: the unchanged copy keeps its
             verdict and all nine errors must fail (exit 1)
  afternoon  the eight afternoon cases (cnf-opus-dec26-afternoon-review/controls.py; edit imported unchanged from
             K26-02's runs, which re-implements it line for line) on copies of the original; the five edits J26-07
             accepted must fail, and so must the other three. The five are also applied to the companion where they
             apply (task, input and output digests, a count shift, an explanation swap) and must fail there.
  forms      both directory argument forms, on copies of both sets under a path with spaces, before and after a move
  checkout   the files the reader opens and the Git revisions it reads are traced (audit hook); a shared sparse clone
             at HEAD holding exactly those files plus the two K26-01 companion files runs the reader on the original and on a companion built from the
             clone's own files, is moved, and runs both again with identical reports; the moved clone without
             history gives exit 2; its `git status --porcelain --untracked-files=all` stays empty
After every run: every file of the input copy, of the real I26-07 directory and of the K26-01 companion is hashed and
must be unchanged, and no output may contain a traceback.
Outputs: experiments/results/k26-07-tests/{tests.json, reads.json}
Run from the repository root: python3 -B -m experiments.claude_k26_07_tests
Written by Opus (Claude Opus 5.5) for todo.md task K26-07.
"""
from collections import Counter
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
K1 = R / 'k26-01-complete-changes'
OUT = R / 'k26-07-tests'
CMD = 'experiments.claude_k26_06_reader'
PINS = {'experiments/claude_k26_06_reader.py': 'acbabefa6b6bdb7acdbe2d9dc9d50f02d019c954ea618d596506ed47de079760',
        'experiments/claude_j26_08_tests.py': '35c7e215d08da2dca1ec30e5d3c8ef2447a4db606e2626ac29077c3b612e4a7c',
        'experiments/claude_k26_02_runs.py': 'd15b18fa56f44f7f02b3af123ee7a55430c825db6a398109f029760a1ff96c05',
        'experiments/results/cnf-opus-dec26-noon-review/controls.py':
        '896d213094587c916b8467e57b2ab318e62573e009ff2ed4ae621ae9595bcd28',
        'experiments/results/cnf-opus-dec26-afternoon-review/controls.py':
        'e86298c636c52a1638124edfaea698f9070aae1c243dac5198cb80e1d35e666d',
        'experiments/results/cnf-opus-dec26-afternoon-review/controls.json':
        '94dfcd16966098dd89d62d76cef1f79b37a6529bcbed295c05b6254e0e5a2de6'}
VERDICT = {0: 'OK', 4: 'LEGACY', 1: 'FAILED', 2: 'INCOMPLETE', 3: 'usage error'}
STAGES = ('file list', 'identity', 'summary', 'answers', 'timing', 'pairs', 'exclusions', 'per-original',
          'change log', 'eligibility')
AFTERNOON = ('complete all six omissions', 'stale output digest', 'replace one corrected value',
             'remove input digest', 'remove output digest', 'change task label', 'shift one count between fields',
             'swap two source explanations')
ACCEPTED_BY_J26_07 = ('remove input digest', 'remove output digest', 'change task label',
                      'shift one count between fields', 'swap two source explanations')


def digests(d):
    return {str(p.relative_to(d)): sha256(p.read_bytes()).hexdigest() for p in sorted(Path(d).rglob('*'))
            if p.is_file() and '.git' not in p.relative_to(d).parts}


def git(*args, cwd=None):
    return subprocess.run(['git', *args], cwd=cwd, capture_output=True, text=True, check=True).stdout


def main():
    for p, h in PINS.items():
        assert sha256(Path(p).read_bytes()).hexdigest() == h, p
    from experiments.claude_j26_08_tests import noon_edit, NOON, TRACE
    from experiments.claude_k26_02_runs import afternoon_edit
    review = json.loads(Path('experiments/results/cnf-opus-dec26-afternoon-review/controls.json').read_text())
    head = git('rev-parse', 'HEAD').strip()
    real, comp = digests(SRC), digests(K1)
    tmp = Path(tempfile.mkdtemp(prefix='k26-07-')).resolve()
    base = tmp / 'copies with spaces'
    base.mkdir()
    runs = []
    try:
        def make(kind, name):
            d = base / f'{len(runs):02d} {kind}' / 'tables'
            shutil.copytree(SRC, d)
            if kind == 'companion':
                for f in ('changes.csv', 'tables.json'):
                    shutil.copyfile(K1 / f, d / f)
            return d

        def run(group, name, args, expect, d=None, cwd=None, env=None, prior=None):
            argv = [a.replace('{d}', str(d)) for a in args]
            before = digests(d) if d else None
            p = subprocess.run([sys.executable, '-B', '-m', CMD, *argv], capture_output=True, text=True, cwd=cwd,
                               env=dict(os.environ, **(env or {})))
            out = [x.replace(str(tmp), '<tmp>') for x in p.stdout.splitlines()]
            assert 'Traceback' not in p.stdout + p.stderr, (name, p.stderr[-800:])
            assert p.returncode == expect, (name, p.returncode, out[-14:], p.stderr[-300:])
            if d:
                assert digests(d) == before, f'{name}: the reader changed its input copy'
            assert digests(SRC) == real and digests(K1) == comp, f'{name}: a reviewed input changed'
            stages = {x.split(':')[0]: x.split(': ', 1)[1] for x in out if x.split(':')[0] in STAGES}
            runs.append(dict(group=group, case=name, args=[a.replace(str(tmp), '<tmp>') for a in argv],
                             exit=p.returncode, verdict=VERDICT[p.returncode], prior=prior,
                             failing=sorted(k for k, v in stages.items()
                                            if not v.startswith(('OK', 'NOT CHECKED', 'LEGACY'))),
                             not_checked=sorted(k for k, v in stages.items() if v.startswith('NOT CHECKED')),
                             stdout=out, stderr=[x.replace(str(tmp), '<tmp>') for x in p.stderr.splitlines()]))
            return out

        # the original and the complete companion, separately; both argument forms, before and after a move
        baseline = run('original', 'I26-07, default invocation', [], 4)
        for kind, want in (('original', 4), ('companion', 0)):
            d = make(kind, 'forms')
            run('forms', f'{kind}: --tables DIR (path with spaces)', ['--tables', '{d}'], want, d)
            run('forms', f'{kind}: --tables=DIR', ['--tables={d}'], want, d)
            moved = d.parent.parent / f'{d.parent.name} moved'
            d.parent.rename(moved)
            d = moved / 'tables'
            run('forms', f'{kind}: after a move, --tables DIR', ['--tables', '{d}'], want, d)
            run('forms', f'{kind}: after a move, --tables=DIR', ['--tables={d}'], want, d)

        # the ten noon cases on both sets
        for kind, want in (('original', 4), ('companion', 0)):
            for name, filename, field, value in NOON:
                d = make(kind, name)
                if filename:
                    noon_edit(d, filename, field, value)
                n = review['noon'][name]
                run(f'noon ({kind})', name, ['--tables', '{d}'], want if filename is None else 1, d,
                    prior=dict(i26_08=n['prior'], j26_07=n['exit']) if kind == 'original' else None)

        # the eight afternoon cases on the original; the five J26-07 accepted also on the companion
        prior = {k: dict(j26_07=v['exit']) for k, v in review['change_log'].items()}
        for name in AFTERNOON:
            d = make('original', name)
            afternoon_edit(d, name)
            run('afternoon (original)', name, ['--tables', '{d}'], 1, d, prior=prior[name])
        for name in ACCEPTED_BY_J26_07:
            d = make('companion', name)
            afternoon_edit(d, name)
            run('afternoon (companion)', name, ['--tables', '{d}'], 1, d, prior=prior[name])

        # a moved clean checkout: trace, sparse clone with exactly the traced files, move
        trace = tmp / 'trace.json'
        w = tmp / 'trace_wrapper.py'
        w.write_text(TRACE.replace('experiments.claude_j26_07_check_tables', CMD).replace('J26_08_TRACE',
                                                                                          'K26_07_TRACE'))
        subprocess.run([sys.executable, '-B', str(w)], check=True, capture_output=True,
                       env=dict(os.environ, K26_07_TRACE=str(trace)))
        tr = json.loads(trace.read_text())
        assert tr['exit'] == 4, tr['exit']
        files = sorted(set(git('ls-files', '--', *tr['opened']).splitlines()))
        assert files == tr['opened'], sorted(set(tr['opened']) - set(files))
        # the reader on the original does not open the companion's two files; the clone needs them as data
        extra = [str(K1 / f) for f in ('changes.csv', 'tables.json')]
        assert not set(extra) & set(files)
        files = sorted(files + extra)
        revisions = sorted({a for c in tr['commands'] for a in c[1:] if ':' in a and not a.startswith('-')})
        clone = tmp / 'clean checkout'
        git('clone', '-q', '--shared', '--no-checkout', str(Path.cwd()), str(clone))
        git('sparse-checkout', 'set', '--no-cone', *['/' + f for f in files], cwd=clone)
        git('checkout', '-q', '--detach', head, cwd=clone)
        present = sorted(str(p.relative_to(clone)) for p in clone.rglob('*') if p.is_file()
                         and '.git' not in p.relative_to(clone).parts)
        assert present == files, sorted(set(present) ^ set(files))

        def clone_companion(c):
            d = tmp / f'clone companion {len(runs)}' / 'tables'
            shutil.copytree(c / SRC, d)
            for f in ('changes.csv', 'tables.json'):
                shutil.copyfile(c / K1 / f, d / f)
            return d

        outs = {}
        for where in ('clean checkout', 'clean checkout moved'):
            if where != clone.name:
                clone.rename(tmp / where)
                clone = tmp / where
            outs[where] = (run('checkout', f'{where}: original, default invocation', [], 4, cwd=clone),
                           run('checkout', f'{where}: companion from the clone\'s files, --tables=DIR',
                               ['--tables={d}'], 0, clone_companion(clone), cwd=clone))
            assert git('status', '--porcelain', '--untracked-files=all', cwd=clone) == ''
        (o1, c1), (o2, c2) = outs.values()
        assert o1 == o2 == baseline and c1[1:] == c2[1:], 'reports differ between checkouts'
        empty = tmp / 'empty-git-dir'
        empty.mkdir()
        run('checkout', 'clean checkout moved: no Git history (GIT_DIR empty)', [], 2, cwd=clone,
            env={'GIT_DIR': str(empty)})
        run('usage', 'unknown option', ['--table', str(SRC)], 3)
        run('usage', 'empty value', ['--tables='], 3)
    finally:
        shutil.rmtree(tmp)
    assert digests(SRC) == real and digests(K1) == comp

    OUT.mkdir(parents=True, exist_ok=True)
    split = {}
    for r in runs:
        split.setdefault(r['group'], Counter())[r['verdict']] += 1
    (OUT / 'tests.json').write_text(json.dumps(dict(
        task='K26-07', head=head, command='python3 -B -m experiments.claude_k26_06_reader [--tables DIR]',
        pins=PINS, inputs_unchanged=dict(i26_07=real, k26_01=comp),
        verdicts={g: dict(c) for g, c in split.items()}, runs=runs), indent=1, sort_keys=True) + '\n')
    (OUT / 'reads.json').write_text(json.dumps(dict(
        task='K26-07', files=files, companion_files_added=extra, revisions=revisions, git_commands=sorted({' '.join(c[:2]) for c in
                                                                            tr['commands']}),
        counts=dict(files=len(files), revisions=len(revisions))), indent=1, sort_keys=True) + '\n')
    for r in runs:
        print(r['exit'], r['group'], '|', r['case'], '|', r['failing'], '| prior', r['prior'])
    print(json.dumps({g: dict(c) for g, c in split.items()}), len(files), 'files', len(revisions), 'revisions')


if __name__ == '__main__':
    main()
