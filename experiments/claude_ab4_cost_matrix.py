"""AB4: proof / recognition costs on the counter chains, four cells: {explicit table, adder} x {canonical labels, random}.

Frozen grid (common to all four cells): widths s = 2, 3, 4, 5, 6; lengths t = 4, 16, 64; end restrictions R as in
X150 (UNSAT: the reachable set S_t = {t .. 2t mod 2^s} plus three seeded extra values; SAT: that minus one reachable
value; seed 'x150:<s>:<t>'). Encodings: table = Y11.build(s, t, R) (AA16's domain), adder = AA5.adder_build(s, t, R)
(X150's domain), both in the generators' canonical numbering; random labels = the same CNF under a seeded signed
permutation and clause shuffle ('ab4:<enc>:<s>:<t>:<tag>').
Recognizers (every one is run on every source, in this fixed order; each in its own budget):
  table_guard   AB1's guarded AA16 recognizer (exact; canonical numbering only)
  adder_guard   AB2's guarded X150 recognizer (exact; canonical numbering only)
  syntactic     X154's blind ripple-adder recovery (any signed numbering; ripple gate shapes only)
  probing       X184's encoding-agnostic probing recovery (any signed numbering; x / c layers only)
Pipeline per source: the first recognizer (in the order above) that accepts gives (s, t, R) and a variable map; the
time of recognizers that ran and declined before it is the declined work.
Construction: exact recognizers -> AA16.decide (table; Y11 lemmas) or X150.decide (adder); blind recognizers ->
X150.decide in template numbering, lemma lines (x variables only, identical numbering in Y11 and AA5) or the model's
x / c values mapped through the recovered literals (models extended to the other variables by unit propagation).
Checking: check_rup of the mapped lines on the source, or every clause under the model.
Budget: each recognizer and each of construction / checking gets 10 s CPU (V93 slice); a source is decided when the
pipeline accepts and the check passes within its budgets.
Reported per cell and per (s, t): decided / declined by every recognizer, the pipeline's recognition / declined /
construction / checking CPU, certificate lines and bytes, and the generators no recognizer accepts.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ab4_cost_matrix [summary]
Written by Opus (Claude Opus 5.5) for todo.md task AB4.
"""
from collections import Counter
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_aa16_fixed_scheme as AA16
import experiments.claude_aa5_reachable_table as AA5
import experiments.claude_ab1_guarded_recognizer as AB1
import experiments.claude_ab2_adder_recognizer_audit as AB2
import experiments.claude_ab3_signed_recovery as AB3
import experiments.claude_v93_cdcl_slice as V93
import experiments.claude_x150_adder_route as X150
import experiments.claude_x154_blind_adder as X154
import experiments.claude_x162_other_adders as X162
import experiments.claude_x184_fast_recovery as X184
import experiments.claude_y11_recursive_rule as Y11

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402

OUT = Path('experiments/results/ab4-cost-matrix')
WIDTHS, LENGTHS, BUDGET = (2, 3, 4, 5, 6), (4, 16, 64), 10.0


def sliced(fn):
    t0 = time.process_time()
    try:
        r = V93.run_slice(fn, BUDGET)
        status = 'ok' if r is not None else 'budget'
    except (V93.Slice, TimeoutError):
        r, status = None, 'budget'
    except Exception as e:
        r, status = None, f'error:{type(e).__name__}'
    return r, status, round(time.process_time() - t0, 4)


def exact_map(s, t):
    n = (t + 1) * s + t
    return {('x', j, b): j * s + b + 1 for j in range(t + 1) for b in range(s)} | {('c', j): (t + 1) * s + j for j in range(1, t + 1)}


def recognizers():
    def table_guard(cnf):
        r = AB1.recognize_guarded(cnf)
        return None if r is None else ('table', r[0], r[1], r[2], exact_map(r[0], r[1]))

    def adder_guard(cnf):
        r = AB2.recognize_guarded(cnf)
        return None if r is None else ('adder', r[0], r[1], r[2], exact_map(r[0], r[1]))

    def syntactic(cnf):
        r = X154.recover(cnf)
        if r is None:
            return None
        s, t, R, tv = r
        x = lambda j, b: j * s + b + 1
        c = lambda j: (t + 1) * s + j
        lit = {('x', j, b): tv[x(j, b)] for j in range(t + 1) for b in range(s)} | {('c', j): tv[c(j)] for j in range(1, t + 1)}
        return ('blind', s, t, R, lit)

    def probing(cnf):
        r = X184.recover_fast(cnf)
        if r is None:
            return None
        s, t, R, lit = r
        return ('blind', s, t, R, {k: v for k, v in lit.items() if k[0] in ('x', 'c')})
    return [('table_guard', table_guard), ('adder_guard', adder_guard), ('syntactic', syntactic), ('probing', probing)]


