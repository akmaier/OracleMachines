"""Check three small Git exports one at a time without building a clone."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def git(*args):
    return subprocess.check_output(["git", *args])


def check(pin, program, output, inputs, history=False):
    revision = git("rev-parse", pin).decode().strip()
    paths = sorted({program, *inputs})
    with tempfile.TemporaryDirectory() as work:
        for path in paths:
            assert path.startswith("experiments/") and ".." not in Path(path).parts
            file = Path(work) / path
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(git("show", f"{revision}:{path}"))
        env = dict(PATH=os.environ["PATH"])
        if history:
            env["GIT_DIR"] = git("rev-parse", "--absolute-git-dir").decode().strip()
            env["GIT_WORK_TREE"] = work
        cmd = "import runpy,sys; sys.path.insert(0,'.'); runpy.run_path(sys.argv.pop(1),run_name='__main__')"
        subprocess.run([sys.executable, "-I", "-c", cmd, program], cwd=work, env=env,
                       check=True, stdout=subprocess.DEVNULL, timeout=120)
        out = (Path(work) / output).read_bytes()
        assert out == git("show", f"{revision}:{output}")
    return dict(revision=revision, paths=paths, reads_git_objects=history, output=output,
                sha256=sha256(out).hexdigest())


if __name__ == "__main__":
    assert __debug__
    identity = "experiments/results/m23-07-call-identity/identity.json"
    logs = {item["file"] for item in json.loads(git("show", "ee1cb1ece:" + identity))["rows"]
            if item["file_class"] == "ledger" or item["producer"] in {
                "d17-01-ag1-repeats", "d17-02-budget", "s19-02-quiet",
                "r19-02-low-load", "s19-07-wphp-sat", "t19-24-quiet"}}
    results = {
        "N23-03": check("56eb35a36", "experiments/claude_n23_03_w1_portable.py",
                        "experiments/results/n23-03-w1-portable/portable.json",
                        ["experiments/results/m23-02-w1-clean/w1.json"], history=True),
        "N23-05": check("d9b3debd3", "experiments/claude_n23_05_k20_22_claims.py",
                        "experiments/results/n23-05-k20-22-claims/claims.json",
                        ["experiments/claude_m23_05_k20_22_provenance.py",
                         "experiments/results/k20-22-replay-cpu/run.json",
                         "experiments/results/e21-01-timer-deposit/index.json",
                         "experiments/results/e21-01-timer-deposit/k20-22-y2018.tar.gz"]),
        "N23-06": check("ee1cb1ece", "experiments/claude_n23_06_copy_targets.py",
                        "experiments/results/n23-06-copy-targets/targets.json",
                        ["experiments/claude_m23_07_call_identity.py", identity, *logs]),
    }
    print(json.dumps(results, sort_keys=True, indent=2))
