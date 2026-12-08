"""F111: compact class-representative certificates (no stored cover list).

F85's checker already enumerates every joint minimal cover from the source
(product over each group's minimal covers) and requires completeness over
that enumeration; the stored `covers` list only feeds F17's equality test.
compact_check = F17's front checks verbatim up to (excluding) the cover-list
comparison, then F85's checks (probes + precondition, signatures and
representatives, pruned covers, kernels by replay + DPLL, completeness).
Run on F107's 33 certificates with `covers` removed; forgery: a cover mapped
to a different-signature representative. File sizes before / after.

Run from the repository root: python3 -m experiments.claude_f111_compact_certificates
Written by Opus (Claude Opus 5.5) for todo.md task F111.
"""
from collections import Counter
import inspect
import json
from pathlib import Path
from time import process_time

import experiments.claude_f17_split_certificates as C17
import experiments.claude_f42_pinned_anchor as F42
import experiments.claude_f67_pruned_certificates as F67
import experiments.claude_f74_collapse_certificates as F74
import experiments.claude_f85_class_certificates as F85
import experiments.cnf_two_center_router as R

OUT = Path('experiments/results/claude-f111-compact-certificates')
SRC = Path('experiments/results/claude-f107-family3-certificates/certificates.json')


def build_front():
    src = inspect.getsource(C17.check)
    cut = src.index("    want = [[sorted(p for t in X_ for p in st_['classes'][t])")
    src = src[:cut].replace('def check(', 'def compact_front(', 1) + "    return True, 'accepted'\n"
    ns = {}
    exec(compile(src, '<f111 compact front>', 'exec'), C17.__dict__, ns)
    return ns['compact_front']


COMPACT_FRONT = build_front()


def compact_check(cnf, cert):
    saved = F67.F17_FRONT
    F67.F17_FRONT = COMPACT_FRONT
    try:
        return F85.check(cnf, cert)
    finally:
        F67.F17_FRONT = saved


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    import experiments.claude_f80_second_family as F80
    import experiments.claude_f101_third_family as F101
    import experiments.claude_f102_dense_third_family as F102
    raw = {x['sha256']: x['raw'] for mod in (F80, F101, F102) for x in mod.inputs()}
    certs = json.loads(SRC.read_text())
    compact = []
    rows, forgery = [], None
    for c in certs:
        cc = {k: v for k, v in c['certificate'].items() if k != 'covers'}
        compact.append(dict(c, certificate=cc))
        cnf = R.physical_normalize(raw[c['sha256']], Counter())
        with F42.both_sides():
            t0 = process_time()
            ok, why = compact_check(cnf, cc)
            t1 = process_time()
            if forgery is None:
                sig, ncov = F74.signatures(cnf)
                f = json.loads(json.dumps(cc))
                for gi, n in enumerate(ncov):
                    other = [cj for cj in range(n) if sig[(gi, cj)] != sig[(gi, 0)]]
                    if other:
                        f['rep'][gi][other[0]] = 0
                        break
                forgery = compact_check(cnf, f)[1]
        rows.append(dict(name=c['name'], verdict=why, check_cpu=round(t1 - t0, 3)))
        print(json.dumps(rows[-1]), flush=True)
    (OUT / 'certificates.json').write_text(json.dumps(compact))
    summary = dict(inputs=len(rows), accepted=sum(r['verdict'] == 'accepted' for r in rows), forgery=forgery,
                   bytes_before=SRC.stat().st_size, bytes_after=(OUT / 'certificates.json').stat().st_size,
                   check_cpu=round(sum(r['check_cpu'] for r in rows), 2))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
