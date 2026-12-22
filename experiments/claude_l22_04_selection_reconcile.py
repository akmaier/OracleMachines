"""L22-04: the completed and timeout-inclusive selections reconciled by original digest (one row per original).
Inputs: I22-05's index (307 originals, 661 refs) and K22-04's December 14 trials (6 originals, 18 trials), joined by
the original's sha256. Per original three flags are derived independently from the records, never from I22-05's stage:
  completion  'completed call'     a ref with timeout false and status success / certified, or a completed Dec 14 trial;
              'historical witness' only refs marked historical (X253 archive witnesses and proofs, no call record);
              'timeout only'       only timeout refs / trials;
  verified    'replayed'           a witness role on some ref whose recorded result is a later replay acceptance
                                   (E21-11 fresh, review verify_archives.py, G22-02 / G22-04 / G22-11 replays, the RUP
                                   proof checks), or a completed Dec 14 trial (replayed by the afternoon review);
              'in-run check only'  witness roles whose only result is the run's own 'recorded success';
              'none'               no witness role;
              with the calls behind it split into completed and timeout;
  timing      'fit'                a completed call with worker and checker CPU from one record, Decimal total <= 10.0
                                   (F21-01's receipt join, H22-01's K20-21 rows, K20-22's replay-cpu rows);
              'paired, over 10 s'  paired readings exist, none fits;
              'worker only'        only a worker reading (K20-13, Dec 14 trials, F21-01 rows without a checker reading);
              'none'               no reading in these records.
The answer label is derived from the witness roles (model -> SAT; certificate / proof -> UNSAT) and the Dec 14 trial
labels; two different labels on one original are a conflict: the row keeps both, gets no verdict and leaves both
selections. W6 membership and truth come from x251-php-table/w6/run.jsonl by bytes_sha256; I22-05's stage, x253 id,
x251 miss and K22-04 membership are carried unchanged, with the overlap marked.
The four AJ11 timeout refs (02498 x3, 02902 x1) are linked to the two certificates in G22-02's leftovers.tar.gz by
digest; each certificate's own cnf_sha256 is compared with the original, and verifier/verify_certificate_v11.py
(unchanged) is run on it by absolute path under python -I in an empty directory with its exact source.
Selections: completed = verdict, completion 'completed call' or 'historical witness', and a checked witness (replayed or
in-run) on a non-timeout record; inclusive = verdict and a checked witness on any record.
Tests on copies: every ref and trial replicated (rows and selections must not change); one conflicting label (a model
role added to one ref of an UNSAT original); I22-05 refs and K22-04 trials in reversed order.
Output: experiments/results/l22-04-selection-reconcile/selection.json and selection.csv.
Run from the repository root: python3 -m experiments.claude_l22_04_selection_reconcile
Written by Opus (Claude Opus 5.5) for todo.md task L22-04.
"""
from collections import Counter, defaultdict
import copy
import csv
from decimal import Decimal
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

R = Path('experiments/results')
OUT = R / 'l22-04-selection-reconcile'
V11 = Path('verifier/verify_certificate_v11.py').resolve()
LIMIT = Decimal('10.0')
WITNESS = {'model.json': 'SAT', 'cert.json': 'UNSAT', 'rup': 'UNSAT'}
REPLAY = ('accepted', 'rc 0 ACCEPT', 'verify_certificate_v11 rc 0 ACCEPT', 'ACCEPT (G22-11', 'None (G22-11', 'positive;')


def jl(p):
    return json.loads((R / p).read_bytes())


def replayed(result):
    return result.startswith(REPLAY)


