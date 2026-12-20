"""D20-15: inventory of the 200 Y20-18 calls and, separately, the ten targeted W20 calls (W20 correction), starting with
02780; the sample is defined by the noon review's manifest (experiments/results/cnf-opus-dec20-c7-audit/audit.json,
original_sample_sha256_via_manifest: 200 IDs -> source sha256). Read-only.
Y20-18 (experiments/results/y20-18-c7-union/run.json rows; work directory SCRATCH/y2018, files <id>.*): per call the
recorded result / route / worker CPU / load / replay verdict; the surviving source copy (sha256 vs the manifest), the
witness (cert.json / model.json) with its sha256 and cnf_sha256, any proof sidecar; checker output = the recorded replay
verdict; checker time = not recorded (x207's replay returns the verdict only). Present files copied content-addressed to
ARCHIVE/objects/ (untracked).
W20 targeted (experiments/results/w20-correction-c7/run.json, rows + rows_z3_only): recorded fields only; their
witnesses were written to a temporary directory that no longer exists (no file of that run is found under SCRATCH: the
files named after those IDs there belong to other runs -- AI5 (Dec 17), V20-12, W20-02, W20-19, Y20-18, Y20-21 -- and are
listed as such, not as the targeted calls' witnesses). A new execution is not substituted.
Run from the repository root: python3 -m experiments.claude_d20_15_c7_calls SCRATCH ARCHIVE
Written by Opus (Claude Opus 5.5) for todo.md task D20-15.
"""
import hashlib
import json
from pathlib import Path
import shutil
import sys

OUT = Path('experiments/results/d20-15-c7-calls')


def main(scratch, archive):
    S = Path(scratch)
    objs = Path(archive) / 'objects'
    objs.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    man = json.loads(Path('experiments/results/cnf-opus-dec20-c7-audit/audit.json').read_text())['original_sample_sha256_via_manifest']
    y = json.loads(Path('experiments/results/y20-18-c7-union/run.json').read_text())['rows']
    rows = []
    for r in sorted(y, key=lambda r: (r['id'] != '02780', r['id'])):
        sid = r['id']
        files = {}
        for p in sorted((S / 'y2018').glob(f'{sid}.*')):
            b = p.read_bytes()
            h = hashlib.sha256(b).hexdigest()
            files[p.name[len(sid) + 1:]] = dict(size=len(b), sha256=h)
            if not (objs / h).exists():
                shutil.copyfile(p, objs / h)
        wit = next((k for k in ('cert.json', 'model.json') if k in files), None)
        w = json.loads((S / 'y2018' / f'{sid}.{wit}').read_text()) if wit and files[wit]['size'] else {}
        side = w.get('proof') if isinstance(w.get('proof'), str) else None
        missing = ['checker time (not recorded)']
        if r['result'] == 'certified':
            if 'cnf' not in files:
                missing.append('source copy')
            if not wit:
                missing.append('witness')
            if side and not (S / 'y2018' / side).exists():
                missing.append(f'proof sidecar {side}')
        rows.append(dict(id=sid, manifest_sha256=man.get(sid), recorded=dict(result=r['result'], route=r.get('route'), cpu=r.get('cpu'),
                                                                               load=r.get('load'), checker_output=r.get('replay')),
                         files=files, source_matches_manifest=files.get('cnf', {}).get('sha256') == man.get(sid) if 'cnf' in files else None,
                         witness_cnf_matches=(w.get('cnf_sha256') == man.get(sid)) if w else None, missing=missing))
    tg = json.loads(Path('experiments/results/w20-correction-c7/run.json').read_text())
    trows = []
    for grp in ('rows', 'rows_z3_only'):
        for sid, r in tg[grp].items():
            other = sorted(str(p.relative_to(S)) for p in S.glob(f'*/**/*{sid}*.cert.json'))[:8] + sorted(str(p.relative_to(S)) for p in S.glob(f'*/**/*{sid}*.model.json'))[:4]
            trows.append(dict(id=sid, group=grp, manifest_sha256=man.get(sid), recorded=dict(result=r['result'], route=r['route'], cpu=r['cpu'], checker_output=r.get('replay')),
                              note=tg['note'], witness='missing (temporary directory, not retained)', source_copy='missing (same)',
                              files_of_other_runs_with_this_id=other, missing=['witness', 'source copy', 'per-call load', 'checker time']))
    from collections import Counter
    summ = dict(y20_18=dict(calls=len(rows), recorded=dict(Counter(r['recorded']['result'] for r in rows)),
                            certified_with_source_and_witness=sum(1 for r in rows if r['recorded']['result'] == 'certified' and len(r['missing']) == 1),
                            source_mismatch=[r['id'] for r in rows if r['source_matches_manifest'] is False],
                            witness_mismatch=[r['id'] for r in rows if r['witness_cnf_matches'] is False],
                            incomplete=[(r['id'], r['missing']) for r in rows if r['recorded']['result'] == 'certified' and len(r['missing']) > 1]),
                w20_targeted=dict(calls=len(trows), certified=sum(r['recorded']['result'] == 'certified' for r in trows), witnesses_surviving=0))
    (OUT / 'inventory.json').write_text(json.dumps(dict(summary=summ, y20_18=rows, w20_targeted=trows), indent=1))
    print(json.dumps(summ, indent=1))
    for r in rows[:1]:
        print(json.dumps(r, indent=1))
    print(json.dumps([t for t in trows if t['id'] == '02780'], indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
