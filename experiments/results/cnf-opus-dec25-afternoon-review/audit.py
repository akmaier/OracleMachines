"""Cross-check D25 against the recorded replay, exact producer tags and content."""
from collections import Counter
import contextlib
import io
import json
from hashlib import sha256
from pathlib import Path
import runpy

assert __debug__
root = Path("experiments/results")
noon = root / "cnf-opus-dec25-noon-review"
with contextlib.redirect_stdout(io.StringIO()) as stream:
    review = runpy.run_path(str(noon / "audit.py"))
assert stream.getvalue().encode() == (noon / "audit.json").read_bytes()
read = review["read"]
entries = review["sources"]
copies = review["morning"]["copies"]
accepted = review["morning"]["answers"]
selected = review["chosen"]
base = review["selected"]
extra = sorted(review["all_files"] - base)
assert len(extra) == 4 and len(entries) == 312
lists = root / "d25-02-recovery-export"
pins = read("d25-02-recovery-export/recovery_export.json")["pins"]
for p in pins:
    data = Path(p["path"]).read_bytes()
    assert len(data) == p["bytes"] and sha256(data).hexdigest() == p["sha256"]
replay = set((lists / "replay_files.txt").read_text().splitlines())
recovery = set((lists / "recovery_files.txt").read_text().splitlines())
assert {p["path"] for p in pins} == recovery and len(recovery) == 103
assert replay == review["files"] and len(replay) == 59
assert all(str(root / p) in recovery - replay for p in extra)


def count(files, sets):
    # Intersect the sole-holder dependencies of the sets available at baseline.
    vulnerable = set()
    losses = Counter()
    for h, keys in sets.items():
        sole = []
        for key in keys:
            holders = [copies[d] & files for _, d in key]
            if all(holders):
                sole.append({next(iter(s)) for s in holders if len(s) == 1})
        assert sole
        critical = set.intersection(*sole)
        if critical:
            vulnerable.add(h)
            losses.update(critical)
    labels = Counter(entries[h]["verdict"] for h in entries.keys() - vulnerable)
    return dict(SAT=labels["SAT"], UNSAT=labels["UNSAT"], n=sum(labels.values())), losses


rows = read("d25-01-backup-coverage/coverage.json")["combinations"]
assert len({tuple(sorted(x["added"])) for x in rows}) == len(rows) == 16
comparisons = []
for r in rows:
    added = set(r["added"])
    assert added <= set(extra)
    row = dict(added=sorted(added), extra_bytes=sum((root / p).stat().st_size for p in added))
    for label, sets in [("selected", selected), ("any_checked", accepted)]:
        got, losses = count(base | added, sets)
        assert got == r[label] and max(losses.values()) == r[label + "_worst"]
        row[label] = dict(surviving=got, worst=max(losses.values()), loss_pairs=sum(losses.values()))
    comparisons.append(row)
pairs = [r for r in comparisons if len(r["added"]) <= 2 and r["selected"]["surviving"]["n"] == 204
         and r["any_checked"]["surviving"]["n"] == 207 and r["any_checked"]["worst"] == 37]
assert len(pairs) == 1 and pairs[0]["extra_bytes"] == 7681316
partial = base | set(pairs[0]["added"])
_, loss43 = count(partial, accepted)
_, loss45 = count(base | set(extra), accepted)
added_losses = {p: n - loss45[p] for p, n in loss43.items() if n > loss45[p]}
assert sum(added_losses.values()) == 2 and sum(loss45.values()) == 116

# A receipt run can have several producer tags. Check all three parts of identity.
by_call = {(v["run"], v["call"], v["hashes"]["cnf"]): v["hashes"]
           for v in read("cnf-opus-dec23-evening-review/audit.json")["verified"]}
