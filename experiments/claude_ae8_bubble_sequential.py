"""AE8: AD11 left bubble at k = 3 open. Does a RUP-only map from sinz to bubble exist when every mapped sinz clause is
checked in PROOF ORDER (the target's local clauses plus all earlier mapped clauses as lemmas), as the lifted proof is?

Search: walk the sinz local clauses in their order; the first time a clause mentions an unmapped sinz auxiliary a(i, j),
try the bubble candidates with a(i, j)'s least-model function (AD11's fingerprints; impossible counts -> the forced-false
variable; a(0, 0) -> v_0) in order, accept the first under which the mapped clause is RUP against an incremental engine
(verify_certificate.RUP) holding the target's local clauses and every accepted line; then add the line. If no candidate
works, the position is reported (greedy, no backtracking: a failure is 'not found by this search', not a proof of
non-existence). A complete map is checked as AC7 does: all mapped local lines + mapped sinz proof by RUP against the
target + v4's sequential counter.
Grid: k = 2, 3 and n = 20, 48 (k = 2 as control: AD11 found maps there).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ae8_bubble_sequential
Written by Opus (Claude Opus 5.5) for todo.md task AE8.
"""
import json
from pathlib import Path
import random
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate as V1   # noqa: E402

OUT = Path('experiments/results/ae8-bubble-sequential')


def run_one(k, n):
    import experiments.claude_ac7_encoding_transport as AC7
    import experiments.claude_ad11_counter_maps as AD11
    t0 = time.process_time()
    P = AC7.family_proof('sinz', k, n)
    lits = P['lits']
    m = len(lits)
    top = max([abs(l) for c in P['local'] for l in c] + [abs(l) for l in lits])
    local = AD11.target_hole('bubble', lits, k, top)
    xs = AD11.samples(m, k, random.Random(f'ad11:{k}:{n}'))
    fp = AD11.fingerprints(lits, local, xs)
    by_fp = {}
    for v, f in fp.items():
        by_fp.setdefault(f, []).append(v)
    forced_false = next((-c[0] for c in local if len(c) == 1 and c[0] < 0), None)
    la = AC7.layout(lits, P['local'])
    key_of = {v: key for key, v in la.items()}
    cands = {}
    for (i, j), v in la.items():
        th = tuple(sum(x[:i + 1]) >= j + 1 for x in xs)
        if i == 0 and j == 0:
            cands[v] = [lits[0]]
        elif not any(th) and j > i:
            cands[v] = [forced_false]
        else:
            cands[v] = list(by_fp.get(th, []))
    eng = V1.RUP(V1.normalize([list(c) for c in local]))
    phi = {v: v for v in lits}
    lines = []
    stuck = None
    for c in P['local']:
        new = [abs(l) for l in c if abs(l) not in phi]
        new = list(dict.fromkeys(new))
        ok = False
        if not new:
            ln = [(1 if l > 0 else -1) * phi[abs(l)] for l in c]
            ok = any(-l in ln for l in ln) or eng.implied(ln)
        else:
            import itertools
            for combo in itertools.product(*[cands.get(v, [])[:6] for v in new]):
                trial = dict(phi)
                trial.update(zip(new, combo))
                ln = [(1 if l > 0 else -1) * trial[abs(l)] for l in c]
                if any(-l in ln for l in ln) or eng.implied(ln):
                    phi = trial
                    ok = True
                    break
        if not ok:
            stuck = dict(clause=list(c), new=[key_of.get(v) for v in new], candidates=[len(cands.get(v, [])) for v in new])
            break
        ln = [(1 if l > 0 else -1) * phi[abs(l)] for l in c]
        lines.append(ln)
        eng.add(ln)
    row = dict(k=k, n=n, m=m, mapped=len(phi) - len(lits), sinz_aux=len(la), search_cpu=round(time.process_time() - t0, 3))
    if stuck:
        row.update(result='stuck', stuck=stuck, lines_accepted=len(lines))
        return row
    src_top, dst_top = top, max([abs(l) for c in local for l in c] + [abs(l) for l in lits])
    mp = lambda l: (1 if l > 0 else -1) * (phi[abs(l)] if abs(l) <= src_top else abs(l) - src_top + dst_top)
    lifted = lines + [[mp(l) for l in c] for c in P['proof']]
    ok, why, cpu = AC7.check_hole(lits, local, k, lifted)
    row.update(result='map found' if ok else 'map found, proof rejected', why=why, lifted_lines=len(lifted), check_cpu=cpu)
    for kk in (k - 1, k + 1):
        ok2, _, _ = AC7.check_hole(lits, local, kk, lifted)
        row[f'claimed_at_k={kk}'] = 'accepted' if ok2 else 'rejected'
    return row


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for k in (2, 3):
        for n in (20, 48):
            r = run_one(k, n)
            rows.append(r)
            print(json.dumps(r), flush=True)
    (OUT / 'run.json').write_text(json.dumps(rows, indent=1))


if __name__ == '__main__':
    main()