def timing_index():
    """(run, call) -> ('paired', worker, checker) | ('worker', worker)"""
    t = {}
    for r in jl('f21-01-timing-join/run.json')['rows']:
        if r.get('reading') == 'number':
            t[(r['run'], r['call'])] = ('paired', r['worker_cpu'], r['checker_cpu'], 'F21-01')
        elif isinstance(r.get('worker_cpu'), (int, float)):
            t[(r['run'], r['call'])] = ('worker', r['worker_cpu'], None, 'F21-01')
    for r in jl('h22-01-execution-digests/ledger.json')['rows']:
        if r['deposit'] == 'K20-21':
            t[(r['run'], r['call'])] = ('paired', r['timing']['worker'], r['timing']['checker'], 'H22-01 (K20-21)')
    for r in jl('k20-22-replay-cpu/run.json')['y2018']['rows']:
        t[('K20-22', r['id'])] = ('paired', r['cpu'], r['checker_cpu'], 'K20-22 replay-cpu')
    for r in jl('k20-13-base-gate/run.json')['rows']:
        for arm, v in r.items():
            if isinstance(v, dict) and isinstance(v.get('cpu'), (int, float)):
                t.setdefault(('K20-13', f"{r['tag']}__{arm}"), ('worker', v['cpu'], None, 'K20-13'))
    return t


def fits(x):
    return x[0] == 'paired' and Decimal(str(x[1])) + Decimal(str(x[2])) <= LIMIT


def rows_from(i05, k04, w6, timing):
    by = defaultdict(lambda: dict(refs=[], trials=[]))
    stage = {}
    for r in i05:
        by[r['source']]['refs'] += r['refs']
        stage[r['source']] = dict(i22_05_stage=r['stage'], x253_id=r['x253_id'], x251_miss=r['x251_miss'])
    for t in k04:
        by[t['original_sha256']]['trials'].append(t)
    out = []
    for src in sorted(by):
        refs, trials = by[src]['refs'], by[src]['trials']
        keys = {(x['run'], x['call']) for x in refs} | {('Dec 14', f"{t['id']}__{t['arm']}") for t in trials}
        labels = Counter()
        for x in refs:
            for role in x['roles']:
                if role in WITNESS:
                    labels[WITNESS[role]] += 1
        for t in trials:
            if t['completed']:
                labels[t['label']] += 1
        completed_keys = {(x['run'], x['call']) for x in refs if not x['timeout'] and x['status'] in ('success', 'certified')}
        completed_keys |= {('Dec 14', f"{t['id']}__{t['arm']}") for t in trials if t['completed']}
        historical = {(x['run'], x['call']) for x in refs if x['historical'] and not x['timeout']}
        completion = 'completed call' if completed_keys else 'historical witness' if historical else 'timeout only'
        wit = [x for x in refs if set(x['roles']) & set(WITNESS)]
        rep = {(x['run'], x['call']): x['timeout'] for x in wit if replayed(x['result'])}
        rep.update({('Dec 14', f"{t['id']}__{t['arm']}"): False for t in trials if t['completed'] and t['witness_sha256']})
        inrun = {(x['run'], x['call']): x['timeout'] for x in wit if not replayed(x['result'])}
        checked = {**inrun, **rep}
        verified = 'replayed' if rep else 'in-run check only' if inrun else 'none'
        tm = [timing[k] for k in sorted(completed_keys) if k in timing]
        tm += [('worker', t['worker_cpu'], None, 'K22-04') for t in trials if t['completed'] and t.get('worker_cpu') is not None]
        timing_flag = ('fit' if any(fits(x) for x in tm) else 'paired, over 10 s' if any(x[0] == 'paired' for x in tm)
                       else 'worker only' if tm else 'none')
        w = w6.get(src)
        verdict = None if len(labels) != 1 else next(iter(labels))
        st = stage.get(src, dict(i22_05_stage=None, x253_id=None, x251_miss=w is not None and w['v7k17']['result'] == 'timeout'))
        out.append(dict(
            source=src, w6_id=w['id'] if w else None, w6_truth=None if not w else 'SAT' if w['truth'] else 'UNSAT',
            labels=dict(sorted(labels.items())), verdict=verdict, label_conflict=len(labels) > 1,
            verdict_matches_w6=None if not (w and verdict) else verdict == ('SAT' if w['truth'] else 'UNSAT'),
            **st, in_k22_04=bool(trials), k22_04_completed=any(t['completed'] for t in trials),
            overlap_i22_05_k22_04=src in stage and bool(trials),
            completion=completion, verified=verified,
            replayed_on_completed=sum(not v for v in rep.values()), replayed_on_timeout=sum(rep.values()),
            timing=timing_flag, timing_sources=sorted({x[3] for x in tm}),
            receipts=len(refs) + len(trials), distinct_receipts=len(keys),
            checked_on_completed=sum(not v for v in checked.values()), checked_on_timeout=sum(checked.values()),
            in_completed=verdict is not None and completion != 'timeout only' and any(not v for v in checked.values()),
            in_inclusive=verdict is not None and bool(checked)))
    return out


