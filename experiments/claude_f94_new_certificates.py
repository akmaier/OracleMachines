"""F94 (part 1): class-representative certificates for F93's new split refutations.

F93 adds split refutations not covered by F49 / F53 / F57 / F74 / F85: the 18
g = 10 UNSAT inputs (panel ten_groups) and family 2's f2_g6_17 and f2_g7_23.
Each gets F85's certificate (probes, per-group class representatives, pruned
representative covers and kernel hashes), made and checked under
F42.both_sides(); forgery on the first: a cover mapped to a different-
signature representative.

Run from the repository root: python3 -m experiments.claude_f94_new_certificates
Written by Opus (Claude Opus 5.5) for todo.md task F94.
"""
from collections import Counter
import json
from pathlib import Path
from time import process_time

import experiments.claude_f42_pinned_anchor as F42
import experiments.claude_f74_collapse_certificates as F74
import experiments.claude_f85_class_certificates as F85
import experiments.claude_f93_union as F93
import experiments.cnf_two_center_router as R

OUT = Path('experiments/results/claude-f94-new-certificates')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    want = set()
    for line in (F93.OUT / 'run.jsonl').read_text().splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            if r['new_step'] == 'f16_split' and (r['panel'] == 'ten_groups' or r['name'] in ('f2_g6_17', 'f2_g7_23')):
                want.add((r['panel'], r['name']))
    assert len(want) == 20
    rows, saved, forgery = [], [], None
    for x in F93.inputs():
        if (x['panel'], x['name']) not in want:
            continue
        cnf = R.physical_normalize(x['raw'], Counter())
        with F42.both_sides():
            t0 = process_time()
            cert = F85.make(cnf)
            t1 = process_time()
            ok, why = F85.check(cnf, cert) if cert else (False, 'no certificate')
            t2 = process_time()
            if forgery is None and cert:
                sig, ncov = F74.signatures(cnf)
                f = json.loads(json.dumps(cert))
                for gi, n in enumerate(ncov):
                    other = [cj for cj in range(n) if sig[(gi, cj)] != sig[(gi, 0)]]
                    if other:
                        f['rep'][gi][other[0]] = 0
                        break
                forgery = F85.check(cnf, f)[1]
        rows.append(dict(panel=x['panel'], name=x['name'], verdict=why, joint=len(cert['covers']) if cert else 0,
                         pruned=len(cert['pruned']) if cert else 0, kernels=len(cert['kernels']) if cert else 0,
                         make_cpu=round(t1 - t0, 3), check_cpu=round(t2 - t1, 3)))
        print(json.dumps(rows[-1]), flush=True)
        if cert:
            saved.append(dict(panel=x['panel'], name=x['name'], sha256=x['sha256'], certificate=cert))
    summary = dict(inputs=len(rows), accepted=sum(r['verdict'] == 'accepted' for r in rows), forgery=forgery,
                   check_cpu=round(sum(r['check_cpu'] for r in rows), 2), check_max=max(r['check_cpu'] for r in rows))
    (OUT / 'certificates.json').write_text(json.dumps(saved))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
