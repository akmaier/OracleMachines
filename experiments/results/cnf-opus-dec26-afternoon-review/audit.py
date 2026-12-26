"""Cross-check J26 tables and the six unlogged changes against the preserved raw reads."""
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import csv
import io
import json
import runpy
import subprocess

assert __debug__
root = Path("experiments/results")
noon = root / "cnf-opus-dec26-noon-review"
with redirect_stdout(io.StringIO()) as out:
    previous = runpy.run_path(str(noon / "audit.py"))
assert out.getvalue().encode() == (noon / "audit.json").read_bytes()
old, rows, archive, coverage, selected = (previous[k] for k in ("old", "rows", "archive", "coverage", "selected"))
read, table = old["read"], old["table"]
timing = table("j26-02-selected-times/originals.csv")
comp = table("j26-05-exclusions-comparisons/comparisons.csv")
absences = table("j26-05-exclusions-comparisons/exclusions.csv")
endpoints = table("j26-01-pair-endpoints/endpoints.csv", "digest")
assert timing.keys() == archive.keys()
assert comp.keys() == selected.keys() and absences.keys() == archive.keys() - selected.keys()
assert endpoints.keys() == {h for h in comp if comp[h]["chosen"]}
for h, row in timing.items():
    c = coverage[h]
    for k in ("id", "verdict", "timing", "timing_category", "timing_call", "timing_clock_plus_checker"):
        assert row[k] == c[k], (row["id"], k)
    if h not in comp:
        assert absences[h]["category"] == c["timing_category"]
        assert absences[h]["reasons"] == c["timing_missing"]
        continue
    a = comp[h]["call"]
    assert a == selected[h]["position"] and Decimal(row["timing_clock_plus_checker"]) == previous["sums"][a]
    assert c["comparison"] == comp[h]["comparison"]
    if h in endpoints:
        e, b = endpoints[h], comp[h]["chosen"]
        assert (e["timing"], e["comparator"]) == (a, b)
        assert rows[a][:2] == rows[b][:2] and rows[a][3]["arm"] != rows[b][3]["arm"]
        assert ("pair" in rows[a][3]) == ("pair" in rows[b][3]) == (e["pair_reconstructed"] == "True")
        if "pair" in rows[a][3]:
            assert rows[a][3]["pair"] == rows[b][3]["pair"]
            assert old["pairs"][e["id"]] == [a, b]

# Count (log, checked digest) independently of repeated calls, including unfinished ones.
grouped = defaultdict(set)
for p, (h, log, status, call) in rows.items():
    if h in archive:
        grouped[log, h].add(p)
failed = {k for k, ps in grouped.items() if not ps.intersection(previous["sums"])}
frozen = read("h26-04-union-by-log/union.json")
frozen_pairs = set()
with (root / "h26-04-union-by-log/log_originals.csv").open(newline="") as stream:
    for r in csv.DictReader(stream):
        frozen_pairs.add((r["log"], r["source"]))
assert frozen_pairs < grouped.keys()
(log, h), = grouped.keys() - frozen_pairs
assert h == old["only"] and (log, h) in failed
assert all(rows[p][2] == "timeout" for p in grouped[log, h])
before = frozen["outside_union"]["not_observed_in_any_log"]
missing = archive.keys() - {k[1] for k in grouped}
unseen = Counter(archive[d]["verdict"] for d in missing)
assert archive[h]["id"] not in frozen["outside_union"]["observed_detail"]
detail = {log: dict(status="failed", failed=len(grouped[log, h]))}
expected = {
    "rows.by_reason.failed: timeout": (frozen["rows"]["by_reason"]["failed: timeout"],
                                       sum(x[2] == "timeout" for x in rows.values())),
    "log_originals.by_status.failed": (frozen["log_originals"]["by_status"]["failed"], len(failed)),
    "log_originals.pairs": (frozen["log_originals"]["pairs"], len(grouped)),
    "outside_union.not_observed_in_any_log.UNSAT": (before["UNSAT"], unseen["UNSAT"]),
    "outside_union.not_observed_in_any_log.total": (before["total"], len(missing)),
    "outside_union.observed_detail." + archive[h]["id"]: ("absent", json.dumps(detail, sort_keys=True)),
}
with (root / "j26-06-change-log/differences.csv").open(newline="") as stream:
    changes = list(csv.DictReader(stream))
keys = ("table", "key", "field", "frozen")
entry = lambda r, f: tuple(r[k] for k in (*keys, f))
assert len(changes) == len({entry(r, "corrected_or_rebuilt") for r in changes}) == 23
assert {entry(r, "corrected_or_rebuilt") for r in changes if r["logged"] == "yes"} == {
    entry(r, "corrected") for r in previous["log"]}
assert {r["field"]: (r["frozen"], r["corrected_or_rebuilt"]) for r in changes if r["logged"] == "no"} == {
    field: (str(a), str(b)) for field, (a, b) in expected.items()}

manifest = previous["summary"]
assert manifest["task"] == "I26-07" and len(manifest["inputs"]) == 13 and len(manifest["files"]) == 5
assert all(sha256((root / k).read_bytes()).hexdigest() == v for k, v in manifest["inputs"].items())
assert manifest["changes"]["by_field"] == Counter(r["table"] + " " + r["field"] for r in previous["log"])
assert manifest["changes"]["by_source"] == Counter(r["source"] for r in previous["log"])
for key, value in read("j26-04-summary/summary.json")["rebuilt"].items():
    assert manifest[key] == value
reads = read("j26-08-tests/reads.json")
files = set(reads["files"])
assert len(files) == 48
commits = Counter()
for spec in reads["revisions"]:
    rev, path = spec.split(":", 1)
    commit = subprocess.check_output(["git", "rev-parse", rev], text=True).strip()
    data = subprocess.check_output(["git", "show", spec])
    commits[commit] += 1
    if path.startswith(str(root) + "/"):
        assert Path(path).read_bytes() == data
    else:
        driver, = [v for v in read("j26-02-selected-times/drivers.json")["drivers"].values()
                   if v["driver"] == path and commit.startswith(v["commit"])]
        assert sha256(data).hexdigest() == driver["driver_sha256"]
assert len(commits) == 8 and sum(commits.values()) == 14
print(json.dumps(dict(omitted=expected, entries=len(previous["log"]), changes=len(changes),
                      input_digests=len(manifest["inputs"]), output_digests=len(manifest["files"]),
                      checked=old["split"](archive), timed=old["split"](selected),
                      other=Counter(r["category"] for r in absences.values()),
                      comparisons=Counter(r["comparison"] for r in comp.values()),
                      files=len(files), historical_files_by_commit=commits),
                 indent=2, sort_keys=True))
