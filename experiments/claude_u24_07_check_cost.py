"""U24-07: the cost of verifying the archived evidence, from existing checker measurements only.
Inputs (read only, pinned): T24-07's 14 shared file sets (46 positions); T24-02's table; N23-09's records (the worker and
checker readings of every qualifying position, as the producers recorded them); P24-03's execution per log; E21-07's
ground-truth statements on RUSAGE_CHILDREN accounting; the drivers at their commits (snippets asserted); the later
re-check records of the archive (E21-02, E21-11, D21-06, E21-03, the Dec 23 evening audit, the noon review's extra.json).
  attribution  a reading is individually attributable when its producer took a RUSAGE_CHILDREN difference around one
               checker subprocess with no other child reaped in the window (serial; E21-07 S3/S4); pooled readings
               (K20-22's three-thread pool) are not (E21-07: S3 fails under overlap);
  46 positions every reading in the shared sets: attributable or not, its value, equal values within a set or across
               the 46 (separate measurements that coincide at millisecond resolution, not copies), spread per set;
  all 282      observed serial / pooled / missing, for the qualifying positions as a whole;
  archive      the later checks of the deposited files: which record CPU (none);
  bound        totals of recorded readings only. No reading is extrapolated to a check that was not timed, and no
               speedup from checking a shared file set once is claimed.
No producer, solver or checker is run.
Output: experiments/results/u24-07-check-cost/check_cost.json
Run from the repository root: python3 -m experiments.claude_u24_07_check_cost
Written by Opus (Claude Opus 5.5) for todo.md task U24-07.
"""
from collections import Counter, defaultdict
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

R = Path('experiments/results')
OUT = R / 'u24-07-check-cost'
PINS = {'t24-07-digest-limits/limits.json': 'dc7409d3856f7302a79c1c88e9658862791b7aa233e2c023e332da01d49acb65',
        't24-02-positions-table/positions.json': '110867f3cc8350914b0c4c37b3d0f21c4e31a81c7266bf17bab32c37beaf3c41',
        'n23-09-timing-records/records.json': 'f89c27ffecef3d455d25ddba06a8d67892f08a0c746e40131418216446f24657',
        'p24-03-serial-trace/serial_trace.json': '763dedca2942f162b52650d55e4b83459ef4bfd4365b4c59842e92602d7f7453',
        'e21-07-timing-ground-truth/run.json': 'd8b83ad041e0c18752c10be5fea58cde0b3298da523f3be3eeb3af089cc22cfd'}
LATER = ['e21-02-timer-validate/run.json', 'e21-11-offline-check/expected.json', 'd21-06-y2018-audit/run.json',
         'e21-03-replay-wrapper/run.json', 'cnf-opus-dec23-evening-review/audit.json', 'cnf-opus-dec24-noon-review/extra.json']
# the code that took each reading, at the commit that produced the log
CODE = {
    'D17-01': ('f295b8ae9', 'experiments/claude_d17_01_ag1_repeats.py',
               ["r0 = resource.getrusage(resource.RUSAGE_CHILDREN)",
                "out = R.replay(certs, name, verifier='verifier/verify_certificate_v11.py')",
                "r['replay'], r['checker_cpu'] = timed_replay(certs, nm)"]),
    'D17-02': ('c7684c9e2', 'experiments/claude_d17_02_budget.py',
               ["r0 = resource.getrusage(resource.RUSAGE_CHILDREN)",
                "out = R.replay(certs, tag, verifier='verifier/verify_certificate_v11.py')",
                "row['replay'], row['checker_cpu'] = replay(certs, tag)"]),
    'S19-02': ('2227eda13', 'experiments/claude_d17_02_budget.py',
               ["r0 = resource.getrusage(resource.RUSAGE_CHILDREN)",
                "row['replay'], row['checker_cpu'] = replay(certs, tag)"]),
    'K20-21': ('a66167408', 'experiments/claude_k20_21_r1908_fresh.py',
               ["r = K22.call('experiments.claude_x257_cdcl_first', src, work, tag)"]),
    'K20-21 helper': ('0643d399d', 'experiments/claude_k20_22_replay_cpu.py',
                      ["r0 = resource.getrusage(resource.RUSAGE_CHILDREN)",
                       "r['replay'], r['checker_cpu'], r['checker_out'] = replay(certs, tag)"]),
}


def js(p):
    b = (R / p).read_bytes()
    if p in PINS:
        assert sha256(b).hexdigest() == PINS[p], p
    return json.loads(b)


