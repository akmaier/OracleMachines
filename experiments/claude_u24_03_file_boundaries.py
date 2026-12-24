"""U24-03: evidence lost at file boundaries, for the 312 originals.
Inputs (read only, pinned): R24-08's reconcile (the 312 and their 670 invocations, each naming its run); R24-05's run ->
record map (imported unchanged); S24-03's candidates() (imported unchanged) for the runs whose rows it locates;
S24-03 / S24-04 (per-original class) and U24-01 (the four originals moved by K20-20 events) for the revised inventory;
S24-03's per-invocation output (compared only). Every record file is read at HEAD and its first commit's blob compared.
  referenced  for each original, the record files its own invocations name; every 64-hex string at any depth in each
              file; each occurrence of the original's digest attributed to
                the call itself       inside the call's own entry (D17-01 / R19-02 rows, d17p11 rows; K20-20's exit
                                      event, below);
                enclosing input row   the row that holds the call's entry together with its sibling arm calls
                                      (K20-13, dec16-noon, dec16-review cold runs): one digest for several calls;
                file header           a non-row field of the record (R19-01 $.sha256, K20-22 $.r1901.source_sha256);
                sibling row           a different row of the same file;
                another execution     the reference has no record of its own (S24-03's FOREIGN runs);
  unreferenced  the same digests in the eight timing logs and record files that none of the original's invocations
              names (K20-20 has no R24-08 invocation at all);
  nested      every 64-hex field below the top level of a row in the 11 non-timing record files: what it is (source of
              a checked original, witness digest, other);
  gains       an original whose referenced or unreferenced files hold its digest at a level above its revised class.
Searched scope: the eight timing logs (R24-05 EIGHT) and the 13 record files of R24-05 PRODUCER; nothing else.
No producer, solver or checker is run.
Output: experiments/results/u24-03-file-boundaries/boundaries.json
Run from the repository root: python3 -m experiments.claude_u24_03_file_boundaries
Written by Opus (Claude Opus 5.5) for todo.md task U24-03.
"""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

from experiments.claude_r24_05_witness_logs import EIGHT, PRODUCER
from experiments.claude_s24_03_input_rows import FOREIGN, candidates

R = Path('experiments/results')
OUT = R / 'u24-03-file-boundaries'
PINS = {'r24-08-portable-reconcile/reconcile.json': 'f0ddabbe91c2642e6e8bd1946c7d1671d0e9a5c4af1102e98a3a9d3f373695a3',
        's24-03-input-rows/input_rows.json': '02bc69f8cd19cd3e2ba3a7b0b14955b7f83ea04a69a721fca5fc55b8db555727',
        's24-04-remaining-scope/scope.json': '8fd5567e5b8e12da3c65f86dae551ae4803a012c452be510a814e478c13ffd33',
        'u24-01-02830-check/check.json': '004fb8a301548f74cc03ad7edb18b57d7782b473de4e46de3da35b73d4bcd95d'}
HEX = re.compile(r'[0-9a-f]{64}')
LEVELS = ['the call itself', 'enclosing input row', 'file header', 'sibling row', 'another execution', 'absent']
CLASS_LEVEL = {'witness digest (R24-08)': -1, 'producing row': 1, 'elsewhere in the producing record: file header': 2,
               'table + check': 6, 'table only': 6, 'short label': 6}


def raw(p):
    b = (R / p).read_bytes()
    if PINS.get(p):
        assert sha256(b).hexdigest() == PINS[p], p
    return b


def load(p):
    b = (R / p).read_bytes()
    first = subprocess.run(['git', 'log', '--diff-filter=A', '--format=%h', '--', f'experiments/results/{p}'],
                           capture_output=True, text=True, check=True).stdout.split()[-1]
    same = subprocess.run(['git', 'show', f'{first}:experiments/results/{p}'], capture_output=True, check=True).stdout == b
    rec = [json.loads(x) for x in b.splitlines() if x.strip()] if p.endswith('.jsonl') else json.loads(b)
    return rec, first, same


def walk(o, p='$'):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from walk(v, f'{p}.{k}')
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from walk(v, f'{p}[{i}]')
    elif isinstance(o, str):
        for h in HEX.findall(o):
            yield p, h


def row_list(rec, p):
    """(position prefix, row) of the record's rows; everything else is header"""
    if isinstance(rec, list):
        return [(f'$[{i}]', r) for i, r in enumerate(rec)]
    for key in ('rows', 'cold_runs', 'controls'):
        if isinstance(rec.get(key), list):
            return [(f'$.{key}[{i}]', r) for i, r in enumerate(rec[key])]
    if 'y2018' in rec:
        return [(f'$.y2018.rows[{i}]', r) for i, r in enumerate(rec['y2018']['rows'])] + \
               [(f'$.r1901.rows[{i}]', r) for i, r in enumerate(rec['r1901']['rows'])]
    if 'w2011' in rec:
        return [(f'$.w2011.calls[{i}]', r) for i, r in enumerate(rec['w2011']['calls'])]
    if 'T19-15' in rec:
        return [(f'$.{k}[{i}]', r) for k in ('T19-15', 'T19-23') for i, r in enumerate(rec[k])]
    raise ValueError(p)