def tally(rows):
    sel = lambda k: [r for r in rows if r[k]]
    lab = lambda rs: dict(sorted(Counter(r['verdict'] for r in rs).items()))
    return {k: dict(total=len(sel(k)), by_label=lab(sel(k)), w6=len([r for r in sel(k) if r['w6_id']]),
                    w6_by_label=lab([r for r in sel(k) if r['w6_id']])) for k in ('in_completed', 'in_inclusive')}


def aj11(rows, i05):
    with tarfile.open(R / 'g22-02-unlinked-successes/leftovers.tar.gz') as tf:
        blobs = {m.name: tf.extractfile(m).read() for m in tf.getmembers() if m.isfile()}
    refs = [(r['source'], x) for r in i05 for x in r['refs'] if x['run'] == 'AJ11' and x['timeout']]
    excl = {r['source'] for r in i05 if not isinstance(r['stage'], int)}
    links = []
    for src in sorted(excl):
        rs = [x for s, x in refs if s == src]
        certs = sorted({x['roles']['cert.json'] for x in rs})
        for c in certs:
            b = blobs[c]
            assert sha256(b).hexdigest() == c
            with tempfile.TemporaryDirectory() as tmp:
                (Path(tmp) / 'w.cnf').write_bytes(blobs[src])
                (Path(tmp) / 'w.cert.json').write_bytes(b)
                p = subprocess.run([sys.executable, '-I', str(V11), str(Path(tmp) / 'w.cert.json')], cwd=tmp, capture_output=True, text=True, timeout=600)
            row = next(r for r in rows if r['source'] == src)
            links.append(dict(source=src, w6_id=row['w6_id'], refs=sorted(x['call'] for x in rs), certificate=c,
                              cert_cnf_sha256_matches=json.loads(b).get('cnf_sha256') == src, source_bytes_match=sha256(blobs[src]).hexdigest() == src,
                              v11=dict(exit=p.returncode, stdout=p.stdout.strip(), stderr=p.stderr.strip()),
                              row=dict(completion=row['completion'], verified=row['verified'], in_completed=row['in_completed'], in_inclusive=row['in_inclusive'])))
    return links


