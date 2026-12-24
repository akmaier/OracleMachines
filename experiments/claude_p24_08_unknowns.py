"""P24-08: a compact statement of what remains unknown.
Inputs (read only): P24-01's log_witness.json, P24-02's fit_outcome.json and P24-03's serial_trace.json (the committed
outputs, each pinned by its sha256), N23-09's records, I22-05's index, K22-04's trials and D21-10's 41 X251 misses.
  join       per timed call, keyed by its log position (the 'at' string shared by all three rows) and checked to carry
             the same full input digest in each:
               (a) serial measurement            P24-03: the call ran serially (not in K20-22's three-thread pool);
               (b) complete witness in that log  P24-01: class 'complete witness identified in the log';
               (c) successful independent replay P24-02: the evening audit replayed this (run, call) and accepted it;
             overlaps tabulated per call and per original (an original counts only when one call has every property;
             properties of different calls are never combined);
  exclusions per nonempty pattern of missing properties: counts, one original and the exact missing field of its row;
  misses     D21-10's 41 X251 misses, kept separate: qualifying timing (in the 215), other completed evidence (an index
             ref or Dec 14 trial that is not a timeout), files only after timeouts, and unavailable (no checked file);
             for each, the same three properties where a timed call exists.
No checker, producer or solver is run.
Output: experiments/results/p24-08-unknowns/unknowns.json
Run from the repository root: python3 -m experiments.claude_p24_08_unknowns
Written by Opus (Claude Opus 5.5) for todo.md task P24-08.
"""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path

R = Path('experiments/results')
OUT = Path('experiments/results/p24-08-unknowns')
PINNED = {
    'p24-01-log-witness/log_witness.json': ('P24-01', 'bba818a68c17de54d483fd17ba61bb42eae1679b696ddb938cd78d058e46494f'),
    'p24-02-fit-outcome/fit_outcome.json': ('P24-02', 'bd3558144abd9fe53acb45c0aae558a445d731ec9f25137498db9753f98dab4a'),
    'p24-03-serial-trace/serial_trace.json': ('P24-03', '763dedca2942f162b52650d55e4b83459ef4bfd4365b4c59842e92602d7f7453'),
}
PROPS = ('a serial measurement', 'b complete witness in that log', 'c successful independent replay')


def read(p):
    b = (R / p).read_bytes()
    if p in PINNED:
        assert sha256(b).hexdigest() == PINNED[p][1], p
    return json.loads(b)


def missing_field(c, prop):
    """the exact field that is missing or fails for a call, per property"""
    if prop.startswith('a'):
        return f"{c['at'].split(' ')[0]}: the producer ran its calls in ThreadPoolExecutor(3); no serial checker_cpu for this call"
    if prop.startswith('b'):
        if c['cls'] == 'certificate identified, separate proof not identified':
            return f"{c['at']}: witness_sha256 covers cert.json only; no digest of the rup file named by the certificate"
        if c['cls'] == 'witness identified only by a later deposit':
            return f"{c['at']}: no witness digest field in the row (model or certificate digest only in a later deposit)"
        return f"{c['at']}: no witness digest field in the row and no per-call deposit"
    return f"{c['at']}: no evening-audit replay of ({c['run']}, {c['call']})"


