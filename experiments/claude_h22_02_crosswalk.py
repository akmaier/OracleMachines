"""H22-02: per-original crosswalk of the evidence reviewed at 04:00 (records only; nothing is rerun).
Joined on the sha256 of the original CNF bytes:
  F21-04's inventory of the original four deposits (D20, K20-21, K20-22, Y20-18; 502 calls), each call with E21-06's
    original verifier / fresh result where it has one (D20, Y20-18), K20-21 / K20-22's replay helper otherwise;
  G22-02's manifest (AJ11 + Z20-23/W20-11 calls; success vs timeout leftover) with its clone replay (v11, v4 fast);
  G22-04's manifest (41 K20-13 certificates) with its clone replay (v13);
  G22-11's deposit (four older X253 witnesses from old scratch) with its replay from the bundle.
Every supporting call is kept with its verifier, verdict and full role digests. Two flags per call, never merged into a
success: timeout (the call timed out; its file proves nothing about the deadline) and historical (a witness produced by an
earlier, different run on the same bytes; no timing credit to the run being reviewed).
Counts: credited = originals with at least one non-timeout record; plus timeout-only. Derived per label, in W6
(y3-identity-join's w6 panel) and among X251's 41 W6 misses, and compared with the review's 255 (125 / 130; W6 216;
misses 16) and 257 (W6 218; misses 18). Any difference is listed by full hash. Label conflicts across records are listed.
Output: experiments/results/h22-02-crosswalk/crosswalk.json.
Run from the repository root: python3 -m experiments.claude_h22_02_crosswalk
Written by Opus (Claude Opus 5.5) for todo.md task H22-02.
"""
from collections import Counter
import json
from pathlib import Path

R = Path('experiments/results')
OUT = R / 'h22-02-crosswalk'
EXPECT = {'credited': dict(total=255, SAT=125, UNSAT=130, w6=216, misses=16),
          'with_timeout_only': dict(total=257, SAT=125, UNSAT=132, w6=218, misses=18)}


def jl(p):
    return [json.loads(l) for l in (R / p).read_text().splitlines() if l.strip()]


def js(p):
    return json.loads((R / p).read_text())


def roles(files):
    return {k: v['sha256'] for k, v in sorted(files.items())}


def build():
    calls = []                                        # (source sha256, record)
    led = {(r['run'], r['call']): r for r in js('e21-06-evidence-ledger/ledger.json')['rows']}
    helper = {'K20-21': 'v11 / verify_model (K20-21 replay via K20-22 helper)', 'K20-22': 'v11 / verify_model (K20-22 replay helper)'}
    for o in js('f21-04-original-inventory/inventory.json')['originals']:
        for t in o['trials']:
            e = led.get((t['run'], t['call']))
            calls.append((o['source'], dict(evidence='F21-04 / ' + t['deposit'], run=t['run'], call=t['call'], status=t['status'], label=t['label'],
                                            verifier=e['original_verifier'] if e else helper[t['deposit']],
                                            verdict=(e['fresh_result'] + ' (E21-11 fresh)') if e else 'recorded success',
                                            roles=dict(roles(t['witnesses'] or {}), cnf=o['source']),
                                            timeout=t['status'] != 'success', historical=False)))
    clone = js('g22-02-unlinked-successes/clone.json')['calls']
    for c in js('g22-02-unlinked-successes/manifest.json')['calls']:
        v = clone[c['call']]
        succ = c['cls'] == 'success'
        calls.append((c['files']['cnf']['sha256'], dict(evidence='G22-02', run=c['run'], call=c['call'], status=c['cls'], label='UNSAT',
                                                        verifier=' + '.join(k for k in v if k.startswith('verify')),
                                                        verdict='; '.join(f"{k} rc {x['rc']} {x['out']}" for k, x in v.items() if k.startswith('verify')),
                                                        roles=roles(c['files']), timeout=not succ, historical=False)))
    clone = js('g22-04-k2013-retention/clone.json')['calls']
    for c in js('g22-04-k2013-retention/manifest.json')['calls']:
        v = clone[c['call']]
        calls.append((c['source']['sha256'], dict(evidence='G22-04 / K20-13', run='K20-13', call=c['call'], status=c['recorded'], label='UNSAT',
                                                  verifier='v13 (G22-04 clone)', verdict=f"rc {v['rc']} {v['out']}",
                                                  roles=roles(c['files']), timeout=c['recorded'] != 'certified', historical=False)))
    d = js('g22-11-aj5-replication/deposit.json')
    for e in d['entries']:
        w = next(k for k in e['files'] if k != 'cnf')
        calls.append((e['files']['cnf']['sha256'], dict(evidence='G22-11 / X253 older witness', run=e['witness'].split('/')[1], call=e['source'],
                                                        status='historical witness', label='SAT' if e['kind'] == 'model' else 'UNSAT',
                                                        verifier='verify_model' if e['kind'] == 'model' else 'v11',
                                                        verdict=str(d['replay_from_bundle'][f"{e['source']}:{e['files'][w]['name']}"]) + ' (G22-11 bundle replay)',
                                                        roles=roles(e['files']), timeout=False, historical=True)))
    return calls


