"""Reconcile checker output with execution logs, matching individual calls before inputs."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

if not __debug__:
    raise RuntimeError("Enable assertions for the review")

R = Path("experiments/results")
work = Path(sys.argv[1])


def read(path):
    return json.loads(path.read_bytes())


def repeated(name, prior):
    b = (work / name).read_bytes()
    assert b == (R / prior).read_bytes(), name
    return json.loads(b)


reports = {}
for f in sorted(R.glob("r24-0*/*.json")):
    path = f.relative_to(R)
    repeated("runs/" + str(path), path)
    reports[str(path)] = sha256(f.read_bytes()).hexdigest()
assert len(reports) == 9
missing = read(R / "r24-02-missing-files/missing.json")
controls = Counter(case["outcome"].split(":")[0] for group in missing["controls"].values()
                   for case in group["cases"].values())
assert controls == {"accepted": 2, "unavailable": 5}
assert len(missing["rejections"]) == 4 and all(
    r["outcome"] == "rejected" for r in missing["rejections"].values())
assert len(missing["absent"]) == 12 and all(
    r["outcome"].startswith("unavailable:") for r in missing["absent"])

base = repeated("replay258.json", "cnf-opus-dec23-noon-review/replay.json")["records"]
more = read(work / "extra.json")
proofs = repeated("proofs.json", "cnf-opus-dec16-noon/proof-checks.json")
morning = repeated("dec24-morning.json", "cnf-opus-dec24-morning-review/audit.json")
repeated("dec24-early.json", "cnf-opus-dec24-early-review/audit.json")
recon = read(R / "r24-08-portable-reconcile/reconcile.json")
originals = recon["originals"]
verified = {h: x["label"] for h, x in base.items()}
assert len(verified) == 258 and all(x["hashes"]["cnf"] == h for h, x in base.items())
bound = {}


def record(h, run, tag, digest, kind, complete):
    key = (h, run, tag)
    assert key not in bound
    bound[key] = dict(digest=digest, kind=kind, complete=complete)


for row in more:
    h = row["hashes"]["cnf"]
    assert verified.setdefault(h, row["label"]) == row["label"]
    if row["logged"]:
        role = row["logged"]
        record(h, row["run"], row["call"], row["hashes"][role], role, "rup" not in row["hashes"])
assert len(verified) == 300
proof_log = {x["id"]: x for x in map(json.loads, (R / "cnf-opus-dec16-noon/proof-audit.jsonl").read_text().splitlines())}
for row in proofs:
    h = row["sha256"]
    entry = proof_log[row["id"]]
    assert entry["sha256"] == h and h not in verified and entry["checked"] and row["positive"]
    assert row["sat_control_rejected"] and row["bare_empty_rejected"]
    verified[h] = "UNSAT"
    record(h, "cnf-opus-dec16-noon", row["id"], entry["proof_sha256"], "rup", True)
assert verified == {h: x["verdict"] for h, x in originals.items()} and len(verified) == 312
for row in morning["k20_21"]:
    role = "cert.json" if row["needs_proof"] else "model.json"
    record(row["source"], "K20-21", row["tag"], row["witness"], role, not row["needs_proof"])

indexed = {(r["source"], r["run"], r["call"]) for r in recon["invocations"]
           if r["identified"] == "witness digest"}
assert len(indexed) == 40 and indexed == bound.keys()
calls = read(R / "p24-08-unknowns/unknowns.json")["calls"]
positions = {r["at"]: (r["source"], r["run"], r["call"]) for r in calls}
assert len(positions) == len(calls) == 282
frequency = Counter(positions.values())
timed = set(frequency)
assert Counter(frequency.values()) == {1: 257, 5: 5}
assert all(k[1] == "T19-23" and k not in indexed for k, n in frequency.items() if n > 1)
for row in morning["k20_21"]:
    assert positions[f"k20-21-r1908-fresh/run.json $.rows[{row['position']}]"] == (
        row["source"], "K20-21", row["tag"])
whole = {k for k, v in bound.items() if v["complete"]}


def sources(keys):
    return {k[0] for k in keys}


def counts(keys):
    return dict(calls=len(keys), originals=len(sources(keys)),
                verdicts=Counter(verified[h] for h in sources(keys)))


assert sources(timed) == {h for h, v in originals.items() if v["timing"] == "fit"}
assert sources(bound) == {h for h, v in originals.items() if v["identified"] == "witness digest"}
assert len(whole) == 33 and len(sources(whole)) == 24
assert len(timed & indexed) == 12 and len(timed & whole) == 6

# Test the one extra input a join on source alone would count.
different, = (sources(timed) & sources(bound)) - sources(timed & indexed)
assert different.startswith("63d05239")
old = {v["digest"] for k, v in bound.items() if k[0] == different}
later = {r["hashes"]["cert.json"] for r in read(R / "cnf-opus-dec23-evening-review/audit.json")["verified"]
         if (different, r["run"], r["call"]) in timed and r["hashes"]["cnf"] == different}
assert len(old) == len(later) == 1 and old.isdisjoint(later)
assert base[different]["hashes"]["cert.json"] in later
saved = runpy.run_path(str(R / "cnf-opus-dec23-noon-review/replay.py"))
first = saved["archive"](str(saved["DEC14"]))["02582__v7.cert.json"]
second = saved["payload"]("experiments/results/d21-01-deposit/objects.tar.gz!" + next(iter(later)))
assert sha256(first).hexdigest() in old and sha256(second).hexdigest() in later
a, b = map(json.loads, [first, second])
assert a["cnf_sha256"] == b["cnf_sha256"] == different and a != b
assert {k for k in a.keys() | b.keys() if a.get(k) != b.get(k)} == {"holes"}
timeout = {h for h, r in base.items() if r["timeout"]}
assert timeout == {h for h, v in originals.items() if not v["replayable_on_completed"]}
assert len(timeout) == 2
summary = dict(replayed=Counter(verified.values()), timeout_only=sorted(timeout), timed=counts(positions.values()),
               distinct_timing_keys=len(timed), repeated_timing_tags=sorted(k[2] for k,n in frequency.items() if n>1),
               logged=counts(bound), complete=counts(whole), logged_and_timed=counts(timed & indexed),
               complete_and_timed=counts(timed & whole), with_both_any_call=len(sources(bound) & sources(timed)),
               with_complete_and_time_any_call=len(sources(whole) & sources(timed)),
               control_02582=dict(source=different, review=sorted(old), later_deposit=sorted(later),
                                  distinct_json_field="holes"),
               archived_controls=controls, reports_reproduced=reports,
               matches=[dict(source=h, run=r, call=t, timed=(h, r, t) in timed, **v)
                        for (h, r, t), v in sorted(bound.items())])
print(json.dumps(summary, indent=2, sort_keys=True))
