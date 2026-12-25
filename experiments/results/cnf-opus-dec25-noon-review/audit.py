"""Cross-check the C25 receipts against original logs and archived verification records.

Run with assertions enabled at the repository root. This is a review of prior
outputs. No producer runs and no historical clock is updated.
"""
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from pathlib import Path
import io
import json
import runpy

assert __debug__
root = Path("experiments/results")


def read(path):
    return json.loads((root / path).read_bytes())


def review(name):
    stream = io.StringIO()
    directory = root / ("cnf-opus-" + name + "-review")
    with redirect_stdout(stream):
        module = runpy.run_path(str(directory / "audit.py"))
    assert stream.getvalue().encode() == (directory / "audit.json").read_bytes()
    return module


morning = review("dec25-morning")
afternoon = review("dec24-afternoon")
manifest = read("c25-07-portable-manifest/manifest.json")["manifest"]
sources = {r["source"]: r for r in manifest}
assert len(sources) == len(manifest) == 312 and sources.keys() == morning["archive"].keys()
exports = read("c25-08-isolated-manifest/isolated.json")["limits"]["export"]
lookup = {(r["original"], r["role"], r["member"], r["sha256"])
          for r in read("c25-01-unlisted-lookup/lookup.json")["lookup"]}
extra = set()
roles = Counter()
receipts = set()
deposits = set()
bare = {r["id"]: r for r in read("cnf-opus-dec16-noon/proof-checks.json")}
for h, entry in sources.items():
    record = morning["archive"][h]
    assert all(record[k] == entry[k] for k in ("id", "verdict", "timed", "timeout_only"))
    s = entry["set"]
    r = s["receipt"]
    receipts.add(r["file"])
    if "check_record" in r:
        receipts.add(r["check_record"].split(" ")[0])
        b = bare[entry["id"]]
        assert b["sha256"] == h and b["positive"] and b["sat_control_rejected"] and b["bare_empty_rejected"]
    assert entry["timeout_only"] == r.get("recorded_timeout", False)
    hashes = tuple(sorted((k, x["sha256"]) for k, x in s["roles"].items()))
    assert hashes in morning["replay"][h]
    assert len(morning["replay"][h]) == 1 + entry["other_accepted_sets"]
    for role, x in s["roles"].items():
        roles[role] += 1
        deposits.add(x["deposit"])
        assert (Path(x["deposit"]), x["member"]) in morning["members"][x["sha256"]]
        if not x["listed_in_i22_05"]:
            extra.add((h, role, x["member"], x["sha256"]))
assert len(lookup) == 14 and len(extra) == 10 and extra < lookup
assert len(deposits) == 41 and len(receipts) == 4 and len(exports["receipts"]) == 3
files = deposits | receipts | set(exports["checker_import_closure"]) | {e["companion"]["file"] for e in manifest}
files.add(str(root / "c25-07-portable-manifest/manifest.json"))
assert len(files) == exports["files"] == 59
assert sum(Path(p).stat().st_size for p in files) == exports["bytes"]
timeouts = read("c25-06-timeout-trace/trace.json")["summary"]["originals"]
assert sorted(e["id"] for e in manifest if e["timeout_only"]) == sorted(timeouts) == ["02498", "02902"]
for rid, r in timeouts.items():
    e = sources[r["input"]]
    assert e["id"] == rid and not e["timed"] and r["distinct_certificates"] == 1
    assert e["set"]["roles"]["cert.json"]["sha256"] == r["certificate"]

# The 41-file export contains one selected set per input. Count other locations
# only when the digest actually occurs in another deposit in the export.
selected = {str(Path(p).relative_to(root)) for p in deposits}
vulnerable = {}
for h, entry in sources.items():
    critical = set()
    for x in entry["set"]["roles"].values():
        locations = morning["copies"][x["sha256"]] & selected
        assert locations
        if len(locations) == 1:
            critical.update(locations)
    if critical:
        vulnerable[h] = sorted(critical)
assert set(morning["details"]) <= {sources[h]["id"] for h in vulnerable}

