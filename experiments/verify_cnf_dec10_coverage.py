"""Recount two frozen ledgers. Run from the repository root with python3 -m experiments.verify_cnf_dec10_coverage."""
from collections import Counter, defaultdict
import json
from pathlib import Path


def coverage(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["sha256"]].append(row)
    counts = {}
    for name, choose in [("any", any), ("first", next), ("every", all)]:
        panel = {}
        for truth in (True, False):
            decisions = Counter()
            for group in groups.values():
                assert len({r["truth"] for r in group}) == 1
                if group[0]["truth"] == truth:
                    a, b = (choose(r[key] for r in group) for key in ("v85", "w34"))
                    decisions[a, b] += 1
            panel["sat" if truth else "unsat"] = dict(
                both=decisions[True, True], v85_only=decisions[True, False],
                w34_only=decisions[False, True], neither=decisions[False, False])
        counts[name] = panel
    return counts


def main():
    base = Path("experiments/results")
    rows = json.loads((base/"w34-freeze/run.json").read_bytes())["rows"]
    cold = [json.loads(line) for line in (base/"w6-cold-union/run.jsonl").read_text().splitlines()]
    assert len({r["sha256"] for r in cold}) == len(cold)
    late = []
    by_arm = Counter()
    for r in cold:
        assert not r["truth_conflict"] and r["limit_cpu_seconds"] == 10
        if r["status"] == "certified":
            a = r["attempts"][-1]
            assert a["result"] == "certified" and a["answer"] == r["truth"]
            by_arm[a["route"]] += 1
            timed_out = any(t["result"] == "timeout" for t in r["attempts"][:-1])
            if timed_out:
                late.append(r["sha256"])
            assert (a["route"] == "cdcl") == timed_out
    s = dict(w34_presentations=len(rows), w34_sources=len({r["sha256"] for r in rows}),
             w34=coverage(rows), w6_sources=len(cold), w6_certified_by=dict(by_arm),
             w6_open=len(cold)-by_arm.total(), w6_after_prior_timeout=late,
             w6_same_order_single_deadline_upper_bound=by_arm.total()-len(late))
    print(json.dumps(s, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
