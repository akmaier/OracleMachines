"""F35: replay the remaining uncertified UNSAT verdicts of F29.

(a) The 26 repair-panel UNSAT verdicts that F29 reaches through the router
    under a forced joint state (new_step == 'f7_states', truth False).
    Soundness argument: layer_route returns UNSAT only when the final WEAK
    kernel is refuted (or the strong one when strong == weak on every layer).
    By D1 / cycle repair, the weak lane is a relaxation of the original for
    ANY exclusion set the replay's bound checks accept; forcing a joint state
    only chooses which types the repair sets aside, so the refutation does not
    depend on the forced state being 'the right one'.
    Replay: run F29's dispatcher with R.layer_route wrapped to capture the
    forced port set of the joint state; then, from the original clauses,
    rebuild the certificate chain on the weak lane under that forcing
    (discover + replay, whose checks must pass), and refute the final weak
    CNF with an independent DPLL (claude_b2_separator_decide.dpll_model), not
    the router's selector_route and not Z3.
(b) F29's 12 g = 6 split refutations: F17's make_certificate + check (as F28).

Run from the repository root: python3 -m experiments.claude_f35_replay_forced
Written by Opus (Claude Opus 5.5) for todo.md task F35.
"""
from collections import Counter
import json
from pathlib import Path

import experiments.claude_f17_split_certificates as C
import experiments.claude_f23_union as F23
import experiments.claude_f29_union as F29
import experiments.claude_repair_compose as X
import experiments.cnf_two_center_router as R
from experiments.claude_a1_repair_verdict import FORCE, forced_complete
from experiments.claude_b2_separator_decide import dpll_model
from experiments.claude_f21_template_ties import tie_break
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-f35-replay-forced')
ORIGINAL_LAYER = R.layer_route


def weak_replay(raw, ports):
    """Rebuild the weak lane under the forced ports and refute it independently."""
    work = Counter()
    FORCE['ports'] = set(ports)
    with X.patched():
        R.complete_template = forced_complete
        cnf = R.physical_normalize(tuple(map(tuple, raw)), work)
        layers = 0
        while True:
            cert = R.discover(cnf, work, completion=True)
            if cert is None:
                break
            cnf = R.replay(cnf, cert, work, completion=True).weak
            layers += 1
    if layers == 0:
        return 'no_certificate', 0, None
    if any(len(c) == 0 for c in cnf):
        return 'refuted_empty_clause', layers, len(cnf)
    return ('refuted' if dpll_model([tuple(c) for c in cnf]) is None else 'weak_satisfiable'), layers, len(cnf)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows_f29 = {}
    for line in (F29.OUT / 'run.jsonl').read_text().splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            rows_f29[(r['panel'], r['name'])] = r
    part_a = {k for k, r in rows_f29.items() if r['new'] and not r['truth'] and r['new_step'] == 'f7_states'}
    part_b = {k for k, r in rows_f29.items() if r['new'] and not r['truth'] and r['new_step'] == 'f16_split'
              and r['panel'] == 'six_groups'}
    assert len(part_a) == 26 and len(part_b) == 12
    results, rows = Counter(), []
    for x in F29.inputs():
        key = (x['panel'], x['name'])
        if key in part_a:
            captured = []

            def layer_route(raw, work, **kw):
                if kw.get('completion') and not kw.get('cycle_repair'):
                    captured.append(set(FORCE['ports']))
                return ORIGINAL_LAYER(raw, work, **kw)

            R.layer_route = layer_route
            try:
                t = trial(x['raw'], False, F23.new_route, cutoff=True)
            finally:
                R.layer_route = ORIGINAL_LAYER
            assert t['status'] == 'decided' and captured
            with tie_break():
                verdict, layers, size = weak_replay(x['raw'], captured[0])
            results[f'a|{verdict}'] += 1
            rows.append(dict(part='a', panel=x['panel'], name=x['name'], forced_ports=len(captured[0]),
                             verdict=verdict, weak_layers=layers, final_weak_clauses=size))
        elif key in part_b:
            cnf = R.physical_normalize(x['raw'], Counter())
            with tie_break():
                cert = C.make_certificate(cnf)
                ok, why = C.check(cnf, cert) if cert else (False, 'no_certificate')
            results[f'b|{why}'] += 1
            rows.append(dict(part='b', panel=x['panel'], name=x['name'], verdict=why,
                             covers=len(cert['covers']) if cert else 0))
        else:
            continue
        print(json.dumps(rows[-1]), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=dict(sorted(results.items())), rows=rows), indent=1))
    print(json.dumps(dict(sorted(results.items())), indent=1))


if __name__ == '__main__':
    main()
