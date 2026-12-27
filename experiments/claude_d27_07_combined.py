"""D27-07: the revised checker (D27-02) tested in isolation with combined field, file and disagreement controls.
Each case is a moved copy built from exactly the 158 files and 53 history objects of D27-02's traced manifest
(experiments/results/d27-02-types/manifest.json; every file is checked against its recorded blob first), with no HEAD
and no index, renamed and moved under another parent after it is built. D27-02 --check runs in each copy; the tree is
hashed before and after.
Edits (each applied only on the copy):
  field         b27-06-receipts/summary.json levels[2].kept.SAT set to null
  file          c27-04-selected/summary.json removed
  disagreement  c27-06-scope/summary.json joint_receipt_and_clean_exit_by_call 0 -> 1 (a valid count)
  saved absent  c27-08-report/report.md (the saved report) removed
  saved edited  c27-08-report/report.md: the checked-originals total 312 -> 313
Cases: complete; field + file; field + disagreement; file + disagreement; all three; file + saved absent; field
alone; field + saved edited; file alone. For each, every check and field status that the edits require is listed in EXPECT and
looked for in the output, and the final exit is compared. A required status that does not appear is lost. When two
cases that differ by an edit give identical output, the edit is invisible; the pair is kept as a minimal failure
example (the edit and both outputs). The smallest cases in which a required status is lost or the exit differs
from the exit rule are kept as well. The module exits 0 when every copy ran isolated (no HEAD, no index, tree and
objects unchanged, empty stderr); the findings are recorded, not hidden.
Outputs: experiments/results/d27-07-combined/{cases.json, minimal_failure.json}
Run from the repository root with Git history available:
  python3 -B -m experiments.claude_d27_07_combined      (eight isolated copies, about 12 min)
Written by Opus (Claude Opus 5.5) for todo.md task D27-07.
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

MODULES = {'experiments/claude_d27_02_types.py': 'ead4a981bbdaa68af556a3a4bdc35d345fed091240fd0378b40fff6f2bb589ed',
           'experiments/claude_a27_07_isolated.py': '2c14cdd71dfc531a7a0bf75ac74e8c207707349639387ad764a2582c3e92e2cb'}
R = Path('experiments/results')
OUT = R / 'd27-07-combined'
MANIFEST = R / 'd27-02-types' / 'manifest.json'
MANIFEST_SHA = '61a012586e93eaa87d901fcd6ed29bb5f28f487fe73438a6f6bf89eb0037aeb0'
B6, S4, S6, C8 = (R / 'b27-06-receipts/summary.json', R / 'c27-04-selected/summary.json',
                  R / 'c27-06-scope/summary.json', R / 'c27-08-report/report.md')
S4_FIELDS = [f'{n}.{f}' for n in ('one_anywhere', 'repeats_anywhere', 'one_selected', 'elsewhere', 'repeats_selected',
                                  'selected_no_arm', 'arm_dropped_failure') for f in ('total', 'SAT', 'UNSAT')] + [
    'arm_sensitive.value']


def jedit(path, fn):
    d = json.loads(path.read_text())
    fn(d)
    path.write_text(json.dumps(d, indent=1, sort_keys=True) + '\n')


EDITS = {
    'field': lambda w: jedit(w / B6, lambda d: d['levels'][2]['kept'].update(SAT=None)),
    'file': lambda w: (w / S4).unlink(),
    'disagreement': lambda w: jedit(w / S6, lambda d: d.update(joint_receipt_and_clean_exit_by_call=1)),
    'saved absent': lambda w: (w / C8).unlink(),
    'saved edited': lambda w: (w / C8).write_text((w / C8).read_text().replace(
        '| checked originals | 312 | 169 | 143 |', '| checked originals | 313 | 169 | 143 |')),
}
# required lines (prefix match) per edit; check names as D27-02 prints them
REQ = {
    'field': ['combined: exit 1',
              '   same_call.SAT: null (structural error)', '   same_call.UNSAT: split unusable (structural error)'],
    'file': ['C27-04 selected group: missing input'] + [f'   {f}: missing file (missing input)' for f in S4_FIELDS],
    'disagreement': ['C27-06 exit and receipt scope: disagreement'],
    'saved absent': ['saved C27-08 report.md absent'],
    'saved edited': ['saved C27-08 report.md differs'],
}
OK_CHECKS = {'C27-04 selected group': 'file', 'C27-05 record lists': None, 'C27-06 exit and receipt scope': 'disagreement'}
CASES = {
    'complete': (),
    'field + file': ('field', 'file'),
    'field + disagreement': ('field', 'disagreement'),
    'file + disagreement': ('file', 'disagreement'),
    'field + file + disagreement': ('field', 'file', 'disagreement'),
    'file + saved absent': ('file', 'saved absent'),
    'field alone': ('field',),
    'field + saved edited': ('field', 'saved edited'),
    'file alone': ('file',),
}


def expected(edits):
    lines = [x for e in edits for x in REQ[e]]
    for name, e in OK_CHECKS.items():
        if e not in edits:
            lines.append(f'{name}: ok')
    if 'field' not in edits:
        lines.append('combined: exit 0')
    compact = ('structural error' if 'field' in edits else
               'disagreement' if {'disagreement', 'saved edited'} & set(edits) else
               'missing input' if {'file', 'saved absent'} & set(edits) else 'ok')
    lines.append(f'compact report: {compact}')
    code = 1 if {'field', 'disagreement', 'saved edited'} & set(edits) else 2 if edits else 0
    lines.append(f'D27-02 final status: exit {code}')
    return lines, code


def main():
    from experiments import claude_a27_07_isolated as a7
    bad = [p for p, h in MODULES.items() if sha256(Path(p).read_bytes()).hexdigest() != h]
    assert not bad and sha256(MANIFEST.read_bytes()).hexdigest() == MANIFEST_SHA, bad
    m = json.loads(MANIFEST.read_text())
    files = sorted(m['files'])
    assert len(files) == 158 and all(a7.blob(f) == m['files'][f]['blob'] for f in files)
    kinds, _ = a7.objects(m['revisions'])
    assert {k: sum(v == k for v in kinds.values()) for k in ('commit', 'tree', 'blob')} == m['objects']
    res = {}
    tmp = Path(tempfile.mkdtemp(prefix='d27-07-')).resolve()
    try:
        for n, (case, edits) in enumerate(CASES.items()):
            first = tmp / 'built here' / str(n)
            work = first / 'checkout'
            for f in files:
                (work / f).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(f, work / f)
            for e in edits:
                EDITS[e](work)
            db = first / 'history.git'
            a7.git('init', '--bare', '-q', str(db))
            a7.git('--git-dir', str(db), 'unpack-objects', '-q',
                   data=a7.git('pack-objects', '--stdout', data=('\n'.join(sorted(kinds)) + '\n').encode()))
            moved = tmp / 'moved elsewhere' / f'copy {n} (renamed)'
            moved.parent.mkdir(parents=True, exist_ok=True)
            first.rename(moved)
            work, db = moved / 'checkout', moved / 'history.git'
            env = {k: v for k, v in os.environ.items() if not k.startswith(('GIT_', 'PYTHON'))}
            env.update(GIT_DIR=str(db), GIT_NO_LAZY_FETCH='1')
            head = subprocess.run(['git', 'rev-parse', '--verify', '--quiet', 'HEAD'], cwd=work, env=env,
                                  capture_output=True).returncode == 0
            before = a7.hashes(work)
            objs_before = a7.git('--git-dir', str(db), 'cat-file', '--batch-all-objects',
                                 '--batch-check=%(objectname)').decode()
            p = subprocess.run([sys.executable, '-B', '-m', 'experiments.claude_d27_02_types', '--check'], cwd=work,
                               env=env, capture_output=True, text=True)
            lines = p.stdout.splitlines()
            need, code = expected(edits)
            lost = [x for x in need if not any(y.startswith(x) or (x.startswith('saved') and x in y) for y in lines)]
            res[case] = dict(edits=list(edits), exit=p.returncode, expected_exit=code, required=need, lost=lost,
                             head_resolves=head, index_exists=(db / 'index').exists(),
                             stderr_empty=not p.stderr.strip(), traceback='Traceback' in p.stderr,
                             input_tree_preserved=a7.hashes(work) == before,
                             objects_preserved=a7.git('--git-dir', str(db), 'cat-file', '--batch-all-objects',
                                                      '--batch-check=%(objectname)').decode() == objs_before,
                             output=lines)
            print(case, p.returncode, 'lost', lost, file=sys.stderr, flush=True)
    finally:
        shutil.rmtree(tmp)
    # an edit is invisible when adding it to a case leaves the output unchanged
    invisible = []
    for a, b in (('field alone', 'field + saved edited'),):
        if res[a]['output'] == res[b]['output'] and res[a]['exit'] == res[b]['exit']:
            invisible.append(dict(
                without=a, with_=b, edit='c27-08-report/report.md: "| checked originals | 312 | 169 | 143 |" -> '
                                       '"| checked originals | 313 | 169 | 143 |"', exit=res[a]['exit'],
                identical_output=res[a]['output']))
    for r in res.values():
        r['isolated_and_clean'] = (r['stderr_empty'] and not r['traceback'] and r['input_tree_preserved']
                                   and r['objects_preserved'] and not r['head_resolves'] and not r['index_exists'])
        r['ok'] = r['isolated_and_clean'] and r['exit'] == r['expected_exit'] and not r['lost']
    # the smallest cases (fewest edits) in which a required status is lost or the exit is wrong
    failing = [c for c, r in res.items() if not r['ok'] and r['isolated_and_clean']]
    fewest = min((len(res[c]['edits']) for c in failing), default=0)
    lost_cases = [dict(case=c, edits=res[c]['edits'], exit=res[c]['exit'], expected_exit=res[c]['expected_exit'],
                       lost=res[c]['lost'], output=res[c]['output']) for c in failing if len(res[c]['edits']) == fewest]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'cases.json').write_text(json.dumps(dict(task='D27-07', manifest=str(MANIFEST), manifest_sha256=MANIFEST_SHA,
                                                    files=len(files), objects=m['objects'], modules=MODULES,
                                                    cases=res), indent=1, sort_keys=True) + '\n')
    (OUT / 'minimal_failure.json').write_text(json.dumps(dict(task='D27-07', invisible_edits=invisible,
                                                              lost_status=lost_cases), indent=1, sort_keys=True)
                                              + '\n')
    for case, r in res.items():
        print('OK ' if r['ok'] else 'BAD', case, '| exit', r['exit'], '(expected', r['expected_exit'], ') | lost',
              r['lost'])
        for x in r['output']:
            if x.startswith(('compact report', '   ', 'C27-04', 'C27-05', 'C27-06', 'missing input:', 'structural',
                             'disagreement:', 'failure:', 'D27-02 final')) and not x.startswith('    '):
                print('   ', x[:200])
    print('invisible edits:', [(i['without'], i['with_']) for i in invisible])
    print('smallest cases with a lost status or wrong exit:', [c['case'] for c in lost_cases])
    # exit 0 when every copy ran isolated and clean; findings are recorded, not hidden
    return 0 if all(r['isolated_and_clean'] for r in res.values()) else 1


if __name__ == '__main__':
    sys.exit(main())
