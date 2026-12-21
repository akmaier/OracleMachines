"""E21-11: one offline check for the two deposits (D21-01's D20 objects, D21-05's Y20-18 sample), with no host-specific path:
only repository-relative tracked files are read and everything is written to a temporary output directory.
Steps:
  1 inputs    every input file listed in INPUTS is hashed; with --record the digests are saved to EXPECTED (tracked), in
              check mode they must equal it (a changed or missing input fails with its path).
  2 tree      `git status --porcelain=v1 --untracked-files=all` is taken before and after; they must be identical (the
              check writes nothing into the checkout).
  3 bundles   both bundles pass D21-14's header-first check against their manifest / index; a missing member fails with
              'missing object <digest>'.
  4 replay    D20: the 90 index units through E21-03's wrapper (objects = the ten tracked recoveries + the D21-01 bundle);
              Y20-18: the 199 certified records (source + witness + sidecar from the D21-05 bundle) through v11 /
              verify_model. Expected: 90 / 90 and 199 / 199 accepted; 02780 has no file.
  5 output    a canonical summary (sorted JSON, no times, no paths outside the temporary directory) is written to the
              temporary directory and hashed; with --record its digest is saved, in check mode it must match.
A negative run (--fixture-missing) removes one member from an in-memory copy of a bundle and must fail clearly at step 3.
Run from the repository root of any checkout: python3 -m experiments.claude_e21_11_offline_check [--record | --fixture-missing]
Written by Opus (Claude Opus 5.5) for todo.md task E21-11.
"""
import contextlib
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

EXPECTED = Path('experiments/results/e21-11-offline-check/expected.json')
INPUTS = ['experiments/results/d21-01-deposit/objects.tar.gz', 'experiments/results/d21-01-deposit/manifest.json',
          'experiments/results/d21-05-y2018-deposit/objects.tar.gz', 'experiments/results/d21-05-y2018-deposit/index.json',
          'experiments/results/d20-05-replay-index/index.json', 'experiments/results/cnf-opus-dec21-review/verify_saved.py',
          'experiments/claude_d20_05_replay_index.py', 'experiments/claude_d21_14_deposit_portability.py',
          'experiments/claude_e21_03_replay_wrapper.py', 'experiments/claude_d21_03_child_cpu.py',
          'verifier/verify_certificate_v11.py', 'verifier/verify_model.py']
MODEL = 'import sys; sys.path.insert(0, "verifier"); import verify_model as VM; ok, why = VM.verify(sys.argv[1]); print(why); sys.exit(0 if ok else 1)'


class Fail(Exception):
    pass


def status():
    return subprocess.run(['git', 'status', '--porcelain=v1', '--untracked-files=all'], capture_output=True, text=True, check=True).stdout


def bundle_members(blob, expected, bsha, label):
    import experiments.claude_d21_14_deposit_portability as D14
    ok, why = D14.check(blob, expected, bsha)
    if not ok:
        missing = why.startswith('missing object')
        raise Fail(f'{label}: ' + (why.replace("missing object(s) ['", 'missing object ').rstrip("']") if missing else why))
    with tarfile.open(fileobj=io.BytesIO(blob), mode='r:gz') as tf:
        return {m.name: tf.extractfile(m).read() for m in tf.getmembers()}


