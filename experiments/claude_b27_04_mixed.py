"""B27-04: the 12 timed originals with mixed outcomes, and how often the other 203 were observed at all.
From the existing 480 positions (I26-01 positions.csv), the F25-08 selected position and checker reading (J26-02
originals.csv) and the receipt relation of each in-budget position (I26-02 positions.csv); all pinned, no history.
A condition is (log, section, arm): the arm is the configuration recorded in the row ('' where the log records none).
Two observations of one original are
  a repetition       same log, section and arm
  same log, other arm
  other log          a different log or section (a different run, date, load or clock reading), any arm
Only repetitions are treated as repeats; outcome differences across logs or arms are reported as differences between
conditions, not as variation of one condition.
For the 12 (every timed original with a fit position and any over / timeout / deadline position): every position with
its log, section, arm, outcome class, clock + checker, receipt relation and whether it is the selected one; outcome
sets per condition, per log and overall; whether the fit and the failing outcomes ever share a condition.
For the 203 with only fit positions: positions per original, single observations, repetitions and conditions.
Outputs: experiments/results/b27-04-mixed/{positions.csv, originals.csv, summary.json}
Run from the repository root: python3 -B -m experiments.claude_b27_04_mixed
Written by Opus (Claude Opus 5.5) for todo.md task B27-04.
"""
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import sys

R = Path('experiments/results')
OUT = R / 'b27-04-mixed'
PINS = {'i26-01-log-sections/positions.csv': 'fdb35a9c043ba67e54006d2abbcf119df68e394b09a006280687556a7cd6b9b0',
        'i26-02-verified-vs-selected/positions.csv': 'b64bb4673c5b7431f2a9bea2380734967fc17e20e64689b68cbed4b15645e407',
        'j26-02-selected-times/originals.csv': '672a95e4173301daed630c39593bb68c329589352c64070a354166ce8cb15ab9',
        'cnf-opus-dec27-early-review/audit.json': 'bfd42689fe89525116f98c1b7cf6dc224a9197d53609fec944dc6bd7ce330115'}
FAIL = ('over', 'timeout', 'deadline')


def pinned(p):
    b = (R / p).read_bytes()
    if PINS[p]:
        assert sha256(b).hexdigest() == PINS[p], p
    return b


def rows(p):
    return list(csv.DictReader(io.StringIO(pinned(p).decode())))


def cond(p):
    return (p['log'], p['section'], p['arm'])


def relation_of(a, b):
    if cond(a) == cond(b):
        return 'repetition'
    if (a['log'], a['section']) == (b['log'], b['section']):
        return 'same log, other arm'
    return 'other log'


def split(xs):
    c = Counter(x['verdict'] for x in xs)
    return dict(total=len(xs), SAT=c['SAT'], UNSAT=c['UNSAT'])


