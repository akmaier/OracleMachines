"""K20-21: does R19-08's Skyscraper n = 9 flip (T19-24: true-clue member 4779d39e certified at 9.52 s; D20-10: that rerun
wrote into the original directory) reproduce with a separate directory and per-call load? FROZEN HERE BEFORE THE RUN.
Sources: R19-08's four n = 9 members (experiments/results/r19-08-skyscrapers9/manifest.json; bytes in SCRATCH/r1908/src,
sha256 checked against the manifest). v7k23 via AE6.call (10 s clock), three calls per member, order rotated, in a NEW
work directory WORK; replay by v11 / verify_model with checker CPU (K20-22's helper); per call: load before, result,
route, worker CPU, checker CPU, total, and the witness's sha256 (copied content-addressed to ARCHIVE/objects).
Compared with R19-08 (December 19) and T19-24's rerun (December 20, 03:37).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_k20_21_r1908_fresh SCRATCH WORK ARCHIVE
Written by Opus (Claude Opus 5.5) for todo.md task K20-21.
"""
import hashlib
import json
from pathlib import Path
import shutil
import sys

OUT = Path('experiments/results/k20-21-r1908-fresh')


def main(scratch, work, archive):
    sys.path.insert(0, 'verifier')
    import experiments.claude_k20_22_replay_cpu as K22
    S, work = Path(scratch), Path(work)
    work.mkdir(parents=True, exist_ok=True)
    objs = Path(archive) / 'objects'
    objs.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    man = json.loads(Path('experiments/results/r19-08-skyscrapers9/manifest.json').read_text())
    orig = {r['name']: r for r in map(json.loads, open('experiments/results/r19-08-skyscrapers9/eval.jsonl'))}
    t24 = {r['name']: r for r in map(json.loads, open('experiments/results/t19-24-quiet/r19-08/eval.jsonl'))}
    rows = []
    for j in range(3):
        for m in (man[j % len(man):] + man[:j % len(man)]):
            src = S / 'r1908' / 'src' / f"{m['name']}.cnf"
            assert hashlib.sha256(src.read_bytes()).hexdigest() == m['sha256'], m['name']
            tag = f"{m['name']}_{j}"
            r = K22.call('experiments.claude_x257_cdcl_first', src, work, tag)
            wit = next((work / f'{tag}.{k}' for k in ('cert.json', 'model.json') if (work / f'{tag}.{k}').exists()), None)
            if wit is not None and r['result'] == 'certified':
                h = hashlib.sha256(wit.read_bytes()).hexdigest()
                if not (objs / h).exists():
                    shutil.copyfile(wit, objs / h)
                r['witness_sha256'] = h
            rows.append(dict(name=m['name'], kind=m.get('kind'), truth=m.get('truth'), run=j, **r,
                             r19_08=dict(result=orig[m['name']]['result'], cpu=orig[m['name']]['cpu']),
                             t19_24=dict(result=t24[m['name']]['result'], cpu=t24[m['name']]['cpu'])))
            print(json.dumps(rows[-1]), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows), indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:4])
