"""F53: F17 certificates for F50's g = 7 split refutations.

Every g = 7 input F50 decides with the split (128 joint covers each) gets
F17's make_certificate + check, both under F42.both_sides() (the rule F50's
group step uses); the checker rebuilds all 128 strong kernels from the
original clauses, matches hashes and refutes each with the independent DPLL.
The split cap is not involved: the certificate lists every joint minimal
cover. Forgery on the first source: drop one cover.

Run from the repository root: python3 -m experiments.claude_f53_seven_certificates
Written by Opus (Claude Opus 5.5) for todo.md task F53.
"""
from collections import Counter
import json
from pathlib import Path
from time import process_time

import experiments.claude_f17_split_certificates as C
import experiments.claude_f42_pinned_anchor as F42
import experiments.claude_f50_seven_in_dispatcher as F50
import experiments.cnf_two_center_router as R

OUT = Path('experiments/results/claude-f53-seven-certificates')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    want = {}
    for line in (F50.OUT / 'run.jsonl').read_text().splitlines():
        r = json.loads(line)
        if r['panel'] == 'seven_groups' and r['new'] and r['new_step'] == 'f16_split':
            want[r['name']] = r
    assert len(want) == 11
    rows, saved, forgery = [], [], None
    for x in F50.seven_group_inputs():
        r = want.get(x['name'])
        if r is None:
            continue
        assert r['sha256'] == x['sha256'] and r['truth'] is False
        cnf = R.physical_normalize(x['raw'], Counter())
        with F42.both_sides():
            t0 = process_time()
            cert = C.make_certificate(cnf)
            t1 = process_time()
            ok, why = C.check(cnf, cert) if cert else (False, 'no_certificate')
            t2 = process_time()
            if forgery is None and cert:
                forged = json.loads(json.dumps(cert))
                forged['covers'], forged['kernels'] = forged['covers'][1:], forged['kernels'][1:]
                forgery = C.check(cnf, forged)[1]
        rows.append(dict(name=x['name'], verdict=why, covers=len(cert['covers']) if cert else 0,
                         make_cpu=round(t1 - t0, 3), check_cpu=round(t2 - t1, 3)))
        print(json.dumps(rows[-1]), flush=True)
        if cert:
            saved.append(dict(name=x['name'], sha256=x['sha256'], certificate=cert))
    summary = dict(inputs=len(rows), accepted=sum(r['verdict'] == 'accepted' for r in rows),
                   covers=dict(Counter(r['covers'] for r in rows)), forgery_drop_one_cover=forgery,
                   check_cpu_total=round(sum(r['check_cpu'] for r in rows), 2),
                   check_cpu_max=max(r['check_cpu'] for r in rows))
    (OUT / 'certificates.json').write_text(json.dumps(saved))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
