"""Build in isolation and smoke test each artifact from an unrelated directory."""
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
import sys
import os
import base64
import csv
import hashlib
import tarfile
import zipfile


def check_archive(path):
    if path.suffix==".whl":
        with zipfile.ZipFile(path) as wheel:
            names=wheel.namelist()
            assert all(not n.endswith((".lock",".db","tokens.json","requirements.txt")) for n in names)
            assert len(names)==len(set(names)) and wheel.testzip() is None
            record,=[n for n in names if n.endswith(".dist-info/RECORD")]
            rows=list(csv.reader(wheel.read(record).decode().splitlines()))
            assert set(n for n,_,_ in rows)==set(names)
            for name,digest,size in rows:
                if name==record:
                    continue
                content=wheel.read(name)
                hashed=base64.urlsafe_b64encode(hashlib.sha256(content).digest()).decode().rstrip("=")
                assert int(size)==len(content) and digest=="sha256="+hashed
                if name.startswith("agentguard/") and name.endswith(".py"):
                    assert content==(root/"src"/name).read_bytes()
    else:
        with tarfile.open(path) as archive:
            for item in archive:
                assert not item.name.startswith("/") and ".." not in Path(item.name).parts
                assert item.isdir() or item.isfile()
                if "/src/agentguard/" in item.name and item.name.endswith(".py"):
                    assert archive.extractfile(item).read()==(root/item.name.split("/",1)[1]).read_bytes()
    print("Integrity checked",path.name,hashlib.sha256(path.read_bytes()).hexdigest(),flush=True)


root = Path(__file__).resolve().parents[1]
with TemporaryDirectory() as tmp:
    work = Path(tmp)
    run([sys.executable,"-m","build","--outdir",str(work),str(root)],cwd=work,check=True)
    for pattern in ("*.whl","*.tar.gz"):
        artifact, = work.glob(pattern)
        check_archive(artifact)
        target = work / (artifact.suffix + "-env")
        run([sys.executable,"-m","venv",str(target)],check=True)
        python = str(target/"bin/python")
        def invoke(*args):
            run([python,"-I",*args],cwd=work,check=True)
        invoke("-m","pip","install","--no-deps",str(artifact))
        invoke("-c", """import agentguard as ag
from pathlib import Path
from importlib.metadata import version, requires
assert all("extra ==" in r for r in requires("agentguard-research") or [])
assert version('agentguard-research') == ag.__version__
assert all(getattr(ag, name) for name in ag.__all__)
root = Path(ag.__file__).parent
assert (root/'py.typed').is_file()
assert all((root/'_console'/name).is_file() for name in ('index.html','console.css','console.js'))
""")
        for name in ("workflow","dispatch","verified_execution","durable"):
            example = work / (name+".py")
            example.write_bytes((root/"examples"/example.name).read_bytes())
            if name=="durable":
                # Isolated Python ignores the script directory. Supply only the temporary example path.
                invoke("-c","import sys,runpy; sys.path.insert(0,'.'); runpy.run_path('durable.py',run_name='__main__')")
            else:
                invoke(str(example))
        print("Verified",artifact.name,flush=True)
        dest = root/os.environ.get("AGENTGUARD_DIST_DIR","dist/owner-review")
        dest.mkdir(exist_ok=True,parents=True)
        with (dest/artifact.name).open("xb") as output:
            output.write(artifact.read_bytes())
