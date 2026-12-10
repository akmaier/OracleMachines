"""W62: leak audit of runs before claude_safe_patch.

W37's leak: a timer signal inside a non-timer-safe patch restore left
V74.find_pass patched (W13), and W26's guard then returned False. Runs that
installed W13 (or V77.orientation) the same way before the fix: W13, W26,
W27, W30, W36 (W29's two arms are both refined variants, so a leaked W13
patch cannot change them; not replayed). A leak changes only arms that
should run UNPATCHED, and W26's guard. Replayed here in one fresh process,
with a detector (V74.find_pass is the original and V77.orientation is
W25's original before every trial):
  W13  v81 arm (897 rows)           W26  guard decision (897; deterministic)
  W27  v81 arm (234)                W36  v81 arm and guard decision (24)
  W30  v67 and orient arms (216)
A disagreement in a decided / undecided outcome is 'budget_edge' when
either CPU is >= 8 s (timing noise at the 10 s budget), else 'suspect'.

Run from the repository root: python3 -m experiments.claude_w62_leak_audit
Written by Opus (Claude Opus 5.5) for todo.md task W62.
"""
import json
from pathlib import Path
import random

import experiments.claude_v74_single_clause_holes as V74
import experiments.claude_v77_orientation as V77
import experiments.claude_v81_fast_capacity as V81
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_w13_invariant_holes as W13
import experiments.claude_w25_candidate_rule as W25
import experiments.claude_w26_refine_guard as W26

OUT = Path('experiments/results/w62-leak-audit')
R = Path('experiments/results')


def w12_w5_presentations():
    import experiments.claude_v62_encoded_capacity as V62
    import experiments.claude_v72_heldout_encodings as V72
    import experiments.claude_v88_signed_dispatch as V88
    pres = []
    for src, insts in (('v62', V62.instances()), ('v72', V72.instances())):
        for f, k, n, raw, t in insts:
            if t or n > 32:
                continue
            base = [tuple(c) for c in raw]
            for seed in [None] + list(range(10)):
                cnf = list(base)
                if seed is not None:
                    random.Random(seed).shuffle(cnf)
                pres.append(((f, 'original' if seed is None else f'shuffle{seed}'), cnf))
    rng = random.Random(5005)
    for e, gen in (('sinz', V62.wphp), ('totalizer', V62.wphp), ('bubble', V72.wphp)):
        for k in (2, 3):
            for n in (8, 16, 32, 64):
                base = [tuple(c) for c in gen(k, n, False, e)]
                sh = list(base)
                rng.shuffle(sh)
                for p, cnf in (('original', base), ('renamed', V88.rename(base, f'w5:{e}:{k}:{n}:False')), ('shuffled', sh)):
                    pres.append(((e, p), cnf))
    return pres


def clean():
    return V74.find_pass is W13.ORIGINAL_FIND_PASS and V77.orientation is W25.ORIG


def compare(run, arm, rec, cnf, truth, route, out):
    t = V89.safe_trial(cnf, truth, route)
    now, cpu = t['answer'] is not None, round(t['cpu_seconds'], 3)
    row = dict(run=run, arm=arm, recorded=rec[arm], recorded_cpu=rec[f'{arm}_cpu'], replay=now, replay_cpu=cpu,
               clean=clean())
    if now != rec[arm]:
        row['kind'] = 'budget_edge' if max(cpu, rec[f'{arm}_cpu']) >= 8 else 'suspect'
    out.append(row)
    return row


