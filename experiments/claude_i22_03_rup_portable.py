"""I22-03: the direct RUP replay of the twelve saved proofs (cnf-opus-dec16-noon) made portable, with failures told apart.
Inputs: the twelve saved proofs (proofs/<id>.cnf + proofs/<id>.rup.gz), their audit rows (proof-audit.jsonl: source and
proof digests, line count), and the existing checker (check_saved.py with verifier.verify_model.read_dimacs and
verifier.verify_certificate.normalize / check_rup) -- nothing is rewritten, wrapped or generated.
'check' classifies every row in stages, using the same checker functions as check_saved.py:
  missing file          a .cnf or .rup.gz named by the audit row is absent (or the audit file itself)
  corrupt compression   gzip cannot decompress the .rup.gz (truncated, bad CRC, not gzip)
  digest mismatch       source bytes or decompressed proof bytes differ from the audit digest
  invalid proof         the proof is malformed (line count, terminators, final empty clause) or check_rup rejects it
  ok                    positive check passes; then both controls: the SAT subset (clauses with a positive literal) and
                        the bare empty clause on the original must be rejected
'run' builds a minimal copy (the 24 proof files, proof-audit.jsonl, proof-checks.json, check_saved.py, the two verifier
modules and this script; git init; SCRATCH and PYTHONPATH unset except PYTHONPATH=. as check_saved.py requires) and
runs there: check_saved.py unchanged (output compared byte-for-byte with proof-checks.json) and 'check'. Then one
disposable copy per fault, each run with both: truncated gzip, flipped gzip byte, non-gzip bytes, missing .cnf,
missing .rup.gz, missing audit file, missing verifier module, source edited (one comment line), proof bytes from another
source under this name (audit unchanged), another source's saved proof under this name with the audit row describing it
(digest passes, proof invalid here), and the same proof recompressed at another gzip level (must still pass).
Output: experiments/results/i22-03-rup-portable/portable.json ('check' prints its JSON).
Run from the repository root: python3 -m experiments.claude_i22_03_rup_portable run
Written by Opus (Claude Opus 5.5) for todo.md task I22-03.
"""
import gzip
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zlib

NOON = 'experiments/results/cnf-opus-dec16-noon'
OUT = Path('experiments/results/i22-03-rup-portable')
ME = 'experiments/claude_i22_03_rup_portable.py'


def deps():
    ids = [json.loads(l)['id'] for l in Path(NOON, 'proof-audit.jsonl').read_text().splitlines()]
    return ([ME, f'{NOON}/check_saved.py', f'{NOON}/proof-audit.jsonl', f'{NOON}/proof-checks.json',
             'verifier/verify_model.py', 'verifier/verify_certificate.py'] +
            [f'{NOON}/proofs/{i}{s}' for i in sorted(ids) for s in ('.cnf', '.rup.gz')])


def classify(row, here):
    from verifier.verify_model import read_dimacs
    from verifier.verify_certificate import normalize, check_rup
    sid = row['id']
    cnf, rup = here / 'proofs' / (sid + '.cnf'), here / 'proofs' / (sid + '.rup.gz')
    missing = [p.name for p in (cnf, rup) if not p.exists()]
    if missing:
        return dict(id=sid, outcome='missing file', detail=missing)
    raw = cnf.read_bytes()
    try:
        proof = gzip.decompress(rup.read_bytes())
    except (OSError, EOFError, zlib.error) as e:
        return dict(id=sid, outcome='corrupt compression', detail=f'{type(e).__name__}: {e}'[:120])
    bad = [n for n, b, d in (('source', raw, row['sha256']), ('proof', proof, row['proof_sha256'])) if sha256(b).hexdigest() != d]
    if bad:
        return dict(id=sid, outcome='digest mismatch', detail=bad)
    try:
        lines = [list(map(int, line.split())) for line in proof.splitlines()]
    except ValueError as e:
        return dict(id=sid, outcome='invalid proof', detail=f'unparsable: {e}'[:120])
    if len(lines) != row['lines'] or not all(l and l[-1] == 0 and 0 not in l[:-1] for l in lines):
        return dict(id=sid, outcome='invalid proof', detail='line count or terminators')
    lines = [l[:-1] for l in lines]
    if lines[-1] != [] or not all(lines[:-1]):
        return dict(id=sid, outcome='invalid proof', detail='no final empty clause')
    formula = normalize(read_dimacs(raw))
    ok, why = check_rup(formula, lines)
    if not ok:
        return dict(id=sid, outcome='invalid proof', detail=f'check_rup: {why}'[:120])
    sat = [c for c in formula if any(l > 0 for l in c)]
    sat_rej = len(sat) < len(formula) and not check_rup(sat, lines)[0]
    bare_rej = not check_rup(formula, [[]])[0]
    return dict(id=sid, outcome='ok', sat_control_rejected=sat_rej, bare_empty_rejected=bare_rej)