def build():
    pos = rows('i26-01-log-sections/positions.csv')
    assert len(pos) == 480
    rel = {r['position']: r['relation'] for r in rows('i26-02-verified-vs-selected/positions.csv')}
    j2 = {r['source']: r for r in rows('j26-02-selected-times/originals.csv')}
    timed = {h: r for h, r in j2.items() if r['timing_call']}
    assert len(timed) == 215
    by = defaultdict(list)
    for p in pos:
        by[p['digest']].append(p)
    orig, prow = [], []
    for h, t in sorted(timed.items(), key=lambda kv: kv[1]['id']):
        ps = by[h]
        classes = {p['cls'] for p in ps}
        assert 'fit' in classes and t['timing_call'] in {p['position'] for p in ps}
        mixed = bool(classes & set(FAIL))
        conds = defaultdict(set)
        for p in ps:
            conds[cond(p)].add(p['cls'])
        logs = defaultdict(set)
        for p in ps:
            logs[(p['log'], p['section'])].add(p['cls'])
        pairs = Counter(relation_of(a, b) for i, a in enumerate(ps) for b in ps[i + 1:])
        # pairs of a fit and a failing observation, by how they are related
        fit_fail = Counter(relation_of(a, b) for a in ps for b in ps if a['cls'] == 'fit' and b['cls'] in FAIL)
        sel = next(p for p in ps if p['position'] == t['timing_call'])
        o = dict(id=t['id'], verdict=t['verdict'], digest=h, mixed=mixed, positions=len(ps),
                 outcome_set='+'.join(sorted(classes)), conditions=len(conds), logs=len(logs),
                 repeated_conditions=sum(len([p for p in ps if cond(p) == c]) > 1 for c in conds),
                 single_observation=len(ps) == 1,
                 kind=('single observation' if len(ps) == 1 else
                       'repetitions only' if len(conds) == 1 else
                       'other conditions only' if not any(len([p for p in ps if cond(p) == c]) > 1 for c in conds)
                       else 'repetitions and other conditions'),
                 mixed_within_a_condition=sum(len(s) > 1 and 'fit' in s for s in conds.values()),
                 mixed_within_a_log=sum(len(s) > 1 and 'fit' in s for s in logs.values()),
                 fit_vs_failure_pairs=';'.join(f'{k} {v}' for k, v in sorted(fit_fail.items())),
                 selected=t['timing_call'], selected_condition=' | '.join(cond(sel)),
                 selected_receipt=rel.get(t['timing_call'], ''), reading=t['timing'],
                 outcomes_by_condition='; '.join(f"{c[0]} {c[1]} {c[2] or '(no arm)'}: "
                                                 f"{'+'.join(sorted(s))}" for c, s in sorted(conds.items())),
                 pair_relations=';'.join(f'{k} {v}' for k, v in sorted(pairs.items())))
        orig.append(o)
        if mixed:
            for p in ps:
                prow.append(dict(id=t['id'], verdict=t['verdict'], position=p['position'], log=p['log'],
                                 section=p['section'], arm=p['arm'], cls=p['cls'], result=p['result'],
                                 clock_plus_checker=p['clock_plus_checker'],
                                 receipt=rel.get(p['position'], 'none (not in-budget)' if p['cls'] != 'fit' else ''),
                                 selected=p['position'] == t['timing_call'],
                                 condition_outcomes='+'.join(sorted(conds[cond(p)]))))
    mixed = [o for o in orig if o['mixed']]
    rest = [o for o in orig if not o['mixed']]
    audit = json.loads(pinned('cnf-opus-dec27-early-review/audit.json'))
    assert split(mixed)['SAT'] == audit['mixed']['SAT'] and split(mixed)['UNSAT'] == audit['mixed']['UNSAT']
    assert (split(rest)['SAT'], split(rest)['UNSAT']) == (audit['only_fit']['SAT'], audit['only_fit']['UNSAT'])
    assert len(mixed) == 12 and len(rest) == 203

    def tab(xs, key):
        c = defaultdict(list)
        for x in xs:
            c[x[key]].append(x)
        return {k: split(v) for k, v in sorted(c.items(), key=lambda kv: str(kv[0]))}
    summary = dict(
        task='B27-04', pins={k: v for k, v in PINS.items() if v},
        definitions=dict(condition='(log, section, arm); arm empty where the log records none',
                         repetition='same log, section and arm', mixed='a fit position and any over, timeout or '
                                                                         'deadline position'),
        mixed=dict(**split(mixed), by_outcome_set=tab(mixed, 'outcome_set'), by_kind=tab(mixed, 'kind'),
                   fit_and_failure_share_a_condition=split([o for o in mixed if o['mixed_within_a_condition']]),
                   fit_and_failure_share_a_log_only=split([o for o in mixed if o['mixed_within_a_log'] and
                                                           not o['mixed_within_a_condition']]),
                   fit_and_failure_only_across_logs=split([o for o in mixed if not o['mixed_within_a_log']]),
                   selected_receipt=tab(mixed, 'selected_receipt'), reading=tab(mixed, 'reading'),
                   positions=len(prow), positions_by_cls=dict(Counter(p['cls'] for p in prow)),
                   per_original=[{k: o[k] for k in ('id', 'verdict', 'positions', 'outcome_set', 'conditions',
                                                    'logs', 'mixed_within_a_condition', 'mixed_within_a_log',
                                                    'fit_vs_failure_pairs', 'selected', 'selected_receipt')}
                                 for o in mixed]),
        only_fit=dict(**split(rest), by_positions=tab(rest, 'positions'), by_kind=tab(rest, 'kind'),
                      by_conditions=tab(rest, 'conditions'), by_logs=tab(rest, 'logs'),
                      single_observation=split([o for o in rest if o['single_observation']]),
                      selected_receipt=tab(rest, 'selected_receipt'),
                      single_observation_by_log={k: v for k, v in tab(
                          [dict(o, sl=o['selected_condition'].split(' | ')[0]) for o in rest
                           if o['single_observation']], 'sl').items()}))
    return orig, prow, summary


def main(argv=None):
    orig, prow, summary = build()
    OUT.mkdir(parents=True, exist_ok=True)
    for name, rs in (('positions.csv', prow), ('originals.csv', orig)):
        with (OUT / name).open('w', newline='') as fh:
            w = csv.DictWriter(fh, fieldnames=list(rs[0]), lineterminator='\n')
            w.writeheader()
            w.writerows(rs)
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=1, sort_keys=True) + '\n')
    m, r = summary['mixed'], summary['only_fit']
    print(json.dumps({k: v for k, v in m.items() if k != 'per_original'}, indent=1))
    for o in m['per_original']:
        print(o)
    print(json.dumps(r, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
