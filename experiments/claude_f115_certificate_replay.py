"""F115: one-command replay of every UNSAT certificate of the seventeenth union (F114).

As F108 (F106), plus F113's compact certificates (F111's checker) for F114's
three new split refutations f3d_g8_7, 23 and 25.

F108's description: as F94 (F93), plus F107's class-representative
certificates for family 3 and f2_g7_29.

F87's description:

As F82 (twelfth union), plus family 2: its split refutations use F85's
class-representative certificates (F85's checker).

Loads the saved certificates and checks each against F114's source with the
same hash, printing one line per step:
  * split, g = 2-6 / 7 / 8: F49 / F53 / F57 certificates.json, F17's check
    under F42.both_sides();
  * split, g = 9: F74 certificates.json, F74's check (pruned + collapsed);
  * cycle-repair router: F45's saved RUP proofs, F45's checker;
  * r1_separator: F77's saved RUP proofs, F45's checker;
  * c3 / r6_parity: F38's checks re-run (route certificate re-checked;
    source refuted by the independent DPLL);
  * f7_states: F35's check re-run (forced weak lane rebuilt and refuted by
    the independent DPLL).
Every UNSAT verdict of F114 must be matched by an accepted check. Verdicts are
keyed by (panel, name): two pairs of selector inputs have identical sources
(same hash), and a check of a source covers every verdict with that hash and
step.

Run from the repository root: python3 -m experiments.claude_f115_certificate_replay
Written by Opus (Claude Opus 5.5) for todo.md task F115.
"""
from collections import Counter
import json
from pathlib import Path
from time import process_time

import experiments.claude_f17_split_certificates as C17
import experiments.claude_f42_pinned_anchor as F42
import experiments.claude_f45_rup_proofs as F45
import experiments.claude_f74_collapse_certificates as F74
import experiments.claude_f111_compact_certificates as F111
import experiments.claude_f114_union as F75          # the union replayed here is F114 (name kept from F82)
import experiments.claude_f85_class_certificates as F85
import experiments.cnf_two_center_router as R

OUT = Path('experiments/results/claude-f115-certificate-replay')
RES = Path('experiments/results')


