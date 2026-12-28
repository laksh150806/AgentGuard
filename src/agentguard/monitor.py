"""Loopback-only SQLite monitor. All data access is bound to server-side tokens."""
import argparse
from collections import defaultdict
from contextlib import closing, contextmanager
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
from threading import Lock
import time
from urllib.parse import urlsplit, parse_qsl

from agentguard.admin import credentials, read_tokens
from agentguard.telemetry import validate
from agentguard.policy import unique_object
from agentguard.management import Management
from agentguard.alerts import Alerts


class Store(Management, Alerts):
    def __init__(self, path, retention_days=30, *, alert_config=None, require_existing=False):
        if type(retention_days) is not int or not 1 <= retention_days <= 3650:
            raise ValueError("invalid retention")
        self.path = path
        self._private = require_existing
        self._identity = self._file_identity() if require_existing else None
        if not isinstance(alert_config,(dict,type(None))):
            raise ValueError("invalid alert configuration")
        self.ttl = retention_days * 86400
        with self.db() as db:
            version=db.execute("PRAGMA user_version").fetchone()[0]
            tables={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if version not in (0, 1) or ((tables or require_existing) and not {"events","policies","changes","alerts"}<=tables):
                raise ValueError("Unsupported monitoring schema")
            self.initialize_management(db)
            self.initialize_alerts(db,{} if alert_config is None else alert_config)
            db.executescript("""
                CREATE TABLE IF NOT EXISTS operations(
                    id INTEGER PRIMARY KEY, tenant TEXT, action TEXT, actor TEXT, scope TEXT,
                    timestamp TEXT DEFAULT CURRENT_TIMESTAMP);
                PRAGMA user_version=1;
                CREATE TABLE IF NOT EXISTS events(
                    id INTEGER PRIMARY KEY AUTOINCREMENT, tenant TEXT, ts REAL, kind TEXT,
                    call TEXT, session TEXT, request TEXT, tool TEXT, authorization TEXT,
                    execution TEXT, verification TEXT, reason TEXT, payload TEXT,
                    UNIQUE(tenant,kind,call));
                CREATE INDEX IF NOT EXISTS tenant_time ON events(tenant,ts);
                CREATE INDEX IF NOT EXISTS by_session ON events(tenant,session,id);
            """)

        # Only initial bootstrap can create the file, never a later prune,
        # API request or readiness check on this Store instance.
        if self._identity is None:
            self._identity = self._file_identity()

    def _file_identity(self):
        path = Path(self.path)
        if not self._private:
            file = path.stat()
            return file.st_dev, file.st_ino
        directory, file = path.parent.lstat(), path.lstat()
        if (not stat.S_ISDIR(directory.st_mode) or not stat.S_ISREG(file.st_mode)
                or file.st_nlink != 1 or any(info.st_uid != os.geteuid() or info.st_mode & 0o077
                                          for info in (directory, file))):
            raise PermissionError("Private database and directory required")
        return file.st_dev, file.st_ino

    @contextmanager
    def db(self):
        target = self.path
        existing = self._identity is not None
        if existing:
            if self._file_identity() != self._identity:
                raise OSError("Database replaced. Stop and verify the restore before restarting.")
            target = Path(self.path).absolute().as_uri() + "?mode=rw"
        with closing(sqlite3.connect(target, timeout=5, uri=existing)) as db:
            db.row_factory=sqlite3.Row
            with db:
                yield db

    def prune(self):
        with self.db() as db:
            db.execute("DELETE FROM alerts WHERE ts < ?",(time.time()-self.ttl,))
            db.execute("DELETE FROM events WHERE ts < ?",(time.time()-self.ttl,))

    def ingest(self, tenant, event):
        validate(event)
        now=time.time()
        encoded=json.dumps(event,sort_keys=True,separators=(",",":"))
        with self.db() as db:
            cursor=db.execute("""INSERT INTO events(tenant,ts,kind,call,session,request,tool,authorization,
                              execution,verification,reason,payload) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)
                              ON CONFLICT(tenant,kind,call) DO NOTHING""",
                              (tenant,now,event["kind"],event["call"],event["session"],event["request"],
                               event["tool"],event["authorization"],event["execution"],event["verification"],
                               event["reason"],encoded))
            if not cursor.rowcount:
                previous=db.execute("SELECT payload FROM events WHERE tenant=? AND kind=? AND call=?",
                                    (tenant,event["kind"],event["call"])).fetchone()
                if previous[0]!=encoded:
                    raise ValueError("conflicting event")
                return {"duplicate":True}
            if event["kind"] != "workflow":
                self.detect(db,tenant,event,cursor.lastrowid,now)
            return {"duplicate":False,"id":cursor.lastrowid}

    def query(self, tenant, params):
        filters=dict(params)
        limit=int(filters.pop("limit",100))
        before=int(filters.pop("before",2**63-1))
        if not 1<=limit<=500 or not 0<before<2**63:
            raise ValueError("invalid pagination")
        where=["tenant=?","id<?","ts>=?"]
        values=[tenant,before,time.time()-self.ttl]
        for field,value in filters.items():
            if field not in ("kind","session","request","tool","call","authorization","execution","verification","reason"):
                raise ValueError("unknown filter")
            where.append(field+"=?")
            values.append(value)
        with self.db() as db:
            sql="SELECT id,ts,payload FROM events WHERE "+" AND ".join(where)+" ORDER BY id DESC LIMIT ?"
            rows=db.execute(sql,(*values,limit)).fetchall()
        return [dict(json.loads(r["payload"]),id=r["id"],ts=r["ts"]) for r in rows]


class Monitor(ThreadingHTTPServer):
    daemon_threads=True

    def identities(self):
        if self.token_file is None:
            return self.tokens
        return self._index(read_tokens(self.token_file))

    @staticmethod
    def _index(tokens):
        return {hashlib.sha256(token.encode()).digest():tuple(identity)
                for token,identity in credentials(tokens).items()}

    def __init__(self, store, tokens, port=8765, rate=600, *, token_file=None):
        if type(rate) is not int or rate<=0 or (tokens is None)==(token_file is None):
            raise ValueError("invalid configuration")
        self.store=store
        self.token_file=token_file
        self.tokens=self._index(tokens) if tokens is not None else self.identities()
        self.lock=Lock()
        self.rate=rate
        self.window=0
        self.count=defaultdict(int)
        self.next_prune=0
        super().__init__(("127.0.0.1",port),Handler)

    def permitted(self,key):
        with self.lock:
            minute=int(time.monotonic()/60)
            if minute!=self.window:
                self.window=minute
                self.count.clear()
            self.count[key]+=1
            return self.count[key]<=self.rate

    def service_actions(self):
        if time.monotonic()>=self.next_prune:
            self.next_prune=time.monotonic()+60
            try:
                self.store.prune()
            except (sqlite3.Error, OSError):
                self.next_prune=time.monotonic()+5


class Handler(BaseHTTPRequestHandler):
    timeout=5

    def log_message(self,*args):
        pass

    def respond(self,status,data,media="application/json"):
        body=data if isinstance(data,bytes) else json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type",media)
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Content-Security-Policy","default-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.send_header("Content-Length",str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def handle_api(self):
        try:
            self.route()
        except (TypeError,ValueError,KeyError,OverflowError,RecursionError):
            self.respond(400,{"error":"Invalid request or configuration"})
        except (sqlite3.Error,OSError):
            self.respond(503,{"error":"Storage unavailable"})

    do_GET=do_POST=handle_api

    def route(self):
        for header in ("Host","Authorization","Content-Length","Content-Type","Origin"):
            if len(self.headers.get_all(header,[]))>1:
                raise ValueError("Duplicate header")
        if self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}":
            return self.respond(403,{"error":"Use the loopback address"})
        url=urlsplit(self.path)
        read=self.command=="GET"
        assets={"/":("index.html","text/html"),"/console.js":("console.js","application/javascript"),
                "/console.css":("console.css","text/css")}
        if read and url.path=="/source.js":
            return self.respond(200,b"window.recording=null;","application/javascript")
        if read and url.path in assets:
            path,media=assets[url.path]
            root = Path(__file__).resolve().parent
            assets_dir = root / "_console"
            if not assets_dir.is_dir():
                assets_dir = root.parents[1] / "web/monitor"
            return self.respond(200,(assets_dir/path).read_bytes(),media+"; charset=utf-8")
        if self.headers.get("Origin") and self.headers["Origin"] != f"http://127.0.0.1:{self.server.server_port}":
            return self.respond(403,{"error":"Use the loopback origin"})
        if read and url.path=="/health":
            with self.server.store.db() as db:
                db.execute("SELECT id FROM events LIMIT 1")
            return self.respond(200,{"ok":True})
        if read and url.path=="/ready":
            try:
                self.server.identities()
                with self.server.store.db() as db:
                    db.execute("BEGIN IMMEDIATE")
                    db.execute("UPDATE events SET ts=ts WHERE 0")
                    db.execute("SELECT revision FROM changes LIMIT 1")
            except (ValueError,sqlite3.Error,OSError):
                return self.respond(503,{"ready":False})
            return self.respond(200,{"ready":True})
        auth=self.headers.get("Authorization","")
        key=hashlib.sha256(auth[7:].encode()).digest() if auth.startswith("Bearer ") else None
        identity=self.server.identities().get(key)
        if not self.server.permitted(key if identity else None):
            return self.respond(429,{"error":"Rate limit"})
        if not identity:
            return self.respond(401,{"error":"Authentication required"})
        tenant,role=identity
        params=unique_object(parse_qsl(url.query,max_num_fields=12,strict_parsing=True))
        store=self.server.store
        if not read:
            if self.headers.get_content_type()!="application/json" or self.headers.get("Transfer-Encoding"):
                raise ValueError()
            length=int(self.headers.get("Content-Length","0"))
            if not 0<length<=65536:
                raise ValueError()
            data=json.loads(self.rfile.read(length),object_pairs_hook=unique_object)
            if type(data) is not dict:
                raise ValueError()
        if url.path=="/api/alerts":
            if read and role in ("read","admin"):
                return self.respond(200,store.alerts(tenant,int(params.get("before",2**63-1))))
            if not read and role=="admin":
                return self.respond(200,store.acknowledge(tenant,key.hex()[:12],data["id"]))
        if url.path=="/api/policies":
            if read and role in ("read","admin"):
                return self.respond(200,store.management(tenant))
            if not read and (role=="admin" or (role=="read" and data.get("action") in ("simulate","validate"))):
                return self.respond(200,store.change(tenant,key.hex()[:12],data))
        if url.path=="/api/events":
            if read and role in ("read","admin"):
                return self.respond(200,store.query(tenant,params))
            if not read and role=="ingest":
                return self.respond(200,store.ingest(tenant,data))
        return self.respond(403,{"error":"Forbidden"})


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--db",required=True)
    parser.add_argument("--tokens-file")
    parser.add_argument("--require-existing", action="store_true",
                        help="Require a provisioned owner-only database on local disk")
    parser.add_argument("--port",type=int,default=8765)
    parser.add_argument("--days",type=int,default=30)
    parser.add_argument("--rate",type=int,default=600)
    args=parser.parse_args()
    os.umask(0o077)
    tokens=None if args.tokens_file else json.loads(os.environ["AGENTGUARD_TOKENS"],object_pairs_hook=unique_object)
    rules=json.loads(os.environ.get("AGENTGUARD_ALERTS","{}"),object_pairs_hook=unique_object)
    with Monitor(Store(args.db,args.days,alert_config=rules,require_existing=args.require_existing),tokens,args.port,args.rate,token_file=args.tokens_file) as service:
        service.serve_forever()


if __name__=="__main__":
    main()
