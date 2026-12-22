"""I22-10: H22-02's 288 distinct role sets reconciled with success and file retention (records only).
A role set is a supporting record's {role: sha256} (crosswalk.json, 557 records on 257 originals), compared as canonical
JSON exactly as H22-02 counted them. Partition (expected 285 + 2 + 1 = 288):
  completion       the set occurs on at least one non-timeout record;
  timeout only     the set has a witness role but occurs only on timeout records;
  source only      the set is {cnf} alone (a call that left no file).
Per set: records, sources, evidence groups, success / timeout / historical counts, witness roles, and file retention --
every digest located in tracked storage (I22-05's index: archive!member or file path), else listed as not retained.
Every source with more than one witness-bearing set is spelled out: which roles differ between its sets and whether the
sets come from different deposits, runs or calls. 02780 is the no-file control: its Y20-18 'timeout, no file' record is
the source-only set, it adds no witness, and its source is credited only through its K20-22 success (checked both ways).
Output: experiments/results/i22-10-role-sets/role-sets.json.
Run from the repository root: python3 -m experiments.claude_i22_10_role_sets
Written by Opus (Claude Opus 5.5) for todo.md task I22-10.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path

R = Path('experiments/results')
OUT = R / 'i22-10-role-sets'


def key(roles):
    return json.dumps(roles, sort_keys=True)


def main():
    cw = json.loads((R / 'h22-02-crosswalk/crosswalk.json').read_bytes())
    idx = json.loads((R / 'i22-05-aggregate-index/index.json').read_bytes())
    loc = {}
    for e in idx['rows']:
        for r in e['refs']:
            for role, d in r['roles'].items():
                loc.setdefault(d, set()).update(r['deposits'][role])
    sets = defaultdict(lambda: dict(records=[], sources=set()))
    for row in cw['rows']:
        for t in row['supporting']:
            s = sets[key(t['roles'])]
            s['roles'] = t['roles']
            s['records'].append(dict(source=row['source'], w6_id=row['w6_id'], evidence=t['evidence'], run=t['run'], call=t['call'],
                                     status=t['status'], timeout=t['timeout'], historical=t['historical']))
            s['sources'].add(row['source'])
    assert sum(len(s['records']) for s in sets.values()) == 557
    out = []
    for k, s in sets.items():
        recs = s['records']
        witness = sorted(r for r in s['roles'] if r != 'cnf')
        part = ('source only' if not witness else 'completion' if any(not r['timeout'] for r in recs) else 'timeout only')
        missing = sorted(f'{r}:{d}' for r, d in s['roles'].items() if not loc.get(d))
        out.append(dict(roles=s['roles'], partition=part, witness_roles=witness, records=len(recs), sources=sorted(s['sources']),
                        evidence=sorted({r['evidence'] for r in recs}), success=sum(not r['timeout'] for r in recs),
                        timeout=sum(r['timeout'] for r in recs), historical=sum(r['historical'] for r in recs),
                        retained=not missing, not_retained=missing,
                        calls=sorted({(r['evidence'], r['run'], r['call'], r['status']) for r in recs})))
    part = Counter(x['partition'] for x in out)
    # sources with several witness-bearing sets
    by_src = defaultdict(list)
    for x in out:
        if x['witness_roles']:
            for s in x['sources']:
                by_src[s].append(x)
    multi = {}
    for s, xs in sorted(by_src.items()):
        if len(xs) < 2:
            continue
        roles = sorted({r for x in xs for r in x['roles']})
        differ = sorted(r for r in roles if len({x['roles'].get(r) for x in xs}) > 1)
        multi[s] = dict(w6_id=next((r['w6_id'] for row in cw['rows'] if row['source'] == s for r in [row]), None),
                        sets=len(xs), differing_roles=differ, same_witness_kind=len({tuple(x['witness_roles']) for x in xs}) == 1,
                        partitions=dict(Counter(x['partition'] for x in xs)),
                        evidence=[x['evidence'] for x in xs], calls=[x['calls'] for x in xs])
    # 02780 control
    row = next(r for r in cw['rows'] if r['w6_id'] == '02780')
    so = [x for x in out if x['partition'] == 'source only']
    ctl = dict(source=row['source'], credit=row['credit'], label=row['label'],
               records=[(t['evidence'], t['call'], t['status'], sorted(t['roles'])) for t in row['supporting']],
               source_only_set_is_02780=len(so) == 1 and so[0]['sources'] == [row['source']],
               adds_no_witness=all(len(t['roles']) == 1 for t in row['supporting'] if t['status'] == 'timeout, no file'),
               credited_only_through=sorted({t['evidence'] for t in row['supporting'] if not t['timeout']}),
               credit_without_the_success=('credited' if any(not t['timeout'] for t in row['supporting'] if t['evidence'] != 'F21-04 / K20-22') else 'timeout only'))
    summ = dict(role_sets=len(out), partition=dict(part), expected={'completion': 285, 'timeout only': 2, 'source only': 1},
                agrees=dict(part) == {'completion': 285, 'timeout only': 2, 'source only': 1},
                with_witness=sum(bool(x['witness_roles']) for x in out),
                timeout_only_sets=[dict(sources=x['sources'], w6=[r for row in cw['rows'] if row['source'] in x['sources'] for r in [row['w6_id']]],
                                        roles=x['roles'], records=x['records'], calls=x['calls'], retained=x['retained']) for x in out if x['partition'] == 'timeout only'],
                completion_sets_also_on_timeouts=sum(x['partition'] == 'completion' and x['timeout'] > 0 for x in out),
                timeout_records_on_completion_sets=sum(x['timeout'] for x in out if x['partition'] == 'completion'),
                retained={f'{a}, retained={b}': n for (a, b), n in Counter((x['partition'], x['retained']) for x in out).most_common()},
                not_retained=[(x['partition'], x['not_retained']) for x in out if not x['retained']],
                sets_shared_by_several_sources=sum(len(x['sources']) > 1 for x in out),
                sources_with_multiple_witness_sets=len(multi),
                multiple_sets_by_differing_roles=dict(Counter(','.join(v['differing_roles']) for v in multi.values())),
                multiple_sets_by_evidence=dict(Counter(' + '.join(sorted(set(sum(v['evidence'], [])))) for v in multi.values())),
                control_02780=ctl)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'role-sets.json').write_text(json.dumps(dict(summary=summ, multiple=multi, sets=sorted(out, key=lambda x: (x['partition'], x['sources']))),
                                                   indent=1, default=list) + '\n')
    print(json.dumps(summ, indent=1, default=list))


if __name__ == '__main__':
    main()
