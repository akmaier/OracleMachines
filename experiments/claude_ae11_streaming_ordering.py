"""AE11: streaming ordering detection -- X222.fast_detect fed only by the binary and long lines of the bytes (AD2's
selective read) -- so that the n = 140-160 UNSAT orderings certify within 10 s.

X222.fast_detect reads only the longest clauses (the n predecessor clauses) and the binary clauses (antisymmetry); the
~n^3 transitivity clauses are never needed for detection. Route:
  structure  two regex passes over the bytes: binary lines '^-?d+ -?d+ 0$' and lines of >= LONG bytes
  detect     X222.fast_detect on (long + binary) clauses
  cert       X192.cert_for (the ordering certificate: n and the literal matrix; oracle-cert-10 as the union writes it)
  replay     verifier v10 on the original bytes (read, index, and the full ordering check -- separately timed: the
             verifier's own cost, not the route's)
Inputs: X253's ordering__160_transformed / 160_renamed (the misses), AC5's generated n = 130 / 140 / 150 renamed and
transformed, X253's n = 52 renamed (control: below the long-line threshold), and AD2's restored-predecessor decoy
(an ordering principle again: must certify). Host load recorded (AD9).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ae11_streaming_ordering X253WORK AC5WORK AD2WORK WORK
Written by Opus (Claude Opus 5.5) for todo.md task AE11.
"""
import json
import os
from pathlib import Path
import re
import sys
import time

sys.path.insert(0, 'verifier')
OUT = Path('experiments/results/ae11-streaming-ordering')
BIN = re.compile(rb'^(-?\d+) (-?\d+) 0$', re.M)
LONG = 300


def route(raw):
    import experiments.claude_x192_ordering_kind as X192
    import experiments.claude_x222_ordering_index as X222
    t0 = time.process_time()
    bins = [(int(a), int(b)) for a, b in BIN.findall(raw)]
    longs = [tuple(map(int, ln.split()))[:-1] for ln in re.findall(rb'^[^\n]{%d,}$' % LONG, raw, re.M)]
    t1 = time.process_time()
    d = X222.fast_detect(longs + bins)
    t2 = time.process_time()
    cert = dict(X192.cert_for(d[0], d[1], raw), format='oracle-cert-10') if d else None
    t3 = time.process_time()
    return cert, dict(structure=round(t1 - t0, 3), detect=round(t2 - t1, 3), cert=round(t3 - t2, 3), bins=len(bins), longs=len(longs),
                      n=d[0] if d else None)


def main(x253work, ac5work, ad2work, work):
    import verify_certificate_v10 as V10
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(work)
    d.mkdir(parents=True, exist_ok=True)
    files = [Path(x253work) / 'src' / f'ordering__{i}.cnf' for i in ('160_transformed', '160_renamed', '52_renamed')]
    files += [Path(ac5work) / 'gen' / f'ord_{n}_{k}.cnf' for n in (130, 140, 150) for k in ('renamed', 'transformed')]
    files += [Path(ad2work) / 'decoy_155_restored.cnf']
    rows = []
    load0 = os.getloadavg()
    for f in files:
        t0 = time.process_time()
        raw = f.read_bytes()
        t_read = round(time.process_time() - t0, 3)
        cert, st = route(raw)
        row = dict(file=f.name, mb=round(len(raw) / 1e6, 1), read=t_read, **st)
        row['route_cpu'] = round(t_read + st['structure'] + st['detect'] + st['cert'], 3)
        row['detected'] = cert is not None
        if cert:
            nm = f.stem
            (d / f'{nm}.cnf').write_bytes(raw)
            (d / f'{nm}.cert.json').write_text(json.dumps(cert))
            t1 = time.process_time()
            ok, why = V10.verify(d / f'{nm}.cert.json')
            row['replay'] = 'ok' if ok else f'rejected {why}'
            row['replay_cpu'] = round(time.process_time() - t1, 3)
            for q in d.glob(f'{nm}.*'):
                q.unlink()
        rows.append(row)
        print(json.dumps(row), flush=True)
    s = dict(rows=rows, load=[load0, os.getloadavg()])
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:5])
