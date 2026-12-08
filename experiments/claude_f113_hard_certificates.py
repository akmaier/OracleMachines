"""F113: compact class-representative certificates for the six formerly over-cap inputs.

f2_g8_19, f2_g8_20 (F80) and f3d_g8_7, 13, 23, 25 (F102), refuted by F110 at
cap 4,096: F85.make, stored without `covers` (F111), checked with F111's
compact checker under F42.both_sides(); forgery on the first: a cover mapped
to a different-signature representative.

Run from the repository root: python3 -m experiments.claude_f113_hard_certificates
Written by Opus (Claude Opus 5.5) for todo.md task F113.
"""
from collections import Counter
import json
from pathlib import Path
from time import process_time

import experiments.claude_f42_pinned_anchor as F42
import experiments.claude_f74_collapse_certificates as F74
import experiments.claude_f85_class_certificates as F85
import experiments.claude_f111_compact_certificates as F111
import experiments.cnf_two_center_router as R

OUT = Path('experiments/results/claude-f113-hard-certificates')
NAMES = ('f2_g8_19', 'f2_g8_20', 'f3d_g8_7', 'f3d_g8_13', 'f3d_g8_23', 'f3d_g8_25')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    import experiments.claude_f80_second_family as F80
    import experiments.claude_f102_dense_third_family as F102
    xs = [x for mod in (F80, F102) for x in mod.inputs() if x['name'] in NAMES]
    assert len(xs) == 6
    rows, saved, forgery = [], [], None
    for x in xs:
        cnf = R.physical_normalize(x['raw'], Counter())
        with F42.both_sides():
            t0 = process_time()
            cert = F85.make(cnf)
            cert = {k: v for k, v in cert.items() if k != 'covers'} if cert else None
            t1 = process_time()
            ok, why = F111.compact_check(cnf, cert) if cert else (False, 'no certificate')
            t2 = process_time()
            if forgery is None and cert:
                sig, ncov = F74.signatures(cnf)
                f = json.loads(json.dumps(cert))
                for gi, n in enumerate(ncov):
                    other = [cj for cj in range(n) if sig[(gi, cj)] != sig[(gi, 0)]]
                    if other:
                        f['rep'][gi][other[0]] = 0
                        break
                forgery = F111.compact_check(cnf, f)[1]
        rows.append(dict(name=x['name'], verdict=why, pruned=len(cert['pruned']) if cert else 0,
                         kernels=len(cert['kernels']) if cert else 0,
                         make_cpu=round(t1 - t0, 3), check_cpu=round(t2 - t1, 3)))
        print(json.dumps(rows[-1]), flush=True)
        if cert:
            saved.append(dict(name=x['name'], sha256=x['sha256'], certificate=cert))
    (OUT / 'certificates.json').write_text(json.dumps(saved))
    summary = dict(inputs=len(rows), accepted=sum(r['verdict'] == 'accepted' for r in rows), forgery=forgery,
                   check_cpu=round(sum(r['check_cpu'] for r in rows), 2),
                   bytes=(OUT / 'certificates.json').stat().st_size)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
