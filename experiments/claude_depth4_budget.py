"""Depth 3 versus depth 4 at 100k and 1M unit-propagation calls on the 43 hard scaling draws.

Inputs: the UNSAT draws at n = 80 and n = 100 of the fixed-density scaling
experiment (claude_probe_scaling: m = 4n, seeds "claude-scaling-v1:<n>:<i>",
200 draws per size). They are re-identified by Z3 (43 expected: 28 + 15).

Each draw runs four independent searches: depth 3 and depth 4, each with a
budget of 100,000 and of 1,000,000 UP calls counted across all nesting
levels (claude_probe_scaling.run_depth: same probe order, same guarded
lemmas). Outcomes are refuted / fixed_point / budget; every refutation is
replayed with rup_check inside run_depth.

Classification per draw:
  * refuted at depth 3 within 100k                       -> d3_100k
  * else refuted at depth 3 within 1M                    -> more_budget_same_depth
  * else refuted at depth 4 within 100k or 1M            -> d4_only_within_cap
  * else                                                  -> open (fixed points and
                                                             budget exhaustions kept apart)
The 100k depth-3 outcomes must reproduce the saved scaling run.

Run from the repository root: python3 -m experiments.claude_depth4_budget [--workers 10]
Use --save to archive the measurements and proofs and --verify to replay them.
"""
import argparse
from collections import Counter
import gzip
from hashlib import sha256
import json
from multiprocessing import Pool
from pathlib import Path
from statistics import median

from experiments.claude_probe_scaling import DRAWS, RESULT as SCALING, classify, run_depth, source
from experiments.verify_cnf_frontier_certificates import rup_check

SIZES = (80, 100)
BUDGETS = (100_000, 1_000_000)
DEPTHS = (3, 4)
RESULT = Path('experiments/results/cnf-depth4-budget')


def unsat_draw(task):
    n, i = task
    return (n, i) if not classify(source(n, i)) else None


def work(task):
    n, i = task
    clauses = source(n, i)
    row = dict(n=n, draw=i)
    proofs = {}
    for depth in DEPTHS:
        for budget in BUDGETS:
            entry = run_depth(clauses, depth, budget)
            proof = entry.pop('proof', None)
            if proof is not None:
                if depth in proofs and proofs[depth] != proof:
                    raise ValueError(f'Proof changed with budget for {task} at depth {depth}')
                proofs[depth] = proof
            row[f'd{depth}_{budget // 1000}k'] = entry
    row['class'] = draw_class(row)
    check_budgets(row)
    return row, {f'{n}/{i}/{depth}': proof for depth, proof in proofs.items()}


def check_run(run, budget):
    outcome = run['outcome']
    charge = run['up_calls']
    if outcome not in ('refuted', 'fixed_point', 'budget') or not 1 <= charge <= budget:
        raise ValueError('Invalid outcome or propagation charge')
    if outcome == 'budget' and charge != budget:
        raise ValueError('Incomplete charge for exhausted budget')
    if (outcome == 'refuted') != ('proof_lemmas' in run):
        raise ValueError('Inconsistent proof metadata')


def check_budgets(row):
    for depth in DEPTHS:
        for budget in BUDGETS:
            check_run(row[f'd{depth}_{budget // 1000}k'], budget)
        small, large = row[f'd{depth}_100k'], row[f'd{depth}_1000k']
        check_pair(small, large, BUDGETS[0])


def check_pair(small, large, limit):
    if small['outcome'] == 'budget':
        if large['up_calls'] <= limit:
            raise ValueError('Larger search disagrees with exhausted smaller search')
    elif any(small.get(k) != large.get(k) for k in ('outcome', 'up_calls', 'clause_visits', 'probes', 'proof_lemmas')):
        raise ValueError('Completed search changed at the larger budget')


def draw_class(row):
    if row['d3_100k']['outcome'] == 'refuted':
        return 'd3_100k'
    if row['d3_1000k']['outcome'] == 'refuted':
        return 'more_budget_same_depth'
    if 'refuted' in (row['d4_100k']['outcome'], row['d4_1000k']['outcome']):
        return 'd4_only_within_cap'
    return 'open'


