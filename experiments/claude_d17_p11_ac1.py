"""D17-P11 (A-D): the ac1-random-misses panel. Inputs and proofs from the committed December 16 noon bundle
(cnf-opus-dec16-noon/proofs/<id>.cnf, <id>.rup.gz), hashed against AC1's ledger and against X253's frozen ledger (A);
AC1's 24 rows reconciled per source (B); the first and last refutation in hash order wrapped as oracle-cert-1 and
checked by verifier/verify_certificate_v11.py in a separate process, plus the proof's sha256 against the noon
proof-audit (C).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_d17_p11_ac1 WORK
Written by Opus (Claude Opus 5.5) for todo.md task D17-P11.
"""
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys

OUT = Path('experiments/results/d17-p11-ac1')
P = Path('experiments/results/cnf-opus-dec16-noon/proofs')


def main(work):
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(l) for l in open('experiments/results/ac1-random-misses/run.jsonl')]
    x253 = {json.loads(l)['id']: json.loads(l) for l in open('experiments/results/x253-heldout13/j3/run.jsonl')}
    audit = {json.loads(l)['id']: json.loads(l) for l in open('experiments/results/cnf-opus-dec16-noon/proof-audit.jsonl')}
    ids = sorted({r['id'] for r in rows})
    A = []
    for i in ids:
        p = P / f'{i}.cnf'
        h = hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None
        led = next(r['sha256'] for r in rows if r['id'] == i)
        A.append(dict(id=i, bytes_present=p.exists(), sha256=h, matches_ac1=h == led,
                      matches_x253=h == x253.get(f'random3__{i.split("__")[1]}', x253.get(i, {})).get('sha256') if x253 else None))
    hashes = Counter(a['sha256'] for a in A)
    B = dict(sources=len(ids), rows=len(rows), per_arm={a: dict(Counter(r['result'] for r in rows if r['arm'] == a)) for a in ('cdcl', 'model')},
             unsat_ids=sorted(r['id'] for r in rows if r['arm'] == 'cdcl' and r['result'] == 'UNSAT'),
             model_found=sorted(r['id'] for r in rows if r['arm'] == 'model' and r['result'] != 'none'))
    C = []
    order = sorted(ids, key=lambda i: next(a['sha256'] for a in A if a['id'] == i))
    for i in (order[0], order[-1]):
        raw = (P / f'{i}.cnf').read_bytes()
        rup = gzip.decompress((P / f'{i}.rup.gz').read_bytes())
        (work / f'{i}.cnf').write_bytes(raw)
        (work / f'{i}.rup').write_bytes(rup)
        (work / f'{i}.cert.json').write_text(json.dumps(dict(format='oracle-cert-1', cnf_sha256=hashlib.sha256(raw).hexdigest(), kind='rup', proof=f'{i}.rup')))
        pr = subprocess.run([sys.executable, 'verifier/verify_certificate_v11.py', str(work / f'{i}.cert.json')], capture_output=True, text=True)
        C.append(dict(id=i, sha256=hashlib.sha256(raw).hexdigest(), proof_sha256=hashlib.sha256(rup).hexdigest(),
                      proof_matches_audit=audit.get(i, {}).get('proof_sha256') == hashlib.sha256(rup).hexdigest() if i in audit else None,
                      command='verifier/verify_certificate_v11.py', checker_sha256=hashlib.sha256(Path('verifier/verify_certificate_v11.py').read_bytes()).hexdigest(),
                      returncode=pr.returncode, output=pr.stdout.strip()[:100]))
        print(json.dumps(C[-1]), flush=True)
    res = dict(A=A, collisions=[h for h, c in hashes.items() if c > 1], B=B, C=C)
    (OUT / 'summary.json').write_text(json.dumps(res, indent=1))
    print(json.dumps(dict(A=[(a['id'], a['matches_ac1'], a['matches_x253']) for a in A], B=B), indent=0)[:2000])


if __name__ == '__main__':
    main(sys.argv[1])
