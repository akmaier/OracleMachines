"""Check the replay copy, cited files and the optional L26-05 record reader."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import csv
import json
import shutil
import subprocess
import sys
import tempfile

assert __debug__
root = Path("experiments/results")
files = json.loads((root / "l26-07-moved/files.json").read_text())["files"]
links = json.loads(Path(__file__).with_name("audit.json").read_text())["linked_outside_trace"]
base = json.loads((root / "l26-01-export/coverage.json").read_text())
target = "timed: J26-02 vs I26-07 subtotals"
ans = {}
with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp) / "moved report"
    for src in files:
        dest = work / src
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)

    def verify():
        # Keep the working files isolated. L26-07 separately tested limited history.
        import os
        gitdir = subprocess.check_output(["git", "rev-parse", "--absolute-git-dir"], text=True).strip()
        p = subprocess.run([sys.executable, "-B", "-m", "experiments.claude_l26_06_report", "--check"],
                           cwd=work, capture_output=True, text=True, env=dict(os.environ, GIT_DIR=gitdir,
                           PYTHONPATH="", GIT_WORK_TREE=str(work)))
        assert p.returncode == 0 and "identical to the committed report" in p.stdout, (p.stdout, p.stderr)
        return p.returncode

    assert not any((work / src).exists() for src in links)
    ans["without_four_links"] = verify()
    for src, meta in links.items():
        dest = work / src
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)
        assert sha256(dest.read_bytes()).hexdigest() == meta["sha256"]
    ans["with_four_links"] = verify()
    dest = work / root / "l26-02-categories/observations.csv"
    with dest.open(newline="") as fp:
        rows = list(csv.DictReader(fp))
    a, b = [next(r for r in rows if r["kind"] == k and r["verdict"] == "SAT") for k in ("paired", "unpaired")]
    a["kind"], b["kind"] = b["kind"], a["kind"]
    with dest.open("w", newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    assert sha256(dest.read_bytes()).hexdigest() != links[str(dest.relative_to(work))]["sha256"]
    ans["changed_two_linked_SAT_categories"] = dict(ids=[a["id"], b["id"]], exit=verify())

    for case in ("unchanged", "disagree", "missing_check", "missing_stage", "changed_count"):
        rec = deepcopy(base)
        check, = [c for c in rec["cross_checks"] if c["check"] == target]
        if case == "disagree":
            check["agree"] = False
        elif case == "missing_check":
            rec["cross_checks"].remove(check)
        elif case == "missing_stage":
            del rec["reader"]["runs"]["companion"]["stages"]["timing"]
        elif case == "changed_count":
            rec["rows"][1]["total"] += 1
        path = Path(tmp) / (case + ".json")
        out = Path(tmp) / case
        path.write_text(json.dumps(rec))
        p = subprocess.run([sys.executable, "-B", "-m", "experiments.claude_l26_05_status",
                            "--record", str(path), "--out", str(out)], capture_output=True)
        with (out / "report.csv").open(newline="") as fp:
            row, = [r for r in csv.DictReader(fp) if r["population"].startswith("timed within")]
        ans[case] = dict(exit=p.returncode, timed=row["status"], total=int(row["total"]))
    assert ans["unchanged"] == dict(exit=0, timed="verified", total=215)
    assert ans["disagree"]["exit"] == 1 and ans["missing_stage"]["exit"] == 2
print(json.dumps(ans, indent=2, sort_keys=True))
