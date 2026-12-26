"""I26-05: reconcile the historical timing records with each printed time (no new measurements).
For every certified row of the 480 positions (I26-01), the printed clock (worker_cpu or cpu) and checker_cpu are
added in Decimal and compared with the logged total (total / total_cpu) and the stored fits_10s flag, where present;
printed components (solve_cpu + emission_cpu + inprocess_verify_cpu) are compared with the clock. The producers print
every CPU value rounded to 0.001 s (round(..., 3) in the K20-22 helper and in D17-01, D17-02, K20-20 and T19-15-23;
K20-21 and R19-02 use the K20-22 helper; S19-02's producer is not in experiments/ under its task name, so its precision
is taken from the printed values, which never carry more than three decimals). With two terms each within 0.0005 of
the unrounded value, a printed sum s leaves the 10 s decision open only when |s - 10| <= 0.001; such rows are listed as
rounding ambiguities, and none is listed elsewhere. The 17 overruns and every under-budget row with s >= 9.5 are
reviewed one by one. Every unfinished row (timeout or deadline) is checked to print the 10.0 placeholder and no checker
cost, total or true fits flag, and none is among the under-budget positions or the 215 selected calls.
Copied comparator values in a row (ag1_cpu, r19_08.cpu, t19_24.cpu) are counted and not treated as this call's time.
Outputs: experiments/results/i26-05-printed-times/{certified.csv, review.csv, unfinished.csv, times.json, controls.json}
Run from the repository root: python3 -B -m experiments.claude_i26_05_printed_times
Written by Opus (Claude Opus 5.5) for todo.md task I26-05.
"""
from collections import Counter
import copy
import csv
from decimal import Decimal
from hashlib import sha256
import io
import json
from pathlib import Path

from experiments import claude_i26_01_log_sections as i1
from experiments.claude_i26_04_explicit_pairs import raw_rows

R = Path('experiments/results')
OUT = R / 'i26-05-printed-times'
PINS = {'i26-01-log-sections/positions.csv': 'fdb35a9c043ba67e54006d2abbcf119df68e394b09a006280687556a7cd6b9b0',
        'f25-08-companion/companion.csv': '1f4c207368c9c15e6da95316fc72e47182a79d16c8304993a1b8c3a7b3276cb4'}
MODULES = {'experiments/claude_i26_01_log_sections.py':
           '1c57e3e4c6d2572f65a9a7b6498fb17cdfcaa8394779e85cb3fc085eb58eb9a8',
           'experiments/claude_i26_04_explicit_pairs.py':
           'd8a3c81f80b965281817c48aa435c8b2241b3ae1d60832908650ac8dfbc9d4da'}
# Producer lines that fix the printed precision (read, not run).
PRODUCERS = {'experiments/claude_k20_22_replay_cpu.py': ('cpu = round(', "r['total'] = round(r['cpu'] + r['checker_cpu'], 3)",
                                                         "r['fits_10s'] = r['total'] <= 10.0"),
             'experiments/claude_d17_02_budget.py': ("row['total_cpu'] = round(row['worker_cpu'] + row['checker_cpu'], 3)",
                                                     "row['fits_10s'] = row['total_cpu'] <= 10.0"),
             'experiments/claude_k20_20_exit_records.py': (
                 "row['total_cpu'] = round(row['worker_cpu'] + row['checker_cpu'], 3)",
                 "row['fits_10s'] = row['total_cpu'] <= 10.0"),
             'experiments/claude_d17_01_ag1_repeats.py': ('round(r1.ru_utime - r0.ru_utime + r1.ru_stime - r0.ru_stime, 3)',),
             'experiments/claude_t19_15_23.py': ("r['checker_cpu'] = round(r1.ru_utime - r0.ru_utime + r1.ru_stime - "
                                                 "r0.ru_stime, 3)",),
             'experiments/claude_k20_21_r1908_fresh.py': ("K20-22's helper",),
             'experiments/claude_r19_02_low_load.py': ('verify_model replay with checker CPU',)}
TEN, ULP, REVIEW = Decimal(10), Decimal('0.0005'), Decimal('9.5')
COMPONENTS = ('solve_cpu', 'emission_cpu', 'inprocess_verify_cpu')


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def decimals(x):
    return max(-x.as_tuple().exponent, 0)


