"""Cross-check archived references and input identity. No producer or timing runs."""
from collections import Counter
import contextlib
import io
import json
from pathlib import Path
import runpy

if not __debug__:
    raise RuntimeError("Enable assertions for this review")

R = Path("experiments/results")
with contextlib.redirect_stdout(io.StringIO()):
    prior = runpy.run_path(str(R / "cnf-opus-dec24-afternoon-review/audit.py"))
read, pinned = prior["read"], prior["pinned"]


def earlier_checks():
    def at(rev, name):
        return json.loads(pinned(rev, R / name))["rows"]

    checks = at("738cc5742", "e21-02-timer-validate/run.json")
    index = at("655097d9c", "i22-05-aggregate-index/index.json")
    labels = at("ada6b8493", "l22-04-selection-reconcile/selection.json")
    expected = {}
    for entry in index:
        for ref in entry["refs"]:
            if ref["run"] in {"K20-21", "K20-22"}:
                key = ref["run"], ref["call"]
                assert ref["result"] == "recorded success" and key not in expected
                expected[key] = (entry["source"], ref["roles"])
    touched = set()
    for trial, records in checks.items():
        batch = {"k20-22-y2018": "K20-22", "k20-21": "K20-21"}[trial]
        for r in records:
            src, roles = expected.pop((batch, r["record"]))
            assert r["source_original"] and r["witness_cnf_original"] and roles["cnf"] == src
            kind = {"SAT": "model", "UNSAT": "cert"}[r["verdict"]]
            assert roles[kind + ".json"] == r["witness_sha256"]
            assert r["recorded"] == r["check_now"] == kind + ":ok"
            touched.add(src)
    n = sum(map(len, checks.values()))
    assert not expected and (n, len(touched)) == (212, 204)
    old = {r["source"]: r["verified"] for r in labels}
    assert len(old) == 312 and touched <= old.keys()
    assert Counter(old.values()) == {"replayed": 310, "in-run check only": 2}
    changed = sorted(h for h in touched if old[h] != "replayed")
    assert len(changed) == 2 and changed[0].startswith("6cb42167") and changed[1].startswith("abd18d3ca409479a")
    return dict(references=n, originals=len(touched), replay_labels_changed=changed)


def matches(calls, rows):
    files = read("cnf-opus-dec23-evening-review/audit.json")["verified"]
    verified = {(r["run"], r["call"]): r["hashes"] for r in files}
    records = read("t24-02-positions-table/positions.json")["table"]
    assert len(verified) == len(files) == 252
    assert len(calls) == len(records) == len({r["position"] for r in records}) == 282
    missing, groups = Counter(), Counter()
    for r in records:
        pos = r["position"]
        c = calls[pos]
        assert c["source"] == r["source"] and c["run"] == r["batch"]
        tag = prior["producer"](rows[pos], c["run"])
        assert tag == r["producer_tag"]
        roles = verified.pop((c["run"], tag), None)
        assert roles == r["roles"]
        if roles:
            assert roles["cnf"] == c["source"]
            groups[tuple(sorted(roles.items()))] += 1
        else:
            missing[c["run"]] += 1
    assert not verified and missing == {"T19-23": 25, "K20-20": 5}
    mult = Counter(groups.values())
    assert mult == {1: 206, 2: 3, 3: 8, 4: 1, 6: 2}
    return dict(multiplicity=mult, file_sets=len(groups), matched=sum(groups.values()),
                shared_positions=sum(n for n in groups.values() if n > 1), missing=missing)


def input_rows(calls, rows):
    # Preserve the priority of original witness digests in the previous inventory.
    classes = {h: r["best"] for p in ("s24-04-remaining-scope/scope.json",
                                      "s24-03-input-rows/input_rows.json")
               for h, r in read(p)["originals"].items()}
    assert len(classes) == 286
    w6 = {r["id"]: r["bytes_sha256"] for r in
          map(json.loads, (R / "x251-php-table/w6/run.jsonl").read_bytes().splitlines())}
    timed = {c["source"] for c in calls.values()}
    assert len(timed) == 215
    review = read("t24-08-position-provenance/provenance.json")
    ledger = read("r24-08-portable-reconcile/reconcile.json")["originals"]
    assert len(ledger) == 312 and timed <= ledger.keys()
    assert w6["02186"] not in ledger
    worker = pinned("04466ac3d", Path("experiments/claude_x214_v7k14.py"))
    for s in (b"raw = Path(cnf_path).read_bytes()", b"h = hashlib.sha256(raw).hexdigest()",
              b"route='family_shape', answer=False, sha256=h"):
        assert s in worker

    def tally(promoted, scope):
        counts = {}
        for label in ("producing row", "table + check"):
            v = Counter(ledger[h]["verdict"] for h in scope
                        if ("producing row" if h in promoted else classes.get(h)) == label)
            counts[label] = dict(total=sum(v.values()), SAT=v["SAT"], UNSAT=v["UNSAT"])
        return counts

    events, own, no_final = [], Counter(), 0
    for at, row in rows.items():
        if at.startswith("k20-20-"):
            event = row["exit"]["last_event"]
            if "sha256" not in event:
                assert row["result"] == "deadline" and at not in calls
                no_final += 1
                continue
            h = event["sha256"]
            assert row["result"] == event["final"] == "certified"
            assert h == w6[row["id"]] and h in ledger
            assert event["answer"] == (ledger[h]["verdict"] == "SAT")
            cost = row["worker_cpu"] + row["checker_cpu"]
            assert cost == row["total_cpu"] and (cost <= 10) == (at in calls)
            events.append(dict(position=at, id=row["id"], source=h, cpu=str(cost),
                               qualifies=at in calls, previous=classes.get(h, "witness digest")))
        else:
            h = row.get("sha256")
        if h and at in calls:
            assert h == calls[at]["source"]
            own[calls[at]["run"]] += 1
    assert own == {"D17-01": 8, "R19-02": 1, "K20-20": 5}
    assert len(events) == 9 and no_final == 29
    changes = {r["id"] for r in events if r["previous"] == "table + check"}
    eligible = {r["id"] for r in events if r["id"] in changes and r["qualifies"]}
    assert eligible == {"02583", "02871", "02895"} and changes - eligible == {"02830"}
    totals = {}
    for name, scope in [("all_312", ledger), ("timed_215", timed)]:
        fit = tally({w6[i] for i in eligible}, scope)
        reported = review["partition"][name]["after"]
        assert fit["producing row"] == reported["input digest: producing row"]
        assert fit["table + check"] == reported["neither: table + check"]
        totals[name] = dict(qualifying_events_only=fit, all_events=tally({w6[i] for i in changes}, scope))
    other = {at: str(rows[at]["total_cpu"]) for at, c in calls.items() if c["source"] == w6["02830"]}
    assert len(other) == 3 and all(at.startswith("s19-02-") for at in other)
    assert all("sha256" not in rows[at] for at in other)
    return dict(events=events, deadlines=no_final, qualifying_digest_rows=own,
                qualifying_02830=other, counts=totals)


raw = prior["timing_rows"]()
selected = {c["at"]: c for c in read("p24-08-unknowns/unknowns.json")["calls"]}
print(json.dumps(dict(earlier_checks=earlier_checks(), file_identity=matches(selected, raw),
                      input_rows=input_rows(selected, raw)), indent=2, sort_keys=True))
