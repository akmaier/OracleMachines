"""D17-P10 (A-C): the ak6-mycielski-route panel. A: AK6's 29 sources rebuilt with AK6.sources() (AH4's 8 blinded
sources checked against AH4's manifest, M7 and the 20 perturbed controls under AK6's seeds), every byte string hashed,
collisions listed. B: AK6's run.jsonl reconciled per kind. C: for the first and last decided UNSAT source in hash order
the route's v13 certificate is rebuilt (AK6.recognize / AK6.certificate on the blinded clauses) and written as
oracle-cert-13 extended_rup beside the original bytes, then checked by verifier/verify_certificate_v13.py in a separate
process.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_d17_p10_ak6 WORK
Written by Opus (Claude Opus 5.5) for todo.md task D17-P10.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys

OUT = Path('experiments/results/d17-p10-ak6')


def main(work):
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ak6_mycielski_route as AK6
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    srcs = AK6.sources()
    A = []
    for s in srcs:
        raw = AC17.dimacs(s['cnf'])
        A.append(dict(kind=s['kind'], graph=s['graph'], colours=s['colours'], truth=s['truth'], sha256=hashlib.sha256(raw).hexdigest(),
                      clauses=len(s['cnf']), manifest_match=s.get('manifest_match')))
    rows = [json.loads(l) for l in open('experiments/results/ak6-mycielski-route/run.jsonl')]
    assert len(rows) == len(srcs)
    for a, r in zip(A, rows):
        a['recorded'] = dict(result=r['result'], clauses=r['clauses'])
        a['clauses_match'] = a['clauses'] == r['clauses']
    B = dict(rows=len(rows), by_kind={k: dict(Counter(r['result'] for r in rows if r['kind'] == k)) for k in sorted({r['kind'] for r in rows})},
             unsat_correct=sum(r['result'] == 'UNSAT' and r['truth'] is False for r in rows),
             wrong=sum(r['result'] == 'UNSAT' and r['truth'] is True for r in rows))
    dec = sorted([(a, s) for a, s in zip(A, srcs) if a['recorded']['result'] == 'UNSAT'], key=lambda x: x[0]['sha256'])
    C = []
    for a, s in (dec[0], dec[-1]):
        raw = AC17.dimacs(s['cnf'])
        nm = a['sha256'][:16]
        (work / f'{nm}.cnf').write_bytes(raw)
        cnf = [tuple(c) for c in s['cnf']]
        st, _ = AK6.colouring_structure(cnf)
        rec, why = AK6.recognize(cnf)
        AK6.ADJ = st[1]
        defs, proof = AK6.certificate(rec, max(abs(l) for c in cnf for l in c))
        (work / f'{nm}.cert.json').write_text(json.dumps(dict(format='oracle-cert-13', kind='extended_rup', cnf_sha256=a['sha256'],
                                                                defs=defs, proof=proof)))
        pr = subprocess.run([sys.executable, 'verifier/verify_certificate_v13.py', str(work / f'{nm}.cert.json')], capture_output=True, text=True)
        C.append(dict(graph=a['graph'], colours=a['colours'], sha256=a['sha256'], defs=len(defs), lines=len(proof),
                      command='verifier/verify_certificate_v13.py', checker_sha256=hashlib.sha256(Path('verifier/verify_certificate_v13.py').read_bytes()).hexdigest(),
                      returncode=pr.returncode, output=pr.stdout.strip()[:100]))
        print(json.dumps(C[-1]), flush=True)
    res = dict(A=A, collisions=[h for h, c in Counter(a['sha256'] for a in A).items() if c > 1], B=B, C=C)
    (OUT / 'summary.json').write_text(json.dumps(res, indent=1))
    print(json.dumps(dict(collisions=res['collisions'], manifest_ok=all(a['manifest_match'] in (True, None) for a in A),
                          clauses_ok=all(a['clauses_match'] for a in A), B=B), indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
