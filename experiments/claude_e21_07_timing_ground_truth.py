"""E21-07: D21-03's per-child timing validated against a controlled ground truth, with inert children only.
Event log: every child is started by one parent (threads), and for each the parent records pid, monotonic start, monotonic
reap time, exit status, os.wait4's rusage (user + sys) and the child's own final process_time (printed; for a killed
child its last 10 ms report in a file). Around each 'checker' interval the parent also records the process-wide
RUSAGE_CHILDREN delta (the K20-22 method).
Scenarios (three repetitions each):
  serial      four children one after another (no overlap);
  overlap     a checker child (0.6 s) while two sibling children (0.1 s, 0.15 s) are started and reaped inside its interval;
  straddle    a sibling (1.2 s) started before and reaped after the checker interval (0.3 s);
  failing     a checker child that burns 0.2 s and exits 3;
  timeout     a checker child that burns forever, killed at 0.5 s;
Statements tested against the log (each true / false per scenario and repetition, tolerance 0.03 s + 5 %):
  S1  wait4(pid) CPU equals that child's own CPU                                     (per-pid attribution)
  S2  the RUSAGE_CHILDREN delta over an interval equals the sum of wait4 CPU of exactly the children reaped inside it
  S3  the RUSAGE_CHILDREN delta equals the checker's own CPU                          (the K20-22 assumption)
  S4  S3 holds whenever no other child is reaped inside the interval                 (when the old method is safe)
  S5  a sibling that is still running at the interval's end contributes nothing to the delta (straddle)
Run from the repository root: python3 -m experiments.claude_e21_07_timing_ground_truth
Written by Opus (Claude Opus 5.5) for todo.md task E21-07.
"""
import json
import os
from pathlib import Path
import resource
import signal
import subprocess
import sys
import tempfile
import threading
import time

OUT = Path('experiments/results/e21-07-timing-ground-truth')
BURN = """
import sys, time
secs, code, rep = float(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
last = 0.0
while secs < 0 or time.process_time() < secs:
    t = time.process_time()
    if t - last > 0.01:
        open(rep, 'w').write(repr(t)); last = t
print(time.process_time()); sys.exit(code)
"""
TOL = lambda a, b, s=0.03: abs(a - b) <= s + 0.05 * max(a, b)


class Log:
    def __init__(self, tmp):
        self.tmp, self.ev, self.lock, self.n = tmp, [], threading.Lock(), 0

    def child(self, label, secs, code=0, timeout=None):
        with self.lock:
            self.n += 1
            rep = str(self.tmp / f'c{self.n}.cpu')
        t0 = time.monotonic()
        with tempfile.TemporaryFile() as fo:
            p = subprocess.Popen([sys.executable, '-c', BURN, str(secs), str(code), rep], stdout=fo)
            killed = False
            while True:
                pid, st, ru = os.wait4(p.pid, os.WNOHANG if timeout else 0)
                if pid:
                    break
                if time.monotonic() - t0 >= timeout:
                    os.kill(p.pid, signal.SIGKILL)
                    killed = True
                    pid, st, ru = os.wait4(p.pid, 0)
                    break
                time.sleep(0.002)
            t1 = time.monotonic()
            p.returncode = os.waitstatus_to_exitcode(st)
            fo.seek(0)
            out = fo.read().decode().strip()
        own = float(out) if out and not killed else float(Path(rep).read_text())
        e = dict(label=label, pid=p.pid, start=t0, reaped=t1, exit=p.returncode, killed=killed, wait4_cpu=ru.ru_utime + ru.ru_stime, own_cpu=own)
        with self.lock:
            self.ev.append(e)
        return e


def interval(log, label, secs, code=0, timeout=None):
    r0 = resource.getrusage(resource.RUSAGE_CHILDREN)
    a = time.monotonic()
    e = log.child(label, secs, code, timeout)
    b = time.monotonic()
    r1 = resource.getrusage(resource.RUSAGE_CHILDREN)
    return dict(checker=e, window=(a, b), delta=r1.ru_utime - r0.ru_utime + r1.ru_stime - r0.ru_stime)


def scenario(name, tmp):
    log = Log(tmp)
    ivs = []
    if name == 'serial':
        for k in range(4):
            ivs.append(interval(log, f'serial{k}', 0.1 + 0.1 * k))
    elif name == 'overlap':
        ts = []

        def sib(s, delay):
            time.sleep(delay)
            log.child(f'sibling{s}', s)
        ts = [threading.Thread(target=sib, args=(0.1, 0.02)), threading.Thread(target=sib, args=(0.15, 0.05))]
        [t.start() for t in ts]
        ivs.append(interval(log, 'checker', 0.6))
        [t.join() for t in ts]
    elif name == 'straddle':
        t = threading.Thread(target=lambda: log.child('sibling_long', 1.2))
        t.start()
        time.sleep(0.05)
        ivs.append(interval(log, 'checker', 0.3))
        t.join()
    elif name == 'failing':
        ivs.append(interval(log, 'checker_fail', 0.2, code=3))
    elif name == 'timeout':
        ivs.append(interval(log, 'checker_timeout', -1, timeout=0.5))
    res = []
    for iv in ivs:
        a, b = iv['window']
        inside = [e for e in log.ev if a <= e['reaped'] <= b]
        c = iv['checker']
        others = [e for e in inside if e['pid'] != c['pid']]
        res.append(dict(checker=c['label'], exit=c['exit'], killed=c['killed'], own=round(c['own_cpu'], 4), wait4=round(c['wait4_cpu'], 4),
                        delta=round(iv['delta'], 4), reaped_inside=[e['label'] for e in inside],
                        S1=TOL(c['wait4_cpu'], c['own_cpu']) and (not c['killed'] or c['wait4_cpu'] >= c['own_cpu'] - 0.001),
                        S2=TOL(iv['delta'], sum(e['wait4_cpu'] for e in inside)),
                        S3=TOL(iv['delta'], c['wait4_cpu']),
                        S4=(TOL(iv['delta'], c['wait4_cpu']) if not others else None),
                        S5=(TOL(iv['delta'], sum(e['wait4_cpu'] for e in inside)) and not any(e['label'] == 'sibling_long' for e in inside))
                        if name == 'straddle' else None))
    return dict(events=[{k: (round(v, 4) if isinstance(v, float) else v) for k, v in e.items()} for e in log.ev], intervals=res)


def main():
    out = dict(load=round(os.getloadavg()[0], 2), scenarios={})
    with tempfile.TemporaryDirectory() as tmp:
        for name in ('serial', 'overlap', 'straddle', 'failing', 'timeout'):
            reps = []
            for r in range(3):
                d = Path(tmp) / f'{name}{r}'
                d.mkdir()
                reps.append(scenario(name, d))
            out['scenarios'][name] = reps
    tab = {}
    for name, reps in out['scenarios'].items():
        ivs = [iv for rep in reps for iv in rep['intervals']]
        tab[name] = {s: (sum(iv[s] is True for iv in ivs), sum(iv[s] is not None for iv in ivs)) for s in ('S1', 'S2', 'S3', 'S4', 'S5')}
    out['statements'] = tab
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'run.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps(tab, indent=1))


if __name__ == '__main__':
    main()
