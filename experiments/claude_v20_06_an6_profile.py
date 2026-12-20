"""V20-06: where AN6's hint generation spends its time on U19-10's merged Mycielski certificates (U19-11: 8,976 s at
M9, 99.8 % of the CPU, ~20x per level).
AN6.hint_fast is executed from its own source with two counters patched in (no other change): per proof line the
number of literals on the propagation trail at the conflict (len(trail) - mark after propagate), and the number of
watch visits (one counter increment per inner-loop iteration of propagate). Lines are classified by U19-10's
construction order (per level: per apex colour the guarded Y block, then the merged D lines guarded by c, then D
unguarded; the final empty clause). Recorded per Mi (i = 5..8): CPU, total / mean / max trail and watch visits per
class, and the mean number of hints (antecedents) per line -- against V20-07's constructive hints (the same lines;
mean hint entries per line from its run.json).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_v20_06_an6_profile 5 6 7 8
Written by Opus (Claude Opus 5.5) for todo.md task V20-06.
"""
from collections import defaultdict
from itertools import combinations
import json
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/v20-06-an6-profile')


def patched():
    import experiments.claude_an6_fast_hints as AN6
    src = Path(AN6.__file__).read_text()
    a, b = src.index('def hint_fast('), src.index('def main(')
    body = src[a:b]
    old1 = "            k = propagate(mark)\n            if k is None:"
    old2 = "            while i < len(ws):\n                cid = ws[i]"
    assert body.count(old1) == 1 and body.count(old2) == 1
    body = body.replace(old1, "            k = propagate(mark)\n            TRAIL.append(len(trail) - mark)\n            VIS.append(WV[0])\n            if k is None:")
    body = body.replace(old2, "            while i < len(ws):\n                WV[0] += 1\n                cid = ws[i]")
    body = body.replace("        out.append([list(C), H])\n        if C:\n            lits_of[nid]", "        if len(TRAIL) < len(out) + 1:\n            TRAIL.append(0)\n            VIS.append(WV[0])\n        out.append([list(C), H])\n        if C:\n            lits_of[nid]")
    env = dict(AN6.__dict__)
    env.update(TRAIL=[], VIS=[], WV=[0])
    exec(compile(body, 'an6_patched', 'exec'), env)
    return env


def classes(rec, adj):
    """line classes in U19-10's order"""
    levels, k = rec['levels'], rec['k']
    out, m = [], k
    for lv, (z, C, sh) in enumerate(levels):
        Cs = sorted(C)
        e = sum(1 for v, w in combinations(Cs, 2) if w in adj[v])
        per_c = len(Cs) * (1 + 3 * (m - 1) * (m - 2) // 2) + 3 * e * (m - 1)
        nd = len(Cs) * (1 + (m - 1) * (m - 2) // 2) + e * (m - 1)
        for c in range(m):
            out += [f'L{lv}:guarded_Y'] * per_c
        out += [f'L{lv}:merge_guarded'] * (nd * m) + [f'L{lv}:merge_unguarded'] * nd
        m -= 1
    return out + ['empty']


def main(*specs):
    import experiments.claude_u19_10_merged_lift as U10
    import experiments.claude_u19_11_m9 as U11
    OUT.mkdir(parents=True, exist_ok=True)
    v07 = json.loads(Path('experiments/results/v20-07-constructive-hints/run.json').read_text())
    res = json.loads((OUT / 'run.json').read_text()) if (OUT / 'run.json').exists() else {}
    for s in specs:
        i = int(s)
        n, E, b, adj, rec, why = U11.source(i)
        defs, proof = U10.certificate(rec, adj, max(abs(l) for c in b for l in c))
        cl = classes(rec, adj)
        assert len(cl) == len(proof), (len(cl), len(proof))
        env = patched()
        t = time.process_time()
        hp = env['hint_fast'](b, defs, proof)
        cpu = round(time.process_time() - t, 1)
        tr, vis = env['TRAIL'], env['VIS']
        assert len(tr) == len(proof), (len(tr), len(proof))
        dv = [vis[0]] + [vis[j] - vis[j - 1] for j in range(1, len(vis))]
        agg = defaultdict(lambda: dict(lines=0, trail=0, trail_max=0, visits=0, hints=0))
        for c, t_, v_, (_, h) in zip(cl, tr, dv, hp):
            a = agg[c]
            a['lines'] += 1
            a['trail'] += t_
            a['trail_max'] = max(a['trail_max'], t_)
            a['visits'] += v_
            a['hints'] += len(h)
        out = dict(i=i, lines=len(proof), defs=len(defs), cpu=cpu, trail_total=sum(tr), visits_total=sum(dv),
                   hints_per_line_an6=round(sum(len(h) for _, h in hp) / len(hp), 2),
                   hints_per_line_v07=v07.get(f'M{i}') and round(v07[f'M{i}']['hint_entries'] / v07[f'M{i}']['lines'], 2),
                   by_class={k: dict(v, trail_mean=round(v['trail'] / v['lines'], 1), visits_mean=round(v['visits'] / v['lines'], 1),
                                     hints_mean=round(v['hints'] / v['lines'], 2)) for k, v in agg.items()})
        print(json.dumps({k: v for k, v in out.items() if k != 'by_class'}), flush=True)
        res[f'M{i}'] = out
        (OUT / 'run.json').write_text(json.dumps(res, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
