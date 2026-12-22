"""J22-10: false confidence from a broken verifier in I22-11's saved omission tests, decided from actual diagnostics.
I22-11 ran H22-11's repository-only check in a full 15-file copy and in 15 one-file omissions; it stored per omission the
outcome class and how many control results changed, not the controls' diagnostics. Here the same copies are rebuilt
(H22-11 and its DEPS unchanged, SCRATCH / PYTHONPATH unset, git init) and the check is run again in each -- only the
existing verifier commands run; no solver. For every negative control (swapped source, omitted proof) and every positive
replay the verifier's exit status, last stdout line and stderr tail are classified:
  accepted              exit 0 and the expected verdict line (H22-11's own rule);
  semantic rejection    the verifier ran to its end and rejected: non-zero exit, no Python traceback, a verdict line;
  checker unavailable   the verifier could not run: ModuleNotFoundError / ImportError, or the script file is missing;
  input missing         the verifier ran and stopped with an exception on an absent input file (No such file, not a .py);
  crash                 a traceback of another kind;
  malformed             anything else (exit 0 without the expected line, empty output, no verdict).
Then per copy: the check process exit, the positive replays, and how many negative controls H22-11 counted as passing
('ok': not accepted) while the checker was in fact unavailable -- the false confidence the review warned about.
Inert responses: stub verifiers in a temporary directory print a clean acceptance, a clean rejection, an import failure,
a crash, an exit-0 garbage line, empty output with exit 1, and exit 0 with nothing; H22-11's verify() (unchanged) parses
them and this classifier must name each.
Output: experiments/results/j22-10-control-diagnostics/diagnostics.json.
Run from the repository root: python3 -m experiments.claude_j22_10_control_diagnostics
Written by Opus (Claude Opus 5.5) for todo.md task J22-10.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from experiments.claude_h22_11_x253_portable import DEPS

OUT = Path('experiments/results/j22-10-control-diagnostics')
I22_11 = Path('experiments/results/i22-11-dependency-omission/omission.json')
UNAVAILABLE = ('ModuleNotFoundError', 'ImportError', 'No module named', "can't open file")


def classify(r, kind):
    err, last, rc = r.get('err') or '', r.get('last') or '', r['rc']
    if r['accepted']:
        return 'accepted'
    if any(s in err for s in UNAVAILABLE) or re.search(r"\.py'(: \[Errno 2\])? No such file or directory|No such file or directory: '[^']*\.py'", err):
        return 'checker unavailable'
    if 'No such file or directory' in err:
        return 'input missing (verifier exception)'      # the verifier ran and stopped on an absent input file
    if 'Traceback' in err or re.search(r'(^|\n)\w*(Error|Exception)\b[^\n]*$', err):
        return 'crash'                     # H22-11 keeps only the last 120 characters of stderr: the exception line, often no 'Traceback'
    if rc != 0 and last:
        return 'semantic rejection'
    return 'malformed'


TMP = re.compile(r"[^\s']*/T/tmp\w+")


def norm(text):
    """temporary directory names vary per run; the diagnostics are kept with them replaced by <tmp>"""
    return TMP.sub('<tmp>', text)


def run_check(root):
    env = {k: v for k, v in os.environ.items() if k not in ('SCRATCH', 'PYTHONPATH')}
    p = subprocess.run([sys.executable, '-m', 'experiments.claude_h22_11_x253_portable', 'check'], cwd=root, capture_output=True, text=True, env=env, timeout=3600)
    try:
        res = json.loads(p.stdout)
    except ValueError:
        res = None
    return p.returncode, p.stderr, res


def assess(name, rc, err, res):
    row = dict(copy=name, check_exit=rc, check_completed=res is not None,
               check_stderr_tail=norm(err.strip().splitlines()[-1][:160]) if err.strip() else '')
    if res is None:
        row.update(positives=None, controls=None, false_confidence=None)
        return row
    pos = [dict(source=e['source'], kind=e['kind'], rc=e['replay']['rc'], last=e['replay']['last'], err_tail=norm(e['replay']['err'])[-100:],
                cls=classify(e['replay'], e['kind'])) for e in res['entries']]
    ctl = [dict(control=c['control'], witness=c['witness'], source_from=c.get('source_from'), counted_ok=c['ok'], rc=c['result']['rc'],
                last=c['result']['last'], err_tail=norm(c['result']['err'])[-100:], cls=classify(c['result'], 'cert' if c['control'] == 'omitted proof' else None))
           for c in res['controls']]
    row.update(positives=pos, controls=ctl,
               positive_classes=dict(Counter(p['cls'] for p in pos)), control_classes=dict(Counter(c['cls'] for c in ctl)),
               controls_counted_ok=sum(c['counted_ok'] for c in ctl), controls_ok_flag=res['controls_ok'], all_replayed_flag=res['all_replayed'],
               false_confidence=sum(c['counted_ok'] and c['cls'] in ('checker unavailable', 'crash', 'malformed') for c in ctl),
               controls_changed_class=None)
    return row


def stubs():
    """inert verifier stand-ins: (name, script body, H22-11 kind, expected class)"""
    return [
        ('clean acceptance (certificate)', 'print("ACCEPT")', 'cert', 'accepted'),
        ('clean acceptance (model)', 'print("None")', 'model', 'accepted'),
        ('clean rejection', 'import sys; print("REJECT: clause 3 not implied"); sys.exit(1)', 'cert', 'semantic rejection'),
        ('import failure', 'import verify_certificate_absent_module', 'cert', 'checker unavailable'),
        ('crash', 'print("checking"); 1/0', 'cert', 'crash'),
        ('verifier script absent', None, 'cert', 'checker unavailable'),
        ('verifier stops on a missing input file', 'open("absent_proof.rup")', 'cert', 'input missing (verifier exception)'),
        ('exit 0, garbage verdict line', 'print("~~~ 0x00 ~~~")', 'cert', 'malformed'),
        ('exit 1, empty output', 'import sys; sys.exit(1)', 'cert', 'malformed'),
        ('exit 0, empty output', 'pass', 'cert', 'malformed'),
    ]


def run_stubs():
    import experiments.claude_h22_11_x253_portable as H
    rows = []
    here = Path.cwd()
    with tempfile.TemporaryDirectory() as tmp:
        for name, body, kind, exp in stubs():
            d = Path(tmp) / str(len(rows))
            (d / 'verifier').mkdir(parents=True)
            (d / 'w.json').write_text('{}')
            if kind == 'cert' and body is not None:
                (d / 'verifier/verify_certificate_v11.py').write_text(body + '\n')
            else:
                (d / 'verifier/verify_model.py').write_text(f'def verify(p):\n    pass\n')
                if exp == 'accepted':
                    (d / 'verifier/verify_model.py').write_text('def verify(p):\n    return True, None\n')
            os.chdir(d)
            try:
                r = H.verify(kind, d / 'w.json')
            finally:
                os.chdir(here)
            got = classify(r, kind)
            rows.append(dict(stub=name, kind=kind, rc=r['rc'], last=r['last'], err_tail=norm(r['err'])[-80:], h22_11_accepted=r['accepted'],
                             counted_as_rejected_by_h22_11=not r['accepted'], expected=exp, observed=got, as_expected=got == exp))
    return rows


def main():
    assert len(DEPS) == 15
    stub_rows = run_stubs()
    assert all(r['as_expected'] for r in stub_rows), [r for r in stub_rows if not r['as_expected']]
    with tempfile.TemporaryDirectory() as tmp:
        def build(name, omit):
            d = Path(tmp) / name
            for p in DEPS:
                if p != omit:
                    (d / p).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(p, d / p)
            subprocess.run(['git', 'init', '-q', str(d)], check=True)
            return d
        def one(arg):
            i, p = arg
            d = build(f'c{i}', p)
            return assess(p or 'full copy', *run_check(d))
        with ThreadPoolExecutor(4) as ex:
            rows = list(ex.map(one, enumerate([None] + DEPS)))
    full = rows[0]
    assert full['control_classes'] == {'semantic rejection': 12, 'input missing (verifier exception)': 3} and full['positive_classes'] == {'accepted': 4}
    assert all(r['check_completed'] or r['copy'] in ('experiments/claude_h22_11_x253_portable.py', 'experiments/claude_d21_14_deposit_portability.py') or r['copy'].startswith('experiments/results/') for r in rows)
    base = [c['cls'] for c in full['controls']]
    for r in rows[1:]:
        if r['controls'] is not None:
            r['controls_changed_class'] = sum(c['cls'] != b for c, b in zip(r['controls'], base))
    saved = {r['omitted']: r for r in json.loads(I22_11.read_bytes())['rows']}
    for r in rows[1:]:
        s = saved[r['copy']]
        r['i22_11_outcome'] = s['outcome']
        r['i22_11_controls_changed'] = s['controls_changed']
        r['i22_11_rc'] = s['rc']
    summ = dict(copies=len(rows), full_copy=dict(positives=full['positive_classes'], controls=full['control_classes']),
                completed_checks=sum(r['check_completed'] for r in rows[1:]),
                per_omission={r['copy']: dict(check_exit=r['check_exit'], completed=r['check_completed'], positives=r.get('positive_classes'),
                                              controls=r.get('control_classes'), controls_counted_ok=r.get('controls_counted_ok'),
                                              false_confidence=r.get('false_confidence'), controls_changed_class=r.get('controls_changed_class'), all_replayed_flag=r.get('all_replayed_flag'),
                                              i22_11_outcome=r['i22_11_outcome'], i22_11_controls_changed=r['i22_11_controls_changed'])
                              for r in rows[1:]},
                omissions_with_false_confidence=sorted(r['copy'] for r in rows[1:] if r.get('false_confidence')),
                negative_controls_counted_ok_while_checker_unavailable=sum(r.get('false_confidence') or 0 for r in rows[1:]),
                false_confidence_also_caught_by_positives=all(r['all_replayed_flag'] is False for r in rows[1:] if r.get('false_confidence')),
                stubs=dict(n=len(stub_rows), as_expected=sum(r['as_expected'] for r in stub_rows),
                           counted_as_rejected_by_h22_11_but_not_semantic=[r['stub'] for r in stub_rows if r['counted_as_rejected_by_h22_11'] and r['observed'] != 'semantic rejection']))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'diagnostics.json').write_text(json.dumps(dict(summary=summ, stubs=stub_rows, copies=rows), indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
