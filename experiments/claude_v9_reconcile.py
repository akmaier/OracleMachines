"""V9: reconcile the seventeenth freeze (F114) with original-source proof coverage.

Rebuilt from saved artifacts only (one command, no route runs):
  * F114's manifest and run.jsonl, F106's run.jsonl (same 1,489 presentations);
  * the review's independent replays of both unions
    (cnf-opus-dec08-review/f106-replay.jsonl.gz, f114-replay.jsonl.gz);
  * the certificate sources F115 replays (F49, F53, F57, F74, F85, F94,
    F107, F113 certificate files; F45 / F77 RUP files; F38 / F35 re-checks),
    assigned per verdict by F115's own rule (split by the file holding the
    hash; r1_separator -> F77; cycle_repair_router -> F45 or F77 file;
    c3 / r6_parity -> F38; f7_states -> F35); the per-label counts must equal
    F115's accepted counts, and F115 must report 292 / 292 with 0 missing;
  * V1's strict separator checker result (27 / 27 F114 R1 tables accepted);
  * V2's charged-deadline outcomes for the 33 F111 sources.
One row per unique source (normalized sha256) with its alias list, truth,
F106 and F114 decision, step, CPU, fallback, review replay status, proof
source, replay outcome and deadline status. Unknowns are kept as rows.

Run from the repository root: python3 -m experiments.claude_v9_reconcile
Written by Opus (Claude Opus 5.5) for todo.md task V9.
"""
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path

RES = Path('experiments/results')
OUT = RES / 'claude-v9-reconcile'
SPLIT_FILES = (('F49', 'claude-f49-both-sides-certificates'), ('F53', 'claude-f53-seven-certificates'),
               ('F57', 'claude-f57-eight-certificates'), ('F74', 'claude-f74-collapse-certificates'),
               ('F85', 'claude-f85-class-certificates'), ('F94', 'claude-f94-new-certificates'),
               ('F107', 'claude-f107-family3-certificates'), ('F113', 'claude-f113-hard-certificates'))