def main():
    import experiments.claude_w10_orientation_heldout as W10
    import experiments.claude_w27_w13_heldout as W27
    import experiments.claude_w30_combined_fixes as W30
    import experiments.claude_w36_guard_control as W36
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    log = open(OUT / 'run.jsonl', 'w')

    def emit(r):
        log.write(json.dumps(r) + '\n')
        log.flush()
    r13 = [json.loads(l) for l in open(R / 'w13-invariant-holes/run.jsonl')]
    r26 = [json.loads(l) for l in open(R / 'w26-refine-guard/run.jsonl')]
    pres = w12_w5_presentations()
    assert len(pres) == len(r13) == len(r26)
    for i, ((key, cnf), a, b) in enumerate(zip(pres, r13, r26)):
        assert key == (a['family'], a['presentation']) == (b['family'], b['presentation'])
        r = compare('w13', 'v81', a, cnf, False, V81.route, rows)
        g = W26.needs_refinement(cnf)
        r.update(index=i, name=f'{key[0]}_{a["k"]}_{a["n"]}', presentation=key[1], w26_guard_recorded=b['w26_refined'],
                 w26_guard_replay=g, w26_cpu=b['w26_cpu'])
        if g != b['w26_refined']:          # the recorded guard came from the trial's work counter: a timeout during
            r['guard_mismatch'] = 'budget_edge' if b['w26_cpu'] >= 8 else 'suspect'   # the dry pass also gives False
        emit(r)
    r27 = [json.loads(l) for l in open(R / 'w27-w13-heldout/run.jsonl')]
    x27 = W27.items()
    assert len(x27) == len(r27)
    for i, ((f, n, p, c), a) in enumerate(zip(x27, r27)):
        assert (n, p) == (a['name'], a['presentation'])
        r = compare('w27', 'v81', a, [tuple(x) for x in c], False, V81.route, rows)
        r.update(index=i, name=n, presentation=p)
        emit(r)
    r36 = json.loads((R / 'w36-guard-control/run.json').read_text())['rows']
    i = 0
    for construction, rev in (('forward', False), ('alternating', True)):
        for k in (2, 3):
            for n in (8, 16, 32):
                base = [tuple(c) for c in W36.wphp_mixed(k, n, rev)]
                sh = list(base)
                random.Random(36).shuffle(sh)
                for p, cnf in (('original', base), ('shuffled', sh)):
                    a = r36[i]
                    assert (a['construction'], a['k'], a['n'], a['presentation']) == (construction, k, n, p)
                    r = compare('w36', 'v81', a, cnf, False, V81.route, rows)
                    g = W26.needs_refinement(cnf)
                    r.update(index=i, name=f'{construction}_{k}_{n}', presentation=p, w26_guard_recorded=a['guard_refines'],
                             w26_guard_replay=g)
                    if g != a['guard_refines']:
                        r['guard_mismatch'] = 'suspect'        # W36 computed its guard outside any trial
                    emit(r)
                    i += 1
    r30 = [json.loads(l) for l in open(R / 'w30-combined-fixes/run.jsonl')]
    x30 = W10.items()
    assert len(x30) == len(r30)
    arms = dict(W30.ARMS)
    for i, ((e, k, n, sat, p, cnf), a) in enumerate(zip(x30, r30)):
        assert (e, k, n, p) == (a['encoding'], a['k'], a['n'], a['presentation'])
        for arm in ('v67', 'orient'):
            r = compare('w30', arm, a, cnf, sat, arms[arm], rows)
            r.update(index=i, name=f'{e}_{k}_{n}_{sat}', presentation=p)
            emit(r)
    log.close()
    s = {}
    for run in ('w13', 'w27', 'w36', 'w30'):
        for arm in ('v81', 'v67', 'orient'):
            g = [r for r in rows if r['run'] == run and r['arm'] == arm]
            if not g:
                continue
            s[f'{run}|{arm}'] = dict(n=len(g), recorded=sum(r['recorded'] for r in g), replay=sum(r['replay'] for r in g),
                                     budget_edge=sum(r.get('kind') == 'budget_edge' for r in g),
                                     suspect=[(r['name'], r['presentation'], r['recorded'], r['recorded_cpu'], r['replay_cpu'])
                                              for r in g if r.get('kind') == 'suspect'],
                                     guard_mismatch=[(r['name'], r['presentation'], r['w26_guard_recorded'], r['guard_mismatch'])
                                                     for r in g if r.get('guard_mismatch')])
    s['unclean_rows'] = sum(not r['clean'] for r in rows)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
