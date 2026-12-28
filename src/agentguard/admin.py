"""Host-local provisioning. No administration over the network."""
import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
import stat
import tempfile

from .policy import unique_object


def credentials(tokens):
    if type(tokens) is not dict or not tokens:
        raise ValueError("Invalid credentials")
    for token,identity in tokens.items():
        if (type(token) is not str or not re.fullmatch(r"[A-Za-z0-9_-]{32,128}",token)
                or not isinstance(identity,(list,tuple)) or len(identity)!=2
                or type(identity[0]) is not str or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",identity[0])
                or identity[1] not in ("admin","read","ingest")):
            raise ValueError("Invalid credential scope")
    return tokens


def read_tokens(path):
    path=Path(path)
    info=path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_mode & 0o077 or info.st_uid!=os.geteuid() or info.st_size>65536:
        raise ValueError("Expected an owner-only credential file")
    return credentials(json.loads(path.read_text(),object_pairs_hook=unique_object))


def provision(directory, tenant, role=None):
    """Rotate all credentials for one tenant role, or initialize a new installation."""
    from .monitor import Store
    import fcntl
    root=Path(directory)
    root.mkdir(mode=0o700,parents=True,exist_ok=True)
    if root.is_symlink() or root.stat().st_mode & 0o077 or root.stat().st_uid!=os.geteuid():
        raise ValueError("Private directory required")
    path=root/"tokens.json"
    with (root/"admin.guard").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if role is None:
            if path.exists():
                raise FileExistsError("Already provisioned")
            tokens={}
            roles=("admin","read","ingest")
        else:
            tokens=read_tokens(path)
            if [tenant,role] not in tokens.values():
                raise ValueError("Unknown tenant role")
            tokens={k:v for k,v in tokens.items() if v!=[tenant,role]}
            roles=(role,)
        for scope in roles:
            tokens[secrets.token_urlsafe(32)]=[tenant,scope]
        credentials(tokens)
        database = root/"monitor.db"
        if role is None:
            # Initialization alone may create a store. Never rebind existing data
            # to a fresh credential set after an incomplete restore.
            if any(Path(str(database)+suffix).exists() for suffix in ("-wal","-shm","-journal")):
                raise FileExistsError("Restore the original database before provisioning")
            os.close(os.open(database, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600))
        store=Store(database, require_existing=role is not None)
        with tempfile.NamedTemporaryFile(dir=root,mode="w",delete=False) as stream:
            json.dump(tokens,stream)
            stream.flush()
            os.fsync(stream.fileno())
        try:
            with store.db() as db:
                db.execute("INSERT INTO operations(tenant,action,actor,scope) VALUES(?,?,?,?)",
                           (tenant,"rotate_requested" if role else "initialize_requested",str(os.geteuid()),role))
            os.replace(stream.name,path)
        finally:
            Path(stream.name).unlink(missing_ok=True)


def snapshot(source, target):
    """Copy monitor or execution journal via SQLite backup. Never overwrite an existing database."""
    source,target=Path(source).resolve(),Path(target)
    if any(Path(str(target)+s).exists() for s in ("","-wal","-shm","-journal")):
        raise FileExistsError(target)
    with closing(sqlite3.connect(source.as_uri()+"?mode=ro",uri=True)) as src:
        tables={r[0] for r in src.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if "transitions" not in tables and not {"events","alerts","changes","policies"}<=tables:
            raise ValueError("Not an AgentGuard database")
        fd,tmp=tempfile.mkstemp(dir=target.parent)
        os.close(fd)
        try:
            with closing(sqlite3.connect(tmp)) as dest:
                src.backup(dest)
                if dest.execute("PRAGMA integrity_check").fetchall()!=[("ok",)]:
                    raise ValueError("Integrity check failed")
            os.link(tmp,target)
        finally:
            os.unlink(tmp)


def main():
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="command",required=True)
    for name in ("init","rotate"):
        cmd=sub.add_parser(name)
        cmd.add_argument("directory")
        cmd.add_argument("--tenant",default="lab")
        if name=="rotate":
            cmd.add_argument("role",choices=["admin","read","ingest"])
    for name in ("backup","restore"):
        cmd=sub.add_parser(name)
        cmd.add_argument("source")
        cmd.add_argument("target")
    sub.add_parser("migrate").add_argument("database",type=Path)
    opts=parser.parse_args()
    if opts.command=="migrate":
        from .monitor import Store
        if not opts.database.is_file():
            parser.error("Existing monitor database required")
        Store(opts.database)
    elif opts.command in ("backup","restore"):
        snapshot(opts.source,opts.target)
    else:
        provision(opts.directory,opts.tenant,getattr(opts,"role",None))


if __name__=="__main__":
    main()
