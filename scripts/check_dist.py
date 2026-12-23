"""Build in isolation and smoke test each artifact from an unrelated directory."""
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
import sys

root = Path(__file__).resolve().parents[1]
with TemporaryDirectory() as tmp:
    work = Path(tmp)
    run([sys.executable,"-m","build","--outdir",str(work),str(root)],cwd=work,check=True)
    for pattern in ("*.whl","*.tar.gz"):
        artifact, = work.glob(pattern)
        target = work / (artifact.suffix + "-env")
        run([sys.executable,"-m","venv",str(target)],check=True)
        python = str(target/"bin/python")
        def invoke(*args):
            run([python,"-I",*args],cwd=work,check=True)
        invoke("-m","pip","install","--no-deps",str(artifact))
        invoke("-c", """import agentguard as ag
from pathlib import Path
from importlib.metadata import version
assert version('agentguard-research') == ag.__version__
assert all(getattr(ag, name) for name in ag.__all__)
root = Path(ag.__file__).parent
assert (root/'py.typed').is_file()
assert all((root/'_console'/name).is_file() for name in ('index.html','console.css','console.js'))
""")
        for name in ("workflow","dispatch","verified_execution"):
            example = work / (name+".py")
            example.write_bytes((root/"examples"/example.name).read_bytes())
            invoke(str(example))
        print("Verified",artifact.name,flush=True)
        dest = root/"dist"
        dest.mkdir(exist_ok=True)
        (dest/artifact.name).write_bytes(artifact.read_bytes())
