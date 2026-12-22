"""L22-01: the execution receipts behind K22-05's 41 fitting calls, re-read by file and row.
Each fitting call (K22-05 misses.json, fits = true) is looked up in the raw receipt file its run wrote:
  D17-01  d17-01-ag1-repeats/runs.jsonl   key (id, pair, arm)  worker 'cpu',        checker 'checker_cpu'
  D17-02  d17-02-budget/runs.jsonl        key (id, arm)        worker 'worker_cpu', checker 'checker_cpu'
  S19-02  s19-02-quiet/runs.jsonl         key (id, arm)        worker 'worker_cpu', checker 'checker_cpu'
  R19-02  r19-02-low-load/runs.jsonl      key (id, pair, arm)  worker 'cpu',        checker 'checker_cpu'
Matches in that file are classed absent (0 rows), unique (1), duplicated (several rows with identical readings and
result) or conflicting (several rows that differ). Worker and checker are both read from the one matched row; the total
is recomputed with Decimal from those two fields and compared with K22-05's readings, H22-01's timing and, where the
row records one, its own total_cpu / fits_10s.
Other rows with the same key elsewhere: every tracked .json / .jsonl under experiments/results that mentions the W6 id
(git grep, plain text only) is parsed, and each object with that id and arm (and pair, when both have one) is listed
with its file, line or JSON path, and whether its worker and checker values equal the raw row's. These are later
copies or other runs; they never replace the raw row.
Hashes, kept apart:
  source in receipt   the raw row's own 'sha256' field (or any 64-hex in the row) against the W6 bytes_sha256;
  witness in receipt  any 64-hex in the raw row equal to a witness digest of the call;
  later inventory     tracked text files naming the witness digest (git grep), with H22-01's later_record per role.
Run from the repository root: python3 -m experiments.claude_l22_01_receipt_reread
Output: experiments/results/l22-01-receipt-reread/reread.json.
Written by Opus (Claude Opus 5.5) for todo.md task L22-01.
"""
from collections import Counter
from decimal import Decimal
import json
from pathlib import Path
import re
import subprocess

R = Path('experiments/results')
OUT = R / 'l22-01-receipt-reread'
HEX = re.compile(r'\b[0-9a-f]{64}\b')
RAW = {'D17-01': ('d17-01-ag1-repeats/runs.jsonl', True, 'cpu'),
       'D17-02': ('d17-02-budget/runs.jsonl', False, 'worker_cpu'),
       'S19-02': ('s19-02-quiet/runs.jsonl', False, 'worker_cpu'),
       'R19-02': ('r19-02-low-load/runs.jsonl', True, 'cpu')}
WORKER_FIELDS = ('cpu', 'worker_cpu')
DERIVED = {'f21-01-timing-join', 'h22-01-execution-digests', 'h22-03-x251-misses', 'k22-05-x251-misses', 'l22-01-receipt-reread'}


def call_key(call):
    m = re.fullmatch(r'(\d{5})(?:__|_p(\d)_)(\w+)', call)
    return m.group(1), None if m.group(2) is None else int(m.group(2)), m.group(3)


def raw_rows(run):
    rel, paired, wf = RAW[run]
    rows = []
    for n, line in enumerate((R / rel).read_text().splitlines(), 1):
        if line.strip():
            rows.append((n, json.loads(line)))
    return str(R / rel), paired, wf, rows


def classify(matches, wf):
    if not matches:
        return 'absent'
    if len(matches) == 1:
        return 'unique'
    sig = {(r.get(wf), r.get('checker_cpu'), r.get('result')) for _, r in matches}
    return 'duplicated' if len(sig) == 1 else 'conflicting'


def match(rows, i, pair, arm, paired):
    return [(n, r) for n, r in rows if r.get('id') == i and r.get('arm') == arm and (not paired or r.get('pair') == pair)]


