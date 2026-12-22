"""H22-01: corrected ledger of execution-time digests for every fitting call (G22-10's JSON is not edited).
G22-10 traced only the first qualifying trial per original; its summary field originals_with_execution_bound_trial_anywhere
(= 4) counted originals with a K20-21 fitting trial, i.e. a digest for the top-level witness file only. Here all 53
fitting calls (F21-01's 41 D20 fits + K20-21's 12 controls, all <= 10.0 s from one serial receipt) are classified role
by role.
Execution-time record: the call's OWN receipt row, as written by the run itself (D17-01 / D17-02 / S19-02 / R19-02
runs.jsonl, k20-21-r1908-fresh run.json). Not D20-02's r1902-receipts: F21-01 joins R19-02 timing there, but D20-02
hashed the files left in scratch after the run (a later record), so it is used for timing only. A role counts as digested at execution only when its
full sha256 appears somewhere in that row. Digests in later records (D20-05 / D20-15 / F21-04 / E21-01 inventories) never
count, whatever they say.
Required roles of a call: F21-04's role set for the trial, plus every file a top-level JSON witness names (key 'proof'),
read from the archived bytes -- so a sidecar missing from an inventory is still required.
Per call: all = every required role digested in the receipt; json_only = the top-level JSON digested, some named
sidecar not; none = no witness digest in the receipt. Per original: the best category over its fitting calls.
Tests (on copies): a sidecar role deleted from the inventory stays required (json_only, not all); a sidecar digest added
to a later record does not count, the same digest added to the receipt copy does (positive control); five seeded
permutations of the trial order (and of the originals) give the same aggregate.
Output: experiments/results/h22-01-execution-digests/ledger.json.
Run from the repository root: python3 -m experiments.claude_h22_01_execution_digests
Written by Opus (Claude Opus 5.5) for todo.md task H22-01.
"""
from collections import Counter
import copy
import gzip
import hashlib
import json
from pathlib import Path
import random
import re
import subprocess
import tarfile

import experiments.claude_f21_01_timing_join as F01

R = Path('experiments/results')
OUT = R / 'h22-01-execution-digests'
HEX = re.compile(r'\b[0-9a-f]{64}\b')
RANK = {'none': 0, 'json_only': 1, 'all': 2}


def digests_in(row):
    return set(HEX.findall(json.dumps(row)))


def archived_bytes(wanted):
    got = {}
    for p in sorted(subprocess.run(['git', 'ls-files', 'experiments/results/*.tar.gz'], capture_output=True, text=True).stdout.split()):
        try:
            with tarfile.open(p) as tf:
                for m in tf.getmembers():
                    n = Path(m.name).name
                    if n in wanted and n not in got:
                        got[n] = (p, tf.extractfile(m).read())
        except (tarfile.TarError, OSError):
            pass
    for d, loc in json.loads((R / 'cnf-opus-dec21-review/replayed.json').read_text())['locations'].items():
        if d in wanted and d not in got and Path(loc).exists():
            b = gzip.decompress(Path(loc).read_bytes())
            if hashlib.sha256(b).hexdigest() == d:
                got[d] = (loc, b)
    return got


def named_files(raw):
    try:
        j = json.loads(raw)
    except (ValueError, UnicodeDecodeError):
        return []
    return [j['proof']] if isinstance(j, dict) and isinstance(j.get('proof'), str) else []


def collect():
    inv = json.loads((R / 'f21-04-original-inventory/inventory.json').read_text())['originals']
    fits = {(r['run'], r['call']): r for r in json.loads((R / 'f21-01-timing-join/run.json').read_text())['rows'] if r['fit']}
    rec = F01.receipts()
    r1902 = F01.keyed([json.loads(l) for l in (R / 'r19-02-low-load/runs.jsonl').read_text().splitlines() if l.strip()],
                      lambda r: (r['id'], r['pair'], r['arm']))
    k21 = {f"{r['name']}_{r['run']}": r for r in json.loads((R / 'k20-21-r1908-fresh/run.json').read_text())['rows']}
    calls = []
    for o in inv:
        for i, t in enumerate(o['trials']):
            key = (t['run'], t['call'])
            if t['deposit'] == 'D20' and key in fits:
                f = fits.pop(key)
                k = F01.call_key(t['run'], t['call'])
                receipt = r1902[k] if t['run'] == 'R19-02' else rec[t['run']][0][k]
                timing = dict(worker=f['worker_cpu'], checker=f['checker_cpu'], source='F21-01 join of ' + t['run'] + ' receipt')
            elif t['deposit'] == 'K20-21' and t['call'] in k21:
                receipt = k21.pop(t['call'])
                if not receipt.get('fits_10s'):
                    continue
                timing = dict(worker=receipt['cpu'], checker=receipt['checker_cpu'], source='k20-21-r1908-fresh run.json')
            else:
                continue
            assert t['status'] == 'success'
            calls.append(dict(source=o['source'], w6_id=o.get('w6_id'), label=t['label'], deposit=t['deposit'], run=t['run'],
                              call=t['call'], trial_index=i, roles={r: w['sha256'] for r, w in t['witnesses'].items()},
                              later_records={r: w.get('first_measured') for r, w in t['witnesses'].items()},
                              timing=dict(timing, total=round(timing['worker'] + timing['checker'], 3)), receipt=receipt))
    assert not fits, fits
    return calls