def check(only=None):
    here = Path(NOON)
    sys.path.insert(0, '.')
    try:
        import verifier.verify_model, verifier.verify_certificate  # noqa: F401
    except ImportError as e:
        return dict(stage='import', outcome='missing file', detail=f'{type(e).__name__}: {e}'[:160])
    audit = here / 'proof-audit.jsonl'
    if not audit.exists():
        return dict(stage='audit', outcome='missing file', detail='proof-audit.jsonl')
    rows = [json.loads(l) for l in audit.read_text().splitlines()]
    from concurrent.futures import ProcessPoolExecutor
    sel = [r for r in rows if only is None or r['id'] == only]
    with ProcessPoolExecutor(4) as pool:
        res = list(pool.map(classify, sel, [here] * len(sel)))
    return dict(stage='rows', rows=sorted(res, key=lambda r: r['id']))


def env():
    e = {k: v for k, v in os.environ.items() if k not in ('SCRATCH', 'PYTHONPATH')}
    return e | dict(PYTHONPATH='.')


def run_both(root, only=None):
    p = subprocess.run([sys.executable, f'{NOON}/check_saved.py'], cwd=root, capture_output=True, env=env(), timeout=1800)
    last = (p.stderr.decode().strip().splitlines() or [''])[-1][:200]
    saved = dict(rc=p.returncode, identical_to_proof_checks=p.returncode == 0 and (Path(root) / NOON / 'proof-checks.json').exists()
                 and p.stdout == (Path(root) / NOON / 'proof-checks.json').read_bytes(), error=last)
    cmd = [sys.executable, '-m', 'experiments.claude_i22_03_rup_portable', 'check'] + ([only] if only else [])
    q = subprocess.run(cmd, cwd=root, capture_output=True, env=env(), timeout=1800)
    try:
        mine = json.loads(q.stdout)
    except ValueError:
        mine = dict(stage='crash', rc=q.returncode, error=q.stderr.decode()[-200:])
    return saved, mine


