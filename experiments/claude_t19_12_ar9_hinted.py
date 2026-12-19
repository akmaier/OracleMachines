"""T19-12: how fast does v17-style hinted checking handle sampled AR9 case proofs (Golomb m = 11, L = 71, 10-position
split)? 50 refuted cases in seeded order (random.Random('t19-12') over AR9's refuted sigmas); per case V89 on source +
sigma units (600 s cap), AN6's hint_fast, v13_hints.check_hinted (the per-case check v17 performs), and
verify_rup_array on the unhinted proof for comparison.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_t19_12_ar9_hinted
Written by Opus (Claude Opus 5.5) for todo.md task T19-12.
"""
from collections import Counter
import json
from pathlib import Path
import random
import statistics
import sys
import time

OUT = Path('experiments/results/t19-12-ar9-hinted')


def main():
    sys.path.insert(0, 'verifier')
    import verify_certificate_v13_hints as V13H
    import verify_rup_array as VRA
    import experiments.claude_al4_golomb as AL4
    import experiments.claude_an6_fast_hints as AN6
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(l) for l in open('experiments/results/ar9-golomb11-split/cases.jsonl')]
    sel = random.Random('t19-12').sample([r for r in rows if r['result'] == 'UNSAT'], 50)
    g = [tuple(c) for c in AL4.golomb(11, 71)]
    out = []
    for r in sel:
        cl = g + [(l,) for l in r['sigma']]
        t = time.process_time()
        try:
            res = V93.run_slice(lambda: V89.cdcl([list(c) for c in cl], Counter()), 600.0)
        except V93.Slice:
            res = None
        if not res or res[0] != 'UNSAT':
            out.append(dict(sigma=r['sigma'], v89='timeout'))
            continue
        pr = res[1]
        t1 = time.process_time()
        hp = AN6.hint_fast(cl, [], pr)
        t2 = time.process_time()
        ok, why = V13H.check_hinted(cl, dict(defs=[], proof=hp))
        t3 = time.process_time()
        ok2 = VRA.check_rup([list(c) for c in cl], [list(c) for c in pr])[0]
        t4 = time.process_time()
        out.append(dict(sigma=r['sigma'], ar9_cpu=r['cpu'], lines=len(pr), v89_cpu=round(t1 - t, 2), hint_gen_cpu=round(t2 - t1, 2),
                        hinted=[bool(ok), why], hinted_cpu=round(t3 - t2, 3), array=bool(ok2), array_cpu=round(t4 - t3, 3)))
        print(json.dumps(out[-1]), flush=True)
    done = [x for x in out if 'hinted' in x]
    s = dict(cases=len(out), refuted=len(done), all_accepted=all(x['hinted'][0] and x['array'] for x in done),
             hinted_cpu_total=round(sum(x['hinted_cpu'] for x in done), 2), array_cpu_total=round(sum(x['array_cpu'] for x in done), 2),
             hint_gen_total=round(sum(x['hint_gen_cpu'] for x in done), 1), lines_total=sum(x['lines'] for x in done),
             lines_median=statistics.median(x['lines'] for x in done), largest=max(done, key=lambda x: x['lines'])['lines'])
    (OUT / 'run.json').write_text(json.dumps(dict(s, rows=out), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