def tests(raw, fits):
    """the matcher on copies of the raw rows: one call's row removed, repeated, repeated with another checker value"""
    out = []
    for run, call in (('S19-02', '02582__v7k23'), ('D17-01', fits[0][1]['call'] if fits[0][1]['run'] == 'D17-01' else None)):
        if call is None:
            call = next(c['call'] for _, c in fits if c['run'] == run)
        i, pair, arm = call_key(call)
        _, paired, wf, rows = raw[run]
        (n, r), = match(rows, i, pair, arm, paired)
        variants = {'removed': [x for x in rows if x[0] != n], 'repeated': rows + [(len(rows) + 1, dict(r))],
                    'repeated, checker changed': rows + [(len(rows) + 1, dict(r, checker_cpu=r['checker_cpu'] + 0.001))],
                    'repeated, result changed': rows + [(len(rows) + 1, dict(r, result='timeout'))],
                    'other pair' if paired else 'other arm': rows + [(len(rows) + 1, dict(r, pair=pair + 1) if paired else dict(r, arm=arm + 'x'))]}
        expect = {'removed': 'absent', 'repeated': 'duplicated', 'repeated, checker changed': 'conflicting',
                  'repeated, result changed': 'conflicting', 'other pair': 'unique', 'other arm': 'unique'}
        for name, rs in variants.items():
            got = classify(match(rs, i, pair, arm, paired), wf)
            out.append(dict(run=run, call=call, fixture=name, match=got, expected=expect[name], ok=got == expect[name]))
    return out


def grep_files(patterns, globs):
    args = ['git', 'grep', '-l', '-F']
    for p in patterns:
        args += ['-e', p]
    p = subprocess.run(args + ['--'] + globs, capture_output=True, text=True)
    return sorted(set(p.stdout.split()))


def objects(x, path='$'):
    if isinstance(x, dict):
        yield path, x
        for k, v in x.items():
            yield from objects(v, f'{path}.{k}')
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from objects(v, f'{path}[{i}]')


def elsewhere(files, keys):
    """objects with a wanted (id, arm) in tracked JSON / JSON-lines files"""
    want = {(i, a) for i, _, a in keys}
    hits = {}
    for f in files:
        try:
            text = Path(f).read_text()
        except (OSError, UnicodeDecodeError):
            continue
        docs = []
        if f.endswith('.jsonl'):
            for n, line in enumerate(text.splitlines(), 1):
                try:
                    docs.append((f'line {n}', json.loads(line)))
                except ValueError:
                    pass
        else:
            try:
                docs.append(('', json.loads(text)))
            except ValueError:
                pass
        for where, doc in docs:
            for path, o in objects(doc):
                k = (o.get('id'), o.get('arm'))
                if all(isinstance(x, str) for x in k) and k in want:
                    hits.setdefault((o['id'], o['arm']), []).append((f, f'{where} {path}'.strip(), o))
    return hits


