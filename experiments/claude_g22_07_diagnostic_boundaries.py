"""G22-07: F21-02's diagnostic boundaries on inert children, and a stated exit convention that keeps process failures
apart from semantic rejection.
F21-02's check_once (unchanged, imported) classifies: exit 0 -> accepted; killed by the wrapper -> timeout; signal ->
signal; exit != 0 with 'Traceback' anywhere in stderr -> checker crash; any other exit != 0 -> checker rejection.
The checkers it launches have these conventions (read from their source):
  v11            stdout last line 'ACCEPT', exit 0  |  'REJECT: <why>', exit 1          (verify_certificate_v11.py, end)
  verify_model   (F21-02's -c wrapper) prints VM.verify's reason: 'None', exit 0  |  '<why>', exit 1
  Python itself  uncaught exception: traceback on stderr, exit 1; sys.exit('msg'): msg on stderr, exit 1;
                 invalid invocation (missing script, bad option): message on stderr, exit 2; signal: negative status.
Supported convention (strict(), defined here; F21-02 is not edited):
  accepted            exit 0 AND stdout's last line is the checker's acceptance line ('ACCEPT' / 'None')
  semantic rejection  exit 1 AND stdout's last line is a verdict (v11: starts 'REJECT:'; model: non-empty, not 'None')
                      AND stderr carries no Python traceback header (a line starting 'Traceback (most recent call last):')
  checker crash       a traceback header on stderr (any exit != 0)
  invalid invocation  exit 2 with empty stdout, or the launch itself failed (OSError from Popen)
  signal / timeout    as F21-02
  process failure     everything else: exit 0 or 1 without a verdict line, unconventional exit codes, stderr-only
                      messages -- never counted as a rejection
Fixtures (inert children: python -c code, or a missing script / executable) are run once each through F21-02's
check_once and once through this module's single-launch capture with strict(); real-checker controls: verify_model on a
valid model, on a falsified model and on a model with a wrong cnf hash; v11 on a JSON file that is not a certificate.
Output: experiments/results/g22-07-diagnostic-boundaries/run.json.
Run from the repository root: python3 -m experiments.claude_g22_07_diagnostic_boundaries
Written by Opus (Claude Opus 5.5) for todo.md task G22-07.
"""
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile
import time

OUT = Path('experiments/results/g22-07-diagnostic-boundaries')
TB = re.compile(r'^Traceback \(most recent call last\):', re.M)
PY = sys.executable
MODEL = 'import sys; sys.path.insert(0, "verifier"); import verify_model as VM; ok, why = VM.verify(sys.argv[1]); print(why); sys.exit(0 if ok else 1)'


def capture(cmd, timeout):
    """One launch, stdout / stderr to temporary files, reaped with os.wait4 under one deadline (F21-02's mechanism)."""
    with tempfile.TemporaryFile() as fo, tempfile.TemporaryFile() as fe:
        try:
            p = subprocess.Popen(cmd, stdout=fo, stderr=fe)
        except OSError as e:
            return dict(launch_error=f'{type(e).__name__}: {e}'[:160])
        t0, killed = time.monotonic(), False
        while True:
            pid, st, ru = os.wait4(p.pid, os.WNOHANG)
            if pid:
                break
            if time.monotonic() - t0 >= timeout:
                os.kill(p.pid, signal.SIGKILL)
                killed = True
                pid, st, ru = os.wait4(p.pid, 0)
                break
            time.sleep(0.002)
        fo.seek(0)
        fe.seek(0)
        return dict(status=st, exit=os.waitstatus_to_exitcode(st), killed=killed,
                    out=fo.read().decode(errors='replace'), err=fe.read().decode(errors='replace'))