def run(record=False, fixture_missing=False):
    before = status()
    ins = {}
    for p in INPUTS:
        if not Path(p).is_file():
            raise Fail(f'input missing: {p}')
        ins[p] = sha256(Path(p).read_bytes()).hexdigest()
    if not record:
        exp = json.loads(EXPECTED.read_text())
        bad = [p for p in INPUTS if exp['inputs'].get(p) != ins[p]]
        if bad:
            raise Fail(f'input checksum differs: {bad}')
    m1 = json.loads(Path(INPUTS[1]).read_text())
    blob1 = Path(INPUTS[0]).read_bytes()
    y = json.loads(Path(INPUTS[3]).read_text())
    blob5 = Path(INPUTS[2]).read_bytes()
    if fixture_missing:                                  # in-memory copy of the D21-05 bundle without its first member
        with tarfile.open(fileobj=io.BytesIO(blob5), mode='r:gz') as tf:
            mem = [(m, tf.extractfile(m).read()) for m in tf.getmembers()][1:]
        buf = io.BytesIO()
        with gzip.GzipFile(filename='', mode='wb', fileobj=buf, mtime=0) as gz:
            with tarfile.open(fileobj=gz, mode='w', format=tarfile.PAX_FORMAT) as tf:
                for m, b in mem:
                    tf.addfile(m, io.BytesIO(b))
        blob5 = buf.getvalue()
    exp5 = {f['sha256']: f['size'] for e in y['ids'] for f in e['files'].values()}
    with tempfile.TemporaryDirectory() as out:
        out = Path(out)
        objs1 = bundle_members(blob1, {o['sha256']: o['bytes'] for o in m1['objects']}, m1['bundle']['sha256'], 'D21-01')
        objs5 = bundle_members(blob5, exp5, None if fixture_missing else y['summary']['bundle']['sha256'], 'D21-05')
        # D20 replay through E21-03's wrapper
        import importlib.util
        spec = importlib.util.spec_from_file_location('verify_saved', INPUTS[5])
        vs = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(vs)
        import experiments.claude_e21_03_replay_wrapper as E03
        idx = json.loads(Path(INPUTS[4]).read_text())
        objdir = out / 'objects'
        objdir.mkdir()
        with contextlib.redirect_stdout(io.StringIO()):
            vs.restore(objdir, {f['sha256'] for u in idx['units'] for f in u['files'].values()})
        for h, b in objs1.items():
            (objdir / h).write_bytes(b)
        d20, cache = {}, {}
        for u in idx['units']:
            key = tuple(sorted((r, f['sha256']) for r, f in u['files'].items())) + ((u['source_tracked']['sha256'],) if u.get('source_tracked') else ())
            if key not in cache:
                d = out / f'u{len(cache)}'
                d.mkdir()
                cache[key] = E03.replay_unit(u, objdir, d)[0]
            d20[f"{u['run']}/{u['tag']}"] = cache[key]
        if any(v == 'missing file' for v in d20.values()):
            raise Fail('D20: missing object(s) for ' + ', '.join(k for k, v in d20.items() if v == 'missing file')[:300])
        y18 = {}
        for e in y['ids']:
            if not e['files']:
                y18[e['id']] = 'no file'
                continue
            d = out / f"y{e['id']}"
            d.mkdir()
            for r, f in e['files'].items():
                (d / f"{e['id']}.{r}").write_bytes(objs5[f['sha256']])
            if 'cert.json' in e['files']:
                pr = subprocess.run([sys.executable, 'verifier/verify_certificate_v11.py', str(d / f"{e['id']}.cert.json")], capture_output=True)
            else:
                pr = subprocess.run([sys.executable, '-c', MODEL, str(d / f"{e['id']}.model.json")], capture_output=True)
            y18[e['id']] = 'accepted' if pr.returncode == 0 else 'rejected'
        summ = dict(d20=dict(units=len(d20), outcomes={v: sum(x == v for x in d20.values()) for v in sorted(set(d20.values()))}, per_unit=d20),
                    y20_18=dict(records=len(y18), outcomes={v: sum(x == v for x in y18.values()) for v in sorted(set(y18.values()))}, per_record=y18))
        blob = json.dumps(summ, sort_keys=True, indent=1).encode()
        (out / 'summary.json').write_bytes(blob)
        osha = sha256(blob).hexdigest()
    after = status()
    if after != before:
        raise Fail('working tree changed during the check')
    if record:
        EXPECTED.parent.mkdir(parents=True, exist_ok=True)
        EXPECTED.write_text(json.dumps(dict(inputs=ins, output_summary_sha256=osha, d20=summ['d20']['outcomes'], y20_18=summ['y20_18']['outcomes']), indent=1) + '\n')
    elif osha != json.loads(EXPECTED.read_text())['output_summary_sha256']:
        raise Fail(f'output checksum differs: {osha}')
    return dict(inputs=len(ins), output_summary_sha256=osha, d20=summ['d20']['outcomes'], y20_18=summ['y20_18']['outcomes'], tree_unchanged=True)


if __name__ == '__main__':
    try:
        r = run(record='--record' in sys.argv, fixture_missing='--fixture-missing' in sys.argv)
        print('PASS', json.dumps(r))
    except Fail as e:
        print('FAIL', e)
        sys.exit(1)
