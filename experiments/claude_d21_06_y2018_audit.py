"""D21-06: audit the D21-05 deposit from tracked files only (run in a clean checkout; no archive/, no scratch).
Receipts: experiments/results/y20-18-c7-union/run.json (the original 200 rows: result, answer, replay verdict, truth).
Sample identity: the noon manifest (cnf-opus-dec20-c7-audit/audit.json, original_sample_sha256_via_manifest), joined by
ID; each deposited source must hash to the manifest's sha256 (the original hash) and each witness's cnf_sha256 must equal
it.
Bundle: members extracted only if regular, named by a bare 64-hex digest, unrepeated, listed in index.json with the same
size, and hashing to their name.
Check per ID: the source and witness (and rup sidecar) materialised under one tag in a fresh directory and checked by the
receipt's own checker kind -- verifier v11 for cert.json, verify_model for model.json -- in a separate process (the
x207 replay command lines). Compared with the receipt: answer (True = SAT model, False = UNSAT certificate), recorded
replay verdict, recorded truth. Missing objects give a per-ID 'missing' row; no time is measured or reported.
Controls (from deposited bytes): damaged input (one bit flipped in a SAT source and in an UNSAT source: the checker must
reject, since models are checked against the bytes and certificates carry cnf_sha256); swapped witness (an UNSAT
certificate placed with another UNSAT source; a SAT model placed with another SAT source).
Run from the repository root of a clean checkout: python3 -m experiments.claude_d21_06_y2018_audit
Written by Opus (Claude Opus 5.5) for todo.md task D21-06.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile

DEP = Path('experiments/results/d21-05-y2018-deposit')
RUN = Path('experiments/results/y20-18-c7-union/run.json')
AUDIT = Path('experiments/results/cnf-opus-dec20-c7-audit/audit.json')
OUT = Path('experiments/results/d21-06-y2018-audit')
HEX = re.compile(r'[0-9a-f]{64}')
MODEL = 'import sys; sys.path.insert(0, "verifier"); import verify_model as VM; ok, why = VM.verify(sys.argv[1]); print(why); sys.exit(0 if ok else 1)'


def check(d, tag, kind):
    if kind == 'cert':
        pr = subprocess.run([sys.executable, 'verifier/verify_certificate_v11.py', str(d / f'{tag}.cert.json')], capture_output=True, text=True)
    else:
        pr = subprocess.run([sys.executable, '-c', MODEL, str(d / f'{tag}.model.json')], capture_output=True, text=True)
    out = (pr.stdout.strip() or pr.stderr.strip()).splitlines()
    return pr.returncode == 0, (out[-1] if out else '')[-140:]


def extract(objs):
    idx = json.loads((DEP / 'index.json').read_bytes())
    sizes = {f['sha256']: f['size'] for e in idx['ids'] for f in e['files'].values() if f['location'] == 'bundle'}
    seen = set()
    with tarfile.open(DEP / 'objects.tar.gz', 'r:gz') as tf:
        for m in tf.getmembers():
            if not m.isreg() or not HEX.fullmatch(m.name) or m.name in seen or sizes.get(m.name) != m.size:
                raise ValueError(f'bad member {m.name!r}')
            b = tf.extractfile(m).read()
            if sha256(b).hexdigest() != m.name:
                raise ValueError(f'member {m.name} does not hash to its name')
            seen.add(m.name)
            (objs / m.name).write_bytes(b)
    if seen != set(sizes):
        raise ValueError('bundle and index differ')
    return idx


def main():
    assert sha256((DEP / 'objects.tar.gz').read_bytes()).hexdigest() == json.loads((DEP / 'index.json').read_bytes())['summary']['bundle']['sha256']
    rec = {r['id']: r for r in json.loads(RUN.read_bytes())['rows']}
    man = json.loads(AUDIT.read_bytes())['original_sample_sha256_via_manifest']
    assert set(rec) == set(man) and len(rec) == 200
    rows, ctl = [], {}
    with tempfile.TemporaryDirectory() as work:
        work = Path(work)
        objs = work / 'objects'
        objs.mkdir()
        idx = extract(objs)
        by_id = {e['id']: e for e in idx['ids']}
        assert set(by_id) == set(rec)

        def mat(d, tag, files):
            for role, f in files.items():
                (d / f'{tag}.{role}').write_bytes((objs / f['sha256']).read_bytes())

        for i in sorted(rec):
            r, e = rec[i], by_id[i]
            row = dict(id=i, name=r.get('name'), truth=r.get('truth'), recorded_result=r['result'], recorded_answer=r.get('answer'),
                       recorded_replay=r.get('replay'), original_sha256=man[i])
            kind = 'model' if 'model.json' in e['files'] else ('cert' if 'cert.json' in e['files'] else None)
            if kind is None or 'cnf' not in e['files']:
                row.update(status='missing', missing=e['unavailable'] or ['witness'])
                rows.append(row)
                continue
            src_ok = e['files']['cnf']['sha256'] == man[i]
            wit = json.loads((objs / e['files'][f'{kind}.json']['sha256']).read_bytes())
            d = work / f'u_{i}'
            d.mkdir()
            mat(d, i, e['files'])
            ok, why = check(d, i, kind)
            ans = kind == 'model'
            row.update(witness=kind, source_is_original=src_ok, witness_cnf_is_original=wit.get('cnf_sha256') == man[i],
                       checker_accepts=ok, checker_out=why, answer_matches_receipt=ans == r.get('answer'),
                       answer_matches_truth=ans == r.get('truth'), replay_matches_receipt=f"{kind}:{'ok' if ok else 'FAIL'}" == r.get('replay'))
            row['status'] = 'agrees' if all((src_ok, row['witness_cnf_is_original'], ok, row['answer_matches_receipt'],
                                             row['answer_matches_truth'], row['replay_matches_receipt'])) else 'DISAGREES'
            rows.append(row)

        sat = [i for i in sorted(rec) if by_id[i]['files'].get('model.json')]
        uns = [i for i in sorted(rec) if by_id[i]['files'].get('cert.json')]
        for label, ids, kind in (('SAT', sat, 'model'), ('UNSAT', uns, 'cert')):
            # damaged input: one bit flipped in the source
            i = ids[0]
            d = work / f'dmg_{label}'
            d.mkdir()
            mat(d, i, by_id[i]['files'])
            b = bytearray((d / f'{i}.cnf').read_bytes())
            pos = next(k for k in range(len(b) // 2, len(b)) if chr(b[k]).isdigit() and b[k] not in b'0')
            b[pos] = ord('9') if b[pos] != ord('9') else ord('8')
            (d / f'{i}.cnf').write_bytes(bytes(b))
            ok, why = check(d, i, kind)
            ctl[f'damaged input ({label}, {i})'] = dict(accepted=ok, checker_out=why)
            # swapped witness: this ID's witness with another ID's source of the same truth
            j = ids[1]
            d = work / f'swap_{label}'
            d.mkdir()
            mat(d, i, {k: v for k, v in by_id[i]['files'].items() if k != 'cnf'})
            (d / f'{i}.cnf').write_bytes((objs / by_id[j]['files']['cnf']['sha256']).read_bytes())
            ok, why = check(d, i, kind)
            ctl[f'swapped witness ({label}: {i} witness, {j} source)'] = dict(accepted=ok, checker_out=why)

    st = Counter(r['status'] for r in rows)
    split = {t: dict(Counter(r['status'] for r in rows if r['truth'] is t)) for t in (True, False)}
    out = dict(ids=len(rows), status=dict(st), by_truth={'SAT': split[True], 'UNSAT': split[False]},
               checker_accepts=sum(bool(r.get('checker_accepts')) for r in rows),
               disagreements=[r for r in rows if r['status'] == 'DISAGREES'], missing=[r for r in rows if r['status'] == 'missing'],
               controls=ctl, controls_all_rejected=all(v['accepted'] is False for v in ctl.values()), rows=rows)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'run.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps({k: v for k, v in out.items() if k != 'rows'}, indent=1))


if __name__ == '__main__':
    main()
