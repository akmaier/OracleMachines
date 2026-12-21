"""D21-02: validate the D21-01 deposit from a checkout that has only tracked files (no archive/, no scratch).
Objects: the ten the December 21 review recovers from tracked deposits (cnf-opus-dec21-review/verify_saved.py's restore,
unchanged) plus the members of d21-01-deposit/objects.tar.gz. A member is extracted only if it is a regular file whose
name is 64 lowercase hex digits, not repeated, listed in manifest.json with the same length, and whose bytes hash to its
name; anything else rejects the bundle.
Replay: claude_d20_05_replay_index.verify (unchanged) on that object directory, with its index rebuilt and compared to
the tracked index first (as verify_saved.check does). Per unit: accepted or not; recorded success taken from
verify_saved.recorded_successes (81 of 90); the other nine are timed-out artifacts.
Controls, each classified as checker rejection (checker ran, exit != 0, no traceback), missing input (an object or
sidecar absent or failing its digest before any check), or crash (traceback):
  damaged contents   one byte of a deposited certificate flipped in the object directory;
  swapped CNF        a deposited UNSAT certificate run against another source's CNF;
  missing sidecar    D20-05's own control (R19-01 rup proof removed), and the same after materialising (file absent);
  plus D20-05's second built-in control (02582 certificate with 02830 source), now runnable.
Run from the repository root of a clean checkout: python3 -m experiments.claude_d21_02_validate
Written by Opus (Claude Opus 5.5) for todo.md task D21-02.
"""
from collections import Counter
import contextlib
from hashlib import sha256
import importlib.util
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile

DEP = Path('experiments/results/d21-01-deposit')
REV = Path('experiments/results/cnf-opus-dec21-review')
OUT = Path('experiments/results/d21-02-validate')
HEX = re.compile(r'[0-9a-f]{64}')


def load_saved():
    spec = importlib.util.spec_from_file_location('verify_saved', REV / 'verify_saved.py')
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def extract(bundle, manifest, objs):
    sizes = {o['sha256']: o['bytes'] for o in manifest['objects']}
    seen = set()
    with tarfile.open(bundle, 'r:gz') as tf:
        for m in tf.getmembers():
            if not m.isreg():
                raise ValueError(f'member {m.name!r} is not a regular file')
            if not HEX.fullmatch(m.name):
                raise ValueError(f'member name {m.name!r} is not a bare digest')
            if m.name in seen:
                raise ValueError(f'member {m.name} repeated')
            if m.name not in sizes or sizes[m.name] != m.size:
                raise ValueError(f'member {m.name} not in the manifest with this length')
            data = tf.extractfile(m).read()
            if sha256(data).hexdigest() != m.name:
                raise ValueError(f'member {m.name} does not hash to its name')
            seen.add(m.name)
            (objs / m.name).write_bytes(data)
    if seen != set(sizes):
        raise ValueError('bundle and manifest list different objects')
    return sorted(seen)


def classify(fn):
    try:
        ok, why = fn()
    except (OSError, ValueError) as e:
        return dict(category='missing input', accepted=None, reason=f'{e.__class__.__name__}: {e}'[:200])
    if ok:
        return dict(category='accepted', accepted=True, reason=why)
    return dict(category=kind(why), accepted=False, reason=why)


def kind(why):
    # check() keeps only the last 160 characters, so a traceback shows as its final 'XxxError: ...' line
    return 'crash' if 'Traceback' in why or re.search(r'^\w*(Error|Exception):', why, re.M) else 'checker rejection'