def main():
    i05 = jl('i22-05-aggregate-index/index.json')['rows']
    k04 = jl('k22-04-dec14-index/index.json')['trials']
    w6 = {r['bytes_sha256']: r for r in map(json.loads, (R / 'x251-php-table/w6/run.jsonl').read_text().splitlines())}
    timing = timing_index()
    rows = rows_from(i05, k04, w6, timing)
    tal = tally(rows)
    links = aj11(rows, i05)
    tests = []
    rep_i05 = copy.deepcopy(i05)
    for r in rep_i05:
        r['refs'] = r['refs'] + copy.deepcopy(r['refs'])
    rrows = rows_from(rep_i05, k04 + copy.deepcopy(k04), w6, timing)
    strip = lambda rs: [{k: v for k, v in r.items() if k not in ('receipts', 'labels')} for r in rs]
    tests.append(dict(test='every ref and trial replicated', rows_equal_except_receipt_counts=strip(rrows) == strip(rows),
                      selections_equal=tally(rrows) == tal, receipts=sum(r['receipts'] for r in rrows), distinct=sum(r['distinct_receipts'] for r in rrows),
                      ok=strip(rrows) == strip(rows) and tally(rrows) == tal))
    con = copy.deepcopy(i05)
    tgt = next(r for r in con if r['label'] == 'UNSAT' and isinstance(r['stage'], int) and r['w6_id'])
    tgt['refs'][0]['roles']['model.json'] = '0' * 64
    crows = rows_from(con, k04, w6, timing)
    changed = [a['source'] for a, b in zip(crows, rows) if a != b]
    c = next(r for r in crows if r['source'] == tgt['source'])
    ct = tally(crows)
    tests.append(dict(test=f"conflicting label: a model role added to one ref of UNSAT original {tgt['w6_id']}", changed_rows=changed,
                      row=dict(labels=c['labels'], verdict=c['verdict'], label_conflict=c['label_conflict'], in_completed=c['in_completed'], in_inclusive=c['in_inclusive']),
                      selections=ct, ok=changed == [tgt['source']] and c['verdict'] is None and not c['in_completed'] and not c['in_inclusive']
                      and ct['in_completed']['total'] == tal['in_completed']['total'] - 1))
    rev = copy.deepcopy(i05)[::-1]
    for r in rev:
        r['refs'].reverse()
    tests.append(dict(test='refs and trials in reversed order', ok=rows_from(rev, k04[::-1], w6, timing) == rows))
    assert all(t['ok'] for t in tests), tests
    assert tal['in_completed']['total'] == 310 and tal['in_inclusive']['total'] == 312, tal
    assert all(l['cert_cnf_sha256_matches'] and l['v11']['exit'] == 0 and l['v11']['stdout'] == 'ACCEPT' for l in links), links
    cross = lambda *ks: {' / '.join(str(x) for x in k): n for k, n in sorted(Counter(tuple(r[k] for k in ks) for r in rows).items(), key=lambda kv: -kv[1])}
    summ = dict(
        originals=len(rows), selections=tal,
        completion=cross('completion'), verified=cross('verified'), timing=cross('timing'),
        completion_x_verified=cross('completion', 'verified'),
        completed_selection_x_timing=dict(Counter(r['timing'] for r in rows if r['in_completed'])),
        timing_sources_of_fits=dict(Counter(' + '.join(r['timing_sources']) for r in rows if r['timing'] == 'fit')),
        timing_flag_x_w6=cross('timing', 'w6_truth'),
        completed_selection_x_verified=dict(Counter(r['verified'] for r in rows if r['in_completed'])),
        completed_selection_x_completion=dict(Counter(r['completion'] for r in rows if r['in_completed'])),
        in_run_check_only=[dict(w6_id=r['w6_id'], source=r['source'][:16], verdict=r['verdict']) for r in rows if r['verified'] == 'in-run check only'],
        inclusive_only=[dict(w6_id=r['w6_id'], verdict=r['verdict'], completion=r['completion'], i22_05_stage=r['i22_05_stage']) for r in rows if r['in_inclusive'] and not r['in_completed']],
        stage_vs_flags=cross('i22_05_stage', 'in_completed'),
        overlap_i22_05_k22_04=[r['w6_id'] for r in rows if r['overlap_i22_05_k22_04']],
        label_conflicts=sum(r['label_conflict'] for r in rows), verdict_mismatches_w6=sum(r['verdict_matches_w6'] is False for r in rows),
        receipts=sum(r['receipts'] for r in rows), distinct_receipts=sum(r['distinct_receipts'] for r in rows),
        aj11_links=links, tests=tests)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'selection.json').write_text(json.dumps(dict(summary=summ, rows=rows), indent=1) + '\n')
    cols = ['source', 'w6_id', 'w6_truth', 'verdict', 'label_conflict', 'verdict_matches_w6', 'i22_05_stage', 'x253_id', 'x251_miss',
            'in_k22_04', 'overlap_i22_05_k22_04', 'completion', 'verified', 'replayed_on_completed', 'replayed_on_timeout',
            'checked_on_completed', 'checked_on_timeout', 'timing',
            'in_completed', 'in_inclusive']
    buf = io.StringIO()
    w = csv.DictWriter(buf, cols, extrasaction='ignore', lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    (OUT / 'selection.csv').write_text(buf.getvalue())
    print(json.dumps({k: v for k, v in summ.items() if k not in ('aj11_links',)}, indent=1))
    print(json.dumps([{k: v for k, v in l.items() if k != 'source'} for l in links], indent=1))


if __name__ == '__main__':
    main()
