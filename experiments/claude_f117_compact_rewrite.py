"""F117: compact forms (F111) of F85's and F94's class-representative certificates.

F107's 33 were rewritten by F111. Here F85's 9 and F94's 20 certificates
lose their `covers` list and are checked with F111's compact checker under
F42.both_sides(). One forgery per source file: a cover mapped to a
representative with a different signature (F111's forgery); if no group has
two signatures, the last kernel hash is dropped instead. Sources are looked
up by hash in F114's inputs.

Run from the repository root: python3 -m experiments.claude_f117_compact_rewrite
Written by Opus (Claude Opus 5.5) for todo.md task F117.
"""
from collections import Counter
import json
from pathlib import Path
from time import process_time

import experiments.claude_f42_pinned_anchor as F42
import experiments.claude_f74_collapse_certificates as F74
import experiments.claude_f111_compact_certificates as F111
import experiments.claude_f114_union as F114
import experiments.cnf_two_center_router as R

OUT = Path('experiments/results/claude-f117-compact-rewrite')
RES = Path('experiments/results')
SOURCES = (('F85', 'claude-f85-class-certificates'), ('F94', 'claude-f94-new-certificates'))


def forge(cnf, cc):
    sig, ncov = F74.signatures(cnf)
    f = json.loads(json.dumps(cc))
    for gi, n in enumerate(ncov):
        other = [cj for cj in range(n) if sig[(gi, cj)] != sig[(gi, 0)]]
        if other:
            f['rep'][gi][other[0]] = 0
            return 'representative with a different signature', f
    f['kernels'] = f['kernels'][:-1]
    return 'last kernel hash dropped', f


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    raw = {x['sha256']: x['raw'] for x in F114.inputs()}
    summary, rows = {}, []
    for label, path in SOURCES:
        src = RES / path / 'certificates.json'
        certs = json.loads(src.read_text())
        compact, forgery, cpu, acc = [], None, 0.0, 0
        for c in certs:
            cc = {k: v for k, v in c['certificate'].items() if k != 'covers'}
            compact.append(dict(c, certificate=cc))
            cnf = R.physical_normalize(raw[c['sha256']], Counter())
            with F42.both_sides():
                t0 = process_time()
                ok, why = F111.compact_check(cnf, cc)
                t1 = process_time()
                if forgery is None:
                    kind, f = forge(cnf, cc)
                    fok, fwhy = F111.compact_check(cnf, f)
                    forgery = dict(name=c['name'], kind=kind, accepted=fok, reason=fwhy)
            cpu += t1 - t0
            acc += ok
            rows.append(dict(source=label, name=c['name'], verdict=why, check_cpu=round(t1 - t0, 3)))
            print(json.dumps(rows[-1]), flush=True)
        dst = OUT / f'{label.lower()}-compact-certificates.json'
        dst.write_text(json.dumps(compact))
        summary[label] = dict(certificates=len(certs), accepted=acc, forgery=forgery,
                              bytes_before=src.stat().st_size, bytes_after=dst.stat().st_size,
                              check_cpu=round(cpu, 1))
        print(json.dumps({label: summary[label]}), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))


if __name__ == '__main__':
    main()