def read_rup(path):
    return [tuple(int(v) for v in line.split()[:-1]) for line in path.read_text().splitlines() if line.strip()]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    verdicts = {}
    for line in (F75.OUT / 'run.jsonl').read_text().splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            if r['new'] and not r['truth']:
                verdicts[(r['panel'], r['name'])] = r
    assert len(verdicts) == 292
    rows = {}                                   # sha -> one representative row (steps agree per sha)
    for r in verdicts.values():
        assert rows.setdefault(r['sha256'], r)['new_step'] == r['new_step']
    src = {x['sha256']: x for x in F75.inputs() if x['sha256'] in rows}
    done, lines = {}, Counter()

    def record(step, label, sha, ok, cpu):
        keys = [k for k, r in verdicts.items() if r['sha256'] == sha and r['new_step'] == step]
        assert keys, (label, sha)
        for k in keys:
            assert k not in done, ('duplicate', k)
            done[k] = (label, ok)
            lines[f'{label}|{"accepted" if ok else "REJECTED"}'] += 1
        lines[f'{label}|cpu'] += cpu

    cnf_of = lambda sha: R.physical_normalize(src[sha]['raw'], Counter())
    for label, path in (('F49', 'claude-f49-both-sides-certificates'), ('F53', 'claude-f53-seven-certificates'),
                        ('F57', 'claude-f57-eight-certificates')):
        for c in json.loads((RES / path / 'certificates.json').read_text()):
            if c['sha256'] not in rows:
                continue
            t0 = process_time()
            with F42.both_sides():
                ok, _ = C17.check(cnf_of(c['sha256']), c['certificate'])
            record('f16_split', label, c['sha256'], ok, process_time() - t0)
    for c in json.loads((RES / 'claude-f74-collapse-certificates/certificates.json').read_text()):
        if not c['name'].startswith('g9_'):
            continue
        t0 = process_time()
        with F42.both_sides():
            ok, _ = F74.check(cnf_of(c['sha256']), c['certificate'])
        record('f16_split', 'F74', c['sha256'], ok, process_time() - t0)
    for label, path in (('F85', 'claude-f85-class-certificates'), ('F94', 'claude-f94-new-certificates'),
                        ('F107', 'claude-f107-family3-certificates')):
        for c in json.loads((RES / path / 'certificates.json').read_text()):
            t0 = process_time()
            with F42.both_sides():
                ok, _ = F85.check(cnf_of(c['sha256']), c['certificate'])
            record('f16_split', label, c['sha256'], ok, process_time() - t0)
    for c in json.loads((RES / 'claude-f113-hard-certificates/certificates.json').read_text()):
        if c['sha256'] not in rows:              # three of F113's six are not decided by F114
            continue
        t0 = process_time()
        with F42.both_sides():
            ok, _ = F111.compact_check(cnf_of(c['sha256']), c['certificate'])
        record('f16_split', 'F113', c['sha256'], ok, process_time() - t0)
    by_key = {k: r['sha256'] for k, r in verdicts.items()}
    for label, path, step in (('F45', 'claude-f45-rup-proofs', 'cycle_repair_router'),
                              ('F77', 'claude-f77-certification-audit', 'r1_separator')):
        for f in sorted((RES / path).glob('*.rup')):
            panel, name = f.stem.split('__', 1)
            sha = by_key.get((panel, name))
            if sha is None or rows[sha]['new_step'] != step or (panel, name) in done:
                continue
            t0 = process_time()
            cnf = [tuple(c) for c in cnf_of(sha)]
            ok, _ = F45.check(cnf, read_rup(f))
            record(step, label, sha, ok, process_time() - t0)
    # F38 (c3 / r6) and F35 (forced joint states): re-run their checks on the matching sources.
    import experiments.claude_f35_replay_forced as F35
    import experiments.claude_f23_union as F23
    from experiments.claude_a1_repair_verdict import FORCE
    from experiments.claude_b2_separator_decide import dpll_model
    from experiments.claude_f21_template_ties import tie_break
    from experiments.claude_r2_safe_entry import c3_route
    from experiments.claude_r6_parity_bits import parity_route
    from experiments.claude_selector_conflicts import normalize
    from experiments.measure_cnf_one_type_repair import trial
    for sha, r in rows.items():
        x = src[sha]
        if r['new_step'] in ('c3', 'r6_parity'):
            t0 = process_time()
            cnf = normalize(x['raw'])
            verdict, _, cert = (c3_route if r['new_step'] == 'c3' else parity_route)(cnf, Counter())
            source = R.physical_normalize(tuple(map(tuple, x['raw'])), Counter())
            ok = (verdict == 'UNSAT' and bool(cert and cert.get('edges'))
                  and (any(len(c) == 0 for c in source) or dpll_model([tuple(c) for c in source]) is None))
            record(r['new_step'], 'F38', sha, ok, process_time() - t0)
        elif r['new_step'] == 'f7_states':
            t0 = process_time()
            captured = []
            original = R.layer_route

            def layer_route(raw, work, **kw):
                if kw.get('completion') and not kw.get('cycle_repair'):
                    captured.append(set(FORCE['ports']))
                return original(raw, work, **kw)

            R.layer_route = layer_route
            try:
                t = trial(x['raw'], False, F23.new_route, cutoff=True)
            finally:
                R.layer_route = original
            with tie_break():
                verdict, _, _ = F35.weak_replay(x['raw'], captured[0]) if captured else ('no_capture', 0, 0)
            record('f7_states', 'F35', sha, t['status'] == 'decided' and verdict in ('refuted', 'refuted_empty_clause'),
                   process_time() - t0)
    missing = [k for k in verdicts if k not in done]
    summary = dict(unsat_verdicts=len(verdicts), checked=len(done), accepted=sum(ok for _, ok in done.values()),
                   missing=missing, by_label={k: (round(v, 1) if k.endswith('|cpu') else v)
                                              for k, v in sorted(lines.items())})
    (OUT / 'run.json').write_text(json.dumps(summary, indent=1))
    for k, v in sorted(lines.items()):
        if not k.endswith('|cpu'):
            print(f'{k}: {v}  ({lines[k.split("|")[0] + "|cpu"]:.1f} CPU s)')
    print(json.dumps(dict((k, v) for k, v in summary.items() if k != 'by_label'), indent=1))


if __name__ == '__main__':
    main()