def main():
    for k, (rev, path, snips) in CODE.items():
        text = subprocess.run(['git', 'show', f'{rev}:{path}'], capture_output=True, text=True, check=True).stdout
        for s in snips:
            assert s in text, (k, s)
    gt = js('e21-07-timing-ground-truth/run.json')['statements']
    assert gt['serial']['S3'] == [12, 12] and gt['overlap']['S3'] == [0, 3] and gt['serial']['S4'] == [12, 12]

    logs = js('p24-03-serial-trace/serial_trace.json')['logs']
    execution = {m['run']: m['execution'] for m in logs.values()}
    recs = {e['at']: e for e in js('n23-09-timing-records/records.json')['records']}
    table = js('t24-02-positions-table/positions.json')['table']
    by_tag = {(r['batch'], r['producer_tag']): r for r in table}
    multi = js('t24-07-digest-limits/limits.json')['multi']
    assert len(multi) == 14 and sum(m['positions'] for m in multi) == 46

    def attributable(batch, at):
        if batch == 'K20-22' and at.startswith('k20-22-replay-cpu/run.json $.y2018'):
            return False, 'pooled: RUSAGE_CHILDREN difference in a process running three calls at once (E21-07: S3 0/3 under overlap)'
        return True, 'serial: RUSAGE_CHILDREN difference around one checker subprocess (E21-07: S3 12/12 serial)'

    sets, readings = [], []
    for m in multi:
        rows = []
        for c in m['calls']:
            batch, tag = c.split(' ', 1)
            r = by_tag[(batch, tag)]
            e = recs[r['position']]
            ok, how = attributable(batch, r['position'])
            assert e['checker'] == 'separate process' and e['checker_cpu'] is not None
            rows.append(dict(position=r['position'], batch=batch, tag=tag, worker=e['worker'], checker_cpu=e['checker_cpu'],
                             replay=e['replay'], attributable=ok, how=how))
        vals = [Decimal(x['checker_cpu']) for x in rows]
        eq = Counter(x['checker_cpu'] for x in rows)
        sets.append(dict(source=m['source'], verdict=m['verdict'], witness=m['witness'][:16], positions=len(rows),
                         readings=rows, checker_min=str(min(vals)), checker_max=str(max(vals)),
                         checker_sum=str(sum(vals)), spread=str(max(vals) - min(vals)),
                         equal_values={k: n for k, n in eq.items() if n > 1}))
        readings += rows
    assert len(readings) == 46 and all(x['attributable'] for x in readings)
    total = sum(Decimal(x['checker_cpu']) for x in readings)
    by_verdict = defaultdict(Decimal)
    for s in sets:
        by_verdict[s['verdict']] += Decimal(s['checker_sum'])
    eq_all = Counter(x['checker_cpu'] for x in readings)
    repeated = dict(within_a_set=sum(n for s in sets for n in s['equal_values'].values()),
                    sets_with_equal_values=sum(bool(s['equal_values']) for s in sets),
                    across_the_46={k: n for k, n in sorted(eq_all.items()) if n > 1},
                    reading='each row took its own RUSAGE_CHILDREN difference around its own checker call (code asserted); '
                            'equal values are separate measurements that coincide at millisecond resolution, not copies')

    # all 282 qualifying positions
    fit = [e for e in recs.values() if e['fit']]
    assert len(fit) == 282
    kinds = Counter()
    for e in fit:
        batch = e['group'] if e['group'] != 'X251' else None
        at = e['at']
        if at.startswith('k20-22-replay-cpu/run.json $.y2018'):
            kinds['pooled (K20-22), not attributable'] += 1
        elif e['checker_cpu'] is None:
            kinds['missing'] += 1
        else:
            kinds['serial, attributable'] += 1
    assert kinds == {'serial, attributable': 83, 'pooled (K20-22), not attributable': 199}
    in_sets = {x['position'] for x in readings}
    matched = {r['position'] for r in table if r['roles']}
    k22 = [e for e in fit if e['at'].startswith('k20-22')]
    assert not in_sets & {e['at'] for e in k22}

    # later checks of the deposited files: no CPU recorded
    later = {}
    for p in LATER:
        t = (R / p).read_text()
        later[p] = sorted(set(re.findall(r'"([a-z_]*cpu[a-z_]*)"', t)))
    assert not any(later.values())

    out = dict(
        shared_sets=dict(sets=len(sets), positions=len(readings), attributable=sum(x['attributable'] for x in readings),
                         pooled=0, missing=0, checker_cpu_total=str(total), by_verdict={k: str(v) for k, v in sorted(by_verdict.items())},
                         per_set=[{k: v for k, v in s.items() if k != 'readings'} for s in sets]),
        repeated_values=repeated,
        qualifying_282=dict(kinds),
        matched_252=dict(serial=len(matched - {e['at'] for e in k22}), pooled=len(matched & {e['at'] for e in k22})),
        later_checks_of_the_archive={p: (v or 'no CPU field') for p, v in later.items()},
        accounting=dict(e21_07_serial_S3=gt['serial']['S3'], e21_07_overlap_S3=gt['overlap']['S3'],
                        code={k: f'{rev} {path}' for k, (rev, path, _) in CODE.items()}),
        bound=('Recorded checker CPU only: 46 attributable serial readings on 14 shared file sets. The archived files were '
               're-checked later (E21-02, E21-11, D21-06, E21-03, Dec 23 evening, noon review) without CPU readings, so the '
               'cost of verifying the archive as stored is not measured. No speedup from checking a shared set once is claimed.'),
        readings=readings)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'check_cost.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps({k: v for k, v in out.items() if k != 'readings'}, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
