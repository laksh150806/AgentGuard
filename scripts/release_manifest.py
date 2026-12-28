"""Check an isolated private candidate against the source tree. No network or publishing."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import tarfile
import zipfile
from email.parser import BytesParser

root = Path(__file__).resolve().parents[1]
dist = root/os.environ.get("AGENTGUARD_DIST_DIR","dist/owner-review")
report = root/os.environ.get("AGENTGUARD_EVIDENCE_DIR","reports/release")


licenses = {"LICENSE", "NOTICE"}


def check_license(metadata):
    msg = BytesParser().parsebytes(metadata)
    assert msg.get_all("License-Expression") == ["Apache-2.0"]
    assert sorted(msg.get_all("License-File", [])) == sorted(licenses)


def inventory():
    assert hashlib.sha256((root/"LICENSE").read_bytes()).hexdigest() == (
        "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30")
    notice = (root/"NOTICE").read_bytes()
    assert b"Copyright 2026 Laksh Nagori" in notice
    assert (root/"reports/2026-10-25/AGENTDOJO-LICENSE").read_bytes() in notice
    wheel, = dist.glob("*.whl")
    source, = dist.glob("*.tar.gz")
    if set(dist.iterdir()) != {wheel,source}:
        raise ValueError("Unexpected artifacts")
    sdk = {str(p.relative_to(root/"src")):p for p in (root/"src/agentguard").glob("*.py")}
    sdk["agentguard/py.typed"] = root/"src/agentguard/py.typed"
    assets = {f"agentguard/_console/{name}": root/"web/monitor"/name
              for name in ("index.html","console.css","console.js")}
    wheel_files = {**sdk, **assets}
    info = "agentguard_research-0.7.0b2.dist-info/"
    wheel_files.update({info+"licenses/"+name: root/name for name in licenses})
    metadata = {info+n for n in ("METADATA","RECORD","WHEEL","entry_points.txt","top_level.txt")}
    with zipfile.ZipFile(wheel) as z:
        assert sorted(z.namelist()) == sorted(set(wheel_files)|metadata)
        for name, file in wheel_files.items():
            assert z.read(name) == file.read_bytes(), name
        check_license(z.read(info+"METADATA"))
        msg = BytesParser().parsebytes(z.read(info+"METADATA"))
        assert msg["Name"] == "agentguard-research" and msg["Version"] == "0.7.0b2"
        assert msg["Requires-Python"] == ">=3.11"
        assert set(msg.get_all("Provides-Extra")) == {"langchain","langgraph","agents"}
        assert all("extra ==" in dep for dep in msg.get_all("Requires-Dist"))
        wheel_names = sorted(z.namelist())
    files = {str(p.relative_to(root)) for p in wheel_files.values()}
    files.update(licenses)
    files.update(("MANIFEST.in","pyproject.toml","README.md"))
    files.update(str(p.relative_to(root)) for p in (root/"tests").glob("test*.py"))
    for line in (root/"MANIFEST.in").read_text().splitlines():
        mode, name = line.split()
        assert mode == "include" and (name in {"SECURITY.md","CHANGELOG.md"} or
            (name.startswith(("examples/","docs/","scripts/")) and name.endswith((".py",".md",".sh"))))
        files.add(name)
    generated = {"setup.cfg","PKG-INFO"} | {"agentguard_research.egg-info/"+n for n in (
        "PKG-INFO","SOURCES.txt","dependency_links.txt","entry_points.txt","requires.txt","top_level.txt")}
    with tarfile.open(source) as archive:
        prefix = "agentguard_research-0.7.0b2/"
        assert source.name == prefix[:-1]+".tar.gz"
        check_license(archive.extractfile(prefix+"PKG-INFO").read())
        names = []
        for item in archive:
            if item.isdir():
                continue
            assert item.isfile() and item.name.startswith(prefix) and ".." not in Path(item.name).parts
            name = item.name.removeprefix(prefix)
            names.append(name)
            if name not in generated:
                assert name in files and archive.extractfile(item).read() == (root/name).read_bytes(), name
        assert sorted(names) == sorted(files|generated), (files|generated)-set(names)
    return {p.name:dict(sha256=hashlib.sha256(p.read_bytes()).hexdigest(),bytes=p.stat().st_size,
                        members=members) for p,members in ((source,sorted(names)),(wheel,wheel_names))}


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = argparse.ArgumentParser()
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    actual = inventory()
    if args.record:
        with (report/"manifest.json").open("x") as output:
            print(json.dumps(actual,indent=2),file=output)
        with (report/"SHA256SUMS").open("x") as output:
            for name, item in actual.items():
                print(item["sha256"], name, sep="  ",file=output)
    print("Archive contents checked")
