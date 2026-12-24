"""T24-08: provenance per timing position -- what the timed call itself records against the best evidence on its input.
Inputs (read only, pinned): T24-02's table (282 positions), T24-04's scope (199 K20-22 calls), T24-06's twelve, T24-07's
per-call file records; R24-08, S24-03, S24-04 and the noon review for the per-original class S24-08 used; P24-08 for the
serial / replay properties and the 41 X251 misses; S24-08 for the timeout files and the AS9 limits; the producing logs
and producers at their log commits (snippets asserted).
Per position, from the call's own record only:
  input     'digest in own row' (D17-01, R19-02: the row's sha256 equals the source); 'pre-call table and check'
            (D17-02 / S19-02 / K20-20 against AG1's ledger, K20-21 against R19-08's manifest, asserted by the driver
            before the call); 'worker digest in its witness, measured later' (K20-22: cnf_sha256 written by the worker,
            the file first hashed by E21-01); 'intended path only' (T19-23: no hash, no retained file);
  witness   'digest written at execution' (K20-21; complete for a model, certificate without its proof for UNSAT);
            'per-call file hashed after the call' (T24-07); 'none' (the 30 positions without a match);
  timing    'serial' or 'pooled' (P24-08's serial property: K20-22 ran ThreadPoolExecutor(3));
  replay    P24-08's successful independent replay of that call's witness.
Best anywhere on the input: S24-08's class of the original (one class per original).
Cross-tables by verdict, timing accounting, call-level input and witness, and against the original's class; changed
claims and unresolved links each with one concrete position. Retained: the 30 unmatched positions, the 41 X251 misses,
the two timeout-only files and the AS9 limits.
No producer, solver or checker is run.
Output: experiments/results/t24-08-position-provenance/provenance.json
Run from the repository root: python3 -m experiments.claude_t24_08_position_provenance
Written by Opus (Claude Opus 5.5) for todo.md task T24-08.
"""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

R = Path('experiments/results')
OUT = R / 't24-08-position-provenance'
PINS = {
    't24-02-positions-table/positions.json': '110867f3cc8350914b0c4c37b3d0f21c4e31a81c7266bf17bab32c37beaf3c41',
    't24-04-w6-scope/scope.json': 'f9fa81ea193814abe0e3a3124ad3a733e9876e32284189713cdcd226d7802131',
    't24-06-twelve-refs/twelve.json': '5a5ac4976b8d468ba29f0a0ac04e5a54afd70d68cd9160398ee717baa7d1f0ee',
    't24-07-digest-limits/limits.json': 'dc7409d3856f7302a79c1c88e9658862791b7aa233e2c023e332da01d49acb65',
    'p24-08-unknowns/unknowns.json': '7f7d7722b0721d3b24983d133e752ad1b24fb4b98881f33ae337bdf5e687417b',
    's24-08-reconcile/reconcile.json':
        'bec3c29821797b7fd8614a59c469f0cc5a1f3addc8386ef3db1ed0ef701a8315', 'r24-08-portable-reconcile/reconcile.json':
        'f0ddabbe91c2642e6e8bd1946c7d1671d0e9a5c4af1102e98a3a9d3f373695a3',
    's24-03-input-rows/input_rows.json':
        '02bc69f8cd19cd3e2ba3a7b0b14955b7f83ea04a69a721fca5fc55b8db555727', 's24-04-remaining-scope/scope.json':
        '8fd5567e5b8e12da3c65f86dae551ae4803a012c452be510a814e478c13ffd33',
    'cnf-opus-dec24-noon-review/audit.json':
        'a5437d40820b9f0679d147b61538e055a0fa1818903cf2b1f78fb847e13023ad'}