def strict(c, kind):
    if 'launch_error' in c:
        return 'invalid invocation', c['launch_error']
    last = (c['out'].strip().splitlines() or [''])[-1]
    if c['killed']:
        return 'timeout', 'killed at the deadline'
    if os.WIFSIGNALED(c['status']):
        return 'signal', f'signal {os.WTERMSIG(c["status"])}'
    if TB.search(c['err']):
        return 'checker crash', (c['err'].strip().splitlines() or [''])[-1][:120]
    acc = 'ACCEPT' if kind == 'v11' else 'None'
    if c['exit'] == 0:
        return ('accepted', last) if last == acc else ('process failure', f'exit 0 without the acceptance line ({last!r})')
    if c['exit'] == 1:
        verdict = last.startswith('REJECT:') if kind == 'v11' else (last != '' and last != 'None')
        if verdict:
            return 'semantic rejection', last[:120]
        return 'process failure', 'exit 1 without a verdict line' + (f' (stderr: {c["err"].strip()[:80]!r})' if c['err'].strip() else '')
    if c['exit'] == 2 and not c['out'].strip():
        return 'invalid invocation', c['err'].strip()[:120]
    return 'process failure', f'exit {c["exit"]}'


def fixtures():
    nope = '/nonexistent/g22-07/checker.py'
    return [
        # name, command, checker kind for strict(), intended category, timeout
        ('accept v11-style', [PY, '-c', 'print("ACCEPT")'], 'v11', 'accepted', 10),
        ('accept model-style', [PY, '-c', 'print(None)'], 'model', 'accepted', 10),
        ('exit 0 without output', [PY, '-c', 'pass'], 'v11', 'process failure', 10),
        ('exit 1 without output', [PY, '-c', 'import sys; sys.exit(1)'], 'v11', 'process failure', 10),
        ('rejection v11-style', [PY, '-c', 'import sys; print("REJECT: step 3 not RUP"); sys.exit(1)'], 'v11', 'semantic rejection', 10),
        ('rejection model-style', [PY, '-c', 'import sys; print("clause 3 falsified"); sys.exit(1)'], 'model', 'semantic rejection', 10),
        ('rejection naming Traceback on stdout', [PY, '-c', 'import sys; print("REJECT: Traceback of step 3 is not a resolution chain"); sys.exit(1)'], 'v11', 'semantic rejection', 10),
        ('rejection with Traceback word on stderr', [PY, '-c', 'import sys; print("REJECT: step 3 not RUP"); print("note: Traceback field ignored", file=sys.stderr); sys.exit(1)'], 'v11', 'semantic rejection', 10),
        ('exception', [PY, '-c', 'raise RuntimeError("fixture exception")'], 'v11', 'checker crash', 10),
        ('exception after a REJECT line', [PY, '-c', 'print("REJECT: partial"); raise ValueError("late failure")'], 'v11', 'checker crash', 10),
        ('sys.exit with message', [PY, '-c', 'import sys; sys.exit("fatal: cannot read proof")'], 'v11', 'process failure', 10),
        ('stderr message, exit 1', [PY, '-c', 'import sys; print("cannot open input", file=sys.stderr); sys.exit(1)'], 'v11', 'process failure', 10),
        ('unconventional exit 3', [PY, '-c', 'import os; os._exit(3)'], 'v11', 'process failure', 10),
        ('invalid invocation: missing script', [PY, nope], 'v11', 'invalid invocation', 10),
        ('invalid invocation: bad option', [PY, '-Z', '-c', 'print("ACCEPT")'], 'v11', 'invalid invocation', 10),
        ('invalid invocation: missing executable', ['/nonexistent/g22-07/python'], 'v11', 'invalid invocation', 10),
        ('signal SIGABRT', [PY, '-c', 'import os, signal; os.kill(os.getpid(), signal.SIGABRT)'], 'v11', 'signal', 10),
        ('signal SIGSEGV', [PY, '-c', 'import os, signal; os.kill(os.getpid(), signal.SIGSEGV)'], 'v11', 'signal', 10),
        ('signal SIGTERM', [PY, '-c', 'import os, signal; os.kill(os.getpid(), signal.SIGTERM)'], 'v11', 'signal', 10),
        ('timeout', [PY, '-c', 'import time\nwhile True: time.sleep(0.01)'], 'v11', 'timeout', 0.5),
    ]


