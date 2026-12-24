"""S24-06: what each checker behind the noon review's 40 matched calls reports, by case.
Checkers (unchanged), one retained example each, run on copies in a temporary directory:
  verify_model.py            K22-04 Dec 14 trial 02389__v7k (source-witnesses.tar.gz), CLI
  verify_certificate_v4.py   K22-04 Dec 14 trial 02582__v7 (oracle-cert-4), CLI
  verify_certificate_v11.py  Dec 16 cold run 8d0e247c…v7j (ripple-replays.tar.gz; oracle-cert-1 naming a .rup), CLI
  check_saved.check          Dec 16 noon proof random3__164_15 (proofs/, proof-audit.jsonl), the function the noon
                             review calls; a byte copy of check_saved.py beside a copied proofs/ directory
Cases per checker: success; invalid complete input (every file present, content wrong: a model literal flipped, the last
hole dropped, the closing empty clause deleted from the proof -- with the audit row's digest and line count updated so
the hash checks pass); missing dependency (the CNF, or the proof file the wrapper names); unreadable or malformed file
(truncated JSON, or a truncated gzip). Per case: exit code or return, the verdict text, the exception type, and the
class: accept / reject (a verdict from the checker's own logic) / execution error (an exception, caught or not).
Also: the noon review's archived controls, counted from its audit (2 accepted + 5 unavailable = 7).
No producer or solver is run.
Output: experiments/results/s24-06-checker-interfaces/interfaces.json
Run from the repository root: python3 -m experiments.claude_s24_06_checker_interfaces
Written by Opus (Claude Opus 5.5) for todo.md task S24-06.
"""
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tarfile
import tempfile
import traceback

R = Path('experiments/results')
OUT = Path('experiments/results/s24-06-checker-interfaces')
NOON = R / 'cnf-opus-dec24-noon-review/audit.json'
NOON_SHA = 'a5437d40820b9f0679d147b61538e055a0fa1818903cf2b1f78fb847e13023ad'
DEC14 = R / 'cnf-opus-dec14-review/source-witnesses.tar.gz'
COLD = R / 'cnf-opus-dec16-review/ripple-replays.tar.gz'
PROOFS = R / 'cnf-opus-dec16-noon'
COLD_STEM = '8d0e247cab34fa009c64028c1d04659bcb230c536d59a06d213dd64e9de9bd00v7j'


def members(tar, names):
    with tarfile.open(tar) as t:
        return {n: t.extractfile(n).read() for n in names}


def cli(checker, path):
    pr = subprocess.run([sys.executable, f'verifier/{checker}', str(path)], capture_output=True, text=True)
    lines = [json.loads(l) if l.startswith('{') else l for l in pr.stdout.splitlines()]
    lines = [{k: v for k, v in x.items() if k != 'cpu'} if isinstance(x, dict) else x for x in lines]
    err = pr.stderr.strip().splitlines()
    exc = err[-1].split(':')[0] if err else None
    reason = next((x.get('reason') for x in lines if isinstance(x, dict) and 'reason' in x), None)
    if isinstance(reason, str) and reason.startswith('error: '):
        reason = reason.split('(')[0] + '(...)'      # the caught exception's type, without the temporary path
    text = next((x for x in lines if isinstance(x, str)), None)
    cls = ('accept' if pr.returncode == 0 else
           'execution error' if exc or (isinstance(reason, str) and reason.startswith('error: ')) else 'reject')
    return dict(exit=pr.returncode, stdout_verdict=text, reason=reason, uncaught_exception=exc, cls=cls)


def call(fn, row):
    try:
        r = fn(row)
        return dict(returned=sorted(r) if isinstance(r, dict) else repr(r), exception=None, cls='accept')
    except AssertionError as ex:
        frame = traceback.extract_tb(ex.__traceback__)[-1]
        return dict(returned=None, exception='AssertionError', message=str(ex)[:80] or None,
                    failed_assert=frame.line.strip(), cls='assertion (reject or check failure)')
    except Exception as ex:
        return dict(returned=None, exception=type(ex).__name__, cls='execution error')