def reconcile(raw, positions):
    """Per certified row: sums, totals, flags; per unfinished row: placeholders. Returns (cert, unfinished, problems)."""
    cert, unfinished, problems = [], [], []
    for at, (call,) in sorted(raw.items()):
        p = positions[at]
        field = 'worker_cpu' if 'worker_cpu' in call else 'cpu'
        clock, checker = call.get(field), call.get('checker_cpu')
        tfield = 'total' if 'total' in call else 'total_cpu' if 'total_cpu' in call else ''
        total = call.get(tfield) if tfield else None
        flag = call.get('fits_10s')
        copied = [k for k in ('ag1_cpu',) if k in call] + [f'{k}.cpu' for k in ('r19_08', 't19_24')
                                                           if isinstance(call.get(k), dict) and 'cpu' in call[k]]
        if call['result'] != 'certified':
            row = dict(position=at, log=p['log'], section=p['section'], digest=p['digest'], in_312=p['in_312'],
                       result=call['result'], printed_clock=str(clock), checker_cpu=str(checker),
                       total=str(total), fits_10s=str(flag), placeholder=clock == TEN,
                       copied_comparator_fields=';'.join(copied))
            if clock != TEN or checker is not None or total is not None or flag:
                problems.append(f'{at}: unfinished row prints clock {clock}, checker {checker}, total {total}, '
                                f'fits {flag}')
            if p['cls'] not in ('timeout', 'deadline'):
                problems.append(f'{at}: unfinished row classed {p["cls"]}')
            unfinished.append(row)
            continue
        s = clock + checker
        comps = [call.get(k) for k in COMPONENTS]
        has_comps = all(isinstance(c, Decimal) for c in comps)
        prec = max(decimals(x) for x in (clock, checker) + ((total,) if total is not None else ()))
        if prec > 3:
            problems.append(f'{at}: a printed value has {prec} decimals')
        if total is not None and total != s:
            problems.append(f'{at}: logged {tfield} {total} != {clock} + {checker} = {s}')
        if flag is not None and flag != (s <= TEN):
            problems.append(f'{at}: fits_10s {flag} but printed sum {s}')
        if (p['cls'] == 'fit') != (s <= TEN):
            problems.append(f'{at}: class {p["cls"]} but printed sum {s}')
        cert.append(dict(
            position=at, log=p['log'], section=p['section'], digest=p['digest'], in_312=p['in_312'],
            label=p['label'], arm=call.get('arm') or '', clock_field=field, clock=str(clock),
            checker_cpu=str(checker), printed_sum=str(s), margin=str(TEN - s),
            total_field=tfield, total='' if total is None else str(total),
            total_equals_sum='' if total is None else total == s,
            fits_10s='' if flag is None else flag, flag_agrees='' if flag is None else flag == (s <= TEN),
            replay=call.get('replay', ''), precision_decimals=3,
            unrounded_sum_range=f'[{s - 2 * ULP}, {s + 2 * ULP}]',
            rounding_ambiguous=abs(s - TEN) <= 2 * ULP,
            components_sum=str(sum(comps)) if has_comps else '',
            components_minus_clock=str(sum(comps) - clock) if has_comps else '',
            copied_comparator_fields=';'.join(copied), cls=p['cls']))
    return cert, unfinished, problems


