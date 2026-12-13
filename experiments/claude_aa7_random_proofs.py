"""AA7: which proof rules check the ten random X127 misses, at what cost, and can a shorter trace beat the check cost?

Inputs: X138's ten UNSAT certificates for X127's random residual (R_n200_{3,4,5,7,8,11,12,13,14,15}; R_n200_15 was also
refuted by both arms in the reviewer's replay). Per input:
  digests    the .cnf bytes' sha256 against X127's ledger (base presentation) and the certificate's cnf_sha256
  kind       the certificate's format / kind, and which checker the v1..v5 dispatchers send it to
  check      independent verification CPU by verify_certificate (v1) and by verify_certificate_v5 (which passes
             non-oracle-cert-4 formats to v4, and v4 to v1), each in its own cold process, plus the trace's line count
             and total literals
Shorter trace: on the two inputs whose v1 check is slowest, X54's backward trim (keep only lines used by a RUP
derivation of the empty clause, found by reverse propagation) is applied, the trimmed trace written as a new
oracle-cert-1 rup certificate, and checked the same way; reported: lines, literals and check CPU before / after, or the
bounded failure (no line removed, or the trimmed trace rejected).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_aa7_random_proofs X138OUT WORKDIR
Written by Opus (Claude Opus 5.5) for todo.md task AA7.
"""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time

OUT = Path('experiments/results/aa7-random-proofs')
IDS = [f'R_n200_{i}' for i in (3, 4, 5, 7, 8, 11, 12, 13, 14, 15)]


def timed_check(module, cert):
    code = ('import sys, time, json; sys.path.insert(0, "verifier"); import importlib; '
            f'M = importlib.import_module("{module}"); t = time.process_time(); ok, why = M.verify("{cert}"); '
            'print(json.dumps(dict(ok=ok, reason=why, cpu=round(time.process_time() - t, 3))))')
    pr = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True)
    return json.loads(pr.stdout.strip().splitlines()[-1]) if pr.stdout.strip() else dict(ok=False, reason=pr.stderr[-200:], cpu=None)


def main(x138out, work):
    sys.path.insert(0, 'verifier')
    import experiments.claude_x54_trimmed_hole_proof as X54
    import verify_certificate as V1
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    ledger = {json.loads(l)['id']: json.loads(l) for l in open('experiments/results/x127-third-holdout/run.jsonl')}
    rows = []
    for sid in IDS:
        cert = Path(x138out) / f'{sid}__cdcl.cert.json'
        cnf = cert.with_name(f'{sid}__cdcl.cnf')
        c = json.loads(cert.read_text())
        raw = cnf.read_bytes()
        h = hashlib.sha256(raw).hexdigest()
        proof = [l for l in (cert.parent / c['proof']).read_text().splitlines() if l.strip()]
        lines = [[int(x) for x in l.split()[:-1]] for l in proof]
        row = dict(id=sid, sha256=h, ledger_match=h == ledger[f'{sid}_base']['sha256'], cert_hash_match=h == c.get('cnf_sha256'),
                   format=c.get('format'), kind=c.get('kind'), lines=len(lines), literals=sum(len(x) for x in lines),
                   v1=timed_check('verify_certificate', cert), v5=timed_check('verify_certificate_v5', cert))
        rows.append(row)
        print(json.dumps({k: row[k] for k in ('id', 'ledger_match', 'cert_hash_match', 'format', 'kind', 'lines', 'literals')}), row['v1'], row['v5'], flush=True)
    slow = sorted(rows, key=lambda r: -(r['v1']['cpu'] or 0))[:2]
    for r in slow:
        cert = Path(x138out) / f"{r['id']}__cdcl.cert.json"
        c = json.loads(cert.read_text())
        cnf_bytes = cert.with_name(f"{r['id']}__cdcl.cnf").read_bytes()
        clauses = [tuple(x) for x in V1.normalize(V1.read_dimacs(cert.with_name(f"{r['id']}__cdcl.cnf")))]
        proof = [[int(x) for x in l.split()[:-1]] for l in (cert.parent / c['proof']).read_text().splitlines() if l.strip()]
        t = time.process_time()
        try:
            trimmed = X54.trim(clauses, proof)
            err = None
        except Exception as e:
            trimmed, err = None, repr(e)[:200]
        trim_cpu = round(time.process_time() - t, 3)
        if trimmed is None:
            r['trim'] = dict(failure=err, trim_cpu=trim_cpu)
            continue
        name = f"{r['id']}__trim"
        (work / f'{name}.cnf').write_bytes(cnf_bytes)
        (work / f'{name}.rup').write_text(''.join(' '.join(map(str, x)) + ' 0\n' for x in trimmed))
        tc = work / f'{name}.cert.json'
        tc.write_text(json.dumps(dict(c, proof=f'{name}.rup')))
        r['trim'] = dict(lines=len(trimmed), literals=sum(len(x) for x in trimmed), trim_cpu=trim_cpu,
                         v1=timed_check('verify_certificate', tc), v5=timed_check('verify_certificate_v5', tc))
        print('trim', r['id'], r['trim'], flush=True)
    with (OUT / 'run.jsonl').open('w') as f:
        for r in rows:
            f.write(json.dumps(r) + '\n')
    s = dict(n=len(rows), all_digests_match=all(r['ledger_match'] and r['cert_hash_match'] for r in rows),
             kinds=sorted({(r['format'], r['kind']) for r in rows}), all_v1=all(r['v1']['ok'] for r in rows), all_v5=all(r['v5']['ok'] for r in rows),
             v1_cpu=sorted(r['v1']['cpu'] for r in rows), lines=sorted(r['lines'] for r in rows),
             trimmed={r['id']: r.get('trim') for r in slow})
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:3])