def main():
    w6 = {r['id']: r['bytes_sha256'] for r in map(json.loads, (R / 'x251-php-table/w6/run.jsonl').read_text().splitlines())}
    k05 = json.loads((R / 'k22-05-x251-misses/misses.json').read_bytes())['rows']
    h01 = {(r['run'], r['call']): r for r in json.loads((R / 'h22-01-execution-digests/ledger.json').read_bytes())['rows']}
    fits = [(r, c) for r in k05 for c in r['calls'] if c['fits']]
    assert len(fits) == 41
    raw = {run: raw_rows(run) for run in RAW}
    keys = [call_key(c['call']) for _, c in fits]
    other_files = [f for f in grep_files(sorted({k[0] for k in keys}), ['experiments/results/*.json', 'experiments/results/*.jsonl'])]
    other = elsewhere(other_files, keys)
    wit_digests = sorted({d for _, c in fits for d in c['witness'].values()})
    wit_files = {}
    for d in wit_digests:
        wit_files[d] = grep_files([d], ['.'])
    out = []
    for row, c in fits:
        i, pair, arm = call_key(c['call'])
        path, paired, wf, rows = raw[c['run']]
        m = match(rows, i, pair, arm, paired)
        status = classify(m, wf)
        rec = dict(w6_id=row['w6_id'], source=row['source'], label=row['label'], run=c['run'], call=c['call'], key=[i, pair, arm],
                   raw_file=path, raw_lines=[n for n, _ in m], match=status)
        if status == 'unique':
            n, r = m[0]
            w, k = r.get(wf), r.get('checker_cpu')
            total = Decimal(str(w)) + Decimal(str(k)) if isinstance(w, (int, float)) and isinstance(k, (int, float)) else None
            in_row = set(HEX.findall(json.dumps(r)))
            h = h01.get((c['run'], c['call']))
            rec.update(
                worker_field=wf, worker=w, checker=k, result=r.get('result'), replay=r.get('replay'),
                total=None if total is None else float(total), recomputed_fit=total is not None and total <= Decimal('10.0'),
                row_total_cpu=r.get('total_cpu'), row_fits_10s=r.get('fits_10s'),
                row_total_agrees=None if 'total_cpu' not in r else Decimal(str(r['total_cpu'])) == total,
                k22_05_agrees=c['readings'] == dict(worker=w, checker=k) and Decimal(str(c['total'])) == total,
                h22_01_agrees=bool(h) and h['timing']['worker'] == w and h['timing']['checker'] == k,
                hashes=dict(
                    source_field=r.get('sha256'), source_field_matches_w6=None if 'sha256' not in r else r['sha256'] == w6[i] == row['source'],
                    digests_in_row=sorted(in_row), source_in_row=row['source'] in in_row,
                    witness_in_row={role: d in in_row for role, d in c['witness'].items()},
                    later_inventory={role: dict(digest=d, h22_01_later_record=(h['roles'].get(role) or {}).get('later_record') if h else None,
                                                tracked_text_files=wit_files[d]) for role, d in c['witness'].items()}))
        copies = []
        for f, where, o in other.get((i, arm), []):
            if f == path or (paired and 'pair' in o and o['pair'] != pair):
                continue
            ow = next((o[x] for x in WORKER_FIELDS if x in o), None)
            same = status == 'unique' and ow == rec['worker'] and o.get('checker_cpu') == rec['checker']
            copies.append(dict(file=f, at=where, derived=Path(f).parts[2] in DERIVED, worker=ow, checker=o.get('checker_cpu'),
                               result=o.get('result', o.get('recorded')), same_readings=same,
                               same_worker_only=status == 'unique' and ow == rec['worker'] and not same))
        rec['other_rows'] = copies
        out.append(rec)
    tst = tests(raw, fits)
    assert all(x['ok'] for x in tst), tst
    by_file = Counter(x['file'] for r in out for x in r['other_rows'])
    nonderived_same = [f"{r['run']}/{r['call']} = {x['file']} {x['at']}" for r in out for x in r['other_rows'] if x['same_readings'] and not x['derived']]
    summ = dict(
        calls=len(out), by_run=dict(Counter(r['run'] for r in out)), match=dict(Counter(r['match'] for r in out)),
        recomputed_fit=sum(r.get('recomputed_fit', False) for r in out),
        recomputed_total_cpu=float(sum(Decimal(str(r['total'])) for r in out if r.get('total') is not None)),
        k22_05_agrees=sum(r.get('k22_05_agrees', False) for r in out), h22_01_agrees=sum(r.get('h22_01_agrees', False) for r in out),
        rows_with_own_total=sum(r.get('row_total_cpu') is not None for r in out),
        own_total_agrees=sum(r.get('row_total_agrees') is True for r in out),
        own_fits_10s_true=sum(r.get('row_fits_10s') is True for r in out),
        source_digest_in_receipt=sum(r['hashes']['source_in_row'] for r in out if 'hashes' in r),
        source_field_matches_w6=sum(r['hashes']['source_field_matches_w6'] is True for r in out if 'hashes' in r),
        other_digest_in_receipt=sum(bool(set(r['hashes']['digests_in_row']) - {r['source']}) for r in out if 'hashes' in r),
        witness_digest_in_receipt=sum(any(r['hashes']['witness_in_row'].values()) for r in out if 'hashes' in r),
        distinct_witness_digests=len(wit_digests),
        witness_digests_in_tracked_text=sum(bool(v) for v in wit_files.values()),
        other_rows=dict(total=sum(len(r['other_rows']) for r in out),
                        derived=sum(x['derived'] for r in out for x in r['other_rows']),
                        derived_same_readings=sum(x['derived'] and x['same_readings'] for r in out for x in r['other_rows']),
                        nonderived=sum(not x['derived'] for r in out for x in r['other_rows']),
                        nonderived_same_readings=nonderived_same),
        other_rows_by_file=dict(sorted(by_file.items())),
        other_rows_same_worker_only=dict(sorted(Counter(x['file'] for r in out for x in r['other_rows'] if x['same_worker_only']).items())),
        files_searched_for_other_rows=len(other_files), tests=tst)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'reread.json').write_text(json.dumps(dict(summary=summ, calls=out), indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