def own_entry(run, call, rec, p):
    """(row prefix, path of the call's own entry) or None when this script cannot place the call"""
    rows = row_list(rec, p)
    if run == 'cnf-opus-dec16-noon' and p != PRODUCER['d17p11']:
        # the call names the neutral id with the run suffix of the repeated rows ('s12_r0__v7k23.cert.json')
        neutral, rest = call.split('__', 1)
        arm = rest.split('.')[0]
        c = [at for at, r in rows if r['neutral'] + r['run'] == neutral and arm in r]
        assert len(c) == 1, (call, len(c))
        return [(c[0], f'{c[0]}.{arm}')]
    if run in ('D17-01', 'R19-02', 'K20-13', 'R19-01'):
        s3rows = [(f"line {int(at[2:-1]) + 1} $", r) for at, r in rows] if p.endswith('.jsonl') else \
                 [(at.replace('$.controls', '$.rows'), r) for at, r in rows] if run == 'K20-13' else rows
        back = dict(zip([a for a, _ in s3rows], [a for a, _ in rows]))
        c = candidates(run, call, s3rows)
        assert c, (run, call)
        return [(back[at], back[at] + sub) for at, _, sub in c]
    if run == 'cnf-opus-dec16-review':
        sha, arm = call[:64], call[64:].split('.')[0]
        c = [at for at, r in rows if r['sha256'] == sha and arm in r['arms']]
        assert len(c) == 1
        return [(c[0], f'{c[0]}.arms.{arm}')]
    if run == 'd17p11' or p == PRODUCER['d17p11']:
        c = [at for at, r in rows if r['id'] == call]
        assert len(c) == 1
        return [(c[0], c[0])]
    return None


