"""F21-05: E21-05's per-original record lists made unambiguous. E21-05's run.json kept only the first six contributing
records per original ('records', capped) beside the full count ('n_records'); its doc's table showed those six for R19-01's
pebbling source although nine records contribute. Here the full membership is rebuilt the way E21-05 built it (D20
units with a recorded success + certified Y20-18 records, grouped by source sha256) and compared, per original, with
E21-05's stored count and displayed list: count equal, displayed list a prefix of the full list, number not displayed.
Output: experiments/results/f21-05-full-membership/members.json -- every contributing call of every original.
Run from the repository root: python3 -m experiments.claude_f21_05_full_membership
Written by Opus (Claude Opus 5.5) for todo.md task F21-05.
"""
import json
from pathlib import Path

R = Path('experiments/results')
OUT = R / 'f21-05-full-membership'


def main():
    import experiments.claude_d21_02_validate as D02
    vs = D02.load_saved()
    succ = vs.recorded_successes()
    full = {}
    for u in json.loads((R / 'd20-05-replay-index/index.json').read_text())['units']:
        if (u['run'], u['tag']) in succ:
            full.setdefault(dict(vs.signature(u))['cnf'], []).append(f"{u['run']}/{u['tag']}")
    for e in json.loads((R / 'd21-05-y2018-deposit/index.json').read_text())['ids']:
        if e['recorded_result'] == 'certified':
            full.setdefault(e['files']['cnf']['sha256'], []).append(f"Y20-18/{e['id']}")
    e05 = {r['sha256']: r for r in json.loads((R / 'e21-05-originals-w6/run.json').read_text())['rows']}
    assert set(full) == set(e05) and len(full) == 218
    rows = []
    for h in sorted(full):
        f, r = full[h], e05[h]
        rows.append(dict(sha256=h, w6_ids=r['w6_ids'], verdict=r['verdict'], calls=f, n_calls=len(f), e21_05_n_records=r['n_records'],
                         e21_05_displayed=r['records'], count_equal=len(f) == r['n_records'], displayed_is_prefix=f[:len(r['records'])] == r['records'],
                         not_displayed=len(f) - len(r['records'])))
    trunc = [r for r in rows if r['not_displayed']]
    r1901 = next(r for r in rows if r['sha256'].startswith('d9748eb3'))
    summ = dict(originals=len(rows), calls=sum(r['n_calls'] for r in rows), counts_equal=sum(r['count_equal'] for r in rows),
                displayed_prefix=sum(r['displayed_is_prefix'] for r in rows),
                truncated_originals=[dict(sha256=r['sha256'][:16], w6=r['w6_ids'], calls=r['n_calls'], displayed=len(r['e21_05_displayed'])) for r in trunc],
                r19_01=dict(sha256=r1901['sha256'], calls=r1901['calls'], displayed=r1901['e21_05_displayed'], not_displayed=r1901['calls'][len(r1901['e21_05_displayed']):]))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'members.json').write_text(json.dumps(dict(summary=summ, originals=rows), indent=1) + '\n')
    print(json.dumps(summ, indent=1))
    assert summ['counts_equal'] == summ['displayed_prefix'] == len(rows)


if __name__ == '__main__':
    main()