def main():
    for m, h in MODULES.items():
        assert sha256(Path(m).read_bytes()).hexdigest() == h, m
    for m, lines in PRODUCERS.items():
        text = Path(m).read_text()
        assert all(x in text for x in lines), m
    positions = {p['position']: p for p in csv.DictReader(io.StringIO(pinned(
        'i26-01-log-sections/positions.csv').decode()))}
    selected = {r['position'] for r in csv.DictReader(io.StringIO(pinned('f25-08-companion/companion.csv').decode()))}
    logs = {log: i1.history(log)[0] for log in i1.LOGS}
    raw = raw_rows(logs)
    assert set(raw) == set(positions) and all(len(v) == 1 for v in raw.values())

    cert, unfinished, problems = reconcile(raw, positions)
    assert not problems, problems[:5]
    assert len(cert) == 359 and len(unfinished) == 121
    fit = [r for r in cert if r['cls'] == 'fit']
    over = [r for r in cert if r['cls'] == 'over']
    assert (len(fit), len(over)) == (342, 17)
    ambiguous = [r for r in cert if r['rounding_ambiguous']]
    assert not ambiguous
    assert not {r['position'] for r in unfinished} & selected and len(selected) == 215
    assert selected <= {r['position'] for r in fit}

    review = sorted([dict(r) for r in cert if r['cls'] == 'over' or Decimal(r['printed_sum']) >= REVIEW],
                    key=lambda r: Decimal(r['printed_sum']))
    for r in review:
        r['selected_call'] = r['position'] in selected
        r['why_reviewed'] = 'overrun' if r['cls'] == 'over' else f'under budget, printed sum >= {REVIEW}'
    closest_fit = max(fit, key=lambda r: Decimal(r['printed_sum']))
    closest_over = min(over, key=lambda r: Decimal(r['printed_sum']))
    comp = [r for r in cert if r['components_sum']]

    # Controls on in-memory copies.
    def ctrl(name, f):
        c = copy.deepcopy(raw)
        f(c)
        _, _, probs = reconcile(c, positions)
        assert probs, name
        return dict(case=name, problems=len(probs), first_problems=probs[:2])

    def first(cls):
        return next(at for at, p in sorted(positions.items()) if p['cls'] == cls and 'total' in raw[at][0])

    def flip_flag(c):
        at = first('over')
        c[at][0]['fits_10s'] = True

    def total_off(c):
        at = first('fit')
        c[at][0]['total'] += Decimal('0.001')

    def placeholder_cost(c):
        at = next(at for at, p in sorted(positions.items()) if p['cls'] == 'timeout')
        c[at][0]['checker_cpu'] = Decimal('0.0')

    def placeholder_clock(c):
        at = next(at for at, p in sorted(positions.items()) if p['cls'] == 'deadline')
        c[at][0]['worker_cpu'] = Decimal('9.999')

    def extra_digit(c):
        at = first('fit')
        c[at][0]['checker_cpu'] += Decimal('0.0004')
        c[at][0]['total'] += Decimal('0.0004')

    controls = [dict(case='positive: unchanged rows', problems=0, first_problems=[]),
                ctrl('stored flag flipped on an overrun (fits_10s true)', flip_flag),
                ctrl('logged total 0.001 above the printed sum', total_off),
                ctrl('checker cost 0.0 written onto a timeout placeholder', placeholder_cost),
                ctrl('deadline placeholder clock changed to 9.999', placeholder_clock),
                ctrl('a fourth decimal added to a checker cost and total', extra_digit)]

    OUT.mkdir(parents=True, exist_ok=True)
    for name, data in (('certified.csv', cert), ('review.csv', review), ('unfinished.csv', unfinished)):
        with (OUT / name).open('w', newline='') as f:
            w = csv.DictWriter(f, list(data[0]), lineterminator='\n')
            w.writeheader()
            w.writerows(data)
    (OUT / 'controls.json').write_text(json.dumps(dict(task='I26-05', controls=controls), indent=1) + '\n')
    files = {n: sha256((OUT / n).read_bytes()).hexdigest() for n in ('certified.csv', 'review.csv', 'unfinished.csv',
                                                                       'controls.json')}
    totals = dict(
        certified=len(cert), fit=len(fit), over=len(over), unfinished=dict(Counter(r['result'] for r in unfinished)),
        logged_totals=dict(Counter(f"{r['total_field']}: {'equal' if r['total_equals_sum'] else 'differs'}"
                                   for r in cert if r['total_field'])),
        no_logged_total=sum(not r['total_field'] for r in cert),
        stored_flags=dict(Counter(f"fits_10s={r['fits_10s']}: {'agrees' if r['flag_agrees'] else 'disagrees'}"
                                  for r in cert if r['fits_10s'] != '')),
        no_stored_flag=sum(r['fits_10s'] == '' for r in cert),
        rounding_ambiguous=len(ambiguous), ambiguity_band='|printed sum - 10| <= 0.001',
        closest_fit=dict(position=closest_fit['position'], printed_sum=closest_fit['printed_sum'],
                         margin=closest_fit['margin']),
        closest_over=dict(position=closest_over['position'], printed_sum=closest_over['printed_sum'],
                          margin=closest_over['margin']),
        reviewed=dict(overruns=len(over), under_budget_at_least_9_5=sum(r['cls'] == 'fit' for r in review),
                      of_which_selected=sum(r['selected_call'] for r in review)),
        components=dict(rows=len(comp), equal_clock=sum(Decimal(r['components_minus_clock']) == 0 for r in comp),
                        min_diff=str(min(Decimal(r['components_minus_clock']) for r in comp)),
                        max_diff=str(max(Decimal(r['components_minus_clock']) for r in comp))),
        copied_comparator_rows=dict(Counter(r['copied_comparator_fields'] for r in cert + unfinished
                                            if r['copied_comparator_fields'])),
        placeholders=dict(rows=len(unfinished), clock_10_0=sum(r['placeholder'] for r in unfinished),
                          in_fit=0, in_selected_215=0))
    (OUT / 'times.json').write_text(json.dumps(dict(task='I26-05', inputs=PINS, modules=MODULES,
                                                    producers={k: list(v) for k, v in PRODUCERS.items()},
                                                    totals=totals, files=files), indent=1, sort_keys=True) + '\n')
    print(json.dumps(totals, indent=1))
    for r in review:
        print(r['printed_sum'], r['cls'], r['label'][:5], r['position'], r['selected_call'])
    for c in controls:
        print(c['case'], c['problems'], c['first_problems'][:1])


if __name__ == '__main__':
    main()
