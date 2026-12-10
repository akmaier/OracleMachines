"""X21: census of W6's sources still open under one clock (X1's w6order).

For each of the 81 (W6 open, X1 w6order not certified): truth, size, family
alias, and recognizer evidence --
  pigeons    W84.pigeon_family size (all-positive-ish long clauses on disjoint variables)
  eo_groups  exactly-one groups (V96.groups)
  holes      V74's hole components from the dry pass (W102.dry) and its CPU
Then the explicit constructions where the alias names a generator family; the
generator's bytes must equal the source's bytes (else 'bytes differ'):
  wphp_sinz_k_n        W42.certificate (V62)
  wphp_totalizer_k_n   W93.certificate (V62; solver-free tree counter)
  wphp_adder_k_n       W112.certificate (V72; linear, solver-free)
  wphp_{bubble,commander,order,subset}_k_n
                       W78.certificate (generic UP-k-exclusive proof) when its
                       predicted size is at most 200,000 lines (W78_CAP)
  wphp_adder_sat_k_n   X6's matching model (SAT)
each certificate / model checked by the standalone verifier on the source's
bytes (in-process, CPU recorded). Sources still uncertified get V89 CDCL with a
60 CPU s slice. Output: one obstruction label per source with its evidence.

Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_x21_open_census W6DIR [PREVIOUS_LOG]
Written by Opus (Claude Opus 5.5) for todo.md task X21.
"""
from collections import Counter
import hashlib
import json
from math import comb
from pathlib import Path
import sys
import time

import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v93_cdcl_slice as V93
import experiments.claude_w6_cold_union as W6

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402
import verify_model as VM   # noqa: E402

OUT = Path('experiments/results/x21-open-census')
W78_CAP = 200_000         # v2: 2,000,000 made one verification take hours (W72: 309k lines ~ 3 h)


def explicit(name, text, d, sid):
    """Return (kind, raw, cert_or_model) for families with an explicit construction, or a reason string."""
    import experiments.claude_v62_encoded_capacity as V62
    import experiments.claude_v72_heldout_encodings as V72
    p = name.split('_')
    if p[0] != 'wphp' or len(p) < 4:
        return 'no construction'
    enc, k, n = p[1], int(p[-2]), int(p[-1])
    sat = p[2] == 'sat'
    if enc == 'sinz' and not sat:
        import experiments.claude_w42_sinz_proof as W42
        raw, cert, _ = W42.certificate(k, n)
    elif enc == 'totalizer' and not sat:
        import experiments.claude_w93_totalizer_up_tree as W93
        raw, cert, _ = W93.certificate(n, k)
    elif enc == 'adder' and not sat:
        import experiments.claude_w112_adder_linear as W112
        raw, cert, _, _ = W112.certificate(n, k)
    elif enc == 'adder' and sat:
        import experiments.claude_x6_sat_siblings as X6
        raw = V72.wphp(k, n, True, 'adder')
        model, why = X6.matching_model([tuple(c) for c in raw], {})
        if model is None:
            return f'matching declined: {why}'
        cert = ('model', model)
    elif enc in ('bubble', 'commander', 'order', 'subset') and not sat:
        import experiments.claude_w78_short_up_k as W78
        m = k * n + 1
        if W78.predicted(k, m) > W78_CAP:
            return f'W78 too large ({W78.predicted(k, m):,} lines)'
        raw, cert = W78.certificate(k, n, enc)
    else:
        return 'no construction'
    own = W6.dimacs([list(c) for c in raw]).encode()
    if own != text:
        return 'bytes differ'
    return cert


def main(w6dir):
    import experiments.claude_v96_parity_principle as V96
    import experiments.claude_w84_pigeon_orientation as W84
    import experiments.claude_w102_v62_open as W102
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'files'
    d.mkdir(exist_ok=True)
    x1 = [json.loads(l) for l in open('experiments/results/x1-one-clock/run.jsonl')]
    w6 = {json.loads(l)['id']: json.loads(l) for l in open('experiments/results/w6-cold-union/run.jsonl')}
    ids = [r['id'] for r in x1 if r['policy'] == 'w6order' and r['result'] != 'certified' and r['w6_status'] == 'open']
    prev = Path(sys.argv[2]) if len(sys.argv) > 2 else None   # resume: rows already printed by an earlier run
    rows = [json.loads(l) for l in prev.read_text().splitlines() if l.startswith('{"id"')] if prev else []
    done = {r['id'] for r in rows}
    for sid in [i for i in ids if i not in done]:
        src = w6[sid]
        al = src['aliases'][0]
        text = (Path(w6dir) / 'src' / f'{sid}.cnf').read_bytes()
        cnf = [tuple(c) for c in VM.read_dimacs(text)]
        row = dict(id=sid, truth=src['truth'], group=al['group'], name=al['name'], clauses=len(cnf),
                   vars=max(abs(l) for c in cnf for l in c), sha256=hashlib.sha256(text).hexdigest())
        row['pigeons'] = len(W84.pigeon_family(cnf))
        row['eo_groups'] = sum(1 for _ in V96.groups(cnf))
        try:
            row['dry_cpu'], row['holes'] = V93.run_slice(lambda: W102.dry(cnf), 30.0) or (None, None)
        except (V93.Slice, TimeoutError):
            row['dry_cpu'], row['holes'] = None, None
        t0 = time.process_time()
        try:
            e = explicit(al['name'], text, d, sid)
        except Exception as ex:
            e = f'construction error: {repr(ex)[:80]}'
        row['construction_cpu'] = round(time.process_time() - t0, 2)
        if isinstance(e, str):
            row['explicit'] = e
        else:
            (d / f'{sid}.cnf').write_bytes(text)
            h = hashlib.sha256(text).hexdigest()
            t0 = time.process_time()
            if isinstance(e, tuple):
                p = d / f'{sid}.model.json'
                p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=sorted(v for v, b in e[1].items() if b))))
                ok, why = VM.verify(p)
            else:
                p = d / f'{sid}.cert.json'
                p.write_text(json.dumps(dict(format='oracle-cert-1', cnf_sha256=h, **e)))
                ok, why = VC.verify(p)
            row.update(explicit='verified' if ok else f'rejected: {why}', verify_cpu=round(time.process_time() - t0, 2))
        if row['explicit'] != 'verified':
            t0 = time.process_time()
            try:
                r = V93.run_slice(lambda: V89.cdcl(cnf, Counter()), 60.0)
            except (V93.Slice, TimeoutError):
                r = None
            row['cdcl60'] = r[0] if r else 'budget'
            row['cdcl60_cpu'] = round(time.process_time() - t0, 2)
        within = row['explicit'] == 'verified' and row['construction_cpu'] + row['verify_cpu'] <= 10
        row['label'] = ('explicit construction (within 10 s)' if within else
                        'explicit construction (over 10 s)' if row['explicit'] == 'verified' else
                        'CDCL decides in 60 s' if row.get('cdcl60') in ('SAT', 'UNSAT') else
                        'open: structure recognized, no construction applies' if row['pigeons'] >= 3 or row['eo_groups'] >= 3 else
                        'open: no structure recognized')
        rows.append(row)
        print(json.dumps(row), flush=True)
    s = dict(n=len(rows), labels=dict(Counter(r['label'] for r in rows)),
             by_truth={t: dict(Counter(r['label'] for r in rows if str(r['truth']) == t)) for t in ('True', 'False')},
             explicit=dict(Counter(r['explicit'].split(':')[0] for r in rows)))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
