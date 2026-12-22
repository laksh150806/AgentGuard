"""Validated policy revisions and change records for the local monitor."""
import json
import time
from types import SimpleNamespace

from agentguard.intent import HostFacts
from agentguard.policy import Policy, unique_object


class Management:
    def initialize_management(self, db):
        db.executescript("""
          CREATE TABLE IF NOT EXISTS policies(
            id INTEGER PRIMARY KEY AUTOINCREMENT, tenant TEXT, ts REAL, source TEXT);
          CREATE TABLE IF NOT EXISTS changes(
            id INTEGER PRIMARY KEY AUTOINCREMENT, tenant TEXT, ts REAL, actor TEXT,
            action TEXT, previous INTEGER, revision INTEGER);
        """)

    def management(self, tenant):
        with self.db() as db:
            db.execute("BEGIN")
            versions=[dict(r) for r in db.execute(
                "SELECT id,ts,source FROM policies WHERE tenant=? ORDER BY id DESC",(tenant,))]
            changes=[dict(r) for r in db.execute(
                "SELECT id,ts,actor,action,previous,revision FROM changes WHERE tenant=? ORDER BY id DESC",(tenant,))]
        active=next((r["revision"] for r in changes if r["action"] in ("activate","rollback")),0)
        return dict(versions=versions,changes=changes,active=active)

    def active_policy(self,tenant):
        state=self.management(tenant)
        for row in state["versions"]:
            if row["id"]==state["active"]:
                return Policy.from_json(row["source"])
        raise ValueError("No activated policy")

    def change(self,tenant,actor,data):
        action=data["action"]
        if action in ("validate","simulate","save"):
            source=data["source"]
            if type(source) is not str:
                raise ValueError()
            policy=Policy.from_json(source)
            if action=="validate":
                return {"valid":True}
            if action=="simulate":
                proposal=data["proposal"]
                if (type(proposal["write"]) is not bool or type(proposal["arguments"]) is not dict
                    or type(proposal["tool"]) is not str):
                    raise ValueError()
                tool=SimpleNamespace(name=proposal["tool"],write=proposal["write"])
                rejection=policy.check(tool,proposal["arguments"],HostFacts())
                return dict(reason=rejection or "policy_match",scope="declarative rules only")
        elif action not in ("activate","rollback"):
            raise ValueError()
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("""SELECT revision FROM changes WHERE tenant=? AND
                           action IN ('activate','rollback') ORDER BY id DESC LIMIT 1""",(tenant,)).fetchone()
            current=row[0] if row else 0
            if action=="save":
                revision=db.execute("INSERT INTO policies(tenant,ts,source) VALUES(?,?,?)",
                                    (tenant,time.time(),source)).lastrowid
            else:
                revision=data["revision"]
                if (type(revision) is not int or type(data["expected"]) is not int
                    or current!=data["expected"] or revision==current):
                    raise ValueError()
                candidate=db.execute("SELECT source FROM policies WHERE tenant=? AND id=?",
                                     (tenant,revision)).fetchone()
                if not candidate:
                    raise ValueError()
                Policy.from_json(candidate[0])
                if action=="rollback" and not db.execute("""SELECT 1 FROM changes WHERE tenant=?
                        AND revision=? AND action IN ('activate','rollback')""",(tenant,revision)).fetchone():
                    raise ValueError()
            db.execute("INSERT INTO changes(tenant,ts,actor,action,previous,revision) VALUES(?,?,?,?,?,?)",
                       (tenant,time.time(),actor,action,current,revision))
        return dict(action=action,revision=revision)
