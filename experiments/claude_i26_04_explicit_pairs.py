"""I26-04: check the explicit pairs across all 480 positions.
A row is in an explicit pair when it prints a `pair` field (D17-01, R19-02 and T19-15; no other section has one).
A pair is identified by (log, section, input digest, pair index), with the digest and class from I26-01. Each pair must
have exactly two rows with two different arms; where `order` and `position` are printed, position 0 is the first arm
of `order`. Per pair the module reconciles:
  arms        the two arms, and arms repeated across pairs of the same input (the AB/BA design);
  costs       clock (printed), checker cost only on certified rows; an unfinished row keeps its cost missing
              (its printed 10.0 is a placeholder, and no checker cost is invented);
  defaults    placeholder values on unfinished rows (clock 10.0, route and answer null);
  load        each row's printed load; where loads are [before, after] pairs, whether they chain row to row;
  exits       a worker exit record (none of the 120 paired rows has one);
  copies      identical printed clock + checker on both arms, and any certified (clock, checker) printed at more than
              one position of the same input; the D17-01 / R19-02 `ag1` labels are tested for being constant per arm.
Pairs on checked originals (the 312) are reported apart from pairs outside that set. A pair qualifies under the
H26-07 rule only with clock, result, load, checker for each certified side and an exit on both sides.
Controls on in-memory copies: a copied time, a cross-section collision (and the natural cross-log collision of a key
without log and section), a repeated arm, a cost written onto an unfinished row and a third row in a pair.
Outputs: experiments/results/i26-04-explicit-pairs/{pairs.csv, rows.csv, pairs.json, controls.json}
Run from the repository root: python3 -B -m experiments.claude_i26_04_explicit_pairs
Written by Opus (Claude Opus 5.5) for todo.md task I26-04.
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

R = Path('experiments/results')
OUT = R / 'i26-04-explicit-pairs'
PINS = {'i26-01-log-sections/positions.csv': 'fdb35a9c043ba67e54006d2abbcf119df68e394b09a006280687556a7cd6b9b0',
        'u24-08-archive-table/archive_table.json': 'f3596690daa79fec1e43dad892aa0b20850a860057a3a6ca8f0e7b952a3c7df4'}
MODULES = {'experiments/claude_i26_01_log_sections.py':
           '1c57e3e4c6d2572f65a9a7b6498fb17cdfcaa8394779e85cb3fc085eb58eb9a8'}
TEN = Decimal(10)


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def raw_rows(logs):
    """{position: raw row} for every row of every declared section, named as in I26-01."""
    out = {}
    for log, b in logs.items():
        if log.endswith('.jsonl'):
            found = {None: [i1.loads(x) for x in b.splitlines()]}
        else:
            found = dict(i1.row_lists(i1.loads(b)))
        for s, calls in found.items():
            for i, call in enumerate(calls):
                at = f'{log} line {i + 1} $' if s is None else f'{log} $.{s}[{i}]'
                out.setdefault(at, []).append(call)
    return out


def num(x):
    return '' if x is None else str(x)


def check(raw, positions, key=('log', 'section', 'digest', 'pair')):
    """Group the paired rows; return (pairs, rows, problems)."""
    problems, rows = [], []
    for at, calls in raw.items():
        if len(calls) > 1:
            problems.append(f'{at}: position appears {len(calls)} times')
        for call in calls:
            if 'pair' not in call:
                continue
            p = positions.get(at)
            if p is None:
                problems.append(f'{at}: paired row without an I26-01 position')
                continue
            cls = p['cls']
            if cls in ('timeout', 'deadline') and call.get('checker_cpu') is not None:
                problems.append(f'{at}: unfinished row prints a checker cost {call["checker_cpu"]}')
            clock = call.get('worker_cpu', call.get('cpu'))
            rows.append(dict(position=at, log=p['log'], section=p['section'], digest=p['digest'], pair=call['pair'],
                             order=call.get('order', ''), slot=call.get('position', ''), arm=call.get('arm'),
                             result=call['result'], cls=cls,
                             clock='' if cls in ('timeout', 'deadline') else num(clock),
                             printed_clock=num(clock),
                             checker_cpu='' if cls in ('timeout', 'deadline') else num(call.get('checker_cpu')),
                             clock_plus_checker=p['clock_plus_checker'],
                             placeholders=';'.join(k for k, bad in (
                                 ('clock 10.0', cls in ('timeout', 'deadline') and clock == TEN),
                                 ('route null', call.get('route') is None),
                                 ('answer null', call.get('answer') is None)) if bad),
                             load=json.dumps(call.get('load'), default=float), exit=num(call.get('exit')),
                             ag1=call.get('ag1', '')))
    groups = {}
    for r in rows:
        groups.setdefault(tuple(r[k] for k in key), []).append(r)
    pairs = []
    for k, rs in groups.items():
        rs.sort(key=lambda r: (str(r['slot']), r['position']))
        arms = [r['arm'] for r in rs]
        issues = []
        if len(rs) != 2:
            issues.append(f'{len(rs)} rows')
        if len(set(arms)) != len(arms):
            issues.append('repeated arm ' + ','.join(a for a, n in Counter(arms).items() if n > 1))
        if rs[0]['order'] and len(rs) == 2:
            if {r['order'] for r in rs} != {rs[0]['order']} or [r['slot'] for r in rs] != [0, 1]:
                issues.append('order/position fields disagree')
        done = [r for r in rs if r['cls'] in ('fit', 'over')]
        if len(done) == 2 and (done[0]['clock'], done[0]['checker_cpu']) == (done[1]['clock'], done[1]['checker_cpu']):
            issues.append('copied time: identical clock and checker on both arms')
        if issues:
            problems.append(f'pair {k}: ' + '; '.join(issues))
        pairs.append((k, rs, issues))
    return pairs, rows, problems


def main():
    for m, h in MODULES.items():
        assert sha256(Path(m).read_bytes()).hexdigest() == h, m
    positions = {p['position']: p for p in csv.DictReader(io.StringIO(pinned(
        'i26-01-log-sections/positions.csv').decode()))}
    archive = {a['source']: a for a in json.loads(pinned('u24-08-archive-table/archive_table.json'))['rows']}
    logs = {log: i1.history(log)[0] for log in i1.LOGS}
    raw = raw_rows(logs)
    assert set(raw) == set(positions) and len(raw) == 480

    pairs, rows, problems = check(raw, positions)
    assert not problems, problems
    paired_sections = Counter((r['log'], r['section']) for r in rows)
    assert paired_sections == {('d17-01-ag1-repeats/runs.jsonl', '(lines)'): 32,
                               ('r19-02-low-load/runs.jsonl', '(lines)'): 16,
                               ('t19-15-23/run.json', 'T19-15'): 72}
    assert len(pairs) == 60

    # Arm A per order; ag1 labels constant per (input, arm); load chains.
    ag1 = Counter((r['digest'], r['arm'], r['ag1']) for r in rows if r['ag1'])
    ag1_per_arm = Counter((d, a) for d, a, _ in ag1)
    assert all(n == 1 for n in ag1_per_arm.values())
    chains = {}
    for log in ('d17-01-ag1-repeats/runs.jsonl', 'r19-02-low-load/runs.jsonl'):
        rs = [r for r in rows if r['log'] == log]
        rs.sort(key=lambda r: int(r['position'].split(' line ')[1].split()[0]))
        loads = [json.loads(r['load']) for r in rs]
        chains[log] = [rs[i + 1]['position'] for i in range(len(rs) - 1) if loads[i][1] != loads[i + 1][0]]

    # Certified (clock, checker) printed more than once for one input, across all 480 positions.
    seen = {}
    for at, p in positions.items():
        if p['cls'] in ('fit', 'over'):
            seen.setdefault((p['digest'], p['clock'], p['checker_cpu']), []).append(at)
    repeats = {k: v for k, v in seen.items() if len(v) > 1}

    out = []
    for (log, section, digest, pair), rs, _ in sorted(pairs, key=lambda x: (x[0][0], x[0][1], x[0][2], x[0][3])):
        a, b = rs
        in312 = digest in archive
        both = [r['cls'] for r in rs]
        out.append(dict(
            log=log, section=section, digest=digest, pair=pair,
            original=archive[digest]['id'] if in312 else '', verdict=archive[digest]['verdict'] if in312 else '',
            in_312=in312, order=a['order'],
            first=a['position'], first_arm=a['arm'], first_class=a['cls'], first_clock=a['clock'],
            first_checker=a['checker_cpu'], first_load=a['load'],
            second=b['position'], second_arm=b['arm'], second_class=b['cls'], second_clock=b['clock'],
            second_checker=b['checker_cpu'], second_load=b['load'],
            outcome=' / '.join(sorted(both)),
            costs_missing=';'.join(f"{r['arm']}: checker (unfinished)" for r in rs if r['checker_cpu'] == ''),
            placeholders=';'.join(f"{r['arm']}: {r['placeholders']}" for r in rs if 'clock 10.0' in r['placeholders']),
            exits='not recorded on either side' if not a['exit'] and not b['exit'] else f"{a['exit']}|{b['exit']}",
            ag1_labels=';'.join(f"{r['arm']}={r['ag1']}" for r in rs if r['ag1']),
            clock_result_load_present=all(r['clock'] or r['cls'] in ('timeout', 'deadline') for r in rs) and all(
                r['load'] != 'null' for r in rs),
            qualifies=bool(a['exit'] and b['exit'])))
    assert not any(p['qualifies'] for p in out)

    def summary(ps):
        return dict(pairs=len(ps), inputs=len({p['digest'] for p in ps}),
                    outcomes=dict(Counter(p['outcome'] for p in ps)),
                    by_verdict=dict(Counter(p['verdict'] or 'outside' for p in ps)),
                    by_log=dict(Counter(f"{p['log']} {p['section']}" for p in ps)), qualifying=0)

    on = [p for p in out if p['in_312']]
    off = [p for p in out if not p['in_312']]
    assert (len(on), len(off)) == (24, 36)

    # Controls on in-memory copies.
    def ctrl(name, r, key=('log', 'section', 'digest', 'pair'), want_problem=True, positions_=positions):
        ps, _, probs = check(r, positions_, key)
        assert bool(probs) == want_problem, (name, probs[:3])
        return dict(case=name, pairs=len(ps), problems=len(probs), first_problems=probs[:3])

    controls = [ctrl('positive: unchanged rows', raw, want_problem=False)]
    # copied time: give the second arm of a both-certified T19-15 pair the first arm's clock and checker
    k, rs, _ = next(x for x in pairs if x[1][0]['cls'] == 'fit' and x[1][1]['cls'] == 'fit')
    c = copy.deepcopy(raw)
    src = c[rs[0]['position']][0]
    dst = c[rs[1]['position']][0]
    dst['cpu'], dst['checker_cpu'] = src['cpu'], src['checker_cpu']
    controls.append(ctrl(f'copied time: {rs[1]["position"]} given the clock and checker of {rs[0]["position"]}', c))
    # cross-section collision: a T19-15 row copied into T19-23 with its pair index
    c = copy.deepcopy(raw)
    t = next(r for r in rows if r['section'] == 'T19-15' and r['pair'] == 0)
    fake = 't19-15-23/run.json $.T19-23[25]'
    c[fake] = copy.deepcopy(raw[t['position']])
    pos2 = dict(positions)
    pos2[fake] = dict(positions[t['position']], position=fake, section='T19-23')
    controls.append(ctrl(f'cross-section collision: {t["position"]} copied into T19-23 (same input, pair 0)', c,
                         positions_=pos2))
    controls.append(ctrl('cross-section collision, key without section: same copy', c, key=('log', 'digest', 'pair'),
                         positions_=pos2))
    controls.append(ctrl('natural collision, key without log and section (D17-01 and R19-02 share inputs and pair '
                         'indices)', raw, key=('digest', 'pair')))
    # repeated arm
    c = copy.deepcopy(raw)
    k, rs, _ = pairs[0]
    c[rs[1]['position']][0]['arm'] = rs[0]['arm']
    controls.append(ctrl(f'repeated arm: {rs[1]["position"]} relabelled {rs[0]["arm"]}', c))
    # a cost written onto an unfinished row
    c = copy.deepcopy(raw)
    u = next(r for r in rows if r['cls'] == 'timeout')
    c[u['position']][0]['checker_cpu'] = Decimal('0')
    controls.append(ctrl(f'missing cost filled: checker_cpu 0 on unfinished {u["position"]}', c))
    # duplicated position
    c = copy.deepcopy(raw)
    c[rs[0]['position']].append(copy.deepcopy(c[rs[0]['position']][0]))
    controls.append(ctrl(f'third row in a pair: {rs[0]["position"]} repeated', c))

    OUT.mkdir(parents=True, exist_ok=True)
    for name, data in (('pairs.csv', out), ('rows.csv', sorted(rows, key=lambda r: r['position']))):
        with (OUT / name).open('w', newline='') as f:
            w = csv.DictWriter(f, list(data[0]), lineterminator='\n')
            w.writeheader()
            w.writerows(data)
    (OUT / 'controls.json').write_text(json.dumps(dict(task='I26-04', controls=controls), indent=1) + '\n')
    files = {n: sha256((OUT / n).read_bytes()).hexdigest() for n in ('pairs.csv', 'rows.csv', 'controls.json')}
    totals = dict(
        paired_rows=len(rows), paired_sections={f'{a} {b}': n for (a, b), n in paired_sections.items()},
        unpaired_rows=480 - len(rows), pairs=len(out), on_checked=summary(on), outside_checked=summary(off),
        pairs_with_an_unfinished_side=sum('timeout' in p['outcome'] or 'deadline' in p['outcome'] for p in out),
        pairs_both_certified=sum(p['first_class'] in ('fit', 'over') and p['second_class'] in ('fit', 'over')
                                 for p in out),
        copied_time_pairs=sum(any(i.startswith('copied time') for i in x[2]) for x in pairs),
        exits_recorded=sum(bool(r['exit']) for r in rows), qualifying_pairs=sum(p['qualifies'] for p in out),
        ag1_labels_constant_per_input_and_arm=len(ag1_per_arm),
        load_chain_breaks={k: v for k, v in chains.items()},
        repeated_certified_times_same_input=[dict(digest=k[0], clock=k[1], checker=k[2], positions=v)
                                             for k, v in sorted(repeats.items())],
        arms_by_log={f"{p['log']} {p['section']}": sorted({p['first_arm'], p['second_arm']}) for p in out})
    (OUT / 'pairs.json').write_text(json.dumps(dict(task='I26-04', inputs=PINS, modules=MODULES, totals=totals,
                                                    files=files), indent=1, sort_keys=True) + '\n')
    print(json.dumps(totals, indent=1))
    for c in controls:
        print(c['case'], c['problems'], c['first_problems'][:1])


if __name__ == '__main__':
    main()
