"""F49: F17 certificates for F43's split refutations under the both-sides rule.

F43 decides 120 UNSAT inputs with the clash-certified split, with the group
step running under F42's preferred_both_sides. F17's checker recaptures the
groups (capture_all) with whatever preferred_template is installed, so the
certificates are made AND checked under F42.both_sides() -- the rule F43
used. Everything else is F17 unchanged: clash literals in the original
demand rows, the cover list equal to all joint minimal covers, and every
strong kernel rebuilt, hash-matched and refuted by an independent DPLL.
Mismatch test: every both-sides certificate is also checked under F21's
tie_break (F23's rule). Where the anchor differs (F44: hit groups only) the
recomputed cover list differs and the checker must reject; elsewhere the
rules agree and the checker must accept.
Forgery per panel (first source): drop one cover.

Run from the repository root: python3 -m experiments.claude_f49_both_sides_certificates
Written by Opus (Claude Opus 5.5) for todo.md task F49.
"""
from collections import Counter
import json
from pathlib import Path
from time import process_time

import experiments.claude_f17_split_certificates as C
import experiments.claude_f42_pinned_anchor as F42
import experiments.claude_f43_union as F43
import experiments.cnf_two_center_router as R
from experiments.claude_f21_template_ties import tie_break

OUT = Path('experiments/results/claude-f49-both-sides-certificates')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    f43 = {}
    for line in (F43.OUT / 'run.jsonl').read_text().splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            if r['new'] and r['new_step'] == 'f16_split':
                f43[(r['panel'], r['name'])] = r
    assert len(f43) == 120
    results, mismatch, rows, saved, forgeries = Counter(), Counter(), [], [], {}
    for x in F43.inputs():
        r = f43.get((x['panel'], x['name']))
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
            if x['panel'] not in forgeries and cert:
                forged = json.loads(json.dumps(cert))
                forged['covers'], forged['kernels'] = forged['covers'][1:], forged['kernels'][1:]
                forgeries[x['panel']] = C.check(cnf, forged)[1]
            covers_both = F42.covers(cnf)
        with tie_break():
            other = C.check(cnf, cert)[1] if cert else 'no_certificate'
            covers_f21 = [len(c) for c in [C.minimal_covers(st['adj']) for st in C.recover(cnf)[1]]]
        results[f'{x["panel"]}|{why}'] += 1
        mismatch[f'{"agree" if covers_both == covers_f21 else "differ"}|{other}'] += 1
        row = dict(panel=x['panel'], name=x['name'], verdict=why, covers=len(cert['covers']) if cert else 0,
                   group_covers_both=covers_both, group_covers_f21=covers_f21, check_under_f21=other,
                   make_cpu=round(t1 - t0, 3), check_cpu=round(t2 - t1, 3))
        rows.append(row)
        print(json.dumps(row), flush=True)
        if cert:
            saved.append(dict(panel=x['panel'], name=x['name'], sha256=x['sha256'], certificate=cert))
    summary = dict(results=dict(sorted(results.items())), mismatch=dict(sorted(mismatch.items())),
                   forgeries=forgeries,
                   accepted=sum(r['verdict'] == 'accepted' for r in rows), inputs=len(rows),
                   check_cpu_total=round(sum(r['check_cpu'] for r in rows), 2),
                   check_cpu_max=max(r['check_cpu'] for r in rows),
                   covers=dict(sorted(Counter(r['covers'] for r in rows).items())))
    (OUT / 'certificates.json').write_text(json.dumps(saved))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
