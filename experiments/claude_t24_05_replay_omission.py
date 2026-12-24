"""T24-05: how E21-02's independent replay dropped out between the deposit check and L22-04's labels.
Inputs (read only): E21-02's record; E21-06's ledger; the code of H22-02, I22-05 and L22-04 at their result commits
(snippets asserted; each asserted not to read E21-02); I22-05's index and L22-04's selection (pinned, labels kept as
they are); D21-06's Y20-18 audit and E21-03's D20 replay (the replays E21-06 carried); W6 and R19-08 for sources.
  chain     per stage: commit, what it reads for a replay result, and whether E21-02 is among its inputs;
  refs      every I22-05 reference with a K20-21 or K20-22 witness: its result string and whether E21-02 accepted
            the same record with the same witness digest;
  labels    all 312 L22-04 originals: the label as published, whether any of its references lost an E21-02 check, and
            the label L22-04's own rule gives when that check is admitted;
  first     per affected original, the earliest committed record of a successful independent replay among E21-02,
            D21-06 and E21-03, against the timing call's date; L22-04's label date for contrast;
  negative  02186: no reference, no deposit, no replay in any of these records.
No producer, solver or checker is run.
Output: experiments/results/t24-05-replay-omission/omission.json
Run from the repository root: python3 -m experiments.claude_t24_05_replay_omission
Written by Opus (Claude Opus 5.5) for todo.md task T24-05.
"""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import subprocess

R = Path('experiments/results')
OUT = R / 't24-05-replay-omission'
PINS = {'i22-05-aggregate-index/index.json': '62615a6394e2df4879540297e8781f6759fc8d55d43e7bf2ed48759efd0a1bba',
        'l22-04-selection-reconcile/selection.json':
        '5dd74dba9accf00ee75edc732d60d22f2dae38dc68f52dbd89bd18c89e12ca50'}
REPLAYS = {'E21-02': 'e21-02-timer-validate/run.json', 'D21-06': 'd21-06-y2018-audit/run.json',
           'E21-03': 'e21-03-replay-wrapper/run.json', 'E21-06': 'e21-06-evidence-ledger/ledger.json'}
CHAIN = [
    ('E21-02', 'experiments/claude_e21_02_timer_validate.py', 'e21-02-timer-validate/run.json',
     ["blob = (DEP / f'{name}.tar.gz').read_bytes()"], 'replays both E21-01 bundles in a separate process'),
    ('E21-06', 'experiments/claude_e21_06_evidence_ledger.py', 'e21-06-evidence-ledger/ledger.json',
     ["fresh_result      today's outcome: E21-03's wrapper for D20 units, D21-06's audit for Y20-18 records;"],
     'fresh results for D20 and Y20-18 only'),
    ('F21-04', 'experiments/claude_f21_04_original_inventory.py', 'f21-04-original-inventory/inventory.json',
     ["K20-22   E21-01's k20-22-y2018 bundle (200 fresh calls on the Y20-18 IDs);"], 'lists the K20-21 / K20-22 trials'),
    ('H22-02', 'experiments/claude_h22_02_crosswalk.py', 'h22-02-crosswalk/crosswalk.json',
     ["led = {(r['run'], r['call']): r for r in js('e21-06-evidence-ledger/ledger.json')['rows']}",
      "verdict=(e['fresh_result'] + ' (E21-11 fresh)') if e else 'recorded success',"],
     'a fresh result only from E21-06; otherwise "recorded success"'),
    ('I22-05', 'experiments/claude_i22_05_aggregate_index.py', 'i22-05-aggregate-index/index.json', [],
     "carries H22-02's verdict as the reference result"),
    ('L22-04', 'experiments/claude_l22_04_selection_reconcile.py', 'l22-04-selection-reconcile/selection.json',
     ["REPLAY = ('accepted', 'rc 0 ACCEPT', 'verify_certificate_v11 rc 0 ACCEPT', 'ACCEPT (G22-11', 'None (G22-11', 'positive;')",
      "verified = 'replayed' if rep else 'in-run check only' if inrun else 'none'"],
     "'replayed' only for the listed result strings; 'recorded success' is in-run"),
]


def git(*a):
    return subprocess.run(['git', *a], capture_output=True, text=True, check=True).stdout


def commit(p):
    return git('log', '--diff-filter=A', '--format=%h %ad', '--date=format:%Y-%m-%d %H:%M', '--', str(R / p)).split('\n')[-2]


def read(p):
    b = (R / p).read_bytes()
    if PINS.get(p):
        assert sha256(b).hexdigest() == PINS[p], p
    return json.loads(b)


