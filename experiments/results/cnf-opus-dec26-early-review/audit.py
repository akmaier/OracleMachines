"""Cross-check G26 against the earlier verified records and rehashed archive."""
from collections import Counter
import contextlib
import csv
from decimal import Decimal
from hashlib import sha256
import io
import json
from pathlib import Path
import runpy

assert __debug__
root = Path("experiments/results")
midnight = root / "cnf-opus-dec26-midnight-review"
with contextlib.redirect_stdout(io.StringIO()) as out:
    old = runpy.run_path(str(midnight / "audit.py"))
assert out.getvalue().encode() == (midnight / "audit.json").read_bytes()
unique = old["unique"]
replay = json.loads((midnight / "replay.json").read_bytes())
files = sorted(root.glob("g26-0*/*.*"))
assert len(files) == 15
tables = {}
for p in files:
    if p.suffix == ".json":
        json.loads(p.read_bytes(), object_pairs_hook=unique)
        continue
    with p.open(newline="") as stream:
        head, *rows = csv.reader(stream, delimiter="\t", strict=True)
    assert all(head) and len(set(head)) == len(head) and all(len(r) == len(head) for r in rows)
    tables[p.stem] = [dict(zip(head, r)) for r in rows]

# The omission is determined by the actual line in the frozen table.
joined = unique((int(x["line"]), x) for x in tables["links"])
assert len(joined) == len(replay["receipts"]) == 212
for rc in replay["receipts"]:
    n = rc["line"]
    table = old["tables"]["locations"][n-2]
    assert all(joined[n][k] == str(v) for k, v in rc.items())
    assert all(joined[n][k] == table[k] for k in ("receipt", "id", "omitted", "verdict", "outcome"))
    assert int(joined[n]["locations"]) == len(table["roles"].split())
recovered = {r["id"] for r in joined.values()}
lost = {i for (i, _), v in old["plans"].items() if v == "no replacement"}
assert len(recovered) == 209 and recovered & lost == {"02582", "random3__200_12"}

# Reconstruct the selected role sets from the raw records, independently of G26-04.
serial = {r["id"]: r for r in old["rows"].values() if r["pooled"] == "serial, no exit"}
calls = unique((r["id"], r) for r in tables["calls"])
assert serial.keys() == calls.keys() and len(calls) == 16
membership = {}
for i, row in serial.items():
    c = calls[i]
    roles = {"cnf": c["input"], c["witness_role"]: c["witness"]}
    if c["external_proof"]:
        roles["rup"] = c["external_proof"]
    assert c["input"] == row["source"]
    assert roles == dict(old["chosen"][row["source"]])
    receipt = old["am"]["read"]("cnf-opus-dec23-noon-review/replay.json")["records"][c["input"]]
    assert roles == receipt["hashes"]
    assert all(c["receipt_" + k] == receipt[k] for k in ("run", "call", "verifier"))
    assert all(c[k] == row[k] for k in ("match", "position", "verdict", "receipt_call", "receipt_run"))
    assert Decimal(row["clock_value"]) + Decimal(row["checker_value"]) == Decimal(row["component_sum"]) <= 10
    for role, d in roles.items():
        assert d not in membership
        membership[d] = (i, role)
assert len(membership) == 34
holders = old["copies"]
places = {(d, str(path.relative_to(root)), name or "-") for d in membership
          for path, name in old["am"]["members"][d]}
assert len(places) == len(tables["bytes"]) == 40
assert places == {(x["digest"], x["holder"], x["member"]) for x in tables["bytes"]}
only = {d for d in membership if len(holders[d]) == 1}
assert len(only) == 28 and all(holders[d] <= old["small"] for d in membership)
counts = {}
for deposits in (old["small"], old["full"]):
    n = str(len(deposits))
    critical = [x for x in tables["critical"] if x["collection"] == n]
    assert len(critical) == len(only)
    assert {(x["id"], x["role"], x["file"], x["digest"]) for x in critical} == {
        (*membership[d], next(iter(holders[d])), d) for d in only}
    pairs = {(x["id"], x["file"]) for x in critical}
    for x in critical:
        h = calls[x["id"]]["input"]
        surviving = [s for s in old["all_sets"][h]
                     if all(holders[d] & (deposits - {x["file"]}) for _, d in s)]
        assert x["outcome"] == ("verdict only" if surviving else "lost")
        assert not old["timed"][h].intersection(surviving)
    counts[n] = dict(critical_pairs=len(pairs), files=len({f for i, f in pairs}),
                     at_risk=len({i for i, f in pairs}),
                     outcomes=Counter({(x["id"], x["file"]): x["outcome"] for x in critical}.values()))
restored = Counter()
for r in tables["restore"]:
    i = r["id"]
    assert r["result"] == "accepted" and r["verifier"] == calls[i]["receipt_verifier"]
    assert all(serial[i][k.removeprefix("historical_")] == v for k, v in r.items() if k.startswith("historical_"))
    restored[i] += 1
assert restored == {i: max(len(holders[d]) for d in membership if membership[d][0] == i) for i in calls}

# Check the scope of the five negative claims independently in the archived log bytes.
alt = {x["digest"] for x in tables["roles"] if x["set"] == "surviving"}
logs = json.loads((root / "g26-05-alternate-timings/alternate_timings.json").read_bytes())["logs"]
assert len(alt) == 5 and len(logs) == 8
assert alt.isdisjoint(d for t in old["timed"].values() for s in t for _, d in s)
for p, digest in logs.items():
    data = (root / p).read_bytes()
    assert sha256(data).hexdigest() == digest
    assert all(d[:16].encode() not in data.lower() for d in alt)
print(json.dumps(dict(receipts=len(joined), mixed_outcomes=sorted(recovered & lost),
                      calls=Counter(x["verdict"] for x in calls.values()),
                      historical_match=Counter(x["match"] for x in calls.values()),
                      restored=Counter(calls[i]["verdict"] for i in restored.elements()),
                      digests=len(membership), members=len(places), single_holder=len(only),
                      single_by_role=Counter(membership[d][1] for d in only),
                      single_decoded_bytes=sum(int(x["decoded_bytes"]) for x in tables["bytes"] if x["digest"] in only),
                      critical=counts, logs=len(logs), absent_alternates=len(alt),
                      pins={str(p): sha256(p.read_bytes()).hexdigest() for p in files}), indent=2, sort_keys=True))
