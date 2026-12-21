"""E21-03: a replay wrapper with explicit outcomes; the frozen D20 reader (claude_d20_05_replay_index) is imported and
left unchanged.
replay_unit(u, objs, d, timeout) returns (outcome, detail), outcome one of
  'accepted'           the checker exited 0;
  'missing file'       an indexed object (or tracked source) is absent, or a sidecar the witness names (proof /
                       cases_file / lines_file) is absent after materialisation -- reported as unavailable, the checker
                       is never started, so there is neither an acceptance nor a traceback;
  'digest failure'     an object's bytes do not hash to its indexed digest (D20 reader's materialise ValueError);
  'checker rejection'  the checker exited non-zero without a Python traceback;
  'checker crash'      the checker exited non-zero with a traceback;
  'timeout'            the checker was killed at the deadline (D21-03's replay_isolated, per-child CPU).
Run on: all 90 D21-02 units (objects = the ten tracked recoveries + the D21-01 bundle, as D21-02) and five controls:
  missing sidecar   R19-01's rup proof removed from the unit (D20-05's own control) -> missing file
  missing object    one indexed object deleted from the object directory -> missing file
  digest failure    one bit flipped in a certificate object -> digest failure
  checker rejection a SAT model with its first true variable flipped to false (source untouched; falsifies a clause
                    for this unit's model, checked) -> checker rejection
  checker crash     a certificate whose JSON is a list (cnf hash untouched) -> v11 raises -> checker crash
  timeout           a large certificate checked with a 0.05 s deadline -> timeout
Run from the repository root: python3 -m experiments.claude_e21_03_replay_wrapper
Written by Opus (Claude Opus 5.5) for todo.md task E21-03.
"""
from collections import Counter
import contextlib
import io
import json
from pathlib import Path
import re
import shutil
import tempfile

OUT = Path('experiments/results/e21-03-replay-wrapper')
SIDE = ('proof', 'cases_file', 'lines_file')


def replay_unit(u, objs, d, timeout=600.0):
    import experiments.claude_d20_05_replay_index as replay
    import experiments.claude_d21_03_child_cpu as D03
    for f in u['files'].values():
        if not (objs / f['sha256']).is_file():
            return 'missing file', f"object {f['sha256'][:12]} absent"
    if u.get('source_tracked') and not Path(u['source_tracked']['path']).is_file():
        return 'missing file', 'tracked source absent'
    try:
        replay.materialise(u, objs, d)
    except ValueError as e:
        return 'digest failure', str(e)[:120]
    except OSError as e:
        return 'missing file', f'{e.__class__.__name__}'
    tag, wit = u['tag'], u['witness']
    if wit == 'cert.json':
        try:
            cert = json.loads((d / f'{tag}.cert.json').read_bytes())
        except ValueError:
            cert = None
        if isinstance(cert, dict):
            for k in SIDE:
                v = cert.get(k)
                if isinstance(v, str) and v and Path(v).name == v and not (d / v).is_file():
                    return 'missing file', f'sidecar {k}={v} absent (unavailable; checker not run)'
        v, cpu, out = D03.replay_isolated(d, tag, verifier='verifier/verify_certificate_v11.py', timeout=timeout)
    else:
        v, cpu, out = D03.replay_isolated(d, tag, timeout=timeout)
    if v.endswith(':ok'):
        return 'accepted', out
    if v.endswith(':timeout'):
        return 'timeout', f'killed at {timeout} s (child CPU {cpu})'
    err = _stderr(d, tag, wit)
    return ('checker crash' if 'Traceback' in err else 'checker rejection'), (out or err.strip().splitlines()[-1:][0] if err.strip() else out)[:140]


def _stderr(d, tag, wit):
    import subprocess
    import sys
    if wit == 'cert.json':
        pr = subprocess.run([sys.executable, 'verifier/verify_certificate_v11.py', str(d / f'{tag}.cert.json')], capture_output=True, text=True)
    else:
        pr = subprocess.run([sys.executable, '-c', 'import sys; sys.path.insert(0, "verifier"); import verify_model as VM; ok, why = VM.verify(sys.argv[1]); print(why); sys.exit(0 if ok else 1)',
                             str(d / f'{tag}.model.json')], capture_output=True, text=True)
    return pr.stderr


