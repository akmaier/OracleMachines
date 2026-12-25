"""G26-08: one verification entry point for readers.
  python3 -B -m experiments.claude_g26_08_verify                          the reviewed originals
  python3 -B -m experiments.claude_g26_08_verify --companion DIR --receipts DIR    copies
runs, read-only and in order:
  1. pins       the G26-01 and G26-02 modules, the modules they import, and the reviewed originals (F25-08
                companion.csv and summary.json, the midnight replay.json, F25-05 locations.tsv) by full sha256;
  2. history    the nine D25-02 history references (git cat-file); without them the companion recomputation cannot
                run: the command marks it UNAVAILABLE (no traceback) and still runs the receipt check;
  3. companion  G26-01's strict check of DIR/companion.csv and DIR/summary.json (header and widths before fields,
                repeated keys at any depth, exact keys and types, every cell recomputed from the raw logs);
  4. receipts   G26-02's link check of DIR/replay.json and DIR/locations.tsv (every receipt joined to its F25-05
                line and omitted file and resolved in the existing records).
A --companion or --receipts directory replaces the reviewed files for that check only. Exit 0: everything OK; 1: a
check found errors (each printed); 2: no errors, but Git history or a pinned file is unavailable.
--demo (build only) runs the command on the originals and on temporary copies, traces which files each check reads
(audit hook on open, and the git calls), classes them against E25-01's 103-file export, and writes
experiments/results/g26-08-verify/demo.json. Old outputs are not refreshed and the paper is not copied.
Written by Opus (Claude Opus 5.5) for todo.md task G26-08.
"""
import contextlib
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
OUT = R / 'g26-08-verify'
MODULES = {'experiments/claude_g26_01_strict_check.py': '75de0022037d70ca2ef6dd88c6d7174d29e55500bcc91c612f37e647d044c252',
           'experiments/claude_g26_02_replay_links.py': 'a7f01fe3c66f63d74292fd2765ffff27708be274e9780750137959126918019a',
           'experiments/claude_f25_08_companion.py': 'eb56947f141d46c8742e56dcecab5dcc1a7a415947dd86d87f92682fc7e4567e',
           'experiments/claude_f25_06_backup_check.py': '85cd013e39cffe3717f077120e50a9a735ae6f9162414dfb853d71168c88f879'}
ORIGINALS = {'f25-08-companion/companion.csv': '1f4c207368c9c15e6da95316fc72e47182a79d16c8304993a1b8c3a7b3276cb4',
             'f25-08-companion/summary.json': '5569b70e83467619811ed1d70ebc38efe15b595d1a8939ab2adf92c0d2f6a7ce',
             'cnf-opus-dec26-midnight-review/replay.json':
                 'b9206470f05156841828f87cfcb8866dba8e3bc5670bf0470eb1aae5752f96e7',
             'f25-05-recovery-locations/locations.tsv':
                 '61aaa8406521e3c55974a8de7dd2ff30f3e1d8a3fc95db742d881db50c155b01'}
HISTORY = ('d25-02-recovery-export/recovery_export.json',
           '2dd9117769c0ff8985ebcb04762ea13eaf67dbdd35b30098c6db64cbf27ffb44')
EXPORT = ('e25-01-backup-index/support.tsv', '0ca079c4f6df97f2953188a264d02b71d8eec0647b835cb0c6245ecfc82a8c56')
COMMAND = 'python3 -B -m experiments.claude_g26_08_verify'


def digest(p):
    return sha256(Path(p).read_bytes()).hexdigest()


def pins():
    problems = []
    for p, h in list(MODULES.items()) + [(str(R / k), v) for k, v in ORIGINALS.items()] + \
            [(str(R / HISTORY[0]), HISTORY[1])]:
        if not Path(p).is_file():
            problems.append(f'pins: {p} is missing')
        elif digest(p) != h:
            problems.append(f'pins: {p} differs from its reviewed sha256 {h[:16]}')
    return problems


def history():
    refs = json.loads((R / HISTORY[0]).read_bytes())['history_references']
    missing = []
    for v in refs:
        p = subprocess.run(['git', 'cat-file', '-e', f"{v['commit']}:{v['path']}"], capture_output=True)
        if p.returncode != 0:
            missing.append(f"{v['rev']}:{v['path']}")
    return len(refs), missing


