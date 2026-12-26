"""Replay the preserved reviewer edits and check how the coverage export handles companion selection."""
from contextlib import redirect_stdout
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import io
import json
import runpy
import shutil
import subprocess
import sys

assert __debug__
root = Path("experiments/results")
afternoon = root / "cnf-opus-dec26-afternoon-review"
with redirect_stdout(io.StringIO()) as out:
    previous = runpy.run_path(str(afternoon / "controls.py"))
assert out.getvalue().encode() == (afternoon / "controls.json").read_bytes()
legacy = previous["source"]
changes = root / "k26-01-complete-changes"
hashes = previous["hashes"]
originals = {d: hashes(d) for d in (legacy, changes)}
reader = "experiments.claude_k26_06_reader"


def run(directory):
    before = hashes(directory)
    p = subprocess.run([sys.executable, "-B", "-m", reader, "--tables", str(directory)],
                       text=True, capture_output=True)
    assert before == hashes(directory) and not p.stderr
    lines = p.stdout.splitlines()
    return dict(exit=p.returncode, verdict=lines[-1], failed=[line.split(":")[0] for line in lines
                                                              if "failure(s)" in line])


def export(directory, replacement):
    # Isolate a wrong directory choice. The report's pinned input files stay at their real paths.
    script = """import sys
from pathlib import Path
from experiments import claude_k26_08_coverage as report
report.OUT = Path(sys.argv[1])
report.K1 = Path(sys.argv[2])
report.main()
"""
    p = subprocess.run([sys.executable, "-B", "-c", script, str(directory), str(replacement)],
                       text=True, capture_output=True, check=True)
    assert not p.stderr
    data = json.loads((directory / "coverage.json").read_bytes())
    row, = [r for r in data["rows"] if r["population"].startswith("change log entries")]
    return dict(reader_exits={k: v["exit"] for k, v in data["reader"]["runs"].items()},
                agreement=data["all_cross_checks_agree"], status=row["status"], entries=row["total"])


with TemporaryDirectory() as tmp:
    work = Path(tmp)
    companion = work / "complete"
    shutil.copytree(legacy, companion)
    for name in ("changes.csv", "tables.json"):
        shutil.copyfile(changes / name, companion / name)
    accepted = {"legacy": run(legacy), "complete": run(companion)}
    assert [r["exit"] for r in accepted.values()] == [4, 0]
    rejected = {}
    for case, filename, field, value in previous["previous"]["cases"]:
        if filename:
            copy = shutil.copytree(companion, work / case)
            previous["previous"]["edit"](copy, filename, field, value)
            rejected[case] = run(copy)
    for case, result in previous["change_runs"].items():
        if result["exit"] or case == "complete all six omissions":
            continue
        copy = shutil.copytree(companion, work / case)
        previous["copy_edit"](copy, case)
        rejected[case] = run(copy)
    assert len(rejected) == 14 and all(r["exit"] == 1 for r in rejected.values())
    exports = dict(correct=export(work / "report", changes),
                   legacy_in_companion_slot=export(work / "wrong path", legacy))
    assert (work / "report/coverage.json").read_bytes() == (root / "k26-08-coverage/coverage.json").read_bytes()
    bad = shutil.copytree(changes, work / "stale")
    table = bad / "tables.json"
    data = json.loads(table.read_bytes())
    data["files"]["changes.csv"] = "0" * 64
    table.write_text(json.dumps(data))
    exports["stale_digest"] = export(work / "stale report", bad)
assert originals == {d: hashes(d) for d in originals}
print(json.dumps(dict(accepted=accepted, rejected=rejected, exports=exports), sort_keys=True, indent=2))