positions = {v["position"]: v for v in read("d25-06-timing-overlap/overlap.json")["records"]}
counts = Counter()
same, exact = set(), set()
for c in read("p24-08-unknowns/unknowns.json")["calls"]:
    h, run, pos = c["source"], c["run"], c["at"]
    tag = review["afternoon"]["producer"](review["rows"][pos], run)
    claim = positions.pop(pos)
    assert (claim["source"], claim["run"], claim["producer_tag"]) == (h, run, tag)
    witness = by_call.get((run, tag, h))
    assert claim["supported"] == bool(witness)
    receipt = entries[h]["set"]["receipt"]
    if not witness:
        counts["unsupported"] += 1
        continue
    assert claim["supported_hashes"] == witness
    identical = tuple(sorted(witness.items())) in selected[h]
    assert claim["relation"] == ("same set" if identical else "different set")
    if not identical:
        counts["different_set"] += 1
    else:
        same.add(h)
        if (run, tag) == (receipt["run"], receipt["call"]):
            exact.add(h)
            counts["receipt_call"] += 1
        elif run == receipt["run"]:
            counts["other_tag_same_run"] += 1
        else:
            counts["same_set_other_run"] += 1
assert not positions and same == {h for h, e in entries.items() if e["timed"]}
assert counts["different_set"] == 6 and counts["unsupported"] == 30
assert len(exact) == counts["receipt_call"] == 213
exceptions = {}
for h in sorted(same - exact):
    e = entries[h]
    r = e["set"]["receipt"]
    assert r["run"] == "D17-02" and e["verdict"] == "UNSAT"
    own = [row for pos, row in review["rows"].items()
           if pos.startswith("d17-02-budget/") and review["afternoon"]["producer"](row, r["run"]) == r["call"]]
    other = [row for pos, row in review["rows"].items()
             if pos.startswith("s19-02-quiet/") and review["afternoon"]["producer"](row, "S19-02") == r["call"]]
    x, y = own[0], other[0]
    assert len(own) == len(other) == 1 and x["replay"] == y["replay"] == "cert:ok"
    assert x["total_cpu"] > 10 >= y["total_cpu"]
    assert tuple(sorted(by_call["S19-02", r["call"], h].items())) in selected[h]
    exceptions[e["id"]] = dict(tag=r["call"], D17_02_seconds=str(x["total_cpu"]), S19_02_seconds=str(y["total_cpu"]))
assert sorted(exceptions) == ["02582", "02830"]

unverified = read("d25-07-unverified-cases/unverified_cases.json")
missing = Counter()
x251 = {r["digest"]: r for r in unverified["x251"]["records"]}
for r in read("d21-10-x251-misses/run.json")["rows"]:
    h = r["hash"]
    item = x251.pop(h)
    assert (item["id"], item["truth"]) == (r["id"], r["truth"])
    if h in entries:
        assert (r["id"], r["truth"]) == (entries[h]["id"], entries[h]["verdict"])
    else:
        assert not copies.get(h)
        missing[r["truth"]] += 1
assert not x251 and missing == {"SAT": 8, "UNSAT": 14}
as9 = read("r24-01-as9-portable/portable.json")["repository"]
reported = {r["full_digest"]: r for r in unverified["as9"]["records"]}
certified = Counter(c["name"] for c in as9["calls"] if c["result"] == "certified")
for e in as9["entries"]:
    row = reported.pop(e["full_digest"])
    assert row["canonical_digest"] == e["canonical_digest"]
    assert row["certified_calls"] == certified[e["name"]]
    for h in (e["full_digest"], e["canonical_digest"]):
        assert h not in entries and not copies.get(h)
assert not reported and len(as9["entries"]) == 12 and len(certified) == 10 and sum(certified.values()) == 60
print(json.dumps(dict(comparisons=comparisons, pair=pairs[0], timing=counts, same_set_inputs=len(same),
                      two_deposit_extra_losses=added_losses, same_tag_different_run=exceptions,
                      receipt_call_inputs=len(exact), missing_receipt_calls=sorted(entries[h]["id"] for h in same - exact),
                      x251_missing=missing, as9_manifest=len(as9["entries"]), as9_with_success=len(certified)),
                 indent=2, sort_keys=True))