def main():
    import experiments.claude_d20_05_replay_index as replay
    vs = load_saved()
    manifest = json.loads((DEP / 'manifest.json').read_bytes())
    assert sha256((DEP / 'objects.tar.gz').read_bytes()).hexdigest() == manifest['bundle']['sha256']
    with tempfile.TemporaryDirectory() as work:
        work = Path(work)
        tracked_index = json.loads(Path('experiments/results/d20-05-replay-index/index.json').read_bytes())
        replay.OUT = work / 'receipts'
        with contextlib.redirect_stdout(io.StringIO()):
            replay.build()
        assert json.loads((replay.OUT / 'index.json').read_bytes()) == tracked_index
        units = tracked_index['units']
        success = vs.recorded_successes()
        keys = {(u['run'], u['tag']) for u in units}
        assert len(keys) == len(units) == 90 and len(success) == 81 and success < keys
        needed = {f['sha256'] for u in units for f in u['files'].values()}
        objs = work / 'objects'
        objs.mkdir()
        tracked = vs.restore(objs, needed)
        deposited = extract(DEP / 'objects.tar.gz', manifest, objs)
        assert not set(tracked) & set(deposited)
        missing = sorted(needed - set(tracked) - set(deposited))
        with contextlib.redirect_stdout(io.StringIO()):
            replay.verify(work)
        res = json.loads((replay.OUT / 'verify.json').read_bytes())

        by_run, rows, sigs, cnfs = {}, [], set(), set()
        for u, r in zip(units, res['rows'], strict=True):
            k = (u['run'], u['tag'])
            assert k == (r['run'], r['tag'])
            rec = k in success
            c = by_run.setdefault(k[0], Counter())
            c['indexed'] += 1
            c['recorded_success'] += rec
            c['accepted'] += r['accepted']
            c['accepted_recorded_success'] += r['accepted'] and rec
            c['accepted_timeout_artifact'] += r['accepted'] and not rec
            sig = vs.signature(u)
            sigs.add(sig)
            cnfs.add(dict(sig)['cnf'])
            rows.append(dict(run=k[0], tag=k[1], witness=u['witness'], recorded_success=rec, accepted=r['accepted'],
                             reason=r['reason'][-120:]))
        tot = sum(by_run.values(), Counter())

        # controls
        ctl = {}
        cert_unit = next(u for u in units if u['witness'] == 'cert.json' and u['files']['cert.json']['sha256'] in deposited
                         and 'cnf' in u['files'] and u['files']['cnf']['sha256'] in deposited)
        other = next(u for u in units if 'cnf' in u['files'] and u['files']['cnf']['sha256'] != cert_unit['files']['cnf']['sha256'])
        d = work / 'c_swap'
        d.mkdir()

        def swapped():
            replay.materialise(cert_unit, objs, d)
            shutil.copyfile(objs / other['files']['cnf']['sha256'], d / f"{cert_unit['tag']}.cnf")
            return replay.check(d, cert_unit['tag'], 'cert.json')
        ctl['swapped CNF'] = dict(unit=f"{cert_unit['run']}/{cert_unit['tag']}", cnf_from=f"{other['run']}/{other['tag']}",
                                  **classify(swapped))
        d = work / 'c_side'
        d.mkdir()
        rup_unit = next(u for u in units if 'rup' in u['files'])

        def no_sidecar():
            replay.materialise(rup_unit, objs, d)
            (d / f"{rup_unit['tag']}.rup").unlink()
            return replay.check(d, rup_unit['tag'], 'cert.json')
        ctl['missing sidecar (materialised, rup file deleted)'] = dict(unit=f"{rup_unit['run']}/{rup_unit['tag']}",
                                                                      **classify(no_sidecar))
        for label, v in res['negative_controls'].items():
            ctl['D20-05 built-in: ' + label] = dict(category=kind(v['reason']) if v['accepted'] is False else
                                                    ('missing input' if v['accepted'] is None else 'accepted'), **v)
        d = work / 'c_dmg'
        d.mkdir()
        dmg = cert_unit['files']['cert.json']['sha256']
        good = (objs / dmg).read_bytes()
        b = bytearray(good)
        b[len(b) // 2] ^= 1
        (objs / dmg).write_bytes(bytes(b))

        def damaged():
            replay.materialise(cert_unit, objs, d)
            return replay.check(d, cert_unit['tag'], 'cert.json')
        ctl['damaged contents (one bit of a deposited certificate)'] = dict(unit=f"{cert_unit['run']}/{cert_unit['tag']}",
                                                                           **classify(damaged))
        (objs / dmg).write_bytes(good)

    out = dict(units=len(units), recorded_successes=len(success), timeout_artifacts=len(units) - len(success),
               accepted=tot['accepted'], accepted_of_recorded_successes=tot['accepted_recorded_success'],
               accepted_timeout_artifacts=tot['accepted_timeout_artifact'], distinct_checks=res['distinct_checks'],
               normalized_inputs=len(sigs), original_cnfs=len(cnfs), objects_needed=len(needed),
               objects_tracked=len(tracked), objects_deposited=len(deposited), missing_digests=missing,
               bundle_sha256=manifest['bundle']['sha256'], by_run={k: dict(v) for k, v in sorted(by_run.items())},
               controls=ctl, rows=rows)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'run.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps({k: v for k, v in out.items() if k != 'rows'}, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
