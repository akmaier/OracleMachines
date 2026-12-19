"""V20-08: Mycielski M10 at 9 colours (chi - 1) with V20-07's constructive hints.
Source as T19-18 / U19-11 (U19-11's source(10): AH4.mycielski(10), AH4.colouring(..., 9), blinded with seed
't19-18:blind:' + canonical hash, recognized by AK6). Certificate and hints by V20-07.certificate (identical to
U19-10's construction, asserted there on M3-M9; not re-asserted here to keep one copy in memory), checked by
v13_hints.check_hinted in-process. Recorded: source build / recognition CPU, defs, lines, hint entries, generation
CPU, hinted verdict / CPU, max RSS, load. Budget: 2 h CPU in total (the row's question); no cap is enforced -- the
run is watched and stopped by hand above 2 h or under memory pressure (recorded if so).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_v20_08_m10
Written by Opus (Claude Opus 5.5) for todo.md task V20-08.
"""
import json
import os
from pathlib import Path
import resource
import sys
import time

OUT = Path('experiments/results/v20-08-m10')


def main():
    sys.path.insert(0, 'verifier')
    import verify_certificate_v13_hints as V13H
    import experiments.claude_u19_11_m9 as U11
    import experiments.claude_v20_07_constructive_hints as V07
    OUT.mkdir(parents=True, exist_ok=True)
    rss = lambda: round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2 ** 20)
    t = time.process_time()
    n, E, b, adj, rec, why = U11.source(10)
    out = dict(load=os.getloadavg(), vertices=n, edges=len(E), clauses=len(b), recognize=why, source_cpu=round(time.process_time() - t, 1), rss_mb=rss())
    print(json.dumps(out), flush=True)
    del E
    t = time.process_time()
    defs, hp = V07.certificate(b, rec, adj, max(abs(l) for c in b for l in c))
    out.update(defs=len(defs), lines=len(hp), hint_entries=sum(len(h) for _, h in hp), gen_cpu=round(time.process_time() - t, 1), rss_mb=rss())
    print(json.dumps(out), flush=True)
    t = time.process_time()
    hk = V13H.check_hinted(b, dict(defs=defs, proof=hp))
    out.update(hinted=hk, hinted_cpu=round(time.process_time() - t, 1), max_rss_mb=rss(), load_end=os.getloadavg())
    (OUT / 'run.json').write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out, default=str), flush=True)


if __name__ == '__main__':
    main()
