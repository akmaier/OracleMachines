"""H26-07: the same historical ten-second budget, on comparable observations only.
1. Fields per log: every row of the eight timing logs (each pinned by sha256, read with F25-02's parser, imported
   unchanged) is inventoried for what it records: the solving clock and other *_cpu components, the checker cost,
   a logged total, an exit record, how the limit shows (no row has a limit field: a run that did not finish prints its
   clock at 10.0, and K20-20's exit records give the signal), load, pairing fields, and comparator fields (ag1,
   ag1_cpu / ag1_route, r19_08, t19_24). The ag1_cpu values are tested for being copies across logs.
2. The existing comparison recounted: the 215 selected F25-08 calls within 10 s (clock + checker), by original, SAT
   and UNSAT, requiring the same fields on every included call, level by level: clock and checker; + a logged total;
   + a serial reading (pooled K20-22 readings excluded); + a recorded exit. Each level lists its exclusions.
3. Comparator observations of each selected call: another arm on the same input in the same log and run (explicitly
   paired where the log has pair fields), a comparator value copied into the row, or none (missing). A pair qualifies
   when both observations are in the same run and record the same required fields: clock, result, load, the checker
   cost of a certified observation, and an exit record. The result is kept even if no pair qualifies.
No producer, solver or checker is run, and no time is measured or estimated.
Outputs: experiments/results/h26-07-comparable-budget/{fields.csv, recount.csv, comparators.csv, budget.json}
Run from the repository root: python3 -B -m experiments.claude_h26_07_comparable_budget
Written by Opus (Claude Opus 5.5) for todo.md task H26-07.
"""
from collections import Counter, defaultdict
import csv
from decimal import Decimal
from hashlib import sha256
import io
import json
from pathlib import Path

from experiments import claude_f25_02_timing_fields as f2

R = Path('experiments/results')
OUT = R / 'h26-07-comparable-budget'
MODULE = ('experiments/claude_f25_02_timing_fields.py', '4db29e894f65de55174d53e09a1d63fedbfe6f147ddb5f0f89c2971fd649a1f3')
COMPANION = ('f25-08-companion/companion.csv', '1f4c207368c9c15e6da95316fc72e47182a79d16c8304993a1b8c3a7b3276cb4')
LOGS = {'d17-01-ag1-repeats/runs.jsonl': '42d2751c4419876010ba40c6bfbf8142dc4025fea95602863caed3e7966f09d2',
        'd17-02-budget/runs.jsonl': '57bbeaed7305eabb8d6e7814de7266786ce2ef36dd76d63864f97438e501dd56',
        'k20-20-exit-records/runs.jsonl': 'faa7061c294faf2be44b0666a7696a66b6130a68eed3b07541f8088290f98687',
        'k20-21-r1908-fresh/run.json': '5a4ac9ade41794d742c28f87772a42c0c551384fbf742e0e5f0ee2aa67d5cf00',
        'k20-22-replay-cpu/run.json': '1f15d813ab2eaa727188e4b7a28c6360fe31659811fd903afad96730d4d7d886',
        'r19-02-low-load/runs.jsonl': 'c6d908f0743ae612a2f4445cfdf13b6452f545690b4c5f7efdc5d5a33c0c00e6',
        's19-02-quiet/runs.jsonl': 'c4bfa1fbcc5cd4e70f3b282c82844ed69a2568b0c6d1b0dadc78a814a42a77a4',
        't19-15-23/run.json': '6a97a3495d28ae87c3abb1f34d5bd0e2815d42a4133520d79f76044041896518'}
CLOCK = {'d17-02-budget/runs.jsonl': 'worker_cpu', 's19-02-quiet/runs.jsonl': 'worker_cpu',
         'k20-20-exit-records/runs.jsonl': 'worker_cpu'}
TOTAL = ('total_cpu', 'total')
COMPARATOR_FIELDS = ('ag1', 'ag1_cpu', 'ag1_route', 'r19_08', 't19_24')


def has(r, k):
    return k in r and r[k] is not None


def split(xs):
    c = Counter(x['verdict'] for x in xs)
    return dict(total=len(xs), SAT=c['SAT'], UNSAT=c['UNSAT'])


