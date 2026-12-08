"""F60: certification audit of the tenth union (F59) by source hash.

For every UNSAT verdict in F59's run, find a certificate for the same source
(hash) and the same step:
  * f16_split: F49 (F43's 120), F53 (g = 7), F57 (g = 8) -- verdict 'accepted';
  * f7_states: F35 part a (weak lane rebuilt under the forced state and
    refuted by the independent DPLL);
  * c3 / r6_parity: F38 (route certificate re-checked, source refuted by DPLL);
  * cycle_repair_router: F45 (RUP proof accepted by the independent checker);
  * r1_separator: R1's refutation table is replayed inside the route but no
    per-input artifact is saved; here each such source gets a RUP proof from
    F45's prover, accepted by F45's checker (same code path as F45).
Hashes: each certificate source's hash is taken from the union run it was
made on (F29 for F35/F38/F45, F43 for F49, F50 for F53, F55 for F57) and must
equal F59's hash for the same (panel, name). Any UNSAT verdict without a
matching certificate is listed.

Run from the repository root: python3 -m experiments.claude_f60_certification_audit
Written by Opus (Claude Opus 5.5) for todo.md task F60.
"""
from collections import Counter
import json
from pathlib import Path

import experiments.claude_f45_rup_proofs as F45
import experiments.claude_f59_union as F59
import experiments.cnf_two_center_router as R

OUT = Path('experiments/results/claude-f60-certification-audit')
RES = Path('experiments/results')


def union_rows(path):
    t = path.read_text()
    rows = {}
    for line in t.splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            rows[(r['panel'], r['name'])] = r
    return rows


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    f59 = union_rows(RES / 'claude-f59-union/run.jsonl')
    assert len(f59) == 1129
    f29 = union_rows(RES / 'claude-f29-union/run.jsonl')
    f43 = union_rows(RES / 'claude-f43-union/run.jsonl')
    f50 = union_rows(RES / 'claude-f50-seven-in-dispatcher/run.jsonl')
    f55 = union_rows(RES / 'claude-f55-eight-in-dispatcher/run.jsonl')
    certs = {}                                    # (sha, step) -> source of the certificate

    def add(rows, src_rows, step, label, ok):
        for r in rows:
            key = (r.get('panel'), r['name'])
            if ok(r) and key in src_rows:
                certs[(src_rows[key]['sha256'], step)] = label

    load = lambda n: json.loads((RES / n / 'run.json').read_text())['rows']
    add(load('claude-f49-both-sides-certificates'), f43, 'f16_split', 'F49', lambda r: r['verdict'] == 'accepted')
    add([dict(r, panel='seven_groups') for r in load('claude-f53-seven-certificates')], f50, 'f16_split', 'F53',
        lambda r: r['verdict'] == 'accepted')
    add([dict(r, panel='eight_groups') for r in load('claude-f57-eight-certificates')], f55, 'f16_split', 'F57',
        lambda r: r['verdict'] == 'accepted')
    add(load('claude-f35-replay-forced'), f29, 'f7_states', 'F35',
        lambda r: r['part'] == 'a' and r['verdict'] in ('refuted', 'refuted_empty_clause'))
    for step in ('c3', 'r6_parity'):
        add(load('claude-f38-replay-front'), f29, step, 'F38',
            lambda r, step=step: r['step'] == step and r.get('route_certificate') == 'checked'
            and r['source_dpll'] == 'refuted')
    add(load('claude-f45-rup-proofs'), f29, 'cycle_repair_router', 'F45', lambda r: r['verdict'] == 'accepted')

    inputs = {(x['panel'], x['name']): x for x in F59.inputs()}
    s, rows, uncovered = Counter(), [], []
    for key, r in f59.items():
        if not r['new'] or r['truth']:
            continue
        x = inputs[key]
        assert x['sha256'] == r['sha256']
        label = certs.get((r['sha256'], r['new_step']))
        row = dict(panel=key[0], name=key[1], step=r['new_step'], certificate=label)
        if label is None and r['new_step'] == 'r1_separator':
            cnf = [tuple(c) for c in R.physical_normalize(tuple(map(tuple, x['raw'])), Counter())]
            proof = F45.prove(cnf)
            ok, why = F45.check(cnf, proof) if proof is not None else (False, 'prover found a model')
            row.update(certificate='F60 RUP' if ok else None, rup=why, proof_clauses=len(proof or []))
            if ok:
                (OUT / f'{key[0]}__{key[1]}.rup').write_text(
                    '\n'.join(' '.join(map(str, c + (0,))) for c in proof) + '\n')
        s[f"{r['new_step']}|{row['certificate']}"] += 1
        if row['certificate'] is None:
            uncovered.append(row)
        rows.append(row)
    summary = dict(unsat_verdicts=len(rows), certified=sum(r['certificate'] is not None for r in rows),
                   by_step=dict(sorted(s.items())), uncovered=uncovered)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
