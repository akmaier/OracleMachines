"""Cross-check L26 against the earlier independent raw-log audit and all cited tables."""
from collections import Counter
from contextlib import redirect_stdout
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import io
import json
import re
import runpy
import subprocess

assert __debug__
root = Path("experiments/results")
prev = root / "cnf-opus-dec26-evening-review"
with redirect_stdout(io.StringIO()) as stream:
    audit = runpy.run_path(str(prev / "audit.py"))
assert stream.getvalue().encode() == (prev / "audit.json").read_bytes()
raw, old, selected = audit["raw"], audit["old"], audit["selected"]
archive, coverage, read, records = (audit[k] for k in ("archive", "coverage", "read", "records"))
report = read("l26-06-report/report.json")
assert all(r["status"] == "verified" for r in report["rows"])
checks = [c["check"] for c in report["cross_checks"] if c["agree"]]
assert len(checks) == len(set(checks)) == len(report["cross_checks"]) == 25
assert [(r["total"], r["SAT"], r["UNSAT"]) for r in report["rows"]] == [
    (312, 169, 143), (215, 123, 92), (97, 46, 51), (215, 123, 92), (12, 6, 6),
    (22, 8, 14), (480, "", ""), (60, "", ""), (23, "", "")]
for role, code, entries in [("original", 4, 17), ("companion", 0, 23)]:
    inp = report["inputs"][role]
    assert (inp["exit"], inp["entries"], inp["role_check"]) == (code, entries, "passed")
    for name, digest in inp["files"].items():
        folder = ("k26-01-complete-changes" if role == "companion" and name in ("changes.csv", "tables.json")
                  else "i26-07-corrected-tables")
        assert sha256((root / folder / name).read_bytes()).hexdigest() == digest
        if name == "changes.csv":
            assert len(records(folder + "/" + name)) == entries

# Join by digest and position before counting, even when two rows have equal totals.
calls = records("l26-02-categories/observations.csv")
inputs = records("l26-03-exclusions/inputs.csv")
members = records("l26-03-exclusions/memberships.csv")
over = records("l26-03-exclusions/overruns.csv")
assert {r["digest"] for r in calls} == selected.keys() and len(calls) == len(selected)
assert {r["digest"] for r in inputs} == archive.keys() - selected.keys() and len(inputs) == 97
for r in calls + inputs + members:
    a = archive[r["digest"]]
    assert (r["id"], r["verdict"]) == (a["id"], a["verdict"])
for r in calls:
    h, p = r["digest"], r["call"]
    assert selected[h]["position"] == p and raw[p][0] == h == r["call_digest"]
    assert raw[p][2] == r["call_class"] == "fit"
    assert r["kind"] == audit["observations"][p]["comparator_kind"]
    assert r["mode"] == ("serial" if h in old["serial"] else "pooled")
assert Counter((r["digest"], r["reason"]) for r in members) == Counter(
    (r["digest"], reason) for r in inputs for reason in coverage[r["digest"]]["timing_missing"].split(";"))
assert len(members) == 107
for r in inputs:
    c = coverage[r["digest"]]
    assert r["combination"] == c["timing_missing"] and r["category"] == c["timing_category"]
    assert int(r["reasons"]) == len(r["combination"].split(";"))
    assert int(r["over_rows"]) == int(c["rows_over"]) and int(r["unfinished_rows"]) == int(c["rows_unfinished"])
combos = Counter(r["combination"].replace(";", " + ") + " (" + r["verdict"] + ")" for r in inputs)
assert report["exclusion_combinations"] == combos
for field, counts in report["named_counts"].items():
    rows = coverage.values() if field == "timing_category" else calls
    assert Counter({k: v for k, v in counts.items() if v}) == Counter(r[field] + " " + r["verdict"] for r in rows)

assert {r["position"] for r in over} == {p for p, (_, _, k, _) in raw.items() if k == "over"} and len(over) == 17
for r in over:
    h, _, _, a = raw[r["position"]]
    assert r["original"] == archive[h]["id"] and r["verdict"] == archive[h]["verdict"]
    assert Decimal(r["sum"]) == a[r["clock_field"]] + a["checker_cpu"] > 10
    assert Decimal(r["clock"]) == a[r["clock_field"]] and Decimal(r["checker"]) == a["checker_cpu"]
inside = {p for p, (h, _, _, _) in raw.items() if h in archive}
assert (len(inside), len({raw[p][0] for p in inside}), len(raw) - len(inside)) == (408, 220, 72)
fit = {p for p in inside if raw[p][2] == "fit"}
unmatched = fit - old["matched"]
exits = {p for p in fit if raw[p][3].get("exit") is not None}
for p in exits:
    h, _, _, call = raw[p]
    event = call["exit"]["last_event"]
    assert call["exit"]["returncode"] == 0 and call["exit"]["signal"] is None
    assert event["sha256"] == h and event["final"] == "certified"
    assert event["answer"] is True and archive[h]["verdict"] == "SAT"
assert (len(fit), len(unmatched), len(exits)) == (282, 30, 5) and exits <= unmatched
assert len(old["identical"]) == 246
pairs = Counter(r["population"] + " " + r["outcome"] for r in audit["pairs"])
assert pairs == {"AS9 fit / fit": 30, "AS9 timeout / timeout": 6, "checked fit / timeout": 9,
                 "checked over / timeout": 4, "checked timeout / timeout": 11}

# Determine the precise difference between the replay files and the Markdown links.
moved = read("l26-07-moved/files.json")
paths = set(moved["files"])
assert len(paths) == 70 and sum(Path(p).stat().st_size for p in paths) == moved["bytes"] == 3066048
for p, meta in moved["files"].items():
    assert Path(p).stat().st_size == meta["bytes"]
    assert subprocess.check_output(["git", "hash-object", p], text=True).strip() == meta["blob"]
md = (root / "l26-06-report/report.md").read_text()
links = {str(root / p) for p in re.findall(r"\]\(\.\./([^)]*)\)", md)}
assert links == {str(root / p) for row in report["rows"] for p in row["sources"]}
missing = sorted(links - paths)
assert len(links) == 16 and len(missing) == 4
assert set(missing) == {str(root / p) for p in ("l26-02-categories/observations.csv",
    "l26-03-exclusions/inputs.csv", "l26-03-exclusions/memberships.csv", "l26-03-exclusions/overruns.csv")}
extra = {p: dict(bytes=Path(p).stat().st_size, sha256=sha256(Path(p).read_bytes()).hexdigest()) for p in missing}
print(json.dumps(dict(checked=old["split"](archive), timed=old["split"](selected),
    excluded=old["split"](archive.keys() - selected.keys()), memberships=len(members), cross_checks=len(checks),
    checked_positions=len(inside), checked_with_rows=220, fit=len(fit), unmatched=len(unmatched),
    unmatched_clean_exits=len(exits), pairs=pairs, working_files=len(paths), linked_tables=len(links),
    linked_outside_trace=extra, working_files_with_links=len(paths | links),
    extra_bytes=sum(e["bytes"] for e in extra.values())), sort_keys=True, indent=2))
