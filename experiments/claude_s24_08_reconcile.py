"""S24-08: the corrected table without double counting.
Inputs (read only, all pinned): S24-01 to S24-07 outputs; the Dec 24 noon review's audit (40 witness matches, 282 timed
positions, controls); R24-08's reconcile (312 originals, 670 inventory references); P24-08's 282 calls and 41 misses;
L22-04's selection; T19-15's log at ad0395385 for the AS9 timings outside the 312.
  denominators  670 inventory references, 282 timed log positions, 262 timing keys, 312 unique input digests, 215 timed
                originals -- each counted once, by SAT / UNSAT, never added across;
  invocation    a complete witness and a qualifying time are matched only on the same invocation: the timed position's
                key (source, run, call) must be unique among the 282 (S24-01's five collapsed keys are excluded and
                carry no witness) and equal the match's key;
  source join   the same counts when only the source digest is joined (the control);
  partitions    every original in exactly one identification class (R24-08 refined by S24-03 and S24-04, the witness
                class split by the noon review's completeness); every timed position in exactly one P24-08 class;
  remainder     both timeout-file originals, the 41 X251 misses by category, and every unresolved link with its row.
No producer, solver or checker is run.
Output: experiments/results/s24-08-reconcile/reconcile.json
Run from the repository root: python3 -m experiments.claude_s24_08_reconcile
Written by Opus (Claude Opus 5.5) for todo.md task S24-08.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess

R = Path('experiments/results')
OUT = Path('experiments/results/s24-08-reconcile')
PINS = {
    's24-01-t1923-positions/positions.json': '77d994974aaf492a9c2e37dbdbef9805c51e6dc67d6345eb84854ab6ebc0f511',
    's24-02-02582/cross_run.json': '5ed091a4087b5d1098436f85873a6a1865687b827fc02b2489f6620aaf570efa',
    's24-03-input-rows/input_rows.json': '02bc69f8cd19cd3e2ba3a7b0b14955b7f83ea04a69a721fca5fc55b8db555727',
    's24-04-remaining-scope/scope.json': '8fd5567e5b8e12da3c65f86dae551ae4803a012c452be510a814e478c13ffd33',
    's24-05-copy-proofs/copy_proofs.json': 'ea52568dfbe4212a49bc46fc5ecf9c7dad0f23b50d274d0c7a5a64984aa0aae6',
    's24-06-checker-interfaces/interfaces.json': 'd846db5eb18742f0086e0cf27f4ac15ed25df6144c248ddf47bb9e69146774cc',
    's24-07-in-run-labels/labels.json': 'a0ad0bd486e0b388a595e676f3d686e6a9a610a54528664302e99142d9193d45',
    'cnf-opus-dec24-noon-review/audit.json': 'a5437d40820b9f0679d147b61538e055a0fa1818903cf2b1f78fb847e13023ad',
    'r24-08-portable-reconcile/reconcile.json': 'f0ddabbe91c2642e6e8bd1946c7d1671d0e9a5c4af1102e98a3a9d3f373695a3',
    'p24-08-unknowns/unknowns.json': '7f7d7722b0721d3b24983d133e752ad1b24fb4b98881f33ae337bdf5e687417b',
    'l22-04-selection-reconcile/selection.json': '5dd74dba9accf00ee75edc732d60d22f2dae38dc68f52dbd89bd18c89e12ca50'}


def read(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return json.loads(b)


def git(*a):
    return subprocess.run(['git', *a], capture_output=True, text=True, check=True).stdout


def split(items, verdict):
    c = Counter(verdict(x) for x in items)
    return dict(total=len(items), SAT=c['SAT'], UNSAT=c['UNSAT'])


def main():
    s1, s2, s3, s4, s5, s6, s7 = (read(p) for p in list(PINS)[:7])
    noon = read('cnf-opus-dec24-noon-review/audit.json')
    r8 = read('r24-08-portable-reconcile/reconcile.json')
    p8 = read('p24-08-unknowns/unknowns.json')
    sel = {r['source']: r for r in read('l22-04-selection-reconcile/selection.json')['rows']}
    orig = r8['originals']
    v = lambda s: orig[s]['verdict']
    assert set(orig) == set(sel) and len(orig) == 312

    # denominators
    calls = p8['calls']
    keys = Counter((c['source'], c['run'], c['call']) for c in calls)
    timed_src = {c['source'] for c in calls}
    fit = {s for s, x in orig.items() if x['timing'] == 'fit'}
    assert timed_src == fit and len(calls) == len({c['at'] for c in calls}) == 282 and len(keys) == 262
    collapsed = {k for k, n in keys.items() if n > 1}
    assert {k[2] for k in collapsed} == set(noon['repeated_timing_tags'])
    assert all(p['p24_08_label'] in {k[2] for k in collapsed} for p in s1['positions'])
    denominators = dict(
        inventory_references=dict(split(r8['invocations'], lambda i: v(i['source'])), note='661 I22-05 refs + 9 Dec 14 trials'),
        timed_positions=split(calls, lambda c: c['verdict']),
        timing_keys=dict(total=len(keys), single=sum(n == 1 for n in keys.values()), collapsed=len(collapsed),
                         positions_in_collapsed=sum(keys[k] for k in collapsed)),
        unique_input_digests=split(list(orig), v),
        timed_originals=split(sorted(fit), v))
    assert denominators['inventory_references']['total'] == 670
    assert denominators['timed_originals'] == dict(total=215, SAT=123, UNSAT=92)
    assert denominators['unique_input_digests'] == dict(total=312, SAT=169, UNSAT=143)

    # same invocation
    matches = noon['matches']
    assert len(matches) == 40
    mkey = lambda m: (m['source'], m['run'], m['call'])
    single = {k for k, n in keys.items() if n == 1}
    assert not {mkey(m) for m in matches} & collapsed
    logged_timed = [m for m in matches if mkey(m) in single]
    complete_timed = [m for m in logged_timed if m['complete']]
    assert [m['timed'] for m in matches] == [mkey(m) in single for m in matches]
    per_inv = dict(
        logged=dict(calls=len(matches), originals=split(sorted({m['source'] for m in matches}), v)),
        complete=dict(calls=sum(m['complete'] for m in matches),
                      originals=split(sorted({m['source'] for m in matches if m['complete']}), v)),
        logged_and_timed=dict(calls=len(logged_timed), originals=split(sorted({m['source'] for m in logged_timed}), v)),
        complete_and_timed=dict(calls=len(complete_timed), originals=split(sorted({m['source'] for m in complete_timed}), v),
                                positions=sorted(c['at'] for c in calls if (c['source'], c['run'], c['call']) in {mkey(m) for m in complete_timed})))
    assert per_inv['complete_and_timed']['calls'] == 6 and per_inv['complete_and_timed']['originals'] == dict(total=2, SAT=2, UNSAT=0)
    assert per_inv['logged_and_timed']['calls'] == 12

    # source-only control
    on_src = dict(
        logged_and_timed=split(sorted({m['source'] for m in matches} & timed_src), v),
        complete_and_timed=split(sorted({m['source'] for m in matches if m['complete']} & timed_src), v))
    extra_complete = sorted({m['source'] for m in matches if m['complete']} & timed_src - {m['source'] for m in complete_timed})
    extra_logged = sorted({m['source'] for m in matches} & timed_src - {m['source'] for m in logged_timed})
    assert extra_complete == extra_logged == [s2['source']]
    assert on_src['complete_and_timed']['total'] == noon['with_complete_and_time_any_call'] == 3
    assert on_src['logged_and_timed']['total'] == noon['with_both_any_call'] == 5

    # identification partition
    wit_complete = {m['source'] for m in matches if m['complete']}
    s3o, s4o = s3['originals'], s4['originals']
    cls = {}
    for s, x in orig.items():
        i = x['identified']
        cls[s] = (f"witness digest, {'every' if s in wit_complete else 'not every'} witness file identified" if i == 'witness digest'
                  else f"input digest: {s3o[s]['best']}" if i == 'input digest' else f"neither: {s4o[s]['best']}")
    ident = {k: split(sorted(s for s in cls if cls[s] == k), v) for k in sorted(set(cls.values()))}
    assert sum(x['total'] for x in ident.values()) == 312
    assert sum(x['SAT'] for x in ident.values()) == 169 and sum(x['UNSAT'] for x in ident.values()) == 143
    timed_ident = {k: split(sorted(s for s in fit if cls[s] == k), v) for k in sorted(set(cls.values()))}
    assert sum(x['total'] for x in timed_ident.values()) == 215

    # timed positions by P24-08 class
    pos_cls = {k: split([c for c in calls if c['cls'] == k], lambda c: c['verdict']) for k in sorted({c['cls'] for c in calls})}
    assert sum(x['total'] for x in pos_cls.values()) == 282

    # remainder
    timeout_only = sorted(noon['timeout_only'])
    assert timeout_only == sorted(s for s, x in orig.items() if not x['replayable_on_completed'])
    to_rows = [r for r in s4['invocations'] if r['source'] in timeout_only]
    misses = p8['misses']
    by_cat = {}
    for m in misses:
        c = by_cat.setdefault(m['category'], dict(total=0, SAT=0, UNSAT=0, in_312=0, timed=0))
        c['total'] += 1
        c[m['truth']] += 1
        c['in_312'] += m['source'] in orig
        c['timed'] += m['source'] in fit
    assert sum(c['total'] for c in by_cat.values()) == 41 and sum(c['in_312'] for c in by_cat.values()) == 19
    miss_ident = Counter(cls[m['source']] for m in misses if m['source'] in orig)
    t1915 = json.loads(git('show', f'ad0395385:{R}/t19-15-23/run.json'))['T19-15']
    as9 = dict(calls=len(t1915), certified=sum(r['result'] == 'certified' for r in t1915),
               inputs_certified=len({(r['n'], r['k'], r['kind'], r['truth']) for r in t1915 if r['result'] == 'certified'}))
    assert as9['certified'] == 60 and as9['inputs_certified'] == 10

    unresolved = [
        dict(link='timed T19-23 positions with no identified witness and no retained file', n=len(s1['positions']), unit='positions',
             row='S24-01', note='identity fixed by position, row run and producer tag; the label join would attach other runs\' models'),
        dict(link='timed K20-20 rows with no identified witness (tag shared with other runs)', n=pos_cls['no witness identified']['total'] - len(s1['positions']),
             unit='positions', row='O23-04, P24-08'),
        dict(link='timed positions whose witness is identified only by a later deposit', n=pos_cls['witness identified only by a later deposit']['total'],
             unit='positions', row='P24-08; S24-02 shows two of them (02582, S19-02) carry a different certificate from the complete Dec 14 one'),
        dict(link='timed K20-21 certificates without a digest of the separate proof', n=pos_cls['certificate identified, separate proof not identified']['total'],
             unit='positions', row='P24-01, Q24-06'),
        dict(link='witness-digest originals with a witness file not identified', n=ident.get('witness digest, not every witness file identified', {}).get('total', 0),
             unit='originals', row='noon review'),
        dict(link='input digest only in the file header, not the producing row', n=ident.get('input digest: elsewhere in the producing record: file header', {}).get('total', 0),
             unit='originals', row='S24-03 (R19-01)'),
        dict(link='input named by a pre-run W6 id, file opened by name without hashing', n=ident.get('neither: table only', {}).get('total', 0),
             unit='originals', row='S24-04 (Y20-18, K20-22)'),
        dict(link='input known only by a short generated label', n=ident.get('neither: short label', {}).get('total', 0),
             unit='originals', row='S24-04 (K20-13 controls)'),
        dict(link='cross-run wrappers with no proof digest (proof itself bound)', n=len(s5['references']), unit='references', row='S24-05'),
        dict(link='X251 misses without a checked file', n=by_cat['unavailable (no checked file)']['total'], unit='inputs (outside the 312)',
             row='P24-08; S24-07 control 02186'),
        dict(link='AS9 successful timings without a replayable original', n=as9['certified'], unit=f"calls on {as9['inputs_certified']} inputs (outside the 312)",
             row='Q24-01, R24-01, R24-07'),
        dict(link='timed-out calls among the 219 neither originals', n=len(s4['missing']), unit='calls', row='S24-04'),
    ]
    out = dict(
        denominators=denominators,
        same_invocation=per_inv, join_on_source=dict(on_src, extra_original=s2['source'], why='S24-02: complete witness on '
                                                     'the Dec 14 trials (A), qualifying time on S19-02 (B, later inventory)'),
        identification_per_original=ident, identification_of_timed_originals=timed_ident,
        timed_positions_by_class=pos_cls,
        timeout_files=dict(originals=timeout_only, verdicts=[v(s) for s in timeout_only],
                           calls=[dict(run=r['run'], call=r['call'], cls=r['cls'], result=r['result']) for r in to_rows]),
        x251_misses=dict(by_category=by_cat, inside_312_by_identification=dict(miss_ident)),
        as9_outside=as9, unresolved=unresolved,
        corrections=dict(
            l22_04_labels='02780 and abd18d3ca409479a: first independent replay Dec 21 17:18 (E21-02), before the in-run label (S24-07)',
            controls='noon archived controls 2 accepted + 5 unavailable = 7 (S24-06)',
            r24_05_scope='28 references on 22 inputs outside the eight logs (R24-08)'),
        checks=dict(s24_06_all_damaged_refused=all(x['cls'] != 'accept' for c in s6['checkers'].values()
                                                   for n, x in c['cases'].items() if n != 'success'),
                    s24_07_first_replay=[x['earliest']['replay'][1] for x in s7['labels'].values()]))
    assert out['checks']['s24_06_all_damaged_refused']
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'reconcile.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps({k: out[k] for k in ('denominators', 'same_invocation', 'join_on_source', 'identification_per_original',
                                          'identification_of_timed_originals', 'timed_positions_by_class', 'x251_misses')}, indent=1))
    for u in unresolved:
        print(u['n'], u['unit'], '|', u['link'])


if __name__ == '__main__':
    main()
