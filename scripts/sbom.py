"""Emit a flat Python component inventory for one isolated installation."""
from importlib.metadata import distributions
import json
import sys

rows=[]
for d in distributions():
    m=d.metadata
    name=m["Name"]
    if name.lower() in ("pip","setuptools","wheel"):
        continue
    classifiers=[item.split(" :: ")[-1] for item in m.get_all("Classifier",[]) if item.startswith("License ::")]
    license=m.get("License-Expression") or ", ".join(classifiers) or (m.get("License") or "").split("\n")[0][:100]
    rows.append(dict(name=name,version=d.version,declared_license=license or "NOASSERTION",
                     requirements=m.get_all("Requires-Dist",[])))
print(json.dumps(dict(profile=sys.argv[1],python=sys.version.split()[0],
                      components=sorted(rows,key=lambda r:r["name"].lower())),indent=2))