def main():
    ids = sorted(json.loads(l)['id'] for l in Path(NOON, 'proof-audit.jsonl').read_text().splitlines())
    with tempfile.TemporaryDirectory() as tmp:
        mini = Path(tmp) / 'minimal'
        for p in deps():
            (mini / p).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, mini / p)
        subprocess.run(['git', 'init', '-q', str(mini)], check=True)
        files = sorted(str(p.relative_to(mini)) for p in mini.rglob('*') if p.is_file() and '.git' not in p.parts)
        saved, mine = run_both(mini)
        base_rows = mine.get('rows', [])
        baseline = dict(files=len(files), check_saved=saved,
                        classifier=dict(ok=sum(r['outcome'] == 'ok' for r in base_rows),
                                        sat_control_rejected=sum(r.get('sat_control_rejected', False) for r in base_rows),
                                        bare_empty_rejected=sum(r.get('bare_empty_rejected', False) for r in base_rows),
                                        rows=base_rows))
        a, b = ids[0], ids[1]  # fault target and donor
        P = lambda d, i, s: d / NOON / 'proofs' / (i + s)
        audit_of = lambda d: [json.loads(l) for l in (d / NOON / 'proof-audit.jsonl').read_text().splitlines()]

        def put_audit(d, rows):
            (d / NOON / 'proof-audit.jsonl').write_text(''.join(json.dumps(r, sort_keys=True) + '\n' for r in rows))

        def donor_with_audit(d):
            shutil.copy2(P(d, b, '.rup.gz'), P(d, a, '.rup.gz'))
            rows = audit_of(d)
            src = next(r for r in rows if r['id'] == b)
            for r in rows:
                if r['id'] == a:
                    r.update(proof_sha256=src['proof_sha256'], lines=src['lines'])
            put_audit(d, rows)

        def flip(d):
            p = P(d, a, '.rup.gz')
            raw = bytearray(p.read_bytes())
            raw[len(raw) // 2] ^= 0xFF
            p.write_bytes(bytes(raw))

        def regzip(d):
            p = P(d, a, '.rup.gz')
            p.write_bytes(gzip.compress(gzip.decompress(p.read_bytes()), compresslevel=1, mtime=0))

        faults = [('truncated gzip', 'corrupt compression', lambda d: P(d, a, '.rup.gz').write_bytes(P(d, a, '.rup.gz').read_bytes()[:5000])),
                  ('flipped gzip byte', 'corrupt compression', flip),
                  ('not gzip', 'corrupt compression', lambda d: P(d, a, '.rup.gz').write_bytes(gzip.decompress(P(d, a, '.rup.gz').read_bytes()))),
                  ('missing .cnf', 'missing file', lambda d: P(d, a, '.cnf').unlink()),
                  ('missing .rup.gz', 'missing file', lambda d: P(d, a, '.rup.gz').unlink()),
                  ('missing proof-audit.jsonl', 'missing file', lambda d: (d / NOON / 'proof-audit.jsonl').unlink()),
                  ('missing verifier/verify_certificate.py', 'missing file', lambda d: (d / 'verifier/verify_certificate.py').unlink()),
                  ('source edited (comment line appended)', 'digest mismatch', lambda d: P(d, a, '.cnf').write_bytes(P(d, a, '.cnf').read_bytes() + b'c edited\n')),
                  ('proof of another source, audit unchanged', 'digest mismatch', lambda d: shutil.copy2(P(d, b, '.rup.gz'), P(d, a, '.rup.gz'))),
                  ('proof of another source, audit row describes it', 'invalid proof', donor_with_audit),
                  ('same proof recompressed at level 1 (positive)', 'ok', regzip)]
        results = []
        for name, expect, fn in faults:
            d = Path(tmp) / ('f' + str(len(results)))
            shutil.copytree(mini, d)
            fn(d)
            whole = name.startswith('missing proof-audit') or name.startswith('missing verifier')
            saved, mine = run_both(d, None if whole else a)
            got = mine['outcome'] if mine.get('stage') in ('import', 'audit') else \
                next((r['outcome'] for r in mine.get('rows', []) if r['id'] == a), mine.get('stage'))
            row = next((r for r in mine.get('rows', []) if r['id'] == a), mine)
            results.append(dict(fault=name, target=a, donor=b if 'another' in name else None, expected=expect, classified=got,
                                as_expected=got == expect, detail=row.get('detail'),
                                controls=dict(sat=row.get('sat_control_rejected'), bare=row.get('bare_empty_rejected')) if got == 'ok' else None,
                                check_saved=dict(rc=saved['rc'], error=saved['error'], identical=saved['identical_to_proof_checks'])))
    summ = dict(minimal_copy_files=baseline['files'], check_saved_identical=baseline['check_saved']['identical_to_proof_checks'],
                classifier_ok=baseline['classifier']['ok'], sat_controls_rejected=baseline['classifier']['sat_control_rejected'],
                bare_controls_rejected=baseline['classifier']['bare_empty_rejected'],
                faults=len(results), faults_as_expected=sum(r['as_expected'] for r in results),
                check_saved_on_faults={r['fault']: (r['check_saved']['rc'], r['check_saved']['error'][:70]) for r in results})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'portable.json').write_text(json.dumps(dict(summary=summ, baseline=baseline, faults=results, dependencies=deps()), indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    if sys.argv[1:2] == ['check']:
        print(json.dumps(check(sys.argv[2] if len(sys.argv) > 2 else None)))
    else:
        main()