def main():
    rec = json.loads(raw('r24-08-portable-reconcile/reconcile.json'))
    ledger, inv = rec['originals'], rec['invocations']
    assert len(ledger) == 312 and len(inv) == 670
    best = {}
    for p in ('s24-04-remaining-scope/scope.json', 's24-03-input-rows/input_rows.json'):
        for h, r in json.loads(raw(p))['originals'].items():
            best[h] = r['best']
    moved = set(json.loads(raw('u24-01-02830-check/check.json'))['moved_to_producing_row'].values())
    cls = {h: 'producing row' if h in moved else best.get(h, 'witness digest (R24-08)') for h in ledger}

    files = dict(EIGHT, **PRODUCER)
    store, scope = {}, {}
    for run, p in sorted(files.items()):
        if p in store:
            continue
        r, first, same = load(p)
        rows = row_list(r, p)
        prefixes = [at for at, _ in rows]
        occ = []
        for path, h in walk(r):
            row = next((a for a in prefixes if path == a or path.startswith(a + '.') or path.startswith(a + '[')), None)
            occ.append((path, h, row))
        store[p] = dict(rec=r, occ=occ)
        scope[p] = dict(first_commit=first, unchanged_since=same, rows=len(rows), hex_values=len(occ),
                        timing_log=p in EIGHT.values())
    assert all(v['unchanged_since'] for v in scope.values())

    by_src = defaultdict(list)
    for x in inv:
        by_src[x['source']].append(x)
    per_inv, per_orig = [], {}
    unplaced, ambiguous = Counter(), Counter()
    for h in sorted(ledger):
        levels, refd = [], set()
        for x in by_src[h]:
            p = files.get(x['run'])
            if x['run'] == 'cnf-opus-dec16-noon' and x['why'] == 'proof only':
                p = PRODUCER['d17p11']        # R24-05 EXEC: the proof runs' own record is proof-audit.jsonl
            if p is None:
                per_inv.append(dict(run=x['run'], call=x['call'], source=h, level='absent', note='no record file'))
                levels.append('absent')
                continue
            refd.add(p)
            hits = [(path, row) for path, hh, row in store[p]['occ'] if hh == h]
            if x['run'] in FOREIGN:
                lev = 'another execution' if hits else 'absent'
            elif not hits:
                lev = 'absent'
            else:
                place = own_entry(x['run'], x['call'], store[p]['rec'], p)
                if place is None:
                    unplaced[x['run']] += 1
                    lev = 'file header' if any(row is None for _, row in hits) else 'sibling row'
                else:
                    if len(place) > 1:
                        ambiguous[x['run']] += 1
                    on_entry = [q for q, _ in hits for row_at, entry in place
                                if q == entry or q.startswith(entry + '.') or (entry == row_at and _ == row_at)]
                    on_row = [q for q, row in hits for row_at, _e in place if row == row_at]
                    lev = ('the call itself' if on_entry else
                           'enclosing input row' if on_row else
                           'file header' if any(row is None for _, row in hits) else 'sibling row')
            per_inv.append(dict(run=x['run'], call=x['call'], source=h, level=lev, file=p))
            levels.append(lev)
        # the same digest in files none of this original's invocations names
        elsewhere = sorted({f"{p} {path}" for p, s in store.items() if p not in refd
                            for path, hh, _ in s['occ'] if hh == h})
        strongest = min(levels, key=LEVELS.index) if levels else 'absent'
        per_orig[h] = dict(verdict=ledger[h]['verdict'], revised_class=cls[h], strongest_referenced=strongest,
                           runs=sorted({x['run'] for x in by_src[h]}), unreferenced=elsewhere)
    assert not unplaced, unplaced

    # the K20-20 events: on the call itself, in a log no invocation names
    k20 = store[EIGHT['K20-20']]['occ']
    k20_src = {h for path, h, _ in k20 if path.endswith('.exit.last_event.sha256')}
    assert all(path.endswith('.exit.last_event.sha256') for path, _, _ in k20)
    assert not any(x['run'] == 'K20-20' for x in inv)

    # gains: a digest at a level above the revised class
    def level_num(lev):
        return {'the call itself': 1, 'enclosing input row': 1, 'file header': 2}.get(lev, 9)
    gains, unref_gains = [], []
    for h, o in per_orig.items():
        c = CLASS_LEVEL[o['revised_class']]
        if level_num(o['strongest_referenced']) < c:
            gains.append(h)
        if o['unreferenced'] and c > 1 and any('.exit.last_event.sha256' in u or re.search(r'\]\.sha256$|\$\.sha256$', u)
                                                for u in o['unreferenced']):
            unref_gains.append(h)
    assert not gains and not unref_gains

    # how the revised classes sit on the referenced files
    cross = Counter((o['revised_class'], o['strongest_referenced'], 'K20-20 event' if h in k20_src else '-')
                    for h, o in per_orig.items())
    pr = {h: o for h, o in per_orig.items() if o['revised_class'] == 'producing row'}
    pr_split = Counter('the call itself (K20-20 exit event, unreferenced log)' if o['strongest_referenced'] == 'absent'
                       else o['strongest_referenced'] for o in pr.values())
    pr_by_verdict = Counter((o['strongest_referenced'] if o['strongest_referenced'] != 'absent' else 'K20-20 event',
                             o['verdict']) for o in pr.values())
    # 02807 / 02903 have a D17-01 row of their own and a K20-20 event; the four moved have only the event
    only_event = sorted(h for h, o in pr.items() if o['strongest_referenced'] == 'absent')
    assert set(only_event) == moved

    # nested 64-hex fields below a row's top level, outside the eight timing logs
    nested = Counter()
    for p, s in store.items():
        if p in EIGHT.values():
            continue
        for path, h, row in s['occ']:
            if row is None:
                kind_at = 'header'
            else:
                rest = path[len(row):]
                kind_at = 'row top level' if rest.count('.') == 1 and '[' not in rest else 'nested in a row'
            what = 'source of a checked original' if h in ledger else 'other (witness / proof / artifact)'
            nested[(p, re.sub(r'\[\d+\]', '[]', path), kind_at, what)] += 1
    nested_sources = [k for k in nested if k[2] == 'nested in a row' and k[3] == 'source of a checked original']
    assert not nested_sources

    # agreement with S24-03 per invocation (the 140 it classed)
    s3 = json.loads(raw('s24-03-input-rows/input_rows.json'))['invocations']
    mine = {(x['run'], x['call']): x['level'] for x in per_inv}
    s3map = {'producing row': None, 'elsewhere in the producing record: file header': 'file header',
             "only in a different execution's record": 'another execution'}
    agree = Counter()
    for x in s3:
        m = mine[(x['run'], x['call'])]
        if x['cls'] == 'producing row':
            exp = 'the call itself' if x['field_inside_call_entry'] and x['call_path'] == x['producing_row'] else 'enclosing input row'
        else:
            exp = s3map[x['cls']]
        agree['agree' if m == exp else f'differ: S24-03 {exp} / here {m}'] += 1
    assert agree == {'agree': 140}, agree

    summary = dict(
        originals=len(per_orig), invocations=len(per_inv),
        invocation_levels=dict(Counter(x['level'] for x in per_inv)),
        revised_class_x_referenced_level=[dict(revised_class=a, strongest_in_referenced_files=b, k20_20=c, n=n)
                                          for (a, b, c), n in sorted(cross.items())],
        producing_row_70=dict(total=len(pr), by_location=dict(pr_split),
                              by_location_and_verdict={f'{a} / {b}': n for (a, b), n in sorted(pr_by_verdict.items())},
                              only_in_unreferenced_k20_20=only_event),
        gains=dict(referenced=len(gains), unreferenced=len(unref_gains), beyond_u24_01=0),
        nested_source_fields_outside_timing_logs=0,
        nested_fields=[dict(file=k[0], path=k[1], at=k[2], what=k[3], n=n) for k, n in sorted(nested.items())],
        agreement_with_s24_03=dict(agree),
        several_candidate_rows=dict(ambiguous),
        searched_scope=dict(files=sorted(scope), files_n=len(scope),
                            not_searched='any file outside R24-05 EIGHT and PRODUCER; scratch; deposits; later inventories'))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'boundaries.json').write_text(json.dumps(dict(summary=summary, scope=scope, originals=per_orig,
                                                         invocations=per_inv), indent=1, sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
