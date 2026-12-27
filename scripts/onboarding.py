"""Time a clean local wheel installation and synthetic workflow, excluding download/build."""
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from subprocess import run, DEVNULL
import json
import sys

root=Path(__file__).resolve().parents[1]
wheel,=(root/'dist').glob('*0.7.0b1*.whl')
with TemporaryDirectory() as directory:
    work=Path(directory)
    (work/'workflow.py').write_bytes((root/'examples/workflow.py').read_bytes())
    python=work/'env/bin/python'
    stages={}
    for label,args in [('venv',[sys.executable,'-m','venv','env']),
                       ('wheel',[python,'-I','-m','pip','install','--no-index','--no-deps',wheel]),
                       ('example',[python,'-I','workflow.py'])]:
        start=perf_counter()
        run(args,cwd=work,check=True,stdout=DEVNULL)
        stages[label]=round(perf_counter()-start,4)
    print(json.dumps(dict(python=sys.version.split()[0],artifact=wheel.name,seconds=stages,
                          total_seconds=round(sum(stages.values()),4)),indent=2))
