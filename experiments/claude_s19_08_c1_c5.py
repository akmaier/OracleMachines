"""S19-08: witnesses for AC16's C1 and C5 decisions (D17-P13-C recorded them as without a witness object).
  C5: AC4's M.decide(rec) returns ('SAT', model) or ('UNSAT', lines) in the input's literals -- AC16.decide only
      passes them to M.check -- so the witness is taken from M.decide directly.
  C1: AA16.decide returns RUP lines for UNSAT; for SAT it builds the model internally and returns only its check, so
      the model is rebuilt here exactly as AA16.decide builds it (AA5.direct('table', s, t, R), walking the links back
      from the smallest reachable non-R end state).
For the first and last source in hash order per verdict in each cell (sources from AC16.items; W6 not needed for these
cells), the witness is written beside the original bytes and checked by verify_model / v11 in a separate process.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_s19_08_c1_c5 SCRATCH WORK
Written by Opus (Claude Opus 5.5) for todo.md task S19-08.
"""
import hashlib
import json
from pathlib import Path
import sys

OUT = Path('experiments/results/s19-08-c1-c5')


def c1_model(s, t, R):
    import experiments.claude_aa5_reachable_table as AA5
    cnf, x, c, S, links, props, _ = AA5.direct('table', s, t, R)
    w = min(S[-1] - set(R))
    model = {}
    for j in range(t, 0, -1):
        v, e, val = links[j][w]
        model.update(val)
        model[c(j)] = bool(e)
        w = v
    for b in range(s):
        model.setdefault(x(0, b), False)
    return model


def main(scratch, work):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import experiments.claude_aa16_fixed_scheme as AA16
    import experiments.claude_ac16_ordered_cells as AC16
    import experiments.claude_ac4_mixed_chain as M
    from experiments.claude_r19_batch1 import v11, vm
    scratch, work = Path(scratch), Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    led = {json.loads(l)['id']: json.loads(l) for l in open('experiments/results/ac16-ordered-cells/run.jsonl')}
    its = {sid: (path, hx) for sid, path, hx, _ in AC16.items(scratch / 'w6') if sid in led and led[sid]['cell'] in ('C1', 'C5')}
    out = []
    for cell in ('C1', 'C5'):
        for v in ('SAT', 'UNSAT'):
            g = []
            for sid, (path, hx) in its.items():
                if led[sid]['cell'] == cell and led[sid].get('verdict') == v:
                    raw = Path(path).read_bytes() if path else bytes.fromhex(hx)
                    g.append((hashlib.sha256(raw).hexdigest(), sid, raw))
            g.sort()
            for h, sid, raw in ([g[0], g[-1]] if len(g) > 1 else g):
                cnf = [tuple(c) for c in VM.read_dimacs(raw)]
                rec = AC16.tests(cnf, raw)[cell]()
                if cell == 'C5':
                    vv, ev = M.decide(rec)
                    model, lines = (ev, None) if vv == 'SAT' else (None, ev)
                else:
                    s, t, R = rec
                    vv, ev, *_ = AA16.decide(s, t, R)
                    model, lines = (c1_model(s, t, R), None) if vv == 'SAT' else (None, ev)
                nm = sid.replace(':', '_')
                (work / f'{nm}.cnf').write_bytes(raw)
                if vv == 'SAT':
                    (work / f'{nm}.model.json').write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=sorted(x for x, b in model.items() if b))))
                    chk, w = vm(work / f'{nm}.model.json'), 'model'
                else:
                    (work / f'{nm}.rup').write_text(''.join(' '.join(map(str, c)) + ' 0\n' for c in lines))
                    (work / f'{nm}.cert.json').write_text(json.dumps(dict(format='oracle-cert-1', cnf_sha256=h, kind='rup', proof=f'{nm}.rup')))
                    chk, w = v11(work / f'{nm}.cert.json'), f'rup ({len(lines)} lines)'
                out.append(dict(cell=cell, verdict=vv, id=sid, sha256=h, witness=w, **chk))
                print(json.dumps(out[-1]), flush=True)
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
