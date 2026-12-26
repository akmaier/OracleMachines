"""H26-01 controls: run the reader command (experiments.claude_h26_01_reader) on the reviewed originals and on
temporary copies, serially, and record exit status, output and stderr. Cases:
  the default invocation; good and bad copies of each check, in both option orders and both syntaxes (space and
  equals); a path with spaces; missing Git history (GIT_DIR set to an empty directory); every usage error the command
  rejects (unknown, abbreviated, repeated, empty and missing options, positional and non-directory values); and the
  Dec 26 early review's option cases rerun against the new command.
Bad copies: companion summary.json with "originals": 215 -> 215.0 (G26-01 rejects it); receipts replay.json with
receipts[0].result -> "rejected" (G26-02 rejects it). Every case asserts its exit status, that no traceback is
printed, which directory the output names, and that the command left the copies and the tracked tree unchanged.
Temporary paths are written as <tmp>. Output: experiments/results/h26-01-reader/controls.json
Run from the repository root: python3 -B -m experiments.claude_h26_01_controls
Written by Opus (Claude Opus 5.5) for todo.md task H26-01.
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

R = Path('experiments/results')
OUT = R / 'h26-01-reader'
READER = ('experiments/claude_h26_01_reader.py', None)
ORIG = {'companion': {'companion.csv': 'f25-08-companion/companion.csv', 'summary.json': 'f25-08-companion/summary.json'},
        'receipts': {'replay.json': 'cnf-opus-dec26-midnight-review/replay.json',
                     'locations.tsv': 'f25-05-recovery-locations/locations.tsv'}}


def tree(root):
    return {str(p.relative_to(root)): sha256(p.read_bytes()).hexdigest()
            for p in sorted(Path(root).rglob('*')) if p.is_file()}


def status():
    return subprocess.run(['git', 'status', '--porcelain', '--untracked-files=no'], capture_output=True, text=True,
                          check=True).stdout


def main():
    reader_sha = sha256(Path(READER[0]).read_bytes()).hexdigest()
    before_status = status()
    tmp = Path(tempfile.mkdtemp(prefix='h26-01-'))
    cases = []
    try:
        def copy(name, kind, edit=None):
            d = tmp / name
            d.mkdir(parents=True)
            for f, p in ORIG[kind].items():
                shutil.copyfile(R / p, d / f)
            if edit:
                edit(d)
            return d

        def float_count(d):
            s = (d / 'summary.json').read_text()
            assert s.count('"originals": 215') == 1
            (d / 'summary.json').write_text(s.replace('"originals": 215', '"originals": 215.0'))

        def rejected(d):
            rep = json.loads((d / 'replay.json').read_text())
            assert rep['receipts'][0]['result'] == 'accepted'
            rep['receipts'][0]['result'] = 'rejected'
            (d / 'replay.json').write_text(json.dumps(rep, indent=2, sort_keys=True) + '\n')

        cg, cb = copy('companion good', 'companion'), copy('companion bad', 'companion', float_count)
        rg, rb = copy('receipts good', 'receipts'), copy('receipts bad', 'receipts', rejected)
        sp = tmp / 'a dir with spaces'
        rsg, rsb = copy('a dir with spaces/receipts good', 'receipts'), copy('a dir with spaces/receipts bad',
                                                                              'receipts', rejected)
        csg = copy('a dir with spaces/companion good', 'companion')
        nogit = tmp / 'no-git'
        nogit.mkdir()
        (tmp / 'a file').write_text('x')
        (tmp / 'empty dir').mkdir()
        partial = copy('receipts without replay', 'receipts')
        (partial / 'replay.json').unlink()
        snapshot = tree(tmp)
        env_nogit = dict(os.environ, GIT_DIR=str(nogit))

        def case(name, args, expect, names=(), env=None, err=None):
            p = subprocess.run([sys.executable, '-B', '-m', 'experiments.claude_h26_01_reader', *map(str, args)],
                               capture_output=True, text=True, env=env)
            out = p.stdout.replace(str(tmp.resolve()), '<tmp>').replace(str(tmp), '<tmp>').splitlines()
            errl = p.stderr.replace(str(tmp.resolve()), '<tmp>').replace(str(tmp), '<tmp>').splitlines()
            assert p.returncode == expect, (name, p.returncode, out, errl)
            assert 'Traceback' not in p.stderr, (name, p.stderr)
            if expect == 3:
                assert not out and errl[0].startswith('usage error: '), (name, out, errl)
                if err:
                    assert err in errl[0], (name, errl)
            else:
                assert not errl, (name, errl)
                for n in names:
                    assert any(n in line for line in out), (name, n, out)
            assert tree(tmp) == snapshot, name
            cases.append(dict(case=name, args=[str(a).replace(str(tmp), '<tmp>') for a in args],
                              env='GIT_DIR=<empty>' if env else '', rc=p.returncode, stdout=out, stderr=errl))

        # --- the default invocation and good copies
        case('default invocation', [], 0, ['(reviewed original)', '(reviewed originals)'])
        case('good copies, companion first', ['--companion', cg, '--receipts', rg], 0,
             ['companion (<tmp>/companion good): OK', 'receipts (<tmp>/receipts good): OK'])
        case('good copies, receipts first', ['--receipts', rg, '--companion', cg], 0,
             ['companion (<tmp>/companion good): OK', 'receipts (<tmp>/receipts good): OK'])
        case('good copies, equals syntax', [f'--companion={cg}', f'--receipts={rg}'], 0,
             ['companion (<tmp>/companion good): OK', 'receipts (<tmp>/receipts good): OK'])
        case('good receipts copy only; companion default', ['--receipts', rg], 0,
             ['companion directory: experiments/results/f25-08-companion (reviewed original)',
              'receipts (<tmp>/receipts good): OK'])
        # --- bad copies, both orders and both syntaxes
        for label, args in [('companion first', ['--companion', cg, '--receipts', rb]),
                            ('receipts first', ['--receipts', rb, '--companion', cg]),
                            ('equals syntax, companion first', [f'--companion={cg}', f'--receipts={rb}']),
                            ('equals syntax, receipts first', [f'--receipts={rb}', f'--companion={cg}']),
                            ('mixed syntax', ['--companion', cg, f'--receipts={rb}'])]:
            case(f'bad receipts, good companion, {label}', args, 1,
                 ['companion (<tmp>/companion good): OK', 'receipts (<tmp>/receipts bad): ', 'FAILED'])
        for label, args in [('companion first', ['--companion', cb, '--receipts', rg]),
                            ('receipts first', ['--receipts', rg, '--companion', cb]),
                            ('equals syntax', [f'--receipts={rg}', f'--companion={cb}'])]:
            case(f'bad companion, good receipts, {label}', args, 1,
                 ['companion (<tmp>/companion bad): ', 'receipts (<tmp>/receipts good): OK', 'FAILED'])
        case('both bad', ['--receipts', rb, '--companion', cb], 1,
             ['companion (<tmp>/companion bad): ', 'receipts (<tmp>/receipts bad): ', 'FAILED'])
        # --- a path with spaces
        case('path with spaces, good, space syntax', ['--receipts', rsg, '--companion', csg], 0,
             ['receipts (<tmp>/a dir with spaces/receipts good): OK',
              'companion (<tmp>/a dir with spaces/companion good): OK'])
        case('path with spaces, bad, space syntax', ['--receipts', rsb], 1,
             ['receipts (<tmp>/a dir with spaces/receipts bad): ', 'FAILED'])
        case('path with spaces, bad, equals syntax', [f'--receipts={rsb}'], 1,
             ['receipts (<tmp>/a dir with spaces/receipts bad): ', 'FAILED'])
        # --- missing history
        case('no Git history, default invocation', [], 2,
             ['history: 9 of 9', 'companion (experiments/results/f25-08-companion): UNAVAILABLE', 'INCOMPLETE'],
             env=env_nogit)
        case('no Git history, good copies', ['--companion', cg, '--receipts', rg], 2,
             ['companion (<tmp>/companion good): UNAVAILABLE', 'receipts (<tmp>/receipts good): OK', 'INCOMPLETE'],
             env=env_nogit)
        case('no Git history, bad receipts copy', [f'--receipts={rb}', '--companion', cg], 1,
             ['companion (<tmp>/companion good): UNAVAILABLE', 'receipts (<tmp>/receipts bad): ', 'FAILED'],
             env=env_nogit)
        # --- usage errors: nothing checked
        for name, args, err in [
                ('unknown option --receipt (singular)', ['--receipt', rb], "unknown option '--receipt'"),
                ('unknown option --receipt= (singular, equals)', [f'--receipt={rb}'], 'unknown option'),
                ('abbreviated --rec', ['--rec', rb], "unknown option '--rec'"),
                ('abbreviated --comp', ['--comp', cb], "unknown option '--comp'"),
                ('short option -r', ['-r', rb], "unknown option '-r'"),
                ('wrong case --Receipts', ['--Receipts', rb], 'unknown option'),
                ('--demo (demonstration writes are not part of this command)', ['--demo'], "unknown option '--demo'"),
                ('--help with another option', ['--help', '--receipts', rg], "unknown option '--help'"),
                ('end-of-options marker', ['--', '--receipts', rb], "unknown option '--'"),
                ('positional directory', [rb], 'unexpected argument'),
                ('trailing positional', ['--receipts', rg, rb], 'unexpected argument'),
                ('repeated --receipts, bad copy second', ['--receipts', rg, '--receipts', rb],
                 '--receipts given more than once'),
                ('repeated --receipts, bad copy first', ['--receipts', rb, '--receipts', rg],
                 '--receipts given more than once'),
                ('repeated --receipts, mixed syntax', [f'--receipts={rg}', '--receipts', rb], 'more than once'),
                ('repeated --companion, same directory', ['--companion', cg, '--companion', cg], 'more than once'),
                ('empty value, equals syntax', ['--receipts='], 'empty directory'),
                ('empty value, space syntax', ['--receipts', ''], 'empty directory'),
                ('missing value at the end', ['--companion', cg, '--receipts'], '--receipts needs a directory'),
                ('missing value before another option', ['--receipts', '--companion', cg],
                 '--receipts needs a directory'),
                ('nonexistent directory', ['--receipts', tmp / 'nowhere'], 'is not a directory'),
                ('a file, not a directory', ['--companion', tmp / 'a file'], 'is not a directory'),
                ('empty directory', ['--receipts', tmp / 'empty dir'], 'lacks replay.json, locations.tsv'),
                ('receipts directory without replay.json', ['--receipts', partial], 'lacks replay.json'),
                ('companion directory given to --receipts', ['--receipts', cg], 'lacks replay.json, locations.tsv')]:
            case(name, args, 3, err=err)
        # --- the early review's option cases (experiments/results/cnf-opus-dec26-early-review/controls.py) rerun
        review = [('review: changed result', ['--receipts', rb], 1),
                  ('review: equals syntax on changed result (was exit 0, OK on the defaults)', [f'--receipts={rb}'], 1),
                  ('review: repeated flag with changed second copy (was exit 0, first copy only)',
                   ['--receipts', rg, '--receipts', rb], 3),
                  ('review: unknown option on changed result (was exit 0, OK on the defaults)',
                   ['--receipt', rb], 3),
                  ('review: missing argument (was an IndexError traceback)', ['--receipts'], 3)]
        for name, args, expect in review:
            case(name, args, expect, ['receipts (<tmp>/receipts bad): '] if expect == 1 else ())
    finally:
        shutil.rmtree(tmp)
    assert status() == before_status, 'tracked files changed'
    summary = {}
    for c in cases:
        summary[str(c['rc'])] = summary.get(str(c['rc']), 0) + 1
    out = dict(task='H26-01', command='python3 -B -m experiments.claude_h26_01_reader [--companion DIR] '
               '[--receipts DIR]', reader=dict(path=READER[0], sha256=reader_sha),
               exit_codes={'0': 'every check passed', '1': 'a check found errors', '2': 'a check did not run '
                           '(history or a pinned file unavailable)', '3': 'usage error, nothing checked'},
               bad_copies=dict(companion='summary.json "originals": 215 -> 215.0',
                               receipts='replay.json receipts[0].result accepted -> rejected'),
               summary=dict(cases=len(cases), by_exit=summary), tracked_files_unchanged=True,
               copies_unchanged=True, cases=cases)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'controls.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    for c in cases:
        print(c['rc'], c['case'], '|', (c['stderr'] or c['stdout'])[0][:120])
    print(json.dumps(out['summary']))


if __name__ == '__main__':
    main()
