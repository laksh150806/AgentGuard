"""Local, non-exhaustive repository hygiene checks. Never print matching content."""
import json
from pathlib import Path
import re
import subprocess

patterns={
    "private_key":rb"-----BEGIN (?:OPENSSH |RSA |EC |DSA |ENCRYPTED )?PRIVATE KEY-----",
    "github_token":rb"(?:gh[pousr]_[A-Za-z0-9]{35,}|github_pat_[A-Za-z0-9_]{65,})",
    "provider_key":rb"(?:sk-(?:proj-|ant-)?[A-Za-z0-9_-]{30,}|AKIA[A-Z0-9]{16})",
    "connection_string":rb"(?:postgres(?:ql)?|mysql|mongodb)://[^\s/:]+:[^\s@]+@",
}
hits=[]
objects=subprocess.check_output(["git","rev-list","--objects","HEAD"],text=True).splitlines()
count=0
with subprocess.Popen(["git","cat-file","--batch"],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as proc:
    for entry in objects:
        oid,_,path=entry.partition(" ")
        proc.stdin.write(oid.encode()+b"\n")
        proc.stdin.flush()
        _,kind,size=proc.stdout.readline().split()
        content=proc.stdout.read(int(size))
        assert proc.stdout.read(1)==b"\n"
        if kind!=b"blob":
            continue
        count+=1
        for name,pattern in patterns.items():
            if re.search(pattern,content):
                hits.append(dict(category=name,blob=oid,path=path))
    proc.stdin.close()
files=subprocess.check_output(["git","ls-files","-z"],text=True).split("\0")
print(json.dumps(dict(head=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),
                      blobs=count,patterns=list(patterns),matches=hits,
                      suspicious_paths=[s for s in files if Path(s).name==".env" or
                                        Path(s).suffix in (".db",".pem",".key",".sqlite",".p12")]),indent=2))
