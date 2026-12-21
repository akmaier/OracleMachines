"""D21-03: per-child checker CPU for the K20-22 replay helper, tested with benign placeholder children only.
replay_isolated(certs, name, verifier, timeout): as claude_k20_22_replay_cpu.replay (same command lines, same return
triple), but the checker is started with Popen and reaped with os.wait4(pid), whose rusage covers that child (and any
descendants it reaped) only, so siblings reaped by other threads of the same parent are not charged. Output goes to
temporary files (no pipe reader that could reap the child). With a timeout the child is killed at the deadline and
the verdict is '<kind>:timeout'; the CPU it used until then is still charged. The old helper is imported unchanged.
Controls (placeholder children print their own time.process_time() = user + sys at exit; none runs a SAT worker):
  single        one check burning 0.3 s;
  three         three simultaneous checks (0.2 / 0.5 / 0.8 s) from three threads of one parent;
  sibling       one check (~0.03 s) while the same parent waits for an unrelated child burning 0.6 s (Dec 21 control);
  failing       a check burning 0.2 s that exits 1;
  timeout       a check burning forever, killed after 1.0 s; it writes its process_time to a file every 20 ms.
Each control runs REPEATS times through both helpers (the old one without the timeout, which it lacks). Tolerance for the
new helper: |charged - self| <= 0.03 s + 5 % of self (self from the child's own report; for 'timeout' the last report,
which lags by at most 20 ms, so the bound is 0.05 s + 5 %). The old helper is expected to fail 'three' and 'sibling'.
Run from the repository root: python3 -m experiments.claude_d21_03_child_cpu
Written by Opus (Claude Opus 5.5) for todo.md task D21-03.
"""
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import threading
import time

OUT = Path('experiments/results/d21-03-child-cpu')
REPEATS = 3

BURN = """
import sys, time
from pathlib import Path
secs, code = SECS, CODE
rep = Path(sys.argv[1]).with_suffix('.cpu')
last = 0.0
while secs < 0 or time.process_time() < secs:
    t = time.process_time()
    if t - last > 0.02:
        rep.write_text(repr(t))
        last = t
print(time.process_time())
sys.exit(code)
"""
WAIT_SIGNAL = """
import sys, time
from pathlib import Path
d = Path(sys.argv[1]).parent
(d / 'started').touch()
limit = time.monotonic() + 15
while not (d / 'done').exists():
    if time.monotonic() > limit:
        raise TimeoutError('no signal')
    time.sleep(.005)
print(time.process_time())
"""
SIBLING = """
import time
while time.process_time() < 0.6:
    pass
print(time.process_time())
"""


def replay_isolated(certs, name, verifier='verifier/verify_certificate_v11.py', timeout=None):
    certs = Path(certs)
    c, m = certs / f'{name}.cert.json', certs / f'{name}.model.json'
    if c.exists():
        cmd, kind = [sys.executable, verifier, str(c)], 'cert'
    elif m.exists():
        cmd, kind = [sys.executable, '-c', 'import sys; sys.path.insert(0, "verifier"); import verify_model as VM; ok, why = VM.verify(sys.argv[1]); print(why); sys.exit(0 if ok else 1)', str(m)], 'model'
    else:
        return 'missing', None, None
    with tempfile.TemporaryFile() as fo, tempfile.TemporaryFile() as fe:
        p = subprocess.Popen(cmd, stdout=fo, stderr=fe)
        deadline = None if timeout is None else time.monotonic() + timeout
        killed = False
        while True:
            pid, status, ru = os.wait4(p.pid, 0 if deadline is None else os.WNOHANG)
            if pid:
                break
            if time.monotonic() >= deadline:
                os.kill(p.pid, signal.SIGKILL)
                killed = True
                pid, status, ru = os.wait4(p.pid, 0)
                break
            time.sleep(0.005)
        p.returncode = os.waitstatus_to_exitcode(status)      # reaped here; keep Popen from waiting again
        fo.seek(0)
        out = fo.read().decode(errors='replace')
    cpu = round(ru.ru_utime + ru.ru_stime, 3)
    verdict = 'timeout' if killed else ('ok' if p.returncode == 0 else 'FAIL')
    return f'{kind}:{verdict}', cpu, (out.strip().splitlines() or [''])[-1][:120]


