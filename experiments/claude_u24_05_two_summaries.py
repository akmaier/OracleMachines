"""U24-05: the exact difference between the two timing summaries of the evening review (Dec 24).
  qualifying  input evidence from the qualifying calls alone (T24-08: strongest call-level input evidence per original):
              6 digest in own row, 10 pre-call table and check, 199 worker digest in its witness (measured later);
  all records the strongest recorded evidence from any call, witness identity first (S24-08's classes with U24-01's
              four moves): 5 witness-identified (3 every file, 2 not every file), 7 producing row, 4 table + check,
              199 table only.
Inputs (read only, pinned): T24-08's positions; R24-08's reconcile; the noon review's matches (witness digests by call,
with 'complete' and 'timed'); S24-03 / S24-04; U24-01 (moves and the K20-20 rows); W6 for ids; S24-08 and T24-08
summaries (compared only).
  per input   for each of the 215 timed originals: the qualifying class, the all-records class, its verdict, serial or
              pooled, and the calls that supply the all-records class (qualifying or not);
  differences every input whose class differs, grouped by the reason: witness precedence, an over-budget call,
              a different scheme for the same calls;
  readings    serial (83 positions, 16 originals) and pooled (199 positions, 199 originals) kept in separate tables.
No producer, solver or checker is run.
Output: experiments/results/u24-05-two-summaries/summaries.json
Run from the repository root: python3 -m experiments.claude_u24_05_two_summaries
Written by Opus (Claude Opus 5.5) for todo.md task U24-05.
"""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path

R = Path('experiments/results')
OUT = R / 'u24-05-two-summaries'
PINS = {'t24-08-position-provenance/provenance.json': '41eafbeb878afefe95e37b57a472da1bc2c42a7e2c70eee2072dbaaf19ee6477',
        'r24-08-portable-reconcile/reconcile.json': 'f0ddabbe91c2642e6e8bd1946c7d1671d0e9a5c4af1102e98a3a9d3f373695a3',
        'cnf-opus-dec24-noon-review/audit.json': 'a5437d40820b9f0679d147b61538e055a0fa1818903cf2b1f78fb847e13023ad',
        's24-03-input-rows/input_rows.json': '02bc69f8cd19cd3e2ba3a7b0b14955b7f83ea04a69a721fca5fc55b8db555727',
        's24-04-remaining-scope/scope.json': '8fd5567e5b8e12da3c65f86dae551ae4803a012c452be510a814e478c13ffd33',
        'u24-01-02830-check/check.json': '004fb8a301548f74cc03ad7edb18b57d7782b473de4e46de3da35b73d4bcd95d',
        'x251-php-table/w6/run.jsonl': '095f20990b226f8a8c320d096ee18bb085c2bfc25af7991616ee89af6524b87c',
        's24-08-reconcile/reconcile.json': 'bec3c29821797b7fd8614a59c469f0cc5a1f3addc8386ef3db1ed0ef701a8315'}
Q_RANK = ['digest in own row', 'pre-call table and check', 'worker digest in its witness, measured later', 'intended path only']


def raw(p):
    b = (R / p).read_bytes()
    if PINS.get(p):
        assert sha256(b).hexdigest() == PINS[p], p
    return b


def js(p):
    return json.loads(raw(p))


def split(hs, verdict):
    v = Counter(verdict[h] for h in hs)
    return dict(total=len(hs), SAT=v['SAT'], UNSAT=v['UNSAT'])