# batch -> (producer, snippets at the log's commit, call-level input class)
PRODUCERS = {
    'D17-01': ('experiments/claude_d17_01_ag1_repeats.py',
               ["assert full == cand[0].name[:64] and full.startswith(led['sha256'][:16]), sid", 'sha256=full'],
               'digest in own row'),
    'R19-02': ('experiments/claude_r19_02_low_load.py', ['archive with sha256 checks'], 'digest in own row'),
    'D17-02': ('experiments/claude_d17_02_budget.py', ["assert hashlib.sha256(src.read_bytes()).hexdigest() == r['sha256']"],
               'pre-call table and check'),
    'S19-02': ('experiments/claude_d17_02_budget.py', ["assert hashlib.sha256(src.read_bytes()).hexdigest() == r['sha256']"],
               'pre-call table and check'),
    'K20-20': ('experiments/claude_k20_20_exit_records.py', ["assert hashlib.sha256(src.read_bytes()).hexdigest() == r['sha256']"],
               'pre-call table and check'),
    'K20-21': ('experiments/claude_k20_21_r1908_fresh.py',
               ["assert hashlib.sha256(src.read_bytes()).hexdigest() == m['sha256'], m['name']", "r['witness_sha256'] = h"],
               'pre-call table and check'),
    'K20-22': ('experiments/claude_k20_22_replay_cpu.py', ["r = call('experiments.claude_x257_cdcl_first', S / 'w6' / 'src' / f'{i}.cnf', certs, i)",
                                                          'with ThreadPoolExecutor(3) as ex:'],
               'worker digest in its witness, measured later'),
    'T19-23': ('experiments/claude_t19_15_23.py', ["call(scratch / 'w6' / 'src' / f'{i}.cnf', 'v7k25', certs, f'{i}_{j}')"],
               'intended path only'),
}
ORDER = ['digest in own row', 'pre-call table and check', 'worker digest in its witness, measured later', 'intended path only']
HEX = re.compile(r'\b[0-9a-f]{64}\b')


def git(*a):
    return subprocess.run(['git', *a], capture_output=True, text=True, check=True).stdout


def read(p):
    b = (R / p).read_bytes()
    if PINS.get(p):
        assert sha256(b).hexdigest() == PINS[p], p
    return json.loads(b)


def resolve(log, pos, cache={}):
    if log not in cache:
        t = (R / log).read_text()
        cache[log] = [json.loads(l) for l in t.splitlines()] if log.endswith('.jsonl') else json.loads(t)
    m = re.fullmatch(r'line (\d+) \$', pos)
    if m:
        return cache[log][int(m.group(1)) - 1]
    node = cache[log]
    for k, i in re.findall(r'\.([A-Za-z_0-9-]+)|\[(\d+)\]', pos[1:]):
        node = node[k] if k else node[int(i)]
    return node


def split(rows, key):
    out = defaultdict(Counter)
    for r in rows:
        out[key(r)][r['verdict']] += 1
    return {k: dict(total=sum(v.values()), SAT=v['SAT'], UNSAT=v['UNSAT']) for k, v in sorted(out.items())}