def union_rows(path):
    out = {}
    for line in path.read_text().splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            out[(r['panel'], r['name'])] = r
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    f114 = union_rows(RES / 'claude-f114-union/run.jsonl')
    f106 = union_rows(RES / 'claude-f106-union/run.jsonl')
    review = {}
    for tag in ('f106', 'f114'):
        with gzip.open(RES / f'cnf-opus-dec08-review/{tag}-replay.jsonl.gz', 'rt') as fh:
            review[tag] = {(r['panel'], r['name']): r for r in map(json.loads, fh)}
    assert f114.keys() == f106.keys() == review['f114'].keys() == review['f106'].keys()
    f115 = json.loads((RES / 'claude-f115-certificate-replay/run.json').read_text())
    assert f115['checked'] == f115['accepted'] == 292 and not f115['missing'], f115
    v1 = json.loads((RES / 'claude-v1-separator-checker/run.json').read_text())['authentic']
    v2 = {r['name']: r['outcome'] for r in json.loads((RES / 'claude-v2-charged-proofs/run.json').read_text())['rows']
          if r['arm'] == 'split'}
    # Proof source per UNSAT direct verdict, by F115's rule.
    split_of = {}
    for label, path in SPLIT_FILES:
        for c in json.loads((RES / path / 'certificates.json').read_text()):
            if label == 'F74' and not c['name'].startswith('g9_'):
                continue
            split_of.setdefault(c['sha256'], label)
    rup = {}
    for label, path in (('F45', 'claude-f45-rup-proofs'), ('F77', 'claude-f77-certification-audit')):
        for f in sorted((RES / path).glob('*.rup')):
            panel, name = f.stem.split('__', 1)
            rup.setdefault((panel, name), (label, str(f)))
    label_count = Counter()

    def proof(key, r):
        if not r['new']:
            return None, None
        if r['truth']:
            return 'model', 'SAT model checked on every original clause by trial() (F114 run) and by the review replay'
        step = r['new_step']
        if step == 'f16_split':
            lab = split_of.get(r['sha256'])
            return lab, f'{lab} certificate (F111 compact checker for F113, F85/F17/F74 checkers otherwise)'
        if step in ('r1_separator', 'cycle_repair_router'):
            lab, path = rup.get(key, (None, None))
            want = 'F77' if step == 'r1_separator' else ('F45', 'F77')
            assert lab in (want if isinstance(want, tuple) else (want,)), (key, step, lab)
            return lab, f'RUP proof {path}, F45 checker'
        if step in ('c3', 'r6_parity', 'f3_mixed'):
            return 'F38', 'route certificate re-checked, source refuted by independent DPLL (F38)'
        if step == 'f7_states':
            return 'F35', 'forced weak lane rebuilt and refuted by independent DPLL (F35)'
        return None, f'no proof source for step {step}'

    by_sha = defaultdict(list)
    for key, r in f114.items():
        by_sha[r['sha256']].append(key)
    out_rows = []
    for sha, keys in by_sha.items():
        keys.sort()
        r, o = f114[keys[0]], f106[keys[0]]
        assert all(f114[k]['new'] == r['new'] and f114[k]['new_step'] == r['new_step'] for k in keys)
        lab, desc = proof(keys[0], r)
        if lab and not r['truth']:
            label_count[lab] += len(keys)
        rv = [review['f114'][k] for k in keys]
        row = dict(sha256=sha, aliases=[f'{p}/{n}' for p, n in keys], panel=keys[0][0], truth=r['truth'],
                   f106=o['new'], f106_step=o['new_step'], f114=r['new'], f114_step=r['new_step'],
                   f114_status=r['new_status'], f114_cpu=r['new_cpu'], fallback=r['fallback'],
                   review_replay=sorted({x['status'] for x in rv}),
                   review_within_budget=all(x.get('within') for x in rv) if r['new'] else None,
                   proof_source=lab, proof=desc,
                   replay_outcome=('accepted (F115)' if lab and not r['truth'] else
                                   'model checked' if r['new'] else 'none: undecided'),
                   route_within_deadline=bool(r['new'] and r['new_cpu'] <= 10),
                   proof_within_deadline=(v2.get(keys[0][1]) == 'certified') if keys[0][1] in v2 else
                   ('not measured (offline check)' if lab and not r['truth'] else None))
        out_rows.append(row)
    # F115's per-label accepted counts must match this assignment.
    f115_counts = {k.split('|')[0]: v for k, v in f115['by_label'].items() if k.endswith('|accepted')}
    assert dict(label_count) == f115_counts, (dict(label_count), f115_counts)
    s = Counter()
    for r in out_rows:
        v = 'SAT' if r['truth'] else 'UNSAT'
        cat = ('overlap' if r['f114'] and r['fallback'] else 'direct_only' if r['f114'] else
               'fallback_only' if r['fallback'] else 'unknown')
        s[f'unique|{v}|{cat}'] += 1
        s[f'stage|{r["f114_step"]}|{v}'] += bool(r['f114'])
        s['unique_sources'] += 1
        s['presentations'] += len(r['aliases'])
        s['f114_gained_vs_f106'] += r['f114'] and not r['f106']
        s['f114_lost_vs_f106'] += r['f106'] and not r['f114']
        s['review_replay_disagrees'] += (r['f114'] and r['review_replay'] != ['decided'])
        s[f'proof|{r["proof_source"]}'] += bool(r['f114'] and not r['truth'])
    summary = dict(sorted(s.items()))
    summary['v1_r1_tables_accepted'] = f"{v1['f114|new_accepts']} / {v1['f114|refutations']}"
    summary['f115_label_counts_match'] = True
    with open(OUT / 'rows.jsonl', 'w') as fh:
        for r in sorted(out_rows, key=lambda r: (r['panel'], r['aliases'])):
            fh.write(json.dumps(r) + '\n')
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
