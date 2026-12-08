"""V28: lowering F35's weak-lane refutation to an original-clause RUP proof.

The 18 V22 gaps are joint-state UNSAT decisions on F13's repair families. F35
certifies them by rebuilding the weak lane under the forced joint state and
refuting it by DPLL. Here the lane is turned into RUP lines over the ORIGINAL
clauses:
  1. capture the forced ports (F35's wrapper around layer_route on F23's
     dispatcher), rebuild the final weak CNF (F35's chain, under F21's tie
     break);
  2. lemmas: every weak clause that is RUP from source + earlier lemmas
     (iterated to a fixpoint) -- with V18's engine;
  3. a DPLL over the weak lane's variables only (branch: most occurrences in
     the weak CNF), each leaf refuted by UP on source + lemmas; the negated
     decision paths are emitted post-order, ending with the empty clause;
  4. V18's watched-literal check of lemmas + tree on the source.
Weak clauses that never become RUP are reported (count and an example).
Deadline arm: V2's cold 10 s harness, F114's route included.

Run from the repository root: python3 -m experiments.claude_v28_weak_lane_proofs
Written by Opus (Claude Opus 5.5) for todo.md task V28.
"""
import time
T0 = time.process_time()
from collections import Counter
import json
import resource
import signal
import subprocess
import sys
from pathlib import Path

import experiments.claude_v2_charged_proofs as V2

OUT = Path('experiments/results/claude-v28-weak-lane-proofs')
SOURCES = Path('experiments/results/claude-v22-union-proofs/sources')
NODE_LIMIT = 200000


def weak_lane(raw):
    import experiments.claude_f35_replay_forced as F35
    import experiments.claude_f23_union as F23
    import experiments.claude_repair_compose as X
    import experiments.cnf_two_center_router as R
    from experiments.claude_a1_repair_verdict import FORCE, forced_complete
    from experiments.claude_f21_template_ties import tie_break
    captured = []

    def lr(raw_, work, **kw):
        if kw.get('completion') and not kw.get('cycle_repair'):
            captured.append(set(FORCE['ports']))
        return F35.ORIGINAL_LAYER(raw_, work, **kw)
    R.layer_route = lr
    try:
        answer, _ = F23.new_route(raw, Counter())
    finally:
        R.layer_route = F35.ORIGINAL_LAYER
    if answer is not False or not captured:
        return answer, None, None
    with tie_break():
        FORCE['ports'] = set(captured[0])
        with X.patched():
            R.complete_template = forced_complete
            cur = R.physical_normalize(tuple(map(tuple, raw)), Counter())
            while True:
                cert = R.discover(cur, Counter(), completion=True)
                if cert is None:
                    break
                cur = R.replay(cur, cert, Counter(), completion=True).weak
    return answer, captured[0], [tuple(c) for c in cur]


def lane_proof(src, weak):
    import experiments.claude_v18_fast_rup as V18
    e = V18.Engine(src)
    lemmas, pending = [], list(weak)
    changed = True
    while changed and pending:
        changed, rest = False, []
        for c in pending:
            if e.rup(c):
                lemmas.append(c)
                e.add(c)
                changed = True
            else:
                rest.append(c)
        pending = rest
    occ = Counter(abs(l) for c in weak for l in c)
    order = [v for v, _ in occ.most_common()]
    tree, nodes = [], [0]

    def rec(path):
        nodes[0] += 1
        if nodes[0] > NODE_LIMIT:
            raise RuntimeError('node limit')
        if e.assumptions_conflict(path):
            tree.append(tuple(-l for l in path))
            return True
        used = {abs(l) for l in path}
        v = next((v for v in order if v not in used), None)
        if v is None:
            return False
        for l in (v, -v):
            if not rec(path + [l]):
                return False
        tree.append(tuple(-l for l in path))
        return True
    try:
        ok = rec([])
    except RuntimeError:
        ok = False
    return (lemmas + tree if ok else None), dict(lemmas=len(lemmas), not_rup=len(pending),
                                                 not_rup_example=list(pending[0]) if pending else None,
                                                 tree_lines=len(tree), nodes=nodes[0], weak_clauses=len(weak),
                                                 weak_vars=len(occ))


def attempt(name):
    V2.STATE.update(stage='import', cpu={}, mark=T0)
    resource.setrlimit(resource.RLIMIT_CPU, (V2.LIMIT, V2.LIMIT + 2))
    signal.signal(signal.SIGXCPU, V2.on_xcpu)
    import experiments.claude_v18_fast_rup as V18
    import experiments.cnf_two_center_router as R
    V2.stage('load')
    raw = json.loads((SOURCES / f'{name}.json').read_text())['raw']
    src = [tuple(c) for c in R.physical_normalize(raw, Counter())]
    V2.stage('route_and_lane')
    answer, ports, weak = weak_lane(raw)
    if answer is not False or weak is None:
        V2.finish(dict(outcome='no_lane', answer=answer))
    V2.stage('proof')
    proof, st = lane_proof(src, weak)
    if proof is None:
        V2.finish(dict(outcome='no_proof', **st))
    V2.stage('check')
    ok, _ = V18.check(src, proof)
    V2.finish(dict(outcome='certified' if ok else 'rejected', lines=len(proof), forced_ports=len(ports), **st))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    v22 = json.loads(Path('experiments/results/claude-v22-union-proofs/run.json').read_text())['rows']
    names = [r['name'] for r in v22 if r['outcome'] != 'certified']
    rows = []
    with open(OUT / 'attempts.jsonl', 'w') as log:
        for name in names:
            p = subprocess.run([sys.executable, '-m', 'experiments.claude_v28_weak_lane_proofs', '--attempt', name],
                               capture_output=True, text=True, timeout=120)
            out = [l for l in p.stdout.splitlines() if l.startswith('{')]
            r = json.loads(out[-1]) if out else dict(outcome=f'crashed:rc={p.returncode}', stderr=p.stderr[-300:])
            r['name'] = name
            rows.append(r)
            log.write(json.dumps(r) + '\n')
            log.flush()
            print(json.dumps(r), flush=True)
    s = Counter(r['outcome'] for r in rows)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=dict(s), rows=rows), indent=1))
    print(json.dumps(dict(s), indent=1))


if __name__ == '__main__':
    if '--attempt' in sys.argv:
        attempt(sys.argv[sys.argv.index('--attempt') + 1])
    else:
        main()
