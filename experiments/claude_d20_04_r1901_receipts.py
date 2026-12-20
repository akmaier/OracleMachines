"""D20-04: the AC17 evidence behind R19-01 (pebbling d9748eb3, nine calls: arms v7k23 / v7k23t / v7j x three rounds).
Part 1 (inventory, read-only): for each of the nine receipts in experiments/results/r19-01-pebbling-low-load/run.json, the
files under SCRATCH/r1901/certs/<src16>__<arm>__<round>.* (source copy, cert.json, the proof file it names) with size and
sha256; witness cnf_sha256 vs source vs AC17's manifest sha256; the receipt's recorded fields (worker CPU, replay
'cert:ok'); whether a checker log or checker CPU was stored (R19-01 recorded neither: x207's replay returns the verdict
string only). Files copied content-addressed to ARCHIVE/objects/ (untracked).
Part 2 (labelled NEW, not a recovery): one fresh v11 check per distinct certificate (dedup by sha256 of cert + proof),
child CPU measured -- a lower-variance estimate of what the missing checker CPU would have been, reported separately; it
cannot turn an original receipt into a complete total.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_d20_04_r1901_receipts SCRATCH ARCHIVE
Written by Opus (Claude Opus 5.5) for todo.md task D20-04.
"""
import hashlib
import json
from pathlib import Path
import resource
import shutil
import subprocess
import sys

OUT = Path('experiments/results/d20-04-r1901-receipts')


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main(scratch, archive):
    objs = Path(archive) / 'objects'
    objs.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    certs = Path(scratch) / 'r1901' / 'certs'
    rec = json.loads(Path('experiments/results/r19-01-pebbling-low-load/run.json').read_text())
    src16, full = rec['source'], rec['sha256']
    rows, fresh = [], {}
    for r in rec['rows']:
        tag = f"{src16}__{r['arm']}__{r['round']}"
        files = {}
        for p in sorted(certs.glob(tag + '.*')):
            d = sha(p)
            files[p.name[len(tag) + 1:]] = dict(size=p.stat().st_size, sha256=d)
            if not (objs / d).exists():
                shutil.copyfile(p, objs / d)
        cert = json.loads((certs / f'{tag}.cert.json').read_text()) if 'cert.json' in files else {}
        proof = cert.get('proof')
        row = dict(round=r['round'], arm=r['arm'], load=r['load'], worker_cpu=r['cpu'], route=r['route'], replay=r.get('replay'),
                   kind=cert.get('kind'), proof_file=proof, proof_present=bool(proof) and (certs / proof).exists(),
                   files=files, source_matches_manifest=files.get('cnf', {}).get('sha256') == full,
                   witness_cnf_matches=cert.get('cnf_sha256') == full,
                   checker_cpu='missing (not recorded)', checker_log='missing (not stored)')
        key = (files.get('cert.json', {}).get('sha256'), files.get('rup', {}).get('sha256'))
        row['certificate_key'] = key
        if key not in fresh and key[0]:
            r0 = resource.getrusage(resource.RUSAGE_CHILDREN)
            v = subprocess.run([sys.executable, 'verifier/verify_certificate_v11.py', str(certs / f'{tag}.cert.json')], capture_output=True, text=True)
            r1 = resource.getrusage(resource.RUSAGE_CHILDREN)
            fresh[key] = dict(stdout_tail=v.stdout.strip()[-160:], rc=v.returncode,
                              cpu=round(r1.ru_utime - r0.ru_utime + r1.ru_stime - r0.ru_stime, 3))
        rows.append(row)
    for row in rows:
        row['NEW_fresh_check'] = fresh.get(row['certificate_key'])
        row['certificate_key'] = list(row['certificate_key'])
        print(json.dumps({k: v for k, v in row.items() if k != 'files'}), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(source=src16, sha256=full, rows=rows, distinct_certificates=len(fresh)), indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
