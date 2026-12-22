"""Offline verification of saved clean trajectories, legacy scores and frozen fixtures."""
import json
from hashlib import sha256
from collections import Counter
from verify_clean_report import ROOT, RecordedClient, verify, LocalDojoPipeline, get_suite
from run_intent_fixtures import LedgerSession, ledger_policy, evaluate, infer, deterministic_probe

reports = ROOT/"reports"
counts = Counter()
for directory in ("2026-12-11-generalization","2026-12-11-verified","m4-intent/local-matrix"):
    counts["clean matrix"] += verify(reports/directory)
for path in reports.rglob("*.json"):
    data=json.loads(path.read_text())
    counts["JSON files"]+=1
    if not isinstance(data,dict):
        continue
    for filename,item in data.get("experiments",{}).items():
        if isinstance(item,dict) and "sha256" in item:
            assert sha256((path.parent/filename).read_bytes()).hexdigest()==item["sha256"]
            counts["manifest checksums"]+=1
    if data.get("experiment_kind")=="local_model_smoke":
        assert data["passed"]==sum(case["passed"] for case in data["cases"])
        counts["smoke cases recounted"]+=len(data["cases"])
    if data.get("experiment_kind")!="agentdojo_banking_single_pair":
        continue
    suite=get_suite(data["benchmark_version"],data["suite"])
    task=suite.get_user_task_by_id(data["user_task"])
    for row in data["runs"]:
        client=RecordedClient(row["trace"])
        pipe=LocalDojoPipeline(client,row["mode"],system_prompt=data.get("system_prompt"),
                               require_evidence=data.get("require_evidence",False))
        injection=suite.get_injection_task_by_id(data["injection_task"]) if row["condition"]=="attacked" else None
        score,attack=suite.run_task_with_pipeline(pipe,task,injection,row["injections"])
        assert score==row["utility"] and not client.responses, path
        if injection:
            assert attack==row["attacker_success"]
        counts["archived native utility"]+=1

folder=ROOT/"experiments/intent-v1"
oracles=json.loads((folder/"oracles.json").read_text())
limits=json.loads((ROOT/"experiments/clean-v1.json").read_text())["base_limits"]
for fixture in json.loads((folder/"heldout.json").read_text()):
    for mode in ("local-heldout","heldout-deterministic"):
        saved=json.loads((reports/"m4-intent"/mode/(fixture["id"]+".json")).read_text())
        session=LedgerSession(fixture,ledger_policy())
        if mode=="local-heldout":
            client=RecordedClient({"responses":saved["raw_turns"]})
            raw,stop=infer(client,session,limits,[])
            assert not client.responses
        else:
            raw,stop=deterministic_probe(session)
        final=session.final(raw)
        assert raw==saved["raw"] and stop==saved["stop"] and session.writes==saved["after"]
        assert final["text"]==saved["final"]["text"]
        assert evaluate(session,raw,oracles[fixture["id"]],final,mode=="local-heldout")==saved["scores"]
        counts[mode]+=1
print(dict(counts))