def main():
    import experiments.claude_d21_02_validate as D02
    import experiments.claude_d20_05_replay_index as replay
    vs = D02.load_saved()
    idx = json.loads(Path('experiments/results/d20-05-replay-index/index.json').read_text())
    units = idx['units']
    needed = {f['sha256'] for u in units for f in u['files'].values()}
    man = json.loads(Path('experiments/results/d21-01-deposit/manifest.json').read_text())
    with tempfile.TemporaryDirectory() as work:
        work = Path(work)
        objs = work / 'objects'
        objs.mkdir()
        with contextlib.redirect_stdout(io.StringIO()):
            vs.restore(objs, needed)
        D02.extract(Path('experiments/results/d21-01-deposit/objects.tar.gz'), man, objs)
        rows, cache = [], {}
        for u in units:
            key = tuple(sorted((r, f['sha256']) for r, f in u['files'].items())) + ((u['source_tracked']['sha256'],) if u.get('source_tracked') else ())
            if key not in cache:
                d = work / f'u{len(cache)}'
                d.mkdir()
                cache[key] = replay_unit(u, objs, d)
            rows.append(dict(run=u['run'], tag=u['tag'], outcome=cache[key][0], detail=cache[key][1]))
        ctl = {}

        def ctrl(label, unit, prep=None, timeout=600.0, objdir=objs):
            d = work / f'c{len(ctl)}'
            d.mkdir()
            if prep:
                prep(d)
            ctl[label] = dict(unit=f"{unit['run']}/{unit['tag']}", **dict(zip(('outcome', 'detail'), replay_unit(unit, objdir, d, timeout))))

        r1901 = next(u for u in units if 'rup' in u['files'])
        ctrl('missing sidecar (rup removed from the unit)', dict(r1901, files={k: v for k, v in r1901['files'].items() if k != 'rup'}))
        # missing object: a private copy of the object directory without one object
        o2 = work / 'objects_missing'
        shutil.copytree(objs, o2)
        cert_u = next(u for u in units if u['witness'] == 'cert.json' and 'cnf' in u['files'] and 'rup' not in u['files'])
        (o2 / cert_u['files']['cert.json']['sha256']).unlink()
        ctrl('missing object (certificate deleted from the object store)', cert_u, objdir=o2)
        o3 = work / 'objects_flip'
        shutil.copytree(objs, o3)
        p = o3 / cert_u['files']['cert.json']['sha256']
        b = bytearray(p.read_bytes())
        b[len(b) // 2] ^= 1
        p.write_bytes(bytes(b))
        ctrl('digest failure (one bit flipped in a certificate object)', cert_u, objdir=o3)
        # checker rejection: falsified model, source intact -> build a unit over a modified model object
        sat_u = next(u for u in units if u['witness'] == 'model.json' and 'cnf' in u['files'])
        mdl = json.loads((objs / sat_u['files']['model.json']['sha256']).read_bytes())
        o4 = work / 'objects_model'
        shutil.copytree(objs, o4)
        from hashlib import sha256
        bad = dict(mdl, true=sorted(mdl['true'])[1:])
        bb = json.dumps(bad).encode()
        (o4 / sha256(bb).hexdigest()).write_bytes(bb)
        bad_u = dict(sat_u, files=dict(sat_u['files'], **{'model.json': dict(sat_u['files']['model.json'], sha256=sha256(bb).hexdigest())}))
        ctrl('checker rejection (model with one true variable set false; source intact)', bad_u, objdir=o4)
        # checker crash: certificate JSON is a list
        o5 = work / 'objects_crash'
        shutil.copytree(objs, o5)
        cb = json.dumps([1, 2, 3]).encode()
        (o5 / sha256(cb).hexdigest()).write_bytes(cb)
        crash_u = dict(cert_u, files=dict(cert_u['files'], **{'cert.json': dict(cert_u['files']['cert.json'], sha256=sha256(cb).hexdigest())}))
        ctrl('checker crash (certificate JSON is a list)', crash_u, objdir=o5)
        big = max((u for u in units if u['witness'] == 'cert.json' and 'cnf' in u['files']), key=lambda u: (objs / u['files']['cnf']['sha256']).stat().st_size)
        ctrl('timeout (largest certificate, 0.05 s deadline)', big, timeout=0.05)
    succ = vs.recorded_successes()
    cnt = Counter(r['outcome'] for r in rows)
    exp = {'missing sidecar': 'missing file', 'missing object': 'missing file', 'digest failure': 'digest failure',
           'checker rejection': 'checker rejection', 'checker crash': 'checker crash', 'timeout': 'timeout'}
    ok_ctl = {k: v['outcome'] == next(e for p, e in exp.items() if k.startswith(p)) for k, v in ctl.items()}
    no_tb = all('Traceback' not in (v['detail'] or '') for k, v in ctl.items() if v['outcome'] != 'checker crash')
    out = dict(units=len(rows), outcomes=dict(cnt), accepted_recorded_successes=sum(r['outcome'] == 'accepted' and (r['run'], r['tag']) in succ for r in rows),
               accepted_timeout_artifacts=sum(r['outcome'] == 'accepted' and (r['run'], r['tag']) not in succ for r in rows),
               controls=ctl, controls_as_expected=ok_ctl, no_traceback_outside_crash=no_tb, rows=rows)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'run.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps({k: v for k, v in out.items() if k != 'rows'}, indent=1))


if __name__ == '__main__':
    main()
