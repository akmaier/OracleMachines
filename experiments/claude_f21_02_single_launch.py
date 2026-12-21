"""F21-02: E21-03's replay wrapper without its second process. E21-03 classified a failing check by launching the checker a
SECOND time (_stderr) to read its stderr; here the one and only launch captures stdout and stderr (temporary files, no
pipe reader that could reap the child) and is reaped with os.wait4 under one deadline. E21-03's module is not edited;
its missing-file handling (absent object, digest failure, absent sidecar -> no launch) is reused unchanged by calling
its pre-launch checks, so only the launch / classification differs.
check_once(cmd, timeout) -> outcome, detail, child CPU, launches
  accepted           exit 0
  checker rejection  exit != 0, no traceback in stderr, not killed by a signal
  checker crash      exit != 0 with a Python traceback in stderr
  signal             terminated by a signal it did not receive from the wrapper (e.g. SIGSEGV / SIGABRT)
  timeout            killed by the wrapper at the deadline
Every launch goes through one counter (subprocess.Popen is wrapped), so a test can prove one launch per check.
Fixtures (inert scripts used as the 'verifier'): success, rejection (prints REJECT, exit 1), exception (raises), signal
(os.kill(os.getpid(), SIGABRT)), timeout (sleep loop, 0.5 s deadline); plus the D21-02 positives (90 units, real v11 /
verify_model) and E21-03's missing-sidecar control (must stay 'missing file' with 0 launches).
Run from the repository root: python3 -m experiments.claude_f21_02_single_launch
Written by Opus (Claude Opus 5.5) for todo.md task F21-02.
"""
import contextlib
import io
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time

OUT = Path('experiments/results/f21-02-single-launch')
LAUNCHES = [0]
_Popen = subprocess.Popen


class CountingPopen(_Popen):
    def __init__(self, *a, **k):
        LAUNCHES[0] += 1
        super().__init__(*a, **k)


def check_once(cmd, timeout=600.0):
    n0 = LAUNCHES[0]
    with tempfile.TemporaryFile() as fo, tempfile.TemporaryFile() as fe:
        p = CountingPopen(cmd, stdout=fo, stderr=fe)
        t0 = time.monotonic()
        killed = False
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
        p.returncode = os.waitstatus_to_exitcode(st)
        fo.seek(0)
        fe.seek(0)
        out, err = fo.read().decode(errors='replace'), fe.read().decode(errors='replace')
    cpu = round(ru.ru_utime + ru.ru_stime, 3)
    last = lambda s: (s.strip().splitlines() or [''])[-1][:140]
    if killed:
        res = ('timeout', f'killed at {timeout} s')
    elif p.returncode == 0:
        res = ('accepted', last(out))
    elif os.WIFSIGNALED(st):
        res = ('signal', f'terminated by signal {os.WTERMSIG(st)}')
    elif 'Traceback' in err:
        res = ('checker crash', last(err))
    else:
        res = ('checker rejection', last(out) or last(err))
    return res[0], res[1], cpu, LAUNCHES[0] - n0


def replay_unit(u, objs, d, timeout=600.0):
    """E21-03's pre-launch handling unchanged, then exactly one launch."""
    import experiments.claude_d20_05_replay_index as replay
    import experiments.claude_e21_03_replay_wrapper as E03
    for f in u['files'].values():
        if not (objs / f['sha256']).is_file():
            return 'missing file', f"object {f['sha256'][:12]} absent", None, 0
    try:
        replay.materialise(u, objs, d)
    except ValueError as e:
        return 'digest failure', str(e)[:120], None, 0
    tag, wit = u['tag'], u['witness']
    if wit == 'cert.json':
        try:
            cert = json.loads((d / f'{tag}.cert.json').read_bytes())
        except ValueError:
            cert = None
        if isinstance(cert, dict):
            for k in E03.SIDE:
                v = cert.get(k)
                if isinstance(v, str) and v and Path(v).name == v and not (d / v).is_file():
                    return 'missing file', f'sidecar {k}={v} absent (unavailable; checker not run)', None, 0
        cmd = [sys.executable, 'verifier/verify_certificate_v11.py', str(d / f'{tag}.cert.json')]
    else:
        cmd = [sys.executable, '-c', 'import sys; sys.path.insert(0, "verifier"); import verify_model as VM; ok, why = VM.verify(sys.argv[1]); print(why); sys.exit(0 if ok else 1)',
               str(d / f'{tag}.model.json')]
    return check_once(cmd, timeout)


FIX = {
    'success': ('print("ACCEPT")', 'accepted', 10.0),
    'rejection': ('import sys; print("REJECT: fixture"); sys.exit(1)', 'checker rejection', 10.0),
    'exception': ('raise RuntimeError("fixture exception")', 'checker crash', 10.0),
    'signal': ('import os, signal; os.kill(os.getpid(), signal.SIGABRT)', 'signal', 10.0),
    'timeout': ('import time\nwhile True: time.sleep(0.01)', 'timeout', 0.5),
}


def main():
    subprocess.Popen = CountingPopen                 # every launch in this process is counted
    import experiments.claude_d21_02_validate as D02
    res = dict(fixtures={}, positives=None, missing_sidecar=None)
    for name, (code, expect, to) in FIX.items():
        o, det, cpu, n = check_once([sys.executable, '-c', code], to)
        res['fixtures'][name] = dict(outcome=o, expected=expect, detail=det, launches=n, ok=o == expect and n == 1)
    vs = D02.load_saved()
    idx = json.loads(Path('experiments/results/d20-05-replay-index/index.json').read_text())
    units = idx['units']
    with tempfile.TemporaryDirectory() as work:
        work = Path(work)
        objs = work / 'objects'
        objs.mkdir()
        with contextlib.redirect_stdout(io.StringIO()):
            vs.restore(objs, {f['sha256'] for u in units for f in u['files'].values()})
        D02.extract(Path('experiments/results/d21-01-deposit/objects.tar.gz'), json.loads(Path('experiments/results/d21-01-deposit/manifest.json').read_text()), objs)
        cache, outs, launches = {}, [], 0
        for u in units:
            key = tuple(sorted((r, f['sha256']) for r, f in u['files'].items())) + ((u['source_tracked']['sha256'],) if u.get('source_tracked') else ())
            if key not in cache:
                d = work / f'u{len(cache)}'
                d.mkdir()
                cache[key] = replay_unit(u, objs, d)
                launches += cache[key][3]
            outs.append(cache[key][0])
        res['positives'] = dict(units=len(units), distinct_checks=len(cache), accepted=outs.count('accepted'), launches=launches,
                                one_launch_per_check=launches == len(cache))
        r1901 = next(u for u in units if 'rup' in u['files'])
        d = work / 'side'
        d.mkdir()
        o = replay_unit(dict(r1901, files={k: v for k, v in r1901['files'].items() if k != 'rup'}), objs, d)
        res['missing_sidecar'] = dict(outcome=o[0], detail=o[1], launches=o[3], ok=o[0] == 'missing file' and o[3] == 0)
    res['all_ok'] = all(v['ok'] for v in res['fixtures'].values()) and res['positives']['one_launch_per_check'] and \
        res['positives']['accepted'] == 90 and res['missing_sidecar']['ok']
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'run.json').write_text(json.dumps(res, indent=1) + '\n')
    print(json.dumps(res, indent=1))
    assert res['all_ok']


if __name__ == '__main__':
    main()
