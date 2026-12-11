"""X41: explicit constructions under signed renamings on held-out renamed sources.

Held-out inputs: W24's renamed weak-PHP UNSAT sources (W10 panel:
sinz / totalizer / bubble / commander at k = 2, 3, 4, n = 12, 24, 48; W14's
`wphp_*` renamings), read from W24's prepared directory. These were built by
their own generators and renamings (not by this code).
Method: X46's recovery (sign-free key multiset recognition, unique-key flips,
group propagation, multiset confirmation; tolerant of clause order) with
the family list extended by V62 totalizer (W93's certificate), V72 bubble
(W44) and V72 commander (W70); the certificate is emitted in oracle-cert-4
form (X43: one carrier proof, signed refs) and checked by
verifier/verify_certificate_v4.py on the source's bytes.
Comparators: X3 (four cold arms, SAT side only) and W106 (cold v3) on the
same W24 sources.

Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_x41_renamed_heldout W24DIR
Written by Opus (Claude Opus 5.5) for todo.md task X41.
"""
import hashlib
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v72_heldout_encodings as V72
import experiments.claude_x43_signed_sharing as X43
import experiments.claude_x46_shuffle_recovery as X46

sys.path.insert(0, 'verifier')
import verify_certificate_v4 as V4   # noqa: E402
import verify_model as VM   # noqa: E402

OUT = Path('experiments/results/x41-renamed-heldout')


def extend():
    X46.FAMS.update(totalizer=lambda k, n: V62.wphp(k, n, False, 'totalizer'),
                    bubble=lambda k, n: V72.wphp(k, n, False, 'bubble'),
                    commander=lambda k, n: V72.wphp(k, n, False, 'commander'))
    base = X46.certificate

    def certificate(fam, k, n):
        if fam == 'totalizer':
            import experiments.claude_w93_totalizer_up_tree as W93
            return W93.certificate(n, k)[1]
        if fam == 'bubble':
            import experiments.claude_w44_bubble_proof as W44
            return W44.certificate(k, n, random.Random(41041))[1]
        if fam == 'commander':
            import experiments.claude_w70_commander_small as W70
            return W70.certificate(k, n)[1]
        return base(fam, k, n)
    X46.certificate = certificate


def main(w24dir):
    extend()
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'tmp'
    d.mkdir(exist_ok=True)
    srcs = json.loads((Path(w24dir) / 'sources.json').read_text())
    targets = [s for s in srcs if s['truth'] is False and 'renam' in s['aliases'][0]['name']
               and s['aliases'][0]['group'] in ('w10', 'w14')
               and any(f in s['aliases'][0]['name'] for f in ('sinz', 'totalizer', 'bubble', 'commander', 'order', 'adder'))]
    w106 = {r['id']: r for r in map(json.loads, open('experiments/results/w106-cold-v3/run.jsonl')) if r['panel'] == 'w24'}
    rows = []
    for s in targets:
        text = (Path(w24dir) / 'src' / f'{s["id"]}.cnf').read_bytes()
        cnf = [tuple(c) for c in VM.read_dimacs(text)]
        t0 = time.process_time()
        res, info = X46.recover(cnf, want_g=True)
        build = round(time.process_time() - t0, 2)
        row = dict(id=s['id'], group=s['aliases'][0]['group'], name=s['aliases'][0]['name'], clauses=len(cnf), build_cpu=build,
                   w106=w106.get(s['id'], {}).get('status'),
                   **{('matched' if a == 'family' else a): v for a, v in info.items()})
        if res is None:
            row['result'] = 'declined'
        else:
            body, G = res
            cert = X43.signed_cert(body, G)
            (d / 'r.cnf').write_bytes(text)
            p = d / 'r.cert.json'
            p.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=hashlib.sha256(text).hexdigest(), **cert)))
            t0 = time.process_time()
            ok, why = V4.verify(p)
            row.update(result='verified' if ok else 'rejected', reason=why, verify_cpu=round(time.process_time() - t0, 2))
        rows.append(row)
        print(json.dumps(row), flush=True)
    s = dict(n=len(rows), verified=sum(r['result'] == 'verified' for r in rows),
             within_10s=sum(r['result'] == 'verified' and r['build_cpu'] + r['verify_cpu'] <= 10 for r in rows),
             declined=[dict(name=r['name'], stage=r.get('stage'), reason=r.get('reason')) for r in rows if r['result'] == 'declined'],
             w106_open_now_verified=sum(r['result'] == 'verified' and r['w106'] != 'certified' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