def construct_and_check(cnf, rec):
    kind, s, t, R, lit = rec
    if kind == 'table':
        verdict, cert, lines, props, S = AA16.decide(s, t, R)
        if verdict == 'SAT':
            return verdict, (lambda: bool(cert)), 0
        return verdict, (lambda: VC.check_rup(VC.normalize([list(c) for c in cnf]), cert)[0]), len(cert)
    verdict, cert, _ = X150.decide(s, t, R)
    x = lambda j, b: j * s + b + 1
    c = lambda j: (t + 1) * s + j
    key = {x(j, b): ('x', j, b) for j in range(t + 1) for b in range(s)} | {c(j): ('c', j) for j in range(1, t + 1)}
    if verdict == 'SAT':
        A = {}
        for v, b in cert.items():
            if v in key:
                L = lit[key[v]]
                A[abs(L)] = b == (L > 0)

        def chk():
            val = X162.Prop([tuple(cl) for cl in cnf]).run(A)
            return val is not None and all(any(val.get(abs(l)) == (l > 0) for l in cl) for cl in cnf)
        return verdict, chk, 0
    mapped = [[lit[key[abs(l)]] * (1 if l > 0 else -1) for l in ln] for ln in cert]
    return verdict, (lambda: VC.check_rup(VC.normalize([list(c) for c in cnf]), mapped)[0]), len(mapped)


def sources():
    for enc in ('table', 'adder'):
        for s in WIDTHS:
            for t in LENGTHS:
                St = sorted({(j % 2 ** s) for j in range(t, 2 * t + 1)}) if t + 1 < 2 ** s else list(range(2 ** s))
                rng = random.Random(f'x150:{s}:{t}')
                extra = rng.sample([v for v in range(2 ** s) if v not in St], min(3, 2 ** s - len(St)))
                Ru = sorted(set(St) | set(extra))
                Rs = sorted(set(Ru) - {St[rng.randrange(len(St))]}) if Ru != St or len(St) > 1 else Ru
                for tag, R in (('unsat', Ru), ('sat', Rs)):
                    cnf = (Y11.build(s, t, R) if enc == 'table' else AA5.adder_build(s, t, R))[0]
                    truth = tag == 'sat'
                    yield enc, 'canonical', s, t, tag, R, truth, [tuple(c) for c in cnf]
                    yield enc, 'random', s, t, tag, R, truth, AB3.signed_perm(cnf, f'ab4:{enc}:{s}:{t}:{tag}')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    recs = recognizers()
    rows = []
    for enc, lab, s, t, tag, R, truth, cnf in sources():
        row = dict(encoding=enc, labels=lab, s=s, t=t, R=tag, clauses=len(cnf), bytes=sum(len(' '.join(map(str, c))) + 3 for c in cnf), truth_sat=truth,
                   recognizers={})
        chosen = None
        declined = 0.0
        for name, fn in recs:
            r, st, cpu = sliced(lambda fn=fn: fn(cnf))
            row['recognizers'][name] = dict(accepted=r is not None, status=st, cpu=cpu, params_ok=(r is not None and (r[1], r[2], list(r[3])) == (s, t, list(R))))
            if chosen is None:
                if r is not None:
                    chosen = (name, r, cpu)
                else:
                    declined += cpu
        row['declined_cpu'] = round(declined, 4)
        if chosen:
            name, r, rcpu = chosen
            row.update(route=name, recognition_cpu=rcpu)
            res, st, ccpu = sliced(lambda: construct_and_check(cnf, r))
            row.update(construction_cpu=ccpu, construction_status=st)
            if res:
                verdict, chk, lines = res
                ok, st2, kcpu = sliced(chk)
                row.update(verdict=verdict, cert_lines=lines, check_cpu=kcpu, check_status=st2, checked=bool(ok),
                           correct=(verdict == 'SAT') == truth, decided=bool(ok) and (verdict == 'SAT') == truth)
        else:
            row.update(route=None, decided=False)
        rows.append(row)
        print(json.dumps({k: v for k, v in row.items() if k != 'recognizers'} | {'acc': [n for n, v in row['recognizers'].items() if v['accepted']]}), flush=True)
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    summarize(rows)


def summarize(rows):
    recs = recognizers()
    cells = {}
    for enc in ('table', 'adder'):
        for lab in ('canonical', 'random'):
            rs = [r for r in rows if r['encoding'] == enc and r['labels'] == lab]
            d = [r for r in rs if r['decided']]
            mx = lambda k: max((r.get(k, 0) or 0 for r in d), default=None)
            cells[f'{enc}/{lab}'] = dict(n=len(rs), decided=len(d), sat_decided=sum(r['truth_sat'] for r in d), unsat_decided=sum(not r['truth_sat'] for r in d),
                                         routes=dict(Counter(r['route'] for r in rs)),
                                         accepted_by={n: sum(r['recognizers'][n]['accepted'] for r in rs) for n, _ in recs},
                                         params_ok_by={n: sum(r['recognizers'][n]['params_ok'] for r in rs) for n, _ in recs},
                                         max_recognition_cpu=mx('recognition_cpu'), max_declined_cpu=max((r['declined_cpu'] for r in rs), default=None),
                                         max_construction_cpu=mx('construction_cpu'), max_check_cpu=mx('check_cpu'), max_cert_lines=mx('cert_lines'),
                                         max_bytes=max(r['bytes'] for r in rs), undecided=[(r['s'], r['t'], r['R']) for r in rs if not r['decided']])
    s = dict(grid=dict(widths=WIDTHS, lengths=LENGTHS, budget_cpu=BUDGET), cells=cells,
             no_recognizer=[(r['encoding'], r['labels'], r['s'], r['t'], r['R']) for r in rows if r['route'] is None],
             wrong=sum(bool(r.get('checked')) and not r.get('correct') for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'summary':
        summarize([json.loads(l) for l in open(OUT / 'run.jsonl')])
    else:
        main()