def main():
    pos = js('t24-08-position-provenance/provenance.json')['positions']
    assert len(pos) == 282
    rec = js('r24-08-portable-reconcile/reconcile.json')
    orig, inv = rec['originals'], rec['invocations']
    verdict = {h: o['verdict'] for h, o in orig.items()}
    w6 = {r['bytes_sha256']: r['id'] for r in map(json.loads, raw('x251-php-table/w6/run.jsonl').splitlines())}
    name = lambda h: w6.get(h, h[:16])

    by = defaultdict(list)
    for p in pos:
        by[p['source']].append(p)
    assert len(by) == 215
    timing = {h: {p['timing'] for p in ps} for h, ps in by.items()}
    assert all(len(t) == 1 for t in timing.values())
    timing = {h: t.pop() for h, t in timing.items()}
    qual = {h: min((p['input'] for p in ps), key=Q_RANK.index) for h, ps in by.items()}

    # all records: S24-08's classes with U24-01's moves
    matches = js('cnf-opus-dec24-noon-review/audit.json')['matches']
    complete = {m['source'] for m in matches if m['complete']}
    best = {}
    for p in ('s24-04-remaining-scope/scope.json', 's24-03-input-rows/input_rows.json'):
        for h, r in js(p)['originals'].items():
            best[h] = r['best']
    u01 = js('u24-01-02830-check/check.json')
    moved = {v: k for k, v in u01['moved_to_producing_row'].items()}

    def allrec(h):
        if orig[h]['identified'] == 'witness digest':
            return f"witness digest, {'every' if h in complete else 'not every'} witness file identified"
        return 'input digest: producing row' if h in moved else (
            'input digest: ' + best[h] if orig[h]['identified'] == 'input digest' else 'neither: ' + best[h])
    allc = {h: allrec(h) for h in by}

    # which calls supply the all-records class, and do they qualify
    k20 = {r['line']: r for r in u01['rows']}

    def supplier(h):
        a = allc[h]
        if a.startswith('witness digest'):
            ms = [m for m in matches if m['source'] == h]
            return sorted({f"{m['run']} {m['call']} ({'qualifying' if m['timed'] else 'not qualifying'}"
                           f"{', complete' if m['complete'] else ''})" for m in ms})
        if a == 'input digest: producing row':
            out = sorted({f"{p['batch']} {p['producer_tag']} (qualifying)" for p in by[h] if p['input'] == 'digest in own row'})
            for ln, r in k20.items():
                if r['digest'] == h and not r['fits_10s']:
                    out.append(f"K20-20 line {ln} {r['arm']} (not qualifying, {r['total_cpu']} s)")
            return out
        if a == 'neither: table + check':
            return sorted({f"{p['batch']} {p['producer_tag']} (qualifying)" for p in by[h] if p['input'] == 'pre-call table and check'})
        if a == 'neither: table only':
            return ['K20-22 driver: W6 id, file opened by name (pooled qualifying call)']
        raise ValueError(a)

    rows = []
    for h in sorted(by, key=lambda x: (timing[x], name(x))):
        q, a = qual[h], allc[h]
        if a.startswith('witness digest'):
            why = ('witness identified by the same qualifying calls (K20-21 digests written at execution)'
                   if any(m['timed'] for m in matches if m['source'] == h) else
                   'witness identified only by calls that do not qualify (Dec 14 review)')
        elif a == 'input digest: producing row' and q != 'digest in own row':
            why = 'input digest only in calls over 10 s (K20-20 final events)'
        elif q == 'worker digest in its witness, measured later' and a == 'neither: table only':
            why = 'same calls, different scheme: the qualifying count credits the worker digest inside the later-measured witness; the all-records count reads the driver row only'
        else:
            why = None
        rows.append(dict(source=h, id=name(h), verdict=verdict[h], timing=timing[h], qualifying=q, all_records=a,
                         differs=why is not None, reason=why, all_records_from=supplier(h)))
    # the two summaries
    qsum = {k: split([r['source'] for r in rows if r['qualifying'] == k], verdict) for k in Q_RANK}
    asum = {k: split([r['source'] for r in rows if r['all_records'] == k], verdict) for k in sorted(set(allc.values()))}
    assert {k: v['total'] for k, v in qsum.items()} == {Q_RANK[0]: 6, Q_RANK[1]: 10, Q_RANK[2]: 199, Q_RANK[3]: 0}
    assert {k: v['total'] for k, v in asum.items()} == {
        'witness digest, every witness file identified': 3, 'witness digest, not every witness file identified': 2,
        'input digest: producing row': 7, 'neither: table + check': 4, 'neither: table only': 199}
    s8 = js('s24-08-reconcile/reconcile.json')['identification_of_timed_originals']
    for k in ('witness digest, every witness file identified', 'witness digest, not every witness file identified',
              'neither: table only'):
        assert s8[k] == asum[k], k
    assert s8['input digest: producing row']['total'] + 4 == asum['input digest: producing row']['total']
    assert s8['neither: table + check']['total'] - 4 == asum['neither: table + check']['total']

    cross = defaultdict(Counter)
    for r in rows:
        cross[r['timing']][(r['qualifying'], r['all_records'], r['verdict'])] += 1
    readings = {t: [dict(qualifying=a, all_records=b, verdict=v, n=n) for (a, b, v), n in sorted(c.items())]
                for t, c in sorted(cross.items())}
    assert sum(r['n'] for r in readings['pooled']) == 199 and sum(r['n'] for r in readings['serial']) == 16
    assert all(r['qualifying'] == Q_RANK[2] and r['all_records'] == 'neither: table only' for r in readings['pooled'])
    assert not any(r['qualifying'] == Q_RANK[2] for r in readings['serial'])

    diff = [r for r in rows if r['differs']]
    reasons = Counter(r['reason'] for r in diff)
    serial_diff = [dict(id=r['id'], verdict=r['verdict'], qualifying=r['qualifying'], all_records=r['all_records'],
                        reason=r['reason'], from_=r['all_records_from']) for r in diff if r['timing'] == 'serial']
    assert [d['id'][:12] for d in serial_diff] == ['02582', '02830', '4779d39ea2f2', '992c071e4b8f', 'a2e7b37318ba',
                                                 'abd18d3ca409']
    same = [dict(id=r['id'], verdict=r['verdict'], qualifying=r['qualifying'], all_records=r['all_records'])
            for r in rows if not r['differs']]
    assert len(same) == 10 and len(diff) == 205

    out = dict(summaries=dict(qualifying=qsum, all_records=asum), readings=readings,
               differences=dict(total=len(diff), by_reason=dict(reasons), serial=serial_diff,
                                pooled=dict(n=sum(r['timing'] == 'pooled' for r in diff),
                                            ids=sorted(r['id'] for r in diff if r['timing'] == 'pooled'))),
               same_class=same, per_input=rows)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'summaries.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps({k: out[k] for k in ('summaries', 'readings')} | dict(
        differences={k: v for k, v in out['differences'].items() if k != 'pooled'}, same_class=same), indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