def write(name, rows):
    with (OUT / name).open('w', newline='') as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def main():
    assert sha256(Path(MODULE[0]).read_bytes()).hexdigest() == MODULE[1]
    b = (R / COMPANION[0]).read_bytes()
    assert sha256(b).hexdigest() == COMPANION[1]
    companion = list(csv.DictReader(io.StringIO(b.decode())))
    assert len(companion) == 215
    raw = {}
    for log, h in LOGS.items():
        data = (R / log).read_bytes()
        assert sha256(data).hexdigest() == h, log
        raw[log] = f2.parse(log, data)

    # 1. fields per log
    fields = []
    ag1_values = defaultdict(set)
    for log, rows in raw.items():
        clock = CLOCK.get(log, 'cpu')
        for outcome in ('certified', 'did not finish'):
            rs = [r for r in rows.values() if (r['result'] == 'certified') == (outcome == 'certified')]
            if not rs:
                continue
            comps = sorted({k for r in rs for k in r if k.endswith('_cpu') and k not in (clock, 'checker_cpu', 'ag1_cpu')
                            and k not in TOTAL and has(r, k)})
            limit = sorted({str(r[clock]) for r in rs}) if outcome == 'did not finish' else []
            signals = sorted({f"returncode {r['exit'].get('returncode')}, signal {r['exit'].get('signal')}"
                              for r in rs if has(r, 'exit') and outcome == 'did not finish'})
            fields.append(dict(log=log, outcome=outcome, rows=len(rs), clock_field=clock,
                               clock=sum(has(r, clock) for r in rs),
                               checker=sum(has(r, 'checker_cpu') for r in rs),
                               total=sum(any(has(r, t) for t in TOTAL) for r in rs),
                               total_field='/'.join(t for t in TOTAL if any(has(r, t) for r in rs)),
                               other_components=';'.join(f"{k} {sum(has(r, k) for r in rs)}" for k in comps),
                               exit=sum(has(r, 'exit') for r in rs), load=sum(has(r, 'load') for r in rs),
                               limit_field=sum(any(k in r for k in ('limit', 'budget', 'timeout_s')) for r in rs),
                               limit_shown=('clock printed as ' + '/'.join(limit) if limit else '') +
                                           ('; exit ' + ' | '.join(signals) if signals else ''),
                               pairing=';'.join(k for k in ('pair', 'order', 'position', 'run', 'round')
                                                if all(k in r for r in rs)),
                               comparator=';'.join(f"{k} {sum(has(r, k) for r in rs)}" for k in COMPARATOR_FIELDS
                                                   if any(has(r, k) for r in rs))))
        for r in rows.values():
            if has(r, 'ag1_cpu'):
                ag1_values[r['id'], r['arm']].add((log, str(r['ag1_cpu']), r['ag1_route']))
    # ag1_cpu: one value per (input, arm) repeated across the three logs that carry it
    copied = Counter()
    for (i, arm), vs in ag1_values.items():
        logs = {v[0] for v in vs}
        values = {v[1:] for v in vs}
        copied['same value in every log' if len(values) == 1 and len(logs) > 1 else
               'one log' if len(logs) == 1 else 'differs'] += 1
    assert set(copied) == {'same value in every log'}, copied

    # 2. the existing comparison, recounted with the same required fields on every included call
    sel = []
    for c in companion:
        log, _, where = c['position'].partition(' ')
        r = raw[log][c['position']]
        clock = CLOCK.get(log, 'cpu')
        total = Decimal(str(r[clock])) + Decimal(str(r['checker_cpu']))
        assert total <= 10 and r['result'] == 'certified'
        sel.append(dict(id=c['id'], verdict=c['verdict'], position=c['position'], log=log, row=r,
                        pooled=c['pooled'].startswith('pooled'), clock_plus_checker=total))
    levels = [('clock and checker', lambda s: has(s['row'], CLOCK.get(s['log'], 'cpu')) and has(s['row'], 'checker_cpu')),
              ('+ a logged total', lambda s: any(has(s['row'], t) for t in TOTAL)),
              ('+ a serial reading (pooled K20-22 excluded)', lambda s: not s['pooled']),
              ('+ a recorded exit', lambda s: has(s['row'], 'exit'))]
    recount, kept = [], sel
    for name, rule in levels:
        lost = [s for s in kept if not rule(s)]
        kept = [s for s in kept if rule(s)]
        recount.append(dict(level=name, kept_total=len(kept), kept_SAT=split(kept)['SAT'],
                            kept_UNSAT=split(kept)['UNSAT'], excluded=len(lost),
                            excluded_SAT=';'.join(sorted(s['id'] for s in lost if s['verdict'] == 'SAT'))
                            if len(lost) < 50 else f"{split(lost)['SAT']} originals",
                            excluded_UNSAT=';'.join(sorted(s['id'] for s in lost if s['verdict'] == 'UNSAT'))
                            if len(lost) < 50 else f"{split(lost)['UNSAT']} originals",
                            excluded_logs=';'.join(f'{k} {v}' for k, v in sorted(Counter(s['log'] for s in lost)
                                                                                  .items()))))
    assert recount[0]['kept_total'] == 215 and recount[-1]['kept_total'] == 0

    # 3. comparator observations of each selected call
    def required(r, log):
        clock = CLOCK.get(log, 'cpu')
        miss = [k for k in (clock, 'result', 'load') if not has(r, k)]
        if r['result'] == 'certified' and not has(r, 'checker_cpu'):
            miss.append('checker_cpu')
        return miss
    comparators = []
    for s in sel:
        r, log = s['row'], s['log']
        rid = r.get('id') or r.get('name')
        others = [(w, o) for w, o in raw[log].items() if w != s['position'] and (o.get('id') or o.get('name')) == rid
                  and o.get('arm') != r.get('arm') and 'arm' in r]
        paired = [(w, o) for w, o in others if 'pair' in r and o.get('pair') == r['pair']]
        copies = [k for k in COMPARATOR_FIELDS if has(r, k)]
        if paired:
            kind, obs = 'paired, same run', paired
        elif others:
            kind, obs = 'other arm, same log (unpaired)', others
        elif copies:
            kind, obs = 'copied into the row (other run)', []
        else:
            kind, obs = 'missing', []
        own_missing = required(r, log)
        best = None
        for w, o in obs:
            m = required(o, log)
            same = not m and not own_missing
            cand = dict(where=w, arm=o.get('arm'), result=o['result'], clock=str(o.get(CLOCK.get(log, 'cpu'))),
                        checker=str(o.get('checker_cpu', '')), missing=';'.join(m), same_fields=same,
                        exit_both=has(o, 'exit') and has(r, 'exit'))
            if best is None or (cand['same_fields'], cand['exit_both']) > (best['same_fields'], best['exit_both']):
                best = cand
        comparators.append(dict(
            id=s['id'], verdict=s['verdict'], position=s['position'], pooled=s['pooled'], arm=str(r.get('arm', '')),
            clock_plus_checker=str(s['clock_plus_checker']), comparator=kind, observations=len(obs),
            copied_fields=';'.join(f"{k}={json.dumps(r[k], default=str)}" for k in copies),
            comparator_where=best['where'] if best else '', comparator_arm=best['arm'] if best else '',
            comparator_result=best['result'] if best else '', comparator_clock=best['clock'] if best else '',
            comparator_checker=best['checker'] if best else '',
            comparator_missing=best['missing'] if best else '',
            same_required_fields=bool(best and best['same_fields']),
            exit_recorded_both=bool(best and best['exit_both']),
            pair_qualifies=bool(best and best['same_fields'] and best['exit_both'] and kind == 'paired, same run')))
    by_kind = {k: split([c for c in comparators if c['comparator'] == k])
               for k in ('paired, same run', 'other arm, same log (unpaired)', 'copied into the row (other run)',
                         'missing')}
    same_fields = [c for c in comparators if c['same_required_fields']]
    qualifying = [c for c in comparators if c['pair_qualifies']]

    OUT.mkdir(parents=True, exist_ok=True)
    write('fields.csv', fields)
    write('recount.csv', recount)
    write('comparators.csv', comparators)
    out = dict(task='H26-07', inputs=dict({COMPANION[0]: COMPANION[1]}, **LOGS),
               module=dict(zip(('path', 'sha256'), MODULE)),
               ag1_cpu=dict(inputs_and_arms=len(ag1_values), verdict=dict(copied),
                            note='each (input, arm) has one ag1_cpu value, repeated in D17-02, K20-20 and S19-02: '
                                 'a copied comparator value, not an observation of that run'),
               recount=recount,
               comparators=dict(by_kind=by_kind,
                                same_required_fields_without_exit=split(same_fields),
                                same_required_fields_by_kind=dict(Counter(c['comparator'] for c in same_fields)),
                                qualifying_pairs=split(qualifying),
                                qualifying_pairs_note='a qualifying pair needs both observations in the same run, '
                                                      'paired, with clock, result, load, checker (if certified) and '
                                                      'an exit record; none qualifies' if not qualifying else ''),
               files={n: sha256((OUT / n).read_bytes()).hexdigest() for n in
                      ('fields.csv', 'recount.csv', 'comparators.csv')})
    (OUT / 'budget.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps({k: out[k] for k in ('ag1_cpu', 'recount', 'comparators')}, indent=1))
    for f in fields:
        print(f)


if __name__ == '__main__':
    main()
