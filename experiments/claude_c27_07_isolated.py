"""C27-07: the revised reader (C27-02 --check and the C27-03 trace) tested in isolation.
--check (read-only) runs C27-02 --check (missing input, disagreement and internal failure kept apart) and C27-03 with
its outputs redirected to a temporary directory and compared byte for byte with the committed ones. It prints every
line of C27-02, one line for C27-03 and the combined exit:
  1 if either reports a disagreement or failure (C27-02 exit 1, C27-03 exit 1 or differing outputs, any traceback);
  otherwise 2 if either reports missing input; otherwise 0.
The build traces --check with the L26-04 audit hook (imported unchanged) and writes the complete manifest: every
tracked working file opened, with its Git blob, and every historical reference, resolved to its objects (A27-07
helpers, imported unchanged). Moved copies with only that manifest, a bare object database and no HEAD or index then
run --check:
  complete (its full output must equal the checkout's); positions.csv omitted; the D17-01 blob omitted; a total edited
  (b27-04-mixed/summary.json mixed 12 -> 13); a split swapped (b27-06 summary R3 123 / 90 -> 90 / 123); both
  omissions; both edits; all four.
Every file and the object list are hashed before and after each run.
Outputs: experiments/results/c27-07-isolated/{manifest.json, results.json}
Run from the repository root with Git history available:
  python3 -B -m experiments.claude_c27_07_isolated --check     (read-only, about 75 s)
  python3 -B -m experiments.claude_c27_07_isolated             (trace and eight isolated copies, about 15 min)
Written by Opus (Claude Opus 5.5) for todo.md task C27-07.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

MODULES = {'experiments/claude_c27_02_failures.py': '7e75065ad69585a83a073bfe0efc644ddd03700c6d6978bd20f765bc34b596e8',
           'experiments/claude_c27_03_trace.py': '78bad08f7b82feb5add18c4ea8ebfdd121f90fe0a943948ba90750d57d3e633a',
           'experiments/claude_a27_07_isolated.py': '2c14cdd71dfc531a7a0bf75ac74e8c207707349639387ad764a2582c3e92e2cb',
           'experiments/claude_l26_04_replay_scope.py': '2d51289d603dd8d822e1473aba60bee0247633982a0f68f5c49c8c97aee1467d'}
R = Path('experiments/results')
OUT = R / 'c27-07-isolated'
REDIRECT = ('import sys; from pathlib import Path; import importlib; m = importlib.import_module(sys.argv[1]); '
            'm.OUT = Path(sys.argv[2]); sys.exit(m.main())')
C27_03_OUTS = ('rows.csv', 'prose.csv', 'summary.json', 'controls.json')
NAMES = ('B27-07 combined check:', 'B27-04 mixed outcomes:', 'B27-05 classes and receipts:',
         'B27-06 receipt requirements:', 'B27-08 record:', 'missing input:', 'disagreement:', 'internal failure:',
         'C27-02 reader:', 'C27-03 trace:')


def check():
    bad = [p for p, h in MODULES.items() if not Path(p).is_file() or sha256(Path(p).read_bytes()).hexdigest() != h]
    if bad:
        print('pinned modules unavailable or changed: ' + ', '.join(bad))
        return 2 if any(not Path(p).is_file() for p in bad) else 1
    p = subprocess.run([sys.executable, '-B', '-m', 'experiments.claude_c27_02_failures', '--check'],
                       capture_output=True, text=True)
    for line in p.stdout.splitlines():
        print(line)
    c2 = p.returncode
    print(f'C27-02 reader: exit {c2}{" TRACEBACK" if "Traceback" in p.stderr else ""}')
    tmp = Path(tempfile.mkdtemp(prefix='c27-07c-')).resolve()
    try:
        q = subprocess.run([sys.executable, '-B', '-c', REDIRECT, 'experiments.claude_c27_03_trace', str(tmp)],
                           capture_output=True, text=True)
        c3 = q.returncode
        tb3 = 'Traceback' in q.stderr
        if c3 == 2 or c3 != 0:
            what = q.stdout.strip().splitlines()[-1:] if c3 == 2 else []
            diff = [f for f in C27_03_OUTS if not (tmp / f).is_file()
                    or not (R / 'c27-03-trace' / f).is_file()
                    or (tmp / f).read_bytes() != (R / 'c27-03-trace' / f).read_bytes()]
        else:
            what = []
            diff = [f for f in C27_03_OUTS if not (R / 'c27-03-trace' / f).is_file()
                    or (tmp / f).read_bytes() != (R / 'c27-03-trace' / f).read_bytes()]
        state = ('missing input' if c3 == 2 else 'failure' if tb3 else 'disagreement' if c3 or diff else 'ok')
        print(f"C27-03 trace: {state} | exit {c3}{' TRACEBACK' if tb3 else ''} | "
              f"{'outputs identical' if not diff else 'outputs differ: ' + ', '.join(diff)}"
              + (f" | {what[0]}" if what else ''))
    finally:
        shutil.rmtree(tmp)
    problem = c2 == 1 or state in ('disagreement', 'failure') or 'Traceback' in p.stderr
    code = 1 if problem else 2 if (c2 == 2 or state == 'missing input') else 0
    print(f'combined: exit {code} (1 if either reports a disagreement or failure; otherwise 2 if either reports '
          f'missing input; otherwise 0)')
    return code


def build():
    from experiments import claude_a27_07_isolated as a7
    from experiments import claude_l26_04_replay_scope as l4
    tracked = set(a7.git('ls-files', 'experiments').decode().split('\n'))
    assert 'experiments/claude_c27_07_isolated.py' in tracked, 'git add this module before tracing'
    tmp = Path(tempfile.mkdtemp(prefix='c27-07-')).resolve()
    try:
        t = l4.traced(tmp, 'check', ['experiments.claude_c27_07_isolated', '--check'])
        cmds = sorted({' '.join(c) for x in (tmp / 'check.jsonl').read_text().splitlines()
                       for c in json.loads(x)['commands'] if c[:1] == ['git']})
        files = sorted(set(t['opened']) & tracked)
        kinds, blobs = a7.objects(t['revisions'])
        manifest = dict(task='C27-07', command='python3 -B -m experiments.claude_c27_07_isolated --check',
                        exit=t['exit'], processes=t['processes'], count=len(files),
                        bytes=sum(Path(f).stat().st_size for f in files),
                        files={f: dict(bytes=Path(f).stat().st_size, blob=a7.blob(f)) for f in files},
                        revisions=t['revisions'],
                        objects={k: sum(v == k for v in kinds.values()) for k in ('commit', 'tree', 'blob')},
                        git_subcommands=t['git_subcommands'],
                        git_commands_needing_head_or_index=[c for c in cmds if any(
                            a.startswith('HEAD') for a in c.split()[1:]) or c.split()[1] in
                            ('ls-files', 'ls-tree', 'status', 'log', 'diff')],
                        modules=MODULES)
        print('traced:', len(files), 'files,', manifest['bytes'], 'B,', len(t['revisions']), 'references',
              manifest['objects'], 'exit', t['exit'], file=sys.stderr, flush=True)
        checkout = subprocess.run([sys.executable, '-B', '-m', 'experiments.claude_c27_07_isolated', '--check'],
                                  capture_output=True, text=True)
        positions = f'{R}/i26-01-log-sections/positions.csv'
        hist = next(r for r in t['revisions'] if r.endswith('d17-01-ag1-repeats/runs.jsonl'))
        total, swap = f'{R}/b27-04-mixed/summary.json', f'{R}/b27-06-receipts/summary.json'
        assert positions in files and total in files and swap in files
        variants = [('complete', ()), ('positions omitted', ('positions',)), ('historical blob omitted', ('blob',)),
                    ('total edited', ('total',)), ('split swapped', ('swap',)),
                    ('both omissions', ('positions', 'blob')), ('both edits', ('total', 'swap')),
                    ('all four', ('positions', 'blob', 'total', 'swap'))]
        res = {}
        for n, (label, what) in enumerate(variants):
            first = tmp / 'built here' / str(n)
            work = first / 'checkout'
            for f in files:
                (work / f).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(f, work / f)
            if 'positions' in what:
                (work / positions).unlink()
            if 'total' in what:
                d = json.loads((work / total).read_text())
                d['mixed']['total'], d['mixed']['SAT'] = 13, 8
                (work / total).write_text(json.dumps(d, indent=1, sort_keys=True) + '\n')
            if 'swap' in what:
                d = json.loads((work / swap).read_text())
                d['levels'][2]['kept'].update(SAT=90, UNSAT=123)
                (work / swap).write_text(json.dumps(d, indent=1, sort_keys=True) + '\n')
            keep = sorted(k for k in kinds if not ('blob' in what and k == blobs[hist]))
            db = first / 'history.git'
            a7.git('init', '--bare', '-q', str(db))
            a7.git('--git-dir', str(db), 'unpack-objects', '-q',
                   data=a7.git('pack-objects', '--stdout', data=('\n'.join(keep) + '\n').encode()))
            moved = tmp / 'moved elsewhere' / f'copy {n} (renamed)'
            moved.parent.mkdir(parents=True, exist_ok=True)
            first.rename(moved)
            work, db = moved / 'checkout', moved / 'history.git'
            env = {k: v for k, v in os.environ.items() if not k.startswith(('GIT_', 'PYTHON'))}
            env.update(GIT_DIR=str(db), GIT_NO_LAZY_FETCH='1')
            head = subprocess.run(['git', 'rev-parse', '--verify', '--quiet', 'HEAD'], cwd=work, env=env,
                                  capture_output=True).returncode == 0

            def objects_in():
                return sorted(a7.git('--git-dir', str(db), 'cat-file', '--batch-all-objects',
                                     '--batch-check=%(objectname)').decode().split())
            before, objs = a7.hashes(work), objects_in()
            p = subprocess.run([sys.executable, '-B', '-m', 'experiments.claude_c27_07_isolated', '--check'],
                               cwd=work, env=env, capture_output=True, text=True)
            lines = p.stdout.splitlines()
            res[label] = dict(files=len(before), objects=len(objs), head_resolves=head, index_exists=(db / 'index')
                              .exists(), exit=p.returncode, traceback='Traceback' in p.stderr,
                              stderr_empty=not p.stderr.strip(),
                              status_lines=[x for x in lines if x.startswith(NAMES)],
                              all_names_present=all(any(x.startswith(nm) for x in lines) for nm in NAMES),
                              output_equals_checkout=p.stdout == checkout.stdout,
                              input_tree_preserved=a7.hashes(work) == before and objects_in() == objs)
            print(label, p.returncode, file=sys.stderr, flush=True)
    finally:
        shutil.rmtree(tmp)
    return manifest, dict(task='C27-07', checkout=dict(exit=checkout.returncode, lines=len(checkout.stdout
                                                                                         .splitlines())),
                          results=res)


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python3 -B -m experiments.claude_c27_07_isolated')
    ap.add_argument('--check', action='store_true', help='read-only reader check')
    a = ap.parse_args(argv)
    if a.check:
        return check()
    manifest, results = build()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'manifest.json').write_text(json.dumps(manifest, indent=1, sort_keys=True) + '\n')
    (OUT / 'results.json').write_text(json.dumps(results, indent=1, sort_keys=True) + '\n')
    want = {'complete': 0, 'positions omitted': 2, 'historical blob omitted': 2, 'total edited': 1,
            'split swapped': 1, 'both omissions': 2, 'both edits': 1, 'all four': 1}
    ok = manifest['exit'] == 0 and not manifest['git_commands_needing_head_or_index'] and \
        results['checkout']['exit'] == 0
    for k, v in results['results'].items():
        print('##', k, '| exit', v['exit'], '| equals checkout', v['output_equals_checkout'], '| preserved',
              v['input_tree_preserved'], '| all names', v['all_names_present'])
        for line in v['status_lines']:
            print('   ', line)
        ok &= (v['exit'] == want[k] and not v['traceback'] and v['stderr_empty'] and v['input_tree_preserved']
               and v['all_names_present'] and not v['head_resolves'] and not v['index_exists']
               and (k != 'complete' or v['output_equals_checkout']))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
