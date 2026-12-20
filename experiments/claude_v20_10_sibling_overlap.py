"""V20-10: do sibling leaves in U19-05's Golomb m = 11, L = 71 split tree share learned clauses, so that deriving shared
lemmas once under the common prefix would shrink the 2.0M-line certificate?
Input: U19-05's cases.jsonl (1,717 cases, one per line; streamed). Sibling groups: the leaves sharing a parent prefix --
depth-22 leaves (parent = their first 16 sep literals: the one capped depth-16 case), depth-16 leaves (parent = their
first 10 literals: the 10 capped depth-10 cases), depth-10 leaves (parent = the root). Per group and depth: proof lines
(non-empty clauses), distinct clauses, lines whose clause occurs in >= 2 cases of the group, and the lines saved if
every repeated clause were derived once (lines - distinct); also the share of lines that mention no sep variable.
Sharing a lemma L from case sigma under the parent prefix pi is sound only as L v -(sigma \\ pi) unless L is derivable
under pi alone; the measured repetition is therefore an upper bound on what a shared-lemma certificate can save. No
certificate is rebuilt here when the bound is small (below 10 % of the lines); otherwise the rebuild is reported as
not run.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_v20_10_sibling_overlap CASES_JSONL SEP_LEN
Written by Opus (Claude Opus 5.5) for todo.md task V20-10.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/v20-10-sibling-overlap')


def main(path, sep_len):
    sep = set(range(2, 2 + int(sep_len)))
    OUT.mkdir(parents=True, exist_ok=True)
    t = time.process_time()
    groups = defaultdict(lambda: dict(cases=0, lines=0, sepfree=0, cnt=Counter()))
    with open(path) as f:
        for ln in f:
            if not ln.strip():
                continue
            c = json.loads(ln)
            sg = c['sigma']
            d = len(sg)
            parent = (d, tuple(sg[:16] if d == 22 else sg[:10] if d == 16 else []))
            g = groups[parent]
            g['cases'] += 1
            seen = set()
            for cl, _ in c['proof']:
                if not cl:
                    continue
                k = tuple(sorted(cl))
                g['lines'] += 1
                g['sepfree'] += not any(abs(l) in sep for l in k)
                if k not in seen:
                    seen.add(k)
                    g['cnt'][k] += 1
    by_depth = defaultdict(lambda: dict(groups=0, cases=0, lines=0, distinct_per_case_sum=0, distinct=0, repeated_lines=0, saved_bound=0, sepfree=0))
    for (d, _), g in groups.items():
        b = by_depth[d]
        b['groups'] += 1
        b['cases'] += g['cases']
        b['lines'] += g['lines']
        b['sepfree'] += g['sepfree']
        b['distinct'] += len(g['cnt'])
        b['distinct_per_case_sum'] += sum(g['cnt'].values())
        b['repeated_lines'] += sum(v for v in g['cnt'].values() if v >= 2)
        b['saved_bound'] += sum(v - 1 for v in g['cnt'].values())
    tot = dict(lines=sum(b['lines'] for b in by_depth.values()), saved_bound=sum(b['saved_bound'] for b in by_depth.values()))
    tot['saved_share'] = round(tot['saved_bound'] / tot['lines'], 4)
    res = dict(by_depth={str(k): v for k, v in sorted(by_depth.items())}, total=tot, cpu=round(time.process_time() - t, 1))
    (OUT / 'run.json').write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
