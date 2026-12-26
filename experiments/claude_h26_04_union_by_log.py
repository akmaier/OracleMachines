"""H26-04: recount the historical union by log and original digest.
Inputs (pinned): E25-05 positions.csv (282 positions: 252 matched to a verified record, 30 unsupported), U24-08
archive_table.csv (312 originals: digest, id, verdict), and the eight logs, each equal to its D25-02 history
revision (git show). Every row of every log is read with F25-02's parser (imported unchanged, sha256 pinned) and
joined to its original digest: the row's id (W6 / X253 id) or, for K20-21, the 16-hex name prefix, through U24-08;
where a row carries sha256, it must equal that digest; a position row must give the positions.csv digest.
Every log row is classed:
  matched      a qualifying position with a verified record (exact, same_run_tag, other_run_bytes, different_set)
  unmatched    a qualifying position without one (E25-05 unsupported)
  over 10 s    certified, but not qualifying: the log's fits_10s is false, or (R19-02, no such field) clock + checker
               printed > 10 s
  failed       the run did not finish: result timeout or deadline
and every (log, original) pair takes the best class of its rows; an original with no row in a log is not observed
there. For each log, on the 252 matched positions, SAT and UNSAT apart: calls, unique inputs, repeated calls (calls -
unique), exclusive inputs (in no other log), inputs shared with other logs, and the pairwise overlap. The union is
checked by removing each log in turn (union - exclusive), and the 30 unmatched positions are reconciled with the union.
The 312 originals are split into: in the union; observed but only failed / over 10 s / unmatched; not observed in any
of the eight logs. No producer, solver or checker is run and no time is measured.
Outputs: experiments/results/h26-04-union-by-log/{logs.csv, overlap.csv, log_originals.csv, unmatched.csv,
union.json}
Run from the repository root: python3 -B -m experiments.claude_h26_04_union_by_log
Written by Opus (Claude Opus 5.5) for todo.md task H26-04.
"""
from collections import Counter, defaultdict
import csv
from decimal import Decimal
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess

from experiments import claude_f25_02_timing_fields as f2

R = Path('experiments/results')
OUT = R / 'h26-04-union-by-log'
PINS = {'e25-05-timing-companion/positions.csv': '44a78233072e9070d4dc9c698f3a2aa11d68033e8de62d614eb97f08e18988dc',
        'u24-08-archive-table/archive_table.csv': '672d55a9a765384151bd3d036bc24598f7046e9f3c5bd0b3aee2a95cca5ca49d',
        'd25-02-recovery-export/recovery_export.json':
            '2dd9117769c0ff8985ebcb04762ea13eaf67dbdd35b30098c6db64cbf27ffb44'}
MODULE = ('experiments/claude_f25_02_timing_fields.py', '4db29e894f65de55174d53e09a1d63fedbfe6f147ddb5f0f89c2971fd649a1f3')
MATCHED = ('exact', 'same_run_tag', 'other_run_bytes', 'different_set')
RANK = ['matched', 'unmatched', 'over 10 s', 'failed']
CLOCK = {'d17-02-budget/runs.jsonl': 'worker_cpu', 's19-02-quiet/runs.jsonl': 'worker_cpu',
         'k20-20-exit-records/runs.jsonl': 'worker_cpu'}


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def table(p):
    return list(csv.DictReader(io.StringIO(pinned(p).decode())))