def real_controls(tmp):
    """Real checkers on tiny inert inputs: v11 and verify_model, unchanged."""
    from hashlib import sha256
    cnf = b'p cnf 2 2\n1 2 0\n-1 0\n'
    h = sha256(cnf).hexdigest()

    def mk(n, d):                                    # verify_model reads <stem>.cnf next to <stem>.model.json
        (tmp / n).write_text(json.dumps(d))
        if n.endswith('.model.json'):
            (tmp / (n[:-len('.model.json')] + '.cnf')).write_bytes(cnf)
        return str(tmp / n)
    good = mk('good.model.json', dict(format='oracle-model-1', cnf_sha256=h, true=[2]))
    bad = mk('bad.model.json', dict(format='oracle-model-1', cnf_sha256=h, true=[1, 2]))
    wrong = mk('wrong.model.json', dict(format='oracle-model-1', cnf_sha256='0' * 64, true=[2]))
    notcert = mk('x.cert.json', dict(hello='world'))
    m = lambda p: [PY, '-c', MODEL, p]
    return [('verify_model: valid model', m(good), 'model', 'accepted', 60),
            ('verify_model: falsified clause', m(bad), 'model', 'semantic rejection', 60),
            ('verify_model: wrong cnf hash', m(wrong), 'model', 'semantic rejection', 60),
            ('v11: JSON that is not a certificate', [PY, 'verifier/verify_certificate_v11.py', notcert], 'v11', None, 60)]


def main():
    import experiments.claude_f21_02_single_launch as F02
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for name, cmd, kind, intended, to in fixtures() + real_controls(Path(tmp)):
            try:
                o, det, _, n = F02.check_once(cmd, to)
                f = dict(outcome=o, detail=det, launches=n)
            except OSError as e:
                f = dict(outcome='exception escaped check_once', detail=f'{type(e).__name__}: {e}'[:160], launches=None)
            c = capture(cmd, to)
            s, sd = strict(c, kind)
            rows.append(dict(fixture=name, intended=intended, f21_02=f, strict=dict(outcome=s, detail=sd),
                             raw=dict((k, c[k]) for k in ('exit', 'killed') if k in c) | dict(stdout_last=(c.get('out', '').strip().splitlines() or [''])[-1][:100],
                                                                                              stderr_last=(c.get('err', '').strip().splitlines() or [''])[-1][:100])))
    sem = {'semantic rejection', 'checker rejection'}
    for r in rows:
        if r['intended'] is None:
            r['intended'] = r['strict']['outcome']                  # a real-checker control: observed, reported as such
        f = r['f21_02']['outcome']
        r['f21_02_counts_as_rejection'] = f == 'checker rejection'
        r['f21_02_mislabel'] = (f == 'checker rejection') != (r['intended'] == 'semantic rejection') or \
            (f == 'checker crash') != (r['intended'] == 'checker crash') or \
            (f == 'accepted') != (r['intended'] == 'accepted')
        r['strict_ok'] = r['strict']['outcome'] == r['intended']
    summ = dict(fixtures=len(rows), strict_matches_intended=sum(r['strict_ok'] for r in rows),
                f21_02_mislabels=[r['fixture'] for r in rows if r['f21_02_mislabel']],
                process_failures_f21_02_calls_rejection=[r['fixture'] for r in rows if r['f21_02_counts_as_rejection'] and r['intended'] not in sem],
                rejections_f21_02_calls_crash=[r['fixture'] for r in rows if r['f21_02']['outcome'] == 'checker crash' and r['intended'] == 'semantic rejection'],
                accepted_without_verdict=[r['fixture'] for r in rows if r['f21_02']['outcome'] == 'accepted' and r['intended'] != 'accepted'])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summ, rows=rows), indent=1) + '\n')
    print(json.dumps(summ, indent=1))
    for r in rows:
        print(f"{r['fixture'][:44]:44s} intended={r['intended']:18s} F21-02={r['f21_02']['outcome']:28s} strict={r['strict']['outcome']}")


if __name__ == '__main__':
    main()