def main():
    noon = json.loads(NOON.read_bytes())
    assert sha256(NOON.read_bytes()).hexdigest() == NOON_SHA
    used = Counter((m['run'], m['kind']) for m in noon['matches'])
    assert sum(used.values()) == 40
    checkers = {'verify_model.py': [k for k in used if k[1] == 'model.json'],
                'verify_certificate_v4.py': [('K22-04 (Dec 14 review)', 'cert.json')],
                'verify_certificate_v11.py': [('K20-21', 'cert.json'), ('cnf-opus-dec16-review', 'cert.json')],
                'check_saved.check': [('cnf-opus-dec16-noon', 'rup')]}
    assert sorted(k for v in checkers.values() for k in v) == sorted(used)
    res = {}
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)

        def case(sub, files):
            d = td / sub
            d.mkdir()
            for n, b in files.items():
                (d / n).write_bytes(b)
            return d

        # verify_model
        m = members(DEC14, ['02389__v7k.model.json', '02389.cnf'])
        model, cnf = m['02389__v7k.model.json'], m['02389.cnf']
        body = json.loads(model)
        flipped = dict(body, true=body['true'][1:])
        r = {}
        r['success'] = cli('verify_model.py', case('m1', {'x.model.json': model, 'x.cnf': cnf}) / 'x.model.json')
        r['invalid complete input (first true literal removed)'] = cli(
            'verify_model.py', case('m2', {'x.model.json': json.dumps(flipped).encode(), 'x.cnf': cnf}) / 'x.model.json')
        r['missing dependency (no .cnf)'] = cli('verify_model.py', case('m3', {'x.model.json': model}) / 'x.model.json')
        r['malformed file (JSON truncated)'] = cli(
            'verify_model.py', case('m4', {'x.model.json': model[:len(model) // 2], 'x.cnf': cnf}) / 'x.model.json')
        res['verify_model.py'] = dict(example='K22-04 Dec 14 02389__v7k', used_by=checkers['verify_model.py'], cases=r)

        # verify_certificate_v4
        m = members(DEC14, ['02582__v7.cert.json', '02582.cnf'])
        cert, cnf = m['02582__v7.cert.json'], m['02582.cnf']
        body = json.loads(cert)
        dropped = dict(body, holes=body['holes'][:-1])
        r = {}
        r['success'] = cli('verify_certificate_v4.py', case('c1', {'x.cert.json': cert, 'x.cnf': cnf}) / 'x.cert.json')
        r['invalid complete input (last hole dropped)'] = cli(
            'verify_certificate_v4.py', case('c2', {'x.cert.json': json.dumps(dropped).encode(), 'x.cnf': cnf}) / 'x.cert.json')
        r['missing dependency (no .cnf)'] = cli('verify_certificate_v4.py', case('c3', {'x.cert.json': cert}) / 'x.cert.json')
        r['malformed file (JSON truncated)'] = cli(
            'verify_certificate_v4.py', case('c4', {'x.cert.json': cert[:1000], 'x.cnf': cnf}) / 'x.cert.json')
        res['verify_certificate_v4.py'] = dict(example='K22-04 Dec 14 02582__v7', used_by=checkers['verify_certificate_v4.py'], cases=r)

        # verify_certificate_v11 (oracle-cert-1 wrapper naming its .rup)
        names = [f'{COLD_STEM}.{s}' for s in ('cert.json', 'cnf', 'rup')]
        m = members(COLD, names)
        cert, cnf, rup = (m[n] for n in names)
        lines = rup.decode().splitlines(keepends=True)
        assert lines[-1].strip() == '0'
        r = {}
        full = dict(zip(names, (cert, cnf, rup)))
        r['success'] = cli('verify_certificate_v11.py', case('v1', full) / names[0])
        r['invalid complete input (closing empty clause deleted)'] = cli(
            'verify_certificate_v11.py', case('v2', {**full, names[2]: ''.join(lines[:-1]).encode()}) / names[0])
        r['invalid complete input (proof replaced by a bare empty clause)'] = cli(
            'verify_certificate_v11.py', case('v2b', {**full, names[2]: b'0\n'}) / names[0])
        r['missing dependency (the .rup the wrapper names)'] = cli(
            'verify_certificate_v11.py', case('v3', {names[0]: cert, names[1]: cnf}) / names[0])
        r['malformed file (JSON truncated)'] = cli(
            'verify_certificate_v11.py', case('v4', {**full, names[0]: cert[:40]}) / names[0])
        res['verify_certificate_v11.py'] = dict(example=f'Dec 16 cold run {COLD_STEM[:8]}…v7j', used_by=checkers['verify_certificate_v11.py'],
                                               cases=r)

        # check_saved.check: a byte copy of the module next to a copied proofs/ directory
        rows = {json.loads(l)['id']: json.loads(l) for l in (PROOFS / 'proof-audit.jsonl').read_text().splitlines()}
        row = rows['random3__164_15']
        r = {}

        def saved(sub, cnf_b, gz_b):
            d = td / sub
            (d / 'proofs').mkdir(parents=True)
            shutil.copyfile(PROOFS / 'check_saved.py', d / 'check_saved.py')
            assert (d / 'check_saved.py').read_bytes() == (PROOFS / 'check_saved.py').read_bytes()
            if cnf_b is not None:
                (d / 'proofs' / 'random3__164_15.cnf').write_bytes(cnf_b)
            if gz_b is not None:
                (d / 'proofs' / 'random3__164_15.rup.gz').write_bytes(gz_b)
            return runpy.run_path(str(d / 'check_saved.py'))['check']
        cnf_b = (PROOFS / 'proofs' / 'random3__164_15.cnf').read_bytes()
        gz_b = (PROOFS / 'proofs' / 'random3__164_15.rup.gz').read_bytes()
        proof = gzip.decompress(gz_b)
        r['success'] = call(saved('s1', cnf_b, gz_b), row)
        cut = b''.join(proof.splitlines(keepends=True)[:-1])
        bad = dict(row, proof_sha256=sha256(cut).hexdigest(), lines=row['lines'] - 1)
        r['invalid complete input (closing empty clause deleted; digest and line count updated)'] = call(
            saved('s2', cnf_b, gzip.compress(cut, mtime=0)), bad)
        bare = b'0\n'
        r['invalid complete input (proof replaced by a bare empty clause; digest and line count updated)'] = call(
            saved('s2a', cnf_b, gzip.compress(bare, mtime=0)), dict(row, proof_sha256=sha256(bare).hexdigest(), lines=1))
        r['invalid input, hash only (row digest one character off)'] = call(
            saved('s2b', cnf_b, gz_b), dict(row, proof_sha256=row['proof_sha256'][:-1] + ('0' if row['proof_sha256'][-1] != '0' else '1')))
        r['missing dependency (no .rup.gz)'] = call(saved('s3', cnf_b, None), row)
        r['malformed file (gzip truncated)'] = call(saved('s4', cnf_b, gz_b[:len(gz_b) // 2]), row)
        res['check_saved.check'] = dict(example='Dec 16 noon random3__164_15', used_by=checkers['check_saved.check'], cases=r)

    for k, v in res.items():
        c = v['cases']
        assert next(iter(c.values()))['cls'] == 'accept', k
        assert all(x['cls'] != 'accept' for n, x in c.items() if n != 'success'), k
    controls = noon['archived_controls']
    summary = dict(
        matched_calls=dict(total=40, by_run_and_role={f'{a} {b}': n for (a, b), n in sorted(used.items())}),
        checkers={k: {n: dict(cls=x['cls'], exit=x.get('exit'), exception=x.get('uncaught_exception') or x.get('exception'))
                      for n, x in v['cases'].items()} for k, v in res.items()},
        noon_archived_controls=dict(controls, total=sum(controls.values()),
                                    reading='2 intact (accepted) + 5 missing-file (unavailable) = 7; five missing-file '
                                            'controls, not six'),
        reading=dict(
            exit_code='every CLI exits 1 for a rejection and 1 for a missing or malformed file: the exit code alone '
                      'cannot separate them',
            verify_model_v4='catch every exception and print verified=false with reason "error: <Exception>(…)"; the '
                            'reason prefix is the only mark of an execution error',
            v11='prints REJECT: <why> for its own verdicts; an exception escapes as a traceback (stderr) with exit 1',
            check_saved='returns a dict only on success; a hash mismatch and a failed proof both raise AssertionError; '
                        'missing or corrupt files raise FileNotFoundError or a gzip error',
            rule='classify as rejection only a verdict from the checker\'s own logic (REJECT, verified=false with a '
                 'non-error reason, or an assertion on the proof after the hash checks passed); everything else is '
                 'an execution error and is never counted as a checked rejection'))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'interfaces.json').write_text(json.dumps(dict(summary=summary, checkers=res), indent=1, sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