def write(name, rows, keys=None):
    keys = keys or list(rows[0])
    with (OUT / name).open('w', newline='') as f:
        w = csv.DictWriter(f, keys, lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def split(digests, verdict):
    c = Counter(verdict[d] for d in digests)
    return dict(total=len(digests), SAT=c['SAT'], UNSAT=c['UNSAT'])


def main():
    assert sha256(Path(MODULE[0]).read_bytes()).hexdigest() == MODULE[1]
    positions = {p['position']: p for p in table('e25-05-timing-companion/positions.csv')}
    archive = table('u24-08-archive-table/archive_table.csv')
    assert len(positions) == 282 and len(archive) == 312
    verdict = {a['source']: a['verdict'] for a in archive}
    by_id = {a['id']: a['source'] for a in archive}
    assert len(by_id) == 312
    history = {v['path']: v for v in json.loads(pinned('d25-02-recovery-export/recovery_export.json'))
               ['history_references']}
    logs = sorted({p['log'] for p in positions.values()})
    assert len(logs) == 8
    log_sha = {}

    # 1. every log row, joined to its original and classed
    rows = []
    for log in logs:
        data = (R / log).read_bytes()
        e = history[str(R / log)]
        assert data == subprocess.run(['git', 'show', f"{e['commit']}:{R / log}"], capture_output=True,
                                      check=True).stdout, log
        log_sha[log] = sha256(data).hexdigest()
        for where, r in f2.parse(log, data).items():
            rid = r.get('id') or r['name'].split('_')[0]
            digest = by_id[rid]
            if 'sha256' in r:
                assert r['sha256'] == digest, where
            p = positions.get(where)
            if p:
                assert p['source'] == digest and p['id'] == rid, where
                cls = 'matched' if p['cls'] in MATCHED else 'unmatched'
                assert p['cls'] in MATCHED or p['cls'] == 'unsupported'
                reason = p['cls']
            elif r['result'] in ('timeout', 'deadline'):
                cls, reason = 'failed', r['result']
            else:
                assert r['result'] == 'certified', where
                if 'fits_10s' in r:
                    assert r['fits_10s'] is False, where
                    reason = 'fits_10s false'
                else:
                    clock = Decimal(str(r[CLOCK.get(log, 'cpu')]))
                    assert clock + Decimal(str(r['checker_cpu'])) > 10, where
                    reason = 'clock + checker > 10 s'
                cls = 'over 10 s'
            rows.append(dict(log=log, position=where, id=rid, source=digest, verdict=verdict[digest], cls=cls,
                             reason=reason, arm=str(r.get('arm', '')), route=str(r.get('route', ''))))
    assert {r['position'] for r in rows} >= set(positions)
    matched = [r for r in rows if r['cls'] == 'matched']
    assert len(matched) == 252 and sum(r['cls'] == 'unmatched' for r in rows) == 30

    # 2. per log, on the matched positions
    inputs = {log: {r['source'] for r in matched if r['log'] == log} for log in logs}
    union = set().union(*inputs.values())
    timed = {a['source'] for a in archive if a['timed'] == 'True'}
    assert union == timed and split(union, verdict) == dict(total=215, SAT=123, UNSAT=92)
    summary = []
    for log in logs:
        calls = [r for r in matched if r['log'] == log]
        others = set().union(*(inputs[o] for o in logs if o != log))
        excl, shared = inputs[log] - others, inputs[log] & others
        without = others
        assert len(without) == len(union) - len(excl)
        row = dict(log=log, rows=sum(r['log'] == log for r in rows))
        for v in ('SAT', 'UNSAT', 'total'):
            sel = (lambda d: True) if v == 'total' else (lambda d, v=v: verdict[d] == v)
            c = [r for r in calls if sel(r['source'])]
            u = {d for d in inputs[log] if sel(d)}
            row.update({f'calls_{v}': len(c), f'unique_{v}': len(u), f'repeated_{v}': len(c) - len(u),
                        f'exclusive_{v}': len({d for d in excl if sel(d)}),
                        f'shared_{v}': len({d for d in shared if sel(d)}),
                        f'union_without_{v}': len({d for d in without if sel(d)})})
        for k in RANK[1:]:
            row[f'{k.replace(" ", "_")}_rows'] = sum(r['log'] == log and r['cls'] == k for r in rows)
        row['matched_by_class'] = ';'.join(f'{k}={v}' for k, v in sorted(Counter(
            r['reason'] for r in calls).items()))
        summary.append(row)
    for v in ('SAT', 'UNSAT'):
        assert sum(s[f'calls_{v}'] for s in summary) == sum(r['verdict'] == v for r in matched)
    assert sum(s['calls_total'] for s in summary) == 252
    overlap = [dict(log=a, **{b: len(inputs[a] & inputs[b]) for b in logs}) for a in logs]
    multi = Counter(sum(d in inputs[l] for l in logs) for d in union)

    # 3. every (log, original) pair with a row; the original's best class there
    pairs = defaultdict(list)
    for r in rows:
        pairs[r['log'], r['source']].append(r)
    log_originals = []
    for (log, d), rs in sorted(pairs.items()):
        c = Counter(r['cls'] for r in rs)
        best = min(c, key=RANK.index)
        log_originals.append(dict(log=log, id=rs[0]['id'], source=d, verdict=verdict[d], status=best,
                                  **{k.replace(' ', '_'): c[k] for k in RANK},
                                  first_row=next(r['position'] for r in rs if r['cls'] == best)))
    best_any = {}
    for lo in log_originals:
        b = best_any.get(lo['source'])
        if b is None or RANK.index(lo['status']) < RANK.index(b):
            best_any[lo['source']] = lo['status']
    assert {d for d, s in best_any.items() if s == 'matched'} == union
    outside = {a['source'] for a in archive} - union
    observed_outside = {d: s for d, s in best_any.items() if d in outside}
    never = outside - set(observed_outside)
    by_status = {s: sorted(d for d, x in observed_outside.items() if x == s) for s in RANK[1:]}
    assert not by_status['unmatched']
    observed_detail = {lo['id']: {} for lo in log_originals if lo['source'] in observed_outside}
    for lo in log_originals:
        if lo['id'] in observed_detail:
            observed_detail[lo['id']][lo['log']] = dict(status=lo['status'], **{k.replace(' ', '_'): lo[
                k.replace(' ', '_')] for k in RANK if lo[k.replace(' ', '_')]})
    best_class = Counter(min((r['reason'] for r in matched if r['source'] == d), key=MATCHED.index) for d in union)
    assert best_class == Counter(exact=213, other_run_bytes=2)

    # 4. the 30 unmatched positions
    unmatched = []
    for r in rows:
        if r['cls'] != 'unmatched':
            continue
        p = positions[r['position']]
        elsewhere = sorted({f"{m['log']} ({m['reason']})" for m in matched if m['source'] == r['source']})
        unmatched.append(dict(position=r['position'], log=r['log'], id=r['id'], source=r['source'],
                              verdict=r['verdict'], run=p['run'], tag=p['tag'], clock=p['clock'], exit=p['exit'],
                              in_union=r['source'] in union, matched_positions_of_original=sum(
                                  m['source'] == r['source'] for m in matched), matched_in=';'.join(elsewhere)))
    assert len(unmatched) == 30 and all(u['in_union'] for u in unmatched)

    OUT.mkdir(parents=True, exist_ok=True)
    write('logs.csv', summary)
    write('overlap.csv', overlap)
    write('log_originals.csv', log_originals)
    write('unmatched.csv', unmatched)
    out = dict(task='H26-04', inputs=dict(PINS, **{str(R / l): log_sha[l] for l in logs}),
               module=dict(zip(('path', 'sha256'), MODULE)),
               rows=dict(total=len(rows), by_class=dict(Counter(r['cls'] for r in rows)),
                         by_reason=dict(sorted(Counter(f"{r['cls']}: {r['reason']}" for r in rows).items()))),
               matched=dict(positions=len(matched), by_class=dict(Counter(r['reason'] for r in matched)),
                            verdicts=split([r['source'] for r in matched], verdict) | dict(
                                note='positions, not originals')),
               union=dict(split(union, verdict), equals_u24_08_timed=True, by_best_class=dict(best_class),
                          originals_by_number_of_logs={str(k): v for k, v in sorted(multi.items())},
                          remove_one_log={s['log']: dict(exclusive=s['exclusive_total'],
                                                         union_without=s['union_without_total'],
                                                         union_without_SAT=s['union_without_SAT'],
                                                         union_without_UNSAT=s['union_without_UNSAT'])
                                          for s in summary}),
               unmatched=dict(positions=len(unmatched), originals=sorted({u['id'] for u in unmatched}),
                              by_log=dict(Counter(u['log'] for u in unmatched)), all_in_union=True,
                              union_without_unmatched_positions=len(union)),
               outside_union=dict(split(outside, verdict),
                                  observed_not_qualifying={s: dict(split(v, verdict), ids=sorted(
                                      a['id'] for a in archive if a['source'] in v)) for s, v in by_status.items()},
                                  observed_detail=observed_detail,
                                  not_observed_in_any_log=split(never, verdict)),
               log_originals=dict(pairs=len(log_originals), by_status=dict(Counter(
                   lo['status'] for lo in log_originals))),
               files={n: sha256((OUT / n).read_bytes()).hexdigest() for n in
                      ('logs.csv', 'overlap.csv', 'log_originals.csv', 'unmatched.csv')})
    (OUT / 'union.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps({k: out[k] for k in ('rows', 'matched', 'union', 'unmatched', 'outside_union',
                                          'log_originals')}, indent=1))
    for s in summary:
        print(s)


if __name__ == '__main__':
    main()