def classify(c, blobs):
    at_exec = digests_in(c['receipt'])
    roles = dict(c['roles'])
    tops = [r for r in roles if r.endswith('.json')]
    required = dict(roles)
    for r in tops:
        b = blobs.get(roles[r])
        for name in (named_files(b[1]) if b else []):
            sidecar = name.rsplit('.', 1)[-1]                 # '<tag>.rup' -> inventory role 'rup'
            required.setdefault(sidecar, None)              # named by the witness: required even if not inventoried
    per_role = {r: dict(sha256=d, digested_in_receipt=d is not None and d in at_exec,
                        inventoried=r in roles, later_record=c['later_records'].get(r)) for r, d in required.items()}
    top_ok = any(per_role[r]['digested_in_receipt'] for r in tops)
    if all(v['digested_in_receipt'] for v in per_role.values()):
        cat = 'all'
    elif top_ok:
        cat = 'json_only'
    else:
        cat = 'none'
    return cat, per_role


def aggregate(calls, blobs):
    by_call, by_orig, labels = Counter(), {}, {}
    for c in calls:
        cat, _ = classify(c, blobs)
        by_call[cat] += 1
        prev = by_orig.get(c['source'])
        by_orig[c['source']] = cat if prev is None or RANK[cat] > RANK[prev] else prev
        labels[c['source']] = c['label']
    return dict(calls=dict(sorted(by_call.items())), originals=dict(sorted(Counter(by_orig.values()).items())),
                distinct_inputs=len(by_orig),
                originals_by_label={cat: dict(sorted(Counter(labels[s] for s, v in by_orig.items() if v == cat).items()))
                                    for cat in sorted(set(by_orig.values()))})


def tests(calls, blobs):
    out = {}
    unsat = next(c for c in calls if c['deposit'] == 'K20-21' and 'rup' in c['roles'])
    # 1. sidecar missing from the inventory: still required (the certificate names it)
    c1 = copy.deepcopy(unsat)
    del c1['roles']['rup'], c1['later_records']['rup']
    cat, pr = classify(c1, blobs)
    out['missing_sidecar_in_inventory'] = dict(call=c1['call'], category=cat, rup_required=('rup' in pr), rup_inventoried=pr.get('rup', {}).get('inventoried'),
                                               ok=cat == 'json_only' and 'rup' in pr)
    # 2. a later digest does not count; the same digest in the receipt copy does
    c2 = copy.deepcopy(unsat)
    c2['later_records']['rup'] = 'digest witnessed at execution (injected into a later record)'
    later_cat, _ = classify(c2, blobs)
    c3 = copy.deepcopy(unsat)
    c3['receipt']['rup_sha256'] = c3['roles']['rup']
    rec_cat, _ = classify(c3, blobs)
    d20 = next(c for c in calls if c['deposit'] == 'D20')
    c4 = copy.deepcopy(d20)
    c4['later_records'] = {r: 'digest witnessed at execution (injected)' for r in c4['roles']}
    d20_later, _ = classify(c4, blobs)
    out['later_digest'] = dict(call=unsat['call'], later_record_only=later_cat, in_receipt_copy=rec_cat, d20_call=d20['call'], d20_later_record_only=d20_later,
                               ok=later_cat == 'json_only' and rec_cat == 'all' and d20_later == 'none')
    # 3. trial order
    base = aggregate(calls, blobs)
    perms = []
    for seed in range(5):
        cs = copy.deepcopy(calls)
        random.Random(seed).shuffle(cs)
        perms.append(aggregate(cs, blobs) == base)
    out['reordered_trials'] = dict(permutations=5, same_aggregate=perms, ok=all(perms))
    return out


def main():
    calls = collect()
    names = {d for c in calls for d in c['roles'].values()}
    blobs = archived_bytes(names)
    rows = []
    for c in sorted(calls, key=lambda c: (c['source'], c['trial_index'])):
        cat, pr = classify(c, blobs)
        rows.append(dict(source=c['source'], w6_id=c['w6_id'], label=c['label'], deposit=c['deposit'], run=c['run'], call=c['call'],
                         timing=c['timing'], category=cat, roles=pr,
                         receipt_digests=sorted(digests_in(c['receipt'])),
                         witness_archived={r: (blobs[d][0] if d in blobs else None) for r, d in c['roles'].items()}))
    agg = aggregate(calls, blobs)
    g10 = json.loads((R / 'g22-10-first-hashing/run.json').read_text())['summary']
    t = tests(calls, blobs)
    out = dict(summary=dict(agg, fitting_calls=len(calls),
                            g22_10_raw_field=dict(originals_with_execution_bound_trial_anywhere=g10['originals_with_execution_bound_trial_anywhere'],
                                                  meaning='originals with a fitting K20-21 trial (top-level JSON digest only), retained unchanged'),
                            corrected=dict(originals_with_every_role_digested_at_execution=agg['originals'].get('all', 0),
                                           originals_with_top_level_json_only=agg['originals'].get('json_only', 0),
                                           originals_without_witness_digest_at_execution=agg['originals'].get('none', 0)),
                            witnesses_archived=sum(all(v for v in r['witness_archived'].values()) for r in rows),
                            tests_ok=all(v['ok'] for v in t.values())),
               tests=t, rows=rows)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'ledger.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps(out['summary'], indent=1))
    print(json.dumps(t, indent=1))


if __name__ == '__main__':
    main()
