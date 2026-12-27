"""Audit the archived E27 counts by individual call, original and reason."""
from decimal import Decimal
import subprocess
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from pathlib import Path
import io
import json
import runpy

assert __debug__
prev = Path("experiments/results/cnf-opus-dec27-afternoon-review")
with redirect_stdout(io.StringIO()) as log:
    base = runpy.run_path(str(prev / "audit.py"))
assert log.getvalue().encode() == (prev / "audit.json").read_bytes()
raw, old, selected, archive, timed, read, records, index, by, condition, split = (
    base[k] for k in ("raw", "old", "selected", "archive", "timed", "read", "records", "index", "by", "condition", "split"))


# The earlier audit identifies the populations independently of E27's 42 displayed rows.
ledger = records("e27-08-record/record.csv")
assert len(ledger) == len({row["denominator"] for row in ledger}) == 42
for r, t in zip(ledger, base["ledger"], strict=True):
    assert all(r[k] == t[k] for k in r.keys() & t.keys())
    assert r["total_basis"] == ("fresh" if t["status"] == "recounted" else "partly inherited")
    assert r["split_basis"] == ("unavailable (blank)" if not t["SAT"] else r["total_basis"])
    if t["SAT"]:
        assert int(r["SAT"]) + int(r["UNSAT"]) == int(r["total"])
    else:
        assert not r["UNSAT"]
assert sum(bool(r["interpretations"]) for r in ledger) == 29
assert sum(bool(r["receipt_scope"]) for r in ledger) == 9
trace = records("e27-02-trace/fields.csv")
assert len(trace) == 556 and all(r["status"] == "ok" for r in trace)
observed = records("e27-01-totals/observed.csv")
assert len(observed) == 5
for r in observed:
    row, = [t for t in ledger if t["denominator"] == r["denominator"]]
    assert row["total"] == r["observed_total"]
    if row["unit"] == "selected calls":
        # The frozen comparison table omits a split that its source actually supports.
        assert not row["SAT"] and not row["UNSAT"]
        assert Counter(archive[raw[p][0]]["verdict"] for p in base["calls"]) == {
            k: int(r["observed_" + k]) for k in ("SAT", "UNSAT")}
    else:
        assert all(row[k] == r["observed_" + k] for k in ("total", "SAT", "UNSAT"))
assert int(ledger[11]["total"]) == len(base["sides"] | base["calls"].keys()) == 332
assert set(ledger[6]["unresolved_ids"].split()) == {archive[h]["id"] for h, _ in base["prior"]}
assert set(ledger[19]["unresolved_ids"].split()) == {r["id"] for r in records("d27-06-origins/x251.csv")}

# Any list member can become first. An input contributes inevitably iff every member qualifies.
locate = base["morning"]["locate"]
ranges = read("e27-04-orders/ranges.json")
counts = {}
for key, field, predicate in (
        ("first_qualifying_elsewhere", "qualifying_records", lambda p, q: p != q),
        ("strongest_another_call", "strongest_records", lambda p, q: bool(q) and p != q),
        ("strongest_not_a_call_row", "strongest_records", lambda p, q: not q)):
    groups = defaultdict(set)
    for h in timed:
        p = selected[h]["position"]
        positions = [locate(ref, h) for ref in archive[h][field]]
        flags = [predicate(p, q) for q in positions]
        if flags[0]:
            groups["saved_order"].add(h)
        if all(flags):
            groups["minimum"].add(h)
        if any(flags):
            groups["maximum"].add(h)
        if p not in positions and any(flags):
            groups["membership"].add(h)
    assert groups["minimum"] == groups["membership"]
    counts[key] = {}
    for kind, members in groups.items():
        ref = (ranges["membership_counts_invariant"][key] if kind == "membership" else ranges["ranges"][key][kind])
        totals = dict(total=len(members), SAT=0, UNSAT=0)
        totals.update(Counter(archive[h]["verdict"] for h in members))
        assert all(ref[k] == n for k, n in totals.items())
        if "ids" in ref:
            assert ref["ids"] == sorted(archive[h]["id"] for h in members)
        counts[key][kind] = totals