def main():
    p1 = read('p24-01-log-witness/log_witness.json')
    p2 = read('p24-02-fit-outcome/fit_outcome.json')
    p3 = read('p24-03-serial-trace/serial_trace.json')
    recs = {e['at']: e for e in read('n23-09-timing-records/records.json')['records']}
    w1 = {c['at']: c for c in p1['calls']}
    w2 = {r['at']: r for r in p2['rows'] if r['n23_09_record']}
    w3 = {r['at']: r for r in p3['records']}
    fit = [at for at, e in recs.items() if e['fit']]
    assert len(fit) == 282 and set(fit) == set(w1) and set(fit) <= set(w2) and set(fit) <= set(w3)
    calls = []
    for at in sorted(fit):
        c1, c2, c3 = w1[at], w2[at], w3[at]
        assert c1['source'] == c3['source'] == recs[at]['source'], at
        assert (c1['run'], c1['call']) == (c3['run'], c3['call']) == (c2['independent']['run'], c2['independent']['call']), at
        a = c3['execution'] == 'serial'
        b = c1['cls'] == 'complete witness identified in the log'
        c = c2['independent']['evening_replay'].startswith('checked') and c2['outcome'] == 'explicit success'
        calls.append(dict(at=at, run=c1['run'], call=c1['call'], source=c1['source'], verdict=c1['verdict'], cls=c1['cls'],
                          props=dict(zip(PROPS, (a, b, c)))))
    def pattern(c):
        return ' + '.join(p for p in PROPS if c['props'][p]) or 'none'
    per_call = Counter(pattern(c) for c in calls)
    by_src = defaultdict(list)
    for c in calls:
        by_src[c['source']].append(c)
    originals = []
    for s, cs in sorted(by_src.items()):
        best = max(cs, key=lambda c: (sum(c['props'].values()), c['props'][PROPS[1]], c['at']))
        originals.append(dict(source=s, verdict=cs[0]['verdict'], calls=len(cs), best_call=best['at'],
                              pattern=pattern(best),
                              any_call={p: any(c['props'][p] for c in cs) for p in PROPS}))
    def vs(sel):
        return dict(total=len(sel), SAT=sum(o['verdict'] == 'SAT' for o in sel), UNSAT=sum(o['verdict'] == 'UNSAT' for o in sel))
    per_original = {pat: vs([o for o in originals if o['pattern'] == pat]) for pat in sorted({o['pattern'] for o in originals})}
    # exclusions: per nonempty pattern of missing properties, b split by its reason; one example each
    reason_b = {'certificate identified, separate proof not identified': 'b (proof digest absent)',
                'witness identified only by a later deposit': 'b (later deposit only)',
                'no witness identified': 'b (no witness identified)'}

    def miss_key(c):
        miss = [p for p in PROPS if not c['props'][p]]
        return miss, 'missing ' + ' + '.join(reason_b[c['cls']] if m.startswith('b') else m.split(' ', 1)[0] for m in miss)

    def add(table, key, unit, c, verdict):
        e = table.setdefault(key, dict(count=0, SAT=0, UNSAT=0, example=None))
        e['count'] += 1
        e[verdict] += 1
        if e['example'] is None:
            miss, _ = miss_key(c)
            e['example'] = dict(unit=unit, source=c['source'], verdict=verdict, call=c['at'],
                                missing={m: missing_field(c, m) for m in miss})
    exclusions, call_exclusions = {}, {}
    for o in originals:
        c = next(c for c in by_src[o['source']] if c['at'] == o['best_call'])
        miss, key = miss_key(c)
        if miss:
            add(exclusions, key, 'original (its best call)', c, o['verdict'])
    for c in calls:
        miss, key = miss_key(c)
        if miss:
            add(call_exclusions, key, 'call', c, c['verdict'])
    complete = [o for o in originals if o['pattern'] == ' + '.join(PROPS)]
    # the 41 X251 misses, kept separate
    i05 = {r['source']: r for r in read('i22-05-aggregate-index/index.json')['rows']}
    k04 = read('k22-04-dec14-index/index.json')['trials']
    d14 = defaultdict(list)
    for t in k04:
        d14[t['original_sha256']].append(t)
    misses = []
    for m in read('d21-10-x251-misses/run.json')['rows']:
        s = m['hash']
        refs = i05[s]['refs'] if s in i05 else []
        done = [t for t in d14.get(s, []) if t['completed']]
        if s in by_src:
            cat = 'qualifying timing (in the 215)'
        elif any(not x['timeout'] for x in refs) or done:
            cat = 'other completed evidence'
        elif refs:
            cat = 'files only after timeouts'
        else:
            cat = 'unavailable (no checked file)'
        o = next((o for o in originals if o['source'] == s), None)
        misses.append(dict(id=m['id'], source=s, truth=m['truth'], category=cat,
                           pattern=o['pattern'] if o else None,
                           index_refs=len(refs), timeout_refs=sum(x['timeout'] for x in refs), dec14_completed=len(done)))
    mcat = {k: dict(total=sum(m['category'] == k for m in misses),
                    SAT=sum(m['category'] == k and m['truth'] == 'SAT' for m in misses),
                    UNSAT=sum(m['category'] == k and m['truth'] == 'UNSAT' for m in misses),
                    example=next(f"{m['id']} {m['source'][:12]}" for m in misses if m['category'] == k))
            for k in sorted({m['category'] for m in misses})}
    mpat = dict(Counter(m['pattern'] for m in misses if m['pattern']))
    examples_missing = {
        'files only after timeouts': next((dict(id=m['id'], source=m['source'], missing='every index ref has timeout: true; '
                                                'no completed call and no timing record') for m in misses
                                           if m['category'] == 'files only after timeouts'), None),
        'unavailable (no checked file)': next((dict(id=m['id'], source=m['source'], missing='no I22-05 row and no completed '
                                                    'Dec 14 trial: no witness file, no timing record') for m in misses
                                               if m['category'] == 'unavailable (no checked file)'), None),
    }
    summary = dict(
        sources={k: dict(row=v[0], sha256=v[1][:8]) for k, v in PINNED.items()},
        calls=len(calls), originals=vs(originals),
        property_counts_per_call={p: sum(c['props'][p] for c in calls) for p in PROPS},
        property_counts_per_original={p: vs([o for o in originals if o['any_call'][p]]) for p in PROPS},
        per_call=dict(per_call), per_original_best_call=per_original,
        all_three_in_one_call=dict(calls=sum(pattern(c) == ' + '.join(PROPS) for c in calls), originals=vs(complete),
                                   sources=[o['source'] for o in complete]),
        exclusions_per_original=exclusions, exclusions_per_call=call_exclusions,
        x251_misses=dict(total=len(misses), by_category=mcat, patterns_of_qualifying=mpat,
                         examples_without_a_call=examples_missing))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'unknowns.json').write_text(json.dumps(dict(summary=summary, originals=originals, calls=calls, misses=misses),
                                                  indent=1, sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
