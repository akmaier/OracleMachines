"""F28: independent replay of F23's split refutations with F17's checker.

Inputs: every input F23 decided by the split step (new_step == 'f16_split'
in experiments/results/claude-f23-union/run.jsonl): F7's 32 two-group UNSAT
sources and F18's 47 multi-group UNSAT sources (g = 3, 4, 5), 79 in all;
hashes asserted against F23's rows. For each, F17's make_certificate emits a
certificate (clash literals, all joint minimal covers, strong-kernel hashes)
and F17's check replays it from the original clauses: the clash literal must
lie in the original demand rows, the cover list must equal all joint minimal
covers, and every strong kernel is rebuilt, hash-matched and refuted by an
independent DPLL (not Z3, not the router).
Both run under F21's tie-break, the deterministic group capture F23 uses; the
certificate cannot influence it.
Forgery per panel (first source): drop one cover.

Run from the repository root: python3 -m experiments.claude_f28_replay_split
Written by Opus (Claude Opus 5.5) for todo.md task F28.
"""
from collections import Counter
import json
from pathlib import Path
from time import process_time

import experiments.claude_f17_split_certificates as C
import experiments.claude_f22_union as F22
import experiments.cnf_two_center_router as R
from experiments.claude_f21_template_ties import tie_break

OUT = Path('experiments/results/claude-f28-replay-split')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    f23 = {}
    for line in Path('experiments/results/claude-f23-union/run.jsonl').read_text().splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            if r['new_step'] == 'f16_split':
                f23[(r['panel'], r['name'])] = r
    assert len(f23) == 79
    results, rows, saved, forgeries = Counter(), [], [], {}
    for x in F22.inputs():
        r = f23.get((x['panel'], x['name']))
        if r is None:
            continue
        assert r['sha256'] == x['sha256'] and r['truth'] is False
        cnf = R.physical_normalize(x['raw'], Counter())
        with tie_break():
            t0 = process_time()
            cert = C.make_certificate(cnf)
            t1 = process_time()
            ok, why = C.check(cnf, cert) if cert else (False, 'no_certificate')
            t2 = process_time()
            if x['panel'] not in forgeries and cert:
                forged = json.loads(json.dumps(cert))
                forged['covers'], forged['kernels'] = forged['covers'][1:], forged['kernels'][1:]
                forgeries[x['panel']] = C.check(cnf, forged)[1]
        results[f'{x["panel"]}|{why}'] += 1
        row = dict(panel=x['panel'], name=x['name'], verdict=why, covers=len(cert['covers']) if cert else 0,
                   make_cpu=round(t1 - t0, 3), check_cpu=round(t2 - t1, 3))
        rows.append(row)
        print(json.dumps(row), flush=True)
        if cert:
            saved.append(dict(panel=x['panel'], name=x['name'], sha256=x['sha256'], certificate=cert))
    summary = dict(results=dict(sorted(results.items())), forgeries=forgeries,
                   check_cpu_total=round(sum(r['check_cpu'] for r in rows), 2),
                   check_cpu_max=max(r['check_cpu'] for r in rows),
                   covers=dict(sorted(Counter(r['covers'] for r in rows).items())))
    (OUT / 'certificates.json').write_text(json.dumps(saved))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