def _dir(tmp, tag):
    d = Path(tmp) / tag
    d.mkdir()
    (d / 'x.cert.json').write_text('{}')
    return d


def _ok(charged, own, slack=0.03):
    return charged is not None and abs(charged - own) <= slack + 0.05 * own


def run_controls(helper, name):
    import experiments.claude_k20_22_replay_cpu as K22
    new = helper == 'new'
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        wait = Path(tmp) / 'wait.py'
        wait.write_text(WAIT_SIGNAL)

        def burn(secs, code):
            f = Path(tmp) / f'burn_{secs}_{code}.py'
            f.write_text(BURN.replace('SECS', repr(float(secs))).replace('CODE', str(code)))
            return f

        def chk(d, script, timeout=None):
            if new:
                return replay_isolated(d, 'x', str(script), timeout=timeout)
            return K22.replay(d, 'x', str(script))                # the K20-22 helper, unchanged

        for rep in range(REPEATS):
            # single
            d = _dir(tmp, f'{name}s{rep}')
            v, cpu, o = chk(d, burn(0.3, 0))
            rows.append(dict(control='single', rep=rep, verdict=v, charged=cpu, self=float(o), ok=v == 'cert:ok' and _ok(cpu, float(o))))
            # three simultaneous
            res = {}

            def one(i, secs):
                dd = _dir(tmp, f'{name}t{rep}_{i}')
                res[i] = (secs, chk(dd, burn(secs, 0)))
            ts = [threading.Thread(target=one, args=(i, s)) for i, s in enumerate((0.2, 0.5, 0.8))]
            [t.start() for t in ts]
            [t.join() for t in ts]
            for i in range(3):
                secs, (v, cpu, o) = res[i]
                rows.append(dict(control='three', rep=rep, child=i, target=secs, verdict=v, charged=cpu, self=float(o),
                                 ok=v == 'cert:ok' and _ok(cpu, float(o))))
            # sibling
            d = _dir(tmp, f'{name}b{rep}')
            sib = []

            def signal_():
                limit = time.monotonic() + 15
                while not (d / 'started').exists() and time.monotonic() < limit:
                    time.sleep(.005)
                sib.append(float(subprocess.check_output([sys.executable, '-c', SIBLING])))
                (d / 'done').touch()
            t = threading.Thread(target=signal_)
            t.start()
            v, cpu, o = chk(d, wait)
            t.join()
            rows.append(dict(control='sibling', rep=rep, verdict=v, charged=cpu, self=float(o), sibling=sib[0],
                             ok=v == 'cert:ok' and _ok(cpu, float(o))))
            # failing
            d = _dir(tmp, f'{name}f{rep}')
            v, cpu, o = chk(d, burn(0.2, 1))
            rows.append(dict(control='failing', rep=rep, verdict=v, charged=cpu, self=float(o), ok=v == 'cert:FAIL' and _ok(cpu, float(o))))
            # timeout (new helper only: the old one has no deadline)
            if new:
                d = _dir(tmp, f'{name}o{rep}')
                v, cpu, o = chk(d, burn(-1, 0), timeout=1.0)
                last = float((d / 'x.cert.cpu').read_text())
                rows.append(dict(control='timeout', rep=rep, verdict=v, charged=cpu, self_last_report=last,
                                 ok=v == 'cert:timeout' and _ok(cpu, last, 0.05) and cpu >= last))
    return rows


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    out = dict(load=round(os.getloadavg()[0], 1), repeats=REPEATS)
    for h in ('new', 'old'):
        rows = run_controls(h, h)
        summ = {}
        for r in rows:
            s = summ.setdefault(r['control'], dict(n=0, within_tolerance=0, max_abs_excess=0.0))
            s['n'] += 1
            s['within_tolerance'] += r['ok']
            own = r.get('self', r.get('self_last_report'))
            s['max_abs_excess'] = round(max(s['max_abs_excess'], abs(r['charged'] - own)), 3)
        out[h] = dict(summary=summ, rows=rows)
        print(h, json.dumps(summ), flush=True)
    (OUT / 'run.json').write_text(json.dumps(out, indent=1) + '\n')


if __name__ == '__main__':
    main()
