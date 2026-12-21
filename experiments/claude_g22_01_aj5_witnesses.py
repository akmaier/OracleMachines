"""G22-01: preserve what exists of AJ5's witnesses, starting with the three arm-exclusive sources and the 10.002 s call.
Inventory (every round x arm x source of AJ5's 624-row log, 1,248 calls): per call the roles source / witness with
  * now: whether a file for the role exists in SCRATCH (source: SCRATCH/x253/src/<id>.cnf; witness: any
    WORK/certs/<id>_<round>__<arm>.* left by AJ5) and its full sha256 when it does;
  * execution-time binding: what AJ5's receipt bound at execution (the source by X253's recorded sha256, which AJ5
    asserted before its first call; the witness by nothing -- AJ5's receipt keeps only the v11 replay outcome, and
    AJ5 deleted each witness right after replaying it (claude_aj5_hashseed_audit.py, the q.unlink() loop)).
Focus sources: the three decided by one arm only in every round (random3__200_12, random3__200_2 by v7k23r2;
shaped_hall__sat_345_2_2 by v7k23) and the 10.002 s call (round 2, v7k23r2, wphp__sinz_3_116). For these, every file
available now is deposited: a D21-14-style digest-only bundle (bare-digest member names, sorted, normalised headers,
gzip without name or time) plus a manifest (role, source id, round / arm receipts, full digest, size). The bundle is
then checked with D21-14's check() from its bytes, extracted to a temporary copy, and every member compared with X253's
recorded sha256 (x253-heldout13/j3/run.jsonl). Nothing is re-solved; no witness is regenerated.
Run from the repository root: python3 -m experiments.claude_g22_01_aj5_witnesses SCRATCH WORK
  (SCRATCH holds x253/src; WORK is AJ5's work directory, whose certs/ AJ5 used)
Written by Opus (Claude Opus 5.5) for todo.md task G22-01.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile
import tempfile

OUT = Path('experiments/results/g22-01-aj5-witnesses')
ARMS = ('v7k23r2', 'v7k23')
FOCUS = {'random3__200_12': 'decided by v7k23r2 only (every round)', 'random3__200_2': 'decided by v7k23r2 only (every round)',
         'shaped_hall__sat_345_2_2': 'decided by v7k23 only (every round)', 'wphp__sinz_3_116': 'the 10.002 s call (round 2, v7k23r2)'}


def main(scratch, work):
    import experiments.claude_d21_14_deposit_portability as D14
    S, W = Path(scratch), Path(work)
    x253 = {r['id']: r for r in map(json.loads, open('experiments/results/x253-heldout13/j3/run.jsonl'))}
    rows = [json.loads(l) for l in open('experiments/results/aj5-hashseed-audit/run.jsonl')]
    certs = W / 'certs'
    left = sorted(p.name for p in certs.iterdir()) if certs.is_dir() else []
    src_now = {}
    inv = []
    for r in rows:
        sid = r['id']
        if sid not in src_now:
            p = S / 'x253' / 'src' / f'{sid}.cnf'
            src_now[sid] = sha256(p.read_bytes()).hexdigest() if p.is_file() else None
        for a in ARMS:
            c = r[a]
            nm = f"{sid}_{r['round']}__{a}"
            wit = {q: sha256((certs / q).read_bytes()).hexdigest() for q in left if q.startswith(nm + '.')}
            inv.append(dict(round=r['round'], arm=a, source=sid, family=r['family'], truth=r['truth'], result=c['result'],
                            route=c.get('route'), cpu=c.get('cpu'), answer=c.get('answer'), replay=c.get('replay'),
                            source_role=dict(present_now=src_now[sid] is not None, sha256_now=src_now[sid],
                                             bound_at_execution=x253[sid]['sha256'],
                                             matches=src_now[sid] == x253[sid]['sha256']),
                            witness_role=dict(present_now=bool(wit), files_now=wit, bound_at_execution=None,
                                              note='receipt keeps the replay outcome only; AJ5 deleted the witness after replay')))
    # deposit for the focus sources: every file available now (the sources; no witness exists)
    members, manifest = [], []
    for sid, role in FOCUS.items():
        p = S / 'x253' / 'src' / f'{sid}.cnf'
        if not p.is_file():
            manifest.append(dict(source=sid, focus=role, role='source', present_now=False))
            continue
        data = p.read_bytes()
        h = sha256(data).hexdigest()
        rec = [dict(round=e['round'], arm=e['arm'], result=e['result'], route=e['route'], cpu=e['cpu'], answer=e['answer'], replay=e['replay'])
               for e in inv if e['source'] == sid]
        manifest.append(dict(source=sid, focus=role, role='source', sha256=h, size=len(data), x253_sha256=x253[sid]['sha256'],
                             truth=x253[sid]['truth'], witnesses_available=0, receipts=rec))
        members.append((h, data, {}))
    members.sort(key=lambda m: m[0])
    blob = D14.build(members)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'focus-sources.tar.gz').write_bytes(blob)
    bsha = sha256(blob).hexdigest()
    expected = {m['sha256']: m['size'] for m in manifest if 'sha256' in m}
    ok, why = D14.check((OUT / 'focus-sources.tar.gz').read_bytes(), expected, bsha)
    # extract on a copy and compare with X253's records
    with tempfile.TemporaryDirectory() as tmp:
        tf = tarfile.open(OUT / 'focus-sources.tar.gz', 'r:gz')
        tf.extractall(tmp, filter='data')
        tf.close()
        copy_check = {m['source']: sha256((Path(tmp) / m['sha256']).read_bytes()).hexdigest() == m['x253_sha256'] for m in manifest if 'sha256' in m}
    cnt = Counter((e['result'], e['witness_role']['present_now']) for e in inv)
    summ = dict(calls=len(inv), rows=len(rows), certified_calls=sum(e['result'] == 'certified' for e in inv),
                witness_files_present_now=sum(len(e['witness_role']['files_now']) for e in inv), leftover_files_in_certs=len(left),
                witnesses_bound_at_execution=0, sources_present_now=sum(v is not None for v in src_now.values()),
                sources_match_x253=sum(src_now[s] == x253[s]['sha256'] for s in src_now), sources=len(src_now),
                by_result_and_witness=sorted([list(k) + [v] for k, v in cnt.items()], key=str),
                deposit=dict(bundle='experiments/results/g22-01-aj5-witnesses/focus-sources.tar.gz', sha256=bsha, bytes=len(blob),
                             members=len(members), d21_14_check=ok, reason=why, extracted_copy_matches_x253=copy_check))
    (OUT / 'manifest.json').write_text(json.dumps(dict(bundle_sha256=bsha, members=manifest), indent=1) + '\n')
    (OUT / 'inventory.jsonl').write_text(''.join(json.dumps(e) + '\n' for e in inv))
    (OUT / 'summary.json').write_text(json.dumps(summ, indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
