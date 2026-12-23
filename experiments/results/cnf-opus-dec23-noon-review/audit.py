"""Reconcile the archived output of independent replays with the original call records."""
from collections import Counter
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from replay import payload, read, R

HERE = Path(__file__).parent
NOON = "cnf-opus-dec16-noon/"
MORNING = "cnf-opus-dec22-morning-review/"


def lines(path):
    return [json.loads(line) for line in (R / path).read_text().splitlines()]


def unique(rows, key):
    index = {x[key]: x for x in rows}
    assert len(index) == len(rows)
    return index


def history():
    """Trace historical files through the December 16 logs, without using AJ5 for credit."""
    checked = read(MORNING + "checked.json")["candidates"]
    members = unique(checked, "member")
    paired, proofs, cold = {}, {}, {}
    calls = {}
    for r in lines(NOON + "paired.jsonl"):
        for arm in ("v7k22", "v7k23"):
            if r[arm]["result"] == "certified":
                key = r["neutral"] + r["run"] + "__" + arm
                assert key not in calls
                calls[key] = r["sha256"], r[arm]["replay"], r[arm]["answer"]
    receipts = unique(read(NOON + "paired-receipts.json"), "tag")
    assert len(calls) == 80 and calls.keys() == receipts.keys()
    for tag, (h, result, sat) in calls.items():
        rec = receipts[tag]
        name = tag + (".model.json" if sat else ".cert.json")
        a = members[name]
        assert a["source"] == rec["sha256"] == h
        assert a["witness"] == rec["evidence"]
        assert (a["verdict"] == "SAT") is sat and rec["checked"] == result
        assert result == ("model:ok" if sat else "cert:ok")
        assert paired.setdefault(h, a["verdict"]) == a["verdict"]
    cold_timeouts = []
    for row in read("cnf-opus-dec16-review/review.json")["cold_runs"]:
        h = row["sha256"]
        assert set(row["arms"]) == {"v7j", "v7k23"}
        for arm, rec in row["arms"].items():
            if rec["result"] == "timeout":
                assert "artifact_sha256" not in rec and "replay" not in rec
                a = members[h + arm + ".cert.json"]
                assert a["source"] == h and a["verdict"] == "UNSAT"
                cold_timeouts.append(dict(source=h, arm=arm, archive_member=a["member"],
                                          witness=a["witness"]))
                continue
            assert rec["result"] == "certified" and rec["replay"] in ("model:ok", "cert:ok")
            sat = rec["replay"] == "model:ok"
            a = members[h + arm + (".model.json" if sat else ".cert.json")]
            assert a["source"] == h and a["witness"] == rec["artifact_sha256"]
            assert (a["verdict"] == "SAT") is sat
            assert cold.setdefault(h, a["verdict"]) == a["verdict"]
    checks = unique(read(NOON + "proof-checks.json"), "sha256")
    totals = {}
    for r in lines(NOON + "proof-audit.jsonl"):
        h = r["sha256"]
        assert r["checked"] and checks[h]["positive"] and checks[h]["id"] == r["id"]
        assert checks[h]["bare_empty_rejected"] and checks[h]["sat_control_rejected"]
        assert h not in proofs
        proofs[h] = "UNSAT"
        totals[r["id"]] = str(Decimal(str(r["discovery_cpu"])) + Decimal(str(r["check_cpu"])))
    assert (len(paired), len(cold), len(proofs)) == (39, 4, 12)
    overlap, = paired.keys() & proofs.keys()
    assert paired[overlap] == "UNSAT" and checks[overlap]["id"] == "random3__200_12"
    assert cold.keys().isdisjoint(paired | proofs)
    assert len(cold_timeouts) == 1 and cold_timeouts[0]["source"] in cold
    labels = paired | cold | proofs
    assert len(labels) == 54 and all(labels[x["source"]] == x["verdict"] for x in checked)
    return labels, dict(paired_records=len(calls), paired_inputs=len(paired), cold_inputs=len(cold),
                        uncredited_cold_timeouts=cold_timeouts, raw_proofs=len(proofs),
                        overlap=overlap, discovery_and_check_cpu=totals,
                        separate_totals_at_most_ten=sum(Decimal(x) <= 10 for x in totals.values()))


def recorded_time(r, field):
    readings = [r[field], r["checker_cpu"]]
    assert all(type(x) in (float, int) and Decimal(str(x)).is_finite() and x >= 0 for x in readings)
    total = sum(Decimal(str(x)) for x in readings)
    assert r["result"] == "certified" and r["replay"] in ("model:ok", "cert:ok")
    for k in ("total_cpu", "total"):
        if k in r:
            assert total == Decimal(str(r[k]))
    if "fits_10s" in r:
        assert r["fits_10s"] is (total <= 10)
    return total


