"""W108: proof sharing in stored cold certificates.

W103 found V74 emitting a full proof on every one of 64 identical holes
(262k lines, 18 s to verify). Here: every capacity_hall certificate that
W31's cold run stored (W6 / W24 work dirs, certs_w31) is scanned; holes
with the verifier's same canonical form, capacity and counter as an
earlier proof-carrying hole get a `ref` instead of their proof (W98's
dedupe); both versions are verified by the standalone verifier and timed.

Run from the repository root: python3 -m experiments.claude_w108_stored_sharing W6WORKDIR W24WORKDIR
Written by Opus (Claude Opus 5.5) for todo.md task W108.
"""
import json
from pathlib import Path
import shutil
import sys
import time

import experiments.claude_w98_unflip as W98

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402

OUT = Path('experiments/results/w108-stored-sharing')


def timed(p):
    t0 = time.process_time()
    ok, why = VC.verify(p)
    return ok, why, round(time.process_time() - t0, 3)


def main(*dirs):
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = OUT / 'shared'
    tmp.mkdir(exist_ok=True)
    rows = []
    for wd in dirs:
        for p in sorted((Path(wd) / 'certs_w31').glob('*.cert.json')):
            c = json.loads(p.read_text())
            if c.get('kind') != 'capacity_hall':
                continue
            holes = c['holes']
            proofs = sum('proof' in h for h in holes)
            shared = W98.dedupe([dict(h) for h in holes])
            after = sum('proof' in h for h in shared)
            row = dict(dir=Path(wd).name, cert=p.name, holes=len(holes), proofs_before=proofs, proofs_after=after,
                       lines_before=sum(len(h.get('proof', [])) for h in holes),
                       lines_after=sum(len(h.get('proof', [])) for h in shared), bytes_before=p.stat().st_size)
            if after < proofs:
                base = p.name[:-len('.cert.json')]
                q = tmp / p.name
                shutil.copy(p.with_name(base + '.cnf'), tmp / (base + '.cnf'))
                q.write_text(json.dumps(dict(c, holes=shared)))
                row['bytes_after'] = q.stat().st_size
                row['ok_before'], _, row['cpu_before'] = timed(p)
                row['ok_after'], row['reason_after'], row['cpu_after'] = timed(q)
                q.unlink()
                (tmp / (base + '.cnf')).unlink()
            rows.append(row)
    dup = [r for r in rows if r['proofs_after'] < r['proofs_before']]
    s = dict(capacity_certificates=len(rows), with_duplicates=len(dup),
             lines_before=sum(r['lines_before'] for r in dup), lines_after=sum(r['lines_after'] for r in dup),
             bytes_before=sum(r['bytes_before'] for r in dup), bytes_after=sum(r.get('bytes_after', 0) for r in dup),
             cpu_before=round(sum(r['cpu_before'] for r in dup), 1), cpu_after=round(sum(r['cpu_after'] for r in dup), 1),
             all_verified_after=all(r['ok_after'] for r in dup), all_verified_before=all(r['ok_before'] for r in dup))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