def main():
    table = read('t24-02-positions-table/positions.json')['table']
    t04 = {r['position']: r for r in read('t24-04-w6-scope/scope.json')['calls']}
    t06 = read('t24-06-twelve-refs/twelve.json')['references']
    t07 = read('t24-07-digest-limits/limits.json')['own_records']
    p8 = read('p24-08-unknowns/unknowns.json')
    props = {c['at']: c['props'] for c in p8['calls']}
    s8 = read('s24-08-reconcile/reconcile.json')

    # S24-08's per-original class, rebuilt from the same inputs
    orig = read('r24-08-portable-reconcile/reconcile.json')['originals']
    s3o = read('s24-03-input-rows/input_rows.json')['originals']
    s4o = read('s24-04-remaining-scope/scope.json')['originals']
    noon = read('cnf-opus-dec24-noon-review/audit.json')
    complete = {m['source'] for m in noon['matches'] if m['complete']}
    best = {}
    for s, x in orig.items():
        i = x['identified']
        best[s] = (f"witness digest, {'every' if s in complete else 'not every'} witness file identified" if i == 'witness digest'
                   else f"input digest: {s3o[s]['best']}" if i == 'input digest' else f"neither: {s4o[s]['best']}")
    assert Counter(best[s] for s in {r['source'] for r in table}).total() == 215

    code_ok = {}
    for b, (path, snippets, _) in PRODUCERS.items():
        log = next(r['log'] for r in table if r['batch'] == b)
        c = git('log', '--format=%h', '--', str(R / log)).split()[-1]
        code_ok[b] = all(s in git('show', f'{c}:{path}') for s in snippets)
    assert all(code_ok.values()), code_ok

    rows = []
    for t in table:
        raw = resolve(t['log'], t['position'].split(' ', 1)[1])
        b = t['batch']
        cin = PRODUCERS[b][2]
        hexes = set(HEX.findall(json.dumps(raw)))
        where = None
        if cin == 'digest in own row':
            assert raw['sha256'] == t['source']
            where = '$.sha256 (written by the driver)'
        elif b == 'K20-20':
            assert raw['exit']['last_event']['sha256'] == t['source'] and hexes == {t['source']}
            cin, where = 'digest in own row', "$.exit.last_event.sha256 (the worker's final event, kept by the driver)"
        else:
            assert t['source'] not in hexes, t['position']
        if b == 'K20-22':
            w = t04[t['position']]
            assert w['worker_digest_is_w6'] and not w['parent_digests']
        if t['roles'] is None:
            wit = 'none'
        elif b == 'K20-21':
            wit = ('digest written at execution: complete' if 'rup' not in t['roles']
                   else 'digest written at execution: certificate without its proof')
            assert raw['witness_sha256'] == (t['roles'].get('model.json') or t['roles']['cert.json'])
        else:
            assert t07[t['position']]['kind'] == 'per-call file hashed after the call'
            wit = 'per-call file hashed after the call'
        p = props[t['position']]
        rows.append(dict(position=t['position'], batch=b, verdict=t['verdict'], source=t['source'],
                         producer_tag=t['producer_tag'], input=cin, input_field=where, witness=wit,
                         timing='serial' if p['a serial measurement'] else 'pooled',
                         replay=p['c successful independent replay'], original_class=best[t['source']]))
    assert len(rows) == 282
    twelve_timed = {f"{r['row']['log']} {r['row']['position']}" for r in t06 if r['timing']['timed_position']}
    assert all(next(x for x in rows if x['position'] == p)['input'] == 'pre-call table and check' for p in twelve_timed)

    def ex(pred):
        r = next(r for r in rows if pred(r))
        return r['position']

    cross = dict(
        by_input=split(rows, lambda r: r['input']),
        by_witness=split(rows, lambda r: r['witness']),
        by_timing=split(rows, lambda r: r['timing']),
        timing_x_input=split(rows, lambda r: f"{r['timing']} | {r['input']}"),
        input_x_witness=split(rows, lambda r: f"{r['input']} | {r['witness']}"),
        call_x_original=split(rows, lambda r: f"{r['input']} | {r['original_class']}"),
        replay=split(rows, lambda r: 'replayed' if r['replay'] else 'not replayed'))
    by_input_originals = {k: len({r['source'] for r in rows if r['input'] == k}) for k in ORDER}
    best_originals = {}
    for s in {r['source'] for r in rows}:
        ins = [r['input'] for r in rows if r['source'] == s]
        best_originals[s] = min(ins, key=ORDER.index)
    best_call_per_original = split([dict(verdict=next(r['verdict'] for r in rows if r['source'] == s), k=v)
                                    for s, v in best_originals.items()], lambda r: r['k'])

    # per-original classes when the K20-20 rows' worker digest is admitted as an input digest in the producing row
    RANK = ['witness digest, every witness file identified', 'witness digest, not every witness file identified',
            'input digest: producing row']
    upgraded = sorted({r['source'] for r in rows if r['batch'] == 'K20-20' and best[r['source']] not in RANK})
    new_best = dict(best, **{s: 'input digest: producing row' for s in upgraded})
    v = {s: x['verdict'] for s, x in orig.items()}
    timed_src = {r['source'] for r in rows}
    part = lambda cls, keys: {k: dict(total=sum(cls[s] == k for s in keys), SAT=sum(cls[s] == k and v[s] == 'SAT' for s in keys),
                                       UNSAT=sum(cls[s] == k and v[s] == 'UNSAT' for s in keys)) for k in sorted(set(cls.values()))}
    partition = dict(upgraded=[dict(source=s, from_=best[s], to='input digest: producing row',
                                    by=[r['position'] for r in rows if r['source'] == s and r['batch'] == 'K20-20']) for s in upgraded],
                     all_312=dict(before=part(best, list(orig)), after=part(new_best, list(orig))),
                     timed_215=dict(before=part(best, timed_src), after=part(new_best, timed_src)))
    assert partition['all_312']['before'] == {k: x for k, x in s8['identification_per_original'].items()}
    assert partition['timed_215']['before'] == {k: x for k, x in s8['identification_of_timed_originals'].items()}

    changed = [
        dict(claim="S24-08: 199 timed originals have their input only through a W6 id whose file was 'opened by name, not hashed'",
             now='at call level every one of the 199 K20-22 positions has the worker\'s own digest of the bytes it solved in '
                 'its per-call witness, equal to W6 (first measured Dec 21 by E21-01); only the driver did not hash',
             n=cross['by_input']['worker digest in its witness, measured later']['total'],
             example=ex(lambda r: r['producer_tag'] == '02156' and r['batch'] == 'K20-22'), row='T24-04'),
        dict(claim="P24-08 and S24-08 class the 5 timed K20-20 rows only by their witness ('no witness identified')",
             now="each K20-20 row keeps the worker's final event, which reports sha256 equal to the source; "
                 'the driver also asserted it against AG1 before the call (the witness is still unidentified)',
             n=5, example=ex(lambda r: r['batch'] == 'K20-20'), row='T24-08'),
        dict(claim="S24-08's per-original classes: 66 'input digest in the producing row', 14 'table + check'",
             now=f"{len(upgraded)} originals move from 'table + check' to 'input digest in the producing row' through the "
                 'worker digest in their K20-20 rows', n=len(upgraded),
             example=ex(lambda r: r['batch'] == 'K20-20' and r['source'] in upgraded), row='T24-08'),
        dict(claim='S24-08 and the noon review: 262 timing keys', now='282 positions, each keyed by (batch, producer tag)',
             n=282, example=ex(lambda r: r['batch'] == 'T19-23'), row='T24-01, T24-02'),
        dict(claim="per-original class 'input digest in the producing row' read as describing each timed call",
             now='the D17-02 and S19-02 positions record a pre-call table check rather than a row digest; 4 of them are on '
                 'originals labelled by other calls\' rows',
             n=sum(1 for r in rows if r['input'] == 'pre-call table and check' and r['batch'] != 'K20-21'),
             example=ex(lambda r: r['batch'] == 'S19-02' and r['producer_tag'] == '02903__v7k25'), row='T24-06'),
    ]
    unresolved = [
        dict(link='no witness identified for the call (no retained file, no own-batch reference)', n=30,
             example=ex(lambda r: r['witness'] == 'none' and r['batch'] == 'T19-23'),
             also=ex(lambda r: r['witness'] == 'none' and r['batch'] == 'K20-20'), row='S24-01, T24-03'),
        dict(link='input fixed only by the intended path (no hash at launch, witness not retained)',
             n=cross['by_input']['intended path only']['total'], example=ex(lambda r: r['input'] == 'intended path only'),
             row='S24-01, T24-01'),
        dict(link='witness digest first measured after the call', n=cross['by_witness']['per-call file hashed after the call']['total'],
             example=ex(lambda r: r['producer_tag'] == '02780'), row='T24-04, T24-07'),
        dict(link='certificate digest written at execution, separate proof not digested', n=6,
             example=ex(lambda r: r['witness'] == 'digest written at execution: certificate without its proof'), row='P24-01'),
        dict(link='pooled timing: three calls at a time, checker CPU not serial', n=cross['by_timing']['pooled']['total'],
             example=ex(lambda r: r['timing'] == 'pooled'), row='P24-08'),
        dict(link="K20-20's work directory is an unnamed argument; the last writer of the D20-01 files under its tags is not fully pinned",
             n=5, example=ex(lambda r: r['batch'] == 'K20-20'), row='T24-03'),
    ]
    misses = p8['misses']
    miss_src = {m['source'] for m in misses}
    retained = dict(
        unmatched=dict(n=30, by_batch=dict(Counter(r['batch'] for r in rows if r['witness'] == 'none'))),
        x251_misses=dict(n=len(misses), by_category=dict(Counter(m['category'] for m in misses)),
                         timed_positions=sum(r['source'] in miss_src for r in rows),
                         timed_positions_by_input=dict(Counter(r['input'] for r in rows if r['source'] in miss_src))),
        timeout_only=dict(files=[c['call'] for c in s8['timeout_files']['calls']],
                          among_positions=sum(r['source'] in set(read('cnf-opus-dec24-noon-review/audit.json')['timeout_only']) for r in rows)),
        as9=dict(s8['as9_outside'], among_positions=0, note='T19-15 AS9 rows are not among the eight timing logs'))
    assert retained['timeout_only']['among_positions'] == 0 and len(misses) == 41
    assert not any(r['position'].startswith('t19-15-23/run.json $.T19-15') for r in rows)

    summary = dict(positions=len(rows), verdicts=dict(Counter(r['verdict'] for r in rows)),
                   by_input={k: cross['by_input'][k] for k in ORDER}, originals_by_input=by_input_originals,
                   best_call_level_input_per_original=best_call_per_original,
                   by_witness=cross['by_witness'], by_timing=cross['by_timing'], timing_x_input=cross['timing_x_input'],
                   replay=cross['replay'], changed=[f"{c['row']}: {c['now']} (n={c['n']}; e.g. {c['example']})" for c in changed],
                   unresolved=[f"{u['link']}: {u['n']} (e.g. {u['example']})" for u in unresolved], retained=retained)
    OUT.mkdir(parents=True, exist_ok=True)
    summary['original_classes'] = dict(upgraded=len(upgraded), all_312=partition['all_312'], timed_215=partition['timed_215'])
    (OUT / 'provenance.json').write_text(json.dumps(dict(summary=summary, cross=cross, partition=partition, changed=changed, unresolved=unresolved,
                                                         positions=rows), indent=1, sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
