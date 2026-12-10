"""W102: why V62's open W6 sources stay open.

17 V62 sources of W6's panel (weak PHP under Sinz / totalizer, k = 2..5,
n = 32 / 64; subset and a scheduling instance) remain uncertified by every
cold route (W31, W101). Per source, in-process:
  dry      V74's hole finding alone (W26's recording pass, no capacity
           search): CPU and number of hole components
  route    V81.route (V74 with V81's fast capacity, then V68's fallback),
           in a 60 s slice: decided?, CPU
  explicit for Sinz / totalizer, the family's explicit certificate (W42 /
           W43) for the same instance; the DIMACS text must equal the
           source file's bytes; standalone verification CPU
The 10 s budget is the cold protocol's; the 60 s slice shows how far off
the route is.

Run from the repository root: python3 -m experiments.claude_w102_v62_open W6WORKDIR
Written by Opus (Claude Opus 5.5) for todo.md task W102.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import time

import experiments.claude_v74_single_clause_holes as V74
import experiments.claude_v81_fast_capacity as V81
import experiments.claude_v93_cdcl_slice as V93
import experiments.claude_w6_cold_union as W6
import experiments.claude_w26_refine_guard as W26

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402
import verify_model as VM   # noqa: E402

OUT = Path('experiments/results/w102-v62-open')


def dry(cnf):
    comps = []
    ns = dict(V74.__dict__)
    ns['_w26_record'] = lambda vs, local: comps.append(len(vs)) if local and len(vs) >= 2 else None
    ns['capacity'] = lambda local, vs, work: None
    exec(compile(W26.recording_find_pass(), V74.__file__, 'exec'), ns)
    t0 = time.process_time()
    ns['find_pass'](cnf, Counter())
    return round(time.process_time() - t0, 2), len(comps)


def main(wd):
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'certs'
    d.mkdir(exist_ok=True)
    w31 = [json.loads(l) for l in open('experiments/results/w31-v85-cold-union/run.jsonl')]
    srcs = [x for x in w31 if x['panel'] == 'w6' and x['status'] != 'certified' and x['aliases'][0]['group'] == 'v62']
    rows = []
    for x in srcs:
        name = x['aliases'][0]['name']
        text = (Path(wd) / 'src' / f'{x["id"]}.cnf').read_bytes()
        cnf = [tuple(c) for c in VM.read_dimacs(text)]
        row = dict(id=x['id'], name=name, clauses=len(cnf))
        row['dry_cpu'], row['components'] = dry(cnf)
        t0 = time.process_time()
        try:
            res = V93.run_slice(lambda: V81.route(cnf, Counter()), 60.0)
        except V93.Slice:
            res = None
        row['route_decided'] = res is not None and res[0] is False
        row['route_cpu'] = round(time.process_time() - t0, 2)
        parts = name.split('_')
        enc, k, n = parts[1], int(parts[-2]), int(parts[-1])
        if parts[0] == 'wphp' and enc in ('sinz', 'totalizer'):
            if enc == 'sinz':
                import experiments.claude_w42_sinz_proof as W42
                raw, cert, lines = W42.certificate(k, n)
            else:
                import experiments.claude_w43_totalizer_proof as W43
                raw, cert, lines = W43.certificate(k, n)
            own = W6.dimacs([list(c) for c in raw]).encode()
            row['same_bytes'] = own == text
            p = d / f'{x["id"]}.cert.json'
            (d / f'{x["id"]}.cnf').write_bytes(text)
            p.write_text(json.dumps(dict(format='oracle-cert-1', cnf_sha256=hashlib.sha256(text).hexdigest(), **cert)))
            t0 = time.process_time()
            ok, why = VC.verify(p)
            row.update(explicit_lines=lines, explicit_verified=ok, explicit_reason=why,
                       explicit_verify_cpu=round(time.process_time() - t0, 2))
        rows.append(row)
        print(json.dumps(row), flush=True)
    s = dict(n=len(rows), route_decided_60s=sum(r['route_decided'] for r in rows),
             route_within_10s=sum(r['route_decided'] and r['route_cpu'] <= 10 for r in rows),
             explicit_verified=sum(bool(r.get('explicit_verified')) for r in rows),
             explicit_within_10s=sum(bool(r.get('explicit_verified')) and r['explicit_verify_cpu'] <= 10 for r in rows),
             explicit_total=sum('explicit_verified' in r for r in rows))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
