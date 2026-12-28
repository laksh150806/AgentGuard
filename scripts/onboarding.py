"""Time temporary installations from the checkout and owner-review wheel on Linux."""
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from subprocess import run, PIPE
import json
import os
import sys

root = Path(__file__).resolve().parents[1]


def trial(source):
    with TemporaryDirectory() as directory:
        work = Path(directory)
        for name in ("workflow.py", "beta_walkthrough.py"):
            (work/name).write_bytes((root/"examples"/name).read_bytes())
        python = work/"env/bin/python"
        stages = {}
        install = [python, "-I", "-m", "pip", "install", "--no-deps"]
        if source.is_file():
            install.append("--no-index")
        steps = [
            ("venv", [sys.executable,"-m","venv","env"]),
            ("install", [*install,source]),
            ("walkthrough", [python,"-I","-c",
             "import sys,runpy; sys.path.insert(0,'.'); runpy.run_path('beta_walkthrough.py',run_name='__main__')"]),
        ]
        for label, args in steps:
            start = perf_counter()
            output = run(args,cwd=work,check=True,stdout=PIPE,text=True).stdout
            stages[label] = round(perf_counter()-start,4)
        first, second, count = output.splitlines()
        if (json.loads(first)["verification"] != "verified" or
                json.loads(second)["authorization"] != "denied" or count != "Local audit events 4"):
            raise RuntimeError("Unexpected walkthrough result")
        return dict(seconds=stages, total_seconds=round(sum(stages.values()),4),
                    verified=1, denied=1, audit_events=4)


if __name__ == "__main__":
    wheel, = (root/os.environ.get("AGENTGUARD_DIST_DIR","dist/owner-review")).glob("*.whl")
    print(json.dumps(dict(python=sys.version.split()[0], checkout=trial(root),
                          wheel=trial(wheel)),indent=2))