def main():
    calls = build()
    w6 = {r['byte_sha256']: r for r in jl('y3-identity-join/sources.jsonl') if r['panel'] == 'w6'}
    misses = {r['bytes_sha256'] for r in jl('x251-php-table/w6/run.jsonl') if r['v7k17']['result'] == 'timeout'}
    x253 = {r['sha256']: r['id'] for r in jl('x253-heldout13/j3/run.jsonl')}
    assert len(misses) == 41
    orig = {}
    for h, c in calls:
        assert c['roles']['cnf'] == h, (h, c['call'])
        orig.setdefault(h, []).append(c)
    rows, conflicts = [], []
    for h, cs in sorted(orig.items()):
        labels = sorted({c['label'] for c in cs if c['label']})
        if len(labels) > 1:
            conflicts.append(h)
        credited = [c for c in cs if not c['timeout']]
        rows.append(dict(source=h, w6_id=w6[h]['id'] if h in w6 else None, x253_id=x253.get(h), x251_miss=h in misses,
                         w6_truth=(('SAT' if w6[h]['truth'] else 'UNSAT') if h in w6 and w6[h]['truth'] is not None else None),
                         label=labels[0] if len(labels) == 1 else labels,
                         evidence=sorted({c['evidence'] for c in cs}),
                         credit='credited' if credited else 'timeout only',
                         only_historical=bool(credited) and all(c['historical'] for c in credited),
                         calls=len(cs), timeout_calls=sum(c['timeout'] for c in cs), historical_calls=sum(c['historical'] for c in cs),
                         distinct_role_sets=len({json.dumps(c['roles'], sort_keys=True) for c in cs}),
                         supporting=cs))
    def tally(sel):
        return dict(total=len(sel), SAT=sum(r['label'] == 'SAT' for r in sel), UNSAT=sum(r['label'] == 'UNSAT' for r in sel),
                    w6=sum(r['w6_id'] is not None for r in sel), misses=sum(r['x251_miss'] for r in sel))
    got = {'credited': tally([r for r in rows if r['credit'] == 'credited']), 'with_timeout_only': tally(rows)}
    four = [r for r in rows if any(e.startswith('F21-04') for e in r['evidence'])]
    added = [r for r in rows if r['credit'] == 'credited' and r not in four]
    diff = {k: {f: (got[k][f], EXPECT[k][f]) for f in EXPECT[k] if got[k][f] != EXPECT[k][f]} for k in EXPECT}
    w6_mismatch = [r['source'] for r in rows if r['w6_truth'] and r['label'] != r['w6_truth']]
    summ = dict(originals=len(rows), calls=len(calls), by_evidence=dict(sorted(Counter(c['evidence'] for _, c in calls).items())),
                four_deposits=tally(four), added_by_g22=tally(added),
                added_by_source=dict(sorted(Counter(min(r['evidence']) for r in added).items())),
                added_in_w6=[r['w6_id'] for r in added if r['w6_id']],
                timeout_only=[dict(source=r['source'], w6_id=r['w6_id'], calls=r['calls']) for r in rows if r['credit'] == 'timeout only'],
                timeout_calls=sum(c['timeout'] for _, c in calls),
                timeout_calls_on_credited=sum(c['timeout'] for r in rows if r['credit'] == 'credited' for c in r['supporting']),
                only_historical=[dict(source=r['source'], x253_id=r['x253_id'], label=r['label']) for r in rows if r['only_historical']],
                derived=got, expected=EXPECT, differences=diff, agrees=not any(diff.values()),
                label_conflicts=conflicts, label_vs_w6_truth_mismatch=w6_mismatch,
                distinct_role_sets=len({json.dumps(c['roles'], sort_keys=True) for _, c in calls}),
                non_timeout_calls_without_accept=[(c['evidence'], c['call']) for _, c in calls if not c['timeout'] and not any(x in c['verdict'] for x in ('ACCEPT', 'accepted', 'None', 'success'))])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'crosswalk.json').write_text(json.dumps(dict(summary=summ, rows=rows), indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
