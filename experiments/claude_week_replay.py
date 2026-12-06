"""Replay the decisive checks of the Dec 7-12 Opus results from a given checkout.

Usage (from the repository root of the checkout to test, e.g. a clean
`git worktree add /tmp/om-review <reviewed-revision>`):

    python3 -m experiments.claude_week_replay

Each check re-runs the decisive part of one result with fresh discovery and
independent verification (models on original clauses, Z3 or exhaustive
refutation of kernels, certificate replay, forged-certificate rejection) and
prints one line per check plus a summary table. Long panels are trimmed to
their decisive instances; the full commands are listed in each result file.

Written by Opus (Claude Opus 5.5) for todo.md task "Reproduce and hand back the week's result".
"""
from collections import Counter
from itertools import product
import json
import subprocess
import time

CHECKS = []


def check(name):
    def wrap(f):
        CHECKS.append((name, f))
        return f
    return wrap


@check('Mon: cycle repair decides the 4 open controls; forgeries rejected')
def monday():
    import experiments.claude_cycle_repair as C
    import experiments.cnf_two_center_router as R
    from experiments.measure_cnf_completed_templates import HELD_OUT, conflicting_source
    from experiments.measure_cnf_one_bit_bounds import oracle, presentation
    from experiments.measure_cnf_one_type_repair import trial
    out = []
    for sat in (True, False):
        raw, *_ = conflicting_source(sat)
        for sh in (None, HELD_OUT):
            src, _ = presentation(raw, sh)
            r = trial(src, sat, C.repaired_route, cutoff=True)
            assert r['answer'] == sat and r['within_budget']
            if not sat:
                cnf = R.physical_normalize(src, Counter())
                with C.patched():
                    layer = R.replay(cnf, R.discover(cnf, Counter(), completion=True), Counter(), completion=True)
                assert oracle(layer.weak) is False
            out.append(r['cpu_seconds'])
    raw, *_ = conflicting_source(True)
    forg = C.forgery_tests(R.physical_normalize(raw, Counter()))
    assert all(v.startswith('rejected') for v in forg.values())
    return f'4/4 decided (max {max(out):.3f} s), {len(forg)}/{len(forg)} forgeries rejected'


@check('Tue: iterated repair + reverse-delete reaches floor(r/2) and decides')
def tuesday():
    import experiments.claude_repair_compose as X
    import experiments.cnf_two_center_router as R
    from experiments.measure_cnf_completed_templates import essential_family
    from experiments.measure_cnf_one_bit_bounds import CUBE, presentation
    from experiments.measure_cnf_one_type_repair import trial
    n = 0
    for r in (2, 5, 8, 16):
        for sat in (True, False):
            base, _ = essential_family([] if sat else CUBE, r, paired_defects=True)
            for sh in (None, X.NEW_SHUFFLE):
                src, _ = presentation(base, sh)
                res = trial(src, sat, X.iterated_route, cutoff=True)
                cnf = R.physical_normalize(src, Counter())
                with X.patched():
                    cert = R.discover(cnf, Counter(), completion=True)
                steps = sum(len(rep) for rep in cert['repairs'] if isinstance(rep, list))
                assert res['answer'] == sat and steps == r // 2
                n += 1
    return f'{n}/{n} decided with exactly floor(r/2) set-asides (r <= 16)'


@check('Wed: matched pair, pairwise counterexample, 2-SAT route on all 2-CNF tables')
def wednesday():
    import experiments.claude_choice_interaction as W
    m = W.matched_pair()
    assert W.opposite_required_demands() == 2
    assert m['tuple_good_in_sat_member_fails_in_unsat_member'] and m['pairwise_consistent_but_globally_unsat']
    stats = W.panel_two_cnf()
    assert stats['inputs'] == 8190 and stats['route_SAT'] + stats['route_no_choice'] == 8190
    return f"matched pair + pairwise counterexample hold; 2-SAT agrees on {stats['inputs']} inputs"


@check('Thu: guarded inputs under unseen renamings (depth/width/paired)')
def thursday():
    import experiments.claude_presentation_robustness as T
    rows = T.guarded_panel()
    assert all(r['attribution'] == 'decided' for r in rows)
    return f'{len(rows)}/{len(rows)} decided, peak {max(r["peak_group_types"] for r in rows)} types/group'


@check('Fri: baseline hashes and the recognizer decline reason on all 91 non-selector inputs')
def friday():
    from hashlib import sha256
    import experiments.cnf_two_center_router as R
    import experiments.claude_union_outside_selectors as F
    from experiments.measure_cnf_complementary_bounds import HISTORICAL_ROWS, PRIOR
    from experiments.measure_cnf_one_bit_bounds import REPORT, scaling_source
    data = REPORT.read_bytes()
    base = json.loads(HISTORICAL_ROWS.read_bytes())['historical']
    prior = json.loads(PRIOR.read_bytes())['historical']
    assert sha256(data).hexdigest() == base['archive_sha256'] == prior['archive_sha256']
    cases = json.loads(data)['cases']
    reasons = Counter()
    for panel in ('archive', 'random'):
        for row in base[panel]:
            raw = cases[row['id']]['source'] if panel == 'archive' else scaling_source(100, row['id'])
            reasons[F.decline_reason(R.physical_normalize(raw, Counter()))] += 1
    assert reasons == Counter(overlapping_wide_scopes=91)
    return 'hashes verified; 91/91 decline at overlapping_wide_scopes'


@check('Sat: star counterexample to minimality; watch prediction')
def saturday():
    import experiments.claude_challenge_claim as S
    watch = S.watch_prediction()
    assert watch == {0: 1066, 1: 2304, 2: 726}
    rows = [r for r in S.star_panel() if r['r'] == 8]
    gap = [r for r in rows if r['set_asides'] == r['k'] and r['minimum'] == 1]
    assert gap and all(r['decided'] == r['sat'] for r in rows)
    return f'watch 1066/2304/726 reproduced; star gap 7 vs 1 on {len(gap)}/{len(rows)} renamings, all decided'


def main():
    rev = subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(['git', 'status', '--porcelain'], capture_output=True, text=True).stdout.strip()
    print(f'revision {rev}  working tree {"DIRTY" if dirty else "clean"}', flush=True)
    results = []
    for name, f in CHECKS:
        t0 = time.process_time()
        try:
            msg, ok = f(), True
        except Exception as exc:  # report and continue
            msg, ok = f'FAILED: {type(exc).__name__}: {exc}', False
        results.append(dict(check=name, ok=ok, detail=msg, cpu_seconds=round(time.process_time() - t0, 1)))
        print(json.dumps(results[-1]), flush=True)
    print(json.dumps(dict(revision=rev, clean=not dirty, passed=sum(r['ok'] for r in results),
                          total=len(results)), indent=1))
    return 0 if all(r['ok'] for r in results) else 1


if __name__ == '__main__':
    raise SystemExit(main())