def main():
    chain = []
    for stage, code, out, snippets, reads in CHAIN:
        c = commit(out)
        text = git('show', f"{c.split()[0]}:{code}")
        assert all(s in text for s in snippets), stage
        chain.append(dict(stage=stage, code=code, result=out, commit=c, reads=reads,
                          reads_e21_02=('e21-02' in text or 'E21-02' in text) and stage != 'E21-02'))
    assert [x['stage'] for x in chain if x['reads_e21_02']] == []
    dates = {k: commit(v) for k, v in REPLAYS.items()}

    w6 = {r['id']: r['bytes_sha256'] for r in map(json.loads, (R / 'x251-php-table/w6/run.jsonl').read_text().splitlines())}
    r19 = {r['name']: r['sha256'] for r in json.loads((R / 'r19-08-skyscrapers9/manifest.json').read_text())}
    e02 = read(REPLAYS['E21-02'])['rows']
    e02_ok = {}
    for r in e02['k20-22-y2018']:
        e02_ok['K20-22', r['record']] = (r['check_now'].endswith(':ok'), r['witness_sha256'], w6[r['record']])
    for r in e02['k20-21']:
        e02_ok['K20-21', r['record']] = (r['check_now'].endswith(':ok'), r['witness_sha256'], r19[r['record'].rsplit('_', 1)[0]])
    led_runs = Counter(r['run'] for r in read(REPLAYS['E21-06'])['rows'])
    assert not {'K20-21', 'K20-22'} & set(led_runs)

    index = read('i22-05-aggregate-index/index.json')['rows']
    refs, lost = [], defaultdict(list)
    for row in index:
        for x in row['refs']:
            if x['run'] in ('K20-21', 'K20-22') and len(x['roles']) > 1:
                ok, wit, src = e02_ok[x['run'], x['call']]
                role = 'model.json' if 'model.json' in x['roles'] else 'cert.json'
                same = wit == x['roles'][role] and src == row['source']
                refs.append(dict(source=row['source'], run=x['run'], call=x['call'], result=x['result'],
                                 e21_02=ok and same))
                if ok and same and x['result'] == 'recorded success':
                    lost[row['source']].append(f"{x['run']} {x['call']}")
    assert Counter((r['run'], r['result'], r['e21_02']) for r in refs) == {('K20-22', 'recorded success', True): 200,
                                                                         ('K20-21', 'recorded success', True): 12}

    sel = read('l22-04-selection-reconcile/selection.json')['rows']
    assert len(sel) == 312
    labels, changed = Counter(), []
    for o in sel:
        with_e02 = 'replayed' if (o['verified'] == 'replayed' or lost.get(o['source'])) else o['verified']
        labels[o['verified'], with_e02, bool(lost.get(o['source']))] += 1
        if with_e02 != o['verified']:
            changed.append(o)
    assert len(changed) == 2

    # earliest committed successful independent replay per affected original
    d06 = {r['original_sha256']: r for r in read(REPLAYS['D21-06'])['rows'] if r.get('checker_accepts')}
    src_of = {(x['run'], x['call']): r['source'] for r in index for x in r['refs']}
    e03 = defaultdict(list)
    for r in read(REPLAYS['E21-03'])['rows']:
        if r['outcome'] == 'accepted':
            e03[src_of[r['run'], r['tag']]].append(f"{r['run']} {r['tag']}")
    first = []
    for src in sorted(lost):
        cands = [('E21-02', dates['E21-02'], lost[src])]
        if src in d06:
            cands.append(('D21-06', dates['D21-06'], [f"Y20-18 {d06[src]['id']}"]))
        if src in e03:
            cands.append(('E21-03', dates['E21-03'], e03[src]))
        cands.sort(key=lambda c: c[1].split(' ', 1)[1])
        o = next(x for x in sel if x['source'] == src)
        first.append(dict(source=src, w6_id=o['w6_id'], label=o['verified'], first=cands[0][0], first_date=cands[0][1],
                          by=cands[0][2], all=[dict(record=c[0], date=c[1], calls=c[2]) for c in cands]))
    by_first = Counter((f['first'], f['label']) for f in first)

    # timing calls of the two changed originals
    k21 = json.loads((R / 'k20-21-r1908-fresh/run.json').read_text())['rows']
    k22 = json.loads((R / 'k20-22-replay-cpu/run.json').read_text())['y2018']['rows']
    detail = []
    for o in changed:
        f = next(x for x in first if x['source'] == o['source'])
        if o['w6_id']:
            pos = [f'k20-22-replay-cpu/run.json $.y2018.rows[{i}]' for i, r in enumerate(k22) if r['id'] == o['w6_id']]
            timing_commit = commit('k20-22-replay-cpu/run.json')
        else:
            pos = [f'k20-21-r1908-fresh/run.json $.rows[{i}]' for i, r in enumerate(k21) if r19[r['name']] == o['source']]
            timing_commit = commit('k20-21-r1908-fresh/run.json')
        detail.append(dict(source=o['source'], w6_id=o['w6_id'], published_label=o['verified'],
                           label_with_e21_02='replayed', timing=o['timing'], timing_positions=pos,
                           timing_commit=timing_commit, first_replay=f['first'], first_replay_date=f['first_date'],
                           first_replay_calls=f['by'], label_commit=commit('l22-04-selection-reconcile/selection.json')))

    neg = '02186'
    neg_src = w6[neg]
    negative = dict(w6_id=neg, source=neg_src, in_l22_04=any(o['source'] == neg_src for o in sel),
                    in_i22_05=any(r['source'] == neg_src for r in index),
                    in_e21_02=any(v[2] == neg_src for v in e02_ok.values()), in_d21_06=neg_src in d06,
                    in_e21_03=neg_src in e03)
    assert not any(v for k, v in negative.items() if k.startswith('in_'))

    summary = dict(
        chain=[f"{c['stage']} {c['commit']}: {c['reads']}" for c in chain],
        refs=dict(Counter(f"{r['run']}: {r['result']}; E21-02 accepted the same witness: {r['e21_02']}" for r in refs)),
        originals_with_a_lost_check=len(lost),
        labels={f'{a} -> {b} (lost check: {c})': n for (a, b, c), n in sorted(labels.items())},
        changed=[f"{d['w6_id'] or d['source'][:16]}: {d['published_label']} -> replayed, first {d['first_replay']} {d['first_replay_date']}"
                 for d in detail],
        first_replay={f'{a} ({b})': n for (a, b), n in sorted(by_first.items())},
        replay_dates=dates, negative=negative)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'omission.json').write_text(json.dumps(dict(summary=summary, chain=chain, changed=detail, first=first),
                                                  indent=1, sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
