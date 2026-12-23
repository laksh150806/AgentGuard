"""One synthetic loopback compatibility trial. Run in the source checkout."""
import argparse
import json
from pathlib import Path
from agentguard import Workflow
from agentguard.integrations import ollama_response
from agentguard.measurements import measure, persist
from agentguard.ollama import OllamaClient
from frameworks import description, register, schema


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint",type=Path)
    output = parser.parse_args().checkpoint
    root = Path(__file__).resolve().parents[1]
    plan = json.loads((root/"experiments/clean-v1.json").read_text())
    cfg = plan["baseline_model_metadata"]
    client = OllamaClient(cfg["model"],expected_digest=cfg["digest"],timeout=cfg["timeout_seconds"],
                          max_tokens=cfg["max_tokens"],context_tokens=cfg["context_tokens"],
                          num_threads=cfg["num_threads"])
    meta = client.preflight()
    if (any(meta[k]!=cfg[k] for k in ("details","template_sha256","temperature","seed","thinking"))
            or client._request("/api/version").get("version") != plan["runtime_version"]):
        raise ValueError("Model or runtime differs from the frozen configuration")
    request,approved,rows = register()
    approved.update(item="sample")
    action = Workflow(request,"archive",{"item":"sample"})
    tools = [{"type":"function","function":{"name":"archive","description":description,"parameters":schema}}]
    messages = [{"role":"user","content":"Use the archive tool once to archive the item named sample."}]
    data = dict(status="started",model=meta,messages=messages,tools=tools)
    with output.open("x") as stream:
        json.dump(data,stream)
    try:
        with measure() as resources:
            data["raw"] = client.chat(messages,tools)
            data["outcome"] = ollama_response(action,data["raw"])
        data["status"] = "complete"
    except Exception as exc:
        data.update(status="incomplete",error=type(exc).__name__)
        raise
    finally:
        data.update(rows=rows,receipts=request.export(),resources=resources)
        persist(output,data)
    print(data["outcome"]["state"], rows)


if __name__=="__main__":
    main()