# Cross-check by omission, keeping the set choice and the file universe separate.
chosen = {h: {tuple(sorted((k, x["sha256"]) for k, x in e["set"]["roles"].items()))}
          for h, e in sources.items()}
all_files = {str(p.relative_to(root)) for p in morning["paths"]}


def omissions(files, accepted):
    eligible = set(sources)
    losses = {}
    for missing in sorted(files):
        remaining = files - {missing}
        lost = {h for h, sets in accepted.items()
                if not any(all(morning["copies"][d] & remaining for _, d in key) for key in sets)}
        eligible -= lost
        losses[missing] = len(lost)
    if files == selected and accepted is chosen:
        assert eligible == sources.keys() - vulnerable.keys()
    if files == all_files and accepted is morning["answers"]:
        assert {sources[h]["id"] for h in sources.keys() - eligible} == morning["details"].keys()
    return dict(surviving=Counter(sources[h]["verdict"] for h in eligible), total=len(eligible),
                worst=max(losses.values()), losses=losses)


availability = {str(len(files)): dict(chosen=omissions(files, chosen),
                                      any_checked=omissions(files, morning["answers"]))
                for files in (selected, all_files)}

# Use the actual per-run producer tag and independently replayed hashes. In
# particular the comparison label is not sufficient to identify a T19-23 call.
rows = afternoon["timing_rows"]()
matched = {(r["run"], r["call"], r["hashes"]["cnf"]) for r in
           read("cnf-opus-dec23-evening-review/audit.json")["verified"]}
positions = {r["position"]: r for r in read("c25-05-timing-inputs/timing_inputs.json")["positions"]}
seen = set()
table = Counter()
counts = defaultdict(Counter)
for c in read("p24-08-unknowns/unknowns.json")["calls"]:
    pos, h, batch = c["at"], c["source"], c["run"]
    raw = rows[pos]
    tag = afternoon["producer"](raw, batch)
    assert raw.get("cpu", raw.get("worker_cpu")) + raw["checker_cpu"] <= 10
    key = batch, tag, h
    support = key in matched
    if support:
        seen.add(key)
    clean = "exit" in raw
    if clean:
        assert raw["exit"]["returncode"] == 0
    pooled = batch == "K20-22"
    cls = "clean exit" if clean else ("pooled, no exit" if pooled else "serial, no exit")
    p = positions.pop(pos)
    assert p["source"] == h and p["verdict"] == sources[h]["verdict"]
    assert p["unsupported_join"] == (not support) and p["cls"] == cls
    table[cls, support] += 1
    counts[h][cls, support] += 1
assert not positions and seen == matched and len(seen) == 252
assert set(counts) == {h for h, e in sources.items() if e["timed"]}
assert all(any(support for cls, support in group) for group in counts.values())
assert table == {("clean exit", False): 5, ("pooled, no exit", True): 199,
                 ("serial, no exit", True): 53, ("serial, no exit", False): 25}
clean_ids = {h for h, group in counts.items() if group["clean exit", False]}
assert clean_ids == {h for h, group in counts.items() if group["serial, no exit", False]}
result = dict(inputs=len(sources), roles=roles, deposits=len(selected), receipts=sorted(receipts),
              availability=availability, remaining_chosen_ids=sorted(sources[h]["id"]
                                                                     for h in sources.keys() - vulnerable.keys()),
              files=len(files), export_bytes=exports["bytes"], lookup_keys_used=len(extra),
              timing=[dict(clock=cls, matched=support, positions=n,
                           inputs_by_verdict=Counter(sources[h]["verdict"] for h, v in counts.items()
                                                     if v[cls, support]))
                      for (cls, support), n in sorted(table.items())],
              clean_exit_inputs={sources[h]["id"]: counts[h]["serial, no exit", True] for h in clean_ids},
              single_loss_for_selected_sets_in_export=Counter(sources[h]["verdict"] for h in vulnerable),
              single_loss_for_any_checked_set_in_full_archive=len(morning["details"]))
print(json.dumps(result, indent=2, sort_keys=True))