def summarize(rows):
    summary = {}
    for n in SIZES:
        group = [r for r in rows if r['n'] == n]
        entry = dict(unsat=len(group), classes=dict(Counter(r['class'] for r in group)))
        for key in ('d3_100k', 'd3_1000k', 'd4_100k', 'd4_1000k'):
            runs = [r[key] for r in group]
            refuted = sorted(e['up_calls'] for e in runs if e['outcome'] == 'refuted')
            entry[key] = dict(outcomes=dict(Counter(e['outcome'] for e in runs)),
                              total_up_calls=sum(e['up_calls'] for e in runs),
                              total_clause_visits=sum(e['clause_visits'] for e in runs),
                              refuted_up_calls_median=median(refuted) if refuted else None,
                              refuted_up_calls_max=refuted[-1] if refuted else None,
                              proof_lemmas_max=max((e.get('proof_lemmas', 0) for e in runs), default=0))
        entry['d4_cheaper_than_d3_when_both_refute_at_1M'] = sum(
            r['d4_1000k']['up_calls'] < r['d3_1000k']['up_calls'] for r in group
            if r['d3_1000k']['outcome'] == r['d4_1000k']['outcome'] == 'refuted')
        entry['both_refute_at_1M'] = sum(
            r['d3_1000k']['outcome'] == r['d4_1000k']['outcome'] == 'refuted' for r in group)
        summary[str(n)] = entry
    return summary


def design():
    return dict(sizes=list(SIZES), budgets=list(BUDGETS), depths=list(DEPTHS),
                scaling_sha256=sha256(SCALING.read_bytes()).hexdigest())


def check_report(report, proofs):
    if report['design'] != design():
        raise ValueError('Sampling reference or search design differs')
    baseline = json.loads(SCALING.read_bytes())
    original = {(r['n'], r['draw']): r['depth3'] for r in baseline['rows']
                if r['n'] in SIZES and not r['sat']}
    seen = set()
    used = set()
    refutations = 0
    for row in report['rows']:
        key = row['n'], row['draw']
        if key in seen or key not in original:
            raise ValueError(f'Duplicate or unknown draw {key}')
        seen.add(key)
        check_budgets(row)
        if row['class'] != draw_class(row):
            raise ValueError(f'Incorrect budget class for {key}')
        previous = original[key].copy()
        old_proof = previous.pop('proof', None)
        if previous != row['d3_100k']:
            raise ValueError(f'100k search differs from the original measurement on {key}')
        clauses = source(*key)
        for depth in DEPTHS:
            proof_key = f'{key[0]}/{key[1]}/{depth}'
            counts = [row[f'd{depth}_{b // 1000}k']['proof_lemmas'] for b in BUDGETS
                      if row[f'd{depth}_{b // 1000}k']['outcome'] == 'refuted']
            if not counts:
                continue
            lemmas = proofs[proof_key]
            if any(k != len(lemmas) for k in counts) or not rup_check(clauses, lemmas):
                raise ValueError(f'Invalid proof for {proof_key}')
            if depth == 3 and old_proof is not None and lemmas != old_proof:
                raise ValueError(f'100k proof differs from scaling archive for {proof_key}')
            refutations += len(counts)
            used.add(proof_key)
    if seen != original.keys() or used != proofs.keys() or report['summary'] != summarize(report['rows']):
        raise ValueError('Incomplete draws or proofs, or incorrect summary')
    return refutations


# Follow up only on draws still open in both million-call arms.
FOLLOWUP = ((3, 5_000_000), (4, 5_000_000), (5, 1_000_000), (5, 5_000_000))


def extra_run(task):
    n, draw, depth, budget = task
    stats = run_depth(source(n, draw), depth, budget)
    return dict(n=n, draw=draw, depth=depth, budget=budget, **stats)


