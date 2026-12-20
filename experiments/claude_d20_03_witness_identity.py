"""D20-03: did any D17-01 repeat use the same witness bytes as the December 17 archive?
For each of D17-01's eight successful calls (experiments/results/d17-01-ag1-repeats/runs.jsonl, result certified), the
witness file the worker left (SCRATCH/d1701/certs/<id>_p<pair>_<arm>.model.json / .cert.json) is compared byte for byte
(sha256 of the exact bytes) with the December 17 archive's witness for the same source and arm
(experiments/results/cnf-opus-dec17-review/evidence/<source sha256>_<arm>.<kind>.json.gz, decompressed). Outcome per call:
exact match, different bytes, or unverifiable (either file absent). Identity is never inferred from the CNF digest: the
source sha256 only selects which archive file to compare. For 'different bytes' a semantic note is added separately
(same set of true literals or not), clearly labelled as not identity. Repeat files are also copied, content-addressed,
to ARCHIVE/objects/ (untracked) as in D20-01.
Run from the repository root: python3 -m experiments.claude_d20_03_witness_identity SCRATCH ARCHIVE
Written by Opus (Claude Opus 5.5) for todo.md task D20-03.
"""
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import sys

OUT = Path('experiments/results/d20-03-witness-identity')
EVID = Path('experiments/results/cnf-opus-dec17-review/evidence')


def main(scratch, archive):
    objs = Path(archive) / 'objects'
    objs.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    certs = Path(scratch) / 'd1701' / 'certs'
    rows = []
    for r in map(json.loads, open('experiments/results/d17-01-ag1-repeats/runs.jsonl')):
        if r['result'] != 'certified':
            continue
        tag = f"{r['id']}_p{r['pair']}_{r['arm']}"
        row = dict(id=r['id'], arm=r['arm'], pair=r['pair'], position=r['position'], route=r['route'], cpu=r['cpu'], source_sha256=r['sha256'])
        rep = next((certs / f'{tag}.{k}' for k in ('model.json', 'cert.json') if (certs / f'{tag}.{k}').exists()), None)
        arc = next((EVID / f"{r['sha256']}_{r['arm']}.{k}.gz" for k in ('model.json', 'cert.json') if (EVID / f"{r['sha256']}_{r['arm']}.{k}.gz").exists()), None)
        if rep is not None:
            b = rep.read_bytes()
            row['repeat'] = dict(file=rep.name, size=len(b), sha256=hashlib.sha256(b).hexdigest())
            if not (objs / row['repeat']['sha256']).exists():
                shutil.copyfile(rep, objs / row['repeat']['sha256'])
        if arc is not None:
            a = gzip.decompress(arc.read_bytes())
            row['archive'] = dict(file=arc.name, size=len(a), sha256=hashlib.sha256(a).hexdigest())
        if rep is None or arc is None:
            row['outcome'] = 'unverifiable (' + ', '.join(x for x, y in (('repeat witness absent', rep), ('archive witness absent', arc)) if y is None) + ')'
        elif row['repeat']['sha256'] == row['archive']['sha256']:
            row['outcome'] = 'exact match'
        else:
            row['outcome'] = 'different bytes'
            try:
                x, y = json.loads(b), json.loads(a)
                row['semantic_note'] = dict(same_true_set=sorted(x.get('true', [])) == sorted(y.get('true', [])),
                                            same_cnf_sha256=x.get('cnf_sha256') == y.get('cnf_sha256'), keys=[sorted(x), sorted(y)])
            except ValueError:
                row['semantic_note'] = 'not JSON'
        rows.append(row)
        print(json.dumps(row), flush=True)
    from collections import Counter
    (OUT / 'run.json').write_text(json.dumps(dict(outcomes=dict(Counter(r['outcome'] for r in rows)), rows=rows), indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