def verify(companion=None, receipts=None):
    """Returns (exit code, lines)."""
    lines = []
    problems = pins()
    if problems:
        return 2, problems + ['unavailable: a pinned file is missing or changed; use a tracked checkout at or after '
                              'the reviewed revision']
    lines.append('pins: OK (4 modules, 4 reviewed originals, D25-02 history list)')
    n, missing = history()
    from experiments import claude_g26_01_strict_check as g1
    from experiments import claude_g26_02_replay_links as g2
    where = companion or str(g1.f8.OUT)
    errors = []
    if missing:
        lines += [f'history: {len(missing)} of {n} history references unavailable, e.g. {missing[0]}',
                  f'companion ({where}): UNAVAILABLE: it compares the eight logs with their D25-02 history '
                  'revisions (git show); run it in a clone with full Git history']
    else:
        lines.append(f'history: OK ({n} D25-02 history references resolve)')
        errors = g1.validate(Path(companion) if companion else g1.f8.OUT)
        lines += [f'companion ({where}): OK'] if not errors else [f'companion ({where}): {e}' for e in errors]
    tmp = None
    if receipts is None:
        tmp = Path(tempfile.mkdtemp(prefix='g26-08-'))
        for f, p in (('replay.json', 'cnf-opus-dec26-midnight-review/replay.json'),
                     ('locations.tsv', 'f25-05-recovery-locations/locations.tsv')):
            (tmp / f).symlink_to((R / p).resolve())
    try:
        errs2, _ = g2.validate(Path(receipts) if receipts else tmp)
    finally:
        if tmp:
            shutil.rmtree(tmp)
    where = receipts or 'midnight replay.json + F25-05 locations.tsv'
    lines += [f'receipts ({where}): OK'] if not errs2 else [f'receipts ({where}): {e}' for e in errs2]
    if errors or errs2:
        return 1, lines + ['FAILED']
    return (2, lines + ['INCOMPLETE: the companion check did not run']) if missing else (0, lines + ['OK'])


def arg(name):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else None


def run(*extra, env=None):
    p = subprocess.run([sys.executable, '-B', '-m', 'experiments.claude_g26_08_verify', *extra],
                       capture_output=True, text=True, env=env)
    assert not p.stderr, p.stderr
    return dict(rc=p.returncode, output=p.stdout.strip().splitlines())


