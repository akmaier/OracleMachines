"""D20-02: link R19-02's timing receipts to the exact checker inputs. For each of R19-02's 16 calls
(experiments/results/r19-02-low-load/runs.jsonl: 02870 and 02401, arms v7k23 / v7k25, four rotated pairs each) the
files the worker left under SCRATCH/r1902/certs/<id>_p<pair>_<arm>.* (source copy, witness) are hashed (sha256 of the
exact bytes); the witness's cnf_sha256 is compared with the source copy and the recorded source sha256. A receipt
(checker_cpu, replay) is linked to a witness only when that witness file is present under the call's own tag -- the
file the replay read (D17-01's timed_replay replays certs/<tag>). Files are copied content-addressed to
ARCHIVE/objects/ (untracked). D17-01's calls are not mixed in (separate run, separate directory). Read-only.
Run from the repository root: python3 -m experiments.claude_d20_02_r1902_receipts SCRATCH ARCHIVE
Written by Opus (Claude Opus 5.5) for todo.md task D20-02.
"""
import hashlib
import json
from pathlib import Path
import shutil
import sys

OUT = Path('experiments/results/d20-02-r1902-receipts')


def main(scratch, archive):
    objs = Path(archive) / 'objects'
    objs.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    certs = Path(scratch) / 'r1902' / 'certs'
    rows = []
    for r in map(json.loads, open('experiments/results/r19-02-low-load/runs.jsonl')):
        tag = f"{r['id']}_p{r['pair']}_{r['arm']}"
        files = {}
        for p in sorted(certs.glob(tag + '.*')):
            b = p.read_bytes()
            d = hashlib.sha256(b).hexdigest()
            files[p.name[len(tag) + 1:]] = dict(size=len(b), sha256=d)
            if not (objs / d).exists():
                shutil.copyfile(p, objs / d)
        wit = next((k for k in ('cert.json', 'model.json') if k in files), None)
        w_cnf = json.loads((certs / f'{tag}.{wit}').read_text()).get('cnf_sha256') if wit and files[wit]['size'] else None
        row = dict(id=r['id'], arm=r['arm'], pair=r['pair'], order=r['order'], position=r['position'], load=r['load'],
                   recorded=r['result'], route=r['route'], worker_cpu=r['cpu'], replay=r.get('replay'), checker_cpu=r.get('checker_cpu'),
                   total=round(r['cpu'] + r['checker_cpu'], 3) if r.get('checker_cpu') is not None else None,
                   files=files, source_matches_record=files.get('cnf', {}).get('sha256') == r['sha256'],
                   witness_cnf_matches=w_cnf == r['sha256'] if w_cnf else None,
                   receipt_link=(f"{tag}.{wit} sha256 {files[wit]['sha256']}" if r.get('checker_cpu') is not None and wit else
                                 ('receipt without a stored witness' if r.get('checker_cpu') is not None else 'no receipt')))
        rows.append(row)
        print(json.dumps({k: v for k, v in row.items() if k != 'files'}), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows), indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
