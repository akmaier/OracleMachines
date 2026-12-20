"""D20-01: inventory of the original D17-02 and S19-02 artifacts before scratch cleanup (76 attempts = 2 runs x 38
source-arm pairs), starting with 02582 and 02830.
Runs: D17-02 (experiments/results/d17-02-budget/runs.jsonl, work SCRATCH/d1702) and S19-02 (T19-24's first stage,
experiments/results/s19-02-quiet/runs.jsonl, work SCRATCH/t1924/d1702). Per attempt (id, arm, recorded result / route /
worker CPU, AG1 ledger source sha256): the files the worker left under certs/ with the tag '<id>__<arm>' -- source copy
(.cnf), witness (.cert.json / .model.json) and any sidecar named inside the witness (keys proof, proof_file, lines_file,
cases_file) -- with size and sha256; checks: source sha256 == ledger sha256, witness cnf_sha256 == source sha256, witness
parses as JSON. Status per attempt: retained (recorded certified, source + witness + sidecars present and consistent),
incomplete (recorded certified, something missing / empty / inconsistent -- listed), no artifact (not certified, nothing
left), leftover (not certified, files left). Every present file is copied once, content-addressed, to
ARCHIVE/objects/<sha256> (identical files deduplicated); the inventory (committed) maps each attempt's files to digests.
No file is regenerated or re-executed.
Run from the repository root: python3 -m experiments.claude_d20_01_inventory SCRATCH ARCHIVE
Written by Opus (Claude Opus 5.5) for todo.md task D20-01.
"""
import hashlib
import json
from pathlib import Path
import shutil
import sys

OUT = Path('experiments/results/d20-01-inventory')
RUNS = [('D17-02', 'experiments/results/d17-02-budget/runs.jsonl', 'd1702'),
        ('S19-02', 'experiments/results/s19-02-quiet/runs.jsonl', 't1924/d1702')]
SIDE = ('proof', 'proof_file', 'lines_file', 'cases_file')


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def main(scratch, archive):
    scratch, archive = Path(scratch), Path(archive)
    objs = archive / 'objects'
    objs.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    ledger = {json.loads(l)['id']: json.loads(l) for l in open('experiments/results/ag1-complement-ledger/ledger.jsonl')}
    rows, stored = [], {}
    for run, rec, wd in RUNS:
        certs = scratch / wd / 'certs'
        for r in map(json.loads, open(rec)):
            tag = f"{r['id']}__{r['arm']}"
            files = {}
            for p in sorted(certs.glob(tag + '.*')):
                if not p.name.startswith(tag + '.'):
                    continue
                d = sha(p)
                files[p.name[len(tag) + 1:]] = dict(size=p.stat().st_size, sha256=d)
                if d not in stored:
                    shutil.copyfile(p, objs / d)
                    stored[d] = p.stat().st_size
            wit = next((k for k in ('cert.json', 'model.json') if k in files), None)
            problems = []
            side = {}
            if wit:
                if files[wit]['size'] == 0:
                    problems.append(f'{wit} is empty')
                else:
                    try:
                        w = json.loads((certs / f'{tag}.{wit}').read_text())
                        if 'cnf' in files and w.get('cnf_sha256') != files['cnf']['sha256']:
                            problems.append('witness cnf_sha256 != source copy')
                        for k in SIDE:
                            if isinstance(w.get(k), str):
                                q = certs / w[k]
                                if q.exists():
                                    d = sha(q)
                                    side[w[k]] = dict(size=q.stat().st_size, sha256=d)
                                    if d not in stored:
                                        shutil.copyfile(q, objs / d)
                                        stored[d] = q.stat().st_size
                                else:
                                    problems.append(f'sidecar {w[k]} missing')
                    except ValueError:
                        problems.append(f'{wit} is not JSON')
            src_ok = 'cnf' in files and files['cnf']['sha256'] == ledger.get(r['id'], {}).get('sha256')
            if 'cnf' in files and not src_ok:
                problems.append('source copy sha256 != AG1 ledger')
            cert = r['result'] == 'certified'
            if cert:
                if 'cnf' not in files:
                    problems.append('source copy missing')
                if not wit:
                    problems.append('witness missing')
                status = 'incomplete' if problems else 'retained'
            else:
                status = 'leftover' if files else 'no artifact'
            rows.append(dict(run=run, id=r['id'], name=r['name'], arm=r['arm'], recorded_result=r['result'], route=r.get('route'),
                             worker_cpu=r.get('worker_cpu'), load=r.get('load'), ledger_sha256=ledger.get(r['id'], {}).get('sha256'),
                             files=files, sidecars=side, source_matches_ledger=src_ok if 'cnf' in files else None,
                             status=status, problems=problems))
    from collections import Counter
    summ = dict(attempts=len(rows), by_run_status={f'{a}:{b}': c for (a, b), c in Counter((r['run'], r['status']) for r in rows).items()},
                files=sum(len(r['files']) + len(r['sidecars']) for r in rows), unique_objects=len(stored), unique_bytes=sum(stored.values()),
                first=[r for r in rows if r['id'] in ('02582', '02830') and r['recorded_result'] == 'certified'])
    (OUT / 'inventory.json').write_text(json.dumps(dict(summary=summ, rows=rows), indent=1))
    print(json.dumps({k: v for k, v in summ.items() if k != 'first'}, indent=1))
    for r in rows:
        if r['recorded_result'] == 'certified' or r['files']:
            print(r['run'], r['id'], r['arm'], r['recorded_result'], r['status'], sorted(r['files']), r['problems'])


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