# Check copied observations against the actual archived files at their original commits.
copies = records("e27-05-copied/fields.csv")
sources = {"r19_08": "f6eb96e98:experiments/results/r19-08-skyscrapers9",
           "t19_24": "ce3bc2e98:experiments/results/t19-24-quiet/r19-08"}
assert {r["id"] for r in copies} == set(ledger[9]["unresolved_ids"].split())
assert {(r["selected"], r["field"]) for r in copies} == {
    (p, k) for p in base["calls"] if raw[p][0] in base["by_kind"]["copied"] for k in sources}
frequency = Counter()
for k, path in sources.items():
    data = subprocess.check_output(["git", "show", path + "/eval.jsonl"])
    manifest = json.loads(subprocess.check_output(["git", "show", path + "/manifest.json"]))
    for n, line in enumerate(data.splitlines(), 1):
        a = json.loads(line, parse_float=Decimal)
        r, = [c for c in copies if c["field"] == k and c["id"] == a["name"]]
        h, _, _, call = raw[r["selected"]]
        assert int(r["source_line"]) == n and r["source"] == path + "/eval.jsonl"
        assert [x["sha256"] for x in manifest if x["name"] == a["name"]] == [h]
        assert "arm" not in a and call[k] == {key: a[key] for key in ("result", "cpu")}
        assert (r["copied_result"], Decimal(r["copied_cpu"])) == (a["result"], a["cpu"])
        frequency[a["result"], a["cpu"]] += 1
assert len(copies) == sum(frequency.values()) == 8
for r in copies:
    assert int(r["time_only_candidates"]) == frequency[r["copied_result"], Decimal(r["copied_cpu"])]

# Rebuild the six numerical corrections using the raw log entries and the checked IDs.
pairs = defaultdict(list)
outside_fit = 0
for h, log_name, cls, a in raw.values():
    if h in archive:
        pairs[log_name, h].append(cls)
    elif cls == "fit":
        outside_fit += 1
unobserved = archive.keys() - {h for _, h in pairs}
failed = {k for k, outcomes in pairs.items() if not set(outcomes) & {"fit", "over"}}
target, = [k for k in pairs if archive[k[1]]["id"] == "d9748eb30378b8eb"]
assert target in failed and pairs[target] == ["timeout"] * 9
corrections = {
    "rows.by_class (fit outside the 312)": outside_fit,
    "log_originals.by_status.failed": len(failed),
    "log_originals.pairs": len(pairs),
    "outside_union.not_observed_in_any_log.UNSAT": sum(archive[h]["verdict"] == "UNSAT" for h in unobserved),
    "outside_union.not_observed_in_any_log.total": len(unobserved),
    "outside_union.observed_detail.d9748eb30378b8eb": {target[0]: dict(failed=9, status="failed")},
}
entries = records("e27-06-changes/entries.csv")
assert len(entries) == 8 and {r["field"] for r in entries if r["kind"] != "editorial label"} == corrections.keys()
for r in entries:
    if r["field"] in corrections:
        assert json.loads(r["recount"]) == json.loads(r["corrected_logged"]) == corrections[r["field"]]

saved = read("e27-03-saved/fields.json")["saved"]
assert sorted(v["compared"] for v in saved.values()) == [63, 90, 90] and all(not v["differ"] for v in saved.values())
cases = read("e27-03-saved/cases.json")["cases"]
assert cases["file alone"]["exit"] == 2 and cases["file + saved 313"]["exit"] == 1
assert any("checked.total: disagreement" in x for x in cases["file + saved 313"]["lines"])
probes = read("e27-07-isolated/cases.json")["cases"]
assert len(probes) == 11 and all(x["isolated_and_clean"] for x in probes.values())
misses = sorted(k for k, x in probes.items() if x["edits"] and not any(x["exits"].values()))
assert len(misses) == 3
print(json.dumps(dict(checked=split(archive), qualifying=split(timed), excluded=split(archive.keys() - timed),
                      totals=Counter(r["total_basis"] for r in ledger), splits=Counter(r["split_basis"] for r in ledger),
                      positions=len(base["union"]), order=counts, copied_fields=len(copies),
                      ambiguous_fields=sum(n for n in frequency.values() if n > 1), corrections=corrections,
                      saved_slots={k: v["compared"] for k, v in saved.items()}, undetected=misses),
                 sort_keys=True, indent=2))
