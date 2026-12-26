"""Reconcile the archived changes, identities, populations and eligibility by row."""
from collections import Counter
from contextlib import redirect_stdout
from hashlib import sha256
from pathlib import Path
import csv
import io
import json
import runpy

assert __debug__
root = Path("experiments/results")
afternoon = root / "cnf-opus-dec26-afternoon-review"
with redirect_stdout(io.StringIO()) as out:
    previous = runpy.run_path(str(afternoon / "audit.py"))
assert out.getvalue().encode() == (afternoon / "audit.json").read_bytes()
noon = previous["previous"]
old, raw, selected = previous["old"], previous["rows"], previous["selected"]
archive, coverage, read = previous["archive"], previous["coverage"], previous["read"]
report = read("k26-08-coverage/coverage.json")
assert all(c["agree"] for c in report["cross_checks"]) and len(report["cross_checks"]) == 17


def records(name):
    with (root / name).open(newline="") as stream:
        return list(csv.DictReader(stream, strict=True))


def index(rows):
    by_key = {(r["table"], r["key"], r["field"]): r for r in rows}
    assert len(by_key) == len(rows)
    return by_key


legacy = index(noon["log"])
complete = index(records("k26-01-complete-changes/changes.csv"))
binding = index(records("k26-03-change-sources/bindings.csv"))
assert len(complete) == 23 and len(legacy) == 17
assert complete.keys() == binding.keys() == index(previous["changes"]).keys()
assert legacy.items() <= complete.items()
for k in complete:
    r = complete[k]
    assert r["source"] == binding[k]["explanation"]
    if k not in legacy:
        assert k[:2] == ("h26-04-union-by-log/union.json", "(summary)")
        assert (r["frozen"], r["corrected"]) == tuple(map(str, previous["expected"][k[2]]))
summary = read("k26-01-complete-changes/tables.json")
assert summary["changes"] == dict(total=len(complete), by_field=Counter(" ".join((k[0], k[2])) for k in complete),
                                  by_source=Counter(r["source"] for r in complete.values()))
assert set(summary["files"]) == set(previous["manifest"]["files"])
assert {k: v for k, v in summary.items() if k not in ("files", "changes")} == {
    k: v for k, v in previous["manifest"].items() if k not in ("files", "changes")}
for name, digest in summary["files"].items():
    folder = "k26-01-complete-changes" if name == "changes.csv" else "i26-07-corrected-tables"
    assert sha256((root / folder / name).read_bytes()).hexdigest() == digest

# Derive the eligibility exclusion and named comparison type at each original position.
observations = old["table"]("k26-04-eligibility/selected.csv", "selected")
assert observations.keys() == {r["position"] for r in selected.values()}
kinds, untimed, reasons, overruns = Counter(), Counter(), Counter(), Counter()
for h, a in archive.items():
    if h not in selected:
        condition = coverage[h]["timing_missing"]
        untimed[condition] += 1
        reasons.update(condition.split(";"))
        continue
    p = selected[h]["position"]
    src, log, status, call = raw[p]
    assert src == h and status == "fit" and call.get("exit") is None
    r = observations[p]
    assert r["id"] == a["id"] and r["verdict"] == a["verdict"] and r["eligible"] == "False"
    other = [b for b in old["by_source"][h] if raw[b][1] == log and raw[b][3].get("arm") != call.get("arm")]
    if "pair" in call:
        kind = "paired"
        partner, = [b for b in other if raw[b][3].get("pair") == call["pair"]]
        assert raw[partner][2] == "timeout"
    elif other:
        kind = "unpaired"
    elif "r19_08" in call or "t19_24" in call:
        kind = "copied"
    else:
        kind = "missing"
    assert r["comparator_kind"] == kind
    assert r["missing"] == ("exit" if kind == "paired" else "same-run comparator;exit")
    kinds[kind] += 1
assert kinds == Counter(paired=3, unpaired=9, copied=4, missing=199)
assert sum(untimed.values()) == 97 and sum(reasons.values()) == 107
pairs = records("k26-04-eligibility/pairs.csv")
seen = set()
for p in pairs:
    key = p["log"], p["section"], p["digest"], int(p["pair"])
    assert key not in seen
    seen.add(key)
    a, b = noon["pairs"][key]
    assert p["outcome"] == " / ".join(sorted([raw[a][2], raw[b][2]]))
    assert p["population"] == ("checked" if p["digest"] in archive else "AS9")
    assert all(raw[x][3].get("exit") is None for x in (a, b))
    assert p["eligible"] == "False" and p["missing"] == "exit"
assert seen == noon["pairs"].keys()
for h, log, status, call in raw.values():
    if status == "over":
        overruns[archive[h]["id"]] += 1
assert sum(overruns.values()) == 17
rows = report["rows"]
assert [(r["total"], r["SAT"], r["UNSAT"]) for r in rows] == [
    (312, 169, 143), (215, 123, 92), (97, 46, 51), (215, 123, 92), (24, 16, 8), (12, 6, 6), (22, 8, 14),
    (480, "", ""), (23, "", "")]
assert all({k: str(v) for k, v in a.items()} == b for a, b in
           zip(rows, records("k26-08-coverage/coverage.csv"), strict=True))
assert {k: r["exit"] for k, r in report["reader"]["runs"].items()} == {"original": 4, "companion": 0}
print(json.dumps(dict(checked=old["split"](archive), timed=old["split"](selected),
                      serial=old["split"](old["serial"]), pooled=old["split"](old["timed"] - old["serial"]),
                      legacy=len(legacy), complete=len(complete), counts_by_kind=kinds, eligible=0,
                      overruns=overruns, disjoint=untimed, overlapping=reasons, cross_checks=17,
                      paired_by_population=Counter(p["population"] for p in pairs)), sort_keys=True, indent=2))