def fits(selection, w6):
    """Check all three groups of fitting receipts separately and exclude the discovery-only timing metric."""
    runs = {"R19-02": "r19-02-low-load", "D17-01": "d17-01-ag1-repeats",
            "D17-02": "d17-02-budget", "S19-02": "s19-02-quiet"}
    raw = {k: lines(v + "/runs.jsonl") for k, v in runs.items()}
    keys, sources, fresh, repeats = set(), set(), set(), set()
    hashes = 0
    for x in read("l22-01-receipt-reread/reread.json")["calls"]:
        sid, pair, arm = x["key"]
        k = x["run"], x["call"]
        assert k not in keys
        keys.add(k)
        assert k[1] == (f"{sid}__{arm}" if pair is None else f"{sid}_p{pair}_{arm}")
        (line, r), = [(i, r) for i, r in enumerate(raw[k[0]], 1)
                      if (r["id"], r.get("pair"), r["arm"]) == (sid, pair, arm)]
        assert x["raw_lines"] == [line] and x["source"] == w6[sid]["bytes_sha256"]
        assert r["name"] == w6[sid]["name"] and w6[sid]["v7k17"]["result"] == "timeout"
        total = recorded_time(r, "cpu" if pair is not None else "worker_cpu")
        assert total == Decimal(str(x["total"])) <= 10
        found = re.findall(r"[a-fA-F0-9]{64}", json.dumps(r))
        assert found in ([], [x["source"]])
        hashes += len(found)
        sources.add(x["source"])
    assert len(keys) == 41 and len(sources) == 12 and hashes == 9
    for sid, r in unique(read("k20-22-replay-cpu/run.json")["y2018"]["rows"], "id").items():
        h = w6[sid]["bytes_sha256"]
        assert r["answer"] is w6[sid]["truth"] and selection[h]["w6_id"] == sid
        if recorded_time(r, "cpu") <= 10:
            fresh.add(h)
    for r in read("k20-21-r1908-fresh/run.json")["rows"]:
        h, = [h for h in selection if h.startswith(r["name"])]
        assert r["answer"] is (selection[h]["verdict"] == "SAT")
        if recorded_time(r, "cpu") <= 10:
            repeats.add(h)
    union = sources | fresh | repeats
    assert (len(fresh), len(repeats), len(union)) == (199, 4, 215)
    assert union == {h for h, row in selection.items() if row["timing"] == "fit"}
    return dict(x251_inputs=len(sources), x251_calls=len(keys), source_hashes=hashes,
                witness_hashes=0, k20_22_by_id=len(fresh), k20_21_by_prefix=len(repeats),
                mixed_flags=Counter(selection[h]["verdict"] for h in union))


def controls():
    """Recheck the original E21-03 model fixture and count W1 files in the reviewed tree."""
    w1 = read("w1-checker-fix/run.json")["controls"]
    tree = subprocess.check_output(["git", "ls-tree", "-r", "--name-only", "c908edd06",
                                    "--", str(R / "w1-checker-fix/negative-controls")])
    assert not tree and len(w1) == 15 and all(not x["new"] and x["new_reason"] for x in w1)
    ref, = [x for r in read("i22-05-aggregate-index/index.json")["rows"] for x in r["refs"]
            if x["run"] == "D17-02" and x["call"] == "02583__v7k25"]
    data = {k: payload(paths[0]) for k, paths in ref["deposits"].items()}
    assert ref["roles"] == {k: sha256(v).hexdigest() for k, v in data.items()}
    model = json.loads(data["model.json"])
    assert model["cnf_sha256"] == ref["roles"]["cnf"]
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "w.cnf").write_bytes(data["cnf"])
        name = Path(tmp) / "w.model.json"
        for valid in (True, False):
            name.write_bytes(data["model.json"] if valid else
                             json.dumps(dict(model, true=sorted(model["true"])[1:])).encode())
            p = subprocess.run([sys.executable, "-I", str(Path("verifier/verify_model.py").resolve()),
                                str(name)], cwd=tmp, capture_output=True, text=True, timeout=60)
            assert p.returncode == int(not valid) and not p.stderr
            result, total = map(json.loads, p.stdout.splitlines())
            assert result["verified"] is valid and total == dict(total=1, failed=int(not valid))
        assert result["reason"] == "clause 1 falsified"
    return dict(w1_unbound=len(w1), e21_model_accepted=True, e21_changed_model=result["reason"])


def main():
    selection = unique(read("l22-04-selection-reconcile/selection.json")["rows"], "source")
    w6 = unique(lines("x251-php-table/w6/run.jsonl"), "id")
    recorded = json.loads((HERE / "replay.json").read_bytes())["records"]
    old, origin = history()
    completed = {h: x["label"] for h, x in recorded.items() if not x["timeout"]}
    timed_out = {h: x["label"] for h, x in recorded.items() if x["timeout"]}
    labels = old | completed | timed_out
    assert len(labels) == len(completed) + len(old) + len(timed_out) == 312
    assert labels.keys() == selection.keys()
    for h, label in labels.items():
        row = selection[h]
        assert row["verdict"] == label and row["in_inclusive"]
        assert row["in_completed"] == (h not in timed_out)
        assert row["completion"] == ("historical witness" if h in old else
                                     "timeout only" if h in timed_out else "completed call")
        if row["w6_id"]:
            original = w6[row["w6_id"]]
            assert original["bytes_sha256"] == h and original["truth"] is (label == "SAT")
    counts = dict(index_completed=Counter(completed.values()), historical=Counter(old.values()),
                  timeout_only=Counter(timed_out.values()), inclusive=Counter(labels.values()))
    print(json.dumps(dict(counts=counts, history=origin, receipts=fits(selection, w6),
                          controls=controls()), indent=2, sort_keys=True))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    main()
