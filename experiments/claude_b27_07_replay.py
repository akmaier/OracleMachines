"""B27-07: one combined read-only check using the portable link check, traced, and replayed in moved copies that hold
only its declared working files and historical objects (no current Git tree, no HEAD).
--check runs, each with its outputs redirected to a temporary directory and compared byte for byte with the committed
outputs:
  L26-06 report --check | A27-01 saved record | B27-02 named comparisons (the reviewed 25) | A27-03 linked tables |
  B27-01 portable links (no Git) | A27-05 exits | A27-06 union | B27-03 corrected ledger
and exits 0 if all agree, 2 if any check reports unavailable evidence, else 1 if any fails, differs or prints a
traceback. It writes nothing in the repository.
The build (no option) traces --check with the L26-04 audit hook in every Python process (L26-04 imported unchanged),
declares its dependencies (tracked files opened, 'commit:path' references, every Git command with its arguments), and
replays --check in moved copies:
  all declared         every declared file and the objects resolving the declared references
  absent table         memberships.csv removed
  changed table        one overrun sum in overruns.csv changed (12.156 -> 12.157)
  missing blob         the blob of the D17-01 runs.jsonl reference left out of the object database
recording every check's exit and comparison, and that the copy and its object list are unchanged. It then reproduces
the 04:00 review's history control (experiments/results/cnf-opus-dec27-early-review/history.py) and compares its output
with the committed history.json.
Outputs: experiments/results/b27-07-replay/{dependencies.json, results.json}
Run from the repository root with Git history available:
  python3 -B -m experiments.claude_b27_07_replay --check     (read-only reader check)
  python3 -B -m experiments.claude_b27_07_replay             (trace, isolated replay, 04:00 control)
Written by Opus (Claude Opus 5.5) for todo.md task B27-07.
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

MODULES = {'experiments/claude_l26_04_replay_scope.py': '2d51289d603dd8d822e1473aba60bee0247633982a0f68f5c49c8c97aee1467d',
           'experiments/claude_a27_07_isolated.py': '2c14cdd71dfc531a7a0bf75ac74e8c207707349639387ad764a2582c3e92e2cb',
           'experiments/claude_l26_06_report.py': '29b38c47823b19915f65f40fab0faebd95625694c61643866605b56bce0aea82',
           'experiments/claude_a27_01_record.py': 'cf69aa02431e008d9f67b4a32eabf9e9e8cd88f923933f5e8ef154c92d6b4bee',
           'experiments/claude_b27_02_names.py': 'b0d5f2b96e305c2fbccb11a1c4746d9b5ca778b4623c68a6737ee347f38834d6',
           'experiments/claude_a27_03_tables.py': '2096bd987f780be04b826dfd16d173e6d8295873eef01bead595660603110acf',
           'experiments/claude_b27_01_links.py': 'd05bec57e3d9978e6dad619e9c74e4d5bbdf7b436f2b6e9a9b3865162cdfc885',
           'experiments/claude_a27_05_exits.py': 'ab595441378f45d6333a38210df0a04e2fd9388bcc4ee036bb2e58846ebc714c',
           'experiments/claude_a27_06_union.py': '2f3b2f316021afd52843a39e8cc0e966dcf554d0319ce067bd52a563a5ff2436',
           'experiments/claude_b27_03_ledger.py': 'fa0b9f42fb45dc4e54a45b6669234726ecd01361ddedf4e18f50817319a0d4fa'}
R = Path('experiments/results')
OUT = R / 'b27-07-replay'
REVIEW = R / 'cnf-opus-dec27-early-review'
REDIRECT = ('import sys; from pathlib import Path; import importlib; m = importlib.import_module(sys.argv[1]); '
            'm.OUT = Path(sys.argv[2]); sys.exit(m.main())')
CHECKS = {  # name -> (python args with '{out}', committed output directory, files compared)
    'L26-06 report --check': (['-m', 'experiments.claude_l26_06_report', '--check'], None, ()),
    'A27-01 saved record': (['-m', 'experiments.claude_a27_01_record', '--out', '{out}'], 'a27-01-record',
                            ('report.csv', 'report.json')),
    'B27-02 named comparisons': (['-m', 'experiments.claude_b27_02_names', '--out', '{out}'], 'b27-02-names',
                                 ('checks.csv', 'claims.csv', 'prerequisites.json')),
    'A27-03 linked tables': (['-m', 'experiments.claude_a27_03_tables', '--out', '{out}'], 'a27-03-tables',
                             ('tables.csv', 'findings.json')),
    'B27-01 portable links': (['-m', 'experiments.claude_b27_01_links', '--root', '.', '--out', '{out}'],
                              'b27-01-links', ('links.csv', 'files.csv', 'summary.json')),
    'A27-05 exits': (['-c', REDIRECT, 'experiments.claude_a27_05_exits', '{out}'], 'a27-05-exits',
                     ('exits.csv', 'unmatched.csv', 'summary.json', 'controls.json')),
    'A27-06 union': (['-c', REDIRECT, 'experiments.claude_a27_06_union', '{out}'], 'a27-06-union',
                     ('union.csv', 'counts.json', 'controls.json')),
    'B27-03 corrected ledger': (['-c', REDIRECT, 'experiments.claude_b27_03_ledger', '{out}'], 'b27-03-ledger',
                                ('ledger.csv', 'ledger.json', 'exits.csv')),
}
OMIT_TABLE = f'{R}/l26-03-exclusions/memberships.csv'
CHANGE_TABLE = f'{R}/l26-03-exclusions/overruns.csv'
MISSING_LOG = 'experiments/results/d17-01-ag1-repeats/runs.jsonl'


def check():
    for p, h in MODULES.items():
        assert sha256(Path(p).read_bytes()).hexdigest() == h, p
    tmp = Path(tempfile.mkdtemp(prefix='b27-07c-')).resolve()
    res = {}
    try:
        for name, (args, committed, outs) in CHECKS.items():
            out = tmp / name.replace(' ', '_')
            p = subprocess.run([sys.executable, '-B', *[x.replace('{out}', str(out)) for x in args]],
                               capture_output=True, text=True)
            r = dict(exit=p.returncode, traceback='Traceback' in p.stderr)
            if committed:
                r['differs'] = [f for f in outs if not (out / f).is_file() or
                                (out / f).read_bytes() != (R / committed / f).read_bytes()]
            res[name] = r
    finally:
        shutil.rmtree(tmp)
    for k, v in res.items():
        said = ('' if 'differs' not in v else 'outputs identical' if not v['differs'] else
                f"outputs differ: {', '.join(v['differs'])}")
        print(f"{k}: exit {v['exit']}{' TRACEBACK' if v['traceback'] else ''} {said}".rstrip())
    if any(v['exit'] == 2 for v in res.values()):
        return 2
    return 1 if any(v['exit'] or v.get('differs') or v['traceback'] for v in res.values()) else 0


def parse(stdout):
    """{check: (exit, rest)} from --check output."""
    out = {}
    for line in stdout.splitlines():
        name, _, rest = line.partition(': exit ')
        if name in CHECKS:
            code, _, said = rest.partition(' ')
            out[name] = dict(exit=int(code), said=said)
    return out


def build():
    from experiments import claude_a27_07_isolated as a7
    from experiments import claude_l26_04_replay_scope as l4
    for p, h in MODULES.items():
        assert sha256(Path(p).read_bytes()).hexdigest() == h, p
    tracked = set(a7.git('ls-files', 'experiments').decode().split('\n'))
    assert 'experiments/claude_b27_07_replay.py' in tracked, 'git add this module before tracing'
    tmp = Path(tempfile.mkdtemp(prefix='b27-07-')).resolve()
    try:
        t = l4.traced(tmp, 'check', ['experiments.claude_b27_07_replay', '--check'])
        cmds = sorted({' '.join(c) for x in (tmp / 'check.jsonl').read_text().splitlines()
                       for c in json.loads(x)['commands'] if c[:1] == ['git']})
        assert t['exit'] == 0, t['exit']
        files = sorted(set(t['opened']) & tracked)
        revs = t['revisions']
        kinds, blobs = a7.objects(revs)
        head_like = [c for c in cmds if any(a == 'HEAD' or a.startswith('HEAD') for a in c.split()[1:])
                     or c.split()[1] in ('ls-files', 'status', 'log', 'diff')]
        deps = dict(task='B27-07', command='python3 -B -m experiments.claude_b27_07_replay --check', exit=t['exit'],
                    processes=t['processes'], files={f: dict(bytes=Path(f).stat().st_size, blob=a7.blob(f))
                                                     for f in files},
                    count=len(files), bytes=sum(Path(f).stat().st_size for f in files), revisions=revs,
                    objects={k: sum(v == k for v in kinds.values()) for k in ('commit', 'tree', 'blob')},
                    git_commands=len(cmds), git_subcommands=t['git_subcommands'],
                    git_commands_needing_head_or_index=head_like)
        missing_rev = next(r for r in revs if r.endswith(':' + MISSING_LOG))

        def make(where, omit=None):
            work = where / 'checkout'
            for f in files:
                (work / f).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(f, work / f)
            db = where / 'history.git'
            a7.git('init', '--bare', '-q', str(db))
            keep = sorted(o for o in kinds if o != omit)
            a7.git('--git-dir', str(db), 'unpack-objects', '-q',
                   data=a7.git('pack-objects', '--stdout', data=('\n'.join(keep) + '\n').encode()))
            return work, db

        def objects_in(db):
            return sorted(a7.git('--git-dir', str(db), 'cat-file', '--batch-all-objects',
                                 '--batch-check=%(objectname)').decode().split())

        scenarios = {'all declared': None, 'absent table': ('remove', OMIT_TABLE),
                     'changed table': ('change', CHANGE_TABLE), 'missing historical blob': ('blob', None)}
        results = {}
        for label, edit in scenarios.items():
            first = tmp / 'built here' / label
            work, db = make(first, omit=blobs[missing_rev] if edit and edit[0] == 'blob' else None)
            if edit and edit[0] == 'remove':
                (work / edit[1]).unlink()
            elif edit and edit[0] == 'change':
                b = (work / edit[1]).read_bytes()
                assert b.count(b',12.156,') == 1
                (work / edit[1]).write_bytes(b.replace(b',12.156,', b',12.157,'))
            moved = tmp / 'moved elsewhere' / f'{label} (renamed)'
            moved.parent.mkdir(parents=True, exist_ok=True)
            first.rename(moved)
            work, db = moved / 'checkout', moved / 'history.git'
            before, objs = a7.hashes(work), objects_in(db)
            head = subprocess.run(['git', '--git-dir', str(db), 'rev-parse', '--verify', '-q', 'HEAD'],
                                  capture_output=True, text=True).returncode
            env = dict(os.environ, GIT_DIR=str(db), GIT_NO_LAZY_FETCH='1')
            env.pop('PYTHONPATH', None)
            p = subprocess.run([sys.executable, '-B', '-m', 'experiments.claude_b27_07_replay', '--check'],
                               cwd=work, env=env, capture_output=True, text=True)
            results[label] = dict(
                edit={'remove': f'{OMIT_TABLE} removed', 'change': f'{CHANGE_TABLE}: sum 12.156 -> 12.157',
                      'blob': f'blob of {missing_rev} ({blobs[missing_rev]}) left out'}.get(edit[0]) if edit else
                'none',
                files=len(before), objects=len(objs), head_resolves=head == 0, exit=p.returncode,
                traceback='Traceback' in p.stderr, checks=parse(p.stdout),
                input_tree_preserved=a7.hashes(work) == before and objects_in(db) == objs)
            print(label, p.returncode, results[label]['checks'], file=sys.stderr, flush=True)
    finally:
        shutil.rmtree(tmp)
    # the 04:00 review's history control, reproduced unchanged
    hp = subprocess.run([sys.executable, '-B', str(REVIEW / 'history.py')], capture_output=True, text=True)
    control = dict(command=f'python3 -B {REVIEW}/history.py', exit=hp.returncode,
                   history_py_sha256=sha256((REVIEW / 'history.py').read_bytes()).hexdigest(),
                   history_json_sha256=sha256((REVIEW / 'history.json').read_bytes()).hexdigest(),
                   identical_to_history_json=hp.stdout == (REVIEW / 'history.json').read_text())
    return deps, results, control


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python3 -B -m experiments.claude_b27_07_replay')
    ap.add_argument('--check', action='store_true', help='read-only combined reader check')
    a = ap.parse_args(argv)
    if a.check:
        return check()
    deps, results, control = build()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'dependencies.json').write_text(json.dumps(dict(deps, modules=MODULES), indent=1, sort_keys=True) + '\n')
    (OUT / 'results.json').write_text(json.dumps(dict(task='B27-07', modules=MODULES, scenarios=results,
                                                      review_control=control), indent=1, sort_keys=True) + '\n')
    print('dependencies:', deps['count'], 'files,', deps['bytes'], 'B,', len(deps['revisions']), 'references,',
          deps['objects'], '| git commands needing HEAD or an index:', deps['git_commands_needing_head_or_index'])
    for label, r in results.items():
        print(f"## {label}: exit {r['exit']} | HEAD resolves {r['head_resolves']} | preserved "
              f"{r['input_tree_preserved']} | traceback {r['traceback']}")
        for k, v in r['checks'].items():
            print(f"   {k}: exit {v['exit']} {v['said']}")
    print('04:00 control:', control)
    ok = (results['all declared']['exit'] == 0 and all(r['input_tree_preserved'] and not r['traceback']
                                                       for r in results.values())
          and control['identical_to_history_json'] and not deps['git_commands_needing_head_or_index'])
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