def demo():
    root = Path.cwd().resolve()
    watched = {str(R / k): v for k, v in ORIGINALS.items()}
    # 1. which files each check reads: an audit hook on open, and the git calls
    reads, gits = {'companion': set(), 'receipts': set()}, {'companion': set(), 'receipts': set()}
    current = []

    def hook(event, args):
        if not current:
            return
        if event == 'open' and isinstance(args[0], (str, bytes, os.PathLike)):
            p = Path(os.fsdecode(args[0]))
            p = (p if p.is_absolute() else root / p).resolve()
            if root in p.parents and '.git' not in p.parts and '__pycache__' not in p.parts and p.is_file():
                reads[current[0]].add(str(p.relative_to(root)))
        elif event == 'subprocess.Popen' and list(args[1])[:2] == ['git', 'show']:
            gits[current[0]].add(list(args[1])[2])
    sys.addaudithook(hook)
    from experiments import claude_g26_01_strict_check as g1
    from experiments import claude_g26_02_replay_links as g2
    current[:] = ['companion']
    assert not g1.validate(g1.f8.OUT)
    current[:] = ['receipts']
    tmp = Path(tempfile.mkdtemp(prefix='g26-08-'))
    for f, p in (('replay.json', 'cnf-opus-dec26-midnight-review/replay.json'),
                 ('locations.tsv', 'f25-05-recovery-locations/locations.tsv')):
        shutil.copyfile(R / p, tmp / f)
    try:
        assert not g2.validate(tmp)[0]
    finally:
        shutil.rmtree(tmp)
    current[:] = []
    export_b = (R / EXPORT[0]).read_bytes()
    assert sha256(export_b).hexdigest() == EXPORT[1]
    export = [r for r in csv.DictReader(io.StringIO(export_b.decode()), delimiter='\t')]
    files103 = {r['path'] for r in export if r['class'] != 'history reference'}
    refs = {r['path'] for r in export if r['class'] == 'history reference'}
    assert len(files103) == 103 and len(refs) == 9
    inputs = {}
    for k in reads:
        rs = sorted(reads[k])
        inputs[k] = dict(files=len(rs), in_103_export=[p for p in rs if p in files103],
                         outside_103_export=[p for p in rs if p not in files103],
                         git_show=sorted(gits[k]),
                         git_show_in_export_history_list=sorted(
                             r for r in refs if r.split(':', 1)[1] in {g.split(':', 1)[1] for g in gits[k]}))

    # 2. the command on the originals and on temporary copies
    cases = []

    def case(name, *extra, env=None, expect):
        res = run(*extra, env=env)
        assert res['rc'] == expect, (name, res)
        cases.append(dict(case=name, args=[str(a).replace(str(tmpd), '<copy>') for a in extra],
                          rc=res['rc'], output=[l.replace(str(tmpd), '<copy>') for l in res['output']]))
    tmpd = Path(tempfile.mkdtemp(prefix='g26-08-'))
    try:
        case('reviewed originals', expect=0)
        c, r = tmpd / 'companion', tmpd / 'receipts'
        c.mkdir()
        r.mkdir()
        for f in ('companion.csv', 'summary.json'):
            shutil.copyfile(R / 'f25-08-companion' / f, c / f)
        shutil.copyfile(R / 'cnf-opus-dec26-midnight-review/replay.json', r / 'replay.json')
        shutil.copyfile(R / 'f25-05-recovery-locations/locations.tsv', r / 'locations.tsv')
        case('unchanged copies', '--companion', c, '--receipts', r, expect=0)
        # a repeated total_value header (a midnight case F25-08 accepted)
        sheet = list(csv.reader((c / 'companion.csv').open(newline='')))
        col = sheet[0].index('total_value')
        t = next(i for i, x in enumerate(sheet) if x[2] == '02582')
        bad = [x[:col] + ['12.156' if i == t else x[col]] + x[col:] for i, x in enumerate(sheet)]
        with (c / 'companion.csv').open('w', newline='') as f:
            csv.writer(f, lineterminator='\n').writerows(bad)
        case('companion copy: repeated total_value header', '--companion', c, expect=1)
        shutil.copyfile(R / 'f25-08-companion/companion.csv', c / 'companion.csv')
        s = (c / 'summary.json').read_text()
        (c / 'summary.json').write_text(s.replace('"originals": 215', '"originals": 215.0'))
        case('companion copy: float replacing a count', '--companion', c, expect=1)
        shutil.copyfile(R / 'f25-08-companion/summary.json', c / 'summary.json')
        rep = json.loads((r / 'replay.json').read_text())
        i = next(k for k, x in enumerate(rep['receipts']) if x['line'] == 4)
        rep['receipts'].insert(i + 1, dict(rep['receipts'][i]))
        (r / 'replay.json').write_text(json.dumps(rep, indent=2, sort_keys=True) + '\n')
        case('receipts copy: duplicated line 4', '--receipts', r, expect=1)
        case('two copies: companion unchanged, receipts duplicated', '--companion', c, '--receipts', r, expect=1)
        empty = tmpd / 'no-git'
        empty.mkdir()
        env = dict(os.environ, GIT_DIR=str(empty))
        case('no Git history (GIT_DIR set to an empty directory)', env=env, expect=2)
        case('no Git history, receipts copy with duplicated line 4', '--receipts', r, env=env, expect=1)
    finally:
        shutil.rmtree(tmpd)
    for p, h in watched.items():
        assert digest(p) == h, p
    out = dict(task='G26-08', command=COMMAND, modules=MODULES, reviewed_originals=ORIGINALS,
               history_list=dict(zip(('path', 'sha256'), HISTORY)), export_list=dict(zip(('path', 'sha256'), EXPORT)),
               inputs=inputs, cases=cases, originals_unchanged=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'demo.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    for k, v in inputs.items():
        print(k, v['files'], 'in 103:', len(v['in_103_export']), 'outside:', len(v['outside_103_export']),
              'git show:', len(v['git_show']), 'of the 9 refs:', len(v['git_show_in_export_history_list']))
    for x in cases:
        print(x['rc'], x['case'], '|', ' | '.join(x['output'])[:300])


def main():
    if '--demo' in sys.argv:
        demo()
        return
    code, lines = verify(arg('--companion'), arg('--receipts'))
    print('\n'.join(lines))
    sys.exit(code)


if __name__ == '__main__':
    main()