def check_extra(report, rows, proofs):
    remaining = {(r['n'], r['draw']): r for r in report['rows'] if r['class'] == 'open'}
    expected = {(n, i, d, b) for n, i in remaining for d, b in FOLLOWUP}
    used = set()
    for row in rows:
        key = row['n'], row['draw'], row['depth'], row['budget']
        if key not in expected:
            raise ValueError(f'Unexpected follow-up {key}')
        expected.remove(key)
        check_run(row, row['budget'])
        if row['depth'] in DEPTHS:
            check_pair(remaining[key[:2]][f"d{row['depth']}_1000k"], row, BUDGETS[-1])
        if row['outcome'] == 'refuted':
            proof_key = f"{row['n']}/{row['draw']}/{row['depth']}"
            proof = proofs[proof_key]
            if len(proof) != row['proof_lemmas'] or (proof_key not in used and not rup_check(source(*key[:2]), proof)):
                raise ValueError(f'Invalid follow-up proof for {key}')
            used.add(proof_key)
    if expected or used != proofs.keys():
        raise ValueError('Missing follow-up runs or extraneous proofs')
    runs = {(r['n'], r['draw'], r['depth'], r['budget']): r for r in rows}
    for n, i in remaining:
        check_pair(runs[n, i, 5, 1_000_000], runs[n, i, 5, 5_000_000], 1_000_000)


def write_proofs(path, proofs):
    payload = json.dumps(proofs, separators=(',', ':'), sort_keys=True).encode()
    path.write_bytes(gzip.compress(payload, mtime=0))


def save_followup(report, rows):
    proofs = {}
    for row in rows:
        proof = row.pop('proof', None)
        if proof is not None:
            key = f"{row['n']}/{row['draw']}/{row['depth']}"
            if key in proofs and proofs[key] != proof:
                raise ValueError(f'Follow-up proof changed with budget for {key}')
            proofs[key] = proof
    check_extra(report, rows, proofs)
    write_proofs(RESULT / 'followup-proofs.json.gz', proofs)
    (RESULT / 'followup.json').write_text(json.dumps(rows, indent=1) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers', type=int, default=10)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--save', action='store_true')
    modes.add_argument('--verify', action='store_true')
    modes.add_argument('--followup', action='store_true', help='Run and save the tests on both remaining draws')
    args = parser.parse_args()
    if args.followup:
        report = json.loads((RESULT / 'summary.json').read_bytes())
        tasks = [(r['n'], r['draw'], d, b) for r in report['rows'] if r['class'] == 'open'
                 for d, b in FOLLOWUP]
        with Pool(args.workers) as pool:
            rows = pool.map(extra_run, tasks)
        save_followup(report, rows)
        return
    if args.verify:
        report = json.loads((RESULT / 'summary.json').read_bytes())
        proofs = json.loads(gzip.decompress((RESULT / 'proofs.json.gz').read_bytes()))
        count = check_report(report, proofs)
        extra = json.loads((RESULT / 'followup.json').read_bytes())
        extra_proofs = json.loads(gzip.decompress((RESULT / 'followup-proofs.json.gz').read_bytes()))
        check_extra(report, extra, extra_proofs)
        print(f"Verified {count} refuted runs using {len(proofs)} distinct draw/depth proofs, "
              f"plus {len(extra_proofs)} distinct follow-up proofs on {len(extra)} runs.")
        return
    with Pool(args.workers) as pool:
        draws = [d for d in pool.map(unsat_draw, [(n, i) for n in SIZES for i in range(DRAWS)]) if d]
        records = pool.map(work, draws, chunksize=1)
    rows = [r for r, _ in records]
    # Normalize tuples to the JSON representation before comparing archived lemmas.
    proofs = {k: list(map(list, p)) for _, group in records for k, p in group.items()}
    report = dict(design=design(), summary=summarize(rows), rows=rows)
    check_report(report, proofs)
    if args.save:
        RESULT.mkdir(parents=True, exist_ok=True)
        write_proofs(RESULT / 'proofs.json.gz', proofs)
        (RESULT / 'summary.json').write_text(json.dumps(report, indent=1) + '\n')
    else:
        print(json.dumps(report, indent=1))


if __name__ == '__main__':
    main()
