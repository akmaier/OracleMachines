"""Replay all entries via the existing C25-08 runner and validate its checker outputs.

From the repo root, pipe this script into python3 -B - <empty-output-directory>.
The raw results remain in that directory. Only the normalized review is compared.
"""
from collections import Counter
import json
from pathlib import Path
import sys

from experiments import claude_c25_08_isolated_manifest as check

assert __debug__
entries = json.loads(check.MANIFEST.read_bytes())["manifest"]
seen = set(check.CASES.values())
check.CASES = {**check.CASES, **{r["id"]: r["id"] for r in entries if r["id"] not in seen}}
assert len(check.CASES) == len(set(check.CASES.values())) == 312
check.OUT = Path(sys.argv[1])
check.main()
report = json.loads((check.OUT / "isolated.json").read_bytes())
prior = json.loads(Path("experiments/results/c25-08-isolated-manifest/isolated.json").read_bytes())
assert report["references"] == prior["references"]
assert report["limits"]["export"] == prior["limits"]["export"]
assert report["manifest"] == prior["manifest"]
assert report["opened_outside"] == []
for label, control in prior["controls"].items():
    row = report["controls"][label]
    if isinstance(control, dict):
        assert (row["rc"], row["result"]) == (control["rc"], control["result"])
    else:
        assert row == control
by_id = {v["id"]: v for v in report["replays"].values()}
assert by_id.keys() == set(check.CASES.values())
for e in entries:
    r = by_id[e["id"]]
    assert r["rc"] == 0 and r["result"] == "accepted"
    assert r["verifier"] == e["set"]["verifier"]
    if e["verdict"] == "SAT":
        detail, totals = map(json.loads, r["output"])
        assert detail["verified"] is True and totals == {"total": 1, "failed": 0}
    elif e["set"]["part"] == "proofs":
        receipt, = map(json.loads, r["output"])
        assert receipt["id"] == e["id"] and receipt["sha256"] == e["source"]
        assert receipt["positive"] and receipt["sat_control_rejected"] and receipt["bare_empty_rejected"]
    else:
        assert e["verdict"] == "UNSAT" and r["output"] == ["ACCEPT"]
result = dict(checks=len(by_id), verdicts=Counter(e["verdict"] for e in entries),
              by_checker=Counter(v["verifier"] for v in by_id.values()),
              timeout_only=sorted(e["id"] for e in entries if e["timeout_only"]),
              manifest=report["manifest"], references=report["references"],
              controls={k: v["result"] if isinstance(v, dict) else v for k, v in report["controls"].items()},
              export=report["limits"]["export"], parent_outside_prefixes=report["opened_outside"])
(check.OUT / "checked.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
