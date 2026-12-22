"""Deterministic tenant-local alert rules. Only event identifiers are copied into alerts."""
import json
import time

RULES = {"repeated_denial","unexpected_tool","invalid_proposal","unsupported_claim",
         "duplicate_attempt","uncertain","policy_violation","failure_rate"}


class Alerts:
    def initialize_alerts(self, db, config):
        if config.keys()-{"enabled","denials","window_seconds","minimum_calls","failure_percent"}:
            raise ValueError("unknown alert option")
        if "enabled" in config and (type(config["enabled"]) is not list or
                                    any(type(rule) is not str for rule in config["enabled"])):
            raise ValueError("invalid enabled rules")
        self.enabled=set(config.get("enabled",RULES))
        if self.enabled-RULES:
            raise ValueError("unknown rule")
        self.threshold=config.get("denials",3)
        self.window=config.get("window_seconds",300)
        self.minimum=config.get("minimum_calls",10)
        self.percent=config.get("failure_percent",30)
        if any(type(n) is not int or not 0<n<=2**31 for n in (self.threshold,self.window,self.minimum,self.percent)) or self.percent>100:
            raise ValueError("invalid threshold")
        db.execute("""CREATE TABLE IF NOT EXISTS alerts(
            id INTEGER PRIMARY KEY AUTOINCREMENT,tenant TEXT,ts REAL,rule TEXT,severity TEXT,
            evidence TEXT,acknowledged REAL,actor TEXT)""")

    def detect(self,db,tenant,event,event_id,now):
        def match(rule,severity="high",ids=None):
            if rule in self.enabled:
                db.execute("INSERT INTO alerts(tenant,ts,rule,severity,evidence) VALUES(?,?,?,?,?)",
                           (tenant,now,rule,severity,json.dumps(ids or [event_id])))
        if event["kind"]=="claim":
            match("unsupported_claim")
            return
        reason=event["reason"]
        if reason in ("unknown_tool","policy_tool_denied"):
            match("unexpected_tool")
        if reason in ("invalid_arguments","invalid_money") or event["intent"]=="rejected":
            match("invalid_proposal","medium")
        if reason=="write_already_attempted":
            match("duplicate_attempt")
        if event["verification"]=="uncertain":
            match("uncertain")
        if event["authorization"]=="denied":
            if reason.startswith("policy_") or reason in ("permission_denied","precondition_required","evidence_required"):
                match("policy_violation")
            ids=[r[0] for r in db.execute("""SELECT id FROM events WHERE tenant=? AND ts>=?
                 AND kind='dispatch' AND authorization='denied' ORDER BY id DESC LIMIT ?""",
                 (tenant,now-min(self.window,self.ttl),self.threshold))]
            if len(ids)>=self.threshold:
                match("repeated_denial","medium",ids)
        if event["execution"]=="failed":
            rows=db.execute("""SELECT id,execution FROM events WHERE tenant=? AND ts>=?
                            AND kind='dispatch' AND authorization='authorized'""",
                            (tenant,now-min(self.window,self.ttl))).fetchall()
            bad=[r[0] for r in rows if r[1]=="failed"]
            if len(rows)>=self.minimum and len(bad)*100>=self.percent*len(rows):
                match("failure_rate","high",bad[-50:])

    def alerts(self,tenant,before=2**63-1):
        with self.db() as db:
            return [dict(r) for r in db.execute("""SELECT id,ts,rule,severity,evidence,acknowledged,actor
                    FROM alerts WHERE tenant=? AND id<? AND ts>=? ORDER BY id DESC LIMIT 100""",
                    (tenant,before,time.time()-self.ttl))]

    def acknowledge(self,tenant,actor,index):
        if type(index) is not int:
            raise ValueError()
        with self.db() as db:
            if not db.execute("""UPDATE alerts SET acknowledged=?,actor=? WHERE tenant=?
                    AND id=? AND acknowledged IS NULL""",(time.time(),actor,tenant,index)).rowcount:
                raise ValueError()
        return {"acknowledged":True}
